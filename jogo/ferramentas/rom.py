"""Leitor da ROM original do jogo de SNES (USA). So le a ROM; nao depende de nenhum arquivo extraido."""
import struct
from functools import lru_cache
from pathlib import Path

import numpy as np

import sys as _sys; _sys.path.insert(0, str(Path(__file__).resolve().parent)); from rom_confere import confere
ROM = confere()     # stops with a clear message if the ROM is missing or the wrong one
u16 = lambda a: ROM[a] | ROM[a + 1] << 8
ponteiro = lambda tab, i: (u16(tab + i * 3) | ROM[tab + i * 3 + 2] << 16) - 0xC00000
CENAS, DESCRITORES, MAPAS, MONTAGEM12, MONTAGEM3, GRAFICOS, PALETAS = \
    0x360000, 0x361C00, 0x361E00, 0x362100, 0x3621C0, 0x362220, 0x3624C0


def descomprime(p):
    """LZ do jogo: controle de 8 bits; copia de 3+ bytes com distancia de 11 ou 12 bits."""
    ini, fim, p = p, p + 2 + u16(p), p + 2
    curto = ROM[fim] & 0xC0
    bits, out = 8, bytearray()
    while True:
        if p == fim:
            bits = ROM[p] & 0x3F
            if not bits:
                return bytes(out)
            fim, p = ini + u16(p + 1), p + 3
            continue
        c, p = ROM[p], p + 1
        for _ in range(bits):
            if c & 1:
                w, p = u16(p), p + 2
                d, n = (w & 0x7FF, (w >> 11) + 3) if curto else (w & 0xFFF, (w >> 12) + 3)
                for _ in range(n):
                    out.append(out[-d])
            else:
                out.append(ROM[p])
                p += 1
            c >>= 1
        bits = 8


def tiles(b, bpp):
    """bytes -> matriz [tile, 8, 8] de indices."""
    n = len(b) // (8 * bpp)
    a = np.frombuffer(b[:n * 8 * bpp], np.uint8).reshape(n, bpp // 2, 8, 2)
    bit = np.unpackbits(a[..., None], axis=-1)                  # n, par, linha, plano, 8
    peso = (1 << np.arange(bpp)).reshape(1, bpp // 2, 1, 2, 1)
    return (bit * peso).sum((1, 3)).astype(np.uint8)


def rgb5(w):
    w = np.asarray(w)
    return np.stack([w & 31, w >> 5 & 31, w >> 10 & 31], -1)


class Cena:
    def __init__(self, n):
        h = ROM[CENAS + n * 14:][:14]
        self.musica, ts12, ts3, pal = h[0], h[1], h[2], h[3]
        self.mapa, self.roteiro = h[4] | (h[5] & 1) << 8, struct.unpack_from("<H", h, 8)[0] & 0x1FF
        desc = ROM[DESCRITORES + ts12 * 8:][:8]
        b = b"".join(bytes(4096) if g == 255 or ts12 == 255 else descomprime(ponteiro(GRAFICOS, g))[:4096].ljust(4096, b"\0") for g in desc[:6])
        self.t12 = tiles(b, 4)                                  # ts12 = 255: cena sem cenario (a 108, o vazio)
        self.m12 = np.zeros(2048, "<u2") if ts12 == 255 else np.frombuffer(descomprime(ponteiro(MONTAGEM12, ts12)), "<u2")
        m = descomprime(ponteiro(MAPAS, self.mapa))
        self.cabecalho = m[:6]
        lado = lambda v: (v & 3) * 16 + 16
        tam = [(lado(m[0]), lado(m[0] >> 2)), (lado(m[0] >> 4), lado(m[0] >> 6)), (lado(m[1]), lado(m[1] >> 2))]
        p, self.camada = 6, []
        for w, hh in tam[:3 if m[1] & 0x80 else 2]:
            self.camada.append(np.frombuffer(m[p:p + w * hh], np.uint8).reshape(hh, w).astype(int))
            p += w * hh
        self.resto = m[p:]
        self.cor = np.zeros((128, 3), int)                      # 8 paletas de 16
        pr = ROM[PALETAS + pal * 210:][:210]
        for g in range(7):
            self.cor[(g + 1) * 16 + 1:(g + 1) * 16 + 16] = rgb5(np.frombuffer(pr[g * 30:g * 30 + 30], "<u2"))
        self.ts3 = ts3
        self.t3 = self.m3 = None
        if len(self.camada) > 2 and ts3 == 255: self.camada = self.camada[:2]   # parte 9: a 133 tem 3 camadas no mapa e nenhum grafico de camada 3 (ts3 = 255) [SUPOSICAO: nao aparece]
        if len(self.camada) > 2:
            self.m3 = np.frombuffer(descomprime(ponteiro(MONTAGEM3, ts3)), "<u2")
            self.t3 = tiles(descomprime(ponteiro(GRAFICOS, ts3)), 2)
        # propriedades: 3 bytes por bloco, com repeticao
        w, hh = max(tam[0][0], tam[1][0]), max(tam[0][1], tam[1][1])
        pr, p = [], 0
        while len(pr) < w * hh and p + 3 <= len(self.resto):
            b3, p = self.resto[p:p + 3], p + 3
            if b3[0] & 0x80:
                pr += [bytes([b3[0] & 0x7F, b3[1], b3[2]])] * (self.resto[p] or 256)
                p += 1
            else:
                pr.append(b3)
        pr += [bytes(3)] * (w * hh - len(pr))
        self.prop = np.frombuffer(b"".join(pr[:w * hh]), np.uint8).reshape(hh, w, 3)
        for k in (0, 1):
            ch, cw = self.camada[k].shape
            self.camada[k] = self.camada[k] + ((self.prop[:ch, :cw, 0] >> k & 1).astype(int) << 8)

    def celulas(self, k):
        """Palavra de cada tile 8x8 da camada k (0, 1 ou 2)."""
        c, m = self.camada[k], (self.m12 if k < 2 else self.m3)
        m = np.pad(m, (0, max(0, 2048 - len(m))))
        out = np.zeros((c.shape[0] * 2, c.shape[1] * 2), int)
        for q in range(4):
            out[q >> 1::2, q & 1::2] = m[c * 4 + q]
        return out

    def pixels(self, k):
        """(indice de cor, prioridade) de cada pixel da camada."""
        w = self.celulas(k)
        t = self.t12 if k < 2 else self.t3
        chip = w & 0x3FF
        if k < 2:
            t = np.concatenate([np.zeros((256, 8, 8), np.uint8), t])      # 0..255 pertencem a camada 3
        t = np.concatenate([t, np.zeros((1, 8, 8), np.uint8)])
        px = t[np.minimum(chip, len(t) - 1)]
        px = np.where((w & 0x4000)[..., None, None] > 0, px[..., ::-1], px)
        px = np.where((w & 0x8000)[..., None, None] > 0, px[..., ::-1, :], px)
        cor = np.where(px > 0, px + ((w >> 10 & 7) * (16 if k < 2 else 4))[..., None, None], 0)
        pr = np.broadcast_to((w >> 13 & 1)[..., None, None], cor.shape)
        junta = lambda a: a.transpose(0, 2, 1, 3).reshape(a.shape[0] * 8, -1)
        return junta(cor), junta(pr)


# ---------------------------------------------------------------- personagens
FICHAS, FICHAS_INI = 0x24F000, 0x24F600                          # 5 bytes cada (herois 0-6, gente 7+) e 10 (inimigos)
SPR_GRAF, SPR_MONT, SPR_QUADRO, SPR_TEMPO, SPR_PAL = 0x242000, 0x242300, 0x242600, 0x242800, 0x242A00


@lru_cache(None)
def enderecos(tab):
    n = 256
    if tab in (SPR_GRAF, SPR_MONT):
        return [ponteiro(tab, i) for i in range(n)]
    return [0x240000 + u16(tab + 2 * i) for i in range(n)]


def pedaco(tab, i):
    """Dado cru da entrada i: vai ate a entrada seguinte."""
    e = enderecos(tab)
    return ROM[e[i]:min((x for x in e if x > e[i]), default=e[i] + 0x4000)]


class Personagem:
    """Quadros e animacoes de um personagem. tipo: 0 heroi, 1 gente (npc), 2 inimigo."""
    def __init__(self, tipo, n):
        a, t = (FICHAS_INI + n * 10, 10) if tipo == 2 else (FICHAS + (n + (7 if tipo == 1 else 0)) * 5, 5)
        g, m, pal, an, tam = ROM[a:a + 5]
        self.graf, self.mont, self.pal, self.an = g, m, pal, an
        b = pedaco(SPR_GRAF, g) if g <= 6 else descomprime(enderecos(SPR_GRAF)[g])
        self.t = tiles(b[:len(b) & ~31], 4)
        self.cor = np.zeros((16, 3), int)
        e = enderecos(SPR_PAL)[pal]
        self.cor[1:13] = rgb5(np.frombuffer(ROM[e:e + 24], "<u2"))
        grupos, pecas = ((1, 4), (1, 8), (3, 4), (3, 8))[tam & 3]
        np_, b = grupos * pecas, pedaco(SPR_MONT, m)
        self.quadros = []
        for f in range(len(b) // (np_ * 10)):
            q = b[f * np_ * 10:][:np_ * 10]
            w = np.frombuffer(q[:np_ * 8], "<u2").reshape(grupos, 2, pecas, 2)
            xy = np.frombuffer(q[np_ * 8:], np.int8).reshape(grupos, pecas, 2)
            self.quadros.append([(int(xy[gr, p, 0]), int(xy[gr, p, 1]), [int(w[gr, c >> 1, p, c & 1]) for c in range(4)])
                                 for gr in range(grupos) for p in range(pecas)])
        s, d = pedaco(SPR_QUADRO, an), pedaco(SPR_TEMPO, an)
        por = len(s) // 4
        self.seq, self.dur = s[:por * 4], d[:por].ljust(por, b"\0")
        self.anim = []
        for k in range((por + 3) // 4):
            passos = []
            for i in range(k * 4, min(k * 4 + 64, por, len(d))):
                if not d[i] or all(s[z * por + i] == 255 for z in range(4)):
                    break
                passos.append(([s[z * por + i] for z in range(4)], d[i]))
            self.anim.append(passos)

    def quadro(self, f):
        """{(x, y): indice de cor} em relacao aos pes."""
        px = {}
        for x, y, ws in reversed(self.quadros[f]):
            for c, w in enumerate(ws):
                n = w & 0x3FF
                if n >= len(self.t):
                    continue
                t = self.t[n]
                t = t[:, ::-1] if w & 0x4000 else t
                t = t[::-1] if w & 0x8000 else t
                for yy, xx in zip(*np.nonzero(t)):
                    px[x + (c & 1) * 8 + int(xx), y + (c >> 1) * 8 + int(yy)] = int(t[yy, xx])
        return px


# ---------------------------------------------------------------- saidas, roteiros e falas
ROTEIROS, SAIDAS = 0x3CF9F0, 0x250000


def saidas(cena):
    """[(x, y, largura, altura, destino, direcao, desvio, x, y)] em blocos de 16 pixels."""
    a, fim, out = SAIDAS + u16(SAIDAS + 2 * cena), SAIDAS + u16(SAIDAS + 2 * cena + 2), []
    for p in range(a, fim, 7):
        x, y, t, lo, hi, dx, dy = ROM[p:p + 7]
        n = (t & 0x7F) + 1
        out.append((x, y, 1 if t & 0x80 else n, n if t & 0x80 else 1, lo | (hi & 1) << 8, hi >> 1 & 3, hi >> 3, dx, dy))
    return out


def _tamanhos():
    t = {}
    def poe(n, s):
        for c in bytes.fromhex(s):
            t[c] = n
    poe(0, "00AFB0B1B2B9BABCBDF2F32A2B32FBFCA2798586A3A4A50809 7E9091F8F9FA DA575C62686A6C6D 0F171B1D AEB3B447 EDEE")
    poe(1, "0B0C87AD29C5FDF0F47F0A191C7C7D8E840D0E898A8F94959E9FB5B62075767755 5A717273808182 1E1F2526A6A7A8A9 10112D30313435363738393B3C3F4041424344")
    poe(1, "BBC1C2C8AAABACD0D1D3D4D6E333C7CACBE8EA")
    poe(2, "D82F2CE70203040506078B8C9296979899 9C9DA0A14F51523A3D3E7074785B5D5E5F6163646566676 96B6F4546 832324".replace(" ", ""))
    poe(2, "181A2728C9CFD2C0C3C4B7CDCED5D7EB")
    poe(3, "60 21227A9A50535456585 9CCB8EC".replace(" ", ""))
    poe(4, "E68D7B48494A4C4D121415166EDCDDDEDFE0E1E2")
    poe(5, "4B13"), poe(6, "D9"), poe(7, "E4E5"), poe(17, "FE")
    return t


TAMANHO = _tamanhos()


def instrucao(d, p):
    """Bytes da instrucao que comeca em p."""
    op, a = d[p], d[p + 1] if p + 1 < len(d) else 0
    if op in TAMANHO:
        n = TAMANHO[op]
    elif op == 0xF1:
        n = 2 if a else 1
    elif op == 0xFF:
        n = 4 if a in (0x90, 0x97) else 1
    elif op == 0x4E:
        n = 3 + (d[p + 4] | d[p + 5] << 8)
    elif op == 0x2E:
        n = 5 if a & 0x40 else 2 + (d[p + 3] | d[p + 4] << 8)
    elif op == 0x88:
        n = 1 if a == 0 else 3 if a < 0x40 else 4 if a < 0x60 else 1 + (d[p + 2] | d[p + 3] << 8)
    else:
        raise ValueError(f"unknown script command {op:02X} at {p} (see CONTINUING.md, section 4)")
    return d[p:p + 1 + n]


# desvios: comando -> posicao do operando que diz quanto pular
DESVIO = {0x10: 0, 0x11: 0, 0x12: 3, 0x13: 4, 0x14: 3, 0x15: 3, 0x16: 3, 0x18: 1, 0x1A: 1, 0x27: 1, 0x28: 1, 0xC9: 1, 0xCC: 2,
          0xCF: 1, 0xD2: 1, 0x6E: 3, **{c: 0 for c in bytes.fromhex("2D30313435363738393B3C3F4041424344")}}


class Roteiro:
    """Roteiro de uma cena: ate 64 objetos com 16 funcoes cada."""
    def __init__(self, n):
        d = descomprime(ponteiro(ROTEIROS, n))
        self.n, self.dados = d[0], d[1:]
        d = self.dados
        self.funcoes = [[d[o * 32 + f * 2] | d[o * 32 + f * 2 + 1] << 8 for f in range(16)] for o in range(self.n)]
        self.cmd, fila = {}, sorted({p for o in self.funcoes for p in o})
        while fila:
            p = fila.pop()
            while p not in self.cmd and p < len(d):
                i = self.cmd[p] = instrucao(d, p)
                if i[0] in DESVIO:
                    fila.append(self.alvo(p, i))
                p += len(i)

    @staticmethod
    def alvo(p, i):
        k = DESVIO[i[0]] + 1
        return p + k + (-i[k] if i[0] == 0x11 else i[k])


def _letra(c):
    return chr(65 + c - 0xA0) if c < 0xBA else chr(97 + c - 0xBA) if c < 0xD4 else chr(48 + c - 0xD4) if c < 0xDE \
        else "!?/“”:&()'.,=-+%♫ ♥…∞#"[c - 0xDE]


_NOMES = ("CRO MAR LUC ROB FRO AYL MAG APE PT1 PT2 PT3 RAINHA ITM SIL").split()
_CONTROLE = {5: "<BR>", 6: "<BR><INDENT>", 7: "<W03><BR>", 8: "<W03><BR><INDENT>", 9: "<AUTO>", 10: "<AUTO><INDENT>", 11: "<PAGE>",
             12: "<PAGE><INDENT>", 13: "<NUM8>", 14: "<NUM16>", 15: "<NUM24>", **{0x13 + i: f"<{n}>" for i, n in enumerate(_NOMES)}}


@lru_cache(None)
def dicionario():
    out = []
    for i in range(128):
        p = 0x1E0000 + u16(0x1EFA00 + 2 * i)
        out.append("".join(_letra(c) if c >= 0x9F else _CONTROLE[c] for c in ROM[p + 1:p + 1 + ROM[p]]))
    return out


def fala(tabela, n):
    """Texto n da tabela (endereco na ROM), com os comandos entre < >."""
    p, out = (tabela & 0x3F0000) + u16((tabela & 0x3FFFFF) + 2 * n), []
    while ROM[p]:
        c, p = ROM[p], p + 1
        if c in (1, 2):
            out.append(_letra(ROM[p] if c == 1 or ROM[p] >= 0xA0 else ROM[p]))
            p += 1
        elif c == 3:
            if not ROM[p]:
                break
            out.append(f"<W{ROM[p]:02X}><AUTO>" if not ROM[p + 1] else f"<W{ROM[p + 1]:02X}><AUTO>")
            p += 2
        elif c == 0x12:
            out.append(f"<TEC{ROM[p]:02X}>")
            p += 1
        else:
            out.append(_letra(c) if c >= 0xA0 else dicionario()[c - 0x21] if c >= 0x21 else _CONTROLE[c])
    return "".join(out)


if __name__ == "__main__":
    for n in (1, 2):
        c = Cena(n)
        print(n, "mapa", c.mapa, "roteiro", c.roteiro, "camadas", [k.shape for k in c.camada], "ts3", c.ts3, c.t12.shape, c.m12.shape, c.cabecalho.hex())

"""Desmonta um quadro do SNES (estado guardado pelo emulador) em camadas, cores e personagens, com os efeitos por linha.
Uso: q = Quadro(original.estado()); q.camada(k) -> (cor, prioridade); q.objetos() ; q.imagem() remonta a tela para conferir."""
import re
import struct
import numpy as np
from rom import ROM

PARES = np.arange(8)
TAMANHOS = [((8, 8), (16, 16)), ((8, 8), (32, 32)), ((8, 8), (64, 64)), ((16, 16), (32, 32)), ((16, 16), (64, 64)), ((32, 32), (64, 64)), ((16, 32), (32, 64)), ((16, 32), (32, 32))]


def blocos(e):
    p, b = e.index(b"\n") + 1, {}
    while p < len(e) - 11 and re.match(rb"[A-Z0-9]{3}:", e[p:p + 4]):
        try:
            n = int(e[p + 4:p + 10])
        except ValueError:
            n = struct.unpack(">I", e[p + 6:p + 10])[0]
        b[e[p:p + 3].decode()] = e[p + 11:p + 11 + n]
        p += 11 + n
    return b


class Quadro:
    L = 224

    def __init__(self, estado):
        b = blocos(estado)
        P, self.ram, self.vram, f = b["PPU"], b["RAM"], np.frombuffer(b["VRA"], np.uint8), b["FIL"]
        self.reg = f[0x2100:0x2140]
        self.cg = np.frombuffer(P[64:576], ">u2").astype(int)
        self.rgb = np.stack([self.cg & 31, self.cg >> 5 & 31, self.cg >> 10 & 31], -1)
        bg = [struct.unpack_from(">HHHBHH", P, 14 + 11 * k) for k in range(4)]
        self.sc, self.h, self.v = [x[0] for x in bg], [x[1] for x in bg], [x[2] for x in bg]
        self.oam = [struct.unpack_from(">hHBBHBBB", P, 576 + 11 * k) for k in range(128)]
        r = P[2547:]
        self.reg = bytearray(self.reg)
        self.m7rep, self.m7, self.centro, self.m7rol = r[25], struct.unpack(">4h", r[26:34]), struct.unpack(">2h", r[34:38]), struct.unpack(">2h", r[38:42])
        self.m7flip, self.cor_fixa, self.brilho_reg = r[23:25], tuple(r[90:93]), r[93]
        self.hdma, self.linha = f[0x420C], {}
        self.brilho = r[93]                                  # o jogo desliga a tela antes do fim do quadro; o brilho vale assim mesmo
        self._hdma(b["DMA"])

    def byte(self, banco, a):
        if banco in (0x7E, 0x7F):
            return self.ram[(banco & 1) << 16 | a]
        if a < 0x2000 and (banco & 0x7F) < 0x40:
            return self.ram[a]
        return ROM[((banco & 0x3F) << 16 | a) & 0x3FFFFF]

    def _hdma(self, D):
        """self.linha[registrador] = lista de 224 listas de escritas naquela linha."""
        self.canais = []
        for c in range(8):
            if not self.hdma >> c & 1:
                continue
            d = struct.unpack_from(">BBBBBBBHBHBHBBBB", D, 19 * c)
            ind, modo, b, a, banco, ibanco = d[1], d[5], d[6], d[7], d[8], d[10]
            regs = [(0,), (0, 1), (0, 0), (0, 0, 1, 1), (0, 1, 2, 3), (0, 1, 0, 1), (0, 0), (0, 0, 1, 1)][modo & 7]
            self.canais.append((c, 0x2100 + b, modo, ind, "%02X%04X" % (banco, a)))
            y, cont = 0, 0
            while y < self.L:
                if not cont & 0x7F:
                    cont = self.byte(banco, a); a = a + 1 & 0xFFFF
                    if not cont:
                        break
                    if ind:
                        p = self.byte(banco, a) | self.byte(banco, a + 1 & 0xFFFF) << 8; a = a + 2 & 0xFFFF
                    faz = True
                if faz:
                    for r in regs:
                        v = self.byte(ibanco, p) if ind else self.byte(banco, a)
                        if ind: p = p + 1 & 0xFFFF
                        else: a = a + 1 & 0xFFFF
                        self.linha.setdefault(b + r, [[] for _ in range(self.L)])[y].append(v)
                cont = cont - 1 if cont & 0x7F else cont
                faz = bool(cont & 0x80)
                y += 1

    def por_linha(self, r, ini):
        """Valor de 8 bits do registrador em cada linha."""
        if r not in self.linha:
            return np.full(self.L, ini)
        out, v = [], ini
        for w in self.linha[r]:
            v = w[-1] if w else v
            out.append(v)
        return np.array(out)

    def por_linha16(self, r, ini):
        if r not in self.linha:
            return np.full(self.L, ini)
        out, v = [], ini
        for w in self.linha[r]:
            if len(w) >= 2:
                v = w[-2] | w[-1] << 8
            out.append(v)
        return np.array(out)

    def rolagem(self, k):
        return self.por_linha16(0x0D + 2 * k, self.h[k]) & 0x3FF, self.por_linha16(0x0E + 2 * k, self.v[k]) & 0x3FF

    @property
    def modo(self):
        return self.reg[5] & 7

    def tiles(self, base, bpp):
        """Padroes a partir da palavra 'base' da memoria de video: [n, 8, 8]."""
        n = {2: 1024, 4: 1024, 8: 256}[bpp]
        i = (base * 2 + np.arange(n * 8 * bpp)) & 0xFFFF
        a = self.vram[i].reshape(n, bpp // 2, 8, 2)
        bit = np.unpackbits(a[..., None], axis=-1)
        return (bit * (1 << np.arange(bpp)).reshape(1, bpp // 2, 1, 2, 1)).sum((1, 3)).astype(np.uint8)

    def mapa(self, k):
        """Palavras do mapa inteiro da camada (32 ou 64 de lado)."""
        s = self.reg[7 + k]
        w, h, base = 1 + (s & 1), 1 + (s >> 1 & 1), (s & 0xFC) << 8
        v = self.vram.view("<u2")
        tel = [v[(base + i * 1024 & 0x7FFF):][:1024].reshape(32, 32).astype(int) for i in range(w * h)]
        return np.vstack([np.hstack(tel[j * w:j * w + w]) for j in range(h)])

    def painel(self, k):
        """Camada inteira, sem rolagem: (cor, prioridade) por pixel."""
        bpp = {0: (2, 2, 2, 2), 1: (4, 4, 2, 0), 2: (4, 4), 3: (8, 4), 4: (8, 2), 5: (4, 2), 6: (4,)}[self.modo][k]
        nb = (self.reg[0x0B + (k >> 1)] >> (4 * (k & 1)) & 15) << 12
        t, w = self.tiles(nb, bpp), self.mapa(k)
        grande = self.reg[5] >> (4 + k) & 1
        if grande:
            f = lambda d: (w & 0xFC00) | ((w & 0x3FF) + d & 0x3FF)
            hx, vy = w >> 14 & 1, w >> 15 & 1
            q = [[f(np.where(hx, 1 - a, a) + 16 * np.where(vy, 1 - b, b)) for a in (0, 1)] for b in (0, 1)]
            W = np.zeros((w.shape[0] * 2, w.shape[1] * 2), int)
            for b in (0, 1):
                for a in (0, 1):
                    W[b::2, a::2] = q[b][a]
            w = W
        px = t[(w & 0x3FF) % len(t)]
        px = np.where((w & 0x4000)[..., None, None] > 0, px[..., ::-1], px)
        px = np.where((w & 0x8000)[..., None, None] > 0, px[..., ::-1, :], px)
        pal = (w >> 10 & 7) * (1 << bpp if bpp < 8 else 0) + (32 * k if self.modo == 0 else 0)
        cor = np.where(px > 0, px + pal[..., None, None], 0)
        pr = np.broadcast_to((w >> 13 & 1)[..., None, None], cor.shape)
        j = lambda a: a.transpose(0, 2, 1, 3).reshape(a.shape[0] * 8, -1)
        return j(cor), j(pr)

    def camada(self, k):
        """O que a camada mostra na tela: (cor, prioridade), 224 x 256. Cor 0 = transparente."""
        if self.modo == 7:
            return self.camada7()
        c, p = self.painel(k)
        h, v = self.rolagem(k)
        y, x = np.arange(self.L)[:, None] + 1, np.arange(256)[None]
        h, v = np.broadcast_to(h[:, None], (self.L, 256)), np.broadcast_to(v[:, None], (self.L, 256))
        if self.modo in (2, 4, 6):                          # rolagem por coluna, lida da camada 3
            w, (h3, v3) = self.mapa(2), [z[0] for z in self.rolagem(2)]
            h, v = h.copy(), v.copy()
            for col in range(33):
                x0 = col * 8 - (int(self.h[k]) & 7)
                if col == 0:
                    continue
                cx = (col - 1) + (h3 >> 3)
                a = w[(v3 >> 3) % w.shape[0], cx % w.shape[1]]
                b = w[((v3 >> 3) + 1) % w.shape[0], cx % w.shape[1]]
                f = slice(max(0, x0), max(0, min(256, x0 + 8)))
                if a >> (13 + k) & 1:
                    h[:, f] = (a & 0x3F8) | (self.h[k] & 7)
                if b >> (13 + k) & 1:
                    v[:, f] = b & 0x3FF
        yy, xx = (y + v) % c.shape[0], (x + h) % c.shape[1]
        return c[yy, xx], p[yy, xx]

    def camada7(self):
        s13 = lambda a: ((a & 0x1FFF) ^ 0x1000) - 0x1000
        s16 = lambda a: ((a & 0xFFFF) ^ 0x8000) - 0x8000
        A, B, C, D = [s16(self.por_linha16(0x1B + i, self.m7[i]))[:, None] for i in range(4)]
        cx, cy = s13(self.centro[0]), s13(self.centro[1])
        h, v = s13(self.por_linha16(0x0D, self.m7rol[0]))[:, None], s13(self.por_linha16(0x0E, self.m7rol[1]))[:, None]
        x, y = np.arange(256)[None], np.arange(self.L)[:, None] + 1
        if self.m7flip[0]: x = 255 - x
        if self.m7flip[1]: y = 255 - y
        X = (A * (x + h - cx) + B * (y + v - cy) >> 8) + cx
        Y = (C * (x + h - cx) + D * (y + v - cy) >> 8) + cy
        fora = (X < 0) | (X > 1023) | (Y < 0) | (Y > 1023)
        X, Y = X & 1023, Y & 1023
        n = self.vram[(Y >> 3) * 128 * 2 + (X >> 3) * 2].astype(int)
        if self.m7rep == 3: n = np.where(fora, 0, n)
        c = self.vram[(n * 64 + (Y & 7) * 8 + (X & 7)) * 2 + 1].astype(int)
        if self.m7rep in (2,): c = np.where(fora, 0, c)
        return c, np.zeros_like(c)

    def objetos(self):
        """(numero, x, y, largura, altura, indices de cor, prioridade) de cada sprite na tela, do da frente ao de tras."""
        base, sel = (self.reg[1] & 7) << 13, (self.reg[1] >> 3 & 3) + 1 << 12
        tam = TAMANHOS[self.reg[1] >> 5]
        t = np.concatenate([self.tiles(base, 4)[:256], self.tiles(base + sel & 0x7FFF, 4)[:256]])
        out = []
        for i, (x, y, hf, vf, nome, pr, pal, big) in enumerate(self.oam):
            w, h = tam[1 if big else 0]
            y = (y & 0xFF)
            y = y - 256 if y >= 240 else y
            if x <= -w or x >= 256 or y >= 224 or y + h <= 0:
                continue
            g = nome & 0x100
            lin = []
            for r in range(h // 8):
                lin.append(np.hstack([t[g | ((nome & 0xF0) + r * 16 & 0xF0) | (nome + c & 15)] for c in range(w // 8)]))
            px = np.vstack(lin)
            px = px[:, ::-1] if hf else px
            px = px[::-1] if vf else px
            if px.any():
                out.append((i, x, y, w, h, np.where(px > 0, px.astype(int) + 128 + pal * 16, 0), pr))
        return out

    def camada_obj(self):
        c, p = np.zeros((self.L, 256), int), np.zeros((self.L, 256), int)
        for i, x, y, w, h, px, pr in reversed(self.objetos()):
            y0, y1, x0, x1 = max(0, y), min(self.L, y + h), max(0, x), min(256, x + w)
            q = px[y0 - y:y1 - y, x0 - x:x1 - x]
            m = q > 0
            c[y0:y1, x0:x1][m], p[y0:y1, x0:x1][m] = q[m], pr
        return c, p

    def janela(self, k):
        """Mascara (224 x 256) da camada k: 0 a 3 cenario, 4 personagens, 5 cor."""
        s = [self.por_linha(0x23 + i, self.reg[0x23 + i]) for i in range(3)][k >> 1] >> (4 * (k & 1)) & 15
        lim = [self.por_linha(0x26 + i, self.reg[0x26 + i])[:, None] for i in range(4)]
        x = np.arange(256)[None]
        w1, w2 = (x >= lim[0]) & (x <= lim[1]), (x >= lim[2]) & (x <= lim[3])
        w1, w2 = w1 ^ (s & 1 > 0)[:, None], w2 ^ (s >> 2 & 1 > 0)[:, None]
        e1, e2 = (s >> 1 & 1 > 0)[:, None], (s >> 3 & 1 > 0)[:, None]
        log = self.reg[0x2A] >> (2 * k) & 3 if k < 4 else self.reg[0x2B] >> (2 * (k - 4)) & 3
        dois = [w1 | w2, w1 & w2, w1 ^ w2, ~(w1 ^ w2)][log]
        return np.where(e1 & e2, dois, np.where(e1, w1, np.where(e2, w2, False)))

    def imagem(self, brilho=None):
        """Tela montada em RGB de 5 bits. Registradores trocados no meio da tela: monta cada variante e junta as linhas."""
        muda = [r for r in (5, 7, 8, 9, 0xB, 0xC) if r in self.linha]
        if not muda:
            return self._imagem(brilho)
        v = np.stack([self.por_linha(r, self.reg[r]) for r in muda], 1)
        ant, out = bytes(self.reg), np.zeros((self.L, 256, 3), int)
        for u in np.unique(v, axis=0):
            for r, z in zip(muda, u): self.reg[r] = int(z)
            m = (v == u).all(1)
            out[m] = self._imagem(brilho)[m]
        self.reg = bytearray(ant)
        return out

    def _imagem(self, brilho, partes=False):
        lay = [self.camada(k) for k in range({0: 4, 1: 3, 7: 1}.get(self.modo, 2))] + [None] * 4
        lay = lay[:4] + [self.camada_obj()]
        m3 = self.reg[5] & 8
        if self.modo == 1:
            ordem = ([(2, 1)] if m3 else []) + [(4, 3), (0, 1), (1, 1), (4, 2), (0, 0), (1, 0), (4, 1)] + ([] if m3 else [(2, 1)]) + [(4, 0), (2, 0)]
        elif self.modo == 0:
            ordem = [(4, 3), (0, 1), (1, 1), (4, 2), (0, 0), (1, 0), (4, 1), (2, 1), (3, 1), (4, 0), (2, 0), (3, 0)]
        elif self.modo == 7:
            ordem = [(4, 3), (4, 2), (4, 1), (0, 0), (4, 0)]
        else:
            ordem = [(4, 3), (0, 1), (4, 2), (1, 1), (4, 1), (0, 0), (4, 0), (1, 0)]
        tm = [self.por_linha(0x2C + i, self.reg[0x2C + i]) for i in (0, 1)]
        tmw = [self.reg[0x2E + i] for i in (0, 1)]
        jan = [self.janela(k) for k in range(6)]
        res = []
        for s in (0, 1):
            cor, quem = np.zeros((self.L, 256), int), np.full((self.L, 256), 5)
            for k, pr in reversed(ordem):
                if lay[k] is None:
                    continue
                c, p = lay[k]
                m = (c > 0) & (p == pr) & ((tm[s] >> k & 1) > 0)[:, None]
                if tmw[s] >> k & 1:
                    m &= ~jan[k]
                cor[m], quem[m] = c[m], k
            res.append((cor, quem))
        (a, qa), (b, qb) = res
        if partes:
            return res, jan, lay
        sel, ads = self.por_linha(0x30, self.reg[0x30]), self.por_linha(0x31, self.reg[0x31])
        A = self.cores_linha(a)
        fixa = self.fixa()
        usa_sub = (sel >> 1 & 1 > 0)[:, None]
        B = np.where((usa_sub & (qb < 5))[..., None], self.cores_linha(b), fixa[:, None])
        soma = (ads[:, None] >> qa & 1 > 0) & ~((qa == 4) & (a < 192))
        reg = lambda v: [np.zeros_like(jan[5]), ~jan[5], jan[5], np.ones_like(jan[5])][v]
        corta = reg(int(sel[0]) >> 6 & 3)
        evita = reg(int(sel[0]) >> 4 & 3)
        A = np.where(corta[..., None], 0, A)
        soma &= ~evita
        meio = (ads >> 6 & 1 > 0)[:, None] & ~corta & (~usa_sub | (qb < 5))
        S = np.where((ads >> 7 & 1 > 0)[:, None, None], np.maximum(0, A - B), A + B)
        S = np.minimum(31, np.where(meio[..., None], S >> 1, S))
        R = np.where(soma[..., None], S, A)
        br = self.por_linha(0x00, self.brilho if brilho is None else brilho)
        br = np.where(br & 0x80, 0, br & 15)
        return R * (br + 1 - (br == 0))[:, None, None] // 16 if br.min() < 15 else R

    def cores_linha(self, c):
        return self.rgb[c]

    def fixa(self):
        out, v = np.zeros((self.L, 3), int), list(self.cor_fixa)
        w = self.linha.get(0x32)
        for y in range(self.L):
            for z in (w[y] if w else []):
                for c in range(3):
                    if z >> (5 + c) & 1:
                        v[c] = z & 31
            out[y] = v
        return out

    def confere(self, foto):
        """Monta a tela e acha o brilho pela foto do emulador. Devolve (imagem, brilho, fracao de pontos diferentes)."""
        f = np.asarray(foto.convert("RGB")).astype(int)[:self.L] >> 3
        if not f.max():
            return f, 0, 0.
        corte = self.L if f[211:].any() else 211
        g, fim = self.imagem(15), None
        for b in [15, *range(1, 15)]:
            r = g * b // 15
            r = np.where((np.arange(self.L) < corte)[:, None, None], r, 0)
            d = (np.abs(r - f).max(-1) > 2).mean()
            if fim is None or d < fim[2]:
                fim = (r, b, d)
            if d < .002:
                break
        return fim

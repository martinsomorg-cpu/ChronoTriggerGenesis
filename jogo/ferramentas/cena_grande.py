"""Cenario com rolagem (Feira e parecidos): as duas camadas da cena, com a luz ou sombra da camada 3 ja somada, viram pecas e cores do Mega Drive.
A regra da mistura vem do cabecalho do mapa: byte 4 = camadas na tela (nibble baixo) e na mistura (alto); byte 5 = conta (bit 6: media, bit 7: subtrai, bits 0 e 1: em quais camadas)."""
import functools
import pickle
from pathlib import Path

import numpy as np
import remendos
from roteiros import cor_do_roteiro
from types import SimpleNamespace
from rom import CENAS, DESCRITORES, GRAFICOS, ROM, SAIDAS, Cena, Roteiro, descomprime, ponteiro, rgb5, telas_do_roteiro, tiles


VIDA = 40.                                                  # quanto vale o movimento das cores vivas contra a cor certa parada


@functools.lru_cache(None)
def herda(ts):
    """Conjunto que tem registro de animacao e nao tem os desenhos (255): no SNES valem os que a cena de antes deixou na memoria (janela da 176, 446 e 447, no castelo). Os pacotes
    mais comuns entre as cenas que levam a uma deste conjunto, pelas saidas do mapa e pelos comandos DC a E1."""
    w = lambda a: ROM[a] | ROM[a + 1] << 8; conta = {}
    for n in range(496):
        d = {w((SAIDAS & 0xFF0000) + q + 3) & 0x1FF for q in range(w(SAIDAS + 2 * n), w(SAIDAS + 2 * n + 2), 7)}
        try: d |= {(c[1] | c[2] << 8) & 0x1FF for c in Roteiro(n).cmd.values() if 0xDC <= c[0] <= 0xE1}
        except Exception: pass
        k = bytes(ROM[DESCRITORES + ROM[CENAS + n * 14 + 1] * 8:][6:8]); conta[k] = conta.get(k, 0) + (k[0] != 255 and ROM[CENAS + n * 14 + 1] != 255) * sum(ROM[CENAS + x * 14 + 1] == ts for x in d if x < 496)
    k = max(conta, key=conta.get); return k if conta[k] else b"\xff\xff"                                      # ninguem leva a ele: nada a herdar


def animacoes(ts):
    """Desenhos do cenario que se mexem (FD:DE98 e FD:E022): por registro, o primeiro desenho, os 8 passos, qual dos quadros aparece em cada um dos 8 lugares do ciclo e os quadros
    (4 desenhos cada). Cada registro anda sozinho: de 4 em 4 quadros da TV mostra o quadro (soma >> 9) & 7 e acrescenta a soma o passo dele. Tabela em FDF290; os quadros vem dos
    pacotes 7 e 8 do conjunto. O conjunto 255 (cena sem cenario proprio) nao tem animacao."""
    if ts == 255: return []
    w = lambda a: ROM[a] | ROM[a + 1] << 8
    p, desc, out, mem = 0x3DF310 + w(0x3DF290 + 2 * (ts & 63)), ROM[DESCRITORES + ts * 8:][:8], [], bytearray(0x2080)
    for b, k in zip((0, 0x1000), desc[6:8] if desc[6] != 255 else herda(ts)):
        if k != 255: d = descomprime(ponteiro(GRAFICOS, k))[:0x2000 - b]; mem[b:b + len(d)] = d
    for num in range(12):
        if ROM[p] & 0x80: p += 1; continue                  # registro sem uso
        m = ROM[p] if ROM[p] in (2, 4) else 8; end = [w(p + 3 + m + 2 * (i % m)) - 0x6000 for i in range(8)]; so = list(dict.fromkeys(end))
        out.append(SimpleNamespace(num=num, t=(w(p + 1) - 0x1000) // 16, passos=[ROM[p + 3 + i % m] * 4 for i in range(8)], qual=[so.index(e) for e in end], quadros=[tiles(bytes(mem[e:][:128]).ljust(128, b"\0"), 4) for e in so]))
        p += 3 + 3 * m
    return out


def amostra(r):                                             # os 4 quadros que representam o ciclo na escolha das cores
    return [r.quadros[r.qual[i]] for i in ((0, 2, 4, 6) if len(r.quadros) > 4 else (0, 1, 2, 3))]


def modos(z):
    """Como a camada 3 entra na camada 1 e na 2: 0 = nao entra, 1 = somada a cor (luz ou sombra), 2 = aparece onde a camada e vazia (o fundo comum, so na 2)."""
    (telas, conta), tem = video(z), len(z.camada) > 2 and not z.pesos and not z.pesos2
    soma = tem and bool(telas >> 4 & 4 or telas & 4 and conta & 4); fundo = tem and bool(telas & 4 and not conta & 4 and not telas >> 4 & 4)
    return [1 if soma and (telas >> 4 & 4 and conta >> k & 1 or telas & 4 and conta & 4 and telas >> 4 >> k & 1) else 2 if fundo and k == 1 else 0 for k in (0, 1)]


# Cores do cenario que mudam sozinhas (FD:E292 e FD:E39C). Cada registro da paleta da cena troca, de 'cada' em 'cada' quadros, um pedaco das 128 cores: tipos 1 e 8 copiam da ROM, 2 e 3 giram.
# Uma cor viva tem um codigo proprio (VIVO + numero em VIVAS): o compasso (cada, estados) e a cor em cada estado. Quem nao muda usa o codigo de sempre (1 + RGB de 15 bits).
VIVO, VIVAS, _VIVA = 40000, [], {}
def cores_vivas(z, pal):
    """{cor da cena (0 a 127): (compasso, [estado, 3])}. O registro que o roteiro para (escreve 0 em 7E:0520 + 12 x registro) tem compasso so dele; z.para: {comando: compasso}."""
    w, r = lambda a: ROM[a] | ROM[a + 1] << 8, {}; z.para = {}
    param = {(i[1] | i[2] << 8) - 0x520: bytes(i) for i in Roteiro(z.roteiro).cmd.values() if i[0] == 0x4A and i[3] == 0x7E and 0x520 <= i[1] | i[2] << 8 < 0x5B0 and not i[4]}
    if pal >= 88: return r
    p = 0x3DFA77 + w(0x3DF9C7 + 2 * pal)
    for reg in range(6):
        t, u = ROM[p] >> 4, ROM[p] & 15
        if t == 0: p += 1; continue
        de, n, cada = ROM[p + 1:p + 4]
        if t in (1, 8):
            onde, seq = 0x360000 + w(p + 4), range(u + 1); p += 7
            if t == 8: seq = ROM[p:p + u + 1]; p += u + 1
            est = np.stack([rgb5(np.frombuffer(ROM[onde + q * n * 2:][:n * 2], "<u2")) for q in seq])
        elif t in (2, 3):                                   # giram n + 1 cores: no 2 cada uma recebe a de cima, no 3 a de baixo
            p += 4; b = z.cor[de:de + n + 1]; est = np.stack([np.roll(b, -k if t == 2 else k, 0) for k in range(len(b))])
        else: raise ValueError(f"cor animada do tipo {t} no cenario: ainda nao feita")
        ch = (cada, len(est)) + ((z.roteiro, reg) if 12 * reg in param else ())
        if len(ch) > 2: z.para[param[12 * reg]] = ch
        for k in range(est.shape[1]):
            if de + k < 128 and (est[:, k] != est[:1, k]).any(): r[de + k] = (ch, est[:, k].astype(int))
    return r


def facho(c):
    """A cena pinta so um pedaco da tela com a cor do F1 (janela de cor: FE, facho de quatro pontos; FF 97, circulo)? O motor desenha com sprites: precisa de 64 lugares e da ultima cor da paleta 1."""
    if c.n in (151, 308): return True      # o disco do FF 90
    if getattr(c.z, 'luz', None) is not None: return True
    return any(i[0] == 0xFE or i[0] == 0xFF and i[1] in (0x97, 0x99, 0x9A) for i in Roteiro(c.z.roteiro).cmd.values())


def tintas(z):
    """Os comandos do roteiro que escurecem ou clareiam cores aos poucos (2E 4x e 5x, C0:4A4E): [bytes]"""
    return list(dict.fromkeys(bytes(i) for _, i in sorted(Roteiro(z.roteiro).cmd.items()) if i[0] == 0x2E and i[1] >> 4 in (4, 5)))


def so_um_lado(z):
    """Algum deles muda so o cenario (cores 0 a 127) ou so a gente (128 a 255)? Entao o cenario nao pode usar as paletas da gente: ficaria aceso no escuro."""
    return any(quem_tinta(i) != 3 * (i[2] < 0x80) for i in tintas(z))


def quem_tinta(i): return int(i[2] <= 0x80 and i[2] + i[3] > 0x8E) | int(i[2] <= 0xD0 and i[2] + i[3] > 0xDE) << 1      # 1: a gente da cena (paletas 0 a 4 de personagem); 2: o grupo (5 a 7) [CERTO na 475, 85 e 21]


def muda_na_tinta(c, de, n, u):
    """Quanto de cada cor 'u' do cenario (codigos) o comando muda: de 0 (nada) a 1 (toda). Cor de mistura conta pelas partes dela."""
    F = {}; dentro = lambda k: de <= k < de + n
    for (modo, pal, pal3), t in c.z._rec.items():
        for y in range(4):
            for x in range(16):
                q = ([pal * 16 + x] if x else []) + ([pal3 * 4 + y] if y and modo and (x or modo == 2) and not c.z.pesos else [])
                if t[y, x] and q: F.setdefault(int(t[y, x]), []).append(sum(map(dentro, q)) / len(q))
    if any(int(k) not in F for k in u):                     # cores que so existem na mistura de duas camadas (422, 395): refaz a conta do video com as cores do comando em preto e ve quanto cada uma perde
        import copy
        z = copy.copy(c.z); z.cor = z.cor.copy(); z.cor[de:de + n] = 0; z.vivas = {k: v for k, v in z.vivas.items() if not dentro(k)}; antes, depois = composta(c.z), composta(z); luz_ = lambda x: rgb_de(x).sum(-1)
        for k in (0, 2):
            v, x = np.unique(antes[k], return_inverse=True); q = np.bincount(x.reshape(-1), luz_(depois[k]).reshape(-1)) / np.bincount(x.reshape(-1))
            for i, r in zip(v, q):
                if i and int(i) not in F: F[int(i)] = [1 - min(1, r / max(1, int(luz_(i))))]
    return np.array([np.mean(F[int(k)]) if int(k) in F else float(de == 0) for k in u])


def mascara_tinta(c, de, n):
    """Quais das 32 cores do cenario no Mega Drive representam as cores 'de' a 'de' + n - 1 do SNES: (bits das que mudam, bits das usadas). Cor de mistura conta pelas partes dela."""
    uso, u = c.uso; f = muda_na_tinta(c, de, n, u); tot = uso.sum(1); b = lambda v: sum(1 << i for i in np.nonzero(v)[0].tolist())
    return b((tot > 0) & (uso @ f >= tot / 2)), b(tot > 0)


def teto(c): return 640 - 64 * facho(c)                    # primeiro lugar da memoria de video que os desenhos do cenario nao podem usar


teto_ = teto; teto = lambda c: 544 if getattr(c.z, 'luz', None) is not None else teto_(c)
def estados_cor(z):
    """As cores que o roteiro troca de uma vez (roteiros.cor_do_roteiro): estado 0 = as da entrada, os outros = as de cada comando. Comandos que mexem nas mesmas cores formam um compasso so.
    Devolve ({cor: (chave, [estado, 3])}, {comando: (chave, estado)})."""
    L = list(dict.fromkeys(bytes(i) for _, i in sorted(Roteiro(z.roteiro).cmd.items()) if cor_do_roteiro(i))); G, r, q = [], {}, {}; z.fundo_cor = {}
    from rom import abertura
    for _, i in abertura(Roteiro(z.roteiro)):                 # o que ele troca ao abrir a cena, sem condicao nem espera antes (rom.abertura), ninguem ve mudar: ja e a cor da entrada (o vulto do Lavos nas 346 a 350 e 456 a 459, o ceu da 494)
        i = bytes(i)
        if i not in L or cor_do_roteiro(i)[0] == 0: continue      # a cor 0 e o fundo da tela: nao mora em paleta nenhuma, quem a poe e o comando (o ceu da 493)
        c, v = cor_do_roteiro(i); m = {c + k: x for k, x in enumerate(v) if (c + k) % 16 and c + k < 128}
        if any(set(range(d, d + len(w))) & set(m) for j in L if j != i for d, w in [cor_do_roteiro(j)]): continue
        L.remove(i); z.cor = z.cor.copy()
        for k, x in m.items(): z.cor[k] = rgb5(np.array([x], "<u2"))[0]
    for i in L:
        c, v = cor_do_roteiro(i); m = {c + k: x for k, x in enumerate(v) if (c + k) % 16 and c + k < 128}; n = [(i, m)]
        for g in [g for g in G if any(set(o) & set(m) for _, o in g)]: G.remove(g); n = g + n
        G.append(n)
    for j, g in enumerate(G):
        ch = (0, len(g) + 1, z.roteiro, j)
        for k in {k for _, m in g for k in m}: r[k] = ch, np.stack([z.cor[k]] + [rgb5(np.array([m[k]], "<u2"))[0] if k in m else z.cor[k] for _, m in g]).astype(int)
        for e, (i, _) in enumerate(g): q[i] = ch, e + 1
        f = [cor_do_roteiro(i) for i, _ in g]
        if any(c == 0 for c, _ in f): z.fundo_cor[ch] = [0] + [v[0] if c == 0 else 0 for c, v in f]         # a cor 0: o que se ve onde nao ha desenho nenhum
    return r, q


def perto_md(c):                                            # a cor do Mega Drive mais perto de uma cor de 15 bits
    from cores import LAB_MD, lab
    return ((lab(np.array([[c & 31, c >> 5 & 31, c >> 10 & 31]]) / 31) - LAB_MD) ** 2).sum(-1).argmin()


def codigo(chave, cores):                                   # cores [estado, 3] -> codigo
    c = np.asarray(cores, int); e = c[:, 0] | c[:, 1] << 5 | c[:, 2] << 10
    if chave is None or (e == e[0]).all(): return 1 + int(e[0])
    k = (chave, tuple(e.tolist()))
    if k not in _VIVA: _VIVA[k] = len(VIVAS); VIVAS.append((chave, c))
    return VIVO + _VIVA[k]


def rgb_de(cod):                                            # codigos -> cor de 5 bits (a do primeiro estado, nas vivas)
    v = np.asarray(cod, int); t = np.zeros((VIVO + len(VIVAS) + 1, 3), int); x = np.arange(32768); t[1:32769] = np.stack([x & 31, x >> 5 & 31, x >> 10 & 31], -1)
    for i, (_, c) in enumerate(VIVAS): t[VIVO + i] = c[0]
    return t[v]


def cores_receita(z, modo, pal, pal3):
    """A tabela de uma receita antes das cores do Mega Drive: [ponto da camada 3 (0 a 3), ponto do desenho (0 a 15)] -> codigo da cor (0 = transparente)."""
    if not hasattr(z, "_rec"): z._rec = {}
    ch = (modo, pal, pal3 if modo or z.pesos else 0)
    if ch in z._rec: return z._rec[ch]
    if len(getattr(z, "escuro", ())): r = np.array([codigo(*z.vivak[pal3][i]) if i in z.vivak[pal3] else codigo(None, z.cork[pal3][i][None]) if i & 15 else 0 for i in range(pal * 16, pal * 16 + 16)]); z._rec[ch] = np.repeat(np.where(np.isin(r, z.escuro), 0, r)[None], 4, 0); return z._rec[ch]
    if z.pesos:                                             # sem camada 3 na conta; pal3 = a camada do desenho
        r = np.array([codigo(*z.vivak[pal3][i]) if i in z.vivak[pal3] else codigo(None, z.cork[pal3][i][None]) if i & 15 else z.vazio * pal3 for i in range(pal * 16, pal * 16 + 16)]); z._rec[ch] = np.repeat(r[None], 4, 0); return z._rec[ch]
    c = np.repeat(z.cor[pal * 16:pal * 16 + 16][None].astype(int), 4, 0); vale = np.repeat((np.arange(16) > 0)[None], 4, 0)
    def mistura_(c, s): return np.minimum(31, np.clip(c - s if z.cabecalho[5] & 128 else c + s, 0, 62) >> (1 if z.cabecalho[5] & 64 else 0))
    if modo:
        s = z.cor[pal3 * 4:pal3 * 4 + 4].astype(int)
        if modo == 1: c[1:] = mistura_(c, s[:, None])[1:]
        else: c[1:, 0] = s[1:]; vale[1:, 0] = True
    r = np.where(vale, 1 + (c[..., 0] | c[..., 1] << 5 | c[..., 2] << 10), 0)
    for y in range(4):
        for x in range(16):
            a = z.vivas.get(pal * 16 + x) if x else None; b = z.vivas.get(pal3 * 4 + y) if y and modo and (x or modo == 2) else None
            if not vale[y, x] or not (a or b) or modo == 2 and x and not a: continue
            if modo == 2 and not x: r[y, x] = codigo(*b); continue
            if not modo or modo == 2 or not y: r[y, x] = codigo(*a); continue
            ca, cb = a[1] if a else z.cor[pal * 16 + x][None].astype(int), b[1] if b else z.cor[pal3 * 4 + y][None].astype(int)
            if a and b and a[0] != b[0]: cb = cb[:1]        # dois compassos na mesma mistura: vale o da camada de cima
            r[y, x] = codigo((a or b)[0], mistura_(ca, cb))
    z._rec[ch] = r; return r


ORDEM = ((2, 0), (1, 0), (0, 0), (1, 1), (0, 1), (2, 1))      # de tras para a frente: (camada, prioridade); a 3 com prioridade passa na frente de tudo


def empurroes(z):
    """As camadas que cada E6 do roteiro empurra (bits: 1, 2 e 4), so os que empurram de verdade."""
    from rom import Roteiro
    return {i[3] & 7 for i in Roteiro(z.roteiro).cmd.values() if i[0] == 0xE6 and i[1] | i[2]}


def soltas(z):
    """Camadas que nao andam presas a camera: {camada: (segue: 1 = a camera, 2 = metade dela, 0 = nada, passo X, passo Y por quadro, em 1/16 de ponto)}
    [CERTO: cabecalho do mapa, LocLoad_UnkA33B, C0:A33B; a conta de cada quadro em C0:8F00]"""
    h, r = z.cabecalho, {}; passo = lambda q: (0 if not q & 7 else 1 << (q & 7) - 1) * (-1 if q & 8 else 1)
    for k, preso, b in ((1, 0 if h[1] & 0x10 else 2 if h[1] & 0x40 else 1, h[2]), (2, 0 if h[1] & 0x20 else 1, h[3])):
        if k < len(z.camada) and (preso != 1 or b): r[k] = (preso, passo(b & 15), passo(b >> 4))
    ve = {k for k in range(len(z.camada)) if (h[4] | h[4] >> 4) >> k & 1}
    for m in empurroes(z):                                  # E6 em so uma parte das camadas que aparecem: a que fica sozinha, empurrada ou parada, tambem anda por conta propria
        p = {k for k in ve if m >> k & 1}
        for q in (p, ve - p):
            if p and p != ve and len(q) == 1 and 0 not in q: r.setdefault(*q, (1, 0, 0)); break
    return r


def video(z):
    """(telas, conta) do cabecalho, ja sem a camada que saiu do desenho do mapa (acerta_camadas)."""
    telas, conta = z.cabecalho[4], z.cabecalho[5]
    for k in getattr(z, "sai", ()): telas &= ~(0x11 << k)
    return telas, 0 if getattr(z, "pesos", None) else conta


_CHEGA = {}
def camera_unica(z, n, lim, cm):
    """(coluna, linha) em blocos da camera, se ela nunca sai do lugar: a sala tem uma tela, ou o jogador nao anda (E3 00) e todos os roteiros que trazem a esta cena entram pelo mesmo ponto."""
    if any(m & 1 for m in empurroes(z)) or any(i[0] == 0xE7 for i in cm): return None
    if lim[2] - lim[0] <= 15 and lim[3] - lim[1] <= 14: return lim[0], lim[1]
    if not any(i[0] == 0xE3 and not i[1] for i in cm) or any(i[0] == 0xE3 and i[1] for i in cm): return None
    if not _CHEGA:
        for q in range(512):
            try: r = Roteiro(int.from_bytes(ROM[CENAS + q * 14 + 8:][:2], "little") & 0x1FF)
            except Exception: continue
            for i in r.cmd.values():
                if 0xDC <= i[0] <= 0xE1: _CHEGA.setdefault((i[1] | i[2] << 8) & 511, set()).add((i[3], i[4]))
    c = {(lim[0] if x <= lim[0] + 8 else lim[2] - 15 if x > lim[2] - 8 else x - 8, lim[1] if y <= lim[1] + 8 else lim[3] - 13 if y > lim[3] - 6 else y - 8) for x, y in _CHEGA.get(n, ())}      # C0:7506 e 7553
    return c.pop() if len(c) == 1 else None


def vista_do_bloco(z, k, b):
    """O desenho (16 x 16) do bloco b na camada k."""
    m = z.camada[k]; y, x = np.argwhere(m == b)[0]; return z.pixels(k)[0][y * 16:y * 16 + 16, x * 16:x * 16 + 16]


def acerta_camadas(z, n):
    """As camadas que andam sozinhas, antes de tudo. No SNES a que tem passo proprio ou nao segue a camera vai para a memoria de video uma vez so, do canto do mapa dela (o lugar 0, 0 no canto da
    tela na entrada), com 64 x 32 ou 32 x 64 celulas (C0:78EC e 7CB5). Daqui sai: a que nunca mostra nada (z.sai); a fixa numa sala de uma tela, que vira parte do mapa, no lugar certo; e a 3 que
    anda misturada as outras, que entra pela media das cores dela (z.pesos) porque o Mega Drive nao mistura planos: a conta de cada cor fica exata na media do tempo."""
    z.sai, z.pesos, z.pesos2, S = set(), None, None, soltas(z); h, H14 = z.cabecalho, ROM[CENAS + n * 14:][:14]; z.solta3 = set()
    cm = [bytes(i) for i in Roteiro(z.roteiro).cmd.values()]; lim = (0, 0, z.prop.shape[1] - 1, z.prop.shape[0] - 1) if H14[10] & 128 else tuple(H14[10:14])
    uma = camera_unica(z, n, lim, cm)
    for k in [k for k in S if h[1] & (0x10 << (k - 1)) or h[k + 1]]:
        z.solta3.add(k); m = z.camada[k]; m = z.camada[k] = m[:16, :32] if m.shape[1] > 16 else m[:32]
        parada = S[k][0] == 0 and not h[k + 1] and not any(m_ >> k & 1 for m_ in empurroes(z)) and not any(i[0] in (0x4A, 0x4B) and i[3] == 0x7E and 0x1D37 <= i[1] | i[2] << 8 < 0x1D3B for i in cm)
        if not parada: continue
        v = np.unique(np.tile(z.pixels(k)[0], (2, 2))[1:225, :256])
        if (v == 0).all(): z.sai.add(k)
        elif uma: z.camada[k] = np.roll(m, uma[::-1], (0, 1)); z.presas = getattr(z, "presas", set()) | {k}
    if 2 in S and 2 not in z.sai and 2 not in getattr(z, "presas", ()):
        telas, conta = video(z); x, p = z.pixels(2); q = np.unique(x * 2 + p, return_counts=True)
        entra = telas & 4 and (conta & 4 and telas >> 4 & 3) or telas >> 4 & 4 and conta & telas & 3
        if entra and n == 447: z.pesos = [(0, 0, 1.)]
        if entra and ((x == 0).mean() < .05 or 1 in S or S[2] == (0, 0, 0)):
            w = [(int(a) >> 1, int(a) & 1, b / x.size) for a, b in zip(*q)]
            muito = max(w, key=lambda t: sum(u[2] for u in w if u[0] == t[0]))              # flocos e nuvens esparsas: a cor que fica no ponto quase o tempo todo. A media puxava o chao da neve para o azul (246)
            if sum(u[2] for u in w if u[0] == muito[0]) >= .7: w = [(muito[0], muito[1], 1.)]
            import luz_presa; z.luz = luz_presa.tem(z, w, S[2], conta)
            if conta & telas & 3 and telas >> 4 & 3: z.pesos2 = w                               # a 1 e a 2 tambem se misturam entre si: a media e feita ponto a ponto (composta)
            else: z.pesos = w
        elif S[2] == (0, 0, 0) and 2 in z.solta3:               # presa a tela, com a camera andando: no mapa so entra o que ela mostra na entrada; o resto so apareceria se o roteiro a empurrasse
            m = z.camada[2]; vazio = [int(b) for b in np.unique(m) if not vista_do_bloco(z, 2, int(b)).any()]
            if vazio and ((m[14:] != vazio[0]).any() or (m[:, 16:] != vazio[0]).any()): m[14:] = vazio[0]; m[:, 16:] = vazio[0]; print(f"FALTA cena {n}: a parte da camada 3 que comeca fora da tela (o roteiro a empurra para dentro) nao entra")


def tinge_gente(z):
    """A nevoa (camada 3 com prioridade) passa na frente das pessoas e se mistura com elas: ((peso, cor da nevoa), ...), metade, subtrai; ou None. Quem usa: tingida()."""
    if getattr(z, 'luz', None) is not None: return None
    telas, conta = z.cabecalho[4:6]
    if not z.pesos or not (telas & 4 and conta & 4 and telas >> 4 & 8): return None
    T3 = z.cor[:32].astype(float)
    for v, (_, e) in z.vivas.items():
        if v < 32: T3[v] = e.mean(0)
    L = tuple((round(float(w), 4), tuple(np.round(T3[v], 2).tolist())) for v, p, w in z.pesos if v and p)
    return (L, bool(conta & 64), bool(conta & 128)) if sum(w for w, _ in L) >= .05 else None


def tingida(t, rgb):
    """As cores rgb (0 a 31) de uma pessoa com a nevoa na frente, na media."""
    rgb = np.asarray(rgb, float)
    if t is None: return rgb
    L, metade, tira = t; r = rgb * (1 - sum(w for w, _ in L))
    for w, c in L: x = np.clip((np.array(c) - rgb) if tira else np.array(c) + rgb, 0, 62) / (2 if metade else 1); r = r + w * np.minimum(x, 31)
    return r


def media(z):
    """A cor de cada camada com a 3 na media: z.cork[camada] [128, 3], z.vivak[camada] e z.vazio (o codigo da cor onde nao ha desenho nenhum)."""
    telas, conta = z.cabecalho[4], z.cabecalho[5]; T3 = z.cor[:32].astype(float)
    for v, (_, e) in z.vivas.items():
        if v < 32: T3[v] = e.mean(0)
    def cor(k, c):                                          # c: a cor do desenho da camada k [n, 3], ou None: nada ali
        r = 0.
        for v, p, w in z.pesos:
            def topo(bits):
                tem3, temk = bits >> 2 & 1 and v, c is not None and bits >> k & 1
                return (2, T3[v][None]) if tem3 and (p or not temk) else (k, c) if temk else (5, None)
            q, a = topo(telas & 7); _, b = topo(telas >> 4 & 7); x = np.zeros((1, 3)) if a is None else a
            if conta >> q & 1 and b is not None: x = np.clip((x - b if conta & 128 else x + b), 0, 62) / (2 if conta & 64 else 1); x = np.minimum(x, 31)
            r = r + w * x
        return np.rint(r).astype(int)
    z.cork = [np.vstack([z.cor[:1], cor(k, z.cor[1:128].astype(float))]) for k in (0, 1)]; z.vivak = [{i: (ch, cor(k, e.astype(float))) for i, (ch, e) in z.vivas.items()} for k in (0, 1)]
    x = cor(0, None)[0]; z.vazio = codigo(None, x[None]) if x.any() else 0


def colada(z):
    """A 3 tem vaos (nuvem, sombra de nuvem) e a camada solta e a 2: na media as nuvens sumiriam. Aqui a 3 vai colada na 2, ja misturada pela conta do SNES, e anda com ela.
    Devolve o codigo da cor de cada ponto da camada solta. Na camada 1 a 3 continua entrando pela media."""
    px = z.pixels(1)[0]; x3, p3 = z.pixels(2); H, W = [max(8 * a, b) for a, b in zip(z.solta.celulas.shape, x3.shape)]; hs, ws = z.solta.celulas.shape
    estica = lambda m: np.tile(m, (-(-H // m.shape[0]), -(-W // m.shape[1])))[:hs * 8, :ws * 8]
    a, v3 = estica(px), estica(x3 * 2 + p3); guarda, r = z.pesos, np.zeros((hs * 8, ws * 8), np.int32)
    for vp in np.unique(v3):                                # todas as que existem: z.pesos pode ter so a que domina (o resto saia furado: lua da 176)
        v, p = int(vp) >> 1, int(vp) & 1; z.pesos = [(v, p, 1.)]; media(z); m = v3 == vp; u, x = np.unique(a[m], return_inverse=True)
        r[m] = np.array([codigo(*z.vivak[1][int(i)]) if int(i) in z.vivak[1] else codigo(None, z.cork[1][int(i)][None]) if i else z.vazio for i in u], np.int32)[x.reshape(-1)] if len(u) else 0
    z.pesos = guarda; media(z); return r


def fura(z, ca):
    """A camada 1 tem um fundo liso da mesma cor do fundo da camada solta (176, 446: noite cinza) e a 3, com vaos, passa por cima das duas: na media as nuvens sumiam desse liso, que tapava o plano
    de tras. O liso vira furo e mostra a camada solta com as nuvens dela. So onde, com a camera em qualquer lugar, atras do furo so passa o liso dela: a lua continua tapada como no SNES."""
    p1, p2 = z.pixels(0)[0], z.pixels(1)[0]; H, W = ca.shape; h2, w2 = p2.shape; q = np.bincount(p2.reshape(-1)); liso = int(q.argmax())
    if not liso or q[liso] < .5 * p2.size or liso in z.vivas: return ca
    iguais = [i for i in range(1, 128) if i & 15 and i not in z.vivas and (z.cor[i] == z.cor[liso]).all()]
    m = np.isin(np.tile(p1, (-(-H // p1.shape[0]), -(-W // p1.shape[1])))[:H, :W], iguais) & (ca > 0); outra = p2 != liso

    def faixa(v, tela, tam, folga):                         # onde o ponto v do mapa cai na camada solta, da camera mais adiante a mais atras (tela.c, solta_poe)
        a, b = max(0, v - tela + 1), min(v, max(0, tam - tela)); a = min(a, b)
        return (v - b, v - a) if z.solta.modo == 3 else (v - b + (b >> 1) - folga, v - a + (a >> 1) + 1) if z.solta.modo == 2 else (v - b, v - a) if not z.solta.modo else (v, v)
    lado = np.stack([outra[:, np.arange(a, b + 1) % w2].any(1) for a, b in (faixa(x, 256, W, 16) for x in range(W))], 1)
    tudo = np.stack([lado[np.arange(a, b + 1) % h2].any(0) for a, b in (faixa(y, 224, H, 9) for y in range(H))]); return np.where(m & ~tudo, 0, ca)


def escuras(z): return np.unique([codigo(None, z.cork[k][i][None]) for k in (0, 1) for i in range(1, 128) if i & 15 and i not in z.vivas and z.cor[i].max() <= 2])
def nevoa(z):
    px, pr = z.pixels(2); u, i = np.unique(px * 2 + pr, return_inverse=True); q = np.bincount(np.concatenate([z.pixels(k)[0].reshape(-1) for k in (0, 1)]), minlength=128); e = max((j for j in range(1, 128) if j & 15 and z.cor[j].max() <= 2), key=lambda j: q[j]); g, r = z.pesos, []
    for v in u: z.pesos = [(int(v) >> 1, int(v) & 1, 1.)]; media(z); r.append(codigo(None, z.cork[0][e][None]) if z.cork[0][e].max() > 2 else 0)
    z.pesos = g; media(z); return np.array(r, np.int32)[i.reshape(px.shape)]
def camada_solta(z, n):
    """A camada que vai sozinha no plano de tras, com rolagem propria: a que anda sozinha, aparece e nao entra em conta nenhuma. As outras que andam sozinhas ficam em z.paradas:
    ainda saem paradas (claroes, nuvens com vaos)."""
    acerta_camadas(z, n); S = {k: v for k, v in soltas(z).items() if k not in z.sai and k not in getattr(z, "presas", ())}; z.paradas, boa = [], None
    if z.pesos and 2 in S:                                  # neve: os flocos sao pecas do motor (neve.py, src/neve.c); no plano de tras ela entraria duas vezes
        from neve import flocos
        if len(S) == 1 and flocos(n): return None
    if z.pesos and 2 in S and 1 not in S: return SimpleNamespace(k=2, modo=3 if S[2][0] == 1 and 2 in z.solta3 else S[2][0], px=S[2][1], py=S[2][2], celulas=z.celulas(2))
    if z.pesos or z.pesos2: S.pop(2)
    if not S: return None
    h, w = z.prop.shape[0] * 16, z.prop.shape[1] * 16; telas, conta = video(z)
    if z.pesos: telas = telas & ~0x44 | (telas >> 4 & 3 if not telas & 3 else 0)        # so a 3 estava na tela principal: o que se ve por baixo dela e a tela de baixo
    cam = [[np.tile(m, (-(-h // m.shape[0]), -(-w // m.shape[1])))[:h, :w] for m in z.pixels(k)] for k in range(len(z.camada))]
    def quem(bits):
        q = np.full((h, w), 5)
        for k, p in ORDEM:
            if k < len(cam) and bits >> k & 1: q[(cam[k][0] > 0) & (cam[k][1] == p)] = k
        return q
    a, b = quem(telas & 7), quem(telas >> 4 & 7); faz = (conta >> a & 1) > 0
    for k in S:
        frente, somada, mista = (a == k).mean(), (faz & (b == k)).mean(), ((a == k) & faz & (b != 5)).mean(); altos, largos = z.celulas(k).shape
        if frente < .01 and somada < .01: continue          # nunca aparece
        if boa is None and frente >= .01 and somada < .01 and mista < .02 and largos <= 64 and altos in (32, 64, 96, 128): boa = SimpleNamespace(k=k, modo=3 if S[k][0] == 1 and k in z.solta3 else S[k][0], px=S[k][1], py=S[k][2], celulas=z.celulas(k))
        else: z.paradas.append(k)
    return boa


def composta(z):
    """O codigo da cor de cada ponto das camadas 1 e 2 (0 = transparente), a prioridade de cada um e onde a camada 2 tem desenho. E a regra inteira do video do SNES (modo 1): a camada da
    frente na tela principal, a da frente na tela de baixo, e a conta entre as duas (soma ou subtrai, metade) so nas camadas que o cabecalho manda.
    [CERTO: provada pela outra revisao contra fotos do SNES,]"""
    h, w = z.prop.shape[0] * 16, z.prop.shape[1] * 16
    estica = lambda m: np.tile(m, (-(-h // m.shape[0]), -(-w // m.shape[1])))[:h, :w]
    cam = [[estica(m) for m in z.pixels(k)] for k in range(len(z.camada))]; telas, conta = video(z)
    if z.solta and z.solta.k == 1 and len(cam) > 2 and not telas >> 4 & 4: cam[2][0] = np.where(cam[2][1] == 0, 0, cam[2][0])       # a 3 sem prioridade fica atras da 2, que foi para o plano de tras
    if z.pesos: telas = telas & ~0x44 | (telas >> 4 & 3 if not telas & 3 else 0)
    if z.solta: telas &= ~(0x11 << z.solta.k)
    if z.pesos: telas &= 7                                  # com a 3 na media nao sobra conta: cada camada ja tem as cores prontas

    def tela(bits):                                         # o numero da cor que aparece em cada ponto e de que camada ela e (5 = nenhuma)
        i, q = np.zeros((h, w), np.int64), np.full((h, w), 5, np.int64)
        for k, p in ORDEM:
            if k < len(cam) and bits >> k & 1: m = (cam[k][0] > 0) & (cam[k][1] == p); i[m] = cam[k][0][m]; q[m] = k
        return i, q
    sub, qs = tela(telas >> 4 & 7)

    def cor(i, j, embaixo, k=0):                            # a cor i da tela principal (da camada k) com a j da de baixo (None = sem conta) -> codigo
        if z.pesos: return codigo(*z.vivak[k][i]) if i in z.vivak[k] else codigo(None, z.cork[k][i][None]) if i else 0
        a = z.vivas.get(i) if i else None; b = z.vivas.get(j) if j else None; ca = a[1] if a else z.cor[i][None].astype(int) if i else np.zeros((1, 3), int)
        if j is None: return codigo((a or (None,))[0], ca) if i else 0
        cb = b[1] if b else z.cor[j][None].astype(int) if embaixo else np.zeros((1, 3), int)
        if a and b and a[0] != b[0]: cb = cb[:1]            # dois compassos na mesma mistura: vale o da camada de cima
        x = np.clip(ca - cb if conta & 128 else ca + cb, 0, 62); x = np.minimum(31, x >> 1 if conta & 64 and embaixo else x)
        return codigo((a or b or (None,))[0], x) if i or x.any() else 0

    def final(bits):                                        # o que sai na TV quando estas camadas estao na tela principal
        i, q = tela(bits); faz = conta >> q & 1; u, x = np.unique(i | np.where(faz, sub << 8 | (qs != 5) << 16 | 1 << 17, 0) | (q & 1) << 18, return_inverse=True)
        return np.array([cor(int(v & 255), int(v >> 8 & 255) if v >> 17 & 1 else None, bool(v >> 16 & 1), int(v >> 18)) for v in u])[x.reshape(i.shape)], q
    if z.pesos2:                                            # a conta inteira com cada cor da camada 3, e a media
        soma, tr3 = 0., None
        for v, p, peso in z.pesos2:
            cam[2] = [np.full((h, w), v), np.full((h, w), p)]; sub, qs = tela(telas >> 4 & 7); L = [final(telas & 7)[0], final(telas & 6)[0]]; soma = soma + peso * np.stack([rgb_de(x) for x in L]); tr3 = (np.stack(L) == 0) if tr3 is None else tr3 & (np.stack(L) == 0)
        x = np.rint(soma).astype(int); x = np.where(tr3, 0, 1 + (x[..., 0] | x[..., 1] << 5 | x[..., 2] << 10)); L1 = (cam[0][0] > 0) & bool(telas & 1); z.fundo3 = False
        return [np.where(L1, x[0], 0), cam[0][1], x[1] if telas & 1 else x[0], cam[1][1], (cam[1][0] > 0) & bool(telas & 2)]
    main = telas & 7; a, qa = final(main); b, qb = final(main & ~1); so1, _ = final(main & ~2); dois = cam[1][0] > 0
    L1 = (cam[0][0] > 0) & bool(main & 1)                   # camada 1 so na tela de baixo (394): entra pela soma, tudo vai no plano de tras
    z.fundo3 = bool(((qb == 2) & ~L1).any())
    return [np.where(L1, np.where(qa == 2, a, so1), 0), cam[0][1], b, cam[1][1], dois & bool(main & 2)]


def receita(z, vira, sel, w):
    """De onde vem cada celula: [plano A e B do Mega Drive, celula] -> desenho do SNES | paleta << 10 | espelhos << 14 | camada << 16 | (celula da camada 3 + 1, sem prioridade) << 20."""
    h = z.prop.shape[0] * 2; m = [np.tile(z.celulas(k), (-(-h // (2 * z.camada[k].shape[0])), -(-w // (2 * z.camada[k].shape[1]))))[:h, :w].astype(np.int64) for k in range(len(z.camada))]
    mo = modos(z); mo[1] = 0 if mo[1] == 2 and not z.fundo3 else mo[1]; z.modos = mo; r = []
    for k in (0, 1):
        q = m[k]; x = q & 0x3FF | (q >> 10 & 7) << 10 | (q >> 14 & 3) << 14 | k << 16
        if mo[k]: l = m[2]; x = x | ((l & 0x1FFF | (l >> 14 & 3) << 13) + 1) << 20
        r.append(x[sel].reshape(-1))
    return np.where(vira[None], np.stack(r[::-1]), np.stack(r))


def celulas(n, copias=(), baus=(), funde=False):
    """Pares (frente, fundo) de celulas 8x8 em numeros de cor (0 = transparente), em 4 quadros de animacao: so a parte por onde a camera passa (limites no fim do cabecalho da cena).
    Embaixo dela vai a folha: os blocos que nao estao no mapa de sempre e aparecem quando o roteiro copia um pedaco do mapa (copias; ver remendos.py) ou quando um bau ou uma
    porta abre (baus: blocos (x, y); o bloco FE vira FF na camada 1, como o SNES faz em C0:16F0)."""
    z, h14 = Cena(n), ROM[CENAS + n * 14:][:14]; esq, dire, topo, fim = h14[10], h14[12], h14[11], h14[13]
    if not esq & 128 and (fim >= z.prop.shape[0] or dire >= z.prop.shape[1]):      # a camera vai alem do mapa: no SNES ele se repete (26 cenas)
        v = (-(-(fim + 1) // z.prop.shape[0]), -(-(dire + 1) // z.prop.shape[1])); z.solta = camada_solta(z, n); H, W = [a * b for a, b in zip(v, z.prop.shape)]
        z.camada = [np.tile(m, (-(-H // m.shape[0]), -(-W // m.shape[1])))[:H, :W] for m in z.camada[:2]] + list(z.camada[2:]); z.prop = np.tile(z.prop, v + (1,))
    else: z.solta = camada_solta(z, n)
    z.volta = any(m & 1 for m in empurroes(z)) or bool(esq & 128)      # sem limite de camera (128) ela passa da beirada quando a pessoa chega perto (76 a 78) e o mapa se repete; o roteiro leva a camera para onde quiser, e fora do mapa ele se repete: vai o mapa inteiro
    lim = (0, z.prop.shape[1] - 1, 0, z.prop.shape[0] - 1) if esq & 128 else (esq, dire, topo, fim)      # os da camera, que valem mesmo quando o roteiro pode empurrar para fora deles
    if esq & 128 or z.volta: esq, topo, dire, fim = 0, 0, z.prop.shape[1] - 1, z.prop.shape[0] - 1        # 128 = sem limite de camera: o mapa inteiro (a 464, Fim dos Tempos, e mais umas 100 cenas)
    if topo >= z.prop.shape[0]: raise ValueError(f"cena {n}: a parte visivel ({topo} a {fim}) fica fora do mapa da camada 1, de {z.prop.shape[0]} blocos (caso ainda nao feito)")
    cam0, prop0 = z.camada, z.prop; H, W = prop0.shape[:2]; fim_v = min(fim + 1, H); folha = {}
    areas, partes, M, vistas = remendos.areas(z, copias) if len(copias) else ([], [], remendos.inteiras(z), [])
    na_folha = lambda t: folha.setdefault(tuple(int(v) for v in t), len(folha))
    for s in areas:                                         # em cada estado, o bloco da folha de cada lugar (-1: nao e da area; -2: fora da parte que aparece, so o chao vale)
        ys = np.arange(s.y, s.y + s.h)[:, None]; v = s.meu & (ys >= topo) & (ys < fim_v)
        s.folha = [np.array([[na_folha(e[:3, y, x]) if v[y, x] else -2 if s.meu[y, x] and not s.deposito else -1 for x in range(s.w)] for y in range(s.h)]) for e in s.estados[1:]]
    baus = tuple(baus); bau_folha = [na_folha((M[0, y, x] + 1, M[1, y, x], M[2, y, x])) if topo <= y < fim_v else -1 for x, y in baus]
    nl = -(-len(folha) // W); q = np.array(list(folha) + [next(iter(folha), (0, 0, 0))] * (nl * W - len(folha)), int).reshape(nl, W, 3)
    z.camada = [np.vstack([M[k], q[..., k]]) for k in range(len(cam0))]; z.prop = np.vstack([prop0, np.zeros((nl,) + prop0.shape[1:], prop0.dtype)]); z.h0 = H * 16
    an = animacoes(h14[1]); base, a4, b4, i4 = z.t12.copy(), [], [], []; z.fundo3 = False; z.vivas = cores_vivas(z, h14[3]); feitas, z.troca_cor = estados_cor(z); z.vivas.update(feitas); z.troca_cor.update({i: (ch, 255) for i, ch in z.para.items()})
    if z.pesos: media(z)
    z.escuro = escuras(z) if z.pesos and z.solta and z.solta.k == 2 else []
    l0, alt, w = topo * 2, (fim_v - topo) * 2, W * 2; sel = np.r_[l0:l0 + alt, H * 2:(H + nl) * 2]; nh = len(sel)
    s4 = []
    corta = lambda m: m.reshape(-1, 8, w, 8)[sel].transpose(0, 2, 1, 3).reshape(nh * w, 64)
    for q in range(4):
        z.t12 = base.copy()
        for r in an: z.t12[r.t - 256:r.t - 252] = amostra(r)[q]
        ca, pa, cb, pb, m2 = composta(z); ca = fura(z, ca) if z.solta and z.pesos and z.solta.k == 1 and not z.solta.px and not z.solta.py and (z.pixels(2)[0] == 0).mean() >= .05 else ca; a, b, pa, pb, m2 = [corta(x) for x in (ca.astype(np.int32), cb.astype(np.int32), pa, pb, m2)]; pa, pb = pa[:, 0], pb[:, 0]
        troca = (pb == 1) & (pa == 0) & m2.any(1); a, b = np.where(troca[:, None], np.where(m2, b, 0), a), np.where(troca[:, None], np.where(a > 0, a, np.where(m2, 0, b)), b)      # no SNES a camada 2 passa na frente da 1: ela vai no plano da frente, e a 1 com o que houver atras vai no de tras
        f = np.where(troca | (pa == 1), 1, 0) | np.where((pa == 1) & (pb == 1), 2, 0)
        v1, v2 = [bool(video(z)[1] >> k_ & 1 and video(z)[0] >> k_ & 1 and video(z)[0] >> 4 & 8) for k_ in (0, 1)]; f = np.where(troca & (not v2) | (pa == 1) & (not v1), 1, 0) | np.where((pa == 1) & (pb == 1) & (not v2), 2, 0)      # vidro e raio de luz que somam com a gente: passam na frente sem esconder ninguem (luz.py clareia a pessoa)
        if not video(z)[0] & 1 and video(z)[0] >> 4 & 1 and not z.solta and not z.pesos:      # a camada 1 so na tela de baixo, junto com a gente (57, 87, 129, 130, 132, 151 e 392 a 395): ela mora no plano de tras, e e ele que passa na frente. Sem esta condicao, o resto do jogo perdia quem cobre a gente (27/12/2026)
            q1, q2 = [corta(np.tile(z.pixels(k_)[0], (-(-ca.shape[0] // z.pixels(k_)[0].shape[0]), -(-ca.shape[1] // z.pixels(k_)[0].shape[1])))[:ca.shape[0], :ca.shape[1]] > 0).any(1) for k_ in (0, 1)]; f = np.where((pa == 1) & q1 | (pb == 1) & q2 & (not video(z)[0] & 2), 2, 0)
        if z.solta:                                         # o plano de tras fica so para a camada solta: o resto vai todo misturado no da frente
            f = np.where((f & 1 > 0) & (a > 0).any(1) | (f & 2 > 0) & (b > 0).any(1), 1, 0); so_b = ~(a > 0).any(1); a = np.where(a > 0, a, b); b = np.zeros_like(b)
            a = np.where(np.isin(a, z.escuro), 0, a) if len(z.escuro) else a
            px = z.pixels(z.solta.k)[0]; u, x = np.unique(px, return_inverse=True); hs, ws = z.solta.celulas.shape
            vv, cc = (z.vivak[z.solta.k], z.cork[z.solta.k]) if z.pesos and z.solta.k < 2 else (z.vivas, z.cor)
            cor = np.array([codigo(*vv[int(v)]) if int(v) in vv else codigo(None, cc[int(v)][None]) if v else z.vazio if z.pesos else 0 for v in u], np.int32)[x.reshape(px.shape)]
            if not z.pesos and z.solta.k == 1 and len(z.camada) > 2 and video(z)[0] & 4 and (c3 := np.unique(z.pixels(2)[0])).size == 1 and c3[0]: cor = np.where(cor > 0, cor, codigo(None, z.cor[int(c3[0])][None]))      # a 3 lisa atras dela (o ceu lilas)
            if z.pesos and z.solta.k == 1 and (z.pixels(2)[0] == 0).mean() >= .05: cor = colada(z)
            cor = nevoa(z) if len(z.escuro) else cor
            ns = -(-hs * ws // w); ns += (nh + ns) & 1; e = np.zeros((ns * w, 64), np.int32); e[:hs * ws] = cor[:hs * 8, :ws * 8].reshape(hs, 8, ws, 8).transpose(0, 2, 1, 3).reshape(hs * ws, 64); s4.append(e)
        if z.pesos and z.vazio and not z.solta: b = np.where(b > 0, b, z.vazio)
        i4.append(b), a4.append(a), b4.append(np.where((a > 0) & ~((f & 2) > 0)[:, None], 0, b))                 # o que a frente tapa nao conta para escolher as cores
    bi, re_ = np.stack(i4, 1), receita(z, troca, sel, w); a, b = np.stack(a4, 1), np.stack(b4, 1); f &= np.where((a > 0).any((1, 2)), 3, 2) & np.where((b > 0).any((1, 2)), 3, 1)
    z.t12 = base; ch = [(z.celulas(c) & 0x3FF)[sel].reshape(-1) for c in (0, 1)]; k = np.zeros(len(f), int)
    for r in an:
        for c in ch: k = np.where((c >= r.t) & (c < r.t + 4), 1 + r.num, k)
    k = np.where((a != a[:, :1]).any((1, 2)) | (b != b[:, :1]).any((1, 2)), k, 0)
    tapa = (a > 0).all((1, 2)); b[tapa] = 0; bi[tapa] = 0   # atras de uma celula toda cheia nada aparece: nao gasta memoria nem copia
    if funde and not z.solta:                               # cena que nao cabe: onde as duas camadas ficam do mesmo lado das pessoas, um plano so mostra a mesma imagem com um desenho a menos
        q = (f == 0) | (f == 3); a = np.where(q[:, None, None], np.where(a > 0, a, bi), a); b[q] = 0; bi[q] = 0; f = np.where(f == 3, 1, f)
    if z.solta:                                             # as celulas dela entram embaixo de tudo, com a frente vazia
        re_[0] = np.where(so_b, re_[1], re_[0]); e = np.stack(s4, 1); o = np.zeros_like(e); a, b, bi = np.concatenate([a, o]), np.concatenate([b, e]), np.concatenate([bi, e]); m = len(e)
        q = np.zeros(m, int); cs = z.solta.celulas.reshape(-1) & 0x3FF
        for r in an: q[:len(cs)] = np.where((cs >= r.t) & (cs < r.t + 4) & (z.solta.k < 2), 1 + r.num, q[:len(cs)])
        k = np.concatenate([k, np.where((e != e[:, :1]).any((1, 2)), q, 0)]); f = np.concatenate([f, np.zeros(m, f.dtype)]); re_ = np.hstack([re_, np.zeros((2, m), re_.dtype)]); z.solta.linha = nh; nh += m // w
    z.camada, z.prop = cam0, prop0; z.t12q = base.copy()      # os desenhos como aparecem: ha animacao de um quadro so, que troca o desenho e fica (123, 4)
    for r in an: z.t12q[r.t - 256:r.t - 252] = r.quadros[0]
    nada = ((a == 0) & (b == 0) & (bi == 0)).reshape(len(a), -1).mean(1)      # quanto do fundo vazio do SNES aparece nesta cena (o F1 nao tinge o vazio: C0:3D07)
    if z.solta: nada = nada[z.solta.linha * w:].reshape(-1, w)[:z.solta.celulas.shape[0], :z.solta.celulas.shape[1]]
    nada = float(nada.mean())
    if telas_do_roteiro(z.cabecalho, z.roteiro)[4] & 4:
        try: nada *= float((z.pixels(2)[0] == 0).mean())
        except IndexError: pass                             # nao tem camada 3
    return SimpleNamespace(nada=nada, n=n, z=z, h=nh, w=w, alt=alt, topo=l0, a=a, b=b, bi=bi, re=re_, f=f, k=k, an_regs=an, limites=lim, baus=baus, bau_folha=bau_folha, areas=areas, partes=partes, vistas=vistas, chao0=M[3:])


def cores_usadas(x):
    """As cores que aparecem, em ordem, e o numero de cada ponto nessa lista"""
    tem = np.zeros(int(x.max()) + 1, bool); tem[x] = True; return np.nonzero(tem)[0].astype(x.dtype), (np.cumsum(tem) - 1).astype(np.int32)[x]


def cores_guardadas(junto, inv, m, *resto):
    """A escolha das cores e a parte demorada (de 10 a 60 segundos): fica em out/cores/, e so se refaz se mudar o que aparece na cena, a gente ou o programa que escolhe."""
    import hashlib
    h = hashlib.sha1(repr([(k, c.tolist()) for k, c in VIVAS]).encode() * bool(VIVAS) + junto.tobytes() + inv.tobytes() + repr((VIDA, m, [list(map(int, x)) if hasattr(x, "__len__") else x for x in resto])).encode()); aqui = Path(__file__).resolve().parent
    for f in ("refina.py", "fita.py", "cores.py"): h.update((aqui / f).read_bytes())
    f = aqui.parent / "out/cores" / (h.hexdigest()[:20] + ".pkl"); return f, f.exists()


def guarda_pre(soltas, cheia, furos, ha, hb, dn, ds, claro):
    """[claridade, celula]: o que custa a mais com a camada solta na claridade 'claro' (a mesma conta de converte)"""
    m = ha.shape[1]; hs = (ha + hb)[soltas & cheia].sum(0); certa, outra = (dn, ds) if not claro else (ds, dn); k, i = certa.argmin(1), np.arange(m); erra = float(hs @ np.maximum(0, outra[i, k] - certa[i, k]) / max(1, hs.sum()))
    pre = np.zeros((2, len(ha))); pre[1 - claro] = np.where(soltas, 1e9, furos * erra); return pre
SEPARA = .5
def converte(cs, gente, crono, sementes=12, MEDIA=3., EMENDA=4., TEXTURA=1., AREA=.7, CROMA=1.5, seed=1, RARO=.12, segunda=False):
    """Uma ou mais cenas com as mesmas cores -> paletas (2 livres + gente + crono), pecas e mapas. gente e crono: indices de cor do Mega Drive."""
    from cores import LAB_MD, LAB_SOMBRA, lab
    from fita import reparte
    from refina import refina; from relevo import pisca, relevo
    junto = np.concatenate([np.concatenate([c.a, c.b], 2).reshape(len(c.a), 512) for c in cs]); u, cod = cores_usadas(junto)
    if u[0] != 0: u, cod = np.concatenate([[0], u]), cod + 1
    vistas, fora = len(u), [np.unique(c.bi) for c in cs]
    cod = np.hstack([cod, np.concatenate([c.k for c in cs])[:, None].astype(np.int32)])
    LU = np.array([1.5, CROMA, CROMA]); MD = [LAB_MD * LU, LAB_SOMBRA * LU]; rgb = rgb_de(u); rgb[0] = 0
    estados = lambda k: (VIVAS[k - VIVO][0], lab(VIVAS[k - VIVO][1] / 31) * LU) if k >= VIVO else (None, lab(rgb_de([k]) / 31) * LU)
    # opcoes de cor da paleta: as 512 do aparelho e as vivas, que mudam no compasso de uma cor viva da cena (na claridade normal ou na sombra)
    opc = list(dict.fromkeys((ch, o) for k in u if k >= VIVO for ch, e in [estados(int(k))] for M in MD for o in [tuple(((e[:, None] - M[None]) ** 2).sum(-1).argmin(1).tolist())] if len(set(o)) > 1))
    # 2E que muda so parte das cores do cenario: a cor que ele muda nao pode dividir o lugar da paleta com a que ele nao muda, senao uma das duas fica errada depois (429: a encosta acendia com a arvore).
    # Cada classe tem as proprias opcoes; as 512 de sempre ficam com a classe que cobre mais. 'separa' = quanto pesa trocar de classe, em relacao a cor virar preto.
    classe = {}
    for c in cs:
        Q = list(dict.fromkeys((i[2], i[3]) for i in tintas(c.z) if i[2] < 0x80))
        if Q: [cores_receita(c.z, m_, p_, q_) for m_ in {0, *c.z.modos} for p_ in range(8) for q_ in (range(8) if m_ else (0, 1) if c.z.pesos else (0,))]      # enche a lista das misturas (_rec)
        for q in Q:
            for k, x in zip(u, muda_na_tinta(c, *q, u)): classe.setdefault(int(k), {})[c.n, q] = bool(x >= .5)
    classe = {k: tuple(sorted(v.items())) for k, v in classe.items() if k and k < VIVO}
    if len(set(classe.values())) > 1:
        area = np.bincount(cod[:, :512].ravel(), minlength=len(u)); peso = {}
        for k, a in zip(u, area):
            if int(k) in classe: peso[classe[int(k)]] = peso.get(classe[int(k)], 0) + int(a)
        ordem = sorted(peso, key=lambda v: -peso[v]); classe = {k: ordem.index(v) for k, v in classe.items()}; print("  tintas: classes de cor", [peso[v] for v in ordem])
        opc += list(dict.fromkeys((("tinta", q), (int(((lab(rgb_de([k]) / 31) * LU - M) ** 2).sum(-1).argmin()),)) for k, q in classe.items() if q for M in MD))
    else: classe = {}
    TONS = [np.concatenate([M, np.array([M[list(o)].mean(0) for _, o in opc]).reshape(-1, 3)]) for M in MD]; dona = np.array([0] * 512 + [ch[1] if ch[0] == "tinta" else -1 for ch, _ in opc])
    def erros(cods):
        """[claridade][cor, opcao]: erro ao quadrado, na media do tempo; a cor viva numa opcao parada paga mais (perde o movimento)."""
        BALANCO = {id(M): np.array([0. if co[0] == "tinta" else ((M[list(o)] - T[512 + j]) ** 2).sum(1).mean() * VIDA for j, (co, o) in enumerate(opc)]) for M, T in zip(MD, TONS)}; DE = {}      # quanto cada opcao viva balanca e quais seguem cada compasso (pisca() ainda junta opcoes depois)
        for j, (co, _) in enumerate(opc): DE.setdefault(co, []).append(j)
        DE = {co: (512 + np.array(j), {id(M): M[np.array([opc[v][1] for v in j])] for M in MD}) for co, j in DE.items() if co[0] != "tinta"}
        r = [np.zeros((len(cods), 512 + len(opc))) for _ in MD]; m = np.zeros((len(cods), 3))
        for i, k in enumerate(cods):
            ch, e = estados(int(k)); m[i] = e.mean(0); va = ((e - m[i]) ** 2).sum(1).mean()
            for M, T, x in zip(MD, TONS, r):
                x[i] = ((T - m[i]) ** 2).sum(-1) + va * VIDA
                if classe and k < VIVO: x[i] += np.where((dona >= 0) & (dona != classe.get(int(k), 0)), SEPARA * ((m[i] - M[0]) ** 2).sum(), 0)
                if opc: x[i, 512:] += BALANCO[id(M)]
                if ch in DE: x[i, DE[ch][0]] = ((e - DE[ch][1][id(M)]) ** 2).sum(-1).mean(1)
        return r, m
    (dn, ds), L = erros(u); dn[0], ds[0], L = [((np.zeros(3) - T) ** 2).sum(-1) for T in TONS] + [L / LU] if u[0] == 0 else (dn[0], ds[0], L / LU)
    par, inv, ct = np.unique(cod, axis=0, return_inverse=True, return_counts=True); inv = inv.reshape(-1); m = len(u); quadro = par[:, 512]; par = par[:, :512].reshape(-1, 4, 128)
    if any(c.z.solta for c in cs):                          # a camada solta pesa pela area em que aparece
        pesos, visto, fila = [], [], []
        for c in cs:
            v, q, s = (c.a == 0).any((1, 2)), np.ones(len(c.a)), c.z.solta; l = np.zeros(len(c.a), bool)
            if s: l[s.linha * c.w:] = True; q[s.linha * c.w:] = max(.25, v[:c.alt * c.w].sum() / max(1, s.celulas.size)); v = v & ~l
            else: v[:] = False
            pesos.append(q); visto.append(v); fila.append(l)
        ct = np.bincount(inv, weights=np.concatenate(pesos)); furos, soltas = np.zeros(len(par)), np.zeros(len(par), bool)
        furos[inv[np.concatenate(visto)]] = 1; furos *= (par[:, :, :64] == 0).sum((1, 2)) / 4; soltas[inv[np.concatenate(fila)]] = True
    else: soltas = None
    cheia = (par > 0).any((1, 2))
    if not cheia.any(): cheia[0] = True                     # cena toda preta (88)
    ct = np.where(cheia, ct, 0)
    veda, o = np.zeros(len(par), bool), 0
    for c in cs:
        if so_um_lado(c.z): veda[inv[o:o + c.h * c.w]] = True
        o += c.h * c.w
    H = lambda x: np.stack([np.bincount(l[l > 0], minlength=m) for l in x.reshape(len(x), -1)]) / 4.; ha, hb = H(par[:, :, :64]), H(par[:, :, 64:])
    p = ((ct + .01) ** AREA)[:, None]; HA, HB = ha * p, hb * p; raro = np.maximum(1, (HA + HB).sum(0)) ** -RARO; usa = cheia; com_facho = any(facho(c) for c in cs)
    C = SimpleNamespace(Dn=dn, Ds=ds, L=L, cand=np.arange(512 + len(opc))[None].repeat(4, 0))
    guardado, feito = cores_guardadas(junto, inv, m, gente, crono, sementes, MEDIA, EMENDA, TEXTURA, AREA, CROMA, seed, *([RARO] if RARO != .12 else []), *([[1]] if com_facho else []), *([list(dona), [classe.get(int(k), -1) for k in u]] if classe else []), *([] if soltas is None else [soltas.astype(int), (furos * 4).astype(int), (ct * 16).astype(int)]), *([[-1], np.nonzero(veda)[0].tolist()] if veda.any() else []))
    veda = veda[usa] if veda.any() else None
    idx = np.full(len(par), -1); idx[usa] = np.arange(usa.sum()); viz, o = {}, 0
    for c in cs:
        g = idx[inv[o:o + c.h * c.w]].reshape(c.h, c.w); c.cel = g; o += c.h * c.w
        for x, y in ((g[:, :-1], g[:, 1:]), (g[:-1], g[1:])):
            for i, j in zip(x.ravel(), y.ravel()):
                if i >= 0 and j >= 0 and i != j: viz[min(i, j), max(i, j)] = viz.get((min(i, j), max(i, j)), 0) + 1
    pr = par[usa]
    if feito: pal, lut, sh, pa, pb = pickle.loads(guardado.read_bytes())
    else:
      melhor = None
      for claro in (None,) if soltas is None else (0, 1):
        # A camada solta tem uma claridade so na cena. A celula da frente com furo escolhe a dela; se for a outra, o que se ve pelo furo sai com a cor errada, e isso custa
        pre = None
        if claro is not None:
            hs = (ha + hb)[soltas & cheia].sum(0); certa, outra = (dn, ds) if not claro else (ds, dn); k, i = certa.argmin(1), np.arange(m); erra = float(hs @ np.maximum(0, outra[i, k] - certa[i, k]) / max(1, hs.sum()))
            pre = np.zeros((2, len(par))); pre[1 - claro] = np.where(soltas, 1e9, furos * erra); pre = pre[:, usa]
        pal, sh, pa, pb, erro = reparte((HA * raro)[usa], (HB * raro)[usa], C, [list(gente), list(crono)], [15, 15 - com_facho], "par", sementes, seed, presa=None if pre is None else pre * p[usa, 0], veda=veda)
        pal = [list(map(int, x)) for x in pal]; pal, lut, sh, pa, pb = refina(ha[usa], hb[usa], ct[usa] ** AREA, pal, sh, pa, pb, [x * raro[:, None] for x in (dn, ds)], TONS, L * LU, viz,
                                  [list(range(len(pal[0]))), list(range(len(pal[1]))), [], []], (pr[:, 0, :64], pr[:, 0, 64:]), MEDIA, EMENDA, TEXTURA, conta=False, opcoes=512 + len(opc), presa=pre, veda=veda)
        if pre is not None:                                 # tudo normal ou tudo na sombra: fica o que erra menos
            E = [np.stack([np.stack([x[np.arange(m), np.array(pal[p])[lut[s, p]]] for p in range(4)]) for s, x in enumerate((dn, ds))])]
            er = sum((H[usa] * E[0][sh, q]).sum(1) for H, q in ((ha, pa), (hb, pb))); a_mais = pre[sh, np.arange(len(sh))]
            e = (er + a_mais) @ ct[usa]; print("  camada solta", "na sombra" if claro else "normal", "erro %.0f, pelos furos %.0f, celulas na outra claridade %d" % (er @ ct[usa], a_mais @ ct[usa], (a_mais > 0).sum()))
            if melhor is None or e < melhor[0]: melhor = e, (pal, lut, sh, pa, pb)
      if melhor: pal, lut, sh, pa, pb = melhor[1]
      guardado.parent.mkdir(exist_ok=True); guardado.write_bytes(pickle.dumps((pal, lut, sh, pa, pb)))
    if segunda:                                             # a segunda busca (reaviva.py): so fica se a imagem, de perto e de longe, chegar mais perto do SNES
        from reaviva import reaviva, escala; feitas = []; antes = pal, lut, sh, pa, pb; cel_ = pr[:, 0, :64], pr[:, 0, 64:]
        pre = None if soltas is None else guarda_pre(soltas, cheia, furos, ha, hb, dn, ds, int(np.asarray(sh)[soltas[usa]][0]) if soltas[usa].any() else 0)[:, usa]
        *depois, _ = reaviva(ha[usa], hb[usa], ct[usa] ** .85, pal, lut, [x * raro[:, None] for x in (dn, ds)], TONS, L * LU, viz, [15, 15 - com_facho], cel_, 24., 10., TEXTURA, presa=pre, veda=veda, conta=feitas)
        e0, e1 = [escala(r, TONS, L * LU, cel_, ct[usa], LU) for r in (antes, depois)]; print("  segunda busca: de perto a longe", " ".join("%.2f" % x for x in e0), "->", " ".join("%.2f" % x for x in e1), "cores trocadas", len(feitas), "" if sum(e1) < sum(e0) else "(fica a primeira)")
        segunda = sum(e1) < sum(e0); pal, lut, sh, pa, pb = depois if segunda else antes
    lut = np.array(lut); r, TONS = pisca(par[usa][:, 0], ct[usa], sh, pa, pb, pal, lut, TONS, opc, [estados(int(k)) for k in u], MD, (dn, ds))
    dona = np.concatenate([dona, np.full(512 + len(opc) - len(dona), -1)])      # as opcoes que o pisca() criou nao sao de comando nenhum
    if r: print('  cor viva que piscava a area inteira (paleta, vaga, area, balanco, conserto)', r)
    r = relevo(par[usa][:, 0], ct[usa], np.asarray(sh), pa, pb, pal, lut, L * LU, TONS)
    if r: print('  relevo devolvido (claridade, paleta, de, para, parte, celulas, antes, depois)', r)
    # cores que so existem atras de outra camada: nunca aparecem, mas o desenho inteiro as tem. A mais parecida da paleta
    todas = np.unique(np.concatenate([np.unique(cores_receita(c.z, m, p, q)) for c in cs for m in {0, *c.z.modos} for p in range(8) for q in (range(8) if m else (0, 1) if c.z.pesos else (0,))] + [np.unique(x) for c in cs for x in (c.a, c.bi)] + fora)); extra = np.setdiff1d(todas, u)
    if len(extra):
        e2, _ = erros(extra); lut = np.concatenate([lut, np.stack([[x[:, q].argmin(1) for q in pal] for x in e2])], 2); rgb = np.concatenate([rgb, rgb_de(extra)]); u = np.concatenate([u, extra])
    d = monta(cs, pr, quadro[usa], pal, lut, sh, pa, pb, rgb, u, vistas); d.segunda = segunda
    for c in cs:                                            # quanto cada uma das 32 cores do cenario serve a cada cor do SNES nesta cena (mascara_tinta)
        q = np.bincount(c.cel[c.cel >= 0], minlength=len(pr)).astype(float); us = np.zeros((32, m), np.float32)
        for X, pp in ((ha[usa], pa), (hb[usa], pb)):
            for l in range(2):
                for s in range(2): k = (np.asarray(pp) == l) & (np.asarray(sh) == s); np.add.at(us, (16 * l + 1 + lut[s, l][:m], np.arange(m)), q[k] @ X[k])
        c.uso = us, u[:m].copy()
        c.mascaras = {q: mascara_tinta(c, *q) for q in dict.fromkeys((i[2], i[3]) for i in tintas(c.z)) if q[0] < 0x80}      # aqui, onde os codigos das cores vivas ainda sao os desta conversao
    d.vivas = {(p, j): opc[v - 512] for p in range(2) for j, v in enumerate(d.pal[p]) if v >= 512 and opc[v - 512][0][0] != 'tinta'}      # (paleta, posicao) -> (compasso, cor do Mega Drive em cada estado)
    for p in range(2): d.pal[p][:] = [opc[v - 512][1][0] if v >= 512 else v for v in d.pal[p]]
    return d


# Numero do desenho na palavra do mapa: o aparelho tem 11 bits; aqui, no PC, o resto do numero vai acima do bit 16, e quem grava (em_blocos, no converter)
# reparte os desenhos em paginas de 2.048. O limite e o do motor: 8 paginas.
MAX_PECAS = 12000
def peca(w): return w & 0x7FF | w >> 16 << 11
def palavra(t): return t & 0x7FF | t >> 11 << 16


VAZIO = -1


def coze(fonte, f3, tab):
    """O desenho pronto: fonte [8, 8] (0 a 15), f3 [8, 8] (0 a 3) e a tabela [4, 16]. E a mesma conta do jogo (rola.c, coze)."""
    return tab[f3, fonte]


def espelha(x, e): x = x[..., ::-1] if e & 1 else x; return x[..., ::-1, :] if e & 2 else x


def monta(cs, pr, anda, pal, lut, sh, pa, pb, rgb, u, vistas):
    """Pecas (as que se mexem por ultimo, 4 quadros cada), mapa e, por cena, o lugar de cada peca na memoria de video.
    A peca parada sai de uma receita: desenho do SNES + desenho da camada 3 + tabela de cores (d.rec, d.fonte, d.fonte3, d.tabs). O jogo monta na hora de mandar para o video.
    O fundo vai inteiro, sem o recorte da frente: na tela e a mesma imagem, e o mesmo desenho serve atras de qualquer coisa."""
    cob = np.zeros(len(pr), int)
    for c in cs: np.bitwise_or.at(cob, c.cel[c.cel >= 0], c.f.reshape(c.h, c.w)[c.cel >= 0])
    for p in range(2):                          # a cor 14 de um sprite ignora a sombra: fica com a menos usada nas celulas que cobrem gente
        x = np.zeros(15)
        for X, q, b in ((pr[:, :, :64], pa, 1), (pr[:, :, 64:], pb, 2)):
            for l in X[(sh == 1) & (cob & b > 0) & (q == p)]: x += np.bincount(lut[1, p][l[l > 0]], minlength=15)
        x += 1e-6 * sum(np.bincount(lut[1, p][l[l > 0]], minlength=15) for X, q in ((pr[:, :, :64], pa), (pr[:, :, 64:], pb)) for l in X[(sh == 1) & (q == p)]) if any(c.n == 335 for c in cs) else 0      # mascara.py
        if p and any(facho(c) for c in cs): x[14] = np.inf      # a ultima cor da paleta 1 e do facho: trocada com a 13, o chao da 80 ficava azul junto com ele [CERTO, visto]
        pal[p] += [0] * (15 - len(pal[p])); k = int(x.argmin()); pal[p][13], pal[p][k] = pal[p][k], pal[p][13]
        t = lut[:, p].copy(); lut[:, p][t == k] = 13; lut[:, p][t == 13] = k
    qual = {int(v): i for i, v in enumerate(u)}; troca = lambda cod, s, p: np.array([0 if v == 0 else 1 + int(lut[s, p][qual[int(v)]]) for v in cod.ravel()], np.uint8).reshape(cod.shape)
    junto = set(); ban, tl, rec = {bytes(64): (0, 0)}, [(np.zeros((4, 8, 8), np.uint8), 0, None)], [(0, VAZIO, 0)]; mexe, tabs, qtab, fonte, qf, fonte3, qf3 = {}, [], {}, [np.zeros((8, 8), np.uint8)], {bytes(64): 0}, [], {}
    def tabela(z, modo, p, p3, s, q):
        k = (id(z), modo, p, p3, s, q)
        if k not in qtab:
            t = troca(cores_receita(z, modo, p, p3), s, q); b = t.tobytes(); qtab[k] = next((i for i, v in enumerate(tabs) if v.tobytes() == b), len(tabs))
            if qtab[k] == len(tabs): tabs.append(t)
        return qtab[k]
    def guarda(x, onde, lista):
        b = x.tobytes()
        if b not in onde: onde[b] = len(lista); lista.append(x)
        return onde[b]
    for c in cs:
        z = c.z; t12 = np.concatenate([np.zeros((256, 8, 8), np.uint8), z.t12q]); cel = c.cel.reshape(-1); W = np.zeros((2, len(cel)), int); feito = {}; regs = {r.t + j: (r, j) for r in c.an_regs for j in range(4)}
        for k in (0, 1):
            pk = (pa, pb)[k]; cont = c.a if k == 0 else c.bi
            for i in np.nonzero(cel >= 0)[0]:
                m = int(cel[i]); s, q, r = int(sh[m]), int(pk[m]), int(c.re[k, i]); alto = 0 if z.solta and k else int(1 - s) << 15; ch = (r, s, q, cont[i].tobytes())
                if ch in feito: W[k, i] = feito[ch] | alto; continue
                des, p, vira, cam, l3 = r & 0x3FF, r >> 10 & 7, r >> 14 & 3, r >> 16 & 1, r >> 20; modo = z.modos[cam]; f = t12[des] if des < len(t12) else t12[0]; f3 = np.zeros((8, 8), np.uint8); p3 = 0
                if modo and l3:
                    l3 -= 1; g = z.t3[l3 & 0x3FF] if (l3 & 0x3FF) < len(z.t3) else f3
                    if g.any(): f3 = espelha(g, l3 >> 13 & 3 ^ vira); p3 = l3 >> 10 & 7
                if not f3.any(): modo = 0
                if z.pesos: p3 = cam
                tb = tabela(z, modo, p, p3, s, q); reg, j = regs.get(des, (None, 0)); X = np.stack([coze(x[j], f3, tabs[tb]) for x in (reg.quadros if reg else [f[None]])]); anda = (X != X[:1]).any()
                x4 = np.stack([coze(x[j], f3, tabs[tb]) for x in amostra(reg)]) if anda else np.repeat(X[:1], 4, 0)
                certo = espelha(troca(cont[i].reshape(4, 8, 8), s, q), vira); fixo = not (x4 == certo).all()
                if fixo:                                    # a mistura das camadas aqui nao sai de um desenho e uma tabela: vai pronto para o cartucho
                    x4 = certo; anda = (certo != certo[:1]).any(); X = certo[:1]
                    if anda:                                # quem se mexe pode ser o desenho da outra camada: o registro e o da celula
                        reg = reg or next(r for r in c.an_regs if r.num == c.k[i] - 1); am = (0, 2, 4, 6) if len(reg.quadros) > 4 else (0, 1, 2, 3)
                        X = np.stack([certo[next((j for j in range(4) if reg.qual[am[j]] == e), min(3, e // 2))] for e in range(len(reg.quadros))])
                if anda:                                    # cada registro anda no seu tempo: os quadros prontos vao para o cartucho
                    b = (X.tobytes(), reg.num)
                    if b not in mexe:
                        for e in range(4): mexe.setdefault((espelha(X, e).tobytes(), reg.num), (len(tl), e))
                        tl.append((x4, 1 + reg.num, X)); rec.append((0, VAZIO, 0))
                    t, e = mexe[b]
                else:
                    x = X[0]; b = x.tobytes()
                    if b not in ban:
                        for e in range(4): ban.setdefault(espelha(x, e).tobytes(), (len(tl), e))
                        if fixo: junto.add(len(tl)); tl.append((x4, 0, None)); rec.append((0, VAZIO, 0))
                        else: tl.append((x4, 0, None)); rec.append((guarda(f, qf, fonte), guarda(f3, qf3, fonte3) if modo else VAZIO, tb))
                    t, e = ban[b]
                e ^= vira; feito[ch] = (palavra(t) | e << 11 | q << 13 if t else 0); W[k, i] = feito[ch] | alto
        if z.solta: q = int(sh[cel[z.solta.linha * c.w:][cel[z.solta.linha * c.w:] >= 0][0]]); W[0, cel < 0] = int(1 - q) << 15      # onde nao ha nada na frente, a claridade e a da camada solta
        if z.fundo_cor: W[:, cel < 0] |= 0x8000                  # sem desenho e com a prioridade baixa, a cor de fundo sairia na sombra
        c.W = W
    ordem = sorted(range(len(tl)), key=lambda i: tl[i][1]); novo = np.argsort(ordem); tl = [tl[i] for i in ordem]; rec = [rec[i] for i in ordem]
    d = SimpleNamespace(cs=cs, pal=pal, tiles=np.stack([x for x, _, _ in tl]), anda=np.array([a for _, a, _ in tl]), ciclo={i: X for i, (_, _, X) in enumerate(tl) if X is not None}, rgb=rgb, pr=pr, sh=sh, rec=rec, junto={int(novo[i]) for i in junto}, fonte=np.stack(fonte), fonte3=np.stack(fonte3) if fonte3 else np.zeros((0, 8, 8), np.uint8), tabs=np.stack(tabs))
    if len(tl) > MAX_PECAS: raise ValueError(f"cenas {[c.n for c in cs]}: {len(tl)} desenhos diferentes, e cabem {MAX_PECAS} por grupo: separe o grupo em GRUPOS")
    for c in cs:
        W = c.W; del c.W
        c.mapa = (W & 0xF800 | palavra(novo[peca(W)])).reshape(2, c.h, c.w); c.frente = np.where(c.cel >= 0, c.f.reshape(c.h, c.w), 0); lugares(d, c)
    return d


JL, JA = 33, 28                                 # celulas que aparecem ao mesmo tempo
BASE, MEXE = 16, 1408                           # na memoria de video: pecas paradas e as que se mexem (sobra de 128 depois do mapa em branco)


def lugares(d, c, conta=None):
    """Com 1 celula de folga em volta da janela o motor prepara a proxima fileira aos poucos, antes de ela aparecer (rola.c, adianta). Cena cheia demais fica sem a folga."""
    for c.folga in (1, 0):
        _lugares(d, c, conta)
        if c.lugar[c.lugar < MEXE].max(initial=0) < teto(c): return


def em_volta(c, m, A, L):
    """O mapa e os cantos por onde a janela de A x L celulas passa; na cena em que o roteiro leva a camera para fora, a janela da a volta nas bordas."""
    if c.z.volta: return np.pad(m, ((0, 0), (0, A), (0, L)), "wrap"), (range(c.alt), range(c.w))
    return m, (range(max(1, c.alt - A + 1)), range(max(1, c.w - L + 1)))


def _lugares(d, c, conta=None):
    """Lugar fixo de cada peca: duas que podem aparecer juntas nunca dividem o mesmo. As que se mexem ficam juntas, no comeco."""
    import lugares as quem
    usa, g = (conta or conflitos)(d, c); c.an = [int(i) for i in usa if d.anda[i]]; assert len(c.an) <= 128, len(c.an)
    c.lugar = quem.pinta(np.array([int(i) for i in usa if i and not d.anda[i]], int), g)
    for i, k in enumerate(c.an): c.lugar[k] = MEXE + i


def area_cheia(s):
    """Area maior que a tela e sem buracos: enquanto ela esta mudada, o mapa de sempre embaixo dela nao aparece e o motor nem o carrega (rola.c, chao_faixa)."""
    return (s.w * 2 > JL or s.h * 2 > JA) and bool(s.meu.all()) and all((f != -1).all() for f in s.folha)


def estados_grandes(c, t):
    """Areas maiores que a tela, em cada estado: o mapa com ela no lugar. So conta junto o que a janela mostra de uma vez, e nao a area toda. -> [(area, mapa [2, linhas, colunas])]"""
    bl = t[:, c.alt:].reshape(2, -1, 2, c.w // 2, 2).transpose(1, 3, 0, 2, 4).reshape(-1, 2, 2, 2)
    for i, s in enumerate(c.areas):
        if not area_cheia(s): continue
        y0 = s.y * 2 - c.topo
        for f in s.folha:
            m = t[:, :c.alt].copy(); ys, xs = np.nonzero(f >= 0)
            for a in (0, 1):
                for b in (0, 1):
                    l = y0 + ys * 2 + a; v = (l >= 0) & (l < c.alt); m[:, l[v], (s.x + xs[v]) * 2 + b] = bl[f[ys[v], xs[v]], :, a, b].T
            yield i, m


def conflitos(d, c):
    """Os desenhos que a cena usa e, para cada par, se podem aparecer juntos."""
    t = peca(np.asarray(c.mapa)).reshape(2, c.h, c.w); n = len(d.tiles); usa = np.unique(t)
    g = np.zeros((n, n), bool); A, L = JA + 2 * c.folga, JL + 2 * c.folga; m = t[:, :c.alt]; k = len(usa); J = np.zeros((k, (k + 63) // 64), np.uint64)
    def junta(v):
        """Dois desenhos aparecem juntos quando estao a menos de uma janela um do outro (na cena que da a volta, tambem pelas bordas). Um bit por desenho; o OU de tudo que ha em volta de cada celula sai em passos dobrados."""
        q = np.searchsorted(usa, v); Y, X = np.indices(q.shape[1:]); B = np.zeros((*q.shape[1:], J.shape[1]), np.uint64)
        for f in q: B[Y, X, f >> 6] |= np.uint64(1) << (f & 63).astype(np.uint64)
        for eixo, lado in ((0, A - 1), (1, L - 1)):
            B = np.moveaxis(B, eixo, 0); B = np.pad(B, ((lado, lado), (0, 0), (0, 0)), "wrap") if c.z.volta else np.pad(B, ((lado, lado), (0, 0), (0, 0))); tem = 1
            while tem < 2 * lado + 1: s = min(tem, 2 * lado + 1 - tem); B = B[:-s] | B[s:]; tem += s
            B = np.moveaxis(B, 0, eixo)
        o = np.argsort(q.ravel(), kind="stable"); u, ini = np.unique(q.ravel()[o], return_index=True); J[u] |= np.bitwise_or.reduceat(np.concatenate([B.reshape(-1, J.shape[1])] * len(q))[o], ini, axis=0)
    junta(m); grandes = set()
    for i, m2 in estados_grandes(c, t): grandes.add(i); junta(m2)
    G = np.unpackbits(J.view(np.uint8), axis=1, bitorder="little")[:, :k].astype(bool)
    g[np.ix_(usa, usa)] = G
    if c.z.solta: u = np.unique(t[1, c.z.solta.linha:]); g[u] = g[:, u] = True      # a camada solta anda por baixo de tudo: os desenhos dela ficam sempre na memoria
    # o que as copias do roteiro e os baus e portas abertos poem por cima: nao divide lugar com o mapa em volta nem com as outras areas; os estados da mesma area nunca aparecem juntos
    bl = t[:, c.alt:].reshape(2, -1, 2, c.w // 2, 2).transpose(1, 3, 0, 2, 4).reshape(-1, 8); ar = []
    for s in c.areas: ar.append((s.x * 2, s.y * 2 - c.topo, s.w * 2, s.h * 2, [np.unique(bl[f[f >= 0]]) for f in s.folha]))
    for (x, y), f in zip(c.baus, c.bau_folha):
        if f >= 0: ar.append((x * 2, y * 2 - c.topo, 2, 2, [np.unique(bl[f])]))
    todos = []
    for i, (x, y, w, h, es) in enumerate(ar):
        u = np.unique(np.concatenate(es)) if es else np.zeros(0, int); todos.append(u)
        if i in grandes: es, v = [], np.zeros(0, int)       # ja entrou acima, janela por janela
        else: v = np.unique(m[:, max(0, y - A + 1):max(0, y + h + A - 1), max(0, x - L + 1):x + w + L - 1]); g[np.ix_(u, v)] = g[np.ix_(v, u)] = True
        for e in es: g[np.ix_(e, e)] = True
        for (x2, y2, w2, h2, _), u2 in zip(ar[:i], todos):
            if x < x2 + w2 + L and x2 < x + w + L and y < y2 + h2 + A and y2 < y + h + A: g[np.ix_(u, u2)] = g[np.ix_(u2, u)] = True
    if c.z.solta: u = np.unique(t[1, c.z.solta.linha:]); g[u] = g[:, u] = True
    g[:, 0] = g[0] = False; g[np.arange(n), np.arange(n)] = False
    return usa, g


def janelas(d, c):
    """O que aparece junto em cada posicao da tela: o mapa, a camada solta e, onde ha areas que o roteiro muda, bau ou porta, o estado mais cheio de cada uma. -> [numeros das pecas]"""
    t = peca(np.asarray(c.mapa)).reshape(2, c.h, c.w); m = t[:, :c.alt]; fixo = np.unique(t[1, c.z.solta.linha:]) if c.z.solta else np.zeros(0, int); r = []
    bl = t[:, c.alt:].reshape(2, -1, 2, c.w // 2, 2).transpose(1, 3, 0, 2, 4).reshape(-1, 8)
    gr = list(estados_grandes(c, t)); grandes = {i for i, _ in gr}
    ar = [(s.x * 2, s.y * 2 - c.topo, s.w * 2, s.h * 2, fixo if i in grandes else max((np.unique(bl[f[f >= 0]]) for f in s.folha), key=len, default=fixo)) for i, s in enumerate(c.areas)] + [(x * 2, y * 2 - c.topo, 2, 2, np.unique(bl[f])) for (x, y), f in zip(c.baus, c.bau_folha) if f >= 0]
    vs, cabe = [em_volta(c, x, JA, JL)[0] for x in [m] + [x for _, x in gr]], em_volta(c, m, JA, JL)[1]
    vista = set()
    for v, y, x in ((v, y, x) for v in vs for y in cabe[0] for x in cabe[1]):
        h = (hash(v[:, y:y + JA, x:x + JL].tobytes()), tuple(i for i, (x0, y0, w, h_, _) in enumerate(ar) if x0 < x + JL and x < x0 + w and y0 < y + JA and y < y0 + h_))
        if h in vista: continue
        vista.add(h); r.append(np.unique(np.concatenate([v[:, y:y + JA, x:x + JL].ravel(), fixo] + [e for x0, y0, w, h, e in ar if x0 < x + JL and x < x0 + w and y0 < y + JA and y < y0 + h])))
    return r


def nota(d):
    """O quanto o cenario convertido se afasta do original: ponto a ponto, na media de cada pedaco e nas emendas. Menor e melhor."""
    from cores import lab
    t, n = 0, 0
    for c in d.cs:
        o, f = imagem(d, c); v = np.kron(c.cel >= 0, np.ones((8, 8))) > 0; e = (lab(f) - lab(o)) * v[..., None]
        m = e.reshape(c.h, 8, c.w, 8, 3).mean((1, 3)); g = sum((np.diff(m, axis=k) ** 2).sum() for k in (0, 1)) * 64
        t += (e * e).sum() + 4 * 64 * (m * m).sum() + 2 * g; n += v.sum()
    return (t / n) ** .5


def cor_crono():
    """Paleta 3, a do Crono, tirada do que o conversor gerou."""
    import re
    from pathlib import Path
    t = re.search(r"pal_crono\[\d+\]=\{([^}]*)", (Path(__file__).resolve().parent.parent / "src/dados.c").read_text("utf8")).group(1)
    return [(v >> 1 & 7) + 8 * (v >> 5 & 7) + 64 * (v >> 9 & 7) for v in (int(x, 16) for x in t.split(",")[1:14])]


def imagem(d, c):
    """O cenario convertido, com o brilho do aparelho, e o original."""
    from cores import CLARO, SOMBRA
    t = np.zeros((2, 4, 16, 3))
    for p, x in enumerate(d.pal): t[0, p, 1:len(x) + 1], t[1, p, 1:len(x) + 1] = CLARO[x], SOMBRA[x]
    s = np.broadcast_to(((c.mapa[0] | c.mapa[1]) & 0x8000 == 0)[..., None, None], (c.h, c.w, 8, 8)).astype(int); fim = np.zeros((c.h, c.w, 8, 8, 3))
    for w in (c.mapa[1], c.mapa[0]):
        x = d.tiles[peca(w), 0]; x = np.where((w >> 11 & 1)[..., None, None] > 0, x[..., ::-1], x); x = np.where((w >> 12 & 1)[..., None, None] > 0, x[..., ::-1, :], x)
        p = np.broadcast_to((w >> 13 & 3)[..., None, None], x.shape); fim = np.where((x > 0)[..., None], t[s, p, x], fim)
    vira = lambda x: x.transpose(0, 2, 1, 3, 4).reshape(c.h * 8, c.w * 8, 3); v = np.where(c.a[:, 0] > 0, c.a[:, 0], c.b[:, 0]).reshape(c.h, c.w, 8, 8); r = rgb_de(v)
    return vira(r / 31), vira(fim)


if __name__ == "__main__":
    from pathlib import Path
    from PIL import Image
    from ppu import Quadro
    z = Cena(5); z.vivas = {}; a, pa, b, pb = [rgb_de(x) - (x == 0)[..., None] if x.max() > 1 else x for x in composta(z)]; q = Quadro(Path("../referencia/gabarito/feira.sta").read_bytes())
    print("cores iguais as do retrato", (z.cor[16:128] == q.rgb[16:128]).all(), [i for i in range(16, 128) if (z.cor[i] != q.rgb[i]).any()])
    f = np.where(a[..., :1] >= 0, a, np.maximum(b, 0)); s = q.imagem(15); melhor = []
    for y in range(540, 558):
        for x in range(250, 266): melhor.append(((f[y:y + 208, x:x + 256] == s[:208]).all(-1).mean(), x, y))
    print(sorted(melhor)[-3:]); _, x, y = max(melhor); g = np.zeros((224, 256, 3), int); v = f[y:y + 224, x:x + 256]; g[:len(v)] = v
    Image.fromarray((np.hstack([s, g, abs(s - g) * 2]).clip(0, 31) * 8).astype(np.uint8)).resize((1536, 448), 0).save("out/z1.png")

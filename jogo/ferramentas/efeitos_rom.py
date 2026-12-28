"""Desenhos dos efeitos de golpe, lidos da ROM: pacotes de 32 blocos (CF:A000 a arrumacao, D0:0000 os blocos de 2 bits, CF:E000 o grupo de cores),
montagens de ate 32 quadros (D1:0000 e D1:0060, comprimidas), animacoes (CE, 4 bytes por quadro) e paletas (CD, D1:4100 e D1:4400).
python ferramentas/efeitos_rom.py            -> o resumo do jogo inteiro
python ferramentas/efeitos_rom.py G 0x4E     -> out/efeito_G_4E.png com os quadros do golpe"""
import sys
import numpy as np
from rom import ROM, descomprime
import golpes_rom as gr
w = gr.w


def pacote(n):
    """32 blocos 8x8 com cores 0 a 15 (CD:1488 e 1509). Com o bit 13: 2 bits do desenho + o grupo de 4 cores; sem ele o desenho tem mais um plano, 16 bytes adiante, que soma 4"""
    q = 0xFA000 + 64 * n; grupos = [ROM[0xFE000 + 2 * n], ROM[0xFE001 + 2 * n]] * 2; T = np.zeros((32, 8, 8), np.uint8)
    for i in range(32):
        v = w(q + 2 * i); s = 0x100000 + (v & 0x1FFF) * 8; b = ROM[s:s + 16]
        g = grupos[i >> 3 & 3] >> (i & 6) & 3
        for y in range(8):
            for x in range(8):
                c = (b[2 * y] >> 7 - x & 1) | (b[2 * y + 1] >> 7 - x & 1) << 1
                if v & 0x2000: T[i, y, x] = c + 4 * g if c else 0
                else:
                    k = ROM[s + 16 + y] >> 7 - x & 1; T[i, y, x] = 0 if not (c or k) else c + (4 * k + 8 * (g & 1) if g < 2 else 4 if g == 2 else 12)
        if v & 0x4000: T[i] = T[i, :, ::-1]
        if v & 0x8000: T[i] = T[i, ::-1]
    return T


def montagem(p):
    """32 quadros: [(x, y, bloco, atributo)] de pecas 16x16; p = endereco da montagem comprimida"""
    d = descomprime(p); d = d[0] if isinstance(d, tuple) else d; d = bytes(d) + bytes(4); o = 0; Q = []
    for _ in range(32):
        L = []
        if d[o]:
            n = d[o] & 15; b = d[o + 1:o + 1 + n]; o += 1 + n
            for y in range(n):
                for x in range(8):
                    if b[y] << x & 0x80: L.append((16 * x, 16 * y, d[o] | (d[o + 1] & 1) << 8, d[o + 1])); o += 2
            o += 2
        Q.append(L)
        if o >= len(d): break
    return Q + [[]] * (32 - len(Q))


def animacoes(p):
    """[(por_direcao, [(quadro, dx, dy, tempo, marcas)])] ate 16; p = endereco da primeira"""
    A = []; L = []; dirs = 0
    while len(A) < 16:
        b = ROM[p:p + 4]; p += 4; L.append((b[0] & 31, b[1] - (b[1] & 128) * 2, b[2] - (b[2] & 128) * 2, b[3] & 127, b[0] & 0xE0 | b[3] >> 7))
        if b[0] & 0xE0 == 0: continue
        if not b[0] & 0x80 and b[0] & 0x40: dirs = dirs or len(L); continue
        A.append((dirs, L)); L = []; dirs = 0
    return A


def partes(t, n, crit=0):
    """(roteiro, 1o pacote, 2o pacote, endereco da montagem, das paletas, das animacoes) do golpe"""
    if t == "A":                            # n = arma (0 a 0x5A), por heroi em separado: aqui so o desenho
        h = ROM[0xD4015 + 15 * n + 5 * crit:0xD401A + 15 * n + 5 * crit]; r = None; b, pal, an = 0x110000, 0xD686E, 0xD64B0; h = (0,) + tuple(h)
    else:
        h = gr.cabecalho(t, n); r = h[0]; b = 0x110060
        pal, an = {"T": (0xD692C, 0xD656E), "E": (0xD6A2C, 0xD666E), "G": (0xD6A2C, 0xD666E), "I": (0xD6C2C, 0xD656E)}[t]
    return r, h[1], h[2], 0x110000 | w(b + 2 * h[3]), 0xD0000 | w(pal + 2 * h[4]), 0xE0000 | w(an + 2 * h[5])


def usa(t, r):
    """animacoes de efeito e paletas que o roteiro pede: ({animacao}, [paletas 60], [ciclos 61 a 64])"""
    A, P, C = set(), [], []
    for D in gr.trilhas(t, r):
        for k, a in D.items():
            for _, _, c in gr.comandos(a):
                if k >= 8 and c[0] in (2, 3, 4, 5, 6): A.add(c[1])
                if k >= 8 and c[0] == 0x26: A.add(c[2])
                if c[0] == 0x60: P.append(c[1])
                if 0x61 <= c[0] <= 0x64: C.append((c[0] - 0x61, *c[1:4]))
    return A, P, C


def cor(v): return tuple((v >> s & 31) * 255 // 31 for s in (0, 5, 10))


def paletas(pal, P, C, passo=0):
    """as 32 cores (dois jogos de 16) dos efeitos depois dos comandos 60 e do ciclo no passo dado"""
    R = [None] * 32
    def poe(i):
        a, s = ROM[pal + 2 * i], ROM[pal + 2 * i + 1]
        n, q = (7, 0x114400 + 14 * a) if s & 0x80 else (3, 0x114100 + 6 * a)
        for k in range(n):
            j = 4 * (s & 7) + 1 + k
            if j < 32: R[j] = cor(w(q + 2 * k))
    for i in P: poe(i)
    for _, _, a, b in C: poe(min(a + passo, b))
    return R


if __name__ == "__main__":
    M = {}; tot = {}; L = []; PC = set(); ruim = []
    for (t, n), r in gr.usados().items():
        r, g1, g2, mt, pal, an = partes(t, n); A, P, C = usa(t, r); An = animacoes(an) if A else []
        if mt not in M:
            try: M[mt] = montagem(mt)
            except IndexError: M[mt] = None
        if M[mt] is None: ruim.append((t, n, hex(mt))); continue
        F = {f[0] for i in A if i < len(An) for f in An[i][1]}
        B = {b + k for f in F for x, y, b, at in M[mt][f] for k in (0, 1, 16, 17)}
        L.append((len(B), t, n, len(F), max([len(M[mt][f]) for f in F] or [0]))); PC |= {g1 + i for i in range(4)} | {g2, g2 + 1}
    if len(sys.argv) > 2:
        from PIL import Image
        t, n = sys.argv[1], int(sys.argv[2], 0); r, g1, g2, mt, pal, an = partes(t, n); A, P, C = usa(t, r); An = animacoes(an); Q = montagem(mt)
        T = np.concatenate([pacote(g) for g in (g1, g1 + 1, g1 + 2, g1 + 3, g2, g2 + 1)]); R = paletas(pal, P, C)
        print("animacoes", {i: An[i] for i in A}, "paletas", P, C, pal)
        F = sorted({f[0] for i in A for f in An[i][1]}); im = np.full((130, 130 * max(1, len(F)), 3), 60, np.uint8)
        for k, f in enumerate(F):
            for x, y, b, at in Q[f]:
                for j, (dx, dy) in enumerate(((0, 0), (8, 0), (0, 8), (8, 8))):
                    z = T[(b - 0xC0 + (j & 1) + 16 * (j >> 1)) % len(T)]
                    if at & 0x40: z = z[:, ::-1]; dx = 8 - dx
                    if at & 0x80: z = z[::-1]; dy = 8 - dy
                    for yy in range(8):
                        for xx in range(8):
                            c = z[yy, xx]
                            if c: im[y + dy + yy, 130 * k + x + dx + xx] = R[c + (16 if at & 2 else 0)] or (255, 0, 255)
        Image.fromarray(im).resize((im.shape[1] * 2, 260), 0).save(f"out/efeito_{t}_{n:02X}.png")
    else:
        L.sort(reverse=True); v = [x[0] for x in L]
        print(len(L), "golpes; pacotes", len(PC), "; blocos por golpe: maior", v[0], "metade ate", v[len(v) // 2], "; acima de 96:", sum(x > 96 for x in v), "; acima de 128:", sum(x > 128 for x in v))
        print("sem montagem legivel", len(ruim), ruim[:12]); print("maiores", L[:14]); print("pecas por quadro: maior", max(x[4] for x in L))

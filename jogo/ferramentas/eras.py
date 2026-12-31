"""Os cenarios das cinco epocas que o Lavos chama na luta final ("Time warp" e os claroes do fim): comando F2 dos efeitos de tela, D1:ECF3 no SNES.
La eles sao a camada 3 de 8x8 com 48 cores, somada ao tunel. Aqui: 15 cores por epoca (a cor do tunel e somada pelo jogo, src/eras.c), ate 268 blocos na memoria de video,
e um codigo curto por ponto, porque o cartucho esta cheio: uma peca por epoca (res/eras_N.bin), nas sobras dos bancos (cartucho.py). Tudo sai da ROM do SNES.
dados(): chamado por golpe_dados.py"""
import collections, heapq
from pathlib import Path
import numpy as np
from rom import ROM, descomprime
R = Path(__file__).resolve().parent.parent
w = lambda a: ROM[a] | ROM[a + 1] << 8
PESO = np.array([.55, .75, .36])            # quanto o olho nota de cada cor
VAGAS = 268                                 # blocos livres na memoria de video durante a luta (medido: 128 + 64 + 76)
ESCURO = 2                                  # somado ao tunel, o que e quase preto (ate 2 de 31) some: fica transparente


def abre(p): x = descomprime(p); return bytes(x[0] if isinstance(x, tuple) else x)
def aponta(a): return (w(a) | ROM[a + 2] << 16) & 0x3FFFFF


def imagem(e):
    """224 x 256 pontos: a cor de cada um (5 bits por canal) e se ha ponto."""
    v = bytearray(0x4000)
    for k, n in enumerate(ROM[0x11ECDB + 4 * e:0x11ECDB + 4 * e + 4]):
        if n != 255: d = abre(aponta(0x362220 + 3 * n))[:0x1000]; v[0x1000 * k:0x1000 * k + len(d)] = d
    m = abre(aponta(0x10E000 + 3 * e)); p = 0x10FA00 + w(0x11ECCF + 2 * e); im = np.zeros((224, 256), int)
    b = np.unpackbits(np.frombuffer(bytes(v), np.uint8).reshape(-1, 32), axis=1).reshape(-1, 32, 8).astype(int)
    T = b[:, 0:16:2] + 2 * b[:, 1:16:2] + 4 * b[:, 16:32:2] + 8 * b[:, 17:32:2]
    for i in range(32 * 28):
        q = m[2 * i] | m[2 * i + 1] << 8; c = (q & 0x3FF) - 256
        if not 0 <= c < len(T): continue
        t = T[c]; t = t[:, ::-1] if q & 0x4000 else t; t = t[::-1] if q & 0x8000 else t
        y, x = i // 32 * 8, i % 32 * 8; im[y:y + 8, x:x + 8] = np.where(t, t + 16 * (q >> 10 & 7) - 32, 0)
    cor = np.array([[c & 31, c >> 5 & 31, c >> 10 & 31] for c in (w(p + 2 * i) for i in range(48))])[np.clip(im, 0, 47)]
    return cor, (im > 0) & (cor.max(-1) > ESCURO)


def reduz(cor, on, n=15):
    """As n cores que menos erram, e cada ponto na sua (0 = transparente)."""
    u, q = np.unique(cor[on], axis=0, return_counts=True); C = [u[q.argmax()].astype(float)]; longe = lambda C: ((u[:, None] - np.array(C)[None]) * PESO) ** 2
    while len(C) < n: C.append(u[(longe(C).sum(2).min(1) * q).argmax()].astype(float))
    for _ in range(80):
        a = longe(C).sum(2).argmin(1); N = [(u[a == k] * q[a == k][:, None]).sum(0) / q[a == k].sum() if (a == k).any() else C[k] for k in range(n)]
        if np.abs(np.array(N) - np.array(C)).max() < .01: break
        C = N
    C = np.clip(np.round(C), 0, 31).astype(int)
    return np.where(on, (((cor[..., None, :] - C) * PESO) ** 2).sum(-1).argmin(-1) + 1, 0), C


VIRA = (lambda b: b, lambda b: b[:, ::-1], lambda b: b[::-1], lambda b: b[::-1, ::-1])
def blocos(ix, C, erro):
    """Blocos distintos (contando os virados) e o mapa: bloco | virado << 11, -1 = nada. erro: o quanto dois blocos podem diferir para virarem um so."""
    cc = np.vstack([[0, 0, 0], C]) * 7 / 31; D = ((cc[:, None] - cc[None]) ** 2).sum(-1); D[0, 1:] += 60; D[1:, 0] += 60; tem, L, M = {}, [], []
    for i in range(32 * 28):
        b = ix[i // 32 * 8:i // 32 * 8 + 8, i % 32 * 8:i % 32 * 8 + 8]; k = None
        if not b.any(): M.append(-1); continue
        for h, f in enumerate(VIRA):
            if f(b).tobytes() in tem: k = tem[f(b).tobytes()] | h << 11; break
        if k is None and L and erro:
            A = np.stack(L); m = min((D[A, f(b)].mean((1, 2)).min(), D[A, f(b)].mean((1, 2)).argmin(), h) for h, f in enumerate(VIRA))
            if m[0] < erro: k = int(m[1]) | m[2] << 11
        if k is None: k = tem[b.tobytes()] = len(L); L.append(b.copy())
        M.append(k)
    return L, M


def comprimentos(h):
    """Codigo de Huffman de 16 simbolos com no maximo 8 bits."""
    c = [h.get(i, 0) or .01 for i in range(16)]; q = [(v, i, (i,)) for i, v in enumerate(c)]; heapq.heapify(q); l = [0] * 16
    for z in range(16, 31):
        a, b = heapq.heappop(q), heapq.heappop(q)
        for k in a[2] + b[2]: l[k] += 1
        heapq.heappush(q, (a[0] + b[0], z, a[2] + b[2]))
    l = [min(v, 8) for v in l]
    while sum(256 >> v for v in l) > 256: k = min((i for i in range(16) if l[i] < 8), key=lambda i: c[i] / (1 << l[i])); l[k] += 1
    return l


def pontos(L):
    """Cada ponto como (igual a esquerda e em cima?, lugar na fila de palpites): a cor da esquerda, a de cima, e o resto pela ordem em que costuma vir depois da cor da esquerda."""
    P, segue = [], np.zeros((16, 16), int)
    for n, t in enumerate(L):
        for y in range(8):
            for x in range(8):
                e = t[y][x - 1] if x else L[n - 1][y][7] if n & 7 else 0; c = t[y - 1][x] if y else e; P.append((int(e), int(c), int(t[y][x])))      # de 8 em 8 blocos comeca do zero: o jogo abre 8 por vez
                if t[y][x] not in (e, c): segue[e][t[y][x]] += 1
    fila = [[int(k) for k in np.argsort(-segue[e], kind="stable") if k != e] for e in range(16)]
    return [(0, 0 if v == e else fila[e].index(v) + 1) if e == c else (1, 0 if v == e else 1 if v == c else [k for k in fila[e] if k != c].index(v) + 2) for e, c, v in P], fila


class Bits:
    def __init__(s): s.b = []
    def poe(s, v, n): s.b += [v >> i & 1 for i in range(n - 1, -1, -1)]
    def bytes(s): b = s.b + [0] * (-len(s.b) % 8 + 16); return [int("".join(map(str, b[i:i + 8])), 2) for i in range(0, len(b), 8)]


def dados(poe):
    E = []
    for e in range(5):
        ix, C = reduz(*imagem(e)); erro = 0
        while True:
            L, M = blocos(ix, C, erro)
            if len(L) <= min(VAGAS, 256): break
            erro += .1
        E.append((C, L, M, *pontos(L))); print("epoca", e, "blocos", len(L), "erro aceito %.1f" % erro)
    H = [collections.Counter(s for x in E for k, s in x[3] if k == c) for c in (0, 1)]; T, cod = [], []
    for g in H:                                 # tabela de 256: os 8 bits que vem -> comprimento << 4 | simbolo
        l = comprimentos(g); v, t, c = 0, [0] * 256, {}
        for s in sorted(range(16), key=lambda s: (l[s], s)):
            c[s] = (v >> 8 - l[s], l[s]); t[v:v + (256 >> l[s])] = [l[s] << 4 | s] * (256 >> l[s]); v += 256 >> l[s]
        T += t; cod.append(c)
    assert all(c[0] == (0, 1) for c in cod[:1]), "o jogo conta com o bit 0 para a cor repetida"
    poe("u8", "gd_era_tab", T, 1, False); total = 0
    for f in R.glob("res/eras_*.bin"): f.unlink()
    for e, (C, L, M, P, fila) in enumerate(E):
        # a peca: 15 cores, quantos blocos, onde comeca cada fileira do mapa, onde comecam os bits, a fila de palpites de cada cor, o mapa, os bits
        b, m, linhas, v = Bits(), [], [], -1
        for k, s in P: b.poe(*cod[k][s])
        for y in range(28):                     # 00n = n + 1 vazias; 01n = n + 1 blocos novos; 1dff nnnn b = n + 1 blocos a partir de b, subindo ou descendo, virados f
            linhas.append(len(m)); m.append(v & 255); r = M[32 * y:32 * y + 32]; x = 0
            while x < 32:
                n = 1
                if r[x] < 0:
                    while x + n < 32 and r[x + n] < 0: n += 1
                    m.append(n - 1)
                elif r[x] == v + 1:
                    while x + n < 32 and r[x + n] == v + 1 + n: n += 1
                    m.append(64 | n - 1); v += n
                else:
                    d = 1 if x + 1 < 32 and r[x + 1] == r[x] + 1 and r[x + 1] != v + 1 else -1
                    while n < 16 and x + n < 32 and r[x + n] == r[x] + d * n and r[x + n] != v + 1 and r[x + n] >= 0: n += 1
                    m += [0x80 | (d < 0) << 6 | r[x] >> 11 << 4 | n - 1, r[x] & 255]
                x += n
        frente = 30 + 2 + 56 + 2 + 256; m += [0] * (len(m) & 1); p = []
        for v_ in [*(int(r) | int(g) << 5 | int(z) << 10 for r, g, z in C), len(L), *(frente + z for z in linhas), frente + len(m)]: p += [v_ >> 8, v_ & 255]
        p += [z for r in fila for z in (*r, 0)] + m + b.bytes(); assert len(p) - len(m) - len(b.bytes()) == frente
        (R / f"res/eras_{e}.bin").write_bytes(bytes(p)); total += len(p)
    m = [[sum(w(a + 2 * i) >> s & 31 for i in range(14)) // 14 for s in (0, 5, 10)] for a in [0x10FBE2 + w(0x11E9EF + 2 * n) for n in range(8, -1, -1)] + [0x10FD02]]
    poe("u16", "gd_tunel_medio", [r | g << 5 | b << 10 for r, g, b in m], 2); print("epocas:", total, "bytes em 5 pecas")

"""Procura o ajuste do chip do Mega Drive que chega mais perto dos harmonicos de uma amostra da ROM, ja com o filtro do aparelho.
Uso: python ferramentas/ajusta_timbre.py <amostra> <hertz tipico>[/segundos da nota] [amostra hertz ...]   -> linhas prontas para timbres.py
cheio = dois pares de operadores (canal inteiro); meio = um par (metade do canal 3; a metade b nao tem realimentacao)."""
import sys
import numpy as np
from amostras import brr, realce, dados

N, H = 512, 10
PESO = np.array([3, 3, 2.5, 2, 1.6, 1.3, 1, .8, .6, .5])


def alvo(s, hz, dura=None):
    """Harmonicos 2 a 10 em decibeis contra o 1o, com o reforco de agudos que o aparelho vai tirar."""
    x, laco = brr(s); c = dados(s)[1]
    y = np.tile(x[laco:], 4) if 0 < laco < len(x) and len(x) - laco < 3000 else x
    if dura and dura * hz / c < (laco or 1e9): y = x[:int(dura * hz / c)]        # nota curta: so ouve o comeco da amostra
    F, q = abs(np.fft.rfft(y * np.hanning(len(y)))) ** 2, np.fft.rfftfreq(len(y))
    h = np.arange(1, H + 1)
    p = np.array([F[(q > (k - .45) * c) & (q < (k + .45) * c)].sum() + 1e-9 for k in h])
    return 10 * np.log10(p / p.max()) + 20 * np.log10(realce(hz * h) / realce(hz)), PESO * (h * hz < 13000)


def par(fb, m1, tl, m2):
    """Amplitude dos harmonicos de modulador -> portadora (senoide cheia = 1)."""
    s = 2 * np.pi * m1 * np.arange(N * 6) / N; a = 10 ** (-tl * .75 / 20)
    if fb:
        o, y1, y2, g = np.zeros(len(s)), 0., 0., 4 * np.pi * 2. ** (fb - 7) * a
        for i in range(len(s)): o[i] = v = np.sin(s[i] + g * (y1 + y2) / 2); y2, y1 = y1, v
    else: o = np.sin(s)
    c = 2 * np.pi * np.arange(N * 6) / N
    return np.array([abs(np.fft.rfft(np.sin(m * c + 8 * np.pi * a * o)[-N:]))[1:H + 1] / (N / 2) for m in m2])


def tabela():
    t = {}
    for fb in range(7):
        for m1 in ((1, 2, 3) if fb else (1, 2, 3, 4, 5, 6)):
            for tl in range(14, 76, 3):
                M2 = (1,) if fb else (1, 2, 3, 4, 5)
                for m2, x in zip(M2, par(fb, m1, tl, M2)): t[fb, m1, tl, m2] = x
    return t


def ajusta(s, hz, T, dura=None):
    a, w = alvo(s, hz, dura); k = list(T); X = np.array([T[i] for i in k])
    def erro(P):                                # P = potencia dos harmonicos; o nivel geral e livre
        d = 10 * np.log10(P + 1e-9); d = np.clip(d, d.max(-1, keepdims=True) - 60, None)
        b = np.clip(a, -60, None); m = ((b - d) * w).sum(-1, keepdims=True) / w.sum()
        return np.sqrt(((d + m - b) ** 2 * w).sum(-1) / w.sum()), m[..., 0]
    e, m = erro(X ** 2); r = {}
    for nome, filtro in (("meio_a", lambda i: i[3] == 1), ("meio_b", lambda i: i[0] == 0)):
        j = min((j for j in range(len(k)) if filtro(k[j])), key=lambda j: e[j]); r[nome] = (e[j], k[j], X[j][0])
    A = [j for j in range(len(k)) if k[j][3] == 1]; B = [j for j in range(len(k)) if k[j][0] == 0]
    best = None
    for n in range(0, 52, 4):
        g = 10 ** (-n * .75 / 20)
        for sobe, desce in ((1, g), (g, 1)):
            P = (X[A][:, None] * sobe) ** 2 + (X[B][None] * desce) ** 2
            z, _ = erro(P); i = np.unravel_index(z.argmin(), z.shape)
            if best is None or z[i] < best[0]: best = (z[i], k[A[i[0]]], k[B[i[1]]], n if sobe < 1 else 0, n if desce < 1 else 0, np.sqrt(P[i][0]))
    r["cheio"] = best
    return a, r


if __name__ == "__main__":
    T = tabela()
    for s, hz in zip(sys.argv[1::2], sys.argv[2::2]):
        hz, _, dura = hz.partition('/')
        a, r = ajusta(int(s), float(hz), T, float(dura) if dura else None)
        print("amostra", s, "a", hz, "Hz; harmonicos", a.round().astype(int).tolist())
        for n, x in r.items(): print("   ", n, "erro %.1f dB" % x[0], x[1:-1], "1o harmonico %.2f" % x[-1])

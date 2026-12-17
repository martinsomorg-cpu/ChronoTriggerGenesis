"""Procura o timbre do chip que chega nos 14 primeiros harmonicos medidos na gravacao do SNES (out/harmonicos_NN.json, de comparar_vozes.py), e nao na amostra.
Harmonico a mais custa 3 vezes o que falta: sobra de agudo e o que soa como metal. Uso: python ferramentas/ajusta_real.py <musica>
tres = canal inteiro (CHIP "tres"); meio a / meio b = metades do canal 3 (b nao tem realimentacao)."""
import json, sys
from itertools import combinations
import numpy as np
from amostras import realce
N, h = 256, np.arange(1, 15)


def ouvido(f):                                  # curva A
    f2 = f * f; return 12194 ** 2 * f2 ** 2 / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2))


K = [(fb, m, tl) for fb in range(7) for m in range(1, 10) for tl in range(14, 80, 2)]       # modulador: realimentacao, multiplo, TL


def tabela():
    """multiplo da portadora -> harmonicos (com fase) para cada modulador de K; senoide cheia = 1."""
    fb, m1, tl = (np.array(x) for x in zip(*K)); a = 10 ** (-tl * .75 / 20); g = np.where(fb > 0, 4 * np.pi * 2. ** (fb - 7) * a, 0); y1 = y2 = np.zeros(len(K)); o = []
    for i in range(N * 8): v = np.sin(2 * np.pi * m1 * i / N + g * (y1 + y2) / 2); y2, y1 = y1, v; o.append(v)
    o = np.array(o).T[:, -N * 4:]; c = 2 * np.pi * np.arange(N * 4) / N
    return {m: np.fft.rfft(np.sin(m * c + 8 * np.pi * a[:, None] * o))[:, 4:57:4] / (2 * N) for m in range(1, 10)}


def erro(lista, amps):                          # amps(hz) -> potencia dos harmonicos ja depois do filtro do aparelho
    e, peso = 0, sum(n for *_, n in lista)
    for hz, alvo, n in lista:
        w = (ouvido(hz * h) / ouvido(np.array(1000.))) ** .6; a = 10 ** (np.array(alvo) / 10); P = amps(hz); P = P / P.sum(-1, keepdims=True) * a.sum()
        d = (P ** .3 - a ** .3) * w; e = e + n / peso * (np.where(d > 0, 3, 1) * d * d).sum(-1) / ((a ** .3 * w) ** 2).sum()
    return np.sqrt(e)


def procura(musica, minimo=9, mostra=True, mais=None):
    r_ = {}; mais = mais or {}         # mais[amostra] = quanto somar em cada harmonico do alvo (o que faltou na passada anterior)
    X, g, fb = tabela(), {}, np.array([k[0] for k in K]); db = lambda P: (10 * np.log10(P / P[0] + 1e-8)).round().astype(int)
    for nome, x in json.load(open("out/harmonicos_%02d.json" % musica)).items():
        if " P" not in nome and x["n"] > (2 if musica == 48 else minimo): g.setdefault(x["amostra"], []).append((x["hz"], (np.array(x["harm"]) + mais.get(x["amostra"], 0)).tolist(), x["n"]))
    for s, l in g.items():
        med = sum(n * 10 ** (np.array(a) / 10) for _, a, n in l) / sum(n for *_, n in l); alvo = np.sqrt(med / med[0]); R, r = [], abs(X[1][:, 0]); hz0 = l[0][0]
        r_[s] = {}; mostra and print("amostra", s, "SNES", *db(med))
        for algo in (5, 6):                     # 5 = o modulador mexe nas 3 portadoras; 6 = so na primeira
            for j, k in combinations(range(2, 10), 2):
                for dj in (0, 4):
                    for dk in (0, 4):
                        tj, tk = (int(max(0, round(-20 * np.log10(max(1e-3, alvo[i - 1])) / .75) + d)) for i, d in ((j, dj), (k, dk)))
                        Xj, Xk = (X[j], X[k]) if algo == 5 else (-1j * np.eye(14)[i - 1] * r[:, None] for i in (j, k))
                        def f(hz):              # cada portadora leva o realce da sua frequencia
                            R_ = realce(hz * h); return abs((X[1] * R_[0] + Xj * 10 ** (-tj * .0375) * R_[j - 1] + Xk * 10 ** (-tk * .0375) * R_[k - 1]) / R_) ** 2
                        e = erro(l, f); i = int(e.argmin()); R.append((e[i], algo, K[i], (1, j, k), (0, tj, tk), round(float(r[i]), 2), f(hz0)[i]))
        z = min(R, key=lambda z: z[0]); r_[s]["tres"] = (z[1], z[2], z[3], z[4], max(.05, z[5]))
        for z in sorted(R, key=lambda z: z[0])[:2]: mostra and print("   tres    erro %.3f" % z[0], *z[1:6], "|", *db(z[6]))
        f = lambda hz: abs(X[1] * realce(hz) / realce(hz * h)) ** 2; e = erro(l, f)
        for nome, q in (("meio a", fb >= 0), ("meio b", fb == 0)):
            i = np.where(q)[0][np.argmin(e[q])]; r_[s][nome[-1]] = ((*K[i], 1), max(.05, round(float(r[i]), 2)))
            for i in np.where(q)[0][np.argsort(e[q])[:3]]: mostra and print("   %s  erro %.3f" % (nome, e[i]), (*K[i], 1), round(float(r[i]), 2), "|", *db(f(hz0)[i]))
    return r_


if __name__ == "__main__": procura(int(sys.argv[1]))

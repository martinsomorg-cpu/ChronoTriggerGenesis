"""Afinacao de cada instrumento, voz por voz: centesimos de semitom acima da nota prevista, no SNES e no nosso. A diferenca (S - M) vai somada em AFINA (musica.py).
Uso: python ferramentas/afina_vozes.py <musica> [prefixo do npy]  (mesmos arquivos de comparar_vozes.py)"""
import sys
import numpy as np
A = sys.argv; n = int(A[1]); sys.argv = A[:]
import comparar_vozes as C
M, T, PRE = C.M, C.T, C.PRE


def tom(y, f, hz):                              # media dos harmonicos 1 a 3, pesada pela forca: um so engana quando ha eco ou outra nota
    L = 1 << 17; F = abs(np.fft.rfft(y * np.hanning(len(y)), L)); q = np.fft.rfftfreq(L, 1 / f); r = []
    for h in (1, 2, 3):
        s = (q > hz * h * .96) & (q < hz * h * 1.04); j = np.where(s)[0][F[s].argmax()]; a, b, c = np.log(F[j - 1:j + 2] + 1e-9)
        r.append((1200 * np.log2((j + (a - c) / (2 * (a - 2 * b + c))) * f / L / (hz * h)), F[j]))
    return r[0][0] if r[0][1] > .5 * max(x[1] for x in r) else max(r, key=lambda x: x[1])[0]


S_, M_ = ([(*(C.le("out/snes_%02d_%d.wav" % (n, v)) if q == "S" else (np.load(PRE + "%d.npy" % v), 44100)), M.notas(C.m, v)) for v in C.SOLO] for q in "SM")
(oa, _), (ob, _) = C.atraso(S_[:6], C.base(S_)), C.atraso(M_[:6], C.base(M_)); falta = {}; S_, M_ = dict(zip(C.SOLO, S_)), dict(zip(C.SOLO, M_))
for v in C.SOLO:
    g = {}
    for x in S_[v][2]:
        if not x.bateria and x[1] * T > .12: g.setdefault(x[3], []).append(x)
    for i, X in g.items():
        r = []
        for (x, f, _), o in ((S_[v], oa), (M_[v], ob)):
            L = []
            for z in X[:60]:
                t = z[0] * T; t += o(t) + .02; y = x[int(t * f):int((t + min(z[1] * T - .04, 1.5)) * f)].mean(1)
                if len(y) > .08 * f and y.std() > 8: L.append(tom(y, f, z[2]))
            r.append((np.median(L), np.percentile(L, 75) - np.percentile(L, 25)) if L else (0, 0))
        if r[0][1] < 25 and r[1][1] < 25 and abs(r[0][0] - r[1][0]) < 70: falta["%d %s" % (v, hex(i))] = float(r[0][0] - r[1][0])
        print("voz %d %s amostra %2d n=%3d | SNES %+5.0f (varia %2.0f) | MD %+5.0f (varia %2.0f) | falta %+.0f" % (v, hex(i), X[0].amostra, len(X), *r[0], *r[1], r[0][0] - r[1][0]))
import json; json.dump(falta, open("out/afina_%02d.json" % n, "w"))

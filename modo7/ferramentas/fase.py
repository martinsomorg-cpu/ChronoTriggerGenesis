"""De quantos quadros a imagem do Mega esta adiantada ou atrasada, foto a foto: procura, de -12 a +12, o quadro do Mega mais parecido com cada foto do SNES.  python fase.py CENA [so linhas y0 y1]"""
import sys
CE = sys.argv[1]; Y = [int(x) // 16 for x in sys.argv[2:4]] or [0, 14]
from md import *
import numpy as np, filme_md, collections
bl = lambda f: np.asarray(f, np.float32)[:224, :256].reshape(28, 8, 32, 8, 3).mean((1, 3))[Y[0]*2:Y[1]*2]
def fm(): i, w, h, p = est["img"]; x = np.frombuffer(i, "<u2").reshape(h, p // 2)[:224, :256].astype(int); return np.stack([(x >> 11) * 255 // 31, (x >> 5 & 63) * 255 // 63, (x & 31) * 255 // 31], -1)
u = lambda s, o=0: C.c_uint16.from_address(ram + simb[s] + o); P = filme_md.FILMES[CE]["partes"]; a, fim = P[0][1], P[-1][2]; z = filme_md.abre(CE); G = {}
for _ in range(45): u("pede_cena").value = int(CE, 16); roda(1)
u("pede_cena").value = 0
while True:
    t = (u("vtimer", 2).value - u("filme_t0").value & 0xFFFF) + a
    if t >= fim - 1: break
    G[t] = bl(fm()); roda(1)
for tp, x, y in P:
    L = []
    for q, f in zip(z["fq"].tolist(), z["foto"]):
        if not x + 20 <= q < y - 20: continue
        S = bl(f); e = [np.abs(S - G[q + d]).mean() if q + d in G else 1e9 for d in range(-12, 13)]
        if S.std() > 8 and max(v for v in e if v < 1e9) - min(e) > 1.5: L.append((q, int(np.argmin(e)) - 12, min(e), e[12]))
    if L: d = np.array([l[1] for l in L]); print("FASE", CE, tp, x, y, "fotos", len(L), "mediana", np.median(d), "faixa 5-95%", np.percentile(d, [5, 95]), "erro no melhor %.1f, no zero %.1f" % (np.mean([l[2] for l in L]), np.mean([l[3] for l in L])), collections.Counter(d.tolist()).most_common(9))
np.save(OUT/f"fase_{CE}.npy", np.array(L))

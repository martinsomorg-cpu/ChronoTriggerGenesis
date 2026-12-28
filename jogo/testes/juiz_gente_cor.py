"""Cor de cada personagem contra o SNES, nas fotos ja tiradas pelos juizes.
Uso: python -B testes/juiz_gente_cor.py PASTA_DE_MEDIDAS [saida.txt]
Para cada foto, cada mancha de gente (mascara g) e comparada pela paleta: cada cor do SNES procura a mais parecida que o nosso usa na mesma mancha.
O erro e a distancia media (0 a 255) menos a que o Mega Drive teria de qualquer jeito (cor arredondada para os 8 graus)."""
import re, sys, glob, os, collections
import numpy as np
from PIL import Image
CORR = float(os.environ.get("CORR", .6)); P = sys.argv[1]; D = collections.defaultdict(set)
for f in glob.glob(P + "/fotos/*_g*.png"):
    m = re.match(r"(\d+_\d+_\d+)_g(\d+)\.png", os.path.basename(f))
    if m: D[m[1]].add(int(m[2]))
W = np.array([.55, .75, .45]); G = np.array([0, 49, 90, 130, 173, 206, 230, 255])
def manchas(g):
    """[(fatia, mascara)] das manchas ligadas, em quadrados de 4 pontos"""
    q = g[:224, :256].reshape(56, 4, 64, 4).any((1, 3)); visto = np.zeros_like(q); L = []
    for y, x in zip(*np.nonzero(q)):
        if visto[y, x]: continue
        F = [(y, x)]; visto[y, x] = 1; M = np.zeros_like(q)
        while F:
            a, b = F.pop(); M[a, b] = 1
            for c in range(max(a - 1, 0), min(a + 2, 56)):
                for d in range(max(b - 1, 0), min(b + 2, 64)):
                    if q[c, d] and not visto[c, d]: visto[c, d] = 1; F.append((c, d))
        ys, xs = np.nonzero(M); sl = (slice(ys.min() * 4, ys.max() * 4 + 4), slice(xs.min() * 4, xs.max() * 4 + 4))
        L.append((sl, (M.repeat(4, 0).repeat(4, 1) & g)[sl]))
    return L
def abre(f): return np.asarray(Image.open(f).convert("RGB").crop((0, 0, 256, 224))).astype(int)
R, fora = [], set()
for p in sorted(D, key=lambda q: [int(v) for v in q.split("_")]):
    pior = {}
    for k in sorted(D[p]):
        try: s, m, g = (abre(f"{P}/fotos/{p}_{l}{k}.png") for l in "smg")
        except OSError: continue
        for sl, q in manchas(g[..., 0] > 0):
            if q.sum() < 120 or sl[0].stop - sl[0].start > 80: continue
            a, na = np.unique(s[sl][q], axis=0, return_counts=True); b, nb = np.unique(m[sl][q], axis=0, return_counts=True); b = b[nb >= 2]
            if not len(b) or s[sl][q].std() < 8: continue
            d = np.sqrt((((a[:, None] - b[None]) * W) ** 2).sum(2)).min(1)
            if not np.corrcoef(s[sl][q].mean(1), m[sl][q].mean(1))[0, 1] >= CORR:
                # nao parece a mesma figura. Se cada cor do SNES vira sempre a mesma cor nossa, o desenho e o mesmo e a cor e que esta errada (provado com a paleta invertida de proposito, 27/12);
                # senao, quem andou para outro lugar ou esta em outra pose: juiz_gente.py ve isso
                va = dict((tuple(c), i) for i, c in enumerate(a.tolist())); vira = [collections.Counter() for _ in a]
                for x, y in zip(map(tuple, s[sl][q].tolist()), map(tuple, m[sl][q].tolist())): vira[va[x]][y] += 1
                puro = sum(v.most_common(1)[0][1] for v in vira) / q.sum(); par = np.array([v.most_common(1)[0][0] for v in vira])
                if puro < .8 or len(np.unique(par, axis=0)) < 4: fora.add((p, sl[1].start, sl[0].start)); continue
                d = np.sqrt((((a - par) * W) ** 2).sum(1))
            t = np.sqrt((((a - G[np.abs(a[..., None] - G).argmin(2)]) * W) ** 2).sum(1))
            e = float((np.maximum(d - t, 0) * na).sum() / na.sum())
            c = (sl[1].start + sl[1].stop >> 1, sl[0].start + sl[0].stop >> 1); ch = (round(c[0] / 24), round(c[1] / 24))
            pior.setdefault(ch, []).append((e, c, k))
    # vale a mediana das fotos: passar por cima de outra coisa numa foto so nao conta
    for ch, v in pior.items():
        if len(v) >= 3 or len(D[p]) < 3: v.sort(); e, c, k = v[len(v) // 2]; R.append((e, p, c, k))
R.sort(reverse=True); o = open(sys.argv[2] if len(sys.argv) > 2 else P + "/gente_cor.txt", "w")
for e, p, c, k in R: print(f"{e:5.1f} {p} em {c[0]},{c[1]} foto {k}", file=o)
o.close(); E = np.array([r[0] for r in R])
ce = {r[1].split("_")[0] for r in R if r[0] > 12}
print(f"est {len(R)} personagens em {len(D)} pontos | erro medio {E.mean():.1f} | acima de 12: {(E > 12).sum()} em {len(ce)} cenas | acima de 20: {(E > 20).sum()} | manchas em outra pose ou lugar, sem cor comparada: {len(fora)}")

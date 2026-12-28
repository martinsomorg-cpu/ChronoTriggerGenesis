"""Tom puxado: para que lado a nossa cor foge do SNES, cena por cena. So le as fotos e os placares que o juiz de cenas ja deixou; nao roda jogo nenhum (5 s).
Uso: python regua_tom.py PASTA [PASTA ...] > lista.txt     (PASTA = saida do juiz_cenas, com placar_m.txt e fotos/)
Vale para blocos de 16x16 com claridade parecida nas duas fotos. Acima de 4 o olho ve. Fundo de uma cor so pode estar no limite do console: conferir antes de mexer."""
import re, sys, collections
import numpy as np
from PIL import Image
R = collections.defaultdict(list); f = lambda q: np.asarray(Image.open(q).convert("RGB"), float)[:208, :256].reshape(13, 16, 16, 16, 3).mean((1, 3))
for P in sys.argv[1:]:
    for l in open(P + "/placar_m.txt", encoding="utf8", errors="replace"):
        m = re.match(r"cena (\d+) em (\d+),(\d+):.*fotos (\d),(\d)", l)
        if not m: continue
        n, x, y, s, k = m.groups()
        try: X, Y = f(f"{P}/fotos/{n}_{x}_{y}_s{s}.png"), f(f"{P}/fotos/{n}_{x}_{y}_m{k}.png")
        except OSError: continue
        d = Y - X; ok = (X.sum(2) > 90) & (abs(d.mean(2)) < 15)
        if ok.sum() < 60: continue
        t = (d - d.mean(2, keepdims=True))[ok].mean(0); R[int(n)].append((float((t ** 2).sum() ** .5), t.round(1).tolist(), f"{x},{y}"))
T = sorted(((float(np.median([a[0] for a in L])), n, max(L)) for n, L in R.items()), reverse=True)
print(len(T), "cenas medidas | acima de 4:", sum(t[0] > 4 for t in T))
for v, n, (a, c, p) in T:
    if v > 3: print(f"cena {n}: {v:.1f} | pior em {p}: {a:.1f}, RGB {c}")

"""Folha para olhar as pessoas de um grupo de cenas: em cima como no SNES, embaixo com as cores do Mega Drive. Uso: folha_gente.py 5_439"""
import sys, glob, pickle
import numpy as np
from PIL import Image
from rom import Personagem
from cores import CLARO, distancias
from pathlib import Path
R = Path(__file__).resolve().parent.parent
d = pickle.loads(Path(max(glob.glob(str(R / f"out/grupo_{sys.argv[1]}_*.pkl")), key=lambda f: Path(f).stat().st_mtime)).read_bytes())
pals = [d.pal[0], d.pal[1], d.gente]
from cena_grande import cor_hero1
pals.append(cor_hero1())
cols = []
for (t, n), e in d.erro.items():
    p = Personagem(t, n); D = distancias(p.cor[:13]); im = np.full((2, 56, 48, 3), .45); q = {k: v for k, v in p.quadro(0).items() if 0 < v < 13}
    uso = np.bincount(list(q.values()), minlength=13); k = min(range(4), key=lambda k: uso @ D[:, pals[k]].min(1) * (1 if k == 2 else 1.02)); m = [pals[k][j] for j in D[:, pals[k]].argmin(1)]
    for (x, y), v in q.items():
        if -24 <= x < 24 and -50 <= y < 6: im[0, y + 50, x + 24], im[1, y + 50, x + 24] = p.cor[v] / 31, CLARO[m[v]]
    cols.append(np.vstack(im))
while len(cols) % 12: cols.append(np.zeros_like(cols[0]))
g = np.vstack([np.hstack(cols[i:i + 12]) for i in range(0, len(cols), 12)])
Image.fromarray((g * 255).clip(0, 255).astype(np.uint8)).resize((g.shape[1] * 3, g.shape[0] * 3), 0).save(R / "out/z1.png")
print({k: round(float(v)) for k, v in d.erro.items()})

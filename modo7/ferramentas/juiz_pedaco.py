"""Pedacos da tela que ficam errados por varias fotos seguidas (letras pretas, desenho estragado, coisa que sobra ou falta): a media da tela nao ve.  python juiz_pedaco.py pares_X.npz ... [--folha saida.png]
Quadrados de 16 x 16; erro = diferenca da cor media do quadrado, na melhor de 9 posicoes vizinhas (2 pontos para cada lado). PEDACO = quadrado acima de LIMITE em SEGUIDAS fotos ou mais."""
import sys, numpy as np
from pathlib import Path
LIMITE, SEGUIDAS = 18., 4; a = sys.argv[1:]; folha = a[a.index("--folha") + 1] if "--folha" in a else None; V = []
def media(X): return X.reshape(14, 16, 16, 16, 3).mean((1, 3))
for f in [x for x in a if x.endswith(".npz")]:
    z = np.load(f); S, M, k = z["S"], z["M"], z["k"]; seg = np.zeros((14, 16), int); pior = np.zeros((14, 16)); R = []; n = 0; tot = np.zeros((14, 16), int)
    for i in range(len(k)):
        s = S[i].astype(np.float32); m = M[i].astype(np.float32); ms = media(s); e = np.min([np.abs(media(np.roll(m, (dy, dx), (0, 1))) - ms).mean(-1) for dy in (-2, 0, 2) for dx in (-2, 0, 2)], 0); ruim = e > LIMITE; tot += ruim
        acaba = ~ruim & (seg >= SEGUIDAS)
        for y, x in zip(*np.nonzero(acaba)): R.append((seg[y, x], x * 16, y * 16, int(k[i - seg[y, x]]), int(k[i - 1]), float(pior[y, x])))
        seg = np.where(ruim, seg + 1, 0); pior = np.where(ruim, np.maximum(pior, e), 0)
    for y, x in zip(*np.nonzero(seg >= SEGUIDAS)): R.append((seg[y, x], x * 16, y * 16, int(k[len(k) - seg[y, x]]), int(k[-1]), float(pior[y, x])))
    R.sort(reverse=True); nome = Path(f).stem[6:]; print(f"PEDACO {nome}: {len(R)} em {len({r[1:3] for r in R})} lugares; piores (fotos, x, y, de, ate, erro):", [(int(n), int(x), int(y), d, t, round(e)) for n, x, y, d, t, e in R[:7]])
    for n, x, y, d, t, e in R[:3]: i = int(np.abs(k - (d + t) // 2).argmin()); V.append((nome, np.concatenate([S[i], M[i]], 1).copy(), x, y))
if folha and V:
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (3 * 516, -(-len(V) // 3) * 228)); d = ImageDraw.Draw(im)
    for q, (n, p, x, y) in enumerate(V):
        X, Y = q % 3 * 516, q // 3 * 228; im.paste(Image.fromarray(p), (X, Y)); [d.rectangle((X + x + o, Y + y, X + x + o + 15, Y + y + 15), outline=(255, 255, 0)) for o in (0, 256)]; d.text((X + 2, Y + 2), n, fill=(0, 255, 0))
    im.save(folha)

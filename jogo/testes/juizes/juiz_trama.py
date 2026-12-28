"""Os dois pontos cegos dos juizes de imagem: quadriculado (trama) e coisa parada que no SNES se mexe.  25/12/2026
Os outros juizes tiram a media de quadrados de 8 ou 16 pontos: a trama some na media, e um fundo que rola muda pouco.
python juiz_trama.py cenas PASTA [letra]     fotos de juiz_cenas.py            -> PASTA/trama.txt, trama.png
python juiz_trama.py pares ARQ.npz ...       pares S e M (N x 224 x 256 x 3)   -> uma linha por arquivo
trama = % das celulas de 8 x 8 com xadrez ou listra de 1 ponto mais forte que no SNES (mais de 5 de 255 acima da celula mais forte em volta)
parado = % das celulas que mudam no SNES entre as fotos e que no nosso nao mudam nada; a mais = o contrario"""
import sys, re
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
PESO = np.array([.3, .59, .11], np.float32)
yy, xx = np.mgrid[:224, :256]; ONDAS = [(-1.) ** (xx + yy), (-1.) ** xx, (-1.) ** yy]
def trama(f):
    """amplitude da alternancia de ponto em ponto, por celula: em 4 partes de 4 x 4 para o desenho grande nao contar"""
    g = np.asarray(f, np.float32)[:224, :256] @ PESO; g = g - (np.roll(g, 2, 0) + np.roll(g, -2, 0) + np.roll(g, 2, 1) + np.roll(g, -2, 1)) / 4 * 0
    r = [np.abs((g * o).reshape(56, 4, 64, 4).mean((1, 3))).reshape(28, 2, 32, 2).min((1, 3)) for o in ONDAS]; return np.max(r, 0)      # min: a celula inteira tem de ser trama, nao uma borda
def volta(m): p = np.pad(m, 1, mode="edge"); return np.max([p[i:i + m.shape[0], j:j + m.shape[1]] for i in range(3) for j in range(3)], 0)
def excesso(s, m): return trama(m) - volta(trama(s)) > 5
def anda(F, lim=6):
    """celulas em que alguma foto difere da anterior"""
    F = np.asarray(F, np.float32); d = np.abs(F[1:] - F[:-1]).max(-1); return (d.reshape(len(d), 28, 8, 32, 8) > lim).mean((2, 4)).max(0) > .03
if __name__ == "__main__":
    if sys.argv[1] == "pares":
        for a in sys.argv[2:]:
            z = np.load(a); S, M = z["S"], z["M"]; e = np.stack([excesso(s, m) for s, m in zip(S, M)]); t = e.mean((1, 2)) * 100; k = int(t.argmax()); print("%-28s trama: media %.1f%%, pior %.0f%% (foto %d)" % (Path(a).stem, t.mean(), t.max(), z["k"][k] if "k" in z else k))
        sys.exit()
    P = Path(sys.argv[2]); L = sys.argv[3] if len(sys.argv) > 3 else "m"; from collections import defaultdict; D = defaultdict(dict)
    for f in (P / "fotos").glob("*.png"):
        if m := re.match(r"(\d+)_(\d+)_(\d+)_([a-z])(\d)$", f.stem): D[tuple(map(int, m.group(1, 2, 3)))].setdefault(m[4], []).append(f)
    def um(p):
        d = D[p]
        if not d.get("s") or not d.get(L): return None
        S, M = [[np.asarray(Image.open(f).convert("RGB"))[:224, :256] for f in sorted(d[l])] for l in ("s", L)]; G = np.max([np.asarray(Image.open(f).convert("L"))[:224, :256] for f in d.get("g", [])], 0) if d.get("g") else np.zeros((224, 256)); g = volta(G.reshape(28, 8, 32, 8).max((1, 3))) > 0
        t = excesso(S[0], M[0]) & excesso(S[-1], M[-1]); a, b = anda(S), anda(M); f = ~g; return p, 100 * t.mean(), 100 * (a & ~volta(b.astype(float)).astype(bool) & f).mean(), 100 * (b & ~volta(a.astype(float)).astype(bool) & f).mean(), S[0], M[0], t, a & f, b & f
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as ex: R = [r for r in ex.map(um, sorted(D)) if r]
    R.sort(key=lambda r: -max(r[1:4]))
    with open(P / "trama.txt", "w") as f:
        for r in R: print("cena %d em %d,%d:" % r[0], "trama %.1f%% parado %.1f%% a mais %.1f%%" % r[1:4], file=f)
    print(len(R), "pontos | trama acima de 2%:", sorted({r[0][0] for r in R if r[1] > 2}), "| parado acima de 2%:", sorted({r[0][0] for r in R if r[2] > 2}), "| mexe a mais acima de 2%:", sorted({r[0][0] for r in R if r[3] > 2}))
    v, T = set(), []
    for r in R:
        if r[0][0] in v or max(r[1:4]) <= 2: continue
        v.add(r[0][0]); T.append(r)
    im = Image.new("RGB", (3 * 524, 240 * max(1, -(-len(T[:18]) // 3)))); d = ImageDraw.Draw(im)
    for i, r in enumerate(T[:18]):
        X, Y = i % 3 * 524, i // 3 * 240; im.paste(Image.fromarray(r[4]), (X, Y)); im.paste(Image.fromarray(r[5]), (X + 258, Y)); d.text((X + 3, Y + 226), "cena %d (%d,%d) SNES|nossa" % r[0] + " trama %.0f parado %.0f a mais %.0f" % r[1:4], fill=(255, 255, 0))
    im.save(P / "trama.png")

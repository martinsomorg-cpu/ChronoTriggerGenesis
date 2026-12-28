"""juiz_liso.py PASTA : quadrados de 8x8 lisos no nosso onde o SNES tem desenho e o vizinho, com as mesmas cores no SNES, saiu com desenho no nosso (112: a sombra do paredao).
A media da imagem nao ve isto: a cor media ate melhora. Le as fotos que o juiz de imagem ja tirou (PASTA/fotos) e grava PASTA/liso.json: {cena: {"x,y": quadrados}}"""
import sys, re, json; from pathlib import Path; import numpy as np; from PIL import Image; from multiprocessing import Pool
P = Path(sys.argv[1])
def mede(l):
    m = re.match(r"cena (\d+) em (\d+),(\d+): .*fotos (\d+),(\d+)", l)
    if not m: return None
    n, x, y, ks, km = m.groups(); f = lambda l, k: np.asarray(Image.open(P / f"fotos/{n}_{x}_{y}_{l}{k}.png").convert("RGB"), np.float32)[:224, :256]
    try: s, o = f("s", ks), f("m", km); g = np.asarray(Image.open(P / f"fotos/{n}_{x}_{y}_g{ks}.png").convert("L"))[:224, :256] > 0
    except FileNotFoundError: return None
    e = re.search(r"encaixe (-?\d+),(-?\d+)", l); dx, dy = map(int, e.groups()) if e else (0, 0); o = np.roll(o, (-dy, -dx), (0, 1)) if (dx or dy) else o
    melhor = (0, 0, 0)
    for oy in range(8):
        for ox in range(8):
            H, W = (224 - oy) // 8, (256 - ox) // 8; c = lambda a: a[oy:oy + H * 8, ox:ox + W * 8].reshape(H, 8, W, 8, -1).transpose(0, 2, 1, 3, 4).reshape(H, W, 64, -1)
            O, Z, G = c(o), c(s), c(g[..., None])[..., 0].any(-1); liso = (O == O[:, :, :1]).all((2, 3))
            if liso.sum() <= melhor[0]: continue
            dv = Z.std(2).max(-1); me = Z.mean(2); t = liso & (dv > 3.5) & ~G; r = np.zeros_like(t); viz = ~liso & ~G & (dv > 3.5) & (O.std(2).max(-1) > 6)
            for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                V = np.roll(viz, (a, b), (0, 1)); M = np.roll(me, (a, b), (0, 1)); D = np.roll(dv, (a, b), (0, 1)); r |= t & V & (np.abs(M - me).max(-1) < 9) & (np.abs(D - dv) < dv * .5)
            r[0] = r[-1] = False; r[:, 0] = r[:, -1] = False
            melhor = (int(liso.sum()), int(r.sum()), 0)
    return int(n), f"{x},{y}", melhor[1]
if __name__ == "__main__":
    L = (P / "placar_m.txt").read_text("utf8", "replace").splitlines(); R = {}
    with Pool(8) as p:
        for r in p.imap_unordered(mede, L, 4):
            if r: R.setdefault(r[0], {})[r[1]] = r[2]
    (P / "liso.json").write_text(json.dumps(R)); T = sorted(((v, c, k) for c, d in R.items() for k, v in d.items()), reverse=True)
    print("est", sum(map(len, R.values())), "pontos;", sum(v > 8 for v, _, _ in T), "com mais de 8 quadrados lisos:", T[:30])

"""juiz_pisca.py PASTA : a area que pisca inteira no nosso e no SNES so brilha miudo (a cachoeira da 142: branca e cinza, a cada poucos quadros).  27/12/2026
O juiz de animacao conta ladrilhos que mexem, e la os dois mexem; aqui conta a MEDIA de blocos de 16 x 16 ao longo das fotos seguidas (PASTA/fotos, s0.. e m0..), fora de quem anda.
Reprova o bloco cuja claridade ou cor balanca, no nosso, 2,3 (o que o olho nota) alem do que balanca no SNES. Grava PASTA/pisca.json: {cena: {"x,y": [blocos, pior]}}"""
import sys, re, json; from pathlib import Path; import numpy as np; from PIL import Image; from multiprocessing import Pool
P = Path(sys.argv[1]); LIMITE = 6
def lab(c):
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); X = c @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / [.9505, 1, 1.089]
    f = np.where(X > .008856, np.cbrt(X), 7.787 * X + 16 / 116); return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
def mede(t):
    n, x, y = t; b = P / "fotos"
    def le(l):
        F = []
        for k in range(12):
            f = b / f"{n}_{x}_{y}_{l}{k}.png"
            if f.exists(): F.append(np.asarray(Image.open(f).convert("RGB"), np.float64)[:224, :256] / 255)
        return np.stack(F) if len(F) > 2 else None
    s, m = le("s"), le("m")
    if s is None or m is None or s.shape[1:] != (224, 256, 3) or m.shape[1:] != (224, 256, 3): return n, f"{x},{y}", 0, 0.
    bl = lambda q: lab(q.reshape(len(q), 14, 16, 16, 16, 3).mean((2, 4))); a, c = bl(s), bl(m); sw = lambda q: np.sqrt(((q - q.mean(0)) ** 2).sum(-1).mean(0))
    g = np.zeros((224, 256), bool)
    for k in range(12):
        f = b / f"{n}_{x}_{y}_g{k}.png"
        if f.exists(): g |= np.asarray(Image.open(f).convert("L"))[:224, :256] > 0
    livre = ~g.reshape(14, 16, 16, 16).any((1, 3)); mexe = lambda q: (np.abs(np.diff(q, axis=0)).max(-1) > .01).mean()
    # dois blocos de folga em volta do heroi (no nosso ele nao tem mascara); tela que rola inteira nao entra
    livre[5:9, 6:10] = False
    def vaivem(q):                                          # quantas vezes o bloco volta atras, com passo que o olho nota: clarao e escurecer do roteiro vao e voltam uma vez so
        d = np.diff(q, axis=0); g = np.sqrt((d ** 2).sum(-1)); return ((d[1:] * d[:-1]).sum(-1) < -.5 * g[1:] * g[:-1]).__and__(np.minimum(g[1:], g[:-1]) > 1.5).sum(0)
    d = (sw(c) - 1.5 * sw(a)) * livre; r = (d > 2.3) & (vaivem(c) >= 2) & (vaivem(a) < 2); d = d * r; return n, f"{x},{y}", int(r.sum()), float(d.max())
if __name__ == "__main__":
    L = {tuple(map(int, q.groups())) for f in (P / "fotos").glob("*_m0.png") if (q := re.match(r"(\d+)_(\d+)_(\d+)_m0", f.name))}; R = {}
    with Pool(6) as p:
        for n, k, v, q in p.imap_unordered(mede, sorted(L), 8): R.setdefault(n, {})[k] = [v, round(q, 1)]
    (P / "pisca.json").write_text(json.dumps(R)); T = sorted(((v, n, k, q) for n, d in R.items() for k, (v, q) in d.items() if v > LIMITE), reverse=True)
    print("est", len(L), "pontos;", len({t[1] for t in T}), "cenas com area que pisca so no nosso:", " ".join(f"{n}@{k}:{v}({q})" for v, n, k, q in T[:60]))

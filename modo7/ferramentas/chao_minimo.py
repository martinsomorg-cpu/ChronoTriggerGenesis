"""A que distancia do maximo do Mega Drive esta o chao que gira?  Tres numeros por foto, em Lab, so no chao (sem motos nem placar), ponto a ponto e na media de 2 x 2:
hoje = a imagem do motor contra a do SNES; formato = o menor erro possivel com as mesmas fileiras, os mesmos pontos de 2 e as mesmas 15 cores daquela foto;
cores = cada ponto da tela na cor mais perto entre todas as do console (normal e sombra), sem fileira nem paleta: piso que ninguem passa.
idade = o melhor desenho no formato, mas da cena de 2 e de 4 quadros antes: o motor mostra 14 a 18 imagens por segundo, e o SNES, 60. E o piso de verdade nessa velocidade.
python chao_minimo.py out/juiz/pares_vitoria.npz [quantas fotos] [--folha saida.png]"""
import sys, numpy as np
from pathlib import Path
A72 = [2] * 36 + [3, 3, 2] * 12
def lab(x):
    x = np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4); m = x @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / np.array([.9505, 1, 1.089])
    f = np.where(m > .008856, np.cbrt(m), 7.787 * m + 16 / 116); return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
NIV = [[0, 49, 87, 119, 146, 174, 206, 255], [0, 27, 49, 71, 87, 103, 119, 130]]; TODAS = np.array([(r, g, b) for N in NIV for r in N for g in N for b in N]) / 255; TL = lab(TODAS)
def perto(im):                                  # cada ponto na cor mais perto entre todas
    c, i = np.unique((im * 255).round().astype(int).reshape(-1, 3), axis=0, return_inverse=True); return TODAS[((lab(c / 255)[:, None] - TL[None]) ** 2).sum(-1).argmin(1)][i.ravel()].reshape(im.shape)
def encaixa(M):
    """Onde comecam as fileiras desta foto e que linhas estao 1 ponto para o lado: as que deixam cada celula de cor mais igual na imagem do motor."""
    melhor = None; B = np.cumsum([0] + A72)
    for y0 in range(40, 84):
        ls = [(y0 + a, y0 + b) for a, b in zip(B, B[1:]) if y0 + b <= 224]; r = np.mean([(M[a:b - 1, 2:250] == M[a + 1:b, 2:250]).all(-1).mean() if 0 else max((M[a, 2:250] == M[a + 1, 2:250]).all(-1).mean(), (M[a, 2:250] == M[a + 1, 3:251]).all(-1).mean(), (M[a, 3:251] == M[a + 1, 2:250]).all(-1).mean()) for a, b in ls])
        if melhor is None or r > melhor[0]: melhor = (r, y0, ls)
    return melhor
def mede(S, M, alvo=None):
    """alvo: a foto do SNES com que se compara (a de agora), quando S e uma mais velha"""
    r, y0, ls = encaixa(M); S, M = S / 255., M / 255.; chao = (M[y0:] * 255).round().astype(int).reshape(-1, 3); c, n = np.unique(chao, axis=0, return_counts=True); P = c[np.argsort(-n)[:15]] / 255; PL = lab(P)
    a, b = np.triu_indices(len(P)); PM = lab((P[a] + P[b]) / 2); F = M.copy(); G = M.copy(); v = np.zeros((224, 256), bool); ok = (np.abs(M[:, :, None] - P[None, None]).sum(-1) < .01).any(-1)
    for l0, l1 in ls:
        x = np.zeros(l1 - l0, int)
        for j in range(1, l1 - l0): x[j] = max((0, 1, -1), key=lambda s: (M[l0, 4:248] == M[l0 + j, 4 + s:248 + s]).all(-1).mean())
        cx = np.arange(4, 250)                  # ponto da textura -> coluna em cada linha
        q = np.stack([S[l0 + j, cx + x[j]] for j in range(l1 - l0)]); QL = lab(q); e = ((QL[:, :, None] - PL[None, None]) ** 2).sum(-1); k = np.sqrt(e).sum(0).argmin(1)     # ponto a ponto: a cor que menos erra na coluna da fileira
        m = lab(q.reshape(l1 - l0, -1, 2, 3).mean((0, 2))); z = ((m[:, None] - PM[None]) ** 2).sum(-1).argmin(1); par = np.stack([P[a[z]], P[b[z]]], 1).reshape(-1, 3)      # na media: o par de cores que mais acerta a celula
        for j in range(l1 - l0): F[l0 + j, cx + x[j]] = P[k]; G[l0 + j, cx + x[j]] = par; v[l0 + j, 6:246] = ok[l0 + j, 6:246]
    S = S if alvo is None else alvo / 255.; C = perto(S) if alvo is None else S; e1 = lambda x: np.sqrt(((lab(x) - lab(S)) ** 2).sum(-1))[v].mean(); h = lambda x: x.reshape(112, 2, 128, 2, -1).mean((1, 3)); v2 = v.reshape(112, 2, 128, 2).all((1, 3)); e2 = lambda x: np.sqrt(((lab(h(x)) - lab(h(S))) ** 2).sum(-1))[v2].mean()
    return (r, e1(M), e1(F), e1(C), e2(M), e2(G), e2(C)), (S, M, F, G)
if __name__ == "__main__":
    z = np.load(sys.argv[1]); nome = Path(sys.argv[1]).stem.replace("pares_", ""); n = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 40
    q = [i for i in range(len(z["k"])) if np.percentile(z["S"][i][:192], 99.5) > 190]; q = q[::max(1, len(q) // n)]; S, M = z["S"], z["M"]; R = []; folha = []
    for i in q:
        r, im = mede(S[i], M[i])
        v = [np.nonzero(z["k"] == z["k"][i] - d)[0] for d in (2, 4)]
        if r[0] > .8 and all(len(x) for x in v): R.append((int(z["k"][i]),) + r + tuple(mede(S[x[0]], M[i], S[i])[0][5] for x in v)); folha.append((r[1] - r[2], im))
    R = np.array(R); m = R[:, 1:].mean(0); print(f"CHAO {nome}: {len(R)} fotos de {len(q)}; ponto a ponto: hoje {m[1]:.2f}, formato {m[2]:.2f}, cores {m[3]:.2f}; em 2 x 2: hoje {m[4]:.2f}, formato {m[5]:.2f}, cores {m[6]:.2f}, idade {m[7]:.2f} (2 quadros) e {m[8]:.2f} (4); pior distancia em 2 x 2 {np.max(R[:, 5] - R[:, 6]):.2f} (quadro {int(R[np.argmax(R[:, 5] - R[:, 6]), 0])})")
    if "--folha" in sys.argv:
        from PIL import Image
        im = sorted(folha, key=lambda t: t[0])[len(folha) // 2][1]; Image.fromarray((np.hstack(im).repeat(2, 0).repeat(2, 1) * 255).round().astype(np.uint8)).save(sys.argv[sys.argv.index("--folha") + 1])

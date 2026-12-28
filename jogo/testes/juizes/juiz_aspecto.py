"""Aspecto: o que a media de quadrados e a regua de trama nao veem (imagem escura, sem cor, em blocos).  25/12/2026
python juiz_aspecto.py pares_X.npz ... [--folha saida.png]     (S = SNES, M = nosso, fotos x 224 x 256 x 3)
brilho e cor = nosso / SNES (1,00 = igual); blocos = pontos iguais ao vizinho do lado e de baixo, so onde o SNES tem desenho (SNES x nosso: maior no nosso = imagem em blocos)
grosso = o mesmo em medias de 2 x 2 pontos (para baixo / para o lado): a listra de 1 ponto entre dois tons do mesmo par enganava "blocos" (volta da vitoria, 26/12)
REPROVA: brilho ou cor fora de 0,85 a 1,15 (cor: so se a diferenca passar de 0,5 em 255; em cinza sobre cinza a razao nao diz nada, 26/12), blocos mais de 10 pontos acima do SNES, ou grosso mais de 15."""
import sys, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
a = sys.argv[1:]; saida = a[a.index("--folha") + 1] if "--folha" in a else None; arqs = [x for x in a if x.endswith(".npz")]; fol = []
for f in arqs:
    z = np.load(f); S, M = z["S"].astype(np.float32), z["M"].astype(np.float32); luz = S.mean((1, 2, 3)); vivo = luz > min(3, luz.max() / 2); S, M = S[vivo], M[vivo]      # tela quase toda preta (paginas de nomes): vale a metade mais clara
    gs = S.mean(-1); c = gs.reshape(len(gs), 28, 8, 32, 8).std((2, 4)) > 5; m = np.repeat(np.repeat(c, 8, 1), 8, 2)[:, :-1, :-1]
    igual = lambda X: 100 * ((np.abs(X[:, :-1, :-1] - X[:, :-1, 1:]).max(-1) < 3) & (np.abs(X[:, :-1, :-1] - X[:, 1:, :-1]).max(-1) < 3))[m].mean(); sat = lambda X: (X.max(-1) - X.min(-1)).mean()
    c2 = np.repeat(np.repeat(c, 4, 1), 4, 2)
    def grosso(X): q = X.mean(-1).reshape(len(X), 112, 2, 128, 2).mean((2, 4)); return [100 * (np.abs(np.diff(q, axis=e)) < 1)[c2[:, 1:] if e == 1 else c2[:, :, 1:]].mean() for e in (1, 2)]
    gS, gM = grosso(S), grosso(M)
    b, s, i, j = M.mean() / S.mean(), sat(M) / sat(S), igual(S), igual(M); ruim = [n for n, r in (("escura" if b < 1 else "clara", not .85 <= b <= 1.15), ("sem cor" if s < 1 else "cor demais", not .85 <= s <= 1.15 and abs(sat(M) - sat(S)) > .5), ("em blocos", j - i > 10), ("grosso", max(gM[0] - gS[0], gM[1] - gS[1]) > 15)) if r]
    print(f"{Path(f).stem[6:]:9s} brilho {b:.2f}  cor {s:.2f}  blocos {i:.0f}% x {j:.0f}%  grosso {gS[0]:.0f}/{gS[1]:.0f} x {gM[0]:.0f}/{gM[1]:.0f}   {'REPROVA: ' + ', '.join(ruim) if ruim else 'passa'}"); k = [int(q) for q in np.linspace(len(S) * .1, len(S) * .9, 6)]; fol.append((Path(f).stem[6:], S[k], M[k]))
if saida:
    im = Image.new("RGB", (6 * 256, len(fol) * 462)); d = ImageDraw.Draw(im)
    for r, (n, S, M) in enumerate(fol):
        for q in range(6): im.paste(Image.fromarray(S[q].astype("u1")), (q * 256, r * 462)); im.paste(Image.fromarray(M[q].astype("u1")), (q * 256, r * 462 + 224))
        d.text((2, r * 462 + 449), n + "  SNES em cima, nosso embaixo", fill=(255, 255, 0))
    im.save(saida)

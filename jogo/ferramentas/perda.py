"""Quanto a imagem convertida perde para o melhor que o Mega Drive faria com o mesmo numero de cores. O conversor usa para escolher (grupo_cenas) e o juiz para reprovar (testes/juiz_imagem.py).
 erro   = diferenca media de cor em Lab, ponto a ponto, so onde o SNES mostra alguma coisa
 limite = o menor erro possivel com 30 cores do console (2 paletas de 15), cada ponto podendo ser normal ou na sombra, sem a regra de uma paleta por quadradinho de 8x8
 longe  = o mesmo erro na media de 2x2 pontos, que e o que se ve de longe (pega o quadriculado e a cor deslocada)
 passa  = os dois ate 2,3 acima do limite: a menor diferenca de cor que o olho percebe"""
import numpy as np
from cores import LAB_MD, LAB_SOMBRA, escolhe, lab
VE = 2.3
cod = lambda x: x.reshape(-1, 3).astype(int) @ [65536, 256, 1]
rgb = lambda c: np.stack([c >> 16, c >> 8 & 255, c & 255], -1) / 255
lin = lambda x: (lambda y: np.where(y <= .04045, y / 12.92, ((y + .055) / 1.055) ** 2.4))(x / 255.)
volta = lambda y: np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055)
dois = lambda x: lab(volta(lin(x[:x.shape[0] // 2 * 2, :x.shape[1] // 2 * 2]).reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2, 3).mean((1, 3))).reshape(-1, 3))


def mede(o, n):
    """o: imagem do SNES, n: a nossa [linhas, colunas, 3], 0 a 255 -> (erro, limite, longe)"""
    c, i, q = np.unique(cod(o), return_inverse=True, return_counts=True); L = lab(rgb(c)); v = (c > 0) * q
    if not v.any(): return 0., 0., 0.
    D = np.minimum(((L[:, None] - LAB_MD[None]) ** 2).sum(-1), ((L[:, None] - LAB_SOMBRA[None]) ** 2).sum(-1))
    e = escolhe(v.astype(float), D, 30); M = np.concatenate([LAB_MD[e], LAB_SOMBRA[e]]); d = ((L[:, None] - M[None]) ** 2).sum(-1); lim = (np.sqrt(d.min(1)) * v).sum() / v.sum()
    m, k = np.unique(cod(n), return_inverse=True); erro = np.sqrt(((L[i] - lab(rgb(m))[k]) ** 2).sum(-1))[c[i] > 0].mean()
    A, B = dois(o), dois(n); u = A[:, 0] > .1
    return float(erro), float(lim), float(np.sqrt(((A - B) ** 2).sum(-1))[u].mean()) if u.any() else 0.


def detalhe(o, n):
    """Parte das celulas de 8x8 em que o desenho miudo do SNES (diferenca de claridade dentro da celula) nao bate com o nosso: 0 a 1."""
    h, w = o.shape[0] // 8, o.shape[1] // 8; c = lambda x: (lambda y: y - y.mean((2, 3), keepdims=True))(x[:h * 8, :w * 8].astype(float).mean(-1).reshape(h, 8, w, 8).transpose(0, 2, 1, 3))
    A, B = c(o), c(n); v = A.std((2, 3)) > 4; r = (A * B).mean((2, 3)) / (A.std((2, 3)) * B.std((2, 3)) + 1e-6); return float((r[v] < .5).mean()) if v.any() else 0.


def pior_tela(o, n):
    """O mesmo, na pior tela do mapa (28 x 32 celulas, de meia em meia), so com a celula que ficou LISA: a cachoeira da 142 perdia o desenho inteiro e era 1% do mapa. Parte da tela, 0 a 1."""
    h, w = o.shape[0] // 8, o.shape[1] // 8; c = lambda x: x[:h * 8, :w * 8].astype(float).mean(-1).reshape(h, 8, w, 8).std((1, 3)); q = (c(o) >= 4) & (c(n) < .5)
    return max(float(q[y:y + 28, x:x + 32].mean()) for y in range(0, max(1, h - 27), 14) for x in range(0, max(1, w - 31), 16))


sobra = lambda r: max(r[0], r[2]) - r[1] - VE               # ate 0, passa

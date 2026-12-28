"""Degrau entre blocos: o erro de claridade muda de um quadrado de 8 pontos para o vizinho onde o original e liso, e aparecem quadrados que o SNES nao tem.
Acontece no escuro, quando a mesma cor sai preta num bloco e cinza no outro (cena 351). Medido na claridade que o olho ve (L*)."""
import numpy as np
LIMITE = 5.                                                 # L*: 5 de 100 numa divisa lisa ja se ve


def claridade(a):                                           # rgb 0 a 255
    y = ((np.asarray(a, np.float32) / 255) ** 2.2) @ np.array([.3, .59, .11], np.float32); return np.where(y > .008856, 116 * np.cbrt(np.maximum(y, 1e-9)) - 16, 903.3 * y)


def degrau(original, nosso):
    """Fracao das divisas de 8 em 8 pontos com degrau que o original nao tem. As duas imagens com o mesmo tamanho, multiplo de 8."""
    o, m = claridade(original), claridade(nosso); r = m - o; n = t = 0
    for q, z in ((r, o), (r.T, o.T)):
        h, l = q.shape; meio = lambda a, x: np.median(a[:, x].reshape(h // 8, 8, -1, 4).transpose(0, 2, 1, 3).reshape(h // 8, -1, 32), 2)
        x = np.arange(8, l, 8); a, b = (x[:, None] + np.arange(-4, 0)).ravel(), (x[:, None] + np.arange(4)).ravel()
        liso = np.abs(meio(z, a) - meio(z, b)) < 3; j = (np.abs(meio(q, a) - meio(q, b)) > LIMITE) & liso; n += j.sum(); t += j.size
    return n / max(1, t)

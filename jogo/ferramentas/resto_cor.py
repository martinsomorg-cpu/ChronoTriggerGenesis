"""Quando o roteiro escurece so parte das cores do cenario (2E 5x), a cor de mistura nao vai ao preto: sobra a camada que ele nao mexe (o roxo da 422, o desenho entalhado das 346 a 350 e 456 a 459).
Aqui: a sobra de cada uma das 32 cores do Mega Drive, pela conta inteira do video com as cores do comando em preto. O motor escurece so o que passa dela (tela.c, cor_parte)."""
import copy
import numpy as np
from cena_grande import VIVO, composta, rgb_de


def _bincount(x, v, m): return np.stack([np.bincount(x, v[:, k], m) for k in range(3)], -1)


def perto(e):
    """O tom do Mega Drive mais perto de uma cor escura (0 a 31 por canal): a diferenca direta mais a de matiz (azul menos vermelho, azul menos verde). Na conta do olho (Lab) o roxo escuro da 422 virava azul-marinho."""
    t = np.array([0, 6.4, 10.6, 14.1, 17.5, 20.9, 25., 31.]); T = t[np.arange(512)[:, None] >> np.array([0, 3, 6]) & 7]; m = lambda c: np.stack([c[..., 2] - c[..., 0], c[..., 2] - c[..., 1]], -1)
    return int((((T - e) ** 2).sum(-1) + ((m(T) - m(np.asarray(e, float))) ** 2).sum(-1)).argmin())


def resto(c, de, n, vivas):
    """vivas: {posicao que muda sozinha: o ciclo dela}. -> (mascara, [32 palavras]) ou None quando nao sobra nada"""
    w, u = c.uso; z = c.z; m = VIVO; A = getattr(c, "_antes", None)
    if A is None: A = c._antes = composta(z)
    y = copy.copy(z); y.cor = z.cor.copy(); y.cor[de:de + n] = 0; y.vivas = {k: v for k, v in z.vivas.items() if not de <= k < de + n}
    for x in ("_rec", "cork", "vivak"):
        if x == "_rec": y.__dict__.pop(x, None)
    B = composta(y); q = np.zeros(m); fim = np.zeros((m, 3))
    for k in (0, 2):
        a = np.asarray(A[k]).reshape(-1); b = rgb_de(np.asarray(B[k]).reshape(-1)); v = (a > 0) & (a < VIVO)
        q += np.bincount(a[v], minlength=m)[:m]; fim += _bincount(a[v], b[v].astype(float), m)
    bits, R, algum, E = c.mascaras[de, n][0], [0] * 32, False, []
    for i in range(32):
        if not i & 15 or i in vivas: continue
        ks = [j for j in np.nonzero(w[i][:len(u)])[0] if 0 < u[j] < VIVO and q[int(u[j])]]; tot = sum(w[i][j] for j in ks)
        if not ks or tot < w[i].sum() / 2: continue
        e = sum(w[i][j] * fim[int(u[j])] / q[int(u[j])] for j in ks) / tot; o = sum(w[i][j] * rgb_de([int(u[j])])[0] for j in ks) / tot
        if (o - e).max() < 1.5: bits &= ~(1 << i); continue                   # nao muda
        bits |= 1 << i; g = next((x for x in E if abs(x[0] - e).max() < 1.2), None)                 # a mesma sobra tem de sair na mesma cor
        if g is None:
            p = perto(e); E.append(g := [e, sum((p >> 3 * k & 7) << (1 + 4 * k) for k in range(3)), 0])
        g[2] += tot; R[i] = g[1]; algum |= R[i] != 0
    if algum:                                                                    # as que mudam sozinhas (as ondas da 422) tambem escurecem, e nelas aparece a sobra mais comum
        no = {tuple(ch[:2]) for k, (ch, _) in z.vivas.items() if de <= k < de + n}; m = max(E, key=lambda x: x[2])[1]
        for i, ch in vivas.items():
            if tuple(ch[:2]) in no: bits |= 1 << i; R[i] = m
    return (bits, R) if algum else None

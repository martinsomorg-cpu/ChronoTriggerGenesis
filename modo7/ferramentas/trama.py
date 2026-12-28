"""Pares de cores em xadrez: 15 cores viram ate 120 tons. Escolhe a paleta ja contando com os pares, sem deixar o xadrez aparecer (salto)."""
import base
from base import *
import numpy as np
from cores import lab, CLARO, SOMBRA, LAB_MD, LAB_SOMBRA
SALTO_CEU = .3                                              # ceu e faixa branca (a pista usa SALTO, em pista.py)
def _salto(d): return d[..., 0] ** 2 + .3 * (d[..., 1:] ** 2).sum(-1)
def pares(alvo, P, salto=.25, sombra=False, tom=1.):
    """Para cada cor-alvo (Lab), o par (indices 1 a 15) que mais parece com ela a distancia."""
    S = (SOMBRA if sombra else CLARO)[P]; L = lab(S); i, j = np.triu_indices(len(P)); w = np.array([1, tom, tom])
    k = (((alvo[:, None] - lab((S[i] + S[j]) / 2)[None]) ** 2 * w).sum(-1) + salto * _salto(L[i] - L[j])).argmin(1); return np.stack([i[k], j[k]], 1) + 1
def procura(alvo, h, salto=.25, sombra=False, n=15, voltas=5, tom=1.):
    """As n cores do Mega Drive que, usadas em pares, menos erram os alvos (Lab) com peso h."""
    S0 = SOMBRA if sombra else CLARO; L0 = lab(S0); h = h / h.sum(); w = np.array([1, tom, tom])
    v = np.nonzero(((L0[:, None] - alvo[None]) ** 2).sum(-1).min(1) < 350)[0]; m = len(v); a, b = np.meshgrid(range(m), range(m), indexing="ij"); S, L = S0[v], L0[v]
    M = lab((S[a] + S[b]) / 2); s = salto * _salto(L[a] - L[b]); C = np.stack([((M - x) ** 2 * w).sum(-1) + s for x in alvo]).astype(np.float32); dg = C[:, range(m), range(m)]
    def melhor(Q):
        t = h @ (np.minimum(C[:, Q][:, :, Q].min((1, 2))[:, None], np.minimum(dg, C[:, Q].min(1))) if Q else dg); z = int(t.argmin()); return z, t[z]
    P, ant = [], 1e9
    for _ in range(n): P.append(melhor(P)[0])
    for _ in range(voltas):
        for z in range(n): P[z], e = melhor(P[:z] + P[z+1:])
        if e > ant - 1e-6: break
        ant = e
    return [int(v[p]) for p in P]

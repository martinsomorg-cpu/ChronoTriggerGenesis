"""Caixas do SNES (degrade liso de cinza azulado) com as 15 cores de uma paleta do Mega Drive: cada ponto escolhe entre duas cores numa trama fixa de 4x4, para
o degrade nao virar faixas nem manchas rosa e verdes. A trama anda com a celula de 8x8: o desenho repetido continua repetido (nao gasta memoria de video)."""
import numpy as np
from cores import CLARO, SOMBRA
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
BAYER8 = np.tile(BAYER, (2, 2)).ravel()
Y = np.array([.3, .59, .11])
PARTES = (0, 1, 2, 3, 4)                    # quartos da segunda cor
GRAO = .10                                  # o quanto pesa a diferenca entre as duas cores da trama (o olho ve o grao)


def erro(d):                                # d: diferenca de cor (..., 3), 0 a 1: a luz manda, a cor nao pode puxar
    l = d @ Y; c = d - l[..., None]
    return l ** 2 * 6 + (c ** 2).sum(-1) * 6


def pares(P):                               # todas as misturas de uma paleta: cor media, custo do grao, indices
    n = len(P); a, b = np.triu_indices(n, 1)
    med, gr, ia, ib, k = [P], [np.zeros(n)], [np.arange(n)], [np.arange(n)], [np.zeros(n, int)]
    g = GRAO * erro(P[a] - P[b])
    for q in (1, 2, 3):
        med.append(P[a] * (4 - q) / 4 + P[b] * q / 4); gr.append(g * (1 if q == 2 else .8)); ia.append(a); ib.append(b); k.append(np.full(len(a), q))
    return [np.concatenate(x) for x in (med, gr, ia, ib, k)]


def custo(u, P):                            # de cada cor u (0 a 1) com a melhor mistura da paleta P: (custo, qual)
    med, gr, *_ = pares(P); E = np.empty((len(u), len(med)))
    for i in range(0, len(u), 256): E[i:i + 256] = erro(u[i:i + 256, None] - med[None]) + gr
    return E.min(1), E.argmin(1)


def escolhe(h, u, tons, n=15):
    """n cores de tons para o histograma h das cores u: guloso com misturas e depois trocas."""
    perto = np.argsort(erro(u[:, None] - tons[None]), 1)[:, :10]; cand = np.unique(np.concatenate([perto[h > 0].ravel()]))
    P = [int(np.argmin([(h * erro(u - tons[c])).sum() for c in cand]) * 0 + cand[np.argmin([(h * erro(u - tons[c])).sum() for c in cand])])]
    nota = lambda S: (h * custo(u, tons[S])[0]).sum()
    while len(P) < n:
        r = [(nota(P + [int(c)]), int(c)) for c in cand if c not in P]
        if not r: break
        P.append(min(r)[1])
    v = nota(P)
    for _ in range(3):
        m = v
        for k in range(len(P)):
            r = min((nota(P[:k] + [int(c)] + P[k + 1:]), int(c)) for c in cand if c not in P)
            if r[0] < v - 1e-9: v = r[0]; P[k] = r[1]
        if v > m * .995: break
    return P


def celula_md(x, P):
    """x: 64 cores (0 a 31); devolve (indices 0 a 14, custo)."""
    med, gr, a, b, q = pares(P); u, inv = np.unique(x, axis=0, return_inverse=True)
    e, i = custo(u / 31, P); i = i[inv.ravel()]
    return np.where(BAYER8 * 4 // 16 < q[i], b[i], a[i]), e[inv.ravel()].sum()


def paletas(cel, luz=(), vezes=6):
    """cel: lista de celulas (64, 3) de 0 a 31; luz: as que so podem usar a paleta normal (sprites). Duas paletas: cor normal e sombra."""
    nl = len(luz); cel = list(luz) + list(cel)
    u, i = np.unique(np.concatenate(cel), axis=0, return_inverse=True)
    H = np.stack([np.bincount(x, minlength=len(u)) for x in i.reshape(-1, 64)]).astype(float); H = np.concatenate([H, (np.arange(len(H)) < nl)[:, None]], 1); C, F = np.unique(H, axis=0, return_counts=True); so_luz = C[:, -1] > 0; C = C[:, :-1]; F = F ** .7
    v = u / 31; sh = (C @ v.mean(1) / 64 < .25).astype(int) * ~so_luz; P = None
    for _ in range(vezes):
        P = [escolhe((C[sh == k] * F[sh == k, None]).sum(0), v, t) for k, t in enumerate((CLARO, SOMBRA))]
        novo = (C @ custo(v, SOMBRA[P[1]])[0] < C @ custo(v, CLARO[P[0]])[0]).astype(int) * ~so_luz
        if (novo == sh).all(): break
        sh = novo
    print("mistura: %d%% das celulas na sombra, cores %d + %d" % (100 * (sh * F).sum() / F.sum(), len(P[0]), len(P[1])))
    return P


def paleta_unica(cel, fixas=(), n=15, vezes=6):
    """Uma paleta so para as celulas em cor normal e na sombra (a caixa de fala: a paleta 3 vale para as duas). Devolve (cores, celulas na sombra)."""
    u, i = np.unique(np.concatenate(cel), axis=0, return_inverse=True); v = u / 31; tab = (CLARO, SOMBRA)
    H = np.stack([np.bincount(x, minlength=len(u)) for x in i.reshape(-1, 64)]).astype(float); C, inv, F = np.unique(H, axis=0, return_inverse=True, return_counts=True); F = F ** .7
    sh = (C @ v.mean(1) / 64 < .25).astype(int); P = None
    cinza = [c for c in range(512) if max(CLARO[c]) - min(CLARO[c]) < .3]        # a caixa e cinza azulada: as outras cores so gastam conta
    for _ in range(vezes):
        h = [(C[sh == k] * F[sh == k, None]).sum(0) for k in (0, 1)]
        nota = lambda S: sum((h[k] * custo(v, tab[k][S])[0]).sum() for k in (0, 1))
        P = list(fixas) if P is None else P
        while len(P) < n: P.append(min((nota(P + [c]), c) for c in cinza if c not in P)[1])
        a = nota(P)
        for k in range(len(fixas), n):
            r = min((nota(P[:k] + [c] + P[k + 1:]), c) for c in cinza if c not in P)
            if r[0] < a - 1e-9: a = r[0]; P[k] = r[1]
        novo = (C @ custo(v, SOMBRA[P])[0] < C @ custo(v, CLARO[P])[0]).astype(int)
        if (novo == sh).all(): break
        sh = novo
    return P, sh[inv.ravel()]

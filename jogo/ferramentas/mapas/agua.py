"""As cores das aguas dos mapas-mundi, escolhidas em conjunto. O SNES gira 3 ou 4 tons quase iguais entre lugares vizinhos: a media da agua fica parada e so o desenho anda.
Cada tom arredondado sozinho para as 512 cores do Mega Drive mudava a media a cada passo, e a agua da beira piscava inteira (600 d.C.). Aqui os tons de cada giro sao escolhidos juntos.
Tudo sai da ROM na hora: mundo_jogo.py chama tabela(). PASSOS diz so a ordem em que as linhas de cor do giro entram na paleta, lida do jogo rodando."""
import sys
from pathlib import Path
import numpy as np
AQ = Path(__file__).resolve().parent; sys.path.insert(0, str(AQ.parent)); import cores8; from cores import lab, MD, CLARO, SOMBRA
lin = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
vol = lambda y: np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055)
rgb5 = lambda c: np.array([c & 31, c >> 5 & 31, c >> 10 & 31]) / 31
W9 = lambda i: int(MD[i][0] << 1 | MD[i][1] << 5 | MD[i][2] << 9); I9 = lambda w: (w >> 1 & 7) | (w >> 5 & 7) << 3 | (w >> 9 & 7) << 6
PARADA, PULO, CALMO, PONTO, BRILHO, CAND, FOLGA = (4., 8., 12.), 20., 1.5, 2., 3., 14, 5.      # pesos; pulo que nao se ve; quantas cores do Mega cada tom prova, e ate quanto pior que a mais perto
de = lambda a, b: np.sqrt(((a - b) ** 2).sum(-1))


def familias(A, cs, ar):
    """vagas que giram os mesmos tons, na mesma claridade: [(sombra, tons, vagas, passos [passo, vaga] -> tom)]"""
    F = {}
    for i, (a, m, _) in enumerate(cs):
        if m & 2 and ar[:, i].sum(): F.setdefault((m & 1, tuple(sorted(set((A[:, a] & 0x7FFF).tolist())))), []).append(i)
    r = []
    for (s, T), v in F.items():
        P = np.unique(np.stack([[T.index(int(x)) for x in A[:, cs[i][0]] & 0x7FFF] for i in v], 1), axis=0, return_index=True); P = P[0][np.argsort(P[1])]
        giram = {a for a, m, _ in cs if m & 2 and tuple(sorted(set((A[:, a] & 0x7FFF).tolist()))) == T}      # so o giro de 3 ou 4 tons: a espuma (2 tons que trocam) e o brilho sozinho piscam no SNES tambem
        if 2 < len(T) < 5 and len(giram) > 1: r.append((s, T, v, P))
    return r


def conta(s, T, v, P, ar, Q):
    """Q [vaga, tom] -> cor do Mega: (pulo da media entre passos, distancia da media do SNES, erro do ponto, brilho)"""
    p = ar[:, v] / ar[:, v].sum(); pt = p.sum(0); cor = np.array([rgb5(c) for c in T]); X = np.stack([sum(p[0, j] * LC[Q[j, P[k, j]]] + p[1, j] * LS[Q[j, P[k, j]]] for j in range(len(v))) for k in range(len(P))]); mo = lab(vol(X).clip(0, 1))
    alvo = lab(vol(lin(cor).mean(0)).clip(0, 1)); L, M = lab(cor), lab((SOMBRA if s else CLARO)[Q]); var = lambda x: np.sqrt(((x - x.mean(-2, keepdims=True)) ** 2).sum(-1).mean(-1))      # no SNES os tons do giro estao todos na tela: a media e a dos tons
    return de(mo, np.roll(mo, -1, 0)).max(), de(mo, alvo).mean(), de(M, L).mean(1) @ pt, abs(var(M) - var(L)) @ pt


def nota(PARADA, *a): pulo, media, ponto, brilho = conta(*a); return PULO * max(0, pulo - CALMO) ** 2 + PARADA * media ** 2 + PONTO * ponto ** 2 + BRILHO * brilho ** 2


def escolhe(PARADA, s, T, v, P, ar, hoje):
    """de varios comecos, troca uma cor de cada vez enquanto melhorar"""
    L = lab(np.array([rgb5(c) for c in T])); M = lab(SOMBRA if s else CLARO); c = [[int(x) for x in np.argsort(de(M, l), kind="stable")[:CAND] if de(M[x], l) < de(M, l).min() + FOLGA] for l in L]; melhor = None
    for ini in [np.tile(hoje, (len(v), 1))] + [np.full((len(v), len(T)), k) for k in dict.fromkeys(int(x[0]) for x in c)]:
        Q = ini.copy(); n = nota(PARADA, s, T, v, P, ar, Q); mudou = True
        while mudou:
            mudou = False
            for j in range(len(v)):
                for k in range(len(T)):
                    for x in c[k]:
                        R = Q.copy(); R[j, k] = x; m = nota(PARADA, s, T, v, P, ar, R)
                        if m < n - 1e-6: Q, n, mudou = R, m, True
        if melhor is None or n < melhor[0] - 1e-6: melhor = n, Q
    return melhor[1]


LC, LS = lin(CLARO), lin(SOMBRA)
PASSOS = {0: {2: [3, 0, 1, 2]},
          1: {2: [3, 0, 1, 2]},
          2: {2: [1, 2, 3, 0]},
          3: {3: [2, 2, 3, 3, 0, 0, 1, 1, 2, 3, 0, 1], 4: [4, 5, 5, 6, 6, 4, 4, 5, 6, 4, 5, 6]},
          4: {2: [0, 1, 2, 3, 3, 0, 1, 2, 2, 3, 1, 1, 2, 3, 0, 1, 2, 0, 0, 3, 2, 1, 0], 4: [9, 9, 8, 7, 6, 6, 5, 4, 5, 5, 7, 8, 9, 9, 8, 6, 6, 4, 5, 8, 7, 4, 7]},
          5: {4: [5, 5, 6, 6, 4, 4, 5, 6, 4, 5, 6, 4], 7: [3, 0, 0, 1, 1, 2, 2, 3, 0, 1, 2, 3]},
          6: {2: [3, 0, 1, 2]},
          7: {2: [2, 3, 0, 1]}}      # mapa: {linha da paleta: linha do giro em cada passo}


def tabela(n, d, cs):
    """mapa n; d = o que mundo_jogo.mapa() devolve; cs = as 45 vagas (cor do SNES, modo, cor do Mega) -> [(vaga, cor do SNES, cor do Mega)]"""
    from mundo_rom import Mundo, descomprime, ponteiro; from mundo_dados import PAL
    m = Mundo(n); le = lambda i: np.frombuffer(bytes(descomprime(ponteiro(PAL, i))), "<u2").astype(int) & 0x7FFF; c = le(m.ficha[11]); linhas = c[:len(c) // 16 * 16].reshape(-1, 16); A = np.tile(le(m.ficha[10])[:128], (len(next(iter(PASSOS[n].values()))), 1))
    for l, quais in PASSOS[n].items(): A[:, l * 16 + 1:l * 16 + 16] = linhas[quais][:, 1:]
    T_, bl, G = d["tiles"], d["blocos"].astype(int), d["G"].astype(int); u = np.bincount(G.ravel().clip(0, len(bl) - 1), minlength=len(bl)); H = np.stack([np.bincount(t.ravel(), minlength=16) for t in T_]); ar = np.zeros((2, 45)); tab = []
    for b, k in zip(bl, u):
        for w in b[:4]:
            t, p = w & 0x7FF, w >> 13 & 3
            if t < len(T_) and p < 3: ar[0 if w & 0x8000 else 1, p * 15:p * 15 + 15] += k * H[t][1:16]
    for s, T, v, P in familias(A, cs, ar):
        hoje = np.array([int(cores8.converte(np.array([c & 31, c >> 5 & 31, c >> 10 & 31]), s)) for c in T]); H_ = np.tile(hoje, (len(v), 1)); a = conta(s, T, v, P, ar, H_); fica = lambda Q: (lambda r: 3 * max(0, r[0] - 1) + 2 * r[1] + .3 * r[2])(conta(s, T, v, P, ar, Q))
        Q = H_ if a[0] <= CALMO else min([H_] + [escolhe(k, s, T, v, P, ar, hoje) for k in PARADA], key=fica); b = conta(s, T, v, P, ar, Q)
        print("  agua do mapa", n, "sombra" if s else "claro", "vagas", v, "| pulo da media %.1f -> %.1f | longe da media %.1f -> %.1f | ponto %.1f -> %.1f |" % tuple(x for z in zip(a, b[:3]) for x in z), ["%03X" % W9(x) for x in hoje], "->", [" ".join("%03X" % W9(x) for x in q) for q in Q])
        for i, q in zip(v, Q): tab += [(i, c, W9(x)) for c, x in zip(T, q)]
    return sorted(tab)

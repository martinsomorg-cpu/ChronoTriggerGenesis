"""Acabamento das cores de um cenario, o mesmo para todos: melhora as paletas e a cor de cada ponto cobrando o erro de cada ponto E o da media de cada celula, e tambem o contraste entre pontos vizinhos.
Sem a media certa, a mesma grama fica de um tom em cada celula e aparecem halos em volta das coisas.
refina(ha, hb, peso, pal, sh, pa, pb, D, tons, alvo, vizinhas, livres) -> pal, lut, sh, pa, pb
 ha, hb [celula, cor do SNES]: pontos de cada cor na frente e no fundo | D [2][cor, opcao]: erro ao quadrado na claridade normal e na sombra | tons [2][opcao, 3] | alvo [cor, 3]
 celulas = (frente, fundo) [celula, 64]: os pontos, para o contraste (0 = transparente na frente)
 livres [paleta]: posicoes que podem mudar (as que giram e as dos personagens ficam)"""
import numpy as np


def refina(ha, hb, peso, pal, sh, pa, pb, D, tons, alvo, vizinhas, livres, celulas=None, MEDIA=3., EMENDA=2., TEXTURA=1., voltas=3, opcoes=512, conta=True, presa=None, veda=None):
    P = len(pal); pal = [list(x) for x in pal]; usa = np.nonzero((ha.sum(0) + hb.sum(0)) > 0)[0]
    f = np.float32; HA, HB = ha[:, usa].astype(f), hb[:, usa].astype(f); D = [x[usa].astype(f) for x in D]; tons = [t.astype(f) for t in tons]; T = alvo[usa].astype(f)
    G0 = HA @ T + HB @ T; N = np.maximum(1, (HA + HB).sum(1)); peso = peso.astype(f)
    perto = lambda p: np.stack([D[s][:, pal[p]].argmin(1) for s in (0, 1)])
    mapa = [perto(p) for p in range(P)]                                      # [sombra, cor] -> posicao na paleta
    r = np.arange(len(usa)); n0 = ha.shape[1]; de = np.full(n0, -1); de[usa] = r
    pares = None
    if celulas is not None and TEXTURA:                                      # pares de cores que se encostam dentro da celula, na mesma camada
        a, b = [x.reshape(-1, 8, 8).astype(int) for x in celulas]; ca, cb = a > 0, a == 0; N2 = []
        for x, m in ((a, ca), (b, cb)):
            l = []
            for u, v in (((slice(None), slice(None), slice(0, 7)), (slice(None), slice(None), slice(1, 8))), ((slice(None), slice(0, 7)), (slice(None), slice(1, 8)))):
                i, j = np.minimum(x[u], x[v]), np.maximum(x[u], x[v]); ok = m[u] & m[v] & (i != j); c = np.broadcast_to(np.arange(len(x))[:, None, None], i.shape)
                l.append(np.stack([c[ok], i[ok] * n0 + j[ok]]))
            N2.append(np.concatenate(l, 1))
        k, w = np.unique(np.concatenate([l[1] for l in N2]), return_inverse=True); g = np.bincount(w, weights=peso[np.concatenate([l[0] for l in N2])])
        top = np.argsort(-g)[:200]; pos = np.full(len(k), -1); pos[top] = np.arange(len(top)); k = k[top]
        pi, pj = de[k // n0], de[k % n0]; dT = T[pi] - T[pj]; q = []; z = 0
        for l in N2:
            y = pos[w[z:z + l.shape[1]]]; z += l.shape[1]; h = np.zeros((len(HA), len(top)), f); np.add.at(h, (l[0][y >= 0], y[y >= 0]), .5); q.append(h)
        pares = pi, pj, dT, q[0], q[1]
    VEDA = None if veda is None else veda.astype(f) * f(1e9)                  # celulas que nao podem usar as paletas da gente
    def conta_opcao(p, m, q):
        o = []
        for s in (0, 1):
            c = np.array(q)[m[s]]; e, g = D[s][r, c], tons[s][c]
            x, y = HA @ e, HB @ e
            if pares:
                pi, pj, dT, NA, NB = pares; z = TEXTURA * ((g[pi] - g[pj] - dT) ** 2).sum(1); x += NA @ z; y += NB @ z
            if veda is not None and p >= 2: x = x + VEDA; y = y + VEDA
            o.append((x, y, HA @ g, HB @ g))
        return o
    op = [conta_opcao(p, mapa[p], pal[p]) for p in range(P)]
    PRE = np.zeros((2, len(HA)), f) if presa is None else presa.astype(f)     # [claridade, celula]: o que cada escolha custa a mais (camada solta, cena_grande.py)
    def total(op):                                                           # [sombra * P * P, celula]
        ea, eb = [np.stack([[op[p][s][k] for p in range(P)] for s in (0, 1)]) for k in (0, 1)]
        ga, gb = [np.stack([[op[p][s][k] for p in range(P)] for s in (0, 1)]) for k in (2, 3)]
        g = ga[:, :, None] + gb[:, None] - G0
        return (ea[:, :, None] + eb[:, None] + MEDIA * (g * g).sum(-1) / N + PRE[:, None, None]).reshape(2 * P * P, -1)
    nota = lambda op: float(total(op).min(0) @ peso)
    def nota_com(p, novo, fora):                                             # so as opcoes com a paleta p mudam
        ls = [fora]
        for s in (0, 1):
            for q in range(P):
                x, y = novo[s], (novo if q == p else op[q])[s]
                for a, b in ((x, y), (y, x)) if q != p else ((x, y),):
                    g = a[2] + b[3] - G0; ls.append(a[0] + b[1] + MEDIA * (g * g).sum(1) / N + PRE[s])
        return float(np.minimum.reduce(ls) @ peso)
    # Uma peneira: todas as cores candidatas de uma vez, numa amostra das celulas (sorteio pelo peso, sempre o mesmo). So as melhores passam pela conta inteira
    AM, FICAM = 500, 12; ch = peso * N; S = np.arange(len(HA)); ws = peso
    if len(HA) > AM:
        ac = np.cumsum(ch) / ch.sum(); S = np.unique(np.searchsorted(ac, (np.arange(AM) + .5) / AM).clip(0, len(HA) - 1)); vez = np.bincount(np.searchsorted(ac, (np.arange(AM) + .5) / AM).clip(0, len(HA) - 1), minlength=len(HA))[S]
        ws = (vez / N[S]).astype(f)
    HAs, HBs, G0s, Ns, PREs = HA[S], HB[S], G0[S], N[S], PRE[:, S]; NAs, NBs = (pares[3][S], pares[4][S]) if pares else (None, None); TN = [np.asarray(t, f) for t in tons]
    def peneira(p, j, cand, primeira, fora):
        nota_ = np.broadcast_to(fora[S], (len(cand), len(S))).copy(); B = len(cand)
        for s in (0, 1):
            q = np.array(pal[p]); Dc = D[s][:, cand].T.astype(f)                                             # [candidata, cor]
            if primeira:
                o = [i for i in range(len(q)) if i != j]
                if o: d = D[s][:, q[o]]; k = d.argmin(1); bo, go = d[np.arange(len(k)), k].astype(f), TN[s][q[o][k]]
                else: bo, go = np.full(Dc.shape[1], 1e12, f), np.zeros((Dc.shape[1], 3), f)
                troca = Dc < bo
            else: m = mapa[p][s]; bo, go = D[s][r, q[m]].astype(f), TN[s][q[m]]; troca = np.broadcast_to(m == j, Dc.shape)
            E = np.where(troca, Dc, bo); G = np.where(troca[..., None], TN[s][cand][:, None], go)                # [candidata, cor(, 3)]
            x, y = E @ HAs.T, E @ HBs.T
            if pares: pi, pj, dT = pares[:3]; z = TEXTURA * ((G[:, pi] - G[:, pj] - dT) ** 2).sum(-1); x += z @ NAs.T; y += z @ NBs.T
            Gt = G.transpose(0, 2, 1); gx, gy = (Gt @ HAs.T), (Gt @ HBs.T)                                        # [candidata, 3, celula]
            for t in range(P):
                if t == p: L = ((x, gx, y, gy),)
                else: a = op[t][s]; X, Y, GX, GY = a[0][S], a[1][S], a[2][S].T, a[3][S].T; L = ((x, gx, Y, GY), (X, GX, y, gy))
                for a0, g1, b0, g2 in L: g = g1 + g2 - G0s.T; np.minimum(nota_, a0 + b0 + MEDIA * (g * g).sum(1) / Ns + PREs[s], out=nota_)
        return cand[np.argsort(nota_ @ ws, kind="stable")[:FICAM]]
    def sem(p):
        t = total(op).reshape(2, P, P, -1); k = [q for q in range(P) if q != p]
        return t[:, k][:, :, k].min((0, 1, 2))
    melhor = nota(op)
    if conta: print("  acabamento: comeco %.0f" % melhor)
    ordem = np.argsort(-((HA + HB) * peso[:, None]).sum(0))
    for volta in range(voltas):
        antes = melhor
        for p in range(P):
            fora = sem(p)
            for j in livres[p]:                                              # cores da paleta
                v0 = pal[p][j]; q = list(pal[p]); ach = None
                for c in map(int, peneira(p, j, np.array([c for c in range(opcoes) if c not in pal[p]]), volta == 0, fora)):
                    q[j] = c; m = np.stack([D[s][:, q].argmin(1) for s in (0, 1)]) if volta == 0 else mapa[p]
                    x = conta_opcao(p, m, q); n = nota_com(p, x, fora)
                    if n < melhor * .99995: melhor = n; ach = c, m, x
                if ach: pal[p][j], mapa[p], op[p] = ach
            for k in ordem[:60]:                                             # para qual posicao vai cada cor do SNES
                for s in (0, 1):
                    m0 = mapa[p][s, k]; ach = None
                    for j in range(len(pal[p])):
                        if j == m0 or D[s][k, pal[p][j]] > D[s][k, pal[p][m0]] + .02: continue
                        m = mapa[p].copy(); m[s, k] = j; x = conta_opcao(p, m, pal[p]); n = nota_com(p, x, fora)
                        if n < melhor * .99995: melhor = n; ach = m, x
                    if ach: mapa[p], op[p] = ach
        if conta: print("  volta", volta, "%.0f" % melhor)
        if melhor > antes * .998: break
    # celulas: a melhor opcao, olhando as vizinhas para nao aparecer emenda
    t = total(op) * (1 / N); M = np.stack([tons[s][np.array(pal[p])[mapa[p][s]]] for s in (0, 1) for p in range(P)])
    dif = ((M[:, None] - M[None]) ** 2).sum(-1); o = t.argmin(0); fa, fb = HA / N[:, None], HB / N[:, None]
    V = [[] for _ in range(len(HA))]
    for (x, y), c in vizinhas.items(): V[x].append((y, c ** .5)); V[y].append((x, c ** .5))
    for _ in range(8):
        mu = 0
        for c in range(len(HA)):
            z = t[:, c].copy(); tf = sum(w for _, w in V[c]) or 1
            for y, w in V[c]:
                s2, a2, b2 = o[y] // (P * P), o[y] // P % P, o[y] % P; x = np.zeros((2 * P, 2), f)
                for h2, q in ((fa, a2), (fb, b2)):
                    for i, h in enumerate((fa, fb)): x[:, i] += dif[:, s2 * P + q] @ np.minimum(h[c], h2[y])
                x = x.reshape(2, P, 2); z += EMENDA * w / tf * (x[:, :, None, 0] + x[:, None, :, 1]).reshape(-1)
            k = int(z.argmin()); mu += k != o[c]; o[c] = k
        if mu < len(HA) // 200: break
    n = ha.shape[1]; lut = np.zeros((2, P, n), int)
    for p in range(P): lut[:, p][:, usa] = mapa[p]
    return pal, lut, o // (P * P), o // P % P, o % P

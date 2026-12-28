"""Devolve o desenho que virou mancha lisa na escolha das cores (cena_grande.converte).  27/12/2026"""
import numpy as np


def relevo(pr, ct, sh, pa, pb, pal, lut, alvo, tons, FORTE=6., K=4.):
    """Desenho de contraste forte que caiu inteiro numa cor so (a cachoeira da 142: oito azuis bem claros, todos brancos): os pontos mais escuros, ou os mais claros, passam para outra cor da mesma paleta,
    na quantia que acerta a media. O desenho continua o do SNES, so com degrau maior; nao entra trama nenhuma. FORTE: desvio de claridade dentro da celula, em L.
    pr [celula, 128]: numeros de cor da frente e do fundo (0 = transparente)."""
    feito = []
    for s in (0, 1):
        for p in range(2):
            X = np.concatenate([x[(sh == s) & (np.asarray(q) == p)] for x, q in ((pr[:, :64], pa), (pr[:, 64:], pb))]).astype(int); w = np.concatenate([ct[(sh == s) & (np.asarray(q) == p)] for q in (pa, pb)]).astype(float)
            if not len(X): continue
            m = lut[s, p]; Y = m[X]; lisa = (X > 0).all(1) & (Y == Y[:, :1]).all(1) & (alvo[X, 0].std(1) >= FORTE); n = len(alvo)
            todos = np.bincount(X.ravel(), weights=np.repeat(w, 64), minlength=n); todos[0] = 0; M = np.array([tons[s][v] if v < 512 else np.full(3, 1e6) for v in pal[p]])
            for i in np.unique(Y[lisa, 0]):
                q = lisa & (Y[:, 0] == i); h = np.bincount(X[q].ravel(), weights=np.repeat(w[q], 64), minlength=n); t = h.sum()
                if t < 64 * 24 or pal[p][i] >= 512: continue                     # menos de 24 celulas: ninguem da falta
                cs = np.nonzero(h)[0]; cs = cs[np.argsort(alvo[cs, 0])]; med = (h[cs] @ alvo[cs]) / t; var = (h[cs] @ ((alvo[cs] - med) ** 2).sum(1)) / t; d = lambda c, j: ((alvo[c] - M[j]) ** 2).sum(1)
                custo = lambda e, g: e / t + K * ((g / t - med) ** 2).sum(); base = custo(h[cs] @ d(cs, i), t * M[i]) + K * var; ach = None
                for k in range(1, len(cs)):
                    for S in (cs[:k], cs[k:]):
                        R = np.setdiff1d(cs, S); a = h[S].sum() / t
                        if not .1 <= a <= .6: continue
                        for j in range(len(M)):
                            if j == i or M[j, 0] > 1e5 or (M[j, 0] < M[i, 0]) != (alvo[S, 0].mean() < alvo[R, 0].mean()): continue
                            fora = (todos[S] - h[S]) @ (d(S, j) - d(S, i)) / t; v = custo(h[S] @ d(S, j) + h[R] @ d(R, i), h[S].sum() * M[j] + h[R].sum() * M[i]) + max(0., fora)
                            if v < (ach[0] if ach else base): ach = v, S, j, a
                if ach: m[ach[1]] = ach[2]; feito.append((s, p, int(i), int(ach[2]), round(float(ach[3]), 2), int(q.sum()), round(base, 1), round(float(ach[0]), 1)))
    return feito


def pisca(pr, ct, sh, pa, pb, pal, lut, tons, opc, est, MD, D, presas=(), FOLGA=1.8, SOBRA=2.):
    """Cor viva que juntou muitas do SNES numa vaga so (a cachoeira da 142: 175 azuis, cada um no seu tempo): no SNES a area brilha miudo e a media nao muda; com uma vaga, a area inteira piscava entre duas cores.
    Onde a vaga balanca bem mais do que a media do que ela pinta: 1) reparte as cores em duas metades que brilham em tempos opostos, com a vaga que menos falta faz; a media fica parada e o brilho miudo volta;
    2) sem vaga barata, a cor de cada tempo passa a ser a da media (quase sempre parada). est[cor] = (compasso, cor em cada tempo). Muda pal, lut, opc e devolve (relato, tons)."""
    sh = np.asarray(sh); m = len(est); n0 = 512 + len(opc); relato = []; tons = [np.asarray(t) for t in tons]; mexida = set()
    def ponta(ch, o):                                       # a opcao nova na lista (as paradas sao as 512 de sempre)
        nonlocal tons
        if len(set(o)) == 1: return int(o[0])
        if (ch, o) in opc: return 512 + opc.index((ch, o))
        opc.append((ch, o)); tons = [np.concatenate([t, M[list(o)].mean(0)[None]]) for t, M in zip(tons, MD)]; return 511 + len(opc)
    sw = lambda x: float(np.sqrt(((x - x.mean(0)) ** 2).sum(1).mean())); media = np.array([e.mean(0) for _, e in est])
    for p in (0, 1):
        cn = np.zeros((2, m))
        for s in (0, 1):
            for x, q in ((pr[:, :64], pa), (pr[:, 64:], pb)):
                k = (sh == s) & (np.asarray(q) == p)
                if k.any(): cn[s] += np.bincount(x[k].ravel().astype(int), weights=np.repeat(ct[k], 64), minlength=m)
        cn[:, 0] = 0; pal[p] = [int(v) for v in pal[p]]
        def dono(j): return [np.nonzero((lut[s, p] == j) & (cn[s] > 0))[0] for s in (0, 1)]
        ordem = sorted((j for j, v in enumerate(pal[p]) if 512 <= v and opc[v - 512][0][0] != "tinta"), key=lambda j: -sum(cn[s][k].sum() for s, k in enumerate(dono(j))))
        for j in ordem:
            if j in mexida: continue
            ch, o = opc[pal[p][j] - 512]; ks = dono(j); s = int(cn[1][ks[1]].sum() > cn[0][ks[0]].sum()); viv = np.array([k for k in ks[s] if est[k][0] == ch], int); a = cn[s][viv]
            if a.sum() < 64 * 24: continue
            E = np.stack([est[k][1] for k in viv]); g = (a[:, None, None] * E).sum(0) / a.sum(); nossa = MD[s][list(o)]
            if sw(nossa) <= FOLGA * sw(g) + SOBRA: continue
            alvo = g.mean(0); des = E - g; miudo = float((a[:, None] * (des ** 2).sum(2)).sum() / a.sum() / len(o)); area = a.sum(); feito = None
            # a vaga que menos falta faz: quanto custa mandar as cores dela para a segunda melhor
            custos = []
            for v in range(len(pal[p])):
                if v == j or v in presas or v in mexida or len(pal[p]) < 3: continue
                c = 0.; vai = []
                for t in (0, 1):
                    k = dono(v)[t]; k = np.nonzero(lut[t, p] == v)[0]
                    ou = [i for i in range(len(pal[p])) if i not in (v, j)]; d = np.stack([D[t][k, pal[p][i]] if pal[p][i] < D[t].shape[1] else ((media[k] - tons[t][pal[p][i]]) ** 2).sum(1) for i in ou], 1) if len(k) else np.zeros((0, len(ou)))
                    b = d.argmin(1) if len(k) else np.zeros(0, int); atual = D[t][k, pal[p][v]] if pal[p][v] < D[t].shape[1] else ((media[k] - tons[t][pal[p][v]]) ** 2).sum(1); c += float((cn[t][k] * np.maximum(0, d[np.arange(len(k)), b] - atual)).sum()); vai.append((k, np.array(ou)[b]))
                custos.append((c, v, vai))
            c, v, vai = min(custos, key=lambda x: x[0]) if custos else (np.inf, None, [])          # paleta de uma ou duas cores: nao ha vaga para dividir
            if c < .5 * miudo * area:
                X = des[..., 0] * np.sqrt(a)[:, None]; u = np.linalg.svd(X, full_matrices=False)[0][:, 0] >= 0; w = a[u].sum() / area
                if .15 < w < .85:
                    A, B = [(a[q][:, None, None] * E[q]).sum(0) / a[q].sum() for q in (u, ~u)]; perto = np.argsort(((MD[s] - alvo) ** 2).sum(1))[:40]; T = MD[s][perto]; amp = 2 * np.sqrt(miudo)
                    cu = lambda x, y: 4 * ((x + y) / 2 - alvo) @ ((x + y) / 2 - alvo) + (np.linalg.norm(x - y) - amp) ** 2 + 1.5 * (((x - y)[1:]) ** 2).sum() + (1e6 if x[0] <= y[0] else 0)
                    _, x, y = min((cu(T[i], T[k]), int(perto[i]), int(perto[k])) for i in range(len(T)) for k in range(len(T)) if i != k); cedo = A[:, 0] >= B[:, 0]
                    if len(set(cedo.tolist())) > 1:
                        oa, ob = tuple(x if q else y for q in cedo), tuple(y if q else x for q in cedo)
                        for t in (0, 1): k, b = vai[t]; lut[t, p][k] = b
                        pal[p][j], pal[p][v] = ponta(ch, oa), ponta(ch, ob); lut[s, p][viv[~u]] = v; mexida |= {j, v}; feito = "dividida com a vaga %d (custo %.2f)" % (v, c / (miudo * area)), x, y
                        # as cores dela na outra claridade e as paradas ficam na metade mais perto
            if not feito:
                n = tuple(int(((MD[s] - x) ** 2).sum(1).argmin()) for x in g); n = n if sw(MD[s][list(n)]) <= FOLGA * sw(g) + SOBRA else (int(((MD[s] - alvo) ** 2).sum(1).argmin()),) * len(o)
                pal[p][j] = ponta(ch, n); mexida.add(j); feito = "a media", *sorted(set(n))
            relato.append((p, j, "area %d" % area, "SNES %.1f nossa %.1f" % (sw(g), sw(nossa)), *feito))
    return relato, tons

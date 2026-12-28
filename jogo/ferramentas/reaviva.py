"""Segunda busca das cores do cenario, a partir do que refina() entregou.  28/12/2026
Em refina() a cor nova de uma vaga so recebe os pontos que a vaga ja tinha, e a conta olha quase so ponto a ponto: o chao da feira (azulado no SNES) ficava cinza, porque o cinza e a cor mais perto de cada ponto.
Aqui cada vaga e provada com as 512 cores e com TODAS as cores do SNES que ganhariam ali, e a cor media de cada celula vale mais: cinza com azul da o azul-escuro que o Mega nao tem.
Quem diz se ficou melhor e escala(): a diferenca vista de perto (ponto a ponto) e de longe (medias de 2x2, 4x4 e 8x8). Se nao melhora, fica o que estava."""
import numpy as np
f = np.float32
FICAM, PASSAM, LONGE, VOLTAS, MINIMO, TROCAS, AMOSTRA = 8, 4, 90., 3, .9998, 120, 1500      # candidatas de cada conta; quantas vao da amostra para a conta inteira; quanto o ponto pode piorar para acertar a media; voltas; o que conta como melhora; celulas da amostra


def _rgb(L):                                    # de Lab (com os pesos LU ja tirados) para a luz de cada cor, 0 a 1, linear
    y = (L[..., 0] + 16) / 116; x = y + L[..., 1] / 500; z = y - L[..., 2] / 200; g = lambda t: np.where(t ** 3 > .008856, t ** 3, (t - 16 / 116) / 7.787)
    return (np.stack([g(x) * .9505, g(y), g(z) * 1.089], -1) @ np.linalg.inv(np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]])).T).clip(0, 1)


def _lab(c):                                    # o mesmo caminho de volta, a partir da luz linear
    x = c @ np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]).T / np.array([.9505, 1, 1.089]); x = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * x[..., 1] - 16, 500 * (x[..., 0] - x[..., 1]), 200 * (x[..., 1] - x[..., 2])], -1)


def escala(r, tons, alvo, celulas, area, LU):
    """Diferenca media de cor entre o SNES e o que sai com r = (pal, lut, sh, pa, pb), vista em 4 distancias: 1, 2, 4 e 8 pontos. Cada celula vale pela area em que aparece."""
    pal, lut, sh, pa, pb = r; lut = np.asarray(lut); a, b = [np.asarray(x).astype(int) for x in celulas]; al = _rgb(alvo / LU); T = np.stack([[_rgb(np.asarray(tons[s])[np.asarray(pal[p])[lut[s, p]]] / LU) for p in range(len(pal))] for s in (0, 1)])
    s = np.asarray(sh)[:, None]; p, q = [np.asarray(x)[:, None] for x in (pa, pb)]; f_, g_ = (a > 0)[..., None], (b > 0)[..., None]
    O, V = [np.where(f_, x, np.where(g_, y, 0)).reshape(-1, 8, 8, 3) for x, y in ((al[a], al[b]), (T[s, p, a], T[s, q, b]))]; w = area / area.sum()
    return [float(np.sqrt(((_lab(O.reshape(-1, 8 // k, k, 8 // k, k, 3).mean((2, 4))) - _lab(V.reshape(-1, 8 // k, k, 8 // k, k, 3).mean((2, 4)))) ** 2).sum(-1)).reshape(len(a), -1).mean(1) @ w) for k in (1, 2, 4, 8)]


def reaviva(ha, hb, peso, pal, lut, D, tons, alvo, vizinhas, limites, celulas, MEDIA, EMENDA, TEXTURA, presa=None, veda=None, opcoes=512, conta=None):
    """-> pal, lut, sh, pa, pb, (nota antes, nota depois). limites: quantas cores cabem em cada paleta livre. As vagas com cor de 512 para cima (as que mudam sozinhas) ficam."""
    P = len(pal); pal = [list(map(int, x)) for x in pal]; lut = np.array(lut); usa = np.nonzero((ha.sum(0) + hb.sum(0)) > 0)[0]; K = len(usa); r = np.arange(K)
    HA, HB = ha[:, usa].astype(f), hb[:, usa].astype(f); D = [x[usa].astype(f) for x in D]; tons = [np.asarray(t, f) for t in tons]; T = alvo[usa].astype(f); peso = peso.astype(f)
    G0 = HA @ T + HB @ T; N = np.maximum(1, (HA + HB).sum(1)); mapa = [lut[:, p][:, usa].copy() for p in range(P)]
    for p in range(2): pal[p] += [pal[p][0]] * (limites[p] - len(pal[p]))                                          # paleta que parou antes de encher: o que falta entra como vaga
    n0 = ha.shape[1]; de = np.full(n0, -1); de[usa] = r; pares = None
    if TEXTURA:                                                                                                       # os mesmos pares de refina(): cores que se encostam na celula
        a, b = [x.reshape(-1, 8, 8).astype(int) for x in celulas]; N2 = []
        for x, m in ((a, a > 0), (b, a == 0)):
            l = []
            for u, v in (((slice(None), slice(None), slice(0, 7)), (slice(None), slice(None), slice(1, 8))), ((slice(None), slice(0, 7)), (slice(None), slice(1, 8)))):
                i, j = np.minimum(x[u], x[v]), np.maximum(x[u], x[v]); ok = m[u] & m[v] & (i != j); c = np.broadcast_to(np.arange(len(x))[:, None, None], i.shape); l.append(np.stack([c[ok], i[ok] * n0 + j[ok]]))
            N2.append(np.concatenate(l, 1))
        k, w = np.unique(np.concatenate([l[1] for l in N2]), return_inverse=True)
        if len(k):
            g = np.bincount(w, weights=peso[np.concatenate([l[0] for l in N2])]); top = np.argsort(-g)[:200]; pos = np.full(len(k), -1); pos[top] = np.arange(len(top)); k = k[top]; pi, pj = de[k // n0], de[k % n0]; q = []; z = 0
            for l in N2: y = pos[w[z:z + l.shape[1]]]; z += l.shape[1]; h = np.zeros((len(HA), len(top)), f); np.add.at(h, (l[0][y >= 0], y[y >= 0]), .5); q.append(h)
            pares = pi, pj, T[pi] - T[pj], q[0], q[1]
    VEDA = None if veda is None else veda.astype(f) * f(1e9); PRE = np.zeros((2, len(HA)), f) if presa is None else presa.astype(f)
    SA = np.arange(len(HA)); SA = SA if len(HA) <= AMOSTRA else np.unique(np.searchsorted(np.cumsum(peso * N) / (peso * N).sum(), (np.arange(AMOSTRA) + .5) / AMOSTRA).clip(0, len(HA) - 1)); ac = np.cumsum(peso * N) / (peso * N).sum()      # a amostra das celulas, pelo peso, sempre a mesma
    vez = np.bincount(np.searchsorted(ac, (np.arange(AMOSTRA) + .5) / AMOSTRA).clip(0, len(HA) - 1), minlength=len(HA))[SA] if len(HA) > AMOSTRA else peso; ws = (vez / N[SA]).astype(f) if len(HA) > AMOSTRA else peso
    PED = {True: (HA[SA], HB[SA], *((pares[3][SA], pares[4][SA]) if pares else (None, None)), VEDA[SA] if VEDA is not None else None), False: (HA, HB, *((pares[3], pares[4]) if pares else (None, None)), VEDA)}
    def opcao(p, m, q, am=False):
        o = []; HA_, HB_, NA, NB, VE = PED[am]
        for s in (0, 1):
            c = np.array(q)[m[s]]; e, g = D[s][r, c], tons[s][c]; x, y = HA_ @ e, HB_ @ e
            if pares: pi, pj, dT = pares[:3]; z = TEXTURA * ((g[pi] - g[pj] - dT) ** 2).sum(1); x += NA @ z; y += NB @ z
            if veda is not None and p >= 2: x = x + VE; y = y + VE
            o.append((x, y, HA_ @ g, HB_ @ g))
        return o
    op = [opcao(p, mapa[p], pal[p]) for p in range(P)]
    def par(x, y, s, S=slice(None)): g = x[2] + y[3] - G0[S]; return x[0] + y[1] + MEDIA * (g * g).sum(1) / N[S] + PRE[s][S]
    def total(): return np.stack([par(op[a][s], op[b][s], s) for s in (0, 1) for a in range(P) for b in range(P)])  # [sombra * P * P, celula]
    def nota_com(p, novo, fora, am=False):
        S = SA if am else slice(None); m = fora[S].copy(); velho = opa if am else op
        for s in (0, 1):
            for q in range(P):
                np.minimum(m, par(novo[s], (novo if q == p else velho[q])[s], s, S), out=m)
                if q != p: np.minimum(m, par(velho[q][s], novo[s], s, S), out=m)
        return float(m @ (ws if am else peso))
    def sem(p, t): t = t.reshape(2, P, P, -1); k = [q for q in range(P) if q != p]; return t[:, k][:, :, k].min((0, 1, 2))
    def muda(p, t):
        """quanto a nota muda se a cor k (na claridade s) for para cada uma das opcoes, com as celulas como estao: [2][cor, opcao]"""
        o = t.argmin(0); s_, a_, b_ = o // (P * P), o // P % P, o % P; R = np.zeros_like(G0)
        for s in (0, 1):
            for q in range(P): k = (s_ == s) & (a_ == q); R[k] += op[q][s][2][k]; k = (s_ == s) & (b_ == q); R[k] += op[q][s][3][k]
        R -= G0; x = []
        for s in (0, 1):
            A, V, Q = np.zeros(K, f), np.zeros((K, 3), f), np.zeros(K, f)
            for H, l in ((HA, a_), (HB, b_)):
                k = (s_ == s) & (l == p)
                if k.any(): h = H[k]; w = peso[k]; A += w @ h; V += h.T @ (R[k] * (w / N[k])[:, None]); Q += (w / N[k]) @ (h * h)
            c0 = np.array(pal[p])[mapa[p][s]]; g = tons[s][:opcoes]; t0 = tons[s][c0]; d2 = (g * g).sum(1)[None] - 2 * t0 @ g.T + (t0 * t0).sum(1)[:, None]
            e = A[:, None] * (D[s][:, :opcoes] - D[s][r, c0][:, None]); em = 2 * MEDIA * (V @ g.T - (V * t0).sum(1)[:, None]) + MEDIA * d2 * Q[:, None]
            longe = D[s][:, :opcoes] > np.maximum(D[s][r, c0][:, None], D[s][:, np.array(pal[p])].min(1)[:, None]) + LONGE; e[longe & (A > 0)[:, None]] = 1e12; x.append((e, em, A))
        return x
    t = total(); melhor = antes = float(t.min(0) @ peso); feitas = []
    for volta in range(VOLTAS):
        ini = melhor
        for p in range(2):
            uso = np.zeros(len(pal[p]))
            for s, (_, _, A) in enumerate(muda(p, t)): np.add.at(uso, mapa[p][s], A)
            for j in np.argsort(uso, kind="stable"):
                j = int(j)
                M = muda(p, t); outros = [i for i in range(len(pal[p])) if i != j]; fora = sem(p, t); ach = None; pq = np.array(pal[p])[outros]; pode = pq < opcoes; prova = {}
                # duas contas: so o erro da propria cor (segura), e com o que ela conserta na media das celulas (a soma das correcoes passa do ponto, por isso so uma parte)
                for parte in (0., .35):
                    ganho = np.zeros(opcoes); para = []
                    for s, (e0, em, A) in enumerate(M):
                        e = e0 + parte * em; oc = np.where(pode[None], e[:, np.minimum(pq, opcoes - 1)], 1e12); i = oc.argmin(1); alt = oc[r, i]; meu = mapa[p][s] == j
                        base = np.where(meu, np.where(alt >= 1e12, A * 400, alt), 0); para.append((e, A, meu, np.array(outros)[i], base)); ganho += np.minimum(base[:, None], e).sum(0)
                    ganho[[c for c in pal[p] if c < opcoes]] = 1e18
                    for c in map(int, np.argsort(ganho, kind="stable")[:FICAM]): prova[c, parte] = para
                fila = []; opa = [[tuple(y[SA] for y in x) for x in o] for o in op] if len(SA) < len(HA) else op
                for (c, _), para in prova.items():
                    q = list(pal[p]); q[j] = c; m = mapa[p].copy()
                    for s, (e, A, meu, alt, base) in enumerate(para):
                        m[s] = np.where((e[:, c] < base) | (A == 0) & meu, j, np.where(meu, alt, m[s])); z = A == 0; m[s][z] = D[s][z][:, q].argmin(1)      # cor que essa paleta nao pinta agora: a mais parecida, para a celula poder mudar de paleta depois
                    fila.append((nota_com(p, opcao(p, m, q, True), fora, True) if len(SA) < len(HA) else 0, len(fila), c, q, m))
                for _, _, c, q, m in sorted(fila, key=lambda v: v[:2])[:PASSAM if len(SA) < len(HA) else None]:
                    x = opcao(p, m, q); n = nota_com(p, x, fora)
                    if n < melhor * MINIMO: melhor = n; ach = c, m, x
                if ach: feitas.append((p, j, pal[p][j], ach[0])); pal[p][j], mapa[p], op[p] = ach; t = total()
        for p in range(P):                                                                                          # para que vaga vai cada cor do SNES
            M = muda(p, t); L = []
            for s, (e, em, A) in enumerate(M):
                e = e + em; pq = np.array(pal[p]); oc = np.where(pq[None] < opcoes, e[:, np.minimum(pq, opcoes - 1)], 1e12); i = oc.argmin(1); L += [(float(oc[k, i[k]]), s, k, int(i[k])) for k in np.nonzero((oc[r, i] < -1e-6 * melhor) & (i != mapa[p][s]))[0]]
            fora = sem(p, t); mu = False
            for _, s, k, i in sorted(L)[:TROCAS]:
                m = mapa[p].copy(); m[s, k] = i; x = opcao(p, m, pal[p]); n = nota_com(p, x, fora)
                if n < melhor * .99999: melhor = n; mapa[p], op[p] = m, x; mu = True
            if mu: t = total()
        if melhor > ini * .998: break
    # celulas: a melhor escolha de cada uma, olhando as vizinhas para nao aparecer emenda (a mesma conta de refina)
    t = t * (1 / N); M = np.stack([tons[s][np.array(pal[p])[mapa[p][s]]] for s in (0, 1) for p in range(P)]); dif = ((M[:, None] - M[None]) ** 2).sum(-1); o = t.argmin(0); fa, fb = HA / N[:, None], HB / N[:, None]; V = [[] for _ in range(len(HA))]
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
    for p in range(P): lut[:, p][:, usa] = mapa[p]
    if conta is not None: conta += feitas
    return pal, lut, o // (P * P), o // P % P, o % P, (antes, melhor)


def olho(o, f):
    """Quanto a imagem pronta (f) difere da do SNES (o), as duas de 0 a 255: a cor media vista de perto e cada vez mais de longe (1, 2, 4 e 8 pontos) e as emendas, celulas vizinhas iguais no SNES e diferentes aqui"""
    lin = lambda a: ((a / 255.) ** 2.2).astype(np.float32); o, f = lin(np.asarray(o)), lin(np.asarray(f)); H, W = o.shape[0] // 8 * 8, o.shape[1] // 8 * 8; o, f = o[:H, :W], f[:H, :W]; r = 0
    M = np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]], np.float32) / np.array([.9505, 1, 1.089], np.float32)
    def cor(x): x = np.maximum(x @ M, 1e-6); x = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116); return np.stack([116 * x[..., 1] - 16, 500 * (x[..., 0] - x[..., 1]), 200 * (x[..., 1] - x[..., 2])], -1)
    for b in (1, 2, 4, 8):
        if b > 1: o, f = [x.reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2, 3).mean((1, 3)) for x in (o, f)]
        a, z = cor(o), cor(f); v = a[..., 0] > 1.5; r += float(np.sqrt(((a - z) ** 2).sum(-1))[v].mean()) if v.any() else 0.
    e = a - z; ruins = 0
    for x in (0, 1): n = v.shape[x]; dois = np.take(v, range(1, n), x) & np.take(v, range(n - 1), x); ruins += int((dois & (np.linalg.norm(np.diff(a, axis=x), axis=-1) < 5) & (np.linalg.norm(np.diff(e, axis=x), axis=-1) > 9)).sum())
    return r + 30 * ruins / max(1, int(v.sum()))

"""Os tons de uma cena escura, escolhidos pelo conjunto (o Fim dos Tempos, cena 464; Lucas, 29/12/2026).
No escuro os degraus do Mega sao largos: tres tons da pedra viravam um so, e a ponte e o piso iluminado ficavam chapados; o chao fora da luz, quase preto no SNES, ganhava pontos verdes e azuis bem mais claros.
Aqui cada cor do SNES ganha uma cor, ou uma trama de duas de claridade parecida (o olho nao ve a trama), e a conta olha tambem os vizinhos: dois tons que se encostam no SNES tem de continuar diferentes.
As cores das paletas 0 e 1 e a paleta de cada desenho saem da mesma conta. Nenhum desenho novo: nao gasta memoria de video nem quadro."""
import numpy as np, cena_grande as cg, fino
from collections import Counter, defaultdict
from cores import CLARO, MD, SOMBRA, lab
CENAS = {464: [((544, 318, 650, 432), 4.), ((486, 202, 522, 272), 2.)], 474: []}         # a cena e os lugares dela que pesam mais: a ponte e a porta
LIMITES = {464: (8.4, 34., 0.), 474: (11., 30., 13.8)}; LIMITE = [8.4, 40., 0.]          # na trama: a diferenca de claridade e de matiz que as duas cores podem ter, e a de claridade com o azul mais fundo (0: ele nao entra; no mar da 464 virava uma grade de pontos). Matiz longe demais some no jogo, mas vira mancha verde e vermelha na imagem esticada
PONTILHA, VIZINHO, SOME, TETO = .1, .7, 8., 4       # custo da trama; peso dos vizinhos; quanto pior e o contraste que some; usos de um desenho que contam
LU = np.array([1.5, 1.5, 1.5]); lab3 = lambda z: lab(z) * LU; AZUL = int(np.nonzero((MD == [0, 0, 1]).all(1))[0][0]); cor = lambda i: np.asarray(cg.rgb_de(np.atleast_1d(i))).astype(float) / 31
GRADE = np.array([[0, 2], [3, 1]])[np.arange(8)[:, None] % 2, np.arange(8)[None] % 2].ravel()
def usos(d):                                                # de cada desenho: em que paleta e claridade ele aparece, e sobre que cores do SNES, virado como ele e guardado
    F = defaultdict(Counter); g8 = np.arange(64).reshape(8, 8)
    for c in d.cs:
        w = np.asarray(c.mapa).reshape(2, -1); s = ((w[0] | w[1]) & 0x8000 == 0).astype(int)
        for k, z in enumerate((c.a, c.b)):
            z = z[:, 0].reshape(-1, 64).astype(np.int32); pc = cg.peca(w[k])
            for i in np.nonzero(pc)[0]: v = int(w[k, i] >> 11 & 3); o = g8[:, ::-1] if v & 1 else g8; F[int(pc[i])][int(w[k, i] >> 13 & 3), int(s[i]), k, z[i][(o[::-1] if v & 2 else o).ravel()].tobytes()] += 1
    return F
def itens(ok, x, p, mexe):                                  # as cores do SNES da paleta p, o peso de cada uma e quem encosta em quem
    I, W, N = {}, Counter(), Counter()
    for g, (q, s, n, v) in ok.items():
        if q != p: continue
        w, k = n ** .5, np.full(64, -1)
        for j in np.nonzero((x[g] > 0) & ~mexe[p, x[g]] & (v > 0) & (v < cg.VIVO))[0]: k[j] = I.setdefault((int(v[j]), s), len(I)); W[k[j]] += w
        k = k.reshape(8, 8)
        for a, b in ((k[:, :-1], k[:, 1:]), (k[:-1], k[1:])):
            m = (a >= 0) & (b >= 0) & (a != b)
            for u, z in zip(a[m], b[m]): N[min(u, z), max(u, z)] += w
    n = len(I); A = np.zeros((n, n)); ks = sorted(I, key=I.get)
    for (a, b), z in N.items(): A[a, b] += z; A[b, a] += z
    return ks, np.array([W[i] for i in range(n)], float), A, lab3(cor(np.array([k[0] for k in ks]))), np.array([k[1] for k in ks])
def opcoes(c):                                              # cada cor da paleta, e cada trama de duas (1 em 4 ou 2 em 4): (a, b, quantos), a cor que o olho ve e o custo
    T = np.stack([CLARO[c], SOMBRA[c]]); L = lab3(T); n = range(len(c)); perto = lambda a, b: abs(L[1, a, 0] - L[1, b, 0]) < (LIMITE[2] if AZUL in (c[a], c[b]) else LIMITE[0]) and np.linalg.norm(L[1, a, 1:] - L[1, b, 1:]) < LIMITE[1]
    pa = np.array([(a, a, 0) for a in n] + [(a, b, r) for a in n for b in n if a != b and perto(a, b) for r in (1, 2)]); r = pa[:, 2:] / 4
    D = L[:, pa[:, 0]] - L[:, pa[:, 1]]; return pa, lab3(fino.volta_(fino.linear(T[:, pa[:, 0]]) * (1 - r) + fino.linear(T[:, pa[:, 1]]) * r)), PONTILHA * (D[..., 0] ** 2 * 3 + (D[..., 1:] ** 2).sum(-1) * .5) * pa[:, 2] * (4 - pa[:, 2]) / 4
def contraste(dn, ds): return ((dn - ds) ** 2).sum(-1) * np.where((abs(dn[..., 0]) < .5 * abs(ds[..., 0])) & (abs(ds[..., 0]) > 1.5), SOME, 1)
def custo(op, w, A, S, s, e):
    m = op[1][s, e]; a, b = np.nonzero(np.triu(A)); return float((w * (((m - S) ** 2).sum(-1) + op[2][s, e])).sum()) + VIZINHO * float((A[a, b] * contraste(m[a] - m[b], S[a] - S[b])).sum())
def tabela(op, w, A, S, s, voltas=6):                       # a opcao de cada cor do SNES, uma de cada vez, ate nenhuma querer mudar
    M = op[1][s]; un = (((M - S[:, None]) ** 2).sum(-1) + op[2][s]) * w[:, None]; e = un.argmin(1)
    for _ in range(voltas):
        muda = False
        for i in np.argsort(-w):
            v = np.nonzero(A[i])[0]
            if not len(v): continue
            k = int((un[i] + VIZINHO * (A[i, v][None] * contraste(M[i][:, None] - M[v, e[v]][None], (S[i] - S[v])[None])).sum(1)).argmin()); muda |= k != e[i]; e[i] = k
        if not muda: break
    return e, custo(op, w, A, S, s, e)
def busca(pal, ok, x, p, mexe, fixos):                      # troca as cores da paleta uma a uma, e aos pares quando so um par resolve
    ks, w, A, S, s = itens(ok, x, p, mexe); livres = [j for j in range(len(pal)) if not mexe[p, j + 1]]; P = list(pal); conta = lambda Q, n=3: tabela(opcoes([Q[j] for j in livres]), w, A, S, s, n)
    LS = lab3(SOMBRA); Dt = ((np.stack([lab3(CLARO), LS])[s] - S[:, None]) ** 2).sum(-1) * w[:, None]; melhor = conta(P, 6)[1]; sem = lambda j: Dt[:, [P[k] for k in livres if k != j]].min(1)
    for _ in range(12):
        cand, achou = [], None
        for j in livres:
            if j + 1 not in fixos: g = np.minimum(sem(j)[:, None], Dt).sum(0); cand += [(float(g[k]), j, int(k)) for k in np.argsort(g)[:7] if int(k) not in P]
        for _, j, k in sorted(cand)[:45]:
            Q = list(P); Q[j] = k; c = conta(Q)[1]
            if c < melhor * .997 and (achou is None or c < achou[0]): achou = c, Q
        if not achou:
            base, mov = sem(-1), []
            for i in [i for i in np.argsort(-base)[:9] if s[i] == 1]:
                pr = np.array([a for a in range(512) if abs(LS[a, 0] - S[i, 0]) < 12 and np.linalg.norm(LS[a, 1:] - S[i, 1:]) < 45], int)
                if len(pr) < 2: continue
                dl = abs(LS[pr][:, None, 0] - LS[pr][None, :, 0]); er = ((lab3(fino.volta_((fino.linear(SOMBRA[pr])[:, None] + fino.linear(SOMBRA[pr])[None]) / 2)) - S[i]) ** 2).sum(-1) + PONTILHA * dl ** 2 * 3 / 4 + 1e9 * (dl > LIMITE[0])
                mov += [tuple(int(pr[q]) for q in np.unravel_index(z, er.shape)) for z in np.argsort(er, None)[:12:2]]
            sobra = [j for _, j in sorted((float(sem(j).sum()), j) for j in livres if j + 1 not in fixos)[:5]]
            for a, b in dict.fromkeys(mov):
                for i1 in range(len(sobra)):
                    for i2 in range(i1):
                        Q = list(P); Q[sobra[i1]], Q[sobra[i2]] = a, b
                        if a == b or len(set(Q)) < len(set(P)): continue
                        c = conta(Q)[1]
                        if c < melhor * .99 and (achou is None or c < achou[0]): achou = c, Q
        if not achou: break
        melhor, P = achou
    op = opcoes([P[j] for j in livres]); e = tabela(op, w, A, S, s, 12)[0]; return P, {q: (livres[op[0][e[i], 0]] + 1, livres[op[0][e[i], 1]] + 1, int(op[0][e[i], 2])) for i, q in enumerate(ks)}
def tons(d):
    alvo = [c for c in d.cs if c.n in CENAS]
    if not alvo: return 0
    LIMITE[:] = LIMITES.get(alvo[0].n, (8.4, 40., 0.)); x = np.asarray(d.tiles)[:, 0].reshape(len(d.tiles), 64).astype(int); _, mexe, _ = fino.paletas(d); velha = [list(q) for q in d.pal]; ok, fixos = {}, {0: set(), 1: set()}
    for g, C in usos(d).items():
        ps, ss = {k[0] for k in C}, {k[1] for k in C}
        if d.anda[g] or len(ps) > 1 or len(ss) > 1 or min(ps) > 1:
            for p in ps & {0, 1}: fixos[p] |= set(np.unique(x[g]).tolist()) - {0}          # desenho que nao da para mexer: as cores dele ficam
            continue
        ok[g] = min(ps), min(ss), min(sum(C.values()), TETO), np.frombuffer(max(C, key=C.get)[3], np.int32).astype(int)
    for g, (p, s, n, v) in ok.items(): fixos[p] |= {int(j) for j in np.unique(x[g][(v >= cg.VIVO) & (x[g] > 0)]) if not mexe[p, j]}
    for p in (0, 1): fixos[p] |= {j for j in range(1, len(velha[p]) + 1) if max(MD[velha[p][j - 1]]) == 0}
    fixos[0] |= {1}                                         # a redoma: pouca area, cor unica
    parado = {g for g, (p, s, n, v) in ok.items() if mexe[p, x[g]].any() or (v >= cg.VIVO).any() or ((x[g] > 0) & (v <= 0)).any()}
    for c in alvo:
        for (x0, y0, x1, y1), q in CENAS[c.n]:
            for g in set(np.unique(cg.peca(np.asarray(c.mapa)[:, y0 // 8:y1 // 8, x0 // 8:x1 // 8])).tolist()) & set(ok): p, s, n, v = ok[g]; ok[g] = p, s, n * q * q, v
    dono = {g: v[0] for g, v in ok.items()}; P, T = {p: list(velha[p]) for p in (0, 1)}, {}; pode = {p: [j for j in range(1, len(velha[p]) + 1) if not mexe[p, j]] for p in (0, 1)}
    de = lambda p: {g: x[g] if dono[g] == p else (x[g] > 0) * pode[p][0] for g in ok}
    for volta in range(4):
        for p in (0, 1): P[p], T[p] = busca(P[p], ok, de(p), p, mexe, fixos[p])
        if volta == 3: break
        op = {p: opcoes([P[p][j - 1] for j in pode[p]]) for p in (0, 1)}; onde = {p: {tuple(r): i for i, r in enumerate(op[p][0].tolist())} for p in (0, 1)}
        for g, (p, s, n, v) in list(ok.items()):            # cada desenho vai para a paleta em que fica mais perto do SNES
            m = (x[g] > 0) & (v > 0) & (v < cg.VIVO)
            if g in parado or not m.any(): continue
            k = np.where(m, v, 0).reshape(8, 8); I = np.unique(k[k > 0]); at = {int(i): a for a, i in enumerate(I)}; w = np.array([(k == i).sum() for i in I], float); A = np.zeros((len(I),) * 2)
            for a, b in ((k[:, :-1], k[:, 1:]), (k[:-1], k[1:])):
                q = (a > 0) & (b > 0) & (a != b)
                for u, z in zip(a[q], b[q]): A[at[int(u)], at[int(z)]] += 1; A[at[int(z)], at[int(u)]] += 1
            S = lab3(cor(I)); cu = []
            for q in (0, 1): e = np.array([onde[q][pode[q].index(T[q][int(i), s][0]), pode[q].index(T[q][int(i), s][1]), T[q][int(i), s][2]] if (int(i), s) in T[q] else int((((op[q][1][s] - S[a]) ** 2).sum(-1) + op[q][2][s]).argmin()) for a, i in enumerate(I)]); cu.append(custo(op[q], w, A, S, np.full(len(I), s), e))
            q = int(np.argmin(cu))
            if q != p and cu[q] < cu[p] * .93: ok[g] = q, s, n, v
    n = 0
    for g, (p, s, _, v) in ok.items():
        y = x[g].copy(); L = lab3((CLARO, SOMBRA)[s][P[p]])
        for j in np.nonzero((x[g] > 0) & ~mexe[dono[g], x[g]])[0]:
            k = T[p].get((int(v[j]), s))
            if k: y[j] = k[1] if GRADE[j] < k[2] else k[0]
            elif v[j] < cg.VIVO: o = lab3(cor(v[j]))[0] if v[j] > 0 else lab3((CLARO, SOMBRA)[s][velha[dono[g]][x[g][j] - 1]]); y[j] = min(pode[p], key=lambda m: float(((L[m - 1] - o) ** 2).sum()))
        if (y != x[g]).any(): fino.troca(d, g, y.reshape(8, 8).astype(d.tiles.dtype)); n += 1
    foi = [g for g in ok if ok[g][0] != dono[g]]; lut = np.arange(len(d.tiles)) * 0 - 1; lut[foi] = [ok[g][0] for g in foi]
    for c in d.cs: w = np.asarray(c.mapa); l = lut[cg.peca(w)]; c.mapa = np.where(l >= 0, w & ~0x6000 | (l.clip(0) << 13).astype(w.dtype), w).astype(w.dtype)
    for p in (0, 1): d.pal[p] = np.array(P[p], d.pal[p].dtype) if isinstance(d.pal[p], np.ndarray) else P[p]
    print("  tons:", n, "desenhos refeitos,", len(foi), "mudaram de paleta |", *(" ".join("%d%d%d" % tuple(MD[k]) for k in P[p]) + " |" for p in (0, 1))); return n
def virado(z, v): z = z[..., ::-1] if v & 1 else z; return z[..., ::-1, :] if v & 2 else z
def olho(q): return lab3(fino.volta_(np.maximum(borra(np.tile(q, (3, 3, 1)))[8:16, 8:16], 0)))                  # um desenho 8 x 8 (luz linear) repetido, como o olho o junta
def borra(z): return borra1(borra1(z))
CHAO = {280: dict(claro=16., escuro=6., vizinho=.5, limite=(14.5, 25., 13.8))}                         # a festa da Ayla: ate que claridade do SNES a celula lisa ganha desenho, e ate qual a cor e refeita
def chao(d):
    """O chao que sumiu: muitos desenhos escuros do SNES tinham virado um so, todo preto ou de uma cor lisa (a festa da Ayla, cena 280: blocos pretos no chao de terra). Cada um volta a ter o seu desenho, com as cores
    que a paleta ja tem. O lugar na memoria de video sai de juntar os desenhos mais parecidos que aparecem juntos nas janelas mais cheias."""
    c = next((c for c in d.cs if c.n in CHAO), None)
    if c is None: return 0
    global VIZINHO; k0, r = (list(LIMITE), VIZINHO), CHAO[c.n]; LIMITE[:], VIZINHO = r["limite"], r["vizinho"]; dep = fino.linear
    try:
        w = np.asarray(c.mapa).reshape(2, -1); A, B = (fino.le(d, q).reshape(-1, 64) for q in w); s = ((w[0] | w[1]) & 0x8000 == 0).astype(int); t, mexe, _ = fino.paletas(d); N = t[s[:, None], np.where(A > 0, (w[0] >> 13 & 3)[:, None], (w[1] >> 13 & 3)[:, None]), np.where(A > 0, A, B)]
        v = np.where(c.a[:, 0] > 0, c.a[:, 0], c.b[:, 0]).reshape(-1, 64).astype(int); alvo, viva, _ = fino.pontos(c); L, Ln = lab(alvo), lab(N); m = L[..., 0].mean(1); cam = np.where((A > 0).all(1), 0, np.where((A == 0).all(1), 1, -1)); ve = (m > .8) & ~viva.any(1) & (cam >= 0)
        preto = (N.max(-1) < .012).all(1); liso = (N == N[:, :1]).all((1, 2)) & (s == 1) & (m < r["claro"]) & ((L[..., 0].std(1) > .9) | (abs(L.mean(1) - Ln.mean(1)) > [1.5, 3, 3]).any(1)); can, onde = {}, {}
        for i in np.nonzero(ve & (preto | liso))[0]:
            z = v[i].reshape(8, 8); f = next((f for f in range(4) if virado(z, f).tobytes() in can), None)
            if f is None: f = 0; can[z.tobytes()] = len(can)
            onde[int(i)] = can[virado(z, f).tobytes()], f
        if not onde: return 0
        pad = [np.frombuffer(k, int).reshape(8, 8) for k in can]; uso = np.bincount([a for a, _ in onde.values()], minlength=len(pad)); I = sorted({int(i) for z in pad for i in np.unique(z)}); at = {i: a for a, i in enumerate(I)}; W = np.zeros(len(I)); M = np.zeros((len(I),) * 2); rgb = np.array([cor(i)[0] if 0 < i < cg.VIVO else np.zeros(3) for i in I]); T = {}
        for z, n in zip(pad, uso):
            k = np.vectorize(at.get)(z); np.add.at(W, k.ravel(), n ** .5)
            for a, b in ((k[:, :-1], k[:, 1:]), (k[:-1], k[1:])): q = a != b; np.add.at(M, (a[q], b[q]), n ** .5); np.add.at(M, (b[q], a[q]), n ** .5)
        pode = {p: [j for j in range(1, len(d.pal[p]) + 1) if not mexe[p, j]] for p in (0, 1)}; op = {p: opcoes([d.pal[p][j - 1] for j in pode[p]]) for p in (0, 1)}; feito = []
        for p in (0, 1): e = tabela(op[p], W, M, lab3(rgb), np.ones(len(I), int))[0]; T[p] = np.array([[pode[p][op[p][0][k, 0]], pode[p][op[p][0][k, 1]], op[p][0][k, 2]] for k in e])
        for z in pad:                                       # cada um na paleta em que fica mais perto e com menos trama
            k = np.vectorize(at.get)(z); al = olho(dep(rgb[k])); o = []
            for p in (0, 1): tr = T[p][k]; y = np.where(GRADE.reshape(8, 8) < tr[..., 2], tr[..., 1], tr[..., 0]); q = olho(dep(t[1, p][y])); o.append((float(((q - al) ** 2).sum(-1).mean()) + .1 * float(((lab3(t[1, p][y]) - q) ** 2).sum(-1).mean()), p, y))
            feito.append(min(o, key=lambda k: k[0])[1:])
        n0 = len(d.tiles); K = len(feito); d.tiles = np.concatenate([d.tiles, np.zeros((K,) + d.tiles.shape[1:], d.tiles.dtype)]); d.anda = np.append(d.anda, np.zeros(K, d.anda.dtype)); d.rec.extend([(0, cg.VAZIO, 0)] * K); antes = np.asarray(c.mapa).copy()
        for k, (p, y) in enumerate(feito): fino.troca(d, n0 + k, y.astype(d.tiles.dtype))
        for q in d.cs: q.lugar = np.append(q.lugar, np.zeros(K, np.asarray(q.lugar).dtype))
        u = w.copy()
        for i, (k, f) in onde.items(): u[cam[i], i] = cg.palavra(n0 + k) | feito[k][0] << 13 | f << 11; u[:, i] &= 0x7FFF
        c.mapa = u.reshape(antes.shape).astype(antes.dtype); cg.lugares(d, c); F = usos(d); x = np.asarray(d.tiles)[:, 0].reshape(len(d.tiles), 64).astype(int); ok, fundo = {}, {}; refeitos = 0
        for g, C in F.items():
            ps, ss = {k[0] for k in C}, {k[1] for k in C}
            if d.anda[g] or len(ps) > 1 or len(ss) > 1 or min(ps) > 1 or g >= n0: continue
            z = np.frombuffer(max(C, key=C.get)[3], np.int32).astype(int); q = z[(z > 0) & (z < cg.VIVO)]; ok[g] = min(ps), min(ss), min(sum(C.values()), 6), z
            if len(q) and lab(cor(q))[:, 0].mean() <= r["escuro"]: fundo[g] = ok[g]
        for p in (0, 1):                                    # os desenhos escuros em volta usam a mesma regra: sem emenda
            ks, W, M, S, s_ = itens(fundo, x, p, mexe)
            if not ks: continue
            e = tabela(op[p], W, M, S, s_, 12)[0]; T = {k: op[p][0][e[i]] for i, k in enumerate(ks)}
            for g, (q, z, _, v_) in fundo.items():
                if q != p: continue
                y = x[g].copy()
                for j in np.nonzero((x[g] > 0) & ~mexe[p, x[g]])[0]:
                    k = T.get((int(v_[j]), z))
                    if k is not None: y[j] = pode[p][k[1] if GRADE[j] < k[2] else k[0]]
                if (y != x[g]).any(): fino.troca(d, g, y.reshape(8, 8).astype(d.tiles.dtype)); refeitos += 1
        junta, pior = arruma(d, c, ok, F, t, mexe); print("  chao:", len(onde), "celulas voltaram a ter desenho,", K, "novos |", refeitos, "escuros refeitos |", junta, "pares viraram um, o pior custa", round(pior, 1), "| ocupa", int(c.lugar[c.lugar < cg.MEXE].max()), "de", cg.teto(c)); assert c.lugar[c.lugar < cg.MEXE].max() < cg.teto(c), "chao: nao coube"; return K
    finally: LIMITE[:], VIZINHO = k0
def arruma(d, c, ok, F, t, mexe, A=41, H=29):               # junta os pares mais parecidos das janelas mais cheias, ate caber
    x = np.asarray(d.tiles)[:, 0].reshape(len(d.tiles), 64).astype(int); ids = [g for g in ok if (x[g] > 0).all() and not mexe[ok[g][0], x[g]].any() and not (ok[g][3] >= cg.VIVO).any()]; tam = len(ids); us = np.array([sum(F[g].values()) for g in ids], float); cl = np.array([ok[g][0] * 2 + ok[g][1] for g in ids]); pares = []
    im = np.stack([fino.linear(t[ok[g][1], ok[g][0]][x[g]]).reshape(8, 8, 3) for g in ids]); suave = lambda q: borra1(np.pad(q, ((2, 2), (2, 2), (0, 0)), "edge"))[2:10, 2:10]; V = [lab3(fino.volta_(np.maximum(np.stack([suave(virado(z.transpose(2, 0, 1), f).transpose(1, 2, 0)) for z in im]), 0))).reshape(tam, -1).astype(np.float32) for f in range(4)]
    for f in range(4):
        D = ((V[0] ** 2).sum(1)[:, None] + (V[f] ** 2).sum(1)[None] - 2 * V[0] @ V[f].T) / 64 * np.minimum(us[:, None], us[None]); D[cl[:, None] != cl[None]] = 1e9; D[np.tril_indices(tam)] = 1e9; k = min(40000, D.size - 1)
        pares += [(float(D.flat[q]), *divmod(int(q), tam), f) for q in np.argpartition(D, k, None)[:k]]
    pares.sort(); usado, u, junta, pior = set(), np.asarray(c.mapa).copy(), 0, 0.; alt = getattr(c, "alt", 0) or c.h
    for rodada in range(60):
        if c.lugar[c.lugar < cg.MEXE].max(initial=0) < cg.teto(c): break
        P = cg.peca(u)[:, :alt]
        if rodada % 3 == 0: J = sorted(((len(np.unique(P[:, y:y + H, q:q + A])), y, q) for y in range(max(1, P.shape[1] - H + 1)) for q in range(max(1, P.shape[2] - A + 1))), reverse=True)
        juntos = [set(np.unique(P[:, y:y + H, q:q + A]).tolist()) for _, y, q in J[:120:6]]; n = 0
        for custo_, a, b, f in pares:
            if a in usado or b in usado or sum(ids[a] in q and ids[b] in q for q in juntos) < len(juntos) * .5: continue
            usado |= {a, b}; a, b = (a, b) if us[a] >= us[b] else (b, a); m = cg.peca(u) == ids[b]; u[m] = (u[m] & 0xE000) | ((u[m] & 0x1800) ^ (f << 11)) | cg.palavra(ids[a]); n += 1; junta += 1; pior = max(pior, custo_)
            if n >= 4: break
        c.mapa = u.astype(np.asarray(c.mapa).dtype); cg.lugares(d, c)
        if not n: break
    return junta, pior
def borra1(z):
    for e in (0, 1): z = np.pad(z, [(1, 1) if i == e else (0, 0) for i in range(3)], "edge"); z = (z.take(range(z.shape[e] - 2), e) + 2 * z.take(range(1, z.shape[e] - 1), e) + z.take(range(2, z.shape[e]), e)) / 4
    return z

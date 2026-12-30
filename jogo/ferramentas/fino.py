"""Acabamento que nao gasta memoria de video nem quadro, depois que a cena ja esta montada (converter.grupo_cenas).
duas_paletas: a celula com a camada de tras vazia pode usar DUAS paletas do Mega: as cores que faltam (o arco-iris da 143) vao na frente, na paleta que as tem, e o resto fica num desenho que a cena ja usa, atras.
Onde a cor do SNES e uma mistura (o arco-iris deixa ver a agua), a frente sai em xadrez fino, ponto sim, ponto nao: e a transparencia do Mega.
escuro: no escuro os degraus do Mega sao largos e a luz acabava num anel cinza (o chao da 464). Dois tons vizinhos em trama fazem o do meio, e no escuro a trama nao aparece."""
import numpy as np, cena_grande as cg
from cores import CLARO, MD, SOMBRA, lab
LU = np.array([1.5, 1.5, 1.5]); linear = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); volta_ = lambda m: np.where(m <= .0031308, m * 12.92, 1.055 * np.maximum(m, 1e-9) ** (1 / 2.4) - .055)
def pontos(c):                                              # a imagem do SNES [celula, 64, 3] (0 a 1) e onde a cor muda sozinha
    v = np.where(c.a[:, 0] > 0, c.a[:, 0], c.b[:, 0]).reshape(-1, 64).astype(int); r = cg.rgb_de(v).astype(float); viva = v >= cg.VIVO
    for i in np.unique(v[viva]): r[v == i] = np.asarray(cg.VIVAS[i - cg.VIVO][1], float).mean(0)
    return r / 31, viva, v > 0
def paletas(d):                                             # [sombra, linha, 16, 3]; a que muda sozinha entra na media
    t = np.zeros((2, 4, 16, 3)); mexe = np.zeros((4, 16), bool); tem = np.zeros((4, 16), bool)
    for p, x in enumerate(d.pal): t[0, p, 1:len(x) + 1], t[1, p, 1:len(x) + 1] = CLARO[x], SOMBRA[x]; tem[p, 1:len(x) + 1] = True
    for (p, j), (_, o) in d.vivas.items(): t[0, p, j + 1], t[1, p, j + 1] = CLARO[list(o)].mean(0), SOMBRA[list(o)].mean(0); mexe[p, j + 1] = True
    if any(cg.facho(c) for c in d.cs): mexe[1, 15], tem[1, 15] = True, False      # a ultima cor da paleta 1 e do facho de luz (tela.c escreve nela): a trama azulada do chao da feira caiu nela e saiu preta no jogo (28/12/2026)
    return t, mexe, tem
def piscam(d):                                              # em quantas celulas cada compasso de cor viva aparece, por cena: {(cena, compasso): celulas}
    x = np.asarray(d.tiles).reshape(len(d.tiles), -1, 64)[:, 0]; r = {}
    for ch in {v[0] for v in d.vivas.values()}:
        q = np.zeros((4, 16), bool)
        for (p, j), v in d.vivas.items(): q[p, j + 1] = v[0] == ch
        for c in d.cs: w = np.asarray(c.mapa).reshape(2, -1); a, b = (x[cg.peca(z)] for z in w); r[c.n, ch] = int(np.where(a > 0, q[(w[0] >> 13 & 3)[:, None], a], q[(w[1] >> 13 & 3)[:, None], b]).any(1).sum())
    return r
def do_facho(d):                                            # as cenas com facho em que o cenario usa a cor que e dele: {cena: pontos}. Tem de dar vazio
    x = np.asarray(d.tiles).reshape(len(d.tiles), -1, 64)[:, 0]; r = {}
    for c in d.cs:
        w = np.asarray(c.mapa).ravel(); n = int((x[cg.peca(w[(w >> 13 & 3) == 1])] == 15).sum())
        if n and cg.facho(c): r[c.n] = n
    return r
def le(d, w):                                               # os pontos de cada celula, ja virados
    x = d.tiles[cg.peca(w), 0]; x = np.where((w >> 11 & 1)[..., None, None] > 0, x[..., ::-1], x); return np.where((w >> 12 & 1)[..., None, None] > 0, x[..., ::-1, :], x)
def troca(d, i, x):                                         # o desenho i passa a ser x (8 x 8), guardado pronto
    d.tiles[i] = np.stack([x, x[:, ::-1], x[::-1], x[::-1, ::-1]]); d.junto.add(int(i)); d.rec[i] = (0, cg.VAZIO, 0)
RUIM, GANHO, LUCRO, PENEIRA, SALTO = 40., .6, 100., .03, 24.           # erro so de matiz (falta a cor, nao a luz) da celula que pede conserto; quanto sobra do erro todo, no maximo; quanto ele cai, no minimo; custo do xadrez; e a diferenca de claridade (Lab) em que o xadrez ja se ve
JUNTO = lambda z: linear(z).reshape(-1, 4, 2, 4, 2, 3).mean((2, 4))        # a media de cada 2 x 2: o que o olho junta
MATIZ, TUDO = 3.5, 3.                                         # Lab: quanto tem de cair o erro de matiz da celula, e o erro todo (matiz e luz)
def erro_celulas(d, c):                                     # erro de matiz e de luz de cada celula 8 x 8, contra o SNES, na media de cada 2 x 2
    o, f = (lab(volta_(linear(np.asarray(z, float)).reshape(c.h * 4, 2, c.w * 4, 2, 3).mean((1, 3)))) for z in cg.imagem(d, c)); q = ((o - f) ** 2).reshape(c.h, 4, c.w, 4, 3).mean((1, 3)).reshape(-1, 3); return q[:, 1:].sum(1) ** .5, q[:, 0] ** .5, o.reshape(c.h, 4, c.w, 4, 3).mean((1, 3))
ERRADA, INTEIRA, MESMA = 6., .5, 8.                          # matiz (Lab) que ja se ve errado; que parte da mancha errada tem de ficar certa; e ate onde duas celulas vizinhas do SNES sao a mesma mancha
def inteiras(ruim, certas, w, cor):                              # consertar so um pedaco de uma area errada deixa uma emenda (o piso da 412): ou a mancha quase toda, ou nada
    h = len(ruim); visto = np.zeros(ruim.shape, bool); bom = set()
    for i in certas:
        if visto[i // w, i % w]: continue
        pilha, area = [i], []; visto[i // w, i % w] = True
        while pilha:
            j = pilha.pop(); area.append(j)
            for y, x in ((j // w - 1, j % w), (j // w + 1, j % w), (j // w, j % w - 1), (j // w, j % w + 1)):
                if 0 <= y < h and 0 <= x < w and not visto[y, x] and (ruim[y, x] or y * w + x in certas) and np.linalg.norm(cor[y, x] - cor[j // w, j % w]) < MESMA: visto[y, x] = True; pilha.append(y * w + x)
        q = certas & set(area)
        if len(q) >= INTEIRA * len(area): bom |= q
    return bom
def duas_paletas(d):
    t, mexe, tem = paletas(d); T, TL, V = lab(t) * LU, linear(t), np.zeros((2, 4, 16)); feitas = {}; usos, P = {}, {}
    for (p, j), (_, o) in d.vivas.items(): V[:, p, j + 1] = [((lab(k[list(o)]) * LU - T[q, p, j + 1]) ** 2).sum(-1).mean() for q, k in enumerate((CLARO, SOMBRA))]      # quanto a cor viva pula em volta da media dela
    for c in d.cs:
        w = np.asarray(c.mapa).reshape(2, -1); alvo, viva, ha = pontos(c); s = ((w[0] | w[1]) & 0x8000 == 0).astype(int); x = le(d, w[0]).reshape(-1, 64); p = w[0] >> 13 & 3; q = cg.peca(w[0]); P[c.n] = c, w, alvo, s
        pode = c.z.solta is None and not c.z.volta and not cg.so_um_lado(c.z) and not c.z.fundo_cor
        so = pode & (cg.peca(w[1]) == 0) & (x > 0).all(1) & (np.asarray(d.anda)[q] == 0) & ha.all(1); D = ((lab(volta_(JUNTO(t[s[:, None], p[:, None], x]))) - lab(volta_(JUNTO(alvo)))) ** 2).mean((1, 2)) * 2.25; E = D.sum(1); so &= D[:, 1:].sum(1) > RUIM
        for i in np.nonzero(q > 0)[0]: usos.setdefault(int(q[i]), []).append((c.n, int(i), int(w[0, i]), bool(so[i]), float(E[i])))
        for i in np.nonzero(cg.peca(w[1]) > 0)[0]: usos.setdefault(int(cg.peca(w[1])[i]), []).append((c.n, int(i), -1, False, 0.))
    # a troca vale para todas as celulas iguais (mesma palavra, nada atras)
    bons = {a: [u for u in U if u[3]] for a, U in usos.items()}; quais = sorted((-max(u[4] for u in U), a) for a, U in bons.items() if U and len({u[2] for u in U}) == 1)
    if not quais: return feitas
    cont = {}
    for c, w, _, _ in P.values():
        for q in w:
            for k, n in zip(*np.unique((cg.peca(q) << 2 | q >> 13 & 3)[(q >> 13 & 3) < 2], return_counts=True)): cont[int(k)] = cont.get(int(k), 0) + int(n)
    K = np.array(sorted(k for k in cont if k >> 2 > 0 and d.anda[k >> 2] == 0 and (np.asarray(d.tiles[k >> 2][0]) > 0).all())); Q = np.asarray(d.tiles)[K >> 2].reshape(len(K), 4, 64); xadrez = (np.add.outer(np.arange(8), np.arange(8)) % 2 == 0).ravel(); feitos, novos = [], []
    if not len(K): return feitas
    for _, a in quais:
        n, i, pal, _, erro = max(bons[a], key=lambda u: u[4]); c, w, alvo, s = P[n]; L = lab(alvo[i]) * LU; alto = pal & 0x8000; J = JUNTO(alvo[i][None])[0]; melhor = None
        B = T[s[i], (K & 3)[:, None, None], Q]; custo = np.minimum(((B - L) ** 2).sum(-1) + V[s[i], (K & 3)[:, None, None], Q], 1500.).sum(-1); custo[K >> 2 == a] = 1e9; ordem = np.argsort(custo, axis=None)[:24]
        for k in ordem:
            if custo.flat[k] >= 1e9: continue
            fl = int(K[k // 4]) & 3; fundo = Q[k // 4, k % 4]; bl, bL = TL[s[i], fl, fundo], T[s[i], fl, fundo]; bV = V[s[i], fl, fundo]; e0 = ((bL - L) ** 2).sum(-1) + bV
            for l in (2, 3, 0, 1):
                m = np.nonzero(tem[l] & ~mexe[l])[0]
                if not len(m): continue
                F = T[s[i], l, m]; e1 = ((L[:, None] - F[None]) ** 2).sum(-1) + 4; e2 = ((L[:, None] - lab(volta_((bl[:, None] + TL[s[i], l, m][None]) / 2)) * LU) ** 2).sum(-1) + PENEIRA * ((bL[:, None] - F[None]) ** 2).sum(-1) + 4 + bV[:, None] / 2; e2[abs(bL[:, None, 0] - F[None, :, 0]) > SALTO * LU[0]] = 1e6
                e = np.concatenate([e0[:, None], e1, e2], 1); j = e.argmin(1); y = np.where(j == 0, 0, m[(j - 1) % len(m)]); y = np.where((j > len(m)) & ~xadrez, 0, y)
                z = np.where((y > 0)[:, None], t[s[i], l, y], t[s[i], fl, fundo]); nota = float(((lab(volta_(JUNTO(z[None])[0])) - lab(volta_(J))) ** 2).sum(-1).mean() * 2.25 + np.where(y > 0, 0, bV).mean() + .1 * e[np.arange(64), j].mean())
                if y.any() and (melhor is None or nota < melhor[0]): melhor = nota, l, k, y
        if melhor is None or melhor[0] > min(erro * GANHO, erro - LUCRO): continue
        nota, l, k, y = melhor; b, v = int(K[k // 4]), int(k % 4)
        x = y.reshape(8, 8).astype(d.tiles.dtype); x = x[:, ::-1] if pal >> 11 & 1 else x; x = x[::-1] if pal >> 12 & 1 else x; g = len(d.tiles) + len(novos); novos.append(x)
        feitos.append((erro - nota, [(n, i, cg.palavra(g) | l << 13 | alto | pal & 0x1800, cg.palavra(b >> 2) | v << 11 | (b & 3) << 13 | alto) for n, i, *_ in bons[a]]))
    return poe(d, P, feitos, novos, feitas)
def poe(d, P, feitos, novos, feitas, matiz=None, tudo=None, inteira=None):
    matiz, tudo, inteira = (MATIZ if matiz is None else matiz), (TUDO if tudo is None else tudo), (INTEIRA if inteira is None else inteira)
    if not novos: return feitas
    # os desenhos novos entram no fim da lista; o que ninguem usa mais nao vai para o cartucho
    n0 = len(d.tiles); d.tiles = np.concatenate([d.tiles, np.zeros((len(novos),) + d.tiles.shape[1:], d.tiles.dtype)]); d.anda = np.append(d.anda, np.zeros(len(novos), d.anda.dtype)); d.rec.extend([(0, cg.VAZIO, 0)] * len(novos))
    for k, x in enumerate(novos): troca(d, n0 + k, x)
    for c in d.cs: c.lugar = np.append(c.lugar, np.zeros(len(novos), np.asarray(c.lugar).dtype))      # a cena que nao usa os novos tambem os conta (lugares.junta compara as listas)
    for n, (c, w, _, _) in P.items():
        f = sorted(((g, i, a, b) for g, L in feitos for m, i, a, b in L if m == n), reverse=True); velho = c.mapa, c.lugar
        if not f: continue
        # a mesma palavra pode estar sobre coisas diferentes: cada celula e conferida na imagem pronta, e so fica a que ganhou matiz mais do que perdeu de luz
        antes = erro_celulas(d, c); u = w.copy()
        for _, i, a, b in f: u[0, i], u[1, i] = a, b
        c.mapa = u.reshape(np.asarray(velho[0]).shape); depois = erro_celulas(d, c); c.mapa = velho[0]
        f = [x for x in f if antes[0][x[1]] - depois[0][x[1]] > matiz and np.hypot(antes[0][x[1]], antes[1][x[1]]) - np.hypot(depois[0][x[1]], depois[1][x[1]]) > tudo]
        bom = inteiras(antes[0].reshape(c.h, c.w) > ERRADA, {x[1] for x in f}, c.w, antes[2]) if inteira else {x[1] for x in f}; f = [x for x in f if x[1] in bom]
        while f:                                            # nao coube na memoria de video da cena: ficam as que mais ganham
            u = w.copy()
            for _, i, a, b in f: u[0, i], u[1, i] = a, b
            c.mapa = u.reshape(np.asarray(velho[0]).shape); cg.lugares(d, c)
            if c.lugar[c.lugar < cg.MEXE].max(initial=0) < cg.teto(c): feitas[n] = [(i % c.w, i // c.w) for _, i, _, _ in f]; break
            c.mapa, c.lugar = velho; f = f[:len(f) * 3 // 4]
    return feitas
PULA, SALTA, CLARIDADE, VAGAS, QUASE, GRADE, RAZAO, POUCO, LM = 34., 11., 35., 5, 1400., .08, 30., .02, LU * np.array([1, 1.7, 1.7]); ARCO = {143}                                       # diferenca de claridade que o xadrez aguenta; matiz errado que ja se ve; claridade de onde o matiz se ve; vagas, no maximo; quanto a cor trocada pode diferir da que fica no lugar; custo do xadrez; quanto se aceita perder no resto da cena para cada ponto ganho na mancha, e que parte das cenas pode mudar quando se passa disso (so nas cenas de ARCO: o arco-iris e o que se olha na 143); peso do matiz
def salta(d, c):                                            # celulas com pontos de matiz errado, mesmo poucos: a media da celula esconde uma faixa fina
    o, f = (lab(volta_(linear(np.asarray(z, float)).reshape(c.h * 4, 2, c.w * 4, 2, 3).mean((1, 3)))) for z in cg.imagem(d, c)); q = np.hypot(*np.moveaxis((o - f)[..., 1:], -1, 0)).reshape(c.h, 4, c.w, 4); return ((q > SALTA) & (o[..., 0].reshape(q.shape) > CLARIDADE)).sum((1, 3)) >= 3
def matizes(alvo):                                          # quantos matizes bem diferentes ha em cada celula (rosa, verde e violeta juntos = arco-iris): e o que uma paleta so nunca da conta
    q = lab(alvo); f = ((np.arctan2(q[..., 2], q[..., 1]) / np.pi * 180) // 60).astype(int) % 6; ok = (np.hypot(q[..., 1], q[..., 2]) > 7) & (q[..., 0] > CLARIDADE); return sum(((f == k) & ok).sum(-1) >= 4 for k in range(6))
def enfeite(d):
    """a mancha pequena de cor que nenhuma paleta sozinha tem (o arco-iris da 143): dois desenhos so dela, um em cada camada, cada um com a sua paleta; e a cor repetida de uma paleta vira a que mais falta ali"""
    t, mexe, tem = paletas(d); an = np.asarray(d.anda); P, alvos = {}, []
    for c in d.cs:
        w = np.asarray(c.mapa).reshape(2, -1); alvo, viva, ha = pontos(c); s = ((w[0] | w[1]) & 0x8000 == 0).astype(int); P[c.n] = c, w, alvo, s
        if getattr(c, "mascaras", {}) or not (c.z.solta is None and not c.z.volta and not cg.so_um_lado(c.z) and not c.z.fundo_cor): continue
        pode = (cg.peca(w[1]) == 0) & (an[cg.peca(w[0])] == 0) & ha.all(1) & (cg.peca(w[0]) > 0); tres = (matizes(alvo) >= 3) & pode; q = np.pad(tres.reshape(c.h, c.w), 1)
        perto = np.any([np.roll(q, (y, x), (0, 1)) for y in (-1, 0, 1) for x in (-1, 0, 1)], 0)[1:-1, 1:-1].ravel() & pode; perto &= tres | salta(d, c).ravel(); alvos += [(c.n, int(i), bool(tres[i])) for i in np.nonzero(perto)[0]]
    if not alvos: return {}
    raras = np.array([a[2] for a in alvos]); alvos = [a[:2] for a in alvos]; L = np.stack([lab(P[n][2][i]) for n, i in alvos]) * LM; S_ = np.array([P[n][3][i] for n, i in alvos]); T = lab(t) * LM; T[:, ~tem] = 1e4
    # as vagas: a cor que a paleta tem duas vezes, e depois a que quase nao se distingue de outra. Cada uma vira a cor clara que mais falta nas manchas
    x = np.asarray(d.tiles)[:, 0].reshape(len(d.tiles), 64).copy(); onde = np.zeros((len(d.tiles), 4), bool); tudo = np.stack([lab(CLARO), lab(SOMBRA)]) * LM; vezes = np.zeros(len(d.tiles)); peso = np.clip((L[..., 0] / LM[0] - CLARIDADE) / 30, 0, 1); novas = set()
    peso = peso * raras[:, None]; print('  celulas de tres matizes', int(raras.sum()))      # so elas escolhem as vagas
    for _, w, _, _ in P.values():
        for q in w: onde[cg.peca(q), q >> 13 & 3] = True; np.add.at(vezes, cg.peca(q), 1)
    # a celula so junta duas paletas: as vagas ficam todas na que essas celulas ja usam, e a outra e a que mais ajuda como esta
    casa = min(1, int(np.bincount([int(P[n][1][0, i] >> 13 & 3) for (n, i), r in zip(alvos, raras) if r], minlength=4).argmax())); falta = lambda b: np.minimum(((L[:, :, None] - T[S_][:, [casa, b]].reshape(len(S_), 1, 32, 3)) ** 2).sum(-1).min(2), 900.); outra = min((b for b in range(4) if b != casa), key=lambda b: float((falta(b) * raras[:, None]).sum()))
    for _ in range(VAGAS):
        op = []
        for l in (casa,):
            for j in range(1, len(d.pal[l]) + 1):
                quem = onde[:, l] & (x == j).any(1)
                if mexe[l, j] or (l, j) in novas or (onde[quem].sum(1) > 1).any(): continue
                r = [k for k in range(1, len(d.pal[l]) + 1) if k != j and not mexe[l, k] and (l, k) not in novas]; e = np.stack([((T[z, l, r] - T[z, l, j]) ** 2).sum(-1) for z in (0, 1)]).max(0); k = int(e.argmin()); op.append((float(e[k]) * float(((x[quem] == j).sum(1) * vezes[quem]).sum()), l, j, r[k], float(e[k])))
        op = [o for o in op if o[4] <= QUASE]
        if not op: break
        perto = falta(outra); ganha = np.array([(peso * np.maximum(0, perto - ((L - tudo[S_, k][:, None]) ** 2).sum(-1))).sum() for k in range(len(CLARO))]); k = int(ganha.argmax())
        if ganha[k] < 64 * 40: break
        _, l, j, para, e = min(op)
        area = _ / max(e, 1) / sum(P[n][1].shape[1] * 64 for n in P)      # que parte das cenas do grupo usa a cor que sai
        if _ > RAZAO * ganha[k] and (area > POUCO or not any(n in ARCO for n in P)): break
        for i in np.nonzero(onde[:, l] & (x == j).any(1))[0]: y = np.asarray(d.tiles[i][0]).copy(); y[y == j] = para; troca(d, i, y); x[i] = y.ravel()
        print("  vaga: paleta", l, "cor", "%d%d%d" % tuple(MD[d.pal[l][j - 1]]), "->", "%d%d%d" % tuple(MD[k]), "perde", round(e), "em", round(_ / max(e, 1)), "pontos, ganho", round(float(ganha[k])), "area %.1f%%" % (100 * area), "razao", round(_ / float(ganha[k]))); d.pal[l][j - 1] = k; t[0, l, j], t[1, l, j] = CLARO[k], SOMBRA[k]; T[:, l, j] = tudo[:, k]; novas.add((l, j))
    TL = linear(t); feitos, novos, ja = [], [], {}; par = (np.add.outer(np.arange(8), np.arange(8)) % 2 == 0).ravel()
    def desenho(y, pal):
        y = y.reshape(8, 8).astype(d.tiles.dtype); k = y.tobytes()
        if k not in ja: ja[k] = len(d.tiles) + len(novos); novos.append(y)
        return ja[k]
    for (n, i), Li in zip(alvos, L):
        c, w, alvo, s = P[n]; melhor = None; z = s[i]
        for a in range(4):
            for b in range(a):
                C = [(l, j) for l in (a, b) for j in range(1, 16) if tem[l, j]]; l_, j_ = np.array(C).T; F = T[z, l_, j_]; G_ = TL[z, l_, j_]; e1 = ((Li[:, None] - F[None]) ** 2).sum(-1) + 60. * mexe[l_, j_]; u, v = np.triu_indices(len(C), 1); perto = abs(F[u, 0] - F[v, 0]) <= PULA * LM[0]; u, v = u[perto], v[perto]
                e2 = ((Li[:, None] - (lab(volta_((G_[u] + G_[v]) / 2)) * LM)[None]) ** 2).sum(-1) + GRADE * ((F[u] - F[v]) ** 2).sum(-1)[None] + 12 + 30. * (mexe[l_[u], j_[u]] + mexe[l_[v], j_[v]].astype(float)); e = np.concatenate([e1, e2], 1); k = e.argmin(1); custo = float(e[np.arange(64), k].sum())
                if melhor is None or custo < melhor[0]: q = np.where(k < len(C), k, np.where(par, u[np.maximum(k - len(C), 0)], v[np.maximum(k - len(C), 0)])); melhor = custo, a, b, l_[q], j_[q]
        custo, a, b, l, j = melhor; alto = int(w[0, i]) & 0x8000
        if (l == a).all() or (l == b).all(): g = desenho(j, 0); feitos.append((1e6 - custo, [(n, i, cg.palavra(g) | int(l[0]) << 13 | alto, int(w[1, i]))])); continue
        f, r = desenho(np.where(l == a, j, 0), a), desenho(np.where(l == b, j, 0), b); feitos.append((1e6 - custo, [(n, i, cg.palavra(f) | a << 13 | alto, cg.palavra(r) | b << 13 | alto)]))
    return poe(d, P, feitos, novos, {}, 1., 1., 0.)
ESCURO, PERTO_L, PERTO_C, MINIMO, VALE, RUIDO, PAGA, QUEDA, GRAO = 32., 11., 16., 4, 3., .06, 300., .15, 1.6      # claridade (Lab) ate onde vale a trama, e quanto os dois tons podem diferir em claridade e em matiz: mais do que isso o ponto aparece (marrom com cinza no assoalho da 10, vermelho com preto na 412)
def varia(a, c):                                            # onde ha mais de uma cor a ate 2 pontos de distancia, num desenho com pelo menos 4 cores
    k = np.unique(np.where(c[:, None], (a * 31).round(), -1), axis=0, return_inverse=True)[1].reshape(8, 8)
    if len(np.unique(k)) < 4: return np.zeros(64, bool)
    b = np.pad(k, 2, "edge"); v = np.lib.stride_tricks.sliding_window_view(b, (5, 5)); return (v.max((2, 3)) != v.min((2, 3))).ravel()
def grao(z): z = z.mean(1).reshape(8, 8) * 255; return abs(z - z.reshape(4, 2, 4, 2).mean((1, 3)).repeat(2, 0).repeat(2, 1)).mean()      # quanto cada ponto foge da media do seu 2 x 2
def perde(a, z0, z1, c):                                    # a trama apaga o desenho? a mesma conta do juiz das cenas, em cinza de 0 a 255 (o ceu da 473 virava remendo, e os losangos da 180 sumiam)
    A, B, D = (z[c].mean(1) * 255 for z in (a, z0, z1)); v = A - A.mean(); r = lambda y: float((v * (y - y.mean())).mean() / (A.std() * y.std() + 1e-6)); ruim = lambda y: max(A.std(), y.std()) > 6 and (r(y) < .5 or abs(A.std() - y.std()) > 14)
    if grao(z1) > GRAO * max(grao(a), grao(z0)) + 1: return True      # pontilhado que o SNES nao tem
    return ruim(D) and (not ruim(B) or r(D) < r(B) + QUEDA) or A.std() > 3 and r(D) < r(B) - QUEDA
def tinta_funda(v):
    """cor do SNES (0 a 255) mais escura que o primeiro degrau do Mega -> os canais que ficam acesos nesse degrau, ou 0 = preto mesmo. Vale a cor que manda, nao a claridade: pela conta comum, verde muito escuro
    esta mais perto do preto, e o chao da 464 inteiro virava um buraco com pontinhos soltos"""
    m = v.max(-1, keepdims=True); on = (v > .6 * m) & (m >= 7); return np.where((m[..., 0] <= 9) & (on.sum(-1) > 1), 0, on @ np.array([1, 2, 4]))
APAGADO, FUNDO, PARTE = 80, 40., .06                                     # celulas de desenho escuro que sumiram, no minimo, para valer uma cor da paleta; e o ganho de cada ponto que volta a ter cor
def acorda(d):
    """o desenho mais escuro que o primeiro degrau do Mega nao vira preto: ganha os tons mais fundos da metade escura (sombra), trocando a cor que menos falta faz na paleta. A regra e por cor do SNES, igual na
    cena toda: por desenho ela saia em remendos, porque celulas diferentes do SNES dividiam o mesmo desenho preto (essas se separam)"""
    if any(getattr(c, "mascaras", {}) for c in d.cs): return set()
    t, mexe, tem = paletas(d); G = len(d.tiles); C, F0 = [], []; onde = np.zeros((G, 4), bool); claro_ = np.zeros((2, 4, 16)); x = np.asarray(d.tiles)[:, 0].reshape(G, 64).copy(); parado = np.asarray(d.anda) == 0; parado[0] = False
    for c in d.cs:
        w = np.asarray(c.mapa).reshape(2, -1).copy(); alvo, viva, ha = pontos(c); A, B = (le(d, q).reshape(-1, 64) for q in w); v = (alvo * 255).round()
        negro = lambda k, X: t[0, (w[k] >> 13 & 3)[:, None], X].max(-1) < .012      # preto na metade clara ou na escura e o mesmo preto, e so a escura tem os tons fundos
        ve_n = np.where(A > 0, negro(0, A), (B == 0) | negro(1, B)); so_preto = ve_n.all(1) & (np.asarray(d.anda)[cg.peca(w)] == 0).all(0) & (tinta_funda(v) > 0).any(1); w[:, so_preto] &= ~0x8000
        s = ((w[0] | w[1]) & 0x8000 == 0); q5 = np.where(ha, (v // 8) @ np.array([1024, 32, 1]), -1); o = np.sort(q5, 1); nc = (o[:, 1:] != o[:, :-1]).sum(1) + 1; mx = np.where(ha, v.max(-1), 0); f = np.where(ha & ~viva, tinta_funda(v), 0); L = []
        for k, X, vis in ((0, A, A > 0), (1, B, (A == 0) & (B > 0))):
            g, l = cg.peca(w[k]), w[k] >> 13 & 3; onde[g, l] = True; np.add.at(claro_, (s[:, None].repeat(64, 1)[vis] * 1, l[:, None].repeat(64, 1)[vis], X[vis]), 1)
            preto = vis & (t[1, l[:, None], X].max(-1) < .012) & ~mexe[l[:, None], X] & (s & parado[g])[:, None]; L.append((g, l, X, vis, np.where(preto, f, 0)))
        F0.append(np.where(s[:, None], f, 0)); C.append((c, w, L, (nc >= 3) & (mx.max(1) < 44) & (mx.mean(1) >= 6) & ((L[0][4] > 0) | (L[1][4] > 0) | (np.where(A > 0, t[1, L[0][1][:, None], A].max(-1), t[1, L[1][1][:, None], B].max(-1)) < .012)).__and__(s[:, None]).mean(1).__ge__(.6)))
    # so nas cenas em que o desenho escuro e parte grande (o chao da 464); nas outras o ganho nao paga, e a cor nova vazava para o fundo
    grande = any(S_.sum() >= PARTE * (np.where(L[0][4] + L[1][4] > 0, 1, L[0][3] | L[1][3]).any(1)).sum() and S_.sum() >= APAGADO for _, _, L, S_ in C)
    if not grande: return set()
    muda = np.zeros((4, 8), int)
    for l in (0, 1):
        falta = np.zeros(8)
        for _, _, L, sumiu in C:
            for g, l_, X, vis, f in L: falta += np.bincount(f[sumiu & (l_ == l)].ravel(), minlength=8)
        falta[0] = 0
        if l >= len(d.pal) or falta.sum() < 64 * APAGADO / 4: continue
        L5 = lab(t[:, l]); n_pal = len(d.pal[l]); tem_ = {}
        for j, m in enumerate(d.pal[l]):
            if not mexe[l, j + 1] and max(MD[m]) == 1: tem_[int(MD[m] @ np.array([1, 2, 4]))] = j + 1
        so_l = ~onde[:, [k for k in range(4) if k != l]].any(1); perda = {}
        for j in range(1, n_pal + 1):                         # quanto se perde sem a cor j: cada ponto dela passa para a mais parecida que fica
            if mexe[l, j] or j in tem_.values() or (onde[:, l] & (x == j).any(1) & ~so_l).any(): continue
            resto = [i for i in range(1, n_pal + 1) if i != j and tem[l, i] and not mexe[l, i]]; e = sum(claro_[s, l, j] * (q := ((L5[s, resto] - L5[s, j]) ** 2).sum(-1)) * (1 + q / 200) for s in (0, 1));      # cor que so um objeto pequeno tem (a redoma da 464) pesa mais que um tom vizinho de outro
            perda[j] = float(e.min()), resto[int(e.argmin())]
        for f in map(int, np.argsort(-falta)):
            if falta[f] < 64 * APAGADO / 4 or f in tem_ or not perda: continue
            j = min(perda, key=lambda k: perda[k][0]); e, para = perda[j]
            if e > FUNDO * falta[f]: break
            for i in np.nonzero(onde[:, l] & (x == j).any(1))[0]:
                y = np.asarray(d.tiles[i][0]).copy(); y[y == j] = para; troca(d, i, y); x[i] = y.ravel()
            d.pal[l][j - 1] = int(np.nonzero((MD == [f & 1, f >> 1 & 1, f >> 2 & 1]).all(1))[0][0]); tem_[f] = j; perda = {k: v for k, v in perda.items() if k != j and v[1] != j}
        muda[l, list(tem_)] = list(tem_.values()); print("  escuro: paleta", l, "faltavam", {k: int(falta[k]) for k in range(8) if falta[k]}, "tem", tem_)
    if not muda.any(): return set()
    # cada desenho, e o que cada celula quer dele; a escolha mais comum fica no lugar, as outras viram desenhos novos
    quer = {}; muda0 = (muda > 0).sum(1); nulo = [next((j + 1 for j, m in enumerate(d.pal[l]) if max(MD[m]) == 0 and not mexe[l, j + 1]), 0) if l < len(d.pal) else 0 for l in range(4)]; melhor = int(muda0[:2].argmax())
    for n, (c, w, L, _) in enumerate(C):                      # celula toda preta numa paleta sem esses tons: muda para a paleta que os tem
        for k, (g, l, X, vis, f) in enumerate(L):
            if not nulo[melhor]: continue
            if k:                                             # onde nao ha desenho nenhum aparece o fundo, que e preto: a camada de tras ganha um desenho
                ve = L[0][2] == 0; f0 = np.where((X == 0) & ve, F0[n], 0); q = (X == 0).all(1) & (f0 > 0).any(1) & (np.asarray(d.anda)[g] == 0) & (np.where(f0 > 0, muda[melhor][f0], 1) > 0).any(1)
                l[q] = melhor; X[q] = nulo[melhor]; f[q] = f0[q]; vis[q] = ve[q]; w[k, q] = w[k, q] & ~0x6000 | melhor << 13; g[q] = -1 - n
            q = vis.all(1) & (l != melhor) & (t[1, l[:, None], X].max(-1) < .012).all(1) & (f > 0).any(1) & (np.where(f > 0, muda[melhor][f], 1) > 0).any(1) & (muda0[l] < muda0[melhor])
            l[q] = melhor; X[q] = nulo[melhor]; w[k, q] = w[k, q] & ~0x6000 | melhor << 13; g[q] = -1 - n
    negro = np.full((8, 8), nulo[melhor], d.tiles.dtype)
    for n, (c, w, L, _) in enumerate(C):
        for k, (g, l, X, vis, f) in enumerate(L):
            z = muda[l[:, None], f]; lig = (z > 0).any(1); usa = np.isin(g, np.unique(g[lig])); y = np.where(z > 0, z, 0)
            for i in np.nonzero(usa)[0]:
                q = y[i].reshape(8, 8); q = q[:, ::-1] if w[k, i] >> 11 & 1 else q; q = q[::-1] if w[k, i] >> 12 & 1 else q; quer.setdefault(int(g[i]), {}).setdefault(q.tobytes(), []).append((n, k, int(i)))
    copia = {g: np.asarray(d.tiles[g][0]).copy() if g >= 0 else negro for g in quer}; feitos, novos, trocas = set(), [], []
    for n in range(len(C)):                                   # quem tambem usa esses desenhos sem querer cor nenhuma (outra cena do grupo) conta como escolha
        _, w, L, _ = C[n]
        for k, (g, l, X, vis, f) in enumerate(L):
            for a in quer:
                ja = {i for U in quer[a].values() for m, k_, i in U if m == n and k_ == k}; r = [int(i) for i in np.nonzero(g == a)[0] if int(i) not in ja]
                if r: quer[a].setdefault(np.zeros((8, 8), y.dtype).tobytes(), []).extend((n, k, i) for i in r)
    novos_ = {}
    for g, V in quer.items():
        for m, (z, U) in enumerate(sorted(V.items(), key=lambda v: -len(v[1]))):
            z = np.frombuffer(z, y.dtype).reshape(8, 8); q = np.where(z > 0, z, copia[g]).astype(d.tiles.dtype)
            if m == 0 and g >= 0:
                if z.any(): trocas.append((g, q))
            elif q.tobytes() in novos_: novos_[q.tobytes()].extend(U)
            else: novos_[q.tobytes()] = U; novos.append((q, U))
            if z.any(): feitos.add(g if m == 0 and g >= 0 else G + len(novos) - 1)
    sobra_ = min(cg.teto(c) - 1 - int(c.lugar[c.lugar < cg.MEXE].max(initial=0)) for c in d.cs) - 8
    if len(novos) > sobra_:                                   # nao cabem todos: ficam os mais usados, e os outros vao para o parecido que ficou (do mesmo desenho)
        ordem = sorted(range(len(novos)), key=lambda m: -len(novos[m][1])); fica = sorted(ordem[:max(0, sobra_)]); fora = ordem[max(0, sobra_):]; K = [(novos[m][0], list(novos[m][1])) for m in fica]; feitos = {g for g in feitos if g < G}
        base = {g: q for g, q in trocas}; orig = {}
        for g, V in quer.items():
            for U in V.values():
                for u in U: orig[u] = g
        for m in fora:
            q, U = novos[m]; g = orig[U[0]]; op = [(int((base.get(g, copia[g]) != q).sum()), -1)] if g >= 0 else [(64, -1)]
            op += [(int((k_[0] != q).sum()), i) for i, k_ in enumerate(K) if (np.isin(k_[0], list(muda.ravel()) + [0]) == np.isin(q, list(muda.ravel()) + [0])).mean() > .7]; e, i = min(op)
            if i >= 0: K[i][1].extend(U)
        novos = K; feitos |= {G + m for m in range(len(K))}; print("  escuro: so", len(K), "desenhos novos cabem, de", len(ordem))
    d.tiles = np.concatenate([d.tiles, np.zeros((len(novos),) + d.tiles.shape[1:], d.tiles.dtype)]); d.anda = np.append(d.anda, np.zeros(len(novos), d.anda.dtype)); d.rec.extend([(0, cg.VAZIO, 0)] * len(novos)); W = [w.copy() for _, w, _, _ in C]
    for g, q in trocas: troca(d, g, q)
    for m, (q, U) in enumerate(novos):
        troca(d, G + m, q)
        for n, k, i in U: W[n][k, i] = cg.palavra(G + m) | W[n][k, i] & 0xF800
    for (c, w, _, _), u in zip(C, W):
        c.lugar = np.append(c.lugar, np.zeros(len(novos), np.asarray(c.lugar).dtype)); velho = c.mapa, c.lugar
        if (u == w).all(): continue
        c.mapa = u.reshape(np.asarray(velho[0]).shape); cg.lugares(d, c); cheia = c.lugar[c.lugar < cg.MEXE].max(initial=0) >= cg.teto(c)
        print("  escuro: cena", c.n, "desenhos novos", len(novos), "ocupa", int(c.lugar[c.lugar < cg.MEXE].max(initial=0)), "de", cg.teto(c), "NAO COUBE" if cheia else "")
        if cheia: c.mapa, c.lugar = velho
    return feitos
def escuro(d, fora=()):
    t, mexe, tem = paletas(d); G = len(d.tiles); soma, conta, onde, livre = np.zeros((G, 64, 3)), np.zeros((G, 64)), np.zeros((G, 8), bool), np.ones((G, 64), bool); masc = {}
    for c in d.cs:
        w = np.asarray(c.mapa).reshape(2, -1); alvo, viva, ha = pontos(c); s = ((w[0] | w[1]) & 0x8000 == 0).astype(int); A = le(d, w[0]).reshape(-1, 64)
        for q in getattr(c, "mascaras", {}).values(): masc[q[0]] = 1
        for k in (0, 1):
            pc = cg.peca(w[k]); vis = np.ones_like(A, bool) if not k else A == 0; onde[pc, (w[k] >> 13 & 3) * 2 + s] = True; g = np.arange(64).reshape(8, 8)
            for v in range(4):
                q = np.nonzero((w[k] >> 11 & 3) == v)[0]; o = g[:, ::-1] if v & 1 else g; o = (o[::-1] if v & 2 else o).ravel()
                np.add.at(soma, pc[q], linear(alvo[q][:, o]) * vis[q][:, o][..., None]); np.add.at(conta, pc[q], vis[q][:, o]); np.logical_and.at(livre, pc[q], ~(viva[q][:, o] & vis[q][:, o]) & ha[q][:, o])
    x = np.asarray(d.tiles)[:, 0].reshape(G, 64); bom = (onde.sum(1) == 1) & (np.asarray(d.anda) == 0) & (np.arange(G) > 0); bom[list(fora)] = False; grade = np.array([[0, 2], [3, 1]])[np.arange(8)[:, None] % 2, np.arange(8)[None] % 2].ravel(); feitos = []
    for lado in range(8):
        l, s = lado >> 1, lado & 1; I = np.nonzero(bom & onde[:, lado])[0]
        if not len(I): continue
        Tl = t[s, l]; La = lab(Tl); usa = [i for i in range(1, 16) if tem[l, i] and not mexe[l, i] and La[i, 0] < ESCURO + 6]
        pares = [(a, a, 0) for a in usa] + [(a, b, r) for a in usa for b in usa if La[a, 0] <= La[b, 0] and a != b and La[b, 0] - La[a, 0] < PERTO_L and np.linalg.norm(La[a, 1:] - La[b, 1:]) < PERTO_C and all((m >> (16 * l + a) & 1) == (m >> (16 * l + b) & 1) for m in masc) for r in (1, 2, 3)]
        if not usa: continue
        pa = np.array(pares); M = lab(volta_(linear(Tl[pa[:, 0]]) * (1 - pa[:, 2:] / 4) + linear(Tl[pa[:, 1]]) * pa[:, 2:] / 4)) * LU; ru = RUIDO * ((La[pa[:, 0]] - La[pa[:, 1]]) ** 2).sum(1) * (pa[:, 2] > 0)
        for i in I:
            c = conta[i] > 0; q = c & livre[i] & (x[i] > 0) & ~mexe[l][x[i]]
            if q.sum() < MINIMO: continue
            a5 = volta_(soma[i] / np.maximum(conta[i], 1)[:, None]); La_ = lab(a5) * LU; q &= (La_[:, 0] / 1.5 < ESCURO) & (La[x[i], 0] < ESCURO + 6)
            q &= varia(a5, c)                                # o que e liso no SNES fica liso (o fundo da 33 virava uma malha de pontos)
            if q.sum() < MINIMO: continue
            e = ((La_[q][:, None] - M[None]) ** 2).sum(-1) + ru; k = e.argmin(1); y = x[i].copy(); y[q] = np.where(grade[q] < pa[k, 2], pa[k, 1], pa[k, 0])
            if (y == x[i]).all(): continue
            # vale so se a media de cada 2 x 2 (o que o olho junta) ficar bem mais perto
            med = lambda z: lab(volta_(linear(z).reshape(8, 8, 3)[:, :].reshape(4, 2, 4, 2, 3).mean((1, 3)))) * LU
            z0, z1, al = (np.where(c[:, None], v, 0) for v in (Tl[x[i]], Tl[y], a5)); e0, e1 = (((med(z) - med(al)) ** 2).sum(-1).mean() for z in (z0, z1))
            if e0 - e1 > VALE and e1 < .9 * e0 and not perde(a5, Tl[x[i]], Tl[y], c) and (e0 - e1) * conta[i].max() > PAGA: feitos.append((float(e0 - e1) * float(conta[i].max()), int(i), y.reshape(8, 8)))
    feitos.sort(key=lambda f: -f[0]); return feitos
VALE_LUZ, PISO, POUCAS = 12., .30, 50                                    # quanto pesa o ponto que pisca contra o resto da celula; claridade do SNES que ja e luz
def luz_viva(d):                            # [claridade, linha, 16, estado, 3] em Lab das vagas que piscam, por compasso
    return {(p, j + 1): (ch, [lab(k[list(o)]) * LU for k in (CLARO, SOMBRA)]) for (p, j), (ch, o) in d.vivas.items()}
CORTES = 0, .03, .06, .1, .15, .2, .25, .3, .35, .4, .45, .5              # acende(): que parte das luzes fica de fora, enquanto o resto nao couber
def acende(d):
    """luz que pisca (as lampadas da feira) num bloco em sombra sai com metade do brilho. O bloco passa para a claridade normal, com o resto dele nas cores escuras da mesma paleta, quando a celula chega mais perto do SNES"""
    if not d.vivas or any(getattr(c.z, "solta", None) for c in d.cs): return {}
    t, mexe, tem = paletas(d); V = luz_viva(d); X = np.asarray(d.tiles)[:, 0].reshape(len(d.tiles), 64); G = len(X); T = lab(t) * LU; masc = {}
    for c in d.cs:
        for q in getattr(c, "mascaras", {}).values(): masc[q[0]] = 1
    igual = np.array([[[all((m >> (16 * l + a) & 1) == (m >> (16 * l + b) & 1) for m in masc) for b in range(16)] for a in range(16)] for l in range(4)])
    P = []; soma, conta = np.zeros((G, 4, 64, 3)), np.zeros((G, 4, 64)); g0 = np.arange(64).reshape(8, 8); vir = [(g0[:, ::-1] if v & 1 else g0) for v in range(4)]; vir = [(o[::-1] if v & 2 else o).ravel() for v, o in enumerate(vir)]
    for c in d.cs:
        w = np.asarray(c.mapa).reshape(2, -1); alvo, viva, ha = pontos(c); s = (w[0] | w[1]) & 0x8000 == 0; F = [le(d, q).reshape(-1, 64) for q in w]; pc = [cg.peca(q) for q in w]; ln = [q >> 13 & 3 for q in w]; vis = [F[0] > 0, (F[0] == 0) & (F[1] > 0)]
        acesa = sum(vis[k] & mexe[ln[k][:, None], F[k]] for k in (0, 1)) > 0; cod = np.where(c.a[:, 0] > 0, c.a[:, 0], c.b[:, 0]).reshape(-1, 64).astype(int)
        topo = np.zeros(cod.shape)
        for i in np.unique(cod[viva]): topo[cod == i] = np.asarray(cg.VIVAS[i - cg.VIVO][1]).max(-1).max() / 31
        q = s & (acesa & viva & (topo > PISO)).any(1) & (np.asarray(d.anda)[pc[0]] == 0) & (np.asarray(d.anda)[pc[1]] == 0)
        P.append((c, w, alvo, viva, ha, F, pc, ln, vis, acesa, cod, q))
        for k in (0, 1):
            for v in range(4):
                i = np.nonzero(q & ((w[k] >> 11 & 3) == v))[0]; o = vir[v]; np.add.at(soma, (pc[k][i], ln[k][i]), linear(alvo[i][:, o]) * vis[k][i][:, o][..., None]); np.add.at(conta, (pc[k][i], ln[k][i]), vis[k][i][:, o])
    novo = {}                               # (desenho, linha) -> o desenho para a claridade normal
    for g, l in zip(*np.nonzero(conta.any(2))):
        y = X[g].copy(); m = (conta[g, l] > 0) & ~mexe[l][y] & (y > 0)
        if m.any():
            a = lab(volta_(soma[g, l][m] / conta[g, l][m][:, None])) * LU; ok = tem[l] & ~mexe[l]; ok[0] = False; D = ((a[:, None] - T[0, l][None]) ** 2).sum(-1); D[:, ~ok] = 1e9; D[~igual[l][y[m]]] = 1e9; y[m] = D.argmin(1)
        novo[int(g), int(l)] = y
    med = lambda z: lab(volta_(linear(z).reshape(-1, 4, 2, 4, 2, 3).mean((2, 4)))) * LU; saida = {}; W = []; bons = []
    for c, w, alvo, viva, ha, F, pc, ln, vis, acesa, cod, q in P:
        I = np.nonzero(q)[0]; e = []
        for modo in (1, 0):
            idx = np.zeros((len(I), 64), int); lin = np.zeros((len(I), 64), int)
            for k in (1, 0):
                Y = F[k][I] if modo else np.stack([novo.get((int(pc[k][i]), int(ln[k][i])), X[pc[k][i]])[vir[w[k][i] >> 11 & 3]] for i in I]) if len(I) else F[k][I]
                idx = np.where(vis[k][I], Y, idx); lin = np.where(vis[k][I], ln[k][I][:, None], lin)
            luz = viva[I] & (np.take_along_axis(acesa[I], np.arange(64)[None].repeat(len(I), 0), 1)); cor = t[modo, lin, idx]; al = np.where(ha[I][..., None], alvo[I], 0); fica = ~luz[..., None]
            par = ((med(cor * fica) - med(al * fica)) ** 2).sum(-1).mean((1, 2)) * 64; el = np.zeros(len(I))
            for (p, j), (ch, L) in V.items():
                for i in np.unique(cod[I][luz & (lin == p) & (idx == j)]):
                    es = lab(np.asarray(cg.VIVAS[i - cg.VIVO][1], float) / 31) * LU; mm = luz & (lin == p) & (idx == j) & (cod[I] == i); a, b = L[modo], es
                    dif = ((a - b) ** 2).sum(-1).mean() if len(a) == len(b) else ((a.mean(0) - b.mean(0)) ** 2).sum(); el += mm.sum(1) * dif
            e.append((par, el))
        (p1, l1), (p0, l0) = e; bom = (p0 + VALE_LUZ * l0 < p1 + VALE_LUZ * l1) & (p0 < 1e9); saida[c.n] = (len(I), int(bom.sum()), round(float(p1[bom].mean()) if bom.any() else 0), round(float(p0[bom].mean()) if bom.any() else 0), round(float(l1[bom].mean()) if bom.any() else 0), round(float(l0[bom].mean()) if bom.any() else 0)); bons.append([I[bom], I, (p1 + VALE_LUZ * l1) - (p0 + VALE_LUZ * l0)])
    # quem divide desenho anda junto (senao cada desenho precisaria de uma copia em cada claridade, e a memoria de video nao tem lugar)
    pai = {}
    def raiz(a):
        while pai.setdefault(a, a) != a: pai[a] = pai[pai[a]]; a = pai[a]
        return a
    chave = []
    for (c, w, alvo, viva, ha, F, pc, ln, vis, acesa, cod, q), (_, I, g_) in zip(P, bons):
        ks = []
        for i in I:
            z = [int(pc[k][i]) for k in (0, 1) if vis[k][i].any()]
            for a in z[1:]: pai[raiz(a)] = raiz(z[0])
            ks.append(z[0])
        chave.append(ks)
    ganho = {}
    for (_, I, g_), ks in zip(bons, chave):
        for a, g in zip(ks, g_): ganho[raiz(a)] = ganho.get(raiz(a), 0) + float(g)
    # se nao couber na memoria de video, ficam sem luz so os blocos que menos ganham com ela: a feira (80 e 81) apagava as 1.002 celulas por causa de 2 desenhos a mais
    cels = {}; todas, inicio = bons, dict(saida)
    for ks in chave:
        for a in ks: cels[raiz(a)] = cels.get(raiz(a), 0) + 1
    fila = sorted((a for a in cels if ganho[a] > 0), key=lambda a: (ganho[a] / cels[a], a)); quantas = np.cumsum([cels[a] for a in fila])
    for corte in CORTES:
        sai = {a for a, n in zip(fila, quantas) if n <= corte * quantas[-1]} if fila else set(); saida = dict(inicio)
        bons = [I[[ganho[raiz(a)] > 0 and raiz(a) not in sai for a in ks]] if len(I) else I for (_, I, g_), ks in zip(todas, chave)]
        for (c, *_), I in zip(P, bons): saida[c.n] = saida[c.n][:1] + (len(I),) + saida[c.n][2:]
        if sum(len(I) for I in bons) < max(POUCAS, sum(v[0] for v in saida.values()) * .25): return {}      # bloco solto mais claro que os vizinhos vira mancha: so onde as luzes sao parte grande da cena
        # o desenho muda no lugar quando so celulas acesas usam ele; senao ganha uma copia
        fora = set()
        for (c, w, alvo, viva, ha, F, pc, ln, vis, acesa, cod, q), I in zip(P, bons):
            r = np.ones(len(w[0]), bool); r[I] = False
            for k in (0, 1): fora |= set(zip(pc[k][r].tolist(), ln[k][r].tolist())) | {(g, -1) for g in pc[k][r].tolist()}
        usa = {(int(pc[k][i]), int(ln[k][i])) for (c, w, alvo, viva, ha, F, pc, ln, vis, acesa, cod, q), I in zip(P, bons) for k in (0, 1) for i in I if vis[k][i].any() and X[pc[k][i]].any()}
        linhas = {}
        for g, l in usa: linhas.setdefault(g, set()).add(l)
        lugar = {}; novas = []
        for g, l in sorted(usa):
            y = novo[g, l]
            if (y == X[g]).all(): lugar[g, l] = g
            elif (g, -1) not in fora and min(linhas[g]) == l and g > 0: lugar[g, l] = g
            else: lugar[g, l] = G + len(novas); novas.append(y)
        antes = d.tiles.copy(), d.anda.copy(), list(d.rec), set(d.junto), [(c.mapa, c.lugar) for c in d.cs]; cheia = False
        d.tiles = np.concatenate([d.tiles, np.zeros((len(novas),) + d.tiles.shape[1:], d.tiles.dtype)]); d.anda = np.append(d.anda, np.zeros(len(novas), d.anda.dtype)); d.rec.extend([(0, cg.VAZIO, 0)] * len(novas))
        for (g, l), n in lugar.items():
            if (novo[g, l] != X[g]).any(): troca(d, n, novo[g, l].reshape(8, 8).astype(d.tiles.dtype))
        for (c, w, alvo, viva, ha, F, pc, ln, vis, acesa, cod, q), I in zip(P, bons):
            c.lugar = np.append(c.lugar, np.zeros(len(novas), np.asarray(c.lugar).dtype))
            if not len(I): continue
            u = w.copy()
            for k in (0, 1):
                for i in I:
                    n = lugar.get((int(pc[k][i]), int(ln[k][i])), int(pc[k][i])); u[k, i] = cg.palavra(n) | w[k, i] & 0x7800 | 0x8000
            c.mapa = u.reshape(np.asarray(c.mapa).shape); cg.lugares(d, c); m = int(c.lugar[c.lugar < cg.MEXE].max(initial=0)); saida[c.n] += (m, int(cg.teto(c))); cheia |= m >= cg.teto(c)
        if cheia:                               # nao coube na memoria de video: fica como estava
            d.tiles, d.anda, d.rec, d.junto = antes[:4]
            for c, (m, l) in zip(d.cs, antes[4]): c.mapa, c.lugar = m, l
        print("  luz acesa: cena: (celulas, acesas, resto antes, depois, luz antes, depois, ocupa, cabem)", saida, "copias", len(novas), "sem %.0f%% das luzes, as que menos ganham" % (100 * corte) if corte else "", "NAO COUBE" if cheia else "")
        if not cheia: return saida
    return {}
def liso(o, g):
    """Que parte das celulas 8 x 8 com desenho no SNES (o) ficou quase de uma cor so na nossa (g): a espiral da areia movedica da 159 sumia sem a media acusar"""
    def v(a): H, W = a.shape[0] // 8, a.shape[1] // 8; L = lab(np.asarray(a, float)[:H * 8, :W * 8] / 255.).reshape(H, 8, W, 8, 3); return np.sqrt(((L - L.mean((1, 3), keepdims=True)) ** 2).sum(-1).mean((1, 3)))
    a, b = v(o), v(g); tem = a > 1.2; return float((tem & (b < .3 * a)).sum() / max(1, tem.sum()))
def erro_todo(d):                                           # a soma do que se ve de diferente do SNES em todas as cenas do grupo
    return sum(float(np.hypot(*(q * 1. for q in erro_celulas(d, c)[:2])).sum()) for c in d.cs)
LARGA, ERRO_M, ERRO_T, SOBRA_M, IGUAL_L, IGUAL_C, TROCO, MELHORA, ALI = .05, 6., 4., .6, (4., 2.), (24., 17.), 4., .98, .9      # mancha(): que parte da cena a cor cobre; Lab que ja se ve errado (uma cor lisa; a media de uma textura); quanto do erro pode sobrar; quanto os dois tons podem diferir em claridade e em matiz (a metade; um em quatro, que se nota mais); quantas vezes o ganho tem de pagar a cor que sai; quanto do erro do grupo, ou so das celulas mexidas, pode sobrar
PARTES = .5, .25                                            # um ponto em cada dois, ou um em cada quatro
ACESA = .01                                                 # a luz que passa a cena quase toda apagada: quanto pesa a diferenca de quando ela acende
def entre_vivas(d, l, q, r):
    """quanto muda se a cor viva q passar a andar junto com a r, passo a passo (na cachoeira da 142 a media das duas e a mesma, e o desenho da agua e a diferenca entre elas). As luzes que so acendem depois do facho (80) contam pela cor de apagadas"""
    e = lambda C, z: lab(C[list(d.vivas[l, z - 1][1])]); passo = max(float(((e(C, q) - e(C, r)) ** 2).sum(-1).mean()) for C in (CLARO, SOMBRA)); a = [getattr(d, "repouso", {}).get((l, z - 1)) for z in (q, r)]
    return passo if None in a else max(float(((lab(C[a[0]]) - lab(C[a[1]])) ** 2).sum()) for C in (CLARO, SOMBRA)) + ACESA * passo
def mancha(d):
    """a cor que cobre um pedaco grande da cena e que nenhuma cor do Mega faz: o marrom escuro em volta das salas da 442 e da 482 saia vermelho, e a pedra azulada do chao da feira (80) saia cinza. Dois tons de MESMA claridade, ponto sim, ponto nao (ou um em cada quatro), fazem a cor do meio, e a trama nao aparece.
    Vale para uma cor so do SNES (k) e para a media das cores do SNES que cairam na mesma cor nossa (k None). Se o segundo tom nao esta na paleta, entra no lugar da cor que menos falta faz."""
    feitas = []
    if any(c.z.fundo_cor for c in d.cs): return feitas
    erro = lambda: [np.hypot(*erro_celulas(d, c)[:2]) for c in d.cs]; par = np.add.outer(np.arange(8), np.arange(8)) % 2 == 0; quarto = np.zeros((8, 8), bool); quarto[::2, ::2] = True; antes = erro()
    for _ in range(8):
        an = np.asarray(d.anda) > 0; t, mexe, tem = paletas(d); T = lab(t); TL = linear(t); x = np.asarray(d.tiles)[:, 0].reshape(len(d.tiles), 64).astype(int); conta, soma, cel, onde, vezes = {}, {}, {}, np.zeros((len(x), 4), bool), np.zeros(len(x))
        for c in d.cs:
            w = np.asarray(c.mapa).reshape(2, -1); alvo, viva, ha = pontos(c); s = ((w[0] | w[1]) & 0x8000 == 0).astype(int); f, b = (le(d, q).reshape(-1, 64).astype(int) for q in w); L = (w >> 13 & 3)
            for q in w: onde[cg.peca(q), q >> 13 & 3] = True; np.add.at(vezes, cg.peca(q), 1)
            l = np.where(f > 0, L[0][:, None], L[1][:, None]); j = np.where(f > 0, f, b); a5 = np.rint(alvo * 31).astype(int); k = a5[..., 0] | a5[..., 1] << 5 | a5[..., 2] << 10; al = linear(alvo)
            ok = ~viva & (j > 0) & ha & ~mexe[l, j]; e_ = s[:, None] * 64 + l * 16 + j; u, n = np.unique((e_ * 32768 + k)[ok], return_counts=True); cel[c.n] = w, s, k, ok, f > 0, al
            for a, z in zip(u.tolist(), n.tolist()):
                if z >= LARGA * ok.size: conta[a // 32768, a % 32768] = max(conta.get((a // 32768, a % 32768), 0), z / ok.size)
            n = np.bincount(e_[ok], minlength=128); m = np.stack([np.bincount(e_[ok], al[ok][:, z], 128) for z in range(3)], 1)
            for a in np.nonzero(n >= LARGA * ok.size)[0].tolist(): conta[a, None] = max(conta.get((a, None), 0), n[a] / ok.size); soma[a] = soma.get(a, 0) + np.append(m[a], n[a])
        op = []
        for (a, k), parte in conta.items():
            s, l, j = a // 64, a // 16 % 4, a % 16
            if l > 1 or (a, k) in feitas: continue
            alvo = lab(np.array([k & 31, k >> 5 & 31, k >> 10 & 31]) / 31.) if k is not None else lab(volta_(soma[a][:3] / soma[a][3])); e0 = float(np.linalg.norm(T[s, l, j] - alvo))
            if e0 < (ERRO_M if k is not None else ERRO_T): continue
            C = (CLARO, SOMBRA)[s]; M = np.concatenate([lab(volta_(linear(C) * z + TL[s, l, j] * (1 - z))) for z in PARTES]); dif = np.tile(lab(C) - T[s, l, j], (len(PARTES), 1)); e = np.linalg.norm(M - alvo, axis=1); e[(abs(dif[:, 0]) > np.repeat(IGUAL_L, len(C))) | (np.hypot(dif[:, 1], dif[:, 2]) > np.repeat(IGUAL_C, len(C)))] = 99; v = int((e + .3 * abs(dif[:, 0]) + .05 * np.linalg.norm(dif, axis=1)).argmin())
            if e[v] < SOBRA_M * e0: op.append((parte * (e0 ** 2 - e[v] ** 2), a, -1 if k is None else k, v, e0, float(e[v])))
        fez = False
        for ganho, a, k, v, e0, e1 in sorted(op, reverse=True):
            s, l, j = a // 64, a // 16 % 4, a % 16; k = None if k < 0 else k; um4, v = divmod(v, len(CLARO))
            parte = PARTES[um4]; meio = np.stack([lab(volta_(linear(C)[v] * parte + TL[z, l, j] * (1 - parte))) for z, C in enumerate((CLARO, SOMBRA))]); usos = {}      # desenho -> [(cena, camada, celula, virado, quanto a trama ajuda ali)]
            for c in d.cs:
                w, s_, _, ok, frente, al = cel[c.n]
                for m in (0, 1):
                    n = cg.peca(w[m]); i = np.nonzero((n > 0) & ~an[n] & (x[n] == j).any(1))[0]
                    if not len(i): continue
                    y = (le(d, w[m, i]).reshape(-1, 64) == j) & (frente[i] if m == 0 else ~frente[i]) & ok[i]; q = y.sum(1); z = lab(volta_((al[i] * y[..., None]).sum(1) / np.maximum(q, 1)[:, None])); ajuda = (np.linalg.norm(z - T[s_[i], l, j], axis=1) - np.linalg.norm(z - meio[s_[i]], axis=1) - .5) * q
                    ajuda[w[m, i] >> 13 & 3 != l] = -1e9; vira = (w[m, i] >> 11 & 1) != (w[m, i] >> 12 & 1)
                    for z in zip(n[i].tolist(), i.tolist(), vira.tolist(), ajuda.tolist()): usos.setdefault(z[0], []).append((c.n, m, *z[1:]))
            fica = False
            for separa in (True, False):                    # o desenho que tambem serve a outra coisa ganha uma copia so para a trama; se nao cabe na memoria de video, muda so o desenho em que ela mais ajuda do que atrapalha
                guarda = d.tiles, [list(p) for p in d.pal], d.anda, list(d.rec), set(d.junto), [(c.mapa, c.lugar) for c in d.cs], dict(d.vivas), dict(d.ciclo); d.tiles = d.tiles.copy(); ja = [q for q in range(1, len(d.pal[l]) + 1) if d.pal[l][q - 1] == v and not mexe[l, q]]; troco = ""
                if ja: novo = ja[0]
                elif len(d.pal[l]) < 15 - mexe[l, 15]: d.pal[l] = list(d.pal[l]) + [v]; novo = len(d.pal[l])
                else:                                       # a cor que sai: os pontos dela passam para a mais parecida que fica
                    custos = []; pontos_ = sum(q[0].shape[1] * 64 for q in cel.values()); movel = {q for i, X in d.ciclo.items() if onde[i, l] for q in np.unique(np.asarray(X)).tolist()}      # as cores dos desenhos animados, em todos os quadros
                    for q in range(1, 16):
                        quem = onde[:, l] & (x == q).any(1); viva = d.vivas.get((l, q - 1))      # duas luzes do mesmo compasso podem virar uma: as luzinhas da feira tomavam 7 das 30 cores
                        if q == j or mexe[l, q] and not viva or not viva and q in movel or (onde[quem].sum(1) > 1).any(): continue
                        r = [z for z in range(1, 16) if z != q and (not mexe[l, z] if not viva else d.vivas.get((l, z - 1), (None,))[0] == viva[0])]
                        if not r: continue
                        g = np.stack([((T[z, l, r] - T[z, l, q]) ** 2).sum(-1) for z in (0, 1)]).max(0) if not viva else np.array([entre_vivas(d, l, q, z) for z in r]); z = int(g.argmin()); custos.append((float(g[z]) * float(((x[quem] == q).sum(1) * vezes[quem]).sum()) / pontos_, q, r[z]))
                    if not custos or min(custos)[0] * TROCO > ganho: d.tiles = guarda[0]; break
                    custo, novo, para = min(custos); troco = "sai %d%d%d%s (custo %.1f)" % (*MD[d.pal[l][novo - 1]], " viva" if mexe[l, novo] else "", custo)
                    for i in np.nonzero(onde[:, l] & (x == novo).any(1))[0]: y = np.asarray(d.tiles[i][0]).copy(); y[y == novo] = para; troca(d, i, y)
                    if mexe[l, novo]:
                        d.vivas = {k_: v_ for k_, v_ in d.vivas.items() if k_ != (l, novo - 1)}
                        d.ciclo = {i: np.where(np.asarray(X) == novo, para, X).astype(np.asarray(X).dtype) if onde[i, l] else X for i, X in d.ciclo.items()}
                    d.pal[l] = list(d.pal[l]); d.pal[l][novo - 1] = v
                novos, mapas = [], {c.n: np.asarray(c.mapa).copy().reshape(2, -1) for c in d.cs}
                for n, us in usos.items():
                    sim = [q for q in us if q[4] > 0]; todos = len(sim) == len(us) or sum(q[4] for q in us) > 0 and not separa
                    if not sim or not (todos or separa): continue
                    y = np.asarray(d.tiles[n][0]).copy(); vira = sum(q[3] for q in sim) * 2 > len(sim); z = (y == j) & (quarto if um4 else par == vira)
                    if not z.any(): continue
                    y[z] = novo
                    if todos: troca(d, n, y); continue
                    g = len(d.tiles) + len(novos); novos.append(y)
                    for c, m, i, _, _ in sim: mapas[c][m, i] = int(mapas[c][m, i]) & 0xF800 | cg.palavra(g)
                if novos:
                    n0 = len(d.tiles); d.tiles = np.concatenate([d.tiles, np.zeros((len(novos),) + d.tiles.shape[1:], d.tiles.dtype)]); d.anda = np.append(d.anda, np.zeros(len(novos), d.anda.dtype)); d.rec = list(d.rec) + [(0, cg.VAZIO, 0)] * len(novos)
                    for q, y in enumerate(novos): troca(d, n0 + q, y)
                    for c in d.cs: c.lugar = np.append(c.lugar, np.zeros(len(novos), np.asarray(c.lugar).dtype)); c.mapa = mapas[c.n].reshape(np.asarray(c.mapa).shape); cg.lugares(d, c)
                depois = erro(); e_a, e_d = np.concatenate(antes), np.concatenate(depois); u = abs(e_a - e_d) > .01; A, D = float(e_a.sum()), float(e_d.sum()); a_, d_ = float(e_a[u].sum()), float(e_d[u].sum()); area = max(float((abs(p - q) > .01).mean()) for p, q in zip(antes, depois))
                cabe = all(c.lugar[c.lugar < cg.MEXE].max(initial=0) < cg.teto(c) for c in d.cs); fica = cabe and (D < MELHORA * A or D < A and d_ < ALI * a_ and area > LARGA)
                print("  mancha: SNES", "media" if k is None else (k & 31, k >> 5 & 31, k >> 10 & 31), "na sombra" if s else "claro", "paleta", l, "cor %d%d%d" % tuple(MD[guarda[1][l][j - 1]]), "+ %d%d%d" % tuple(MD[v]), "um em quatro" if um4 else "metade", "erro %.1f -> %.1f em %.0f%% da cena" % (e0, e1, 100 * conta[a, k]), troco, "desenhos novos", len(novos), "grupo %.0f -> %.0f, ali %.0f -> %.0f, area %.0f%%" % (A, D, a_, d_, 100 * area), "" if cabe else "nao coube", "FICA" if fica else "volta")
                if fica: break
                d.tiles, d.pal, d.anda, d.rec, d.junto = guarda[:5]; d.vivas, d.ciclo = guarda[6:]
                for c, (m, g) in zip(d.cs, guarda[5]): c.mapa, c.lugar = m, g
                if cabe: break
            feitas.append((a, k))
            if fica:                                        # a conta de que cor do SNES mora em cada vaga (sem_nevoa) acompanha
                for c in d.cs:
                    if not getattr(c, "uso", None): continue
                    us = c.uso[0].copy(); us[16 * l + (para if troco else novo)] += us[16 * l + novo] if troco else 0; us[16 * l + novo] = us[16 * l + j] * parte + (0 if troco else us[16 * l + novo]); us[16 * l + j] *= 1 - parte; c.uso = us, c.uso[1]
                    if getattr(c, "mascaras", {}): c.mascaras = {q: cg.mascara_tinta(c, *q) for q in c.mascaras}      # quais vagas cada comando de cor do roteiro mexe
            if fica: feitas += [(z * 64 + l * 16 + novo, None) for z in (0, 1)]; antes = depois; fez = True; break
        if not fez: break
    return feitas
FOLHA, SOBRA = 141, 300.                                      # o verde das folhas das flores (cor do Mega, em octal de 3 casas) e quanto, em media, a cor da vaga pode mudar
def folhas(d):
    """O verde das flores da montanha (@codelyok1389, 29/12/2026): nenhuma paleta o tinha e a folha saia da cor do gramado. A vaga que menos falta faz numa paleta do cenario vira esse verde, e a celula da flor usa os dois
    planos: atras o desenho que ja estava la, e na frente so os pontos verdes. Uma celula com gente atras (frente) fica como estava."""
    if not any(c.n in ARCO for c in d.cs): return {}
    from cores import MD
    k = next(i for i in range(512) if int("%d%d%d" % tuple(MD[i])) == FOLHA); t, mexe, tem = paletas(d); T = lab(t) * LM; V = lab(CLARO[k]) * LM; x = np.asarray(d.tiles)[:, 0].reshape(len(d.tiles), 64).copy(); onde = np.zeros((len(d.tiles), 4), bool); vezes = np.zeros(len(d.tiles)); P = {}
    for c in d.cs:
        w = np.asarray(c.mapa).reshape(2, -1); P[c.n] = c, w, pontos(c)[0], None
        for q in w: onde[cg.peca(q), q >> 13 & 3] = True; np.add.at(vezes, cg.peca(q), 1)
    op = []
    for l in (0, 1):
        for j in range(1, len(d.pal[l]) + 1):
            quem = onde[:, l] & (x == j).any(1); r = [m for m in range(1, len(d.pal[l]) + 1) if m != j and not mexe[l, m]]
            if mexe[l, j] or (onde[quem].sum(1) > 1).any(): continue
            e = np.stack([((T[z, l, r] - T[z, l, j]) ** 2).sum(-1) for z in (0, 1)]).max(0); op.append((float(e.min()) * float(((x[quem] == j).sum(1) * vezes[quem]).sum()), float(e.min()), l, j, r[int(e.argmin())]))
    if not op or min(op)[1] > SOBRA: return {}
    _, e, l, j, para = min(op); feitos, novos, ja, ganha = {}, [], {}, {}
    for n, (c, w, alvo, _) in P.items():
        if c.z.solta is not None: continue
        o = lab(alvo); verde = (o[..., 1] < -18) & (o[..., 2] > 0) & (o[..., 2] < 32) & (o[..., 0] > 28); s = (w[0] | w[1]) & 0x8000 == 0; f = np.asarray(c.frente).ravel()
        for i in np.nonzero((verde.sum(1) >= 4) & (cg.peca(w[1]) == 0) & (cg.peca(w[0]) > 0) & ~s & (f == 0))[0]:
            a = T[0, w[0, i] >> 13 & 3, le(d, w[0, i:i + 1]).reshape(64)]; L = o[i] * LM; y = np.where(((L - V) ** 2).sum(-1) < .8 * ((L - a) ** 2).sum(-1), j, 0).reshape(8, 8).astype(d.tiles.dtype); pontos_ = int((y > 0).sum())
            if pontos_ < 3: continue
            for vira, z in ((0, y), (0x800, y[:, ::-1]), (0x1000, y[::-1]), (0x1800, y[::-1, ::-1])):
                if z.tobytes() in ja: break
            else: vira = 0; ja[y.tobytes()] = len(d.tiles) + len(novos); novos.append(y); z = y
            ganha[n, int(w[0, i])] = ganha.get((n, int(w[0, i])), 0) + pontos_; feitos.setdefault((n, int(w[0, i])), []).append((n, int(i), cg.palavra(ja[z.tobytes()]) | l << 13 | vira | int(w[0, i]) & 0x8000, int(w[0, i])))
    if not novos: return {}
    for i in np.nonzero(onde[:, l] & (x == j).any(1))[0]: y = np.asarray(d.tiles[i][0]).copy(); y[y == j] = para; troca(d, i, y)
    print("  folhas: paleta", l, "cor", "%d%d%d" % tuple(MD[d.pal[l][j - 1]]), "->", FOLHA, "perde", round(e, 1), "| desenhos novos", len(novos)); d.pal[l][j - 1] = k
    antes = {n: (c.mapa, c.lugar) for n, (c, _, _, _) in P.items()}; r = poe(d, P, [(float(ganha[q]), L) for q, L in feitos.items()], novos, {}, .2, .2, 0.)
    for n in list(r):                                       # nao coube quase tudo: melhor nenhuma do que umas verdes e outras nao (205)
        if len(r[n]) < .7 * sum(len(L) for (m, _), L in feitos.items() if m == n): c = P[n][0]; c.mapa, c.lugar = antes[n][0], np.append(antes[n][1], np.zeros(len(novos), np.asarray(antes[n][1]).dtype)); del r[n]
    return r
def acaba(d):
    f = acorda(d); g = len(d.tiles); v = folhas(d); print("  folhas das flores", {k: len(x) for k, x in v.items()}) if v else None; antes = d.tiles.copy(), [np.copy(p) if isinstance(p, np.ndarray) else list(p) for p in d.pal], d.anda.copy(), list(d.rec), set(d.junto), [(c.mapa, c.lugar) for c in d.cs]; q = enfeite(d)
    if q or len(d.tiles) > g or any(list(a) != list(b) for a, b in zip(antes[1], d.pal)):      # so fica se as cenas do grupo, somadas, chegaram mais perto do SNES
        e1 = erro_todo(d); novo = d.tiles, d.pal, d.anda, d.rec, d.junto, [(c.mapa, c.lugar) for c in d.cs]
        def poe_(z):
            d.tiles, d.pal, d.anda, d.rec, d.junto = z[:5]
            for c, (m, l) in zip(d.cs, z[5]): c.mapa, c.lugar = m, l
        poe_(antes); e0 = erro_todo(d); fica = e1 < e0 or any(c.n in ARCO for c in d.cs); print("  enfeite: erro do grupo", round(e0), "->", round(e1), "fica" if fica else "volta")
        if fica: poe_(novo)
        else: q = {}
    r = duas_paletas(d); f |= set(range(g, len(d.tiles))); e = escuro(d, f)
    for _, i, y in e: troca(d, i, y.astype(d.tiles.dtype))
    print("  duas paletas na celula", {k: len(v) for k, v in r.items()}, "| enfeites", {k: len(v) for k, v in q.items()}, "| escuro com cor", len(f), "| trama no escuro", len(e), "desenhos, ganho", round(sum(f[0] for f in e)))
    acende(d); mancha(d); import tons, revisa; tons.tons(d); tons.chao(d); revisa.revisa(d); mau = do_facho(d); assert not mau, ("o cenario usa a cor do facho", mau)
    return r, e

"""A revisao desenho por desenho: cada celula 8 x 8 do cenario, vista junto com as vizinhas (a selva de 65.000.000 a.C., cenas 281, 282 e 339; @UnicornioHater e @kekeke8988, 30/12/2026).
O conversor da a cada cor do SNES uma cor fixa em cada paleta. Na selva a sombra do chao, quase lisa no SNES, caia em dois verdes distantes e saia pontilhada, e a beira da areia ganhava blocos amarelos da paleta das pessoas.
Aqui cada desenho experimenta as outras paletas e as tramas suaves, em ate quatro dos lugares onde aparece, e troca so quando a imagem em volta fica mais perto do SNES. Nenhum desenho novo e nenhuma cor a mais: nao gasta memoria de video nem quadro.
No cartucho, a troca de cor simples continua sendo receita (3 bytes); so a trama vai pronta (18 ou 32), e por isso so fica onde a melhora paga os bytes dela."""
import numpy as np, cena_grande as cg, fino, tons
from collections import Counter, defaultdict
from cores import CLARO, MD, lab
PRECO = .06                                                 # quanto de melhora (Lab, somada nos lugares) um byte a mais do cartucho tem de trazer
CENAS = {281}                                               # uma cena basta: o grupo inteiro e revisto junto, porque divide os desenhos
PESOS, RUIDO, TROCA, LUGARES, TRAMA, MISTURA = (.12, .38, .5), .7, .97, 4, (.05, .15), (3., 4., 4.)       # quanto vale a diferenca de cor de perto, a meia distancia e de longe; quanto pesa o pontilhado que o SNES nao tem; quanto tem de melhorar; lugares olhados; custo da trama (duas tentativas)
CEDE = (0, "121", "441")                                    # paleta, cor que sai, cor que entra: dois verdes escuros quase iguais viram um, e o lugar fica para o verde-claro que falta ao lado da areia. Sem ele a areia passava para a grama em quadrados
G8 = np.arange(64).reshape(8, 8)
def virado(v): o = G8[:, ::-1] if v & 1 else G8; return o[::-1] if v & 2 else o
def borra(z):                                               # [n, altura, largura, 3]: a imagem como se vista de mais longe
    for _ in range(2):
        for e in (1, 2): q = np.concatenate([z.take([0], e), z, z.take([-1], e)], e); n = z.shape[e]; z = (q.take(range(n), e) + 2 * q.take(range(1, n + 1), e) + q.take(range(2, n + 2), e)) / 4
    return z
def usos(d):                                                # como tons.usos, mas com a cor que se VE no SNES: o desenho da frente pode levar pontos que la sao do fundo
    F = defaultdict(Counter)
    for c in d.cs:
        w = np.asarray(c.mapa).reshape(2, -1); s = ((w[0] | w[1]) & 0x8000 == 0).astype(int); a, b = (z[:, 0].reshape(-1, 64).astype(np.int32) for z in (c.a, c.b)); v = np.where(a > 0, a, b); A = fino.le(d, w[0]).reshape(-1, 64) > 0
        for k in (0, 1):
            pc = cg.peca(w[k]); z = v if k == 0 else np.where(A & (b > 0), b, v)
            for i in np.nonzero(pc)[0]: F[int(pc[i])][int(w[k, i] >> 13 & 3), int(s[i]), k, z[i][virado(int(w[k, i] >> 11 & 3)).ravel()].tobytes()] += 1
    return F
def cede(d, p, sai, entra):                                 # quem usa a cor que sai passa antes para a mais parecida das que ficam
    nome = ["%d%d%d" % tuple(v) for v in MD]; js = [j for j, k in enumerate(d.pal[p], 1) if nome[k] == sai]
    if not js or any(nome[k] == entra for k in d.pal[p]): return
    j = js[0]; L = lab(CLARO[np.array(d.pal[p])]); e = ((L - L[j - 1]) ** 2).sum(-1); e[j - 1] = 1e9; k = int(e.argmin()) + 1; usa = set()
    for c in d.cs: w = np.asarray(c.mapa); usa |= set(np.unique(cg.peca(w)[(w >> 13 & 3) == p]).tolist())
    tabs = {np.asarray(q).tobytes(): i for i, q in reversed(list(enumerate(d.tabs)))}; d.tabs = list(d.tabs)
    for g in sorted(usa - {0}):
        if not (np.asarray(d.tiles[g]) == j).any() and not (g in d.ciclo and (np.asarray(d.ciclo[g]) == j).any()): continue
        d.tiles[g] = np.where(d.tiles[g] == j, k, d.tiles[g])
        if g in d.ciclo: d.ciclo[g] = np.where(np.asarray(d.ciclo[g]) == j, k, d.ciclo[g])
        if g not in d.junto:
            f, q, i = d.rec[g]; T = np.asarray(d.tabs[i]); T = np.where(T == j, k, T).astype(T.dtype)
            if T.tobytes() not in tabs: tabs[T.tobytes()] = len(d.tabs); d.tabs.append(T)
            d.rec[g] = f, q, tabs[T.tobytes()]
    d.pal[p][j - 1] = nome.index(entra)
def revisa(d):
    if not any(c.n in CENAS for c in d.cs): return 0
    if not fino.paletas(d)[1][CEDE[0]].any(): cede(d, *CEDE)         # so numa paleta em que nenhuma cor anda
    t, mexe, tem = fino.paletas(d); luz = fino.linear; x = np.asarray(d.tiles)[:, 0].reshape(len(d.tiles), 64).astype(int).copy(); olho = lambda z: lab(np.maximum(fino.volta_(np.maximum(z, 0)), 0)); nossa, snes, frente, onde = {}, {}, {}, defaultdict(list)
    for c in d.cs:                                          # as duas imagens em luz linear, com uma margem de 8 pontos
        w = np.asarray(c.mapa).reshape(2, -1); H, W = np.asarray(c.mapa).shape[1:]; s = ((w[0] | w[1]) & 0x8000 == 0).astype(int); A, B = (fino.le(d, q).reshape(-1, 64) for q in w); f = lambda z: np.pad(luz(z.reshape(H, W, 8, 8, 3).transpose(0, 2, 1, 3, 4).reshape(H * 8, W * 8, 3)), ((8, 8), (8, 8), (0, 0)), "edge")
        nossa[c.n] = f(t[s[:, None], np.where(A > 0, (w[0] >> 13 & 3)[:, None], (w[1] >> 13 & 3)[:, None]), np.where(A > 0, A, B)]); z = f(fino.pontos(c)[0]); b1 = tons.borra(z); snes[c.n] = olho(z), olho(b1), olho(tons.borra(b1)); frente[c.n] = (A > 0).reshape(-1, 8, 8)
        for k in (0, 1):
            pc = cg.peca(w[k])
            for i in np.nonzero(pc)[0]: onde[int(pc[i])].append((c.n, int(i), k, int(w[k, i] >> 11 & 3), W, int(s[i])))
    ok, fontes, hoje = {}, {}, defaultdict(Counter)         # de cada desenho: a paleta; as cores do SNES por baixo dele; e a cor mais usada hoje para cada cor do SNES
    for g, C in usos(d).items():
        ps, ss = {k[0] for k in C}, {k[1] for k in C}; p, m = min(ps), x[g] > 0
        if d.anda[g] or len(ps) > 1 or (len(ss) > 1 and p < 2) or mexe[p, x[g][m]].any(): continue
        Z = [(k[1], np.frombuffer(k[3], np.int32).astype(int)) for k, _ in C.most_common(3 if p > 1 else 1)]
        if (Z[0][1] >= cg.VIVO).any() or (Z[0][1][m] <= 0).any(): continue
        ok[g] = p; fontes[g] = [q for q in Z if (q[1][m] > 0).all() and (q[1] < cg.VIVO).all()]
        for a, b in zip(Z[0][1], x[g]):
            if b: hoje[p, Z[0][0], int(a)][int(b)] += 1
    em_uso = sorted({d.rec[g][0] for g in onde if g not in d.junto and not d.anda[g] and d.rec[g][1] == cg.VAZIO}); FO = d.fonte[em_uso].reshape(len(em_uso), 64).astype(int) & 15; raiz = {}
    for g in ok:                                            # o desenho do SNES (e o da camada 3) de onde ele vem: [receita, a cor de la em cada ponto]
        if g not in d.junto: f, q, _ = d.rec[g]; raiz[g] = f, q, (d.fonte[f].astype(int).ravel() & 15) + 16 * (0 if q == cg.VAZIO else d.fonte3[q].astype(int).ravel() & 3); continue
        z = np.unique(fontes[g][0][1] if fontes[g] else x[g], return_inverse=True)[1].ravel(); bom = np.ones(len(FO), bool)
        for v in range(16): m = FO == v; bom &= np.where(m, z, -1).max(1) == np.where(m.any(1), np.where(m, z, 99).min(1), -1)
        if bom.any(): i = int(bom.argmax()); raiz[g] = em_uso[i], cg.VAZIO, FO[i]
    def tabela(g, y):                                       # se y e o desenho do SNES so com as cores trocadas: a tabela da receita
        if g not in raiz: return None
        k = raiz[g][2]; T = np.zeros(64, np.uint8); T[k] = y; return T.reshape(4, 16) if (T[k] == y).all() else None
    def bytes_(g, y): return 3 if tabela(g, y) is not None else 18 if len(np.unique(y)) <= 4 else 32
    op, memo = {}, {}
    for p in range(4):                                      # as cores de cada paleta e as tramas de duas: a cor que o olho ve e o quanto a trama aparece
        js = np.array([j for j in range(1, len(d.pal[p]) + 1) if not mexe[p, j] and tem[p, j]]); n = range(len(js)); pa = np.array([(a, a, 0) for a in n] + [(a, b, r) for a in n for b in n if a != b for r in (1, 2)]); r = pa[:, 2:] / 4
        for s in (0, 1): T = t[s, p][js]; L = olho(luz(T)); op[p, s] = js, pa, olho(luz(T[pa[:, 0]]) * (1 - r) + luz(T[pa[:, 1]]) * r), ((L[pa[:, 0]] - L[pa[:, 1]]) ** 2 * MISTURA).sum(-1) * pa[:, 2] * (4 - pa[:, 2]) / 4, L
    def cor(p, s, q, k):                                    # o preto puro so para o que e preto no SNES: no meio das folhas virava mancha
        if (p, s, q, k) not in memo: js, pa, M, tr, L = op[p, s]; alvo = lab(np.asarray(cg.rgb_de(np.array([q]))).astype(float) / 31)[0]; preto = (L[pa[:, 0], 0] < .5) | (L[pa[:, 1], 0] < .5); v = pa[int((((M - alvo) ** 2).sum(-1) + 1e9 * (preto & (alvo[0] > 2.5)) + (tr * TRAMA[k] if k < len(TRAMA) else np.where(pa[:, 2] > 0, 1e9, 0))).argmin())]; memo[p, s, q, k] = int(js[v[0]]), int(js[v[1]]), int(v[2])
        return memo[p, s, q, k]
    def tentativas(g):                                      # o desenho de hoje primeiro
        m, r = x[g] > 0, {(ok[g], x[g].tobytes()): (ok[g], x[g])}
        for s, z in fontes[g]:
            qs = [int(q) for q in np.unique(z[m])]
            for p in sorted({0, 1, ok[g]}):
                for k in range(len(TRAMA) + 2):
                    if k > len(TRAMA) and not all(hoje.get((p, s, q)) for q in qs): continue
                    y = np.zeros(64, int)
                    for q in qs: a, b, n = cor(p, s, q, k) if k <= len(TRAMA) else (max(hoje[p, s, q], key=hoje[p, s, q].get), 0, 0); y = np.where(m & (z == q), np.where(tons.GRADE < n, b, a), y)
                    r.setdefault((p, y.tobytes()), (p, y))
        return list(r.values())
    def cobre(g, c, i, k, v): m = (x[g] > 0)[virado(v)]; return m & ~frente[c][i] if k else m
    mudou = set()
    for volta in range(2):
        n = 0
        for g in sorted(ok, key=lambda g: (-len(onde[g]), g)):
            C, L = tentativas(g), onde[g]; E = np.zeros(len(C)); olha = L if len(L) <= LUGARES else [L[j] for j in np.linspace(0, len(L) - 1, LUGARES).astype(int)]
            for c, i, k, v, W, s in olha:
                y, q = divmod(i, W); corte = np.s_[y * 8:y * 8 + 24, q * 8:q * 8 + 24]; J = np.repeat(nossa[c][corte][None], len(C), 0); J[:, 8:16, 8:16] = np.where(cobre(g, c, i, k, v)[None, ..., None], luz(np.stack([t[s, p][z] for p, z in C])[:, virado(v)]), J[:, 8:16, 8:16]); b1 = borra(J); fundo = []
                for l, (pe, z) in enumerate(zip(PESOS, (J, b1, borra(b1)))): f = 5 if l else 8; z = olho(z); fundo.append(z[..., 0]); E += pe * np.sqrt(((z[:, f:24 - f, f:24 - f] - snes[c][l][corte][f:24 - f, f:24 - f]) ** 2).sum(-1)).mean((1, 2))
                E += RUIDO * np.maximum(abs(fundo[0] - fundo[1])[:, 7:17, 7:17].mean((1, 2)) - abs(snes[c][0][corte][..., 0] - snes[c][1][corte][..., 0])[7:17, 7:17].mean(), 0)
            custa = PRECO * len(olha) / min(len(L), 12) * np.array([bytes_(g, y) for _, y in C]); b = int((E + custa).argmin())
            if b and E[b] + custa[b] < E[0] + custa[0] - (1 - TROCA) * E[0] * (bytes_(g, C[b][1]) >= bytes_(g, x[g])):
                ok[g], x[g] = C[b]; n += 1; mudou.add(g)
                for c, i, k, v, W, s in L: y, q = divmod(i, W); m = cobre(g, c, i, k, v); nossa[c][y * 8 + 8:y * 8 + 16, q * 8 + 8:q * 8 + 16][m] = luz(t[s, ok[g]][x[g]])[virado(v)][m]
        if n < 8: break
    lut = np.full(len(d.tiles), -1)
    tabs = {np.asarray(q).tobytes(): i for i, q in reversed(list(enumerate(d.tabs)))}; d.tabs = list(d.tabs)
    for g in sorted(ok):
        T = tabela(g, x[g]); lut[g] = ok[g]
        if g in mudou: fino.troca(d, g, x[g].reshape(8, 8).astype(d.tiles.dtype))
        if T is not None and g in d.junto:                  # e so troca de cor: volta a ser receita
            if T.tobytes() not in tabs: tabs[T.tobytes()] = len(d.tabs); d.tabs.append(T)
            d.rec[g] = raiz[g][:2] + (tabs[T.tobytes()],); d.junto.discard(g)
    for c in d.cs: w = np.asarray(c.mapa); l = lut[cg.peca(w)]; c.mapa = np.where(l >= 0, w & ~0x6000 | (l.clip(0) << 13).astype(w.dtype), w).astype(w.dtype)
    print("  revisa:", len(mudou), "de", len(ok), "desenhos trocados"); return len(mudou)

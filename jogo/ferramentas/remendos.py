"""As copias de pedacos do mapa que o roteiro da cena manda fazer (E4 e E5): portas, alavancas, pontes, paredes que somem.
O SNES copia blocos de 16x16 de um lugar do mapa para outro, por camada, e uma copia pode pegar o que outra ja mudou. Aqui o PC faz todas as copias possiveis antes:
 area   = os lugares do mapa mudados por copias que se encostam no destino (o retangulo x, y, w, h; 'meu' diz quais blocos dele sao da area)
 estado = um desenho inteiro da area; o 0 e o mapa de sempre
 parte  = o que uma copia faz numa area: da area no estado a, e das outras de onde ela tira nos estados b, c..., sai o estado novo
Area com desenhos demais (muitas copias independentes que se encostam) e cortada nas bordas dos destinos: cada pedaco vira uma area; se ainda forem demais (copias que empurram
o mapa um bloco de cada vez, como a esteira da 405), cada bloco vira uma area.
A regra e a do SNES (C0:AF4E e B096): o mapa mora em oito planos de 64 x 64 bytes, e cada bit do comando copia um deles: 1, 2 e 4 = o numero do bloco nas camadas 1, 2 e 3 (so os
8 bits de baixo); 40 e 80 = o bit 8 do numero nas camadas 1 e 2; 8 = o byte inteiro onde moram esses dois bits e parte do chao; 10 e 20 = os outros dois bytes do chao.
A camada menor que o mapa se repete na tela, mas na memoria existe uma vez: mudar um bloco muda todas as repeticoes. O que sobra do plano depois do tamanho da camada nao aparece e
os roteiros guardam pedacos la (a porta da 414): aqui e o deposito, embaixo do mapa. A copia vai de cima para baixo e da esquerda para a direita, lendo o que ela mesma ja escreveu."""
from collections import Counter
from itertools import product
from types import SimpleNamespace
import numpy as np
MAX_ESTADOS, MAX_CONTAS, MAX_JUNTOS = 255, 6000, 1500; MAX_AREAS = 150      # MAX_AREAS: o mesmo do jogo.h


class Demais(Exception): pass


def inteiras(z):
    """As camadas e o chao da cena, todos do tamanho do mapa (o SNES repete a camada menor): [6, linhas, colunas] = camadas 1, 2, 3 e os 3 bytes do chao."""
    H, W = z.prop.shape[:2]; r = [np.tile(c, (-(-H // c.shape[0]), -(-W // c.shape[1])))[:H, :W] for c in z.camada]
    if len(r) < 3: r.append(np.zeros((H, W), int))
    return np.stack(r[:3] + [z.prop[..., k].astype(int) for k in range(3)])


LADO, BITS = 64, (1, 2, 4, 0x48, 0x88, 8, 0x10, 0x20)       # os planos: numero nas camadas 1, 2 e 3, bit 8 das camadas 1 e 2, resto do byte alto, os outros dois bytes do chao
def oito(M):
    """Das 6 folhas de inteiras() para os 8 planos."""
    return np.stack([M[0] & 255, M[1] & 255, M[2], M[0] >> 8 & 1, M[1] >> 8 & 1, M[3], M[4], M[5]])
def seis(P): return np.stack([P[0] | P[3] << 8, P[1] | P[4] << 8, P[2], P[5], P[6], P[7]])       # os 2 bits de baixo do chao sao os das camadas; quem anda nao olha para eles


def fatias(de, ate, *cortes):
    c = sorted({de, ate} | {v for v in cortes if de < v < ate}); return list(zip(c, c[1:]))
def pedacos(c, lado, H, W, B):
    """Uma copia (x0, y0, x1, y1, xd, yd) num plano de tamanho lado (linhas, colunas), em pedacos (xd, yd, w, h, x0, y0) do mapa com o deposito (linhas B em diante)."""
    x0, y0, x1, y1, xd, yd = c; w, h = min(x1 - x0 + 1, LADO - x0, LADO - xd), min(y1 - y0 + 1, LADO - y0, LADO - yd); lh, lw = min(lado[0], H), min(lado[1], W); r = []
    if w < 1 or h < 1: return r
    dx, dy = xd - x0, yd - y0; sobre = abs(dx) < w and abs(dy) < h; py, px = h, w
    if sobre and dy > 0: assert not dx, "copia torta por cima dela mesma"; py = dy      # le o que ja escreveu: o comeco se repete
    elif sobre and not dy and dx > 0: px = dx
    onde = lambda y, x: (y, x) if y < lh and x < lw else (y + B, x)
    for a in range(0, h, py):
        for b in range(0, w, px):
            for l0, l1 in fatias(a, min(a + py, h), lh - yd, a + lh - y0):
                for c0, c1 in fatias(b, min(b + px, w), lw - xd, b + lw - x0):
                    sy, sx = onde(y0 + l0 - a, x0 + c0 - b); ty, tx = onde(yd + l0, xd + c0)
                    if ty >= B: r.append((tx, ty, c1 - c0, l1 - l0, sx, sy)); continue
                    for ry in range(ty, H, lh):             # todas as repeticoes que aparecem
                        for rx in range(tx, W, lw): r.append((rx, ry, min(c1 - c0, W - rx), min(l1 - l0, H - ry), sx, sy))
    return r


def pega(a, b): return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def poucas(v, n=8):
    """Junta retangulos ate sobrarem n: o motor percorre todos por personagem que anda (cena 252: 111 pontinhos soltos, 40 quadros atrasados em 100; a 282, com um so do tamanho do mapa, nenhum). Sempre o par que cresce menos, e nunca dois um em cima do outro."""
    une = lambda a, b: (x := min(a[0], b[0]), y := min(a[1], b[1]), max(a[0] + a[2], b[0] + b[2]) - x, max(a[1] + a[3], b[1] + b[3]) - y)
    while len(v) > n:
        i, j = min(((i, j) for i in range(len(v)) for j in range(i)), key=lambda p: (u := une(v[p[0]], v[p[1]]))[2] * u[3] - v[p[0]][2] * v[p[0]][3] - v[p[1]][2] * v[p[1]][3])
        u = une(v[i], v[j]); v = [q for k, q in enumerate(v) if k not in (i, j)]
        while p := [q for q in v if pega(u, q)]: u = une(u, p[0]); v.remove(p[0])
        v.append(u)
    return v


def areas(z, L):
    """L: as copias (x0, y0, x1, y1, xd, yd, camadas). Devolve as areas (x, y, w, h, meu, estados [n][6, h, w]), por copia as partes (area, [outras areas de onde tira], {(a, b, ...): novo}),
    o mapa e, por copia, o retangulo (x, y, w, h) da tela que ela muda."""
    M = inteiras(z); H, W = M.shape[1:]; B = max(H, LADO); T = np.zeros((8, B + LADO, max(W, LADO)), M.dtype); T[:, :H, :W] = oito(M); l1, l2 = z.lados[:2]; l3 = z.lados[2] if len(z.lados) > 2 else (LADO, LADO)
    for k, (ch, cw) in enumerate(z.lados):                  # a camada maior que o mapa: o que passa dele ja esta no deposito
        v = z.originais[k]
        for p, x in ((k, v & 255), (3 + k, v >> 8 & 1))[:2 if k < 2 else 1]: q = x[:LADO, :LADO].copy(); q[:H, :W] = 0; T[p, B:B + q.shape[0], :q.shape[1]] = q
    chao = (max(l1[0], l2[0]), max(l1[1], l2[1])); lados = (l1, l2, l3, l1, l2, chao, chao, chao); R, vista = [], []
    for k, (*c, q) in enumerate(L):
        rs = {}
        if q == 256:                                        # rom.LUZ_APAGA: cada pedaco com desenho da camada 3 recebe o bloco vazio, tirado do deposito
            cheio = M[2] > 0
            v = []
            while cheio.any():
                y = int(np.nonzero(cheio.any(1))[0][0]); x = int(np.nonzero(cheio[y])[0][0]); w = 1; h = 1
                while x + w < W and cheio[y:y + h, x + w].any(): w += 1
                while y + h < H and cheio[y + h, x:x + w].any(): h += 1
                v.append((x, y, w, h)); cheio[y:y + h, x:x + w] = False
            v = poucas(v); v = [(0, 0, W, H)] if sum(w * h for _, _, w, h in v) * 4 > W * H * 3 else v       # quase o mapa todo: um so
            for x, y, w, h in v: rs[(x, y, w, h, x, y + B)] = [2]
        for p in range(8):
            if q & BITS[p]:
                for u in pedacos(c, lados[p], H, W, B): rs.setdefault(u, []).append(p)
        R += [(*u, ps, k) for u, ps in rs.items()]; na_tela = [u for u in rs if u[1] < B]
        x, y = min((u[0] for u in na_tela), default=0), min((u[1] for u in na_tela), default=0); vista.append((x, y, max((u[0] + u[2] for u in na_tela), default=x) - x, max((u[1] + u[3] for u in na_tela), default=y) - y))
    cortar = {}                                             # copia -> 1: cortada nas bordas dos destinos; 2: tambem coluna por coluna; 3: fileira por fileira; 4: bloco por bloco
    while True:
        try: S, partes = fecha(T, R, cortar, len(L)); break
        except Demais as e: v = min(cortar.get(k, 0) for k in e.args[0]) + 1; cortar.update({k: max(v, cortar.get(k, 0)) for k in e.args[0]})
    for s in S: s.estados = [seis(e) for e in s.estados]
    return S, partes, M, vista


def junta(S, partes):
    """O corte pelas bordas deixa vizinhas que sempre mudam juntas, do mesmo jeito: viram uma area so. Quem tira pedaco de outra, ou da para outra, fica como esta."""
    presa = {i for p in partes for i, outra, _ in p if outra} | {j for p in partes for _, outra, _ in p for j in outra}; chave, meu = {}, list(range(len(S)))
    for k, p in enumerate(partes):
        for i, outra, regra in p: chave.setdefault(i, []).append((k, tuple(sorted(regra.items()))))
    vivas = set(range(len(S))); mudou = True
    while mudou:
        mudou = False
        for eixo in (2, 1):                                 # lado a lado, depois uma em cima da outra
            onde = {}
            for i in sorted(vivas - presa, key=lambda i: (S[i].y, S[i].x)):
                a = S[i]; q = ((a.y, a.h, a.x) if eixo == 2 else (a.x, a.w, a.y)) + (tuple(chave.get(i, ())),); j = onde.pop(q, None)
                if j is not None:
                    b = S[j]; b.estados = [np.concatenate([u, v], eixo) for u, v in zip(b.estados, a.estados)]; b.meu = np.concatenate([b.meu, a.meu], eixo - 1); b.w, b.h = (b.w + a.w, b.h) if eixo == 2 else (b.w, b.h + a.h)
                    vivas.discard(i); meu[i] = j; mudou = True; i = j; a = b
                onde[((a.y, a.h, a.x + a.w) if eixo == 2 else (a.x, a.w, a.y + a.h)) + (tuple(chave.get(i, ())),)] = i
    # ainda sao muitas: as que mudam do mesmo jeito viram uma so, mesmo sem se encostar; 'meu' diz quais blocos do retangulo sao dela
    iguais = {}
    for i in sorted(vivas - presa): iguais.setdefault((tuple(chave.get(i, ())), S[i].deposito), []).append(i)
    for g in sorted(iguais.values(), key=len, reverse=True):
        if len(vivas) <= MAX_AREAS or len(g) < 2: break
        x, y = min(S[i].x for i in g), min(S[i].y for i in g); w, h = max(S[i].x + S[i].w for i in g) - x, max(S[i].y + S[i].h for i in g) - y; a = S[g[0]]
        E = [np.zeros((e.shape[0], h, w), e.dtype) for e in a.estados]; meu = np.zeros((h, w), bool)
        for i in g:
            b = S[i]; f = np.s_[b.y - y:b.y - y + b.h, b.x - x:b.x - x + b.w]; meu[f] |= b.meu
            for n, e in zip(E, b.estados): n[:, f[0], f[1]] = np.where(b.meu, e, n[:, f[0], f[1]])
        a.x, a.y, a.w, a.h, a.meu, a.estados = x, y, w, h, meu, E; vivas -= set(g[1:])
    novo = {i: n for n, i in enumerate(sorted(vivas))}
    return [S[i] for i in sorted(vivas)], [[(novo[i], [novo[j] for j in outra], regra) for i, outra, regra in p if i in novo] for p in partes]


def fecha(M, R, cortar, n_copias):
    G = []                                                  # grupos de destinos que se encostam
    for c in R:
        n = [c]
        for a in [a for a in G if any(pega(u, c) for u in a)]: G.remove(a); n += a
        G.append(n)
    A = []
    for g in G:
        corte = max(cortar.get(c[7], 0) for c in g)
        if not corte: A.append(g); continue
        X, Y = [list(range(min(c[k] for c in g), max(c[k] + c[k + 2] for c in g) + 1)) if corte in (4, 2 + k) else sorted({v for c in g for v in (c[k], c[k] + c[k + 2])}) for k in (1, 0)][::-1]
        for x, x1 in zip(X, X[1:]):
            for y, y1 in zip(Y, Y[1:]):
                p = [(x, y, x1 - x, y1 - y, c[4] + x - c[0], c[5] + y - c[1], c[6], c[7]) for c in g if pega(c, (x, y, x1 - x, y1 - y))]
                if p: A.append(p)
    S = []
    for g in A:
        x, y = min(u[0] for u in g), min(u[1] for u in g); w, h = max(u[0] + u[2] for u in g) - x, max(u[1] + u[3] for u in g) - y; meu = np.zeros((h, w), bool)
        for u in g: meu[u[1] - y:u[1] - y + u[3], u[0] - x:u[0] - x + u[2]] = True
        S.append(SimpleNamespace(x=x, y=y, w=w, h=h, meu=meu, deposito=y >= M.shape[1] - LADO, copias={u[7] for u in g}, planos={p for u in g for p in u[6]}, estados=[M[:, y:y + h, x:x + w].copy()]))
    partes = [[] for _ in range(n_copias)]; T = []
    for i, g in enumerate(A):
        for k in sorted({u[7] for u in g}):                 # os pedacos da mesma copia nesta area: tudo de uma vez, lendo o que havia antes dela
            f, rs = set(), [u[:7] for u in g if u[7] == k]
            for _, _, w, h, x0, y0, pl in rs:
                for j, o in enumerate(S):
                    l0, l1, c0, c1 = max(y0, o.y), min(y0 + h, o.y + o.h), max(x0, o.x), min(x0 + w, o.x + o.w)
                    if l0 < l1 and c0 < c1 and o.planos & set(pl) and o.meu[l0 - o.y:l1 - o.y, c0 - o.x:c1 - o.x].any(): f.add(j)
            p = (i, sorted(f - {i}), {}); partes[k].append(p); T.append((p, i in f, rs, k))
    def aplica(s, i, outra, eu, rs, e):                     # o numero do desenho da area i depois da copia; e: area -> desenho de agora
        n = s.estados[e[i]].copy()
        for xd, yd, w, h, x0, y0, pl in rs:
            o = M[:, y0:y0 + h, x0:x0 + w].copy()
            for j in outra + [i] * eu:
                t = S[j]; l0, l1, c0, c1 = max(y0, t.y), min(y0 + h, t.y + t.h), max(x0, t.x), min(x0 + w, t.x + t.w)
                if l0 >= l1 or c0 >= c1: continue
                v = o[:, l0 - y0:l1 - y0, c0 - x0:c1 - x0]; v[:] = np.where(t.meu[l0 - t.y:l1 - t.y, c0 - t.x:c1 - t.x], t.estados[e[j]][:, l0 - t.y:l1 - t.y, c0 - t.x:c1 - t.x], v)
            n[np.ix_(pl, range(yd - s.y, yd - s.y + h), range(xd - s.x, xd - s.x + w))] = o[pl]
        b = n.tobytes()
        if b not in s.quais:
            if len(s.estados) >= MAX_ESTADOS: raise Demais(s.copias) if max(cortar.get(k, 0) for k in s.copias) < 4 else ValueError(f"area {s.x},{s.y} com mais de {MAX_ESTADOS} desenhos")
            s.quais[b] = len(s.estados); s.estados.append(n)
        return s.quais[b]
    for s in S: s.quais = {s.estados[0].tobytes(): 0}
    grupo = list(range(len(S)))                             # areas ligadas: uma tira pedaco da outra
    def raiz(i):
        while grupo[i] != i: i = grupo[i]
        return i
    for (i, outra, _), *_ in T:
        for j in outra: grupo[raiz(j)] = raiz(i)
    for g in sorted({raiz(i) for i in range(len(S))}):
        meus = [i for i in range(len(S)) if raiz(i) == g]; Tg = [t for t in T if raiz(t[0][0]) == g]; ks = sorted({t[3] for t in Tg}); ordem = {i: n for n, i in enumerate(meus)}
        # primeiro, so o que da para alcancar: do mapa de sempre, qualquer copia em qualquer ordem, todas as areas ligadas juntas
        fila = [(0,) * len(meus)]; ja = set(fila); sobrou = False
        try:
            while fila and not sobrou:
                e = fila.pop(); de = {i: e[n] for i, n in ordem.items()}
                for k in ks:
                    para = list(e)
                    for (i, outra, regra), eu, rs, k_ in Tg:
                        if k_ == k: para[ordem[i]] = regra[(e[ordem[i]], *(e[ordem[j]] for j in outra))] = aplica(S[i], i, outra, eu, rs, de)
                    para = tuple(para)
                    if para not in ja: ja.add(para); fila.append(para)
                sobrou = len(ja) > MAX_JUNTOS
        except Demais: sobrou = True
        if not sobrou: continue
        # muitas areas independentes ligadas pela mesma origem: cada uma com todos os desenhos possiveis das outras
        for i in meus: S[i].estados = S[i].estados[:1]; S[i].quais = {S[i].estados[0].tobytes(): 0}
        for (_, _, regra), *_ in Tg: regra.clear()
        mudou = True; contas = Counter()
        while mudou:
            mudou = False
            for (i, outra, regra), eu, rs, _ in Tg:
                s = S[i]
                for ch in product(range(len(s.estados)), *(range(len(S[j].estados)) for j in outra)):
                    if ch in regra: continue
                    contas[i] += 1
                    if contas[i] > MAX_CONTAS and max(cortar.get(k, 0) for k in s.copias) < 4: raise Demais(s.copias)
                    n = len(s.estados); regra[ch] = aplica(s, i, outra, eu, rs, dict(zip([i] + outra, ch))); mudou |= len(s.estados) > n
    return junta(S, partes)


if __name__ == "__main__":
    import sys, time
    from rom import Cena, copias
    t0 = time.time(); D = []
    for n in [int(a) for a in sys.argv[1:]] or range(512):
        L = copias(n)
        if not L: continue
        try: S, P, M, _ = areas(Cena(n), L)
        except Exception as e: print(n, len(L), "copias:", repr(e)[:160]); continue
        idx = sum((len(s.estados) - 1) * s.w * s.h for s in S); base = {M[:, y, x].tobytes() for y in range(M.shape[1]) for x in range(M.shape[2])}
        novos = {e[:, y, x].tobytes() for s in S for e in s.estados for y in range(s.h) for x in range(s.w) if s.meu[y, x]} - base
        D.append((n, len(L), len(S), max([len(s.estados) for s in S] or [0]), sum(len(r) for p in P for _, _, r in p), idx, len(novos), max([len(o) for p in P for _, o, _ in p] or [0]), round(time.time() - t0)))
    a = np.array(D); print(len(D), "cenas,", round(time.time() - t0), "s")
    for nome, k in (("areas", 2), ("estados", 3), ("bytes de regra", 4), ("indices", 5), ("blocos novos", 6), ("origens", 7)): print(nome, "maior", a[:, k].max(), "na", a[a[:, k].argmax(), 0], "| soma", a[:, k].sum())

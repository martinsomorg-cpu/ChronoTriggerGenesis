"""Segunda metade da 'fita': escolhe as cores, corta em pecas do Mega Drive, distribui a memoria de video e escreve a lista do que
muda a cada quadro. Quem toca e src/fita.c. Uso: python ferramentas/fita.py [cena ...]   (sem nome: todas, e gera src/fita_dados.*)"""
import heapq
import itertools
import numpy as np
from cores import CLARO, LAB_MD, LAB_SOMBRA, SOMBRA, escolhe, lab, palavra
from fontes import ROLOS
from tomada import NADA, arco_iris, cor_de

BLANK = 0
TETO = 160                                          # tiles por quadro que cabem no intervalo da TV, com folga
TETO_ALTO = 130                                     # o mesmo nas cenas de 224 linhas: o intervalo comeca 13 linhas depois
N_TILES = 1280                                      # 0 a 1279; dali em diante ficam os mapas


class Cores:
    """Cada cor do SNES pode mudar com o tempo (agua, clarao, escurecer). A cor do Mega Drive acompanha o grupo que ela representa."""

    def __init__(self, t, tintas, maximo=16):
        self.t, self.tintas = t, tintas
        self.onde = {int(v): i for i, v in enumerate(tintas)}
        todas = np.stack([cor_de(Q, tintas) for Q in t.cores_de])               # [tempo, tinta, 3]
        # o SNES reaproveita cores: as de um personagem so contam nos quadros em que ele aparece
        g, de = [grupo(b) for b in t.lista_blocos], np.where((tintas >> 8 & 7) == 4, tintas >> 4 & 15, -1)
        visto = {}
        for f in t.quadros:
            if f[4]:
                for p in {g[z[0]] for z in f[2]}:
                    visto.setdefault(p, set()).add(f[3])
        for p, v in visto.items():
            if p < 16 and (de == p).any():
                v = np.array(sorted(v))
                perto = v[np.abs(np.arange(len(todas))[:, None] - v).argmin(1)]
                todas[:, de == p] = todas[perto][:, de == p]
        self.todas = todas
        peso = np.bincount([f[3] for f in t.quadros if f[4]], minlength=len(todas)).astype(float)
        self.peso = peso
        usa = [int(peso.argmax())]
        d = np.abs(todas - todas[usa[0]]).max(-1).astype(float).sum(-1) * (peso > 0)
        while len(usa) < maximo and d.max() > 3:
            usa.append(int((d * np.minimum(peso, 8)).argmax() if (d * peso).max() > 0 else d.argmax()))
            d = np.minimum(d, np.abs(todas - todas[usa[-1]]).max(-1).sum(-1) * (peso > 0))
        self.usa = usa
        L = lab(todas[usa] / 31)
        dn, ds = [((L[:, :, None] - M[None, None]) ** 2).sum(-1) for M in (LAB_MD, LAB_SOMBRA)]        # [amostra, tinta, 512]
        for s, u in enumerate(usa):                 # num clarao a sombra e desligada (ver clarao, na Montada): nao pesa contra ela
            if np.median(todas[u][(tintas >> 8 & 7) < 4].max(-1, initial=0)) > 17:
                ds[s] = dn[s]
        if len(usa) == 1:
            cand = np.arange(512)[None]
        else:
            cand = np.unique(np.hstack([dn.argmin(2), ds.argmin(2)]), axis=1)
        self.cand = cand
        w = np.array([max(1, min(peso[u], 60)) for u in usa]); w = w / w.sum()
        self.Dn = sum(w[s] * dn[s][:, cand[s]] for s in range(len(usa)))
        self.Ds = sum(w[s] * ds[s][:, cand[s]] for s in range(len(usa)))
        self.L = L[0]

    def ao_longo(self, pesos_claro, pesos_sombra, escolhida):
        """Palavra do Mega Drive de uma posicao da paleta em cada conjunto de cores do SNES."""
        u = np.nonzero(pesos_claro + pesos_sombra)[0]
        if not len(u):
            return np.full(len(self.todas), 0)
        L = lab(self.todas[:, u] / 31)
        out, ant = np.zeros(len(L), int), None
        if len(self.usa) == 1 and len(self.todas) == 1:
            return np.full(1, int(self.cand[0, escolhida]))
        for t in range(len(L)):
            e = (pesos_claro[u][:, None] * ((L[t][:, None] - LAB_MD) ** 2).sum(-1)).sum(0) + (pesos_sombra[u][:, None] * ((L[t][:, None] - LAB_SOMBRA) ** 2).sum(-1)).sum(0)
            k = int(e.argmin())
            if ant is not None and e[ant] < e[k] * 1.15 + 1e-6:             # nao troca por quase nada: evita cintilar
                k = ant
            out[t] = ant = k
        return out


def reparte(HA, HB, C, fixas, vagas, modo, sementes=14, seed=1, so_claro=(), fixo=None, presa=None, veda=None):
    """Escolhe as paletas livres e, para cada celula, claro ou sombra e a paleta de cada camada. modo: 'par', 'solto', 'claro' ou 'sombra'. fixo: claro ou sombra ja decidido."""
    rng, n = np.random.default_rng(seed), len(HA)
    Ds, D = [C.Dn, C.Ds], np.concatenate([C.Dn, C.Ds])
    if modo not in ("par", "solto"):
        k = modo == "sombra"
        Ds[1 - k] = np.full_like(C.Dn, 1e6)
    soma = HA + HB
    med = soma @ C.L / np.maximum(1e-9, soma.sum(1))[:, None]
    i, melhor = np.arange(n), None
    for s in range(sementes):
        sh = (soma @ Ds[1].min(1) < soma @ Ds[0].min(1)).astype(int) if fixo is None else fixo
        cent = med[rng.choice(n, len(vagas), replace=n < len(vagas))]
        pa = ((med[:, None] - cent) ** 2).sum(-1).argmin(1)
        pb, ant = pa.copy(), None
        for _ in range(14):
            livres = []
            for p, v in enumerate(vagas):
                h = np.concatenate([HA[(sh == z) & (pa == p)].sum(0) + HB[(sh == z) & (pb == p)].sum(0) for z in (0, 1)])
                livres.append(escolhe(h, D, v) or [0])
            pal = livres + fixas
            EA, EB = [np.stack([[H @ X[:, q].min(1) for q in pal] for X in Ds]) for H in (HA, HB)]
            if veda is not None: EA[:, len(livres):, veda] += 1e12; EB[:, len(livres):, veda] += 1e12      # celulas que nao podem usar as paletas da gente
            T = EA.min(1) + EB.min(1)
            T[1, list(so_claro)] += 1e12
            if presa is not None: T += presa                 # [claridade, celula]: o que cada escolha custa a mais (camada solta, cena_grande.py)
            if fixo is None: sh = T.argmin(0)
            pa, pb, tot = EA.argmin(1)[sh, i], EB.argmin(1)[sh, i], T[sh, i].sum()
            if ant is not None and tot >= ant * .9995:
                break
            ant = tot
        if melhor is None or tot < melhor[4]:
            melhor = (pal, sh, pa, pb, tot)
    return melhor


def combina(t, seq, ta, tb, opaco, media, C, HA, HB, pal):
    """Claro ou sombra de cada celula quando os dois planos rolam em velocidades diferentes. No Mega Drive, celula clara do fundo passa na frente da celula em sombra do outro
    plano, e celula clara da frente clareia o fundo que aparece pelos furos dela. Conta quantas vezes cada par se cruza e escolhe o que erra menos no total."""
    N, n, P = 29 * 33, len(ta), {}
    for f, s in zip(t.quadros, seq):
        if not f[4]: continue
        a, b = s[:N].reshape(29, 33), s[N:].reshape(29, 33)
        dx, dy = f[0][0] % 8 - f[1][0] % 8, f[0][1] % 8 - f[1][1] % 8           # quanto a grade da frente esta a esquerda e acima da do fundo
        for oy, ay in ((0, 8 - abs(dy)), (-1 if dy > 0 else 1, abs(dy))):
            for ox, ax in ((0, 8 - abs(dx)), (-1 if dx > 0 else 1, abs(dx))):
                if not ax * ay: continue
                fa = a[max(0, -oy):29 - max(0, oy), max(0, -ox):33 - max(0, ox)]; fb = b[max(0, oy):29 + min(0, oy), max(0, ox):33 + min(0, ox)]
                k = (fa.astype(np.int64) * n + fb).ravel()
                for u, c in zip(*np.unique(k, return_counts=True)): P[int(u)] = P.get(int(u), 0) + int(c) * ax * ay
    u = np.array(list(P)); w = np.array(list(P.values()), float); a, b = u // n, u % n; z = np.sqrt(w / 64) * (ta[a] > 0)      # celula vazia nao tampa nem clareia
    tampa = z * 64 * opaco[a] * opaco[b] * 900                                   # frente em sombra, fundo claro: a frente some
    clareia_ = z * 64 * (1 - opaco[a]) * opaco[b] * (.4 * np.maximum(media[b], 4)) ** 2     # frente clara, fundo em sombra: o fundo clareia nos furos
    E = np.stack([sum(np.stack([H @ X[:, q].min(1) for q in pal]).min(0) for H in (HA, HB)) for X in (C.Dn, C.Ds)])
    custo = lambda sh: E[sh, np.arange(n)].sum() + (tampa * ((sh[a] == 1) & (sh[b] == 0))).sum() + (clareia_ * ((sh[a] == 0) & (sh[b] == 1))).sum()
    melhor = None
    for puxa in (-1, -.5, 0, .5, 1, 2):             # comeca preferindo claro ou sombra, e desce dali; fica o melhor fim
        for ordem in ((True, False), (False, True)):
            sh = (E[1] * 2.0 ** -puxa < E[0]).astype(int)
            for _ in range(40):
                antes = sh.copy()
                for frente in ordem:
                    T = E.copy()
                    if frente:
                        np.add.at(T[1], a, tampa * (sh[b] == 0)); np.add.at(T[0], a, clareia_ * (sh[b] == 1)); q = ta > 0
                    else:
                        np.add.at(T[0], b, tampa * (sh[a] == 1)); np.add.at(T[1], b, clareia_ * (sh[a] == 0)); q = ta == 0
                    sh = np.where(q, T.argmin(0), sh)
                if (sh == antes).all(): break
            c = custo(sh)
            if melhor is None or c < melhor[0]: melhor = c, sh
    sh = melhor[1]
    print(t.nome, "claro ou sombra: %d celulas, %d em sombra" % (n, sh.sum()), "custo %.3g, sem a regra %.3g, tudo claro %.3g" % (melhor[0], E.min(0).sum(), E[0].sum()))
    return sh


def enxuga(t, alvo, voltas=8, seed=1, por_foto=460):
    """Junta desenhos de 8x8 quase iguais ate sobrarem uns 'alvo' (so nas cenas em que cada quadro e uma imagem nova)."""
    L = np.stack(t.lista)
    tin = np.unique(L)
    Q = t.cores_de[len(t.cores_de) // 2]
    cor = lab(cor_de(Q, tin) / 31)
    cor[tin == NADA] = [-60, 0, 0]
    X = cor[np.searchsorted(tin, L)].reshape(len(L), 8, 8, 3) * np.array([1, .7, .7])
    uso = np.zeros(len(L))
    for f in t.quadros[::3]:
        for p in (f[0][2], f[1][2]):
            np.add.at(uso, p.ravel(), 1)
    borra = X.reshape(len(L), 4, 2, 4, 2, 3).mean((2, 4))
    X = np.hstack([X.reshape(len(L), -1) * .5, borra.reshape(len(L), -1) * 1.6]).astype(np.float32)
    media = X.mean(0)
    _, _, V = np.linalg.svd((X - media)[np.random.default_rng(seed).choice(len(X), min(len(X), 6000), False)], full_matrices=False)
    X = (X - media) @ V[:40].T
    C = X[np.random.default_rng(seed).choice(len(X), alvo, False, (uso + .2) / (uso + .2).sum())]
    def perto(C):
        out, cc = np.zeros(len(X), int), (C * C).sum(1)
        for i in range(0, len(X), 4096):
            out[i:i + 4096] = (cc - 2 * X[i:i + 4096] @ C.T).argmin(1)
        return out
    w = (np.sqrt(uso) + .2).astype(np.float32)
    for _ in range(voltas):
        g = perto(C)
        S, n = np.zeros_like(C), np.zeros(alvo, np.float32)
        np.add.at(S, g, X * w[:, None]); np.add.at(n, g, w)
        C = np.where(n[:, None] > 0, S / np.maximum(n, 1e-6)[:, None], C)
    g = perto(C)
    d = ((X - C[g]) ** 2).sum(1)
    rep = np.zeros(alvo, int)
    o = np.argsort(-d)
    rep[g[o]] = o                                   # o desenho de verdade mais parecido com a media do grupo
    novo = rep[g]
    novo[0] = 0
    novo[(L == NADA).all(1)] = 0
    feitas = {}
    for f in t.quadros if t.fotos else []:          # e cada imagem da pista tem de caber em metade da memoria de video
        n0 = f[0][3][0] if len(f[0]) > 3 else 0
        k = f[0][2][n0:].tobytes()
        if k not in feitas:
            m = novo[f[0][2][n0:]]
            u, ct = np.unique(m[m > 0], return_counts=True)
            troca = {int(x): int(x) for x in u}
            if len(u) > por_foto:
                D = ((X[u][:, None] - X[u][None]) ** 2).sum(-1) + np.eye(len(u)) * 1e9
                vivo = np.ones(len(u), bool)
                D2 = D * np.sqrt(np.minimum(ct[:, None], ct[None]))
                for z in np.argsort(D2, axis=None):
                    i, j = divmod(int(z), len(u))
                    if vivo[i] and vivo[j]:
                        i, j = (i, j) if ct[i] >= ct[j] else (j, i)
                        vivo[j] = False
                        ct[i] += ct[j]
                        for a, b in troca.items():
                            if b == u[j]:
                                troca[a] = int(u[i])
                        if vivo.sum() <= por_foto:
                            break
            feitas[k] = np.array([[troca.get(int(x), 0) for x in l] for l in m]) if len(u) else m
        x = novo[f[0][2]]
        x[n0:] = feitas[k]
        f[0] = (f[0][0], f[0][1], -1 - x, *f[0][3:])        # ja trocado
    u, inv = np.unique(np.concatenate([novo] + [-1 - f[0][2].ravel() for f in t.quadros if f[0][2].min() < 0]), return_inverse=True)
    onde = {int(x): i for i, x in enumerate(u)}
    inv = inv[:len(novo)]
    for f in t.quadros:
        if getattr(t, "fotos", None):
            z = -1 - f[0][2]
            f[0] = (f[0][0], f[0][1], np.array([[onde[int(x)] for x in l] for l in z]), *f[0][3:])
            f[1] = (f[1][0], f[1][1], inv[f[1][2]], *f[1][3:])
    t.lista = [t.lista[i] for i in u]
    if t.fotos:
        return
    for f in t.quadros:
        f[0], f[1] = [(z[0], z[1], inv[z[2]], *z[3:]) for z in (f[0], f[1])]


def grupo(b):                                       # de que paleta do SNES sao as cores deste personagem
    x = int(b[b != NADA][0])
    return (x >> 4 & 15) if (x >> 8 & 7) == 4 else 32 if (x >> 8 & 7) == 7 else 16 + (x >> 8 & 7)


def pecas_coluna(a):                                # [h, w] -> tiles na ordem dos sprites: coluna por coluna
    h, w = a.shape
    return a.reshape(h // 8, 8, w // 8, 8).transpose(2, 0, 1, 3).reshape(-1, 8, 8)


class Montada:
    def __init__(self, t, modo="par", pal_gente=2, reserva=0, sementes=14):
        """pal_gente: quantas paletas sao dos personagens (as ultimas). reserva: 1 = a paleta 3 fica com a caixa de batalha."""
        self.t = t
        F = t.quadros
        uso_bl = np.zeros(len(t.lista_blocos))
        for f in F:
            if f[4]:
                for n in {s[0] for s in f[2]}:
                    uso_bl[n] += 1
        # unidades do cenario
        pares, seq, so_claro = {}, [], set()
        for f in F:
            a, b = f[0][2].ravel(), f[1][2].ravel()
            if modo == "par":
                k = a * 100000 + b
            else:
                k = np.concatenate([a * 100000, b])
            u, inv, ct = np.unique(k, return_inverse=True, return_counts=True)
            for x, c in zip(u, ct):
                if x not in pares:
                    pares[x] = [len(pares), 0]
                pares[x][1] += c if f[4] else 0
            seq.append(np.array([pares[x][0] for x in u])[inv])
            if len(f[0]) > 3 and modo == "par":     # onde os dois planos rolam diferente nao da para escurecer aos pares
                so_claro.update(seq[-1][:f[0][3][0] * 33].tolist())
        chaves = np.array(list(pares))
        ta, tb = chaves // 100000, chaves % 100000
        if modo == "par":
            tb = tb + len(t.lista)                  # no fundo, o vazio e a cor de fundo do SNES
        else:
            tb = np.where(ta > 0, 0, tb + len(t.lista))
            so_b = ta == 0
        peso = np.sqrt(np.array([p[1] for p in pares.values()]) + .1)
        tipos = np.stack(t.lista)
        fundo = 5 << 8 if max(max(Q.rgb[0]) for Q in t.cores_de) > 0 and not t.extra.get("preto") else NADA
        tipos = np.concatenate([tipos, np.where(tipos == NADA, fundo, tipos)])
        tin = np.unique(np.concatenate([tipos.ravel()] + [b.ravel() for b in t.lista_blocos]))
        tin = tin[(tin != NADA) & ((tin >> 8 & 0x87) != 7)]
        C = self.C = Cores(t, tin)
        n = len(tin)
        pos = lambda v: np.where(v == NADA, n, np.searchsorted(tin, np.where(v == NADA, 0, v)))
        tip = pos(tipos)
        hist = np.stack([np.bincount(x, minlength=n + 1)[:n] for x in tip]).astype(float)
        ver = hist[tb]
        if modo == "par" and all((f[0][0] - f[1][0]) % 8 == 0 and (f[0][1] - f[1][1]) % 8 == 0 and len(f[0]) == 3 for f in t.quadros):
            for a in np.unique(ta[ta > 0]):         # os planos andam juntos: o que a camada da frente tapa no fundo nunca aparece, entao quase nao conta
                q = np.nonzero(ta == a)[0]; m = tip[a].ravel() == n; v = tip[tb[q]].reshape(len(q), 64)
                ver[q] = ver[q] * .02 + .98 * np.stack([np.bincount(x[m], minlength=n + 1)[:n] for x in v])
        HA, HB = hist[ta] * peso[:, None], ver * peso[:, None]
        raro = np.maximum(1, (HA + HB).sum(0)) ** -.12
        HA, HB = HA * raro, HB * raro
        # personagens
        vagas_g = ([15] * 4)[:pal_gente - 1 + reserva] + [13] * (pal_gente > 0 and not reserva)
        pals = sorted({grupo(b) for b in t.lista_blocos} - {32})
        pal_g, dono = [], {}
        if pals and pal_gente:
            h = {p: np.zeros(n) for p in pals}
            for b, u in zip(t.lista_blocos, uso_bl):
                v = b[b != NADA]
                if grupo(b) == 32:
                    continue
                h[grupo(b)] += np.bincount(np.searchsorted(tin, v), minlength=n) * np.sqrt(u)
            h = {p: v ** .8 * (12 if p == 22 and any(getattr(Q, "vidro", 0) for Q in t.cores_de) else 1) for p, v in h.items()}
            fim, feito = None, {}
            for q in itertools.product(range(pal_gente), repeat=len(pals)):
                tot, ps = 0, []
                if any(Q.arco for Q in t.cores_de) and q.count(q[pals.index(22)]) > 1:
                    continue                        # o sapo do arco-iris tem uma paleta so dele
                for g in range(pal_gente):
                    ch = vagas_g[g], *[p for p, x in zip(pals, q) if x == g]
                    if ch not in feito:
                        hh = sum((h[p] for p in ch[1:]), np.zeros(n))
                        e = escolhe(hh, C.Dn, vagas_g[g]) or [0]
                        feito[ch] = e, hh @ C.Dn[:, e].min(1)
                    ps.append(feito[ch][0])
                    tot += feito[ch][1]
                if fim is None or tot < fim[0]:
                    fim = tot, ps, dict(zip(pals, q))
            pal_g, dono = fim[1], fim[2]
        livres = 4 - pal_gente - reserva
        vagas = [15] * livres
        pal, sh, pa, pb, _ = reparte(HA, HB, C, pal_g, vagas, modo, sementes, so_claro=so_claro)
        if modo == "solto":
            op = np.array([(tipos[x] != NADA).mean() for x in np.where(ta > 0, ta, tb)]); soma = HA + HB; media = soma @ C.L[:, 0] / np.maximum(1e-9, soma.sum(1))
            for _ in range(3):
                fixo = combina(t, seq, ta, tb, op, media, C, HA, HB, pal)
                pal, sh, pa, pb, _ = reparte(HA, HB, C, pal_g, vagas, modo, sementes, fixo=fixo)
        self.modo, self.pal = modo, pal
        # indices finais
        lut = [[1 + X[:, q].argmin(1) for q in pal] for X in (C.Dn, C.Ds)]
        gente0 = livres
        err = sum((H * np.stack([X[:, pal[p]].min(1) for p in range(len(pal)) for X in (C.Dn, C.Ds)]).reshape(len(pal), 2, n)[q, sh]).sum() for H, q in ((HA, pa), (HB, pb)))
        self.erro = (err / max(1, (HA + HB).sum())) ** .5
        # no disco do pendulo, degraus suaves: cores vizinhas alternadas ponto a ponto
        puro, lut2 = [[[q.copy() for q in X] for X in lut] for _ in (0, 1)]
        if t.nome in PONTILHA:
            luz = lambda i, TAB: np.where(TAB[i] <= .04045, TAB[i] / 12.92, ((TAB[i] + .055) / 1.055) ** 2.4)
            for s, TAB in ((0, CLARO), (1, SOMBRA)):
                for p, q in enumerate(pal[:livres]):
                    q = C.cand[0][np.array(q)]
                    a, b = np.triu_indices(len(q))
                    L = luz(q, TAB)
                    m = (L[a] + L[b]) / 2
                    m = lab(np.where(m <= .0031308, m * 12.92, 1.055 * m ** (1 / 2.4) - .055))
                    longe = ((lab(TAB[q[a]]) - lab(TAB[q[b]])) ** 2).sum(-1)
                    k = (((C.L[:, None] - m[None]) ** 2).sum(-1) + LONGE * longe + 1e5 * (longe > LONGE_MAX ** 2)).argmin(1)
                    lut[s][p], lut2[s][p] = 1 + a[k], 1 + b[k]
        xadrez = (np.indices((8, 8)).sum(0) % 2 > 0)
        # cor de cada posicao ao longo do tempo
        self.paletas = np.zeros((len(t.cores_de), 64), int)
        pc, ps = np.zeros((4, 15, n)), np.zeros((4, 15, n))
        for H, q in ((HA, pa), (HB, pb)):
            for s, P in ((0, pc), (1, ps)):
                for p in range(len(pal)):
                    hh = H[(sh == s) & (q == p)].sum(0)
                    np.add.at(P[p], (puro[s][p] - 1, np.arange(n)), hh)
        for p in pals if pal_gente else []:
            g = gente0 + dono[p]
            np.add.at(pc[g], (lut[0][g] - 1, np.arange(n)), h[p])
        # clarao: celula em sombra nao chega nem a metade do branco; nesses instantes tudo fica claro
        ws = ps.sum((0, 1)); self.clarao = ((C.todas.max(-1) > 17) @ ws > .12 * ws.sum()) & (ws.sum() > 0)
        for p in range(len(pal)):
            for j, c in enumerate(pal[p]):
                a, b = [np.array([palavra(int(v)) for v in C.ao_longo(*x, c)]) for x in ((pc[p, j], ps[p, j]), (pc[p, j] + ps[p, j], 0 * ps[p, j]))]
                self.paletas[:, p * 16 + 1 + j] = np.where(self.clarao, b, a)
        self.lut, self.tin, self.dono, self.gente0 = lut, tin, dono, gente0
        self.arco = None
        if any(Q.arco for Q in t.cores_de):         # cores do sapo em cada uma das 96 alturas do arco-iris: posicoes 1, 2 e 3 da paleta dele
            g, b = gente0 + dono[22], tin[(tin >> 8 & 7) == 6]
            assert g == 3 and sorted(lut[0][g][pos(b)]) == [1, 2, 3] and len(b) == 3, "paleta do sapo"
            b, Q = b[np.argsort(lut[0][g][pos(b)])], next(Q for Q in t.cores_de if Q.arco)
            assert all((Q.rgb[b & 255] == Z.rgb[b & 255]).all() for Z in t.cores_de if Z.arco), "as cores do sapo mudam"
            c = np.clip(Q.rgb[b & 255][None] + arco_iris(np.arange(96))[:, None], 0, 31) / 31
            self.arco = np.array([palavra(int(x)) for x in ((lab(c.reshape(-1, 3))[:, None] - LAB_MD) ** 2).sum(-1).argmin(1)]).reshape(96, 3)
        # tiles do cenario
        self.banco, self.tiles = {bytes(64): (0, 0)}, [np.zeros((8, 8), np.uint8)]
        pala, palb = np.zeros(len(ta), int), np.zeros(len(ta), int)
        for u in range(len(ta)):
            for T, P, out in ((ta, pa, pala), (tb, pb, palb)):
                v = tip[T[u]]
                x = np.where(xadrez, np.append(lut[sh[u]][P[u]], 0)[v].reshape(8, 8), np.append(lut2[sh[u]][P[u]], 0)[v].reshape(8, 8)).astype(np.uint8)
                i, e = self.peca(x)
                prio = (1 - sh[u]) if modo in ("par", "solto") else int(modo != "sombra")
                out[u] = ((prio if i else 0) << 15) | ((int(P[u]) << 13) if i else 0) | e << 11 | i << 16      # numero da peca acima do bit 16
        N = 29 * 33
        self.mapas = [((pala[s], palb[s]) if modo == "par" else (pala[s[:N]], palb[s[N:]])) for s in seq]
        acende = lambda x: np.where(x >> 16 > 0, x | 0x8000, x)
        self.mapas = [(acende(a), acende(b)) if self.clarao[f[3]] else (a, b) for f, (a, b) in zip(t.quadros, self.mapas)]
        # pecas dos personagens
        claras = [int(x) for x in np.unique(np.concatenate([b.ravel() for b in t.lista_blocos if grupo(b) == 32] or [np.zeros(0, int)])) if x != NADA]
        luz = {x: t.cores_de[-1].rgb[x & 255].sum() for x in claras}
        corte = np.median(list(luz.values())) if luz else 0
        Cl = lambda b: np.isin(b, [x for x in claras if luz[x] >= corte])
        self.bl = []
        for b in t.lista_blocos:
            if grupo(b) == 32:                      # nuvem: cor 14 da paleta 3 = so clareia o que esta embaixo
                yy, xx = np.mgrid[0:b.shape[0], 0:b.shape[1]]
                x = np.where((b != NADA) & (Cl(b) | ((yy + xx) % 2 > 0)), 14, 0).astype(np.uint8)
                self.bl.append((x.shape[1] // 8, x.shape[0] // 8, 3, pecas_coluna(x)))
                continue
            g = gente0 + dono[grupo(b)]
            x = np.append(lut[0][g], 0)[pos(b)].astype(np.uint8)
            self.bl.append((x.shape[1] // 8, x.shape[0] // 8, g, pecas_coluna(x)))
        self.unid = len(ta)
        # preto de verdade para as cortinas
        self.preto = next(((p, j) for p in range(4) for j in range(1, 14 if p == 3 else 16) if not self.paletas[:, p * 16 + j].any()), None)
        if self.preto is None and any(f[6] for f in t.quadros):
            L = [((self.paletas[:, p * 16 + j] >> 1 & 7) + (self.paletas[:, p * 16 + j] >> 5 & 7) * 2 + (self.paletas[:, p * 16 + j] >> 9 & 7)).max() for p in range(4) for j in range(1, 14)]
            k = int(np.argmin(L))
            self.preto = k // 13, k % 13 + 1
            usados = [p * 16 + 1 + j for p in range(len(pal)) for j in range(len(pal[p]))]
            novas, brancas = {}, set()
            for i, f in enumerate(t.quadros):       # so enquanto a cortina passa; se a tela ja esta toda de uma cor, ninguem precisa dos desenhos
                lisa = len(np.unique(self.paletas[f[3]][usados])) == 1
                if lisa:                            # um plano por quadro, para nao copiar tudo de uma vez
                    c = 1 + (self.preto == (0, 1)); vazio = np.full(N, self.peca(np.full((8, 8), c, np.uint8))[0] << 16 | 0x8000), np.zeros(N, int)
                    antes = i and t.quadros[i - 1][3] in brancas
                    brancas.add(f[3])
                    f[2] = []                       # e ninguem mais se ve
                    self.mapas[i] = vazio[0], vazio[1] if antes or not i else self.mapas[i - 1][1]
                if not f[6]: continue
                if f[3] not in novas:
                    x = self.paletas[f[3]].copy()
                    x[self.preto[0] * 16 + self.preto[1]] = 0
                    novas[f[3]] = len(self.paletas)
                    if lisa: brancas.add(len(self.paletas))
                    self.paletas = np.vstack([self.paletas, x]); t.cores_de.append(t.cores_de[f[3]])
                f[3] = novas[f[3]]
            print(t.nome, "preto no lugar da cor", k, "claridade", L[k], "conjuntos", len(novas), "telas lisas", len(brancas))
        # quadro de batalha: 15 cores so dele
        self.hud = []
        if t.lista_huds:
            H = np.stack(t.lista_huds)
            u, inv, ct = np.unique(H.reshape(-1, 3), axis=0, return_inverse=True, return_counts=True)
            D = ((lab(u / 255)[:, None] - LAB_MD) ** 2).sum(-1)
            P = escolhe(ct.astype(float) ** .7, D, 15)
            self.pal_hud = [0] + [palavra(int(x)) for x in P] + [0] * (15 - len(P))
            x = (1 + D[:, P].argmin(1))[inv].reshape(-1, 48, 256).astype(np.uint8)
            self.hud = x.reshape(-1, 6, 8, 32, 8).transpose(0, 1, 3, 2, 4).reshape(-1, 192, 64)

    def peca(self, x):
        """Numero da peca e espelho (1 = na horizontal, 2 = na vertical)."""
        op = [x, x[:, ::-1], x[::-1], x[::-1, ::-1]]
        ks = [o.tobytes() for o in op]
        if ks[0] in self.banco:
            return self.banco[ks[0]]
        n = len(self.tiles)
        self.tiles.append(x.copy())
        for e in (3, 2, 1, 0):
            self.banco[ks[e]] = (n, e)
        return n, 0

    def folha(self, q):
        """Remonta o quadro q como o Mega Drive mostra, para conferir (RGB)."""
        f, (ma, mb) = self.t.quadros[q], self.mapas[q]
        pal = self.paletas[f[3]]
        rgb = np.stack([pal >> 1 & 7, pal >> 5 & 7, pal >> 9 & 7], -1)
        idx = rgb[:, 0] + rgb[:, 1] * 8 + rgb[:, 2] * 64
        cl, so = CLARO[idx], SOMBRA[idx]
        im, hi = np.zeros((232, 264), int), np.zeros((232, 264), int)
        tela = np.zeros((224, 256), int)
        alto = np.zeros((224, 256), int)
        for (h, v, *_), m in ((f[1], mb), (f[0], ma)):
            t = np.stack(self.tiles)[m >> 16]
            t = np.where((m >> 11 & 1)[:, None, None] > 0, t[:, :, ::-1], t)
            t = np.where((m >> 12 & 1)[:, None, None] > 0, t[:, ::-1], t)
            t = np.where(t > 0, t + (m >> 13 & 3)[:, None, None] * 16, 0)
            j = lambda a: a.reshape(29, 33, 8, 8).transpose(0, 2, 1, 3).reshape(232, 264)[v % 8:v % 8 + 224, h % 8:h % 8 + 256]
            p = j(np.broadcast_to((m >> 15 & 1)[:, None, None], t.shape))
            c = j(t)
            # como no aparelho: o fundo com prioridade passa na frente do outro plano sem prioridade
            tela = np.where((c > 0) & ~((tela > 0) & (alto > 0) & (p == 0)), c, tela)
            alto |= p
        out = np.where(alto[..., None] > 0, cl[tela], so[tela])
        for n, x, y, e in reversed(f[2]):
            w, h, g, ts = self.bl[n]
            b = ts.reshape(w, h, 8, 8).transpose(1, 2, 0, 3).reshape(h * 8, w * 8)
            b = b[:, ::-1] if e & 1 else b
            b = b[::-1] if e & 2 else b
            y0, y1, x0, x1 = max(0, y), min(224, y + h * 8), max(0, x), min(256, x + w * 8)
            b = b[y0 - y:y1 - y, x0 - x:x1 - x]
            o = out[y0:y1, x0:x1]
            o[b > 0] = cl[g * 16 + b[b > 0]]
            if g == 3 and len(f) > 8 and f[8] and f[8][0] == 4:
                y = np.arange(y0, y1)
                c = self.arco[((y - 56) // PASSO_ARCO * PASSO_ARCO + 56 + PASSO_ARCO // 2 - f[8][1]) % 96]
                c = np.stack([c >> 1 & 7, c >> 5 & 7, c >> 9 & 7], -1) @ np.array([1, 8, 64])
                l, k = np.nonzero(b > 0)
                o[l, k] = CLARO[c[l, b[l, k] - 1]]
        out[211:] *= self.t.extra.get("alto", 0)
        return (np.clip(out * (f[4] + 1) / 16 if f[4] else out * 0, 0, 1) * 255).astype(np.uint8)


# ------------------------------------------------------------------ memoria de video: cada peca sobe um pouco antes de aparecer
def agenda(usos, tam, primeiro, ultimo, ocupado, teto=TETO, n_tiles=N_TILES):
    """usos: peca -> lista crescente de quadros em que aparece. Devolve [(quadro de subida, peca, posicao)] e posicao por trecho.
    primeiro: primeiro quadro em que se pode subir coisas (tela ainda preta)."""
    # primeiro tenta espalhar as subidas em muitos quadros e em pedacos seguidos; se a memoria nao der, aperta
    for calmo, seguido, junta in [(c, s, j) for c, s in ((48, 1), (80, 1), (teto, 1), (teto, 0)) for j in (10 ** 9, 400, 200, 100, 50, 25, 12, 6, 3, 1)]:
        trechos = []
        for p, u in usos.items():
            ini = ant = u[0]
            for q in u[1:]:
                if q - ant > junta:
                    trechos.append((ini, ant, p))
                    ini = q
                ant = q
            trechos.append((ini, ant, p))
        # sobe o mais tarde possivel sem passar do teto por quadro
        por_prazo, fila, sobe, q = {}, [], {}, max(t[0] for t in trechos)
        for i, t in enumerate(trechos):
            por_prazo.setdefault(t[0], []).append(i)
        while q >= primeiro:
            for i in por_prazo.get(q, []):
                heapq.heappush(fila, (-trechos[i][0], trechos[i][2], i))
            cabe = min(calmo if q > primeiro + 40 or calmo == teto else teto, teto - ocupado.get(q, 0))
            adia = []
            while fila and cabe > 0:
                x = heapq.heappop(fila)
                if tam[trechos[x[2]][2]] <= cabe:
                    cabe -= tam[trechos[x[2]][2]]
                    sobe[x[2]] = q
                else:
                    adia.append(x)
                    if len(adia) > 4:
                        break
            for x in adia:
                heapq.heappush(fila, x)
            q -= 1
            if not fila and not any(z <= q for z in por_prazo):
                break
        if fila:
            if calmo < teto:
                continue
            raise SystemExit("nao da tempo de subir %d tiles" % sum(tam[trechos[x[2]][2]] for x in fila))
        # posicoes
        livre = [(1, n_tiles - 1), (1408, 128)]     # (posicao, tamanho); o segundo pedaco fica depois do mapa vazio
        ordem = sorted(range(len(trechos)), key=lambda i: (sobe[i], trechos[i][2]))
        fim, onde, ok, atual, falta = [], {}, True, None, {}
        for i in ordem:
            falta[sobe[i]] = falta.get(sobe[i], 0) + tam[trechos[i][2]]
        for i in ordem:
            while fim and fim[0][0] < sobe[i]:
                _, p0, n0 = heapq.heappop(fim)
                livre.append((p0, n0))
                livre.sort()
                j = 0
                while j + 1 < len(livre):
                    if livre[j][0] + livre[j][1] == livre[j + 1][0]:
                        livre[j:j + 2] = [(livre[j][0], livre[j][1] + livre[j + 1][1])]
                    else:
                        j += 1
            n = tam[trechos[i][2]]
            k = None
            if seguido:                             # continua onde parou; senao, o menor buraco em que cabe tudo; senao, o maior buraco
                k = next((k for k, (p0, n0) in enumerate(livre) if n0 >= n and (sobe[i], p0) == atual), None)
                if k is None:
                    L = [(n0 < falta[sobe[i]], n0 if n0 >= falta[sobe[i]] else -n0, k) for k, (p0, n0) in enumerate(livre) if n0 >= n]
                    k = min(L)[2] if L else None
                falta[sobe[i]] -= n
            if k is None:
                k = next((k for k, (p0, n0) in enumerate(livre) if n0 >= n), None)
            if k is None:
                ok = False
                break
            p0, n0 = livre[k]
            livre[k:k + 1] = [(p0 + n, n0 - n)] if n0 > n else []
            onde[i] = p0
            atual = sobe[i], p0 + n
            heapq.heappush(fim, (trechos[i][1], p0, n))
        if ok:
            return [(sobe[i], trechos[i][2], onde[i]) for i in ordem], [(trechos[i][0], trechos[i][1], trechos[i][2], onde[i]) for i in ordem]
    raise SystemExit("nao coube na memoria de video")


# ------------------------------------------------------------------ lista do que muda a cada quadro (palavras de 16 bits)
CENA, ROLA, SOBE, MAPA, COR, BRILHO, GENTE, SOM, COR_CAIXA, CAIXA, LINHAS, FIM, FOTO = [1 << i for i in range(13)]
PLANO_A, PLANO_B, JANELA = 0xE000, 0xC000, 0xD000


def borda(rasgo, lado):
    """Borda preta da cortina: pedacos de 32 x 32. rasgo: quanto cada linha avanca (None = reta). lado 0 = preto a esquerda."""
    x = np.arange(32)
    r = np.zeros(224, int) if rasgo is None else np.append(rasgo, rasgo[:13])
    m = x < 20 + r[:, None] if lado == 0 else x >= 12 + r[:, None]
    return [m[i:i + 32].astype(np.uint8) for i in range(0, 224, 32)]


RASGO = np.round(5 * np.sin(np.arange(211) / 9.) + 3 * np.sin(np.arange(211) / 3.7 + 1)).astype(int)        # so se a captura nao achou o do original


class Fita:
    def __init__(self):
        self.quadro = {}                            # quadro -> {comando: palavras}
        self.bancos = []                            # pecas de cada cena

    def poe(self, q, cmd, palavras):
        self.quadro.setdefault(q, {}).setdefault(cmd, []).extend(palavras)

    def cena(self, m, ini, antes, desloca=0):
        """m: Montada. ini: quadro da fita em que a cena comeca; antes: de quando em diante a memoria de video esta livre."""
        t, usos, tam = m.t, {}, {}
        F, n = [list(f) for f in t.quadros], len(t.quadros)
        M = list(m.mapas)
        aceso = [f[4] > 0 and not (f[6] and f[6][0] >= f[6][1]) for f in F]
        prox = None
        for i in list(range(n - 1, -1, -1)) + list(range(n)):       # no escuro, ja fica pronta a imagem seguinte (ou fica a anterior)
            if aceso[i]:
                prox = i
            elif prox is not None and (prox > i or not any(aceso[i:])):
                g = F[prox]
                F[i] = [g[0], g[1], g[2] if prox > i else [], g[3], 0, None, g[6], None, g[8]]
                M[i] = M[prox]
        avulsas, F2, mapas = {}, [], []             # pecas das cortinas
        for i, (f, (ma, mb)) in enumerate(zip(F, M)):
            s = [(m.bl[b], (1, b), x, y, e) for b, x, y, e in f[2]]
            h = f[7]
            if h:                                   # atras do quadro de batalha nao se ve ninguem
                s = [z for z in s if not (z[3] >= h[0] and z[3] + z[0][1] * 8 <= h[1])]
            if f[6]:
                e0, d0, jag = f[6]
                r = (t.rasgo if t.rasgo is not None else RASGO) if jag else None
                L, R = (e0 - 12 * (jag & 1) if e0 > 0 else -99), (d0 + 12 * (jag >> 1) if d0 < 256 else 999)
                ma, mb = ma.copy().reshape(29, 33), mb.copy().reshape(29, 33)
                for w, hh in ((ma, f[0][0]), (mb, f[1][0])):
                    x = np.arange(33) * 8 - hh % 8
                    w[:, (x + 8 <= L + (8 if w is ma and f[8] and f[8][0] == 2 and jag & 1 else 0)) | (x >= R)] = 0       # linha que anda: nada pode sobrar antes da tira
                ma, mb = ma.ravel(), mb.ravel()
                s = [z for z in s if z[2] + z[0][0] * 8 > L and z[2] < R]
                tiras = []
                for lado, x0 in ((0, e0), (1, d0)):
                    if not 0 < x0 < 256:
                        continue
                    for j, g in enumerate(borda(r, lado)):
                        if not jag >> lado & 1:
                            g, xx = (np.ones((32, 8), np.uint8), x0 - 8 if lado == 0 else x0)
                        else:
                            xx = x0 - 20 if lado == 0 else x0 - 12
                        k = g.tobytes()
                        if k not in avulsas:
                            p, c = m.preto
                            avulsas[k] = (len(avulsas), (g.shape[1] // 8, 4, p, pecas_coluna(g * c)))
                        tiras.append((avulsas[k][1], (2, avulsas[k][0]), xx, j * 32, 0))
                s = tiras + s
            F2.append(s)
            mapas.append((ma, mb))
        caixas = {}                                 # desenhos do quadro de batalha
        for i, f in enumerate(F):
            if f[7]:
                k = f[7][2] if f[7][2] >= 0 else next(g[7][2] for g in (F[i:] if f[7][2] < 0 and any(g[7] and g[7][2] >= 0 for g in F[i:]) else F[i::-1]) if g[7] and g[7][2] >= 0)
                caixas[i] = k
        unicos, idh = {}, {}
        for k in set(caixas.values()):
            idh[k] = [unicos.setdefault(x.tobytes(), (len(unicos), x))[0] for x in m.hud[k]]
        desenho_h = {a: x for a, x in unicos.values()}
        for i, (f, (ma, mb)) in enumerate(zip(F, mapas)):
            for p in np.unique(np.concatenate([ma >> 16, mb >> 16])):
                if p:
                    usos.setdefault((0, int(p)), []).append(ini + i)
            for b in {s[1] for s in F2[i]}:
                usos.setdefault(b, []).append(ini + i)
            if i in caixas:
                for b in set(idh[caixas[i]]):
                    usos.setdefault((3, b), []).append(ini + i)
        # imagens inteiras (pista): cada uma ocupa, por vez, uma de duas areas fixas da memoria de video
        fotos, f_area, n_tiles = {}, 0, N_TILES
        if getattr(t, "fotos", None):
            qs = [q - t.ini for q, _ in t.fotos]
            qs = [0] + [q for q in qs if aceso[q] and q > aceso.index(True)] + [len(F)]
            for a, b in zip(qs, qs[1:]):
                ma = M[a][0].reshape(29, 33)[F[a][0][3][0]:]
                L = [int(p) for p in np.unique(ma >> 16) if p]
                for i in range(a, b):
                    fotos[i] = {p: j for j, p in enumerate(L)}
            so = {p for d in fotos.values() for p in d}
            f_area = max(map(len, fotos.values()))
            n_tiles = N_TILES - 2 * f_area
            print(t.nome, "fotos", len(qs) - 1, "maior", f_area, "media %d" % np.mean([len(fotos[a]) for a in qs[:-1]]))
            for k in [k for k in usos if k[0] == 0 and k[1] in so]:
                usos[k] = [q for q in usos[k] if q - ini not in fotos or k[1] not in fotos[q - ini]]
                if not usos[k]:
                    del usos[k]
        soltas = {(2, a): x[3] for a, x in avulsas.values()}
        forma = lambda k: [m.tiles[k[1]]] if k[0] == 0 else list(m.bl[k[1]][3]) if k[0] == 1 else list(soltas[k]) if k[0] == 2 else [desenho_h[k[1]].reshape(8, 8)]
        for k in usos:
            tam[k] = len(forma(k))
        # quanto do intervalo da TV cada quadro ja gasta com mapas, em tiles
        ocupado, ant = {}, [None, None]
        for i, (f, w) in enumerate(zip(F, mapas)):
            c = 0
            for k in (0, 1):
                h, v = f[k][0] // 8, f[k][1] // 8
                a = np.full((32, 64), -1)
                a[np.ix_((np.arange(29) + v) % 32, (np.arange(33) + h) % 64)] = w[k].reshape(29, 33)
                if ant[k] is not None:
                    d = (a != ant[k]) & (a >= 0)
                    c += int(d.sum()) / 12 + min(d.any(0).sum(), d.any(1).sum()) * 1.8
                    a = np.where(a >= 0, a, ant[k])
                ant[k] = a
            if c > 1:
                ocupado[ini + i] = int(c) + 1
        ocupado[ini - 1] = TETO
        for a in (qs[1:-1] if fotos else []):
            for i in range(1, ROLOS):
                ocupado[ini + a - i] = ocupado.get(ini + a - i, 0) + f_area // (ROLOS - 1)
        sobe, trechos = agenda(usos, tam, antes, ini + n, ocupado, (TETO_ALTO - (28 if t.extra.get("fonte") == "palacio" else 0)) if t.extra.get("alto") else TETO, n_tiles)
        # banco na ordem de subida; cada peca uma vez so
        banco, pos, lig = [], {}, {}
        for q, p, onde in sobe:
            if p not in pos:
                pos[p] = len(banco)
                banco += forma(p)
            q = max(antes, q)
            L = lig.setdefault(q, [])
            if L and L[-1][0] + L[-1][2] == pos[p] and L[-1][1] + L[-1][2] == onde:
                L[-1][2] += tam[p]
            else:
                L.append([pos[p], onde, tam[p]])
        for q, L in lig.items():
            self.poe(q, SOBE, [x for l in L for x in l])
        self.poe(antes, CENA, [len(self.bancos) | (0x8000 if t.extra.get("alto") else 0)])
        if fotos:
            lados = {}
            for k, a in enumerate(qs[:-1]):
                d = fotos[a]
                for p in d:
                    if (0, p) not in pos:
                        pos[(0, p)] = len(banco)
                        banco.append(m.tiles[p])
                prazo = ROLOS if k else 8
                base = n_tiles + (k & 1) * f_area
                self.poe(ini + a - prazo + 1, FOTO, [base, (len(d) + prazo - 2) // (prazo - 1), len(d)] + [pos[(0, p)] for p in d])
                for i in range(a, qs[k + 1]):
                    lados[i] = base
        self.bancos.append(np.array(banco, np.uint8))
        vig = {}
        for a, b, p, onde in trechos:
            vig.setdefault(p, []).append((a, b, onde))
        def lugar(p, q):
            if fotos and p[0] == 0 and p[1] in fotos.get(q - ini, ()):
                return lados[q - ini] + fotos[q - ini][p[1]]
            return next(o for a, b, o in vig[p] if a <= q <= b)
        self.espera.append((ini, F, mapas, F2, forma, lugar))       # para a conferencia
        # mapas
        est = [np.full((32, 64), -1), np.full((32, 64), -1)]
        if t.nome == "palacio":                     # a parte vazia do mapa, para onde vao as linhas sem palacio
            x = np.zeros((29, 31), int)
            self.mapa(ini - 1, PLANO_A, np.arange(29), np.arange(33, 64), x == 0, x)
            est[0][:29, 33:] = 0
        rol = pal = br = None
        gente, linhas, cx = [], None, None
        jan = np.full((6, 32), -1)
        for i, (f, (ma, mb)) in enumerate(zip(F, mapas)):
            q = ini + i
            if i in caixas:
                on, off, _ = f[7]
                x = np.array([0xE000 | lugar((3, b), q) for b in idh[caixas[i]]]).reshape(6, 32)
                l0 = t.extra["hud"][2] // 8
                d = x != jan
                if d.any():
                    self.mapa(q - (cx is None), JANELA, l0 + np.arange(6), np.arange(32), d, x, 32)
                    jan = x
                if cx is None:
                    self.poe(q, COR_CAIXA, m.pal_hud)
                if cx != (on, off):
                    self.poe(q, CAIXA, [on, off])
                cx = on, off
            elif cx:
                self.poe(q, CAIXA, [0, 0])
                cx = None
            for k, ((h, v, _), w, base) in enumerate(((f[0][:3], ma, PLANO_A), (f[1][:3], mb, PLANO_B))):
                u = np.unique(w >> 16)
                tab = np.zeros(int(u.max()) + 1, int)
                for p in u:
                    tab[p] = lugar((0, int(p)), q) if p else 0
                x = ((w & 0xF800) | tab[w >> 16]).reshape(29, 33)
                ls, cs = (np.arange(29) + v // 8) % 32, (np.arange(33) + h // 8) % 64
                faixas = [(0, 29, cs)]
                if k == 0 and len(f[0]) > 3:            # em cima, outra rolagem
                    c = f[0][3][0]
                    faixas = [(0, c, (np.arange(33) + f[0][3][1] // 8) % 64), (c, 29, cs)]
                for l0, l1, cs in faixas:
                    atual = est[k][np.ix_(ls[l0:l1], cs)]
                    d = atual != x[l0:l1]
                    if d.any():
                        self.mapa(q if i else ini - 1, base, ls[l0:l1], cs, d, x[l0:l1])
                        est[k][np.ix_(ls[l0:l1], cs)] = x[l0:l1]
            r = (-f[0][0] & 1023, f[0][1] & 1023, -f[1][0] & 1023, f[1][1] & 1023)
            if r != rol:
                self.poe(q, ROLA, r)
                rol = r
            p = m.paletas[f[3]]
            if pal is None or (p != pal).any():
                for j in np.nonzero(np.ones(64, bool) if pal is None else p != pal)[0]:
                    L = self.quadro.setdefault(q, {}).setdefault(COR, [])
                    L.append((int(j), int(p[j])))
                pal = p
            if f[4] != br:
                self.poe(q, BRILHO, [f[4]])
                br = f[4]
            novo = []
            for (w, h, g, _), b, x, y, e in F2[i]:
                novo.append((x, y, (w - 1) << 2 | (h - 1), 0x8000 | g << 13 | (e >> 1) << 12 | (e & 1) << 11 | lugar(b, q)))
            cabe = 64 - (4 if cx else 0)
            if len(novo) > cabe:
                self.excesso = max(getattr(self, "excesso", 0), len(novo) - cabe)
            novo = novo[:cabe]
            if novo != gente:
                self.poe(q, GENTE, self.gente(gente, novo))
                gente = novo
            li = self.linha(f[8], i)
            if li != linhas:
                self.poe(q, LINHAS, li)
                linhas = li
        if linhas and linhas[0]:
            self.poe(ini + n, LINHAS, [0, 0, 0, 0, 0])
        if cx:
            self.poe(ini + n, CAIXA, [0, 0])
        self.poe(ini + n, BRILHO, [0])
        self.poe(ini + n, GENTE, self.gente(gente, []))
        return ini + n + 1

    @staticmethod
    def linha(l, i):
        """Rolagem diferente em cada linha. 1: haste do pendulo (posicao e inclinacao); 2: palacio (pontos, primeira linha, quais linhas); 4: arco-iris do sapo (linha do vermelho)."""
        if not l:
            return [0, 0, 0, 0, 0]
        if l[0] == 1:
            a, b = int(round(max(-300, min(500, l[1])) * 65536)) & 0xFFFFFFFF, int(round(l[2] * 65536)) & 0xFFFFFFFF
            return [1, a >> 16, a & 0xFFFF, b >> 16, b & 0xFFFF]
        if l[0] == 3:
            return [3, l[1], -l[2] & 1023, 0, 0]
        if l[0] == 4:
            return [4, l[1], 0, 0, 0]
        return [2, *l[1:], 0][:5]

    def mapa(self, q, base, ls, cs, d, x, larg=64):
        """Sequencias verticais ou horizontais, o que gastar menos."""
        fim = None
        for vert in (0, 1)[:1 + (larg == 64)]:
            D, X = (d.T, x.T) if vert else (d, x)
            out = []
            for i in range(D.shape[0]):
                j = 0
                while j < D.shape[1]:
                    if not D[i, j]:
                        j += 1
                        continue
                    e = j + 1
                    while e < D.shape[1] and D[i, e:e + 14].any():      # comecar outra copia custa mais que repetir umas celulas
                        e += 1
                    # quebra na volta do mapa
                    k = j
                    while k < e:
                        l0, c0 = (ls[k], cs[i]) if vert else (ls[i], cs[k])
                        lim = min(e, k + (32 - l0 if vert else larg - c0))
                        out.append([base + (l0 * larg + c0) * 2, (lim - k) | vert << 15, *X[i, k:lim]])
                        k = lim
                    j = e
            if fim is None or sum(map(len, out)) + 20 * len(out) < sum(map(len, fim)) + 20 * len(fim):
                fim = out
        for o in fim:
            self.poe(q, MAPA, [int(v) for v in o])

    @staticmethod
    def gente(a, b):
        """Transforma a lista de sprites a em b: 0 = fica, 1 = anda, 2 = novo, 3 = anda e troca de desenho, 4 = pula n da lista velha."""
        na, nb = len(a), len(b)
        INF = 10 ** 9
        C = np.full((na + 1, nb + 1), INF); C[na, :] = 3 * (nb - np.arange(nb + 1)); C[:, nb] = 0
        E = np.zeros((na + 1, nb + 1), int); E[na, :] = 2; E[:, nb] = 4
        for i in range(na - 1, -1, -1):
            for j in range(nb - 1, -1, -1):
                x, y = a[i], b[j]
                op = [(C[i + 1, j] + .3, 4), (C[i, j + 1] + 3, 2)]
                if x[2] == y[2] and abs(x[0] - y[0]) < 120 and abs(x[1] - y[1]) < 120:
                    mesmo, par = x[3] == y[3], x[:2] == y[:2]
                    op.append((C[i + 1, j + 1] + (.1 if mesmo and par else .5 if mesmo else 1.5), 0 if mesmo and par else 1 if mesmo else 3))
                C[i, j], E[i, j] = min(op)
        L, i, j = [], 0, 0
        while j < nb:
            e = int(E[i, j])
            if e == 4:
                L.append((4, None, None)); i += 1
            elif e == 2:
                L.append((2, None, b[j])); j += 1
            else:
                L.append((e, (b[j][0] - a[i][0], b[j][1] - a[i][1]) if e else None, b[j])); i += 1; j += 1
        out = []
        for (e, d), g in itertools.groupby(L, key=lambda z: z[:2]):
            g = list(g)
            out.append(e << 12 | len(g))
            if e in (1, 3):
                out.append((d[0] & 255) << 8 | d[1] & 255)
            if e == 3:
                out += [z[2][3] for z in g]
            if e == 2:
                for z in g:
                    x, y, s, at = z[2]
                    out += [s << 10 | y + 128, at, x + 128]
        return out + [0xFFFF]

    guarda = {}                                     # quadros cuja memoria de video a conferencia guarda (para comparar com o emulador)

    def confere(self):
        """Refaz a memoria de video a partir da fita e ve se cada celula e cada personagem da tela mostram a peca certa."""
        vram, mapa, banco, foto, ruins = np.zeros((2048, 8, 8), np.uint8), {PLANO_A: np.zeros(2048, int), PLANO_B: np.zeros(2048, int)}, None, None, []
        quer = {ini + i: (c, i) for c in self.espera for ini in c[:1] for i in range(len(c[1]))}
        for q in range(max(quer) + 1):
            c = self.quadro.get(q, {})
            if CENA in c:
                banco = self.bancos[c[CENA][0] & 0x7FFF].reshape(-1, 8, 8)
            d = c.get(SOBE, [])
            for a, b, n in zip(d[::3], d[1::3], d[2::3]):
                vram[b:b + n] = banco[a:a + n]
            d, j = c.get(MAPA, []), 0
            while j < len(d):
                e, n = d[j], d[j + 1]
                passo, n = (64 if n & 0x8000 else 1), n & 0x7FFF
                b = e & 0xF000 if e >= 0xC000 else 0
                if b in mapa:
                    mapa[b][(e - b) // 2:(e - b) // 2 + (n - 1) * passo + 1:passo] = d[j + 2:j + 2 + n]
                j += 2 + n
            if FOTO in c:
                foto = [c[FOTO][0], c[FOTO][1], c[FOTO][3:]]
            if foto and foto[2]:
                k, foto[2] = foto[2][:foto[1]], foto[2][foto[1]:]
                vram[foto[0]:foto[0] + len(k)] = banco[k]
                foto[0] += len(k)
            if q in self.guarda:
                self.guarda[q] = vram.copy(), {b: m.copy() for b, m in mapa.items()}
            if q not in quer:
                continue
            (ini, F, mapas, F2, forma, lugar), i = quer[q]
            if not F[i][4]:
                continue
            for base, w, f in ((PLANO_A, mapas[i][0], F[i][0]), (PLANO_B, mapas[i][1], F[i][1])):
                for l in range(27):
                    h = f[3][1] if len(f) > 3 and l < f[3][0] else f[0]
                    for k in range(33):
                        x, v = int(w[l * 33 + k]), mapa[base][(l + f[1] // 8) % 32 * 64 + (k + h // 8) % 64]
                        if (x ^ v) & 0xF800 & (0xFFFF if x >> 16 else 0) or (vram[v & 2047] != (forma((0, x >> 16))[0] if x >> 16 else 0)).any():
                            ruins.append((q, "A" if base == PLANO_A else "B", l, k))
            for b in {z[1] for z in F2[i]}:
                g, o = np.array(forma(b)), lugar(b, q)
                if (vram[o:o + len(g)] != g).any():
                    ruins.append((q, b))
        print("conferencia: %d pecas erradas" % len(ruins), ruins[:8], sorted({r[0] for r in ruins})[:40])

    def com_desenhos(self, d, banco):
        """As copias de pecas (peca, bloco do video, quantas) viram: quantas copias; de cada uma, bloco, quantos e os proprios desenhos. Vizinhas no video viram uma so."""
        L = []
        for o, v, n in sorted((d[i:i + 3] for i in range(0, len(d), 3)), key=lambda t: t[1]):
            b = np.asarray(banco).reshape(-1, 64)[o:o + n]; w = np.frombuffer((b[:, ::2] << 4 | b[:, 1::2]).astype(np.uint8).tobytes(), ">u2").tolist(); assert len(w) == n * 16
            if L and L[-1][0] + L[-1][1] == v: L[-1][1] += n; L[-1][2] += w
            else: L.append([v, n, w])
        return [len(L)] + [x for v, n, w in L for x in [v, n] + w]

    def escreve(self, fim):
        """Fita inteira: para cada quadro, uma palavra com os comandos (ou 0x8000 + n: n quadros parados) e os dados deles."""
        quadros, out, parado = [], [], 0
        for q in range(fim):
            c = self.quadro.get(q)
            if not c:
                parado += 1
                continue
            if parado:
                quadros.append([0x8000 | parado])
                parado = 0
            out = [sum(c)]
            if CENA in c: banco = self.bancos[c[CENA][0] & 0x7FFF]
            for k in sorted(c):
                d = c[k]
                if k == COR:
                    d.sort()
                    L = []
                    for j, v in d:
                        if L and L[-1][0] + len(L[-1][1]) == j:
                            L[-1][1].append(v)
                        else:
                            L.append([j, [v]])
                    d = [len(L)] + [x for j, v in L for x in [j << 8 | len(v)] + v]
                elif k == SOBE:
                    d = self.com_desenhos(d, banco)
                elif k in (MAPA, SOM):
                    d = d + [0]
                out += d
            quadros.append(out)
        quadros += [[0x8000 | parado]] * (parado > 0) + [[FIM]]
        # copias por quadro: a fila do tocador (src/fita.c, FILA) tem de caber
        def copias(c):
            d, j, n = c.get(MAPA, []), 0, len(c.get(SOBE, [])) // 3 + 5
            while j < len(d):
                j, n = j + 2 + (d[j + 1] & 0x7FFF), n + 1
            return n
        cop = sorted(((copias(c), q) for q, c in self.quadro.items()), reverse=True)[:6]
        print("copias por quadro:", cop)
        if cop and cop[0][0] > FILA:
            raise SystemExit("mais copias num quadro do que a fila aceita")
        self.conta = {}
        for c in self.quadro.values():
            for k, d in c.items():
                self.conta[k] = self.conta.get(k, 0) + len(d) * (1 if k != COR else 1.2) / 512
        return quadros


FILA = 320                                          # igual ao de src/fita.c
PEDACO = 3072                                       # palavras de cada pedaco da fita depois de aberto (o Mega Drive guarda dois)


def aperta(a):                                      # um pedaco, com o compressor do SGDK
    import subprocess, tempfile, os
    from pathlib import Path
    jar = Path(__file__).resolve().parent.parent.parent / "ferramentas/SGDK-2.11/bin/lz4w.jar"
    with tempfile.TemporaryDirectory() as d:
        x, y = os.path.join(d, "a"), os.path.join(d, "b")
        open(x, "wb").write(a)
        for _ in range(4):                          # de vez em quando o Java sai sem gravar nada; repetir resolve
            r = subprocess.run(["java", "-jar", str(jar), "p", x, y], check=True, capture_output=True, text=True)
            if os.path.exists(y):
                break
        if not os.path.exists(y):
            raise SystemExit("o compressor recusou um pedaco de %d bytes: %s" % (len(a), (r.stdout + r.stderr)[:600]))
        b = open(y, "rb").read()
    return b + b"\0" * (len(b) % 2)


import rolo, json, pathlib
_c = pathlib.Path(__file__).with_name("fita_crus.json"); CRUS = json.loads(_c.read_text()) if _c.exists() else {}
def comprime(quadros, nome=""):
    """Corta a fita em pedacos (0 = continua no pedaco seguinte) e comprime cada um. Comeco: endereco de cada pedaco."""
    from concurrent.futures import ThreadPoolExecutor
    L = [[]]
    for f in quadros:
        if len(L[-1]) + len(f) + 1 > PEDACO or len(L[-1]) > PEDACO // 2:       # pedacos curtos abrem mais depressa
            L[-1].append(0)
            L.append([])
        if len(f) + 1 > PEDACO:
            raise SystemExit("quadro com %d palavras nao cabe num pedaco" % len(f))
        L[-1] += f
    crus = [(np.array(x, np.int64) & 0xFFFF).astype(">u2").tobytes() for x in L]
    with ThreadPoolExecutor(8) as p:
        sem = CRUS.get(nome, ())              # pedacos sem apertar (medidos: o anterior dura pouco e nao dava tempo)
        C = [(0x8000 | len(x)).to_bytes(2, "big") + x if i in sem else len(x).to_bytes(2, "big") + z + b"\0" * (len(z) & 1) for i, (x, z) in enumerate(zip(crus, (rolo.aperta(x, 4096, crus[i - 1] if i & 1 and i - 1 not in sem else b"") for i, x in enumerate(crus))))]
    ini = np.cumsum([4 * len(C)] + [len(c) for c in C])[:-1]
    return ini.astype(">u4").tobytes() + b"".join(C)


FIM_FITA = dict(demo=2172, corrida=420, palacio=330, voo=1640, tunel=13600)
TRECHO = dict(corrida=8370 - 30, palacio=8950 - 30)       # o quadro da demonstracao do SNES em que cada trecho solto comeca


def publica(f, fitas, arco):
    """Grava as pecas e as fitas em res/ e os enderecos em src/. fitas: {nome: palavras}."""
    from pathlib import Path
    R = Path(__file__).resolve().parent.parent
    bancos = [np.zeros(0, np.uint8) if not len(b) else (b.reshape(-1, 64)[:, ::2] << 4 | b.reshape(-1, 64)[:, 1::2]).astype(np.uint8).ravel() for b in f.bancos]
    ini = np.cumsum([0] + [len(b) // 32 for b in bancos])
    for n, w in fitas.items():
        (R / ("res/fita_%s.bin" % n)).write_bytes(w)
    (R / "src/fita_dados.h").write_text('#define PASSO_ARCO %d\nextern const u16 fita_arco[96][3];\n' % PASSO_ARCO)
    (R / "src/fita_dados.c").write_text("#include <genesis.h>\nconst u16 fita_arco[96][3] = {%s};\n" % ",".join("{%d,%d,%d}" % tuple(x) for x in arco))
    print("pecas %d KB, fitas %s KB" % (sum(map(len, bancos)) // 1024, {n: len(w) // 1024 for n, w in fitas.items()}))


MODOS = dict(titulo=("claro", 2), zeal=("claro", 1), blackbird=("claro", 1), tanque=("par", 2), julgamento=("par", 2), flea=("claro", 2), caca=("par", 2),
             fabrica=("claro", 2), fogo=("par", 2), castelo=("solto", 1), ozzie=("par", 3), robos=("par", 2), futuro=("par", 2), corrida=("par", 1), palacio=("claro", 1), zombor=("par", 2),
             dactyl=("par", 2), epoch=("claro", 1), mapa=("par", 1), voo=("par", 1), tunel=("claro", 1), nomes1=("claro", 1), nomes2=("claro", 1), nomes3=("claro", 1), nomes4=("claro", 1), nomes5=("claro", 1))
PONTILHA = ("titulo", "blackbird")
LONGE_MAX = 28
PASSO_ARCO = 3                                      # o arco-iris do sapo troca de cor a cada tantas linhas (tem de dividir 156)
LONGE = .12                                         # quanto custa alternar duas cores muito diferentes
ENXUGA = dict(corrida=6800, titulo=5500, tunel=15000)


def prepara(nome):
    """Uma cena pronta (fica guardada em out/fita enquanto a captura e este programa nao mudarem)."""
    import pickle
    from cenas_fita import PASTA
    a, b = PASTA / (nome + ".pkl"), PASTA / (nome + ".md")
    if b.exists() and b.stat().st_mtime > a.stat().st_mtime:
        return pickle.load(open(b, "rb"))
    t = pickle.load(open(a, "rb"))
    if nome in ENXUGA:
        enxuga(t, ENXUGA[nome])
    m = Montada(t, *MODOS[nome])
    for f in t.quadros:
        f[5] = None
    pickle.dump(m, open(b, "wb"))
    return m


if __name__ == "__main__":
    import sys
    from multiprocessing import Pool
    import fita
    from cenas_fita import DEMO, VOO, TUNEL, sons, SONS
    so = lambda *q: [c for c in DEMO if c[0] in q]           # o resto da demonstracao sao cenas do jogo
    f = Fita()
    quer = [a for a in sys.argv[1:] if a != "confere"]
    L = [c for c in so("titulo", "palacio", "ozzie") + VOO if not quer or c[0] in quer]
    with Pool(8) as p:
        M = dict(zip([c[0] for c in L], p.map(fita.prepara, [c[0] for c in L], chunksize=1)))
    fitas = {}
    for nome, cenas in (("demo", so("titulo")), ("palacio", so("palacio")), ("voo", VOO)):
        f.quadro, f.espera, antes = {}, [], 2
        for c in sorted(cenas, key=lambda c: c[1]):
            if c[0] not in M:
                continue
            m, k = M[c[0]], len(f.bancos)
            f.excesso = 0
            t0 = TRECHO.get(nome, 0); fim = f.cena(m, c[1] - t0, antes)            # o quadro da fita e o mesmo do original
            print(c[0], "quadros", c[1], fim, "pecas", len(f.bancos[k]), "erro %.1f" % m.erro, "SOBRAM %d" % f.excesso if f.excesso else "", "" if m.preto else "sem preto", flush=True)
            antes = fim + 1
        for q, cmd in sons(nome) if nome == "voo" else [(q - t0, (a, b)) for q, a, b in SONS["demo"] if t0 <= q < t0 + FIM_FITA[nome] and not (q == 2170 and a == 1)]:
            f.poe(q, SOM, cmd)
        if f.espera and "confere" in sys.argv:
            f.confere()
        fitas[nome] = comprime(f.escreve(FIM_FITA[nome]), nome)
        print(nome, "KB:", {n: round(f.conta.get(1 << i, 0)) for i, n in enumerate("CENA ROLA SOBE MAPA COR BRILHO GENTE SOM COR_CAIXA CAIXA LINHAS".split())})
    publica(f, fitas, M["ozzie"].arco)

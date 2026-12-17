"""Escolhe as cores do Mega Drive (512 possiveis, 15 por paleta) que mais se parecem com as do original."""
import numpy as np


def lab(rgb):                                   # rgb 0..1
    c = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)
    m = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]])
    xyz = c @ m.T / np.array([.9505, 1, 1.089])
    f = np.where(xyz > .008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


MD = np.array([(r, g, b) for b in range(8) for g in range(8) for r in range(8)])
# O Mega Drive nao tem degraus iguais: estes sao os niveis medidos no aparelho e usados pelo BlastEm.
# Pares = cor normal; modo de sombra = primeira metade da tabela (quase o dobro de tons escuros).
NIVEL = np.array([0, 27, 49, 71, 87, 103, 119, 130, 146, 157, 174, 190, 206, 228, 255]) / 255
CLARO, SOMBRA = NIVEL[MD * 2], NIVEL[MD]
LAB_MD, LAB_SOMBRA = lab(CLARO), lab(SOMBRA)
palavra = lambda i: int(MD[i][0] << 1 | MD[i][1] << 5 | MD[i][2] << 9)


def distancias(rgb5, sombra=False):
    return ((lab(np.asarray(rgb5) / 31)[:, None] - (LAB_SOMBRA if sombra else LAB_MD)[None]) ** 2).sum(-1)


def escolhe(h, D, n, fixas=()):
    """As n cores que minimizam o erro do histograma h; 'fixas' ja estao na paleta."""
    P = []
    base = D[:, list(fixas)].min(1) if len(fixas) else np.full(len(D), 1e9)
    usa = h > 0
    h, D, base = h[usa], D[usa], base[usa]
    if not len(h):
        return P
    for _ in range(n):
        cur = np.minimum(base, D[:, P].min(1)) if P else base
        custo = h @ np.minimum(cur[:, None], D)
        k = int(custo.argmin())
        if P and custo[k] >= h @ cur - 1e-9:
            break
        P.append(k)
    for _ in range(6):                          # troca uma a uma enquanto melhorar
        mudou = False
        for i in range(len(P)):
            q = P[:i] + P[i + 1:]
            cur = np.minimum(base, D[:, q].min(1)) if q else base
            custo = h @ np.minimum(cur[:, None], D)
            k = int(custo.argmin())
            if custo[k] < custo[P[i]] - 1e-9:
                P[i], mudou = k, True
        if not mudou:
            break
    return P


RESERVA = ([1], [])                             # na sombra, a cor 1 e o escuro em volta dos comodos


def reparte(HA, HB, rgb5, fixas, junto, forma, sementes=400, voltas=25, seed=1, emenda=1.5):
    """Cores de um cenario. HA, HB: [celula, cor] -> contagem das camadas da frente e do fundo.
    Cada celula escolhe claro ou sombra (vale para as duas camadas) e cada camada uma das paletas: 2 livres + as 'fixas'.
    forma: (estados, linhas, colunas). emenda: quanto custa a mesma cor sair diferente em celulas vizinhas.
    junto: celulas que ficam no claro e numa paleta livre so (viram um personagem).
    Devolve (paletas, sombra, paleta da frente, paleta do fundo, erro)."""
    rng, K, n = np.random.default_rng(seed), len(rgb5), len(HA)
    L, Ds = lab(np.asarray(rgb5) / 31), [distancias(rgb5), distancias(rgb5, True)]
    D, i, melhor = np.concatenate(Ds), np.arange(n), None
    med = (HA @ L + HB @ L) / np.maximum(1e-9, (HA + HB).sum(1))[:, None]
    for _ in range(sementes):
        sh = ((HA + HB) @ Ds[1].min(1) < (HA + HB) @ Ds[0].min(1)).astype(int)
        cent = med[rng.choice(n, 2, replace=False)]
        pa = ((med[:, None] - cent) ** 2).sum(-1).argmin(1)
        pb, ant = pa.copy(), None
        for _ in range(voltas):
            livres = []
            for p in (0, 1):
                h = np.concatenate([HA[(sh == s) & (pa == p)].sum(0) + HB[(sh == s) & (pb == p)].sum(0) for s in (0, 1)])
                livres.append(RESERVA[p] + (escolhe(h, D, 15 - len(RESERVA[p]), RESERVA[p]) or [0]))
            pal = livres + fixas
            EA, EB = [np.stack([[H @ X[:, q].min(1) for q in pal] for X in Ds]) for H in (HA, HB)]     # [sombra, paleta, celula]
            if junto.any():
                EA[1][:, junto] += 1e12
                for e in EA:
                    e[2:, junto] += 1e12
                EA[0][EA[0][:2, junto].sum(1).argmax(), junto] += 1e12
            T = EA.min(1) + EB.min(1)
            sh = T.argmin(0)
            pa, pb, tot = EA.argmin(1)[sh, i], EB.argmin(1)[sh, i], T.min(0).sum()
            if ant is not None and tot >= ant - 1e-6:
                break
            ant = tot
        if melhor is None or tot < melhor[4]:
            melhor = (pal, sh, pa, pb, tot)
    # acerto fino: refaz as paletas e escolhe cada celula olhando tambem as vizinhas, para nao aparecer emenda
    pal, sh, pa, pb, _ = melhor
    g = np.arange(n).reshape(forma)
    viz = [[] for _ in range(n)]
    for a, b in ((g[:, :, :-1], g[:, :, 1:]), (g[:, :-1], g[:, 1:])):
        for x, y in zip(a.ravel(), b.ravel()):
            if HA[x].any() | HB[x].any() and HA[y].any() | HB[y].any():
                viz[x].append(y), viz[y].append(x)
    tons = [LAB_MD, LAB_SOMBRA]
    P, usa = len(pal), np.nonzero((HA + HB).sum(1))[0]
    nota = None
    for volta in range(12):
        if volta:
            livres = []
            for p in (0, 1):
                h = np.concatenate([HA[(sh == s) & (pa == p)].sum(0) + HB[(sh == s) & (pb == p)].sum(0) for s in (0, 1)])
                livres.append(RESERVA[p] + (escolhe(h, D, 15 - len(RESERVA[p]), RESERVA[p]) or [0]))
            pal = livres + fixas
        M = np.stack([tons[s][np.array(q)[Ds[s][:, q].argmin(1)]] for s in (0, 1) for q in pal])              # [opcao, cor, lab]
        dif = ((M[:, None] - M[None]) ** 2).sum(-1)                                                         # [opcao, opcao, cor]
        EA, EB = [np.stack([[H @ X[:, q].min(1) for q in pal] for X in Ds]).reshape(2 * P, n) for H in (HA, HB)]
        if junto.any():
            q = int(pa[junto][0])
            outro = [o for o in range(2 * P) if o != q]
            EA[np.ix_(outro, np.nonzero(junto)[0])] += 1e12
        oa, ob = sh * P + pa, sh * P + pb
        for _ in range(6):
            mudou = 0
            for c in usa:
                ca, cb = EA[:, c].copy(), EB[:, c].copy()
                for v in viz[c]:
                    for H, o, k in ((HA, oa, ca), (HB, ob, cb)):
                        m = np.minimum(H[c], H[v])
                        if m.any():
                            k += emenda * (dif[:, o[v]] @ m)
                ca, cb = ca.reshape(2, P), cb.reshape(2, P)
                s = int((ca.min(1) + cb.min(1)).argmin())
                na, nb = s * P + int(ca[s].argmin()), s * P + int(cb[s].argmin())
                mudou += (na != oa[c]) + (nb != ob[c])
                oa[c], ob[c] = na, nb
            if not mudou:
                break
        sh, pa, pb = oa // P, oa % P, ob % P
        tot = EA[oa, np.arange(n)].sum() + EB[ob, np.arange(n)].sum()
        for c in usa:
            for v in viz[c]:
                if v > c:
                    tot += emenda * (dif[oa[c], oa[v]] @ np.minimum(HA[c], HA[v]) + dif[ob[c], ob[v]] @ np.minimum(HB[c], HB[v]))
        if nota is not None and tot >= nota * .999:
            break
        nota, melhor = min(tot, nota or tot), (pal, sh.copy(), pa.copy(), pb.copy())
    pal, sh, pa, pb = melhor
    er = sum(H[c] @ Ds[sh[c]][:, pal[q[c]]].min(1) for H, q in ((HA, pa), (HB, pb)) for c in usa)
    return pal, sh, pa, pb, (er / (HA + HB).sum()) ** .5

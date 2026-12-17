"""Mapa-mundi: da ROM e de uma foto da memoria de video (so para os desenhos) para as tabelas do jogo. Quem toca e src/mundo.c.
Guarda o resultado em out/mundo_0.pkl (a escolha das cores demora); python ferramentas/mundo.py refaz tudo e desenha out/mundo_cores.png."""
import pickle, sys
import numpy as np
from types import SimpleNamespace
from pathlib import Path
from PIL import Image
from rom import ROM, u16, fala, ponteiro, descomprime, tiles
from cores import CLARO, LAB_MD, LAB_SOMBRA, SOMBRA, escolhe, lab, palavra
from ppu import Quadro
from mundo_rom import Mundo, MUS

RAIZ = Path(__file__).resolve().parent.parent
REF = RAIZ.parent / "referencia/gabarito"
NADA_COR = 255
NO_FUNDO = 12.                                  # brilho medio do que fica atras das nuvens (0 a 31)
AGUA, EMENDA, SEMENTE, CUSTO = 3, 2, 10, 25             # o melhor de 96 tentativas
# tons vizinhos: ponto de partida da procura (cor do SNES -> vermelho, verde, azul de 0 a 7); o acerto final e do refina.py
MISTURA = {7: (2, 4, 1), 8: (1, 4, 1), 9: (2, 3, 2), 50: (6, 4, 3), 51: (5, 4, 2), 52: (5, 3, 3)}
VERDES = [(2, 4, 1), (2, 4, 2), (1, 3, 1)]       # grama na claridade normal: os 3 juntos dao a media da grama em sombra (senao aparece halo nas trilhas)
INICIO = (55, 35)                               # onde o jogador chega, em pedacos de 8
# Cada mapa: foto do SNES (referencia/gabarito, so para os desenhos e as cores da agua), onde o jogador chega e o que anda nele.
# 600 d.C. (15/12/2026): foto de out/snes_mapa600.py; chega de Vila1 Canyon em (55, 27) (saida da 112); musica 2 em todo o mapa (fila do SNES: 10 02) [CERTO];
# sem gaivotas, barcos nem a luz (nao aparecem na foto) [SUPOSICAO: conferir num passeio inteiro].
CONF = {0: dict(ref="mapa_entrada", inicio=INICIO, extras=1, musica=0), 1: dict(ref="mapa600_entrada", inicio=(55, 27), extras=0, musica=2, letreiro=0x7B, letreiro_ano=0x76,     # letreiro "?" (OAM do SNES: pecas 172 e 174, paleta 0) [CERTO]
           outros=[(47, 34), (47, 40), (50, 38), (46, 37), (35, 35), (35, 30), (35, 26), (25, 35), (31, 56), (31, 65)])}     # saidas das cenas para este mapa (rom.saidas): o castelo so se alcanca pela floresta
# animacoes usadas (numero do original): parado e andando para cima, baixo, esquerda, direita; parado ha muito tempo; gaivota; barco; luz; letreiro
ANIMA = [3, 0, 6, 9, 4, 5, 1, 2, 7, 8, 0xA, 0xB, 0xA2, 0x22, 0x4A, 0xA5, 0x75]
PALETA = {0x22: 5, 0x4A: 2, 0xA5: 3, 0x75: 0, 0x7B: 0, 0x76: 0}      # das cores do SNES; o resto e o Hero1, na 4


def espelhos(t):                                # t [..., 8, 8] -> as 4 posicoes
    return [t, t[..., ::-1], t[..., ::-1, :], t[..., ::-1, ::-1]]


def paletas_da_agua(ref="mapa_entrada"):
    """As cores que giram: 4 conjuntos de 256, um a cada 10 quadros."""
    from passeio import Passeio
    p = Passeio(ref); out, ant = [], None
    for _ in range(90):
        p.roda(1); c = p.cores()
        if ant and c != ant: out.append(np.array(c))
        ant = c
    assert (out[0] == out[4]).all() and len(out) >= 8
    return np.stack(out[:4])                    # [fase, 256] em 15 bits


def anim(n):
    """[(quadro, duracao)], posicao a que volta. Quadro = pedacos (x, y, tile, atributo). O 'inc/zera 38' vira sinal no quadro: qual pe."""
    a = 0x30000 | u16(0x3E000 + 2 * n); passos, pos, pe = [], {}, None
    while True:
        o = ROM[a]
        if o == 4:
            q, d = 0x30000 | u16(a + 1), ROM[a + 3]
            s8 = lambda v: v - 256 if v > 127 else v
            s = tuple((s8(ROM[q + 1 + 4 * i]), s8(ROM[q + 2 + 4 * i]), ROM[q + 3 + 4 * i], ROM[q + 4 + 4 * i]) for i in range(ROM[q]))
            pos[a] = len(passos); passos.append((s, d, pe)); a += 4
            if not d: return passos, len(passos) - 1
        elif o == 3:
            r = ROM[a + 1]; alvo = a + 2 + (r - 256 if r > 127 else r)
            k = min((b for b in pos if b >= alvo), default=None)
            return passos, pos[k]
        else:
            pe = 0 if o == 0 else 1; a += 2


def prepara(n=0):
    m, q = Mundo(n), Quadro((REF / (CONF[n]["ref"] + ".sta")).read_bytes())
    cg = paletas_da_agua(CONF[n]["ref"])
    rgb4 = np.stack([cg & 31, cg >> 5 & 31, cg >> 10 & 31], -1).astype(float)             # [fase, 256, 3]
    tl = q.tiles((q.reg[0x0B] & 15) << 12, 4)
    G = []
    for k in (0, 1):
        w = m.m12[m.camada[k]]; a = np.zeros((128, 192), int)
        for z in range(4): a[z >> 1::2, z & 1::2] = w[:, :, z]
        G.append(a)
    def px(a):
        c = tl[a & 0x3FF]; c = np.where((a & 0x4000)[..., None, None] > 0, c[..., ::-1], c); c = np.where((a & 0x8000)[..., None, None] > 0, c[..., ::-1, :], c)
        return np.where(c > 0, c + ((a >> 10 & 7) * 16)[..., None, None], 0)
    P, pr = [px(a) for a in G], [a >> 13 & 1 for a in G]
    tro = (pr[1] == 1) & (pr[0] == 0)                                       # o fundo passa na frente da outra camada
    A, B = [np.where(tro[..., None, None], x, y) for x, y in ((P[1], P[0]), (P[0], P[1]))]
    cobre = np.where(tro | (pr[0] == 1), 1, 0) | np.where((pr[0] == 1) & (pr[1] == 1), 2, 0)
    cobre &= np.where((A > 0).any((2, 3)), 3, 2) & np.where((B > 0).any((2, 3)), 3, 1)
    # o que o jogador pode ver
    visto = np.zeros((128, 192), bool)
    al = m.alcance(CONF[n]["inicio"])
    for p in CONF[n].get("outros", []): al |= m.alcance(p)
    for x, y in al:
        visto[np.ix_((y - 14 + np.arange(29)) % 128, (x - 16 + np.arange(33)) % 192)] = True
    print("pontos andaveis", len(al), "| celulas vistas", visto.sum(), "de", visto.size)
    # ---------------------------------------------------------------- personagens
    base, sel = (q.reg[1] & 7) << 13, (q.reg[1] >> 3 & 3) + 1 << 12
    ob = np.concatenate([q.tiles(base, 4)[:256], q.tiles(base + sel & 0x7FFF, 4)[:256]])
    def bloco(t, at):                                                       # 16x16 com as cores do SNES (128 + paleta * 16), 0 = transparente
        t |= (at & 1) << 8
        c = np.block([[ob[t], ob[t + 1]], [ob[t + 16], ob[t + 17]]]).astype(int)
        return np.where(c > 0, c + 128 + (at >> 1 & 7) * 16, 0)
    anims, pecas, nq = [], {}, {}
    # a ultima: o letreiro depois que o ano fica sabido (600 d.C.: "?" na chegada, historia 0C; "600 A.D." depois da Hero3 na 120, historia 12) [CERTO: OAM do SNES, 7B e 76]
    for a in (ANIMA + ANIMA[-1:] if CONF[n]["extras"] else ANIMA[:13] + [3, 3, 3] + [CONF[n]["letreiro"], CONF[n]["letreiro_ano"]]):      # sem gaivota, barco e luz: o lugar fica, para o C nao mudar
        passos, volta = anim(a); l = []
        for s, d, pe in passos:
            f = []
            for x, y, t, at in s:
                c = (t | (at & 1) << 8, PALETA.get(a, 4))
                pecas.setdefault(c, bloco(t, at & 1 | c[1] << 1))
                f.append((x, y, list(pecas).index(c), at >> 6))
            l.append((nq.setdefault(tuple(f), len(nq)), d, pe))
        anims.append((l, volta))
    # nuvens: cada uma vira um desenho quadriculado
    c3, _ = q.painel(2)
    # pontos alternados somam luz, e o SNES faz a media dos numeros: com a mesma cor, o quadriculado sairia mais claro que o original. Escurece para dar no mesmo
    for a in (17, 18, 19): rgb4[:, a + 236] = (2 * ((rgb4[0, a] + NO_FUNDO) / 2) ** 2.2 - NO_FUNDO ** 2.2) ** (1 / 2.2)
    assert not (np.isin(A, (253, 254, 255)) | np.isin(B, (253, 254, 255))).any(); c3 = np.where(c3 > 0, c3 + 236, 0)
    from tomada import dobra
    cel = (dobra(c3) > 0).any(-1); nuv, vis = [], np.zeros_like(cel)
    for y, x in zip(*np.nonzero(cel)):
        if vis[y, x]: continue
        pilha, g = [(y, x)], []; vis[y, x] = True
        while pilha:
            a, b = pilha.pop(); g.append((a, b))
            for i, j in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if 0 <= i < 32 and 0 <= j < 64 and cel[i, j] and not vis[i, j]: vis[i, j] = True; pilha.append((i, j))
        g = np.array(g); a, b = g.min(0), g.max(0) + 1
        nuv.append((int(b[0] and a[1]) * 8, int(a[0]) * 8, c3[a[0] * 8:b[0] * 8, a[1] * 8:b[1] * 8]))
    sombra = not CONF[n]["extras"]
    if sombra:      # parte 12: 600 d.C.: a camada 3 e uma sombra do tamanho da tela (45% coberto); vira sprites de sombra (cor 15 da paleta 3; a 14 clareia) em blocos de 32x32,
        # com o desenho por celula de 8x8 (coberta = mais da metade dos pontos) em quadriculado, como as nuvens de 1000. Ate 15 formas (o tile da Nuvem e u8) [SUPOSICAO: o jeito]
        from collections import Counter
        cob = (c3 > 0).reshape(32, 8, 64, 8).mean((1, 3)) > .5
        blocos = [(bx * 32, by * 32, cob[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4]) for by in range(8) for bx in range(16) if cob[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4].any()]
        top = [np.frombuffer(k, bool).reshape(4, 4) for k, _ in Counter(mk.tobytes() for _, _, mk in blocos).most_common(15)]
        xq = np.indices((32, 32)).sum(0) % 2 > 0; nuv = []
        for x, y, mk in blocos:
            m2 = min(top, key=lambda t: int((t != mk).sum()))
            if m2.sum() >= 5: nuv.append((x, y, np.where(np.kron(m2, np.ones((8, 8), bool)) & xq, 15, 0).astype(np.uint8)))
        print("sombra de 600:", len(blocos), "blocos,", len(nuv), "usados,", len(top), "formas")
    print("nuvens", [(x, y, c.shape) for x, y, c in nuv])
    return SimpleNamespace(n=n, m=m, A=A, B=B, cobre=cobre, visto=visto, rgb4=rgb4, anims=anims, pecas=list(pecas.values()), quadros=list(nq), nuv=nuv, al=al, sombra=sombra)


def escolhe_cores(d):
    from fita import reparte
    n = 256
    L4 = lab(d.rgb4 / 31)                                                   # [fase, cor, 3]
    dn, ds = [((L4[:, :, None] - M[None, None]) ** 2).sum(-1) for M in (LAB_MD, LAB_SOMBRA)]
    muda = np.nonzero((d.rgb4 != d.rgb4[:1]).any((0, 2)))[0]
    cand = np.hstack([np.arange(512)[None].repeat(4, 0), dn[:, muda].argmin(2), ds[:, muda].argmin(2)])     # cores paradas e as que giram
    cand = np.hstack([cand[:, :512], np.unique(cand[:, 512:], axis=1)])
    C = SimpleNamespace(Dn=sum(dn[f][:, cand[f]] for f in range(4)) / 4, Ds=sum(ds[f][:, cand[f]] for f in range(4)) / 4, L=L4[0], cand=cand)
    MIST = MISTURA if d.n == 0 else {}                                       # acertos do mapa de 1000 d.C.
    for k, (r, g, b) in MIST.items(): C.Dn[k, r + 8 * g + 64 * b] = CUSTO
    # pares de celulas (frente, fundo)
    v = d.visto
    pares, inv, ct = np.unique(np.concatenate([d.A.reshape(-1, 64), d.B.reshape(-1, 64)], 1).astype(np.uint8), axis=0, return_inverse=True, return_counts=True)
    inv = inv.reshape(-1); ct = np.bincount(inv, weights=v.ravel(), minlength=len(pares)); usa = ct > 0
    a, b = pares[:, :64], pares[:, 64:]
    H = lambda x, m: np.stack([np.bincount(l[k], minlength=n) for l, k in zip(x, m)]).astype(float)
    ha, hb = H(a, a > 0), H(b, (a == 0))                                     # fundo tapado nao conta; cor 0 = cor de fundo
    p = np.sqrt(ct + .01)[:, None]; HA, HB = ha * p, hb * p
    raro = np.maximum(1, (HA + HB).sum(0)) ** -.12
    raro[36:44] *= AGUA                                                     # senao a agua fica lisa e nao se ve ela mexer
    HA, HB = HA * raro, HB * raro
    # paleta dos personagens, com os brancos das letras e o preto da sombra delas
    g = np.zeros(n)
    for k, x in enumerate(d.pecas): g += (3 if k < 10 else 1) * np.bincount(x[x > 0], minlength=n)
    g = g ** .8
    gv = g + sum(np.bincount(z[z > 0] - 236, minlength=n) * .01 for k, x, z in (d.nuv if not getattr(d, 'sombra', 0) else []))       # com as cores cruas das nuvens: so para o terreno sair sempre igual
    for k, x, z in (d.nuv if not getattr(d, 'sombra', 0) else []): g += np.bincount(z[z > 0], minlength=n) * .01
    branco, preto = 6 + 8 * 6 + 64 * 6, 0                                    # o das letras nao e o mais claro
    gente = [branco, preto] + escolhe(g, C.Dn[:, :512], 11, (branco, preto))
    gente_fim, gente = gente, [branco, preto] + escolhe(gv, C.Dn[:, :512], 11, (branco, preto))
    res = reparte(HA[usa], HB[usa], C, [gente], [15, 15, 15], "par", 10, SEMENTE)
    pal, sh, pa, pb, erro = res
    print("erro", (erro / (HA + HB).sum()) ** .5)
    # celula encostada com a mesma cor em tons diferentes aparece como emenda: escolhe de novo olhando as vizinhas
    D = [C.Dn, C.Ds]; P = len(pal); idx = np.full(len(pares), -1); idx[usa] = np.arange(usa.sum())
    cel = idx[inv].reshape(128, 192); HA, HB, ha, hb = HA[usa], HB[usa], ha[usa], hb[usa]
    viz = {}
    for k, (u, w) in enumerate(((cel, np.roll(cel, -1, 1)), (cel, np.roll(cel, -1, 0)))):
        for x, y in zip(u.ravel(), w.ravel()):
            if x >= 0 and y >= 0 and x != y: viz[min(x, y), max(x, y)] = viz.get((min(x, y), max(x, y)), 0) + 1
    V = [[] for _ in range(len(HA))]
    for (x, y), c in viz.items(): V[x].append((y, c ** .5)); V[y].append((x, c ** .5))
    tons = [LAB_MD[C.cand[0]], LAB_SOMBRA[C.cand[0]]]
    melhor = None
    acabou = False
    for volta in range(6):
        if acabou: continue
        if volta:
            T = np.concatenate(D); livres = []
            for k in range(3):
                h = np.concatenate([HA[(sh == z) & (pa == k)].sum(0) + HB[(sh == z) & (pb == k)].sum(0) for z in (0, 1)])
                livres.append(escolhe(h, T, 15) or [0])
            pal = livres + [gente]
        M = np.stack([tons[s][np.array(x)[D[s][:, x].argmin(1)]] for s in (0, 1) for x in pal])
        for k, (r, g, b) in MIST.items():
            for o in range(P):
                if pal[o][D[0][k, pal[o]].argmin()] == r + 8 * g + 64 * b: M[o, k] = C.L[k]
        dif = ((M[:, None] - M[None]) ** 2).sum(-1)                          # [opcao, opcao, cor]
        EA, EB = [np.stack([h @ D[s][:, x].min(1) for s in (0, 1) for x in pal]) for h in (HA, HB)]
        oa, ob = sh * P + pa, sh * P + pb
        esc = (HA.sum(1) + HB.sum(1)) / np.maximum(1, (ha + hb).sum(1))      # poe as vizinhas na mesma escala do resto
        soma = ha + hb
        for _ in range(8):
            mu = 0
            for c in range(len(HA)):
                ca, cb = EA[:, c].copy(), EB[:, c].copy()
                for w, f in V[c]:
                    z = EMENDA * esc[c]
                    for h, k in ((ha, ca), (hb, cb)):
                        for h2, o in ((ha, oa), (hb, ob)):
                            mi = np.minimum(h[c], h2[w])
                            if mi.any(): k += z * (dif[:, o[w]] @ mi)
                ca, cb = ca.reshape(2, P), cb.reshape(2, P); s = int((ca.min(1) + cb.min(1)).argmin())
                na, nb = s * P + int(ca[s].argmin()), s * P + int(cb[s].argmin()); mu += (na != oa[c]) + (nb != ob[c]); oa[c], ob[c] = na, nb
            if mu < len(HA) // 100: break
        sh, pa, pb = oa // P, oa % P, ob % P
        tot = EA[oa, np.arange(len(HA))].sum() + EB[ob, np.arange(len(HA))].sum()
        print(" volta", volta, "erro %.2f" % (tot / (HA + HB).sum()) ** .5, "sombra %d%%" % (sh.mean() * 100))
        if melhor and tot > melhor[0] * .998: acabou = True; continue
        melhor = tot, pal, sh.copy(), pa.copy(), pb.copy()
    _, pal, sh, pa, pb = melhor
    # acabamento, o mesmo para todo cenario (refina.py); a claridade conta um pouco mais que a cor
    from refina import refina
    LU = np.array([1.5, 1, 1]); dn, ds = [sum((((L4[f] * LU)[:, None] - (M * LU)[cand[f]][None]) ** 2).sum(-1) for f in range(4)) / 4 for M in (LAB_MD, LAB_SOMBRA)]
    pal = [list(x) for x in pal[:3]] + [list(gente_fim)]; q = pal[2]
    u = np.bincount(dn[:, q].argmin(1), weights=ha[pa == 2].sum(0) + hb[pb == 2].sum(0), minlength=15); fixas = []
    for r, g, b in (VERDES if d.n == 0 else []):                             # entram no lugar das cores menos usadas
        v = r + 8 * g + 64 * b; j = q.index(v) if v in q else int(u.argmin()); q[j] = v; u[j] = 1e9; fixas.append(j)
    # o roxo das tendas da Feira e raro no mapa: a procura o trocaria por outra cor
    livres = [[j for j, c in enumerate(pal[p]) if c < 512 and (p != 2 or j not in fixas) and (p, c) != (1, 5 + 8 * 1 + 64 * 4)] for p in range(3)] + [[]]
    par = pares[usa]
    pal, d.lut, sh, pa, pb = refina(ha, hb, ct[usa] ** .6, pal, sh, pa, pb, [x * raro[:, None] for x in (dn, ds)], [t * LU for t in tons], C.L * LU, viz, livres, (par[:, :64], par[:, 64:]), 3, 4, 1)
    d.C, d.pal, d.sh, d.pa, d.pb, d.cel, d.inv = C, [list(x) for x in pal], sh, pa, pb, cel, inv
    d.par = pares[usa]
    return d


def monta(d):
    """Pecas e mapas do Mega Drive."""
    C, D = d.C, [d.C.Dn, d.C.Ds]
    cob = np.zeros(len(d.par), int); np.bitwise_or.at(cob, d.cel[d.cel >= 0], d.cobre[d.cel >= 0])
    # na sombra, celula que cobre o jogador vira sprite: a cor 14 nao pode aparecer nela (sprite com a cor 14 ignora a sombra)
    for p in range(3):
        u = np.zeros(15)
        for X, q, b in ((d.par[:, :64], d.pa, 1), (d.par[:, 64:], d.pb, 2)):
            for x in X[(d.sh == 1) & (cob & b > 0) & (q == p)]: u += np.bincount(d.lut[1, p][x[x > 0]], minlength=15)
        d.pal[p] += [0] * (15 - len(d.pal[p])); k = int(u.argmin()); d.pal[p][13], d.pal[p][k] = d.pal[p][k], d.pal[p][13]
        z = d.lut[:, p].copy(); d.lut[:, p][z == k] = 13; d.lut[:, p][z == 13] = k
        print("paleta", p, "cor 14 em celula que cobre:", int(u.min()))
    lut = 1 + d.lut
    ban, tl = {bytes(64): (0, 0)}, [np.zeros((8, 8), np.uint8)]
    def peca(x):
        x = x.astype(np.uint8)
        if x.tobytes() not in ban:
            for e, z in enumerate(espelhos(x)): ban.setdefault(z.tobytes(), (len(tl), e))
            tl.append(x)
        return ban[x.tobytes()]
    W = np.zeros((2, len(d.par)), int)
    for i in range(len(d.par)):
        s = d.sh[i]; a, b = d.par[i, :64].reshape(8, 8), d.par[i, 64:].reshape(8, 8)
        xa = np.where(a > 0, lut[s][d.pa[i]][a], 0); xb = lut[s][d.pb[i]][b]
        if (a > 0).all(): xb = xb * 0                                        # tapado por inteiro
        for k, (x, p) in enumerate(((xa, d.pa[i]), (xb, d.pb[i]))):
            t, e = peca(x); W[k, i] = t | e << 11 | p << 13 | (1 - s) << 15
            if not t: W[k, i] = 0
        if not (W[:, i] & 0x8000).any() and not s: W[1, i] |= 0x8000
    d.mapa = np.where(d.cel[None] >= 0, W[:, d.cel], 0); d.tiles = np.stack(tl)
    d.paletas = np.array([[0 if j == 0 or j > len(x) else palavra(int(C.cand[f, x[j - 1]])) for x in d.pal for j in range(16)] for f in range(4)])
    lg = 1 + D[0][:, d.pal[3]].argmin(1)
    d.pecas_md = [np.where(x > 0, lg[x], 0).astype(np.uint8) for x in d.pecas]
    x2 = np.indices((64, 512)).sum(0) % 2 > 0
    d.nuv_md = []
    for x, y, c in d.nuv:
        if getattr(d, 'sombra', 0): d.nuv_md.append((x, y, c)); continue      # 600: ja na cor 15 (sombra)
        d.nuv_md.append((x, y, np.where((c > 0) & x2[:c.shape[0], :c.shape[1]], lg[c], 0).astype(np.uint8)))
    print("tiles do terreno", len(tl))
    return d


def imagem(d, fase=0):
    t = np.zeros((4, 16, 2, 3)); sp = lambda w: np.stack([w >> 1 & 7, w >> 5 & 7, w >> 9 & 7], -1)
    k = (d.paletas[fase].reshape(4, 16, 1) >> np.array([1, 5, 9]) & 7) @ np.array([1, 8, 64]); cor = np.stack([CLARO[k], SOMBRA[k]])
    def plano(w):
        x = d.tiles[w & 0x7FF]; h, v = (w >> 11 & 1)[..., None, None] > 0, (w >> 12 & 1)[..., None, None] > 0
        x = np.where(h, x[..., ::-1], x); x = np.where(v, x[..., ::-1, :], x); return x, np.broadcast_to((w >> 13 & 3)[..., None, None], x.shape)
    (a, pa), (b, pb) = plano(d.mapa[0]), plano(d.mapa[1])
    s = np.broadcast_to((((d.mapa[0] | d.mapa[1]) >> 15) == 0)[..., None, None], a.shape).astype(int)
    x, p = np.where(a > 0, a, b), np.where(a > 0, pa, pb)
    return cor[s, p, x].transpose(0, 2, 1, 3, 4).reshape(1024, 1536, 3)


def original(d, fase=0):
    f = np.where(d.A > 0, d.A, d.B); return (d.rgb4[fase][f] / 31).transpose(0, 2, 1, 3, 4).reshape(1024, 1536, 3)


def pega(refaz=False, n=0):
    arq = RAIZ / f"out/mundo_{n}.pkl"
    if arq.exists() and not refaz: return pickle.loads(arq.read_bytes())
    d = monta(escolhe_cores(prepara(n))); arq.write_bytes(pickle.dumps(d)); return d


def exporta(vetor, poe, cab, bancos, longos, codificar, primeiro):
    """Tabelas dos mapas-mundi, cada um nos seus bancos. primeiro: tile da memoria de video onde o terreno comeca."""
    cab.append("""typedef struct {u8 x, y, nome, dir, desvio, px, py; u16 cena;} Entrada;
typedef struct {u8 n; struct {s8 x, y; u8 peca, vira;} p[4];} QuadroMapa;
typedef struct {u8 quadro, dura, pe;} PassoMapa;
typedef struct {const PassoMapa *passos; u8 n, volta;} AnimaMapa;
typedef struct {u16 x; u8 y, tile, larg, alt;} Nuvem;""")
    defs = []
    for n in CONF: defs.append(exporta_um(n, vetor, poe, cab, bancos, longos, codificar, primeiro))
    poe("const u8 sorteio[256]={" + ",".join(map(str, ROM[0xFE00:0xFF00])) + "};", 256); cab.append("extern const u8 sorteio[256];")     # na parte fixa: o comando 7F roda em qualquer cena, com qualquer banco ligado
    cab.append("""typedef struct {const u32 *tiles; const u16 *mapa; const u8 *chao; const u16 *pal; const Entrada *entradas; const u8 *const *nomes; const u32 *pecas;
    const QuadroMapa *quadros; const AnimaMapa *animas; const u32 *nuvens; const Nuvem *nuvem; const s32 (*voo)[2];
    u16 n_entradas, n_tiles, n_pecas, n_nuvens, n_tiles_nuvem; u8 bancos[4], extras, musica;} MundoDef;
extern const MundoDef mundos[%d];
#define N_MUNDOS %d""" % (len(defs), len(defs)))
    poe("const MundoDef mundos[]={" + ",".join(defs) + "};")
    bancos.atual = 0


def exporta_um(n, vetor, poe, cab, bancos, longos, codificar, primeiro):
    d = pega(n=n); m = d.m; P = f"mundo{n}_"
    bancos.cena = set(); bancos.atual = b = bancos.escolhe(220000); B = f" BANCO({b})"
    vetor("u32", P + "tiles", longos(d.tiles), "0x{:X}")
    w = np.where(d.mapa & 0x7FF, d.mapa + primeiro, d.mapa & 0x8000)        # tile 0 = vazio
    vetor("u16", P + "mapa", w.reshape(-1), "0x{:X}")
    # chao: 1 = nao anda, 2 = entrada, 4 = a frente cobre o jogador, 8 = o fundo cobre, bits 4 e 5 = zona da musica
    z = np.frombuffer(descomprime(ponteiro(MUS, m.ficha[19])), np.uint8).reshape(64, 48)
    z = np.stack([z >> 4, z & 15], -1).reshape(64, 96)
    chao = (m.chao & 3 > 0) * 1 | (m.chao & 4 > 0) * 2 | d.cobre << 2 | np.kron(np.minimum(z, 3), np.ones((2, 2), int)) << 4
    vetor("u8", P + "chao", chao.reshape(-1))
    vetor("u16", P + "pal", d.paletas.reshape(-1), "0x{:X}")
    sai = [(s[0] & 127, s[1] & 63, s[2], s[4] >> 1 & 3, s[4] >> 3, s[5], s[6], s[3] | (s[4] & 1) << 8) for s in m.saidas if s[0] & 128]
    poe(f"const Entrada {P}entradas[]{B}={{" + ",".join("{%s}" % ",".join(map(str, s)) for s in sai) + "};", 10 * len(sai))
    nomes = sorted({s[2] for s in sai})
    for k in nomes: vetor("u8", f"{P}nome_{k}", codificar(fala(0x6F400, k)))
    poe(f"const u8 *const {P}nomes[]{B}={{" + ",".join(f"{P}nome_{k}" if k in nomes else "0" for k in range(max(nomes) + 1)) + "};", 4 * max(nomes) + 4)
    col = lambda a: a.reshape(a.shape[0] // 8, 8, -1, 8).transpose(2, 0, 1, 3).reshape(-1, 8, 8)
    vetor("u32", P + "pecas", longos(np.concatenate([col(x) for x in d.pecas_md])), "0x{:X}")
    poe(f"const QuadroMapa {P}quadros[]{B}={{" + ",".join("{%d,{%s}}" % (len(q), ",".join("{%d,%d,%d,%d}" % p for p in q)) for q in d.quadros) + "};", 18 * len(d.quadros))
    for k, (l, volta) in enumerate(d.anims):
        poe(f"static const PassoMapa {P}passos_{k}[]{B}={{" + ",".join("{%d,%d,%d}" % (q, t, 2 if pe is None else pe) for q, t, pe in l) + "};", 3 * len(l) + 1)
    poe(f"const AnimaMapa {P}animas[]{B}={{" + ",".join("{%spassos_%d,%d,%d}" % (P, k, len(l), v) for k, (l, v) in enumerate(d.anims)) + "};", 6 * len(d.anims))
    form, nuv, t = {}, [], []
    for x, y, c in d.nuv_md:
        k = c.tobytes()
        if k not in form:
            form[k] = sum(len(a) for a in t); t += [col(c[:, a:a + 32]) for a in range(0, c.shape[1], 32)]
        nuv.append((x, y, form[k], c.shape[1] // 8, c.shape[0] // 8))
    vetor("u32", P + "nuvens", longos(np.concatenate(t)) if t else [0], "0x{:X}")
    poe(f"const Nuvem {P}nuvem[]{B}={{" + ",".join("{%d,%d,%d,%d,%d}" % n for n in nuv) + "};", 8 * len(nuv))
    v = np.frombuffer(ROM[0x6F640:0x6F640 + 128], "<i2").reshape(16, 4).astype(int); v = [((h << 16) + (l & 0xFFFF), (h2 << 16) + (l2 & 0xFFFF)) for l, h, l2, h2 in v]
    poe(f"const s32 {P}voo[16][2]{B}={{" + ",".join("{%d,%d}" % x for x in v) + "};", 128)
    vb = ",".join(str(next((x for x in bancos.cena if x % 4 == v), 0)) for v in range(4)); c = CONF[n]
    cab.append(f"extern const Entrada {P}entradas[]; extern const u8 *const {P}nomes[]; extern const QuadroMapa {P}quadros[]; extern const AnimaMapa {P}animas[]; extern const Nuvem {P}nuvem[]; extern const s32 {P}voo[16][2];")
    bancos.atual = 0
    print("mapa-mundi", n, ": tiles", len(d.tiles), "+", 4 * len(d.pecas), "+", sum(len(a) for a in t), "| nomes", len(nomes), "| entradas", len(sai))
    return (f"{{{P}tiles,{P}mapa,{P}chao,{P}pal,{P}entradas,{P}nomes,{P}pecas,{P}quadros,{P}animas,{P}nuvens,{P}nuvem,{P}voo,"
            f"{len(sai)},{len(d.tiles)},{len(d.pecas)},{len(nuv)},{sum(len(a) for a in t)},{{{vb}}},{c['extras']},{c['musica']}}}")


if __name__ == "__main__":
    d = pega(True)
    g = lambda x: Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8))
    g(imagem(d)).save(RAIZ / "out/mundo_md.png"); o, n = original(d), imagem(d)
    p3 = np.array([[w >> 1 & 7, w >> 5 & 7, w >> 9 & 7] for w in d.paletas[0][48:]]) @ [1, 8, 64]
    f = lambda t: np.hstack([np.where(x[..., None] > 0, (d.rgb4[0][x] / 31 if t else CLARO[p3[y]]), .4) for x, y in zip(d.pecas, d.pecas_md)])
    g(np.kron(np.vstack([f(1), f(0)]), np.ones((4, 4, 1)))).save(RAIZ / "out/mundo_gente.png")
    g(np.hstack([o[140:540, 200:712], n[140:540, 200:712]])).save(RAIZ / "out/mundo_cores.png")
    g(np.hstack([o[560:960, 200:712], n[560:960, 200:712]])).save(RAIZ / "out/mundo_cores2.png")
    z = lambda a, b, c, e: np.hstack([np.kron(v[b:b + 112, a:a + 128], np.ones((c, c, 1))) for v in (o, n)])
    g(np.vstack([z(330, 280, 4, 0), z(440, 250, 4, 0), z(300, 620, 4, 0)])).save(RAIZ / "out/mundo_zoom.png")
    print("posicoes que giram", [(k // 16, k % 16) for k in range(64) if len(set(d.paletas[:, k])) > 1])
    print("pecas de sprite", len(d.pecas), "quadros", len(d.quadros), [len(a[0]) for a in d.anims])

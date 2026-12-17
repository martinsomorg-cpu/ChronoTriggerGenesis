"""Cenario com rolagem (Feira e parecidos): as duas camadas da cena, com a luz ou sombra da camada 3 ja somada, viram pecas e cores do Mega Drive.
A regra da mistura vem do cabecalho do mapa: byte 4 = camadas na tela (nibble baixo) e na mistura (alto); byte 5 = conta (bit 6: media, bit 7: subtrai, bits 0 e 1: em quais camadas)."""
import numpy as np
from types import SimpleNamespace
from rom import CENAS, DESCRITORES, GRAFICOS, ROM, Cena, descomprime, ponteiro, tiles


def animacoes(ts):
    """Desenhos do cenario que se mexem: [(primeiro desenho, (tempos), [4 quadros de 4 desenhos])]. Tabela em FDF290; os quadros vem dos pacotes 7 e 8 do conjunto."""
    w = lambda a: ROM[a] | ROM[a + 1] << 8
    p, desc, out, mem = 0x3DF310 + w(0x3DF290 + 2 * ts), ROM[DESCRITORES + ts * 8:][:8], [], bytearray(0x2080)
    for b, k in ((0, desc[6]), (0x1000, desc[7])):
        if k != 255: d = descomprime(ponteiro(GRAFICOS, k))[:0x2000 - b]; mem[b:b + len(d)] = d
    while not ROM[p] & 0x80:
        m = ROM[p] if ROM[p] in (2, 4) else 8
        q = [tiles(bytes(mem[w(p + 3 + m + 2 * i) - 0x6000:][:128]), 4) for i in range(m)]; t = [512 // (v * 4) * 2 for v in ROM[p + 3:p + 3 + m]]
        out.append(((w(p + 1) - 0x1000) // 16, tuple(t), q)); p += 3 + 3 * m
    return out


def composta(z, troca=()):
    """RGB de 5 bits de cada ponto das camadas 1 e 2 (-1 = transparente) e a prioridade de cada ponto. troca: copias de blocos (x0, y0, x1, y1, xd, yd, camadas) feitas pelo roteiro."""
    h, w = z.prop.shape[0] * 16, z.prop.shape[1] * 16; out = []
    estica = lambda m: np.tile(m, (-(-h // m.shape[0]), -(-w // m.shape[1])))[:h, :w]
    cam = [[estica(m).copy() for m in z.pixels(k)] for k in range(len(z.camada))]
    for x0, y0, x1, y1, xd, yd, quais in troca:
        for k, par in enumerate(cam):
            if quais >> k & 1:
                for m in par: m[yd * 16:(yd + y1 - y0 + 1) * 16, xd * 16:(xd + x1 - x0 + 1) * 16] = m[y0 * 16:(y1 + 1) * 16, x0 * 16:(x1 + 1) * 16].copy()
    telas, conta = z.cabecalho[4], z.cabecalho[5]
    # duas formas de somar a camada 3: ela embaixo (sub) e a conta na camada 1 ou 2 (Feira); ou ela em cima (main) com a conta nela e a camada 1 ou 2 embaixo:
    # os raios das janelas da 198, 200, 129 e 130 (cabecalho BF 04 e B4 24) [CERTO: cabecalho da ROM; a luz aparece no SNES]
    l3 = cam[2][0] if len(cam) > 2 and (telas >> 4 & 4 or telas & 4 and conta & 4) else None
    for k in (0, 1):
        px, pr = cam[k]; c = z.cor[px].astype(int)
        if l3 is not None and (telas >> 4 & 4 and conta >> k & 1 or telas & 4 and conta & 4 and telas >> 4 >> k & 1):
            s = z.cor[l3]; m = np.clip(c - s if conta & 128 else c + s, 0, 62) >> (1 if conta & 64 else 0)
            c = np.where((l3 > 0)[..., None], np.minimum(31, m), c)
        out += [np.where((px > 0)[..., None], c, -1), pr]
    return out


def celulas(n, trocas=((),), linhas=None, baus=()):
    """Pares (frente, fundo) de celulas 8x8 em numeros de cor (0 = transparente), em 4 quadros de animacao. trocas: um mapa inteiro para cada estado do cenario.
    so a parte por onde a camera passa (limites no fim do cabecalho da cena). baus: blocos (x, y) dos baus; com eles vem um estado a mais, no fim, com
    todos abertos (bloco FE -> FF na camada 1, como o SNES faz em C0:16F0), de onde o converter tira so as celulas dos baus."""
    z, h14 = Cena(n), ROM[CENAS + n * 14:][:14]; esq, dire, topo, fim = h14[10], h14[12], h14[11], h14[13]
    an = animacoes(h14[1]); tempos = sorted({t for _, t, _ in an}); base, A, B, F, K = z.t12.copy(), [], [], [], []
    junta = lambda c: np.where(c[..., 0] < 0, 0, 1 + (c[..., 0] | c[..., 1] << 5 | c[..., 2] << 10)).astype(np.int32)
    l0, l1, w = topo * 2, min((fim + 1) * 2, z.prop.shape[0] * 2), z.prop.shape[1] * 2
    corta = lambda m: m[l0 * 8:l1 * 8].reshape(l1 - l0, 8, w, 8).transpose(0, 2, 1, 3).reshape((l1 - l0) * w, 64)
    cam0 = z.camada[0]
    for tro in tuple(trocas) + ((("baus",),) if baus else ()):
        a4, b4 = [], []
        if tro == ("baus",):
            z.camada[0] = cam0.copy(); tro = trocas[0]
            for x, y in baus: z.camada[0][y, x] += 1
        for q in range(4):
            z.t12 = base.copy()
            for t, _, f in an: z.t12[t - 256:t - 252] = f[q % len(f)]
            ca, pa, cb, pb = composta(z, tro); a, b, pa, pb = [corta(x) for x in (junta(ca), junta(cb), pa, pb)]; pa, pb = pa[:, 0], pb[:, 0]
            troca = (pb == 1) & (pa == 0); a, b = np.where(troca[:, None], b, a), np.where(troca[:, None], a, b)  # no SNES esse fundo passa na frente da outra camada
            f = np.where(troca | (pa == 1), 1, 0) | np.where((pa == 1) & (pb == 1), 2, 0)
            a4.append(a), b4.append(np.where((a > 0) & ~((f & 2) > 0)[:, None], 0, b))                           # o que a frente tapa nao conta
        a, b = np.stack(a4, 1), np.stack(b4, 1); f &= np.where((a > 0).any((1, 2)), 3, 2) & np.where((b > 0).any((1, 2)), 3, 1)
        z.t12 = base; ch = [np.tile(z.celulas(k) & 0x3FF, (4, 4))[:z.prop.shape[0] * 2, :w][l0:l1].reshape(-1) for k in (0, 1)]; k = np.zeros(len(f), int)
        for t, te, _ in an:
            for c in ch: k = np.where((c >= t) & (c < t + 4), 1 + tempos.index(te), k)
        A.append(a), B.append(b), F.append(f), K.append(np.where((a != a[:, :1]).any((1, 2)) | (b != b[:, :1]).any((1, 2)), k, 0))
    z.camada[0] = cam0
    a, b, f, k = [np.concatenate(x) for x in (A, B, F, K)]
    ne = len(trocas) + (1 if baus else 0)
    return SimpleNamespace(n=n, z=z, h=(l1 - l0) * ne, w=w, alt=l1 - l0, estados=ne, topo=l0, a=a, b=b, f=f, k=k, tempos=tempos, limites=(esq, dire, topo, fim), baus=tuple(baus))


def converte(cs, gente, hero1, sementes=12, MEDIA=3., EMENDA=4., TEXTURA=1., AREA=.7, CROMA=1.5, seed=1):
    """Uma ou mais cenas com as mesmas cores -> paletas (2 livres + gente + hero1), pecas e mapas. gente e hero1: indices de cor do Mega Drive."""
    from cores import LAB_MD, LAB_SOMBRA, lab
    from fita import reparte
    from refina import refina
    junto = np.concatenate([np.concatenate([c.a, c.b], 2).reshape(len(c.a), 512) for c in cs]); u, cod = np.unique(junto, return_inverse=True); cod = cod.reshape(junto.shape).astype(np.int32)
    if u[0] != 0: u, cod = np.concatenate([[0], u]), cod + 1
    cod = np.hstack([cod, np.concatenate([c.k for c in cs])[:, None].astype(np.int32)])
    v = u - 1; rgb = np.stack([v & 31, v >> 5 & 31, v >> 10 & 31], -1); rgb[0] = 0; L = lab(rgb / 31)
    LU = np.array([1.5, CROMA, CROMA]); dn, ds = [(((L * LU)[:, None] - (M * LU)[None]) ** 2).sum(-1) for M in (LAB_MD, LAB_SOMBRA)]
    par, inv, ct = np.unique(cod, axis=0, return_inverse=True, return_counts=True); inv = inv.reshape(-1); m = len(u); quadro = par[:, 512]; par = par[:, :512].reshape(-1, 4, 128)
    cheia = (par > 0).any((1, 2)); ct = np.where(cheia, ct, 0)
    H = lambda x: np.stack([np.bincount(l[l > 0], minlength=m) for l in x.reshape(len(x), -1)]) / 4.; ha, hb = H(par[:, :, :64]), H(par[:, :, 64:])
    p = ((ct + .01) ** AREA)[:, None]; HA, HB = ha * p, hb * p; raro = np.maximum(1, (HA + HB).sum(0)) ** -.12; usa = cheia
    C = SimpleNamespace(Dn=dn, Ds=ds, L=L, cand=np.arange(512)[None].repeat(4, 0))
    pal, sh, pa, pb, erro = reparte((HA * raro)[usa], (HB * raro)[usa], C, [list(gente), list(hero1)], [15, 15], "par", sementes, seed)
    idx = np.full(len(par), -1); idx[usa] = np.arange(usa.sum()); viz, o = {}, 0
    for c in cs:
        g = idx[inv[o:o + c.h * c.w]].reshape(c.h, c.w); c.cel = g; o += c.h * c.w
        for x, y in ((g[:, :-1], g[:, 1:]), (g[:-1], g[1:])):
            for i, j in zip(x.ravel(), y.ravel()):
                if i >= 0 and j >= 0 and i != j: viz[min(i, j), max(i, j)] = viz.get((min(i, j), max(i, j)), 0) + 1
    pr = par[usa]; pal = [list(map(int, x)) for x in pal]
    pal, lut, sh, pa, pb = refina(ha[usa], hb[usa], ct[usa] ** AREA, pal, sh, pa, pb, [x * raro[:, None] for x in (dn, ds)], [t * LU for t in (LAB_MD, LAB_SOMBRA)], L * LU, viz,
                                  [list(range(len(pal[0]))), list(range(len(pal[1]))), [], []], (pr[:, 0, :64], pr[:, 0, 64:]), MEDIA, EMENDA, TEXTURA, conta=False)
    return monta(cs, pr, quadro[usa], pal, lut, sh, pa, pb, rgb)


def monta(cs, pr, anda, pal, lut, sh, pa, pb, rgb):
    """Pecas (as que se mexem por ultimo, 4 quadros cada), mapa e, por cena, o lugar de cada peca na memoria de video."""
    cob = np.zeros(len(pr), int)
    for c in cs: np.bitwise_or.at(cob, c.cel[c.cel >= 0], c.f.reshape(c.h, c.w)[c.cel >= 0])
    for p in range(2):                          # a cor 14 de um sprite ignora a sombra: fica com a menos usada nas celulas que cobrem gente
        x = np.zeros(15)
        for X, q, b in ((pr[:, :, :64], pa, 1), (pr[:, :, 64:], pb, 2)):
            for l in X[(sh == 1) & (cob & b > 0) & (q == p)]: x += np.bincount(lut[1, p][l[l > 0]], minlength=15)
        pal[p] += [0] * (15 - len(pal[p])); k = int(x.argmin()); pal[p][13], pal[p][k] = pal[p][k], pal[p][13]
        t = lut[:, p].copy(); lut[:, p][t == k] = 13; lut[:, p][t == 13] = k
    ban, tl, W = {(bytes(256), 0): (0, 0)}, [(np.zeros((4, 8, 8), np.uint8), 0)], np.zeros((2, len(pr)), int)
    for i in range(len(pr)):
        for k, (x, p) in enumerate(((pr[i, :, :64], pa[i]), (pr[i, :, 64:], pb[i]))):
            x = np.where(x > 0, 1 + lut[sh[i], p][x], 0).astype(np.uint8).reshape(4, 8, 8); an = int(anda[i]) if (x != x[:1]).any() else 0
            if (x.tobytes(), an) not in ban:
                for e, y in enumerate((x, x[:, :, ::-1], x[:, ::-1], x[:, ::-1, ::-1])): ban.setdefault((y.tobytes(), an), (len(tl), e))
                tl.append((x, an))
            t, e = ban[x.tobytes(), an]; W[k, i] = (t | e << 11 | int(p) << 13 if t else 0) | int(1 - sh[i]) << 15
    ordem = sorted(range(len(tl)), key=lambda i: tl[i][1]); novo = np.argsort(ordem); W = W & ~0x7FF | novo[W & 0x7FF]; tl = [tl[i] for i in ordem]
    d = SimpleNamespace(cs=cs, pal=pal, tiles=np.stack([x for x, _ in tl]), anda=np.array([a for _, a in tl]), rgb=rgb, pr=pr, sh=sh)
    assert len(tl) < 2048, len(tl)
    for c in cs:
        c.mapa = np.where(c.cel[None] >= 0, W[:, c.cel], 0); c.frente = np.where(c.cel >= 0, c.f.reshape(c.h, c.w), 0); lugares(d, c)
    return d


JL, JA = 33, 28                                 # celulas que aparecem ao mesmo tempo
BASE, MEXE = 16, 1408                           # na memoria de video: pecas paradas e as que se mexem (sobra de 128 depois do mapa em branco)


def lugares(d, c):
    """Lugar fixo de cada peca: duas que podem aparecer juntas nunca dividem o mesmo. As que se mexem ficam juntas, no comeco."""
    t = c.mapa & 0x7FF; n = len(d.tiles); usa = np.unique(t); c.an = [int(i) for i in usa if d.anda[i]]; c.lugar = np.zeros(n, int)
    for i, k in enumerate(c.an): c.lugar[k] = MEXE + i
    g = np.zeros((n, n), bool); t = t.reshape(2, c.estados, c.alt, c.w)                  # os estados da mesma cena podem aparecer um logo depois do outro
    for y in range(max(1, c.alt - JA + 1)):
        for x in range(max(1, c.w - JL + 1)):
            u = np.unique(t[:, :, y:y + JA, x:x + JL]); g[np.ix_(u, u)] = True
    parada = [int(i) for i in usa if i and not d.anda[i]]; g[:, 0] = g[0] = False; g[np.arange(n), np.arange(n)] = False; grau = g.sum(1)
    viz, sat, falta = np.zeros((n, n), bool), np.zeros(n, int), set(parada)
    while falta:
        i = max(falta, key=lambda i: (sat[i], grau[i])); k = int(np.argmin(viz[i])); c.lugar[i] = BASE + k; falta.discard(i)
        nb = np.nonzero(g[i])[0]; nv = ~viz[nb, k]; viz[nb, k] = True; sat[nb[nv]] += 1
    assert len(c.an) <= 128, len(c.an)


def nota(d):
    """O quanto o cenario convertido se afasta do original: ponto a ponto, na media de cada pedaco e nas emendas. Menor e melhor."""
    from cores import lab
    t, n = 0, 0
    for c in d.cs:
        o, f = imagem(d, c); v = np.kron(c.cel >= 0, np.ones((8, 8))) > 0; e = (lab(f) - lab(o)) * v[..., None]
        m = e.reshape(c.h, 8, c.w, 8, 3).mean((1, 3)); g = sum((np.diff(m, axis=k) ** 2).sum() for k in (0, 1)) * 64
        t += (e * e).sum() + 4 * 64 * (m * m).sum() + 2 * g; n += v.sum()
    return (t / n) ** .5


def cor_hero1():
    """Paleta 3, a do Hero1, tirada do que o conversor gerou."""
    import re
    from pathlib import Path
    t = re.search(r"pal_hero1\[\d+\]=\{([^}]*)", (Path(__file__).resolve().parent.parent / "src/dados.c").read_text("utf8")).group(1)
    return [(v >> 1 & 7) + 8 * (v >> 5 & 7) + 64 * (v >> 9 & 7) for v in (int(x, 16) for x in t.split(",")[1:14])]


def imagem(d, c):
    """O cenario convertido, com o brilho do aparelho, e o original."""
    from cores import CLARO, SOMBRA
    t = np.zeros((2, 4, 16, 3))
    for p, x in enumerate(d.pal): t[0, p, 1:len(x) + 1], t[1, p, 1:len(x) + 1] = CLARO[x], SOMBRA[x]
    s = np.broadcast_to((((c.mapa[0] | c.mapa[1]) >> 15) == 0)[..., None, None], (c.h, c.w, 8, 8)).astype(int); fim = np.zeros((c.h, c.w, 8, 8, 3))
    for w in (c.mapa[1], c.mapa[0]):
        x = d.tiles[w & 0x7FF, 0]; x = np.where((w >> 11 & 1)[..., None, None] > 0, x[..., ::-1], x); x = np.where((w >> 12 & 1)[..., None, None] > 0, x[..., ::-1, :], x)
        p = np.broadcast_to((w >> 13 & 3)[..., None, None], x.shape); fim = np.where((x > 0)[..., None], t[s, p, x], fim)
    vira = lambda x: x.transpose(0, 2, 1, 3, 4).reshape(c.h * 8, c.w * 8, 3); v = np.where(c.a[:, 0] > 0, c.a[:, 0], c.b[:, 0]).reshape(c.h, c.w, 8, 8) - 1; r = np.where(v[..., None] < 0, 0, np.stack([v & 31, v >> 5 & 31, v >> 10 & 31], -1))
    return vira(r / 31), vira(fim)


if __name__ == "__main__":
    from pathlib import Path
    from PIL import Image
    from ppu import Quadro
    z = Cena(5); a, pa, b, pb = composta(z); q = Quadro(Path("../referencia/gabarito/feira.sta").read_bytes())
    print("cores iguais as do retrato", (z.cor[16:128] == q.rgb[16:128]).all(), [i for i in range(16, 128) if (z.cor[i] != q.rgb[i]).any()])
    f = np.where(a[..., :1] >= 0, a, np.maximum(b, 0)); s = q.imagem(15); melhor = []
    for y in range(540, 558):
        for x in range(250, 266): melhor.append(((f[y:y + 208, x:x + 256] == s[:208]).all(-1).mean(), x, y))
    print(sorted(melhor)[-3:]); _, x, y = max(melhor); g = np.zeros((224, 256, 3), int); v = f[y:y + 224, x:x + 256]; g[:len(v)] = v
    Image.fromarray((np.hstack([s, g, abs(s - g) * 2]).clip(0, 31) * 8).astype(np.uint8)).resize((1536, 448), 0).save("out/z1.png")

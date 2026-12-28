"""Partes dos filmes que nao sao chao: a lua com nuvens, o campo de estrelas e a Terra com os creditos.  FUNDOS[tipo](n, i, z, a, b) -> simbolo, cores por quadro, blocos e escritas."""
from base import *
import numpy as np
from filme_plano import plano, paginas
import cenas as C
from filme_26 import pontos
s16 = lambda x: (np.asarray(x).astype(int) + 32768) % 65536 - 32768
def luzes(z, a, b, idx): return z["cor"][a:b][:, idx].astype(float) / 31 * z["brilho"][a:b, None, None] / 15
def agrupa(rgb, peso, n, voltas=40):
    """n cores para um conjunto de cores com pesos (k-medias, partindo das que mais faltam)."""
    c = [rgb[np.argmax(peso)]]
    while len(c) < n: d = np.min([((rgb - q) ** 2).sum(1) for q in c], 0); c.append(rgb[np.argmax(d * peso ** .5)])
    c = np.array(c, float)
    for _ in range(voltas):
        g = ((rgb[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        for i in range(n):
            if (g == i).any(): c[i] = np.average(rgb[g == i], 0, peso[g == i])
    return c, ((rgb[:, None] - c[None]) ** 2).sum(-1).argmin(1)
def escolhe_md(rgb, h, n):
    """As n cores do Mega Drive (degraus de 1/7) que menos erram um conjunto de cores."""
    q = np.clip(np.round(rgb * 7), 0, 7); K = np.unique(np.concatenate([q, np.clip(q + 1, 0, 7), np.clip(q - 1, 0, 7)]), axis=0) / 7; D_ = ((rgb[:, None] - K[None]) ** 2).sum(-1) * h[:, None]; S = []
    for _ in range(n): d = D_[:, S].min(1) if S else np.full(len(rgb), 9e9); S.append(int(np.minimum(d[:, None], D_).sum(0).argmin()))
    for _ in range(4):
        for i in range(n): d = D_[:, S[:i] + S[i + 1:]].min(1); S[i] = int(np.minimum(d[:, None], D_).sum(0).argmin())
    return K[S], D_[:, S].argmin(1)
def reduz(z, a, b, ref, im, n):
    """Troca as cores (indices do SNES) de im por no maximo n; devolve (tabela indice -> 1..n, cores por quadro)."""
    u, h = np.unique(im[im > 0], return_counts=True); rgb = z["cor"][ref][u] / 31. * z["brilho"][ref] / 15; h = h.astype(float); c, g = escolhe_md(rgb, h, min(n, len(u))); L = luzes(z, a, b, u); n = len(c); pal = np.zeros((b - a, n, 3))
    for i in range(n):
        if (g == i).any(): m = np.average(L[:, g == i], 1, h[g == i]); r = np.average(rgb[g == i], 0, h[g == i]); pal[:, i] = np.where(r > .02, c[i] * m / np.maximum(r, .02), m)
    lut = np.zeros(256, np.uint8); lut[u] = g + 1; return lut, pal
def em_blocos(im): h, w = im.shape; return im.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).reshape(-1, 8, 8)
def junta(im, b0, atributo):
    """Imagem -> (blocos sem repetir, mapa com os atributos)."""
    t = em_blocos(im); u, i = np.unique(np.concatenate([np.zeros((1, 64), np.uint8), t.reshape(-1, 64)]), axis=0, return_inverse=True); i = i.ravel()[1:]; atributo = np.broadcast_to(np.asarray(atributo), (len(i),)); return u[1:].reshape(-1, 8, 8), np.where(i > 0, atributo | (b0 + i - 1), 0).reshape(im.shape[0] // 8, -1)
def lua(n, i, z, a, b):
    mu = next(k for k in range(a + 200, b) if (z["modo"][k] & 7)[100] != 7 or z["s"][k][0][112] != z["s"][a + 200][0][100]) if False else 7594; hv = s16(np.load(OUT/f"extra_{n}.npz")["hv"]); nome = f"filme_{n}_lua"
    T = C.textura(C_fatia(z, a + 100), 0)[:80, :80]; lut, pl = reduz(z, a, b, a + 1000, T, 15); t = np.zeros((80, 88), np.uint8); t[:, :80] = lut[T] * 17; (M7/"dados"/f"{nome}.bin").write_bytes(t.tobytes())
    pal = np.full((b - a, 60, 3), -1.); pal[:, :15] = 0; pal[:, :pl.shape[1]] = pl; k = 8000; f, r = plano(z, k, 0, 4)[:48], plano(z, k, 1, 4)[:48]; lut, pn = reduz(z, a, b, k, np.concatenate([f, r]), 15); pal[mu - a - 20:, 45:45 + pn.shape[1]] = pn[mu - a - 20:]
    ua, ma = junta(lut[f], 243, 0x6000); ub, mb = junta(lut[r], 243 + len(ua), 0x6000); assert 243 + len(ua) + len(ub) <= 513; w = lambda m, l, base_: [(mu - a - 14 + j * 2, base_ + (l + j) * 128, m[j].tolist() * 2) for j in range(len(m)) if l + j < 28]
    esc = [z["m"][k][0][112] for k in range(a, b)]; esc[:6] = [esc[6]] * 6; esc[mu - a:] = [320] * (b - mu); v0 = hv[8000][4]; desce = [0 if k < 9290 else int(v0 - hv[min(k, 9530)][4]) for k in range(a, b)]
    x = [40 - int(z["s"][k][0][112]) for k in (a + 100, 8000)]; y = [40 - int(z["s"][k][1][112]) for k in (a + 100, 8000)]
    s = C.texto_reta(nome + "_esc", C.reta(esc, .5)) + C.texto_reta(nome + "_desce", C.reta(desce, .5)) + C.texto_reta(nome + "_ha", C.reta([hv[max(k, mu + 6)][0] - hv[8000][0] for k in range(a, min(b, 9531))], .5)) + C.texto_reta(nome + "_hb", C.reta([hv[max(k, mu + 6)][1] - hv[8000][1] for k in range(a, min(b, 9531))], .5))
    s += f"    .align 2\n{nome}: .long {nome}_tex,{nome}_esc,{nome}_desce,{nome}_ha,{nome}_hb\n    .word {mu - a},{x[0]},{x[1]},{y[0]},{y[1]},{hv[8000][0]},{hv[8000][1]},0\n{nome}_tex: .incbin \"dados/{nome}.bin\"\n    .align 2\n"
    # as linhas de nuvem so aparecem na segunda metade: o mapa e escrito quando a tela esta apagada
    return dict(tipo=1, simbolo=nome, pal=pal, texto=s, linhas=[(3, mu - 30, b)], blocos=[(mu - a - 60, 243, pontos_b(ua) + pontos_b(ub))], escritas=w(ma, 24, 0xC000) + w(mb, 20, 0xE000), info=f"lua e nuvens: {len(ua) + len(ub)} blocos, escala {esc[0]} a {min(esc)}, nuvens em {mu}")
def C_fatia(z, k):
    v = paginas(z, k)[:0x8000]; return dict(telas=np.array([v]), vram=np.array([0]))
pontos_b = lambda ts: b"".join(pontos(t) for t in ts)
def estrelas(n, i, z, a, b):
    v = np.load(OUT/f"extra_{n if n != '2E' else '2A'}.npz")["vel"][:, [0, 2, 4]].astype(np.int8); nome = f"filme_{n}_est"; ev = [(0, 0, 0, int(v[a + 3][2]))]; ant = tuple(ev[0][1:])
    ev = []; ant = None
    for k in range(a + 3, b):
        q = tuple(int(x) for x in v[k])
        if q != ant: ev.append((max(0, k - a - 3), *q)); ant = q
    pal = luzes(z, a, b, np.arange(145, 160)); s = f"{nome}: " + "".join("    .word %d\n    .byte %d,%d,%d,0\n" % e for e in ev) + "    .word 32767,0,0\n"
    return dict(tipo=2, simbolo=nome, pal=pal, texto=s, info=f"estrelas: {len(ev)} mudancas de velocidade")
def terra(n, i, z, a, b):
    nome = f"filme_{n}_terra"; hv = s16(np.load(OUT/f"extra_{'2A'}.npz")["hv"]); d_ = 4 if n == "2A" else 0; hv = np.concatenate([hv[d_:], np.repeat(hv[-1:], d_, 0)]) if d_ else hv; k = 11800; g = plano(z, k, 0, 8); T = np.zeros((224, 256), np.uint8); x0, y0 = -hv[k][0], -hv[k][4]; ys, xs = np.nonzero(g[:, :176]); T[y0:y0 + 168, x0:x0 + 176] = g[:168, :176]; N = b - a
    # duas paletas: cada bloco usa a que erra menos
    t = em_blocos(T).reshape(-1, 64); rgb = z["cor"][k] / 31.; on = np.nonzero(t.any(1))[0]; cor = rgb[t]; luzb = np.array([np.average(cor[j][t[j] > 0], 0) if t[j].any() else np.zeros(3) for j in range(len(t))]); lado = (luzb[:, 1] > luzb[:, 2]).astype(int)
    for _ in range(12):
        Q = []
        for l, nc in ((0, 15), (1, 13)):
            m = np.concatenate([t[j][t[j] > 0] for j in on if lado[j] == l]); u, h = np.unique(m, return_counts=True); c, _g = escolhe_md(rgb[u], h.astype(float), min(nc, len(u))); Q.append(c)
        er = np.array([[(((cor[j][t[j] > 0][:, None] - q[None]) ** 2).sum(-1).min(1)).sum() for q in Q] for j in on]); novo = er.argmin(1)
        if (novo == lado[on]).all(): break
        lado[on] = novo
    im = np.zeros_like(t); pal = np.full((N, 60, 3), -1.); br = z["brilho"][a:b, None, None] / 15
    for l, q in enumerate(Q):
        for j in on:
            if lado[j] == l: im[j] = np.where(t[j] > 0, ((cor[j][:, None] - q[None]) ** 2).sum(-1).argmin(1) + 1, 0)
        lim = 15 if l == 0 else 13; pal[:, l * 30:l * 30 + lim] = 0; pal[:, l * 30:l * 30 + len(q)] = q[None] * br
    tela = im.reshape(28, 32, 8, 8).transpose(0, 2, 1, 3).reshape(224, 256); tb, mapa = junta(tela, 1280, np.where(lado, 0x4000, 0)); assert len(tb) <= 256
    # creditos: a fita inteira, montada das linhas do mapa conforme elas entram
    esc, blocos, fonte = [], [], {}; v = hv[:, 5]; k0 = 11703; linhas = {}
    for k in range(k0 + 1, 15300, 8):       # a linha do alto, que esta saindo, ja pode ter sido reescrita com a proxima volta: fica de fora
        mp, tl = plano(z, k, 1, 2, com_mapa=True)
        for r in range(int(v[k]) // 8 + 1, (int(v[k]) + 224) // 8 + 1): linhas[r] = [tl[(w & 1023) % len(tl)] for w in mp[r & 31]]
    cc = np.unique(np.concatenate([np.unique(x) for l in linhas.values() for x in l])); cc = [int(c) for c in cc if c]; slot = {c: 13 + j for j, c in enumerate(cc)}; mp, _ = plano(z, 12400, 1, 2, com_mapa=True); pp = int(np.bincount((mp >> 10 & 7).ravel()).argmax()) * 4; lut = np.zeros(8, np.uint8)
    for c, s_ in slot.items(): lut[c] = s_; pal[:max(0, 15300 - a), 45 + s_ - 1] = luzes(z, a, 15300, np.array([pp + c]))[:, 0]
    for r in sorted(linhas):
        w = []
        for x in linhas[r]:
            y = lut[x]; c = y.tobytes()
            if not y.any(): w.append(0); continue
            if c not in fonte: fonte[c] = 1 + len(blocos); blocos.append(y)
            w.append(0xE000 | fonte[c])
        kk = next((k for k in range(k0, 15300) if v[k] >= r * 8 - 230), None); ant = any(any(lut[x].any() for x in linhas[r - 32])) if False else True
        if any(w) or (r - 32 in linhas and any(lut[x].any() for x in linhas[r - 32])): esc.append((max(k0 - a - 30 + min(r, 28), kk - a), 0xC000 + (r & 31) * 128, w))
    # brilho do fim: camada de pontos que desce meio ponto por quadro; cada bloco aparece quando a estrela passa por ele
    g2 = plano(z, 15500, 1, 2); m = np.where((g2 & 3) == 3, 0, g2 & 3).astype(np.uint8); f = z["foto"].astype(int).max(3); b1 = 1 + len(blocos); vistos = {}; k1 = 15306; desl = lambda k: (k - k1) // 2
    P = np.roll(m, (255 - desl(15450)) % 32, 0); PT = em_blocos(P).reshape(32, 32, 8, 8); acende = {}
    for k in range(15320, 15791, 10):
        d = desl(k); fo = f[k // 10] > 60
        for R in range(-31, 28):
            Y = R * 8 + d + 0
            if Y < 0 or Y + 8 > 224: continue
            for X in range(32):
                if (R, X) in acende: continue
                q = PT[R % 32, X] > 0
                if q.any() and fo[Y:Y + 8, X * 8:X * 8 + 8][q].all() and not (50 < Y < 176 and 9 <= X < 24) and not (130 < Y < 180 and 6 <= X < 25): acende[(R, X)] = k
    falta = [(R, X) for R in range(-31, 28) for X in range(6, 25) if (R, X) not in acende]
    for R, X in falta:                      # atras da Terra e das letras nao da para medir: segue os vizinhos da mesma linha
        e = [acende[(R, q)] for q in range(X, -1, -1) if (R, q) in acende][:1]; d = [acende[(R, q)] for q in range(X, 32) if (R, q) in acende][:1]
        if e and d: acende[(R, X)] = (e[0] + d[0]) // 2
    cod = {}; porl = {}
    for (R, X), k in acende.items():
        q = PT[R % 32, X]
        if q.any():
            c = q.tobytes()
            if c not in cod: cod[c] = b1 + len(blocos) - b1 + 1; blocos.append(np.where(q > 0, q + 13, 0).astype(np.uint8))
            porl.setdefault((k // 10 * 10 - 6, R), {})[X] = 0x4000 | cod[c]
    at = {}
    esc += [(15303 - a, 0xC000 + r * 128, [0] * 32) for r in range(32)]
    for (k, R) in sorted(porl): l = at.setdefault(R, [0] * 32); [l.__setitem__(X, w_) for X, w_ in porl[(k, R)].items()]; esc.append((max(k, 15308) - a, 0xC000 + (R & 31) * 128, list(l)))
    for R in range(-31, 28): esc.append((k1 + 2 * (224 - R * 8) + 4 - a, 0xC000 + (R & 31) * 128, [0] * 32)) if k1 + 2 * (224 - R * 8) + 4 < b and not any((R - 32 == r_ and k_ < k1 + 2 * (224 - R * 8) + 4) for k_, r_ in porl) else None
    pal[:, 30 + 13] = luzes(z, a, b, np.array([1]))[:, 0]; pal[:, 30 + 14] = luzes(z, a, b, np.array([2]))[:, 0]
    rola = [0 if k <= k0 else int(v[k]) if k < 15302 else -desl(k) for k in range(a, b)]; s = "".join([C.texto_reta(nome + "_rola", C.reta(rola, .5)), f"{nome}_mapa: .word " + "\n    .word ".join(",".join(str(int(w)) for w in l) for l in mapa) + f"\n    .align 2\n{nome}: .long {nome}_mapa,{nome}_rola\n    .word {k0 - a},{15302 - a}\n"])
    return dict(tipo=3, simbolo=nome, pal=pal, texto=s, linhas=[(2, a - 20, b), (3, a - 20, 15300)], blocos=[(11300 - a, 1280, pontos_b(tb)), (14, 1, pontos_b(blocos))], escritas=esc, info=f"Terra {len(tb)} blocos em 2 paletas, letras e brilho {len(blocos)} blocos, {len(esc)} linhas escritas")
from filme_telas import quadro, omen, fim2d
FUNDOS = dict(lua=lua, estrelas=estrelas, terra=terra, quadro=quadro, omen=omen, fim2d=fim2d)

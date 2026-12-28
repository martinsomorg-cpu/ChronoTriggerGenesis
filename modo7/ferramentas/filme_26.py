"""O que so a cena FF26 tem: a moldura escura do meio dela, o raio azul e o clarao do fim, em escritas no plano A."""
from base import *
import numpy as np, cenas as C
D = M7/"dados"; B0 = 1408
def pontos(v): return ((v[:, ::2] << 4) | v[:, 1::2]).astype(np.uint8).tobytes()
def texturas(niveis, chao):
    """Uma textura do chao (reducao 1/4) para cada degrau da nevoa, todas com as mesmas 15 cores; devolve essas cores em cada quadro.  chao: as 15 cores do chao sem nevoa, por quadro"""
    import giro_tex as G
    T, cor, P = C.camada.mapa; im = G.reduz(T, cor.astype(float), 4); im = im[:len(im) // 2] if (im == np.roll(im, len(im) // 2, 0)).all() else im; H, W = im.shape[:2]; W2 = 128; assert (im == np.roll(im, W2, 1)).all() and H == 128
    G.CLARO = G.CHEIO; G.LM = G.lab(G.CLARO) * G.PESO; G.paleta.forca = .75; antes_ = G.IGUAL; G.IGUAL = float(__import__('os').environ.get('NEV_IGUAL', '150')); al = [np.minimum(1, im[:, :W2] + e) for e in niveis]; Q = G.paleta(np.concatenate([x.reshape(-1, 3) for x in al])); t = open(D/"cena_26_0_tab.s").read(); lo = -6; blob = b""
    v = np.arange(lo, H + 6)[:, None]; u = np.arange(W2)[None]; usos = [[] for _ in range(15)]
    for e, x in zip(niveis, al):
        k = G.pinta(np.concatenate([x, x], 1), Q); blob += k[(v + (u >= W2 // 2)) % H, u].tobytes(); k = k[:, :W2]
        for m in (k >> 4, k & 15):
            for j in range(15):
                q = m == j + 1
                if q.any(): usos[j].append((im[:, :W2][q], e))
    G.IGUAL = antes_; tam = (H + 12) * W2; (D/"cena_26_0_nevoa.bin").write_bytes(blob)
    (D/"cena_26_0_tab.s").write_text(t + "    .globl cena_26_0_nevoa\n    .align 2\ncena_26_0_nevoa: .long " + ",".join(f"cena_26_0_nev_tex+{i * tam - lo * W2}" for i in range(len(niveis))) + '\ncena_26_0_nev_tex: .incbin "dados/cena_26_0_nevoa.bin"\n    .align 2\n', newline="\n")
    Qc = G.CLARO[Q]; r = np.zeros((len(chao), 15, 3)); ant = None; med = lambda g, o: np.array([np.mean([np.minimum(1, np.clip(x * g + o, 0, 1) + e).mean(0) * len(x) for x, e in l], 0) * len(l) / sum(len(x) for x, _ in l) if l else np.zeros(3) for l in usos]); ref = med(1, 0)
    for k, c in enumerate(chao):
        if ant is None or (c != ant).any():
            ant = c; g = ((P - P.mean(0)) * (c - c.mean(0))).sum(0) / ((P - P.mean(0)) ** 2).sum(0); q = np.clip(Qc + med(g, c.mean(0) - g * P.mean(0)) - ref, 0, 1)
        r[k] = q
    print("nevoa: %d texturas, %d KB; cores" % (len(niveis), len(blob) // 1024), (Qc * 7).round().astype(int).tolist()); return r
def extra(n, z, a, b, pal, afim):
    f = z["foto"].astype(int); q = z["fq"].tolist(); sobre = (D/"cena_26_0_sobre.bin").read_bytes(); P = np.frombuffer(sobre[2:34], ">u2").astype(int); P3 = np.stack([P >> 1 & 7, P >> 5 & 7, P >> 9 & 7], 1); mapa = np.frombuffer(sobre[34:34 + 1792], ">u2").reshape(28, 32).astype(int)
    preto = next(i for i in range(1, 16) if not P3[i].any()); N = b - a; tiles, cod, E = [], {}, []
    def tile(t):
        c = t.tobytes()
        if c not in cod: cod[c] = B0 + len(tiles); tiles.append(t)
        return cod[c]
    pal[:, 17:32] = afim([p * 16 + 128 + c for p in (0, 2, 3) for c in range(16)], P3[1:] / 7, 1200)     # painel: segue as cores dos sprites dele
    # moldura: escurece para cima da linha 60 e para baixo da 166
    # sem pontilhado: chao normal, com a paleta 2 (FRACA), em sombra (metade: plano A em prioridade baixa), as duas juntas e preto
    FRACA = .7; y = np.arange(224); g = 1 - np.clip(np.maximum((60 - y) / 31, (y - 166) / 31), 0, 1); gt = g.reshape(28, 8).mean(1); som = gt < .6; pen = np.where(np.repeat(som, 8), g < .43, g < .85) * 2
    base_ = np.zeros((28, 32), int); cheio = tile(np.full((8, 8), preto, np.uint8))
    for r in range(28): base_[r] = 0xA000 | cheio if gt[r] < .17 else 0 if som[r] else 0x8000
    # nevoa: o SNES soma um cinza que cresce linha a linha. Aqui cada fileira usa a textura que ja traz a soma (NIVEIS degraus), pintada com a paleta 3, so de tons claros
    nev = C.camada.nev.copy(); nev[112:] = np.where(np.arange(112, 224) > 175, 0, nev[112:]); soma = np.clip((nev - .1) / .9, 0, 1); NIVEIS = np.array([0, .12, .25, .38, .51, .64, .77, .9]); nve = np.abs(soma[:, None] - NIVEIS).argmin(1)
    nve = nve | np.where((np.arange(224) >= 107) & (np.arange(224) < 133), 0x40, 0); assert (nev[104:136] > .77).all(); pen = pen | np.where(np.repeat(gt < .17, 8), 0x40, 0)      # tapado pelo branco (com folga para a tremida do painel) ou pelo preto
    clara = texturas(NIVEIS[1:], pal[:, 1:16])
    com = lambda k: k < 413 or 666 <= k < 846 or k >= 1114          # quadros com painel e nevoa; nos outros, a penumbra
    for k in range(N): c = pal[k, 1:16]; pal[k, 49:64] = clara[k] if com(k + a) else pal[k, 49:64]; pal[k, 33:48] = pal[k, 33:48] if com(k + a) else c * FRACA
    for r in range(28): E.append((60 + r * 2, 0xC000 + r * 128, base_[r].tolist()))
    # raio: medido nas fotos (a cada 10 quadros) e interpolado
    g = []
    for k in range(420, 600, 10):
        x = f[q.index(k)]; c = (x[..., 2] > 235) & (x[..., 1] > 235) & (x[..., 0] < 200) & (x[..., 0] > 60); r = np.nonzero(c[:, 200:].mean(1) > .6)[0]
        col = np.nonzero(c[r[0] + 3:r[-1] - 2].mean(0) > .4)[0]; g.append((k, r[0], r[-1] + 1, col[0]))
    g = np.array([(k, y0, y1, x) for k, y0, y1, x in g if y1 - y0 > 22], float); at = base_.copy(); X, Y = np.meshgrid(np.arange(256) + .5, np.arange(224) + .5); az = 15; assert not pal[[not com(k + a) for k in range(N)], 48 + az].any(); pal[[not com(k + a) for k in range(N)], 48 + az] = [3 / 7, 1, 1]
    for k in range(414, 600, 2):
        if k >= 594: novo = base_
        else:
            y0, y1, x = (np.interp(k, g[:, 0], g[:, i]) for i in (1, 2, 3))
            if k < 440: x = np.interp(k, [410, 420, 430, 436], [256, 188, 54, 0])
            y0, y1 = 4 * round(y0 / 4), 4 * round(y1 / 4); x = 8 * round(x / 8); r = (y1 - y0) / 2; cy = (y0 + y1) / 2; ch = (Y > y0) & (Y < y1) & ((X >= x + r) | ((X - x - r) ** 2 + (Y - cy) ** 2 < r * r) | (x <= 0)); novo = base_.copy()
            for ry in range(y0 // 8, -(-y1 // 8)):
                for rx in range(32):
                    c = ch[ry * 8:ry * 8 + 8, rx * 8:rx * 8 + 8]
                    if c.any(): novo[ry, rx] = 0xE000 | tile((c * az).astype(np.uint8))
        for r in range(28):
            d = np.nonzero(novo[r] != at[r])[0]
            if len(d): E.append((k - a, 0xC000 + r * 128 + int(d[0]) * 2, novo[r, d[0]:d[-1] + 1].tolist()))
        at = novo
    # clarao do fim: a nevoa sobe
    # comeco e fim: o branco inteiro no plano A, ate a beira do painel (celula repartida ganha fundo branco); o chao que aparece fica sem degrau nem operador (64 em "desce")
    nt = int.from_bytes(sobre[:2], "big"); PT = np.frombuffer(sobre[34 + 1792:34 + 1792 + nt * 32], np.uint8).reshape(nt, 32); PT = np.stack([PT >> 4, PT & 15], -1).reshape(nt, 8, 8); BR = mapa.copy()
    for r in range(28):
        for x in range(32):
            t = PT[(mapa[r, x] & 0x7FF) - 513]; t1 = t if r > 20 else np.where((t == 0) | (t == PT[(mapa[r, 0] & 0x7FF) - 513]), 1, t).astype(np.uint8); BR[r, x] = mapa[r, x] if (t1 == t).all() else mapa[14, 0] if (t1 == 1).all() else 0xA000 | tile(t1)
    INI, POUCO, FIM = 110, 232, 3024; um = mapa.copy(); um[10:21] = BR[10:21]; dois = um.copy(); dois[20:21] = mapa[20:21]; ini_mapa = um
    for r in (19, 20): E.append((INI - a, 0xA000 + r * 128, dois[r].tolist()))
    for r in range(21):
        if (dois[r] != mapa[r]).any(): E.append((POUCO - a, 0xA000 + r * 128, mapa[r].tolist()))
    at = mapa.copy(); SO = [(0, 0, 64), (POUCO - a - 1, 0, 0)]
    for k in range(2972, 3040, 2):
        s = int(round((112 - np.interp(k, [2970, 2980, 2990, 3000, 3010, 3020, 3030, 3036], [112, 104, 88, 72, 48, 24, 4, -32])) / 8)); novo = mapa.copy(); d = 2 * int(round(np.interp(k, [2970, 2980, 2990, 3000, 3010, 3020], [0, 5, 13, 23, 33, 50]) / 2)); d = 64 if k >= FIM else d; SO += [(k - a - 7, s * 8, d)] if (s * 8, d) != SO[-1][1:] else []      # a imagem do chao leva uns 6 quadros a mais que o plano A para aparecer
        for r in range(14): novo[r] = mapa[min(r + s, 14)]
        for r in range(14, 21):                         # embaixo a nevoa desce
            if d >= max(2, r * 8 - 130) or k >= 3004: novo[r] = BR[r]
        if k >= FIM: novo[:21] = BR[:21]
        for r in range(20, -1, -1):                     # de baixo para cima: escrito em mais de um quadro, nunca abre um risco no meio do branco
            if (novo[r] != at[r]).any(): E.append((k - a, 0xA000 + r * 128, novo[r].tolist()))
        at = novo
    br = np.interp(np.arange(N) + a, [3016, 3036], [0, 1])[:, None, None]; pal[:, 1:16] = pal[:, 1:16] * (1 - br) + br * (z['brilho'][a:b, None, None] / 15)     # e o chao que sobra clareia junto
    br = np.interp(np.arange(N) + a, [3006, 3018], [0, 1])[:, None, None]; pal[:, 49:64] = pal[:, 49:64] * (1 - br) + br * (z["brilho"][a:b, None, None] / 15)
    (D/"cena_26_0_sobre.bin").write_bytes((0x8000 | int.from_bytes(sobre[:2], "big")).to_bytes(2, "big") + sobre[2:34] + ini_mapa.astype(">u2").tobytes() + sobre[34 + 1792:] + bytes(2) + nve.astype(np.uint8).tobytes() + pen.astype(np.uint8).tobytes() + b"".join(int(v).to_bytes(2, "big") for p in SO for v in p) + bytes([255, 255, 0, 0, 0, 0]))
    q = [k for k in range(N) if k + a < INI or k + a >= FIM]; pal[q, 17] = (z["brilho"][a:b] / 15)[q][:, None]
    print("nevoa por linha", [(int(y), int(nve[y])) for y in range(224) if not y or nve[y] != nve[y - 1]], "sobe", SO); print("26: blocos extras", len(tiles)); assert len(tiles) <= 128
    return [(0, B0, b"".join(pontos(t) for t in tiles))], sorted(E, key=lambda e: e[0])

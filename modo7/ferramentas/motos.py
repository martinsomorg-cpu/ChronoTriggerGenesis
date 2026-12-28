"""Motos (ja reduzidas para cada distancia) e placar da corrida, direto da ROM -> dados/motos*.bin, dados/placar.bin e dados/motos_tab.s"""
import base
from base import *
import numpy as np
import dados_rom as D
from cores import MD, lab, LAB_MD, palavra
from rom import tiles
LARG = [17, 19, 21, 23, 25, 27, 30, 33, 36, 39, 43, 48]                       # larguras prontas (o SNES estica por programa: 8192 / escala)
NMAX = 30
rgb = D.cores(); PROIBE = {62, 63}
def quadros():
    """6 imagens do jogador (corpo reto, para um lado, para o outro; 2 passos) e 2 do rival, 32 x 24, indices 0 a 15."""
    a = np.frombuffer(bytes(D.bloco(6)), np.uint8).copy(); p = np.frombuffer(bytes(D.bloco(9)), np.uint8); b = np.frombuffer(bytes(D.bloco(0xC)), np.uint8)
    q = lambda m, o: m[o:o + 0x600].reshape(24, 64)[:, :32].copy()
    j = [q(a, 0x600 * k) for k in range(3)]; j2 = [x.copy() for x in j]
    for k, r in ((0, 0), (1, 64), (2, 64)): j2[k][:8, 8:16] = p[r:r + 64].reshape(8, 8)        # o segundo passo so troca um pedaco de 8 x 8
    r = [q(b, 0), q(b, 0x600)]
    for x in r: x[:, 24:] = 0
    return j + j2, r
LARG_X = [52, 56]; ALT_X = [39, 40]                                          # o jogador de lado, bem perto: so na volta da vitoria. O de 56 perde as 2 linhas vazias do alto, para caber em 5 blocos
LARG_G = [17, 21, 27, 33, 43]                                                 # larguras das motos vistas de outras direcoes (so quando a camera gira)
def direcoes():
    """Direcoes 1 a 7 (de 45 em 45 graus) de cada moto, 32 x 28, com os pes embaixo. Como no SNES, metade delas e a outra virada."""
    a = np.frombuffer(bytes(D.bloco(6)), np.uint8); b = np.frombuffer(bytes(D.bloco(0xC)), np.uint8)
    def q(m, o, h, vira, w=32):
        x = m[o:o + 64 * h].reshape(h, 64)[:, :w]; x = x[:, ::-1] if vira else x; y = np.zeros((28, 32), np.uint8); c = (32 - w) // 2 * 0; y[28 - h:, c:c + w] = x; return y
    A = 0xA00; B = 0x8A00
    ja = [q(a, o - A, h, v) for o, h, v in ((0x3200, 24, 0), (0x2400, 24, 0), (0x3200, 24, 1), (0xA00, 24, 1), (0x2C00, 24, 1), (0x1C00, 28, 0), (0x2C00, 24, 0))]
    rb = [q(b, o - B, 24, v, 24) for o, v in ((0x9C00, 0), (0xA800, 0), (0x9C00, 1), (0x8A00, 1), (0x9600, 1), (0xA200, 0), (0x9600, 0))]
    return ja, rb
def perto(c, lista): return int(np.argmin([((lab(c / 31) - LAB_MD[x]) ** 2).sum() for x in lista]))
def tl(g): 
    h, w = g.shape; return b"".join((g[y:y+8, x:x+8].reshape(-1)[0::2] << 4 | g[y:y+8, x:x+8].reshape(-1)[1::2]).astype(np.uint8).tobytes() for x in range(0, w, 8) for y in range(0, h, 8))
def molde(w, prop=.75):
    """Os sprites que formam a moto de w pontos de largura, presos pelo meio de baixo. Sempre 5 palavras x 4 + 1."""
    wt, ht = -(-w // 8), -(-round(w * prop) // 8); l, n = [], 0
    for px in range(0, wt, 4):
        for py in range(0, ht, 4): a, b = min(4, wt - px), min(4, ht - py); l.append((py * 8 - ht * 8, ((a - 1) << 2 | b - 1) << 8, n, px * 8 - (w >> 1))); n += a * b
    return "    .word " + ",".join(map(str, [len(l)] + [v for k in l for v in k] + [0] * (4 * (4 - len(l))))) + "\n"
LARG_T, BL_T, moldes_t = [52, 63], [(5, 6), (6, 7)], []                      # tamanhos 19 e 20 (jogador) e 21 e 22 (rival)
def molde_t(wt, ht, x0):
    l, n = [], 0
    for px in range(0, wt, 4):
        for py in range(0, ht, 4): a, b = min(4, wt - px), min(4, ht - py); l.append((py * 8 - ht * 8, ((a - 1) << 2 | b - 1) << 8, n, px * 8 + x0)); n += a * b
    return "    .word " + ",".join(map(str, [len(l)] + [v for k in l for v in k] + [0] * (4 * (4 - len(l))))) + "\n"
if __name__ == "__main__":
    from PIL import Image
    J, R = quadros(); todos = list(range(512))
    ram = OUT/"ram700.bin"
    if ram.exists():                                                          # so confere com a gravacao do SNES, se houver; nada e tirado dela
        m = ram.read_bytes()[0x10000:]; ok = [np.array_equal(np.frombuffer(m[a:a+0x600], np.uint8).reshape(24, 64)[:, :32], x) for a, x in zip((0xA00, 0x1000, 0x1600, 0x3800, 0x3E00, 0x4400), J)]; print("imagens iguais as do SNES:", ok)
    P = {}
    for nome, pal, im in (("eu", 0, J), ("ele", 5, R)):
        us = [k for k in range(1, 16) if any((x == k).any() for x in im)]; P[nome] = {k: perto(rgb[128 + 16 * pal + k], todos) for k in us}
    pe, pr = sorted(set(P["eu"].values())), sorted(set(P["ele"].values())); print("cores: jogador", len(pe), "rival", len(pr))
    # placar: blocos do SNES e a paleta de cada peca
    T = tiles(bytes(D.bloco(0x12)), 4); g = lambda n, w, h: np.concatenate([np.concatenate([T[n - 256 + y * 16 + x] for x in range(w)], 1) for y in range(h)], 0)
    PECAS = [("meta", g(256, 4, 2), 2), ("largada", g(260, 4, 2), 7), ("textos", g(267, 2, 2), 2), ("barra", g(269, 2, 2), 3), ("ponta", g(271, 1, 1), 3), ("turbo", g(266, 1, 1), 3), ("turbo_ok", g(266, 1, 1), 2), ("mini_eu", g(265, 1, 1), 0), ("mini_ele", g(264, 1, 1), 1)] + [("d%d" % k, g(288 + k, 1, 1), 7) for k in range(10)] + [("carga_v", g(280, 2, 1), 3)]
    # completa as paletas 2 (jogador) e 3 (rival, sem as posicoes 14 e 15, que viram sombra) com as cores do placar
    falta = {}
    for n, a, p in PECAS:
        for k in range(1, 16):
            if (a == k).any(): falta[perto(rgb[128 + 16 * p + k], todos)] = falta.get(perto(rgb[128 + 16 * p + k], todos), 0) + int((a == k).sum())
    livre = [15 - len(pe), 13 - len(pr)]; listas = [pe, pr]
    erro = lambda n, a, p, l: sum(int((a == k).sum()) * min(((lab(rgb[128 + 16 * p + k] / 31) - LAB_MD[x]) ** 2).sum() for x in l) for k in range(1, 16) if (a == k).any())
    tot = lambda ls: sum(min(erro(n, a, p, l) for l in ls) for n, a, p in PECAS)
    while sum(livre) > 0:
        m = min(((tot([l + [c] if i == z else l for i, l in enumerate(listas)]), z, c) for z in (0, 1) if livre[z] > 0 for c in falta if c not in listas[z]), default=None)
        if m is None: break
        listas[m[1]] = listas[m[1]] + [m[2]]; livre[m[1]] -= 1
    print("erro do placar %.0f; paletas" % tot(listas), [len(l) for l in listas])
    for l, n in ((listas[0], "eu"), (listas[1], "ele")): (M7/"dados"/f"motos_cor_{n}.bin").write_bytes(b"".join(int(x).to_bytes(2, "big") for x in [0] + [palavra(c) for c in l] + [0] * (15 - len(l))))
    tr = lambda a, pal, l: np.vectorize(lambda k: 0 if k == 0 else perto(rgb[128 + 16 * pal + k], l) + 1)(a).astype(np.uint8)
    blob, tab, fig = bytearray(), [], []
    for nome, pal, im, l in (("eu", 0, J, listas[0]), ("ele", 5, R, listas[1])):
        for x in im:
            x = tr(x, pal, l)
            for w in LARG:
                h = round(w * .75); wt, ht = -(-w // 8), -(-h // 8); e = 32 / w
                a = np.zeros((ht * 8, wt * 8), np.uint8); yy = ((np.arange(h) + .5) * e).astype(int).clip(0, 23); xx = ((np.arange(w) + .5) * e).astype(int).clip(0, 31)
                a[ht * 8 - h:, :w] = x[yy][:, xx]; tab.append(len(blob)); blob += b"".join(tl(a[py:py+32, px:px+32]) for px in range(0, wt * 8, 32) for py in range(0, ht * 8, 32)); fig.append(a)
    for x, pal, l in [(x, 0, listas[0]) for x in direcoes()[0]] + [(x, 5, listas[1]) for x in direcoes()[1]]:
        x = tr(x, pal, l)
        for w in LARG_G:
            h = round(w * .875); wt, ht = -(-w // 8), -(-h // 8); e = 32 / w; a = np.zeros((ht * 8, wt * 8), np.uint8)
            yy = ((np.arange(h) + .5) * e).astype(int).clip(0, 27); xx = ((np.arange(w) + .5) * e).astype(int).clip(0, 31); a[ht * 8 - h:, :w] = x[yy][:, xx]
            tab.append(len(blob)); blob += b"".join(tl(a[py:py+32, px:px+32]) for px in range(0, wt * 8, 32) for py in range(0, ht * 8, 32)); fig.append(a)
    for k in (0, 3):
        x = tr(J[k], 0, listas[0])
        for w, h in zip(LARG_X, ALT_X):
            wt = -(-w // 8); e = 32 / w; H = round(w * .75); a = np.zeros((40, wt * 8), np.uint8); yy = ((np.arange(H) + .5) * e).astype(int).clip(0, 23)[H - h:]; xx = ((np.arange(w) + .5) * e).astype(int).clip(0, 31); a[40 - h:, :w] = x[yy][:, xx]
            tab.append(len(blob)); blob += b"".join(tl(a[py:py+32, px:px+32]) for px in range(0, wt * 8, 32) for py in range(0, 40, 32)); fig.append(a)
    # vistas por tras, bem perto (fim da corrida da demonstracao): so as colunas com desenho, em 5 x 6 e 6 x 7 blocos
    for x, pal, l in ((direcoes()[0][5], 0, listas[0]), (direcoes()[1][5], 5, listas[1])):
        x = tr(x, pal, l)
        for w, (wt, ht) in zip(LARG_T, BL_T):
            h = min(round(w * .875), ht * 8); e = 32 / w; yy = 27 - ((np.arange(h) + .5) * e).astype(int).clip(0, 27)[::-1]; xx = ((np.arange(w) + .5) * e).astype(int).clip(0, 31); y = x[yy][:, xx]
            c = np.nonzero(y.any(0))[0]; assert c[-1] - c[0] < wt * 8, (w, c[0], c[-1]); a = np.zeros((ht * 8, wt * 8), np.uint8); y = y[:, c[0]:c[0] + wt * 8]; a[ht * 8 - h:, :y.shape[1]] = y; moldes_t.append(molde_t(wt, ht, c[0] - (w >> 1)))
            tab.append(len(blob)); blob += b"".join(tl(a[py:py+32, px:px+32]) for px in range(0, wt * 8, 32) for py in range(0, ht * 8, 32)); fig.append(a)
    print("motos: %d imagens, %d KB" % (len(tab), len(blob) // 1024))
    hud, ht_ = bytearray(), []
    for n, a, p in PECAS:
        z = min((0, 1), key=lambda i: erro(n, a, p, listas[i])); ht_.append((n, len(hud) // 32, z, (a.shape[1] // 8 - 1) << 2 | a.shape[0] // 8 - 1)); x = tr(a, p, listas[z])
        if n == "textos": x[0, 9:11] = x[2, 0]           # dois pontos do alto do S no tom de baixo da letra: com o branco cheio do Mega Drive as tres barras viravam listra mais forte que no SNES (juiz_trama.py)
        hud += tl(x)
    zc = ht_[-1][2]; cheio, vazio = [perto(rgb[128 + 48 + k], listas[zc]) + 1 for k in (int(PECAS[-1][1][0, 0]) | 8, int(PECAS[-1][1][0, 0]))]; print("carga", PECAS[-1][1][:3].tolist())
    (M7/"dados/motos.bin").write_bytes(blob); (M7/"dados/placar.bin").write_bytes(hud)
    with open(M7/"dados/motos_tab.s", "w") as f:
        f.write("    .globl motos_tam_g, motos_alt, motos_tam, motos_molde, motos_tab, motos_larg, placar_tab, placar_blocos\n    .align 2\nmotos_tab:\n" + "".join("    .long motos_blocos+%d\n" % o for o in tab) + "motos_larg: .byte " + ",".join(map(str, LARG + LARG_G + LARG_X + [b[0] * 8 for b in BL_T] * 2)) + "\nmotos_alt: .byte " + ",".join(str(-(-round(w * p) // 8)) for l, p in ((LARG, .75), (LARG_G, .875)) for w in l) + ",5,5,6,7,6,7" + "\nmotos_tam_g: .byte " + ",".join(str(12 + min(range(5), key=lambda i: abs(LARG_G[i] - w))) for w in range(64)) + "\nmotos_tam: .byte " + ",".join(str(min(range(12), key=lambda i: abs(LARG[i] - w))) for w in range(64)) + "\n    .align 2\nmotos_molde:\n" + "".join([molde(w) for w in LARG] + [molde(w, .875) for w in LARG_G] + [molde(w, h / w) for w, h in zip(LARG_X, ALT_X)] + moldes_t) + "\nplacar_tab:\n" + "".join("    .word %d,%d    /* %s */\n" % (0x8000 | (z + 2) << 13 | o, s << 8, n) for n, o, z, s in ht_) + "    .align 2\n")
    with open(M7/"dados/placar_id.h", "w") as f:
        f.write("// feito por ferramentas/motos.py\n" + "".join("#define P_%s %d\n" % (n.upper(), i) for i, (n, *_ ) in enumerate(ht_)) + "#define PLACAR_BLOCOS %d\n" % (len(hud) // 32))
    cor = lambda a, l: np.concatenate([[[40, 40, 40]], MD[l] * 36])[a].astype("uint8"); w = Image.new("RGB", (52 * 12, 40 * 8 + 20))
    for i, a in enumerate(fig): w.paste(Image.fromarray(cor(a, listas[0] if i < 72 else listas[1])), (i % 12 * 52, i // 12 * 40)) if i < 96 else None
    g = Image.new("RGB", (5 * 52, 14 * 42)); [g.paste(Image.fromarray(cor(a, listas[i // 35])), (i % 5 * 52, i // 5 * 42)) for i, a in enumerate(fig[96:166])]; g.save(OUT/"motos_giro.png")
    x = 0
    for n, a, p in PECAS:
        z = next(q[2] for q in ht_ if q[0] == n); w.paste(Image.fromarray(cor(tr(a, p, listas[z]), listas[z])), (x, 322)); x += a.shape[1] + 2
    w.resize((w.width * 2, w.height * 2), 0).save(OUT/"motos.png"); print("placar: %d blocos" % (len(hud) // 32))

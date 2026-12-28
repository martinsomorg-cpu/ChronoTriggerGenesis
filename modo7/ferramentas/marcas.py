"""Marcas brancas da pista (faixa, pocas de luz): viram sprites de brilho normal por cima do chao, que fica na sombra."""
import base
from pista import *
def junta(m):
    """Partes ligadas (vizinhanca de 2 pontos) de uma mascara: [(ys, xs)]."""
    pts = set(zip(*[v.tolist() for v in np.nonzero(m)])); out = []
    while pts:
        p = [pts.pop()]; g = []
        while p:
            y, x = p.pop(); g.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-2, -1, 0, 1, 2):
                    q = (y + dy, x + dx)
                    if q in pts: pts.remove(q); p.append(q)
        a = np.array(g); out.append((a[:, 0], a[:, 1]))
    return out
def tela_i(T, y0, u):
    """Indices do SNES na tela (224 x 256), como o motor mostra, com a camera em u (0..511)."""
    K, cy = camera(y0); im = np.full((224, 256), -1); el = {}
    for r in range(1, 224 - y0):
        rs = [r] if r < 24 else [r // 2 * 2, r // 2 * 2 + 1]
        n, d = medidas(y0, rs); a = K * 255 // (r + 24); Y = (((-a * (r + 1 - cy)) >> 8) + cy) & 1023
        k = ((-u & 511) * n // 512 + d + np.arange(256)) % n; im[y0 + r] = T[Y, (-(k * 512 // n)) & 511]
    return im
def medidas(y0, rs):
    A = sum(camera(y0)[0] * 255 // (q + 24) for q in rs) / len(rs); n = periodo(A); return n, (acerto(int(A), n) - 127) % n
def anda(y0, r):
    """Quanto a linha do chao sobe (em 1/16 de linha) para cada linha que o horizonte desce: a marca nao espera a troca da parada."""
    def acha(h):
        K, cy = camera(h); return min(range(1, 224), key=lambda q: abs((-(K * 255 / (q + 24)) * (q + 1 - cy)) / 256 + cy - alvo) if q < cy else 1e9)
    K, cy = camera(y0); alvo = (-(K * 255 / (r + 24)) * (r + 1 - cy)) / 256 + cy
    return int(round((acha(y0 + 10) - acha(y0 - 10)) * 16 / 20))
def entrada(r): return r - 1 if r < 24 else SOLTAS + (r - 24) // 2
def marcas(T, y0, pal, folga=3, menor=5):
    """[(entrada, linha do alto, posicao na linha pronta, larg, alt em blocos, [3 desenhos])]: um desenho para cada terco da tela, pois a perspectiva entorta."""
    L = {}; vistos = {}; out = []
    for u in range(0, 512, 16):
        im = tela_i(T, y0, u); m = np.isin(im, BRANCOS)
        for ys, xs in junta(m):
            if xs.min() == 0 or xs.max() == 255 and np.ptp(xs) < 250: continue
            if len(ys) < menor: continue
            meio = (int(ys.min()) + int(ys.max())) // 2 - y0; rs = [meio] if meio < 24 else [meio // 2 * 2, meio // 2 * 2 + 1]
            n, d = medidas(y0, rs); lin = xs[ys == meio + y0]
            if not len(lin): lin = xs
            k = lambda x: ((-u & 511) * n // 512 + d + x) % n
            centro = (int(lin.min()) + int(lin.max())) / 2; ch = k(centro) / n
            j = next((j for j in vistos if abs(j[0] - meio) <= 2 and min(abs(j[1] - ch), 1 - abs(j[1] - ch)) * n < 6), None)
            if j is None: j = (meio, ch); vistos[j] = []
            vistos[j].append((centro, u, ys - y0, xs, im[ys, xs], n, d, rs[0], lin.min(), lin.max()))
    for (meio, ch), v in sorted(vistos.items()):
        larg = max(np.ptp(a[3]) for a in v) + 1; n = v[0][5]
        base_ = min(v, key=lambda a: abs(a[0] - 127)); topo = min(int(a[2].min()) for a in v); alt = max(int(a[2].max()) for a in v) - topo + 1
        cc = [min(v, key=lambda a: abs(a[0] - q)) for q in (42, 127, 212)]
        ini, fim = int(base_[8]) - folga, int(base_[9]) + folga + 1; ht = -(-alt // 8); x = ini
        esq = min(int(a[3].min() - a[0]) for a in cc) + base_[0]; dir_ = max(int(a[3].max() - a[0]) for a in cc) + base_[0] + 1
        ini, fim = int(np.floor(esq)), int(np.ceil(dir_)); x = ini
        while x < fim:
            wt = min(4, -(-(fim - x) // 8)); des = []
            for (centro, u, ys, xs, cor, *_r) in cc:
                # janela deste pedaco na camera desta amostra; pedacos longos usam a amostra em que ELES ficam no terco certo
                g = np.zeros((ht * 8, wt * 8), int); X = np.round(xs - centro + base_[0] - x).astype(int); ok = (X >= 0) & (X < wt * 8); g[(ys - topo)[ok], X[ok]] = pal[cor[ok], (ys - topo)[ok] + X[ok] & 1]
                des.append(g)
            u0 = base_[1]; k0 = ((-u0 & 511) * n // 512 + base_[6] + x) % n
            out.append((entrada(base_[7]), topo, int(k0 + .5) % n, wt, ht, des)); x += wt * 8 - 1                       # 1 ponto por cima do vizinho: o arredondamento nao abre fresta
    return out
def uma(a): return marcas(*a)
if __name__ == "__main__":
    from trama import SALTO_CEU
    T, rgb = textura(), cores_snes(); D = M7/"dados"
    val = lambda w: int(np.argmin([abs(palavra(p) - w) for p in range(512)])); w = np.frombuffer((D/"ceu_cor.bin").read_bytes(), ">u2")
    ceu = [val(int(x)) for x in w[1:]]; pal = pares(lab(rgb / 31), ceu, SALTO_CEU, tom=1.5)
    lin, blob, ptr = [], bytearray(), []
    from multiprocessing import Pool
    with Pool(4) as p: todas = p.map(uma, [(T, y0, pal) for y0 in PARADAS])
    for y0, ms in zip(PARADAS, todas):
        id_, bl = {}, bytearray(); ptr.append((len(lin), len(ms), len(blob)))
        for e, r, u, wt, ht, des in ms:
            ts = []
            for g in des:
                b = b"".join((g[y*8:y*8+8, x*8:x*8+8].reshape(-1)[0::2] << 4 | g[y*8:y*8+8, x*8:x*8+8].reshape(-1)[1::2]).astype(np.uint8).tobytes() for x in range(wt) for y in range(ht))
                if b not in id_: id_[b] = len(bl) // 32; bl += b
                ts.append(id_[b])
            lin.append("    .word %d\n    .byte %d,%d,%d,%d,%d,%d\n    .word %d\n" % (u, e, r, (wt - 1) << 2 | ht - 1, *ts, anda(y0, r)))
        blob += bl; ptr[-1] += (len(bl) // 32,); print(y0, "marcas", len(ms), "blocos", len(bl) // 32)
    (D/"marcas.bin").write_bytes(blob)
    with open(D/"marcas_tab.s", "w") as f:
        f.write("    .globl marcas_tab\n    .align 2\nmarcas_tab:\n" + "".join("    .long marcas_lista+%d,marcas_blocos+%d\n    .word %d,%d\n" % (a * 10, c, b, d) for a, b, c, d in ptr) + "marcas_lista:\n" + "".join(lin))

"""Sprites de uma gravacao de ferramentas/filme.py: junta os do SNES que se encostam em figuras inteiras, sem repetir nenhuma.  separa(n, de, ate, fica) -> figuras, listas"""
from base import *
import numpy as np
def tiles_obj(z, k, cache={}):
    v = z["vram"]; e = v[v[:, 0] <= k]; ult = {}
    for q, b, i in e: ult[int(b)] = int(i)
    base_ = (int(z["reg"][k][1]) & 7) << 14; pag = tuple(ult[(base_ // 1024 + j) % 64] for j in range(16)); r = cache.get(pag)
    if r is None:
        d = np.concatenate([z["paginas"][p] for p in pag]).reshape(512, 32); b = np.unpackbits(d.reshape(512, 2, 8, 2), axis=-1, bitorder="big").reshape(512, 2, 8, 2, 8)
        r = cache[pag] = (b[:, 0, :, 0] | b[:, 0, :, 1] << 1 | b[:, 1, :, 0] << 2 | b[:, 1, :, 1] << 3).astype(np.uint8)
    return r
def troca_pag(z): return np.unique(z["vram"][:, 0])
def separa(z, de, ate, serve, texto=lambda s: False):
    """serve(sprite) diz se o sprite entra. Devolve as figuras (altura x largura, valores paleta*16+cor) e, por quadro, a lista [(figura, x, y)] do fundo para a frente."""
    figs, chave, listas, memo = [], {}, [], {}; tq = troca_pag(z)
    for k in range(de, ate):
        L = [tuple(int(v) for v in s) for s in z["oam"][k] if -16 < s[0] < 256 and (s[1] < 224 or s[1] > 240) and serve(s)]
        ep = int(np.searchsorted(tq, k, "right")); c = (ep, tuple(L))
        if c in memo: listas.append(memo[c]); continue
        n = len(L); t = tiles_obj(z, k); T = [16 if s[7] else 8 for s in L]; Y = [s[1] - 256 if s[1] > 240 else s[1] for s in L]; G = []
        for i in range(n):              # na ordem da lista: continua a figura enquanto encosta nela sem cobrir nenhum pedaco dela
            toca = lambda j, f: L[i][6] == L[j][6] and L[i][0] < L[j][0] + T[j] + f and L[j][0] < L[i][0] + T[i] + f and Y[i] < Y[j] + T[j] + f and Y[j] < Y[i] + T[i] + f
            if texto(L[i]):              # letras: a tela de texto inteira e uma figura so
                q = [g for g in G if texto(L[g[0]]) and any(toca(j, 9) for j in g)]; r_ = [j for g in q for j in g] + [i]; G = [g for g in G if g not in q] + [r_]
            elif G and not texto(L[G[-1][0]]) and any(toca(j, 9) for j in G[-1]) and not any(toca(j, 0) for j in G[-1]): G[-1].append(i)
            else: G.append([i])
        r = []
        for m in reversed(G):
            x0, y0 = min(L[i][0] for i in m), min(Y[i] for i in m); im = np.zeros((max(Y[i] + T[i] for i in m) - y0, max(L[i][0] + T[i] for i in m) - x0), np.uint8)
            for i in reversed(m):
                a, _, hf, vf, nn, _, p, b = L[i]; bl = t[nn] if not b else np.block([[t[nn], t[(nn & 0x1F0 | nn + 1 & 15)]], [t[nn + 16 & 511], t[(nn + 16 & 0x1F0 | nn + 1 & 15)]]])
                if hf: bl = bl[:, ::-1]
                if vf: bl = bl[::-1]
                w = im[Y[i] - y0:Y[i] - y0 + T[i], a - x0:a - x0 + T[i]]; w[bl > 0] = bl[bl > 0] + p * 16
            if not im.any(): continue
            ys, xs = np.nonzero(im); im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; x0 += int(xs.min()); y0 += int(ys.min()); h = (im.shape, im.tobytes())
            if h not in chave: chave[h] = len(figs); figs.append(im)
            r.append((chave[h], x0, y0))
        memo[c] = tuple(r); listas.append(memo[c])
    return figs, listas

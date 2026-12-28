"""Converte a pista: para cada parada da camera e cada linha da tela, a linha da textura ja esticada para aquela distancia.
Tudo sai da ROM (dados_rom.py) e das contas do programa da corrida: escala = A00*255 / (linha - horizonte + 24)."""
import base
from base import *
import numpy as np
from dados_rom import textura, cores as cores_snes, bloco
from trama import pares, procura
from cores import lab, SOMBRA, LAB_SOMBRA, CLARO, escolhe, palavra, MD
BRANCOS = [17, 19, 20]                              # cores da faixa branca, que viram sprites de brilho normal (marcas.py)
PARADAS = [56, 61, 66, 71, 76, 82, 87]
import os
SALTO = float(os.environ.get("SALTO", ".25"))
def camera(y0):
    """(A00, cy) da corrida com o horizonte na linha y0 (55 a 87)."""
    return 0x60 + y0 - 56, 224 - y0
def linhas(y0):
    """[(linha da tela, linha da textura, escala 8.8)] do horizonte para baixo."""
    K, cy = camera(y0); out = []
    for y in range(y0 + 1, 224):
        A = K * 255 // (y - y0 + 24)
        Y = ((-A * (y + 1 - y0 - cy)) >> 8) + cy
        out.append((y, Y & 1023, A))
    return out
ESCURO = [14 - r // 2 for r in range(28)]           # o SNES escurece as linhas junto do horizonte (cor fixa subtraida, 2 linhas por grau; conferido na foto)
def escurece(rgb, r):
    return np.maximum(0, rgb - (ESCURO[r] if r < len(ESCURO) else 0))
def confere():
    import pickle
    d = pickle.load(open(OUT/"cam_turbo.pkl", "rb")); s13 = lambda a: ((np.asarray(a) & 0x1FFF) ^ 0x1000) - 0x1000; vistos = set()
    for q in range(222, 2700):
        x = d[q]; y0 = int(np.argmax(x["modoL"] == 7)) 
        if y0 in vistos: continue
        vistos.add(y0); cy = x["centro"][1]
        for c in (0, -1, 1):
            L = linhas(y0 + c) if 40 < y0 + c < 100 else []
            a = [abs(int(x["abcd"][y, 3])) for y, _, _ in L]; b = [A for _, _, A in L]
            e = np.abs(np.array(a) - b)
            if e[3:].max() < 9: print("horizonte", y0, "deslocado", c, "erro maximo da escala (1/256):", e[2:].max(), "medio %.2f" % e[2:].mean(), "cy", cy, 224 - y0 - c); break
        else: print("horizonte", y0, "NAO bate", a[3:9], b[3:9])
def tela(y0, cx, T, rgb, tab=None, xad=None):
    """Simula a pista na tela (224 x 256 x 3, 0..1). tab = cor final por (r, indice)."""
    im = np.zeros((224, 256, 3))
    x = np.arange(256)
    for y, Y, A in linhas(y0):
        X = ((-A * (x - 127)) >> 8) + cx & 511
        k = T[Y, X]; r = y - y0
        im[y] = (tab[-1][k] if xad is None or r >= len(xad) and len(xad) == len(ESCURO) else xad[min(r, len(xad) - 1)][k, x + r & 1]) if tab is not None else escurece(rgb, r)[k] / 31
    return im
def histograma(T, rgb):
    """Quanto cada cor (ja escurecida) aparece na tela, em todas as posicoes da pista."""
    from collections import Counter
    h = Counter()
    for y0, p in ((56, 4), (71, 1), (85, 1)):
        for y, Y, A in linhas(y0):
            u, n = np.unique(T[Y], return_counts=True)
            for a, b in zip(u, n): h[tuple(escurece(rgb, y - y0)[a])] += b * p
    c = np.array(list(h)); return c, np.array([h[tuple(x)] for x in c], float)
def periodo(A):
    """Pontos de uma volta da linha esticada, em multiplo de 8 (o anel anda de 8 em 8)."""
    return int(round(512 * 256 / A / 8)) * 8
def acerto(A, n):
    """Pontos a somar na posicao para cair onde o SNES arredonda: experimenta e fica com o melhor."""
    x = np.arange(256); er = []
    for b in range(4):
        e = 0
        for cx in range(0, 512, 37):
            X = (-A * (x - 127) >> 8) + cx & 511; k = (x + ((-cx & 511) * n >> 9) - 127 + b) % n
            d = np.abs(X - ((-(k * 512 // n)) & 511)); e += np.minimum(d, 512 - d).sum()
        er.append(e)
    return int(np.argmin(er))
SOLTAS, ENTRADAS = 23, 96                                                     # linhas 1 a 23 sozinhas; 24 a 169 em pares, que dividem a mesma posicao
def trama(P, rgb):
    """Cada cor do SNES, em cada grau de escurecido (o ultimo e o chao claro), vira um par de cores em xadrez. [r][indice][0 ou 1]"""
    return np.stack([pares(lab(escurece(rgb, r) / 31), P, SALTO, True) for r in range(len(ESCURO) + 1)])
def paleta(T, rgb):
    c, h = histograma(T, rgb); k = np.argsort(-h)[:400]; return procura(lab(c[k] / 31), h[k], SALTO, True)
def converte(T, rgb, P, saida):
    """Grava os arquivos do motor: linhas esticadas (4 bits por ponto), tabela por parada e linha, e as cores."""
    blob, onde, tabela = bytearray(), {}, []
    xad = trama(P, rgb)
    for y0 in PARADAS:
        K, cy = camera(y0)
        for e in range(ENTRADAS):
            rs = [e + 1] if e < SOLTAS else [24 + 2 * (e - SOLTAS), 25 + 2 * (e - SOLTAS)]
            if y0 + rs[0] > 231: tabela.append((0, 0, 0)); continue
            As = [K * 255 // (r + 24) for r in rs]; A = sum(As) / len(As); n = periodo(A); b = []
            t = max(n + 64, 264); X = (-(np.arange(t) % n * 512 // n)) & 511      # a tela mostra a textura espelhada; uma volta e mais 64 pontos (m7_anel.s le o resto do comeco)
            for r, a in zip(rs, As):
                Y = (((-a * (r + 1 - cy)) >> 8) + cy) & 1023
                v = xad[min(r, len(ESCURO))][T[Y, X], np.arange(t) + r & 1]; b.append((v[0::2] << 4 | v[1::2]).astype(np.uint8).reshape(-1, 4))
            b = np.stack(b, 1).tobytes()                                        # par: 4 bytes de uma linha, 4 da outra
            if b not in onde: onde[b] = len(blob); blob += b
            tabela.append((onde[b], n, (acerto(int(A), n) - 127) % n))
    (saida / "pista_linhas.bin").write_bytes(blob)
    with open(saida / "pista_tab.s", "w") as f:
        f.write("    .globl pista_tab\n    .align 2\npista_tab:\n")
        for o, n, b in tabela: f.write("    .long %s\n    .word %d,%d\n" % ("pista_linhas+%d" % o if n else "0", n, b & 0xFFFF))
    (saida / "pista_cor.bin").write_bytes(b"".join(int(x).to_bytes(2, "big") for x in [0] + [palavra(p) for p in P]))
    return len(blob)
if __name__ == "__main__":
    import sys
    if "confere" in sys.argv: confere()
    T, rgb = textura(), cores_snes()
    from PIL import Image
    P = paleta(T, rgb); xad = trama(P, rgb)
    print("cores (sombra)", [tuple(int(v) for v in MD[p]) for p in P])
    np.savez(M7/"dados/paleta.npz", P=P, xad=xad); print("linhas prontas: %d KB" % (converte(T, rgb, P, M7/"dados") // 1024))
    q = np.concatenate([[[0, 0, 0]], SOMBRA[P]])[xad]
    f = [np.hstack([tela(y0, cx, T, rgb), tela(y0, cx, T, rgb, q[:, :, 0], q)]) for y0, cx in ((56, 60), (56, 330), (85, 200))]
    Image.fromarray((np.vstack(f) * 255).astype("uint8")).resize((1024, 1344), 0).save(OUT/"sim_pista.png")

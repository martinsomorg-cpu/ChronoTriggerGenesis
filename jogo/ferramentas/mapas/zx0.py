"""Compressor no formato ZX0 (de Einar Saukas, v2), escrito do zero: a escolha e exata em custo de bits para (posicao, ultima distancia).  python zx0.py ENTRADA SAIDA [janela]
Programacao dinamica: por distancia guarda o melhor estado que terminou em copia com ela, e o que terminou em literal. As contas de todas as distancias saem juntas (numpy)."""
import sys
from pathlib import Path
import numpy as np

INF = 1 << 30
G = np.array([0] + [2 * int(v).bit_length() - 1 for v in range(1, 65537)], np.int32)


def escolhe(D, janela):
    """[(posicao onde termina, distancia; 0 = literal)], do comeco ao fim, com o menor numero de bits"""
    N = len(D); W = min(janela, 32640); D = np.frombuffer(D, np.uint8); o_ = np.arange(W + 1); longe = G[((np.maximum(o_, 1) - 1) >> 7) + 1] + 8
    li, lb, lc = np.zeros(W + 1, np.int32), np.full(W + 1, INF, np.int32), np.zeros(W + 1, np.int32)               # termina em literal: onde, quantos bits, a copia de antes
    ci, cb, cn = np.zeros(W + 1, np.int32), np.full(W + 1, INF, np.int32), np.zeros(W + 1, np.int32); ci[1], cb[1] = -1, -1      # termina em copia: onde, quantos bits, o numero dela
    vezes = np.zeros(W + 1, np.int32); ob = np.zeros(N, np.int32); otimo = [None] * N; base = [0]; P = [(np.array([1]), np.array([-1]), np.array([0]))]; n = 1
    for i in range(N):
        mo = min(max(i, 1), W); igual = np.zeros(mo + 1, bool)
        if i: igual[1:] = D[i - mo:i][::-1] == D[i]
        v = np.full(mo + 1, INF, np.int32); m = np.flatnonzero(igual)
        s = np.flatnonzero(~igual[1:] & (cb[1:mo + 1] < INF)) + 1; vezes[1:mo + 1][~igual[1:]] = 0
        if len(m):
            tem = lb[m] < INF; a = np.where(tem, lb[m] + 1 + G[np.where(tem, i - li[m], 1)], INF); c1, c2 = li[m].copy(), lc[m].copy()
            vezes[m] += 1; k = vezes[m]; x = int(k.max()); b = np.full(len(m), INF, np.int32)
            if x > 1:                                       # o melhor tamanho ate cada um: o mais barato, e no empate o maior
                q = ob[i - x:i - 1][::-1] + G[1:x]; t = np.minimum.accumulate(q); melhor = np.maximum.accumulate(np.where(q == t, np.arange(2, x + 1), 0))
                w = k > 1; l = np.ones(len(m), int); l[w] = melhor[k[w] - 2]; b[w] = (ob[i - l] + longe[m] + G[l - 1])[w]; nova = b < a; c1[nova] = l[nova] - i - 1; c2[nova] = 0
            r = np.minimum(a, b); f = r < INF; mf = m[f]
            cb[mf], ci[mf], cn[mf] = r[f], i, n + np.arange(len(mf)); v[mf] = r[f]
            base.append(n); P.append((mf.astype(np.int16), c1[f], c2[f])); n += len(mf)
        else: base.append(n); P.append(None)
        if len(s): z = i - ci[s]; lb[s] = cb[s] + 1 + G[z] + z * 8; li[s] = i; lc[s] = cn[s]; v[s] = lb[s]
        j = int(v.argmin()); ob[i] = v[j]; otimo[i] = (True, int(cn[j])) if igual[j] else (False, int(lc[j]))
    base = np.array(base); L = []; i, (copia, r) = N - 1, otimo[N - 1]
    while True:                                             # de tras para a frente, pelos estados escolhidos
        if not copia: L.append((i, 0))
        if r == 0: break
        q = int(np.searchsorted(base, r, "right")) - 1; d, c1, c2 = (int(x[r - base[q]]) for x in P[q]); L.append((q - 1, d & 0xFFFF))
        if c1 < 0: i = -1 - c1; copia, r = otimo[i]
        else: i, copia, r = c1, False, c2
    return L[::-1]


def aperta(D, janela=32640):
    L = escolhe(D, janela); fora = bytearray(); bi = mascara = 0; volta = False; pos = 0; ultima = 1; antes = -1; literal = False

    def bit(v):
        nonlocal bi, mascara, volta
        if volta: fora[-1] |= bool(v); volta = False; return
        if not mascara: mascara = 128; bi = len(fora); fora.append(0)
        if v: fora[bi] |= mascara
        mascara >>= 1

    def gama(v, inv=False):
        i = 1 << (v.bit_length() - 1)
        while i := i >> 1: bit(0); bit(bool(v & i) != inv)
        bit(1)
    for k, (i, d) in enumerate(L):
        n = i - antes; antes = i
        if not d:
            if k: bit(0)
            gama(n); fora += D[pos:pos + n]
        elif d == ultima and literal: bit(0); gama(n)
        else: bit(1); gama(((d - 1) >> 7) + 1, True); fora.append((127 - ((d - 1) & 127)) << 1); volta = True; gama(n - 1); ultima = d
        pos += n; literal = not d
    bit(1); gama(256, True); return bytes(fora)


if __name__ == "__main__":
    e, s = Path(sys.argv[1]).read_bytes(), Path(sys.argv[2]); s.write_bytes(aperta(e, int(sys.argv[3]) if len(sys.argv) > 3 else 32640))

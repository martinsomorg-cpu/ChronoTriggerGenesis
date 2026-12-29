"""Completa amostras.py: o instrumento 16 do programa de som (onda de pulso que ele mesmo desenha na memoria) e as amostras sem altura definida (batidas), que davam erro."""
import os
import sys, numpy as np; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import amostras as A
if not hasattr(A, "SEM_ALTURA"):
    A.VENTO = {A.FIXA + k for k in (4, 6, 7, 8)}; A.SEM_ALTURA = set(A.VENTO); A.FIXAS[16] = (0x1DC2, 0x1DC2, 0xE1, 0x00); _brr, _dados = A.brr, A.dados
    def volta_do_zero(n):
        """a amostra repete desde o comeco? (la o 0 queria dizer 'toca uma vez so')"""
        p = (A.ROM[0x70AEA + 3 * n] | A.ROM[0x70AEB + 3 * n] << 8 | (A.ROM[0x70AEC + 3 * n] - 0xC0) << 16) + 2 if n < A.FIXA else 0x740B6 + A.FIXAS[n - A.FIXA][0] - 0x4700
        while not A.ROM[p] & 1: p += 9
        return bool(A.ROM[p] & 2)
    A.volta_do_zero = volta_do_zero
    def brr(n):
        x, l = (np.array([0.] * 16 + [28672.] * 16) - 14336., 0) if n == A.FIXA + 16 else _brr(n)
        if not l and (n == A.FIXA + 16 or volta_do_zero(n)): x, l = np.concatenate([x, x]), len(x)
        return x, l
    A.brr = brr
    def dados(n):
        a, b = (A.ROM[0x70C20 + 2 * n], A.ROM[0x70C21 + 2 * n]) if n < A.FIXA else A.FIXAS[n - A.FIXA][2:]
        if n == A.FIXA + 16: return 75 + 12 * np.log2((a + b / 256) / 256 + (a < 128)), 1 / 32., 14336 * 4 / np.pi
        if n in A.SEM_ALTURA: x = brr(n)[0]; return 75 + 12 * np.log2((a + b / 256) / 256 + (a < 128)), 1 / 64., float(np.sqrt((x ** 2).mean() * 2))      # as de vento (amostras.brr): sopro, nunca uma nota afinada
        try: return _dados(n)
        except StopIteration: A.SEM_ALTURA.add(n); x = brr(n)[0]; return 75 + 12 * np.log2((a + b / 256) / 256 + (a < 128)), 1 / 64., float(np.sqrt((x ** 2).mean() * 2))
    A.dados = dados
    from functools import lru_cache
    @lru_cache(None)
    def forca(n):
        """tamanho da onda como o ouvido a recebe (o 1o harmonico engana quando a amostra quase nao o tem)"""
        x, l = brr(n); y = x[l:] if l else x[:8000]; return float(np.sqrt((y ** 2).mean() * 2))
    A.forca = forca

"""Quadro que pisca: um quadro muito diferente do anterior E do seguinte, que sao parecidos entre si (na 26 so as 96 linhas de cima: o painel treme em todo quadro, como no SNES).  python pisca.py CENA quadros [corrida]  -> PISCA e a lista (quadro, linha do fim do programa...)"""
import sys
CENA_, N_ = sys.argv[1], int(sys.argv[2])
from md import *
import numpy as np
u = lambda s, o=0: C.c_uint16.from_address(ram + simb[s] + o)
def fb(): i, w, h, p = est["img"]; x = np.frombuffer(i, "<u2").reshape(h, p // 2)[:224, :256].astype(int); return np.stack([x >> 11, x >> 6 & 31, x & 31], -1).reshape(28, 8, 32, 8, 3).mean((1, 3)) * 8
for _ in range(45): u("pede_cena").value = int(CENA_, 16); roda(1)
u("pede_cena").value = 0; B = []; I = []
for k in range(N_): roda(1); B.append(fb()); I.append((u("giro_imagens").value, u("vtimer", 2).value - u("filme_t0").value & 0xFFFF, u("giro_gasto").value, u("fim_vint").value))
B = np.stack(B); B = B[:, :12] if CENA_ == "26" else B; d1 = np.abs(B[1:] - B[:-1]).mean(-1); d2 = np.abs(B[2:] - B[:-2]).mean(-1); s = (np.minimum(d1[:-1], d1[1:]) - d2).clip(0).mean((1, 2)); q = np.nonzero(s > 1.2)[0] + 1
print("PISCA", CENA_, len(q), "de", N_, [(int(k), round(float(s[k - 1]), 1), I[k - 1], I[k], I[k + 1]) for k in q[:14]])

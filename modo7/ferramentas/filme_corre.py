"""Um filme inteiro no Mega: imagens por segundo, folga e retratos. python filme_corre.py NN saida.npz [passo] (CTMD_ROM e CTMD_SIMB escolhem a ROM)"""
import sys
from md import *
import numpy as np, filme_md
n, sai = sys.argv[1], sys.argv[2]; passo = int(sys.argv[3]) if len(sys.argv) > 3 else 60
v16 = lambda s, o=0: C.c_uint16.from_address(ram + simb[s] + o)
P, V, Z, I = v16("pede_cena"), v16("vtimer", 2), v16("filme_t0"), v16("giro_imagens")
def foto(): i, w, h, p = est["img"]; return np.frombuffer(i, "<u2").reshape(h, p // 2)[:224, :256].copy()
for _ in range(45): P.value = int(n, 16); v16("filme_pula").value = 0; roda(1)
P.value = 0; q = filme_md.FILMES[n]["partes"]; N = q[-1][2] - q[0][1]; F, T, im, ant = [], [], [], I.value; volta = 0; mais = []
while True:
    t = V.value - Z.value & 0xFFFF
    if t >= N - 2: break
    if I.value != ant: im.append(t); ant = I.value
    if t % passo == 0 and (not T or T[-1] != t): F.append(foto()); T.append(t)
    roda(1); d = (V.value - Z.value & 0xFFFF) - t
    if d != 1: mais.append((t, d))
np.savez_compressed(sai, f=np.array(F), t=np.array(T), im=np.array(im)); x = q[0][1]
for tp, a, b in q:
    if tp in ("giro", "ampliado"): k = sum(a - x <= t < b - x for t in im); print(f"FILME {n} {tp} {a}-{b}: {k * 60 / (b - a):.1f} imagens/s")
print("FILME saltos do relogio", len(mais), mais[:5])

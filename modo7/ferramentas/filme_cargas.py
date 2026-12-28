"""Cada figura do filme chega a memoria de video antes de aparecer?  python filme_cargas.py NN"""
import sys, pickle
from md import *
import filme_md
n = sys.argv[1]; v16 = lambda s, o=0: C.c_uint16.from_address(ram + simb[s] + o); P, V, Z, K = v16("pede_cena"), v16("vtimer", 2), v16("filme_t0"), v16("filme_carga"); p = pickle.loads((OUT/f"filme_{n}.pkl").read_bytes()); U = sorted(((u[0], u[5], p["quando"][u[1]] if u[1] < 9999 else 9**5, u[2]) for u in p["usos"]), key=lambda u: u[0])
for _ in range(45): P.value = int(n, 16); v16("filme_pula").value = 0; roda(1)
P.value = 0; q = filme_md.FILMES[n]["partes"]; N = q[-1][2] - q[0][1]; feito = {}; ant = 0
while (V.value - Z.value & 0xFFFF) < N - 2:
    roda(1); t = V.value - Z.value & 0xFFFF
    for i in range(ant, K.value): feito[i] = t
    ant = max(ant, K.value)
f = sorted(((U[i][2] if U[i][0] else 9**5) - t, i, U[i][1]) for i, t in feito.items())
print(f"CARGAS {n}: {len(feito)} de {len(U)}; menor folga {f[0][0]} quadros (figura de {f[0][2]} blocos, quadro {U[f[0][1]][0]}); atrasadas {sum(x[0] < 0 for x in f)}")

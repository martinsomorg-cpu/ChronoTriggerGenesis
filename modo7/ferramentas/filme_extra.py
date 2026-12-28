"""O que ferramentas/filme.py nao guarda: rolagem dos planos em cada quadro e as velocidades das estrelas (RAM 0B00, 0B02, 0B04).  python filme_extra.py NN quadros musica [espera] -> out/extra_NN.npz"""
import base, sys, numpy as np
from base import *
from corre import liga, poe
from rom import Roteiro, Cena
from ppu import Quadro
n, N, mus = int(sys.argv[1], 16), int(sys.argv[2]), int(sys.argv[3]); o = liga(n); fim = len(Roteiro(Cena(o.u16(0x100)).roteiro).dados); poe(o, 0x12001 + fim, [0xEA, mus, 0xFF, n, 0, 0]); H, E = [], []; e0 = None
for k in range(N):
    o.roda(1); Q = Quadro(o.estado()); H.append(list(Q.h[:4]) + list(Q.v[:4])); E.append([int(o.u8(0xB00 + i)) for i in range(8)])
    if e0 is None and any(s[4] in range(96, 112) and s[6] == 1 and s[1] < 224 for s in Q.oam): e0 = [int(o.u8(0xC00 + i)) for i in range(0x300)]
np.savez_compressed(OUT / f"extra_{n:02X}.npz", hv=np.array(H), vel=np.array(E, np.uint8), estrelas=np.array(e0 or [], np.uint8)); print("extra", n, N)

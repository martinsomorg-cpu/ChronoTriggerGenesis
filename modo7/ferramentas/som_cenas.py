"""O que cada cena de Mode 7 manda para o som no SNES: escuta os pedidos (7E1E00-03, chamada C70004) e as portas do APU, quadro a quadro -> out/som_cenas.txt"""
import base, sys
from base import *
from corre import liga
def escuta(n, N):
    o = liga(n); ant = None; L = []
    for k in range(N):
        o.roda(1); a = [o.u8(0x1E00 + i) for i in range(4)]
        if a != ant: L.append(f"{k}:{' '.join('%02X' % x for x in a)}"); ant = a
    return L
if __name__ == "__main__":
    with open(OUT/"som_cenas.txt", "a", encoding="utf8") as f:
        n, N = int(sys.argv[1], 16), int(sys.argv[2]); f.write(f"{n:02X} ({N} quadros): " + " | ".join(escuta(n, N)) + "\n")

"""Em que linha da TV acaba o trabalho do intervalo, quadro a quadro, com o chao girando (255 = linha 261, a ultima; depois disso o chao entorta).  python fim_vint.py [largada|vitoria]"""
import sys; QUAL = (sys.argv[1:] or ["largada"])[0]; sys.argv = sys.argv[:1]
from md import *
import ctypes as C, testar, collections
def campo(k, v):
    for q, b in enumerate(v.to_bytes(2, 'big')): C.c_uint8.from_address(testar.ram + ((simb['corrida'] + 2 * k + q) ^ 1)).value = b
if QUAL == "vitoria":
    roda(330); campo(3, 0xD000); campo(4, 7); campo(11, 0x1000); campo(12, 7)
    while not u16(simb["corrida"] + 2 * 45 + 4) and var("quadros") < 900: roda(1)
while not var("giro_imagens"): roda(1)
D = collections.Counter()
for q in range(196 if QUAL == "largada" else 700):
    roda(1); D[var("fim_vint")] += 1
ruim = sum(n for v, n in D.items() if v < 224 or v > 254); print("FIM_VINT", QUAL, "fora do intervalo:", ruim, "de", sum(D.values()), " os mais tarde:", sorted(((v if v >= 224 else v + 256), n) for v, n in D.items())[-5:])

"""Lista o roteiro de uma cena, com as falas. Uso: python ferramentas/ver_roteiro.py <cena> [-r para numero de roteiro] > out/rot.txt"""
import sys
from rom import Cena, DESVIO, Roteiro, fala
n = int(sys.argv[1])
r = Roteiro(n if "-r" in sys.argv else Cena(n).roteiro)
ent = {}
for o, fs in enumerate(r.funcoes):
    for f, p in enumerate(fs):
        ent.setdefault(p, []).append(f"obj{o}.f{f}")
tab = 0
for p in sorted(r.cmd):
    i = r.cmd[p]
    if p in ent:
        print("  == " + " ".join(ent[p][:6]))
    t = ""
    if i[0] == 0xB8:
        tab = i[1] | i[2] << 8 | i[3] << 16
    if i[0] in (0xBB, 0xC0, 0xC1, 0xC2, 0xC3, 0xC4):
        t = fala(tab & 0x3FFFFF, i[1])
    if i[0] in DESVIO:
        t = "-> %04X" % r.alvo(p, i)
    print("%04X %s %s" % (p, i.hex(" "), t))

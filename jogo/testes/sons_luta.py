"""SNES: que sons a luta pede e quando cada um e cortado (som 255 ou outro som). python testes/sons_luta.py estado quadros [aperta]"""
import sys; sys.path.insert(0, 'ferramentas')
from passeio import Passeio
o = Passeio(lider=1); o.restaura(open(sys.argv[1], 'rb').read()); N = int(sys.argv[2]); ant = None; L = []
for i in range(N):
    o.roda(1, *(['A'] if len(sys.argv) > 3 and i % 24 < 3 else []))
    s = (o.u8(0x1E00), o.u8(0x1E01), o.u8(0x1E02))
    if s != ant and s[1]: L.append((i, s))
    ant = s
from collections import defaultdict
D = defaultdict(list)
for (i, s), (j, t) in zip(L, L[1:]): D[0, s[1]].append((j - i, t[1]))
print(sys.argv[1], 'cena', o.u16(0x100), 'ids', [hex(o.u8(0xAF02 + k)) for k in range(8)])
for k in sorted(D): print('  cmd %02X som %3d vezes %2d ate o proximo' % (k[0], k[1], len(D[k])), D[k][:7])

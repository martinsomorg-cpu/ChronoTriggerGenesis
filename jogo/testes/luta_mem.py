"""SNES: a memoria dos lutadores num estado salvo no meio da luta. python testes/luta_mem.py estado [estado...]"""
import sys; sys.path.insert(0, 'ferramentas')
from passeio import Passeio
for f in sys.argv[1:]:
    o = Passeio(lider=1); o.restaura(open(f, 'rb').read()); o.roda(2); u = o.u8
    print(f, 'cena', o.u16(0x100))
    n = [k for k in range(11) if u(0xAEFF + k) != 255]; print(' vivos', n, 'ids', [hex(u(0xAEFF + k)) for k in n], 'herois', [u(0x2980 + k) for k in range(3)])
    for nome, a in (('x', 0x1D0C), ('y', 0x1D23), ('cx', 0x9708), ('cy', 0x9713), ('veloc', 0x98BF), ('periodo', 0x973F), ('x0', 0x975A), ('y0', 0x9765), ('x1', 0x9770), ('y1', 0x977B), ('A003', 0xA003), ('96F5', 0x96F5), ('dir', 0x96DB), ('9888', 0x9888), ('A08C', 0xA08C), ('A5CD', 0xA5CD), ('A5D8', 0xA5D8), ('A5AA', 0xA5AA), ('9FF7',0x9FF7)):
        print('  %-8s' % nome, [u(a + k) for k in n])
    ent = [o.u8(0x9853 + 2 * k) for k in range(8)]; print('  9853', ent, 'cam', o.u16(0x1D00), o.u16(0x1D02))

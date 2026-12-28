"""Estado de uma cena nos dois jogos, com a mesma historia: posicao de roteiro, tipo e memoria local. python testes/juiz_estado.py s|m CENA X Y QUADROS [objs]"""
import sys; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
L, c, x, y, q = sys.argv[1], *map(int, sys.argv[2:6]); obs = list(map(int, sys.argv[6].split(','))) if len(sys.argv) > 6 else range(40)
if L == 's':
    from entra_snes import entra
    o = entra(c, x, y); o.roda(q); u = o.u8
    for i in obs: print('est s obj', i, o.pos(i), 'tipo %x' % u(0x1100 + 2 * i), 'mostra %x' % u(0x1A81 + 2 * i), 'pc %x' % o.u16(0x1180 + 2 * i), 'pri', u(0x1C00 + 2 * i), 'atraso', u(0x1000 + 2 * i), 'vel', u(0x1A00 + 2 * i))
    print('est s local', {i: o.mem(0x200 + 2 * i) | o.mem(0x201 + 2 * i) << 8 for i in range(256) if o.mem(0x200 + 2 * i) | o.mem(0x201 + 2 * i)}); print('est s mem', {hex(i): o.mem(i) for i in range(512) if o.mem(i)})
else:
    sys.argv = ['x', 'nada']
    from luta import *
    from pathlib import Path as P_
    h = P_('out/juiz/historia.bin').read_bytes(); ate_o_quarto(); [poke8(simb['mem'] + i, v) for i, v in enumerate(h)]; entra(c, x, y, 0); roda(q); O = S_('obj'); T = t.var('tam_obj')
    for i in obs: b = O + T * i; print('est m obj', i, (t.s16(b) / 16, t.s16(b + 2) / 16), 'tipo %x' % u8(b + 6), 'mostra', u8(b + 7), 'pc %x' % u16(b + 36), 'pri', u8(b + 19), 'atraso', u8(b + 16), 'vel', u8(b + 13))
    m = simb['mem']; print('est m local', {i: u8(m + 0x200 + 2 * i) | u8(m + 0x201 + 2 * i) << 8 for i in range(256) if u8(m + 0x200 + 2 * i) | u8(m + 0x201 + 2 * i)}); print('est m mem', {hex(i): u8(m + i) for i in range(512) if u8(m + i)})

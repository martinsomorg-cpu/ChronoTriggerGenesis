"""parte 8: como testes/teste_menu.py, mas antes poe um inventario de teste (armas, elmo, Tonics...) e tira HP do Hero1
uso: python testes/teste_menu2.py estado.sta pasta seq..."""
import sys, ctypes as C; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
from pathlib import Path
import testar, md_estado
testar.BOT.update(L=10, X=9, R=11)
testar.core.retro_set_controller_port_device(0, 0x201)
E, P = sys.argv[1], Path(sys.argv[2]); P.mkdir(exist_ok=True)
md_estado.carrega(E)
def w8(a, v): C.c_uint8.from_address(testar.ram + (a ^ 1)).value = v
INV = [(0xD6, 1), (0xC6, 1), (0xC7, 2), (0x02, 1), (0x03, 1), (0x7D, 1), (0x5D, 1), (0x97, 1), (0xBD, 5), (0xC0, 2), (0xBE, 1), (0xC8, 1), (0xCD, 1), (0xCF, 1)]
a, q = testar.simb['item_num'], testar.simb['item_qtd']
for i in range(256): w8(a + i, 0); w8(q + i, 0)
for i, (it, n) in enumerate(INV): w8(a + i, it); w8(q + i, n)
if 'f_hp' in testar.simb: w8(testar.simb['f_hp'], 0); w8(testar.simb['f_hp'] + 1, 20)
k = 0; qd = 0
for k, s in enumerate(sys.argv[3:]):
    b, n = s.split(':'); n = int(n)
    for i in range(n):
        testar.roda(1) if b == '-' else testar.roda(1, 'L' if b == 'X' else b); qd += 1
    testar.foto().convert('RGB').crop((0, 0, 256, 224)).save(P / f'{k:02d}_{qd:04d}_{b}.png')
print('feito', qd, 'f_hp' in testar.simb, [(hex(testar.u8(a + i)), testar.u8(q + i)) for i in range(16) if testar.u8(a + i)])

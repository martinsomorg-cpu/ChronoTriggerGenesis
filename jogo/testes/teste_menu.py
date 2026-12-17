"""Abre o menu do jogo num estado do nosso e fotografa: python testes/teste_menu.py estado.sta pasta [sequencia: botao:quadros ...]"""
import sys; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
from pathlib import Path
import testar, md_estado
testar.BOT.update(L=10, X=9, R=11, Y=1 if False else 2)
testar.core.retro_set_controller_port_device(0, 0x201)     # controle de 6 botoes
MDX = sys.argv.pop(3) if len(sys.argv) > 3 and sys.argv[3].startswith('mdx=') else 'mdx=L'
E, P = sys.argv[1], Path(sys.argv[2]); P.mkdir(exist_ok=True)
md_estado.carrega(E)
seq = sys.argv[3:] or ['-:20', 'X:1', '-:40', 'RIGHT:1', '-:10', 'RIGHT:1', '-:10', 'LEFT:1', '-:5', 'LEFT:1', '-:10', 'A:1', '-:10', 'DOWN:1', '-:10', 'A:1', '-:10', 'B:1', '-:10', 'B:1', '-:10', 'B:1', '-:60']
q = 0
for k, s in enumerate(seq):
    b, n = s.split(':'); n = int(n)
    if b == 'T':
        import ctypes as C; C.c_uint8.from_address(testar.ram + (testar.simb['mj_teste'] ^ 1)).value = n; continue
    for i in range(n):
        testar.roda(1) if b == '-' else testar.roda(1, MDX[4:] if b == 'X' else b); q += 1
    testar.foto().convert('RGB').crop((0, 0, 256, 224)).save(P / f'{k:02d}_{q:04d}_{b}.png')
print('feito', q, 'quadros; cena', testar.var('cena_atual'))
if 'mj_log' in testar.simb:
    a = testar.simb['mj_log']; print('mj_log', [(testar.u16(a + 2 * i) >> 8, testar.u16(a + 2 * i) & 255) for i in range(14)])

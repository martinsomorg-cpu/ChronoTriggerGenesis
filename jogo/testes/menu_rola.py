"""Lista de itens do menu: nenhum quadro pode mostrar letra fora da caixa da lista enquanto rola (print 10 autor).
Uso: python testes/menu_rola.py estado.sta [pasta das fotos ruins]"""
import sys; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
from pathlib import Path
import numpy as np, ctypes as C
import testar as T, md_estado
T.BOT.update(L=10); T.core.retro_set_controller_port_device(0, 0x201)
P = Path(sys.argv[2]) if len(sys.argv) > 2 else None
if P: P.mkdir(exist_ok=True)
poe = lambda a, v: setattr(C.c_uint8.from_address(T.ram + (a ^ 1)), 'value', v)
f = lambda: np.array(T.foto().convert('RGB').crop((0, 0, 256, 224))).astype(int)
md_estado.carrega(sys.argv[1]); T.roda(20)
for i in range(24): poe(T.simb['item_num'] + i, 0x95 + i if i % 3 else 0x01 + i); poe(T.simb['item_qtd'] + i, 1 + i)
T.roda(1, 'L'); T.roda(60); T.roda(1, 'RIGHT'); T.roda(15); T.roda(1, 'A'); T.roda(40)
fixo = f(); ruins = 0; q = 0
# parado, a parte de cima da tela (ate a linha 40) so muda na descricao; as molduras (linhas 40 a 47, 76 a 87) nao mudam nunca
MOLDURA = [slice(0, 52), slice(74, 84)]
for passo, (b, n) in enumerate([('DOWN', 24)] + [('UP', 24)]):
    for k in range(n):
        for t in range(12):
            T.roda(1, *([b] if t == 0 else [])); q += 1; a = f()
            d = max(int((np.abs(a[s] - fixo[s]).max(-1) > 40).sum()) for s in MOLDURA)
            if d:
                ruins += 1
                if P and ruins <= 6: T.foto().crop((0, 0, 256, 224)).save(P / f'r{q:04d}_{b}{k}_{t}.png')
if P: T.foto().crop((0, 0, 256, 224)).save(P / 'fim.png')
print(f'{ruins} quadros com letra em cima da moldura, de {q}'); sys.exit(ruins > 0)

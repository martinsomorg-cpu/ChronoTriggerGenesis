"""Parte 12: tecnica com efeito no nosso, ligando o jogo (sem estado): grupo Hero1, Hero3, Hero5 na 132, anda ate a luta e usa a tecnica.
python testes/tec30.py heroi_vaga indice rotulo   (vaga 0 Hero1, 1 Hero3, 2 Hero5; indice na lista de tecnicas). Fotos de 2 em 2 em out/tec30/rotulo/"""
import sys, os; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
from pula import *
from rom import saidas
from pathlib import Path
V, IX, ROT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
D = Path('out/tec30') / ROT; D.mkdir(parents=True, exist_ok=True)
for f in D.glob('*.png'): f.unlink()
ent = {}
for cc in range(0, 220):
    for s in saidas(cc):
        if s[4] not in ent: ent[s[4]] = (s[7], s[8], s[5])
ate_o_quarto(); roda(60)
g = simb['grupo']; poke8(g, 0); poke8(g + 1, 2); poke8(g + 2, 4)
for h in range(7): poke8(simb['her_tec'] + h, 2); poke16(simb['f_mp'] + 2 * h, 40); poke16(simb['f_hp'] + 2 * h, 300)
x, y, d = ent[132]; entra(132, x, y, d); roda(60); print('132', onde())
for p in [(128, 623), (128, 600), (128, 560), (128, 520)]:
    vai(*p)
    if var('em_batalha', u8): break
k = 0
while not var('em_batalha', u8) and k < 600: roda(1, 'UP'); k += 1
print('luta', var('em_batalha', u8), onde())
S = lambda n: next(a for nm, a in simb.items() if nm == n or nm.startswith(n + '.'))
M, IT, AT, SEL = S('menu'), S('item'), S('ativo'), S('sel')
fase = 0; k = 0; q0 = None; nd = 0
while var('em_batalha', u8) and k < 3000:
    m = u8(M); b = []
    if fase == 0 and m == 1 and u8(AT) == V and k % 4 == 0: b = ['DOWN'] if u8(IT) != 1 else ['A']; fase = 1 if b == ['A'] else 0
    elif fase == 1 and m == 3 and k % 4 == 0: ix = IX if not os.environ.get('TEC') else next(i for i in range(u8(S('n_lista'))) if u8(S('lista') + i) == int(os.environ['TEC'])); poke8(SEL, ix); poke8(0x228E, ix); b = ['A']; fase = 2
    elif fase == 2 and m == 3 and k % 8 == 0: b = ['A']
    elif fase >= 2 and m in (2, 5) and k % 8 == 0: b = ['A']; fase = 3; q0 = k
    elif fase == 0 and m == 1 and u8(AT) != V and k % 4 == 0: b = ['A']        # os outros atacam
    elif m == 2 and fase != 2 and k % 4 == 0: b = ['A']
    roda(1, *b); k += 1
    if k % 200 == 0: print('k', k, 'menu', u8(M), 'ativo', u8(AT), 'item', u8(IT), 'fase', fase, flush=True)
    if q0 is not None and k - q0 <= 340 and (k - q0) % 2 == 0: foto().convert('RGB').crop((0, 0, 256, 224)).save(D / f'{k - q0:04d}.png')
    if os.environ.get('DBG') and q0 is not None and (k - q0) % 10 == 0:
        a = S('acao'); print('q', k - q0, 'acao', [u8(a + i) for i in range(6)], u16(a + 6), u16(a + 8), 'ef', hex(u16(S('ef_tec')) << 16 | u16(S('ef_tec') + 2)), 'sel', u8(SEL), 'menu', u8(M), 'fila', u8(S('n_fila')), 'lista', u8(S('n_lista')), flush=True)
    if q0 is not None and k - q0 > 340: break
print('fim', k, 'q0', q0, 'atrasos', var('atrasos'))

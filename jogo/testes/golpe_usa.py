"""Usa um golpe direto na fila da luta, sem passar pelos menus.
python testes/golpe_usa.py prepara GRUPO(0,2,4) rotulo       -> out/gu_ROTULO.sta (luta da 132, vida e MP cheios)
python testes/golpe_usa.py usa ROTULO nome quem tipo arg alvo quadros passo    tipo 0 ataque, 1 tecnica (numero em TECS), 2 item, 9 = inimigo (quem = vaga)
   -> out/gu/NOME_*.png, out/gu/NOME.txt (cada comando do roteiro, atrasos, sprites)"""
import sys; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
from pathlib import Path
from pula import *
import testar as t, md_estado, bisect
S_ = lambda n: next(a for nm, a in simb.items() if nm == n or nm.startswith(n + '.'))
if sys.argv[1] == 'prepara':
    from rom import saidas
    ent = {}
    for cc in range(220):
        for s in saidas(cc): ent.setdefault(s[4], (s[7], s[8], s[5]))
    ate_o_quarto(); roda(60); g = simb['grupo']
    for i, k in enumerate(sys.argv[2].split(',')): poke8(g + i, int(k))
    for h in range(7): poke8(simb['her_tec'] + h, 2); poke16(simb['f_mp'] + 2 * h, 40); poke16(simb['f_hp'] + 2 * h, 300)
    x, y, d = ent[132]; entra(132, x, y, d); roda(60)
    for p in [(128, 623), (128, 600), (128, 560), (128, 520)]:
        vai(*p)
        if var('em_batalha', u8): break
    k = 0
    while not var('em_batalha', u8) and k < 600: roda(1, 'UP'); k += 1
    while not u8(S_('ativo')) in range(3) and k < 3000: roda(1); k += 1      # ate um heroi poder agir
    print('luta', var('em_batalha', u8), onde(), k); md_estado.salva(f'out/gu_{sys.argv[3]}.sta'); sys.exit()
rot, nome, quem, tipo, arg, alvo, N, P = sys.argv[2], sys.argv[3], *map(int, sys.argv[4:10])
md_estado.carrega(f'out/gu_{rot}.sta'); D = Path('out/gu'); D.mkdir(exist_ok=True)
for f in D.glob(f'{nome}_*.png'): f.unlink()
f = S_('fila')
if tipo == 2: poke8(S_('item_num'), arg); poke8(S_('item_qtd'), 9); arg = 0      # a posicao 0 da bolsa
poke8(f, quem + 4 if tipo == 9 else quem + 1); poke8(f + 1, alvo); poke8(f + 2, tipo if tipo < 9 else 0); poke8(f + 3, arg); poke8(S_('n_fila'), 1); poke8(S_('menu'), 0); poke8(S_('ativo'), 255)
L, A, aa = [], [], var('atrasos'); fim = None
for q in range(N):
    roda(1)
    if var('atrasos') != aa: A.append((q, var('atrasos') - aa)); aa = var('atrasos')
    if q % P == 0: t.foto().convert('RGB').crop((0, 0, 256, 224)).save(D / f'{nome}_{q:04d}.png')
    if q > 5 and fim is None and not u8(S_('acao')): fim = q
r = f"{nome}: fim em {fim} atrasos {sum(b for _, b in A)} {A[:12]} falta {[u16(simb['golpe_falta'] + 2 * i) for i in range(8)]}"
(D / f'{nome}.txt').write_text(r + '\n' + '\n'.join(L)); print(r)

"""Luta de teste direto numa cena, para ver os golpes. python testes/golpe_teste.py prepara CENA X Y [grupo a,b,c] [quadros]  -> out/gt_CENA.sta
python testes/golpe_teste.py luta CENA "TECLAS" quadros passo  -> fotos out/gt/CENA_*.png e o que cada um fez.  TECLAS: pares quadro:botao,..."""
import sys; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
from pathlib import Path
from pula import *
import testar as t, md_estado
import re
S = {x[2]: int(x[1], 16) for x in re.finditer(r"^([0-9a-f]+) \w (gd_c[de]|G)(?:\.lto\S*)?$", open('out/symbol.txt').read(), re.M)}
_ant = [None] * 17; TAM_MOV, TR = 60, 512 + 60 * 17
def trilhas(q):
    """escreve cada comando novo de cada trilha do golpe (endereco na ROM do SNES) e onde estao os que se mexem"""
    if not var('em_batalha', u8): return
    g = u32(S['G'] & 0xFFFF)
    if not g: return
    g &= 0xFFFF
    for i in range(16):
        a = g + TR + 12 * i; pc, at = u32(a), u8(a + 8)
        v = (pc, at)
        if v == _ant[i]: continue
        _ant[i] = v
        if not at: continue
        k = [(pc - S[b] + d) for b, d in (('gd_ce', 0xCE0000), ('gd_cd', 0xCD6E0C)) if 0 <= pc - S[b] < 0xDC20]
        L.append(f"{q:4d} t{i:2d} {k[0]:06X}" if k else f"{q:4d} t{i:2d} ?{pc:X}")
        b = k[0] & 0xFFFFF if k else 0
        L[-1] += ' ' + ROMS[b:b + 5].hex(' ') + '   mv ' + ' '.join('%d,%d%+d' % (s16(g + 512 + 60 * j), s16(g + 514 + 60 * j), s16(g + 518 + 60 * j)) for j in (0, 1, 3, 9))
from rom import ROM as ROMS
L = []
m, n = sys.argv[1], int(sys.argv[2]); est = f'out/gt_{n}.sta'
if m == 'prepara':
    x, y = int(sys.argv[3]), int(sys.argv[4]); ate_o_quarto(); d = simb["destino"]
    if len(sys.argv) > 5:
        for i, k in enumerate(sys.argv[5].split(',')): poke8(simb['grupo'] + i, int(k))
    poke16(d, n); poke8(d + 2, 0); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(simb["saindo"], 1); roda(2)
    for q in range(int(sys.argv[6]) if len(sys.argv) > 6 else 1500):
        roda(1, *(['A'] if q % 12 == 0 else []))
        if var('em_batalha', u8): break
    print('cena', var('cena_atual'), 'luta', var('em_batalha', u8), 'em', q); md_estado.salva(est)
else:
    md_estado.carrega(est); D = Path('out/gt'); D.mkdir(exist_ok=True)
    for f in D.glob(f'{n}_*.png'): f.unlink()
    T = {int(a.split(':')[0]): a.split(':')[1] for a in sys.argv[3].split(',') if a}; N, P = int(sys.argv[4]), int(sys.argv[5])
    a0 = aa = var('atrasos'); ATR = []
    for q in range(N):
        roda(1, *([T[q]] if q in T else []))
        trilhas(q)
        if var('atrasos') != aa: ATR.append((q, var('atrasos') - aa)); aa = var('atrasos')
        if q % P == 0: t.foto().convert('RGB').crop((0, 0, 256, 224)).save(D / f'{n}_{q:04d}.png')
    Path('out/def/trilhas.txt').write_text('\n'.join(L)); print('atrasos', var('atrasos') - a0, ATR[:40], 'falta', [u16(simb['golpe_falta'] + 2 * i) for i in range(8)])

"""lentidao.py CENA X Y [QUADROS]: quantos quadros o nosso perde andando ao acaso, e a pior linha. CTMD_ROM/CTMD_SIMB para outra ROM."""
import sys, os
sys.path[:0] = ['ferramentas', 'testes']
from pula import *; from pula import entra, ate_o_quarto; from juiz_anda import botoes
c, x, y = map(int, sys.argv[1:4]); N = int(sys.argv[4]) if len(sys.argv) > 4 else 1000
ate_o_quarto(); entra(c, x, y, 1); roda(150); a = var('atrasos'); n = 0
for b in botoes(N, 1):
    roda(1, *b); n += 1
    if var('cena_atual') != c or var('em_batalha', u8): break
print('est cena', c, (x, y), 'quadros', n, 'perdidos', var('atrasos') - a, 'pior linha', var('pior_linha'), flush=True); os._exit(0)

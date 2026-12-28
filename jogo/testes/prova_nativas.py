"""Prova das funcoes escritas a mao contra as traduzidas (regras.py, PROVA). Precisa da ROM feita com MEDIR=-DPROVA; depois, refazer a normal."""
import sys; sys.path.insert(0, 'testes'); sys.argv = ['x', 'nada']
from luta import *
roda(int(__import__('os').environ.get('Q', 6000)))
print('PROVA vezes', u32(S_('prova_n')), 'diferentes', [u32(S_('prova_ruim') + 4 * k) for k in range(6)], 'ruim', u32(S_('regras_ruim')))

"""Nosso: em que cena o jogo esta N quadros depois de um estado (para saber se a luta foi perdida: volta ao comeco): python testes/cena_depois.py estado [N]"""
import sys; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes'); import md_estado
from passeio import Nosso
o = Nosso(); md_estado.carrega(sys.argv[1]); o.roda(int(sys.argv[2]) if len(sys.argv) > 2 else 600)
print('cena', o.t.var('cena_atual'))

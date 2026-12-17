import sys; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
import md_estado
from pula import *
md_estado.carrega(sys.argv[1]); print('cena', var('cena_atual'), 'pos', onde())

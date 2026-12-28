"""Mapa de 600 d.C.: a nevoa sai igual a do SNES (sem sprite) e nada pisca? Entra no mapa, anda, e em todo quadro soma os sprites de cada linha (limite do console: 16 ou 256 pontos).
Uso: python testes/mapa600.py [0 = 1000 d.C., 1 = 600]   -> fotos em out/def"""
import sys; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
import numpy as np
from PIL import Image
from pula import *
import md_estado
P = 'out/def'; N = int(sys.argv[1]) if len(sys.argv) > 1 else 1; ONDE = ((496, 55, 35), (497, 55, 27))[N]; pior = [0, 0]
def anda(n, *b):
    for _ in range(n): roda(1, *b); s, p = sprites_por_linha(); pior[0] = max(pior[0], *s); pior[1] = max(pior[1], *p)
ate_o_quarto(); entra(*ONDE); roda(200)
md_estado.salva(P + '/m%d.sta' % (1000, 600)[N]); f = lambda: foto().convert('RGB').crop((0, 0, 256, 224)); fs = [f()]
for b in ('DOWN', 'LEFT', 'DOWN') if N else ('LEFT', 'LEFT', 'UP', 'LEFT', 'LEFT', 'DOWN', 'DOWN', 'RIGHT', 'RIGHT', 'DOWN', 'RIGHT'): anda(64, b); anda(4); fs.append(f())
print(estado(), 'atrasos', var('atrasos'), '| pior linha:', pior[0], 'sprites (16),', pior[1], 'pontos (256)'); folha(fs, P + '/m%d.png' % (1000, 600)[N], 2, 2); sys.exit(pior[0] > 16 or pior[1] > 256)

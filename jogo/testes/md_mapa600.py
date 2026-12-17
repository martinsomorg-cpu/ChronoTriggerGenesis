import sys; sys.path.insert(0,'ferramentas'); sys.path.insert(0,'testes')
from pula import *
import md_estado
md_estado.carrega('out/md_fim112.sta'); roda(200); print(estado(), 'musica', var('tocando',u8)); foto().convert('RGB').crop((0,0,256,224)).save('out/md_mapa600_a.png')
md_estado.salva('out/md_mapa600.sta'); roda(200); foto().convert('RGB').crop((0,0,256,224)).save('out/md_mapa600_b.png')

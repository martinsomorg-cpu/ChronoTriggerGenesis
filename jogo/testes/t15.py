"""Da 113 (depois da batalha) ate a 112 (Vila1 Canyon). 'full' refaz do comeco (t12) e grava out/md_113.sta; senao parte dele.
Grava out/md_112.sta na chegada e fotos em out/md_112/."""
import sys; sys.path.insert(0,'ferramentas'); sys.path.insert(0,'testes')
from pathlib import Path
from pula import *
import md_estado
D=Path('out/md_112'); D.mkdir(exist_ok=True)
for f in D.glob('*.png'): f.unlink()
if len(sys.argv)>1 and sys.argv[1]=='full':
    exec(open('testes/t12.py',encoding='utf8').read()); md_estado.salva('out/md_113.sta')
else: md_estado.carrega('out/md_113.sta')
viu=0
for q in range(4000):                       # batalha da chegada: A de 12 em 12 ate o controle voltar
    roda(1,'A') if q%12==0 else roda(1)
    if var('em_batalha',u8): viu=1
    if viu and not var('em_batalha',u8) and var('explora',u8) and not var('fala_estado',u8): break
print('depois da luta', q, estado(), flush=True)
roda(30); print(vai(60,140)); print(vai(8,140), estado())
for i in range(200):
    roda(1,'LEFT')
    if var('cena_atual')==112: break
while var('saindo',u8) or not var('quadros_jogo',u32): roda(1)
roda(60); print('na 112', estado()); md_estado.salva('out/md_112.sta'); foto().convert('RGB').crop((0,0,256,224)).save(D/'chegada.png')

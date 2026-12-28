"""Fotos da nossa luta a partir de out/luta_ROT.sta: python testes/luta_foto.py ROT saida.png passo n [BOTAO@quadro ...] [itens=BD:BE]  (0 = a luta comecou a andar). Mesmo formato de blocos/filme_s.py"""
import sys; sys.path.insert(0, 'testes'); arg = [a for a in sys.argv[1:] if '=' not in a]; op = dict(a.split('=') for a in sys.argv[1:] if '=' in a); sys.argv = ['x', 'nada']
from luta import *
from PIL import Image, ImageDraw
md_estado.carrega(f'out/luta_{arg[0]}.sta'); passo, n = int(arg[2]), int(arg[3]); ev = {int(a.split('@')[1]): a.split('@')[0] for a in arg[4:]}
q = 0
while (u8(S_('regras_estado')) != 1 or not s8(0x96F5)) and q < 900: roda(1); q += 1
for i, x in enumerate(op.get('itens', '').split(':') if op.get('itens') else []): poke8(S_('item_num') + i, int(x, 16)); poke8(S_('item_qtd') + i, i + 1)
fs = []; seg = 0; q = 0
while len(fs) < n:
    if q in ev: seg, bot = 4, ev[q]
    roda(1, *([bot] if seg else [])); seg = max(0, seg - 1)
    if q >= int(op.get("de", 0)) and q % passo == 0: fs.append((q, t.foto().convert('RGB').crop((0, 0, 256, 224)).resize((512, 448), 0)))
    q += 1
W = Image.new('RGB', (1536, 458 * ((n + 2) // 3)))
for i, (k, f) in enumerate(fs): W.paste(f, (i % 3 * 512, i // 3 * 458 + 10)); ImageDraw.Draw(W).text((i % 3 * 512, i // 3 * 458), str(k), fill='white')
W.save(arg[1])

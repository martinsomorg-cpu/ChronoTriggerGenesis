"""Joga uma luta inteira sozinho pelos botoes e conta o que aconteceu (vitoria, derrota, fuga, atrasos, erros).
python testes/luta_robo.py CENA GRUPO PLANO ROTULO [hp=300] [hpi=N] [max=6000] [foto=60]
PLANO: acoes na ordem, repetidas: a = ataque, t0..t7 = tecnica da linha, i0.. = item da linha, f = fugir. hpi = HP de cada inimigo no comeco"""
import subprocess, sys, os
sys.path.insert(0, 'testes'); arg = sys.argv[1:]; sys.argv = ['x', 'nada']
from luta import *
cena, grupo, plano, rot = arg[:4]; op = dict(a.split('=') for a in arg[4:]); plano = plano.split(',')
if op.get('novo', '1') == '1' or not os.path.exists(f'out/luta_{rot}.sta'): subprocess.run([sys.executable, 'testes/luta.py', 'prepara', cena, grupo, rot], capture_output=True, stdin=subprocess.DEVNULL)
md_estado.carrega(f'out/luta_{rot}.sta')
D = Path('out/luta'); D.mkdir(exist_ok=True); fotos = []; q = 0; P = int(op.get('foto', 60)); LIM = int(op.get('max', 6000))
import numpy as np
lixo, pulo = [], []
piscas, tres = [], []
def pisca():                                # um quadro muito diferente do anterior E do seguinte, que sao parecidos entre si (ideia do pisca.py do Mode 7): quadro que passou do intervalo da TV
    f = np.asarray(t.foto().convert('RGB').crop((0, 0, 256, 224))).astype(int).reshape(28, 8, 32, 8, 3).mean((1, 3)); tres.append(f); del tres[:-3]
    if len(tres) < 3: return
    v = (np.minimum(abs(tres[1] - tres[0]).mean(-1), abs(tres[2] - tres[1]).mean(-1)) - abs(tres[2] - tres[0]).mean(-1)).clip(0).mean()
    if v > 2.5: piscas.append((q - 1, round(float(v), 1), u16(S_('carga_ultima')), u16(S_('fila_agora')), u16(S_('ini_copia')) & 255, u16(S_('fim_copia')), u8(S_('acao'))))
def um(b=None):
    global q
    roda(1, *([b] if isinstance(b, str) else b or [])); pisca()
    if q % P == 0 and len(fotos) < 120: fotos.append((q, t.foto().convert('RGB').crop((0, 0, 256, 224))))
    if q % 5 == 0:                          # o cenario virou lixo de repente? guarda o estado de antes
        f = np.asarray(t.foto().convert('L').crop((0, 60, 256, 200))).astype(int)
        if lixo and abs(f - lixo[-1][2]).mean() > 25 and not pulo: pulo.append((q, lixo[-1][0])); md_estado.C and open(f'out/luta_{rot}_lixo.sta', 'wb').write(open(lixo[-2][1] if len(lixo) > 1 else lixo[-1][1], 'rb').read())
        arq = f'out/luta_{rot}_r{q // 5 % 3}.sta'; md_estado.salva(arq); lixo.append((q, arq, f)); del lixo[:-2]
    q += 1
def aperta(b, fica=3, depois=9):
    for _ in range(fica): um(b)
    for _ in range(depois): um()
while (u8(S_('regras_estado')) != 1 or not s8(0x96F5)) and q < 900: um()
if q >= 900: print('ROBO', cena, 'a luta nao comecou:', estado()); sys.exit()
for _ in range(20): um()
if op.get('itens') and not op.get('nada'):
    for i, x in enumerate(op['itens'].split(':')): poke8(S_('item_num') + i, int(x, 16)); poke8(S_('item_qtd') + i, 9)
for k in range(11):
    if s8(0x96F5 + k):
        v = op.get('hp') if k < 3 else op.get('hpi')
        if v: sp(0x5E30 + 0x80 * k, int(v) & 255); sp(0x5E31 + 0x80 * k, int(v) >> 8)
at0, eventos, n = var('atrasos'), [], 0
hp = lambda: [s16(0x5E30 + 0x80 * k) for k in range(11) if s8(0x96F5 + k)]
antes = hp(); fim = ''
while q < LIM and var('em_batalha', u8):
    a = s8(0x95D5)
    if u32(S_('regras_ruim')) and u32(S_('regras_ruim')) != 0: eventos.append(f"RUIM {u32(S_('regras_ruim')):x}"); break
    p = plano[n % len(plano)]
    if p == 'f': um(['C', 'B'])
    elif a & 0x80 or u8(S_('regras_pedido')) != 3: um()
    else:
        for b in {'a': ['A'], 't': ['DOWN', 'A'] + ['DOWN'] * int(p[1:] or 0), 'i': ['DOWN', 'DOWN', 'A'] + ['DOWN'] * int(p[1:] or 0)}[p[0]]: aperta(b)
        k = 0
        while s8(0x95D5) == a and k < 4 and var('em_batalha', u8): aperta('A'); k += 1
        eventos.append(f"{q}:{a}{p}{'' if s8(0x95D5) != a else '?'}"); n += 1
        if s8(0x95D5) == a:
            for _ in range(3): aperta('B')
    h = hp()
    if h != antes: eventos.append(f"{q}:HP{h}"); antes = h
print('PISCA', cena, plano, len(piscas), 'de', q, 'passou', u16(S_('passou')), [u16(S_('passa') + 2 * i) for i in range(3)], piscas[:16])
print('ROBO', cena, grupo, ','.join(plano), 'quadros', q, 'em_batalha', var('em_batalha', u8), 'fase', u8(S_('fase')), 'atrasos', var('atrasos') - at0, 'ruim', hex(u32(S_('regras_ruim'))), 'pulo', pulo); print('  ', ' '.join(eventos)[:int(op.get('txt', 1200))])
for _ in range(90): um()
print('   depois:', estado()); from PIL import Image, ImageDraw
c = 8; im = Image.new('RGB', (256 * c, 236 * ((len(fotos) + c - 1) // c)))
for i, (k, f) in enumerate(fotos): im.paste(f, (256 * (i % c), 236 * (i // c) + 12)); ImageDraw.Draw(im).text((256 * (i % c) + 2, 236 * (i // c)), str(k), fill='yellow')
im.save(f'out/luta/{rot}.png'); md_estado.salva(f'out/luta_{rot}_fim.sta')

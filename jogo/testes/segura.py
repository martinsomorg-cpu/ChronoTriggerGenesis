# Segura teclas N quadros nas duas ROMs (a de 12 em 12 se a tecla for A), anota cena, musica e posicao, fotos de 30 em 30:
# python testes/segura.py s|m estado_in TECLAS N nome estado_out   (TECLAS: RIGHT, UP+RIGHT, A, - (nada), V:x;y (anda ate);  varios trechos com virgula: RIGHT:200,A:600)
import sys, json; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
from pathlib import Path
lado, E, TR, NOME, EO = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
D = Path(f'out/{NOME}_{lado}'); D.mkdir(exist_ok=True)
for f in D.glob('*.png'): f.unlink()
if lado == 's':
    from passeio import Passeio
    o = Passeio(lider=1); o.restaura(open(E, 'rb').read())
    ev = lambda: (o.u16(0x100), o.u8(0x1E01))
else:
    import md_estado; from passeio import Nosso
    o = Nosso(); md_estado.carrega(E); t = o.t
    ev = lambda: (t.var('cena_atual'), t.var('tocando', t.u8), t.var('em_batalha', t.u8), t.var('fala_estado', t.u8) > 0)
log, ant, q = [], None, 0
for tr in TR.split(','):
    tec, n = tr.split(':'); tec = tec.split('+')
    if tec == ['V']: x, y = map(int, n.split(';')); r = o.vai(x, y, m=300); print('V', x, y, r, o.pos(), flush=True); continue
    for k in range(int(n)):
        if tec == ['A']: o.roda(1, 'A') if k % 12 == 0 else o.roda(1)
        elif tec == ['-']: o.roda(1)
        else: o.roda(1, *tec)
        s = ev()
        if s != ant: log.append((q, s, o.pos())); ant = s
        if q % 30 == 0: o.foto().convert('RGB').crop((0, 0, 256, 224)).save(D / f'{q:05d}.png')
        q += 1
print('fim', q, ev(), o.pos())
json.dump(log, open(f'out/{NOME}_{lado}.json', 'w'))
open(EO, 'wb').write(o.estado()) if lado == 's' else md_estado.salva(EO)

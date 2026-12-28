"""Passos na cozinha (123) nas duas ROMs: python testes/cozinha.py s|m estado_in nome passos...
passo: v:x;y (anda) | o:DIR (vira 2 quadros) | a:N (A de 12 em 12 por N quadros) | b:BOTAO;N (aperta 3 quadros e espera N) | w:N (espera)
Fotos a cada 5 quadros em out/<nome>_s|m/, log out/<nome>_s|m.json."""
import os, sys, json; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
from pathlib import Path
lado, E_IN, NOME = sys.argv[1:4]
D = Path(f'out/{NOME}_{lado}'); D.mkdir(exist_ok=True)
for f in D.glob('*.png'): f.unlink()
if lado == 's':
    from passeio import Passeio
    o = Passeio(lider=1); o.restaura(open(E_IN, 'rb').read())
else:
    import md_estado
    from passeio import Nosso
    o = Nosso(); md_estado.carrega(E_IN)
log = []; PASSO = [5]
roda0 = o.roda
def roda(n=1, *b):
    for _ in range(n):
        roda0(1, *b)
        if o.q % PASSO[0] == 0: o.foto().convert('RGB').crop((0, 0, 256, 224)).save(D / f'{o.q:05d}.png')
o.roda = roda
for p in sys.argv[4:]:
    k, v = p.split(':')
    if k in 'vr':
        x, y = map(int, v.split(';'))
        for tent in range(1 if k == 'v' else 8):
            r = o.vai(x, y, m=900)
            if r: break
            o.roda(40)
    elif k == 'o': o.roda(2, v); r = None
    elif k == 'a':
        for i in range(int(v)): o.roda(1, 'A') if i % 12 == 0 else o.roda(1)
        r = None
    elif k == 'b': bt, n = v.split(';'); o.roda(3, bt); o.roda(int(n)); r = None
    elif k == 'h': bt, n = v.split(';'); o.roda(int(n), bt); r = None
    elif k == 'B' and lado == 's':          # SNES: na batalha a posicao do lider vira (0, 0)
        viu = 0
        for i in range(int(v)):
            o.roda(1, 'A') if i % 12 == 0 else o.roda(1)
            x = o.pos() == (0.0, 0.0)
            if x: viu = 1
            if viu and not x: break
        r = (i, 0)
    elif k in 'BK':                         # so no nosso: B = A de 12 em 12 ate a batalha acabar; K = ate a tela ficar preta (tela do nome)
        t = o.t; S = lambda n: next(a for nm, a in t.simb.items() if nm == n or nm.startswith(n + '.lto'))
        from ficha_mem import Ficha; F_ = Ficha(t); viu = 0
        for i in range(int(v)):
            o.roda(1, 'A') if i % 12 == 0 else o.roda(1)
            if viu and i % 240 == 0 and os.environ.get('CURA'): F_.cura()
            x = t.u8(S('em_batalha')) if k == 'B' else t.u8(S('brilho'))
            if k == 'B' and x: viu = 1
            if (k == 'B' and viu and not x) or (k == 'K' and i > 30 and not x): break
        r = (i, sum(F_.hp(k) for k in (t.u8(S('grupo') + j) for j in range(3)) if k < 7))       # B: soma do HP do grupo no fim
    elif k == 'f': PASSO[0] = int(v); r = None
    else: o.roda(int(v)); r = None
    log.append((o.q, p, r, o.pos())); print(o.q, p, r, o.pos(), flush=True)
if lado == 's': open(f'out/{NOME}_s_fim.sta', 'wb').write(o.estado())
else: md_estado.salva(f'out/{NOME}_m_fim.sta')
json.dump(log, open(f'out/{NOME}_{lado}.json', 'w'))
if len(sys.argv) > 4 and NOME.endswith('S'): pass

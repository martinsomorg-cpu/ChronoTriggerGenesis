"""Mesmo caminho nas duas ROMs: python testes/rota.py s|m nome estado_in estado_out pontos... (generalizado de rota_112.py).
Quando emperra (batalha ou fala), aperta A ate o Crono voltar a andar. Fotos em out/rota112_s|m/, log em out/rota112_s|m.json."""
import sys, json; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
from pathlib import Path
lado, NOME, E_IN, E_OUT = sys.argv[1:5]
PONTOS = [tuple(map(int, p.split(','))) for p in sys.argv[5:]] or [(455, 215), (455, 100), (400, 75), (330, 75), (260, 75), (230, 130), (230, 250), (300, 280), (300, 330), (300, 430), (327, 480), (327, 520)]
D = Path(f'out/rota{NOME}_{lado}'); D.mkdir(exist_ok=True)
for f in D.glob('*.png'): f.unlink()
if lado == 's':
    from passeio import Passeio
    o = Passeio(lider=1); o.restaura(open(E_IN, 'rb').read())
    if __import__('os').environ.get('TEC30'):     # parte 12: todos sabem 3 tecnicas antes da luta (7E2830 + heroi; a lista da luta e montada no comeco)
        import ctypes as _C
        for _h in range(7): _C.c_uint8.from_address(o.ram + 0x2830 + _h).value = 3
    cena = lambda: o.u16(0x100); som = lambda: tuple(o.u8(0x1E00 + i) for i in range(4))
else:
    import md_estado
    from passeio import Nosso
    o = Nosso(); md_estado.carrega(E_IN); t = o.t
    cena = lambda: t.var('cena_atual'); som = lambda: (t.var('em_batalha', t.u8), t.var('tocando', t.u8))
log, ant = [], [None]
import os; BT = os.environ.get('BT_STA'); nb = [0]
roda0 = o.roda
def roda(n=1, *b):
    for _ in range(n):
        if lado == 'm' and t.var('em_batalha', t.u8): b = ('A',) if o.q % 12 == 0 else ()      # na luta, direcao apertada mexe no menu e o robo se perde num submenu vazio
        roda0(1, *b); s = (cena(), som())
        if s != ant[0]:
            log.append((o.q, 'ev', s, o.pos()))
            if BT and ant[0] and ((lado == 's' and s[1][:2] == (20, 69)) or (lado == 'm' and s[1][0] == 1 and ant[0][1][0] == 0)):
                nb[0] += 1; f = f'{BT}_{nb[0]}.sta'; open(f, 'wb').write(o.estado()) if lado == 's' else md_estado.salva(f); print('batalha', o.q, f, flush=True)
            ant[0] = s
        if o.q % 30 == 0: o.foto().convert('RGB').crop((0, 0, 256, 224)).save(D / f'{o.q:05d}.png')
o.roda = roda
c0 = cena()
for x, y in PONTOS:
    onde = None
    for tent in range(12):
        if cena() != c0: break
        for _ in range(9000):
            if lado != 'm' or not t.var('em_batalha', t.u8): break
            o.roda(1)
        ok = o.vai(x, y, m=900)
        log.append((o.q, 'ponto', (x, y), ok, o.pos())); print(o.q, (x, y), ok, o.pos(), cena(), flush=True)
        if ok or onde == o.pos(): break         # duas vezes parado no mesmo lugar: rampa ou quina, segue para o ponto seguinte
        onde = o.pos()
        for k in range(240): o.roda(1, 'A') if k % 12 == 0 else o.roda(1)
    if cena() != c0: break
o.roda(120); print('fim', o.q, 'cena', cena(), o.pos())
json.dump(log, open(f'out/rota{NOME}_{lado}.json', 'w'))
open(E_OUT, 'wb').write(o.estado()) if lado == 's' else md_estado.salva(E_OUT)

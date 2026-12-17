"""SNES (s) ou nosso (m): anda pelos pontos, vence as batalhas no caminho (A de 12 em 12) e para quando a cena muda:
python testes/anda.py s|m estado_in estado_out nome pontos...   Fotos de 30 em 30 em out/<nome>_s/, log no terminal (batalhas, cena)."""
import sys; sys.path.insert(0, 'ferramentas')
from pathlib import Path
from passeio import Passeio
L, E_IN, E_OUT, NOME = sys.argv[1:5]; PONTOS = [tuple(map(int, p.split(','))) if ',' in p else p for p in sys.argv[5:]]   # tambem o:DIR (vira), b:BOTAO (aperta e espera 60), w:N
D = Path(f'out/{NOME}_{L}'); D.mkdir(exist_ok=True)
for f in D.glob('*.png'): f.unlink()
if L == 's':
    o = Passeio(lider=1); o.restaura(open(E_IN, 'rb').read()); cena = lambda: o.u16(0x100); bat = lambda: o.pos() == (0.0, 0.0)
    if __import__('os').environ.get('TEC30'):     # parte 12: todos sabem 3 tecnicas antes da luta (7E2830 + heroi; a lista da luta e montada no comeco)
        import ctypes as _C
        for _h in range(7): _C.c_uint8.from_address(o.ram + 0x2830 + _h).value = 3
    for _p in __import__('os').environ.get('POKE', '').split(','):     # parte 13: POKE=2837=c0,... (7E2837+heroi: tecnicas aprendidas, 0x80 = a 1a; a lista da luta sai daqui)
        if _p:
            import ctypes as _C; _a, _v = _p.split('='); _C.c_uint8.from_address(o.ram + int(_a, 16)).value = int(_v, 16)
    salva = lambda f: open(f, 'wb').write(o.estado())
    hp = lambda: [o.u16(0x5E30 + 0x80 * k) for k in range(3)]
else:
    sys.path.insert(0, 'testes'); import md_estado
    from passeio import Nosso
    o = Nosso(); md_estado.carrega(E_IN); t = o.t
    S = lambda n: next(a for nm, a in t.simb.items() if nm == n or nm.startswith(n + '.lto'))
    hp = lambda: [t.s16(S('f_hp') + 2 * k) for k in range(7)]
    cena = lambda: t.var('cena_atual'); bat = lambda: t.var('em_batalha', t.u8) != 0; salva = md_estado.salva
roda0 = o.roda; bt = [0]
def roda(n=1, *b):
    for _ in range(n):
        roda0(1, *b)
        if TROCA and tr[0] is not None and cena() != tr[0]:       # TROCA=1: na troca de cena mede o preto e a luz (100 quadros, segurando o que segurava) e sai sem salvar
            import numpy as np
            de = tr[0]; br = []
            for k in range(110): roda0(1, *b); br.append(int(np.asarray(o.foto().convert('L')).mean()))
            ini = next((k for k, v in enumerate(br) if v > 0), None); mx = max(br); cheio = next((k for k, v in enumerate(br) if v >= mx - 1), None)
            print('troca', de, '->', cena(), 'quadro', o.q, 'preto', ini, 'cheio', cheio, 'pos', o.pos(), flush=True); sys.exit()
        if MUS:                             # MUS=1: mostra cada ordem de musica (SNES: 1E00/1E01; nosso: a que toca)
            m = (o.u8(0x1E00), o.u8(0x1E01), o.u8(0x1E02), o.u8(0x1E03)) if L == 's' else t.var('tocando', t.u8)
            if m != mus[0]: print('musica', o.q, m, flush=True); mus[0] = m
        if o.q % FOTO == 0 and o.q >= FOTO_DE: o.foto().convert('RGB').crop((0, 0, 256, 224)).save(D / f'{o.q:05d}.png')
        if PARA and o.q == PARA:            # PARA=quadro VARS=a,b,c: mostra variaveis nossas naquele quadro e sai
            for v in os.environ.get('VARS', '').split(','):
                a = S(v); print(v, [t.u8(a + i) for i in range(int(os.environ.get('N', '8')))])
            md_estado.salva(f'out/{NOME}_{L}_para.sta'); sys.exit()
import os
PARA = int(os.environ.get('PARA', '0'))
o.roda = roda
MUS = os.environ.get('MUS'); mus = [None]
TROCA = os.environ.get('TROCA'); tr = [None]
FOTO, FOTO_DE = int(os.environ.get('FOTO', '30')), int(os.environ.get('FOTO_DE', '0'))     # FOTO=1 FOTO_DE=q: foto de todo quadro a partir de q
import os, ctypes as C
if os.environ.get('CURA'):                  # so para os testes: grupo com o HP cheio nas duas ROMs (o A de 12 em 12 quase perde as lutas da 130)
    if L == 's':
        for h in (0, 2, 4):
            b = 0x2600 + 0x50 * h; C.c_uint8.from_address(o.ram + b + 3).value = o.u8(b + 5); C.c_uint8.from_address(o.ram + b + 4).value = o.u8(b + 6)
    else:
        for k in (0, 2, 4):
            v = t.s16(S('her_hpm') + 2 * k); a = S('f_hp') + 2 * k; C.c_uint8.from_address(t.ram + (a ^ 1)).value = v >> 8; C.c_uint8.from_address(t.ram + ((a + 1) ^ 1)).value = v & 255
    print('curado', hp(), flush=True)
c0 = cena(); tr[0] = c0
def luta():
    q0 = o.q; p0 = o.pos(); i = 0; h0 = hp(); bt[0] += 1; salva(f'out/{NOME}_{L}_bt{bt[0]}.sta')
    while bat() and i < 20000:
        o.roda(1, "A") if i % 12 < 2 else o.roda(1); i += 1
    print('batalha', q0, 'ate', o.q, 'em', p0, 'HP', h0, '->', hp(), flush=True)
for P in PONTOS:
    if isinstance(P, str):
        k, v = P.split(':', 1)
        if k == 'o': o.roda(2, v)
        elif k == 'h': d, n = v.split(':'); o.roda(int(n), *d.split('+'))     # h:DIR:N segura N quadros (h:UP+A:30)
        elif k == 'b': o.roda(3, v); o.roda(60)
        else: o.roda(int(v))
        if bat(): luta()
        print(o.q, P, o.pos(), cena(), flush=True); continue
    x, y = P
    for tent in range(40):
        ok = o.vai(x, y, m=600)
        if bat(): luta(); continue
        if ok or cena() != c0: break
        for k in range(120):
            o.roda(1, "A") if k % 12 < 2 else o.roda(1)
            if bat(): luta(); break
    print(o.q, (x, y), ok, o.pos(), cena(), flush=True)
    if cena() != c0: break
o.roda(60); print('fim', o.q, 'cena', cena(), o.pos())
salva(E_OUT)

"""No mapa de 600 d.C., anda ate a entrada de uma cena e entra, nas duas ROMs: python testes/mapa_vai.py s|m estado_in cena estado_out [mundo]
Grava estado_out depois de entrar (cena carregada + 120 quadros), foto out/<estado_out>.png e o log de quadros."""
import sys; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
from mundo_rom import Mundo
L, ein, alvo, eout = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; nm = int(sys.argv[5]) if len(sys.argv) > 5 else 1
m = Mundo(nm)
if L == 's':
    from passeio import Passeio
    p = Passeio(lider=1); p.restaura(open(ein, 'rb').read())
    xy = lambda: (p.u16(0x283), p.u16(0x285)); cena = lambda: p.u16(0x100); salva = lambda a: open(a, 'wb').write(p.estado())
else:
    import md_estado
    from passeio import Nosso
    p = Nosso(); md_estado.carrega(ein); t = p.t
    xy = lambda: (t.var('mundo_x'), t.var('mundo_y')); cena = lambda: t.var('cena_atual'); salva = md_estado.salva
D = {(0, -1): 'UP', (0, 1): 'DOWN', (-1, 0): 'LEFT', (1, 0): 'RIGHT'}
c0 = (xy()[0] // 8, xy()[1] // 8); al = m.alcance(c0)
es = [(s[0] & 127, s[1] & 63) for s in m.saidas if s[0] & 128 and (s[3] | (s[4] & 1) << 8) == alvo]
pts = [q for q in al if (q[0] * 8 >> 4, q[1] * 8 >> 4) in es and m.entrada(*q)]
cam = min((m.caminho(c0, q) for q in pts), key=len)
print('de', c0, 'para', alvo, es, 'passos', len(cam), flush=True)
para = xy()
for d in cam:
    para = (para[0] + 8 * d[0], para[1] + 8 * d[1])
    for k in range(8 if L == 's' else 90):          # no nosso, ate chegar no ponto do caminho: um quadro atrasado anda 2 pontos de uma vez e pode passar dele
        if L != 's':
            e = (para[0] - xy()[0], para[1] - xy()[1]); m_ = e if e[0] * d[0] + e[1] * d[1] > 0 else None
            if e == (0, 0): break
            if e[0] * d[1] or e[1] * d[0]: p.roda(1, D[(0, e[1] // abs(e[1]))] if d[0] else D[(e[0] // abs(e[0]), 0)]); continue      # fora da linha do passo: volta a ela
            if not m_: break
        p.roda(1, D[d])
p.roda(10); print('na entrada', xy(), p.q, flush=True)
p.roda(3, 'A'); q0 = p.q
while cena() in (0x1F0, 0x1F1) and p.q - q0 < 600: p.roda(1)
print('entrou', cena(), 'em', p.q - q0, 'quadros', flush=True); p.roda(120)
salva(eout); p.foto().convert('RGB').crop((0, 0, 256, 224)).save(eout.replace('.sta', '.png'))

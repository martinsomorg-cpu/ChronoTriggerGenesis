"""Aperta A de 12 em 12 quadros por N quadros nas duas ROMs e guarda eventos e fotos: python testes/cena_a.py s|m estado_in N nome [estado_out]"""
import sys, json; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
from pathlib import Path
lado, E_IN, N, NOME = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
D = Path(f'out/{NOME}_{lado}'); D.mkdir(exist_ok=True)
for f in D.glob('*.png'): f.unlink()
if lado == 's':
    from passeio import Passeio
    o = Passeio(lider=1); o.restaura(open(E_IN, 'rb').read())
    ev = lambda: (o.u16(0x100), o.u8(0x1E01))
else:
    import md_estado
    from passeio import Nosso
    o = Nosso(); md_estado.carrega(E_IN); t = o.t
    ev = lambda: (t.var('cena_atual'), t.var('tocando', t.u8), t.var('em_batalha', t.u8))
log, ant = [], None
for q in range(N):
    o.roda(1, 'A') if q % 12 == 0 else o.roda(1)
    s = ev()
    if s != ant: log.append((q, s, o.pos())); ant = s
    if q % 60 == 0: o.foto().convert('RGB').crop((0, 0, 256, 224)).save(D / f'{q:05d}.png')
json.dump(log, open(f'out/{NOME}_{lado}.json', 'w'))
print(log[:60])
if len(sys.argv) > 5: open(sys.argv[5], 'wb').write(o.estado()) if lado == 's' else md_estado.salva(sys.argv[5])

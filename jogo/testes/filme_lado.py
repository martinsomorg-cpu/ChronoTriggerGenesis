"""Filma uma cena nos dois consoles, com a historia pedida, e monta uma folha: em cima o SNES, embaixo o Mega, uma imagem a cada PASSO quadros desde que a cena entrou.
python testes/filme_lado.py CENA X Y HISTORIA(hex) QUADROS PASSO SAIDA.png [INICIO] [BOTOES]      CTMD_ROM/CTMD_SIMB escolhem a nossa ROM; REUSA=1 usa o SNES ja filmado; as fotos ficam em SAIDA_s.npy e SAIDA_m.npy
SALTA=objeto,lugar(hex)[,quadro]: nesse quadro (60) o objeto passa a rodar o roteiro da cena a partir desse lugar, nos dois consoles; os outros objetos param
BOTOES: 'A60' aperta A a cada 60 quadros (passa as falas)"""
import sys, os, subprocess; from pathlib import Path; import numpy as np
sys.path[:0] = ['ferramentas', 'testes']
c, x, y, h, N, P, S = *map(int, sys.argv[1:4]), int(sys.argv[4], 16), int(sys.argv[5]), int(sys.argv[6]), sys.argv[7]; I = int(sys.argv[8]) if len(sys.argv) > 8 else 0; B = sys.argv[9] if len(sys.argv) > 9 else ''
lado = os.environ.get('LADO'); H = Path('out/historia/historia.bin').read_bytes(); B_, K = (B[0], int(B[1:])) if B else ('A', 10 ** 9); F = []
SALTA = os.environ.get('SALTA', '').split(','); JA = int(SALTA[2]) if len(SALTA) > 2 else 60
def olha(roda, foto):
    for q in range(N):
        if SALTA[0] and q == JA: salta(int(SALTA[0]), int(SALTA[1], 16))
        if q >= I and (q - I) % P == 0: F.append(np.asarray(foto().convert('RGB').crop((0, 0, 256, 224)), np.uint8))
        if q % K >= K - 4: roda(1, B_)
        else: roda(1)
if lado == 's':
    import ctypes as C, passeio
    from rom import SAIDAS, u16
    velho = Path.read_bytes
    def troca(a):
        r = bytearray(velho(a))
        if a.suffix == '.sfc':
            for p in range(SAIDAS + u16(SAIDAS + 10), SAIDAS + u16(SAIDAS + 12), 7): r[p + 3:p + 7] = bytes([c & 255, c >> 8 | 2, x, y])
        return bytes(r)
    Path.read_bytes = troca; o = passeio.Passeio('feira'); Path.read_bytes = velho
    for i, v in enumerate(H): C.c_uint8.from_address(o.ram + 0x10000 + i).value = v
    C.c_uint8.from_address(o.ram + 0x10000).value = h
    for _ in range(400):
        if o.u16(0x100) == c: break
        o.roda(1, 'DOWN')
    def salta(e, onde):
        poe = lambda a, v: setattr(C.c_uint8.from_address(o.ram + a), 'value', v & 255); u = o.u8
        for i in range(u(0x12000)): poe(0x1000 + 2 * i, u(0x1000 + 2 * i) & 0x7F | (0 if i == e else 0x80)); [poe(k + 2 * i, 0) for k in (0x1A01, 0x1A80, 0x1900, 0x1901, 0x1980, 0x1981, 0x1B80)]
        for k in range(8): poe(0x1C00 + 2 * e, 0)
        poe(0x1180 + 2 * e, onde); poe(0x1181 + 2 * e, onde >> 8); poe(0x1001 + 2 * e, 1)
    olha(o.roda, o.foto); np.save(S[:-4] + '_s.npy', np.array(F)); os._exit(0)
if lado == 'm':
    from pula import *
    import testar as t
    ate_o_quarto()
    for i, b in enumerate(H): poke8(simb['mem'] + i, b)
    poke8(simb['mem'], h); d = simb['destino']; poke16(d, c); poke8(d + 2, 1); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(simb['saindo'], 1); roda(2)
    for _ in range(700):
        if var('cena_atual') == c and not var('saindo', u8): break
        roda(1)
    def salta(e, onde):
        import roteiros; from rom import Cena, Roteiro
        tr = roteiros.Traduzido(Cena(c).roteiro, lambda a, b: 0, lambda a, b: 0, {'na_hora': 1}); O, T, k = simb['obj'], t.var('tam_obj'), tr.onde[onde]; cod = t.u32(simb['cod'])
        rom = Path(os.environ.get('CTMD_ROM', 'out/rom.bin')).read_bytes(); print('codigo igual', rom[cod + k:cod + k + 6] == bytes(tr.codigo[k:k + 6]), 'de', hex(k), flush=True)
        for i in range(tr.n): poke8(O + T * i + 20, 0 if i == e else 1); [poke8(O + T * i + z, 0) for z in (4, 5, 16, 17, 23, 27, 80)]
        b = O + T * e; poke16(b + 42, k); poke8(b + 21, 0); poke8(b + 16, 0); poke8(b + 19, 1)
    olha(roda, t.foto); np.save(S[:-4] + '_m.npy', np.array(F)); os._exit(0)
R = [subprocess.Popen([sys.executable, '-B', *sys.argv], env=dict(os.environ, LADO=l), stdout=None if l == 'm' and SALTA[0] else subprocess.DEVNULL) for l in ('m' if os.environ.get('REUSA') else 'sm')]; [r.wait() for r in R]
from PIL import Image
s, m = (np.load(S[:-4] + f'_{l}.npy') for l in 'sm'); n = min(len(s), len(m)); C_ = 8; L = []
for i in range(0, n, C_):
    for t_ in (s, m): f = [v[::2, ::2] for v in t_[i:i + C_]]; f += [np.zeros_like(f[0])] * (C_ - len(f)); L.append(np.pad(np.concatenate([np.pad(v, ((0, 0), (0, 2), (0, 0))) for v in f], 1), ((0, 2 if t_ is s else 8), (0, 0), (0, 0)), constant_values=90))
Image.fromarray(np.concatenate(L)).save(S); print('folha', S, n, 'imagens; diferenca media por imagem:', [int(abs(s[i].astype(int) - m[i]).mean()) for i in range(n)])

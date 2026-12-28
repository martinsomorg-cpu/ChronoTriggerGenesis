"""SNES: entra em qualquer cena e guarda o estado. python testes/entra_snes.py CENA X Y saida.sta   (X, Y em blocos de 16). Usa a troca do ver_cena.py (so na memoria do PC)."""
import sys; sys.path.insert(0, 'ferramentas')
from pathlib import Path
import passeio
from rom import SAIDAS, u16
def entra(n, x, y, grupo=None):
    velho = Path.read_bytes
    def troca(a):
        r = bytearray(velho(a))
        if a.suffix == '.sfc':
            for p in range(SAIDAS + u16(SAIDAS + 10), SAIDAS + u16(SAIDAS + 12), 7): r[p + 3:p + 7] = bytes([n & 255, n >> 8 | 2, x, y])
        return bytes(r)
    Path.read_bytes = troca; o = passeio.Passeio('feira'); Path.read_bytes = velho
    if grupo:
        import ctypes as C
        for i, v in enumerate(grupo): C.c_uint8.from_address(o.ram + 0x2980 + i).value = v
    for _ in range(400):
        if o.u16(0x100) == n: break
        o.roda(1, 'DOWN')
    return o
if __name__ == '__main__':
    n, x, y = map(int, sys.argv[1:4]); o = entra(n, x, y); o.roda(60); print('cena', o.u16(0x100), o.pos(), 'grupo', [o.u8(0x2980 + i) for i in range(3)]); Path(sys.argv[4]).write_bytes(o.estado())

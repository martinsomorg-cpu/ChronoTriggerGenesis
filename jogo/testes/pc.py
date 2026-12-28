"""Onde o processador esta: le os registros do 68000 dentro da fotografia do emulador. uso: from pc import regs; regs() -> dict, onde(pc) -> funcao+deslocamento"""
import struct, bisect, md_estado
S7 = sorted((int(p[0], 16) & 0xFFFFFF, p[2]) for p in (l.split() for l in open('out/symbol.txt', encoding='latin1')) if len(p) >= 3 and p[1] in 'tT'); E7 = [a for a, _ in S7]
def onde(a):
    a &= 0xFFFFFF; i = bisect.bisect_right(E7, a) - 1
    return f"{S7[i][1]}+{a - S7[i][0]:x}" if i >= 0 else hex(a)
_pos = None
def _ve(b, i):
    r = struct.unpack_from('<17IHII', b, i); a7 = r[15]
    return r if 0x200 < r[16] < 0x400000 and not r[16] & 1 and not r[17] & 0x58E0 and (a7 & 0xFF0000) == 0xFF0000 and a7 in (r[18], r[19]) and r[18] >> 24 == a7 >> 24 else None
def regs():
    global _pos
    md_estado.salva('out/_pc.sta'); b = open('out/_pc.sta', 'rb').read()
    if _pos is None or not _ve(b, _pos): _pos = next((i for i in range(0x20000, 0x24000) if b[i + 62] == 0xFF and _ve(b, i)), None)
    if _pos is None: return None
    r = _ve(b, _pos); return dict(d=r[:8], a=r[8:16], pc=r[16], sr=r[17], usp=r[18], isp=r[19])

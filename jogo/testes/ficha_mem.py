"""A ficha dos herois e a luta na memoria do nosso jogo, pelos enderecos do SNES (src/regras_mapa.h), para os testes que so tem o modulo testar.
F = Ficha(t); F.hp(k) e F.cura() (enche a ficha dos sete e, na luta, os tres que lutam)"""
import re
from pathlib import Path
MAPA = [(int(a, 16), int(b, 16), r, int(o), int(c, 16)) for a, b, r, o, c in
        re.findall(r'\(a\) >= (0x[0-9A-F]+) && \(a\) < (0x[0-9A-F]+) \? (RM|RF) - (\d+) \+ (0x[0-9A-F]+)', Path('src/regras_mapa.h').read_text(encoding='utf8'))]


class Ficha:
    def __init__(self, t): self.t = t; self.S = lambda n: next(a for nm, a in t.simb.items() if nm == n or nm.startswith(n + '.'))
    def onde(self, a):
        for i, f, r, o, c in MAPA:
            if i <= a < f: return ((self.t.u32(self.S('regras_base')) if r == 'RM' else self.S('regras_fica') + 609) - o + c - a) & 0xFFFF
        raise KeyError(hex(a))
    def u8(self, a): return self.t.u8(self.onde(a))
    def u16(self, a): return self.u8(a) | self.u8(a + 1) << 8
    def poe(self, a, v): import ctypes; ctypes.c_uint8.from_address(self.t.ram + (self.onde(a) ^ 1)).value = v
    def hp(self, k): return self.u16(0x2603 + 0x50 * k)
    def cura(self):
        for k in range(7):
            for b in range(2): self.poe(0x2603 + 0x50 * k + b, self.u8(0x2605 + 0x50 * k + b))
        if self.t.u8(self.S('em_batalha')) and self.t.u32(self.S('regras_base')):
            for k in range(3):
                if self.u8(0x96F5 + k) == 1 and self.u16(0x5E32 + 0x80 * k) < 1000:
                    for b in range(2): self.poe(0x5E30 + 0x80 * k + b, self.u8(0x5E32 + 0x80 * k + b))

"""Em que linha da TV o anel da pista termina, em media, por velocidade e horizonte (menos = mais rapido).  CTMD_ROM / CTMD_SIMB escolhem a ROM"""
from md import *
import ctypes as C, testar
def poe(n, v):
    for k, b in enumerate((v & 0xFFFF).to_bytes(2, "big")): C.c_uint8.from_address(testar.ram + ((simb[n] + k) ^ 1)).value = b
roda(330); x = 300; poe("pede", 1); o = []
for h in (56, 87):
    poe("pede_h", h); poe("pede_x", x); roda(60)
    for v in (0, 3, 8, 14, 18, 22, -18):
        s = []
        for k in range(60): x = (x + v) & 1023; poe("pede_x", x); poe("pede_h", h); roda(1); f = var("fim_anel"); s.append(f if f >= 224 else f + 262)
        s = np.array(s[4:]) if "np" in globals() else s[4:]; o.append(f"h{h} v{v}: {sum(s)/len(s)-262:.1f}")
print("MEDIA", " | ".join(o))

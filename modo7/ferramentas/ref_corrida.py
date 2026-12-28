"""Uma corrida inteira no SNES, da largada a volta da vitoria, com foto, RAM e botoes de cada quadro: out/corrida_snes.npz; o som vai para out/som_snes.npz."""
import base, sys, numpy as np, random, ctypes as C
from base import *
from corre import liga
L = [0x80000 - k * 0x1000 for k in (100, 20, 8)]                         # onde solta cada turbo
o = liga(0); u = o.u16; F, R, B, A = [], [], [], []; fim = 0; o.grava = True; o.audio.clear()
for q in range(4200):
    bot = []
    if q >= 225 and u(0xBC) and not u(0xB0):
        c = u(0xBC); d = u(0x4F) - u(0x74); D = u(0x51) + (u(0x53) << 16); E = u(0x76) + (u(0x78) << 16)
        if D <= E: d = d - 0x30 if u(0x74) < 0x38 else d + 0x30                     # atras: vai para o lado e passa; na frente: fecha o rival
        bot = (["DOWN"] if d < -4 else ["UP"] if d > 4 else []) + (["B"] if any(l <= D < l + 0x3000 for l in L) and q % 4 < 2 else [])
        bot += ["X"] if 300 <= c < 420 else ["A"] if 600 <= c < 720 else ["X"] if 1000 <= c < 1040 else ["A"] if 1300 <= c < 1360 else []        # inclina a camera, ida e volta
    o.roda(1, *bot); F.append(np.asarray(o.foto().convert("RGB").crop((0, 0, 256, 224)))); R.append(np.frombuffer(C.string_at(o.ram, 0x100), np.uint8)); B.append("+".join(bot)); A.append(len(o.audio) // 4)
    fim += u(0xB0) > 0
    if fim > 1300 or q > 400 and not u(0xBC) and fim: break
np.savez_compressed(OUT/"som_snes.npz", x=np.frombuffer(bytes(o.audio), np.int16).reshape(-1, 2), a=np.array(A), taxa=o.taxa)
np.savez_compressed(OUT/"corrida_snes.npz", foto=np.stack(F), ram=np.stack(R), botoes=np.array(B)); R = np.stack(R); w = lambda a: R[:, a].astype(int) | R[:, a + 1].astype(int) << 8
print("quadros", len(F), "corrida", int(w(0xBC).max()), "fim", sorted(set(w(0xB0).tolist())), "resultado", hex(u(0x380)))

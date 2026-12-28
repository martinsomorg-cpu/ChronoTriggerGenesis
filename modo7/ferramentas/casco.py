"""Casco de Lavos no espaco (FF24): velocidade das estrelas em cada quadro e a Terra, tiradas da cena rodando no SNES.  -> dados/casco_tab.s, dados/terra.bin, dados/terra_cor.bin"""
import base
from corre import *
from ppu import Quadro
import numpy as np
D = M7/"dados"; s8 = lambda a: a - 256 if a > 127 else a
o = liga(0x24); ant = None; V = []; o.roda(37)
for k in range(37, 1300):
    o.roda(1); v = tuple(s8(int(o.u8(0xB00 + i))) for i in (0, 2, 4))
    if k > 37 and v != ant: V.append((k - 38,) + v); ant = v
Q = Quadro(o.estado()); t = Q.tiles((Q.reg[1] & 7) << 13, 4); im = np.zeros((224, 256), np.uint8)
F = [int(c) for n in range(96, 112) for c in t[n][:2, :2].ravel()]          # as 16 formas da estrela
for x, y, hf, vf, n, pr, pal, big in reversed(Q.oam):
    if n >= 96 or x <= -16 or y >= 224: continue
    b = np.block([[t[n], t[n + 1]], [t[n + 16], t[n + 17]]]) if not big or True else 0; w = im[y:y + 16, x:x + 16]; b = b[:w.shape[0]]; w[b > 0] = b[b > 0]
ys, xs = np.nonzero(im); H, W = ys.max() // 8 + 1, xs.max() // 8 + 1; y0 = ys.min() // 8; im = im[y0 * 8:H * 8, :W * 8]; h = H - y0
B = im.reshape(h, 8, W, 8).transpose(0, 2, 1, 3).reshape(-1, 64); u, i = np.unique(np.vstack([np.zeros((1, 64), np.uint8), B]), axis=0, return_inverse=True); i = i.ravel()[1:]
(D/"terra.bin").write_bytes((u[1:, ::2] << 4 | u[1:, 1::2]).astype(np.uint8).tobytes())
cor = lambda c: ".word " + ",".join(str(int(b * 7 / 31 + .5) << 9 | int(g * 7 / 31 + .5) << 5 | int(r * 7 / 31 + .5) << 1) for r, g, b in c.tolist())
s = "    .globl casco_vel, casco_estrela, casco_cor, terra_tam, terra_mapa, terra_blocos\n    .align 2\ncasco_vel:\n" + "".join("    .word %d\n    .byte %d,%d,%d,0\n" % v for v in V) + "    .word 32767,0,0\ncasco_estrela: .byte " + ",".join(map(str, F)) + "\ncasco_cor: " + cor(Q.rgb[128:144]) + "\n    " + cor(Q.rgb[144:160]) + "\nterra_tam: .word %d,%d,%d,%d\nterra_mapa: .word " % (len(u) - 1, W, h, y0) + ",".join(map(str, i.tolist())) + '\n    .align 2\nterra_blocos: .incbin "dados/terra.bin"\n    .align 2\n'
(D/"casco_tab.s").write_text(s, newline="\n"); print("casco:", len(V), "mudancas de velocidade; Terra", W, "x", h, "blocos,", len(u) - 1, "diferentes")

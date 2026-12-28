"""Linha do tempo da FF 9B no SNES: mosaico, mapa da camada 1 (de onde vem cada casa), janela, camada 3, sprites -> out/t9b.npz"""
from base import *
from original import Original
from ppu import Quadro
import numpy as np
o=Original(); o.roda(5); o.restaura((OUT/"antes_9b_2.sta").read_bytes()); R={k:[] for k in "q mos mapa w h3 v3 oam cor tm rgbf bri vs s1 map3 t3 dp".split()}
for q in range(1240):
    o.roda(1,*(["A"] if q<60 and q%8<4 else [])); Q=Quadro(o.estado())
    if q==80: print("mapas",Q.mapa(0).shape,Q.mapa(1).shape,Q.mapa(2).shape)
    if q<72: continue
    R["q"].append(q); R["mos"].append(Q.reg[6]); m=Q.mapa(0); R["mapa"].append(np.resize(m,(64,64)).astype(np.uint16) if m.shape!=(64,64) else m.astype(np.uint16)); R["map3"].append(Q.mapa(2).astype(np.uint16)[:32,:32]); R["t3"].append(bytes(Q.vram[(Q.reg[0x0C]&15)*8192:][:2048]))
    R["w"].append(np.stack([np.asarray(Q.por_linha(r,Q.reg[r]))[:224] for r in (0x26,0x27,0x28,0x29)]).astype(np.uint8)); h,v=Q.rolagem(2); R["h3"].append(h[:224].astype(np.int16)); R["v3"].append(v[:224].astype(np.int16))
    R["s1"].append([int(Q.rolagem(0)[0][0]),int(Q.rolagem(0)[1][0]),int(Q.rolagem(1)[0][0]),int(Q.rolagem(1)[1][0])])
    R["oam"].append(np.array(Q.oam,np.int16)); R["cor"].append(np.asarray(Q.rgb).astype(np.uint8)); R["tm"].append([Q.reg[i] for i in range(0x2C,0x34)]); R["rgbf"].append(Q.cor_fixa); R["bri"].append(Q.brilho); R["dp"].append(np.frombuffer(bytes((__import__("ctypes").c_uint8*0x1000).from_address(o.ram)),np.uint8).copy())
V=Q; np.savez_compressed(OUT/"t9b.npz",**{k:np.array(v) for k,v in R.items() if v and k!="vs"})

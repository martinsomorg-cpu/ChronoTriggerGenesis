"""python grava9b.py X (terceira pessoa do grupo: 1, 2, 3 ou 5): do estado antes_9b_X.sta ao fim da FF 9B -> out/t9b_X.npz (cores, sprites, variaveis do programa); a do 2 leva tambem a memoria de video da sala."""
from base import *
from original import Original
from ppu import Quadro
import numpy as np, sys, ctypes as C
X=sys.argv[1]; o=Original(); o.roda(5); o.restaura((OUT/f"antes_9b_{X}.sta").read_bytes()); R={k:[] for k in "q oam cor dp foto raio".split()}; V=None
for q in range(1290):
    o.roda(1,*(["A"] if q<60 and q%8<4 else []))
    if q<64: continue
    if X!="2" and q>200: break
    Q=Quadro(o.estado()); 
    if q==90: V=dict(vram=np.frombuffer(bytes(Q.vram[:0x10000]),np.uint8).copy(),cg=np.asarray(Q.rgb).copy(),rolbg=np.array([Q.h[:3],Q.v[:3]]))
    w=np.stack([np.asarray(Q.por_linha(r,Q.reg[r]))[:224] for r in (0x28,0x29)]).astype(int); R["raio"].append(int((w[1]-w[0])[112]+1)//2 if w[1][112]>=w[0][112] else 0)
    R["q"].append(q); R["oam"].append(np.array(Q.oam,np.int16)); R["cor"].append(np.asarray(Q.rgb).astype(np.uint8)); R["dp"].append(np.frombuffer(bytes((C.c_uint8*0x1000).from_address(o.ram)),np.uint8).copy()); R["foto"].append(np.asarray(o.foto().convert("RGB"))[:224,:256])
np.savez_compressed(OUT/f"t9b_{X}.npz",**{k:np.array(v) for k,v in R.items()},**V); print("9B",X,len(R["q"]))

"""Prova: com o save 14, anda ate a Epoch, decola e voa; imprime os modos de video usados (so o 1). Precisa do save; so conferencia."""
import sys; 
import base, numpy as np
from base import *
from original import Original
from ppu import Quadro
from PIL import Image
o=Original(sram=str(next(SAVES.glob("ctsave14*.srm")))); o.roda(400); o.roda(4,"START"); o.roda(90); o.roda(4,"START"); o.roda(90); o.roda(4,"A"); o.roda(300)
fs=[]; md=set()
def f(): fs.append(o.foto().convert("RGB").crop((0,0,256,224)))
f()
for b,n in (("DOWN",10),("LEFT",9),("LEFT",2),("DOWN",1),("LEFT",2),("DOWN",1),("LEFT",1)):
    o.roda(n,b); o.roda(4); o.roda(4,"A"); o.roda(30)
f(); 
for b in ("A","UP","RIGHT","LEFT","B","DOWN","RIGHT","UP"):
    for k in range(80):
        o.roda(1,b) if b in("UP","RIGHT","LEFT","DOWN") or k<4 else o.roda(1)
        if k%8==0: Q=Quadro(o.estado()); md.add((hex(o.u16(0x100)),tuple(np.unique(Q.por_linha(5,Q.reg[5])[:224]&7).tolist())))
    f()
w=Image.new("RGB",(256*5,448)); [w.paste(x,(k%5*256,k//5*224)) for k,x in enumerate(fs)]; w.save("out/v.png"); print(md)

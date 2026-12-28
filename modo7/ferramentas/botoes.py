"""O que cada botao faz com a camera. Uso: botoes.py BOTAO modo"""
import base, sys, numpy as np
from base import *
from corre import liga
from ppu import Quadro
from PIL import Image
b, m = sys.argv[1], int(sys.argv[2],16)
o=liga(m); s16=lambda a:((np.asarray(a)&0xFFFF)^0x8000)-0x8000
o.roda(420); fs=[]; ant=None; ini=0; log=[]
for q in range(420,1000):
    o.roda(1,*([b] if q<424 or (q>=700 and q<760) else []))
    if q in (423,450,480,520,600,740,780,860): fs.append(o.foto().convert("RGB").crop((0,0,256,224)))
    if q%4==0:
        Q=Quadro(o.estado()); a=[s16(Q.por_linha16(0x1B+i,Q.m7[i])) for i in range(4)]
        A=[float(np.hypot(a[0][y],a[2][y])) for y in (80,150,220)]
        ang=float(np.degrees(np.arctan2(a[2][150],a[0][150])))
        z=(round(ang,1),[round(x) for x in A],Q.centro[1],int(np.argmax(Q.por_linha(5,0)==7)))
        if z!=ant: log.append((q,z,Q.centro[0])); ant=z
w=Image.new("RGB",(256*8,224))
for k,f in enumerate(fs): w.paste(f,(k*256,0))
w.save(OUT/f"bt_{b}_{m}.png")
print(b,m,len(log),*log[:3],'...',*log[-2:],sep='\n  ')

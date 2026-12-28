"""O que cada cena de modo 7 (FF n) usa: giro, escala, perspectiva. Uso: outras.py n"""
import base, sys, numpy as np
from base import *
from corre import liga
from ppu import Quadro
from PIL import Image, ImageDraw
n=int(sys.argv[1],16); o=liga(n); s16=lambda a:((np.asarray(a)&0xFFFF)^0x8000)-0x8000
w=Image.new("RGB",(1536,224)); L=[];modos=set(); fs=[]
for k in range(150):
    o.roda(10); Q=Quadro(o.estado()); 
    m=Q.por_linha(5,Q.reg[5])&7; z=np.nonzero(m==7)[0]; modos|=set(m.tolist()) if Q.brilho else set()
    if k%6==5 and len(fs)<24 : fs.append(o.foto().convert("RGB").crop((0,0,256,224)).resize((128,112)))
    if len(z)<4 or not Q.brilho&15: continue
    a=[s16(Q.por_linha16(0x1B+i,Q.m7[i])) for i in range(4)]
    esc=np.hypot(a[0],a[2])[z]/256; ang=np.degrees(np.arctan2(a[2],a[0]))[z]
    L.append((k*10,ang[len(z)//2],esc.min(),esc.max(),ang.std(),len(z),len({x[0] for x in Q.canais}&{0x211B,0x211D}),tuple(Q.centro)))
w=Image.new("RGB",(128*24,112))
for k,f in enumerate(fs): w.paste(f,(k*128,0))
ImageDraw.Draw(w).text((2,2),"FF%02X"%n,fill=(255,255,0)); w.save(OUT/f"outra_{n:02X}.png")
if L:
    a=np.array([x[1] for x in L]); print("FF%02X modos %s quadros m7 %d-%d angulos %d (%.0f a %.0f) escala %.2f a %.2f, perspectiva %s, linhas %d-%d"%(n,modos,L[0][0],L[-1][0],len(set(a.round())),a.min(),a.max(),min(x[2] for x in L),max(x[3] for x in L),sum(x[3]>x[2]*1.05 for x in L),min(x[5] for x in L),max(x[5] for x in L)))
else: print("FF%02X sem modo 7; modos %s"%(n,modos))

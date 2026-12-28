"""FF 9B no lugar dela (cena 172): roda o roteiro verdadeiro, pula a luta (D8 em 0582) e guarda o estado logo antes do comando -> modo7/out/antes_9b.sta. Rodar de dentro de jogo_golpes."""
import sys; X = int(sys.argv.pop(1)) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 2
sys.path[:0]=["testes","ferramentas"]
from entra_snes import entra
import ctypes as C, numpy as np
from PIL import Image
o=entra(172,8,30,[0,4,X]); P=0x1180+18; F=[]; v=None; T=[]
def poe(a,x): C.c_uint8.from_address(o.ram+a).value=x&255; C.c_uint8.from_address(o.ram+a+1).value=x>>8
v2=None; LUTA=bytes.fromhex("0709 0e01 03 0309 0e00 00 0b09 000d 00 0706 080f 00 f900 4001 0000 d2".replace(" ",""))      # o que o comeco da luta deixa em 7E29B0 (FieldBtlPc e FieldBtlObj)
for q in range(14000):
    o.roda(1,*(["A"] if q%24<4 else ["UP"] if o.u16(P)<0x400 else []))
    p=o.u16(P)
    if p!=v: T.append((q,hex(p))); v=p
    if len(sys.argv)>1 and q>1500 and q%60==0: b=bytes((C.c_uint8*60).from_address(o.ram+0x29B0)); print(q,hex(p),b.hex(" ")) if b!=v2 else None; v2=b
    if len(sys.argv)>1 and q==1500+900: break
    if len(sys.argv)==1 and p in (0x582,0x57E): poe(P,0x585); C.memmove(o.ram+0x29B0,LUTA,len(LUTA))
    if q==1500: poe(P,0x573)
    if q%300==0: F.append(np.asarray(o.foto().convert("RGB").crop((0,0,256,224)).resize((128,112))))
    if 0x6F1<=p<=0x700: open("../modo7/out/antes_9b_%d.sta" % X,"wb").write(o.estado()); print("CHEGOU",q,hex(p)); break
print(len(T),T[-8:],o.u16(0x100))
while len(F)%10: F.append(F[0]*0)
Image.fromarray(np.vstack([np.hstack(F[j:j+10]) for j in range(0,len(F),10)])).save("../modo7/out/f9b_%d.png" % X + "")

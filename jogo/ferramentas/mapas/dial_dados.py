"""O seletor de epocas da Epoch (C2:6A34): as ondas que giram, o relogio, os nomes e as cores.  python dial_dados.py -> confere com out/dial_12.npz e faz out/zoom.png"""
from base8 import *
from rom import ROM,descomprime
import math
NIV=[0,49,87,119,146,174,206,255]; lv=lambda v:min(range(8),key=lambda i:abs(NIV[i]-(v*8+(v>>2))))
C3=ROM[0x03E000:0x040000]; PK=ROM and bytes(descomprime(0x038000))+bytes(4096); COR=bytearray(descomprime(0x06FB00)); COR[0x1A2]=COR[0x1A3]=0xFF; COR=bytes(COR)
def textura():
    m=np.frombuffer(bytes(descomprime(0x062000)),np.uint8)[:2048].reshape(32,32,2)[...,0]; px=np.frombuffer(bytes(ROM[0x06F700:0x06FB00]),np.uint8); px=np.stack([px>>4,px&15],1).reshape(-1,8,8)
    return px[m%32].transpose(0,2,1,3).reshape(256,256)
def metade(T):
    q=T.reshape(128,2,128,2).transpose(0,2,1,3).reshape(128,128,4); return np.round(q.mean(-1)).astype(np.uint8)
sen=lambda a:math.sin(a*math.pi/512); cos_=lambda a:math.cos(a*math.pi/512)
N=128                                       # angulos: de 8 em 8 (uma volta = 1024)
def codigo():
    """por angulo, 128 vezes move.b d16(a0),(a2)+ ou (a3)+ : le a textura no lugar de cada par de pontos; palavras pares para a2, impares para a3"""
    o=bytearray()
    for k in range(N):
        a,c=cos_(k*8),sen(k*8+128)
        for i in range(128):
            X=2*i+.5-128; u=int(math.floor(a*X/2+.5))&127; v=int(math.floor(c*X/2+.5))&127; o+=(0x16E8 if i&2 else 0x14E8).to_bytes(2,"big")+(v<<8|u).to_bytes(2,"big")
        o+=b"\x4e\x75"
    return bytes(o)
def eixos(): return np.array([[round(256*sen(k*8+128)),round(256*cos_(k*8))] for k in range(N)],np.int16)
def quadros(n):
    """os quadros (endereco em C3) da animacao n"""
    p=(C3[2*n]|C3[2*n+1]<<8)-0xE000; r=[]; vi=set()
    while p not in vi:
        vi.add(p); o=C3[p]
        if o in (0,1,2,5): p+=2
        elif o==3: d=C3[p+1]; d-=256*(d>127); p+=d if d else 1; 
        elif o==4: r.append(C3[p+1]|C3[p+2]<<8); p+=4
        else: break
        if o==3 and not d: break
    return r
def pecas(q): q-=0xE000; s=lambda v:v-256*(v>127); return [(s(C3[q+1+4*i]),s(C3[q+2+4*i]),C3[q+3+4*i]|C3[q+4+4*i]<<8) for i in range(C3[q])]
LST=ROM[0x027321:0x027361]
def tile(t):                                # um desenho 8x8 do SNES, como o seletor monta a memoria de video
    b=PK[LST[t]*32:][:32] if t<64 else PK[0x800+(t-64)*32:][:32]; return np.array([[sum((b[o+2*y]>>(7-x)&1)<<k for k,o in enumerate((0,1,16,17))) for x in range(8)] for y in range(8)],np.uint8)
def nomes():
    us=sorted({w&0x1FF for n in range(0x37,0x45) for q in quadros(n) for _,_,w in pecas(q)}); on=np.zeros(128,np.uint8); on[us]=np.arange(len(us)); return us,on,np.stack([tile(t) for t in us])
def relogio():
    q=quadros(0x36); assert len(set(q))==1,q; P=pecas(q[0]); x0=min(p[0] for p in P); y0=min(p[1] for p in P); I=np.zeros((max(p[1] for p in P)+16-y0,max(p[0] for p in P)+16-x0),np.uint8)
    for x,y,w in reversed(P):
        t=w&0x1FF; b=np.vstack([np.hstack([tile(t),tile(t+1)]),np.hstack([tile(t+16),tile(t+17)])]); b=b[:,::-1] if w&0x4000 else b; b=b[::-1] if w&0x8000 else b; d=I[y-y0:y-y0+16,x-x0:x-x0+16]; d[b>0]=b[b>0]
    h,w=[(n+7)//8*8 for n in I.shape]; J=np.zeros((h,w),np.uint8); J[:I.shape[0],:I.shape[1]]=I; return 0x88+x0,0x60+y0,J.reshape(h//8,8,w//8,8).transpose(0,2,1,3).reshape(-1,8,8),w//8,h//8,q[0]
if __name__=="__main__":
    from PIL import Image
    T=textura(); print("cores usadas",np.bincount(T.ravel(),minlength=16)); Z=np.load(AQ+"/out/dial_12.npz"); k=175; r=Z["r"][k].astype(int); A=r[0xB30+7*64+0x18]|r[0xB30+7*64+0x19]<<8; print("angulo",A)
    P=np.array([[(c>>s&31)*8+(c>>s+2&7) for s in (0,5,10)] for c in (r[0x920:0x940:2]|r[0x921:0x941:2]<<8)],np.uint8); best=None
    for d in range(-3,4):
        o=np.zeros((224,256),int)
        for y in range(224):
            t=A-896+4*(y+d); X=np.arange(256)-128; Y=y+1-112; o[y]=T[(np.floor(sen(t+128)*X+cos_(t)*Y)).astype(int)&255,(np.floor(cos_(t)*X+sen(t+128)*Y)).astype(int)&255]
        e=np.abs(P[o].astype(int)-Z["f"][k])[:, :80].mean(); print(d,round(e,2)); best=min(best or (9e9,),(e,d,P[o])) if best is None or e<best[0] else best
    h=metade(T); E=eixos(); C=np.frombuffer(codigo(),">u2").reshape(N,257)[:,1:256:2]; m=np.zeros((224,256),int)
    for j in range(113):
        t=(A-896+4*(2*j)-2+4*best[1]+4)>>3&127; Y2=4*j-223; b=((E[t][0]*Y2>>10)&127)|((E[t][1]*Y2>>10)&127)<<8; o=C[t].astype(int)+b; l=np.repeat(h[(o>>8)&127,o&127],2)
        for y in (2*j-1,2*j):
            if 0<=y<224: m[y]=l
    print("nomes",len(nomes()[0]),"relogio",relogio()[:2],relogio()[3:],"codigo",len(codigo())); Image.fromarray(np.hstack([Z["f"][k],best[2],P[m]])).save(AQ+"/out/zoom.png")

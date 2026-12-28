"""Cores dos sprites dos 8 mapas: que linha de cores do SNES cada desenho usa (roteiro + animacoes) e, por grupo de herois, as 13 cores da paleta 3 e a linha do Mega de cada linha do SNES"""
from base8 import *
from cores import lab,LAB_MD,LAB_SOMBRA,CLARO
from rom import ROM,ponteiro,descomprime
import re,itertools,pickle
C3=ROM[0x03E000:0x040000]; PC3=np.array([1,1.2,1.2])
def quadros_da_anima(a):
    """(quadro) de cada comando 4 da animacao no endereco a de C3"""
    r=[];p=a-0xE000;vi=set()
    while 0<=p<len(C3) and p not in vi:
        vi.add(p); o=C3[p]
        if o in (0,1,2,5): p+=2
        elif o==3:
            d=C3[p+1]; d=d-256 if d&128 else d
            if not d: break
            p+=d
        elif o==4: r.append(C3[p+1]|C3[p+2]<<8); p+=4
        elif o==6: p+=8
        else: break
    return r
def pecas(e):
    p=e-0xE000; n=C3[p]
    if n>40: return []
    return [((C3[p+1+4*i]^128)-128,(C3[p+2+4*i]^128)-128,C3[p+3+4*i]|C3[p+4+4*i]<<8) for i in range(n) if p+4+4*i<len(C3)]
def uso(n):
    """{(linha 0-7, tile16, vira): ...} -> histograma [linha][cor] com os desenhos do mapa n; vram: os 512 tiles de sprite na chegada"""
    o,_=R.desmonta(Mundo(n).roteiro); t=[" ".join(o[p][:2]) for p in sorted(o)]; cor=0; U={}
    for l in t:
        m=re.search(r"SetSprPalette ([0-9A-F]+)",l)
        if m: cor=int(m[1],16)>>1&7
        m=re.search(r"SetAnim ([0-9A-F]+)",l)
        if m:
            i=int(m[1],16)*2
            for q in quadros_da_anima(C3[i]|C3[i+1]<<8):
                for dx,dy,w in pecas(q): U[(cor|(w>>9&7),w&0x1FF)]=1
    return list(U)
def tile16(v,t): return np.block([[v[t],v[(t+1)&511]],[v[(t+16)&511],v[(t+17)&511]]])
def vram_obj(n): q=QuadroRom(n); return q.tiles(0,4)[:512],np.asarray(q.rgb)
def rgb15(c): return np.stack([c&31,c>>5&31,c>>10&31],-1).astype(float)
def herois():
    pal=np.frombuffer(bytes(descomprime(ponteiro(0x06FEA0,0))),"<u2").reshape(8,16)[:7,:8]; g=np.frombuffer(bytes(descomprime(ponteiro(0x06FDF0,0))),np.uint8)
    def tl(b): b=b.reshape(-1,32); o=np.zeros((len(b),8,8),np.uint8); return sum(((b[:,[2*y+(k&1)+(k>>1)*16 for y in range(8)]][:,:,None]>>np.arange(7,-1,-1)&1)<<k) for k in range(4)).astype(np.uint8)
    T=tl(g); H=np.stack([np.bincount(T[m*32:m*32+32].ravel(),minlength=16)[:8] for m in range(7)]); return rgb15(pal.astype(int)),H,T
CORES=lab(CLARO)*PC3; NAVE=.5; BRANCO=511; PRETO=0; FIXAS=[]                 # FIXAS: cores que o mapa pede (as nuvens do 1000 d.C.), r+8g+64b
def linha_custo(L,w,cr): return (w[:,None]*((L[:,None]-CORES[cr][None])**2).sum(-1))          # [cor, lugar]
def pal3(n,grupo,d,X,voltas=6):
    """d: paletas do mapa (pickle); X: classes [(cores rgb 0-31 [16], peso [16])]; devolve 13 cores, linha por classe, troca por classe"""
    LN=[[(int(f) if s<0 else -1) for f,s in zip(d["fix"][p],d["seg"][p])] for p in range(3)]
    G=[(lab(c/31)*PC3,w) for c,w in X]; base=[]
    for L,w in G: base.append([sum(np.where(np.array(l)[None]>=0,linha_custo(L,w,np.maximum(l,0)),1e9).min(1)) for l in LN])
    melhor=None
    for ini in range(4):
        r=np.random.default_rng(ini); em3=np.array([len(b)>0 and (i>=8 or r.random()<.6) for i,b in enumerate(base)]); S=None
        for v in range(voltas):
            W=np.concatenate([linha_custo(L,w,np.arange(512)) for (L,w),e in zip(G,em3) if e]+[np.full((2+len(FIXAS),512),1e7)]); W[-2,BRANCO]=0; W[-1,PRETO]=0
            for i_,c_ in enumerate(FIXAS): W[-3-i_,c_]=0
            if S is None:
                S=[]; m=np.full(len(W),1e9)
                while len(S)<13: j=int(np.minimum(m[:,None],W).sum(0).argmin()); S.append(j); m=np.minimum(m,W[:,j])
            from cores9 import troca15
            S=troca15(W,S); c3=np.array([linha_custo(L,w,S).min(1).sum() for L,w in G]); novo=c3<=np.array([min(b) for b in base]); 
            if (novo==em3).all(): break
            em3=novo
        tot=np.minimum(c3,[min(b) for b in base]).sum()
        if melhor is None or tot<melhor[0]: melhor=(tot,list(S),c3)
    tot,S,c3=melhor; [S.remove(c_) for c_ in [BRANCO,PRETO]+FIXAS]; S=[BRANCO,PRETO]+FIXAS+sorted(S); lin=[3 if c<=min(b) else int(np.argmin(b)) for c,b in zip(c3,base)]
    tro=[[0]+[1+int(np.where(np.array(LN[l] if l<3 else S)>=0,((L[k][None]-CORES[np.maximum(LN[l] if l<3 else S,0)])**2).sum(-1),1e9).argmin()) for k in range(1,16)] for (L,w),l in zip(G,lin)]
    return S,lin,tro,[float((min(c,min(b))/max(w.sum(),1e-9))**.5) for c,b,(L,w) in zip(c3,base,G)]
def classes(n,grupo,H,pal,hp,hh):
    X=[]
    for r in range(8): w=H[r].astype(float); w[0]=0; X.append((rgb_(pal[128+16*r:144+16*r]),w/max(w.sum(),1)*(NAVE if r==0 else .1)*(w.sum()>0)))
    for m in grupo: c=np.zeros((16,3)); c[:8]=hp[m]; w=np.zeros(16); w[1:8]=hh[m][1:8]; X.append((c,w/w.sum()))
    return X
rgb_=lambda c: np.asarray(c,float)
if __name__=="__main__":
    for n in range(8):
        v,c=vram_obj(n); u=uso(n); H=np.zeros((8,16),int)
        for r,t in u: H[r]+=np.bincount(tile16(v,t).ravel(),minlength=16)
        print("mapa",n,"desenhos",len(u),"linhas",{r:(np.nonzero(H[r][1:])[0]+1).tolist() for r in range(8) if H[r].sum()})

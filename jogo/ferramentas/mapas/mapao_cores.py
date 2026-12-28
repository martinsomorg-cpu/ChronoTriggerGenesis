"""As 15 cores de cada mapa do Select"""
from mapao import *
import itertools,collections
def quantiza(P,peso,n=15):
    lv=np.array(NIV,float); C=np.array(list(itertools.product(range(8),repeat=3))); V=lv[C]; W=np.array([1,2,1.]); sat=lambda x:x.max(-1)-x.min(-1)
    d=((P[:,None]-V[None])**2*W).sum(2)+1.5*(sat(P)[:,None]-sat(V)[None])**2; d+=1500*((P.max(-1)>=30)[:,None]&(V.max(-1)==0)[None]); d=d*peso[:,None]; S=[]; b=np.full(len(P),1e15)
    for _ in range(n): k=int(np.minimum(b[:,None],d).sum(0).argmin()); S.append(k); b=np.minimum(b,d[:,k])
    for _ in range(8):
        for i in range(n): o=np.min([d[:,k] for j,k in enumerate(S) if j!=i],0); S[i]=int(np.minimum(o[:,None],d).sum(0).argmin())
    q=np.array([d[:,k] for k in S]).argmin(0); return [int(C[k][0]<<1|C[k][1]<<5|C[k][2]<<9) for k in S],q,V[S]
def pronto(n):
    """tabela [camada][desenho] = cima<<8 | baixo (0xFF = nao mexe, 0 = apaga, senao cor*17) e as 15 cores do Mega"""
    m,T,cg=tabela(n); F=figura(m,T); c5=np.stack([cg&31,cg>>5&31,cg>>10&31],1); P=(c5*8+(c5>>2)).astype(float); h=np.bincount(F.ravel(),minlength=128).astype(float); h[0]=0
    U=np.unique(T[T>0]); peso=np.maximum(h[U],2)**.8; md,q,V=quantiza(P[U],peso); L=np.zeros(128,int); L[U]=q+1
    t=np.where(T<0,128,np.where(T==0,0,L[np.maximum(T,0)])); return (t[...,0]<<8|t[...,1]),md,F,P,V,L
def md_de(c):
    lv=lambda v:min(range(8),key=lambda i:abs(NIV[i]-(v*8+(v>>2)))); return lv(c&31)<<1|lv(c>>5&31)<<5|lv(c>>10&31)<<9
def enfeites():
    """28 tiles do degrade (C2:68F4: azul de 0 a 31, sete linhas cada), os dois pontos que piscam e as cores deles"""
    from rom import ROM,u16; B=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16+1/32; G=np.zeros((28,8,8),int)
    for y in range(224):
        a=(y//7)*255/31; k=max(i for i in range(8) if NIV[i]<=a); f=0 if k==7 else (a-NIV[k])/(NIV[k+1]-NIV[k]); f=round(f*4)/4
        for x in range(8): G[y//8,y%8,x]=k+(f>B[y%4,x%4])
    t=np.zeros((2,8,8),int)
    for i in range(2):
        for y in range(8):
            for x in range(8): t[i,y,x]=sum((ROM[0x6F500+32*i+o+2*y]>>(7-x)&1)<<b for b,o in enumerate((0,1,16,17)))
    lv=lambda v:min(range(8),key=lambda i:abs(NIV[i]-(v*8+(v>>2)))); pal=[u16(0x6F540+2*i) for i in range(16)]; md=[lv(c&31)<<1|lv(c>>5&31)<<5|lv(c>>10&31)<<9 for c in pal]
    md[1]=0xEEE; md[2]=0x444; return G,t,md[1:]
if __name__=="__main__":
    from PIL import Image; I=[]
    for n in range(8):
        t,md,F,P,V,L=pronto(n); P=P.copy(); P[0]=(0,0,120); VV=np.vstack([[0,0,120],V]); a=P[F]; b=VV[L[F]]; print(n,"cores",len(np.unique(F)),"erro",np.abs(a-b)[F>0].mean().round(1)); I.append(np.vstack([a,b]).repeat(2,1))
    Image.fromarray(np.vstack([np.hstack(I[:4]),np.hstack(I[4:])]).astype(np.uint8)).save(AQ+"/out/zoom.png")

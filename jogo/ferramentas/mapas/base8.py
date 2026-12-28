"""O que os 8 mapas tem: blocos de 16 x 16 (com os que o roteiro troca), desenhos achatados, cores"""
import sys,os; from onde import J,AQ; os.chdir(J)
import numpy as np
from mundo_rom import Mundo; from cena_rom import QuadroRom; import roteiro_mapa as R
def trocas(n,m):
    """celulas que o roteiro muda: {(x,y): (valores da camada 1, valores da camada 2)}"""
    b=m.roteiro; o,_=R.desmonta(b); T={}
    for p,(nome,txt,L) in o.items():
        a=b[p-0x400+1:p-0x400+L]
        if nome=="SetMapCell": T.setdefault((a[1],a[2]),(set(),set()))[a[0]-1].add(a[3])
        if nome=="CopyMapBlock":
            for i in range(a[7]):
                for j in range(a[6]): T.setdefault((a[4]+j,a[5]+i),(set(),set()))[a[3]-1].add(int(m.camada[a[0]-1][a[2]+i,a[1]+j])&255)
    return T
def tiles(q): return q.tiles((q.reg[0x0B]&15)<<12,4)
def desenho(w,tl):                                       # palavras do SNES -> pontos com a cor 0-127 (0 = transparente)
    c=tl[w&0x3FF]; c=np.where((w&0x4000)[...,None,None]>0,c[...,::-1],c); c=np.where((w&0x8000)[...,None,None]>0,c[...,::-1,:],c); return np.where(c>0,c+((w>>10&7)*16)[...,None,None],0)
def carrega(n):
    m=Mundo(n); q=QuadroRom(n); T=trocas(n,m); pares={}
    c1,c2=m.camada
    for y in range(64):
        for x in range(96): pares.setdefault((int(c1[y,x]),int(c2[y,x])),[]).append((x,y))
    base=len(pares)
    for (x,y),(a,b) in T.items():
        if y<64 and x<96:
            for i in a|{int(c1[y,x])}:
                for j in {k+256 for k in b}|{int(c2[y,x])}: pares.setdefault((i,j),[])
    return m,q,T,pares,base
if __name__=="__main__":
    for n in range(8):
        m,q,T,pares,base=carrega(n); tl=tiles(q); K=np.array(list(pares)); A,B=desenho(m.m12[K[:,0]],tl),desenho(m.m12[K[:,1]],tl); pa,pb=m.m12[K[:,0]]>>13&1,m.m12[K[:,1]]>>13&1
        tro=((pb==1)&(pa==0))[...,None,None]; fr,fu=np.where(tro,B,A),np.where(tro,A,B); F=np.where(fr>0,fr,fu); d=F.reshape(-1,8,8); u={}
        for t in d:
            if not any(e.tobytes() in u for e in (t,t[:,::-1],t[::-1],t[::-1,::-1])): u[t.tobytes()]=1
        co=(pa|pb).any(-1) if 0 else 0; cobre=((pa==1)&(A>0).any((2,3)))|((pb==1)&(B>0).any((2,3)))
        print("mapa",n,"celulas trocadas",len(T),"blocos",base,"+",len(pares)-base,"| tiles achatados",len(u),"| de quem cobre",len({x.tobytes() for x in np.where(cobre[...,None,None],F,0).reshape(-1,64)}),"| cores usadas",len(np.unique(F)),"| camada 1 so",int(((A>0).any((2,3))&(B>0).any((2,3))).sum()),"celulas com as duas; fundo visto",round(float((F==0).mean()*100),1),"%")

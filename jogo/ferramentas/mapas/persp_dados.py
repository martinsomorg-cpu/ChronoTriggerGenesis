"""A cena do mapa em perspectiva (C6:E90F, mapa 0): textura, ceu e cores. Tudo sai da ROM; o ceu foi conferido com o SNES (115,80,B)"""
import inspect, mapao, mapao_cores as MC
from mapao import *
peso_=lambda h: np.maximum(h,2)**.8
def junta(md,q,U,V,P,peso,fundo,raso):                       # o mar e a beira: dois azuis escolhidos em luz e matiz; os outros 13 tons ficam para a terra
    r=~np.isin(U,[u for u in U if abs(P[u]-P[fundo]).max()<9 or abs(P[u]-P[raso]).max()<9]); m,k,_=MC.quantiza(P[U[r]],peso[r],13); n=np.zeros(len(U),int); n[r]=k
    n[~r]=[13 if abs(P[u]-P[fundo]).max()<9 else 14 for u in U[~r]]; return m+[0x420,0x640],n
def textura():
    d={}; exec(inspect.getsource(mapao.tabela).replace("def filtra(c): return 0 if","def filtra(c): return 0 if False and"),vars(mapao),d)      # aqui o mar aparece
    m,T,cg=d["tabela"](0); F=figura(m,T); c5=np.stack([cg&31,cg>>5&31,cg>>10&31],1); P=(c5*8+(c5>>2)).astype(float)
    U,h=np.unique(F,return_counts=True); md,q,V=MC.quantiza(P[U],np.maximum(h,2)**.8); L=np.zeros(128,int); L[U]=q+1; mar=U[np.argsort(-h)]; fundo=mar[0]; raso=[u for u in mar if P[u][2]>90 and P[u][0]<30][0]; md,q=junta(md,q,U,V,P,peso_(h),fundo,raso); L[U]=q+1; V=np.array([[NIV[c>>1&7],NIV[c>>5&7],NIV[c>>9&7]] for c in md])
    print('mar',P[fundo],P[raso]) if __name__=='__main__' else None
    t=np.zeros((112,256),np.uint8); t[8:104,:128]=(L[F].T*17); print("perspectiva: erro",np.abs(P[F]-V[L[F]-1]).mean().round(1)); return t,md
def ceu(b):                                                  # b: o azul (0-255) de cada linha
    B=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16+1/32; G=np.zeros((28,8,8),int)
    for y in range(224):
        a=b[y]; k=max(i for i in range(8) if NIV[i]<=a); f=0 if k==7 else round((a-NIV[k])/(NIV[k+1]-NIV[k])*4)/4
        for x in range(8): G[y//8,y%8,x]=1+k+(f>B[y%4,x%4])
    return G,[3<<1|2<<5|k<<9 for k in range(8)]
AZUL=[]                                                      # preenchido por linhas_azul
def linhas_azul():
    return [(7,9+k) for k in range(22)]+[(70,31)]      # cor fixa do SNES: (linhas, valor de 5 bits) [CERTO: medida]
SPR=[0x6731,0x56AA,0x294A,0x6318,0x4A52,0x4347,0x4287,0x2562,0x18,0x12,0x381D,0x1D]
if __name__=="__main__": print(linhas_azul()); textura()

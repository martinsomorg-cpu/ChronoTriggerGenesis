"""A nave submersa do mapa 4 (camada 1, linha 5 de cores): mede onde esta e como fica no plano A."""
from mundo_img import *
def acha(n=4,linha=5):
    m,q,TR,pares,base=carrega(n); c0=m.camada[0]; w=m.m12[c0]       # y,x,4
    R=[]
    for y in range(64):
        for x in range(96):
            if ((w[y,x]>>10&7)==linha).any(): R.append((x,y))
    return m,q,R,w
LUT=np.array([0 if i in (5,6,7,8,11) else i for i in range(16)])      # as cores que quase nao somam nada ficam vazias: aparece o mar
def pronta():
    """48 tiles (o 0 e vazio) e 24 linhas de 16+... : mapa de 16 x 12 celulas, a partir da celula (82,38) do mapa"""
    m,q,R,w=acha(); tl=tiles(q); b=Banco(); W=np.zeros((12,16),int)
    for y in range(6):
        for x in range(8):
            for k in range(4):
                v=w[19+y,41+x,k]; W[2*y+(k>>1),2*x+(k&1)]=b.poe(LUT[np.where((v>>10&7)==5,desenho(np.array([v]),tl)[0]&15,0)])
    return b.t,W
if __name__=="__main__":
    m,q,R,w=acha(); print(len(R),min(a for a,b in R),max(a for a,b in R),min(b for a,b in R),max(b for a,b in R)); print([k for k in dir(m) if k[0]!='_'])
    print(sorted(set((w>>10&7).ravel().tolist())))

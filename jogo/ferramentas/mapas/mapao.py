"""O mapa do Select (C2:631F): o mapa-mundi inteiro em 96 x 128 pontos, um ponto por meia celula.
python mapao.py -> out/mapao_ref.png (os 8: cores do SNES e do Mega) e confere o mapa 1 com o SNES (out/mapao_12.npz)"""
from base8 import *
from cores9 import CLARO
NIV=[0,49,87,119,146,174,206,255]
def tabela(n,px=3,py=2):
    """[2 camadas][256 desenhos][cima, baixo]: cor 0-127 do ponto; -1 = nao mexe; 0 = apaga.  E a paleta do SNES (128,3) em 0-31"""
    m,q,*_=carrega(n); tl=tiles(q); loc=0x1F0+n
    cor=tl[:,py,px].astype(int)                              # C2:6400: o ponto (3, 2) de cada tile
    def filtra(c): return 0 if (0x40<=c<0x4F if loc==0x1F3 else c in (0x0F,0x2F) or 0x24<=c<0x2C) else c
    T=np.full((2,256,2),-1)
    for c in (0,1):
        if c==0 and loc==0x1F5: continue
        for d in range(256):
            for k,p in ((0,1),(1,3)):
                w=int(m.m12[d+256*c][p]); v=int(cor[w&0x3FF]) if (w&0x3FF)<len(cor) else 0
                if v: T[c,d,k]=filtra(v|(w>>10&7)<<4)
    cg=np.asarray(q.cg)[:256]
    return m,T,cg
def figura(m,T):
    F=np.zeros((128,96),int)
    for c,cam in ((1,m.camada[1]-256),(0,m.camada[0])):
        for k in (0,1): v=T[c][cam&255][...,k]; F[k::2]=np.where(v>=0,v,F[k::2])
    return F

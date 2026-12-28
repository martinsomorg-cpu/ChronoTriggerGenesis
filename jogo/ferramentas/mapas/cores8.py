"""Cores dos 8 mapas: 3 paletas de 15; cada lugar da paleta segue UMA cor do SNES (o roteiro e as aguas mexem nela em tempo de jogo)."""
from base8 import *
from cores import lab, LAB_MD, LAB_SOMBRA
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
NC=int(os.environ.get("NC","15"))      # cores do terreno por paleta: 14 em 600 d.C. (a outra e a da nevoa)
CR=float(os.environ.get('CR','1')); PC=np.array([1,CR,CR]); LAM=float(os.environ.get("LAM",".3"))
_tinge=None
def tinge1():
    """600 d.C.: cores que aparecem mais na terra que no mar"""
    global _tinge
    if _tinge is None: _tinge=np.unpackbits(np.load(AQ+"/dados/medidas.npz")["terra"]).astype(bool)      # medido no SNES, com a cor da agua andando
    return _tinge
def estados(n):
    C=np.load(f"{AQ}/out/m8_{n}.npz")["cor"][:,:128].astype(float); 
    if n==1 and NC==15: C=np.where(tinge1()[None,:,None],np.minimum(C+np.array([1,1,2.]),31),C)*1.0      # a nevoa que o SNES soma, na media; as cores do mar ficam como sao: ali a nevoa e desenhada
    u,i=np.unique(C.reshape(len(C),-1),axis=0,return_index=True); return C[np.sort(i)][::max(1,len(i)//12)]
from cores import NIVEL
N255=np.array([0,27,49,71,87,103,119,130,146,157,174,190,206,228,255])
def converte(v,m):
    """cor do SNES (v[...,3] de 0 a 31) -> cor do Mega (r+8g+64b) na luz normal (m=0) ou na sombra (m=1): entre os 2 niveis vizinhos de cada canal, a que menos erra em luz e em matiz; cor quase cinza ganha metade a mais de cor, senao os degraus do Mega a apagam. A MESMA conta de mundo.c (inteiros)"""
    v=np.asarray(v).astype(int); x=v*8+(v>>2); y=(x[...,0]+2*x[...,1]+x[...,2])>>2; x=np.where((v.max(-1)-v.min(-1)<3)[...,None],x+((x-y[...,None])>>1),x).clip(0,255); T=N255[np.arange(8)*(1 if m else 2)]; ab=np.clip(np.searchsorted(T,x,"right")-1,0,6); melhor=None
    for k in range(8):
        i=ab+np.array([k&1,k>>1&1,k>>2]); e=T[i]-x; r,g,b=e[...,0],e[...,1],e[...,2]; E=r*r+2*g*g+b*b+6*((r-g)**2+(b-g)**2); c=i@np.array([1,8,64])
        if melhor is None: melhor,cor=E,c
        else: q=E<melhor; melhor=np.where(q,E,melhor); cor=np.where(q,c,cor)
    return cor
def segue_md(E,modos): v=np.clip(np.round(E),0,31).astype(int); return np.concatenate([converte(v,m) for m in range(modos)],-1)
def realce_lago(t,E):
    """600 d.C.: os lagos sao poucos e sumiam na conta: valem mais"""
    c=np.stack([E[x].mean((0,1)) for x in t]); return np.where((c[:,2]>c[:,0]+5)&(c[:,1]>c[:,0]+3)&(c[:,2]>14),float(os.environ.get('LAGO','8')),np.where((c.max(1)<8)&(c[:,2]<1.6*c[:,0]+1),float(os.environ.get('ESCURO','6')),1.))
def escolhe15(h,D,k=NC,ini=None):
    """k cores (linhas de D) que menos erram para o histograma h; troca uma por uma ate parar"""
    us=np.nonzero(h>0)[0]; W=h[us,None]*D[us][:,CAN_]; S=list(ini or [])
    m=W[:,S].min(1) if S else np.full(len(us),1e9)
    while len(S)<k: j=int(np.minimum(m[:,None],W).sum(0).argmin()); S.append(j); m=np.minimum(m,W[:,j])
    for _ in range(30):
        mu=False
        for a in range(k):
            r=S[:a]+S[a+1:]; m=W[:,r].min(1); v=np.minimum(m[:,None],W).sum(0); j=int(v.argmin())
            if v[j]<v[S[a]]*.9999 and j not in r: S[a]=j; mu=True
        if not mu: break
    return S
def paletas(n,sem=range(int(os.environ.get('SEM','10'))),nl=3,modos=None):
    global CAN_
    m,q,T,pares,base=carrega(n); tl=tiles(q); K=np.array(list(pares)); peso=np.array([len(v) or 1 for v in pares.values()],float)
    A,B=desenho(m.m12[K[:,0]],tl),desenho(m.m12[K[:,1]],tl); pa,pb=m.m12[K[:,0]]>>13&1,m.m12[K[:,1]]>>13&1
    tro=((pb==1)&(pa==0))[...,None,None]; fr,fu=np.where(tro,B,A),np.where(tro,A,B)
    if n==5: F=[A.reshape(-1,8,8),B.reshape(-1,8,8)]                      # o ceu anda sozinho: as camadas ficam separadas
    else: F=[np.where(fr>0,fr,fu).reshape(-1,8,8)]
    t=np.concatenate(F); w=np.repeat(peso,4); w=np.concatenate([w]*len(F)); H=np.stack([np.bincount(x.ravel(),minlength=128) for x in t]).astype(float); 
    if n==5: H[:,0]=0
    if modos is None: modos=1 if n==5 else 2 # 1 = so claro (as nuvens do mapa 0 clareiam por sprite e a sombra as apagaria); 2 = claro ou sombra, por desenho
    E=estados(n); L=lab(E/31)*PC; w=w*realce_lago(t,E[0]) if n==1 and NC==14 else w; TB=[LAB_MD*PC,LAB_SOMBRA*PC][:modos]; md=segue_md(E,modos)      # [estado, seguida]: cor do SNES 0-127 pela tabela clara, 128-255 pela da sombra
    RD=[X_[md] for X_ in TB]; D=np.concatenate([((L[:,:,None]-R0[:,None])**2).sum(-1).mean(0) for R0 in RD])                                                # [cor do SNES + 128*modo do desenho, cor seguida]
    LM=np.stack([R0.mean(0) for R0 in RD]); nc=128*modos                                            # [modo, cor seguida, lab]
    u=np.nonzero(H.sum(0)>0)[0]; CAN_=np.concatenate([u+128*m_ for m_ in range(modos)]); uH,inv=np.unique(H,axis=0,return_inverse=True); inv=inv.ravel(); cw=np.bincount(inv,weights=w); P_=uH*cw[:,None]**.75; ok=uH.sum(1)>0; melhor=None
    junta=lambda a_: np.stack([np.concatenate([P_[a_==p+nl*m_].sum(0) for m_ in range(modos)]) for p in range(nl)])                                         # [paleta, cor do SNES + 128*modo]
    for s in sem:
        r=np.random.default_rng(s); X=(uH@L.mean(0))/np.maximum(uH.sum(1),1)[:,None]; c=X[r.choice(len(X),nl,p=P_.sum(1)/P_.sum())]
        a=((X[:,None]-c[None])**2).sum(-1).argmin(1); a=a+(nl*(X[:,0]<np.average(X[:,0],weights=P_.sum(1))*.6) if modos>1 else 0); ref=None
        for v in range(30):
            use=junta(a); tudo=use.sum(0); PEN=0 if ref is None else LAM*np.concatenate([((LM[m_][None]-ref[:,None])**2).sum(-1) for m_ in range(modos)])
            S=[escolhe15(use[p]+1e-3*tudo,D+PEN) for p in range(nl)]
            j=[np.array(CAN_)[S[p]] for p in range(nl)]; q_=np.stack([j[p][(D+PEN)[:,j[p]].argmin(1)] for p in range(nl)])                                   # [paleta, cor do SNES + 128*modo] -> cor seguida
            mn=np.stack([use[:,128*m_:128*m_+128] for m_ in range(modos)]).reshape(modos*nl,128).argmax(0); ref=np.stack([LM[mn[c_]//nl][q_[mn[c_]%nl][c_+128*(mn[c_]//nl)]] for c_ in range(128)])
            ED=np.stack([D[np.arange(128)+128*m_,q_[p][128*m_:128*m_+128]]+LAM*((LM[m_][q_[p][128*m_:128*m_+128]]-ref)**2).sum(-1) for m_ in range(modos) for p in range(nl)]); e=uH@ED.T; b=e.argmin(1)
            if (b==a).all(): break
            a=b
        tot=(e.min(1)*cw)[ok].sum()/(uH.sum(1)*cw)[ok].sum()
        if melhor is None or tot<melhor[0]: melhor=(tot,j,q_,a.copy())
    tot,j,q_,a=melhor; er=sum((uH[a==p+nl*m_]*cw[a==p+nl*m_,None]*D[np.arange(128)+128*m_,q_[p][128*m_:128*m_+128]]).sum() for m_ in range(modos) for p in range(nl))/(uH*cw[:,None]).sum()
    bom=np.min([D[128*m_:128*m_+128].min(1) for m_ in range(modos)],0)
    r_=dict(n=n,L=L.mean(0),LM=LM,nl=nl,modos=modos,tiles=t,pal=j,troca=q_,qual=a[inv]%nl,sombra=a[inv]//nl,erro=er**.5,md=md,E=E,K=K,m=m,pares=pares,N=len(K),limite=(uH*cw[:,None]*bom).sum()/(uH*cw[:,None]).sum())
    return liso(r_,w,D) if MU else r_
MU=float(os.environ.get('MU','.6'))
def liso(d,w,D):
    """Mesmas paletas; refaz a troca de cor e a paleta de cada tile para o degrau entre pontos vizinhos (no tile e entre tiles do mapa) ficar igual ao do SNES: tira o salpico e a emenda"""
    T=d["tiles"]; nl,mo,N=d["nl"],d["modos"],d["N"]; S,LM,q=d["L"],d["LM"],d["troca"].copy(); lab_=d["sombra"]*nl+d["qual"]; nr=mo*nl; m=d["m"]; F=len(T)//(4*N); no=d["n"]==5; ch={tuple(k):i for i,k in enumerate(d["K"])}
    G=np.array([[ch[(int(m.camada[0][y,x]),int(m.camada[1][y,x]))] for x in range(96)] for y in range(64)]); viz=[]
    for f in range(F):
        g=np.zeros((128,192),int); 
        for z in range(4): g[z>>1::2,z&1::2]=f*4*N+G*4+z
        for a,b,ea,eb in ((g[:,:-1],g[:,1:],lambda t:t[:,:,7],lambda t:t[:,:,0]),(g[:-1],g[1:],lambda t:t[:,7],lambda t:t[:,0])):
            u,c=np.unique(np.stack([a.ravel(),b.ravel()],1),axis=0,return_counts=True); viz.append((u,c**.75,ea(T[u[:,0]]),eb(T[u[:,1]])))
    U=np.concatenate([v[0] for v in viz]); W=np.concatenate([v[1] for v in viz]); CA=np.concatenate([v[2] for v in viz]); CB=np.concatenate([v[3] for v in viz]); 
    if no: W=W[:,None]*((CA>0)&(CB>0))
    else: W=W[:,None]*np.ones(8)
    wt=w**.75; hist=np.stack([np.bincount(x.ravel(),minlength=128) for x in T]).astype(float); 
    if no: hist[:,0]=0
    pc=[(T[:,:,:-1],T[:,:,1:]),(T[:,:-1],T[:,1:])]
    for v in range(8):
        cor=np.stack([LM[e//nl][q[e%nl][np.arange(128)+128*(e//nl)]] for e in range(nr)]); dif=cor-S[None]                 # erro de cada cor em cada rotulo; o degrau erra dif_a - dif_b
        # 1. o tile escolhe
        E1=hist@np.stack([D[np.arange(128)+128*(e//nl),q[e%nl][128*(e//nl):128*(e//nl)+128]] for e in range(nr)]).T*wt[:,None]
        for a,b in pc:
            ok=((a>0)&(b>0)) if no else np.ones(a.shape,bool)
            for e in range(nr): E1[:,e]+=MU*wt*((((dif[e][a]-dif[e][b])**2).sum(-1))*ok).reshape(len(T),-1).sum(1)
        for g_ in range(3):
            E_=E1.copy()
            for i,j,ci,cj in ((U[:,0],U[:,1],CA,CB),(U[:,1],U[:,0],CB,CA)):
                dj=dif[lab_[j][:,None],cj]
                for e in range(nr): np.add.at(E_[:,e],i,MU*((((dif[e][ci]-dj)**2).sum(-1))*W).sum(1))
            novo=E_.argmin(1); mu_=(novo!=lab_)&(np.random.default_rng(g_+9*v).random(len(T))<.6); lab_=np.where(mu_,novo,lab_)
        # 2. a troca de cor escolhe
        A_=[];B_=[];W_=[];LA=[];LB=[]
        for a,b in pc:
            ok=((a>0)&(b>0)) if no else np.ones(a.shape,bool); A_.append(a.ravel()); B_.append(b.ravel()); W_.append((ok*wt[:,None,None]).ravel()); l_=np.broadcast_to(lab_[:,None,None],a.shape).ravel(); LA.append(l_); LB.append(l_)
        A_.append(CA.ravel()); B_.append(CB.ravel()); W_.append(W.ravel()); LA.append(np.repeat(lab_[U[:,0]],8)); LB.append(np.repeat(lab_[U[:,1]],8))
        ka=np.concatenate(LA)*128+np.concatenate(A_); kb=np.concatenate(LB)*128+np.concatenate(B_); M_=np.zeros((nr*128,nr*128)); np.add.at(M_,(ka,kb),np.concatenate(W_)); M_=M_+M_.T; np.fill_diagonal(M_,0)
        us=np.stack([(hist*wt[:,None])[lab_==e].sum(0) for e in range(nr)]); X=dif.reshape(-1,3).copy(); mud=0
        for it in range(3):
            for k in np.argsort(-us.ravel()):
                e,c=divmod(int(k),128); m_,p=divmod(e,nl); s_=d["pal"][p]
                if us[e,c]<=0: continue
                can=np.array([x for x in s_ if x//128==m_] if False else s_); nb=np.nonzero(M_[k])[0]; op=LM[m_][can]-S[c]; cu=us[e,c]*D[c+128*m_,can]+MU*(M_[k][nb][None]*((op[:,None]-X[nb][None])**2).sum(-1)).sum(1); j=int(cu.argmin())
                if can[j]!=q[p][c+128*m_]: mud+=1
                q[p][c+128*m_]=can[j]; X[k]=op[j]
        if mud==0 and v>2: break
    d["troca"]=q; d["qual"]=lab_%nl; d["sombra"]=lab_//nl; return d
def pinta(d,x0,y0,l=256,a=224,est=0):
    """pedaco do mapa: SNES | nosso, sem personagens"""
    K={tuple(k):i for i,k in enumerate(d["K"])}; m=d["m"]; o=[]
    from cores import CLARO, SOMBRA
    for lado in (0,1):
        im=np.zeros((a+16,l+16,3))
        for f in range(len(d["tiles"])//(4*d["N"])):
            for y in range(a//16+1):
                for x in range(l//16+1):
                    i=K[int(m.camada[0][(y0//16+y)%64,(x0//16+x)%96]),int(m.camada[1][(y0//16+y)%64,(x0//16+x)%96])]
                    for z in range(4):
                        k=f*4*d["N"]+i*4+z; t=d["tiles"][k]; c=d["E"][est][t]/31 if lado==0 else (SOMBRA if d["sombra"][k] else CLARO)[d["md"][est][d["troca"][d["qual"][k]][t+128*d["sombra"][k]]]]; yy,xx=y*16+(z>>1)*8,x*16+(z&1)*8; al=(t>0)[...,None] if f else True
                        im[yy:yy+8,xx:xx+8]=np.where(al,c,im[yy:yy+8,xx:xx+8])
        o.append(im[:a,:l])
    return np.hstack(o)
def um(n):
    d=paletas(n); return n,d["erro"],d["limite"]**.5,pinta(d,*[(120,352),(72,176),(56,456),(264,608),(280,272),(520,408),(504,480),(900,300)][n])
if __name__=="__main__":
    with ProcessPoolExecutor(3) as ex: R_=list(ex.map(um,range(8)))
    for n,e,l,_ in R_: print("mapa",n,"erro %.2f"%e,"(o menor possivel com as 512 cores: %.2f)"%l)
    I=[(np.clip(r[3],0,1)*255).astype(np.uint8) for r in R_]; Image.fromarray(np.vstack([np.hstack(I[k:k+2]) for k in range(0,8,2)])).save(AQ+"/out/cores8.png")

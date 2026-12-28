"""Paletas dos 8 mapas, segunda parte: parte de cores8.paletas() e afina as 45 cores, a troca de cor e a paleta de cada tile.
Alem do erro de cada ponto conta o DEGRAU entre pontos vizinhos (no tile e entre tiles do mapa), que tem de ficar igual ao do SNES: tira o salpico, a emenda e o bloco chapado.
Cor que o SNES anima ganha lugar que a segue (indice da cor); as outras viram cor fixa, qualquer uma das 512."""
import os
MU9=float(os.environ.get('MU','.6')); os.environ["MU"]="0"
from cores8 import *; from cores import CLARO,SOMBRA
JUNTA=float(os.environ.get('JUNTA','0'))
def pares_mapa(d):
    T=d["tiles"]; N=d["N"]; m=d["m"]; F=len(T)//(4*N); no=d["n"]==5; ch={tuple(k):i for i,k in enumerate(d["K"])}
    G=np.array([[ch[(int(m.camada[0][y,x]),int(m.camada[1][y,x]))] for x in range(96)] for y in range(64)]); viz=[]
    for f in range(F):
        g=np.zeros((128,192),int)
        for z in range(4): g[z>>1::2,z&1::2]=f*4*N+G*4+z
        for a,b,ea,eb in ((g[:,:-1],g[:,1:],lambda t:t[:,:,7],lambda t:t[:,:,0]),(g[:-1],g[1:],lambda t:t[:,7],lambda t:t[:,0])):
            u,c=np.unique(np.stack([a.ravel(),b.ravel()],1),axis=0,return_counts=True); viz.append((u,c**.75,ea(T[u[:,0]]),eb(T[u[:,1]])))
    U,W,CA,CB=[np.concatenate([v[i] for v in viz]) for i in range(4)]; return U,W[:,None]*(((CA>0)&(CB>0)) if no else np.ones(CA.shape)),CA,CB
def troca15(W,S):
    for _ in range(20):
        mu=False
        for a in range(len(S)):
            r=S[:a]+S[a+1:]; m=W[:,r].min(1); v=np.minimum(m[:,None],W).sum(0); j=int(v.argmin())
            if v[j]<v[S[a]]-1e-6*abs(v[S[a]]) and j not in r: S[a]=j; mu=True
        if not mu: break
    return S
def mar(d): c=np.stack([d['E'][0][t].mean((0,1)) for t in d['tiles']]); so=~tinge1()[:len(d['E'][0])]; return (c[:,2]>1.3*c[:,1])&(c[:,2]>1.5*c[:,0])&np.array([so[t].mean()>.4 for t in d['tiles']])
def beira(d):                                                                                                              # ponta de pedra ou mato com mar atras, sem nada claro: tambem pode ficar na sombra
    E=d['E'][0]; a=(E[:,2]>1.3*E[:,1])&(E[:,2]>1.5*E[:,0]); so=a&~tinge1()[:len(E)]; return np.array([so[t].mean()>.25 and E[t].max()<21 for t in d['tiles']])
def afina(d,voltas=12):
    T=d["tiles"]; nl,mo=d["nl"],d["modos"]; no=d["n"]==5; nr=nl*mo; E=d["E"]; L=lab(E/31)*PC; S=L.mean(0); viva=L.std(0).max(-1)>1.; X5=np.stack([LAB_MD*PC,LAB_SOMBRA*PC])[:mo]
    w=np.concatenate([np.repeat([len(v) or .5 for v in d["pares"].values()],4)]*(len(T)//(4*d["N"])))**.75; w=w*realce_lago(T,E[0]) if d['n']==1 and NC==14 else w; hist=np.stack([np.bincount(x.ravel(),minlength=128) for x in T]).astype(float)*w[:,None]
    if no: hist[:,0]=0
    luz=np.zeros((len(T),nr))                                                                                              # 600 d.C.: a sombra e so do mar, onde a nevoa aparece por cima
    if d['n']==1 and NC==15: k_=mar(d); luz[:,:nl]=np.where(k_,1e12,0)[:,None]; luz[:,nl:]=np.where(k_|beira(d),0,1e12)[:,None]
    if d['n']==1 and NC==14: Em=d['E'].mean(0).max(-1); luz[:,:nl]=np.where(mar(d)|np.array([(Em[t]<5).mean()>.5 and Em[t].max()<13 for t in T]),1e12,0)[:,None]      # o mar na sombra: ali os degraus de azul sao menores e a nevoa some menos; chao quase preto tambem (na luz o menor cinza e 49)
    if d['n']==0: E0=d['E'][0]; az=(E0[:,2]>1.3*E0[:,1])&(E0[:,2]>1.5*E0[:,0]); fr=np.array([az[t].mean() for t in T]); luz[:,nl:]=np.where(fr<.4,1e12,0)[:,None]; luz[:,:nl]=np.where(fr>=.6,1e12,0)[:,None]      # 1000 d.C.: a nuvem do mar aparece por cima da sombra, entao terra nao fica na sombra
    U,W,CA,CB=pares_mapa(d); pc=[(T[:,:,:-1],T[:,:,1:]),(T[:,:-1],T[:,1:])]; oks=[((a>0)&(b>0)) if no else np.ones(a.shape,bool) for a,b in pc]
    lab_=(luz.argmin(1)//nl*nl if d["n"]<2 else d["sombra"]*nl)+d["qual"]; md=d["md"]                                                                              # md[estado, cor+128*modo] = a cor de 9 bits mais perto
    seg=np.full((nl,NC),-1); fix=np.zeros((nl,NC),int); q=np.zeros((nl,mo,128),int)
    for p in range(nl):
        for i,j in enumerate(d["pal"][p]):
            fix[p,i]=md[0,j]
            if viva[j%128]: seg[p,i]=j
        for m_ in range(mo): q[p,m_]=[list(d["pal"][p]).index(x) for x in d["troca"][p][128*m_:128*m_+128]]
    def lugar(p,i): return X5[:,md[:,seg[p,i]]] if seg[p,i]>=0 else np.repeat(X5[:,fix[p,i]][:,None],len(L),1)              # [modo, estado, lab]
    Lm=(L**2).sum(-1).mean(0)
    def custo(p,i): z=lugar(p,i); return np.stack([((z[m_][:,None]-L)**2).sum(-1).mean(0) for m_ in range(mo)]),z.mean(1)
    for v in range(voltas):
        CU=np.zeros((nl,NC,mo,128)); ME=np.zeros((nl,NC,mo,3))
        for p in range(nl):
            for i in range(NC): CU[p,i],ME[p,i]=custo(p,i)
        cor=np.stack([ME[e%nl][q[e%nl,e//nl],e//nl] for e in range(nr)]); dif=cor-S[None]; Dq=np.stack([CU[e%nl][q[e%nl,e//nl],e//nl,np.arange(128)] for e in range(nr)])
        E1=hist@Dq.T
        for (a,b),ok in zip(pc,oks):
            for e in range(nr): E1[:,e]+=MU9*w*((((dif[e][a]-dif[e][b])**2).sum(-1))*ok).reshape(len(T),-1).sum(1)
        E1+=luz
        for g_ in range(3):
            E_=E1.copy()
            for i,j,ci,cj in ((U[:,0],U[:,1],CA,CB),(U[:,1],U[:,0],CB,CA)):
                dj=dif[lab_[j][:,None],cj]
                for e in range(nr): np.add.at(E_[:,e],i,MU9*((((dif[e][ci]-dj)**2).sum(-1))*W).sum(1))
            novo=E_.argmin(1); lab_=np.where((novo!=lab_)&(np.random.default_rng(g_+9*v).random(len(T))<.6),novo,lab_)
        M_=np.zeros(nr*128*nr*128)
        for (a,b),ok in zip(pc,oks): l_=np.broadcast_to(lab_[:,None,None],a.shape); M_+=np.bincount(((l_*128+a)*(nr*128)+l_*128+b).ravel(),weights=(ok*w[:,None,None]).ravel(),minlength=len(M_))
        M_+=np.bincount(((lab_[U[:,0]][:,None]*128+CA)*(nr*128)+lab_[U[:,1]][:,None]*128+CB).ravel(),weights=W.ravel(),minlength=len(M_)); M_=M_.reshape(nr*128,nr*128); M_=M_+M_.T; np.fill_diagonal(M_,0)
        us=np.stack([hist[lab_==e].sum(0) for e in range(nr)]); X=dif.reshape(-1,3).copy()
        for it in range(3):
            for p in range(nl):                                                                                            # as 15 cores da paleta: qualquer uma das 512, ou seguir uma cor animada; troca uma a uma ate parar
                ks=np.array([(m_*nl+p)*128+c for m_ in range(mo) for c in np.nonzero(us[m_*nl+p]>0)[0]]); 
                if not len(ks): continue
                mk=ks//128//nl; ck=ks%128; sg_=np.array([c+128*m_ for m_ in range(mo) for c in np.unique(ck[viva[ck]])],int) if viva[ck].any() else np.zeros(0,int)
                ZF=X5[mk]; ZS=np.stack([X5[m_][md[:,sg_]] for m_ in range(mo)]) if len(sg_) else None                              # [k,512,3] e [modo,estado,seg,3]
                DF=np.stack([((ZF[r][None]-L[:,c][:,None])**2).sum(-1).mean(0) for r,c in enumerate(ck)]); 
                if len(sg_): DS=np.stack([((ZS[m_]-L[:,c][:,None])**2).sum(-1).mean(0) for m_,c in zip(mk,ck)]); D_=np.hstack([DF,DS]); ME_=np.concatenate([ZF,ZS.mean(1)[mk]],1)
                else: D_=DF; ME_=ZF
                op=ME_-S[ck][:,None]; MW=M_[ks]; tot=MW.sum(1); mx=MW@X; cu=us.ravel()[ks][:,None]*D_+MU9*(tot[:,None]*(op**2).sum(-1)-2*np.einsum("kxd,kd->kx",op,mx)+(MW@(X**2).sum(1))[:,None])
                S_=[512+int(np.nonzero(sg_==seg[p,i])[0][0]) if seg[p,i]>=0 and (sg_==seg[p,i]).any() else int(fix[p,i]) for i in range(NC)]; S_=troca15(cu,S_)
                j=cu[:,S_].argmin(1); 
                for i,x in enumerate(S_): seg[p,i]=sg_[x-512] if x>=512 else -1; fix[p,i]=x if x<512 else md[0,sg_[x-512]]
                q[p,mk,ck]=j; X[ks]=op[np.arange(len(ks)),np.array(S_)[j]]
        if JUNTA:                                                                                                          # duas cores vizinhas do SNES no mesmo lugar viram bloco chapado: custa
            for p in range(nl):
                for i in range(NC): CU[p,i],ME[p,i]=custo(p,i)
            for it in range(3):
                for k in np.argsort(-us.ravel()):
                    e,c=divmod(int(k),128); m_,p=divmod(e,nl)
                    if us[e,c]<=0: break
                    nb=np.nonzero(M_[k])[0]; op=ME[p,:,m_]-S[c]; cu=us[e,c]*CU[p,:,m_,c]+MU9*(M_[k][nb][None]*((op[:,None]-X[nb][None])**2).sum(-1)).sum(1)
                    z=nb[(nb//128)==e]; cu+=JUNTA*np.bincount(q[p,m_,z%128],weights=M_[k][z],minlength=NC); j=int(cu.argmin()); q[p,m_,c]=j; X[k]=op[j]
    d.update(qual=lab_%nl,sombra=lab_//nl,seg=seg,fix=fix,q=q); return d
def cor_nossa(d,k,t,est):
    """tile k ja em cor RGB 0-1, no estado est"""
    p,s=d["qual"][k],d["sombra"][k]; i=d["q"][p,s][t]; sg=d["seg"][p][i]; return (SOMBRA if s else CLARO)[np.where(sg>=0,d["md"][est][np.maximum(sg,0)],d["fix"][p][i])]
def pinta9(d,x0,y0,l=256,a=224,est=0):
    K={tuple(k):i for i,k in enumerate(d["K"])}; m=d["m"]; o=[]
    for lado in (0,1):
        im=np.zeros((a+16,l+16,3))
        for f in range(len(d["tiles"])//(4*d["N"])):
            for y in range(a//16+1):
                for x in range(l//16+1):
                    i=K[int(m.camada[0][(y0//16+y)%64,(x0//16+x)%96]),int(m.camada[1][(y0//16+y)%64,(x0//16+x)%96])]
                    for z in range(4):
                        k=f*4*d["N"]+i*4+z; t=d["tiles"][k]; c=d["E"][est][t]/31 if lado==0 else cor_nossa(d,k,t,est); yy,xx=y*16+(z>>1)*8,x*16+(z&1)*8; al=(t>0)[...,None] if f else True
                        im[yy:yy+8,xx:xx+8]=np.where(al,c,im[yy:yy+8,xx:xx+8])
        o.append(im[:a,:l])
    return np.hstack(o)

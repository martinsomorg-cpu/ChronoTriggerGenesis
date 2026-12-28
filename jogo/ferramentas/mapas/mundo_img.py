"""Imagem dos 8 mapas-mundi no Mega Drive -> banca/dados/mN_*.bin (saem da ROM do jogo: nao publicar).  Le out/paletas_N.pkl (busca9.py)
Terreno: as duas camadas do SNES achatadas no plano B, tiles de 8 com 3 paletas, luz normal (prioridade 1) ou sombra (0). Mapa 5: ceu no plano B, terra no A."""
from base8 import *
from cores import palavra,MD
import pickle
be=lambda v: np.asarray(v).astype(">u2").tobytes()
def quatro(t): t=t.reshape(-1,8,8); return (t[...,0::2]<<4|t[...,1::2]).astype(np.uint8).tobytes()       # tiles 0-15 -> 4 bits
TETO1=1240
class Banco:
    """tiles sem repetir, contando as viradas"""
    def __init__(s,vazio=True): s.t=[]; s.d={}; (s.poe(np.zeros((8,8),np.uint8)) if vazio else None)
    def poe(s,t):
        t=t.astype(np.uint8)
        for v,e in ((0,t),(0x800,t[:,::-1]),(0x1000,t[::-1]),(0x1800,t[::-1,::-1])):
            k=s.d.get(e.tobytes())
            if k is not None: return k|v
        s.d[t.tobytes()]=len(s.t); s.t.append(t); return len(s.t)-1
def ordem(d,T,cob):
    """lugar de cada cor na linha: a cor 14 nao escurece em sprite, entao fica com a que menos aparece em tile de sombra que cobre o heroi"""
    o=np.zeros((3,15),int)
    for p in range(3):
        u=np.zeros(15)
        for k in np.nonzero((d["qual"]==p)&(d["sombra"]==1)&cob)[0]: u+=np.bincount(d["q"][p,1][T[k]].ravel(),minlength=15)
        r=list(range(15)); a=int(u.argmin()); r[13],r[a]=r[a],r[13]; o[p]=r                                 # r[i] = lugar antigo que vai para o indice i+1
    return o
def escolhas(n,m,tl,pares):
    """as decisoes guardadas em dados/paletas_N.npz (cores8, cores9 e busca9 as acharam) com os desenhos lidos da ROM"""
    d={k:v.astype(int) for k,v in np.load(f"{AQ}/dados/paletas_{n}.npz").items()}; d.update(n=n,modos=int(d["modos"]),nl=int(d["nl"])); K=d["K"]=np.array(list(pares)); A,B=desenho(m.m12[K[:,0]],tl),desenho(m.m12[K[:,1]],tl)
    tro=((m.m12[K[:,1]]>>13&1==1)&(m.m12[K[:,0]]>>13&1==0))[...,None,None]; fr,fu=np.where(tro,B,A),np.where(tro,A,B)
    d["tiles"]=np.concatenate([A.reshape(-1,8,8),B.reshape(-1,8,8)] if n==5 else [np.where(fr>0,fr,fu).reshape(-1,8,8)]); assert len(d["tiles"])==len(d["qual"]),"escolhas do mapa %d nao servem para esta ROM"%n; return d
def enxuga(d,X,w,teto):
    """600 d.C.: a nevoa mora em 256 tiles; o terreno fica em 'teto' trocando os desenhos mais raros pelos quase iguais (na cor que aparece)"""
    from cores import lab,CLARO,SOMBRA; md=d["md"][0]; COR=np.stack([lab(np.stack([[0]*3]+[(SOMBRA if s else CLARO)[md[d["seg"][p][i]] if d["seg"][p][i]>=0 else d["fix"][p][i]] for i in range(15)])) for p in range(3) for s in (0,1)])
    est=d["qual"]*2+d["sombra"]; can=lambda x: min(v.tobytes() for v in (x,x[:,::-1],x[::-1],x[::-1,::-1])); g={}
    for k,x in enumerate(X): g.setdefault(can(x.astype(np.uint8)),[]).append(k)
    ids=list(g); uso=np.array([w[g[i]].sum() for i in ids]); L=[]
    for a in np.argsort(uso)[:len(ids)//2]:
        k0=g[ids[a]]
        if len({int(est[k]) for k in k0})>1: continue
        e=int(est[k0[0]]); A=COR[e][X[k0[0]]]; o=np.array([g[i][0] for b,i in enumerate(ids) if b!=a and est[g[i][0]]==e])
        if not len(o): continue
        B=np.stack([X[j] for j in o]); m=None
        for f in (lambda v:v,lambda v:v[...,::-1],lambda v:v[...,::-1,:],lambda v:v[...,::-1,::-1]):
            D=((COR[e][f(B)]-A)**2).sum(-1).mean((1,2)); j=int(D.argmin()); m=(D[j],int(o[j]),f) if m is None or D[j]<m[0] else m
        L.append((m[0]*(1+uso[a]),k0,m[1],m[2],a))
    L.sort(key=lambda r:r[0]); fora=set(); ficou=set(); n=len(ids); u=[]
    for c,k0,j,f,a in L:
        if n<=teto: break
        cj=can(X[j].astype(np.uint8))
        if ids[a] in ficou or cj in fora: continue
        x0=X[k0[0]].copy(); novo=f(X[j]).copy(); fora.add(ids[a]); ficou.add(cj); n-=1; u.append(c)
        for k in k0:
            for v in (lambda q:q,lambda q:q[:,::-1],lambda q:q[::-1],lambda q:q[::-1,::-1]):
                if (v(x0)==X[k]).all(): X[k]=v(novo).copy(); break
    print("  enxuga: de",len(ids),"para",n,"pior troca %.1f"%(max(u,default=0))); return X
def nevoa_funda(d,m,q):
    """600 d.C.: no SNES a nevoa soma luz ao mar, e no mar fundo ela sai bem mais escura que na beira. Uma cor so para os dois deixava o fundo claro demais. Aqui cada celula de mar escolhe entre a cor da beira
    e uma segunda, a melhor das 512 para as que ficam com ela (o ponto da nevoa e a media da celula contra o SNES). Devolve (nevoa por tile, com 3 = a segunda e 4 = a da beira em riscos; a cor)"""
    from cores import lab,CLARO,SOMBRA; g=q.reg; v=np.frombuffer(bytes(q.vram[:0x10000]),np.uint8); b=(g[0x09]&0xFC)<<9; mp=np.frombuffer(v[b:b+0x800].tobytes(),"<u2").reshape(32,32)[16:24,:16]; t=q.tiles((g[0x0C]&15)<<12,2)[mp&0x3FF]
    I=np.where(t>0,t+((mp>>10&7)*4)[...,None,None],0); soma=np.asarray(q.rgb)[I[I>0]].mean(0); cobre=(I>0).mean(); T,E,nv=d["tiles"],d["E"].mean(0),d["nevoa"].copy(); w=np.zeros(len(T)); ch={tuple(int(x) for x in k):i for i,k in enumerate(d["K"])}
    for y in range(64):
        for x in range(96): i=ch[(int(m.camada[0][y,x]),int(m.camada[1][y,x]))]; w[i*4:i*4+4]+=1
    s=np.nonzero(nv==0)[0]; snes=(E[T[s]]/31).reshape(len(s),-1,3).mean(1); alvo=snes+soma/31; md=d["md"]; nosso=[]
    for k in s:
        p,e=d["qual"][k],d["sombra"][k]; j=d["q"][p,e][T[k]]; sg=d["seg"][p][j]; nosso.append(np.mean([(SOMBRA if e else CLARO)[np.where(sg>=0,md[f][np.maximum(sg,0)],d["fix"][p][j])].reshape(-1,3).mean(0) for f in range(len(md))],0))
    nosso=np.array(nosso); assert d["sombra"][s].all(); X=SOMBRA[None]; N_=nosso[:,None]; A_,M_=lab(alvo)[:,None],lab(alvo*cobre+snes*(1-cobre))[:,None]; D,R=[((lab(X*z+N_*(1-z))-A_)**2).sum(-1)+((lab(X*z*cobre+N_*(1-z*cobre))-M_)**2).sum(-1) for z in (1,.5)]; beira=int(d["fix"][0][14]); a=D[:,beira]      # D: a nevoa cheia; R: em riscos (uma linha sim, outra nao), para a divisa entre fundo e beira
    c=int((np.minimum(D,a[:,None])*w[s][:,None]).sum(0).argmin()); f=D[:,c]<a; P=w[s]; u,b_=[np.average(snes[z],0,P[z]) for z in (f,~f)]; e=(snes-u)@(b_-u)/((b_-u)**2).sum(); r=(e>.15)&(e<.7)&(R[:,beira]<np.minimum(D[:,c],a)); nv[s[f]]=3; nv[s[r]]=4; f&=~r; a_=np.where(r,R[:,beira],np.minimum(a,D[:,c]))      # riscos so na celula que mistura os dois mares: no mar aberto as listras apareceriam
    print("  nevoa do mar fundo: cor",palavra(c),(SOMBRA[c]*255).round().tolist(),"beira",(SOMBRA[beira]*255).round().tolist(),"celulas",int(P[f].sum()),"em riscos",int(P[r].sum()),"de",int(P.sum()),"erro %.1f -> %.1f"%(((a*P).sum()/P.sum())**.5,((a_*P).sum()/P.sum())**.5)); return nv,c
def mapa(n):
    m,q,TR,pares,base=carrega(n); tl=tiles(q); d=escolhas(n,m,tl,pares); K=d["K"]; N=len(K); T=d["tiles"]; F=len(T)//(4*N); dois=n==5
    A,B=desenho(m.m12[K[:,0]],tl),desenho(m.m12[K[:,1]],tl); pa,pb=m.m12[K[:,0]]>>13&1,m.m12[K[:,1]]>>13&1
    CO=np.where((pa==1)[...,None,None],A>0,False)|np.where((pb==1)[...,None,None],B>0,False); co=CO.reshape(-1,8,8)      # pontos que passam na frente do heroi
    o=ordem(d,T[:4*N] if not dois else T[4*N:],co.any((1,2)) if not dois else co.any((1,2))) if 0 else np.stack([np.arange(15)]*3)
    if not dois: o=ordem(d,T,co.any((1,2)))
    ne="nevoa" in d
    if ne: d["nevoa"],d["fundo"]=nevoa_funda(d,m,q)
    if ne: o=np.stack([[*range(13),14,13]]*3)                                                             # a cor da nevoa (lugar 14 das paletas) vai para o valor 14, igual nas tres
    inv=np.stack([np.argsort(x) for x in o]); bt,bc=Banco(),Banco(); P=[]; C=[]
    def md(k): t=T[k]; p,s=d["qual"][k],d["sombra"][k]; x=inv[p][d["q"][p,s][t]]+1; return (np.where(t>0,x,0) if dois else x),p,s
    if ne:
        cnt=np.zeros(4*N); cc={tuple(int(v) for v in k):i for i,k in enumerate(K)}
        for y in range(64):
            for x in range(96): cnt[cc[(int(m.camada[0][y,x]),int(m.camada[1][y,x]))]*4+np.arange(4)]+=1
        Q=[(d["q"][d["qual"][k],d["sombra"][k]][T[k]]+1) for k in range(4*N)]; Q=enxuga(d,Q,cnt,TETO1)
        def md(k): p,s=d["qual"][k],d["sombra"][k]; return np.concatenate([[0],inv[p]+1])[Q[k]],p,s
    for f in range(F):
        W=np.zeros((N,4),int)
        for k in range(4*N): x,p,s=md(f*4*N+k); W[k>>2,k&3]=bt.poe(x)|p<<13|(0 if s else 0x8000)
        P.append(W)
    # cobertura: tile so com os pontos da frente, tirados do desenho que esta na tela
    cw=np.zeros((N,4),int); topo=np.argsort([0]) 
    for k in np.nonzero(co.any((1,2)))[0]:
        f=0
        if dois:                                                                                          # A: a terra; a frente pode ser de qualquer das duas
            a,b=md(k)[0],md(4*N+k)[0]; pa_,pb_=pa.reshape(-1)[k],pb.reshape(-1)[k]; f=1 if pb_ and (b>0).any() else 0
            x,p,s=md(f*4*N+k); x=np.where((CO.reshape(-1,8,8)[k])&(x>0),x,0)
        else: x,p,s=md(k); x=np.where(co[k],x,0)
        cw[k>>2,k&3]=bc.poe(x)|p<<13|(0 if s else 0x8000)
    ch={tuple(int(v) for v in k):i for i,k in enumerate(K)}; G=np.array([[ch[(int(m.camada[0][y,x]),int(m.camada[1][y,x]))] for x in range(96)] for y in range(64)])
    # blocos iguais por fora viram um so
    J=np.concatenate(P+[cw],1)
    if ne: J=np.concatenate([J,(d['nevoa'].reshape(N,4)@np.array([1,16,256,4096]))[:,None]],1)
    u,i1,i2=np.unique(J,axis=0,return_index=True,return_inverse=True); i2=i2.ravel(); G=i2[G]
    ex=sorted((((int(a)&511)<<9|(int(b)&511)),int(i2[i])) for (a,b),i in ch.items()) if TR else []                                       # pares que o roteiro pode formar
    nv=u[:,8] if ne else None; u=u[:,:8] if ne else u
    return dict(n=n,d=d,o=o,nevoa=nv,tiles=np.stack(bt.t),cobre=np.stack(bc.t),blocos=u,G=G,pares=ex,F=F,TR=TR)
if __name__=="__main__":
    for n in range(8):
        r=mapa(n); print("mapa",n,"tiles",len(r["tiles"]),"cobre",len(r["cobre"]),"blocos",r["blocos"].shape,"pares",len(r["pares"]),"trocas",len(r["TR"]))

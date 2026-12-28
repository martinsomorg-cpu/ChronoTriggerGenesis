"""Buscador de timbre do porter: para QUALQUER amostra do original, em cada altura em que ela toca, acha os 4 operadores do YM2612 que mais se parecem com ela.
Alvo = a propria amostra da ROM tocada naquela altura (todos os harmonicos ate 9 kHz, no tempo). Simula o chip (8 algoritmos, realimentacao, 4 niveis) com o filtro do aparelho dentro da conta.
acha(amostra, semitom, modo, ar, sr, seg) -> dict no formato de do_chip. Fica guardado em timbres_auto.json."""
import sys,os,json,math; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from functools import lru_cache
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'rom')); import amostra16
ARQ=os.environ.get("TIMBRES") or os.path.join(os.path.dirname(os.path.abspath(__file__)),"timbres_auto.json"); VERSAO=11; K8=8*np.pi; KFB=4*np.pi
REAL=.5      # quanto do filtro do aparelho entra na conta: metade, para nao ficar estridente no emulador (sem filtro) nem abafado no aparelho
PORT={0:(3,),1:(3,),2:(3,),3:(3,),4:(1,3),5:(1,2,3),6:(1,2,3),7:(0,1,2,3)}
def ouvido(f): f2=f*f; return 12194**2*f2**2/((f2+20.6**2)*np.sqrt((f2+107.7**2)*(f2+737.9**2))*(f2+12194**2))*1.2589
@lru_cache(None)
def alvo(am,tom):
    """hz exato, potencia de cada harmonico quadro a quadro (8 ms), instante em que o laco comeca, largura das raias (ondulacao) em centesimos"""
    from amostras import nota,dados,brr
    afina,cic,h1=dados(am); passo=2**((tom+afina)/12)/4096; hz=32000*passo*cic; x,l=brr(am); laco=l/32000/passo if l else 0; volta=(len(x)-l)/32000/passo if l else 0
    seg=min(4.,max(.5,laco+min(2.5,3*volta))) if l else len(x)/32000/passo
    y=nota(am,passo,99,seg+.1,0,1.,0,corta=False); H=max(2,min(90,int(9000/hz))); W=int(max(4/hz,.024)*32000); w=np.hanning(W); n=1<<int(np.ceil(np.log2(W*2))); q=np.fft.rfftfreq(n,1/32000)/hz
    B=np.array([(q>=h-.5)&(q<h+.5) for h in range(1,H+1)],np.float32); T=np.arange(0,max(.008,seg-W/32000),.008); z=np.pad(y,(W//2,W)); P=np.array([B@(abs(np.fft.rfft(z[int(t*32000):int(t*32000)+W]*w,n))**2) for t in T])*4/((w**2).sum()*n)
    bl=max(1,round(max(1/hz,.004)*32000)); mv=np.convolve(y**2,np.ones(bl)/bl)[:len(y)]; ini=mv[:int(.6*32000)]; sobe=max(0.,(int(np.argmax(ini>=ini.max()*.5))-bl)/32000)        # ataque medido na onda, com janela de um periodo: a do espectro (4 periodos) borra o das notas graves
    fim=slice(min(len(T)-1,int(laco/.008)),None) if l else slice(0,None); i0=int(laco*32000) if l else 0; s=y[i0:i0+int(min(2.5,max(volta,.3))*32000)]; N=1<<17; X=abs(np.fft.rfft(s*np.hanning(len(s)),N))**2; f=np.fft.rfftfreq(N,1/32000); c=[];larg=[];pe=[]
    for h in range(1,min(H,8)+1):
        k=(f>hz*h*.965)&(f<hz*h*1.035); p=X[k]+1e-9*(1e-9+X.max()); ct=1200*np.log2(f[k]/hz/h)
        if not len(p) or p.sum()<=0: break       # harmonico acima do que a amostra alcanca
        m=(p*ct).sum()/p.sum(); c.append(m); larg.append(max(0,(p*(ct-m)**2).sum()/p.sum()-(1.0*1200/np.log(2)/ (hz*h*len(s)/32000))**2)**.5); pe.append(p.sum()/h**.5)
    if not pe: c,larg,pe=[0.],[0.],[1.]
    pe=np.array(pe)/sum(pe); m=float((pe*c).sum()); return dict(hz=hz*2**(m/1200),P=P,laco=laco if l else None,fim=fim,larg=float((pe*larg).sum()),h1=h1,cents=m,H=H,sobe=sobe)
def sopro(k):
    """(am, tom) -> quanto a amostra soa ENTRE os harmonicos contra o que soa neles, em dB, como o ouvido pesa: sopro, chiado e ar. O chip so faz raias limpas: ate -30 nao se nota; a -14 (a harpa soprada do mapa) a nota no chip vira outro instrumento"""
    from amostras import nota,dados
    am,tom=k
    try:
        hz=alvo(am,tom)["hz"]; y=np.asarray(nota(am,2**((tom+dados(am)[0])/12)/4096,99,1.2,0,12000.,0,corta=False),float); N=int(min(8192,max(2048,32000/hz*24))); J=np.hanning(N); q=np.fft.rfftfreq(N*2,1/32000); w=ouvido(np.maximum(q,20.))**2*(q>30)*(q<11000); h=np.maximum(1,np.round(q/hz)); perto=abs(q-h*hz)<2.2*32000/N+h*hz*.004; r=[]
        for i in list(range(640,len(y)-N,N//2))[:10]: P=abs(np.fft.rfft(y[i:i+N]*J,N*2))**2*w; a,b=P[perto].sum(),P[~perto].sum(); r.append((a+b,10*np.log10(b/(a+1e-9)+1e-9)))
        if not r: return k,None
        r=np.array(r); v=r[:,0]>r[:,0].max()*.01; return k,round(float(np.average(r[v,1],weights=r[v,0]**.5)),1)
    except Exception: return k,None
@lru_cache(None)
def grupos(H):
    g=[];h=1
    while h<=H: n=max(1,round(h*.19)) if h>5 else 1; g.append(np.isin(np.arange(1,H+1),range(h,h+n))); h+=n
    return np.array(g,np.float32)
def altura(hz):
    """quanto a altura acelera as quedas do chip (RS = 0): bloco e 2 bits de cima do fnum, como em musica.py"""
    b=0
    while b<7 and hz*2**(21-b)/53267>=1240: b+=1
    f=min(2047,round(hz*2**(21-b)/53267)); n4=f>>10; n3=(f>>7&7)!=0 if n4 else (f>>7&7)==7; return (b<<2|n4<<1|int(n3))>>3
def taxa(r,hz):
    """queda em dB por segundo do registrador r (0 a 31) naquela altura. Ficha do YM2612, conferida no emulador (erro ate 3%)"""
    r=np.asarray(r); R=np.minimum(63,2*r+altura(hz)); return np.where(r>0,.09375*17755.7/2.**(11-R//4)*np.array([.5,.625,.75,.875])[R%4],0.)
def ritmo(db,hz):
    """o registrador que mais se aproxima da queda pedida"""
    return 0 if db<=.4 else int(np.argmin(abs(np.log(taxa(np.arange(1,32),hz)/db))))+1
def onda(alg,fb,mul,tl,N,junto=True):
    """alg,fb [p], mul,tl [p,4] -> potencia dos harmonicos [p,N/2] e quanto a onda nao se repete"""
    a=(10**(-tl*.75/20)).astype(np.float32); f=(2*np.pi*np.arange(N)/N).astype(np.float32); g=np.where(fb>0,KFB*2.**(fb-7),0).astype(np.float32)/2; p=len(alg); y1=y2=np.zeros(p,np.float32); o=np.empty((3*N,p),np.float32); m=mul.astype(np.float32); fa=f[:,None]*m[:,0]
    for i in range(3*N): v=np.sin(fa[i%N]+g*(y1+y2))*a[:,0]; y2,y1=y1,v; o[i]=v
    s1=o[2*N:].T; rep=((o[2*N:]-o[N:2*N])**2).mean(0)/((o[2*N:]**2).mean(0)+1e-9); A=alg[:,None]; S=lambda k,mod:np.sin(m[:,k:k+1]*f+K8*mod)*a[:,k:k+1]
    s2=S(1,np.where(np.isin(A,(0,3,4,5,6)),s1,0)); s3=S(2,np.where(np.isin(A,(0,2)),s2,0)+np.where(A==1,s1+s2,0)+np.where(A==5,s1,0)); s4=S(3,np.where(np.isin(A,(0,1,2,3,4)),s3,0)+np.where(A==2,s1,0)+np.where(A==3,s2,0)+np.where(A==5,s1,0))
    W=lambda z:np.abs(np.fft.rfft(z)[:,1:]*2/N)**2
    if junto: return W(s4+np.where(A>=4,s2,0)+np.where(A>=5,s3,0)+np.where(A==7,s1,0)),rep
    return W(s4)+W(np.where(A>=4,s2,0)),rep        # os dois pares desafinados entre si: somam em potencia
PISO=0.      # abaixo deste tom o peso do ouvido para de cair: na altura em que se ouve musica o grave conta, e a curva para sons fracos deixava a nota grave sem o 1o harmonico
def peso(f): return ouvido(np.maximum(f,PISO)) if PISO else ouvido(f)
def erro(P,Pt,hz,volta_g=False):
    """distancia ouvida (dB) entre candidatos P [p,H] e alvo Pt [H], ja com o filtro do aparelho; o volume e livre"""
    H=len(Pt); h=np.arange(1,H+1); P=P[:,:H]/(1+(h*hz/3390)**2)**REAL; G=grupos(H); w=peso(h*hz); T=G@Pt; C=P@G.T; wg=(G@(w*1.))/G.sum(1); lt=wg*T; g=lt.sum()/((C*wg).sum(1)+1e-12)
    for _ in range(2):
        L=10*np.log10(C*g[:,None]/T.max()+10**-4.5); M=10*np.log10(T/T.max()+10**-4.5); pe=(10**(np.maximum(L,M)/10))**.28*wg**.4; d=L-M; g=g*10**(-np.clip((pe*d).sum(1)/pe.sum(1),-6,6)/10*.5)
    L=10*np.log10(C*g[:,None]/T.max()+10**-4.5); d=np.clip(L-M,-20,20); e=np.sqrt((pe*d*d*np.where(d>0,1.6,1)).sum(1)/pe.sum(1)); return (e,g) if volta_g else e
def fora(P,H,hz):
    """punicao: energia do chip acima dos harmonicos que a conta compara (apito que ninguem veria)"""
    h=np.arange(1,P.shape[-1]+1); w=1/(1+(h*hz/3390)**2)**REAL*(h*hz<17000); x=P*w; return 12*np.clip(x[...,H:].sum(-1)/(x.sum(-1)+1e-12)-.05,0,.5)+np.where(P[...,:H].sum(-1)<1e-4,20,0)
def curva(db,hz):
    """ajusta ataque+duas quedas do chip a uma curva em dB (8 ms): (AR,D1,SL,D2)"""
    n=len(db); t=np.arange(n)*.008; k=int(db.argmax()); topo=db.max(); d=db-topo; sobe=next((i for i in range(k+1) if d[i]>-3),0)*.008; r=np.arange(32); tx=taxa(r,hz); u=t[k:]-t[k]; y=d[k:]; pe=10**(np.maximum(y,-40)/40); best=(1e9,0,0,0,0.)
    if len(y)>3:
        for sl in range(0,15):
            S=sl*3.
            for d1 in range(4,32) if sl else (0,):
                c=np.minimum(tx[d1]*u,S) if sl else 0*u; t1=S/tx[d1] if sl else 0; q=-(c[None]+tx[:20,None]*np.maximum(0,u-t1)[None]); m=((y-q)*pe).sum(1)/pe.sum(); e=((q+m[:,None]-y)**2*pe).sum(1); j=int(e.argmin())
                if e[j]<best[0]-1e-6: best=(float(e[j]),d1,sl,int(r[j]),float(m[j]))
    return sobe,best[1],best[2],best[3],best[4]
def busca(Pt,hz,modo,largo,semente=1,pop=2400,ger=45):
    rg=np.random.default_rng(semente); H=len(Pt); N=128 if H<=40 else 256; algs=dict(cheio=np.arange(8),meio_a=np.array([4]),meio_b=np.array([4]))[modo]; juntos=largo<=0
    if modo=="cheio" and not juntos: algs=np.array([4])
    mm=max(2,min(15,H+1))
    def arruma(G):
        G[1]=np.where(G[0]==7,0,np.clip(G[1],0,7)); G[2]=np.clip(G[2],1,mm); G[3]=np.clip(G[3],0,127); a=G[0]
        if modo!="cheio": G[3][:,2]=G[3][:,3]=127; G[1]=G[1]*(modo=="meio_a")
        elif not juntos: G[2][:,3]=G[2][:,1]
        c=np.stack([np.isin(a,[k for k in PORT if o in PORT[k]]) for o in range(4)],1); tl=np.where(c,G[3],1000); G[3]=np.where(c,G[3]-tl.min(1)[:,None],np.maximum(G[3],8)); return G
    def novos(n): return arruma([rg.choice(algs,n),rg.integers(0,7,n),rg.choice([1,1,1,2,2,3,4,5,6,7,8,9,10,12],(n,4)),rg.integers(0,75,(n,4))])
    def nota_(G): P,rep=onda(*G,N,juntos); return erro(P,Pt,hz)+np.where(rep>.02,6,0)+fora(P,H,hz)
    G=novos(pop); E=nota_(G)
    for g in range(ger):
        o=np.argsort(E,kind="stable"); fica=[];c={}
        for i in o:
            a=int(G[0][i]); 
            if c.get(a,0)<max(40,240//len(algs)*(3 if g>ger*.6 else 1)): fica.append(i); c[a]=c.get(a,0)+1
            if len(fica)>=240: break
        G=[z[fica] for z in G]; E=E[fica]; n=pop//2; i=(rg.random(n)**2*len(fica)).astype(int); j=(rg.random(n)**2*len(fica)).astype(int); F=[z[i].copy() for z in G]; igual=G[0][i]==G[0][j]; troca=(rg.random((n,4))<.35)&igual[:,None]; F[2]=np.where(troca,G[2][j],F[2]); F[3]=np.where(troca,G[3][j],F[3])
        mu=rg.random((n,4))<.35; F[3]=F[3]+np.where(mu,np.round(rg.normal(0,1+8*(1-g/ger),(n,4))).astype(int),0); mu=rg.random((n,4))<.12; F[2]=np.where(mu,F[2]+rg.integers(-2,3,(n,4)),F[2]); mu=rg.random(n)<.2; F[1]=np.where(mu,F[1]+rg.integers(-1,2,n),F[1]); F=arruma(F); e=nota_(F); G=[np.concatenate(z) for z in zip(G,F)]; E=np.concatenate([E,e])
    o=np.argsort(E,kind='stable'); vistos=set(); I=[]
    for i in o:
        k=(int(G[0][i]),int(G[1][i]),tuple(G[2][i]))
        if k not in vistos and sum(G[0][z]==G[0][i] for z in I)<5: vistos.add(k); I.append(int(i))
        if len(I)>=40: break
    return [z[I] for z in G],float(E[I[0]]),N,juntos
BORDA=np.array([0,16,32,56,88,128,184,256,352,480,640,880,1200])/1000.
def no_tempo(P,A,hz,G,N,juntos,modo,envs,t0,semente=2,pop=int(os.environ.get('POP','400')),ger=int(os.environ.get('GER','120')),firme=False):
    """Afina o timbre pela nota inteira: cada operador ganha a sua queda (D1, SL, D2) e o seu volume, com um volume geral so. Alvo: a amostra em ate 12 instantes, de 0 a 1,2 s.
    O 1o instante conta desde o ataque (senao a busca poe um estalo antes dele); instante mais longo pesa mais."""
    rg=np.random.default_rng(semente); H=P.shape[1]; Q=[]; tm=[]; est=P[A["fim"]].mean(0) if A["laco"] is not None else None
    for a,b in zip(BORDA,BORDA[1:]):
        i,j=int((t0+a)/.008),max(int((t0+a)/.008)+1,int((t0+b)/.008))
        if i<len(P): Q.append(P[i:j].mean(0))
        elif est is not None: Q.append(est)
        else: break
        tm.append((a+b)/2)
    T=np.array(Q); J=len(T); tm=np.array(tm); tm[0]=.001; pt=np.sqrt(np.diff(BORDA)[:J]); pt=(pt/pt.mean())[None,:,None]; h=np.arange(1,H+1); GR=grupos(H); w=peso(h*hz); wg=(GR@w)/GR.sum(1); T2=T@GR.T; Tm=T2.max(); M=10*np.log10(T2/Tm+10**-4.5); F=1/(1+(h*hz/3390)**2)**REAL; tx=taxa(np.arange(32),hz); lt=(T2*wg).sum()
    usa=[o for o in range(4) if modo=="cheio" or o<2]
    def aten(D): d1,sl,d2=D[...,0],D[...,1]*3.,D[...,2]; r1=tx[d1]; r2=tx[d2]; z=tm[None,:,None]; x=np.minimum(r1[:,None]*z,sl[:,None]); t1=np.where(r1>0,sl/np.maximum(r1,1e-9),0); tem=(d1>0)&(sl>0); return np.where(tem[:,None],x+r2[:,None]*np.maximum(0,z-t1[:,None]),r2[:,None]*z)
    def nota_(G,D,volta=False):
        p=len(G[0]); tl=(G[3][:,None]+aten(D)/.75).reshape(-1,4); C,rep=onda(np.repeat(G[0],J),np.repeat(G[1],J),np.repeat(G[2],J,0),tl,N,juntos); fo=fora(C,H,hz).reshape(p,J).mean(1); C=((C[:,:H]*F)@GR.T).reshape(p,J,-1); g=lt/((C*wg).sum((1,2))+1e-12)
        for _ in range(3):
            L=10*np.log10(C*g[:,None,None]/Tm+10**-4.5); pe=(10**(np.maximum(L,M)/10))**.22*wg**.4*pt; d=np.clip(L-M,-20,20); g=g*10**(-np.clip((pe*d).sum((1,2))/pe.sum((1,2)),-6,6)/10*.6)
        L=10*np.log10(C*g[:,None,None]/Tm+10**-4.5); d=np.clip(L-M,-20,20); e=np.sqrt((pe*d*d*np.where(d>0,1.6,1)).sum((1,2))/pe.sum((1,2)))+np.where(rep.reshape(p,J).max(1)>.02,6,0)+fo; return (e,g,C) if volta else e
    k=len(G[0]); vez=np.arange(pop)%k; G=[z[vez].copy() for z in G]; D=np.repeat(np.array(envs)[None],pop,0); po=np.stack([np.isin(G[0],[a for a in PORT if o in PORT[a]]) for o in range(4)],1)
    def muda(G,D,f):
        n=len(D); m=rg.random((n,4))<.35; G[3]=np.clip(G[3]+np.where(m,np.round(rg.normal(0,1+6*f,(n,4))).astype(int),0),0,127); m=rg.random((n,4,3))<.3; D=D+np.where(m,np.round(rg.normal(0,1+4*f,(n,4,3))).astype(int),0); D=np.clip(D,0,(24,14,20)); D[...,0]=np.where((D[...,1]>0)&(D[...,0]==0),6,D[...,0]); po_=np.stack([np.isin(G[0],[a for a in PORT if o in PORT[a]]) for o in range(4)],1); D[...,0]=np.where(po_,np.minimum(D[...,0],20),D[...,0]); G[1]=np.where(G[0]==7,0,np.clip(G[1]+(rg.random(n)<.1*(not firme))*rg.integers(-1,2,n),0,7))*(modo!="meio_b")
        m=rg.random((n,4))<.06*(f>.15)*(not firme); G[2]=np.where(m,np.clip(G[2]+rg.integers(-3,4,(n,4)),1,max(2,min(15,H+1))),G[2])
        if not juntos: G[2][:,3]=G[2][:,1]
        c=np.stack([np.isin(G[0],[a for a in PORT if o in PORT[a]]) for o in range(4)],1); 
        if modo!="cheio": G[3][:,2:]=127; c[:,2:]=False
        x=np.where(c,G[3],1000); G[3]=np.where(c,G[3]-x.min(1)[:,None],np.maximum(G[3],0)); return G,D
    ini=[z[:k].copy() for z in G]; D0=D[:k].copy(); G,D=muda(G,D,1.); 
    for a,b in zip(G,ini): a[:k]=b
    D[:k]=D0; E=nota_(G,D); antes=float(E[0])
    for q in range(ger):
        o=np.argsort(E,kind="stable"); NF=120
        if q<ger*.5: ct={}; o=[z for z in o if ct.setdefault(int(G[0][z]),[]).append(z) is None and len(ct[int(G[0][z])])<=40]
        o=np.array(o[:NF]); G=[z[o] for z in G]; D=D[o]; E=E[o]; n=pop//2; i=(rg.random(n)**2*len(E)).astype(int); j=(rg.random(n)**2*len(E)).astype(int); X=[z[i].copy() for z in G]; Y=D[i].copy(); ig=(G[0][i]==G[0][j])[:,None]&(rg.random((n,4))<.3); X[3]=np.where(ig,G[3][j],X[3]); Y=np.where(ig[...,None],D[j],Y); X,Y=muda(X,Y,1-q/ger); e=nota_(X,Y); G=[np.concatenate(z) for z in zip(G,X)]; D=np.concatenate([D,Y]); E=np.concatenate([E,e])
    i=int(E.argmin()); e,g,C=nota_([z[i:i+1] for z in G],D[i:i+1],True); lt_=(T2*wg).sum(1); q=lt_**.3; g=g*0+10**((q*np.log10(lt_/((C[0]*wg).sum(1)+1e-12))).sum()/q.sum()); return [z[i:i+1] for z in G],D[i],float(e[0]),antes,10*math.log10(g[0])
def parte_de(ref,H,modo,semente,n=40):
    """a mesma receita (algoritmo, realimentacao, multiplicadores) da altura principal do instrumento; so os volumes e as quedas se acertam: o instrumento e um so do grave ao agudo, como a amostra do SNES"""
    rg=np.random.default_rng(semente); b=min(v for _,v in ref["port"] if modo=="cheio" or _==1); tl=np.full(4,127); 
    for o,v in ref["port"]:
        if modo=="cheio" or o<2: tl[o]=max(0,min(127,v-b))
    for o,v in ref["mod"]: tl[o]=v
    T=np.repeat(tl[None],n,0); j=np.round(rg.normal(0,5,(n,4))).astype(int); j[0]=0; livre=T<127; T=np.where(livre,np.clip(T+j,0,126),T); po=np.array([o in PORT[ref["alg"]] for o in range(4)]); m=np.where(po&livre,T,1000).min(1); T=np.where(po&livre,T-m[:,None],T)
    return [np.full(n,ref["alg"]),np.full(n,ref["fb"]),np.repeat(np.array(ref["mul"])[None],n,0),T],0.,128 if H<=40 else 256,not ref["dt"]
def resolve(am,tom,modo,semente=1,ref=None):
    A=alvo(am,tom); hz=A["hz"]; P=A["P"]; h=np.arange(1,A["H"]+1); w=ouvido(h*hz); alto=(P*w).sum(1); fim=P[A["fim"]] if A["laco"] is not None else P[alto>alto.max()*.1]; Pt=fim.mean(0)
    if Pt.sum()<=0: return None
    i=int(alto.argmax()); 
    if A["laco"] is not None and A["laco"]>.12: Pt=(Pt/Pt.sum()*1.+P[alto>alto.max()*.25].mean(0)/P[alto>alto.max()*.25].mean(0).sum()*.5)*Pt.sum()/1.5       # som que muda ate chegar no laco: o caminho tambem conta
    largo=A["larg"] if modo=="cheio" and A["larg"]>2.5 else 0; 
    if ref: largo=(A["larg"] or 3.) if ref["dt"] else 0
    GG,e,N,juntos=parte_de(ref,A["H"],modo,semente) if ref else busca(Pt,hz,modo,largo,semente); G=[z[:1] for z in GG]; alg=int(G[0][0]); port=PORT[alg]
    # no tempo: para cada quadro, quanto o brilho (os moduladores) anda e qual o volume
    D=np.arange(-24,49,3); mod=[o for o in range(4) if o not in port and not(modo!="cheio" and o==2)]; R=[np.repeat(z,len(D),0) for z in G]
    for o in mod: R[3][:,o]=np.clip(R[3][:,o]+D,0,127)
    C,rep=onda(*R,N,juntos); T=P[:min(len(P),150)]; vol=[];bri=[]
    for q in T:
        if q.sum()<P.sum(1).max()*1e-4: vol.append(-60.);bri.append(np.nan);continue
        ee,g=erro(C,q,hz,True); ee=ee+np.abs(D)*.02; k=int(ee.argmin()); bri.append(-D[k]*.75); g0=erro(C[k:k+1],q,hz,True)[1][0]; vol.append(10*np.log10(g0))
    vol=np.array(vol); b=np.array(bri); b=np.where(np.isnan(b),np.nanmedian(b),b); b=np.convolve(np.pad(b,2,"edge"),np.ones(5)/5,"valid"); vt=vol.max(); sobe,d1,sl,d2,nivel=curva(vol,hz); vt+=nivel; sobe=A["sobe"]
    mb=float(b.max()); amp=float(np.ptp(b)); m1=msl=0; tlm={o:int(G[3][0,o]) for o in mod}
    if amp>3 and b[:max(2,len(b)//3)].max()>b[-1]+3: _,m1,msl,m2,_=curva(b,hz); tlm={o:max(0,int(v-round(mb/.75))) for o,v in tlm.items()}       # comeca mais brilhante e apaga
    envs=[[d1,sl,d2] if o in port else [m1 if msl else 0,msl,0] for o in range(4)]; XG=[z.copy() for z in GG]
    for o in mod: XG[3][:,o]=np.maximum(0,XG[3][:,o]+tlm[o]-int(G[3][0,o]))
    t0=0. if sobe<=.016 else i*.008; XG,DD,e2,antes,vt=no_tempo(P,A,hz,XG,N,juntos,modo,envs,t0,firme=bool(ref)); G=XG; alg=int(G[0][0]); port=PORT[alg]; mod=[o for o in range(4) if o not in port and not(modo!="cheio" and o==2)]; tlm={o:int(G[3][0,o]) for o in mod}
    r={o:int(G[3][0,o]) for o in port}; ganho=vt/20; z=round(20*math.log10(10**(ganho)/A["h1"])/.75)       # amplitude contra o 1o harmonico, que e como musica.py conta o volume
    dt=0
    if ref: dt=ref['dt']
    elif largo: dt=1 if largo<5 else 2 if largo<9 else 3
    return dict(alg=alg,hz=float(hz),fb=int(G[1][0]),mul=G[2][0].tolist(),dt=dt,port=[[o,r[o]-z] for o in port],mod=[[o,v] for o,v in tlm.items()],env=[sobe,d1,sl,d2],envs=DD.tolist(),erro=round(e2,2),erro_fixo=round(e,2),erro_antes=round(antes,2),harm=[round(float(v),4) for v in (Pt*w)[:8]/(Pt*w)[:8].sum()],cents=round(A["cents"],1),larg=round(A["larg"],1),brilho=round(amp,1))
def tarefa(k):
    am,tom,modo,ref=k
    try:
        r=resolve(am,tom,modo,ref=ref)
        if ref and (not r or r["erro"]>ref["erro"]+2.5):       # a receita do instrumento nao serve nesta altura: procura outra, e so troca se ganhar de verdade
            z=resolve(am,tom,modo); r=z if not r or z and z["erro"]<r["erro"]-1.5 else r
        return (am,tom,modo),r
    except Exception as e: print("SEM TIMBRE",k[:3],repr(e)[:90],flush=True); return (am,tom,modo),None
def primeiro(k,r):
    """dB do 1o harmonico do chip contra o da amostra, no comeco da nota (30 a 300 ms)"""
    am,tom,modo=k; a=alvo(am,tom); hz=a["hz"]; P=a["P"]; tl=np.full(4,127.); o=[]
    for i,v in r["port"]+r["mod"]: tl[i]=v
    if modo!="cheio": tl[2:]=1000
    for t in (.03,.08,.16,.3):
        i=min(len(P)-1,int(t/.008)); at=[]
        for d1,sl,d2 in r["envs"]: r1,r2=float(taxa(d1,hz)),float(taxa(d2,hz)); S=sl*3; at.append(min(r1*t,S)+r2*max(0,t-S/r1) if S and r1 else r2*t)
        C,_=onda(np.array([r["alg"]]),np.array([r["fb"]]),np.array([r["mul"]]),(tl+np.array(at)/.75)[None],256,not r["dt"]); o.append(10*np.log10(C[0][0]+1e-12)+20*np.log10(a["h1"])-10*np.log10(P[i][0]+1e-12))
    return float(np.mean(o))
def com_grave(k):
    global PISO
    PISO=250.
    try: return tarefa(k)
    finally: PISO=0.
def graves(B,nucleos=8,limite=4.):
    """instrumento cujas notas graves (ate 250 Hz) saem com o 1o harmonico errado por mais de `limite` dB: a receita dele e procurada de novo com o grave valendo, a partir de tres alturas, e fica a melhor no instrumento todo"""
    from concurrent.futures import ProcessPoolExecutor
    por={}; [por.setdefault((int(a),m),[]).append(int(z)) for a,z,m in (k.split() for k in B if k!="versao" and B[k])]; q=lambda a,z,m: "%d %d %s"%(a,z,m); L=[]
    def tem(a,z): P=alvo(a,z)["P"][4:40].mean(0); return P[0]>.05*P.sum()      # amostra que quase nao tem o 1o harmonico nao entra
    for (a,m),Z in sorted(por.items()):
        g=[z for z in Z if m!="meio_b" and B[q(a,z,m)]["hz"]<250 and tem(a,z)]
        if g and not any(B[q(a,z,m)].get("grave") for z in Z) and np.mean([abs(primeiro((a,z,m),B[q(a,z,m)])) for z in g])>limite: L.append((a,m,sorted(Z)))
    if not L: return B
    with ProcessPoolExecutor(nucleos) as ex:
        T=[(a,z,m) for a,m,Z in L for z in sorted({Z[len(Z)//6],Z[len(Z)//3],Z[len(Z)//2]})]; R0=dict(zip(T,(r for _,r in ex.map(com_grave,[k+(None,) for k in T])))); T2=[(a,z,m,r[1]) for a,m,Z in L for r in T if r[0]==a and r[2]==m and R0[r] for z in Z if z!=r[1]]
        R1=dict(zip(T2,(r for _,r in ex.map(com_grave,[(a,z,m,R0[a,c,m]) for a,z,m,c in T2]))))
    for a,m,Z in L:
        nota=lambda z,r: 99. if not r else r["erro"]+(.25*max(0.,abs(primeiro((a,z,m),r))-1.5) if r["hz"]<250 else 0.); op={0:{z:B[q(a,z,m)] for z in Z}}
        for r in T:
            if r[0]==a and r[2]==m and R0[r]: op[r[1]]={z:R0[r] if z==r[1] else R1[a,z,m,r[1]] for z in Z}
        n={c:float(np.mean([nota(z,r) for z,r in d.items()])) for c,d in op.items()}; c=min(n,key=n.get); print("grave: amostra %d %s, receita da altura %s"%(a,m,c),{k:round(v,2) for k,v in n.items()},flush=True)
        for z in Z: B[q(a,z,m)]=dict(op[c][z],grave=1)
    json.dump(B,open(ARQ+".tmp","w")); os.replace(ARQ+".tmp",ARQ); return B
def guarda(ks,nucleos=8):
    """resolve o que falta e devolve o dicionario inteiro: primeiro a altura do meio de cada instrumento, depois as outras a partir dela"""
    B=json.load(open(ARQ)) if os.path.exists(ARQ) else {}; B=B if B.get("versao")==VERSAO else {"versao":VERSAO}; f=[k for k in sorted(set(ks)) if "%d %d %s"%k not in B]
    if f:
        from concurrent.futures import ProcessPoolExecutor
        por={}; [por.setdefault((a,m),[]).append(z) for a,z,m in sorted(set(ks))]; meio={k:z[len(z)//2] for k,z in por.items()}; pega=lambda k:B.get("%d %d %s"%k)
        def leva(l):
            with ProcessPoolExecutor(min(nucleos,len(l))) as ex:
                for k,r in ex.map(tarefa,l): B["%d %d %s"%k]=r
            json.dump(B,open(ARQ+".tmp","w")); os.replace(ARQ+".tmp",ARQ)
        l=[k+(None,) for k in f if meio[k[0],k[2]]==k[1]]; 
        if l: leva(l); f=[k for k in f if meio[k[0],k[2]]!=k[1]]
        if f: leva([k+(pega((k[0],meio[k[0],k[2]],k[2])),) for k in f])
        B=graves(B,nucleos)
    f=[k for k,r in B.items() if k!="versao" and r and "sopro" not in r]
    if f:
        from concurrent.futures import ProcessPoolExecutor
        ps=sorted({tuple(map(int,k.split()[:2])) for k in f})
        with ProcessPoolExecutor(min(nucleos,len(ps))) as ex: S=dict(ex.map(sopro,ps,chunksize=8))
        for k in f: B[k]["sopro"]=S[tuple(map(int,k.split()[:2]))]
        json.dump(B,open(ARQ+".tmp","w")); os.replace(ARQ+".tmp",ARQ)
    return B
if __name__=="__main__":
    import time; t=time.time(); ks=[tuple(int(x) if x.isdigit() else x for x in a.split(",")) for a in sys.argv[1:]]; B=guarda(ks)
    for k in ks: print(k,B["%d %d %s"%k])
    print("%.0f s"%(time.time()-t))

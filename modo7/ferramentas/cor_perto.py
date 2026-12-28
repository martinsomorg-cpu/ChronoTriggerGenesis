"""Cores do chao que gira: cada metade do byte vai para a cor mais perto do ponto do SNES (as pedras e as bordas ficam nitidas); entre pares quase iguais ganha o que acerta o tom medio.
A metade da esquerda usa os indices 0 a 7 (o bit alto fica livre para o motor achar os brancos), a da direita 0 a 13, e o 14 e o branco."""
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
import base; from base import *
import numpy as np
from cores import SOMBRA, MD, CLARO
Y=np.array([.3,.59,.11]); CR=float(os.environ.get("CR","2.5")); LAM=float(os.environ.get("LAM","1.5")); LIMIAR=.62
def esp(x): y=x@Y; return np.stack([y,(x[...,0]-y)*CR**.5,(x[...,2]-y)*CR**.5],-1)          # claridade e tom, com o tom pesando CR vezes
IDX={tuple(int(v) for v in MD[k]):k for k in range(512)}
FIXAS=[(4,3,3),(3,2,2),(6,6,5),(5,6,5),(7,6,6)]                        # os dois marrons da terra, o cinza, o esverdeado e o bege da pista, medidos na textura da ROM
VIVO=float(os.environ.get("VIVO72","1.08"))                            # os degraus do Mega Drive puxam os tons fracos para o cinza: pede um pouco mais de cor
def vivo(x): m=x.mean(-1,keepdims=True); return np.clip(m+(x-m)*VIVO,0,1)
def prepara(met, T, rgb):
    """met: {reducao: (metade, metade)}; devolve as 16 cores"""
    from cores import lab; bl=np.array([17,19,20]); peso=np.bincount(T.ravel(),minlength=256)[bl]; al=lab(rgb[bl]/31); BR_=int((peso[:,None]*((al[:,None]-lab(CLARO)[None])**2).sum(-1)).sum(0).argmin())
    X,H=[],[]; met={n:[vivo(x) for x in v] for n,v in met.items()}
    for n in met: x=np.concatenate(met[n],2).reshape(-1,6); X.append(x); H.append(np.full(len(x),4.**n))
    X=np.concatenate(X); H=np.concatenate(H)/sum(h.sum() for h in H)
    m=((X[:,:3]+X[:,3:])/2)@Y<LIMIAR; u,i=np.unique((X[m]*24).round().astype(int),axis=0,return_inverse=True); h=np.bincount(i.ravel(),H[m])**.7; o=np.argsort(-h)[:5000]; u,h=u[o]/24,h[o]
    cand=[k for k in range(512) if np.ptp(MD[k])<=2]; S=esp(SOMBRA[cand]); q=lambda a:((esp(a)[:,None]-S[None])**2).sum(-1); DL,DR=q(u[:,:3]),q(u[:,3:]); pos={k:i for i,k in enumerate(cand)}; Q=[pos[0]]+[pos[IDX[f]] for f in FIXAS]; nf=len(Q)
    f=lambda Q:(h*(DL[:,Q[:8]].min(1)+DR[:,Q].min(1))).sum()
    while len(Q)<14: Q.append(min(range(len(cand)),key=lambda c:f(Q+[c])))
    b=f(Q)
    for _ in range(3):
        for i in range(nf,14):
            for c in range(len(cand)):
                R=Q[:]; R[i]=c; e=f(R)
                if e<b-1e-9: b,Q=e,R
    C=np.array([cand[q] for q in Q]+[BR_,0]); print("cores",[tuple(int(v) for v in MD[c]) for c in C]); return C
IGUAL=float(os.environ.get("IGUAL",".009"))                            # castigo do par de duas cores iguais: em pares, vira bloco (juiz_aspecto.py)
DIF=float(os.environ.get("DIF",".85"))
def pinta(l,r,C,limiar=None):
    """de cima para baixo; o erro de cor de cada fileira passa para a de baixo (metade reto, um quarto para cada lado): a media de cada pedaco fica a do SNES, com grao fino em vez de cor chapada"""
    S=SOMBRA[C]; ES=esp(S); A,B=ES[:8],ES[:14]; M=(A[:,None]+B[None])/2; IG=IGUAL*(C[:8,None]==C[None,:14]); l,r=vivo(l),vivo(r); h,w=l.shape[:2]; med=((l+r)/2)@Y; lim=LIMIAR if limiar is None else limiar; branco=med>lim; quase=med>lim-.11
    for e in (0,1): p=lambda s:np.roll(branco,s,e)|np.roll(branco,2*s,e); branco=branco|(p(1)&p(-1)&quase)
    v=np.zeros((h,w),np.uint8); er=np.zeros((w,3))
    for y in range(-6,h):                                    # comeca 6 fileiras antes, para a volta da textura nao ter emenda
        a,b=l[y%h]+er,r[y%h]+er; ea,eb=esp(a),esp(b); k=(((ea[:,None]-A[None])**2).sum(-1)[:,:,None]+((eb[:,None]-B[None])**2).sum(-1)[:,None]+LAM*((((ea+eb)/2)[:,None,None]-M[None])**2).sum(-1)+IG[None]).reshape(w,-1).argmin(1)
        i,j=k//14,k%14; e=np.clip((a+b)/2-(S[i]+S[j])/2,-.09,.09)*DIF; e[branco[y%h]]=0; er=e/2+(np.roll(e,1,0)+np.roll(e,-1,0))/4
        if y>=0: v[y]=i<<4|j
    return np.where(branco,0xEE,v).astype(np.uint8)
NIVEIS=4                                                               # texturas de nevoa: cada uma custa uns 90 KB
def nevoa(F):
    gi=[g for g,n in enumerate(F.grupos) for _ in range(n)]; e={}
    for (r,_),g in zip(F.fil,gi):
        if r<28: e.setdefault(g,[]).append(max(0,14-r/2))
    r={g:14. if F.grupos[g]==1 else float(np.mean(v)) for g,v in e.items()}; n=[[g] for g in sorted(r) if r[g]<13]; m=lambda q:np.mean([x for g in q for x in e[g]])
    while len(n)>NIVEIS: i=min(range(len(n)-1),key=lambda i:(len(n[i])+len(n[i+1]),m(n[i])-m(n[i+1]))); n[i:i+2]=[n[i]+n[i+1]]
    for q in n:
        for g in q: r[g]=float(m(q))
    print("nevoa",r); return r
def linhas(F,esc):
    n=sum(F.grupos[g] for g,e in esc.items() if e>=13); lin=[k for k,a in enumerate(F.alturas) for _ in range(a)]; L=[(lin[min(y,len(lin)-1)]>>3)*1024+(lin[min(y,len(lin)-1)]&7)*4 for y in range(168)]
    (M7/"dados/giro_pista_luz.s").write_text("    .globl giro_pista_escuro, giro_pista_linhas\n    .align 2\ngiro_pista_escuro: .long "+"0,"*n+"0xFFFFFFFF\ngiro_pista_linhas:\n"+"".join("    .word "+",".join(map(str,L[i:i+24]))+"\n" for i in range(0,168,24))+"    .align 2\n",newline="\n")

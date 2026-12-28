"""A que distancia do maximo do Mega Drive esta cada cena convertida? Para cada cena: erro da nossa imagem contra o SNES e o MENOR erro possivel com as 512 cores do console
(cada ponto na cor mais perto, sem limite de paleta: piso que ninguem passa). Erro em Lab (o que o olho ve), ponto a ponto e na media de 2x2."""
import sys,glob,re,os,numpy as np
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
D=sys.argv[1]
def lab(x):
    x=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4); m=x@np.array([[.4124,.2126,.0193],[.3576,.7152,.1192],[.1805,.0722,.9505]]); m/=np.array([.9505,1,1.089]); f=np.where(m>.008856,np.cbrt(m),7.787*m+16/116)
    return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
def um(f):
    a=np.asarray(Image.open(f).convert("RGB"),np.float64)/255; w=a.shape[1]//2; o,n=a[:,:w],a[:,w:2*w]
    v=np.unique(np.round(n.reshape(-1,3)*255)).astype(int); return os.path.basename(f),o.shape,len(np.unique((n.reshape(-1,3)*255).astype(int)@[65536,256,1])),v
def mede(f):
    a=np.asarray(Image.open(f).convert("RGB"),np.float64)/255; w=a.shape[1]//2; o,n=a[:,:w],a[:,w:2*w]
    if o.max()==0: return None
    P=np.array([(r,g,b) for N in NIV for r in N for g in N for b in N])/255; PL=lab(P)
    c,i=np.unique((o.reshape(-1,3)*255).round().astype(int)@[65536,256,1],return_inverse=True); C=np.stack([c>>16,c>>8&255,c&255],-1)/255; CL=lab(C)
    q=((CL[:,None]-PL[None])**2).sum(-1).argmin(1); m=P[q][i].reshape(o.shape)
    vis=o.sum(-1)>0
    e=lambda x: np.sqrt(((lab(x)-lab(o))**2).sum(-1))[vis].mean()
    h=lambda x: x[:x.shape[0]//2*2,:x.shape[1]//2*2].reshape(x.shape[0]//2,2,x.shape[1]//2,2,3).mean((1,3))
    vb=h(o).sum(-1)>0; e2=lambda x: np.sqrt(((lab(h(x))-lab(h(o)))**2).sum(-1))[vb].mean()
    return int(re.findall(r"cores_(\d+)",f)[0]),e(n),e(m),e2(n),e2(m)
NIV=[[0,49,87,119,146,174,206,255],[0,27,49,71,87,103,119,130]]      # normal e sombra, os tons que o conversor usa
if __name__=="__main__":
    F=[f for f in glob.glob(D+"/jogo/out/cores_*.png") if re.search(r"cores_\d+\.png$",f)]
    print(um(F[0])); 
    with ProcessPoolExecutor(6) as p: R=[r for r in p.map(mede,F) if r]
    A=np.array(R); np.save(D+"/teto.npy",A); print(len(R),"cenas | nosso erro",A[:,1].mean().round(2),"piso",A[:,2].mean().round(2),"| em 2x2: nosso",A[:,3].mean().round(2),"piso",A[:,4].mean().round(2))
    k=A[:,1]-A[:,2]; print("distancia do piso (ponto a ponto): mediana",np.median(k).round(2),"90%",np.percentile(k,90).round(2),"pior",k.max().round(2)); o=np.argsort(-k)
    print("piores",[(int(A[i,0]),float(round(A[i,1],1)),float(round(A[i,2],1))) for i in o[:12]]); print("melhores",[(int(A[i,0]),float(round(A[i,1],1)),float(round(A[i,2],1))) for i in o[-6:]])

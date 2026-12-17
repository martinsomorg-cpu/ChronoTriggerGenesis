# uso: monta2.py S musica reprovada.xgc segundos nome pasta_saida "t1,t2.." passo
import sys,numpy as np
S,n,velha,seg,nome,ini,passo=sys.argv[1:8];n,seg,passo=int(n),float(seg),int(passo);sys.path.insert(0,"ferramentas")
from comparar_som import *
a,fa=le("out/snes_%02d.wav"%n);a=a[inicio(a,fa):];fb=44100
novo=filtro(mega(n,seg+1));novo=novo[inicio(novo,fb):];velho=filtro(mega(n,seg+1,velha));velho=velho[inicio(velho,fb):]
L=int(min(seg,len(a)/fa)*fb);i=np.arange(L)*fa/fb;s=np.stack([np.interp(i,np.arange(len(a)),a[:,c]) for c in (0,1)],1);novo,velho=novo[:L],velho[:L]
A=cromas(s,fb)
for q,x in (("reprovada",velho),("nova",novo)):
    B=cromas(x,fb);r=[]
    for t in range(1,int(L/fb)-7,4):
        p=A[t*50:t*50+300];r.append(max(float((p*B[t*50+k:t*50+k+300]).sum()/np.sqrt((p**2).sum()*(B[t*50+k:t*50+k+300]**2).sum())) for k in range(-40,41) if 0<=t*50+k and t*50+k+300<=len(B)))
    print(q,"semelhanca media %.3f minima %.3f"%(np.mean(r),min(r)))
g=lambda x:x*(1900/x.std());s,velho,novo=g(s),g(velho),g(novo);pico=max(abs(x).max() for x in (s,velho,novo));k=min(1,32000/pico);s,velho,novo=s*k,velho*k,novo*k;print("pico",pico)
z=lambda t:np.zeros((int(t*fb),2));F=np.minimum(1,np.arange(L)[::-1]/(fb*.05))[:,None]
grava("entregas/"+nome+" - SNES, depois Mega Drive.wav",np.concatenate([s*F,z(1),novo*F]),fb)
grava("entregas/"+nome+" - SNES, versao reprovada, versao nova.wav",np.concatenate([np.concatenate([x[int(float(t)*fb):int((float(t)+passo)*fb)],z(.8)]) for t in ini.split(",") for x in (s,velho,novo)]),fb)

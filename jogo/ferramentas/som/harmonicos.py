"""Quanto cada harmonico tem de verdade na amostra do original, na altura em que a nota toca, contra o que a receita do sintetizador poe. excesso(amostra, semitom, hz, mult, atenuacao, atenuacao da base) em dB."""
import os
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import numpy as np
from functools import lru_cache
@lru_cache(None)
def espectro(am,tom,hz):
    """dB de cada harmonico (1 a 15) contra o mais forte dos dois primeiros, no trecho que sustenta."""
    from amostras import nota,dados
    y=nota(am,2**((tom+dados(am)[0])/12)/4096,1.2,1.2,0,1000.,0,corta=False); y=y[3200:3200+16384]; 
    if len(y)<8192 or abs(y).max()<1: return None
    X=abs(np.fft.rfft(y*np.hanning(len(y)),65536)); q=np.fft.rfftfreq(65536,1/32000); L=[]
    for m in range(1,16):
        k=(q>hz*m*.985)&(q<hz*m*1.015); L.append(X[k].max() if k.any() else 1e-3)
    L=np.array(L); return 20*np.log10(L/max(L[0],L[1])+1e-6)
@lru_cache(None)
def corte(am,tom,hz,port):
    """port = ((multiplo, atenuacao em 0,75 dB), ...) das portadoras. Devolve quanto baixar cada uma (passos de 0,75 dB) para nao passar do original: cada harmonico conta para a portadora mais perto."""
    E=espectro(am,tom,hz)
    if E is None or len({m for m,_ in port})<2: return (0,)*len(port)
    P=10**(E/10); r=[0.]*len(port)
    for h in range(1,16):
        d=[abs(h-m) for m,_ in port]; k=d.index(min(d)); r[k]+=P[h-1]
    alvo=[10*np.log10(v+1e-12) for v in r]; tem=[-a*.75 for _,a in port]; b=max(range(len(port)),key=lambda i:alvo[i]); out=[]
    for i,(m,_) in enumerate(port):
        e=(tem[i]-tem[b])-(alvo[i]-alvo[b]); out.append(0 if i==b or m<3 or e<2 else min(100,round(e/.75)))
    return tuple(out)

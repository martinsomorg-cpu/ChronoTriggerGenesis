"""Passeio pelo mapa-mundi inteiro, igual nas duas ROMs: python ferramentas/passeio_mapa.py s  e  ... m (da pasta jogo, um processo para cada). Grava out/p9s.pkl e out/p9m.pkl: fotos, posicoes e musica"""
import sys; sys.path.insert(0,'ferramentas')
from passeio import *; from mundo_rom import Mundo
import numpy as np, pickle
L=sys.argv[1]; m=Mundo(0)
if L=='s':
    p=Passeio('casa_livre'); p.lider=2
    xy=lambda:(p.u16(0x283),p.u16(0x285)); fora=lambda: p.u16(0x100)==0x1f0
else:
    p=Nosso(); t=p.t; t.ate_o_quarto()
    for q in range(1900): p.roda(1,*(["A"] if q%60<3 else []))
    p.roda(60); p.vai(320,143);p.vai(320,190);p.vai(376,230);p.roda(80);p.lider=2;p.roda(60,'DOWN');p.roda(100)
    p.aperta('A',150); p.roda(3,'A'); p.roda(120); p.roda(3,'START'); p.roda(200)
    for k in range(5): p.roda(120); p.aperta('A',20)
    p.roda(400)
    xy=lambda:(t.var('mundo_x'),t.var('mundo_y')); fora=lambda: t.var('cena_atual')==0x1f0
lum=lambda: float(np.asarray(p.foto().convert('RGB')).astype(int)[:224].mean())
p.vai(176,180); p.vai(176,206); p.fs=[]
if L=='m':
    _r=p.roda; at=[0]
    def roda(n=1,*b):
        for _ in range(n):
            _r(1,*b); a=t.var('atrasos')
            if a!=at[0]: print('ATRASO',p.q,a,'quadro',t.var('quadros_jogo',t.u32),xy()); at[0]=a
    p.roda=roda
_rr=p.roda; QS=[]
def roda2(n=1,*b):
    for _ in range(n): _rr(1,*b); QS.append(np.asarray(p.foto().convert('RGB').crop((0,0,256,224)).resize((64,56),4),np.uint8))
p.roda=roda2
D={(0,-1):'UP',(0,1):'DOWN',(-1,0):'LEFT',(1,0):'RIGHT'}
# chegada
k=0
while not fora() and k<900: p.roda(1,*(['DOWN'] if k<60 else [])); k+=1
lu=[]
while True:
    p.roda(1); lu.append(round(lum(),1))
    if len(lu) in (25,35,45,60,100,130): p.marca('chegou')
    if len(lu)>=120: break
print('luz',lu[:70]); p.marca('300')

if L=='s': p.audio.clear(); p.grava=True
else: t.audio.clear(); t.est['grava']=True
c0=(xy()[0]//8,xy()[1]//8); al=sorted(m.alcance(c0)); dist=lambda a:len(m.caminho(a[0],a[1])) 
T=[c0]
from collections import deque
def dd(o):
    v={o:0}; f=[o]
    for q in f:
        for d in ((0,-1),(0,1),(-1,0),(1,0)):
            r=((q[0]+d[0])%192,(q[1]+d[1])%128)
            if r in alx and r not in v: v[r]=v[q]+1; f.append(r)
    return v
alx=set(al); D0=dd(c0)
for _ in range(9):
    w=dd(T[-1]) ; n={q:min(dd_[q] for dd_ in [dd(x) for x in T] if q in dd_) for q in alx if q in D0}; T.append(max(n,key=lambda q:(n[q],q)))
resto=T[1:]; cur=c0; P=[]; n0=len(QS); M=[]
while resto:
    w=dd(cur); alvo=min(resto,key=lambda q:(w[q],q)); resto.remove(alvo)
    cam=m.caminho(cur,alvo); print(cur,'->',alvo,len(cam))
    for i,d in enumerate(cam):
        for k in range(8): p.roda(1,D[d]); P.append(xy()); M.append((t.var('tocando')>>8,t.var('musica_agora')>>8,t.var('musica_espera')>>8) if L=='m' else tuple(p.u8(0x1e00+j) for j in range(4)))
        if i%24==23: p.marca(str(xy()))
    p.roda(30); p.marca(str(alvo)); cur=alvo
print(xy(),len(P))
au=np.frombuffer(bytes(p.audio if L=='s' else t.audio),np.int16).reshape(-1,2)
pickle.dump((p.fs,P,M),open(f'out/p9{L}.pkl','wb')); np.save(f'out/p9q{L}.npy',np.stack(QS[n0:])); np.save(f'out/p9a{L}.npy',au)
if L=='m': print('atrasos',t.var('atrasos'),'pior',t.var('pior_linha'))

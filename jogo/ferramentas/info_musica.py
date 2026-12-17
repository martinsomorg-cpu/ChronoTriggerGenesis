import sys;sys.path.insert(0,"ferramentas");n=int(sys.argv[1]);sys.argv=["x"]
import musica as M
from partitura import Musica
import rom
m=Musica(n);print([(e[0],hex(e[2]),list(e[3])) for e in m.vozes[0] if e[1]=="cmd" and e[2] in (0xF0,0xF1)],m.volta)
r=next(e[3][0] for e in m.vozes[0] if e[1]=="cmd" and e[2]==0xF0);T=M.tique(n,r)
for v in range(8):
    M.MESTRE.setdefault(n if 'n' in dir() else m.n,255);N=M.notas(m,v);g={}
    for x in N: g.setdefault((("P" if x.bateria else "")+hex(x[3]),x.amostra,x.ar,x.sr),[]).append(x)
    print("voz",v,len(N),"dur %.1f s"%((N[-1][0]+N[-1][1])*T) if N else "")
    for k,X in g.items(): print("   ",k,"n",len(X),"tiques",X[0][0],X[-1][0]+X[-1][1],"hz %d-%d"%(min(x[2] for x in X),max(x[2] for x in X)),"dur",sorted({x[1] for x in X})[:8],"pan",sorted({round(x[5]) for x in X})[:9],"rampa",sum(bool(x.rampa) for x in X),"liga",sum(x.ligada for x in X),"vib",{tuple(x[6]) if x[6] else None for x in X},"brr",rom.ROM[0x70C9C+2*x.amostra]&15,rom.ROM[0x70C9D+2*x.amostra]&31)
print("cmds",sorted({hex(e[2]) for z in m.vozes for e in z if e[1]=="cmd"}))

"""Eco do SNES pela conta do proprio chip de som (registradores gravados na musica): quanto ele aumenta ou cancela cada nota, no tempo, e a cauda depois que ela acaba."""
import numpy as np
INICIO=.585                       # segundos do comeco da gravacao ate o primeiro tique
def le(npy):
    """registradores do eco: o valor que mais aparece (o ultimo quadro engana em musica que acaba); ev_t = volume do eco quando ele muda no tempo (a 60). Quais vozes tem eco NAO sai daqui: sai da partitura (liga)"""
    U=np.load(npy)[90:]; vale=lambda r:int(np.bincount(U[:,r]).argmax()); c=lambda v:(v-256 if v>127 else v)/128.; s=lambda r:c(vale(r))
    e=[(k,int(U[k,0x2C]),int(U[k,0x3C])) for k in range(len(U)) if not k or U[k,0x2C]!=U[k-1,0x2C]]; q=dict(ev_t=[[round((k+90)/60.0988-INICIO,2) if k else -9.,c(a),c(b)] for k,a,b in e]) if len(e)>1 else {}
    return dict(ev=(s(0x2C),s(0x3C)),mv=(s(0x0C),s(0x1C)),fb=s(0x0D),d=(vale(0x7D)&15)*512/32000.,fir=[s(0x0F+16*i) for i in range(8)],liga=not vale(0x6C)&0x20,**q)
_liga={}
def liga(n,v,tique):
    """a voz esta com eco neste tique? comandos D4 (liga) e D5 (desliga) da partitura; comeca desligado"""
    if n not in _liga:
        import partitura; _liga[n]=[[(e[0],e[2]==0xD4) for e in z if e[1]=="cmd" and e[2] in (0xD4,0xD5)] for z in partitura.Musica(n).vozes]
    r=False
    for t,x in _liga[n][v]:
        if t<=tique: r=x
    return r
def na_hora(E,s):
    """os registradores no segundo s da musica"""
    if "ev_t" not in E: return E
    return dict(E,ev=[x[1:] for x in E["ev_t"] if x[0]<=s][-1])
def ganho(E,hz,dur,t,cai=0.):
    """amplitude contra a nota seca, nos instantes t (segundos desde o ataque); cai = queda propria da nota em dB/s; depois de dur so sobra o eco"""
    w=2*np.pi*hz; F=sum(c*np.exp(-1j*w*(7-i)/32000) for i,c in enumerate(E["fir"])); D=E["d"]; t=np.asarray(t,float); z=np.where(t<dur,1,0).astype(complex)
    if D<=0 or not E["liga"]: return abs(z)
    k=1; g=1+0j; r=sum(abs(x) for x in E["ev"])/max(1e-3,sum(abs(x) for x in E["mv"]))*np.sign(E["ev"][0] or 1)
    while k<60:
        g=g*F*np.exp(-1j*w*D); y=r*g*E["fb"]**(k-1); 
        if abs(y)<1e-3: break
        z+=np.where((t>=k*D)&(t<dur+k*D),y*10**(cai*k*D/20),0); k+=1
    return abs(z)

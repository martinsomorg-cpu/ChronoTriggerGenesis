"""O banco unico de sons das musicas. A montagem usa daqui junta, reparte, insere e reduz (quem converte cada musica e toca_md.py).
O programa em si e o jeito antigo, guardado como referencia: pede medidas (andamentos_snes.json e ecos_snes.json) que nao estao no projeto.
Refaz uma musica com o banco unico de sons: o FM fica igual; os sons gravados saem do banco, com volume, em ate 3 canais. Le o conversor de musicas (musica.py) sem mudar nada nele.
Uso: python musica_banco.py PASTA_SAIDA canais n...   -> por musica: m.bin (partitura), t.bin (tabela), b.bin (so os sons dela); e o tamanho do banco de todas juntas"""
import os,sys,types,math,struct,collections,pickle,json; sys.dont_write_bytecode=True
import numpy as np
from pathlib import Path
AQUI=os.path.dirname(os.path.abspath(__file__)); F=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,F); QUADRO=1/59.9228; PASSO=3.; NIVEIS=4
LUGARES=[i for i in range(1,125) if i not in (65,73,81,89)]      # essas quatro casas da tabela guardam o mapa dos volumes
def conversor():
    s=open(F+"/musica.py",encoding="utf-8").read().split('if __name__ == "__main__":')[0]
    def t(a,b):
        nonlocal s
        assert s.count(a)==1,a; s=s.replace(a,b)
    t("        hits.sort(key=lambda h: h[0])\n","        hits.sort(key=lambda h: h[0]); CAPTA['hits'].extend(hits); CAPTA['laco'] = laco; CAPTA['fim'] = fim; CAPTA['volta'] = bool(volta); return\n")
    t("                queda = x.sr if x.sr is not None else","                queda = x.sr if x.sr is not None and not x.bateria else")      # batida usa o envelope do proprio som: conferido nos registradores
    t("queda, dura, eco, resta))","queda, dura, eco, resta, (canal, vz), x.ganho, bool(x.bateria), x.v, x[0], None if x.bateria else x.ar))")
    t("    x = empacota(bytes(x)); xgc.write_bytes(x)\n","    CAPTA['xgm'] = bytes(x); return\n")
    t("    for canal, vozes in sorted(GR.items()): mistura(canal, vozes)\n","    for canal, vozes in sorted(GR.items()): mistura(canal, vozes)\n    if GR and FORCA_AGUDO and not any(str(a)[0] == 'p' and '2' in str(a) for vz in [VOZES.get(n, {})] + [b for _, b in TRECHOS.get(n, [])] for a in vz.values()): agudo(n, c, em, CAPTA['hits'], laco, fim, ADIANTA.get(n, 0))\n")
    t("    if n in PRATO and N_[PRATO[n][0]]:","    if n in PRATO and N_[PRATO[n][0]] and not FORCA_AGUDO:")
    # andamento: a conta do proprio programa de som do SNES (passo de 5,25 ms, no relogio de 32040 Hz) e os passos que ele pula, contados musica a musica
    i=s.index("    return (TIQUE / andamento if n in (15, 30)"); j=s.index("\n",i); s=s[:i]+"    a = andamento + (andamento * 20 >> 8) if isinstance(andamento, int) else andamento * (1 + 20 / 256)\n    return .00525 * 32000 / 32040 * 256 / a * PASSOS.get(str(n), 1)"+s[j:]
    if HARM:
        t("def forca(amp, hz=hz, T=T, onde_=onde_, mais=0):","def forca(amp, hz=hz, T=T, onde_=onde_, mais=0, x=x):")
        t('for o, r in T["port"]: c.op(ch, o, 0x40, max(0, min(127, vt + r - round(20 * math.log10(realce(hz *','for (o, r), ct in zip(T["port"], CORTE(x, T)): c.op(ch, o, 0x40, max(0, min(127, vt + r + ct - round(20 * math.log10(realce(hz *')
        t('for o, r in T["port"]: c.op(ch, o, 0x40, max(0, min(127, vt + r - round(20 * math.log10(realce(x[2] *','for (o, r), ct in zip(T["port"], CORTE(x, T)): c.op(ch, o, 0x40, max(0, min(127, vt + r + ct - round(20 * math.log10(realce(x[2] *')
    if AUTO:
        t("        T = do_chip(x.amostra, modo, x.ar, x.sr, n, solto(v), x[2], n in LENTA and x[1] > 90); b = AJ","        T = TIMBRE(x, modo, solto(v), tique(n, tempo) * x[1]); b = 0 if AUTO else AJ")
        t("    N_ = dict(N); GR = {}","    N_ = dict(N); GR = {}"); t("    solto = lambda v:","    ACERTA(N, n, lado_)\n    solto = lambda v:"); a=s.index("    def lado_(x, v):"); b=s.index("    tl = {}\n",a); bl=s[a:b]; s=s[:a]+s[b:]; t("    ACERTA(N, n, lado_)\n","    AJ = AJUSTE.get(n, {})\n"+bl+"    ACERTA(N, n, lado_)\n")
        t("            for tr, am in x.rampa: em(quadro(tr), lambda am=am, forca=forca: forca(am), 2)\n            for q, g in desce(T, a, b): em(q, lambda am=amp * g, forca=forca: forca(am), 2)\n","            for q, am in DESCE(x, T, a, b0, b, quadro): em(q, lambda am=am, forca=forca: forca(am), 2)\n")
        t("            a, b = quadro(t), quadro(t + d - 2.4)\n            onde_ = [lado]","            a, b = quadro(t), quadro(t + d - 2.4); b0 = b; b = SEGURA(x, T, a, b, quadro, fim)\n            onde_ = [lado]")
        t("            a, b, T = quadro(t), quadro(t + d - 2.4), T_(x, \"meio\" if n in TIMBRES else \"meio_\" + lado, v)\n","            a, b, T = quadro(t), quadro(t + d - 2.4), T_(x, \"meio\" if n in TIMBRES else \"meio_\" + lado, v); b0 = b; b = SEGURA(x, T, a, b, quadro, fim)\n")
        t("for q, g in desce(T, a, b): em(q, lambda g=g, amp=amp, T=T, hz=hz: c.op(2, ops[1], 0x40, max(0, volume(amp * g, T)","for q, g in DESCE(x, T, a, b0, b, quadro): em(q, lambda g=g, amp=amp, T=T, hz=hz: c.op(2, ops[1], 0x40, max(0, volume(g, T)")
        i=s.index("    def voltas(v, ch, k, ate):"); j=s.index("\n",i); s=s[:j]+"\n        return"+s[j:]
    m=types.ModuleType("mus"); m.__file__=F+"/musica.py"; m.CAPTA={}; m.PASSOS=json.load(open(AQUI+'/andamentos_snes.json')); m.CORTE=lambda x,T: harmonicos.corte(x.amostra,x[7],round(x[2],1),tuple((T['ops'][o][0],r) for o,r in T['port'])); m.agudo=agudo; m.FORCA_AGUDO=FORCA_AGUDO; m.AUTO=AUTO; exec(compile(s,"mus","exec"),m.__dict__); AUTO and liga_auto(m); solo(m); return m
FORCA_AGUDO=float(os.environ.get("AGUDO","0")); HARM=os.environ.get("HARM","1")=="1"
import harmonicos
_env={}
def reduz(y, corte=None, larg=None):
    """32000 -> 13317 Hz. Compensa o filtro do aparelho e os degraus do conversor (cada amostra fica parada 75 us: -2,3 dB em 5 kHz, -3,2 em 6 kHz; o reduz de musica.py esquece isso)."""
    corte=float(os.environ.get("CORTE_G","6620")); larg=float(os.environ.get("LARG_G","420")); R=13317.
    n=1<<int(np.ceil(np.log2(len(y)+2000))); F,f=np.fft.rfft(y,n),np.fft.rfftfreq(n,1/32000); g=np.minimum(f,6300)
    F*=(1+(g/3390)**2)**(.25*float(os.environ.get("REFORCO","0")))*np.clip((corte-f)/larg,0,1)
    if ZOH: F/=np.sinc(g/R)
    y=np.fft.irfft(F,n)[:len(y)]; c=np.arange(int(len(y)*R/32000))*32000/R; i=np.floor(c).astype(int); d=c-i; z=np.pad(y,16); r=0
    for k in range(-7,9): r=r+z[i+k+16]*np.sinc(d-k)*np.cos(np.pi*(d-k)/18)**2
    return r
ZOH=os.environ.get("ZOH","1")=="1"; FAIXAS_R=((6200,8000),(8000,11000),(11000,15000))
def agudo(n,c,em,hits,laco,fim,ad):
    """O som gravado vai so ate 6 kHz. O agudo de cada batida, medido na amostra do original quadro a quadro em 3 faixas, sai no ruido do chip.
    O ruido e igual em todas as faixas e o agudo do original morre antes em cima: vale a media harmonica das 3 (a faixa mais fraca manda), senao sobra chiado entre as batidas."""
    from amostras import nota,dados
    E=np.zeros((fim+700,3)); W=round(32000*QUADRO)
    for h in hits:
        q,am,tom,ganho=h[0],h[1],h[2],h[10]; solta=min(h[4],600)*QUADRO; dura=min(h[6],solta+.3,4)
        k=(am,tom,h[5],round(solta,2),round(dura,2))
        if k not in _env:
            y=nota(am,2**((tom+dados(am)[0])/12)/4096,solta,dura,h[5],1000.,0,corta=False); N=1<<int(np.ceil(np.log2(len(y)+4000))); f=np.fft.rfftfreq(N,1/32000); Y=np.fft.rfft(y,N); m=len(y)//W*W+W
            _env[k]=np.stack([(np.fft.irfft(Y*((f>=a)&(f<b)),N)[:m].reshape(-1,W)**2).mean(1)/((b-a)/5400) if m<=N else np.zeros(m//W) for a,b in FAIXAS_R],1)/1000.**2      # por faixa igual de larga (5,4 kHz = o que conta no total)
        e=_env[k]*ganho**2; a=q+ad; e=e[:max(0,len(E)-a)]; E[a:a+len(e)]+=e
    ant=None; em(0,lambda:(c.psg(0xC1),c.psg(0),c.psg(0xE7)),-1); cheio=5445.
    H=3/(1/(E+1e-9)).sum(1) if HARMONICA else E.mean(1)
    for q in range(fim):
        x=np.sqrt(H[q])*FORCA_AGUDO; z=max(0,min(15,round(10*math.log10(cheio/max(x,1e-3)))))
        if z!=ant or q==laco: em(q,lambda z=z:c.psg(0xF0|z),2); ant=z
HARMONICA=os.environ.get("HARMONICA","1")=="1"
import eco_snes
AUTO=os.environ.get("AUTO","1")=="1"; PEDE=set(); ECO=os.environ.get("ECO","1")=="1"; CAUDA_DB=float(os.environ.get("CAUDA_DB","26")); DEGRAU=int(os.environ.get("DEGRAU","2"))
zona=lambda tom:int(tom)//4*4+2
def liga_auto(m):
    """Timbres achados pela propria amostra (timbre_auto.py), por altura; sem os acertos a mao de volume e afinacao, que so valiam para os timbres antigos."""
    import timbre_auto as A
    from timbres import ATAQUE
    from amostras import envelope,PERIODO
    B=json.load(open(A.ARQ)) if os.path.exists(A.ARQ) else {}; B=B if B.get('versao')==A.VERSAO else {}; m.realce=lambda hz:1.; m.CAUDA={}; m.EQUILIBRIO={}; m.AFINA={}; m.AJUSTE={}; m.CORTE=lambda x,T:(0,)*len(T["port"]); taxa=lambda r:.87*2**((2*r-4)/4) if r else 0.
    ritmo=lambda db:min(31,max(0,round((4*math.log2(db/.87)+4)/2))) if db>.4 else 0; velho=m.do_chip
    def reparte_canais(N,n,lado):
        """Qual voz fica nas metades do canal 3: a que perde menos com 2 operadores. Vale para a musica inteira (troca os rotulos dos canais em todos os trechos)."""
        S=[(0,1e9,m.VOZES.get(n,{}))] if not m.TRECHOS.get(n) else [(a,b,vz) for (a,vz),b in zip(m.TRECHOS[n],[x for x,_ in m.TRECHOS[n][1:]]+[1e9])]
        fm=lambda c:not str(c).startswith("p"); L=sorted({c for *_,vz in S for c in vz.values() if fm(c)},key=str)
        if "3a" not in L and "3b" not in L: return
        custo={(c,o):0. for c in L for o in ("cheio","meio_a","meio_b")}
        for a,b,vz in S:
            for v,c in vz.items():
                if not fm(c): continue
                for x in N.get(v,[]):
                    if a<=x[0]<b and x.amostra is not None:
                        pe=x[1]**.7*x[4]**.6
                        for o in ("cheio","meio_a","meio_b"):
                            k=(int(x.amostra),zona(x[7]),o); r=B.get("%d %d %s"%k); 
                            if "%d %d %s"%k not in B: PEDE.add(k)
                            custo[c,o]+=pe*((r["erro"]+(1.5 if o!="cheio" and r["larg"]>5 else 0)+(2 if o!="cheio" and lado(x,v) else 0)) if r else 5)**2
        if PEDE: return
        def total(p): return sum(custo[c,{"3a":"meio_a","3b":"meio_b"}.get(p.get(c,c),"cheio")] for c in L)
        op=[{}]
        for x in L:
            for y in L:
                if x!=y and ("3a" in L or x!="3a") : 
                    p={c:c for c in L}; 
                    if "3a" in L: p[x],p["3a"]=p["3a"],p[x]
                    if "3b" in L: k=next(q for q in L if p[q]=="3b"); p[y],p[k]=p[k],p[y]
                    op.append(p)
        arq=os.environ.get("CANAIS"); p=min(op,key=total)
        if arq:                                   # voz sozinha (conferencia): os mesmos canais da musica inteira
            if os.environ.get("VOZES"): p={x:y for x,y in json.load(open("%s/canais_%02d.json"%(arq,n)))}
            else: json.dump(list(p.items()),open("%s/canais_%02d.json"%(arq,n),"w"))
        m.CAPTA["canais"]=dict(antes=round(total({})),depois=round(total(p)),troca={str(a):b for a,b in p.items() if a!=b})
        for *_,vz in S:
            for v in vz: vz[v]=p.get(vz[v],vz[v])
    def acerta(N,n,lado):
        for v in N:
            N[v]=[x for x in N[v] if x[4]>=1 or any(a>=1 for _,a in x.rampa)]        # volume zero no original: nao toca
            for x in N[v]:
                r=None if x.bateria or x.amostra is None else B.get("%d %d cheio"%(x.amostra,zona(x[7]))) or B.get("%d %d meio_a"%(x.amostra,zona(x[7]))) or B.get("%d %d meio_b"%(x.amostra,zona(x[7])))
                if r: x[2]*=2**(r["cents"]/1200)
        reparte_canais(N,n,lado)
        S=[(0,1e9,m.VOZES.get(n,{}))] if not m.TRECHOS.get(n) else [(a,b,vz) for (a,vz),b in zip(m.TRECHOS[n],[x for x,_ in m.TRECHOS[n][1:]]+[1e9])]; por=collections.defaultdict(list)
        for a,b,vz in S:
            for v,c in vz.items():
                for x in N.get(v,[]):
                    if a<=x[0]<b: [por[k].append(x) for k in ({2:("3a","3b"),}.get(c,(c,)))]
        for x in (x for v in N for x in N[v]): x.prox=1e9
        for L in por.values():
            L.sort(key=lambda x:x[0])
            for x,y in zip(L,L[1:]):
                if y[0]>x[0]: x.prox=min(x.prox,y[0])
    def timbre(x,modo,solta,seg):
        k=(int(x.amostra),zona(x[7]),modo); r=B.get("%d %d %s"%k)
        if "%d %d %s"%k not in B: PEDE.add(k)
        if not r: return velho(x.amostra,modo,x.ar,x.sr,m.CAPTA.get("n",0),solta,x[2],False)
        ar=envelope(x.amostra)[0]&15 if x.ar is None else x.ar; sr=envelope(x.amostra)[1]&31 if x.sr is None else x.sr; hz=x[2]; tx=lambda q:float(A.taxa(q,hz))
        cai=1085.75/PERIODO[sr] if sr else 0.; sobe=max(ATAQUE[ar],r["env"][0]); AR=31 if sobe<=.008 else min(31,max(2,round(8+2*math.log2(.64/sobe))))
        dt=r["dt"]; mod=dict(r["mod"]); port=dict(r["port"]); s_=13 if solta==11 else solta; hz0=440*2**0; ops=[(1,0,127,31,0,0,0,13)]*4; vale=lambda q:float(A.taxa(q,r["hz"]))       # as quedas foram achadas em r["hz"]; aqui viram dB/s e voltam a registrador na altura desta nota
        D={o:[vale(r["envs"][o][0]),r["envs"][o][1]*3.,vale(r["envs"][o][2])] for o in range(4)}
        lenta=bool(sr) and 0<cai<30 and any(abs(tx(A.ritmo(D[o][2]+cai,hz))-D[o][2]-cai)*min(seg,24/max(D[o][2]+cai,.1))>2.5 for o in port if modo=="cheio" or o==1)
        for o in range(4):
            c=cai if o in port and not lenta else 0.; d1,S,d2=D[o]; q=dt if o<2 else -dt
            if S and d1: tk=S/d1; op=(A.ritmo(d1+c,hz),A.ritmo(d2+c,hz),min(14,round((S+c*tk)/3)))
            else: op=(0,A.ritmo(d2+c,hz),0)
            if o in mod: ops[o]=(r["mul"][o],q,min(127,mod[o]),31,*op,s_)
            elif o in port: ops[o]=(r["mul"][o],q,0,AR,*op,s_)
        T=dict(algo=r["alg"],fb=r["fb"],pms=0,sobe=sobe,cai=cai,sr=sr,lenta=lenta,ops=ops,port=tuple(sorted(port.items())),forca=1.)
        if modo!="cheio": ops[2:]=ops[:2]; T.update(algo=4 if modo=="meio_a" else None,port=((1 if modo=="meio_a" else 3,0),),forca=10**(port[1]*.75/20))
        return T
    ECOS=json.load(open(AQUI+"/ecos_snes.json"))
    def nivel(x,T,a,b0,b):
        """volume de cada quadro da nota, com o eco do SNES (reforco, cancelamento e cauda), a rampa e a queda que o chip nao faz sozinho"""
        E=ECOS.get(str(m.CAPTA["n"])) if ECO else None; t=(np.arange(a,b)-a+.5)*QUADRO; r=B.get("%d %d cheio"%(x.amostra,zona(x[7]))) or {"harm":[1.]}
        g=np.ones(len(t))*(t<(b0-a)*QUADRO)
        if E and eco_snes.liga(m.CAPTA["n"],x.v,x[0]): E=eco_snes.na_hora(E,a*QUADRO); g=np.sqrt(sum(p*eco_snes.ganho(E,x[2]*(h+1),(b0-a)*QUADRO,t,T["cai"])**2 for h,p in enumerate(r["harm"]) if p>.003))
        if T.get("lenta"): g=g*10**(-T["cai"]*t/20)
        return g
    def segura(x,T,a,b,quadro,fim):
        """a tecla fica presa enquanto o eco ainda se ouve, ate a proxima nota do canal"""
        ate=min(fim-1,quadro(x.prox)-1 if x.prox<1e9 else 10**9,b+90)
        if ate<=b or x.amostra is None: return b
        g=nivel(x,T,a,b,ate); u=np.nonzero(g>10**(-CAUDA_DB/20))[0]; return max(b,a+int(u.max())+1) if len(u) else b
    def desce(x,T,a,b0,b,quadro):
        if x.amostra is None or b<=a: return []
        g=nivel(x,T,a,b0,b); am=np.full(b-a,float(x[4]))
        for tr,v in x.rampa: am[max(0,min(b-a,quadro(tr)-a)):]=v
        g=g*am; z=np.round(20*np.log10(np.maximum(g,.3))/.75).astype(int); ant=round(20*math.log10(max(x[4],.3))/.75); R=[]
        for i in range(1,len(z)):
            if abs(z[i]-ant)>=DEGRAU: R.append((a+i,float(g[i]))); ant=z[i]
        return R
    m.TIMBRE=timbre; m.ACERTA=acerta; m.SEGURA=segura; m.DESCE=desce
def solo(m):
    q=os.environ.get("SOLO")
    if q is None: return
    vivos={int(x) for x in q.split(",") if x}; ym,psg=m.Chip.ym,m.Chip.psg
    m.Chip.ym=lambda z,p,r,v,sempre=False: None if r==0x28 and v&0xF0 and (v&3)+3*(v>>2&1) not in vivos else ym(z,p,r,v,sempre)
    m.Chip.psg=lambda z,v: psg(z,v if v&0x90!=0x90 else v|15)
def entra(am,ar):
    """ataque da nota gravada (0 a 15): o do comando da partitura ou o do instrumento; abaixo de 16 ms nao se ouve e fica 15, para nao duplicar som no banco"""
    from amostras import envelope
    from timbres import ATAQUE
    a=envelope(am)[0]&15 if ar is None else ar; return a if ATAQUE[a]>=.016 else 15
def capta(a):
    n,P=a; os.environ["SAIDA"]=P+"/tmp_%02d"%n; M=conversor(); M.CAPTA.clear(); M.CAPTA["hits"]=[]
    import io,contextlib
    with contextlib.redirect_stdout(io.StringIO()): M.CAPTA["n"]=n; M.converte(n)
    H=[dict(q=h[0],am=h[1],tom=h[2],solta=h[4],sr=h[5],dura=h[6],eco=h[7],voz=h[9],g=h[10]*M.PCM_FORCA.get(n,1),bat=h[11],v=h[12],t=h[13],ar=entra(h[1],h[14])) for h in M.CAPTA["hits"]]
    e=M.ECO_VOZ.get(n,(0,.3125,.63,.24)); 
    for h in H: h["eco3"]=(h["eco"],e[2],M.ECO_S.get(n,.24)) if h["eco"] else None
    return n,H,{k:M.CAPTA[k] for k in ("laco","fim","volta","xgm","canais") if k in M.CAPTA},M.ADIANTA.get(n,0),set(PEDE)
def junta(H,K,tau):
    """No quadro em que nao ha canal para todos, as batidas que comecam juntas viram uma gravacao so (as mais fracas primeiro)."""
    por=collections.defaultdict(list); [por[h["q"]].append(h) for h in H]; R=[]; vivos=[]
    for q in sorted(por):
        L=sorted(por[q],key=lambda h:-h["g"]); vz={h["voz"] for h in L}
        vivos=[h for h in vivos if h["voz"] not in vz and q<h["q"]+min(h["dura"]/QUADRO,h["solta"]) and h["g"]*math.exp(-(q-h["q"])*QUADRO/tau(h["sr"]))>.1*L[0]["g"]]
        while len(L)>1 and len(L)+len(vivos)>K:
            b=L.pop(); a=L[-1]; d=lambda h:[(c[0],c[1],c[2],round((c[3]+20*math.log10(a["g"]/h["g"]))/3)*3,c[4]) for c in h["comp"]]
            a=dict(a,comp=a["comp"]+d(b),dura=max(a["dura"],b["dura"]),solta=max(a["solta"],b["solta"]),sr=max(a["sr"],b["sr"],key=tau)); L[-1]=a
        R+=L; vivos+=L
    return R
def reparte(H,fim,K,tau):
    """Poe cada som num canal: o da mesma voz, um livre, ou o mais fraco. Devolve [(quadro, canal, som ou None para soltar, ganho)] e quanto se perdeu."""
    can=[None]*K; ev=[]; perda=tot=0.; am=lambda c,q:0 if c is None or q>=c["ate"] else c["g"]*math.exp(-(q-c["q"])*QUADRO/tau(c["sr"]))
    for h in sorted(H,key=lambda h:(h["q"],-h["g"])):
        q=h["q"]; h["ate"]=q+min(h["dura"]/QUADRO,h["solta"]); tot+=h["g"]**2; 
        k=next((k for k in range(K) if can[k] and can[k]["voz"]==h["voz"]),None)
        if k is None or can[k]["q"]==q: k=next((k for k in range(K) if am(can[k],q)<h["g"]*.03),None)
        if k is None:
            k=min(range(K),key=lambda k:am(can[k],q)); a=am(can[k],q)
            if a>h["g"]*1.0: perda+=h["g"]**2; h["fora"]=1; continue
            perda+=a**2
        ev.append((q,k,h)); can[k]=h
    # soltar: quando a nota acaba antes do som e ninguem entrou no canal
    S=[]; 
    for i,(q,k,h) in enumerate(ev):
        prox=next((e[0] for e in ev[i+1:] if e[1]==k),10**9); f=q+h["solta"]
        if h["solta"]*QUADRO<h["dura"]-.03 and f<prox and f<fim: S.append((f,k,None))
    return sorted(ev+S,key=lambda e:(e[0],e[2] is not None)),perda/max(tot,1e-9)
def insere(xgm,ev,fim,laco):
    """Escreve os comandos de som gravado na partitura do FM, no quadro certo (sem o limite de um por quadro da ferramenta do SGDK)."""
    from empacota import comando
    x=xgm[4:]; u=lambda a:x[a]|x[a+1]<<8; ini=0x100+u(2)*256; d=x[ini:ini+u(4)*256]; psg=x[ini+u(4)*256:ini+u(4)*256+u(6)*256]
    porq=collections.defaultdict(list); [porq[q].append((k,i)) for q,k,i in ev]; out=bytearray(); p=q=0; alvo=None; feito=set()
    fimcmd=None; pp=0
    while True:
        n,_,v=comando(d,pp,True)
        if v: fimcmd=pp; break
        pp+=n
    volta=int.from_bytes(d[fimcmd+1:fimcmd+4],"little"); volta=0 if volta==0xFFFFFF and False else volta; nova=None
    def poe():
        if q in porq and q not in feito:
            feito.add(q)
            for k,i in porq[q]: out.extend((0x18|k if i else 0x10|k,i))
    while p<fimcmd:
        if p==volta: nova=len(out)
        poe(); n,f,_=comando(d,p,True); b=d[p]
        if b>>4==0:
            w=16+d[p+1] if b==0x0F else (b&15)+1
            while w:
                j=next((j for j in range(1,w) if q+j in porq and q+j not in feito),w)
                out.extend((0x0F,j-16) if j>15 else (j-1,)); q+=j; w-=j
                if w: poe()
        else:
            out.extend(d[p:p+n]); q+=f
        p+=n
    poe()
    out.append(0xFF); out.extend((nova if nova is not None else 0xFFFFFF).to_bytes(3,"little")); falta=[z for z in porq if z not in feito and z<fim]
    out.extend(bytes(-len(out)%256)); cab=bytearray(x[:0x100]); cab[2:4]=b"\0\0"; cab[4:6]=(len(out)//256).to_bytes(2,"little"); cab[8:0x100]=b"\xff"*248
    return b"XGM2"+bytes(cab)+bytes(out)+psg,falta,q
if __name__=="__main__":
    from multiprocessing import Pool
    from empacota import empacota
    from amostras import nota,bytes8,dados,PERIODO
    import musica as M0
    P=sys.argv[1]; K=int(sys.argv[2]); N=[int(a) for a in sys.argv[3:]]; os.makedirs(P,exist_ok=True); tau=lambda sr:256*PERIODO[sr]/32000 if sr else 9.
    for _ in range(3):
        with Pool(min(8,len(N))) as Q: R=Q.map(capta,[(n,P) for n in N],1)
        falta=set().union(*[r[4] for r in R]); R=[r[:4] for r in R]
        if not falta: break
        import timbre_auto; timbre_auto.guarda(falta); print("timbres novos:",len(falta))
    uso=collections.defaultdict(list); rep={}
    for n,H,c,ad in R:
        for h in H: h["comp"]=[(h["am"],h["tom"],h["sr"],0,h["ar"])]
        if os.environ.get("JUNTA","1")=="1": H=junta(H,K,tau)
        E_=json.load(open(AQUI+"/ecos_snes.json")).get(str(n)) if ECO and AUTO else None
        if E_ and E_["d"]>0:
            r=20*math.log10(abs(E_["ev"][0]/E_["mv"][0])*abs(sum(E_["fir"]))+1e-9); v=20*math.log10(abs(E_["fb"]*sum(E_["fir"]))+1e-9)
            H+=[dict(h,q=h["q"]+round(k*E_["d"]/QUADRO),g=h["g"]*10**((r+v*(k-1))/20),voz=(h["voz"],"eco",k),seco=h["g"]) for h in H for k in range(1,6) if r+v*(k-1)>-15 and h["q"]+round(k*E_["d"]/QUADRO)<c["fim"] and eco_snes.liga(n,h["v"],h["t"])]
        ev,per=reparte(H,c["fim"],K,tau); rep[n]=(ev,per,H)
        for i,(q,k,h) in enumerate(ev):
            if h and 'seco' not in h: px=next((e[0] for e in ev[i+1:] if e[1]==k),10**9); uso[tuple(sorted(h["comp"],key=lambda c:c[3]))].append((h["g"],min(h["dura"],(min(px-q,h["solta"])+3)*QUADRO)))
    from timbres import ATAQUE; banco=bytearray(); lugar={}; envo={}; CORTE=float(os.environ.get('CORTE','0'))
    for s,us in sorted(uso.items()):
        gm=max(g for g,_ in us)
        for cop in range(4):
            meus=[(g,t) for g,t in us if min(15,round(20*math.log10(gm/max(g,1e-6))/PASSO))//NIVEIS==cop]
            if not meus: continue
            a0=gm*10**(-cop*NIVEIS*PASSO/20); t=max(x[1] for x in meus)
            Y=[nota(p[0],2**((p[1]+dados(p[0])[0])/12)/4096,99,t,p[2],a0*10**(-p[3]/20),0,corta=False) for p in s]; y=np.zeros(max(map(len,Y)));
            for p,z in zip(s,Y): y[:len(z)]+=z*np.minimum(1,np.arange(len(z))/32000/ATAQUE[p[4]]) if p[4]<15 else z
            f=min(len(y),64); y[-f:]*=np.linspace(1,0,f); y=reduz(y)*M0.ESCALA
            fim=np.nonzero(abs(y)>.6)[0]; y=y[:fim.max()+1 if len(fim) else 256]; b=bytes8(y,1,alto=True); b=bytes((v+128)&255 for v in b); lugar[s,cop]=(len(banco),len(b),gm); banco+=b; e=np.abs(y[:len(y)//256*256]).reshape(-1,256).max(1) if len(y)>=256 else np.abs(y).max(keepdims=True); envo[s,cop]=np.maximum.accumulate(e[::-1])[::-1]
    print("banco das %d musicas: %d sons, %d copias, %.0f KB"%(len(N),len(uso),len(lugar),len(banco)/1024))
    for n,H,c,ad in R:
        if c.get("canais"): print("musica %d, meios-canais: erro %s"%(n,c["canais"]))
        ev,per,H=rep[n]; ids={}; E=[]; carga=np.zeros((c['fim']+9999,3),np.int8)
        for q,k,h in ev:
            if h is None: E.append((q,k,0)); continue
            s=tuple(sorted(h["comp"],key=lambda c:c[3])); niv=lambda g:min(15,round(20*math.log10(lugar[s,min(z for (w,z) in lugar if w==s)][2]/max(g,1e-6))/PASSO)); l=niv(h["g"])
            if 'seco' in h:
                ld=niv(h['seco'])//NIVEIS*NIVEIS+3
                if l-ld>1: continue
                l=min(l,ld)
                if (s,l//NIVEIS) not in envo: continue       # a batida seca ficou de fora: o eco tambem
            E.append((q,k,ids.setdefault((s,l//NIVEIS,l%NIVEIS),LUGARES[len(ids)])))
            v=envo[s,l//NIVEIS]*10**(-(l%NIVEIS)*PASSO/20); viv=np.nonzero(v>CORTE)[0]; dur=int(((viv[-1]+1) if len(viv) else 1)*256/13317/QUADRO)+1
            px=min([e[0] for e in ev if e[1]==k and e[0]>q] or [10**9]); vai=min(px-q,dur,int(len(v)*256/13317/QUADRO)+1); carga[q:q+vai,k]=1+(l%NIVEIS>0)
            if CORTE and q+dur<px and dur<int(len(v)*256/13317/QUADRO)-2 and q+dur<c['fim']: E.append((q+dur,k,0))
        E.sort(key=lambda e:(e[0],e[2]!=0)); cg=(carga[:c['fim']]>0).sum(1)
        assert len(ids)<=len(LUGARES),len(ids); x,falta,q=insere(c["xgm"],E,c["fim"],c["laco"]); D="%s/m%02d"%(P,n); os.makedirs(D,exist_ok=True); open(D+"/m.bin","wb").write(empacota(x)); b=bytearray(); on={}; T=[]
        for (s,cop,l),i in ids.items():
            if (s,cop) not in on: a,z,_=lugar[s,cop]; on[s,cop]=(len(b)//256,z//64); b+=banco[a:a+z]
            a,z=on[s,cop]; assert z<8192; T.append(struct.pack(">HH",a,z|l<<13))
        open(D+"/b.bin","wb").write(b); open(D+"/t.bin","wb").write(struct.pack(">H",len(T))+b"".join(T)); g=[h for h in H]
        print("musica %d: %d notas gravadas, %d de fora, perda %.1f dB, %d sons com volume, %d KB de som, %d KB de partitura, soltas %d, quadros %d (fim %d) falta %s; tempo com 0/1/2/3 canais: %s; com volume: %.0f%%"%(n,len(g),sum("fora" in h for h in H),10*math.log10(per+1e-20),len(ids),len(b)//1024,os.path.getsize(D+"/m.bin")//1024,sum(e[2]==0 for e in E),q,c["fim"],falta[:5]," ".join("%.0f%%"%(100*(cg==i).mean()) for i in range(4)),100*(carga[:c["fim"]]==2).sum()/max(1,(carga[:c["fim"]]>0).sum())))

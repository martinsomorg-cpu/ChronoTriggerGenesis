# tradutor de regras: 65816 (ROM do SNES) -> um texto que serve de C (68000) e de JavaScript (conferencia)
import sys,json
ROM=open("dados_privados/rom.sfc","rb").read()
NM={}; exec(open("ferramentas/desmonta.py",encoding="utf-8").read().split("def linha")[0].split("from rom import ROM")[1])
MODO=lambda op: EXC.get(op,COL[op&31])
def dec(pc,m,x):
    p=pc&0x3FFFFF; op=ROM[p]; mo=MODO(op); n={"i":0,"#m":1 if m else 2,"#x":1 if x else 2,"#8":1,"r":1,"R":2,"mv":2}.get(mo,3 if "l" in mo else 2 if "a" in mo else 1)
    return NOMES[op],mo,int.from_bytes(ROM[p+1:p+1+n],"little"),1+n,op
FL="NZCV"
class Fn:
    def __init__(s,pc,m,x): s.e=(pc,m,x); s.ins={}; s.ret=None; s.amb=False; s.live={}; s.use=set(); s.out=set(); s.calls=[]
fns={}; erros=[]
CORTA={}
import os
MENU=json.loads(os.environ.get('MENU','null'))      # o menu (menu_regras.py): tabelas de saltos, pagina direta por trecho, copias de bloco e a memoria do cartucho
EXEC=set(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),os.environ.get("EXEC","regras_exec.json")))))
INICIOS={}
def inicios(bank):          # onde comeca cada tabela do banco: uma acaba onde a outra comeca
    if bank not in INICIOS:
        b=ROM[(bank&0x3F)<<16:((bank&0x3F)<<16)+0x10000]; INICIOS[bank]={b[i+1]|b[i+2]<<8 for i in range(0xFFFD) if b[i] in(0xFC,0x7C) and ((bank&0x3F)<<16|i) in EXEC}|{0xB80D,0xB85F,0xB88D,0xB8BB}
    return INICIOS[bank]
CODIGO={p>>16|0xC0 for p in EXEC}
BOA={}
SALTOS={int(k,16):v for k,v in MENU.get('saltos',{}).items()} if MENU else {}      # JMP (variavel) com a volta posta na pilha: {onde: [destinos, volta]}
RUINS={"BRK","COP","WDM","STP","SED","XCE","RTI","WAI"}|(set() if os.environ.get("MENU") else {"PEI","PER","MVP"})
def bom(t,m,x): return analisa((t,m,x))[0]
def analisa(e):             # a funcao inteira tem de ser codigo valido; devolve tambem os modos (M, X) com que ela volta
    if e in BOA: return BOA[e]
    if e[0]>>16 not in CODIGO: BOA[e]=(False,set()); return BOA[e]
    BOA[e]=(True,{e[1:]}); vis=set(); p=[(e,())]; rets=set(); ok=True
    while p and ok:
        k,st=p.pop()
        if k in vis: continue
        vis.add(k); pc,m,x=k
        if len(vis)>4000 or (pc&0xFFFF)>0xFFFC: ok=False; break
        if pc in CORTA and k!=e: rets.add((m,x)); continue
        nm,mo,v,n,op=dec(pc,m,x); nx=pc+n
        if op==0x6C and pc in SALTOS: rets.add((m,x)); continue
        if nm in RUINS or op in(0x5C,) and v>>16 not in CODIGO or op in(0x6C,0xDC):
            if (e[0]&0x3FFFFF) in EXEC: continue      # caminho impossivel dentro de funcao que o jogo usa: vira armadilha, nao condena a funcao
            ok=False; break
        if nm=="REP": m=0 if v&32 else m; x=0 if v&16 else x
        elif nm=="SEP": m=1 if v&32 else m; x=1 if v&16 else x
        elif nm=="PHP": st=st+((m,x),)
        elif nm=="PLP" and st: (m,x),st=st[-1],st[:-1]
        if nm in("RTS","RTL"): rets.add((m,x)); continue
        if op==0x7C: continue
        if op in(0x20,0x22):
            t=pc&0xFF0000|v if op==0x20 else v
            if t in CORTA: p.append(((nx,m,x),st)); continue
            o2,r2=analisa((t,m,x))
            for r in (r2 if o2 and r2 else {(m,x)}): p.append(((nx,)+r,st))
            continue
        if mo=="r":
            p.append(((pc&0xFF0000|(pc+2+((v^128)-128))&0xFFFF,m,x),st))
            if nm=="BRA": continue
        if op==0x4C and (pc&0xFF0000|v) in CORTA: rets.add((m,x)); continue
        if op==0x4C: p.append(((pc&0xFF0000|v,m,x),st)); continue
        if op==0x5C: p.append(((v,m,x),st)); continue
        if op==0x82: p.append(((pc&0xFF0000|(pc+3+v)&0xFFFF,m,x),st)); continue
        p.append(((nx,m,x),st))
    BOA[e]=(ok,rets); return BOA[e]
# quantas entradas tem cada tabela de saltos das regras (contadas no jogo: indice maximo de cada comando)
TABELAS={0xC13760:9,0xC1B80D:41,0xC1B85F:23,0xC1B88D:23,0xC1B8BB:57,0xC1B92D:13,0xC1C95C:7,0xC1D9D7:45,0xC1DA31:3,0xC1FA61:21,0xFDC2E5:3,0xFDC2DF:3}
TABELAS.update({int(k,16):v for k,v in json.loads(os.environ.get('TABS','{}')).items()})
if MENU: TABELAS.update({int(k,16):v for k,v in MENU['tabelas'].items()})
def tab(bank,a,m=1,x=0):
    r=[]; lim=0x10000; k=0; I=inicios(bank); certo=TABELAS.get(bank<<16|a)
    if certo: return [bank<<16|ROM[(bank&0x3F)<<16|a+2*k]|ROM[(bank&0x3F)<<16|a+2*k+1]<<8 for k in range(certo)]
    while a+2*k<lim and k<256:
        q=a+2*k
        if k and (q in I or ((bank&0x3F)<<16|q) in EXEC): break
        t=ROM[((bank&0x3F)<<16|q)]|ROM[((bank&0x3F)<<16|q+1)]<<8
        if t>a: lim=min(lim,t)
        r.append(bank<<16|t); k+=1
    return r
def explora(e):
    if e in fns: return fns[e]
    f=fns[e]=Fn(*e); pend=[(e,())]; rets=set(); esp=[]
    def volta(k,g,st,nx):       # estado depois da chamada
        if g.ret is None: esp.append((k,g,st,nx)); return
        pend.append(((nx,)+g.ret,st))
    while pend or esp:
        if not pend:
            k,g,st,nx=esp.pop(); r=g.ret or (k[1],k[2]); pend.append(((nx,)+r,st)); continue
        k,st=pend.pop()
        if k in f.ins: continue
        pc,m,x=k; nm,mo,v,n,op=dec(pc,m,x); nx=pc+n; b=pc>>16; suc=[]; ex=None; m2,x2=m,x
        if pc in CORTA and k!=e: f.ins[k]=["FIM","i",CORTA[pc],0x4C,suc,None,nx]; rets.add((m,x)); continue      # a rotina cai dentro de um corte
        go=lambda q,s=st: (suc.append((q,m2,x2)),pend.append(((q,m2,x2),s)))
        if nm=="REP": m2=0 if v&32 else m; x2=0 if v&16 else x; go(nx)
        elif nm=="SEP": m2=1 if v&32 else m; x2=1 if v&16 else x; go(nx)
        elif nm=="PHP": go(nx,st+((m,x),))
        elif nm=="PLP":
            if st: m2,x2=st[-1]; go(nx,st[:-1])
            else: erros.append("PLP sem PHP %06X"%pc); go(nx)
        elif nm in("RTS","RTL"): rets.add((m,x))
        elif mo=="r":
            d=pc&0xFF0000|(pc+2+((v^128)-128))&0xFFFF
            if nm!="BRA": go(nx)
            go(d); ex=d
        elif mo=="R" and nm in("BRL",): ex=b<<16|(pc+3+v)&0xFFFF; go(ex)
        elif op in(0x82,): ex=b<<16|(pc+3+v)&0xFFFF; go(ex)
        elif op==0x4C and (b<<16|v) in CORTA: f.ins[k]=["FIM",mo,CORTA[b<<16|v],op,suc,None,nx]; rets.add((m,x)); continue
        elif op in(0x4C,): ex=b<<16|v; go(ex)
        elif op==0x5C and v>>16 not in CODIGO: erros.append("JML ruim em %06X"%pc)
        elif op==0x5C: ex=v|(0xC00000 if v>>16<0x40 and 0 else 0); go(ex)
        elif op in(0x20,0x22) and (b<<16|v if op==0x20 else v) in CORTA: f.ins[k]=["CORTE",mo,CORTA[b<<16|v if op==0x20 else v],op,suc,None,nx]; go(nx); continue
        elif op in(0x20,0x22):
            t=b<<16|v if op==0x20 else v
            if not bom(t,m,x): erros.append('alvo ruim %06X em %06X'%(t,pc)); f.ins[k]=[nm,mo,v,op,suc,[None],nx]; go(nx); continue
            g=explora((t,m,x)); f.calls.append((k,g)); ex=[g]
            if g.ret is None: esp.append((k,g,st,nx)); f.ins[k]=[nm,mo,v,op,suc,ex,nx]; continue
            m2,x2=g.ret; go(nx)
        elif op in(0xFC,0x7C):
            T=[t if bom(t,m,x) else None for t in tab(b,v)]
            if op==0x7C: ex=T; [go(t) for t in T if t]
            else:
                ex=[t and explora((t,m,x)) for t in T]; rr={g.ret for g in ex if g and g.ret}; m2,x2=(list(rr) or [(m,x)])[0]
                if len(rr)>1: erros.append("tabela com retornos diferentes %06X %s"%(pc,rr))
                go(nx)
        elif op==0x6C and pc in SALTOS:
            ex=[explora((t_,m,x)) for t_ in SALTOS[pc][0]]; go(SALTOS[pc][1])
        elif nm in RUINS or op in(0x6C,0xDC): erros.append("%s em %06X"%(nm,pc))
        else: go(nx)
        f.ins[k]=[nm,mo,v,op,suc,ex,nx]
    f.amb=len(rets)>1      # volta ora com A de 8, ora de 16 bits: deixa o valor dos dois jeitos
    if len(rets)>1: erros.append("retorno ambiguo %06X %s"%(e[0],rets))
    f.ret=sorted(rets)[-1] if rets else (e[1],e[2])
    for k,i in f.ins.items():
        if i[0] in("JSR","JSL") and not i[4]:
            r=(i[5][0].ret if i[5][0] else None) or (k[1],k[2]); i[4].append((i[6],)+r)
    return f
D=lambda s:set(s)
REG=set("ABXY")
def regs(i,m,x):     # (usa, define) dos registradores
    nm,mo,v,op=i[:4]; ac=set("A") if m else set("AB"); u=set(); d=set()
    if nm in("CORTE","FIM"): return set(REG),set(REG) if nm=="CORTE" else set()
    if "x" in mo and mo!="#x": u.add("X")
    if "y" in mo: u.add("Y")
    if nm in("LDA","PLA"): d|=ac
    elif nm in("LDX","PLX","TSX"): d.add("X")
    elif nm in("LDY","PLY"): d.add("Y")
    elif nm in("STA","CMP","BIT","PHA","TSB","TRB"): u|=ac
    elif nm in("STX","CPX","PHX"): u.add("X")
    elif nm in("STY","CPY","PHY"): u.add("Y")
    elif nm in("AND","ORA","EOR","ADC","SBC"): u|=ac; d|=ac
    elif nm in("ASL","LSR","ROL","ROR","INC","DEC"):
        if mo=="i": u|=ac; d|=ac
    elif nm in("INX","DEX"): u.add("X"); d.add("X")
    elif nm in("INY","DEY"): u.add("Y"); d.add("Y")
    elif nm in("TAX","TAY"): u|=set("A") if x else set("AB"); d.add(nm[2])
    elif nm in("TXA","TYA"): u.add(nm[1]); d|=ac
    elif nm in("TXY","TYX"): u.add(nm[1]); d.add(nm[2])
    elif nm=="TDC": d|=set("AB")
    elif nm=="XBA": u|=set("AB"); d|=set("AB")
    elif nm=="PEI": pass
    elif nm in("MVN","MVP"): u|=REG; d|=REG
    elif nm in("TCD","TCS"): u|=set("AB")
    elif op==0x7C: u.add("X")
    return u,d
def efeito_tudo(i,k):
    u,d=efeito(i); a,b=regs(i,k[1],k[2]); return u|a,d|b
def escritos():      # registradores que cada funcao escreve, contando as que ela chama
    for f in fns.values(): f.esc=set().union(*[regs(i,k[1],k[2])[1] for k,i in f.ins.items()])
    mudou=True
    while mudou:
        mudou=False
        for f in fns.values():
            n=set(f.esc)
            for i in f.ins.values():
                if i[0] in("JSR","JSL"):
                    for g in filter(None,i[5]): n|=g.esc
                elif i[3]==0x6C and i[5]:
                    for g in i[5]: n|=g.esc
            if n!=f.esc: f.esc=n; mudou=True
def efeito(i):     # (usa, define) das marcas
    nm,mo,v,op=i[:4]
    if nm in("LDA","LDX","LDY","AND","ORA","EOR","INC","DEC","INX","INY","DEX","DEY","TAX","TAY","TXA","TYA","TXY","TYX","TSX","TDC","TSC","TCD","PLA","PLX","PLY","PLB","PLD","XBA"): return D(""),D("NZ")
    if nm in("ADC","SBC"): return D("C"),D("NZCV")
    if nm in("CMP","CPX","CPY"): return D(""),D("NZC")
    if nm in("ASL","LSR"): return D(""),D("NZC")
    if nm in("ROL","ROR"): return D("C"),D("NZC")
    if nm=="BIT": return D(""),D("Z") if op==0x89 else D("NZV")
    if nm in("TSB","TRB"): return D(""),D("Z")
    if nm in("CLC","SEC"): return D(""),D("C")
    if nm=="CLV": return D(""),D("V")
    if nm in("BEQ","BNE"): return D("Z"),D("")
    if nm in("BMI","BPL"): return D("N"),D("")
    if nm in("BCC","BCS"): return D("C"),D("")
    if nm in("BVC","BVS"): return D("V"),D("")
    if nm=="PHP": return D(FL),D("")
    if nm=="PLP": return D(""),D(FL)
    if nm in("REP","SEP"): return D(""),D("".join(c for c,b in zip("NVZC",(128,64,2,1)) if v&b))
    return D(""),D("")
def vivos(raiz):          # lista de trabalho: so refaz a funcao cujo contexto mudou
    escritos(); raiz.out=D(FL)|REG
    for f in fns.values():
        f.pred={}; f.cham=getattr(f,"cham",set())
        for k,i in f.ins.items():
            for q in i[4]: f.pred.setdefault(q,[]).append(k)
    for f in fns.values():
        for i in f.ins.values():
            if i[0] in("JSR","JSL") or i[3]==0x6C and i[5]:
                for g in filter(None,i[5]): g.cham.add(f.e)
    fila=list(fns); na=set(fila)
    while fila:
        e=fila.pop(); na.discard(e); f=fns[e]; L=f.live; w=list(f.ins); nw=set(w)
        while w:
            k=w.pop(); nw.discard(k); i=f.ins[k]
            dep=set(f.out) if i[0] in("RTS","RTL") else set().union(*[L.get(q,(set(),set()))[0] for q in i[4]]) if i[4] else set()
            if i[0] in("JSR","JSL") or i[3]==0x6C and i[5]:
                W=set().union(*[g.esc for g in i[5] if g]) if i[5] else set(); ped=dep&(W|D(FL)); ant=dep-W-D(FL)
                if i[3]==0xFC: ant.add("X")
                if not any(i[5]): ant=set(dep)
                for g in filter(None,i[5]):
                    if not ped<=g.out:
                        g.out|=ped
                        if g.e not in na: na.add(g.e); fila.append(g.e)
                    ant|=g.use
            else: u,d=efeito_tudo(i,k); ant=(dep-d)|u
            if L.get(k)!=(ant,dep):
                L[k]=(ant,dep)
                for q in f.pred.get(k,[]):
                    if q not in nw: nw.add(q); w.append(q)
        u=f.live.get(f.e,(set(),))[0]
        if u!=f.use:
            f.use=set(u)
            for c in f.cham:
                if c not in na: na.add(c); fila.append(c)
def guarda(q,m): return ("gAL=AL;"*("A" in q)+"gAH=AH;"*("B" in q) if m else "gA=A;"*bool(q&{"A","B"}))+"gX=X;"*("X" in q)+"gY=Y;"*("Y" in q)
def pega(q,m): return ("AL=gAL;"*("A" in q)+"AH=gAH;"*("B" in q) if m else "A=gA;"*bool(q&{"A","B"}))+"X=gX;"*("X" in q)+"Y=gY;"*("Y" in q)
nome=lambda e:"f_%06X_%d%d"%e
lab=lambda k:"L_%06X_%d%d"%k
DP=int(os.environ.get("DP","0"),16); DBK=int(os.environ.get("DBK","7E"),16)      # pagina direta e banco de dados na entrada (luta: 0 e 7E; mapa: 100 e 0)
PC=0
def dp():
    for i,f,d in MENU["dps"] if MENU else (): 
        if int(i,16)<=PC<int(f,16): return d
    return DP
def bancos(raizes):          # so o menu: qual e o banco de dados (DB) em cada instrucao, seguindo o que passa pela pilha e pelo A. DBS[funcao,instrucao] = banco ou None (nao da para saber)
    ent={r:0x7E for r in raizes}; sai={}; fila=list(raizes); DBS={}
    volta=0
    while fila and volta<200000:
        volta+=1; e=fila.pop(); f=fns[e]; est={f.e:(None,"E",())}; R=lambda a: ent[e] if a=="E" else a; J=lambda a,b: a if a==b else R(a) if R(a)==R(b) else None; w=[f.e]; fim=set()
        while w:
            k=w.pop(); i=f.ins[k]; al,db,pi=est[k]; DBS[e,k]=R(db); nm,mo,v,op=i[:4]; m,x=k[1],k[2]; pi=list(pi)
            def tira(n,pi=pi): 
                r=[pi.pop() if pi else None for _ in range(n)]; return r[0]
            if nm=="LDA": al=v&255 if mo[0]=="#" and m else None
            elif nm=="PHA": pi+=[al] if m else [None,None]
            elif nm in("PHX","PHY"): pi+=[None]*(1 if x else 2)
            elif nm=="PHD": pi+=[None]*2
            elif nm=="PHP": pi.append(None)
            elif nm=="PHB": pi.append(db)
            elif nm=="PHK": pi.append(k[0]>>16)
            elif nm=="PEA": pi+=[v>>8,v&255]
            elif nm in("PER","PEI"): pi+=[None]*2
            elif nm=="PLA": al=tira(1 if m else 2) if m else (tira(2),None)[1]
            elif nm in("PLX","PLY"): tira(1 if x else 2)
            elif nm=="PLD": tira(2)
            elif nm=="PLP": tira(1)
            elif nm=="PLB":
                ant=db; db=tira(1)
                if db is None and os.environ.get("VERDB"): print("PLB?",hex(k[0]),"entrada",ent[e],"pilha",len(pi),file=sys.stderr)
            elif nm in("MVN","MVP"): db=v&255; al=None
            elif nm in("RTS","RTL"): fim.add(db)
            elif nm=="FIM": fim.add("E")
            elif nm in("STA","STX","STY","STZ","BRA","JMP","CMP","CPX","CPY","CLC","SEC","REP","SEP","INX","INY","DEX","DEY","LDX","LDY","TAX","TAY","BIT","INC","DEC") and not(nm in("INC","DEC") and mo in("i","A")) or nm[0]=="B": pass
            else: al=None
            if i[5] and (nm in("JSR","JSL") or op in(0x6C,0xFC)):
                al=None; S=set()
                for g in i[5]:
                    if not g: continue
                    n=J(ent[g.e],R(db)) if g.e in ent else R(db)
                    if g.e not in ent or n!=ent[g.e]: ent[g.e]=n; fila.append(g.e)
                    if g.e in sai: S.add(sai[g.e])
                    CHAMA.setdefault(g.e,set()).add(e)
                if S=={'E'}: pass
                elif len(S)==1: db=S.pop()
                elif S: db=None
            for q in i[4]:
                n=(al,db,tuple(pi))
                if q in est:
                    a=est[q]; n=(J(a[0],al),J(a[1],db),tuple(J(c,d) for c,d in zip(a[2],pi)) if len(a[2])==len(pi) else a[2])
                    if n==a: continue
                if q not in f.ins: continue
                est[q]=n; w.append(q)
        r=list(fim)[0] if len(fim)==1 else R(list(fim)[0]) if fim and len({R(z) for z in fim})==1 else None
        if fim and sai.get(e,"?")!=r:
            sai[e]=r; fila+=[c for c in CHAMA.get(e,()) if c not in fila]
    return DBS
CHAMA={}; INCERTOS=[]; DBS={}; DB=None; FNA=None
def fora(b,v,x):              # endereco de 16 bits com outro banco de dados
    if b==0x7F: return ("X" if x else "",0x10000|v,x)
    if v<0x2000 and b==0 and x: return ("DL","(u16)(0x%X+%s)"%(v,x),None)      # com indice pode ser um registro (os canais 43x0)
    if v<0x2000 and (b<0x40 or 0x80<=b<0xC0): return ("X" if x else "",v,x)
    if b<0x40 or 0x80<=b<0xC0:
        if v<0x6000: return ("IO",v,x)
        if b==0x30: return ("SR",v&0x1FFF,x)
        b|=0xC0
    return ("LX" if x else "L",b<<16|v,x)
def end(mo,v):     # (tipo, base, indice)
    if mo in("d","d,x","d,y","(d)","(d),y","(d,x)","[d]","[d],y"): v+=dp()
    if MENU and DB!=0x7E:
        q={"(d)":"RW(0x%X)"%v,"(d),y":"RW(0x%X)+Y"%v,"(d,x)":"RWX(0x%X,X)"%v,"(d,s),y":"(RBS(0x%X)|RBS(0x%X)<<8)+Y"%(v,v+1),"a":"0x%X"%v,"a,x":"0x%X+X"%v,"a,y":"0x%X+Y"%v}.get(mo)
        if DB is None and q and not 0x4200<=v<=0x43FF: INCERTOS.append(PC); return("DL","((u32)DBV<<16|(u16)(%s))"%q,None)       # so se sabe na hora
        elif mo[0]=="a": return fora(DB or 0,v,mo[2:].upper() or None)
        elif mo in("(d)","(d),y","(d,x)","(d,s),y"): return("DL","(0x%X0000UL|(u16)(%s))"%(DB,q),None)
    if MENU and mo in("l","l,x") and v>>16==0x30: return("SR",v&0xFFFF,None if mo=="l" else "X")
    if mo[0]=="a" and (DBK<0x40 and 0x2000<=v<0x6000 or 0x4202<=v<=0x4217): return("IO",v,mo[2:].upper() or None)
    if mo[0]=="a" and DBK<0x40 and v>=0x8000: return("LX" if mo[2:] else "L",0xC00000|DBK<<16|v,mo[2:].upper() or None)      # a ROM aparece no alto dos bancos 00 a 3F
    if mo in("d","a"): return("",v,None)
    if mo in("d,x","a,x"): return("X",v,"X")
    if mo in("d,y","a,y"): return("X",v,"Y")
    if mo in("l","l,x"):
        b=v>>16; o=v&0xFFFF
        if b==0x7E or (b<0x40 or 0x80<=b<0xC0) and o<0x2000: return("" if mo=="l" else "X",o,None if mo=="l" else "X")
        if MENU and b==0x7D and mo=="l,x": return("D","(u16)(X-0x%X)"%(0x10000-o),None)
        if b==0x7F: return("" if mo=="l" else "X",0x10000|o,None if mo=="l" else "X")
        if (b&0x7F)<0x40 and o<0x6000: return("IO",o,None if mo=="l" else "X")
        return("L" if mo=="l" else "LX",(v&0x3FFFFF)|0xC00000,None if mo=="l" else "X")
    if mo=="d,s": return("S",v-2 if MENU and PC>>4==0xC2ECC else v,None)      # C2:ECC2 le um valor que quem chamou guardou: aqui o endereco de volta nao fica na pilha
    if MENU and mo=="(d,s),y": return("D","(RBS(0x%X)|RBS(0x%X)<<8)+Y"%(v,v+1),None)
    if mo=="(d)": return("D","RW(0x%X)"%v,None)
    if mo=="(d),y": return("D","RW(0x%X)+Y"%v,None)
    if mo=="(d,x)": return("D","RWX(0x%X,X)"%v,None)
    if mo in("[d]","[d],y"): return("DL","PL(0x%X)%s"%(v,"+Y" if "y" in mo else ""),None)
    erros.append("modo "+mo); return("S",0,None)
def le(e,w):
    t,b,i=e; c="B" if w==1 else "W"
    return {"SR":lambda:"SR%s(0x%X%s)"%(c,b,"+"+i if i else ""),"":lambda:"R%s(0x%X)"%(c,b),"X":lambda:"R%sX(0x%X,%s)"%(c,b,i),"L":lambda:"L%s(0x%X)"%(c,b),"LX":lambda:"L%sX(0x%X,%s)"%(c,b,i),"IO":lambda:"IOR%s(0x%X%s)"%(c,b,"+"+i if i else ""),"S":lambda:("R%sS(0x%X)" if MENU else "R%sX(0x%X,S)")%(c,b),"D":lambda:"R%sD(%s)"%(c,b),"DL":lambda:"R%sDL(%s)"%(c,b)}[t]()
def poe(e,w,v):
    t,b,i=e
    if t in("L","LX"): erros.append("escrita na ROM %06X"%PC); return ";"
    c="B" if w==1 else "W"
    return {"SR":lambda:"SW%s(0x%X%s,%s);"%(c,b,"+"+i if i else "",v),"":lambda:"W%s(0x%X,%s);"%(c,b,v),"X":lambda:"W%sX(0x%X,%s,%s);"%(c,b,i,v),"IO":lambda:"IOW%s(0x%X%s,%s);"%(c,b,"+"+i if i else "",v),"S":lambda:("W%sS(0x%X,%s);" if MENU else "W%sX(0x%X,S,%s);")%(c,b,v),"D":lambda:"W%sD(%s,%s);"%(c,b,v),"DL":lambda:"W%sDL(%s,%s);"%(c,b,v)}[t]()
SO=set()
def emite(f,js):
    global PC,DB
    o=[]; ordem=sorted(f.ins); prox={k:ordem[j+1] if j+1<len(ordem) else None for j,k in enumerate(ordem)}
    GO=lambda k:"{pc=%d;continue;}"%idx[k] if js else "goto %s;"%lab(k)
    idx={k:j for j,k in enumerate(ordem)}; alvos=set(f.ins if js else [])
    for k,i in f.ins.items():
        if len(i[4])>1 or i[0] in("BRA","BRL","JMP","JML") or (i[4] and prox[k]!=i[4][0]): alvos|=set(i[4])
    alvos.add(f.e)
    for k in ordem:
        global PC
        nm,mo,v,op,suc,ex,nx=f.ins[k]; pc,m,x=k; PC=pc; DB=DBS.get((f.e,k),0x7E) if MENU else 0x7E; dep=f.live[k][1]; w=1 if m else 2; wx=1 if x else 2; mk=0xFF if m else 0xFFFF; mkx=0xFF if x else 0xFFFF; sg=0x80 if m else 0x8000; sgx=0x80 if x else 0x8000; A="AL" if m else "A"
        s=[]; 
        def nz(r,b=sg):
            if "Z" in dep: s.append("Z=%s;"%r)
            if "N" in dep: s.append("N=%s&%d;"%(r,b))
        def val(ww): return "0x%X"%v if mo[0]=="#" else le(end(mo,v),ww)
        if nm in RUINS: s.append("RUIM(0x%X);"%pc)
        elif nm=="FIM": s.append("%s%s();return;"%("" if js else "GUARDA;",v))
        elif nm=="CORTE":
            s.append("GUARDA;" if not js else ""); s.append("%s();"%v)
            if not js: s.append("PEGA;")
            for c in "ZNCV":
                if c in dep: s.append("%s=g%s;"%(c,c))
        elif nm=="LDA": s.append("%s=%s;"%(A,val(w))); nz(A)
        elif nm in("LDX","LDY"): s.append("%s=%s;"%(nm[2],val(wx))); nz(nm[2],sgx)
        elif nm=="STA": s.append(poe(end(mo,v),w,A))
        elif nm=="STZ": s.append(poe(end(mo,v),w,"0"))
        elif nm in("STX","STY"): s.append(poe(end(mo,v),wx,nm[2]))
        elif nm in("AND","ORA","EOR"): s.append("%s=%s%s%s;"%(A,A,{"AND":"&","ORA":"|","EOR":"^"}[nm],val(w))); nz(A)
        elif nm in("ADC","SBC"):
            s.append("tv=%s;"%val(w)); 
            if nm=="SBC": s.append("tv^=0x%X;"%mk)
            s.append("tr=%s+tv+C;"%A)
            if "V" in dep: s.append("V=(~(%s^tv)&(%s^tr)&0x%X)!=0;"%(A,A,sg))
            if "C" in dep: s.append("C=(tr>>%d)&1;"%(8 if m else 16))
            s.append("%s=tr&0x%X;"%(A,mk)); nz(A)
        elif nm in("CMP","CPX","CPY"):
            r=A if nm=="CMP" else nm[2]; ww=w if nm=="CMP" else wx; kk=mk if nm=="CMP" else mkx; s.append("tv=%s;"%val(ww))
            if "C" in dep: s.append("C=%s>=tv?1:0;"%r)
            if dep&set("NZ"): s.append("tr=(%s-tv)&0x%X;"%(r,kk)); nz("tr",sg if nm=="CMP" else sgx)
        elif nm in("ASL","LSR","ROL","ROR","INC","DEC") :
            ac=mo=="i"; e=None if ac else end(mo,v); s.append("tv=%s;"%(A if ac else le(e,w)))
            s.append({"ASL":"tr=(tv<<1)&0x%X;"%mk,"LSR":"tr=tv>>1;","ROL":"tr=(tv<<1|C)&0x%X;"%mk,"ROR":"tr=tv>>1|(C?0x%X:0);"%sg,"INC":"tr=(tv+1)&0x%X;"%mk,"DEC":"tr=(tv-1)&0x%X;"%mk}[nm])
            if "C" in dep and nm[0] not in "ID": s.append("C=(tv&0x%X)?1:0;"%(sg if nm in("ASL","ROL") else 1))
            s.append("%s=tr;"%A if ac else poe(e,w,"tr")); nz("tr")
        elif nm in("INX","INY","DEX","DEY"): r=nm[2]; s.append("%s=(%s%s1)&0x%X;"%(r,r,"+" if nm[0]=="I" else "-",mkx)); nz(r,sgx)
        elif nm in("TAX","TAY"): s.append("%s=%s;"%(nm[2],("AL" if x else "(AH<<8|AL)") if m else ("A&255" if x else "A"))); nz(nm[2],sgx)
        elif nm in("TXA","TYA"): s.append("%s=%s%s;"%(A,nm[1],"&255" if m else "")); nz(A)
        elif nm in("TXY","TYX"): s.append("%s=%s;"%(nm[2],nm[1])); nz(nm[2],sgx)
        elif nm=="TDC": s.append("AL=0;AH=0;" if m else "A=0;"); 
        elif nm=="XBA": s.append("tv=AL;AL=AH;AH=tv;" if m else "A=(A<<8|A>>8)&0xFFFF;")
        elif nm=="BIT":
            s.append("tv=%s;"%val(w))
            if "Z" in dep: s.append("Z=tv&%s;"%A)
            if op!=0x89:
                if "N" in dep: s.append("N=tv&0x%X;"%sg)
                if "V" in dep: s.append("V=(tv&0x%X)?1:0;"%(sg>>1))
        elif nm in("TSB","TRB"): e=end(mo,v); s.append("tv=%s;"%le(e,w)); "Z" in dep and s.append("Z=tv&%s;"%A); s.append(poe(e,w,"tv|%s"%A if nm=="TSB" else "tv&~%s&0x%X"%(A,mk)))
        elif nm in("CLC","SEC"): "C" in dep and s.append("C=%d;"%(nm=="SEC"))
        elif nm in("REP","SEP"):
            for c,b in zip("NVZC",(128,64,2,1)):
                if v&b and c in dep: s.append("%s=%d;"%(c,(nm=="SEP")!=(c=="Z")))
            m2,x2=suc[0][1:]
            if m2!=m: s.append("AL=A&255;AH=A>>8;" if m2 else "A=AH<<8|AL;")
            if x2 and not x: s.append("X=X&255;Y=Y&255;")
        elif MENU and nm=="PEA": s.append("PUSHW(0x%X);"%v)
        elif MENU and nm=="PHD": s.append("PUSHW(0x%X);"%dp())
        elif MENU and nm=="PLD": s.append("S+=2;")
        elif MENU and nm in("TCD","PER"): pass
        elif MENU and nm=="MVP": s.append("MOVE_TRAS(0x%X,0x%X,%s);%s"%(v>>8,v&255,"AH<<8|AL" if m else "A","AL=255;AH=255;" if m else "A=0xFFFF;"))
        elif nm=="PEI": s.append("PUSHW(RW(0x%X));"%(v+dp()))
        elif MENU and nm=="MVN": s.append("MOVE(0x%X,0x%X,%s);%s"%(v>>8,v&255,"AH<<8|AL" if m else "A","AL=255;AH=255;" if m else "A=0xFFFF;"))
        elif nm=="PHA": s.append("PUSH%s(%s);"%("B" if m else "W",A))
        elif nm in("PHX","PHY"): s.append("PUSH%s(%s);"%("B" if x else "W",nm[2]))
        elif nm=="PLA": s.append("%s=PULL%s();"%(A,"B" if m else "W")); nz(A)
        elif nm in("PLX","PLY"): s.append("%s=PULL%s();"%(nm[2],"B" if x else "W")); nz(nm[2],sgx)
        elif nm=="PHP": s.append("PUSHB((N?128:0)|(V?64:0)|%d|(Z?0:2)|C);"%(m<<5|x<<4))
        elif nm=="PLP":
            s.append("tv=PULLB();N=tv&128;V=tv>>6&1;Z=(tv&2)?0:1;C=tv&1;"); m2,x2=suc[0][1:]
            if m2!=m: s.append("AL=A&255;AH=A>>8;" if m2 else "A=AH<<8|AL;")
        elif nm in("PHB","PHK"): s.append(("PUSHB(DBV);" if nm=="PHB" else "PUSHB(0x%X);"%(pc>>16)))
        elif nm=="PLB": s.append("DBX(PULLB());")
        elif nm in("NOP","CLD","CLI","SEI","WDM"): pass
        elif nm in("MVN","MVP"): s.append("MOVE(0x%X,0x%X,%d);%s"%(v>>8,v&255,1 if nm=="MVN" else -1,"AL=255;AH=255;" if m else "A=0xFFFF;"))
        elif nm in("BEQ","BNE","BMI","BPL","BCC","BCS","BVC","BVS"):
            c={"BEQ":"!Z","BNE":"Z","BMI":"N","BPL":"!N","BCC":"!C","BCS":"C","BVC":"!V","BVS":"V"}[nm]; s.append("if(%s)%s"%(c,GO((ex,m,x))))
        elif op==0x6C and ex:
            us=set().union(*[g.use for g in ex]); s+=["g%s=%s;"%(c,c) for c in sorted(us-REG)]; W=set().union(*[g.esc for g in ex]); s.append(guarda(us,m))
            s.append("switch(RW(0x%X)){"%v+"".join("case 0x%X:%s();break;"%(g.e[0]&0xFFFF,nome(g.e)) for g in {g.e:g for g in ex}.values())+"default:RUIM(0x%X);}"%pc); s.append(pega(dep&W,m)); s+=["%s=g%s;"%(c,c) for c in sorted(dep-REG)]; s.append(GO(suc[0]))
        elif nm in("BRA","BRL") or op in(0x4C,0x5C): s.append(GO(suc[0]))
        elif nm in("JSR","JSL"):
            nb=3 if nm=="JSL" else 2; us=set().union(*[g.use for g in ex if g]); ou=dep
            s+= ["g%s=%s;"%(c,c) for c in sorted(us-REG)]; W=set().union(*[g.esc for g in ex if g]); s.append("S-=%d;"%nb if js else guarda(us|(set("X") if op==0xFC else set()),m))
            s.append((nome(ex[0].e)+"();" if ex[0] and (not SO or nome(ex[0].e) in SO) else "RUIM(0x%X);"%pc) if op!=0xFC else "switch(X){"+"".join("case %d:%s();break;"%(2*j,nome(g.e)) for j,g in enumerate(ex) if g and (not SO or nome(g.e) in SO))+"default:RUIM(0x%X);}"%pc)
            s.append("S+=%d;"%nb if js else pega(ou&W,suc[0][1] if suc else m)); s+=["%s=g%s;"%(c,c) for c in sorted(ou-REG)]
        elif op==0x7C: s.append("switch(X){"+"".join("case %d:%s"%(2*j,GO((t,m,x))) for j,t in enumerate(ex) if t)+"}RUIM(0x%X);"%pc)
        elif nm in("RTS","RTL"): s+=["g%s=%s;"%(c,c) for c in sorted(f.out-REG)]; js or s.append(guarda(f.out&REG,m)+(("gA=AH<<8|AL;" if m else "gAL=A&255;gAH=A>>8;") if MENU and f.amb and f.out&{"A","B"} else "")); s.append("return;")
        else: erros.append("sem traducao: %s %s em %06X"%(nm,mo,pc)); s.append("RUIM(0x%X);"%pc)
        if nm=="TDC": ("Z" in dep) and s.append("Z=0;"); ("N" in dep) and s.append("N=0;")
        if suc and nm not in("BRA","BRL","JMP","JML") and prox[k]!=suc[0]: s.append(GO(suc[0]))
        o.append(("case %d:"%idx[k] if js else lab(k)+": " if k in alvos else "")+" ".join(s)+(";" if not s else ""))
    ini="".join("%s=g%s;"%(c,c) for c in sorted(f.use-REG))+("" if js else pega(f.use&REG,f.e[1]))
    if js: return "function %s(){let Z=0,N=0,C=0,V=0,tv=0,tr=0,pc=%d;%s\nfor(;;)switch(pc){\n%s\n}}"%(nome(f.e),idx[f.e],ini,"\n".join(o))
    return "static void %s(void){u16 Z=0,N=0;u16 C=0,V=0;u32 tr=0;u16 tv=0;(void)Z;(void)N;(void)C;(void)V;(void)tr;(void)tv;LOCAIS;%s\ngoto %s;\n%s\n}"%(nome(f.e),ini,lab(f.e),"\n".join(o))
def principal():
    saida=sys.argv[1]; raizes=[]
    for a in [a for a in sys.argv[2:] if "=" in a]: CORTA[int(a.split("=")[0],16)]=a.split("=")[1]
    for a in [a for a in sys.argv[2:] if "=" not in a]:
        q,mx=a.split(":"); raizes.append(explora((int(q,16),int(mx[0]),int(mx[1]))))
    print("explorado: funcoes",len(fns),"instrucoes",sum(len(f.ins) for f in fns.values()),flush=True)
    for r in raizes: vivos(r)
    if MENU: DBS.update(bancos([r.e for r in raizes]))
    if os.environ.get("SO"): SO.update(json.load(open(os.environ["SO"])))
    lista=[f for e,f in fns.items() if not SO or nome(e) in SO]
    prot="\n".join("static void %s(void);"%nome(f.e) for f in lista)
    open(saida+".c","w").write(prot+"\n"+"\n".join(emite(f,0) for f in lista)); open(saida+".gen.js","w").write("\n".join(emite(f,1) for f in lista))
    if os.environ.get("LISTA"): open(os.environ["LISTA"],"w").write("\n".join("%s %d"%(nome(f.e),len(f.ins)) for f in sorted(lista,key=lambda f:f.e)))
    print("emitidas",len(lista),"funcoes",sum(len(f.ins) for f in lista),"instrucoes")
    print("funcoes",len(fns),"instrucoes",sum(len(f.ins) for f in fns.values()),"| nao resolvido:",len(set(erros)),sorted(set(erros))[:int(os.environ.get("ERROS","14"))])
import threading; sys.setrecursionlimit(200000); threading.stack_size(255<<20); t=threading.Thread(target=principal); t.start(); t.join()

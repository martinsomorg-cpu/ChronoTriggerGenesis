"""Tudo que o mapa-mundi do jogo precisa -> JOGO/out/mundo/*.bin, JOGO/src/mundo_dados.s e .h, JOGO/src/mundo_rom.s (saem da ROM do jogo: nao publicar)
uso: python mundo_jogo.py [pasta do jogo]"""
import pickle, os,sys
JG=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else os.path.dirname(__file__)+"/../../jogo_mundo").replace("\\","/"); os.makedirs(JG+"/out/mundo",exist_ok=True)
import mundo_dados as MD_; from mundo_img import *; import re,mundo_img,sprites9 as SP; from cores import CLARO,SOMBRA,lab; from cores8 import tinge1; from pathlib import Path; import itertools
MD_.D=Path(JG)/"out/mundo"; S=[]; H=[]; NOVO="banco_fisico" in (Path(JG)/"src/bancos.c").read_text("utf8"); BC,BI,BD=(61,(62,66),60) if NOVO else (9,(6,10),8); uso={}      # so nomes: na ROM o cartucho.py arruma sem buraco
def nevoa_snes():
    """a camada 3 de 600 d.C., o pedaco de 128 x 64 que se repete: da ROM"""
    q=carrega(1)[1]; v=np.frombuffer(bytes(q.vram[:0x10000]),np.uint8); g=q.reg; base=(g[0x09]&0xFC)<<9; mp=np.frombuffer(v[base:base+0x800].tobytes(),"<u2").reshape(32,32)[16:24,:16]; t=q.tiles((g[0x0C]&15)<<12,2)
    c=t[mp&0x3FF]; c=np.where((mp&0x4000)[...,None,None]>0,c[...,::-1],c); c=np.where((mp&0x8000)[...,None,None]>0,c[...,::-1,:],c); return c.transpose(0,2,1,3).reshape(64,128)
def paginas(b):
    """pedacos de 16 bytes sem repetir, com o indice na frente (PAG8 e PAG16 em mundo_motor.h)"""
    b=b+bytes(-len(b)%16); n=len(b)//16; onde={}; d=bytearray(); ix=[]
    for i in range(n):
        q=b[i*16:i*16+16]
        if q not in onde: onde[q]=2*n+len(d); d+=q
        ix.append(onde[q])
    assert 2*n+len(d)<65536; return be(ix)+bytes(d)
def dado(nome,b,banco,tipo="u8"):
    b=bytes(b); b=paginas(b) if re.fullmatch(r"m\d_(camadas|zonas|onde)|i\d_onde",nome) else b; b+=b"\0"*(len(b)&1); (Path(JG)/f"out/mundo/{nome}.bin").write_bytes(b); S.append(f'.section .banco{banco},"a"\n.align 2\n.globl {nome}\n{nome}: .incbin "out/mundo/{nome}.bin"'); H.append(f"extern const {tipo} {nome}[];"); uso[banco]=uso.get(banco,0)+len(b); return nome
def apertado(b):                                                             # pedacos de 14 KB no formato ZX0 (src/abre.s): onde cada um comeca, e os pedacos
    from aperta import aperta; z=aperta(b,14336); o=[2*len(z)]
    for x in z: o.append(o[-1]+len(x))
    return be(o[:-1])+b"".join(z)
def regras():
    MD_.peca.clear(); tab=MD_.comuns(); M=[]
    for n in range(8):
        m=Mundo(n); T={c:v for c,v in trocas(n,m).items() if c[0]<96 and c[1]<64}; r=MD_.regras(n,m,T); k=r["k"]
        M.append("{%s, %s, %s, %s, %s, (const u16 *)%s, %s, %d, %d, %d, {%d, %d, %d, %d}, %d, %s, (const u16 *)%s}"%(r["roteiro"],r["listas"],r["camadas"],r["chao"],r["zonas"],r["pal"],r["ciclo"],r["n_cores"],r["n_ciclo"],len(m.roteiro),*k,r["vagas"],r["onde"],r["lugar"]))
    H.append("#define N_OBJ_PACOTES %d\nstatic const u16 obj_pacote[] = {%s};     // em tiles"%(len(tab),",".join(str(a//32) for a,_ in tab)))
    H.append("typedef struct {const u8 *roteiro, *listas, *camadas, *chao, *zonas; const u16 *cores; const u8 *ciclo; u16 n_cores, n_ciclo, n_roteiro; u8 n_lista[4]; u16 n_vagas; const u8 *onde; const u16 *lugar;} MundoMapa;")
    for nome,t in MD_.peca:
        b=(MD_.D/(nome+".bin")).read_bytes()
        if nome=="obj_pacotes":                                              # cada desenho uma vez so: obj_lugar diz onde esta o de cada lugar do pacote
            b=quatro(planar(b)); nome="obj_tiles"; onde={}; lug=[onde.setdefault(b[i:i+32],len(onde)) for i in range(0,len(b),32)]; dado("obj_lugar",be(lug),BC,"u16"); b=b"".join(onde)
        if nome=="nomes_tab": continue
        dado(nome,b,BC)
    return M
def planar(b):
    b=np.frombuffer(b,np.uint8).reshape(-1,32); o=np.zeros((len(b),8,8),np.uint8)
    for k in range(4): o|=(((b[:,[2*y+(k&1)+(k>>1)*16 for y in range(8)]][:,:,None]>>np.arange(7,-1,-1))&1)<<k).astype(np.uint8)
    return o
w9=lambda i: palavra(int(i))
def agua_mapa(n,cs,r):
    """as cores das aguas que giram, escolhidas em conjunto (agua.py): (as 45 vagas, cada uma ja com a cor do comeco; [(vaga, cor do SNES, cor do Mega)])"""
    from agua import tabela; from mundo_rom import Mundo, descomprime, ponteiro; from mundo_dados import PAL; L=tabela(n,r,cs); T={x[:2]:x[2] for x in L}; c=np.frombuffer(bytes(descomprime(ponteiro(PAL,Mundo(n).ficha[10]))),"<u2")
    return [(a,m,T.get((i,int(c[a])&0x7FFF),v)) for i,(a,m,v) in enumerate(cs)],L
def cores_mapa(r):
    d=r["d"]; o=r["o"]; T=d["tiles"]; U=np.zeros((3,15,256))
    for k in range(len(T)):
        p,s=d["qual"][k],d["sombra"][k]; c=np.bincount(T[k].ravel(),minlength=128); np.add.at(U,(p,d["q"][p,s],np.arange(128)+128*s),c)
    if 'nevoa' in d:      # vaga que o acerto quer parada segue uma cor parada; seguindo a agua, o contorno dos lagos escurecia com as ondas
        E=d["E"]; mexe=np.ptp(E,0).max(1)>.4; mexe[36:48]=True; mexe=np.tile(mexe,2); M=np.tile(E.mean(0),(2,1)); V=U*~mexe
        for p in range(3):
            for j in range(14):
                if d["seg"][p][j]<0 and U[p,j].sum():
                    if not V[p,j].sum(): g=int(U[p,j].argmax()); V[p,j,int(np.where(mexe,1e9,((M-M[g])**2).sum(1)+1e3*((np.arange(256)>>7)!=(g>>7))).argmin())]=1
                    U[p,j]=V[p,j]
    L=[]
    for p in range(3):
        for i in range(15):
            j=o[p][i]; sg=int(d["seg"][p][j]); g=sg if sg>=0 else int(d['nevoa_cor'][p]) if 'nevoa' in d and j==14 else int(d['cor'][p][j]) if 'cor' in d else int(U[p,j].argmax()); L.append((g&127,(g>>7)|(2 if sg>=0 else 0),w9(d["md"][0][sg] if sg>=0 else d["fix"][p][j])))
    return L
def linhas(r,claro):                                                         # as 45 cores do terreno como aparecem
    d=r["d"]; o=r["o"]; return [[(CLARO if claro else SOMBRA)[d["md"][0][d["seg"][p][o[p][i]]] if d["seg"][p][o[p][i]]>=0 else d["fix"][p][o[p][i]]] for i in range(15)] for p in range(3)]
def camada3(n,r):
    """nuvens (0), poeira (2) e nevasca (4): plano A, prioridade 0; so aparece onde o terreno esta na sombra. No mapa 0 o sprite de realce passa por cima e a mostra na luz normal"""
    q=r["q"]; v=np.frombuffer(bytes(q.vram[:0x10000]),np.uint8); g=q.reg; base=(g[0x09]&0xFC)<<9; mp=np.frombuffer(v[base:base+0x1000].tobytes(),"<u2").reshape(2,32,32); mp=np.hstack([mp[0],mp[1]]); t=q.tiles((g[0x0C]&15)<<12,2); C=np.asarray(q.rgb)[:,:]
    c=t[np.minimum(mp&0x3FF,len(t)-1)]; c=np.where((mp&0x4000)[...,None,None]>0,c[...,::-1],c); c=np.where((mp&0x8000)[...,None,None]>0,c[...,::-1,:],c); I=np.where(c>0,c+((mp>>10&7)*4)[...,None,None],0)
    mar=np.array({0:[24,33,64],1:[24,37,62],2:None,4:[33,43,57]}[n]) if n!=2 else None; L=linhas(r,n==0); u=[int(x) for x in np.unique(I) if x]; melhor=None
    if n==0:
        J=np.zeros_like(I)
        for x in u: a=(C[x]/31*255+mar)/2; J[I==x]=3 if a.mean()>118 else 4
        melhor=(0,3,{x:0 for x in u})
    for p in range(3 if n else 0):
        X=lab(np.stack(L[p])); e=0; tr={}
        for x in u: a=C[x].astype(float)/31*255; a=a if mar is None else a+mar if n==1 else (a+mar)/2; D=((X-lab(a/255))**2).sum(-1); tr[x]=int(D.argmin())+1; e+=D.min()*(I==x).sum()
        if melhor is None or e<melhor[0]: melhor=(e,p,tr)
    e,p,tr=melhor; print("  camada 3: linha",p,"erro %.1f"%((e/max(1,(I>0).sum()))**.5),{x:(C[x]/31*255).astype(int).tolist() for x in u})
    if n:
        J=np.zeros_like(I)
        for x in u: J[I==x]=tr[x]
    b=Banco(); W=np.array([[b.poe(J[y,x]) for x in range(64)] for y in range(32)]); pe=[]; tb=Banco(False); ops=[]
    if n==0:                                                                 # os sprites de realce: cada nuvem em pedacos de ate 32 x 32
        im=(J>0).transpose(0,2,1,3).reshape(256,512); ce=im.reshape(32,8,64,8).any((1,3)); vis=np.zeros_like(ce); tt=[]
        for y in range(32):
            for x in range(64):
                if ce[y,x] and not vis[y,x]:
                    P=[(y,x)]; vis[y,x]=1; G=[]
                    while P:
                        a,b_=P.pop(); G.append((a,b_))
                        for da in (-1,0,1):
                            for db in (-1,0,1):
                                i,j=(a+da)%32,(b_+db)%64
                                if ce[i,j] and not vis[i,j]: vis[i,j]=1; P.append((i,j))
                    gy=np.array([a if abs(a-y)<16 else a-32 if a>y else a+32 for a,_ in G]); gx=np.array([c if abs(c-x)<32 else c-64 if c>x else c+64 for _,c in G])
                    for a in range(gy.min(),gy.max()+1,4):
                        x0=gx.min()
                        while x0<=gx.max():
                            la=min(4,gx.max()+1-x0); al=min(4,gy.max()+1-a); bl=np.array([[im[(a+i)%32*8:(a+i)%32*8+8,(x0+j)%64*8:(x0+j)%64*8+8] for j in range(la)] for i in range(al)])
                            if bl.any():
                                k=(la,al,bl.tobytes())
                                ex=[o for o in tt if o[0]==k]
                                if ex: t0=ex[0][1]
                                else: t0=len(ops); tt.append((k,t0)); ops+=[bl[i,j]*14 for j in range(la) for i in range(al)]
                                pe.append((int(x0*8)&511,int(a*8)&255,t0,la,al))
                            x0+=la
        print("  nuvens: sprites",len(pe),"tiles",len(ops))
    return p,np.stack(b.t),W,pe,(np.stack(ops) if ops else None)
if __name__=="__main__":
    RM=regras(); IM=[]; hp,hh,HT=SP.herois(); comb=[c for k in (1,2,3) for c in itertools.combinations(range(7),k)]; ix=[255]*128
    for i,c in enumerate(comb): ix[sum(1<<a for a in c)]=i
    dado("pal3_qual",bytes(ix),BC); dado("peso_heroi",np.stack([np.concatenate([[0],h[1:8]*255//max(1,h[1:8].max()),np.zeros(8,int)]) for h in hh]).astype(np.uint8).tobytes(),BC)
    sn=np.round(127*np.sin(np.arange(256)*2*np.pi/256)).astype(int)>>1; dado("nevoa_onda",(sn&255).astype(np.uint8).tobytes(),BC,"s8")      # C2:7652: a nevoa de 600 ondula, 64 linhas por volta
    nb=np.packbits(nevoa_snes()>0,axis=1); dado("nevoa_fio",b"".join(np.packbits(np.roll(nevoa_snes()>0,-f,1),axis=1).tobytes() for f in range(8)),BC); dado("nevoa_8",b"".join(bytes([(14*(b>>7&1))<<4|14*(b>>6&1),(14*(b>>5&1))<<4|14*(b>>4&1),(14*(b>>3&1))<<4|14*(b>>2&1),(14*(b>>1&1))<<4|14*(b&1)]) for b in range(256)),BC,"u32")      # os fios da nevoa nos 8 encaixes, e 8 pontos -> 8 cores 14
    for n in range(8):
        r=mapa(n); r["q"]=carrega(n)[1]; P=f"i{n}_"; tam=len(r["tiles"])*32+len(r["cobre"])*32+r["blocos"].size*2+12288; b=min(BI,key=lambda k:uso.get(k,0)); print("mapa",n,"banco",b,"tiles",len(r["tiles"]),"bytes",tam)
        ti=dado(P+"tiles",apertado(quatro(r["tiles"])),b); co=dado(P+"cobre",quatro(r["cobre"]),b,"u32"); bl=dado(P+"blocos",be(r["blocos"]),b,"u16"); g=dado(P+"onde",be(r["G"]),b,"u16"); k=r["pares"]
        assert all(x>>9<256 and (x>>8&1)==1 for x,_ in k),"par"; kk=sorted(((x>>9)<<8|x&255,y) for x,y in k); pa=dado(P+"pares",be([x for x,_ in kk])+be([y for _,y in kk]),b,"u16") if kk else "NULL"
        cs,agua=agua_mapa(n,cores_mapa(r),r); c1=dado(P+"cores",b"".join(bytes([a,m])+be([v]) for a,m,v in cs)+be([v for x in agua+[(0xFFFF,0,0)] for v in x]),b)      # as 45 vagas e, atras delas, as cores das aguas (agua.py)
        pal=SP.vram_obj(n)[1]; Hh=np.load(AQ+"/dados/medidas.npz")[f"p{n}"].astype(int); ps=dado(P+"pesos",np.stack([h*255//max(1,h.max()) for h in Hh]).astype(np.uint8).tobytes(),b)      # quanto cada cor dos sprites aparece: medido no SNES
        SP.FIXAS[:]=[4+8*4+64*5,3+8*3+64*4] if n==0 else []; dd=dict(r["d"]); T3=[]
        for c in comb: T3+=[w9(x) for x in SP.pal3(n,c,dd,SP.classes(n,c,Hh,pal,hp,hh))[0]]
        p3=dado(P+"pal3",be(T3),b,"u16"); e=[0,"NULL",0,"NULL","NULL",0,"NULL",0]
        if n==1: H.append("#define NEVOA_FUNDO 0x%03X      // a cor da nevoa sobre o mar fundo de 600 d.C. (mundo_img.nevoa_funda)"%w9(r["d"]["fundo"])); e=[0,"NULL",256,dado(P+"nevoa",be(r["nevoa"]),b,"u16"),"NULL",0,"NULL",0]; assert len(r['tiles'])<=1244,'600: a nevoa nao cabe'
        if n in (0,2,4):
            p,t3,W,pe,op=camada3(n,r); e=[p,dado(P+"c3tiles",quatro(t3),b,"u32"),len(t3),dado(P+"c3mapa",be(W),b,"u16")]
            e+=[f"(const Nuvem9 *)"+dado(P+"nuvem",b"".join(be([x,y,t]) + bytes([l,a]) for x,y,t,l,a in pe),b),len(pe),dado(P+"realce",quatro(op),b,"u32"),len(op)] if pe else ["NULL",0,"NULL",0]
        pr=dado(P+"prontas",np.load(AQ+"/dados/prontas.npz")[f"p{n}"].tobytes(),b,"u16")      # as contas de cor dos personagens, ja feitas: sem elas o jogo as faz na hora, e perde 38 quadros
        IM.append("{%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %d, %d, %d, %d, %d, %d, %d, %d, %s}"%(ti,co,bl,g,pa,"(const Cor9 *)"+c1,ps,p3,e[1],e[3],e[4]+", "+e[6],len(r["tiles"]),len(r["cobre"]),len(kk),r["blocos"].shape[1],e[2],e[5],e[7],BI.index(b)<<4|e[0],pr))
    H.append("typedef struct {u8 cor, modo; u16 md;} Cor9;              // modo: 1 = aparece na sombra, 2 = o SNES a anima\ntypedef struct {u16 x, y, tile; u8 larg, alt;} Nuvem9;")
    H.append("typedef struct {const u8 *tiles; const u32 *cobre; const u16 *blocos, *onde, *pares; const Cor9 *cores; const u8 *pesos; const u16 *pal3; const u32 *c3_tiles; const u16 *c3_mapa; const Nuvem9 *nuvem; const u32 *realce; u16 n_tiles, n_cobre, n_pares, passo, n_c3, n_nuvem, n_realce; u8 banco; const u16 *prontas;} MundoImg;      // banco: qual dos 2 bancos de imagem << 4 | linha de cores da camada 3")
    import nave4; nt,nw=nave4.pronta(); assert len(nt)<=48,"nave4"; dado("nave4_tiles",quatro(np.array(nt)),BC,"u32"); dado("nave4_mapa",be(nw),BC,"u16"); H.append("#define NAVE4_TILES %d"%len(nt))
    import mapao_cores as MC; tb=[MC.pronto(n) for n in range(8)]; dado("mapao_tab",be(np.stack([t[0] for t in tb])),BC,"u16"); dado("mapao_cores",be([c for t in tb for c in t[1]]),BC,"u16")
    gr,mt,mp=MC.enfeites(); dado("mapao_degrau",quatro(gr),BC,"u32"); dado("mapao_marca",quatro(mt),BC,"u32"); dado("mapao_pal",be(mp),BC,"u16"); dado("mapao_kh",b"".join(bytes([(k>>4)*17]*4) for k in range(256)),BC,"u32"); dado("mapao_kl",b"".join(bytes([(k&15)*17]*4) for k in range(256)),BC,"u32")
    import dial_dados as DD; pass         # as ondas e o mostrador: src/relogio.s (modo7/jogo/integra_m7.py)
    dado("dial_seno",np.round(256*np.sin(np.arange(1024)*np.pi/512)).astype(">i2").tobytes(),BD,"s16"); dado("dial_cores",DD.COR,BD); dado("dial_nivel",be([DD.lv(k)*2 for k in range(32)]+[(1 if k==3 else DD.lv(k))*2 for k in range(32)]),BD,"u16")
    import persp_dados as PD; pt,pm=PD.textura(); dado("persp_mapa",pt.tobytes(),BD); pc,pq=PD.ceu([min(31,9+y//7)*8+(min(31,9+y//7)>>2) for y in range(224)]); dado("persp_ceu",quatro(pc),BD,"u32")
    lv_=lambda c:MC.md_de(c); dado("persp_cores",be([0]+pm+[0]+pq+[0]*7+[0]+[lv_(c) for c in PD.SPR]+[0]*3),BD,"u16"); dado("persp_passos",bytes(list(__import__("runpy").run_path(JG+"/ferramentas/tabelas_rom.py")["tab"](0xC6EB23,24))+[0xFF]*8),BD)
    us_,on_,tn_=DD.nomes(); dado("dial_nomes",quatro(tn_),BD,"u32"); dado("dial_nome_de",on_.tobytes(),BD); rx,ry,tr_,rl,ra,rq=DD.relogio(); dado("dial_relogio",quatro(tr_),BD,"u32")
    H.append(f"#define RELOGIO_X {rx}\n#define RELOGIO_Y {ry}\n#define RELOGIO_L {rl}\n#define RELOGIO_A {ra}\n#define RELOGIO_Q 0x{rq:X}\n#define N_NOMES {len(us_)}\n#define DIAL_BANCO {BD}")
    from mundo_nomes import ORD; from rom import fala; HER=["CRO","MAR","LUC","ROB","FRO","AYL","MAG","SIL"]; tn=b""; on=[]
    for k in range(112):
        on.append(len(tn)); tn+=bytes([0xE0+HER.index(x) if x in HER else ORD.index(x) for x in re.findall(r"(?<=<)[A-Z]{3}(?=>)|[^<>]",re.sub(r"<(?!(?:%s)>)[A-Z0-9_]+>"%"|".join(HER),"",fala(0x6F400,k)))]+[255])
    dado("mundo_nomes_txt",tn,BC); H.append("static const u16 mundo_nome_de[112] = {"+",".join(map(str,on))+"};"); H.append("static const u8 mapa_ficha[8][4] = {"+",".join("{%d,%d,%d,%d}"%tuple(Mundo(n).ficha[12:16]) for n in range(8))+"};")
    h="// gerado por mundo_jogo.py a partir da ROM do jogo: nao publicar\n#ifndef MUNDO_DADOS_H\n#define MUNDO_DADOS_H\n"+"\n".join(H)+f"\n#define MUNDO_BANCO {BC}\n#define IMAGEM_BANCO(i) ((i)->banco >> 4 ? {BI[1]} : {BI[0]})\n// .banco{BC} .banco{BI[0]} .banco{BI[1]} .banco{BD}\n#ifdef MUNDO_TABELAS\nstatic const MundoMapa mapas[8] = {{"+",\n".join(RM)+"};\n#endif\n#ifdef MUNDO_IMAGENS\nstatic const MundoImg imagens[8] = {"+",\n".join(IM)+"};\n#endif\n#endif\n"
    (Path(JG)/"src/mundo_dados.h").write_text(h); (Path(JG)/"src/mundo_dados.s").write_text("\n".join(S)+"\n"); print("bytes por banco",uso)

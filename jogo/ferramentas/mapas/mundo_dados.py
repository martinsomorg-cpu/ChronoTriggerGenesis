"""Dados dos 8 mapas-mundi para o motor traduzido e para o desenho -> banca/dados/*.bin, banca/src/mundo_dados.s e .h (saem da ROM do jogo: nao publicar)
uso: python mundo_dados.py [so_regras]"""
from base8 import *
from rom import ROM,u16,ponteiro,descomprime
from pathlib import Path
B=Path(os.environ.get("BANCA",AQ+"/banca")); D=B/"dados"; "BANCA" in os.environ or D.mkdir(exist_ok=True)
MONT12,PAL,GRAF,OBJ,MONT3=0x06FF00,0x06FEA0,0x06FE20,0x06FDF0,0x06FF40
be=lambda v: np.asarray(v).astype(">u2").tobytes()
peca=[]                                                      # (nome, arquivo)
def poe(nome,b,par=True):
    b=bytes(b); b+=b"\0"*(len(b)&1); f=D/(nome+".bin")
    if not f.exists() or f.read_bytes()!=b: f.write_bytes(b)
    peca.append((nome,len(b))); return nome
def listas(b):
    i=1; A=b[1:1+7*b[0]]; i+=7*b[0]; nb=b[i]; Bb=b[i+1:i+1+3*nb]; i+=1+3*nb; nc=b[i]; Cc=b[i+1:i+1+3*nc]; i+=1+3*nc; nd=b[i]; Dd=b[i+1:i+1+2*nd]; return (b[0],nb,nc,nd),A,Bb,Cc,Dd
def regras(n,m,T):
    """o que o motor le: listas, roteiro, colisao, regioes de som, as duas camadas"""
    k,A,Bb,Cc,Dd=listas(m.bruto); assert len(A)<=562 and len(Cc)<=126 and len(Bb)<=62 and len(Dd)<=1056-752,(n,k)
    vago={c:i for i,c in enumerate(sorted(T))}; c1,c2=(m.camada[0]&255).astype(np.uint8).copy(),(m.camada[1]&255).astype(np.uint8).copy()
    cam=np.stack([c1,c2]); muda=np.zeros(64*96,np.uint8); assert len(T)<256
    for c,i in vago.items(): muda[c[1]*96+c[0]]=i+1
    d=lambda t,i: descomprime(ponteiro(t,i)); p=d(0x06FF80,m.ficha[18]); z=d(0x06FFA0,m.ficha[19]); pal=bytes(d(PAL,m.ficha[10])); cic=bytes(d(PAL,m.ficha[11])) if m.ficha[11]<128 else b"\0\0"
    return dict(k=k,n_cores=len(pal),n_ciclo=len(cic),listas=poe(f"m{n}_listas",A+Bb+Cc+Dd),roteiro=poe(f"m{n}_roteiro",m.roteiro),camadas=poe(f"m{n}_camadas",cam.tobytes()),chao=poe(f"m{n}_chao",p[:512]),zonas=poe(f"m{n}_zonas",z),pal=poe(f"m{n}_cores",be(np.frombuffer(pal,"<u2"))),ciclo=poe(f"m{n}_ciclo",cic),vagas=len(T),onde=poe(f"m{n}_onde",muda.tobytes()) if T else "NULL",lugar=poe(f"m{n}_lugar",be([c[1]*96+c[0] for c in vago])) if T else "NULL")
def comuns():
    poe("c3_animas",ROM[0x03E000:0x040000]); poe("c2_roteiros",ROM[0x022E00:0x027600])
    tab=[]; o=b""
    for k in range(13+1):
        try: x=bytes(descomprime(ponteiro(OBJ,k)))
        except Exception: break
        tab.append((len(o),len(x))); o+=x
    tab.append((len(o),320)); R_=ROM[0x027C28:0x027C48]; x=bytearray(320); x[256:]=b"\xff"*64; y_=0        # C2:7BD8: os oito desenhos em pente e os dois cheios com que a cena de Lavos esconde o corpo
    for b_ in R_:
        x[y_]=b_; x[y_+32]=b_; y_+=2
        if y_%16==0: y_+=48
    o+=bytes(x)
    poe("obj_pacotes",o)
    poe("cores_grupo",descomprime(ponteiro(PAL,0))); poe("cores_nave",descomprime(ponteiro(PAL,3))); poe("cores_c600",descomprime(ponteiro(PAL,18))); poe("cores_c6",ROM[0x06F5E0:0x06F640]); poe("cores_pac1",descomprime(ponteiro(PAL,1))); poe("cores_pac2",descomprime(ponteiro(PAL,2))); print("grupo",peca[-4:])
    if B.name=="banca":                                      # so a prova: letras e largura de cada nome de lugar (no jogo quem escreve e fala.c)
        from rom import fala; from mundo_nomes import letras
        poe("nomes_tab",b"".join(bytes(letras(k)) for k in range(112)))
    return tab
def tudo():
    L=['.section .rodata','.align 2']; H=["// gerado por mundo_dados.py a partir da ROM do jogo: nao publicar","#ifndef MUNDO_DADOS_H","#define MUNDO_DADOS_H"]; M=[]
    tab=comuns(); H.append("#define N_OBJ_PACOTES %d"%len(tab)); H.append("static const u32 obj_pacote[] = {"+",".join(str(a) for a,_ in tab)+"};")
    for n in range(8):
        m=Mundo(n); T=trocas(n,m); T={c:v for c,v in T.items() if c[0]<96 and c[1]<64}; r=regras(n,m,T); k=r["k"]
        M.append("{%s, %s, %s, %s, %s, %s, %s, %d, %d, %d, {%d, %d, %d, %d}, %d, %s, %s}"%(r["roteiro"],r["listas"],r["camadas"],r["chao"],r["zonas"],"(const u16 *)"+r["pal"],r["ciclo"],r["n_cores"],r["n_ciclo"],len(m.roteiro),*k,r["vagas"],r["onde"],"(const u16 *)"+r["lugar"]))
    H.append("typedef struct {const u8 *roteiro, *listas, *camadas, *chao, *zonas; const u16 *cores; const u8 *ciclo; u16 n_cores, n_ciclo, n_roteiro; u8 n_lista[4]; u16 n_vagas; const u8 *onde; const u16 *lugar;} MundoMapa;")
    for nome,t in peca: L.append(f".globl {nome}\n.align 2\n{nome}: .incbin \"dados/{nome}.bin\""); H.append(f"extern const u8 {nome}[{t}];")
    H.append("static const MundoMapa mapas[8] = {"+",\n".join(M)+"};\n#endif"); (B/"src/mundo_dados.s").write_text("\n".join(L)+"\n"); (B/"src/mundo_dados.h").write_text("\n".join(H)+"\n")
    print("bytes",sum(t for _,t in peca),{a:t for a,t in peca if t>9000}, "vagas",[M[i].split(", ")[-3] for i in range(8)])
if __name__=="__main__": tudo()

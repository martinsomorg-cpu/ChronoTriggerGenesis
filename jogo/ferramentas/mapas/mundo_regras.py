"""O motor do mapa-mundi tirado da ROM: o codigo do original (tarefas, roteiro, herois, seguidores, Epoch, Dactyl, gatilhos, cores: C2:0471 a 7DE3 e C6:E000 a F000) vira linguagem do 68000.
Quem traduz e traduz_regras.py; aqui ficam as entradas, os cortes (o que fala com o video, o som e o carregamento) e a memoria. O que desenha e src/mundo.c.
O arquivo gerado e codigo do jogo: nunca vai para o GitHub.
uso: python mundo_regras.py [so_traduz]"""
import json, os, re, subprocess, sys
from pathlib import Path
JOGO = Path(str(__import__('pathlib').Path(__file__).resolve().parents[2])); AQ = Path(__file__).resolve().parent; OUT = Path(os.environ.get("OUT_REGRAS", AQ / "out/regras")); ROM = (JOGO / "dados_privados/rom.sfc").read_bytes()
W = lambda a: ROM[a & 0x3FFFFF] | ROM[(a & 0x3FFFFF) + 1] << 8
REF = JOGO.parent / "reference"

CORTES = json.loads((AQ / "cortes.json").read_text()) if (AQ / "cortes.json").exists() else {}
CORTES = {int(k, 16): v for k, v in CORTES.items()}
RAIZES = json.loads((AQ / "raizes.json").read_text())           # {endereco: nome}

def chronoret():        # daqui so saem numeros: onde comeca cada rotina e o tamanho das tabelas de saltos
    f = AQ / "mundo_regras.json"
    if f.exists(): return tuple(json.loads(f.read_text()))
    ini, tab = [], {}
    for bk in (0xC2, 0xC6):
        s = (REF / f"bank{bk:02X}/bank{bk:02X}.asm").read_text("utf8"); onde = {m[2]: int(m[1], 16) for m in re.finditer(r"^; \$" + f"{bk:02X}" + r":([0-9A-F]{4}) — (\w+)", s, re.M)}
        ini += [bk << 16 | a for a in onde.values()]
        for n in set(re.findall(r"^\s+J(?:SR|MP)(?:\.w)? \((\w+),X\)", s, re.M)):
            m = re.search(rf"^{n}:.*?\n((?:\s*(?:;.*)?\n|\s+dw .*\n)+)", s, re.M)
            if m and n in onde: tab[f"{bk << 16 | onde[n]:06X}"] = sum(len(l.split(";")[0].split("dw", 1)[1].split(",")) for l in m[1].splitlines() if re.match(r"\s+dw ", l))
    r = sorted(a & 0x3FFFFF for a in ini), tab; f.write_text(json.dumps(r)); return r

def tradutor():         # a mesma ferramenta do menu e das lutas; aqui o codigo comeca com o banco de dados em 0
    s = (JOGO / "ferramentas/traduz_regras.py").read_text("utf8"); a = "ent={r:0x7E for r in raizes}"; assert s.count(a) == 1
    s = s.replace(a, "ent={r:0 for r in raizes}"); c = "T=[t if bom(t,m,x) else None for t in tab(b,v)]"; assert s.count(c) == 1; s = s.replace(c, "T=[t if t&0xFFFF and bom(t,m,x) else None for t in tab(b,v)]")      # 0000 na tabela = estado que nao existe
    b = 'elif nm in("BRA","BRL") or op in(0x4C,0x5C): s.append(GO(suc[0]))'; assert s.count(b) == 1
    def troca(s, a, b): assert s.count(a) == 1, a; return s.replace(a, b)          # um corte pode voltar com outro tamanho de registrador: nome@MX
    s = troca(s, "CORTA={}", "CORTA={}; VOLTAM={}\ndef SAI(t,m,x): return VOLTAM.get(t,(m,x))")
    s = troca(s, "if t in CORTA: p.append(((nx,m,x),st)); continue", "if t in CORTA: p.append(((nx,)+SAI(t,m,x),st)); continue")
    s = troca(s, "in CORTA: rets.add((m,x)); continue\n        if op==0x4C: p", "in CORTA: rets.add(SAI(pc&0xFF0000|v,m,x)); continue\n        if op==0x4C: p")
    s = troca(s, 'op,suc,None,nx]; rets.add((m,x)); continue', 'op,suc,None,nx]; rets.add(SAI(b<<16|v,m,x)); continue')
    s = troca(s, 'if op==0x20 else v],op,suc,None,nx]; go(nx); continue', 'if op==0x20 else v],op,suc,None,nx]; m2,x2=SAI(b<<16|v if op==0x20 else v,m,x); go(nx); continue')
    s = troca(s, 'if "=" in a]: CORTA[int(a.split("=")[0],16)]=a.split("=")[1]', 'if "=" in a]:\n        e_,n_=a.split("="); CORTA[int(e_,16)]=n_.split("@")[0]\n        if "@" in n_: VOLTAM[int(e_,16)]=(int(n_[-2]),int(n_[-1]))')
    f = OUT / "traduz.py"; f.write_text(s.replace(b, 'elif nm in("BRA","BRL") or op in(0x4C,0x5C): s.append(GO(suc[0]) if suc else "RUIM(0x%X);return;"%pc)'), "utf8"); return f

def traduz():
    OUT.mkdir(exist_ok=True, parents=True); ini, tab = chronoret()
    (OUT / "exec.json").write_text(json.dumps(sorted(set(ini) | {int(a, 16) & 0x3FFFFF for a in RAIZES})))
    a = [f"{e:06X}={n}" for e, n in CORTES.items()] + [f"{int(e, 16):06X}:10" for e in RAIZES if int(e, 16) not in CORTES]
    r = subprocess.run([sys.executable, str(tradutor()), str(OUT / "mundo"), *a], capture_output=True, text=True, cwd=JOGO,
                       env=dict(os.environ, EXEC=str(OUT / "exec.json"), MENU=json.dumps(dict(tabelas=tab, dps=[], saltos={})), LISTA=str(OUT / "lista.txt"), ERROS="400"))
    if r.returncode or r.stderr: sys.exit("mundo: " + r.stderr[-1500:])
    (OUT / "log.txt").write_text(r.stdout); print(r.stdout[:200]); print(r.stdout[r.stdout.find("nao resolvido"):][:6000])


# ------------------------------------------------------------------ a memoria: tudo abaixo de 2000 mora em 7,5 KB seguidos, de tras para a frente (assim uma palavra do SNES e uma palavra do 68000)
CABECA = r"""// gerado por mundo_regras.py a partir da ROM do jogo: nao publicar
#include <genesis.h>
#include "mundo_motor.h"
register u8 *M __asm__("a5");
typedef u16 __attribute__((may_alias)) pm16;
#define SEC MR_CODIGO
#define SED MR_DADOS
static u16 gA, gX, gY; static u8 gC, gZ, gAL, gAH; static u16 gN, gV;
static u16 mulA, mulR; static u32 dvA; static u16 dvQ;
#define BX(a) (M[-(s16)(a)])
#ifdef MR_PROVA
static void SEC wxp_(u16 a, u16 v) { if (a & 1 || a >= 0x1E04) mr_erro(0xB0000000 | a); BX(a) = v; BX(a + 1) = v >> 8; }
#define WXP(a, v) wxp_(a, v)
#else
#define WXP(a, v) (*(pm16 *)(M - (s16)(a) - 1) = (v))
#endif
#ifdef MR_PROVA
static u16 SEC wx_(u16 a) { if (a & 1 || a >= 0x1E04) mr_erro(0xE0000000 | a); return BX(a) | BX(a + 1) << 8; }
#define WX_(a) wx_(a)
#else
#define WX_(a) (*(pm16 *)(M - (s16)(a) - 1))
#endif
#define LISTA(a) ((a) >= 0x7E00 && (a) < 0x8180 ? (a) - 0x7E00 + MR_LISTA_A : (a) >= 0x8180 && (a) < 0x8300 ? (a) - 0x8180 + MR_LISTA_C : (a) >= 0x8300 && (a) < 0x8480 ? (a) - 0x8300 + MR_LISTA_B : (a) - 0x8480 + MR_LISTA_D)
#define PB(a) (*((a) >= 0x10000 ? mem + ((a) & 0x1FF) : (a) < 0x2000 ? &BX(a) : (a) >= 0x2980 && (a) < 0x2983 ? mr_grupo + (a) - 0x2980 : (a) == 0x29AE ? &mr_config1e : (a) == 0x8604 ? &mr_nome_pecas : &mr_fora))
#define RB(a) PB(a)
#define WB(a, v) (PB(a) = (v))
#define RW(a) ((a) < 0x2000 ? ((a) & 1) ? (u16)(BX((a) + 1) << 8 | BX(a)) : *(pm16 *)(M - (s16)(a) - 1) : (a) == 0xA916 ? mr_a916 : (u16)(RB((a) + 1) << 8 | RB(a)))
#define WW(a, v) do { const u16 v_ = (v); if ((a) == 0xA916) mr_a916 = v_; else if ((a) & 1) { BX(a) = v_; BX((a) + 1) = v_ >> 8; } else *(pm16 *)(M - (s16)(a) - 1) = v_; } while (0)
#define RBL(k, i) BX((u16)((k) + (i)))
#define WBL(k, i, v) (BX((u16)((k) + (i))) = (v))
#define TAR_(k) ((k) && (k) < 0x40)                   // campo de tarefa: o indice e multiplo de 64, a paridade e a do campo; o resto se ve na hora (palavra em endereco impar trava o 68000)
static u16 NO_INLINE rwl_(u16 a) { return (a & 1) ? (u16)(BX(a + 1) << 8 | BX(a)) : WX_(a); }
static void NO_INLINE wwl_(u16 a, u16 v) { if (a & 1) { BX(a) = v; BX(a + 1) = v >> 8; } else WXP(a, v); }
#define RWL(k, i) (!TAR_(k) ? rwl_((u16)((k) + (i))) : ((k) & 1) ? (u16)(RBL((k) + 1, i) << 8 | RBL(k, i)) : WX_((u16)((k) + (i))))
#define WWL(k, i, v) do { const u16 v_ = (v), i_ = (i); if (!TAR_(k)) wwl_((u16)((k) + i_), v_); else if ((k) & 1) { RBL(k, i_) = v_; RBL((k) + 1, i_) = v_ >> 8; } else WXP((u16)((k) + i_), v_); } while (0)
#define PBX(a, i) (*((a) < 0x2000 ? &RBL(a, i) : (a) >= 0x2980 && (a) < 0x2983 ? mr_grupo + (a) - 0x2980 + (i) : &BX(LISTA(a) + (i))))
#define RBX(a, i) PBX(a, i)
#define WBX(a, i, v) (PBX(a, i) = (v))
#define RWX(a, i) ((a) < 0x2000 ? RWL(a, i) : (u16)(PBX((a) + 1, i) << 8 | PBX(a, i)))
#define WWX(a, i, v) WWL(a, i, v)
#define BSC(y) (mr_roteiro[(u16)(RW(0x58) + (y))])                  // o roteiro que esta rodando
#define WSC(y) (u16)(BSC((y) + 1) << 8 | BSC(y))
static inline u32 pl_(const u8 *p) { return (u32)p[-2] << 16 | p[-1] << 8 | p[0]; }
#define PL(a) (((a) & 1) ? pl_(&BX(a)) : (u32)BX((a) + 2) << 16 | RW(a))
#define RDB(a) mr_le(a)
#define RDW(a) mr_le2(a)
#define WDB(a, v) mr_poe_em(a, v)
#define mulu_(a, b) ({ u32 r_ = (u16)(a); __asm__ ("mulu.w %1, %0" : "+d" (r_) : "dm" ((u16)(b)) : "cc"); r_; })
static void SEC divide_(u16 q) { if (q) { dvQ = (u16)dvA / q; mulR = (u16)dvA % q; } else { dvQ = 0xFFFF; mulR = dvA; } }
#define IOWB(o, v) do { if ((o) == 0x4202) mulA = (v); else if ((o) == 0x4203) mulR = mulu_(mulA & 255, (v) & 255); else if ((o) == 0x4204) dvA = (dvA & 0xFF00) | (u8)(v); else if ((o) == 0x4205) dvA = (dvA & 255) | (u16)(v) << 8; \
    else if ((o) == 0x4206) divide_((v) & 255); else mr_porta(o, v); } while (0)
#define IOWW(o, v) do { const u16 vv = (v); if ((o) == 0x4204) dvA = vv; else { IOWB(o, vv & 255); IOWB((o) + 1, vv >> 8); } } while (0)
#define IORB(o) ((o) == 0x4216 ? mulR & 255 : (o) == 0x4217 ? mulR >> 8 : (o) == 0x4214 ? dvQ & 255 : (o) == 0x4215 ? dvQ >> 8 : 0)
#define IORW(o) ((o) == 0x4216 ? mulR : (o) == 0x4214 ? dvQ : 0)
static u8 pil[16]; static u8 S; static u8 DBV;
#define PUSHB(v) (pil[S-- & 15] = (v))
#define PULLB() (pil[++S & 15])
#define DBX(v) (DBV = (v))
#define RUIM(p) mr_erro(p)
#define MOVE(s, d, k) do { const u16 k_ = (k); u16 n_ = k_ + 1; while (n_--) { BX(Y) = BX(X); X++; Y++; } } while (0)
#define LOCAIS u16 A, X, Y, AL, AH, w0, w1, w2, w3, w4, w5, w6, w7, w8, w9; (void)A; (void)X; (void)Y; (void)AL; (void)AH
#define GUARDA gA = A; gX = X; gY = Y; gAL = AL; gAH = AH
#define PEGA A = gA; X = gX; Y = gY; AL = gAL; AH = gAH
#define PASSA mr.A = gA; mr.X = gX; mr.Y = gY; mr.AL = gAL; mr.AH = gAH
#define DEVOLVE gA = mr.A; gX = mr.X; gY = mr.Y; gAL = mr.AL; gAH = mr.AH; gC = mr.C; gZ = mr.Z; gN = 0
"""
NATIVOS_SEM_VOLTA = {"mr_nada"}

def corpos(c): return dict(re.findall(r"static void (f_\w+)\(void\)\{(.*?)\n\}", c, re.S))

def gera():
    traduz(); c = (OUT / "mundo.c").read_text(); G = Path(os.environ.get("BANCA", AQ / "banca")); nat = {k: v.split("@")[0] for k, v in CORTES.items()}
    # as bandeiras que ninguem usa, a pilha do SNES e os trechos repetidos (junta_regras.py). As rotinas chamadas pela tabela de enderecos (mr_vai) devolvem o C, o unico que mr_tarefa_ e o roteiro leem; as trocadas por escritas a mao recebem tudo e ficam separadas
    if "-DMR_MEDE" not in os.environ.get("MEDIR", ""):
        sys.path.insert(0, str(JOGO / "ferramentas")); from junta_regras import junta, le, tira_pilha
        fora = {f[0] for f in le(c)[1] if int(f[0][2:8], 16) in nat}; c, r = tira_pilha(c, {f"f_{int(a, 16):06X}_10": "C" for a in RAIZES}, trocadas=fora, passa=True); print("mapa:", r)
        c, r = junta(c, int(os.environ.get("JUNTA", "300")), sozinhas=fora); print("mapa:", r)
    F = corpos(c)
    # comandos do roteiro que falam com o cenario: a tabela de comandos chama direto, entao o corpo inteiro e trocado
    for f, b in F.items():
        a = int(f[2:8], 16)
        if a in nat: c = c.replace(f"static void {f}(void){{{b}\n}}", f"static void {f}(void){{ N_{nat[a]}(); }}")
    if "-DMR_MEDE" in os.environ.get("MEDIR", ""):      # tempo de cada comando do roteiro
        c = re.sub(r"(gC=C; gV=V; gA=A;gX=X;gY=Y; )(switch\(X\)\{case 0:f_C21037_00\(\).*?\})", r"\1{const u32 t_=getSubTick(); const u8 k_=128+(X>>1); \2 mr_gasto[k_]+=getSubTick()-t_; mr_vezes[k_]++;}", c, 1, re.S)
        fs = re.findall(r"static void (f_\w+)\(void\)\{(?=u16)", c); (OUT / "funcoes.json").write_text(json.dumps(fs))
        c = re.sub(r"static void (f_\w+)\(void\)\{(?=u16)", lambda m: f"static void {m[1]}_i(void);\nstatic void {m[1]}(void){{const u32 t_=getSubTick(); {m[1]}_i(); mr_gasto2[{fs.index(m[1])}]+=getSubTick()-t_; mr_vezes2[{fs.index(m[1])}]++;}}\nstatic void {m[1]}_i(void){{", c)
    c = c.replace("static void f_", "static void SEC f_").replace("static void __attribute__((noinline, noclone)) u_", "static void SEC __attribute__((noinline, noclone)) u_"); c = re.sub(r"\b(mr_\w+)\(\);", r"N_\1();", c).replace("N_N_", "N_")
    c = re.sub(r"WB\(0x5A,(\w+)\);", r"WB(0x5A,\1); mr_roteiro = (\1 & 255) == 0x7F ? mr_roteiro_ram : mr_roteiro_c2;", c)
    c = re.sub(r"RBDL\(PL\(0x58\)(\+Y)?\)", lambda m: f"BSC({'Y' if m[1] else 0})", c); c = re.sub(r"RWDL\(PL\(0x58\)(\+Y)?\)", lambda m: f"WSC({'Y' if m[1] else 0})", c)
    c = re.sub(r"\b([RW][BW])DL\(\(u16\)\((0x[0-9A-F]+)\+([^,()]+)\)", r"\1L(\2,\3", c); c = re.sub(r"\b([RW][BW])DL\(\(0x00000UL\|\(u16\)\(RW\(0x4E\)\+Y\)\)", r"\1L(0,RW(0x4E)+Y", c)
    c = c.replace("RBDL(", "RDB(").replace("RWDL(", "RDW(").replace("WBDL(", "WDB(").replace("WWDL(", "WDW_nao(")
    # tabelas fixas da ROM: do endereco ate a proxima rotina conhecida
    tam = {0xC0F300: 0x400, 0xC0FE00: 0x101, 0xC3E000: 0x14C, 0xC6F640: 128}; T = sorted({int(x, 16) for x in re.findall(r"L[BW]X\(0x([0-9A-F]{6})", c)}); ini = sorted(a | 0xC00000 for a in chronoret()[0])
    blocos = []
    for t in T:
        if blocos and t < blocos[-1][1]: continue
        blocos.append((t, t + tam[t] if t in tam else t + 0x100 if t >> 16 == 0xC0 else next(i for i in ini if i > t and i - t > 1)))
    c = re.sub(r"L([BW])X\(0x([0-9A-F]{6}),", lambda m: "T%s(%s," % (m[1], next(f"rt_{i:06X} + {int(m[2], 16) - i}" for i, f in blocos if i <= int(m[2], 16) < f)), c)
    o = [CABECA, "#ifdef MR_MEDE\n#define MEDE_INI const u32 t = getSubTick();\n#define MEDE_FIM { const u8 i = mr_ind; mr_gasto[i] += getSubTick() - t; mr_vezes[i]++; }\n#else\n#define MEDE_INI\n#define MEDE_FIM\n#endif\n#ifdef MR_MEDE\nvu32 mr_gasto[256]; vu16 mr_vezes[256]; vu32 mr_gasto2[256]; vu16 mr_vezes2[256];\n#endif", "#define TB(t, i) ((t)[i])\n#define TW(t, i) (u16)((t)[(i) + 1] << 8 | (t)[i])"]
    o += [f"static const u8 SED rt_{i:06X}[{f - i}] = {{{','.join(map(str, ROM[i & 0x3FFFFF:(i & 0x3FFFFF) + f - i]))}}};" for i, f in blocos]
    usados = sorted(set(nat.values())); o += [f"static void SEC N_{n}(void) {{ " + ("" if n == "mr_nada" else f"PASSA; {n}(); DEVOLVE; ") + "}" for n in usados if n not in ("mr_tarefa", "mr_chama_perto", "mr_chama_longe")]
    o.append("static void SEC mr_vai(u32 a);\n#ifdef MR_MEDE\n vu8 mr_ind;\nstatic void SEC N_mr_tarefa(void) { const u32 t = getSubTick(); mr_vai(0xC20000 | RW(0x50)); { const u8 i = mr_ind; mr_gasto[i] += getSubTick() - t; mr_vezes[i]++; } }\n#else\nstatic void SEC N_mr_tarefa(void) { mr_vai(0xC20000 | RW(0x50)); }\n#endif\nstatic void SEC N_mr_chama_perto(void) { mr_vai(0xC20000 | RW(0x5B)); }\nstatic void SEC N_mr_chama_longe(void) { mr_vai(PL(0x5B)); }")
    o.append(c)
    # endereco -> rotina: tarefas e o que o roteiro chama
    alvo = {int(a, 16): "N_mr_roteiro" if a == "C20F63" else (f"N_{nat[int(a, 16)]}" if int(a, 16) in nat else f"f_{a}_10") for a in RAIZES}; ks = sorted(alvo); n = 1024
    k = next(k for k in range(3, 65536, 2) if len({((a & 0xFFFF) * k & 0xFFFF) >> 6 for a in ks}) == len(ks)); hx = [255] * n
    o.append("static void SEC N_mr_roteiro(void) { if (mr_rapido()) { gC = 0; return; } f_C20F63_10(); }\nvoid SEC mr_tarefa_(void) { S = 15; gX = mr.X; gAL = mr.AL; gAH = mr.AH; if (mr.pc == 0xC20F63) f_C20F63_10(); else { MEDE_INI mr_vai(mr.pc); MEDE_FIM } mr.C = gC; }\nvoid SEC mr_vai_(void) { mr_vai(mr.pc); }\nvoid SEC mr_nasce_(void) { gX = mr.X; f_C2048A_10(); }")
    for i, a in enumerate(ks): hx[((a & 0xFFFF) * k & 0xFFFF) >> 6] = i
    o.append(f"static const u8 SED onde_[{n}] = {{{','.join(map(str, hx))}}};\nstatic const struct {{u32 a; void (*f)(void);}} SED rotina_[] = {{" + ", ".join(f"{{0x{a:X}, {alvo[a]}}}" for a in ks) + "};")
    o.append(f"static void SEC mr_vai(u32 a)\n{{\n    const u8 i = onde_[(u16)((u16)a * {k}U) >> 6]; mr.pc = a;\n#ifdef MR_MEDE\n    if (a < 0xC30000 && a == (0xC20000 | RW(0x50))) mr_ind = i;\n#endif\n    if (i == 255 || rotina_[i].a != a) {{ mr_erro(a); gC = 0; return; }}\n    rotina_[i].f();\n}}")
    o.append("void SEC mr_quadro_(void) { S = 15; f_C2051D_10(); }\nvoid SEC mr_limpa_(void) { f_C20471_10(); }\nvoid SEC mr_semeia_(void) { gX = mr.X; gAL = mr.AL; f_C204D9_10(); }")
    fim = OUT / "mundo_rom.c"; fim.write_text("\n".join(o) + "\n"); g = Path(os.environ.get("GDK", JOGO.parent / "ferramentas/SGDK-2.11")); amb = dict(os.environ, PATH=str(g / "bin") + os.pathsep + os.environ["PATH"])
    r = subprocess.run([str(g / "bin/gcc.exe"), f"-B{g}/bin/", "-m68000", "-Os", *os.environ.get("MEDIR", "").split(), "-fomit-frame-pointer", "-fno-builtin", "-ffixed-a5", f"-I{G}/src", f"-I{g}/inc", f"-I{g}/res", "-w", "-S", str(fim), "-o", str(G / "src/mundo_rom.s")], capture_output=True, text=True, env=amb)
    if r.returncode: sys.exit("mundo: " + "\n".join(l for l in r.stderr.splitlines() if "error" in l)[:3000])
    f = G / "src/mundo_rom.s"; f.write_text("".join(l + "\n" for l in f.read_text(encoding="latin1").splitlines() if not l.startswith("|")), encoding="latin1")
    ob = OUT / "mundo_rom.o"; subprocess.run([str(g / "bin/gcc.exe"), f"-B{g}/bin/", "-m68000", "-c", str(f), "-o", str(ob)], env=amb, check=True); print(subprocess.run([str(g / "bin/size.exe"), str(ob)], capture_output=True, text=True, env=amb).stdout); (OUT / "ordem.json").write_text(json.dumps([f"{a:06X}" for a in ks])); print("tabelas", sum(f - i for i, f in blocos), "multiplicador", k)

if __name__ == "__main__": traduz() if "so_traduz" in sys.argv else gera()

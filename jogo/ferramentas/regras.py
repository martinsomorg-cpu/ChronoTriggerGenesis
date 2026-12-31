"""Regras da luta tiradas da ROM: o laco inteiro da batalha (tempo, decisoes dos inimigos, golpes, dano, estados, premios e niveis) vira C.
Quem traduz e traduz_regras.py; aqui ficam as entradas, os cortes (o que e desenho, som e menu: fica nosso), a memoria e as tabelas.
Gera out/regras/regras_rom.c e, ja compilado, src/regras_rom.s, no banco BANCO_REGRAS. O arquivo gerado e codigo do jogo: nunca vai para o GitHub.
uso: python ferramentas/regras.py          juizes: ferramentas/regras/confere_luta.js e confere_rotinas.js"""
import json, os, re, subprocess, sys
from pathlib import Path
import golpe_motor as GM

R = Path(__file__).resolve().parent.parent
ROM = (R / "dados_privados/rom.sfc").read_bytes()
BANCO_REGRAS = 11
OPT = "-Os"
CORTES = {0xC10003: "servico", 0xC10045: "servico", 0xC10006: "fim_luta", 0xCFFBE5: "fim_luta", 0xCD0021: "mensagem", 0xCD0033: "aviso", 0xC28002: "le_controle",
          0xC70004: "som", 0xC1CDFF: "itens_nada", 0xC1B4E9: "itens_devolve", 0xC1B6D1: "item_devolve", 0xC1D005: "item_ganha", 0xFDB2DE: "luta_demo"}
# a luta inteira; onde esta cada um; quem a area pega; pronto para escolher; sai da fila; alvos de cada tecnica
RAIZES = {"regras_luta": 0xC18006, "regras_posicao": 0xC12986, "regras_area": 0xC11FDD, "regras_pronto": 0xC11B19, "regras_tira": 0xC11BAA, "regras_alvos": 0xC11F79,
          "regras_move": 0xC13714, "regras_passo": 0xCFF978, "regras_partes": 0xCFF9D3, "regras_caixas": 0xC1283D,     # os inimigos andam: escolhe o rumo, da o passo; quem anda preso em outro; o lugar de cada um
          "regras_tec1": 0xC1C96A, "regras_tec2": 0xC1CA1A, "regras_tec3": 0xC1CCCB}     # lista de tecnicas do heroi [06]: simples, duplas, triplas
# memoria do SNES usada pelas regras (inicio, fim), do mais ao menos usado; "fica" = continua entre as lutas
REGIOES = [(0x0000, 0x00F0), (0x5E08, 0x63DA), (0xAD88, 0xB3F6)]
SOLTAS = [(0x00FA, 0x00FC), (0x0200, 0x0204), (0x0400, 0x0402), (0x0B40, 0x0B42), (0x1C48, 0x1C58), (0x1D0C, 0x1D30), (0x1E00, 0x1E04), (0x7BFC, 0x7CFE), (0x93EE, 0x9404),
          (0x95D4, 0x95E0), (0x9604, 0x9616), (0x96F0, 0x9700), (0x96DA, 0x96E6), (0x971E, 0x979A), (0x9818, 0x9842), (0x986E, 0x9876), (0x9892, 0x98CA), (0x9916, 0x991A),
          (0x99C0, 0x99E2), (0x9F22, 0x9F36), (0x9FF6, 0xA004), (0xA020, 0xA028), (0xA038, 0xA05C), (0xA09A, 0xA0D4), (0xA10E, 0xA110), (0xA5A8, 0xA5AA),
          (0xA2B4, 0xA2B6), (0xA5CC, 0xA5D8), (0xA5E4, 0xA626), (0xA62C, 0xA63A), (0xA64E, 0xA650), (0xA6D8, 0xA6E0), (0xA862, 0xA86E), (0xAA64, 0xAA74), (0xAD70, 0xAD74), (0x101E0, 0x101E2), (0x101EC, 0x101F0), (0x10200, 0x10202), (0x2980, 0x2A24), (0x2C52, 0x2C56), (0x2D00, 0x2D0C)]
# as listas de tecnicas dos tres herois no mesmo lugar: a lista e refeita na hora de abrir (regras.c)
TRES = [(0x1A80, 0x1B0C), (0x1B0C, 0x1B98), (0x1B98, 0x1C24)]
SOLTAS = [r for r in SOLTAS if r not in GM.SAEM]
CORTES.update(GM.CORTES); RAIZES.update(GM.RAIZES)
FICAM = [(0x2600, 0x2860), (0x2880, 0x2882)]
TABELAS = {"rcc": (0xCC0000, 0xCCD000), "rfd": (0xFDA800, 0xFDBC00), "rc1": (0xC1B940, 0xC1B970), "rf0": (0xC0F300, 0xC0FD00), "rd1": (0xD15800, 0xD15900), "rff": (0xFFCF2C, 0xFFCF3A), "rspr": (0xE4F600, 0xE50000), "rtipo": (0xE1DE00, 0xE1DF80), "rsobe": (0xD15E10, 0xD15E90)}

TABELAS.update(GM.TABS_ROM)

# ------------------------------------------------------------------ textos da luta: letras soltas (as falas usam pares e silabas), 0 no fim
def texto(p):
    o = []
    while ROM[p]:
        c = ROM[p]
        if 0x21 <= c < 0xA0:
            q = 0x1E0000 | ROM[0x1EFA00 + 2 * (c - 0x21)] | ROM[0x1EFA00 + 2 * (c - 0x21) + 1] << 8
            o += ROM[q + 1:q + 1 + ROM[q]]
        elif c == 0x12 and not ROM[p + 1]: o.append(0x10); p += 1      # 12 00 = nome da tecnica: vira 10, para o 0 do meio nao acabar o texto
        else: o.append(c)
        p += 1
    return o + [0]


def textos(nome, base, n):
    """r_<nome>_i[k] = onde comeca o texto k em r_<nome>. 0D0A..: codigos menores que 21 sao do jogo (numero, nome): regras.c troca."""
    ini, d = [], []
    for k in range(n):
        ini.append(len(d)); d += texto((base & 0x3F0000) | ROM[(base & 0x3FFFFF) + 2 * k] | ROM[(base & 0x3FFFFF) + 2 * k + 1] << 8)
    return (f"const u8 SED r_{nome}[] = {{{','.join(map(str, d))}}};\nconst u16 SED r_{nome}_i[] = {{{','.join(map(str, ini))}}};")


def traduz():
    a = [f"{e:06X}={n}" for e, n in CORTES.items()] + [f"{e:06X}:10" for e in RAIZES.values()]
    (R / "out/regras").mkdir(exist_ok=True, parents=True); ex = json.loads((R / "ferramentas/regras_exec.json").read_text()); (R / "out/regras/exec.json").write_text(json.dumps(sorted(set(ex) | GM.entradas())))
    r = subprocess.run([sys.executable, str(R / "ferramentas/traduz_regras.py"), str(R / "out/regras/luta"), *a], capture_output=True, text=True, cwd=R, env=dict(os.environ, EXEC=str(R / "out/regras/exec.json"), TABS=json.dumps({f"{k:X}": v for k, v in GM.TABELAS.items()})))
    if r.returncode: sys.exit("regras: " + r.stderr[-600:])
    print("regras:", r.stdout.strip().splitlines()[-1][:160])
    return (R / "out/regras/luta.c").read_text()


def gera():
    c = GM.troca(traduz())
    # as bandeiras que ninguem usa, a pilha do SNES e os trechos repetidos (junta_regras.py). Ficam separadas as rotinas trocadas por escritas a mao e as que tem um laco trocado (TRECHOS)
    from junta_regras import junta, le, tira_pilha
    mao = dict(NATIVAS, **GM.NATIVAS); conta = {}; c, r = tira_pilha(c, conta_=conta, passa=True); print("regras:", r)
    for n, corpo in mao.items():        # a escrita a mao so pode ler o que a original recebe, e tem de devolver o que alguem usa
        recebe, devolve = conta[n]; poe = set(re.findall(r"\bg([NVZC])\s*=[^=]", corpo))
        assert set(re.findall(r"\bg([NVZC])\b(?!\s*=[^=])", re.sub(r"\bg[NVZC]\s*=(?=[^=])", "", corpo))) <= recebe and devolve <= poe | recebe, (n, "bandeiras", recebe, devolve)
    c, r = junta(c, int(os.environ.get("JUNTA", "300")), sozinhas=set(mao) | {f[0] for f in le(c)[1] if any(f"\n{x}: " in "\n" + "\n".join(f[3]) for q in TRECHOS.values() for x in q[:2])}); print("regras:", r)
    # C1:EB68 (duplas e triplas): soma o dano da ficha X/2C no da ficha anterior, com a base uma ficha (2C) antes da tabela AD9C e X de 38 para cima. Aqui AD70 nao fica perto da tabela: a soma caia
    # em 29AC a 29DC, que guarda quem ja entrou no grupo (quem esperava perdia a experiencia), e a tela mostrava so a primeira parte do dano
    c, k = re.subn(r"\b([RW]WX)\(0xAD(70|72),X", lambda m: "%s(0x%X,(u16)(X - 0x2C)" % (m[1], 0xAD2C + int(m[2], 16)), c); assert k == 4, k
    lit = {int(m, 16) for m in re.findall(r"\b[RW][BW]X?\(0x([0-9A-F]+)", c)} | {int(m, 16) for m in re.findall(r"\bPL\(0x([0-9A-F]+)", c)}
    todas = REGIOES + SOLTAS + FICAM + TRES + GM.G1 + GM.G2
    fora = [f"{a:X}" for a in sorted(lit) if a not in GM.FORA and not any(i <= a < f for i, f in todas)]
    if fora: sys.exit("regras: enderecos sem lugar na memoria: " + " ".join(fora))
    c = re.sub(r"RBX\(0xB1F5,(\w+)\)", r"(\1 < 0x200 ? RBX(0xB1F5,\1) : 0)", c)       # o original le a memoria (e nao a ROM) aqui: depois daqui nao ha nada das regras
    c, k = re.subn(r"WBX\(0x2600,(\w+),(\w+)\);", r"if (\1 < 0x230) WBX(0x2600,\1,\2);", c); assert k == 1, k
    c, k = re.subn(r"WBX\(0x5D80,X,0\);", "if (X < 0x7E) WBX(0x5D80,X,0); else if (X >= 0x88) WBX(0x5E08,(u16)(X - 0x88),0);", c); assert k == 1, k       # CC:F06B limpa 5D80 a 5E0C, que aqui sao dois lugares: 14 bytes iam para 9876 e 5E08 a 5E0C ficavam
    # C1:B442: a vaga vazia (80) escrevia fora das 7 fichas; no SNES 7E:4E00 esta livre [CERTO]
    t = 0; base = []                                            # base[k] = posicao da regiao na memoria corrida
    for i, f in REGIOES + SOLTAS: base.append((i, f, t, 0)); t += f - i
    for i, f in TRES: base.append((i, f, t, 0))
    t += TRES[0][1] - TRES[0][0]
    for pedaco, fim_, tam in ((GM.G1, GM.G1_FIM, GM.G1_TAM), (GM.G2, GM.G2_FIM, 0)):      # a memoria dos golpes, noutros dois pedacos da memoria da fita
        g = 0
        for i, f in pedaco: assert not (i | f) & 1; base.append((i, f, g - fim_, 0)); g += f - i
        assert not tam or g <= tam, g
    golpe_usa = g
    u = 0
    for i, f in FICAM: base.append((i, f, u, 1)); u += f - i
    rom = {int(m, 16) for m in re.findall(r"\bL[BW]X?\(0x([0-9A-F]+)", c)}
    falta = [f"{a:X}" for a in sorted(rom) if not any(i <= a < f for i, f in TABELAS.values()) and a not in (0xFD0000, 0xC1FFFF, 0xCD0000, 0xCD0001, 0xCD0002, 0xCD0003, 0xCE0000, 0xCE0001, 0xCE0002, 0xCE0003)]
    if falta: sys.exit("regras: tabelas da ROM sem lugar: " + " ".join(falta))
    # de tras para a frente: assim uma palavra do SNES em endereco par vira uma palavra do 68000
    exp = lambda alvo: "(" + "".join(f"(a) >= 0x{i:X} && (a) < 0x{f:X} ? {'RF' if q else 'RM'} - {p} + 0x{i:X} : " for i, f, p, q in alvo) + "RM)"
    o = [f"""// gerado por ferramentas/regras.py a partir da ROM do jogo: nao publicar
#define REGRAS_ROM
#include <genesis.h>
#include "regras.h"
register u8 *M __asm__("a5");                      // o fim da memoria das regras: cada acesso fica com 2 bytes a menos
typedef u16 __attribute__((may_alias)) pm16; typedef u32 __attribute__((may_alias)) mem32;
#define RM M
#define RF (regras_fica + {u} - 1)
_Static_assert({t} <= REGRAS_MEM && {u} <= REGRAS_FICA, "a memoria das regras passou do lugar");
#define SEC __attribute__((section(".banco{BANCO_REGRAS}c")))
#define SED __attribute__((section(".banco{BANCO_REGRAS}")))
#define ONDE(a) {exp(base)}
static u8 *SEC __attribute__((noinline)) longe(u16 a)
{{
    static const u16 SED tab[][4] = {{ {", ".join(f"{{0x{i:X}, 0x{f:X}, {p & 0xFFFF}, {q}}}" for i, f, p, q in base if i < 0xF000)} }};
    u16 k;
    for (k = 0; k < sizeof(tab) / 8; k++) if (a >= tab[k][0] && a < tab[k][1]) return (tab[k][3] ? RF : RM) - (s16)tab[k][2] - (a - tab[k][0]);
    if (a < 0x9300 || a > 0x930F) regras_ruim = a;             // 9300 a 930F: o original le lixo ali (C1:BB93, com 06 estragado pela rotina de antes) e joga fora em seguida
    return RM - 0xFE;
}}
static u8 *SEC __attribute__((noinline)) regr(u16 a) {{ return a >= 0xAD88 && a < 0xB3F6 ? {exp([b for b in base if b[0] == 0xAD88])} - a : a >= 0x5E08 && a < 0x63DA ? {exp([b for b in base if b[0] == 0x5E08])} - a : a < 0xF0 ? RM - a : longe(a); }}"""]
    o += [CABECA.replace("TABELA_AQUI\n", "#undef LBX\n#undef LWX\n#define LBX(a, i) (*dentro(a, i, TABI(a, i), TINI(a), TFIM(a)))\n#define LWX(a, i) lw(dentro(a, i, TABI(a, i), TINI(a), TFIM(a) - 1))\n" if os.environ.get("TABELA") else ""), GM.CABECA]
    if os.environ.get("INDICE"):                                # prova: a escrita com indice cai no lugar que o endereco do SNES tem na memoria?
        o.append('''static u8 *SEC __attribute__((noinline)) confere(u16 a, u16 i, u8 *p) { const u16 t = a + i; if (a < 0xF000 && regr(t) != p) regras_ruim = (u32)a << 16 | i; return p; }
#undef WBX
#undef WWX
#define WBX(a, i, v) (*confere(a, i, EX(a, i)) = (v))
#define WWX(a, i, v) pw(confere(a, i, EX(a, i)), (v))''')
    for n, (i, f) in TABELAS.items():
        d = ROM[i & 0x3FFFFF:(i & 0x3FFFFF) + f - i]
        o.append(f"static const u8 SED {n}[{len(d)}] __attribute__((aligned(2))) = {{{','.join(map(str, d))}}};")
    if os.environ.get("TABELA"):                                # prova: a leitura com indice cai dentro da tabela?
        o.append("#define TFIM(a) (" + "".join(f"(a) >= 0x{i:X} && (a) < 0x{f:X} ? {n} + {f - i} : " for n, (i, f) in TABELAS.items()) + "(const u8 *)0)")
        o.append("#define TINI(a) (" + "".join(f"(a) >= 0x{i:X} && (a) < 0x{f:X} ? {n} : " for n, (i, f) in TABELAS.items()) + "(const u8 *)0)")
        o.append("static const u8 *SEC __attribute__((noinline)) dentro(u32 a, u16 i, const u8 *p, const u8 *q, const u8 *z) { if (p < q || p >= z) { if (!regras_ruim) regras_ruim = a << 8 | (i > 0xFF ? 0xFF : i); } return p; }")
    o.append("#define TAB(a) (" + "".join(f"(a) >= 0x{i:X} && (a) < 0x{f:X} ? {n} - 0x{i & 0xFFFF:X} : " for n, (i, f) in TABELAS.items()) + "(const u8 *)0)")
    c = c.replace("static void f_", "static void SEC f_").replace("static void __attribute__((noinline, noclone)) u_", "static void SEC __attribute__((noinline, noclone)) u_")
    c = re.sub(r"\bLB\(0xC1FFFF\)", "0", c)
    c = re.sub(r"\bLBX\(0x(C[DE])000([0-3]),(\w+)\)", r"RBDL(0x\g<1>0000UL + (u16)(\3 + \2))", c); c = re.sub(r"\bLWX\(0x(C[DE])0000,(\w+)\)", r"(RBDL(0x\g<1>0000UL + \2) | RBDL(0x\g<1>0000UL + \2 + 1) << 8)", c)
    c = re.sub(r"\bLBX\(0xFD0000,(\w+)\)", r"(rfd - 0xA800)[(u16)(\1)]", c); assert "(0xFD0000," not in c      # a tabela comeca em A800: com a base 0 a conta lia o comeco da ROM
    for n, corpo in dict(NATIVAS, **GM.NATIVAS).items():        # contas de 16 passos do original com a multiplicacao e a divisao do 68000 (mesmo resultado, conferido)
        assert f"void SEC {n}(void){{" in c, n
        c = c.replace(f"void SEC {n}(void){{", f"void SEC orig_{n[2:]}(void){{").replace(f"static void SEC {n}(void);", f"static void SEC {n}(void); static void SEC orig_{n[2:]}(void) __attribute__((unused));") + "\nstatic void SEC " + n + "(void) { " + corpo + " }"
    prova = []
    for n, (ini, fim_, volta, corpo) in TRECHOS.items():        # lacos do meio de uma funcao grande: o pedaco sai para uma funcao propria, e o original fica so para a prova
        i, f = c.index(f"\n{ini}: ") + 1, c.index(f"\n{fim_}: ") + 1
        ped, resto = c[i:f], c[:i] + c[f:]
        for l in re.findall(r"^(L_\w+):", ped, re.M): assert l == ini or not re.search(rf"goto {l}\b", resto), (n, l)
        assert not set(re.findall(r"goto (L_\w+)", ped)) - set(re.findall(r"^(L_\w+):", ped, re.M)) - {fim_}, n
        c = c[:i] + f"{ini}: {n}(); {volta}\n" + c[f:]
        o.append(f"static void SEC {n}(void) {{ {corpo} }}")
        prova.append(f"static void SEC orig_{n[2:]}(void) {{ u16 Z=0,N=0; u8 C=0,V=0; u16 tv; s16 tr; LOCAIS; (void)N; (void)V; (void)C; AH = 0; AL = 0; X = 0; Y = 0;\n{ped}{fim_}: return; }}")
    o.append(c)
    o.append("#ifdef PROVA\n" + "\n".join(prova) + PROVA + "#endif")
    for n, e in RAIZES.items(): o.append(f"void SEC {n}_(void) {{ f_{e:06X}_10(); }}")
    o += [textos("msg", 0xCEEF11, 14), textos("aviso", 0xCCCBC9, 227), textos("info", 0xCC3A09, 118)]
    o.append("".join(f"const u8 *const SED r_{n} = {n};\n" for n in ("rcc", "rfd", "rff", "rspr", "rtipo", "rsobe")) + "const u8 *const SED r_rcf = rgc + 0x100;\n")      # CC:F400 a CC:FC00 num pedaco so: os passos na diagonal (CC:F494 + ate 0x17F) passam de CC:F500
    # o mesmo mapa para o que e escrito a mao (regras.c, batalha.c): S(0x5E30) e o byte 7E:5E30 do SNES
    (R / "src/regras_mapa.h").write_text(f"""// gerado por ferramentas/regras.py: onde cada endereco da memoria do SNES mora na luta (de tras para a frente)
#define REGRAS_USA {t}
#define GOLPE_G1 {GM.G1_FIM}
#define GOLPE_G1_TAM {GM.G1_TAM}
#define GOLPE_G2 {GM.G2_FIM}
#define GOLPE_G2_TAM {golpe_usa}
#define RF (regras_fica + {u} - 1)
#define RM REGRAS_BASE
#define ONDE(a) {exp(base)[:-3]}regras_fora(a))
""")
    for arq in ("regras.c", "golpe.c", "batalha.c", "menu_tela.c", "roteiro.c", "objetos.c"):
        a = (R / "src" / arq).read_text("utf8") if (R / "src" / arq).exists() else ""
        ruins = [m[0] for m in re.finditer(r"\b(?:S|SX|S16|S16X|P)\(0x([0-9A-F]+)", a) if not any(i <= int(m[1], 16) < f for i, f in todas)]
        if ruins: sys.exit(f"regras: {arq} usa memoria sem lugar: {ruins}")
    fim = (R / "out/regras/regras_rom.c"); fim.write_text("\n".join(o) + "\n")
    # vai para o jogo ja em linguagem de maquina: o registrador reservado nao convive com a otimizacao entre arquivos do SGDK
    g = Path(os.environ.get("GDK", R.parent / "ferramentas/SGDK-2.11"))
    amb = dict(os.environ, PATH=str(g / "bin") + os.pathsep + os.environ["PATH"])
    s = subprocess.run([str(g / "bin/gcc.exe"), f"-B{g}/bin/", "-m68000", OPT, *os.environ.get("MEDIR", "").split(), "-fomit-frame-pointer", "-fno-builtin", "-ffixed-a5", f"-I{R}/src", f"-I{g}/inc", f"-I{g}/res", "-w", "-S", str(fim), "-o", str(R / "src/regras_rom.s")], capture_output=True, text=True, env=amb)
    if s.returncode: sys.exit("regras: " + s.stderr[:1500])
    f = R / "src/regras_rom.s"; f.write_text("".join(l + "\n" for l in f.read_text(encoding="latin1").splitlines() if not l.startswith("|")), encoding="latin1")      # sem os comentarios com |, que o SGDK le como conta
    print(f"regras: memoria {t} bytes durante a luta e {u} que ficam; tabelas {sum(f - i for i, f in TABELAS.values())} bytes")


NATIVAS = {
    # copia o desenho do painel para 7E:0B40 (0x180 bytes): aqui a janela e desenhada pelo batalha.c, e nada das regras le esse pedaco
    "f_C11C3A_10": "gAL = 0; gAH = 0; gX = 0x180; gC = 1; gZ = gN = 0;",
    # limpezas seguidas, de quatro em quatro bytes
    "f_FDACFD_10": "mem32 *p = (mem32 *)EV(0xB3AB); u16 i = 33; do *p++ = 0; while (--i); gAL = gAH = 0; gX = 0x84; gC = 1;",
    "f_FDACEE_10": "mem32 *p = (mem32 *)EV(0xAE4B); u16 i = 44; do *p++ = 0; while (--i); *(u8 *)p = 0; gAL = gAH = 0; gX = 0xB0;",
    # caixa de cada lutador (centro menos e mais a metade), presa em 0 e em 255
    "f_C1285A_10": """const u16 X = gX; const u8 a = RBX(0xA039, X), l = RBX(0x971E, X), y = RBX(0xA050, X), h = RBX(0x9729, X); u8 r;
 r = a - l; if (!(a & 0x80) && (r & 0x80)) r = gAH = 0; WBX(0x975A, X, r);
 r = a + l; if ((a & 0x80) && !(r & 0x80)) r = 0xFF; WBX(0x9770, X, r);
 r = y - h; if (!(y & 0x80) && (r & 0x80)) r = gAH = 0; WBX(0x9765, X, r);
 r = RB(0x2989) & 4 ? y : y + 8; WBX(0x977B, X, r); gAL = r;""",
    # estados de um lutador para as onze fileiras de marcas
    "f_C1B0B6_10": """const u16 X = gX, Y = gY; const u8 *const q = EX(0x5E4A, X); u8 *const m = EX(0xAFB6, Y); const u8 vivo = q[0], b = q[-1], d = q[-3] | q[-8], e = q[-4] | q[-9]; u8 r;
#define MARCA(l, c) r = m[-(l) * 11] & 0xFE; if (c) r |= 1; m[-(l) * 11] = r
 if (!(vivo & 0x80)) {
  if (b & 2) { m[-132] = 0; if (Y >= 3) WBX(0x5E0A, Y, 0); }
  MARCA(10, e & 4); MARCA(1, b & 0x40); MARCA(8, b & 0x10); MARCA(9, e & 0x20); MARCA(11, d & 2); MARCA(2, b & 0x20); MARCA(5, e & 0x40); MARCA(3, d & 0x80); MARCA(4, d & 0x40); MARCA(0, b & 0x80); }
 if (Y < 3) { WBX(0xA0D1, Y, 0); if (!(vivo & 0x80) && (b & 8)) { WBX(0xA0D1, Y, 1); return; } }
 r = RBX(0xAE7A, Y);
 if (b & 4) { if (r != 4) { WBX(0xAE7A, Y, 4); WBX(0xB268, Y, 0xFF); } }
 else if (r & 4) { WBX(0xB268, Y, 0xFF); WBX(0xAE7A, Y, 0); }
 if (b & 0x80) WBX(0x5E0A, Y, 4);""",
    # FF nas tres listas de tecnicas (420 bytes seguidos): aqui as tres dividem os mesmos 140 (TRES), so a do heroi que abriu o menu existe
    "f_FDAD09_10": "u16 i; for (i = 0; i < 0x8C; i++) WBX(0x1A80, i, 0xFF); gA = gAH = 0; gAL = 0xFF; gX = 0x1A4; gC = 1;",
    "f_C1C90B_10": "const u32 r = mulu_(RW(0x28), RW(0x2A)); WW(0x2C, (u16)r); WW(0x2E, (u16)(r >> 16)); WW(0x2A, gC); gX = 0; gA = gAL = gAH = 0; gC = gV = gZ = gN = 0;",
    "f_C1C92A_10": """const u16 lo = RW(0x28), d = RW(0x2A), hi = RW(0x2E); u32 q1, q2;
 if (d > 0x8000) { orig_C1C92A_10(); return; }
 gA = gAL = gAH = 0; WW(0x2C, 0); WW(0x32, 0); if (!lo || !d) return;
 q1 = hi >= d ? divide(hi, d) : (u32)hi << 16; q2 = divide((q1 & 0xFFFF0000) | lo, d);
 WW(0x2C, (u16)q2); WW(0x32, (u16)(q2 >> 16)); WW(0x28, (u16)q1 >> 1); WW(0x2E, gC << 15); gX = 0;"""}
NATIVAS["f_C1C92A_11"] = NATIVAS["f_C1C92A_10"].replace("orig_C1C92A_10", "orig_C1C92A_11")

# lacos quentes do meio do laco principal (medidos): nome: (primeiro rotulo, rotulo de depois, estado que o resto usa, corpo)
TRECHOS = {
    "f_conta_marcas": ("L_C1823C_10", "L_C18290_10", "X=0x8F; C=1;", """u8 *const m0 = EV(0xAFB6), *const t0 = EV(0xAF27); const mem32 *p = (const mem32 *)(m0 + 1); u16 x = 0;
 for (; x < 143; x += 4)                 // quase tudo e 0: olha de quatro em quatro
 {
  u16 i, f;
  if (!*--p) continue;
  for (i = x, f = min(x + 4, 143); i < f; i++) { u8 *const m = m0 - i, *const t = t0 - i; const u8 s = *m; const u16 k = i % 11;
   if (s && !(s & 0x80)) {
    if (m0[-(s16)k]) { if (!--t0[-(s16)k]) m0[-(s16)k] |= 0x80; }
    else if (!*t || !--*t) *m = s | 0x80; } }
 }
 WB(0xB3C0, 0); WW(0xB3C4, 0x8F);"""),
    "f_vencidas": ("L_C182B3_10", "L_C18313_10", "Y=13; AL=AH=0;", """const u8 *m = EV(0xAFB6), *const o = EV(0xB163); u8 *v = EV(0xB179); u16 b = 0x1000, k = 0; s16 l = 12; u8 certo = 1;
 for (k = 0; k < 11; k++) if (o[-(s16)k] > 10) certo = 0;
 do { u8 n = *v;
  if (certo && n < 11) {                 // ninguem venceu nesta fileira: a procura iria ate o fim
   const u8 *w = m - 10; u8 a; u32 q;
   if ((u32)w & 1) a = *w++; else a = *m;
   q = *(const mem32 *)w | *(const mem32 *)(w + 4) | *(const pm16 *)(w + 8);
   if (!((q & 0x80808080) || (a & 0x80))) { k = o[-10]; *v-- = 0; m -= 11; b >>= 1; continue; }
  }
  for (;;) { k = o[-(s16)n]; n++; if (m[-(s16)k] & 0x80) { WW(0xB186, RW(0xB186) | b); break; } if (n >= 11) { n = 0; break; } }
  *v-- = n; m -= 11; b >>= 1;
 } while (--l >= 0);
 WW(0x2, k); WW(0x0, 13); WW(0xAEC3, 0);""")}

# Prova das escritas a mao contra as traduzidas (testes/prova_nativas.py): a mesma memoria sorteada para as duas, e a soma do que ficou
PROVA = r"""
__attribute__((used)) u32 prova_n, prova_ruim[8]; static u32 pv;
static inline u16 pr(void) { static u16 k; u16 x = pv >> 16, y = pv; x ^= x << 5; x ^= x >> 3; x ^= y ^ (y >> 1); pv = (u32)y << 16 | x; (void)k; return x + y; }
static u32 SEC prova_uma(u32 sem, u16 qual, u16 nat)
{
    static void (*const SED par[][2])(void) = {{orig_FDACFD_10, f_FDACFD_10}, {orig_FDACEE_10, f_FDACEE_10}, {orig_C1285A_10, f_C1285A_10}, {orig_C1B0B6_10, f_C1B0B6_10}, {orig_conta_marcas, f_conta_marcas}, {orig_vencidas, f_vencidas}};
    u16 i, y; u32 h = 0; u16 *p; pv = sem * 0x9E37 + 0x79B90001;
    for (p = (u16 *)(RM - REGRAS_MEM + 1), i = REGRAS_MEM / 2; i; i--) *p++ = pr();
    if (sem & 1) for (i = 0; i < 143; i++) { const u16 a = pr(); if (a & 0x300) WBX(0xAFB6, i, a & 0x1C00 ? 0 : 1); if (a & 3) WBX(0xAF27, i, a >> 14); }
    if (sem & 2) for (i = 0; i < 11; i++) WBX(0xAE7A, i, pr() & 4);
    for (i = 0; i < 13; i++) WBX(0xB179, i, pr() % 11);
    for (i = 0; i < 11; i++) WBX(0xB163, i, pr() % 11);
    WW(0xB3C0, 0); WW(0xB3C4, 0); WW(0, 0); WW(0xAEC3, 0x1000);
    y = pr() % 11; gX = qual == 3 ? y << 7 : y; gY = y; gA = gAL = gAH = 0; gC = gV = 0;
    par[qual][nat]();
    for (p = (u16 *)(RM - REGRAS_MEM + 1), i = REGRAS_MEM / 2; i; i--) h = (h << 5 | h >> 27) ^ *p++;
    return qual < 3 ? h ^ (u32)gAL << 8 ^ gAH ^ (qual < 2 ? (u32)gX << 16 : 0) : h;
}
void SEC prova_nativas_(void) { u16 q; for (;;) { for (q = 0; q < 6; q++) if (prova_uma(prova_n * 7919 + q, q, 0) != prova_uma(prova_n * 7919 + q, q, 1)) prova_ruim[q]++; prova_n++; } }
"""

CABECA = r"""
static u16 mulA, mulR; static u32 dvA; static u16 dvQ; static u8 pil[64]; static u16 S;
#define EV(a) ((u8 *)ONDE(a) - (a))
#define EX(a, i) ((a) < 0x100 ? regr((a) + (i)) : (u8 *)(ONDE(a) - (a) - (s16)(i)))      // o indice passa de 32 K so quando a base e quase 0
static inline u16 gw(const u8 *p) { return p[-1] << 8 | p[0]; }
static inline void pw(u8 *p, u16 v) { p[0] = v; p[-1] = v >> 8; }
#define RB(a) (*EV(a))
#define RW(a) (((a) & 1) ? gw(EV(a)) : *(pm16 *)(EV(a) - 1))
#define WB(a, v) (*EV(a) = (v))
#define WW(a, v) do { if ((a) & 1) pw(EV(a), (v)); else *(pm16 *)(EV(a) - 1) = (v); } while (0)
#define RBX(a, i) (*EX(a, i))
#define RWX(a, i) gw(EX(a, i))
#define WBX(a, i, v) (*EX(a, i) = (v))
#define WWX(a, i, v) pw(EX(a, i), (v))
#define RBD(a) (*regr(a))
#define RWD(a) gw(regr(a))
#define WBD(a, v) (*regr(a) = (v))
#define WWD(a, v) pw(regr(a), (v))
static inline u32 divide(u32 n, u16 d) { __asm__ volatile ("divu.w %1, %0" : "+d" (n) : "d" (d) : "cc"); return n; }     // resto em cima, quociente embaixo
#define LB(a) (TAB(a)[(a) & 0xFFFF])
#define TABI(a, i) (((a) & 0xFFFF) < 0x40 ? TAB(a) + ((a) & 0xFFFF) + (u16)(i) : TAB(a) + ((a) & 0xFFFF) + (s16)(i))
#define LBX(a, i) (*TABI(a, i))
TABELA_AQUI
static inline u32 mulu_(u16 a, u16 b) { u32 r = a; __asm__ ("mulu.w %1, %0" : "+d" (r) : "dm" (b) : "cc"); return r; }
static inline u16 lw(const u8 *p) { return p[1] << 8 | p[0]; }
#define LW(a) lw(TAB(a) + ((a) & 0xFFFF))
#define LWX(a, i) lw(TABI(a, i))
#define PL(a) (RW(a) | (u32)RB((a) + 2) << 16)
#define IOWB(o, v) do { if ((o) == 0x4202) mulA = (v); else if ((o) == 0x4203) mulR = mulu_(mulA & 255, (v) & 255); else if ((o) == 0x4204) dvA = (dvA & 0xFF00) | (u8)(v); else if ((o) == 0x4205) dvA = (dvA & 255) | (u16)(v) << 8; \
    else if ((o) == 0x4206) { const u16 q_ = (v) & 255; if (q_) { dvQ = (u16)dvA / q_; mulR = (u16)dvA % q_; } else { dvQ = 0xFFFF; mulR = dvA; } } } while (0)
#define IOWW(o, v) do { const u16 vv = (v); IOWB(o, vv & 255); IOWB((o) + 1, vv >> 8); } while (0)
#define IORB(o) ((o) == 0x4216 ? mulR & 255 : (o) == 0x4217 ? mulR >> 8 : (o) == 0x4214 ? dvQ & 255 : dvQ >> 8)
#define IORW(o) ((o) == 0x4216 ? mulR : dvQ)
#define PUSHB(v) (pil[S-- & 63] = (v))
#define PUSHW(v) do { const u16 q = (v); PUSHB(q >> 8); PUSHB(q); } while (0)
#define PULLB() (pil[++S & 63])
static inline u16 PULLW(void) { const u16 l = PULLB(); return l | PULLB() << 8; }
#define DBX(v) ((void)(v))
#define DBV 0x7E
static void SEC __attribute__((noinline, cold)) ruim(u16 p) { regras_ruim = p; }
#define RUIM(p) ruim((u16)(p))
#define MOVE(s, d, k) RUIM(1)
#define LOCAIS u16 A, X, Y, AL, AH, w0, w1, w2, w3, w4, w5, w6, w7, w8, w9; (void)A; (void)X; (void)Y; (void)AL; (void)AH
#define GUARDA gA = A; gX = X; gY = Y; gAL = AL; gAH = AH
#define PEGA A = gA; X = gX; Y = gY; AL = gAL; AH = gAH
"""

if __name__ == "__main__": gera()

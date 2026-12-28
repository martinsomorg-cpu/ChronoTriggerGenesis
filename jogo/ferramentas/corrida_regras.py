"""As regras da corrida de moto tiradas da ROM: o programa do SNES (bloco comprimido 3 da tabela FE:0000, roda em 7E:3000) vira C, inteiro, por traduz_regras.py.
Aqui ficam so as entradas, o nome de cada variavel (src/m7/regras.h) e os trechos que desenham ou falam com o som, que o Mega Drive faz do jeito dele.
O arquivo gerado (src/m7/regras.c) e codigo do jogo: nunca vai para o GitHub.
uso: python ferramentas/corrida_regras.py [arquivo de saida]"""
import json, os, re, shutil, subprocess, sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "ferramentas"))
from rom import ROM, descomprime

OUT = R / "out/corrida"; BASE = 0x3000; BANCO = 0xC50000
ENTRADAS = {"larga_turbo": (0x45FC, 1, 0), "larga": (0x4604, 1, 0), "pontos": (0x519D, 0, 0), "corre": (0x485D, 0, 0), "vitoria": (0x4677, 0, 0), "premio": (0x47B0, 0, 0), "resto": (0x48FD, 0, 0)}
CORTES = {0x4309: "NADA", 0x39B1: "CHEGOU", 0x39A7: "PERDEU", 0x51AB: "NADA", 0x377E: "BATIDA", 0x48FD: "resto"}      # estado novo do programa, fim da largada, desenho do placar, som da batida, o que a corrida e a vitoria tem em comum
DESENHO = [(0x4632, 0x4640), (0x4677, 0x468A), (0x469E, 0x46A4), (0x482B, 0x4837), (0x4876, 0x48A6), (0x48BA, 0x48C0), (0x48D4, 0x48DA),      # botoes escolhidos, botao de sair, linha da largada, placar final
           (0x4955, 0x4973), (0x4990, 0x49A5), (0x4BB9, 0x4BC8), (0x4BCD, 0x4BDC)]                                                             # cor da barra do turbo, numero do som, motor
MOTO = {"eu": dict(vel=0x4A, acel=0x4C, teto=0x57, dist_b=0x51, dist_a=0x53, pista=0x4E, sobe=0x67, desce=0x65), "ele": dict(vel=0x6F, acel=0x71, teto=0x7C, dist_b=0x76, dist_a=0x78, pista=0x73, sobe=0x8C, desce=0x8A)}
CAMPO = {a: f"r->{m}.{n}" for m, c in MOTO.items() for n, a in c.items()}
CAMPO.update({a: "r->" + n for n, a in dict(eu_antes=0x55, eu_atras=0x59, ele_antes=0x7A, ele_atras=0x7E, pontos=0x69, turbos=0x9A, turbo=0xBA, solta=0xA0, pensa=0x98, toque=0xA4, toque_antes=0xA8, dif=0x8E, dif_fim=0xB2, fim=0xB0,
                                            quadro=0xBC, inclina=0xAE, meio_b=0x9C, meio_a=0x9E, cam=0xA02, linha=0xA2, esconde=0x63, some=0x88, espera=0x388).items()})
CAMPO.update({a: f"q->m{a:X}" for a in (0x06, 0xA6, 0xF0, 0xF2, 0xF6, 0xF8, 0x380, 0x382)})           # controle, contas de passagem, o que a corrida devolve ao jogo
ZERO = {0x44, 0x384}                    # o numero da cena: a volta da vitoria e sempre a da corrida com turbo
SOLTO = {0x17, 0x38A, 0x38E, 0x390, 0xB0C, 0x1444, 0x46CE, 0x46E4}      # so escritos: tela, brilho e ordem dos desenhos

CABECA = """// Gerado por ferramentas/corrida_regras.py a partir da ROM. Nao editar e nao publicar.
#include "regras.h"
typedef struct { u16 A, X, Y, AL, AH, C, Z, N, V, saiu, m6, mA6, mF0, mF2, mF6, mF8, m380, m382; } Passa;
#define gA q->A
#define gX q->X
#define gY q->Y
#define gAL q->AL
#define gAH q->AH
#define gC q->C
#define gZ q->Z
#define gN q->N
#define gV q->V
#define LOCAIS u16 A = 0, X = 0, Y = 0, AL = 0, AH = 0; (void)A; (void)X; (void)Y; (void)AL; (void)AH
#define GUARDA (void)0
#define PEGA (void)0
#define POE_W(c, v) c = (v)
#define POE_L(c, v) c = (c & 0xFF00) | ((v) & 255)
#define POE_H(c, v) c = (c & 255) | (v) << 8
"""
FIM = """
void regras_inicia(Corrida *r, bool com_turbo)
{
    Passa p; memset(r, 0, sizeof *r); r->sem_turbo = !com_turbo; r->cam = 0x374;
    if (com_turbo) larga_turbo(r, &p); else larga(r, &p);
}
void regras_quadro(Corrida *r, u16 bot)
{
    Passa p; r->som = 0; p.saiu = 0; p.m6 = bot; pontos(r, &p);
    if (r->fim == 3) { r->quadro++; return; }
    if (r->fim) { r->quadro++; vitoria(r, &p); if (r->espera) r->espera--; }
    else corre(r, &p);
    if (p.saiu == 1) { r->vence = 1; r->espera = 40; }          // a espera: ate a musica da vitoria entrar
    if (p.saiu == 2) { r->vence = 2; r->fim = 3; }
}
void regras_premio(u16 vence, u16 metade, u8 *volta)           // o que o SNES deixa em 7E:0380 a 0383
{
    Corrida c; Passa p; p.m380 = vence; p.m382 = 0;
    if (vence == 1) { c.pontos = metade << 1; premio(&c, &p); }
    volta[0] = p.m380; volta[1] = p.m380 >> 8; volta[2] = p.m382; volta[3] = p.m382 >> 8;
}
"""


def programa():
    b = descomprime((ROM[0x3E0003] | ROM[0x3E0004] << 8 | ROM[0x3E0005] << 16) & 0x3FFFFF)
    m = bytearray(0x10000); m[BASE:BASE + len(b)] = b; return m


def traduz(m):
    v = bytearray(m)
    for i, f in DESENHO: v[i:f] = b"\xEA" * (f - i)                       # vira NOP: a conta em volta continua a mesma
    for d in ("dados_privados", "ferramentas"): (OUT / d).mkdir(parents=True, exist_ok=True)
    k = BANCO & 0x3FFFFF; (OUT / "dados_privados/rom.sfc").write_bytes(bytes(k) + bytes(v)); shutil.copy2(R / "ferramentas/desmonta.py", OUT / "ferramentas/desmonta.py")
    (OUT / "exec.json").write_text(json.dumps([k | a for a, _, _ in ENTRADAS.values()]))
    a = [f"{BANCO | e:06X}={n}" for e, n in CORTES.items()] + [f"{BANCO | e:06X}:{mm}{x}" for e, mm, x in ENTRADAS.values()]
    r = subprocess.run([sys.executable, str(R / "ferramentas/traduz_regras.py"), str(OUT / "corrida"), *a], capture_output=True, text=True, cwd=OUT, env=dict({k: v for k, v in os.environ.items() if k not in ("MENU", "SO", "TABS", "DP", "DBK")}, EXEC=str(OUT / "exec.json")))
    if r.returncode or r.stderr or "nao resolvido: 0" not in r.stdout: sys.exit("corrida: " + (r.stdout + r.stderr)[-1500:])
    print("corrida:", r.stdout.strip().splitlines()[-1]); return (OUT / "corrida.c").read_text()


def nomeia(c, m):                   # cada endereco da memoria do SNES vira o campo dele em regras.h
    def le(z):
        w, a = z[1], int(z[2], 16)
        if a in ZERO | SOLTO: return "0"
        if a in (0xB6, 0xB8): p = {0xB6: 0x4319, 0xB8: 0x4329}[a]; return f"0x{m[p] | m[p + 1] << 8:X}"      # os botoes de fabrica
        if w == "W": return CAMPO[a] if a in CAMPO else f"({CAMPO[a - 1]} >> 8)"                            # no meio do numero: so a parte alta (o byte seguinte e sempre 0)
        return f"({CAMPO[a]} & 255)" if a in CAMPO else f"({CAMPO[a - 1]} >> 8)"
    def poe(z):
        w, a = z[1], int(z[2], 16)
        if a in SOLTO: return "(void)("
        return f"POE_{'W' if w == 'W' else 'L'}({CAMPO[a]}," if a in CAMPO else f"POE_H({CAMPO[a - 1]},"
    c = re.sub(r"\bRWX\(0x4770,X\)", "PREMIOS[X >> 1]", c); c = re.sub(r"\bR([BW])\(0x([0-9A-F]+)\)", le, c); c = re.sub(r"\bW([BW])\(0x([0-9A-F]+),", poe, c)
    c = c.replace("NADA();", "").replace("CHEGOU();", "q->saiu = 1;").replace("PERDEU();", "q->saiu = 2;").replace("BATIDA();", "r->som |= 1;")
    for n, (a, mm, x) in ENTRADAS.items(): c = c.replace(f"f_{BANCO | a:06X}_{mm}{x}", n)
    c = c.replace("(void){", "(Corrida *r, Passa *q){").replace("(void);", "(Corrida *r, Passa *q);"); c = re.sub(r"\b(f_\w+|" + "|".join(ENTRADAS) + r")\(\);", r"\1(r, q);", c)
    sobra = sorted(set(re.findall(r"\b(?:[RW][BW]\w*|IO\w+|L[BW]X?|RUIM|PUSH\w|PULL\w|DBX|MOVE\w*|S[RW]\w)\(", c))); assert not sobra, sobra
    return "static const u16 PREMIOS[] = {" + ", ".join(f"0x{m[0x4770 + i] | m[0x4771 + i] << 8:X}" for i in range(0, 0x18, 2)) + "};\n" + c


if __name__ == "__main__":
    m = programa(); c = CABECA + nomeia(traduz(m), m) + FIM; f = Path(sys.argv[1]) if len(sys.argv) > 1 else R / "src/m7/regras.c"
    if not f.exists() or f.read_text("latin1") != c: f.write_text(c, "latin1", newline="\n")
    print("corrida:", f, len(c), "letras")

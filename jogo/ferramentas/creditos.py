"""O texto dos creditos que o roteiro escreve por cima da cena (comandos 29, 2A, 2B, 2C, 2F e 32; C0:274D). Da ROM: as letras (FD:0000, comprimidas) e o texto (FD:A000).
Escreve src/creditos_dados.c: o texto ja em numero de letra (FE = fim da linha, FF = fim do bloco), onde cada bloco comeca, e as letras nas cores fixas da paleta 3 (a do Crono, que vale em toda cena), em 5 variantes (as cores que os roteiros pedem com 2E 8x)."""
import re
from pathlib import Path
import numpy as np
from rom import ROM, descomprime
RAIZ = Path(__file__).resolve().parent.parent
B, C, E = (29, 29, 26), (18, 18, 16), (7, 7, 6)            # branco, cinza e quase preto, como o SNES poe
VARIANTES = [(B, C, E), (B, B, C), (B, B, B), (C, C, C), ((5, 10, 12),) * 3]       # a ultima: so a cena 79


def variante(primeira, cores):
    """Qual variante serve ao 2E 8x que poe 'cores' (15 bits) a partir da cor 'primeira' (a paleta do texto: 12 a 15)."""
    tom = {primeira + k: (c & 31, c >> 5 & 31, c >> 10 & 31) for k, c in enumerate(cores)}
    quer = [tom.get(k, VARIANTES[0][k - 13]) for k in (13, 14, 15)]
    return min(range(len(VARIANTES)), key=lambda v: sum((x - y) ** 2 for a, b in zip(VARIANTES[v], quer) for x, y in zip(a, b)))


def texto():
    """(codigos, inicio de cada bloco). Um bloco acaba no byte com o bit 7."""
    p, cod, ini = 0x3DA000, [], [0]
    while len(ini) <= 128:
        c = ROM[p]; p += 1
        if c >= 0x80:
            cod.append(0xFF); ini.append(len(cod))
        else:
            t = 0 if c == 0x20 else 0x1B if c == 0x2E else (c - 0x40) & 0xFF
            cod.append(0xFE if c == 0x2F else t if t < N_LETRAS else 0)
        if len(ini) > max(USADOS) + 2: break
    return cod, ini


def na_paleta(cor):
    """O lugar da paleta 3 mais perto da cor (15 bits): a do Crono, ja escolhida pelo converter.py. Os lugares 14 e 15 sao sombra e luz."""
    p = [int(x, 16) for x in re.search(r"pal_crono\[16\]=\{([^}]*)\}", (RAIZ / "src/dados.c").read_text("utf8")).group(1).replace("\n", "").split(",") if x.strip()]
    return min(range(1, 14), key=lambda k: sum((v / 31 - (p[k] >> d & 14) / 14) ** 2 for v, d in zip(cor, (0, 4, 8))))


N_LETRAS = 32
USADOS = {0}


def grava():
    global USADOS
    from rom import Roteiro, Cena
    us = set()
    for n in range(512):
        try: r = Roteiro(Cena(n).roteiro)
        except Exception: continue
        us |= {i[1] & 0x7F for i in r.cmd.values() if i[0] == 0x29}
    USADOS = us or {0}
    # um roteiro que comeca no bloco b segue pelos seguintes, um por 32: folga de 24 blocos
    USADOS = USADOS | {max(USADOS) + 24}
    cod, ini = texto(); m = max(len(bytes(l).strip(b"\0")) for l in re.split(b"[\xfe\xff]", bytes(cod))); assert m <= 20, f"linha de {m} letras: creditos.c guarda ate 20 (MAX_L)"
    g = np.frombuffer(bytes(descomprime(0x3D0000))[:N_LETRAS * 16], "u1").reshape(N_LETRAS, 8, 2)
    v = (g[:, :, :1] >> np.arange(7, -1, -1) & 1) + 2 * (g[:, :, 1:] >> np.arange(7, -1, -1) & 1)      # 2 bits por ponto
    s = ["// Feito por ferramentas/creditos.py", '#include <genesis.h>', f"const u8 cred_texto[{len(cod)}] = {{{','.join(map(str, cod))}}};",
         f"const u16 cred_bloco[{len(ini)}] = {{{','.join(map(str, ini))}}}; const u8 cred_blocos = {min(255, len(ini))};",
         "const u8 cred_cores[] = {" + ",".join(map(str, sorted({na_paleta(c) for a in VARIANTES for c in a}))) + ", 0};      // os lugares da paleta 3 que o texto usa: a luz da cena nao os tinge (tela.c)", f"const u32 cred_letras[{len(VARIANTES)}][{N_LETRAS}][8] __attribute__((aligned(4096))) = {{"]      # alinhado: a copia para o video nao pode atravessar um pedaco de 128 KB
    for a in VARIANTES:
        t = np.array([0] + [na_paleta(c) for c in a])[v]; s.append("{" + ",".join("{" + ",".join("0x" + "".join("%X" % x for x in l) for l in q) + "}" for q in t) + "},")
    (RAIZ / "src/creditos_dados.c").write_text("\n".join(s) + "\n};\n", "utf8", newline="\n"); print("creditos:", len(cod), "letras em", len(ini), "blocos; cores", [na_paleta(c) for c in (B, C, E)])


def tem_janela(n):
    """A cena toda na tela de baixo (em cima so a camada 3) e um FE no roteiro: so se ve o que esta dentro da forma."""
    from rom import Cena, Roteiro
    try: z = Cena(n); return z.cabecalho[4] & 15 == 4 and any(i[0] == 0xFE for i in Roteiro(z.roteiro).cmd.values())
    except Exception: return False


def cortina():
    """As cenas que abrem com a cortina de borda rasgada (FF 92 e 93): a luz da entrada espera por ela (cortina.c)."""
    from rom import Cena, Roteiro
    r = []
    for n in range(512):
        try: r += [n] * any(i[0] == 0xFF and i[1] in (0x92, 0x93) for i in Roteiro(Cena(n).roteiro).cmd.values())
        except Exception: continue
    j = [n for n in range(495) if tem_janela(n)]
    (RAIZ / "src/cortina_cenas.h").write_text("// gerado por ferramentas/creditos.py\nstatic const u16 COM_CORTINA[] = {" + ", ".join(map(str, r)) + "};\n")
    (RAIZ / "src/janela_cenas.h").write_text("// gerado por ferramentas/creditos.py\nstatic const u16 COM_JANELA[] = {" + ", ".join(map(str, j + [0xFFFF])) + "};\n")


if __name__ == "__main__": grava(); cortina()

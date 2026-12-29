"""O menu, as lojas, a troca do grupo, o nome e os arquivos salvos tirados da ROM: o codigo do original (C2:8000 a FE0A) vira linguagem do 68000, inteiro.
Quem traduz e traduz_regras.py; aqui ficam as entradas (as telas e as tarefas), os cortes (o que fala com o video, o som, o controle e a memoria do cartucho) e a memoria.
O que desenha e src/menu_tela.c. O arquivo gerado e codigo do jogo: nunca vai para o GitHub.
uso: python ferramentas/menu_regras.py [so_traduz | so_regras]"""
import json, os, re, subprocess, sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
ROM = (R / "dados_privados/rom.sfc").read_bytes()
W = lambda a: ROM[a & 0x3FFFFF] | ROM[(a & 0x3FFFFF) + 1] << 8
MODOS = {0: 2, 1: 4, 2: 6, 3: 5, 4: 4, 5: 3, 6: 4, 7: 3, 0xB: 4, 0xC: 9, 0xD: 5, 0xE: 4}          # quantas etapas tem cada tela (C2:8292)
TAREFAS = [0xE91B, 0x83BD, 0x89F2, 0x8A45, 0x8AB2, 0x8AF5, 0x8BB8, 0x9016, 0xCBBF, 0xCEC2, 0xF9B2, 0xFA9F]      # comecam com M=0 X=0
TAREFAS += [0xFA06]; TAREFAS[9] = 0xCECE
CORTES = {0xC2821E: "mt_espera", 0xC2822B: "mt_espera_n", 0xC28216: "mt_acaba", 0xC282B2: "mt_sai", 0xC28320: "mt_recomeca", 0xC2832F: "mt_recomeca",
          0xC2940D: "mt_limpa", 0xC2968D: "mt_letras", 0xC29512: "mt_zera", 0xC29542: "mt_copia_ff", 0xC28663: "mt_video", 0xC286A9: "mt_cores", 0xC284D2: "mt_controle",
          0xC2F3CA: "mt_bonecos", 0xC2F422: "mt_boneco", 0xC2F566: "mt_bonecos_volta", 0xC2F588: "mt_bonecos_some", 0xC2F13F: "mt_decimal", 0xC25E36: "mt_letra",
          0xC70004: "mt_som", 0xC30002: "mt_abre", 0x7E9690: "mt_copia_pronta", 0xC2CE2A: "mt_troca_some",
          0xC2C511: "mt_janela", 0xC29875: "mt_itens", 0xFFF548: "mt_numeros", 0xFFF9C4: "mt_confere", 0xFFFBE7: "mt_soma", 0xFFF7D9: "mt_algarismos",
          0xC2EC93: "mt_cor_linhas", 0xC2ECC2: "mt_cor_linha", 0xC2ECAC: "mt_cor_duas", 0xC2EF97: "mt_poe_letra", 0xC2F1DA: "mt_poe_numero", 0xC2D306: "mt_desloca",
          0xC2EE23: "mt_borda", 0xC2EE58: "mt_lados", 0xC2EE7F: "mt_miolo", 0xC2EF2B: "mt_retangulo"}     # estas, so pela velocidade: a mesma conta, sem passar byte a byte
RAIZES = {"mt_inicia": (0xC28096, 0, 0), "mt_janela_cores": (0xC2ED08, 1, 0), "mt_apaga": (0xC283CA, 1, 0), "mt_mata": (0xC28255, 1, 0), "mt_troca_estado": (0xC2834D, 1, 0), "mt_refaz": (0xC299B2, 1, 0), "mt_limpa_itens": (0xC29988, 1, 0), "mt_golpes_menu": (0xFFF813, 1, 0)}


def entradas():
    e = {n: v for n, v in RAIZES.items() if v[0] not in CORTES}
    for m, n in MODOS.items():
        for k in range(n):
            a = W(0xC20000 | W(0xC28292 + 2 * m) + 2 * k)
            if 0xC20000 | a not in CORTES: e[f"tela_{a:04X}"] = (0xC20000 | a, 1, 0)
    for a in TAREFAS: e[f"tarefa_{a:04X}"] = (0xC20000 | a, 0, 0)
    return e


def chronoret():        # os nomes de fora ficam fora: daqui so saem numeros (tamanho das tabelas de saltos e onde comeca cada rotina)
    f = Path(__file__).with_name("menu_regras.json")       # guardado: quem monta em casa nao precisa da referencia
    if f.exists(): return tuple(json.loads(f.read_text()))
    b = R.parent / "reference"; ini, tab = [], {}
    for arq, bk in (("bankC2/bankC2.asm", 0xC2), ("bankFF/bankFF.asm", 0xFF)):
        s = (b / arq).read_text("utf8"); onde = {m[2]: int(m[1], 16) for m in re.finditer(r"^; \$" + f"{bk:02X}" + r":([0-9A-F]{4}) — (\w+)", s, re.M)}
        ini += [bk << 16 | a for a in onde.values()]
        for n in set(re.findall(r"^\s+J(?:SR|MP) \((\w+),X\)", s, re.M)):
            m = re.search(rf"^{n}:.*?\n((?:\s*(?:;.*)?\n|\s+dw .*\n)+)", s, re.M)
            if m and n in onde: tab[f"{bk << 16 | onde[n]:06X}"] = sum(len(l.split(";")[0].split("dw", 1)[1].split(",")) for l in m[1].splitlines() if re.match(r"\s+dw ", l))
    r = sorted(a & 0x3FFFFF for a in ini), tab; f.write_text(json.dumps(r)); return r


# os trechos que rodam com a pagina direta fora de 0. FF:F958 (as pedras: que tecnicas de tres o grupo pode usar) faltava, e o menu ligava as cinco ao acaso [CERTO: 29/12/2026]
PAGINAS = [["C28C41", "C28D63", 0x400], ["C28D8F", "C28E2D", 0x400], ["FFF960", "FFF9B8", 0x400], ["C257E0", "C26231", 0x200], ["C2BA20", "C2BA2C", 0x19C0], ["C2CAA3", "C2CAB7", W(0xC2CAA0)]]


def traduz():
    (R / "out/menu").mkdir(exist_ok=True, parents=True); ini, tab = chronoret()
    (R / "out/menu/exec.json").write_text(json.dumps(sorted(ini) + [0x240000 + 0, 0x120000]))
    menu = dict(tabelas=tab, dps=PAGINAS,
                saltos={"C2EFD0": [[0xC20000 | W(0xC2EFD4 + 2 * k) for k in range(16)], 0xC2EFD3]})
    a = [f"{e:06X}={n}" for e, n in CORTES.items()] + [f"{e:06X}:{m}{x}" for e, m, x in entradas().values()]
    r = subprocess.run([sys.executable, str(R / "ferramentas/traduz_regras.py"), str(R / "out/menu/menu"), *a], capture_output=True, text=True, cwd=R,
                       env=dict(os.environ, EXEC=str(R / "out/menu/exec.json"), MENU=json.dumps(menu), LISTA=str(R / "out/menu/lista.txt")))
    if r.returncode or r.stderr: sys.exit("menu: " + r.stderr[-900:])
    print(r.stdout.strip()[:3000])


# ------------------------------------------------------------------ os desenhos: a mesma arrumacao que o original faz ao abrir (C2:968D e FF:F548)
def video():
    """(memoria de video do SNES com o menu aberto, os 0x1100 bytes que a tela de tecnicas, lojas e troca poe em 1000)"""
    ff = lambda a, n: bytearray(ROM[0x3F0000 | a:(0x3F0000 | a) + n]); v = bytearray(0x10000)
    def ou(b, t, n, planos):                                    # os planos de cima = OU dos de baixo
        for k in range(t * 32, (t + n) * 32, 2):
            if k & 16: continue
            a = b[k] | b[k + 1]
            if planos == 4: b[k + 17] = a | b[k + 16]           # so o plano 3
            if planos == 6: b[k + 16] = b[k + 17] = a
            if planos == 2: b[k + 16], b[k + 17] = a, 0
        return b
    f2 = bytearray(0x200) + ff(0x8E60, 0xE00); f2[0x300:0x400] = ff(0xC9FC, 0x100)          # letras de 2 bits
    v[0xE000:0xF000] = f2 + bytearray(0x1000 - len(f2))
    t = bytearray(0x2000)
    for k in range(0x10, 0x100): t[32 * k:32 * k + 16] = f2[16 * k:16 * k + 16]
    ou(t, 0x2F, 1, 2); ou(t, 0xD4, 10, 2); v[0:0x2000] = t
    b = ff(0xD5E4, 0x600); p = 0xDBE4
    for k in range(0x95):
        b += ff(p, 16); p += 16
        for j in range(8): b += bytes([ROM[0x3F0000 | p], 0]); p += 1
    ou(b, 0x30, 8, 4); v[0x2000:0x32A0] = b[:0x12A0]            # 1000: 0x1300 bytes, os ultimos 0x60 da memoria de antes
    w = ff(0x9E10, 0x1400) + b[0x88 * 32:0x95 * 32]; w += bytearray(0x2000 - len(w)); ou(w, 0, 0xA4, 4)
    v[0x4020:0x4020 + 0x1F80] = ff(0, 0x1F80); v[0x6000:0x8000] = w; v[0x3C00:0x3F80] = ff(0xE55C, 0x380)
    o = bytearray(0x1000); e = b[0x70 * 32:0x7C * 32]; o[4 * 32:16 * 32] = e; o[0x14 * 32:0x20 * 32] = b[0x7C * 32:0x88 * 32]
    o[0x400:0x800] = o[:0x400]; ou(o, 0x20, 0x20, 4)
    for k, d in enumerate((0x20, 0x30, 0x22, 0x32)): o[d * 32:d * 32 + 64] = ff(0x9CF0 + 64 * k, 64)
    ou(o, 0x20, 4, 6); ou(o, 0x30, 4, 6); v[0x8000:0x8800] = o[:0x800]
    g = ff(0xCAFC, 160); u = bytearray(0x1200)                  # numeros de dois algarismos num desenho so
    for k in range(110):
        for j in range(16): u[32 * k + j] = g[16 * (k % 10) + j] | (g[16 * (k // 10) + j] << 5 & 255 if k < 100 else 0)
    s = bytes(16) + g[16:48]
    for k in range(30):
        for j in range(16): u[0xDC0 + 32 * k + j] = (s[16 * (k // 10) + j] << 2 | g[16 * (k % 10) + j] >> 3 & 3) & 255
    u[0xDC0:0xDD0] = bytes(16)
    return v, u[:0x1100]


# ------------------------------------------------------------------ a memoria: tres pedacos que no menu estao livres (a memoria da fita, a das letras da caixa e a das trocas de cor), de tras para a frente
BANCO_MENU, BANCO_ARTE = 12, 13
FITA = [(0, 0x120), (0x200, 0x320), (0x400, 0x420), (0x4A0, 0x4AA), (0x4C0, 0x510), (0x700, 0x920), (0xA00, 0xA04), (0xC00, 0xFE0), (0x1000, 0x1060), (0x1800, 0x1A80), (0x1E00, 0x1E04), (0x21BA, 0x221A), (0x2400, 0x2600),
        (0x2980, 0x29B0), (0x2C20, 0x2CC0), (0x2E00, 0x5E00), (0x9080, 0x9400), (0x9B76, 0xA022)]
TEXTO = [(0x5E00, 0x6500), (0x6E00, 0x8000), (0x9480, 0x9B30), (0x27C, 0x2A4), (0x2860, 0x2880)]           # os dois ultimos so vao para o arquivo salvo: o voo da Epoch e o fim da ficha 7
FICAM = [(0x2600, 0x2860), (0x2880, 0x2882)]                    # as fichas dos herois: as mesmas da luta (regras.py)
CABE = (18432, 8320)
# O que o menu so le e e sempre igual mora na ROM (menu_fixos): o controle 2 (0420) e o golpe de cada heroi nas tecnicas de dois e de tres (1600 a 17FF)
FIXOS = [(0x420, 0x422), (0x1600, 0x1800)]
# O codigo le de uma base que fica fora do pedaco, e o indice a leva para dentro: base -> o pedaco onde ela cai. Sem isto a conta saia da memoria do menu [CERTO: 29/12/2026, C2:CCC0, C2:BC44 e C2:8307]
BASES = {0x297F: 0x2980, 0x1607: 0x1600, 0x3F6: 0x4A0}


def fixos():
    """Os bytes de FIXOS, em ordem. 1640 em diante e a conta de FF:F8BD a F957, que so depende da ROM: 1640 + heroi * 64 + tecnica - 57 = o golpe que a tecnica gasta."""
    m = {a: 0 for i, f in FIXOS for a in range(i, f)}; p = 0x1640
    for g in range(15):
        x = 6 * g; a, b = W(0xCC24B3 + 3 * g) >> 8, W(0xCC24B4 + 3 * g) >> 8
        for _ in range(3):
            m[p + a * 64] = ROM[0x0C28DB + x]; m[p + b * 64] = ROM[0x0C28DC + x]; x += 2; p += 1
    k = 0
    for g in range(15):
        for h in range(8):
            if ROM[0x0C2979 + g] << h & 0x80: m[p + h * 64] = ROM[0x0C2935 + k]; k += 1
        p += 1
    return bytes(m[a] for i, f in FIXOS for a in range(i, f))


def pagina_sem_trecho(c):
    """As trocas de pagina direta (PEA + PLD) do codigo traduzido que nao estao em PAGINAS: a rotina leria e escreveria 0xx no lugar de 4xx."""
    r, l = [], 0
    for m in re.finditer(r"L_([0-9A-F]{6})_\d\d:|PUSHW\((0x[0-9A-F]+)\);\s*S\+=2", c):
        if m[1]: l = int(m[1], 16)
        elif int(m[2], 16) and not any(d == int(m[2], 16) and l <= int(a, 16) <= l + 0x40 for a, _, d in PAGINAS): r.append((hex(l), m[2]))
    return r


def fora_do_mapa(c, base):
    """Os enderecos escritos no codigo traduzido que nao caem em pedaco nenhum da memoria do menu: tem de ser nenhum."""
    e = {int(x, 16) for x in re.findall(r"\b(?:RB|RW|WB|WW)X?\((0x[0-9A-F]+)\b", c)}
    return sorted(hex(a) for a in e if a < 0x10000 and not any(i <= a < f for i, f, *_ in base))
TABELAS = [(0xC0FE00, 0xC10000), (0xC25C00, 0xC26240), (0xC28000, 0xC2FE10), (0xCC0000, 0xCC4400), (0xCD6C00, 0xCD6D80), (0xD14B00, 0xD14E00), (0xDEFA00, 0xDF0000), (0xE40000, 0xE40300), (0xE42A00, 0xE42B00), (0xE4FFE0, 0xE4FFF0), (0xFF1900, 0xFF1930), (0xFF1F80, 0xFF2060), (0xFF9C70, 0xFF9E10), (0xFF2C00, 0xFF5060), (0xFFB000, 0xFFFE00)]


# Dentro das tabelas acima: codigo do SNES que o tradutor ja leu (ou refeito a mao) e desenhos que saem prontos em menu_arte.c. O menu nunca le estes trechos (endereco:bytes;
BURACOS = [(int(x[:6], 16), int(x[7:])) for x in """C25C00:40 C25C30:48 C25C6A:64 C25CB2:80 C25D24:356 C25F08:120 C25F90:72 C2614C:244 C28096:250 C2824A:34 C282B2:110 C2834E:184 C28664:268 C28792:276 C288D8:118 C28954:136 C289E4:178 C28A98:450 C28C76:360 C28DE4:788 C290FC:222 C291EC:130 C29276:666 C29512:248 C2968E:828 C299CE:406 C29B90:152 C29C32:1684 C2A2CE:236 C2A3E2:200 C2A4B0:402 C2A64E:952 C2AA40:466 C2AC1E:796 C2AF42:258 C2B04C:162 C2B0FA:66 C2B14A:458 C2B31C:54 C2B35E:442 C2B520:1530 C2BB20:544 C2BD6C:354 C2BEDE:80 C2BF3E:192 C2C018:494 C2C210:172 C2C300:282 C2C43A:190 C2C512:54 C2C550:86 C2C5B4:108 C2C628:382 C2C7AC:694 C2CA68:112 C2CAE2:744 C2CDE4:138 C2CE9E:54 C2CEDC:84 C2CF38:268 C2D066:306 C2D1A0:392 C2D32C:306 C2D468:76 C2D4BC:52 C2D4F8:32 C2D52C:1288 C2DA3E:346 C2DBA0:212 C2DC7C:416 C2DE22:418 C2DFD0:524 C2E1EE:170 C2E2A0:670 C2E546:196 C2E614:630 C2E892:130 C2E91C:96 C2E984:84 C2E9E2:60 C2EA28:174 C2EAFA:606 C2ED78:380 C2EF06:206 C2EFF4:390 C2F1DA:48 C2F228:84 C2F28E:212 C2F364:484 C2F566:240 C2F906:712 C2FCB2:344 FFB000:528 FFC9FC:416 FFD5E4:6692 FFF548:426 FFF716:66 FFF7DA:374 FFF958:98 FFF9C4:182 FFFAA4:284 FFFBE8:110""".split()]


def recheio(tabelas, desenhos):
    """Arruma nos trechos mortos: tabelas {nome: bytes} (as que couberem, das maiores para as menores, sem tirar o lugar dos desenhos) e desenhos [32 bytes].
    -> onde ficou cada desenho (metade da distancia ao comeco de menu_dados), as tabelas que ficaram de fora; grava out/menu/recheio.json para gera()"""
    ini, p = {}, 0
    for i, f in TABELAS: ini[i] = p; p += f - i + 1 & ~1
    def lugar(a): i = next(i for i, f in TABELAS if i <= a < f); return ini[i] + a - i
    livre = sorted([lugar(a), n & ~1] for a, n in BURACOS); poe, nomes = {}, {}; cabem = lambda: sum(n // 32 for _, n in livre)
    for nome, b in sorted(tabelas.items(), key=lambda t: -len(t[1])):
        n = len(b) + 1 & ~1; q = sorted((x for x in livre if x[1] >= n), key=lambda x: x[1])
        for x in q:
            antes = x[:]; x[0] += n; x[1] -= n
            if cabem() >= len(desenhos): poe[antes[0]] = b.hex(); nomes[nome] = antes[0]; break
            x[:] = antes
    refs = []; vagas = [a + 32 * k for a, n in livre for k in range(n // 32)]; assert len(vagas) >= len(desenhos), (len(vagas), len(desenhos))
    for a, d in zip(vagas, desenhos): poe[a] = d.hex(); refs.append(a >> 1)
    (R / "out/menu").mkdir(exist_ok=True, parents=True); (R / "out/menu/recheio.json").write_text(json.dumps(dict(poe=poe, nomes=nomes)))
    print(f"menu: {len(desenhos)} desenhos e {sorted(nomes)} nos trechos mortos ({sum(len(x) // 2 for x in poe.values())} de {sum(n for _, n in BURACOS)} bytes)"); return refs, {n: b for n, b in tabelas.items() if n not in nomes}


def rebate(c):          # {funcao: corpo}
    return dict(re.findall(r"static void (f_\w+)\(void\)\{(.*?)\n\}", c, re.S))


def gera():
    global TABELAS
    traduz(); c = (R / "out/menu/menu.c").read_text()
    from junta_regras import junta, tira_pilha          # as bandeiras que ninguem usa, a pilha do SNES e os trechos repetidos: metade do codigo
    assert not re.search(r"\bg[NZCV]\b", (R / "src/menu_tela.c").read_text(encoding="utf8").split("#undef gV", 1)[1]), "menu_tela.c le bandeiras do codigo traduzido: passar em le_fora"
    assert not (x := pagina_sem_trecho(c)), ("menu: pagina direta sem trecho", x)
    c, r = tira_pilha(c); print("menu:", r); c, r = junta(c, int(os.environ.get("JUNTA", "300"))); print("menu:", r)
    base, u = [], []
    for reg, L in ((0, FITA), (1, TEXTO), (2, FICAM)):
        t = 0
        for i, f in L: base.append((i, f, t, reg)); t += f - i
        u.append(t)
    assert u[0] <= CABE[0] and u[1] <= CABE[1], u
    t = 0
    for i, f in FIXOS: base.append((i, f, t, 3)); t += f - i
    fx = fixos(); assert len(fx) == t
    na_memoria = [b for b in base if b[3] < 3]                      # o que e escrito a mao so conhece a memoria de verdade
    for b, i in BASES.items(): _, f, p, r = next(x for x in base if x[0] == i); base += [(b, b + 1, p + b - i, r)] if not i <= b < f else []
    nome = ("RM", "RT", "RF", "RC")
    onde = lambda b: "(" + "".join(f"(a) >= 0x{i:X} && (a) < 0x{f:X} ? {nome[r]} - {p} + 0x{i:X} : " for i, f, p, r in b) + "lixo + 1 + (a))"
    exp = onde(base); assert not (x := fora_do_mapa(c, base)), ("menu: endereco fora da memoria do menu", x)
    # a prova (PROVA_MENU): todo acesso com indice passa pela procura, e o que cair fora do pedaco da base e anotado
    o = [f"""// gerado por ferramentas/menu_regras.py a partir da ROM do jogo: nao publicar
#include <genesis.h>
#include "menu_tela.h"
register u8 *M __asm__("a5");
typedef u16 __attribute__((may_alias)) pm16;
#define RM M
#define RT ((u8 *)menu_texto + {u[1]} - 1)
#define RF (regras_fica + {u[2]} - 1)
#define RC ((u8 *)menu_fixos + {len(fx)} - 1)
#define SEC __attribute__((section(".banco{BANCO_MENU}c")))
#define SED __attribute__((section(".banco{BANCO_MENU}")))
#define ONDE(a) {exp}
const u8 SED menu_fixos[{len(fx)}] = {{{','.join(map(str, fx[::-1]))}}};
"""]
    rom = "".join(f"extern const u8 rom_{i:06X}[{f - i}];\n" for i, f in TABELAS)
    o.append(rom + "#define TAB(a) (" + "".join(f"(a) >= 0x{i:X} && (a) < 0x{f:X} ? rom_{i:06X} - 0x{i & 0xFFFF:X} : " for i, f in TABELAS) + "(const u8 *)0)")
    o.append(CABECA)
    c = re.sub(r"(0x[0-9A-F]+)\+X\b", r"\1 + X", c.replace("static void f_", "static void SEC f_").replace("static void __attribute__((noinline, noclone)) u_", "static void SEC __attribute__((noinline, noclone)) u_"))
    c = re.sub(r"\bL([BW])X\((0x(?:E4|C2|CC|CD|DE|FF|D1|C0)[0-9A-F]{4}),(\w+)\)", lambda m: f"L{m[1]}X({m[2]},{m[3]})" if any(i <= int(m[2], 16) < f for i, f in TABELAS) and int(m[2], 16) & 0xFFFF else f"RD{m[1]}((u32)({m[2]} & 0xFF0000) | (u16)(({m[2]} & 0xFFFF) + {m[3]}))", c)
    c = re.sub(r"\bL([BW])\((0x[0-9A-F]{6})\)", lambda m: m[0] if any(i <= int(m[2], 16) < f for i, f in TABELAS) else f"RD{m[1]}({m[2]})", c)
    c, k1 = re.subn(r"(L_C2EF8F_10: GUARDA; )mt_poe_letra\(\)", r"\1mt_poe_letras()", c); c, k2 = re.subn(r"(L_C2F056_10: AL=0xFF;\s*GUARDA; )mt_poe_letra\(\)", r"\1mt_poe_vazias()", c); assert k1 >= 1 and k2 >= 1, (k1, k2)      # as letras seguidas, numa chamada so
    c = c.replace("RBDL(", "RDB(").replace("RWDL(", "RDW(").replace("WBDL(", "WDB(").replace("WWDL(", "WDW(")
    o.append(c)
    e = entradas(); fn = lambda v: f"f_{v[0]:06X}_{v[1]}{v[2]}"
    for n, v in e.items():
        if n.startswith("mt_"): o.append(f"void SEC {n}_(void) {{ {fn(v)}(); }}")
    # etapas de cada tela: tela * 16 + etapa -> rotina (NULL: Menu_Exit); tarefas: endereco -> rotina
    L = []
    for m in range(16):
        for k in range(MODOS.get(m, 1 if m == 15 else 0)):
            a = 0xC20000 | (W(0xC20000 | W(0xC28292 + 2 * m) + 2 * k)); L.append(f"[{16 * m + k}] = {CORTES[a] if a in CORTES else f'f_{a:06X}_10'}")
    o.append("void (*const SED menu_etapas[256])(void) = {" + ", ".join(L) + "};")
    o.append("const MenuTarefa SED menu_tarefas[] = {" + ", ".join(f"{{0x{a:X}, {fn(e[f'tarefa_{a:04X}'])}}}" for a in TAREFAS) + ", {0, NULL}};")
    # o mapa, tambem para o que e escrito a mao
    tab = ", ".join(f"{{0x{i:X}, 0x{f - 1:X}, {p}, {r}}}" for i, f, p, r in sorted(na_memoria, key=lambda b: b[1] - b[0], reverse=True))
    (R / "src/menu_mapa.h").write_text(f"// gerado por ferramentas/menu_regras.py: onde cada endereco da memoria do SNES mora no menu\n#define MENU_FITA {u[0]}\n#define MENU_TEXTO {u[1]}\n#define MENU_ONDE(a) {onde(na_memoria).replace('RM -', 'menu_base -').replace('RT -', f'((u8 *)menu_texto + {u[1]} - 1) -').replace('RF -', f'(regras_fica + {u[2]} - 1) -')}\n#define MENU_REGIOES {{{tab}}}\n#define MENU_ROM {{{', '.join(f'{{0x{i:X}, 0x{f:X}, rom_{i:06X}}}' for i, f in TABELAS)}}}\n{rom}")
    q = json.loads((R / "out/menu/recheio.json").read_text()); blob, asm = bytearray(), []          # as tabelas da ROM seguidas; por cima dos trechos mortos, o que arte() pos la
    for i, f in TABELAS: asm.append(f".globl rom_{i:06X}\\n.set rom_{i:06X}, menu_dados+{len(blob)}\\n"); blob += ROM[i & 0x3FFFFF:(i & 0x3FFFFF) + f - i]; blob += bytes(len(blob) & 1)
    for a, b in q["poe"].items(): b = bytes.fromhex(b); blob[int(a):int(a) + len(b)] = b
    asm += [f".globl {n}\\n.set {n}, menu_dados+{a}\\n" for n, a in q["nomes"].items()]
    dados = [f"const u8 menu_dados[{len(blob)}] __attribute__((section(\".banco{BANCO_MENU}\"), aligned(2))) = {{{','.join(map(str, blob))}}};", "__asm__(" + "\n".join(f'"{x}"' for x in asm) + ");"]
    fim = R / "out/menu/menu_rom.c"; fim.write_text("\n".join(o) + "\n" + "\n".join(dados) + "\n")
    g = Path(os.environ.get("GDK", R.parent / "ferramentas/SGDK-2.11")); amb = dict(os.environ, PATH=str(g / "bin") + os.pathsep + os.environ["PATH"])
    s = subprocess.run([str(g / "bin/gcc.exe"), f"-B{g}/bin/", "-m68000", os.environ.get("OPT", "-Os"), *os.environ.get("MEDIR", "").split(), "-fomit-frame-pointer", "-fno-builtin", "-ffixed-a5", f"-I{R}/src", f"-I{g}/inc", f"-I{g}/res", "-w", "-S", str(fim), "-o", str(R / "src/menu_rom.s")], capture_output=True, text=True, env=amb)
    if s.returncode: sys.exit("menu: " + s.stderr[:2500])
    f = R / "src/menu_rom.s"; f.write_text("".join(l + "\n" for l in f.read_text(encoding="latin1").splitlines() if not l.startswith("|")), encoding="latin1")
    print(f"menu: memoria {u}; tabelas {sum(f - i for i, f in TABELAS)} bytes")


# ------------------------------------------------------------------ a arte no formato do Mega (src/menu_arte.c): desenhos com os indices do SNES, ja um ponto por meio byte
E4 = lambda o: 0xE40000 | o
def desenho(b, bpp=4):          # um 8x8 do SNES -> 8 longos
    r = []
    for y in range(8):
        v = 0
        for x in range(8):
            v = v << 4 | sum((b[2 * y + 16 * (k >> 1) + (k & 1)] >> (7 - x) & 1) << k for k in range(bpp))
        r.append(v)
    return r
def vira(d): return [int(f"{v:08x}"[::-1], 16) for v in d]
def cor5(a): v = W(a) if isinstance(a, int) else a[0]; return (v & 31, v >> 5 & 31, v >> 10 & 31)
TOM = [x * 31 / 255 for x in (0, 49, 87, 119, 146, 174, 206, 255)]      # o brilho de cada um dos 8 tons do Mega (a curva do VDP, medida na tela), na escala de 0 a 31
MD512 = [(r, g, b) for r in range(8) for g in range(8) for b in range(8)]
# a tela de estado ja aberta, para dar peso as cores: o degrade de cada linha (0 a 15), em trechos de 4 linhas
DEGRADE = [8] * 4 + [0] * 3 + [1] * 3 + [2] * 3 + [3] * 3 + [4] * 3 + [5] * 3 + [6] * 3 + [8] + [7] * 2 + [8] * 2 + [9] * 3 + [10] * 4 + [11] * 2 + [12] * 5 + [13] * 3 + [14] * 3 + [15] * 3 + [10] * 4
def lab(c):                     # cor 0 a 255 -> como o olho ve (CIE Lab), depois de somar a luz de verdade
    import numpy as np
    m = c @ np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]).T / np.array([.9505, 1, 1.089]); f = np.where(m > .008856, np.cbrt(np.maximum(m, 1e-9)), 7.787 * m + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
FRACO = 1.1
def cores_janela(s):            # as 15 cores da linha das janelas no estilo s, e as tabelas [claridade][luz 0 a 15][linha par ou impar][indice] -> (ponto da esquerda, da direita)
    """O Mega tem 8 tons por cor e o SNES 32: cada cor do SNES vira uma mistura de ate tres do Mega em blocos de 4 pontos (A B / D A). A paleta e a que da o menor erro visto pelo olho no conjunto da tela:
    a media da luz tem de bater em claridade e em matiz, e os pontos da mistura tem de ser parecidos entre si (sem isso o papel bege virava pontos cinza e laranja, e a janela azulada, cinza com pontos azuis).
    PESO (claridade, matiz) diz quanto a trama incomoda: na janela, que e escura e lisa, pontos claros e escuros aparecem muito e pontos de outro matiz quase nada; no papel claro e o contrario."""
    import numpy as np
    from collections import defaultdict
    ps, p7 = [cor5(0xFFB210 + 16 * s + 2 * k) for k in range(8)], [cor5(0xFFCBC4 + 2 * k) for k in range(16)]; graus = [8 - k for k in range(9)] + [-k for k in range(1, 8)]
    b = ROM[0x3F9E10 + 0x280 * s:][:0x280]; usa = [0] * 8; miolo = set()     # quantos pontos de cada cor ha nos 20 desenhos da janela (o miolo, 12 a 19, conta mais)
    for t in range(20):
        for v in desenho(b[32 * t:32 * t + 32]):
            for k in range(8):
                usa[v >> 4 * k & 7] += 24 if t >= 12 else 1
                if t >= 12: miolo.add(v >> 4 * k & 7)
    # Desenho do fundo mais fraco que meio degrau do Mega (4,4 de 31) nao tem como sair: virava mancha preta e azulada em cada passo do degrade. Nesses estilos o fundo vai liso, e a trama serve so ao degrade.
    um = sum(usa[j] for j in miolo); media = [sum(usa[j] * ps[j][z] for j in miolo) / um for z in range(3)]; vai = sum(usa[j] * max(abs(ps[j][z] - media[z]) for z in range(3)) for j in miolo) / um; fraco = vai < FRACO; print("  janela", s, "desenho do fundo: %.2f de 31" % vai, "liso" if fraco else "")
    meia = lambda i, cl, n: tuple(round(4 * sum(usa[j] * max(0, min(31, (ps[j][z] >> 1 if cl else ps[j][z]) + n)) for j in miolo) / um) / 4 for z in range(3))
    tot = sum(usa); junto, peso, liso, borda, cheia = {}, defaultdict(float), set(), set(), set()
    for cl in (0, 1):
        for g, n in enumerate(graus):
            for i in range(1, 8):
                c = junto[cl, g, 8 + i] = meia(i, cl, n) if fraco and i in miolo else tuple(max(0, min(31, (x >> 1 if cl else x) + n)) for x in ps[i]); peso[c] += (28000 if not cl else 4000) * usa[i] / tot * (.6 * DEGRADE.count(g) / len(DEGRADE) + .4 / 16) + 4
                if i == 1: liso.add(c)                                      # a moldura tem 1 ponto de largura: mistura vira pontilhado
                (cheia if i in miolo else borda).add(c)                     # as outras cores que so a moldura usa: mistura, so de tons vizinhos
    for i, q in ((10, 1500), (11, 11000), (12, 10000), (13, 1500), (14, 110), (1, 300), (2, 300), (6, 2500), (7, 300)): junto[7, 0, i] = p7[i]; peso[p7[i]] += q        # o papel de parede (10 a 14) e a barra dos icones
    papel = {p7[i] for i in range(10, 15)}; alvo = list(peso); w = np.array([peso[c] for c in alvo], np.float32); so = np.array([c in liso for c in alvo]); PESO = [(1, .2) if c in borda and c not in cheia else (.5, .2) if c in papel else (.12, .05) if fraco else (.5, .05) for c in alvo]; rui, ruc = np.array(PESO, np.float32).T; luz = lambda c: np.where(c <= 10.3, c / 255 / 12.92, ((c / 255 + .055) / 1.055) ** 2.4)
    LL = luz(np.array([[round(TOM[x] * 255 / 31) for x in m] for m in MD512], float)); LB = lab(LL); T = lab(luz(np.array(alvo, float) * 255 / 31))
    def erro(Q):                                                            # [cor][mistura]: os pontos A A B D
        c = LL[Q]; M = lab((2 * c[:, 0] + c[:, 1] + c[:, 2]) / 4); l = LB[Q]; m = (2 * l[:, 0] + l[:, 1] + l[:, 2]) / 4; v = (2 * (l[:, 0] - m) ** 2 + (l[:, 1] - m) ** 2 + (l[:, 2] - m) ** 2) / 4
        return (((T[:, None] - M[None]) ** 2).sum(-1) + rui[:, None] * v[:, 0] + ruc[:, None] * (v[:, 1] + v[:, 2]) + 1e4 * so[:, None] * ((Q[:, 0] != Q[:, 1]) | (Q[:, 0] != Q[:, 2]))).astype(np.float32)
    D = ((LB[None] - T[:, None]) ** 2).sum(-1); K = np.array(sorted({0, 1, 2} | {int(x) for r in D for x in np.argsort(r)[:6]} | {int(x) for x in np.argsort(D.T @ w)[:12]})); n = len(K)
    A, B = (z.ravel() for z in np.meshgrid(range(n), range(n), indexing="ij")); C = np.minimum(*(erro(K[np.stack(q, 1)]).reshape(len(alvo), n, n) for q in ((A, B, B), (A, B, A))))
    custo = lambda P: float(C[:, np.array(P)[:, None], np.array(P)].reshape(len(alvo), -1).min(1) @ w); melhor = (1e99, None); sorte = np.random.default_rng(s)
    for tentativa in range(16):
        P = [int(np.flatnonzero(K == 0)[0])]                                # o preto e o ponto vazio: nao gasta cor
        if tentativa > 7:                                                   # a onda da troca de grupo precisa de um azul escuro: se as 8 primeiras nao deram um, ele entra fixo (so o estilo 7)
            if {1, 2} & {int(K[i]) for i in melhor[1]}: break
            if tentativa == 8: solta = melhor[0]; achou = (1e99, None)
            P.append(int(np.flatnonzero(K == 2)[0]))
        fixas = len(P)
        while len(P) < 16:
            resta = [k for k in range(n) if k not in P]; P.append(min(resta, key=lambda k: custo(P + [k])) if tentativa % 8 == 0 or len(P) > 8 else int(sorte.choice(resta)))
        c0, mexe = custo(P), True
        while mexe:
            mexe = False
            for i in range(fixas, 16):
                c, k = min((custo(P[:i] + P[i + 1:] + [k]), k) for k in range(n) if k not in P)
                if c < c0 * (1 - 1e-6): P = P[:i] + P[i + 1:] + [k]; c0 = c; mexe = True
        if tentativa < 8: melhor = min(melhor, (c0, P))
        else: achou = min(achou, (c0, P))
    else: melhor = achou
    P = [0] + sorted((int(K[i]) for i in melhor[1][1:]), key=lambda k: LB[k][0]); assert {1, 2} & set(P)
    tr = np.array([(a, x, d) for a in range(16) for x in range(16) for d in range(x + 1)]); q = erro(np.array(P)[tr]).argmin(1); par = {c: tuple(map(int, tr[q[i]])) for i, c in enumerate(alvo)}
    T_ = [[[[(0, 0)] * 16 for _ in range(2)] for _ in range(16)] for _ in range(2)]; T7 = [[(0, 0)] * 16 for _ in range(2)]
    for (cl, g, i), c in junto.items():
        a, x, d = par[c]
        for y, z in enumerate(((a, x), (d, a))): (T7 if cl == 7 else T_[cl][g])[y][i] = z
    return [MD512[k] for k in P], T_, T7
SOMB = [x * 31 / 255 for x in (0, 27, 49, 71, 87, 103, 119, 130)]                 # os mesmos 8 tons na sombra do Mega (ferramentas/cores.py)
def itens():            # C2:9875: as tabelas que o menu monta dos itens toda vez que abre so dependem da ROM: aqui saem prontas, de tras para a frente como a memoria do menu
    lim = [0, 0x5A, 0x7B, 0x94, 0xBC, 0xF2]; t = [bytearray(242), bytearray(484), bytearray(242), bytearray(242), bytearray(0x94)]
    for i in range(242):
        c = next(k for k in range(5) if i < lim[k + 1])
        A, B = [0xCC0000 | (W(tab + 2 * c) + (i - lim[c]) * ROM[tam + c & 0x3FFFFF] & 0xFFFF) for tab, tam in ((0xFFCF0E, 0xFFCF18), (0xFFCF1D, 0xFFCF27))]; b = lambda a: ROM[a & 0x3FFFFF]
        t[0][i] = b(A) & 0x1E; t[1][2 * i], t[1][2 * i + 1] = b(A + 1), b(A + 2); t[2][i] = b(A + 3) if c < 4 else 0
        t[3][i] = b(A + 4) if c < 3 else b(B + 2) if c == 3 and b(B + 1) & 0x40 else 0
        if i < 0x94: t[4][i] = b(B)
    return b"".join(bytes(x[::-1]) for x in t)


def janela_sombra(sm):          # a tela de nome: (estilo, metade: 0 = luz 0 a 8, 1 = luz 7 a 15) -> 15 cores e as tabelas [0 = na sombra, 1 = normal][luz][linha par ou impar][indice]
    """Na sombra os 15 tons do Mega ficam a meia distancia um do outro, e o fundo das janelas (escuro) sai quase liso. Normal: a moldura e as celulas com letra por cima, que a prioridade da letra tira da sombra."""
    import numpy as np
    s, metade = sm; ps = [cor5(0xFFB210 + 16 * s + 2 * k) for k in range(8)]; graus = [8 - k for k in range(9)] + [-k for k in range(1, 8)]; luz = range(7, 16) if metade else range(9)
    b = ROM[0x3F9E10 + 0x280 * s:][:0x280]; miolo = {(b[32 * t + 16 + 2 * y] >> k & 1) << 2 | (b[32 * t + 2 * y + 1] >> k & 1) << 1 | b[32 * t + 2 * y] >> k & 1 for t in range(12, 20) for y in range(8) for k in range(8)} - {0}
    cor = {(g, i): tuple(max(0, min(31, x + graus[g])) for x in ps[i]) for g in luz for i in range(1, 8)}; Y = np.array([.3, .59, .11])
    T = [np.array([[t[x] for x in m] for m in MD512], float) for t in (SOMB, TOM)]; alvo = [sorted({c for (g, i), c in cor.items() if not e or i in miolo}) for e in (1, 0)]; peso = (1, .5)
    def erros(P, e):
        n = len(P); A, B = np.triu_indices(n); X, Z = np.where(~np.eye(n, dtype=bool)); Q = np.r_[np.c_[A, B, B], np.c_[X, Z, X]]; C = T[e][np.asarray(P)[Q]]; m = (2 * C[:, 0] + C[:, 1] + C[:, 2]) / 4
        v = (2 * (C[:, 0] - m) ** 2 + (C[:, 1] - m) ** 2 + (C[:, 2] - m) ** 2) / 4; vy = (2 * ((C[:, 0] - m) @ Y) ** 2 + ((C[:, 1] - m) @ Y) ** 2 + ((C[:, 2] - m) @ Y) ** 2) / 4; d = np.array(alvo[e], float)[:, None] - m; y = d @ Y
        return 2 * y * y + 2 * ((d[..., 0] - d[..., 1]) ** 2 + (d[..., 1] - d[..., 2]) ** 2 + (d[..., 0] - d[..., 2]) ** 2) + 3 * vy + .6 * v.sum(1), Q
    custo = lambda P: sum(peso[e] * float(erros(P, e)[0].min(1).sum()) for e in (0, 1))
    cand = sorted({int(k) for e in (0, 1) for a in alvo[e] for k in np.argsort(((T[e] - a) ** 2).sum(1))[:4]}); P = [0]
    while len(P) < 15: P.append(min(cand, key=lambda m: custo(P + [m])))
    melhor = custo(P)
    for volta in range(3):
        mudou = False
        for i in range(1, 15):
            c, m = min((custo(P[:i] + P[i + 1:] + [m]), m) for m in cand)
            if c < melhor - 1e-6: P = P[:i] + P[i + 1:] + [m]; melhor = c; mudou = True
        if not mudou: break
    r = []
    for e in (0, 1):
        E, Q = erros(P, e); q = E.argmin(1); par = {}
        for n, c in enumerate(alvo[e]): a, x, d = (int(z) + 1 for z in Q[q[n]]); par[c] = ((a, x), (d, a))
        r.append([[[par.get(cor[g, i], ((0, 0), (0, 0)))[y] if 0 < i < 8 else (0, 0) for i in list(range(8)) + [k for k in range(8)]] for y in (0, 1)] for g in luz])
    return [MD512[k] for k in P], r, sorted(miolo), round(melhor)


def pecas_heroi(hk):            # [(quadro, [(dx, dy, 4 desenhos)...])] dos movimentos que o menu usa
    kind, n = hk; tam = 10 if kind >= 2 else 5; d = ROM[(0xE40000 | (0xF000, 0xF023, 0xF600)[kind]) + tam * n & 0x3FFFFF:][:tam]
    L = lambda a: W(a) | ROM[a + 2 & 0x3FFFFF] << 16
    g = L(E4(W(E4(0xFFE0)) + 3 * d[0])); f = L(E4(W(E4(0xFFE2)) + 3 * d[1])); a = W(E4(W(E4(0xFFE4)) + 2 * d[3])); lado = (W(E4(W(E4(0xFFE4)) + 2 * d[3] + 2)) - a) // 4; t = W(E4(W(E4(0xFFE6)) + 2 * d[3]))
    tc = (1, 2, 3, 6)[d[4] & 3]; gfx = ROM[g & 0x3FFFFF:]
    if kind:
        sys.path.insert(0, str(R / "ferramentas")); import rom; gfx = rom.descomprime(g & 0x3FFFFF)
    us = set()
    for an in ((0, 1, 0xB, 0x10, 0x11, 0x12) if not kind else (0,)):
        for k in range(80 - 4 * an):                            # a lista vai ate o tempo 0; as compridas passam por cima da vaga seguinte
            if not ROM[E4(t + 4 * an + k) & 0x3FFFFF]: break
            us.add(ROM[E4(a + lado + 4 * an + k) & 0x3FFFFF])
    r = []
    for q in sorted(us - {255}):
        b, pc = f + q * 40 * tc, []
        for s in range(4 * tc):
            ds = []
            for j in (0, 8, 1, 9):                              # a ordem do Mega: por coluna
                w = W(b + 2 * ((s >> 2) * 16 + (s & 3) * 2 + j)); z = desenho(gfx[(w & 0x7FF) * 32:][:32]) if w else [0] * 8
                ds += vira(z) if w & 0x4000 else z
            o = b + 32 * tc + 2 * s; x, y = ROM[o & 0x3FFFFF], ROM[o + 1 & 0x3FFFFF]
            pc.append(((x ^ 128) - 128, (y ^ 128) - 128, tuple(ds) if any(ds) else None))
        r.append((q, pc))
    return r, tc


def arte():
    v, u = video(); SE = f'__attribute__((section(".banco{BANCO_ARTE}")))'
    o = ["// gerado por ferramentas/menu_regras.py a partir da ROM do jogo: nao publicar", "#include <genesis.h>", f"// usa o BANCO({BANCO_ARTE})"]
    lon = lambda d: ",".join(f"0x{x:X}" for x in d); tz = lambda b, t: desenho(b[32 * t:32 * t + 32])
    fora = {}; b32 = lambda l: b"".join(x.to_bytes(4, "big") for x in l)           # fora: as tabelas que podem morar nos trechos mortos do codigo do SNES
    fora["ma_b"] = b"".join(b32(tz(u, t)) for t in range(0x88))
    def encaixa(L):                          # linhas de bytes numa fita so, o fim de uma no comeco da outra -> (fita, onde comeca cada uma)
        S = [x for x in dict.fromkeys(L)]
        while len(S) > 1:
            k, i, j = melhor(S, len(L[0]))
            if not k: break
            n = S[i] + S[j][k:]; S = [x for q, x in enumerate(S) if q not in (i, j)] + [n]
        t = b"".join(S); return t, [t.index(x) for x in L]
    def melhor(S, m):
        for k in range(m - 1, 0, -1):
            d = {}
            for j, y in enumerate(S): d.setdefault(y[:k], []).append(j)
            for i, x in enumerate(S):
                for j in d.get(x[-k:], ()):
                    if j != i: return k, i, j
        return 0, 0, 0
    import rom                               # a onda atras da troca de grupo da historia (FF:F677): 96 desenhos em 48 linhas de 128 pontos, mais escuros que a 1a cor do Mega: viram pontos acesos ou nao
    g = rom.descomprime(0x3FE8DC); PAL = [0x1800, 0x1C10, 0x1820, 0x1830, 0x1C40, 0x1850]; CHEIO = [0, 4, 4, 2, 0, 2, 1, 0]; on = []
    for l in range(48):
        L = []
        for x in range(128):
            b = 16 * (16 * (l >> 3) + (x >> 3)) + 2 * (l & 7); c = (g[b] >> (7 - (x & 7)) & 1) | (g[b + 1] >> (7 - (x & 7)) & 1) << 1
            L.append(15 if c and CHEIO[c + 4 * (PAL[l >> 3] >> 10 & 1)] > (0, 2, 3, 1)[(x & 1) | (l & 1) << 1] else 0)
        for s in range(8): M = L[s:] + L[:s]; on += [sum(1 << 7 - x for x in range(8) if M[k + x]) for k in range(0, 128, 8)]
    fora["ma_onda"], de = encaixa([bytes(on[k:k + 16]) for k in range(0, len(on), 16)]); fora["ma_onda_de"] = b"".join(x.to_bytes(2, "big") for x in de)      # 1 = ponto aceso (ma_bit abre os 8 de cada byte); as 384 linhas de 16 bytes encaixadas
    es = []                                  # os desenhos das janelas so usam os pontos 9 a 15: cada par vira um numero de 0 a 48, e as tabelas de cores (ma_jan) ficam com 49 lugares em vez de 256
    par49 = lambda d: [sum((7 * ((x >> k + 4 & 15) - 9) + (x >> k & 15) - 9) << k for k in (24, 16, 8, 0)) for x in d]
    for s in range(8):
        b = bytearray(ROM[0x3F9E10 + 0x280 * s:][:0x280])
        for k in range(0, 0x280, 2):
            if not k & 16: b[k + 17] = b[k] | b[k + 1] | b[k + 16]
        es += [par49(tz(b, t)) for t in range(20)]; assert [tz(b, t) for t in range(20)] == [tz(v, 0x300 + 20 * s + t) for t in range(20)] and all(8 < x >> k & 15 for t in range(20) for x in tz(b, t) for k in range(0, 32, 4))
    o.append(f"const u32 {SE} ma_tiles[1024 * 8] = {{" + ",\n".join(lon(es[t - 0x300] if 0x300 <= t < 0x3A0 else tz(v, t)) for t in range(1024)) + "};      // de 300 a 39F, os das janelas ja com os numeros de 0 a 48 (ma_estilo); os poucos leitores do desenho cru o refazem (crua, em menu_tela.c)")
    le2 = lambda t: desenho(v[0xE000 + 16 * t:][:16], 2); assert [t for t in range(256) if le2(t) != tz(v, t)] == [0x2F, *range(0xD4, 0xDE)]
    o.append(f"const u32 {SE} ma_letra[11 * 8] = {{" + ",\n".join(lon(le2(t)) for t in (0x2F, *range(0xD4, 0xDE))) + "};      // as letras da camada 3 sao as mesmas de ma_tiles, menos estas 11")
    fora["ma_bit"] = b32(sum((b >> k & 1) << 4 * k for k in range(8)) for b in range(256))
    ob = []
    for bl in range(16):
        t = (bl & 7) * 2 + (bl >> 3) * 32
        ob += [b32(tz(v[0x8000:], x)) for x in (t, t + 16, t + 1, t + 17)]
    fora["ma_obj"] = b"".join(ob)
    dg = []
    for k in range(10):
        s = bytearray(ROM[0x3F9390 + 16 * k:][:16]) + bytearray(16)
        for j in range(0, 16, 2): s[16 + j] = s[j] | s[j + 1]
        dg.append(lon(desenho(s)))
    o.append(f"const u32 {SE} ma_dig[10 * 8] = {{" + ",\n".join(dg) + "};")
    pal = [0] * 256; bota = lambda i, a, n: pal.__setitem__(slice(i, i + n), [W(a + 2 * k) for k in range(n)])
    bota(0, 0xFF9C68, 4); bota(4, 0xFF9C68, 4); bota(16, 0xFF9C78, 4); bota(20, 0xFFCBBC, 4); bota(0x70, 0xFFCBC4, 16); bota(0x80, 0xFF9DF0, 16)
    o.append(f"const u16 {SE} ma_pal[256] = {{{','.join(map(str, pal))}}};")
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex: J = list(ex.map(cores_janela, range(8)))
    md = lambda c: c[2] << 9 | c[1] << 5 | c[0] << 1
    o.append(f"const u16 {SE} ma_jan_pal[8][16] = {{" + ",".join("{" + ",".join(f"0x{md(c):03X}" for c in P) + "}" for P, _, _ in J) + "};")
    with ProcessPoolExecutor(4) as ex: J2 = list(ex.map(janela_sombra, [(s, m) for m in (0, 1) for s in range(8)]))
    print("janelas na sombra:", [(x[2], x[3]) for x in J2])
    o.append(f"const u16 {SE} ma_jan2_pal[2][8][16] = {{" + ",".join("{" + ",".join("{0," + ",".join(f"0x{md(c):03X}" for c in x[0]) + "}" for x in J2[8 * m:8 * m + 8]) + "}" for m in (0, 1)) + "};      // a tela de nome: a metade clara e a metade escura do degrade, cada uma com 15 cores")
    pares = lambda l: bytes(a[0] << 4 | b[1] for a in l for b in l)
    p49 = lambda l: bytes(a[0] << 4 | b[1] for a in l[9:] for b in l[9:])
    L = [p49(y) for _, T, _ in J for cl in T for l in cl for y in l]; U = list(dict.fromkeys(L)); assert len(L) == 512 and len(U) * 49 < 65536          # as linhas iguais uma vez so: ma_jan_de[estilo][claridade][luz][par ou impar] diz onde comeca cada uma
    o.append(f"const u8 {SE} ma_jan[{len(U) * 49}] = {{" + ",".join(str(x) for l in U for x in l) + "};"); fora["ma_jan_de"] = b"".join((49 * U.index(l)).to_bytes(2, "big") for l in L)
    ch = lambda x, n: bytes([x[0] << 4 | x[1]]) if n == 0 else b"".join(ch(y, n - 1) for y in x)
    b = b"".join(ch(x[1], 4) for x in J2); assert len(b) == 9216 and all(b[k:k + 8] == b[k + 8:k + 16] for k in range(0, 9216, 16)); fora["ma_jan2"] = b"".join(b[k:k + 8] for k in range(0, 9216, 16))          # os indices 8 a 15 repetem os de 0 a 7
    fora["ma_itens"] = bytes(itens())          # 7700, 7800, 7A00, 7B00 e 7C00, cada uma de tras para a frente
    fora["ma_jan7"] = b"".join(pares(y) for _, _, T in J for y in T)
    dese, quadros, onde = {}, [], []; VAZIO = (0,) * 8          # dese: os desenhos de 8x8 dos bonecos, cada um uma vez
    for hk in [(0, h) for h in range(7)] + [(1, 0x48)]:
        r, tc = pecas_heroi(hk); m = [255] * 256
        for q, pc in r:
            m[q] = len(quadros); assert len(pc) == 4, (hk, tc)
            quadros.append([(x, y, [None] * 4 if d is None else [-1 if d[8 * k:8 * k + 8] == VAZIO else dese.setdefault(d[8 * k:8 * k + 8], len(dese)) for k in range(4)]) for x, y, d in pc])
        onde.append(bytes(m))
    pas = []                                                    # os passos dos movimentos 0 a 12h, para baixo: [quadro, tempo]
    for kind, n in [(0, h) for h in range(7)] + [(1, 0x48)]:
        d = ROM[(0xE40000 | (0xF000, 0xF023)[kind]) + 5 * n & 0x3FFFFF:][:5]; b = W(E4(0xFFE4)) + 2 * d[3]; a = W(E4(b)); lado = (W(E4(b + 2)) - a) // 4; t = W(E4(W(E4(0xFFE6)) + 2 * d[3]))
        pas.append(bytes(x for k in range(80) for x in (ROM[E4(a + lado + k) & 0x3FFFFF], ROM[E4(t + k) & 0x3FFFFF])))
    fora["ma_passos"] = b"".join(pas)
    pp = []                                                     # as 12 cores de cada um
    for kind, n in [(0, h) for h in range(7)] + [(1, 0x48)]:
        d = ROM[(0xE40000 | (0xF000, 0xF023)[kind]) + 5 * n & 0x3FFFFF:][:5]; a = W(E4(W(E4(0xFFE8)) + 2 * d[2])) + (0x200 if d[4] & 16 else 0); pp.append("{" + ",".join(str(W(E4(a + 2 * k))) for k in range(12)) + "}")
    o.append(f"const u16 {SE} ma_cores[8][12] = {{" + ",".join(pp) + "};")
    fora["ma_onde"] = b"".join(onde); refs, resto = recheio(fora, [b32(d) for d in dese])
    TIPO = dict(ma_b="u32 ma_b[]", ma_bit="u32 ma_bit[256]", ma_obj="u32 ma_obj[]", ma_onda="u8 ma_onda[]", ma_onda_de="u16 ma_onda_de[48][8]", ma_jan_de="u16 ma_jan_de[8][2][16][2]", ma_jan2="u8 ma_jan2[2][8][2][9][2][8]", ma_itens="u8 ma_itens[242 + 484 + 242 + 242 + 0x94]", ma_jan7="u8 ma_jan7[8][2][256]", ma_passos="u8 ma_passos[8][80][2]", ma_onde="u8 ma_onde[8][256]")
    for n, b in resto.items(): t = TIPO[n]; z = int(t[1:t.index(" ")]) // 8; o.append(f"const {t[:t.index(' ')]} {SE} {t[t.index(' ') + 1:]} = {{" + ",".join(str(int.from_bytes(b[k:k + z], "big")) for k in range(0, len(b), z)) + "};")          # as que nao couberam nos trechos mortos
    quadros = ["{{" + ",".join(f"{{{x},{y},{{{','.join(map(str, [0xFFFE] * 4 if d[0] is None else [0xFFFF if k < 0 else refs[k] for k in d]))}}}}}" for x, y, d in q) + "}}" for q in quadros]
    o.append('#include "menu_arte.h"')
    o.append(f"const MaQuadro {SE} ma_quadro[{len(quadros)}] = {{" + ",\n".join(quadros) + "};")
    (R / "src/menu_arte.c").write_text("\n".join(o) + "\n")
    print(f"arte do menu: {len(dese)} desenhos de bonecos, {len(quadros)} quadros, {len(U)} linhas de janela")


CABECA = r"""
static u16 mulA, mulR; static u32 dvA; static u16 dvQ;
#define EV(a) ((u8 *)ONDE(a) - (a))
#ifdef PROVA_MENU
#define EX(a, i) menu_prova((a), (i))
#else
#define EX(a, i) ((a) < 0x200 ? menu_longe((u16)((a) + (i))) : (u8 *)(ONDE(a) - (a) - (s16)(i)))
#endif
static inline u16 gw(const u8 *p) { u16 r; __asm__ ("move.b %1,%0\n\tlsl.w #8,%0\n\tmove.b %2,%0" : "=&d" (r) : "m" (p[-1]), "m" (p[0]) : "cc"); return r; }      // o compilador limpava dois registros e juntava com or
static inline void pw(u8 *p, u16 v) { p[0] = v; p[-1] = v >> 8; }
static inline u16 lw(const u8 *p) { u16 r; __asm__ ("move.b %1,%0\n\tlsl.w #8,%0\n\tmove.b %2,%0" : "=&d" (r) : "m" (p[1]), "m" (p[0]) : "cc"); return r; }
#define F7(a) ((a) >= 0x10000)
#define RB(a) (F7(a) ? mem[(a) & 0x1FF] : *EV(a))
#define RW(a) (F7(a) ? lw(mem + ((a) & 0x1FF)) : ((a) & 1) ? gw(EV(a)) : *(pm16 *)(EV(a) - 1))
#define WB(a, v) do { if (F7(a)) mem[(a) & 0x1FF] = (v); else *EV(a) = (v); } while (0)
#define WW(a, v) do { const u16 v_ = (v); if (F7(a)) { mem[(a) & 0x1FF] = v_; mem[((a) + 1) & 0x1FF] = v_ >> 8; } else if ((a) & 1) pw(EV(a), v_); else *(pm16 *)(EV(a) - 1) = v_; } while (0)
#define RBX(a, i) (F7(a) ? mem[((a) + (i)) & 0x1FF] : *EX(a, i))
#define RWX(a, i) (F7(a) ? lw(mem + (((a) + (i)) & 0x1FF)) : gw(EX(a, i)))
#define WBX(a, i, v) (*(F7(a) ? mem + (((a) + (i)) & 0x1FF) : EX(a, i)) = (v))
#define WWX(a, i, v) pw(EX(a, i), (v))
#define RBD(a) (*menu_longe(a))
#define RWD(a) gw(menu_longe(a))
#define WBD(a, v) (*menu_longe(a) = (v))
#define WWD(a, v) pw(menu_longe(a), (v))
#define RDB(a) menu_le(a)
#define RDW(a) menu_le2(a)
#define WDB(a, v) menu_poe((a), (v))
#define WDW(a, v) do { const u32 a_ = (a); const u16 v_ = (v); menu_poe(a_, v_); menu_poe(a_ + 1, v_ >> 8); } while (0)
#define LB(a) (TAB(a)[(a) & 0xFFFF])
#define TABI(a, i) (TAB(a) + (u16)((a) + (i)))
#define LBX(a, i) (*TABI(a, i))
#define LW(a) lw(TAB(a) + ((a) & 0xFFFF))
#define LWX(a, i) lw(TABI(a, i))
#define PL(a) (RW(a) | (u32)RB((a) + 2) << 16)
#define SRB(a) menu_sram_le(a)
#define SRW(a) (menu_sram_le(a) | menu_sram_le((a) + 1) << 8)
#define SWB(a, v) menu_sram_poe(a, v)
#define SWW(a, v) do { const u16 v_ = (v); menu_sram_poe(a, v_); menu_sram_poe((a) + 1, v_ >> 8); } while (0)
static inline u32 mulu_(u16 a, u16 b) { u32 r = a; __asm__ ("mulu.w %1, %0" : "+d" (r) : "dm" (b) : "cc"); return r; }
static void SEC __attribute__((noinline)) divide_(u16 q) { if (q) { dvQ = (u16)dvA / q; mulR = (u16)dvA % q; } else { dvQ = 0xFFFF; mulR = dvA; } }
#define IOWB(o, v) do { if ((o) == 0x4202) mulA = (v); else if ((o) == 0x4203) mulR = mulu_(mulA & 255, (v) & 255); else if ((o) == 0x4204) dvA = (dvA & 0xFF00) | (u8)(v); else if ((o) == 0x4205) dvA = (dvA & 255) | (u16)(v) << 8; \
    else if ((o) == 0x4206) divide_((v) & 255); else menu_porta(o, v); } while (0)
#define IOWW(o, v) do { const u16 vv = (v); if ((o) == 0x4204) dvA = vv; else { IOWB(o, vv & 255); IOWB((o) + 1, vv >> 8); } } while (0)
#define IORB(o) ((o) == 0x4216 ? mulR & 255 : (o) == 0x4217 ? mulR >> 8 : (o) == 0x4214 ? dvQ & 255 : (o) == 0x4215 ? dvQ >> 8 : (o) == 0x2143 ? 0xFF : 0)      // 2143: o som responde que ja comecou a musica
#define IORW(o) ((o) == 0x4216 ? mulR : (o) == 0x4214 ? dvQ : 0)
extern u8 menu_db;                          // o banco de dados do SNES: a conta do tradutor (bancos) sabe quase todos; os outros se leem daqui
#define DBX(v) (menu_db = (v))
#define DBV menu_db
#define RUIM(p) menu_erro(p)
#define MOVE(s, d, k) do { const u16 k_ = (k); menu_copia((u32)(s) << 16 | X, (u32)(d) << 16 | Y, k_ + 1); X += k_ + 1; Y += k_ + 1; menu_db = (d); } while (0)
#define MOVE_TRAS(s, d, k) do { const u16 k_ = (k); menu_copia_tras(X, Y, k_ + 1); X -= k_ + 1; Y -= k_ + 1; menu_db = (d); } while (0)
#define LOCAIS u16 A, X, Y, AL, AH, w0, w1, w2, w3, w4, w5, w6, w7, w8, w9; (void)A; (void)X; (void)Y; (void)AL; (void)AH
#define GUARDA gA = A; gX = X; gY = Y; gAL = AL; gAH = AH
#define PEGA A = gA; X = gX; Y = gY; AL = gAL; AH = gAH
"""


if __name__ == "__main__":
    if not {"so_traduz", "so_regras"} & set(sys.argv) or not (R / "out/menu/recheio.json").exists(): arte()          # primeiro a arte: parte dela mora dentro das tabelas do codigo
    traduz() if "so_traduz" in sys.argv else gera()

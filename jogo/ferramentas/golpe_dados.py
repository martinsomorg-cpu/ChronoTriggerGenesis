"""Todos os golpes do jogo (herois, tecnicas, itens e inimigos), prontos para o interpretador do Mega Drive (src/golpe.c): roteiros, animacoes e desenhos dos
efeitos copiados da ROM como estao, mais as tabelas que o original consulta. Nada medido a mao. -> src/golpe_dados.c e .h, no banco das lutas.
python ferramentas/golpe_dados.py        (os formatos estao em golpes_rom.py e efeitos_rom.py)"""
from pathlib import Path
from rom import ROM
import golpes_rom as gr, efeitos_rom as er
R = Path(__file__).resolve().parent.parent; w = gr.w; BANCO = 13
CD0, CD1, CE1 = 0xD6E0C, 0xDF200, 0xEDC20          # roteiros dos inimigos e paletas (CD); roteiros dos herois, animacoes e sub-rotinas (CE, ate 0xEDC1A)
MD = lambda v: ((v & 31) >> 2) << 1 | ((v >> 5 & 31) >> 2) << 5 | ((v >> 10 & 31) >> 2) << 9


def golpes():
    """[(tipo, n, critico, roteiro)] de todos os golpes que existem"""
    L = [(t, n, 0, r) for (t, n), r in gr.usados().items()]
    for arma in range(0x5B):
        dono = dono_arma(arma)
        for c in range(3): L.append(("A", arma, c, ROM[(0xD4000, 0xD4007, 0xD400E)[c] + dono]))
    return L


FALTA_GOLPE = set()                                                       # o motor dos golpes e o do SNES, traduzido (golpe_motor.py)
# ordens do video do SNES que nao tem o que fazer no Mega Drive (CD:16B5): janelas e telas por linha (94, A0, B0), endereco e espera da copia (87, B7, C1, DE, E0, E2, F1), animacao de cor parada (E6, EF), folga da caixa (E9)
NEUTRO_FX = {0x87, 0x94, 0xA0, 0xB0, 0xB7, 0xC1, 0xDE, 0xE0, 0xE2, 0xE6, 0xE9, 0xEF, 0xF1}


def _faz_fx():
    s = set()
    for f in ("efeito_tela.c", "formas.c"):
        for m in __import__("re").finditer(r"case 0x([0-9A-F]{2})(?: \.\.\. 0x([0-9A-F]{2}))?:", (Path(__file__).resolve().parent.parent / "src" / f).read_text("utf8")): s |= set(range(int(m[1], 16), int(m[2] or m[1], 16) + 1))
    return s


FALTA_FX = set(range(0x80, 0xFA)) - _faz_fx() - NEUTRO_FX      # os comandos de luz que src/efeito_tela.c e src/formas.c nao atendem


def falta(t, n):
    """o que ainda nao desenhamos no golpe n do tipo t (golpes_rom.TIPOS), para a cobertura"""
    import efeitos_tela as et
    c = gr.cabecalho(t, n); L = {f"{x[0]:02X}" for D in gr.trilhas(t, c[0]) or [] for a in D.values() for _, _, x in gr.comandos(a) if x[0] in FALTA_GOLPE}
    return sorted(L | {f"light {b[0]:02X}" for k in (ROM[et.FX + 4 * c[-1]:et.FX + 4 * c[-1] + 2] if c[-1] != 0xFF and t not in 'EA' else ()) if k < et.N_ROT for _, b in et.roteiro(k) if b[0] in FALTA_FX})


def dono_arma(a):
    """heroi que usa a arma: pelos blocos da tabela de armas (0x0C06A4 + 7 bits de quem veste) nao ha folga; os desenhos so mudam por arma"""
    return next((h for h, ate in enumerate((0x11, 0x1E, 0x2B, 0x35, 0x3E, 0x3F, 0x4A)) if a < ate), 0)


def main():
    M = {}; quadros = [0]; pecas = []; ruins = []
    def montagem(p):
        if p not in M:
            try: q = er.montagem(p)
            except IndexError: ruins.append(hex(p)); q = [[]] * 32
            M[p] = (len(quadros) - 1) // 32
            for f in q:
                pecas.extend((x, y, b - 0xC0 & 255, at) for x, y, b, at in f); quadros.append(len(pecas))
        return M[p]
    # quadros 32 a 47 (tempo com o bit 7): um bloco so, da tabela D1:50A2
    solto = [(0, 0, (ROM[0x1150A2 + 6 * k] | (ROM[0x1150A3 + 6 * k] & 1) << 8) - 0xC0 & 255, ROM[0x1150A3 + 6 * k]) for k in range(16)]
    mh, mo = [montagem(0x110000 | w(0x110000 + 2 * i)) if 0x110000 | w(0x110000 + 2 * i) else 0 for i in range(48)], []
    usadas = sorted({er.partes(t, n, c)[3] for t, n, c, _ in golpes()})
    i60 = {0x110000 | w(0x110060 + 2 * i): i for i in range(255, -1, -1)}
    maior = max(i60[m] for m in usadas if m in i60) + 1
    mo = [montagem(0x110000 | w(0x110060 + 2 * i)) if 0x110000 | w(0x110060 + 2 * i) in usadas else 0 for i in range(maior)]
    quad = lambda p: next(k for k, v in M.items() if v == p)
    # pecas que cada golpe usa: (bloco, grupo de 16 cores), na ordem em que aparecem
    listas, ind, ordem = {(): 0}, {}, [[]]
    maiores = []
    for t, n, c, r in golpes():
        _, g1, g2, mt, pal, an = er.partes(t, n, c); A = []
        for D in (gr.trilhas(t, r) or []):
            for k, a in D.items():
                if k >= 8: A += [x[1] for _, _, x in gr.comandos(a) if x[0] in (2, 3, 4, 5, 6, 0x26)]
        Q = er.montagem(mt) if A else []; An = er.animacoes(an) if A else []; V = []
        for a in dict.fromkeys(A):
            if a >= len(An): continue
            for f in An[a][1]:
                for x, y, b, at in ([(0, 0, solto[f[0] & 15][2] + 0xC0, solto[f[0] & 15][3])] if f[4] & 1 else Q[f[0]]):
                    v = (b - 0xC0 & 255, at >> 1 & 1)
                    if v not in V: V.append(v)
        V = tuple(V); maiores.append((len(V), t, n))
        if V not in listas: listas[V] = len(ordem); ordem.append(list(V))
        ind[t, n, c] = listas[V]
    maiores.sort(reverse=True)
    # blocos de 2 bits: so os que algum pacote usa, com a arrumacao apontando para o lugar novo
    pac = sorted({g for t, n, c, _ in golpes() for a in [er.partes(t, n, c)] for g in (a[1], a[1] + 1, a[1] + 2, a[1] + 3, a[2], a[2] + 1) if g < 256})
    blocos, novo, arr = [], {}, []
    for g in range(256):
        for i in range(32):
            if g not in pac: break
            v = w(0xFA000 + 64 * g + 2 * i); b = v & 0x3FFF; tres = not v & 0x2000      # sem o bit 13: um terceiro plano, 16 bytes adiante (CD:1509)
            if b not in novo: novo[b] = len(blocos) // 8; blocos += ROM[0x100000 + 8 * (b & 0x1FFF):0x100000 + 8 * (b & 0x1FFF) + (24 if tres else 16)]
            arr.append(novo[b] | v & 0xC000 | tres << 13)
    onde = [pac.index(g) if g in pac else 0 for g in range(256)]
    assert len(blocos) // 8 < 0x2000
    c = ["// gerado por ferramentas/golpe_dados.py: golpes, tecnicas e efeitos lidos da ROM", '#include "jogo.h"', '#include "golpe_dados.h"']
    h = ["// gerado por ferramentas/golpe_dados.py", "#ifndef GOLPE_DADOS_H", "#define GOLPE_DADOS_H", f"#define GD_BANCO {BANCO}", f"#define GD_CD0 0x{CD0 & 0xFFFF:X}",
         "typedef struct { u8 x, y, bloco, at; } GPeca;       // peca de 16x16: lugar no quadro, bloco (a partir do 0xC0 do SNES) e atributo"]
    tot = [0]
    def poe(tipo, nome, v, tam, banco=True):
        v = list(v); tot[0] += len(v) * tam
        c.append(f"const {tipo} {nome}[{len(v)}]{' BANCO(%d)' % (BANCO if banco is True else banco) if banco else ''} = {{" + ",".join(str(x) for x in v) + "};"); h.append(f"extern const {tipo} {nome}[{len(v)}];")
    poe("u8", "gd_cd", ROM[CD0:CD1], 1); poe("u8", "gd_ce", ROM[0xE0000:CE1], 1)
    poe("u8", "gd_blocos", blocos, 1); poe("u16", "gd_arruma", arr, 2); poe("u8", "gd_pacote", onde, 1); poe("u8", "gd_grupos", ROM[0xFE000:0xFE200], 1)
    poe("u16", "gd_quadros", quadros, 2); c.append(f"const GPeca gd_pecas[{len(pecas)}] BANCO({BANCO}) = {{" + ",".join("{%d,%d,%d,%d}" % p for p in pecas) + "};")
    h.append(f"extern const GPeca gd_pecas[{len(pecas)}];"); tot[0] += 4 * len(pecas)
    c.append(f"const GPeca gd_solto[16] BANCO({BANCO}) = {{" + ",".join("{%d,%d,%d,%d}" % p for p in solto) + "};"); h.append("extern const GPeca gd_solto[16];")
    poe("u8", "gd_mont_a", mh, 1); poe("u8", "gd_mont", mo, 1)
    # cabecalhos e enderecos dos roteiros
    poe("u8", "gd_cab_a", ROM[0xD4000:0xD4015 + 15 * 0x5B], 1)
    for t, nome in (("T", "t"), ("E", "e"), ("G", "g"), ("I", "i")):
        tab, k, q, p, _ = gr.TIPOS[t]; poe("u8", "gd_cab_" + nome, ROM[tab:tab + k * q], 1)
    for t, nome, q in (("A", "a", 21), ("T", "t", 128), ("E", "e", 256), ("G", "g", 256), ("I", "i", 64)): poe("u16", "gd_rot_" + nome, [w(gr.TIPOS[t][3] + 2 * i) for i in range(q)], 2)
    for nome, p, q in (("pal_a", 0xD686E, 95), ("pal_t", 0xD692C, 128), ("pal_e", 0xD6A2C, 256), ("pal_i", 0xD6C2C, 32), ("ani_a", 0xD64B0, 95), ("ani_t", 0xD656E, 128), ("ani_e", 0xD666E, 256)):
        poe("u16", "gd_" + nome, [w(p + 2 * i) for i in range(q)], 2)
    # paletas: grupos de 3 (D1:4100) e de 7 cores (D1:4400), na cor do Mega Drive
    poe("u16", "gd_cor3", [MD(w(0x114100 + 2 * i)) for i in range(3 * 128)], 2); poe("u16", "gd_cor7", [MD(w(0x114400 + 2 * i)) for i in range(7 * 128)], 2)
    # brilho do atingido (69): quais das tres cores clareiam (bit 0 vermelho, 1 verde, 2 azul fica de fora do branco)
    br = []
    for n in range(128):
        v = [w(0x114D90 + 24 * n + 2 * k) for k in range(12)]; m = [sum(x >> s & 31 for x in v) for s in (0, 5, 10)]; topo = max(max(m), 1)
        br.append(sum(1 << k for k in range(3) if m[k] * 4 < topo * 3) | (8 if topo < 12 * 8 else 0))
    poe("u8", "gd_brilho", br, 1)
    # quem clareia ou escurece o cenario: comando 80 com 0 a 3 nas trilhas, ou 8E no efeito de tela sobre as cores 00 a 7F
    from efeitos_tela import roteiro, FX
    def mexe(t, n, r):
        for D in (gr.trilhas(t, r) or []):
            for a in D.values():
                if any(x[0] == 0x80 and len(x) > 1 and x[1] >> 4 < 4 for _, _, x in gr.comandos(a)): return True
        e = gr.cabecalho(t, n)[6] if t in "TGI" else 255
        return e < 0x8B and any(b[0] == 0x8E and b[1] >> 4 in (4, 5) and b[3] >= 0x18 and b[2] < 0x80 for k in ROM[FX + 4 * e:FX + 4 * e + 2] if k != 255 for _, b in roteiro(k))
    n_mexe = 0
    for t_, n_, c_, r_ in golpes():
        if mexe(t_, n_, r_): ind[t_, n_, c_] |= 0x8000; n_mexe += 1
    print("golpes que mexem nas cores do cenario:", n_mexe, "de", len(ind))
    # listas de pecas por golpe
    seq, ini = [], [0]
    for V in ordem: seq += [x for v in V for x in v]; ini.append(len(seq) // 2)
    poe("u8", "gd_usa", seq, 1); poe("u16", "gd_usa_ini", ini, 2)
    poe("u16", "gd_usa_t", [ind.get(("T", n, 0), 0) for n in range(128)], 2); poe("u16", "gd_usa_e", [ind.get(("E", n, 0), 0) for n in range(512)], 2)
    poe("u16", "gd_usa_g", [ind.get(("G", n, 0), 0) for n in range(256)], 2); poe("u16", "gd_usa_i", [ind.get(("I", n, 0), 0) for n in range(32)], 2)
    poe("u16", "gd_usa_a", [ind["A", a, k] for a in range(0x5B) for k in range(3)], 2)
    # contas: angulo de uma diferenca (C0:F300), seno (C0:F900), direcao do angulo (C0:F700), velocidades (CC:F5BC e F4BC), pesos do meio do caminho (CC:FB7F)
    poe("u8", "gd_angulo", ROM[0xF300:0xF700], 1); poe("u8", "gd_direcao", ROM[0xF700:0xF800], 1)
    poe("s16", "gd_seno", [(ROM[0xF900 + 4 * a] if a < 128 else -ROM[0xF900 + 4 * a]) for a in range(256)], 2)
    poe("u8", "gd_cada", ROM[0xCF5BC:0xCF5C4], 1); poe("u8", "gd_passos", ROM[0xCF4BC:0xCF4C4], 1); poe("u8", "gd_peso", ROM[0xCFB7F:0xCFB7F + 32], 1)
    poe("u8", "gd_som_a", ROM[0xD6D4C:0xD6D4C + 0x60], 1); poe("u8", "gd_som_b", ROM[0xD6DAC:0xD6DAC + 0x60], 1)
    # andar de casa em casa (CC:F414 a F693): de que lado veio, para onde olha, casas adiante e do lado, e o quanto anda a cada quadro
    sg = lambda a, q: [v - (v > 127) * 256 for v in ROM[a:a + q]]
    poe("u8", "gd_and_veio", ROM[0xCF414:0xCF434], 1); poe("u8", "gd_and_olha", ROM[0xCF434:0xCF454], 1); poe("s8", "gd_and_adiante", sg(0xCF454, 32), 1); poe("s8", "gd_and_lado", sg(0xCF474, 32), 1)
    poe("s8", "gd_and_x", sg(0xCF494, 256), 1); poe("s8", "gd_and_y", sg(0xCF594, 256), 1)
    # corpo dos inimigos (E4:F600, 10 bytes): centro x e y, meia largura, altura, pontos por passo, quadros por passo
    poe("s8", "gd_corpo", [v - (v > 127) * 256 for n in range(256) for q in [0x24F600 + 10 * n] for v in (ROM[q + 5], ROM[q + 6], ROM[q + 7] & 127, ROM[q + 8] & 127, ROM[q + 9] & 7, ROM[q + 9] >> 4 & 15)], 1)
    # um byte (1 bit por ponto) em 8 pontos de 4 bits, normal e espelhado
    esp = lambda b: int("".join("F" if b >> k & 1 else "0" for k in range(7, -1, -1)), 16)
    poe("u32", "gd_espalha", ["0x%08XUL" % esp(b) for b in range(256)], 4); poe("u32", "gd_espalha_v", ["0x%08XUL" % esp(int(f"{b:08b}"[::-1], 2)) for b in range(256)], 4)
    # efeitos de tela (ferramentas/efeitos_tela.py): os numeros de cada efeito, as cores e os 146 roteiros com a tabela de enderecos na frente
    poe("u8", "gd_fx", ROM[0x116240:0x116240 + 4 * 0x8B], 1); poe("u8", "gd_fx_reg", ROM[0x11A233:0x11A233 + 6 * 0x8B], 1); poe("u16", "gd_fx_cor", [MD(w(0x116000 + 2 * i)) for i in range(4 * 0x48)], 2)
    h.append("#define GD_FX0 0x646C"); poe("u8", "gd_fx_rot", ROM[0x11646C:0x11A233], 1)
    import camada3; camada3.dados(poe, c, h, BANCO)
    # o tunel da luta final: 14 cores em roda. As 9 do nivel 8 (inteiro) ao 0 (quase preto), pelos lugares da tabela D1:E9EF, e a dos claroes do fim (D0:FD02). A unica cor acesa do nivel 0 e (3, 5, 0): vira (4, 5, 0), para sair no Mega o verde queimado do SNES e nao verde puro
    poe("u16", "gd_tunel", [w(0x10FBE2 + w(0x11E9EF + 2 * n) + 2 * i) for n in range(8, 0, -1) for i in range(14)] + [w(0x10FBE2 + w(0x11E9EF) + 2 * i) + (i == 10) for i in range(14)] + [w(0x10FD02 + 2 * i) for i in range(14)], 2)
    import os
    if os.environ.get("ERAS"): import eras; eras.dados(poe)       # os cenarios das epocas na luta final: prontos, mas passam 5 KB do cartucho; ficam fora ate caberem (src/eras.c)
    h.append("#endif")
    (R / "src/golpe_dados.c").write_text("\n".join(c) + "\n"); (R / "src/golpe_dados.h").write_text("\n".join(h) + "\n")
    print("golpes", len(golpes()), "listas", len(ordem), "pecas", len(pecas), "blocos", len(blocos) // 16, "KB", tot[0] // 1024, "montagens sem leitura", ruins, "maiores", maiores[:5])


if __name__ == "__main__": main()

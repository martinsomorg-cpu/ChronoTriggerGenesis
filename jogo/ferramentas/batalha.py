"""Dados da batalha (src/batalha_dados.c/h), tudo tirado da ROM: letras 8x8 da luta (fonte sem compressao, 2 bits por ponto), rotulos HP e MP, barra de tempo,
fundo das janelas, algarismos do dano e cores das armas. As regras, os inimigos, as tecnicas e os textos vem de ferramentas/regras.py."""
import re
from pathlib import Path

import numpy as np

from cores import CLARO, MD
from rom import ROM

AQUI = Path(__file__).resolve().parent
JOGO = AQUI.parent
FONTE = 0x3F8C60                            # 16 bytes por letra, do codigo 0 ao FF
# o que o SNES soma em cada linha de pontos da janela (as 48 da de cima e as 24 da de baixo): medido na imagem [CERTO]
DEGRADE = (8, 0, 8, 7, 7, 7, 6, 6, 6, 5, 5, 5, 4, 4, 4, 3, 3, 3, 2, 2, 2, 1, 1, 1, -1, -1, -1, -1, -2, -2, -2, -2, -2, -4, -4, -4, -4, -4, -4, -6, -5, -5, -6, -6, -2, -7, -7, 0, 8, 0, 7, 6, 5, 5, 4, 3, 3, 2, 1, 1, 0, -1, -1, -2, -3, -3, -4, -5, -2, -6, -7, 0)


def letra(c):                               # 8 linhas de 8 pontos, 0 a 3
    d = np.frombuffer(ROM[FONTE + 16 * c:FONTE + 16 * c + 16], np.uint8).reshape(8, 2)
    return (d[:, :1] >> np.arange(7, -1, -1) & 1).astype(int) | (d[:, 1:] >> np.arange(7, -1, -1) & 1).astype(int) << 1


def dados_c():
    s = (JOGO / "src" / "dados.c").read_text(encoding="latin1")
    lista = lambda nome: [int(x, 0) for x in re.search(nome + r"\[\d+\]=\{([^}]*)\}", s).group(1).replace("\n", "").split(",") if x.strip()]
    return lista("pal_caixa"), lista("tiles_caixa"), lista("mapa_caixa")


def md_rgb(c):
    return np.array([(c & 15) * 17, (c >> 4 & 15) * 17, (c >> 8 & 15) * 17])


def janelas(pal, s=0):
    """O fundo das janelas da luta (as 6 linhas de tiles de cima e as 3 de baixo), 6 colunas cada (borda, 4 do miolo, borda): a textura da caixa na ROM mais o
    degrade que o SNES soma em cada linha, medido em fotos do SNES onde nao ha letra (DEGRADE); nas 15 cores da paleta da caixa, em cor normal (as letras vao nos mesmos tiles)."""
    import mistura
    b = np.frombuffer(ROM[0x3F9E10 + 640 * s:][:20 * 32], np.uint8).reshape(20, 32); px = np.zeros((20, 8, 8), int)
    for k in range(4):                      # 4 planos do SNES
        pl = b[:, [16 * (k >> 1) + 2 * y + (k & 1) for y in range(8)]]
        px |= (pl[:, :, None] >> np.arange(7, -1, -1) & 1).astype(int) << k
    w = np.frombuffer(ROM[0x3FB210 + 16 * s:][:32 - 16 * (s == 7)], "<u2").astype(int); cor = np.stack([w & 31, w >> 5 & 31, w >> 10 & 31], -1)
    md = np.array([[(p >> s & 15) >> 1 for s in (0, 4, 8)] for p in pal[1:]]); P = np.stack([CLARO[int(np.nonzero((MD == m).all(1))[0][0])] for m in md])
    out, luz = [], iter(DEGRADE)
    for n in (6, 3):
        for r in range(n):
            t = [0, 1, 2, 1, 2, 3] if r == 0 else [8, 9, 10, 9, 10, 11] if r == n - 1 else [4 if r & 1 else 6] + list((12, 13, 16, 17) if r & 1 else (14, 15, 18, 19)) + [5 if r & 1 else 7]
            if r in (0, n - 1): t[1:5] = [t[0] + (1 if c & 1 else 2) for c in range(1, 5)]
            fundo = cor[px[t]]                                                      # 6 x 8 x 8 x 3
            for y in range(8): fundo[:, y] = np.clip(fundo[:, y] + next(luz), 0, 31)
            for c in range(6):
                i = 1 + mistura.celula_md(fundo[c].reshape(64, 3), P)[0].reshape(8, 8)
                out += [int("".join("%X" % v for v in l), 16) for l in i]
    return out


def grupos(partes, x0, y0, ng, nl):
    """Junta letras (codigo, x, y, cores dos pontos 1 a 3) em grupos de 8 pontos, 4 bits por ponto, como o C usa."""
    g = [[0] * ng for _ in range(nl)]
    for c, x, y, cor in partes:
        for j, l in enumerate(letra(c)):
            for i, v in enumerate(l):
                if v and 0 <= y + j - y0 < nl: g[y + j - y0][(x + i - x0) >> 3] |= cor[v - 1] << ((7 - ((x + i - x0) & 7)) << 2)
    return ",".join("0x%X" % v for l in g for v in l)


def tapa(v):
    """Pares (o que tapa, a cor) de cada grupo de 8 pontos"""
    v = [int(x, 16) for x in v.split(",")]
    return ",".join("0x%X,0x%X" % (sum(15 << 4 * k for k in range(8) if x >> 4 * k & 15), x) for x in v)


def mao_menu():
    """Os 4 tiles 60 a 63 da letra da luta (a mao do menu), na ordem do sprite 2x2 do Mega Drive"""
    return ",".join("0x%X" % int("".join("%X" % (0, 6, 8, 2)[int(p)] for p in l), 16) for c in (0x60, 0x62, 0x61, 0x63) for l in letra(c))


def mao_alvo():
    """A mao que aponta o alvo (FF:9CF0) e o canto de quem escolhe (D1:5EC2): um F em cada ponto das cores E, D e F"""
    out = []
    for a in (0x3F9CF0, 0x3F9D30, 0x3F9D10, 0x3F9D50, 0x115EC2):
        for y in range(8):
            v = [sum((ROM[a + (0 if p < 2 else 16) + 2 * y + (p & 1)] >> (7 - x) & 1) << p for p in range(4)) for x in range(8)]
            out.append([int("".join("F" if q == c else "0" for q in v), 16) for c in (14, 13, 15)])
    return out


def desenhos_janela(pal, s, c10, c11, c14):
    """O fundo das janelas da luta no estilo s, os rotulos HP e MP e a barra de tempo, nas cores da caixa desse estilo (Fundo, em janelas_dados.h). No estilo 0 os cinzas sao as cores 10, 11 e 14."""
    claro, apagado = (6, c14, 2), (c11, c10, 2)                  # sombra, cinza e branco; na barra vazia, os cinzas mais escuros
    barra = lambda c, cor: tapa(grupos([(0x5D, 200, 19, claro)] + [(c, x, 19, cor) for x in range(208, 240, 8)] + [(0x5E, 240, 19, claro)], 200, 18, 6, 9))
    rot = ",".join((grupos([(0x64, 152, 11, claro), (0x66, 160, 11, claro)], 152, 12, 3, 6), grupos([(0x65, 184, 11, claro), (0x66, 192, 11, claro)], 176, 12, 3, 6)))
    pares = [[int(v, 16) for v in re.findall(r"0x[0-9A-Fa-f]+", b)] for b in (barra(0x6F, claro), barra(0x6F, (c11, c10, c14)), barra(0x67, apagado))]
    lista = lambda v: "{%s}" % ",".join("{%s}" % ",".join("0x%X" % x for x in v[i:i + 6]) for i in range(0, 54, 6)); assert all(len(p) == 108 for p in pares) and pares[0][::2] == pares[1][::2]
    return "{{%s},{%s},%s}" % (",".join("0x%X" % v for v in janelas(pal, s)), rot, ",".join(lista(p[1::2]) for p in pares)), lista(pares[0][::2]) + "," + lista(pares[2][::2])


def main():
    pal, tiles, mapa = dados_c()
    glifos = []                             # cada linha de cada letra ja nas cores da caixa: o que tapa, a sombra e o cinza, o corpo (a cor dele muda)
    for c in (*range(0xA0, 0x100), 0x5B, 0x5C, *range(0x20, 0x30), 0x7F, -0x7F, *range(0x73, 0x7D)):
        for l in (letra(c) if c > 0 else letra(-c)[::-1]):
            glifos += [int("".join(t[int(v)] for v in l), 16) for t in ("0FFF", "0680", "000F")]
    lst = lambda v, n=24: ",\n".join(",".join(str(x) for x in v[i:i + n]) for i in range(0, len(v), n))
    cor = [ROM[0x0D6CEC + n] if ROM[0x0D6CEC + n] < 32 else 0 for n in range(0x5B)]      # a cor de cada arma no desenho do heroi (rom.py, cor_arma)
    c = ["// Gerado por ferramentas/batalha.py: nao editar a mao.", '#include "jogo.h"', '#include "batalha_dados.h"', "",
         "const u32 b_glifos[126 * 24] LUTAD = {\n%s};         // A0 a FF, as setas 5B e 5C, os desenhos 20 a 2F (a estrela das magicas), a seta de rolar 7F, para cima e para baixo, e os algarismos estreitos 73 a 7C" % lst(glifos),
         "const u32 b_mao_menu[32] LUTAD = {%s};           // a mao do menu (letras 60 a 63), nas cores da caixa" % mao_menu(),
         "const u32 b_mao_alvo[40][3] LUTAD = {%s};        // a mao do alvo e o canto de quem escolhe: onde esta cada cor (E = a que clareia e escurece, D = branco, F = escuro)" % ",".join("{%s}" % ",".join("0x%X" % v for v in l) for l in mao_alvo()),
         "const u8 b_algarismos[192] LUTAD = {%s};" % ",".join(str(x) for x in ROM[0x114C80:0x114C80 + 192]),
         "const u8 b_arma_cor[%d] = {%s};" % (len(cor), lst(cor)),
         "const u16 b_arma_rgb[32][3] = {%s};" % ",".join("{%s}" % ",".join(str(ROM[0x114B00 + 6 * n + 2 * k] | ROM[0x114B01 + 6 * n + 2 * k] << 8) for k in range(3)) for n in range(32)),
         "const u16 b_heroi_rgb[7][12] = {%s};" % ",".join("{%s}" % ",".join(str(ROM[0x240000 + 24 * n + 2 * k] | ROM[0x240001 + 24 * n + 2 * k] << 8) for k in range(12)) for n in range(7)),        # as cores dos sete no SNES (objetos.c, heroi_sai)
         # o menu do jogo (tela das tecnicas): TP de cada tecnica e o MP de cada uma
         "const u16 b_tp_tab[7][8] = {%s};" % ",".join("{%s}" % ",".join(str(ROM[0x0C26FA + 16 * h + 2 * t] | ROM[0x0C26FB + 16 * h + 2 * t] << 8) for t in range(8)) for h in range(7)),
         "const u8 b_tec_mp[57] = {%s};" % ",".join(str(ROM[0x0C253B + n]) for n in range(57))]
    (JOGO / "src" / "batalha_dados.c").write_text("\n".join(c) + "\n", encoding="latin1")
    h = ["// Gerado por ferramentas/batalha.py: nao editar a mao.", "#ifndef BATALHA_DADOS_H", "#define BATALHA_DADOS_H", '#include "regras.h"',
         "extern const u32 b_glifos[126 * 24]; extern const u8 b_algarismos[192];       // so com o banco das regras a vista",
         "extern const u32 b_mao_menu[32], b_mao_alvo[40][3];",
         "extern const u8 b_arma_cor[%d], b_tec_mp[57]; extern const u16 b_arma_rgb[32][3], b_heroi_rgb[7][12], b_tp_tab[7][8];" % len(cor), "#endif"]
    (JOGO / "src" / "batalha_dados.h").write_text("\n".join(h) + "\n", encoding="latin1")
    print("batalha: letras, janelas, rotulos e barra da ROM")
    import janelas; janelas.main()          # as caixas e janelas nos oito estilos


if __name__ == "__main__":
    main()

"""Dados da batalha (src/batalha_dados.c/h): letras 8x8 do quadro de batalha, rotulos HP/MP, barra de tempo, inimigos e textos.
Tudo tirado do SNES: letras da VRAM (BG3, ferramentas/batalha_glifos.npy, codigos A0..FF), rotulos e barra das fotos do
gabarito (out/snes_bt/, quadros 2350 e 2420), inimigos da ROM (CC:4700 atributos, CC:6500 nomes, CC:5E00 premios).
Uso: python ferramentas/batalha.py"""
import re
from pathlib import Path

import numpy as np
from PIL import Image

from rom import ROM

AQUI = Path(__file__).resolve().parent
JOGO = AQUI.parent / "jogo" if (AQUI.parent / "jogo").exists() else AQUI.parent
FOTOS = JOGO / "out" / "snes_bt"
INIMIGOS = [0x0C, 0x0D, 0x10, 0x11, 0x13, 0x15, 0x1A, 0x1E, 0x1C, 0x48, 0x4B, 0x50, 0x90]   # 113, Vila1 Canyon (112), floresta e Catedral (129: Inimigo1; 130 em diante: Inimigo4, Inimigo2, Inimigo3, Mad Bat e o Chefe1)
# Dano (lido no SNES, C1:D2DE..DCED, conferido na memoria da batalha 7E:AEEB/AEEF/B2BE/AD89 na 129) [CERTO]:
#   tipo 1 (golpe):   (Forca*12 + Arma*5) * P / 18, sorteio 0..Forca/3
#   tipo 2 (tiro):    (Pontaria*8 + Arma*8) * P / 18, sorteio 0..Pontaria/3
#   tipo 4 (inimigo): Ataque*2 * P / 18, sorteio 0..Ataque/5+1
#   depois: * (256 - defesa) / 256 (0x3E: defesa; 0x3C: defesa magica*5/2), + sorteio, no minimo 1
# Golpes dos inimigos: (P, defesa, som, jeito: 0 = vai ate o heroi, 1 = de longe, 2 = de longe em todos, efeito 2 = som que segue 31 quadros depois,
#   mensagem e, opcional, quadros do som, do segundo som e do dano, contados do comeco do golpe)
GOLPES = {0x0C: [(12, 0x3E, 71, 0, 0, 0)],            # P 12, som 71 [CERTO: 7E:AEEF na 112, out/sn_golpe.py; da 4 e 5 no Hero1]
          0x15: [(18, 0x3E, 154, 0, 0, 0), (12, 0x3E, 154, 0, 0, 0)],   # o da floresta (119): P 18 e P 12, sons 154, 107 e 79 [CERTO: P e o 154; os outros sons nao]
          0x1C: [(9, 0x3E, 95, 0, 0, 0)],    # Inimigo4 (130): P 9, som 95 [CERTO: out/sn_golpe.py em out/a130_s_bt1.sta e bt2; 7 e 8 no Hero5]
          0x1E: [(12, 0x3E, 74, 0, 0, 0), (2, 0x3C, 69, 1, 88, 1)],
          0x48: [(12, 0x3E, 105, 0, 0, 0), (16, 0x3E, 105, 0, 0, 0)],   # Inimigo2 (130): P 12 e 16, som 105 [CERTO: out/sn_golpe.py em out/sbt130_1.sta]
          # Inimigo3 (132): P 12, sons 76 e 103 (3 vezes cada em 6000 quadros) [CERTO: out/golpe_a132_s_bt1.txt; SUPOSICAO: dois golpes sorteados]
          0x4B: [(12, 0x3E, 76, 0, 0, 0), (12, 0x3E, 103, 0, 0, 0)],
          # Chefe1 (198), contado do 7E:AEEF mudar: P 12 som 103 em +46 (4 em 11); P 12 som 70 em +99 (2); P 30 de longe, sons 87 em +81,
          # 107 em +151 e 95 em +281, dano em +382 (4); P 8 em todos, som 156 em +115, dano em +326 (1) [CERTO: out/golpe_a198_s_bt1.txt;
          # SUPOSICAO: o sorteio igual entre os quatro e o som 95, que fica de fora]
          0x90: [(12, 0x3E, 103, 0, 0, 0), (12, 0x3E, 70, 0, 0, 0), (30, 0x3E, 87, 1, 107, 0, 81, 151, 382), (8, 0x3E, 156, 2, 0, 0, 115, 0, 326)]}
# ultimo numero: mensagem no alto (1 = "Inimigo1's♡♡♡ / Slow spell!", de 325 a 490 na 129). O SNES escreve com letras de largura
# variavel e coracoes fora da fonte: a faixa sai da foto (out/snes_bt/129_01560.png, x 8 a 191, y 14 a 23), como os rotulos HP e MP
MSGS = [("129_01560.png", 8, 14, 184, 10), ("129_tec145.png", 8, 14, 184, 10), ("tec_dupla.png", 22, 43, 148, 9)]   # 3 (parte 13): o titulo <Double Technique> da lista (out/ef30/hy32ap200, quadro 456)    # 2: "Spin-cut nearby enemies" (o Tec1)
# Tecnicas (Tech): heroi, nome (da ROM, tabela de nomes em 0x0C0B5E + 11 * n), MP, P, raio em pontos, som e quadros ate o som,
# TP para aprender, mensagem. Tec1 medido na 129 (7E:AEEB = 1, AEEF = 10, MP 6 -> 4, som 145 60 quadros depois; acertou o alvo e a
# vizinha) [CERTO]; o raio e os 5 TP [SUPOSICAO]
# parte 9: as tecnicas do prologo (heroi, numero da tecnica, raio, som, quadros ate o som, ordem em que se aprende, mensagem, alvo: 0 inimigos, 2 cura num heroi).
# Nome em 0x0C0B5E + 11 * (242 + n), MP em 0x0C253B + n [CERTO: Tec1 2, Aura 1, Tec3 Cut 2], poder no byte 9 de 0x0C214B + 12 * n [CERTO na Tec1
# (10); SUPOSICAO nas outras], TP para aprender em 0x0C26FA + 16 * heroi (5, 90 do Hero1; 10, 50 da Hero2...) [CERTO: a ficha do SNES tem 5 e 10 em +0x2D].
# Provoke e Hypno Wave (estados) ainda nao entram na luta. Sons e raios das novas: [SUPOSICAO].
# Parte 11: sons medidos no SNES (out/sn_tec29.py, 7E1E01, contados do A que confirma o alvo): Tec1 145 em +58; Tec2 86 em +68
# e 116 em +90; Tec3 159 em +66 e 6 em +82; Tec3 Cut 159 em +64 e 77 em +84 [CERTO]. Slash, Aura, Provoke e Hypno Wave: o estado
# do SNES ja estava na luta e a tecnica nova nao entrou na lista (7E2830 e copiado no comeco da luta) [SUPOSICAO: 145 como a Tec1].
# Os dois ultimos campos: segundo som e quadros ate ele (0 = sem).
# Parte 13: medidos no SNES (out/tec32_lote.py; as tecnicas entram na lista com 7E2837+heroi antes da luta): Slash 83 em +60 e 79 em +64;
# Aura 120 em +81 e 6 em +177; Provoke 139 em +93; Hypno Wave 146 em +63 [CERTO]
TECS_P = [(0, 1, 40, 145, 58, 0, 2, 0, 0, 0), (0, 2, 0, 83, 60, 1, 0, 0, 79, 64), (1, 9, 0, 120, 81, 0, 0, 2, 6, 177), (2, 17, 24, 86, 68, 0, 0, 0, 116, 90),
          (4, 33, 0, 159, 66, 0, 0, 2, 6, 82), (4, 34, 0, 159, 64, 1, 0, 0, 77, 84),
          (1, 10, 0, 139, 93, 1, 0, 4, 0, 0), (2, 18, 255, 146, 63, 1, 0, 3, 0, 0)]   # parte 11: Provoke (alvo 4: um inimigo para) e Hypno Wave (3: todos dormem, raio 255) [SUPOSICAO: sons e acerto]
TECS = [(h, 0x0C0B5E + 11 * (242 + n), ROM[0x0C253B + n], ROM[0x0C214B + 12 * n + 9] or 10, r, som, atr, t, m, al, s2, a2, 255, 0, 0) for h, n, r, som, atr, t, m, al, s2, a2 in TECS_P]
# Parte 11: tecnicas duplas, do Hero1 com um parceiro (par, MP do par, a tecnica que o par precisa saber). Fire Whirl medida no SNES
# (out/sn_tec29.py com PRONTOS=1 na m112): MP 2 do Hero1 e 1 da Hero3; sons 177 em +98, 86 em +123, 119 em +157 e 145 em +184 [CERTO].
# Poder 10 (o da Tec1) e raio 40 [SUPOSICAO]. Aura Whirl (com a Hero2): cura todos (alvo 5), MP 2 e 1 e o som da Aura [SUPOSICAO: nao medida,
# a lista da luta do SNES ja estava montada]. Os dois precisam estar prontos [SUPOSICAO].
TECS += [(0, 0x0C0B5E + 11 * (242 + 60), 2, 10, 40, 177, 98, 0, 0, 0, 86, 123, 2, 1, 0),
         (0, 0x0C0B5E + 11 * (242 + 57), 2, ROM[0x0C214B + 12 * 9 + 9] or 10, 0, 120, 95, 0, 0, 5, 11, 162, 1, 1, 0)]   # parte 13: Aura Whirl medida (283E = 0x80 liga a dupla): 120 em +95, 11 em +162 (depois 109 em +190 e 6 em +311) [CERTO]   # Inimigo1: golpe e "Slow spell" (69 e 88) [CERTO: 7E:AEEF = 12 e 2]
# Tempo (ATB), medido no SNES em 7E:AFAB + k (herois 0-2, inimigos 3-): depois de agir o contador volta a 150 - 6 * velocidade (Hero1 13: 72,
# Hero3 6: 114, Inimigo1 e o da floresta, velocidade 9 no byte 9 da ficha: 96); no comeco da luta, 71 a menos (Hero1 1, Hero3 43, inimigos 25);
# desce 1 a cada ~2,1 quadros e para enquanto alguem age; a Slow spell dobra (Hero3 228) [CERTO: out/sn_atb_ini.py nas lutas da 119, 112 e 129]
# Herois: ficha da ROM (CC:0000 + 0x50 * n) e o que vem do equipamento, medido na memoria da batalha (7E:5E30 + 0x80 * n:
# velocidade +0x35, defesa +0x3B, arma +0x40); ataque basico (tipo, P, som) medido em 7E:AEEB/AEEF [CERTO para o Hero1 e a Hero3]
EQUIPA = {0: (13, 16, 3), 2: (6, 19, 5), 4: (11, 38, 6)}      # Hero5: velocidade e defesa da memoria do SNES ao entrar (7E2600 + 0x50*4: +0x38, +0x3E), arma
# Bronze Edge = 6 da tabela de armas (0x0C0262 + 5 * numero; a Wood Sword da 3 e a Air Gun 5, como o medido) [CERTO]
ATAQUE = {0: (1, 8, 79), 1: (2, 6, 67), 2: (2, 6, 68), 4: (1, 8, 78)}   # parte 9: Hero2 tiro P 6, som 67 29 quadros depois (out/m112_s_bt1, 875 e 904) [CERTO];
# Hero5 golpe P 8, som 78 (out/a130_s_bt1, 597 e 658; o segundo a agir, velocidade 11) [SUPOSICAO forte]


def texto(s):
    """Texto -> codigos do SNES (A0 = 'A')."""
    t = []
    for c in s:
        if "A" <= c <= "Z": t.append(0xA0 + ord(c) - 65)
        elif "a" <= c <= "z": t.append(0xBA + ord(c) - 97)
        elif "0" <= c <= "9": t.append(0xD4 + ord(c) - 48)
        else: t.append({"!": 0xDE, "?": 0xDF, "/": 0xE0, ":": 0xE3, ".": 0xE8, ",": 0xE9, " ": 0xEF, "(": 0xE5, ")": 0xE6, "%": 0xED}[c])     # ordem de ORD (converter.py)
    return t


def dados_c():
    s = (JOGO / "src" / "dados.c").read_text(encoding="latin1")
    lista = lambda nome: [int(x, 0) for x in re.search(nome + r"\[\d+\]=\{([^}]*)\}", s).group(1).replace("\n", "").split(",") if x.strip()]
    return lista("pal_caixa"), lista("tiles_caixa"), lista("mapa_caixa")


def md_rgb(c):
    return np.array([(c & 15) * 17, (c >> 4 & 15) * 17, (c >> 8 & 15) * 17])


def linhas_caixa(pal, tiles, mapa):
    """Brilho medio de cada linha de tiles do miolo da caixa (colunas 1 a 4 do mapa)."""
    cores = np.array([md_rgb(c).mean() for c in pal])
    r = []
    for y in range(10):
        v = []
        for x in range(1, 5):
            t = mapa[y * 32 + x] & 0x7FF
            for w in tiles[t * 8:t * 8 + 8]:
                v += [cores[w >> (28 - 4 * k) & 15] for k in range(8)]
        r.append(np.mean(v))
    return r


def escolhe(brilho_snes, brilho_md):
    return [min(range(1, 9), key=lambda k: abs(brilho_md[k] - b)) for b in brilho_snes]


def pintura(foto, x0, y0, w, h, pal):
    """Recorte da foto em cores da caixa (indice 0 = deixa o fundo da caixa). As letras e a barra usam so 5 cinzas exatos
    (media 255, 145, 100, 62 e 32); o fundo da janela do SNES nunca tem essas medias (65 a 122, outras)."""
    a = np.asarray(Image.open(foto).convert("RGB")).astype(int)
    cores = [md_rgb(c) for c in pal]
    px = []
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            p = a[y, x]
            px.append(min(range(2, 16), key=lambda k: np.abs(cores[k] - p).sum()) if int(p.mean()) in (255, 145, 100, 62, 32) else 0)
    return px


def main():
    pal, tiles, mapa = dados_c()
    g = np.load(AQUI / "batalha_glifos.npy")
    glifos = []
    for k in range(96):
        for y in range(8):
            v = 0
            for x in range(8): v = v << 2 | int(g[k, y, x])
            glifos += [v >> 8, v & 255]
    # linhas da caixa que mais se parecem com o degrade das janelas do SNES
    a = np.asarray(Image.open(FOTOS / "02500.png").convert("RGB")).astype(float).mean(2)
    b = np.asarray(Image.open(FOTOS / "03800.png").convert("RGB")).astype(float).mean(2)
    bm = linhas_caixa(pal, tiles, mapa)
    hud = [0] + escolhe([a[y:y + 8, 74:90].mean() for y in (16, 24, 32, 40)], bm) + [9]
    baixo = [0] + escolhe([b[192:200, 220:250].mean()], bm) + [9]
    hp = pintura(FOTOS / "02500.png", 152, 12, 14, 6, pal)
    mp = pintura(FOTOS / "02500.png", 183, 12, 15, 6, pal)
    cheia = pintura(FOTOS / "02420.png", 204, 18, 41, 9, pal)
    vazia = pintura(FOTOS / "02350.png", 204, 18, 41, 9, pal)
    ins = []
    for i in INIMIGOS:
        at = ROM[0x0C4700 + i * 23:0x0C4700 + i * 23 + 23]
        nome = list(ROM[0x0C6500 + i * 11:0x0C6500 + i * 11 + 11])
        while nome and nome[-1] == 0xEF: nome.pop()
        pr = ROM[0x0C5E00 + i * 7:0x0C5E00 + i * 7 + 7]
        g = [tuple(x) + (0, 0, 0)[len(x) - 6:] for x in GOLPES.get(i, [(10, 0x3E, 71, 0, 0, 0)])] + [(0,) * 9] * 3     # [SUPOSICAO] os outros: um golpe so, como o diabinho
        ins.append(dict(id=i, nome=nome, hp=at[0] | at[1] << 8, xp=pr[0] | pr[1] << 8, ouro=pr[2] | pr[3] << 8, tp=pr[6], atk=at[14], df=at[15], mdf=at[13], vel=at[9], g=g[:4]))
    hs = []
    for n in range(7):
        f = ROM[0x0C0000 + n * 0x50:0x0C0000 + n * 0x50 + 0x50]
        spd, df, arma = EQUIPA.get(n, (f[13], f[12], 0))                 # [SUPOSICAO] os outros: sem equipamento medido
        tipo, pot, som = ATAQUE.get(n, (1, 8, 79))                      # [SUPOSICAO] os outros golpeiam como o Hero1
        hs.append([f[3] | f[4] << 8, f[5] | f[6] << 8, f[7] | f[8] << 8, f[9] | f[10] << 8, f[11], f[15], f[17], spd, df, arma, f[18], tipo, pot, som])
    txt = {"b_txt_xp": texto("Got ") + [0xFE] + texto(" experience point(s)!"),
           "b_txt_tp": texto("Got ") + [0xFE] + texto(" tech point(s)!"),
           "b_txt_g": texto("Found ") + [0xFE] + texto("G!"),
           "b_txt_nivel": [0xE7] + texto("s level up!"),
           "b_txt_aprende": texto(" learned "),          # parte 9: "Hero1 learned Tec1!" [SUPOSICAO no texto]
           "b_txt_menu": texto("Att.") + [0xFF] + texto("Tech") + [0xFF] + texto("Item")}
    # ja em grupos de 8 pontos (u32, 4 bits por ponto), como o C usa: na RAM nao cabem mais (a memoria do Mega Drive esta no limite)
    def junta(px, w, x0, ng, nl):
        g = [[0] * ng for _ in range(nl)]
        for j in range(nl):
            for i in range(w):
                v = int(px[j * w + i])
                if v: g[j][((x0 + i) >> 3) - (x0 >> 3)] |= v << ((7 - ((x0 + i) & 7)) << 2)
        return ",".join("0x%X" % v for l in g for v in l)
    lst = lambda v, n=24: ",\n".join(",".join(str(x) for x in v[i:i + n]) for i in range(0, len(v), n))
    c = ["// Gerado por ferramentas/batalha.py: nao editar a mao.", "#include \"jogo.h\"", "#include \"batalha_dados.h\"", "",
         "const u8 b_glifos[96 * 16] = {\n%s};" % lst(glifos),
         "const u8 b_hud_linhas[6] = {%s};" % lst(hud), "const u8 b_baixo_linhas[3] = {%s};" % lst(baixo),
         "const u8 b_rot_hp[14 * 6] = {%s};" % lst(hp, 14), "const u8 b_rot_mp[15 * 6] = {%s};" % lst(mp, 15),
         "const u32 b_rot[2][6][3] = {%s,%s};" % (junta(hp, 14, 152, 3, 6), junta(mp, 15, 183, 3, 6)),
         "const u32 b_g_cheia[9][6] = {%s};" % junta(cheia, 41, 4, 6, 9), "const u32 b_g_vazia[9][6] = {%s};" % junta(vazia, 41, 4, 6, 9)]
    for k, v in txt.items():
        c.append("const u8 %s[] = {%s,0};" % (k, lst(v, 40)))
    c.append("const Inimigo b_inimigos[%d] = {" % len(ins))
    for e in ins:
        c.append("    {%d, {%s}, %d, %d, %d, %d, %d, %d, %d, %d, {%s}}," % (e["id"], ",".join(map(str, e["nome"] + [0] * (11 - len(e["nome"])))), e["hp"], e["atk"], e["df"], e["mdf"], e["vel"], e["xp"], e["ouro"], e["tp"],
                 ",".join("{%d,%d,%d,%d,%d,%d,%d,%d,%d}" % x for x in e["g"])))
    c.append("};")
    for k, (f, x, y, w, hh) in enumerate(MSGS):
        c.append("const u8 b_msg%d[%d] = {\n%s};" % (k + 1, w * hh, lst(pintura(FOTOS / f, x, y, w, hh, pal), w)))
    c.append("const u8 *const b_msgs[%d] = {NULL, %s};" % (len(MSGS) + 1, ", ".join("b_msg%d" % (k + 1) for k in range(len(MSGS)))))
    c.append("const u8 b_msgs_w[%d] = {0, %s};" % (len(MSGS) + 1, ", ".join(str(m[3]) for m in MSGS)))
    c.append("const Tecnica b_tecs[%d] = {" % len(TECS))
    for (h, a, mp, pot, raio, som, atr, tpn, m, al, s2, a2, par, mp2, tp2) in TECS:
        nome = list(ROM[a:a + 11])
        while nome and nome[-1] == 0xEF: nome.pop()
        c.append("    {%d, {%s}, %d, %d, %d, %d, %d, %d, %d, %d, %d, %d, %d, %d, %d}," % (h, ",".join(map(str, nome + [0] * (11 - len(nome)))), mp, pot, raio, som, atr, tpn, m, al, s2, a2, par, mp2, tp2))
    c.append("};")
    c.append("const u16 b_tp_tab[7][8] = {%s};" % ",".join("{%s}" % ",".join(str(ROM[0x0C26FA + 16 * h + 2 * t] | ROM[0x0C26FB + 16 * h + 2 * t] << 8) for t in range(8)) for h in range(7)))
    c.append("const u16 b_tp_ini[7] = {%s};" % ",".join(str(ROM[0x0C002D + 0x50 * h] | ROM[0x0C002E + 0x50 * h] << 8) for h in range(7)))
    c.append("const u8 b_tec_mp[57] = {%s};" % ",".join(str(ROM[0x0C253B + n]) for n in range(57)))
    c.append("const u8 b_uso[%d] = {%s};" % (4 * 24, ",".join(str(x) for x in ROM[0x0C05D0:0x0C05D0 + 4 * 24])))   # itens 0xBD a 0xD4: tipo, o que, vezes, quanto
    c.append("const Heroi_dados b_herois[7] = {")
    for h in hs: c.append("    {%s}," % ",".join(map(str, h)))
    c.append("};")
    # Subida de nivel (lido na ROM, conferido com 7E2600 + 0x50 * n nas cenas 112 a 132 do SNES, out/sn_ficha.py) [CERTO]:
    #   XP que falta de um nivel ao seguinte: 0x0C2630 + 2 * nivel (20, 40, 70, 110, 160, 220...); XP de cada um na ficha (+0x13)
    #   HP: 0x0C258A + 8 * n, pares (ate o nivel, quanto sobe); MP: 0x0C25C2 + 8 * n; o HP atual nao sobe
    #   atributos: 0x0C25FA + 7 * n, em centesimos por nivel; o atributo = o da ficha + (niveis subidos * cresc) / 100 [CERTO para o Hero1
    #   nos niveis 3 e 4; SUPOSICAO para os outros: no SNES a Hero3 e o Hero5 sobem um pouco diferente]
    xpt = [ROM[0x0C2630 + 2 * i] | ROM[0x0C2631 + 2 * i] << 8 for i in range(100)]
    c.append("const u16 b_xp_nivel[100] = {%s};" % ",".join(map(str, xpt)))
    c.append("const u8 b_hp_sobe[7][8] = {%s};" % ",".join("{%s}" % ",".join(map(str, ROM[0x0C258A + 8 * n:0x0C258A + 8 * n + 8])) for n in range(7)))
    c.append("const u8 b_mp_sobe[7][8] = {%s};" % ",".join("{%s}" % ",".join(map(str, ROM[0x0C25C2 + 8 * n:0x0C25C2 + 8 * n + 8])) for n in range(7)))
    # forca (Power), pontaria (Hit), defesa magica, velocidade e vigor (Stamina, que vai na defesa), na ordem do cresc. da ROM: 0, 3, 6, 2, 1
    c.append("const u8 b_cresce[7][5] = {%s};" % ",".join("{%s}" % ",".join(str(ROM[0x0C25FA + 7 * n + k]) for k in (0, 3, 6, 2, 1)) for n in range(7)))
    c.append("const u16 b_xp_ficha[7] = {%s};" % ",".join(str(ROM[0x0C0013 + n * 0x50] | ROM[0x0C0014 + n * 0x50] << 8) for n in range(7)))
    # Equipamento e atributos de agora (o que o SNES poe em 7E2600 + 0x50 * n, +0x36 a +0x3E) [CERTO: medido no SNES mudando poder, pontaria, arma e
    # acessorio, out/atk*.py e out/acc.py da parte 8]: atributos da ficha (+0x0B, na ordem poder, vigor, velocidade, magia, pontaria, evasao, defesa magica)
    # mais o que os niveis deram mais o acessorio; ataque = (4 * poder + 5 * arma / 3) / 3, e no Hero2 e na Hero3 (de longe) 2 * (pontaria + arma) / 3;
    # defesa = vigor + elmo + armadura. Arma e armadura do prologo nao mexem nos atributos (medido: nenhuma de 1 a 0x94 muda).
    c.append("const u8 b_ficha7[7][7] = {%s};" % ",".join("{%s}" % ",".join(str(ROM[0x0C000B + n * 0x50 + k]) for k in range(7)) for n in range(7)))
    c.append("const u8 b_cresce7[7][7] = {%s};" % ",".join("{%s}" % ",".join(str(ROM[0x0C25FA + 7 * n + k]) for k in (0, 1, 2, 5, 3, 4, 6)) for n in range(7)))
    # parte 9: na subida de nivel o SNES refaz cada atributo como A + (nivel - 1) * cresc / 100 (conta inteira) [CERTO: Hero1 do 1 ao 5, Hero5 5 e 6 e Hero3
    # 3 a 5 em out/*_s_*.sta]. A = ficha - (nivel da ficha - 1) * cresc / 100, menos na Hero3, cuja ficha (nivel 2) nao esta na curva: A medido =
    # 2 6 6 8 8 7 7 (poder, vigor, velocidade, magia, pontaria, evasao, defesa magica); antes da primeira subida vale a ficha [CERTO]
    cr7 = [[ROM[0x0C25FA + 7 * n + k] for k in (0, 1, 2, 5, 3, 4, 6)] for n in range(7)]
    base7 = [[ROM[0x0C000B + n * 0x50 + k] - (ROM[0x0C0012 + n * 0x50] - 1) * cr7[n][k] // 100 for k in range(7)] for n in range(7)]
    base7[2] = [2, 6, 6, 8, 8, 7, 7]
    c.append("const u8 b_base7[7][7] = {%s};" % ",".join("{%s}" % ",".join(str(max(0, v)) for v in b) for b in base7))
    c.append("const u8 b_equipo[7][4] = {%s};" % ",".join("{%s}" % ",".join(str(ROM[0x0C0027 + n * 0x50 + k]) for k in range(4)) for n in range(7)))
    c.append("const u8 b_arma[%d] = {%s};" % (0x5B, ",".join(str(ROM[0x0C0262 + 5 * i]) for i in range(0x5B))))
    c.append("const u8 b_armadura[%d] = {%s};" % (0x95, ",".join(str(ROM[0x0C0370 + 3 * i]) for i in range(0x95))))
    # acessorio (0x95 em diante): 4 bytes em 0x0C0531; com o bit 0x40 o segundo e o numero do bonus em 0x0C29D7 (2 bytes: atributos e quanto)
    # bits: 0x80 poder, 0x40 velocidade, 0x20 vigor, 0x10 pontaria, 0x08 evasao, 0x04 magia, 0x02 defesa magica [CERTO: Bandana, Ribbon, Power Glove...]
    ac = [ROM[0x0C0532 + 4 * i] if ROM[0x0C0531 + 4 * i] & 0x40 else 0 for i in range(0xBC - 0x95)]
    c.append("const u8 b_acess[%d] = {%s};" % (len(ac), ",".join(map(str, ac))))
    nb = max(ac) + 1
    c.append("const u8 b_bonus[%d][2] = {%s};" % (nb, ",".join("{%d,%d}" % (ROM[0x0C29D7 + 2 * i], ROM[0x0C29D8 + 2 * i]) for i in range(nb))))
    (JOGO / "src" / "batalha_dados.c").write_text("\n".join(c) + "\n", encoding="latin1")
    h = ["// Gerado por ferramentas/batalha.py: nao editar a mao.", "#ifndef BATALHA_DADOS_H", "#define BATALHA_DADOS_H",
         "typedef struct { u8 p, defesa, som, jeito, som2, msg; u16 a_som, a_som2, a_dano; } Golpe;   // jeito 2: de longe em todos; a_: quadros (0 = o de sempre)",
         "#define MSG_ALT 10",
         "typedef struct { u8 heroi, nome[11], mp, p, raio, som, atraso, tp, msg, alvo, som2, atraso2, par, mp2, tp2; } Tecnica;   // par: o parceiro da dupla (255 = simples)   // tp: a ordem em que o heroi aprende (0 = a primeira)",
         "extern const u16 b_tp_tab[7][8], b_tp_ini[7]; extern const u8 b_tec_mp[57], b_uso[96];",
         "#define N_TECS %d" % len(TECS), "extern const Tecnica b_tecs[N_TECS];",
         "typedef struct { u8 id, nome[11]; u16 hp; u8 atk, df, mdf, vel; u16 xp, ouro; u8 tp; Golpe g[4]; } Inimigo;",
         "typedef struct { u16 hp, hpm, mp, mpm; u8 forca, pontaria, mdf, vel, df, arma, nivel, tipo, p, som; } Heroi_dados;",
         "#define N_INIMIGOS %d" % len(ins),
         "extern const u8 b_glifos[96 * 16], b_hud_linhas[6], b_baixo_linhas[3];", "extern const u32 b_rot[2][6][3], b_g_cheia[9][6], b_g_vazia[9][6];",
         "extern const u8 %s;" % ", ".join(k + "[]" for k in txt), "extern const Inimigo b_inimigos[N_INIMIGOS];", "extern const Heroi_dados b_herois[7];", "extern const u16 b_xp_nivel[100], b_xp_ficha[7]; extern const u8 b_hp_sobe[7][8], b_mp_sobe[7][8], b_cresce[7][5];", "extern const u8 b_ficha7[7][7], b_cresce7[7][7], b_base7[7][7], b_equipo[7][4], b_arma[], b_armadura[], b_acess[], b_bonus[][2];", "extern const u8 *const b_msgs[]; extern const u8 b_msgs_w[];", "#endif"]
    (JOGO / "src" / "batalha_dados.h").write_text("\n".join(h) + "\n", encoding="latin1")
    print("hud", hud, "baixo", baixo, "inimigos", [(hex(e["id"]), e["hp"], e["xp"], e["ouro"], e["tp"]) for e in ins])


if __name__ == "__main__":
    main()

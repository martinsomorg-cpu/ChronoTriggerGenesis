"""Menu do jogo (botao X no SNES; X no Mega Drive): le cada tela do SNES (referencia/gabarito/menu/*.sta, gravados por out/menu_grava.py),
converte e gera res/menu_jogo.bin (nos bancos da fita) e src/menu_dados.h; o motor e src/menu_jogo.c.
  fundo (camadas 2 e 3: caixas com o degrade da soma de cor e os textos de largura variavel) -> plano B, paletas 1 e 2 (com sombra)
  letras (camada 1, mapa 32x64; o numero do tile e o codigo da letra) -> plano A 32x64, paleta 0, com a rolagem por par de colunas
      que o SNES faz trocando o modo 1 pelo 2 (HDMA): remapeia() deixa so as trocas de fase, que o C faz na interrupcao de linha
  retrato e placa do elemento -> 48 tiles na paleta 3, por heroi
  barra de icones -> sprites: a caixa (paleta 1) e os icones/mao (paleta 0)
Uso: python ferramentas/menu_jogo.py"""
import sys
import numpy as np
from pathlib import Path
from PIL import Image
from cores import CLARO, SOMBRA, LAB_MD, escolhe, lab, palavra
from original import Original, RAIZ
from ppu import Quadro
from telas import Banco, erro_caixa, paletas_caixa

G = RAIZ.parent / "referencia/gabarito/menu"
FUNDOS = ["st_c", "st2", "eq_c", "it", "tec_c", "conf", "troca", "save"]     # uma por desenho de caixas
POP = "pop"                                                                   # a barra de icones por cima do status
HEROIS = {0: "st_c", 2: "st_l", 4: "st_f"}                                    # retrato e placa: Hero1, Hero3, Hero5 (Hero2: SUPOSICAO, falta o estado)
ESTILOS = [("st_c", 0), ("st_c", 4), ("tec_c", 3), ("eq_c", 7), ("i_d10", 2)]   # 4: amarela (item que da para usar agora)   # paletas de letra usadas pelo jogo para escrever (0 branca, 4 apagada...)


ALIAS = {"it": "i_lista"}   # parte 8: a tela de itens sai de um estado com 14 itens (o SNES monta a rolagem de 12 em 12 so para as linhas que tem)


def foto_sem(nome, *esconde):
    """Foto do SNES (5 bits) do estado com camadas escondidas (1 a 4 fundos, 5 objetos)."""
    nome = ALIAS.get(nome, nome)
    o = Original()
    o.restaura((G / f"{nome}.sta").read_bytes())
    o.camadas(*esconde)
    o.roda(1)
    return np.array(o.foto().convert("RGB"))[:224, :256].astype(int) >> 3


def celula(im, l, c): return im[l * 8:l * 8 + 8, c * 8:c * 8 + 8].reshape(-1, 3)


def converte_caixa(im, B, luz, sombra, pal_luz=1, pal_sombra=2, outra=None, forca_luz=()):
    """Como telas.converte, com a sombra na paleta 2. outra(l, c) -> (paleta MD, cores) para celulas de arte."""
    mapa, ver = np.zeros((28, 32), int), np.zeros((224, 256, 3))
    for l in range(28):
        for c in range(32):
            x = celula(im, l, c)
            if not x.any():
                continue
            s, ot = 0, outra(l, c) if outra else None
            if ot:
                q, pal = ot
                D, cor = ((lab(x / 31)[:, None] - LAB_MD[pal]) ** 2).sum(-1), CLARO[pal]
            else:
                a, b = erro_caixa(x, CLARO)[:, luz], erro_caixa(x, SOMBRA)[:, sombra]
                s = int(b.min(1).sum() < a.min(1).sum()) and (l, c) not in forca_luz   # parte 9: letra do plano A (prioridade 1) tira a sombra da celula inteira
                D, q, cor = (b, pal_sombra, SOMBRA[sombra]) if s else (a, pal_luz, CLARO[luz])
            i = D.argmin(1)
            ver[l * 8:l * 8 + 8, c * 8:c * 8 + 8] = cor[i].reshape(8, 8, 3)
            n, e = B.poe((1 + i).reshape(8, 8))
            mapa[l, c] = (1 - s) << 15 | q << 13 | (e >> 1) << 12 | (e & 1) << 11 | n
    return mapa, ver


def mapa_visto(Q, k):
    """Palavras da camada k como aparecem na tela (28 x 32), com a rolagem da linha 0."""
    w = Q.mapa(k)
    H, V = [np.asarray(z).astype(int) for z in Q.rolagem(k)]      # o SNES muda a rolagem no meio da tela (HDMA): vale a da primeira linha de cada faixa de 8
    return np.array([[w[((8 * l + V[8 * l] + 1) // 8) % w.shape[0], ((8 * c + H[8 * l]) // 8) % w.shape[1]] for c in range(32)] for l in range(28)])


def rgb_tile(Q, t, p, bpp=4):
    px = Q.tiles(0, bpp)[t]
    return np.where(px[..., None] > 0, Q.rgb[16 * p + px], -1)       # -1 = transparente


LOJA = ("loja0", "loja")
TELAS = ["st_c", "st2", "eq_c", "it", "tec_c", "conf", "troca", "loja0", "loja"]     # parte 11: loja (C8 80+): loja0 = Buy/Sell, loja = a lista (out/sn_loja29.py, loja 8C)    # telas desenhadas (fundo + letras); a barra de icones vai por cima
SPRITES = ["st_c", "pop", "pop_it", "pop_tec", "pop_conf", "pop_troca", "save", "it", "tec_c", "eq_c", "conf", "troca", "loja0", "loja"]
ARTE = [(l, c) for l in range(3, 9) for c in range(15, 21)] + [(l, c) for l in range(3, 5) for c in range(22, 28)]   # retrato 6x6 e placa 6x2, sempre no mesmo lugar
# celulas que o menu_jogo.c escreve: (linha de, ate, coluna de, ate, passo das linhas) -- para a rolagem nao deixar de cuidar delas
_ST = [(3, 7, 3, 13, 1), (9, 13, 3, 13, 1), (15, 19, 3, 13, 1), (22, 23, 8, 13, 1), (24, 25, 4, 12, 1)]
_PAINEL = [(6, 7, 22, 27, 1), (8, 9, 27, 29, 1), (10, 17, 17, 28, 2), (18, 23, 19, 21, 2), (18, 23, 27, 29, 2), (24, 25, 27, 29, 1), (25, 26, 22, 29, 1), (26, 27, 24, 29, 1)]
DINAMICO = {"st_c": _ST + _PAINEL, "st2": _ST + _PAINEL, "eq_c": _ST[:1] + _PAINEL + [(10, 11, 3, 14, 1)], "it": [(5, 24, 5, 30, 2)], "tec_c": [(3, 4, 5, 16, 1), (4, 6, 8, 15, 1), (6, 7, 13, 15, 1), (8, 28, 18, 29, 2)],
            "loja": [(5, 21, 14, 30, 2), (6, 7, 5, 9, 1), (9, 10, 5, 11, 1), (14, 15, 5, 11, 1), (17, 18, 5, 11, 1)], "loja0": [(9, 10, 5, 11, 1), (14, 15, 5, 11, 1), (17, 18, 5, 11, 1)]}
LIMPA = {"it"}
POR_LINHA = 2                             # escritas na VSRAM por linha com a imagem no ar, na conferencia (medido no GPGX: 9 pares em 4 linhas)
V_LIMITE = 0xC000 // 32                   # tiles abaixo dos planos (tela_inicia: 64x32, o SGDK poe os planos, a janela e os sprites de 0xC000 em diante) [CERTO: vdp.c]


def efetiva(Q):
    """Rolagem vertical da camada 1 em cada linha e coluna de 8 pontos: o SNES troca o modo 1 pelo 2 (deslocamento por coluna, tabela na camada 3) por HDMA."""
    modo = np.asarray(Q.por_linha(0x05, Q.reg[5])).astype(int) & 7
    V1 = np.asarray(Q.rolagem(0)[1]).astype(int)
    H3, V3 = [np.asarray(z).astype(int) for z in Q.rolagem(2)]
    w3, E = Q.mapa(2), np.zeros((224, 32), int)
    for y in range(224):
        E[y] = V1[y]
        if modo[y] == 2:
            for col in range(1, 32):
                b = int(w3[((V3[y] >> 3) + 1) % w3.shape[0], ((col - 1) + (H3[y] >> 3)) % w3.shape[1]])
                if b >> 13 & 1: E[y, col] = b & 0x3FF
    return E


def por_par(Q):
    """O Mega Drive rola de 16 em 16 pontos (2 colunas): a rolagem de cada par em cada linha e quantos pares ficam com uma celula errada."""
    E, w, erro = efetiva(Q), Q.mapa(0), 0
    R = np.zeros((224, 16), int)
    lin = lambda y, V, c: w[((y + V + 1) % 512) // 8, c]
    for y in range(224):
        for p in range(16):
            a, b = E[y, 2 * p], E[y, 2 * p + 1]
            ok_a = a == b or lin(y, a, 2 * p + 1) == lin(y, b, 2 * p + 1)
            ok_b = lin(y, b, 2 * p) == lin(y, a, 2 * p)
            R[y, p] = a if ok_a or not ok_b else b
            erro += not (ok_a or ok_b)
    return R, erro


def remapeia(lm0, R, dinamico, BL, arte):
    """Mapa do plano A e rolagem por par de colunas que mostram o mesmo que o SNES com o minimo de trocas de rolagem no meio da tela
    (com a imagem no ar o video aceita poucas escritas por linha: uma troca de 9 pares levava 4 linhas e chegava atrasada).
    Cada par muda de rolagem so quando a fase (linha dentro da celula) muda; uma linha do SNES que cai noutra linha do mapa e copiada para la.
    Devolve o mapa novo, a linha nova de cada linha do SNES em cada par (255 = nao aparece) e as trocas (linha, mascara, 16 valores)."""
    lm = lm0.copy()
    for l0, l1, c0, c1, passo in dinamico:              # as celulas que o C escreve contam como cheias
        for l in range(l0, l1, passo):
            for c in range(c0, c1):
                if not lm[l, c]: lm[l, c] = -1
    vazia = lambda r, p: not lm[r, 2 * p] and not lm[r, 2 * p + 1]
    novo, mdrow = np.zeros_like(lm0), np.full((16, 64), 255, int)
    dyn = np.zeros(lm0.shape, bool)                     # parte 8: celulas que o C escreve (o conteudo delas nao se conhece aqui)
    trocas = {}
    Vini = [0] * 16
    for p in range(16):
        usada, onde, V = {}, {}, None                   # usada: linha do mapa novo -> linha do SNES; onde: o contrario
        for y in range(224):
            sl = (y + int(R[y, p]) + 1) % 512; sr, fase = sl // 8, sl % 8
            if V is not None:
                ml = (y + V) % 512; mr = ml // 8
                if ml % 8 == fase:
                    if usada.get(mr) == sr: continue
                    if vazia(sr, p) and (mr not in usada or usada[mr] is None): usada.setdefault(mr, None); continue
                    if mr not in usada and sr not in onde: usada[mr] = sr; onde[sr] = mr; continue
            if sr in onde: alvo = onde[sr]
            elif vazia(sr, p):
                alvo = next((r for r in [sr] + list(range(63, -1, -1)) if r not in usada or usada[r] is None), sr); usada.setdefault(alvo, None)
            else:
                alvo = next((r for r in [sr] + list(range(63, -1, -1)) if r not in usada), None)    # parte 8: uma linha que mostrou o vazio nao recebe letras (o C escreve depois)
                if alvo is None: alvo = next(r for r in [sr] + list(range(63, -1, -1)) if usada[r] is None and r != (y + (V or 0)) % 512 // 8)
                usada[alvo] = sr; onde[sr] = alvo
            Vn = (alvo * 8 + fase - y) % 512
            if V is None: Vini[p] = Vn
            else: trocas.setdefault(y, {})[p] = Vn
            V = Vn
        for sr, mr in onde.items():
            novo[mr, 2 * p:2 * p + 2] = lm0[sr, 2 * p:2 * p + 2]; mdrow[p, sr] = mr
            dyn[mr, 2 * p:2 * p + 2] = lm[sr, 2 * p:2 * p + 2] == -1
    # cada troca o mais cedo possivel: enquanto as linhas de antes mostram o mesmo com a rolagem nova
    def pontos(y, V, p):
        yy = (y + V) % 512; out = []
        for c in (2 * p, 2 * p + 1):
            if dyn[yy // 8, c]: out.append(("d", yy)); continue       # so e igual se for a mesma linha do mapa
            w = int(novo[yy // 8, c])
            if not w: out += [0] * 8; continue
            px = arte[w & 0xFF] if w & 0x40000000 else BL.l[w & 0x7FF]
            if not w & 0x40000000: px = px[:, ::-1] if w >> 11 & 1 else px; px = px[::-1] if w >> 12 & 1 else px
            out += list(px[yy % 8] > 0)
        return out
    cedo, atual, ult = {}, list(Vini), [0] * 16
    for y in sorted(trocas):
        for p, Vn in trocas[y].items():
            e = y
            while e - 1 > ult[p] and y - e < 8 and pontos(e - 1, Vn, p) == pontos(e - 1, atual[p], p): e -= 1
            cedo.setdefault(e, {})[p] = Vn; atual[p] = Vn; ult[p] = y
    lst, V = [(0, 0xFFFF, list(Vini))], list(Vini)          # cada troca leva os 16 valores: o C escreve de uma vez do primeiro ao ultimo par que muda
    for y, d in sorted(cedo.items()):
        for p, v in d.items(): V[p] = v
        lst.append((y, sum(1 << p for p in d), list(V)))
    return novo, mdrow, lst


def be16(v): return b"".join(int(x & 0xFFFF).to_bytes(2, "big") for x in v)


def tiles_md(lista):                      # 8x8 indices 0-15 -> 32 bytes cada
    out = bytearray()
    for t in lista:
        for r in t:
            for i in range(0, 8, 2):
                out.append(int(r[i]) << 4 | int(r[i + 1]))
    return bytes(out)


if __name__ == "__main__":
    ROTULOS = ["q_eq", "q_elmo", "q_armad", "q_acess", "i_aa"]       # parte 8: "Weapon", "Helmet", "Armor", "Accessory" (camada 1, linha 10) na troca de equipamento
    nomes = set(TELAS + [POP] + list(HEROIS.values()) + [e for e, _ in ESTILOS] + SPRITES + ROTULOS)
    Qs = {n: Quadro((G / f"{ALIAS.get(n, n)}.sta").read_bytes()) for n in nomes}
    e_arte = lambda n, p: p in (3, 6) and (n.startswith("st") or n.startswith("eq"))
    # ---------------------------------------------------------------- paleta 0: letras, icones e mao
    amostra = []
    for n in TELAS:
        Q = Qs[n]
        for e in Q.mapa(0).ravel():
            t, p = int(e & 0x3FF), int(e >> 10 & 7)
            if t and not e_arte(n, p):
                x = rgb_tile(Q, t, p); amostra.append(x[x[..., 0] >= 0])
    for n, p in ESTILOS:
        for code in list(range(0x20, 0x30)) + list(range(0xA0, 0x100)):
            x = rgb_tile(Qs[n], code, p); amostra.append(x[x[..., 0] >= 0])
    for n in SPRITES:
        for o in Qs[n].objetos():
            amostra.append(Qs[n].rgb[o[5]][o[5] > 0])
    u, ct = np.unique(np.concatenate(amostra), axis=0, return_counts=True)
    P0 = np.array(escolhe(ct ** .5, ((lab(u / 31)[:, None] - LAB_MD) ** 2).sum(-1), 15)); L0 = LAB_MD[P0]
    print("paleta 0:", len(P0), "cores de", len(u))
    # ---------------------------------------------------------------- fundos: camada 2 e 3 juntas (caixas, degrade, textos de largura variavel) no plano B
    fotos = {n: foto_sem(n, 1, 5) for n in TELAS}
    pop = np.clip(np.round(foto_sem(POP, 1, 5) / 0.8), 0, 31).astype(int)   # brilho 10 de 15 com a barra aberta
    # ---------------------------------------------------------------- letras (camada 1, mapa inteiro 32x64) no plano A
    def tile_md(x, lab_pal):
        v = x[..., 0] >= 0
        i = ((lab(np.clip(x, 0, 31) / 31)[..., None, :] - lab_pal[None, None]) ** 2).sum(-1).argmin(-1)
        return np.where(v, 1 + i, 0).astype(np.uint8)
    BL = Banco()
    letras = {}
    for n in TELAS:
        Q = Qs[n]; w = Q.mapa(0); mm = np.zeros(w.shape, int)
        for l in range(w.shape[0]):
            for c in range(w.shape[1]):
                t, p, f = int(w[l, c] & 0x3FF), int(w[l, c] >> 10 & 7), int(w[l, c] >> 14 & 3)
                if not t: continue
                if e_arte(n, p) and (l, c) in ARTE:
                    mm[l, c] = 1 << 15 | 3 << 13 | (1 << 14 if False else 0) | (0x8000 >> 16) | ARTE.index((l, c)) | 0x4000_0000; continue   # marca: arte (o C troca pelo tile do heroi)
                x = rgb_tile(Q, t, p)
                if f & 1: x = x[:, ::-1]
                if f & 2: x = x[::-1]
                if (x[..., 0] < 0).all(): continue
                k, e = BL.poe(tile_md(x, L0))
                mm[l, c] = 1 << 15 | (e >> 1) << 12 | (e & 1) << 11 | k
        letras[n] = mm
    def luz_de(n, celulas=None):                    # parte 9: celulas da tela onde o plano A pode ter letras (do molde ou escritas pelo C)
        R = por_par(Qs[n])[0]; lm = letras[n]; dyn = np.zeros(lm.shape, bool)
        for l0, l1, c0, c1, passo in (DINAMICO.get(n, []) if celulas is None else celulas):
            for l in range(l0, l1, passo): dyn[l, c0:c1] = True
        so1 = (foto_sem(n, 5) != fotos[n]).any(-1) if celulas is None else np.zeros((224, 256), bool)   # o que a camada 1 mostra de fato (letras do molde)
        return {(y // 8, c) for y in range(224) for c in range(32) if so1[y, c * 8:c * 8 + 8].any() or dyn[(y + int(R[y, c // 2]) + 1) % 512 // 8, c]}
    forca = {n: luz_de(n) for n in TELAS}
    T0 = [n for n in TELAS if n not in LOJA]       # parte 11: as cores saem so das telas do menu (a loja usa as mesmas; o menu aprovado nao muda)
    luz, sombra = paletas_caixa([fotos[n] for n in T0] + [pop], [lambda l, c: False] * (len(T0) + 1), [forca[n] for n in T0] + [set()])
    BB, BBL = Banco(), Banco()                      # parte 11: a loja tem os tiles de fundo dela (carregados no mesmo lugar ao abrir a loja)
    banco_de = {n: BBL if n in LOJA else BB for n in TELAS}
    fundos = {n: converte_caixa(fotos[n], banco_de[n], luz, sombra, forca_luz=forca[n]) for n in TELAS}
    print("fundos:", len(BB.l) - 1, "tiles; loja:", len(BBL.l) - 1)
    assert len(BBL.l) <= len(BB.l), "os fundos da loja passam dos do menu"
    # caixa da barra de icones: no SNES ela fica na camada 2 e tapa a camada 1; aqui vai em sprites (paleta 1), por cima de tudo
    dif = Qs[POP].mapa(1) != Qs["st_c"].mapa(1)
    lin, col = np.nonzero(dif[:28]); cp = (int(lin.min()), int(lin.max()) + 1, int(col.min()), int(col.max()) + 1)
    cx, err = np.zeros(((cp[1] - cp[0]) * 8, (cp[3] - cp[2]) * 8), np.uint8), []
    for l in range(cp[0], cp[1]):
        for c in range(cp[2], cp[3]):
            x = celula(pop, l, c); D = erro_caixa(x, CLARO)[:, luz]; err.append(D.min(1).mean())
            cx[(l - cp[0]) * 8:(l - cp[0]) * 8 + 8, (c - cp[2]) * 8:(c - cp[2]) * 8 + 8] = (1 + D.argmin(1)).reshape(8, 8)
    print("barra: linhas", cp[:2], "colunas", cp[2:], "erro medio", round(float(np.mean(err)), 2))
    n_moldes = len(BL.l) - 1
    CODIGOS = list(range(0x20, 0x30)) + list(range(0xA0, 0x100))
    fonte = []
    for n, p in ESTILOS:
        fonte.append([BL.poe(tile_md(rgb_tile(Qs[n], code, p), L0))[0] if (rgb_tile(Qs[n], code, p)[..., 0] >= 0).any() else 0 for code in CODIGOS])
    print("letras:", n_moldes, "dos moldes,", len(BL.l) - 1, "com as de escrever")
    # ---------------------------------------------------------------- retrato e placa de cada heroi (paleta 3), sempre os 48 tiles na ordem de ARTE
    artes = {}
    for k, n in HEROIS.items():
        Q = Qs[n]; w = Q.mapa(0)
        cel = [rgb_tile(Q, int(w[l, c] & 0x3FF), int(w[l, c] >> 10 & 7)) for l, c in ARTE]
        px = np.concatenate([x.reshape(-1, 3) for x in cel]); px = px[px[:, 0] >= 0]
        u, ct = np.unique(px, axis=0, return_counts=True)
        pal = np.array(escolhe(ct ** .5, ((lab(u / 31)[:, None] - LAB_MD) ** 2).sum(-1), 15))
        artes[k] = (pal, [tile_md(x, LAB_MD[pal]) for x in cel])
    # Hero2: falta o menu dela no SNES. O retrato e o da tela do nome (o da Hero3 la e igual ponto a ponto ao do menu) [CERTO para a Hero3];
    # a placa e a da Agua, a mesma do Hero5 [SUPOSICAO: a Hero2 tambem e Agua no jogo]
    o = Original(); o.restaura((G.parent / "nome_hero2.sta").read_bytes()); o.roda(1)
    rm = np.array(o.foto().convert("RGB"))[:224, :256].astype(int) >> 3
    Qf, wf = Qs[HEROIS[4]], Qs[HEROIS[4]].mapa(0)
    cel = [rm[16 + (l - 3) * 8:24 + (l - 3) * 8, 88 + (c - 15) * 8:96 + (c - 15) * 8] if c <= 20 else rgb_tile(Qf, int(wf[l, c] & 0x3FF), int(wf[l, c] >> 10 & 7)) for l, c in ARTE]
    px = np.concatenate([x.reshape(-1, 3) for x in cel]); px = px[px[:, 0] >= 0]
    u, ct = np.unique(px, axis=0, return_counts=True)
    pal = np.array(escolhe(ct ** .5, ((lab(u / 31)[:, None] - LAB_MD) ** 2).sum(-1), 15))
    artes[1] = (pal, [tile_md(x, LAB_MD[pal]) for x in cel])
    # ---------------------------------------------------------------- objetos (mao, icones da barra) de cada estado: sprites do Mega Drive na paleta 0
    BS = Banco(); BS.l = BS.l[:1]; BS.t = {}            # sem espelhar: um sprite do Mega Drive espelha inteiro
    def poe_s(x):
        b = x.astype(np.uint8).tobytes()
        if b not in BS.t: BS.t[b] = len(BS.l); BS.l.append(x.astype(np.uint8))
        return BS.t[b]
    spr = {}
    for n in SPRITES:
        Q = Qs[n]; lst = []
        for _, x, y, w, h, px, pr in Qs[n].objetos():
            if (px[px > 0].min() - 128) // 16 not in (0, 7): continue          # so a mao, os icones e as setas; os herois andando ficam para depois
            rgb = Q.rgb[px]; v = px > 0
            i = ((lab(rgb / 31)[..., None, :] - L0[None, None]) ** 2).sum(-1).argmin(-1)
            t = np.where(v, 1 + i, 0)
            ts = [t[r * 8:r * 8 + 8, c * 8:c * 8 + 8].astype(np.uint8) for c in range(w // 8) for r in range(h // 8)]   # coluna por coluna, como o Mega Drive
            b = b"".join(z.tobytes() for z in ts)
            if b not in BS.t: BS.t[b] = len(BS.l); BS.l += ts                  # o sprite inteiro em tiles seguidos
            ts = [BS.t[b]]
            lst.append((x, y, (w // 8 - 1) << 2 | (h // 8 - 1), ts[0]))
        spr[n] = lst
    pecas, y0 = [], 0
    for h in [4] * ((cp[1] - cp[0]) // 4) + ([(cp[1] - cp[0]) % 4] if (cp[1] - cp[0]) % 4 else []):
        x0 = 0
        for w in [4] * ((cp[3] - cp[2]) // 4) + ([(cp[3] - cp[2]) % 4] if (cp[3] - cp[2]) % 4 else []):
            t = cx[y0 * 8:(y0 + h) * 8, x0 * 8:(x0 + w) * 8]
            ts = [t[r * 8:r * 8 + 8, c * 8:c * 8 + 8].astype(np.uint8) for c in range(w) for r in range(h)]
            pecas.append((cp[2] * 8 + x0 * 8, cp[0] * 8 + y0 * 8, (w - 1) << 2 | (h - 1), len(BS.l))); BS.l += ts
            x0 += w
        y0 += h
    spr["caixa"] = pecas
    print("sprites:", len(BS.l) - 1, "tiles;", {n: len(v) for n, v in spr.items()})
    # ---------------------------------------------------------------- parte 12: bonecos dos herois (telas de tecnica e troca): parados, como no SNES (tec_m: grupo
    # Hero1, Hero2, Hero3, gravado por out/bon30_grava.py; tec: o Hero5 na vaga 3). Uma paleta de 15 cores para os quatro (a 3, livre sem o retrato) [SUPOSICAO: cores juntas]
    BON = {0: ("tec_m", 1, 0), 1: ("tec_m", 2, 1), 2: ("tec_m", 3, 2), 4: ("tec", 5, 2)}
    bon_px = {}
    for hh, (n, pl, vg) in BON.items():
        Qb = Quadro((G / f"{n}.sta").read_bytes()); lst = []
        for _, x, y, w, hgt, px, pr in Qb.objetos():
            if (px > 0).any() and (px[px > 0].min() - 128) // 16 == pl: lst.append((x - 12, y - 24 - 48 * vg, w, hgt, Qb.rgb[px], px > 0))
        bon_px[hh] = lst
    amb = np.concatenate([rgb[v] for l in bon_px.values() for x, y, w, hgt, rgb, v in l])
    u, ct = np.unique(amb, axis=0, return_counts=True)
    PB = np.array(escolhe(ct ** .5, ((lab(u / 31)[:, None] - LAB_MD) ** 2).sum(-1), 15)); LB = LAB_MD[PB]
    bon = {}
    for hh, l in bon_px.items():
        ts_h, sp_h = [], []
        for x, y, w, hgt, rgb, v in l:
            i = ((lab(rgb / 31)[..., None, :] - LB[None, None]) ** 2).sum(-1).argmin(-1); t = np.where(v, 1 + i, 0)
            sp_h.append((x, y, (w // 8 - 1) << 2 | (hgt // 8 - 1), len(ts_h)))
            ts_h += [t[r * 8:r * 8 + 8, c * 8:c * 8 + 8].astype(np.uint8) for c in range(w // 8) for r in range(hgt // 8)]
        assert len(ts_h) <= 16, "boneco com mais de 16 tiles"
        bon[hh] = (sp_h, ts_h)
    print("bonecos:", {hh: len(v[1]) for hh, v in bon.items()}, "tiles; paleta", len(PB))
    # ---------------------------------------------------------------- remendos do plano B (parte 8): a descricao de cada item e tecnica (texto de largura
    # variavel da camada 3 do SNES, gravado por out/desc_grava.py) e o quadro dos herois ao usar um item (i_aa sem a camada 3: os numeros vao no plano A)
    def remendo(im, l0, l1, c0, c1, forca_luz=()):
        Bq = Banco(); m = []
        for l in range(l0, l1):
            for c in range(c0, c1):
                x = celula(im, l, c)
                if not x.any(): m.append(0); continue
                a, b = erro_caixa(x, CLARO)[:, luz], erro_caixa(x, SOMBRA)[:, sombra]
                sb = int(b.min(1).sum() < a.min(1).sum()) and (l, c) not in forca_luz
                Dd, q = (b, 2) if sb else (a, 1)
                n, e = Bq.poe((1 + Dd.argmin(1)).reshape(8, 8))
                m.append((1 - sb) << 15 | q << 13 | (e >> 1) << 12 | (e & 1) << 11 | n)
        return [l0, c0, l1 - l0, c1 - c0, len(Bq.l) - 1] + m, Bq.l[1:]
    rem, rem_unico = {}, {}
    def guarda(nome, r):
        k = be16(r[0]) + tiles_md(r[1]) if r[1] else be16(r[0])
        rem[nome] = rem_unico.setdefault(k, len(rem_unico)); return r[0][4]
    ITENS_DESC = list(range(0x95, 0xBC)) + list(range(0xBD, 0xD5))
    n_desc = max([guarda(f"i{i:02x}", remendo(foto_sem(f"desc/i{i:02x}", 1, 5), 7, 9, 1, 31)) for i in ITENS_DESC] +
                 [guarda(f"t{h}{t}", remendo(foto_sem(f"desc/t{h}{t}", 1, 5), 22, 24, 1, 31)) for h in (0, 1, 2, 4) for t in range(3)])
    n_quadro = max(guarda("quadro", remendo(foto_sem("i_aa", 1, 3, 5), 10, 26, 15, 31, luz_de("it", [(7 + 6 * k + 2 * l, 8 + 6 * k + 2 * l, 17, 28, 1) for k in range(3) for l in range(3)]))),
                   guarda("eq_lista", remendo(foto_sem("q_lista2", 1, 3, 5), 8, 22, 0, 15)))   # a caixa grande da lista de equipamento (mesmo lugar na VRAM)
    n_desc = max(n_desc, guarda("tec_um", remendo(foto_sem("tec", 1, 5), 22, 24, 1, 31)))   # "Single Tech", escolhendo o heroi
    print("remendos:", len(rem_unico), "diferentes; descricao ate", n_desc, "tiles, quadro", n_quadro)
    # ---------------------------------------------------------------- tiles no Mega Drive (o menu usa a VRAM toda; a cena volta depois)
    T_FUNDO = 1; T_LETRA = T_FUNDO + len(BB.l) - 1; T_ARTE = T_LETRA + len(BL.l) - 1; T_SPR = T_ARTE + len(ARTE); T_FIM = T_SPR + len(BS.l) - 1
    # parte 9: a VRAM livre fora dos tiles de baixo (planos de 4 KB do SGDK: janela de 32 x 32 em 0xD000-0xD7FF, sprites ate 0xF67F): 0xD800 (64 tiles) e 0xF700 (72)
    T_REM_Q = T_FIM; T_FIM = T_REM_Q + n_quadro
    T_REM_D = 0xF700 // 32; assert n_desc <= 72, "a descricao nao cabe em 0xF700"
    T_LISTA, T_LISTA2, T_LISTA3 = T_FIM, 0xD800 // 32, T_REM_D + 60; T_FIM = T_LISTA + 10   # as letras da lista do equipamento (8 linhas de 10, em objetos, de 12 em 12 pontos
    assert n_desc <= 60                                         # como a camada 3 do SNES): 6 linhas em 0xD800, 1 depois da descricao e 1 embaixo
    print("VRAM: fundo", T_FUNDO, "letras", T_LETRA, "arte", T_ARTE, "sprites", T_SPR, "fim", T_FIM, "de", V_LIMITE)
    assert T_FIM <= V_LIMITE, "o menu nao cabe na VRAM"
    def ajusta(v, base): return np.where(v & 0x7FF, v + base - 1, v & ~0x7FF) if True else v
    blob, sec, rol, rol_md = bytearray(), {}, {}, {}
    def poe(nome, b):
        while len(blob) % 2: blob.append(0)
        sec[nome] = len(blob); blob.extend(b)
    cor = lambda c: palavra(c)
    poe("pal", be16([0] + [palavra(i) for i in P0] + [0] * (15 - len(P0)) + [0] + [palavra(i) for i in luz] + [0] * (15 - len(luz)) + [0] + [palavra(i) for i in sombra] + [0] * (15 - len(sombra))))
    poe("t_fundo", tiles_md(BB.l[1:])); poe("t_fundo_loja", tiles_md(BBL.l[1:])); poe("t_letra", tiles_md(BL.l[1:])); poe("t_spr", tiles_md(BS.l[1:]))
    for k, (pal, ts) in artes.items():
        poe(f"arte{k}", be16([0] + [palavra(i) for i in pal] + [0] * (15 - len(pal))) + tiles_md(ts))
    for n in TELAS:
        f = fundos[n][0]; f = np.where(f & 0x7FF, f + T_FUNDO - 1, f)
        poe(f"f_{n}", be16(f.ravel()))
        R, e_par = por_par(Qs[n]); rol[n] = R
        so1 = (foto_sem(n, 5) != fotos[n]).any(-1)          # o que a camada 1 muda de fato na tela (a janela e a camada 3 por cima tapam partes dela)
        usada = np.zeros(letras[n].shape, bool)
        for y in range(224):
            for c in range(32):
                if so1[y, c * 8:c * 8 + 8].any(): usada[((y + int(R[y, c // 2]) + 1) % 512) // 8, c] = True
        letras[n] = np.where(usada, letras[n], 0)
        if n in LIMPA:                                  # parte 8: as letras do estado do SNES nas celulas que o C escreve saem do molde (sobravam pedacos)
            for l0, l1, c0, c1, passo in DINAMICO[n]:
                for l in range(l0, l1, passo): letras[n][l, c0:c1] = 0
        if all(len(set(R[y])) == 1 for y in range(224)):   # parte 9: a mesma rolagem em todas as colunas (itens, equipamento, troca): o plano A rola inteiro,
            lm, mdrow = letras[n].copy(), np.tile(np.arange(64), (16, 1))   # 1 escrita por troca (o mapa fica o do SNES; 0x8000 na 1a linha = modo do plano inteiro)
            V = lambda y: (int(R[y, 0]) + 1) % 512
            ev = [(0x8000, 0xFFFF, [V(0)] * 16)] + [(y - 1, 1, [V(y)] * 16) for y in range(1, 224) if R[y, 0] != R[y - 1, 0]]   # 1 linha antes: no plano inteiro o video le a rolagem antes da linha (no nucleo chegava 1 linha atrasada)
        else: lm, mdrow, ev = remapeia(letras[n], R, DINAMICO.get(n, []), BL, artes[0][1])
        letras[n] = lm; rol_md[n] = ev
        m = lm; a = m & 0x40000000
        m = np.where(a, (m & 0x7FF) + T_ARTE | 1 << 15 | 3 << 13, np.where(m & 0x7FF, m + T_LETRA - 1, m))
        poe(f"l_{n}", be16(m.ravel()))
        poe(f"m_{n}", bytes(mdrow.ravel().astype(np.uint8)))
        lst = ev
        print(n, "rolagem:", len(lst), "trocas,", sum(bin(mk).count("1") for _, mk, _ in lst[1:]), "escritas;", e_par, "linhas com um par de colunas errado")
        poe(f"r_{n}", be16([len(lst)] + [v for y, mk, vs in lst for v in [y, mk] + vs]))
    from rom import ROM
    poe("fichas", bytes(ROM[0x0C0000:0x0C0000 + 7 * 0x50]))                      # ficha de cada heroi como o jogo comeca (atributos com o equipamento, equipamento)
    poe("armas", bytes(ROM[0x0C0262:0x0C0262 + 5 * 91]))                       # ataque de cada arma (5 bytes; o primeiro e o ataque) [CERTO: Wood Sword 3, Air Gun 5, Bronze Edge 6]
    poe("armaduras", bytes(ROM[0x0C0370:0x0C0370 + 3 * 256]))                  # defesa de armaduras e elmos (3 bytes) [CERTO: a soma bate com a defesa do SNES no status]
    poe("nomes", bytes(ROM[0x0C0B5E:0x0C0B5E + 11 * 300]))                     # nomes de itens (0 a 242) e tecnicas (243 em diante), 11 letras cada
    poe("fonte", be16([(t + T_LETRA - 1) | 1 << 15 if t else 0 for f in fonte for t in f]))
    rem_o = {}
    for k, i in sorted(rem_unico.items(), key=lambda x: x[1]): poe(f"rem{i}", k); rem_o[i] = sec.pop(f"rem{i}")
    o32 = lambda nome: [rem_o[rem[nome]] >> 16, rem_o[rem[nome]] & 0xFFFF] if nome in rem else [0, 0]
    poe("rem_i", be16([v for i in range(0x95, 0xD5) for v in o32(f"i{i:02x}")]))     # descricao do item 0x95 + i (0 = nenhuma)
    poe("rem_t", be16([v for h in range(7) for t in range(8) for v in o32(f"t{h}{t}")]))   # da tecnica t do heroi h
    poe("rem_q", be16(o32("quadro") + o32("eq_lista") + o32("tec_um")))
    poe("quadro_txt", bytes(int(Qs["i_aa"].mapa(0)[33 + l, c]) & 0xFF if int(Qs["i_aa"].mapa(0)[33 + l, c]) & 0x3FF else 0 for l in range(3) for c in range(3, 14)))   # nome, HP e MP de um heroi no quadro de usar item
    poe("quem", bytes(ROM[0x0C06A7 + 6 * i] if i < 0x95 else 0xFE for i in range(256)))   # quem pode usar (0x80 >> heroi) [CERTO: precos e mascaras de 6 bytes em 0x0C06A5]
    poe("uso", bytes(ROM[0x0C05D0:0x0C05D0 + 4 * (0xD5 - 0xBD)]))
    # parte 11: lojas (C8 80+n). Ponteiros de 16 bits em 0x0C2C6D (24 lojas, listas no banco CC terminadas em 00) [CERTO: lojas 3, 6, 7, 12 e 19
    # abertas no SNES, out/sn_loja29.py]; precos em 0x0C06A5 + 6 * id (armas, armaduras e elmos) e 0x0C0889 + 3 * id (itens 0xBC em diante)
    # [CERTO: os 10 precos da loja 12 na foto do SNES]; acessorios sem preco achado (0)
    def preco(i): return 0 if not i else (ROM[0x0C06A5 + 6 * i] | ROM[0x0C06A6 + 6 * i] << 8) if i < 0x95 else (ROM[0x0C0889 + 3 * i] | ROM[0x0C088A + 3 * i] << 8) if i >= 0xBC else 0
    poe("preco", be16([preco(i) for i in range(256)]))
    lojas = []
    for k in range(24):
        q = 0x0C0000 | ROM[0x0C2C6D + 2 * k] | ROM[0x0C2C6E + 2 * k] << 8; l = []
        while ROM[q] and len(l) < 16: l.append(ROM[q]); q += 1
        lojas += l + [0] * (16 - len(l))
    poe("lojas", bytes(lojas))   # itens 0xBD em diante: tipo (0x80 cura, 0x02 tab, 0x04 reviver), o que, vezes, quanto (0 = tudo)
    poe("rotulos", bytes(int(Qs[n].mapa(0)[10, c]) & 0xFF if int(Qs[n].mapa(0)[10, c]) & 0x3FF else 0 for n in ROTULOS for c in range(3, 14)))   # 11 letras cada
    poe("bon_pal", be16([0] + [palavra(i) for i in PB] + [0] * (15 - len(PB))))
    for hh in range(7):     # cada heroi: n, (x, y, tam, tile) e os tiles (0 = sem boneco)
        sp_h, ts_h = bon.get(hh, ([], []))
        poe(f"bon{hh}", be16([len(sp_h), len(ts_h)] + [v & 0xFFFF for x, y, tam, t in sp_h for v in (x, y, tam, t)]) + (tiles_md(ts_h) if ts_h else b""))
    for n in SPRITES + ["caixa"]:
        poe(f"s_{n}", be16([len(spr[n])] + [v for x, y, tam, t in spr[n] for v in (x, y, tam, t + T_SPR - 1)]))
    (RAIZ / "res/menu_jogo.bin").write_bytes(bytes(blob))
    h = ["// gerado por ferramentas/menu_jogo.py: lugar de cada parte em res/menu_jogo.bin (ROM_MENU_JOGO, cartucho.h)", "#ifndef MENU_DADOS_H", "#define MENU_DADOS_H",
         f"#define MJ_T_FUNDO {T_FUNDO}", f"#define MJ_T_LETRA {T_LETRA}", f"#define MJ_T_ARTE {T_ARTE}", f"#define MJ_T_SPR {T_SPR}", f"#define MJ_T_REM_D {T_REM_D}", f"#define MJ_T_REM_Q {T_REM_Q}", f"#define MJ_T_LISTA {T_LISTA}", f"#define MJ_T_LISTA2 {T_LISTA2}", f"#define MJ_T_LISTA3 {T_LISTA3}",
         f"#define MJ_N_FUNDO {len(BB.l) - 1}", f"#define MJ_N_FUNDO_LOJA {len(BBL.l) - 1}", f"#define MJ_N_LETRA {len(BL.l) - 1}", f"#define MJ_N_SPR {len(BS.l) - 1}", f"#define MJ_N_ARTE {len(ARTE)}",
         f"#define MJ_CAIXA_L {cp[0]}", f"#define MJ_CAIXA_C {cp[2]}", f"#define MJ_CAIXA_A {cp[1] - cp[0]}", f"#define MJ_CAIXA_W {cp[3] - cp[2]}",
         f"#define MJ_TELAS {len(TELAS)}"] + [f"#define MJ_O_{k.upper()} 0x{v:X}" for k, v in sec.items()] + \
        [f"static const u32 mj_o_{x}[] = {{{', '.join('MJ_O_%s_%s' % (x.upper(), n.upper()) for n in TELAS)}}};" for x in "flrm"] + \
        [f"static const u32 mj_o_s[] = {{{', '.join('MJ_O_S_%s' % n.upper() for n in SPRITES + ['caixa'])}}};", "enum { " + ", ".join(f"MJ_{n.upper()}" for n in TELAS) + " };",
         "enum { " + ", ".join(f"MJS_{n.upper()}" for n in SPRITES + ["caixa"]) + " };", "static const u32 mj_o_arte[7] = {" + ", ".join(f"MJ_O_ARTE{k}" if k in artes else "0" for k in range(7)) + "};", "#endif"]
    (RAIZ / "src/menu_dados.h").write_text("\n".join(h) + "\n")
    print("res/menu_jogo.bin:", len(blob) // 1024, "KB")
    # ---------------------------------------------------------------- conferencia: plano B + plano A com a rolagem por linha, contra a foto do SNES (sem objetos)
    CB = {1: CLARO[luz], 2: SOMBRA[sombra]}
    def monta(n, heroi=0): return monta_m(n, letras[n], heroi)
    def monta_m(n, m, heroi=0):
        im = np.zeros((224, 256, 3))
        f = fundos[n][0]
        for l in range(28):
            for c in range(32):
                w = int(f[l, c])
                if not w & 0x7FF: continue
                px = banco_de[n].l[w & 0x7FF]; px = px[:, ::-1] if w >> 11 & 1 else px; px = px[::-1] if w >> 12 & 1 else px
                v = px > 0; im[l * 8:l * 8 + 8, c * 8:c * 8 + 8][v] = CB[w >> 13 & 3][px[v] - 1]
        V = list(rol_md[n][0][2]); ev = {}
        for y, mk, vs in rol_md[n][1:]:                  # o video do Mega Drive aceita ~2 escritas por linha com a imagem no ar (medido no GPGX)
            for k, p in enumerate([p for p in range(16) if mk >> p & 1]): ev.setdefault(y + k // POR_LINHA, []).append((p, vs[p]))
        for y in range(224):
                for p, v in ev.get(y - (1 if rol_md[n][0][0] & 0x8000 else 0), []): V[p] = v
                if rol_md[n][0][0] & 0x8000: V = [V[0]] * 16   # parte 9: plano inteiro, a palavra 0 vale para todas as colunas
                for c in range(32):
                    yy = (y + V[c // 2]) % 512; l = yy // 8
                    w = int(m[l, c])
                    if not w: continue
                    if w & 0x40000000: px = artes[heroi][1][w & 0xFF]; cor = CLARO[artes[heroi][0]]
                    else:
                        px = BL.l[w & 0x7FF]; px = px[:, ::-1] if w >> 11 & 1 else px; px = px[::-1] if w >> 12 & 1 else px; cor = CLARO[P0]
                    r = px[yy % 8]; v = r > 0
                    im[y, c * 8:c * 8 + 8][v] = cor[r[v] - 1]
        return im
    V, erros = Image.new("RGB", (512, 224 * len(TELAS))), []
    for i, n in enumerate(TELAS):
        s = foto_sem(n, 5) / 31; m = monta(n)
        erros.append((n, round(float(np.abs(s - m).mean() * 255), 1)))
        V.paste(Image.fromarray((s * 255).astype(np.uint8)), (0, 224 * i)); V.paste(Image.fromarray((m * 255).astype(np.uint8)), (256, 224 * i))
    V.save(RAIZ / "out/menu_conv.png")
    # parte 8: a tela de itens com as 10 linhas escritas pelo C (pelo mapa linha_md), para ver se a rolagem mostra cada uma no lugar
    md = {n: None for n in ["it"]}
    for n in md:
        mm = letras[n].copy(); mrow = np.frombuffer(blob[sec[f"m_{n}"]:sec[f"m_{n}"] + 16 * 64], np.uint8).reshape(16, 64)
        wA = int(fonte[0][CODIGOS.index(0xA0)]) | 1 << 15
        for l in range(5, 24, 2):
            for c in range(5, 30):
                r = mrow[c >> 1, l]
                if r != 255: mm[r, c] = wA
        guarda_l = letras[n]; letras[n] = np.where(mm & 0x7FF, mm - T_LETRA + 1, mm) & ~0 if False else letras[n]
        letras[n] = guarda_l
        Image.fromarray((monta_m(n, mm) * 255).astype(np.uint8)).save(RAIZ / f"out/menu_{n}_dyn.png")
    print("diferenca media de cor (0-255) por tela:", erros)

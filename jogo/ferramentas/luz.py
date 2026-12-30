"""Parte 13: luz das janelas e do altar por cima dos personagens.
No SNES os raios sao a camada 3 na tela de cima, somada ao que esta embaixo (cabecalho da cena: camada 3 na tela e conta na camada 3,
cena_grande.composta); quem passa no raio fica mais claro. O Mega Drive nao soma camadas: aqui o personagem inteiro troca de tabela de cores
quando o meio do corpo esta num bloco de 16x16 com luz. Usado por converter.py (cena_completa)."""
import numpy as np
from cores import CLARO, distancias


VIVA = 512                                                  # posicao da paleta com cor viva (cena_grande.cores_vivas): a gente nunca usa, senao pisca junto
def dist_gente(rgb5):
    d = distancias(rgb5); return np.hstack([d, np.full((len(d), 1), 1e6)])


def mapa(z):
    """None, ou (blocos alt x larg com 1 onde ha luz, cor media da luz em RGB de 5 bits, conta do cabecalho, parte da pessoa que ela cobre)."""
    telas, conta = z.cabecalho[4], z.cabecalho[5]
    if len(z.camada) <= 2 or not (telas & 4 and conta & 4):
        k = next((k for k in (1, 0) if conta >> k & 1 and telas >> k & 1 and telas >> 4 & 8), None)      # vidro ou raio na camada 1 ou 2, somado com a gente (os tubos da 451): so onde ele passa na frente dela
        if k is None: return None
        x, p = z.pixels(k); H, W = z.prop.shape[0] * 16, z.prop.shape[1] * 16; x, p = [np.tile(m, (-(-H // m.shape[0]), -(-W // m.shape[1])))[:H, :W] for m in (x, p)]; on = (x > 0) & (p > 0)
        b = (on.reshape(H // 16, 16, W // 16, 16).mean((1, 3)) >= .5).astype(np.uint8); d = on & (np.repeat(np.repeat(b, 16, 0), 16, 1) > 0)
        return (b, z.cor[x[d]].astype(float).mean(0), conta, d.sum() / 256 / b.sum()) if b.any() else None
    h, w = z.prop.shape[0] * 16, z.prop.shape[1] * 16
    px = z.pixels(2)[0]
    px = np.tile(px, (-(-h // px.shape[0]), -(-w // px.shape[1])))[:h, :w]
    from cena_grande import soltas
    solta = soltas(z).get(2, (1, 0, 0)); presa = 2 in getattr(z, "presas", ())      # presa a tela, com a camera parada num lugar so (cena_grande.acerta_camadas ja a pos no lugar do mapa): a casca do Lavos nas lutas do fim
    on = px > 0
    blocos = (on.reshape(h // 16, 16, w // 16, 16).mean((1, 3)) >= .5).astype(np.uint8)    # metade do bloco com luz [SUPOSICAO]
    if not blocos.any():
        return None
    dentro = on & np.repeat(np.repeat(blocos, 16, 0), 16, 1).astype(bool)
    cor = z.cor[px[dentro]].astype(float).mean(0)
    if cor.max() < 1 and not conta & 64: return None        # camada preta: somar nao muda nada; com a conta de metade ela e sombra e escurece (280 a 282 e 339: a sombra das arvores)
    if not presa and solta != (1, 0, 0) and blocos.mean() < .95:          # nuvem que anda ou desenho preso a tela: o lugar no mapa nao diz onde ela esta. Vale o que a gente tem em cima na maior parte do tempo
        if on.mean() < .5: return None                      # 176, 446, 447 e 367 a 375: a gente saia escura para sempre onde a nuvem estava na entrada
        blocos[:] = 1
        if solta[1] or solta[2]: conta = (conta, float(on.mean()))      # faixas que passam sem parar (a fumaca da 292): cada ponto da pessoa fica coberto so essa parte do tempo; vale a media, e nao ela inteira coberta para sempre
    return blocos, cor, conta, on[np.repeat(np.repeat(blocos, 16, 0), 16, 1) > 0].mean()


def atras(z):
    """1 se a luz e a camada 1 ou 2 (o ramo de cima de mapa()): ela passa por tras de quem tem prioridade 3, que entao nao clareia. O jogo le no bit 15 do numero da cena (objetos.c, luz_ve)."""
    return int(len(z.camada) <= 2 or not (z.cabecalho[4] & 4 and z.cabecalho[5] & 4))


def clareia(rgb5, s, conta):
    c = np.asarray(rgb5, float); conta, parte = conta if isinstance(conta, tuple) else (conta, 1)
    m = c - s if conta & 128 else c + s
    if conta & 64: m = m / 2
    return np.clip(m, 0, 31) * parte + c * (1 - parte)


def lista(cor_snes, cores, md_pal, s, conta, pintada):
    """Para cada numero de cor da ficha (0-15), o numero na paleta ja clareado. md_pal: as cores do Mega Drive da paleta (como cores_de)."""
    L = list(range(16))
    if pintada:                             # ficha ja nas cores da paleta 3 (Crono): clareia a cor do Mega Drive; 14 e 15 sao luz e sombra
        cand = list(md_pal)[:13]
        for j in range(1, min(14, len(md_pal) + 1)):
            lit = clareia(CLARO[md_pal[j - 1]] * 31, s, conta)
            L[j] = 1 + int(dist_gente(lit[None])[0, cand].argmin())
        for i in range(13, 16): L[cores[i]] = 1 + int(distancias(clareia(cor_snes[i], s, conta)[None])[0, cand].argmin())      # a arma
        return L
    for i in range(1, 16):
        if not cores[i] or i >= len(cor_snes):
            L[i] = cores[i]; continue
        lit = clareia(cor_snes[i], s, conta)
        L[i] = 1 + int(dist_gente(lit[None])[0, list(md_pal)].argmin())
    return L


def tabela(L):
    """Os 512 bytes da troca na copia (objetos.c, tabela_de), com as cores L."""
    t = [0] * 512
    for a in range(16):
        for b in range(16):
            v = L[a] << 4 | L[b]
            t[a << 4 | b] = v; t[256 + (b << 4 | a)] = v
    return t

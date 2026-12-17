"""Parte 13: luz das janelas e do altar por cima dos personagens.
No SNES os raios sao a camada 3 na tela de cima, somada ao que esta embaixo (cabecalho da cena: camada 3 na tela e conta na camada 3,
cena_grande.composta); quem passa no raio fica mais claro. O Mega Drive nao soma camadas: aqui o personagem inteiro troca de tabela de cores
quando o meio do corpo esta num bloco de 16x16 com luz (sistemas7.md, secao 6). Usado por converter.py (cena_completa)."""
import numpy as np
from cores import CLARO, distancias


def mapa(z):
    """None, ou (blocos alt x larg com 1 onde ha luz, cor media da luz em RGB de 5 bits, conta do cabecalho)."""
    telas, conta = z.cabecalho[4], z.cabecalho[5]
    if len(z.camada) <= 2 or not (telas & 4 and conta & 4):
        return None
    h, w = z.prop.shape[0] * 16, z.prop.shape[1] * 16
    px = z.pixels(2)[0]
    px = np.tile(px, (-(-h // px.shape[0]), -(-w // px.shape[1])))[:h, :w]
    on = px > 0
    blocos = (on.reshape(h // 16, 16, w // 16, 16).mean((1, 3)) >= .5).astype(np.uint8)    # metade do bloco com luz [SUPOSICAO]
    if not blocos.any():
        return None
    dentro = on & np.repeat(np.repeat(blocos, 16, 0), 16, 1).astype(bool)
    return blocos, z.cor[px[dentro]].astype(float).mean(0), conta


def clareia(rgb5, s, conta):
    c = np.asarray(rgb5, float)
    m = c - s if conta & 128 else c + s
    if conta & 64: m = m / 2
    return np.clip(m, 0, 31)


def lista(cor_snes, cores, md_pal, s, conta, pintada):
    """Para cada numero de cor da ficha (0-15), o numero na paleta ja clareado. md_pal: as cores do Mega Drive da paleta (como cores_de)."""
    L = list(range(16))
    if pintada:                             # ficha ja nas cores da paleta 3 (Hero1): clareia a cor do Mega Drive; 14 e 15 sao luz e sombra
        cand = list(md_pal)[:13]
        for j in range(1, min(14, len(md_pal) + 1)):
            lit = clareia(CLARO[md_pal[j - 1]] * 31, s, conta)
            L[j] = 1 + int(distancias(lit[None])[0, cand].argmin())
        return L
    for i in range(1, 16):
        if not cores[i] or i >= len(cor_snes):
            L[i] = cores[i]; continue
        lit = clareia(cor_snes[i], s, conta)
        L[i] = 1 + int(distancias(lit[None])[0, list(md_pal)].argmin())
    return L


def tabela(L):
    """Os 512 bytes da troca na copia (objetos.c, tabela_de), com as cores L."""
    t = [0] * 512
    for a in range(16):
        for b in range(16):
            v = L[a] << 4 | L[b]
            t[a << 4 | b] = v; t[256 + (b << 4 | a)] = v
    return t

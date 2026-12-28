"""O redemoinho do portal (gente 57 e 58, as duas metades do mesmo desenho) nas cenas com a janela redonda do SNES (FF 90).
No SNES a janela esconde o cenario e o fundo e escuro; no console os buracos do redemoinho mostravam o cenario. O desenho da ROM ja cabe todo no circulo e nunca usa a cor 15:
os pontos do circulo vazios nas duas metades ganham a cor 15, que o jogo pinta de escuro (objetos.c, portal_quadro). Um conjunto so de desenhos serve a todas as cenas de portal."""
import numpy as np
from fichas import Ficha
from rom import Personagem
GENTE, FUNDO, RAIO = (0x57, 0x58), 15, 32
CENTRO = (-1, 8)                                            # centro do circulo a partir dos pes, medido no SNES e nos roteiros (8B x FF 90)


def tem(roteiro, tipo, n):
    """Este desenho aparece numa janela redonda neste roteiro?"""
    return tipo == 1 and n in GENTE and any(roteiro.cmd[p][0] == 0xFF and roteiro.dados[p + 1] == 0x90 for p in roteiro.cmd)


def grade(f, q):
    """O quadro q aberto em pontos: cor de cada um e onde ha pedaco do desenho. Os pes ficam em (128, 128)."""
    i = f.inicio[q]; s, n = f.dados[i] >> 8, f.dados[i] & 255; w = iter(f.dados[i + 3 + 2 * s:i + 3 + 2 * s + n]); sinal = lambda v: v - 256 if v > 127 else v; cor, peca = np.zeros((256, 256), int), np.zeros((256, 256), bool)
    for k in range(s):
        xy, t = f.dados[i + 3 + 2 * k], f.dados[i + 4 + 2 * k]
        for c in range((t >> 2 & 3) + 1):
            for l in range((t & 3) + 1):
                y, x, v = 128 + sinal(xy & 255) + 8 * l, 128 + sinal(xy >> 8) + 8 * c, next(w); a = np.s_[y:y + 8, x:x + 8]; peca[a] = True
                d = np.asarray(f.banco.lista[v & 0x7FF]).reshape(8, 8)[::-1 if v & 0x1000 else 1, ::-1 if v & 0x800 else 1] if v & 0x7FF else np.zeros((8, 8), int); cor[a] = np.where(cor[a] == 0, d, cor[a])
    return cor, peca


def desenhos(n):
    """Os quadros do redemoinho com o fundo escuro nos quadros 0 e 1, prontos para Ficha(Personagem(1, n), desenhos)."""
    p = Personagem(1, n); f = Ficha(p); g = [grade(f, q) for q in range(len(p.quadros))]; y, x = np.mgrid[-128:128, -128:128]; dentro = (x - CENTRO[0]) ** 2 + (y - CENTRO[1]) ** 2 <= RAIO ** 2; dentro &= (x >= -32) & (x < 32) & (y >= -24) & (y < 40)      # os 3 pontos das pontas ficam fora da grade de 8 x 8 desenhos
    assert not any((c == 15).any() for c, _ in g[:2]), "portal: o desenho usa a cor 15"
    vazio = dentro & (g[0][0] == 0) & (g[1][0] == 0); sai = []
    for q, (c, peca) in enumerate(g):
        if q < 2: c = np.where(vazio & (peca | (~g[0][1] & ~g[1][1] if q == 0 else False)), FUNDO, c)
        sai.append({(int(a) - 128, int(b) - 128): int(c[b, a]) for b, a in zip(*np.nonzero(c))})
    return sai

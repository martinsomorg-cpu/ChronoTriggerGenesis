"""Faixa branca da largada e da chegada: no SNES e o desenho 0 da pista, posto no mapa em X = 1024 (0 a 7), linhas 176 a 327.
Aqui sai so a cor dela nas paletas do Mega Drive; quem desenha e a cena (sprites) e o motor de giro (giro_faixa)."""
from dados_rom import *
from cores import lab
px = np.frombuffer(bloco(0x15), np.uint8)[:8]; c = cores()[px] / 31; H = Path(__file__).parent.parent/"dados"
def pal(n): v = np.fromfile(H/f"{n}.bin", ">u2").astype(int); return np.stack([v >> 1 & 7, v >> 5 & 7, v >> 9 & 7], 1) / 7
perto = lambda P, x: 1 + int(((lab(P[1:]) - lab(x)) ** 2).sum(-1).argmin())
def par(P, x, giro=False):
    a, b = [v.ravel() for v in np.indices((7, 13))] if giro else np.triu_indices(15);      # no chao que gira, a esquerda usa so as cores 1 a 7 e o 14 e o branco dos sprites
    k = int((((lab((P[1:][a] + P[1:][b]) / 2) - lab(x)) ** 2).sum(-1) + .02 * ((lab(P[1:][a]) - lab(P[1:][b])) ** 2).sum(-1)).argmin()); return (a[k] + 1) << 4 | b[k] + 1
A, G = pal("pista_cor"), pal("giro_pista_cor")
open(H/"faixa.h", "w").write("// feito por ferramentas/faixa.py\n#define FAIXA_MEIO %d\n#define FAIXA_BORDA %d\n#define FAIXA_GIRO 0x%02X\n" % (par(A, c[3]), perto(A, (c[0] + c[1]) / 2), par(G, c[1:7].mean(0), True)))
print(open(H/"faixa.h").read())

"""A luz presa a tela (cenas 392, 393 e 394): no SNES a camada 3 nao anda com a camera e soma 13 de 31 em volta de um octogono, onde nao soma nada: o meio da tela fica na cor do cenario e a volta, clareada.
No Mega Drive nao ha soma de camadas. O cenario vai com a cor media (cena_grande.acerta_camadas) e o octogono sai em sprites de sombra (paleta 3, cor 15: o que esta embaixo cai para a metade da
claridade), em malha rala, FORCA dos pontos no miolo e cada vez menos na borda. Com o cenario na cor da volta e o miolo todo na sombra o chao perdia o desenho (visto na folha, 27/12). O desenho e igual nos quatro cantos: vai um quarto dele, em 96 lugares, e o motor espelha (facho.c).
Daqui sai src/luz_presa.h, do cartucho de quem converte."""
from pathlib import Path
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
FORCA = 0                                               # a parte dos pontos do miolo que escurece: 0 = sem a luz. Com .25 a claridade media era a do SNES, mas a malha de pontos se via como quadriculado (visto ao lado do SNES, 27/12)
PECAS = [(0, 0), (32, 0), (0, 32), (32, 32), (64, 0), (0, 64), (64, 32), (32, 64)]      # as tres primeiras sao cheias e usam os mesmos 16 lugares


def tem(z, w, solta, conta):
    """w: [(cor, prioridade, parte)] da camada 3. Presa a tela, so soma, com um miolo sem nada e a volta quase toda de uma cor so."""
    if solta != (0, 0, 0) or not conta & 4 or conta & 0xC0: return None
    x, p = z.pixels(2)
    if x.shape[0] < 256 or x.shape[1] < 256 or x[112:144, 112:144].any(): return None
    m = max(w, key=lambda t: t[2] if t[0] else 0); zero = sum(t[2] for t in w if not t[0])
    return m[0] if m[1] and m[2] >= .4 and .15 <= zero <= .6 else None


def grava(cenas):
    """cenas: {numero: Cena}, todas com a mesma camada 3."""
    cenas = cenas if FORCA else {}
    s = ["// Feito por ferramentas/luz_presa.py", "static const u16 LUZ_CENAS[] = {" + ", ".join(map(str, sorted(cenas) + [0xFFFF])) + "};"]
    pal = []
    if cenas:
        qs = []
        for z in cenas.values():
            x, _ = z.pixels(2); L = z.cor[x].sum(-1).astype(float)[:256, :256]; L = L / L.max(); f = 1 - L
            f = (f + f[::-1] + f[:, ::-1] + f[::-1, ::-1]) / 4; g = np.pad(f, 2, mode="edge"); f = sum(g[a:a + 256, b:b + 256] for a in range(5) for b in range(5)) / 25; qs.append(f[128:224, 128:224])
        assert all(np.abs(q - qs[0]).max() < .01 for q in qs), "a camada de luz muda de uma cena para outra"
        q = qs[0]; d = np.maximum(*np.mgrid[:96, :96]); q = q * np.clip((96 - d) / 14, 0, 1)
        B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]); on = q * FORCA > (np.tile(B, (24, 24)) + .5) / 16
        for x0, y0 in PECAS[:3]: assert (on[y0:y0 + 32, x0:x0 + 32] == on[:32, :32]).all(), "o miolo da luz nao e todo igual"
        for x0, y0 in PECAS[2:]:                             # coluna por coluna, como o sprite le
            for cx in range(4):
                for l in range(32): pal.append(int("".join("F" if v else "0" for v in on[y0 + l, x0 + cx * 8:x0 + cx * 8 + 8]), 16))
    s.append("static const u32 luz_pontos[] = {" + ",".join("0x%X" % v for v in pal or [0]) + "};")
    s.append("static const u8 LUZ_PECAS[8][2] = {" + ", ".join("{%d, %d}" % p for p in PECAS) + "};")
    (RAIZ / "src/luz_presa.h").write_text("\n".join(s) + "\n", "utf8")

"""Degrau entre blocos: o erro de claridade muda de um quadrado de 16 pontos para o vizinho e desenha quadrados que o SNES nao tem (351: claro/sombra e paletas diferentes no escuro).
python testes/juiz_degrau.py PASTA_DO_LOTE...   -> por ponto, % das divisas de 16 em 16 com salto maior que LIMITE onde o SNES e liso; reprova acima de 2%"""
import sys, re, glob, os
import numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor as T
LIMITE, P = 5, np.array([.3, .59, .11], np.float32)
le = lambda f: np.asarray(Image.open(f).convert("RGB"), np.float32)[:208, :256]
def olho(a): return 116 * np.where(a > 2.26, np.cbrt(np.maximum(a, 1e-6) / 255), a / 255 * 7.787 + .1379) - 16      # claridade como o olho ve (L*), sobre a luz
def mede(par):
    n, s, m = par; S, M = le(s), le(m); lin = lambda a: ((a / 255) ** 2.2 * 255) @ P
    r = olho(lin(M)) - olho(lin(S)); pior = 0; mapa = np.zeros((13, 16), bool)
    for eixo in (0, 1):
        q = r if eixo else r.T; z = olho(lin(S)); z = z if eixo else z.T; H, L = q.shape
        for x in range(16, L - 15, 16):
            a, b = q[:, x - 4:x].reshape(H // 16, 16, 4), q[:, x:x + 4].reshape(H // 16, 16, 4); sa, sb = z[:, x - 4:x].reshape(H // 16, 16, 4), z[:, x:x + 4].reshape(H // 16, 16, 4)
            j = (np.abs(np.median(a, (1, 2)) - np.median(b, (1, 2))) > LIMITE) & (np.abs(np.median(sa, (1, 2)) - np.median(sb, (1, 2))) < 4)
            for k in np.nonzero(j)[0]: mapa[(k, x // 16) if eixo else (x // 16, k)] = True
    return n, mapa.mean() * 100
if __name__ == "__main__":
    J = []
    for d in sys.argv[1:]:
        for l in open(d + "/juiz/placar_m.txt", encoding="utf8", errors="replace"):
            g = re.match(r"cena (\d+) em (\d+),(\d+):.*encaixe 0,0; fotos (\d+),(\d+);", l)
            if g: b = f"{d}/juiz/fotos/{g[1]}_{g[2]}_{g[3]}_"; J.append(("%s %s,%s" % g.group(1, 2, 3), b + f"s{g[4]}.png", b + f"m{g[5]}.png"))
    J = [j for j in J if os.path.exists(j[1]) and os.path.exists(j[2])]
    with T(4) as p: R = sorted(p.map(mede, J), key=lambda v: -v[1])
    ruins = [v for v in R if v[1] > 2]; print(len(R), "pontos |", len(ruins), "acima de 2% em", len({v[0].split()[0] for v in ruins}), "cenas"); print(" ".join(f"{a}={b:.0f}%" for a, b in ruins[:60]))

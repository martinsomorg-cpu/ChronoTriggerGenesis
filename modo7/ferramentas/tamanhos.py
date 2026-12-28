"""Quanto cada dado do modo 7 ocupa na ROM, pelos simbolos da compilacao: python tamanhos.py [minimo em KB]"""
import re, sys
from pathlib import Path
L = []
for l in Path(__file__).parent.parent.joinpath("out/symbol.txt").read_text(errors="replace").splitlines():
    m = re.match(r"([0-9a-fA-F]+) (\w) (\S+)", l)
    if m and int(m[1], 16) < 0x400000: L.append((int(m[1], 16), m[3], m[2]))
L.sort(); mi = float(sys.argv[1]) if len(sys.argv) > 1 else 3; G = {}
def grupo(n):
    for p, g in (("filme_(\\w\\w)_", "filme {}"), ("filme_(\\w\\w)$", "filme {}"), ("filme_banco|filme_linhas", "filmes, comum"), ("cena_(\\w\\w)", "chao {}"), ("rel", "relogio"), ("pista|ceu|marcas|motos|placar|giro_pista|roteiros|casco|faixa|corrida", "corrida"), ("som_|musica", "som"), ("giro_", "motor giro"), ("lavos|tunel", "24 e tunel")):
        m = re.match(p, n)
        if m: return g.format(*m.groups())
    return "outros"
R = []
for (a, n, t), (b, _, _) in zip(L, L[1:]): R.append((b - a, n, t)); G[grupo(n)] = G.get(grupo(n), 0) + b - a
for k, v in sorted(G.items(), key=lambda x: -x[1]): print(f"{k:16} {v/1024:7.1f} KB")
print("fim dos dados", L[-1][0] / 1024, "KB")
for d, n, t in sorted(R, reverse=True):
    if d >= mi * 1024: print(f"{d/1024:7.1f} {t} {n}")
# o numero da entrega: o que o jogo ainda nao tem, simbolo por simbolo (os simbolos de mesmo nome ja estao la; musica 27 e som 064 tambem, com outro nome)
def simbolos(p):
    q = sorted({(int(m[1], 16), m[3]) for m in re.finditer(r"^([0-9a-fA-F]+) (\w) (\S+)", Path(p).read_text(errors="replace"), re.M) if int(m[1], 16) < 0x400000}); return [(b[0] - a[0], a[1]) for a, b in zip(q, q[1:])]
raiz = Path(__file__).parent.parent; A = simbolos(raiz/"out/symbol.txt"); J = {n for _, n in simbolos(raiz.parent/"jogo/out/symbol.txt")} | {n for _, n in A if re.match("musica_27|som_064", n)}
print(f"novos para o jogo: {sum(d for d, n in A if n not in J) / 1024:.0f} KB; ja estao no jogo: {sum(d for d, n in A if n in J) / 1024:.0f} KB")

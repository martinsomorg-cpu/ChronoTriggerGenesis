"""Quem passa na frente da gente: em cada cena, as celulas 8x8 que tapam uma pessoa no nosso cartucho contra as do SNES (camadas, prioridades e telas do cabecalho da cena).
Uso (na pasta do jogo, depois da conversao): python testes/juiz_cobre.py   -> uma linha por cena errada e o total. Sai com 1 se faltar ou sobrar mais de 1 em 100 das celulas que tapam.
Regra do SNES: a pessoa fica atras do ponto cheio com prioridade das camadas 1 e 2 que estao na mesma tela que ela; camada que soma com a tela de baixo onde a gente esta e vidro: nao tapa. A camada 3 e conferida a parte (nevoa).
"onde se pisa" = so os blocos alcancados a pe a partir das chegadas e das posicoes do roteiro, e so a metade do corpo que o bloco manda ficar atras do cenario (bit 6 do segundo e do terceiro byte)."""
import sys, glob, pickle, re, os
import numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.dont_write_bytecode = True; sys.path.insert(0, "ferramentas"); sys.argv = sys.argv[:1]
def chegadas():
    """Onde alguem aparece em cada cena: saidas do chao, trocas de cena dos roteiros e posicoes dadas aos objetos (8B e 8D)."""
    from rom import saidas, Cena, Roteiro
    C = {n: set() for n in range(512)}
    for n in range(512):
        try: S = saidas(n)
        except Exception: S = []
        for o in S:
            if o[4] < 512: C[o[4]].add((o[7], o[8]))
        try: cmd = Roteiro(Cena(n).roteiro).cmd
        except Exception: continue
        for p, i in cmd.items():
            if 0xDC <= i[0] <= 0xE1: C[(i[1] | i[2] << 8) & 0x1FF].add((i[3], i[4]))
            elif i[0] == 0x8B: C[n].add((i[1], i[2]))
            elif i[0] == 0x8D: C[n].add(((i[1] | i[2] << 8) >> 4, max(0, (i[3] | i[4] << 8) - 1) >> 4))
    return C
def pisa(prop, ini):
    """Blocos 16x16 alcancados a pe: um lado do bloco com andar (bits 0 e 1, ou 3 e 4, do terceiro byte) basta."""
    livre = (prop[..., 2] & 3 > 0) | (prop[..., 2] & 0x18 > 0) | (prop[..., 2] & 4 > 0); H, W = livre.shape; v = np.zeros((H, W), bool); f = [(y, x) for x, y in ini if y < H and x < W and livre[y, x]]
    for q in f: v[q] = True
    while f:
        y, x = f.pop()
        for a, b in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= a < H and 0 <= b < W and livre[a, b] and not v[a, b]: v[a, b] = True; f.append((a, b))
    return v
def um(par):
    arq, CH = par
    d = pickle.loads(open(arq, "rb").read()); R = []
    for c in d.cs:
        z = c.z; telas, conta = z.cabecalho[4], z.cabecalho[5]; em_cima, embaixo = telas & 15, telas >> 4; H, w = c.alt, c.w
        tapa = np.zeros((H, w), bool)
        for k in (0, 1):
            na = em_cima >> k & 1 if em_cima & 8 else embaixo >> k & 1 and not em_cima >> k & 1
            vidro = conta >> k & 1 and em_cima >> k & 1 and embaixo & 8
            if not na or vidro: continue
            px, pr = z.pixels(k); m = (px > 0) & (pr == 1); y = (c.topo * 8 + np.arange(H * 8)) % m.shape[0]; x = np.arange(w * 8) % m.shape[1]
            tapa |= m[np.ix_(y, x)].reshape(H, 8, w, 8).any((1, 3))
        f = np.asarray(c.frente)[:H]
        cheia = np.asarray(c.mapa)[:, :H] & 0x7FF > 0; nosso = (f & 1 > 0) & cheia[0] | (f & 2 > 0) & cheia[1]
        v = pisa(z.prop, CH.get(c.n, ())); vale = np.zeros((H, w), bool)
        for y, x in zip(*np.nonzero(v)):
            for l, atras in ((y * 2 - 2, not z.prop[y, x, 1] & 0x40), (y * 2, not z.prop[y, x, 2] & 0x40)):
                l -= c.topo
                if atras: vale[max(0, l):max(0, l + 2), x * 2:x * 2 + 2] = True
        falta, sobra = tapa & ~nosso, nosso & ~tapa; R.append((c.n, int((tapa & vale).sum()), int((falta & vale).sum()), int((sobra & vale).sum()), int(vale.sum()), int(falta.sum()), int(sobra.sum()), sorted({(int(x) // 2, (int(y) + c.topo) // 2) for y, x in zip(*np.nonzero((falta | sobra) & vale))})[:4]))
    return R
if __name__ == "__main__":
    D = {}
    for a in sorted(glob.glob("out/grupo_*.pkl"), key=os.path.getmtime): D[re.match(r"grupo_([\d_]+)_[0-9a-f]{8}\.pkl", os.path.basename(a))[1]] = a      # o mais novo de cada grupo
    CH = chegadas()
    with ProcessPoolExecutor(8) as ex: T = sorted(x for r in ex.map(um, [(a, CH) for a in D.values()]) for x in r)
    ruim = [t for t in T if t[2] + t[3]]
    for n, q, falta, sobra, vale, f0, s0, onde in sorted(ruim, key=lambda t: -(t[2] + t[3]))[:60]: print(f"cena {n}: onde se pisa, {q} celulas tapam a gente no SNES; na nossa {falta} faltam e {sobra} sobram (no mapa todo {f0} e {s0}); por exemplo nos blocos {onde}")
    print(f"cenas {len(T)}, com quem tapa a gente onde se pisa {sum(t[1] > 0 for t in T)}, iguais {len(T) - len(ruim)}, com diferenca {len(ruim)}; celulas que tapam {sum(t[1] for t in T)}, faltam {sum(t[2] for t in T)}, sobram {sum(t[3] for t in T)}; no mapa todo faltam {sum(t[5] for t in T)}, sobram {sum(t[6] for t in T)}")
    sys.exit(sum(t[2] + t[3] for t in T) * 100 > sum(t[1] for t in T))

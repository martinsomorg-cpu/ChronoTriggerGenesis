"""Uma lista de lugares na memoria de video para varias cenas do mesmo grupo. Cada cena precisa saber em que lugar entra cada desenho (cena_grande.lugares). Quando as contas de duas cenas cabem
juntas, uma lista so serve para as duas: o cartucho guarda menos e a imagem nao muda."""
import numpy as np
import cena_grande as cg


def pinta(parada, g):
    """Da a cada desenho o primeiro lugar que nenhum vizinho usa: primeiro quem ja tem mais vizinhos com lugar, depois quem tem mais vizinhos."""
    n = len(g); parada = np.unique(parada); cor = np.zeros(n, int); m = len(parada); viz = np.zeros((m, m), bool); nota = g[parada].sum(1).astype(np.int64); g = g[np.ix_(parada, parada)]      # so quem recebe lugar entra na conta
    for _ in range(m):
        i = int(nota.argmax()); k = int(np.argmin(viz[i])); cor[parada[i]] = cg.BASE + k; nota[i] = -1 << 60
        nb = np.nonzero(g[i])[0]; nv = nb[~viz[nb, k]]; viz[nv, k] = True; nota[nv] += n + 1
    return cor


def junta(d):
    """Muda c.lugar das cenas do grupo; devolve quantas listas diferentes sobraram."""
    ls = []
    for c in sorted(d.cs, key=lambda c: -len(np.unique(cg.peca(np.asarray(c.mapa))))):
        usa, G = cg.conflitos(d, c); an = [int(i) for i in usa if d.anda[i]]; p = np.zeros(len(d.tiles), bool); p[[int(i) for i in usa if i and not d.anda[i]]] = True
        for l in ls:
            if l["an"] != an: continue
            t = min(l["teto"], cg.teto(c)); H = l["g"] | G; q = l["p"] | p
            if not (G & ~l["g"]).any() and not (p & ~l["p"]).any() and l["cor"].max(initial=0) < t: cor = l["cor"]
            else:
                if (l["p"] & p).sum() < .25 * min(l["p"].sum(), p.sum()): continue          # quase nada em comum: a lista junta nao ficaria menor
                cor = pinta(np.nonzero(q)[0], H)
                if cor.max(initial=0) >= t: continue
            l.update(g=H, p=q, teto=t, cor=cor); l["cs"].append(c); break
        else: ls.append(dict(an=an, g=G, p=p, teto=cg.teto(c), cor=np.where(p, np.asarray(c.lugar), 0), cs=[c]))
    for l in ls:
        lug = l["cor"].copy()
        for i, k in enumerate(l["an"]): lug[k] = cg.MEXE + i
        for c in l["cs"]: c.lugar = lug
    return len(ls)

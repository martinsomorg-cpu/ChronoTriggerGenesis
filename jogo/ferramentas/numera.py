"""O numero de cada desenho ja diz o lugar dele na memoria de video. Sem isto, cada cena leva uma lista com o lugar de cada desenho. Aqui os lugares sao repartidos por igual e o desenho
que mora no lugar s ganha o numero 129 + s, 129 + s + N ou 129 + s + 2N...: uma lista so, igual para o jogo inteiro (conta_N), serve para todas as cenas que combinam. A imagem nao muda."""
import numpy as np
import cena_grande as cg

PAGINA, MEXEM = 2048, 128                       # desenhos por pagina; os numeros 1 a 128 sao dos desenhos que se mexem: 1 + i mora no lugar MEXE + i; os outros comecam em 129


def lista(N):
    """conta_N: numero do desenho -> lugar."""
    return [0] + [cg.MEXE + t for t in range(MEXEM)] + [cg.BASE + t % N for t in range(PAGINA - 1 - MEXEM)]


def pinta(quais, g, teto, sorte=None):
    """Da um lugar a cada desenho (o primeiro que nenhum vizinho usa). None quando passa do teto."""
    n = len(g); grau = g.sum(1).astype(np.int64) * 16 + (0 if sorte is None else sorte.integers(0, 16 * 24, n)); viz, nota, cor = np.zeros((n, teto - cg.BASE + 1), bool), np.full(n, -1 << 60, np.int64), np.zeros(n, int); nota[quais] = grau[quais]
    for _ in range(len(quais)):
        i = int(nota.argmax()); k = int(np.argmin(viz[i]))
        if viz[i, k] or k + cg.BASE >= teto: return None
        cor[i] = cg.BASE + k; nota[i] = -1 << 60; nb = np.nonzero(g[i])[0]; nv = nb[~viz[nb, k]]; viz[nv, k] = True; nota[nv] += 16 * (n + 1)
    return cor


def reparte(quais, g, cor, N):
    """Muda desenhos dos lugares mais disputados para os menos usados, sem por dois vizinhos no mesmo; depois troca os lugares de nome, do mais usado para o menos."""
    c = cor - cg.BASE; quais = np.asarray(quais); conta = np.bincount(c[quais], minlength=N); G = g[quais]
    mudou = True
    while mudou:
        mudou = False
        for i, v in sorted(zip(quais.tolist(), G), key=lambda x: -conta[c[x[0]]]):
            pode = conta.copy(); pode[c[v & (cor > 0)]] = 1 << 30; k = int(pode.argmin())
            if pode[k] < conta[c[i]] - 1: conta[c[i]] -= 1; conta[k] += 1; c[i] = k; mudou = True
    novo = np.empty(N, int); novo[np.argsort(-conta, kind="stable")] = np.arange(N)
    r = np.zeros_like(cor); r[quais] = novo[c[quais]] + cg.BASE; return r


def numera(d, fala=print):
    """Escolhe as cenas do grupo que podem dividir os mesmos lugares (d.conta = N, c.conta = True) e troca c.lugar delas."""
    d.conta = 0; ls = {}
    for c in d.cs: ls.setdefault(np.asarray(c.lugar).tobytes(), []).append(c); c.conta = False
    casos = []
    for cs in ls.values():
        G = np.zeros((len(d.tiles),) * 2, bool); p = np.zeros(len(d.tiles), bool)
        for c in cs: usa, g = cg.conflitos(d, c); G |= g; p[[int(i) for i in usa if i and not d.anda[i]]] = True
        casos.append(dict(cs=cs, g=G, p=p, an=list(cs[0].an), teto=min(map(cg.teto, cs)), cor=np.where(p, np.asarray(cs[0].lugar), 0)))
    casos.sort(key=lambda x: -x["p"].sum()); a = casos[0]; sorte = np.random.default_rng(1)
    for b in casos[1:]:
        if b["an"] and a["an"] and a["an"] != b["an"]: continue
        H, q, t = a["g"] | b["g"], a["p"] | b["p"], min(a["teto"], b["teto"]); quais = np.nonzero(q)[0]
        cor = next((x for k in range(4) if (x := pinta(quais, H, t, sorte if k else None)) is not None), None)
        if cor is not None: a.update(cs=a["cs"] + b["cs"], g=H, p=q, an=a["an"] or b["an"], teto=t, cor=cor)
    N = a["teto"] - cg.BASE; quais = np.nonzero(a["p"])[0]; cor = reparte(quais, a["g"], a["cor"], N) if len(quais) else a["cor"]; antes = np.asarray(a["cs"][0].lugar).copy()
    assert not (a["g"][np.ix_(quais, quais)] & (cor[quais][:, None] == cor[quais][None])).any() and cor.max(initial=0) < a["teto"]
    for i, k in enumerate(a["an"]): cor[k] = cg.MEXE + i
    d.conta, d.conta_an = N, list(a["an"])
    for c in a["cs"]: c.lugar, c.conta = cor, True
    fala("cenas", [c.n for c in d.cs], "listas de lugares", len(ls), "->", len(casos) - 0, "| dividem a conta", len(a["cs"]), "cenas,", len(quais), "desenhos, ate", int(np.bincount(cor[quais]).max(initial=0)) if len(quais) else 0, "por lugar")
    return d

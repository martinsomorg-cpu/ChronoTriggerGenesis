"""Cena com mais desenhos ao mesmo tempo na tela do que cabem na memoria de video (624 lugares): junta os mais parecidos, so nas janelas que passam.
Mexe so no mapa da cena (c.mapa); as cores e as outras cenas do grupo ficam como estavam. Nenhuma cena do prologo precisa disto."""
from types import SimpleNamespace
import numpy as np
import cena_grande as cg
LUGARES = lambda c: cg.teto(c) - cg.BASE


def cabe(c): return int(c.lugar[c.lugar < cg.MEXE].max(initial=0)) < cg.teto(c)


def _imagens(d, c, ids, alvo):
    """Cada desenho nas cores em que a cena mais o usa: Lab de cada ponto (o transparente fica longe de todas as cores) e a paleta."""
    from cores import CLARO, SOMBRA, lab
    w = np.asarray(c.mapa).reshape(2, -1); t = cg.peca(w); sombra = np.broadcast_to((w[0] | w[1]) & 0x8000 == 0, w.shape)
    pal, esc = np.zeros(len(d.tiles), int), np.zeros(len(d.tiles), bool)
    conta = np.zeros((len(d.tiles), 8), int); np.add.at(conta, (t.ravel(), ((w >> 13 & 3) * 2 + sombra).ravel()), 1)
    k = conta.argmax(1); pal, esc = k >> 1, k & 1
    tab = np.zeros((2, 4, 16, 3)); paletas = d.pal
    for s, C in ((0, CLARO), (1, SOMBRA)):
        for p in range(4): tab[s, p, 1:1 + len(paletas[p])] = lab(C[list(paletas[p])]) * alvo
    x = d.tiles[ids, 0]; F = tab[esc[ids]][np.arange(len(ids)), pal[ids]][np.arange(len(ids))[:, None, None], x]
    if d.vivas: F = pisca(d, F, x, pal[ids])
    F = np.where((x > 0)[..., None], F, 100.); return F.astype(np.float32), pal, conta.sum(1), esc[ids]


def pisca(d, F, x, p, CUSTO=20.):
    """Mais um numero por ponto: se a cor dele pisca. Bloco parado nao vira bloco de luz.
    [CERTO, medido na 80] So com a cor do primeiro estado, cinza-escura, 3.276 pontos parados piscavam; com 20, 555 e a mesma nota (0,71); com a volta inteira da cor o aperto trocava desenho do chao por luz (nota 2,86 a 4,63)."""
    L = np.zeros((4, 17), bool)
    for q, j in d.vivas: L[q, j + 1] = True
    return np.concatenate([F, (L[p[:, None, None], x] * CUSTO)[..., None]], -1)
def separa(d, w):
    """O mesmo desenho em duas paletas sao dois desenhos para quem junta (na 142 o quadrado liso servia a grama e a cachoeira, e a agua ia embora com a cor da grama).
    Devolve o mapa com o uso menor de cada um em numeros novos, d com eles no fim, e de que desenho cada numero e."""
    t = cg.peca(w); p = w >> 13 & 3; n = len(d.tiles); conta = np.zeros((n, 8), int); sombra = np.broadcast_to((w[0] | w[1]) & 0x8000 == 0, w.shape)
    np.add.at(conta, (t.ravel(), (p * 2 + sombra).ravel()), 1); m = (t > 0) & (d.anda[t] == 0) & (p != conta.argmax(1)[t] >> 1)
    pares, novo = np.unique(t[m] * 4 + p[m], return_inverse=True); v = SimpleNamespace(**vars(d)); de = np.concatenate([np.arange(n), pares >> 2]); v.tiles, v.anda = np.asarray(d.tiles)[de], np.asarray(d.anda)[de]
    w = w.copy(); w[m] = w[m] & 0xF800 | cg.palavra(n + novo.ravel()); return w, v, de


def aperta(d, c):
    """Devolve (quantos desenhos a janela mais cheia tinha, quantos sairam, erro medio dos trocados em Lab)."""
    if cabe(c): return None
    alvo = LUGARES(c) - 8; certo, inteiro = d, np.asarray(c.mapa).copy(); w0, d, de = separa(d, inteiro); c.mapa = w0      # daqui para baixo d e a copia com os usos separados; o mapa que fica pronto leva os numeros de verdade
    ids = np.unique(cg.peca(w0)); ids = ids[(ids > 0) & (d.anda[ids] == 0)]; pos = np.full(len(d.tiles), -1); pos[ids] = np.arange(len(ids))
    F, pal, usos, escuro = _imagens(d, c, ids, np.array([1.5, 1.5, 1.5])); n = len(ids)
    media = lambda f: f.reshape(n, 4, 2, 4, 2, 3).mean((2, 4)).reshape(n, -1)            # metade ponto a ponto, metade na media de cada 2x2
    media = lambda f: f.reshape(n, 4, 2, 4, 2, -1).mean((2, 4)).reshape(n, -1)
    junta = lambda f: np.hstack([f.reshape(n, -1) / 8, media(f) / 4]); A = junta(F); a2 = (A * A).sum(1); D = np.full((n, n), np.inf, np.float32); E = np.zeros((n, n), np.uint8)
    for e, G in enumerate((F, F[:, :, ::-1], F[:, ::-1], F[:, ::-1, ::-1])):
        B = junta(G); q = np.maximum(a2[:, None] + (B * B).sum(1)[None] - 2 * A @ B.T, 0); m = q < D; D[m] = q[m]; E[m] = e
    D[escuro[:, None] != escuro[None]] += 2500.             # a celula fica com a claridade dela: trocar por um desenho feito para a outra muda a cor toda
    np.fill_diagonal(D, np.inf)
    V = [p[p >= 0] for p in (pos[v] for v in cg.janelas(d, c))]
    guarda = {}
    def conta(_, c):                                        # quem aparece junto: a conta do mapa inteiro se faz uma vez; o desenho que ficou no lugar de outros herda os vizinhos deles
        if c.folga not in guarda: m, c.mapa = c.mapa, w0; guarda[c.folga] = cg.conflitos(d, c); c.mapa = m
        usa, g = guarda[c.folga]; vai = de.copy(); vai[ids] = de[ids[para]]; o = np.argsort(vai[usa], kind="stable"); fica, ini = np.unique(vai[usa][o], return_index=True); k = usa[o]; r = np.zeros_like(g); fim = np.append(ini[1:], len(k)); varios = np.nonzero(fim - ini > 1)[0]
        def um(h):                                          # o OU das linhas de cada grupo
            x = h[ini].copy()
            for j in varios: x[j] = h[ini[j]:fim[j]].any(0)
            return x
        r[np.ix_(fica, fica)] = um(um(g[np.ix_(k, k)]).T.copy()).T; i = np.arange(len(g)); r[i, i] = False; n = len(certo.tiles)
        return fica, r[:n, :n]
    while True:
        para, vira, u, err = np.arange(n), np.zeros(n, int), usos[ids].astype(float), []; w = inteiro.copy()
        cheias = sorted((v for v in V if len(v) > alvo), key=len, reverse=True); maior = len(cheias[0]) if cheias else 0
        for v in cheias:
            s = np.unique(para[v])
            if len(s) <= alvo: continue
            S = D[np.ix_(s, s)] * u[s][:, None] ** .5; viva = np.ones(len(s), bool); onde = S.argmin(1); menor = S[np.arange(len(s)), onde]      # o menor de cada linha, para nao procurar na tabela inteira a cada troca
            for _ in range(len(s) - alvo):
                i = int(menor.argmin()); j = int(onde[i]); a, b = s[i], s[j]; err.append(float(D[a, b]) ** .5)
                e = int(E[a, b]); grupo = para == a; para[grupo] = b; vira[grupo] ^= e; u[b] += u[a]
                S[i] = S[:, i] = np.inf; viva[i] = False; S[j] = np.where(viva, D[b, s] * u[b] ** .5, np.inf); S[j, j] = np.inf
                l = np.nonzero(onde == i)[0]; l = np.append(l, (i, j)); onde[l] = S[l].argmin(1); menor[l] = S[l, onde[l]]
        assert alvo > 100, "nao da para apertar mais"; t = pos[cg.peca(w0)]; troca = (t >= 0) & (para[t] != t); a = t[troca]
        w[troca] = w0[troca] & 0x8000 | pal[ids[para[a]]] << 13 | ((w0[troca] >> 11 & 3) ^ vira[a]) << 11 | cg.palavra(de[ids[para[a]]])
        c.mapa = w; cg.lugares(certo, c, conta)
        if cabe(c): return maior, len(err), round(float(np.mean(err)), 1)
        alvo -= 12

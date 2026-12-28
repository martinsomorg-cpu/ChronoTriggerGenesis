"""Telas especiais do bloco 6b, como partes de filme (todas a 60 quadros por segundo):
quadro = imagem parada com as cores andando (FF 07 e as paginas de nomes, FF 61); omen = a Black Omen sobre Zeal (FF 23); fim2d = estrelas, creditos corridos e The End (FF 2D)."""
from base import *
import numpy as np, itertools
from filme_plano import plano, paginas, blocos
from filme_26 import pontos
import cenas as C
luz_ = lambda z, a, b: z["cor"][a:b].astype(float) / 31 * z["brilho"][a:b, None, None] / 15
em_b = lambda im: im.reshape(im.shape[0] // 8, 8, im.shape[1] // 8, 8).transpose(0, 2, 1, 3).reshape(-1, 64)
W = lambda v: "    .word " + "\n    .word ".join(",".join(str(int(x)) for x in v[i:i + 16]) for i in range(0, len(v), 16)) + "\n"
_K = np.stack(np.meshgrid(*[[0, 1]] * 3, indexing="ij"), -1).reshape(-1, 3)
PESO = float(__import__("os").environ.get("PESO", ".15"))
GANHO = float(__import__("os").environ.get("GANHO", ".88")); PESO_E = float(__import__("os").environ.get("PESO_E", "1")); PESO_N = float(__import__("os").environ.get("PESO_N", ".5")); VISTO = float(__import__("os").environ.get("VISTO", ".05")); FORCA_O = float(__import__("os").environ.get("FORCA_O", ".8"))
FORCA = float(__import__("os").environ.get("FORCA6", ".5"))
def tom(c, passos=7, peso=None):
    """A cor do Mega Drive que melhor guarda a claridade e o tom (arredondar cada canal sozinho deixa cinza e azul-escuro esverdeados)."""
    c = np.asarray(c, float); q = np.clip(np.floor(c * passos)[..., None, :] + _K, 0, passos) / passos; d = q - c[..., None, :]; y = d @ np.array([.3, .59, .11]); e = y ** 2 + (PESO if peso is None else peso) * ((d[..., 0] - d[..., 1]) ** 2 + (d[..., 2] - d[..., 1]) ** 2)
    return np.take_along_axis(q, e.argmin(-1)[..., None, None], -2)[..., 0, :]
def kmedias(X, h, n, voltas=30):
    """X: cores, cada uma com o seu caminho no tempo [cores, d]; h: pontos de cada uma. Devolve a que grupo cada uma vai."""
    s = [int(h.argmax())]
    while len(s) < min(n, len(X)): s.append(int((np.min(((X[:, None] - X[s][None]) ** 2).sum(-1), 1) * h ** .5).argmax()))
    c = X[s].copy()
    for _ in range(voltas):
        g = ((X[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        for i in range(len(c)):
            if (g == i).any(): c[i] = np.average(X[g == i], 0, h[g == i])
    return g, float((((X - c[g]) ** 2).sum(1) * h).sum())
class Blocos:
    """Blocos sem repetir, nem virados."""
    def __init__(s, b0): s.b0, s.d, s.l = b0, {bytes(64): 0}, []
    def __call__(s, t, atributo=0):
        t = np.asarray(t, np.uint8).reshape(8, 8)
        for a, q in ((0, t), (0x800, t[:, ::-1]), (0x1000, t[::-1]), (0x1800, t[::-1, ::-1])):
            i = s.d.get(q.tobytes())
            if i is not None: return i and (i | a | atributo)
        i = s.d[t.tobytes()] = s.b0 + len(s.l); s.l.append(t); return i | atributo
    def dados(s): return b"".join(pontos(t) for t in s.l)
def quadro(n, i, z, a, b):
    """Imagem parada do BG1: ate 3 paletas; as cores que andam juntas a cena inteira ficam no mesmo grupo."""
    nl = 3 if n == "07" else 1; k = b - 5; r = z["reg"][k]; im = plano(z, k, 0, {0: 2, 1: 4, 3: 8}[int(r[5]) & 7]); T = np.roll(im, (-(int(z["hv"][k][4]) + 1), -int(z["hv"][k][0])), (0, 1))[:224]; luz = luz_(z, a, b)
    t = em_b(T); u, inv = np.unique(T, return_inverse=True); X = luz[np.linspace(0, b - a - 1, 40).astype(int)][:, u].transpose(1, 0, 2).reshape(len(u), -1); H = np.zeros((len(t), len(u))); np.add.at(H, (np.repeat(np.arange(len(t)), 64), em_b(inv.reshape(T.shape)).ravel()), 1)
    vz = int(np.nonzero(u == 0)[0][0]) if u[0] == 0 else -1; H[:, 0] = 0 if vz == 0 else H[:, 0]; on = np.nonzero(H.any(1))[0]; m = H[on] @ X / H[on].sum(1, keepdims=True); lado, _ = kmedias(m, H[on].sum(1), nl); melhor = None
    for _ in range(25):
        G = [kmedias(X, np.maximum(H[on][lado == l].sum(0), 1e-6), 15)[0] for l in range(nl)]; E = []
        for l in range(nl):
            h = np.maximum(H[on][lado == l].sum(0), 1e-6); c = np.stack([np.average(X[G[l] == g], 0, h[G[l] == g]) if (G[l] == g).any() else np.full(X.shape[1], 9.) for g in range(15)]); E.append(((X - c[G[l]]) ** 2).sum(1))
        e = H[on] @ np.stack(E, 1); tot = float(e[np.arange(len(on)), lado].sum())
        if melhor is None or tot < melhor[0]: melhor = (tot, lado.copy(), [g.copy() for g in G])
        novo = e.argmin(1)
        if (novo == lado).all(): break
        lado = novo
    somb = np.zeros(len(on), bool)
    if n == "07":                          # metade escura da Terra: paleta 2 no modo sombra, com o dobro de tons; os blocos claros ficam com as outras duas
        cl = X.reshape(len(u), -1, 3).max((1, 2)); somb = np.array([(cl[H[j] > 0] <= .5).all() for j in on]); lado = np.where(somb, 2, 0); m2 = m[~somb]; lado[~somb] = kmedias(m2, H[on][~somb].sum(1), 2)[0]; melhor = None
        for _ in range(25):
            G, E = [], []
            for l in range(3):
                h = np.maximum(H[on][lado == l].sum(0), 1e-6); g = kmedias(X, h, 15)[0]; G.append(g); c = np.stack([np.average(X[g == q], 0, h[g == q]) if (g == q).any() else np.full(X.shape[1], 9.) for q in range(15)]); E.append(((X - c[g]) ** 2).sum(1))
            e = H[on] @ np.stack(E, 1); novo = np.where(somb, 2, e[:, :2].argmin(1)); melhor = (0, lado, G)
            if (novo == lado).all(): break
            lado = novo
    _, lado, G = melhor; B = Blocos(1); mapa = np.zeros(896, int); pal = np.full((b - a, 60, 3), -1.); inv = em_b(inv.reshape(T.shape))
    for l in range(nl):
        h = H[on][lado == l].sum(0)
        for g in range(15):
            s = (G[l] == g) & (h > 0); pal[:, l * 15 + g] = tom(np.average(luz[:, u[s]], 1, h[s]) * (2 if n == "07" and l == 2 else 1), peso=None if n == "07" else 3) if s.any() else 0
    if n == "07":                          # cada ponto na cor mais perto, com parte do erro passada aos vizinhos (como no chao da corrida): menos degraus na sombra da Terra
        am = np.linspace(0, b - a - 1, 40).astype(int); lin = np.full(896, -1); lin[on] = lado; PX = [(.5 if l == 2 else 1) * pal[am][:, l * 15:l * 15 + 15].transpose(1, 0, 2).reshape(15, -1) for l in range(nl)]; ind = np.zeros((224, 256), np.uint8); erro = np.zeros((226, 260, X.shape[1])); iv = inv.reshape(28, 32, 8, 8).transpose(0, 2, 1, 3).reshape(224, 256)
        for y, x in zip(*np.nonzero(T)):
            l = lin[(y >> 3) * 32 + (x >> 3)]; v = X[iv[y, x]] + erro[y, x + 1] * FORCA; q = int(((PX[l] - v) ** 2).sum(1).argmin()); ind[y, x] = q + 1; e = np.clip(v - PX[l][q], -.08, .08); erro[y, x + 2] += e * 7 / 16; erro[y + 1, x] += e * 3 / 16; erro[y + 1, x + 1] += e * 5 / 16; erro[y + 1, x + 2] += e / 16
        ind = em_b(ind)
    for j, l in zip(on, lado): mapa[j] = B(ind[j] if n == "07" else np.where(t[j] > 0, G[l][inv[j]] + 1, 0), l << 13 | (0x8000 if n == "07" and l < 2 else 0))
    if n == "07":                          # as faiscas somam luz so onde ha imagem: fora dela o SNES nao as mostra
        o = z["oam"] = z["oam"].copy(); M = np.pad(T > 0, 16)
        for q in range(a, b):
            if int(z["reg"][q][0x31]) & 0x20: break
            for s in o[q]:
                if s[1] < 224 and -8 < s[0] < 256 and not M[s[1] + 20, s[0] + 20]: s[1] = 230
    nome = f"filme_{n}_quadro"; return dict(tipo=4, simbolo=nome, pal=pal, texto=f"    .align 2\n{nome}: .word {int(n == '07')}\n" + W(mapa) + "    .align 2\n", blocos=[(0, 1, B.dados())], info=f"imagem parada: {len(B.l)} blocos, {nl} paletas")
def plano_de(v, m, t):
    im = np.zeros((m.shape[0] * 8, m.shape[1] * 8), np.uint8)
    for y in range(m.shape[0]):
        for x in range(m.shape[1]): e = int(m[y, x]); q = t[e & 1023]; q = q[:, ::-1] if e & 0x4000 else q; q = q[::-1] if e & 0x8000 else q; im[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = np.where(q > 0, q + ((e >> 10 & 7) << 4), 0)
    return im
def omen(n, i, z, a, b):
    """Black Omen. Plano A = palacio (o SNES troca colunas inteiras e desloca linhas alternadas: aqui tambem); plano B = espaco parado ate a linha 70 e nuvens que descem dali em diante.
    Enquanto o SNES soma o palacio as nuvens, um ponto dele so existe se a sua luz ja se ve (menos que isso o Mega Drive nem mostraria): conjuntos de blocos cada vez mais cheios, com a cor somada a media das nuvens."""
    k = 300; v = paginas(z, k); w = np.frombuffer(bytes(v), "<u2"); t = blocos(v, 0x1000, 4); A = plano_de(v, w[:1024].reshape(32, 32), t)[:224]; B1 = plano_de(v, w[0x6000:0x6400].reshape(32, 32), t)[:72]; B2 = plano_de(v, w[0x6800:0x7000].reshape(64, 32), t)[32:336]; assert not A[:80].any()
    luz = luz_(z, a, b); cor = z["cor"].astype(float) / 31; hv = z["hv"]; soma = next(q for q in range(a + 60, b) if z["reg"][q][0x2D] == 0); pal = np.full((b - a, 60, 3), -1.); fim = b - 60
    u = np.arange(112, 128); pal[:, :15] = tom(luz[:, u[1:]], peso=PESO_N); lutb = np.zeros(256, np.uint8); lutb[u] = np.arange(16)                       # nuvens: as 15 cores do SNES
    c1 = np.unique(B1[B1 > 0]); h1 = np.bincount(B1.ravel(), minlength=256)[c1].astype(float); X = luz[np.linspace(60, b - a - 60, 30).astype(int)][:, c1].transpose(1, 0, 2).reshape(len(c1), -1); g, _ = kmedias(X, h1, 14); lut1 = np.zeros(256, np.uint8); lut1[c1] = g + 2
    for q in range(14): pal[:, 15 + 1 + q] = tom(np.average(luz[:, c1[g == q]], 1, h1[g == q]), peso=PESO_E) if (g == q).any() else 0
    ce_ = np.stack([np.average(luz[:, c1[g == q]], 1, h1[g == q]) if (g == q).any() else np.zeros((b - a, 3)) for q in range(14)], 1); esp = (ce_[..., :2].max(-1) < .035) & (ce_[..., 2] > .04) & (ce_[..., 2] < 1 / 7); pal[:, 16:30][esp] = (0, 0, 1 / 7)        # o espaco e azul-marinho, nao preto
    hA = np.bincount(A.ravel(), minlength=256).astype(float); cel = em_b(A[80:]); onA = np.nonzero(cel.any(1))[0]; HA = np.stack([np.bincount(cel[q], minlength=256) for q in onA]).astype(float); HA[:, 0] = 0; XA = np.sqrt(cor[fim]); lado, _ = kmedias(HA @ XA / HA.sum(1, keepdims=True), HA.sum(1), 2)
    for _ in range(40):                    # as 60 cores do palacio em duas paletas: cada bloco fica com a que erra menos
        GA, E = [], []
        for l in (0, 1): h = np.maximum(HA[lado == l].sum(0), 1e-6); g = kmedias(XA, h, 15)[0]; GA.append(g); c = np.stack([np.average(XA[g == q], 0, h[g == q]) if (g == q).any() else np.full(3, 9.) for q in range(15)]); E.append(((XA - c[g]) ** 2).sum(1))
        n_ = (HA @ np.stack(E, 1)).argmin(1)
        if (n_ == lado).all(): break
        lado = n_
    linha = np.zeros(len(cel), int); linha[onA] = lado
    fila = np.stack([(B2 == c).mean(1) for c in range(112, 128)], 1); onde_ = lambda q: np.clip(np.arange(80, 224) + ((481 - q) >> 2) + 1 - 32, 0, len(B2) - 1); por_fila = np.stack([fila[onde_(q)] @ cor[q][112:128] * z["brilho"][q] / 15 for q in range(a, b)]);      # cor media das nuvens atras de cada linha do palacio
    som = (np.arange(a, b) < soma)[:, None, None]
    for l in (0, 1):
        hl = HA[lado == l].sum(0)
        for q in range(15):
            m = np.nonzero((GA[l] == q) & (hl > 0))[0]; pal[:, (l + 2) * 15 + q] = 0
            if len(m): d = np.isin(cel, m) & (linha == l)[:, None]; pal[:, (l + 2) * 15 + q] = tom(np.average(luz[:, m], 1, hl[m]) * (1 - (1 - GANHO) * som[:, 0]) + np.average(por_fila, 1, d.reshape(18, 32, 8, 8).sum((1, 3)).ravel()) * som[:, 0])
    # conjuntos: de cada quadro em diante, quais cores do palacio ja se veem
    con = cor[a:b][:, :, :].max(2); esc = np.nonzero(hA)[0]; esc = esc[esc > 0]; branco = next(q for q in range(b - a) if q > 60 and con[q, esc].min() > .07); T = [t_ for t_ in (24, 60, 105, 160, 225) if t_ < branco - 20]; B = Blocos(1); conj, mapas = [(0, 0)], [np.zeros((32, 18), int)]
    mudou = lambda q: con[q] > VISTO; S = [(t_, mudou((t_ + nx) // 2)) for t_, nx in zip(T, T[1:] + [branco])] + [(branco, mudou(branco - 10)), (soma - a - 1, np.ones(256, bool))]; cheia = len(S)      # enquanto clareia, da linha 120 para baixo as nuvens continuam atras, com o clarao somado nas cores delas (troca de cores no meio da tela)
    CF = [np.stack([np.average(cor[fim][np.nonzero((GA[l] == q) & (HA[lado == l].sum(0) > 0))[0]], 0, HA[lado == l].sum(0)[(GA[l] == q) & (HA[lado == l].sum(0) > 0)]) if ((GA[l] == q) & (HA[lado == l].sum(0) > 0)).any() else np.full(3, 9.) for q in range(15)]) for l in (0, 1)]; memo = {}; CF = [np.where(c > 2, 9, tom(np.minimum(c, 1))) for c in CF]
    def difunde(q, l, on_):                # dentro do bloco: parte do erro de cada ponto passa aos vizinhos
        ch = (q.tobytes(), int(l), on_.tobytes())
        if ch not in memo:
            r = np.zeros((8, 8), np.uint8); e = np.zeros((9, 10, 3)); v = cor[fim][q].reshape(8, 8, 3); o = on_.reshape(8, 8)
            for y in range(8):
                for x in range(8):
                    if o[y, x]: w = v[y, x] + e[y, x + 1] * FORCA_O; k_ = int(((CF[l] - w) ** 2).sum(1).argmin()); r[y, x] = k_ + 1; d = np.clip(w - CF[l][k_], -.08, .08); e[y, x + 2] += d * 7 / 16; e[y + 1, x] += d * 3 / 16; e[y + 1, x + 1] += d * 5 / 16; e[y + 1, x + 2] += d / 16
            memo[ch] = r.ravel()
        return memo[ch]
    for t_, ve in S:
        m = np.zeros((18, 32), int)
        for j, q in enumerate(cel):
            x = np.where(ve[q] | (t_ == branco and j < 160), GA[linha[j]][q] + 1, 0) * (q > 0)
            if FORCA_O and t_ == S[-1][0] and x.any(): x = difunde(q, linha[j], x > 0)
            if x.any(): m[j // 32, j % 32] = B(x, int(linha[j]) + 2 << 13)
        conj.append((t_, len(mapas))); mapas.append(m.T)
    preto = esc[con[fim - a, esc].argmin()]; palavra = lambda c: (lambda q: q[..., 2] << 9 | q[..., 1] << 5 | q[..., 0] << 1)(np.round(np.asarray(c) * 7).astype(int))
    fb = np.concatenate([[B(lut1[q], 1 << 13) for q in em_b(B1)], [B(lutb[q], 0) for q in em_b(B2)]]); assert len(B.l) <= 1507, len(B.l); assert len(fb) == 47 * 32
    s = np.diff(hv[a:b, 2].astype(int)); ev = [(0, 0, 0)]; g = 0            # tamanho da onda e onde a tabela dela comeca
    for q in range(1, b - a):
        if s[q - 1] != ev[-1][1]: ev.append((q, int(s[q - 1]), int(hv[a + q - 1][2])))
    for q in range(b - a): e = [x for x in ev if x[0] <= q][-1]; assert q == 0 or (e[2] + e[1] * (q - e[0] + 1)) == hv[a + q][2], (q, e)
    for q in range(5, b - a - 40): x = int(hv[a + q][5]); x -= 16384 if x > 8191 else 0; assert a + q < 50 or a + q > 612 or x == (481 - a - q) >> 2, (q, x)
    z["cor"] = z["cor"].copy(); z["cor"][:, 129] = 0; nome = f"filme_{n}_omen"
    txt = f"    .align 2\n{nome}: .long {nome}_m,{nome}_b\n    .word {481 - a},{a & 1}\n    .long {nome}_e,{nome}_c,{nome}_n\n    .word {branco},{soma - a - 1}\n{nome}_m:\n" + "".join(W(m.ravel()) for m in mapas) + f"{nome}_b:\n" + W(fb) + f"{nome}_e:\n" + W([x for e in ev for x in e] + [65535, 0, 0]) + f"{nome}_c:\n" + W([x for e in conj for x in e] + [65535, 0]) + f"{nome}_n:\n" + W(np.concatenate([palavra(pal[branco, :15]), palavra(tom(np.minimum(luz[branco:soma - a - 1, 113:128] + con[branco:soma - a - 1, preto][:, None, None], 1), peso=PESO_N)).ravel()])) + "    .align 2\n"
    return dict(tipo=5, simbolo=nome, pal=pal, texto=txt, blocos=[(0, 1, B.dados())], info=f"Black Omen: {len(B.l)} blocos, {cheia} conjuntos {[c for c, _ in conj]}, soma ate {soma - a}, onda {ev}")
def fim2d(n, i, z, a, b):
    """Estrelas (o campo de 2A), creditos a 8 linhas por quadro e The End. Os creditos e o The End ficam no plano A."""
    nome = f"filme_{n}_fim"; vel = z["vel"].astype(np.int8); hv = z["hv"]; ev, ant = [], None
    for k in range(a + 3, b):
        q = tuple(int(x) for x in vel[k])
        if q != ant: ev.append((max(0, k - a - 3), *q)); ant = q
    pal = np.full((b - a, 60, 3), -1.); luz = luz_(z, a, b); pal[:, :15] = luz[:, 145:160]; pal[:, 15:30] = luz[:, 17:32]; v = hv[:, 6].astype(int); k1 = next(k for k in range(a + 60, b) if z["reg"][k][0x2C] & 1); linhas = {}
    for k in range(a + 60, k1 + 12, 4):
        mp, tl = plano(z, k, 2, 2, com_mapa=True)
        for r in range(v[k] // 8 + 1, v[k] // 8 + 28): linhas[r] = [(int(w) >> 10 & 7, tl[(int(w) & 1023) % len(tl)]) for w in mp[r & 31]]
    usa = {(p, int(c)) for l in linhas.values() for p, t in l for c in np.unique(t) if c}; cs = sorted({c for _, c in usa}); ps = {p for p, _ in usa}; assert len(ps) == 1 and len(cs) <= 3, usa; p = ps.pop(); lut = np.zeros(4, np.uint8); lut[cs] = np.arange(len(cs)) + 13
    for c in cs: pal[:, 45 + lut[c] - 1] = luz[:, p * 4 + c]
    B = Blocos(962); esc = []; cheia = {r for r, l in linhas.items() if any(t.any() for _, t in l)}; k0 = next(k for k in range(a, b) if v[k] > 0)
    for r in sorted(linhas):
        if r in cheia or r - 32 in cheia: esc.append((max(k0 - a - 30 + min(r, 28), next(k for k in range(a, b) if v[k] >= r * 8 - 232) - a), 0xC000 + (r & 31) * 128, [B(lut[t], 0xE000) for _, t in linhas[r]]))
    im = np.roll(plano(z, b - 5, 0, 4), (-int(hv[b - 5][4]), -int(hv[b - 5][0])), (0, 1))[:224]; t = em_b(np.where(im > 0, im & 15, 0)).reshape(28, 32, 64)
    pf = luz[b - a - 10]; perto = {c: int(((pf[17:32] - pf[p * 4 + c]) ** 2).sum(1).argmin()) + 1 for c in cs}
    for y in range(28):
        r = y + v[k1] // 8; w = []
        for x in range(32):
            q, t_ = t[y, x], linhas[r][x][1].ravel() if r in linhas else np.zeros(64, np.uint8)
            if q.any() and t_.any(): q = q.copy(); q[t_ > 0] = [perto[int(c)] for c in t_[t_ > 0]]                       # letra encostada no The End: o bloco e um so, com as cores dele
            w.append(B(q, 0x2000) if q.any() else B(lut[t_], 0xE000))
        if t[y].any(): esc.append((k1 - a, 0xC000 + (r & 31) * 128, w))       # a linha "CHRONO TRIGGER" e a ultima dos creditos: a rolagem para com ela na tela
    txt = f"    .align 2\n{nome}: .long {nome}_v,{nome}_rola\n    .word {k0 - a},{k1 - a}\n{nome}_v: " + "".join("    .word %d\n    .byte %d,%d,%d,0\n" % e for e in ev) + "    .word 32767,0,0\n" + C.texto_reta(nome + "_rola", C.reta([v[k] + 1 for k in range(a, b)], .5)) + "    .align 2\n"
    return dict(tipo=6, simbolo=nome, pal=pal, texto=txt, blocos=[(12, 962, B.dados())], escritas=esc, info=f"creditos {len(cheia)} linhas de {k0 - a} a {k1 - a}, {len(B.l)} blocos com The End")

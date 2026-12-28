"""Som gravado em metade do espaco: cada byte e um par de diferencas de um livro de 256 pares (2 paginas no Z80). O codificador procura o melhor caminho (feixe)
e empurra o erro para onde o som e forte. meio.py: treina o livro e mede contra 8 bits"""
import numpy as np, os, pickle, sys, time
FEIXE = int(os.environ.get("FEIXE", "3"))
GAMA = float(os.environ.get("GAMA", "0"))
def pesos(x, gama=GAMA):
    """filtro que mede o erro do jeito que se ouve: onde o som e forte o erro pesa menos (LPC de ordem 2, aberto por gama)"""
    x = x.astype(float); r = [float((x[k:] * x[:len(x) - k]).sum()) for k in range(3)]; r[0] = r[0] * 1.001 + 1
    a = np.linalg.solve([[r[0], r[1]], [r[1], r[0]]], [r[1], r[2]]); return -a[0] * gama, -a[1] * gama * gama
def codifica(sons, L, feixe=FEIXE, passo=1):
    """sons: lista de int8 (tamanho par); L: [256, 2] inteiros. Devolve [bytes] (e, se guarda, o que cada par queria ser)"""
    L = L * passo; n = len(sons); m = max(len(x) for x in sons) // 2; X = np.zeros((m, n, 2), np.float32)
    for i, x in enumerate(sons): X[:len(x) // 2, i] = x[:len(x) // 2 * 2].reshape(-1, 2)
    fim = np.array([len(x) // 2 for x in sons]); P = np.array([pesos(x) for x in sons], np.float32); a1, a2 = P[:, 0, None, None], P[:, 1, None, None]; D1, D2 = L[:, 0].astype(np.float32), (L[:, 0] + L[:, 1]).astype(np.float32); B = 1
    ac = np.zeros((n, 1), np.float32); e1 = np.zeros((n, 1), np.float32); e2 = np.zeros((n, 1), np.float32); K = np.zeros((n, 1), np.float32); V = np.zeros((m, n, feixe), np.int16); N = np.arange(n)[:, None]
    for t in range(m):
        o1 = ac[:, :, None] + D1; o2 = ac[:, :, None] + D2; r1 = o1 - X[t, :, 0, None, None]; r2 = o2 - X[t, :, 1, None, None]
        w1 = r1 + a1 * e1[:, :, None] + a2 * e2[:, :, None]; w2 = r2 + a1 * r1 + a2 * e1[:, :, None]; c = K[:, :, None] + w1 * w1 + w2 * w2 + 1e9 * ((abs(o1 + .5) > 127.6) | (abs(o2 + .5) > 127.6)); c = c.reshape(n, -1)
        j = np.argpartition(c, feixe - 1, 1)[:, :feixe]; K = c[N, j]; K = K - K.min(1, keepdims=True); V[t] = j; pai, q = j >> 8, j & 255; g = lambda z: z.reshape(n, -1)[N, j]; ac = g(o2); e2 = g(r1); e1 = g(r2)
        if t + 1 in _fim(fim): 
            for i in np.nonzero(fim == t + 1)[0]: K[i, 1:] = np.where(np.arange(1, feixe) >= 0, K[i, 1:], 0)
    # melhor caminho de cada som, de tras para a frente, a partir do fim dele
    S = []; 
    for i in range(n):
        f = fim[i]; s = np.zeros(f, np.uint8); k = 0
        for t in range(f - 1, -1, -1): v = int(V[t, i, k]); s[t] = v & 255; k = v >> 8
        S.append(s)
    return S
def _fim(f, _c={}): return _c.setdefault(id(f), set(f.tolist()))
def decodifica(s, L, passo=1): d = np.repeat(L[s].reshape(-1).astype(int), passo); return np.cumsum(d).astype(np.int8)      # passo 2 = meia velocidade: cada diferenca entra duas vezes, e o meio do caminho sai de graca
def treina(sons, voltas=5, semente=1, passos=None):
    """livro de pares: medias ponderadas (cada som pesa igual), arredondado para inteiros e sem repetidos"""
    rng = np.random.default_rng(semente); A = []; W = []
    for x, pa in zip(sons, passos or [1] * len(sons)):
        x = x[:len(x) // 2 * 2].astype(float); d = np.diff(x, prepend=0).reshape(-1, 2) / pa; q = min(len(d), 3000); i = rng.choice(len(d), q, replace=False); A.append(d[i]); W.append(np.full(q, 1 / max(4., (x ** 2).mean())))
    A = np.concatenate(A); W = np.concatenate(W); C = A[rng.choice(len(A), 256, replace=False, p=(W * ((A ** 2).sum(1) + 1)) / (W * ((A ** 2).sum(1) + 1)).sum())].copy()
    for _ in range(voltas * 6):
        j = np.concatenate([((a[:, None] - C) ** 2).sum(2).argmin(1) for a in np.array_split(A, 60)]); w = np.bincount(j, W, 256)
        for k in range(2): C[:, k] = np.where(w > 0, np.bincount(j, W * A[:, k], 256) / np.maximum(w, 1e-12), C[:, k])
        e = W * ((A - C[j]) ** 2).sum(1); v = np.nonzero(w == 0)[0]
        if len(v): C[v] = A[rng.choice(len(A), len(v), p=e / e.sum())]
    return C
def giro():
    """volta de 256 casas em que cada par de vizinhos (a, b) de 16 degraus aparece uma vez: o Z80 le o primeiro degrau, soma 1 e le o segundo, numa pagina so"""
    k, n = 16, 2; a = [0] * k * n; seq = []
    def db(t, p):
        if t > n:
            if n % p == 0: seq.extend(a[1:p + 1])
        else:
            a[t] = a[t - p]; db(t + 1, p)
            for j in range(a[t - p] + 1, k): a[t] = j; db(t + 1, t)
    db(1, 1); return np.array(seq)
GIRO = giro()
def livro(degraus):
    """[256, 2] do byte para o par; a pagina do Z80 e degraus[GIRO]"""
    p = np.array(degraus)[GIRO]; return np.stack([p, np.roll(p, -1)], 1)
def treina16(sons, passos, voltas=60):
    A = []; W = []; rng = np.random.default_rng(1)
    for x, pa in zip(sons, passos):
        x = x.astype(float); d = np.diff(x, prepend=0) / pa; q = min(len(d), 4000); A.append(d[rng.choice(len(d), q, replace=False)]); W.append(np.full(q, 1 / max(4., (x ** 2).mean())))
    A = np.concatenate(A); W = np.concatenate(W); C = np.array([-90, -56, -34, -20, -11, -6, -2, 0, 2, 5, 9, 15, 25, 42, 68, 100.])
    for _ in range(voltas): j = abs(A[:, None] - C).argmin(1); w = np.bincount(j, W, 16); C = np.where(w > 0, np.bincount(j, W * A, 16) / np.maximum(w, 1e-12), C)
    return arruma(C)
MULT = int(os.environ.get("MULT", "4"))      # degraus multiplos de 4: baixar o efeito 6 ou 12 dB e dividir a pagina, sem sobra que se acumule
def arruma(C):
    C = np.sort(np.round(C / MULT).astype(int)); C[abs(C).argmin()] = 0; z = int(np.nonzero(C == 0)[0][0])
    for i in range(z + 1, 16): C[i] = max(C[i], C[i - 1] + 1)
    for i in range(z - 1, -1, -1): C[i] = min(C[i], C[i + 1] - 1)
    return np.clip(C, -(127 // MULT), 127 // MULT) * MULT
def refina16(sons, S, C, passos):
    T = np.zeros(16); w = np.zeros(16); L = livro(C); G = np.stack([GIRO, np.roll(GIRO, -1)], 1)
    for x, s, pa in zip(sons, S, passos):
        y = decodifica(s, L * pa).astype(float); x = x[:len(y)].astype(float); p = 1 / max(4., (x ** 2).mean()); q = (x - np.append(0., y[:-1])) / pa; g = G[s].reshape(-1); T += np.bincount(g, q * p, 16); w += np.bincount(g, minlength=16) * p
    return arruma(np.where(w > 0, T / np.maximum(w, 1e-12), C))
def fecha(s, x, L, passo=1):
    """troca os 2 ultimos pares para o som acabar exatamente em zero: a volta e o som seguinte partem de zero"""
    y = decodifica(s, L, 1).astype(int) * 1; L_ = L * passo; y = np.cumsum(L_[s].reshape(-1)); b = y[-5] if len(y) > 4 else 0; q = x[len(s) * 2 - 4:len(s) * 2].astype(int); a1 = b + L_[:, 0]; a2 = a1 + L_[:, 1]; c1 = (a1 - q[0]) ** 2 + (a2 - q[1]) ** 2 + 10 ** 7 * ((abs(a1) > 127) | (abs(a2) > 127)); m1 = a2[:, None] + L_[:, 0][None]; f = m1 + L_[:, 1][None]; c = c1[:, None] + (m1 - q[2]) ** 2 + 10 ** 7 * (abs(m1) > 127) + 10 ** 5 * abs(f); i, j = np.unravel_index(c.argmin(), c.shape); s = s.copy(); s[-2:] = i, j; return s, int(f[i, j])
def refina(sons, S, L, passos=None):
    """media do que cada par queria ser, com o acumulador que o motor teria"""
    T = np.zeros((256, 2)); w = np.zeros(256)
    for x, s, pa in zip(sons, S, passos or [1] * len(sons)):
        y = decodifica(s, L * pa).astype(float); x = x[:len(y)].astype(float); p = 1 / max(4., (x ** 2).mean()); a = np.concatenate([[0.], y[1::2][:-1]]); q1 = x[0::2] - a; q2 = x[1::2] - y[0::2]; np.add.at(T, s, np.stack([q1, q2], 1) / pa * p); np.add.at(w, s, p)
    return np.where(w[:, None] > 0, T / np.maximum(w, 1e-12)[:, None], L)
def lote(a): return codifica(*a)
def todos(p, sons, L, feixe=FEIXE, passos=None):
    passos = passos or [1] * len(sons); o = sorted(range(len(sons)), key=lambda i: (passos[i], len(sons[i]))); G = [[i for i in o[k:k + 12] if passos[i] == v] for k in range(0, len(o), 12) for v in (1, 2)]; G = sorted([g for g in G if g], key=lambda g: len(sons[g[-1]])); R = [None] * len(sons)
    for g, r in zip(G[::-1], p.imap(lote, [([sons[i] for i in g], L, feixe, passos[g[0]]) for g in G[::-1]])):
        for i, s in zip(g, r): R[i] = s
    return R

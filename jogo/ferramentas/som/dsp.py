"""O chip de som do SNES em conta: transforma a lista de registradores de spc.toca() no som de 32 kHz (amostras, envelope, chiado, modulacao, eco). Serve de fonte para os efeitos e de referencia para as musicas.
y = som(R, T, musica, segundos)  -> [n, 2] em valores de 16 bits"""
import sys, numpy as np; from functools import lru_cache
PERIODO = [0, 2048, 1536, 1280, 1024, 768, 640, 512, 384, 320, 256, 192, 160, 128, 96, 80, 64, 48, 40, 32, 24, 20, 16, 12, 10, 8, 6, 5, 4, 3, 2, 1]; FS = 32000.
u16 = lambda b, a: b[a] | b[a + 1] << 8; c8 = lambda v: v - 256 if v > 127 else v
def brr(M, p, laco):
    """(valores, comeco do laco ou None) da amostra que comeca em p na memoria M. O chip nao recomeca a conta na volta: ela segue dos dois ultimos valores. Quase sempre da a mesma onda, mas em quatro das
    amostras fixas (4, 6, 7 e 8: vento, mar) cada volta sai diferente e o som e um sopro; repetir a primeira volta dava um apito metalico. Por isso segue ate a conta se repetir de verdade (ou 12 s)"""
    out, a, b, visto = [], 0, 0, {}
    while True:
        h = M[p]; desl, filtro = h >> 4, h >> 2 & 3
        for d in M[p + 1:p + 9]:
            for x in (d >> 4, d & 15):
                x = x - 16 if x > 7 else x; s = (x << desl) >> 1 if desl < 13 else (-2048 if x < 0 else 0)
                if filtro == 1: s += a + (-a >> 4)
                elif filtro == 2: s += a * 2 + (-a * 3 >> 5) - b + (b >> 4)
                elif filtro == 3: s += a * 2 + (-a * 13 >> 6) - b + (b * 3 >> 4)
                s = max(-32768, min(32767, s)); s = (s * 2 + 32768 & 65535) - 32768; b, a = a, s >> 1; out.append(s / 2.)
        p += 9
        if not h & 1:
            if len(out) > 200000: return np.array(out), None
            continue
        if not h & 2: return np.array(out), None
        if (a, b) in visto or len(out) > 384000: return np.array(out), visto.get((a, b), 0)
        visto[a, b] = len(out); p = laco
def fonte(R, M, musica, srcn, _c={}):
    """a amostra do diretorio: 32 em diante = da musica (ROM); abaixo = as que ficam sempre na memoria"""
    k = (musica if srcn >= 32 else -1, srcn)
    if k not in _c:
        if srcn >= 32:
            n = u16(R, 0x70E11 + 32 * musica + 2 * (srcn - 32)) - 1
            if n < 0: return None
            p = (R[0x70AEA + 3 * n] | R[0x70AEB + 3 * n] << 8 | (R[0x70AEC + 3 * n] - 0xC0) << 16) + 2; _c[k] = brr(R, p, p + u16(R, 0x70BA4 + 2 * n))
        else: p = u16(M, 0x1E00 + 4 * srcn); _c[k] = brr(M, p, u16(M, 0x1E02 + 4 * srcn))
    return _c[k]
@lru_cache(None)
def exponencial():
    e, r = 2047, [2047]
    while e > 0: e -= (e - 1 >> 8) + 1; r.append(e)
    return np.array(r)
def envelope(n, ev, kof):
    """0 a 2047 em cada amostra de uma nota: ev = [(amostra, ADSR1, ADSR2)]; kof = amostra em que solta. Ataque reto, queda e sustentacao exponenciais, como no chip"""
    E = np.zeros(n); X = exponencial(); e, fase, i = 0., 0, 0; marcas = [q for q, *_ in ev[1:] if q < min(n, kof)] + [min(n, kof)]; j = 0
    for m in marcas:
        a1, a2 = ev[j][1:]; j += 1
        while i < m:
            t = np.arange(1, m - i + 1)
            if not a1 & 128:          # GAIN (o jogo nao usa): volume direto
                E[i:m] = (a2 & 127) * 16; e = E[m - 1]; i = m; break
            if fase == 0:
                ar = (a1 & 15) * 2 + 1; v = e + (1024 * t if ar == 31 else 32 * (t // PERIODO[ar])); alvo = 0x7E0
            else:
                r = ((a1 >> 4 & 7) * 2 + 16) if fase == 1 else a2 & 31; k0 = int(np.searchsorted(-X, -e)); v = X[np.minimum(len(X) - 1, k0 + t // PERIODO[r])] if r else np.full(len(t), e); alvo = ((a2 >> 5) + 1) << 8
            if fase == 0: q = np.nonzero(v >= alvo)[0]
            elif fase == 1: q = np.nonzero(v <= alvo)[0]
            else: q = []
            k = int(q[0]) + 1 if len(q) else len(t); E[i:i + k] = np.minimum(v[:k], 2047); e = float(E[i + k - 1]); i += k
            if len(q): fase += 1
    if kof < n: t = np.arange(1, n - kof + 1); E[kof:] = np.maximum(0, e - 8 * t)
    return E
@lru_cache(None)
def ruido():
    x, r = 0x4000, np.empty(32767, np.int16)
    for i in range(32767): r[i] = (x << 1 & 0xFFFF) - (65536 if x & 0x4000 else 0); x = x >> 1 | ((x ^ x >> 1) & 1) << 14
    return r.astype(float)
def linhas(L, reg, n, v0=0):
    """valor do registrador em cada amostra"""
    y = np.full(n, float(v0)); ev = [(max(0, int(s * FS)), x) for s, r, x in L if r == reg]
    for k, (a, x) in enumerate(ev): y[a:ev[k + 1][0] if k + 1 < len(ev) else n] = x
    return y
def vozes(R, T, musica, segundos, quais=range(8)):
    """som de cada voz antes do volume: {voz: [n]}"""
    n = int(segundos * FS); L = T["log"]; Y = {}; pm = linhas(L, 0x2D, n).astype(int); nn = linhas(L, 0x3D, n).astype(int); flg = linhas(L, 0x6C, n).astype(int); NO = None
    por = [[] for _ in range(128)]
    for s, r, x in L: por[r].append((s, x))
    for v in range(8):
        if v not in quais and v + 1 not in quais: continue
        kon = [int(s * FS) for s, x in por[0x4C] if x >> v & 1]; kof = np.array([int(s * FS) for s, x in por[0x5C] if x >> v & 1] + [n * 2]); y = np.zeros(n)
        if not kon: continue
        P = linhas(L, v << 4 | 2, n) + 256 * (linhas(L, v << 4 | 3, n).astype(int) & 63)
        if v and v - 1 in Y: m = (pm >> v & 1) == 1; P = np.where(m, P * (1 + np.clip(Y[v - 1] / 32768, -1, .999)), P)
        ad = [(int(s * FS), r, x) for r in (5, 6) for s, x in por[v << 4 | r]]; ad.sort(); sr = [(int(s * FS), x) for s, x in por[v << 4 | 4]]
        for i, a in enumerate(kon):
            b = min(n, kon[i + 1] if i + 1 < len(kon) else n)
            if a >= b: continue
            k = [x for s, x in sr if s <= a + 64]; F = fonte(R, T["M"], musica, k[-1] if k else 0); a1 = a2 = 0; ev = []
            for s, r, x in ad:
                if r == 5: a1 = x
                else: a2 = x
                if s <= a + 64: ev = [(0, a1, a2)]
                elif s < b: ev.append((s - a, a1, a2))
            if F is None or not ev: continue
            x, laco = F; f = int(kof[np.searchsorted(kof, a + 1)]) - a; N = min(b - a, f + 260); pos = np.concatenate([[0], np.cumsum(P[a:a + N - 1] / 4096)]) if N > 1 else np.zeros(1); acaba = None
            if laco is None: q = np.nonzero(pos >= len(x) - 1)[0]; acaba = int(q[0]) if len(q) else None
            else: tam = len(x) - laco; pos = np.where(pos >= len(x), laco + (pos - laco) % tam, pos)
            j = pos.astype(int); g = pos - j; pega = lambda k: x[np.where(k >= len(x), (k - (len(x) - laco)) if laco is not None else len(x) - 1, k)]
            z = ((1 - g) ** 3 * pega(np.maximum(j - 1, 0)) + (4 - 6 * g ** 2 + 3 * g ** 3) * pega(j) + (1 + 3 * g + 3 * g ** 2 - 3 * g ** 3) * pega(j + 1) + g ** 3 * pega(j + 2)) / 3
            m = (nn[a:a + N] >> v & 1) == 1
            if m.any():
                if NO is None: per = np.array([0.] + [1. / p for p in PERIODO[1:]]); NO = ruido()[np.cumsum(per[flg & 31]).astype(np.int64) % 32767]
                z = np.where(m, NO[a:a + N], z)
            z = z * envelope(N, ev, f) / 2048
            if acaba is not None: z[acaba:] = 0
            y[a:a + N] = z
        Y[v] = y
    return {v: y for v, y in Y.items() if v in quais}
def som(R, T, musica, segundos, quais=range(8), eco=True, separa=False):
    """as vozes com volume e lado, somadas, mais o eco (linha de atraso de EDL x 16 ms, 8 tomadas do filtro, retorno)"""
    n = int(segundos * FS); L = T["log"]; Y = vozes(R, T, musica, segundos, quais); s8 = lambda x: np.where(x > 127, x - 256, x) / 128.; S = np.zeros((n, 2)); E = np.zeros((n, 2)); eon = linhas(L, 0x4D, n).astype(int)
    for v, y in Y.items():
        z = y[:, None] * np.stack([s8(linhas(L, v << 4 | k, n)) for k in (0, 1)], 1); S += z; E += z * (eon >> v & 1)[:, None]
    m = np.stack([s8(linhas(L, k, n)) for k in (0x0C, 0x1C)], 1); r = S * m
    if eco:
        ed = linhas(L, 0x7D, n).astype(int) & 15; ev = np.stack([s8(linhas(L, k, n)) for k in (0x2C, 0x3C)], 1); fb = s8(linhas(L, 0x0D, n)); fir = [s8(linhas(L, 15 + 16 * k, n)) for k in range(8)]; w = np.zeros((n + 16, 2)); d = int(np.bincount(ed[n // 2:]).argmax()) * 512
        if d:
            W = np.zeros((n + 8, 2))                      # W = o que foi escrito na linha de atraso
            for a in range(0, n, d):
                b = min(n, a + d); q = np.zeros((b - a, 2))
                for k in range(8):
                    i = np.arange(a, b) - d - (7 - k); ok = i >= 0; q[ok] += W[i[ok]] * fir[k][a:b][ok, None]
                W[a:b] = np.clip(E[a:b] + q * fb[a:b, None], -32768, 32767); r[a:b] += q * ev[a:b]
    return np.clip(r, -32768, 32767)
if __name__ == "__main__":
    import time, wave; from spc import toca; R = open(__import__('onde').ROM, "rb").read()
    for n in map(int, sys.argv[3:]):
        t = time.time(); g = float(sys.argv[2]); T = toca(R, musica=n, segundos=g); y = som(R, T, n, g); w = wave.open("%s/dsp_%02d.wav" % (sys.argv[1], n), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(32000); w.writeframes(y.astype(np.int16).tobytes()); w.close(); print(n, "%.1f s" % (time.time() - t))

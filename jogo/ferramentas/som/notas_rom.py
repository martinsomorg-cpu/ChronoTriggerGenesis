"""Le uma musica (ou efeito) pelo programa de som do SNES e devolve as notas prontas: quando comeca, quando solta, amostra, altura, volume de cada lado, envelope, eco e chiado, tudo exato e sem tabela a mao."""
import sys, math, numpy as np; sys.dont_write_bytecode = True
import amostra16, amostras as A; from spc import toca, volta, u16; from dsp import PERIODO
QUADRO = 1 / 59.9228; ZONA = lambda tom: int(tom) // 4 * 4 + 2; c8 = lambda v: v - 256 if v > 127 else v
class Nota: pass
def numero(R, musica, src):
    if src < 32: return 100 + src
    n = u16(R, 0x70E11 + 32 * musica + 2 * (src - 32)) - 1; return n if n >= 0 else None
def notas(R, T, musica, ate):
    """lista de Nota; tempos em segundos a partir da ordem de tocar"""
    L = T["log"]; reg = {}; vivo = [None] * 8; fora = []; est = {}; i = 0; E = eco_de(L)
    por = [[] for _ in range(128)]
    for s, r, x in L: por[r].append((s, x))
    vale = lambda r, s: next((x for a, x in reversed(por[r]) if a <= s), 0)
    import bisect; ts = [[a for a, _ in p] for p in por]
    def vale(r, s): k = bisect.bisect_right(ts[r], s); return por[r][k - 1][1] if k else 0
    for v in range(8):
        kon = [s for s, x in por[0x4C] if x >> v & 1]; kof = [s for s, x in por[0x5C] if x >> v & 1]
        for k, s in enumerate(kon):
            if s > ate: break
            prox = kon[k + 1] if k + 1 < len(kon) else 1e9; j = bisect.bisect_right(kof, s + 1e-4); f = min(prox, kof[j] if j < len(kof) else 1e9); l = s + .003; b = v << 4
            x = Nota(); x.v, x.t, x.fim = v, s, f; x.am = numero(R, musica, vale(b | 4, l)); x.a1, x.a2 = vale(b | 5, l), vale(b | 6, l); x.eco = vale(0x4D, l) >> v & 1; x.ruido = (vale(0x6C, l) & 31) if vale(0x3D, l) >> v & 1 else 0; x.pm = vale(0x2D, l) >> v & 1
            if x.am is None: continue
            def curva(*rr):
                m = sorted({l} | {a for r in rr for a in por[b | r][bisect.bisect_right(ts[b | r], l):bisect.bisect_right(ts[b | r], min(f + .02, prox - .002))] for a in a[:1]}); R_ = []
                for a in m:
                    y = tuple(vale(b | r, a + .0004) for r in rr)
                    if not R_ or R_[-1][1:] != y: R_.append((a - s if a > l else 0., *y))
                return R_
            x.P = [(a, (lo | (hi & 63) << 8)) for a, lo, hi in curva(2, 3)]; x.vol = [(a, abs(c8(e)) / 128., abs(c8(d)) / 128.) for a, e, d in curva(0, 1)]; x.ads = curva(5, 6)
            if not x.ruido and x.P[0][1] < 8: continue
            af, cic, h1 = A.dados(x.am); p0 = x.P[0][1]
            if len(x.P) > 1 and x.P[1][0] < .03: p0 = x.P[1][1]                 # a altura da nota as vezes chega um passo depois
            p0 = max(p0, 8); x.cic, x.h1, x.tom, x.hz = cic, h1, 12 * math.log2(p0) - af, 32000 * p0 / 4096 * cic
            y, laco = A.brr(x.am); x.dura = 1e9 if laco or x.ruido else len(y) / (32000 * p0 / 4096); x.fim = min(x.fim, s + x.dura); x.E = E(s)
            if max(max(e, d) for _, e, d in x.vol) * abs(x.E["mv"][0]) * A.forca(x.am) < 25: continue      # nao se ouve (abaixo de -50 dB do mais forte)
            if x.fim - x.t < .004: continue
            x.q, x.qf = round(x.t / QUADRO), round(x.fim / QUADRO); fora.append(x)
    return sorted(fora, key=lambda x: (x.t, x.v))
def eco_de(L):
    """registradores do eco no segundo s, no formato de eco_snes.ganho"""
    import bisect; R = {r: [(s, x) for s, q, x in L if q == r] for r in (0x2C, 0x3C, 0x0C, 0x1C, 0x0D, 0x7D, 0x6C, *range(15, 128, 16))}; memo = {}
    def E(s):
        s = s + .03; z = tuple((lambda k: R[r][k - 1][1] if k else 0)(bisect.bisect_right(R[r], (s, 999))) for r in R)
        if z not in memo:
            c = lambda v: c8(v) / 128.; memo[z] = dict(ev=(c(z[0]), c(z[1])), mv=(c(z[2]), c(z[3])), fb=c(z[4]), d=(z[5] & 15) * .016, liga=not z[6] & 32, fir=[c(q) for q in z[7:]])
        return memo[z]
    return E
# arranjos que o roteiro pede por outra ordem do motor: 83 = a 47 pelo segundo cabecalho (ordem 11); 84 = o final da 24, a partir do ponto em que o ramo da ordem 88 sai da volta; 85 = a 13 inteira com esse ramo (tem uma parte a mais e volta ao comeco)
EXTRAS = {83: (47, dict(ordem=0x11), 0.), 84: (24, dict(ramo=1), 43.16), 85: (13, dict(ramo=1), 0.)}
def carrega(R, n, maximo=170.):
    """(T, notas, inicio da volta, fim) da musica n. Quem nao volta no trecho: ver laco_aprox"""
    n, extra, t0 = EXTRAS.get(n, (n, {}, 0.)); T = toca(R, musica=n, segundos=200, **extra); v = volta(T); L = [s for s, r, x in T["log"] if r == 0x4C]; u = L[-1] if L else 0
    if v and v[1] - v[0] > .5: a, b = v[0], v[1]; tipo = "exata"
    elif v or 0 < u < 100:                                     # a musica acaba: fica no silencio
        X = notas(R, T, n, 1e9); f = max((min(x.fim, x.t + 12) for x in X), default=0) + 2.5; a, b = f - .5, f; tipo = "acaba"
    else: a, b = laco_aprox(T, maximo); tipo = "aprox"
    X = [x for x in notas(R, T, n, b + .05) if t0 <= x.t < b - .004]
    for x in X if t0 else (): x.t -= t0; x.fim -= t0; x.q, x.qf = round(x.t / QUADRO), round(x.fim / QUADRO)
    return T, X, a - t0, b - t0, tipo
def laco_aprox(T, maximo):
    """vozes que se repetem cada uma no seu passo: escolhe a volta em que o maior numero de notas cai no mesmo lugar"""
    K = [(s, v) for s, r, x in T["log"] if r == 0x4C for v in range(8) if x >> v & 1]
    if len(K) < 40: return 12., 72.
    W = np.zeros((8, int(200 / .02) + 1))
    for s, v in K: W[v, max(0, int(s / .02))] = 1
    J = np.ones(3); W = np.array([np.convolve(w, J, "same") > 0 for w in W], float); best = (-1, 0, 0); a = int(12 / .02)
    for p in range(int(40 / .02), int((maximo - 12) / .02)):
        m = min(int(25 / .02), W.shape[1] - a - p); x, y = W[:, a:a + m], W[:, a + p:a + p + m]; r = (x * y).sum() / max(1., np.maximum(x, y).sum())
        if r > best[0] + .003: best = (r, a * .02, (a + p) * .02)
    return best[1], best[2]
if __name__ == "__main__":
    from multiprocessing import Pool; R = open(__import__('onde').ROM, "rb").read(); import pickle
    P = sys.argv[1]; N = [int(a) for a in sys.argv[2:]] or range(1, 83)
    def um(n): T, X, a, b, t = carrega(R, n); return n, X, a, b, t
    import time; t0 = time.time()
    with Pool(8) as p: L = p.map(__import__("notas_rom").tudo, [(n, P) for n in N], 1)
    for l in L: print(l)
    print("%.0f s" % (time.time() - t0))
def tudo(a):
    n, P = a; import pickle, collections; R = open(__import__('onde').ROM, "rb").read(); T, X, i, f, t = carrega(R, n); pickle.dump((X, i, f, t), open("%s/notas_%02d.pkl" % (P, n), "wb"))
    ev = sorted([(x.q, 1) for x in X] + [(max(x.q + 1, min(x.qf, x.q + 900)), -1) for x in X], key=lambda e: (e[0], e[1])); c = m = 0; H = collections.Counter(); ant = 0
    for q, d in ev: H[c] += q - ant; ant = q; c += d
    tot = max(1, sum(H.values())); return "%d %s %.1f a %.1f s; %d notas; amostras %s; chiado %d; modulada %d; vozes juntas: %s" % (n, t, i, f, len(X), sorted({x.am for x in X if not x.ruido}), sum(x.ruido > 0 for x in X), sum(x.pm for x in X), " ".join("%d:%d%%" % (k, 100 * H[k] / tot) for k in sorted(H) if H[k] * 50 > tot))

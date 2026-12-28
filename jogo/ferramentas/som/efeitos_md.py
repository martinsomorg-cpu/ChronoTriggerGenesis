"""Os efeitos sonoros no Mega Drive pela regra, sem numero posto a mao: python efeitos_md.py PASTA [n...]
Fonte: o som exato do chip do SNES (efeito_exato.py). De cada efeito fazem-se versoes (gravado com 3 cortes, com e sem o ruido do chip; ondas quadradas para apito) e fica a mais perto do SNES,
pela mesma medida da auditoria (comparar_efeitos.py: 40 faixas, de 10 em 10 ms, em dB). Efeito sem fim: comeco e laco, achados pela propria repeticao do som.
Sai PASTA/efeitos.pkl {n: dict(b=bytes, a=blocos ate o laco, chip=linhas ou None, dist=, vol=, modo=)} e PASTA/efeitos.txt"""
import sys, os, math, json, pickle, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from efeito_exato import efeito, chiado
import efeitos as EF; from amostras import TAXA, reduz as _reduz
from musica import BASE, CHEIO, QUADRADA, QUADRO
E8 = EF.NIVEL; FB = 53267 / 1.; FAIXAS = np.geomspace(100, 13000, 41); ALTAS = FAIXAS[:-1] > 6000; _j = {}
def desenho(x, f, n, passo=.01):
    W = int(.03 * f); N = 4096; k = (f, W)
    if k not in _j: q = np.fft.rfftfreq(N, 1 / f); _j[k] = np.array([(q >= a) & (q < b) for a, b in zip(FAIXAS, FAIXAS[1:])], np.float32).T, np.hanning(W).astype(np.float32)
    M, w = _j[k]; x = np.append(x, np.zeros(W)).astype(np.float32); i = (np.arange(n) * passo * f).astype(int); i = i[i < len(x) - W]; Y = np.stack([x[a:a + W] for a in i]) * w; R = np.zeros((n, 40)); 
    for c in range(0, len(i), 200): R[c:c + 200] = (abs(np.fft.rfft(Y[c:c + 200], N)) ** 2 / w.sum() ** 2) @ M
    return R
def distancia(A, c, passo=.01):
    z = A.max() * 1e-5; d = lambda X: 10 * np.log10(X + z); B = desenho(c, FB, len(A), passo); B = B * A.sum() / max(B.sum(), 1); a, b = d(A), d(B); w = np.maximum(a, b) - 10 * np.log10(z); return float((abs(a - b) * w).sum() / w.sum()), float((np.maximum(b - a, 0) * w)[:, ALTAS].sum() / w.sum())     # a segunda conta so o agudo a mais: o espelho do som gravado, que se ouve como lata
def aparelho(x):                                                   # metade do filtro do aparelho (1a ordem, 3390 Hz): nem estridente no emulador, que nao tem o filtro, nem abafado no aparelho
    n = 1 << int(np.ceil(np.log2(len(x) + 2000))); F = np.fft.rfft(x, n); return np.fft.irfft(F / np.sqrt(1 + 1j * np.fft.rfftfreq(n, 1 / FB) / 3390), n)[:len(x)]
def tom(x, f):
    """quanto cada faixa acima de 4 kHz e apito (pico acima do que esta em volta, em dB) e quanto ela soa, a cada 10 ms"""
    n, h = int(.032 * f), int(.010 * f); x = np.concatenate([np.zeros(n // 2), np.asarray(x, float), np.zeros(n)]); P = (abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x, n)[::h] * np.hanning(n), axis=1)) / n) ** 2; q = np.fft.rfftfreq(n, 1 / f); E = []; T = []
    for a, b in zip(FT[:-1], FT[1:]): r = P[:, (q >= a) & (q < b)] + 1e-4; E.append(10 * np.log10(r.sum(1) + 1)); T.append(10 * np.log10(r.max(1) / np.exp(np.log(r).mean(1))))
    return np.array(E).T, np.array(T).T
FT = 100 * 2 ** (np.arange(16, 21) / 3)
def falso(alvo, o, topo):
    """apito que so existe no nosso: no SNES aquela faixa e chiado. O ouvido estranha isso muito mais do que a falta de um pouco de agudo"""
    T0 = alvo[1]; E1, T1 = tom(o, FB); n = min(len(T0), len(T1)); T0, E1, T1 = T0[:n], E1[:n], T1[:n]; perto = np.maximum.reduce([T0[np.clip(np.arange(n) + d, 0, n - 1)] for d in range(-4, 5)])
    return float((np.maximum(E1 - (topo - 40), 0) * np.maximum(T1 - np.maximum(perto, 8) - 3, 0)).sum() / n / 10)
def topo_(x, f): X = np.asarray(x, float); W = int(.032 * f); P = (abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(np.append(X, np.zeros(W)), W)[::int(.01 * f)] * np.hanning(W), axis=1)) / W) ** 2; q = np.fft.rfftfreq(W, 1 / f); return max(float(10 * np.log10(P[:, (q >= a) & (q < a * 2 ** (1 / 3) + 1)].sum(1).max() + 1)) for a in 100 * 2 ** (np.arange(0, 20) / 3))
FALSO = float(os.environ.get("FALSO", ".06"))
def bipe(alvo, topo, chip, dur):
    """o castigo: quanto as ondas quadradas do chip apitam onde o SNES so tem chiado (o ataque do Crono dava 14, o aviso da vez, que e apito mesmo, 0,7)"""
    if not chip or all(l[0] >> 12 == l[1] >> 12 == l[2] >> 12 == 15 or l[3] & 15 < 15 and not l[3] == 0xFF and (l[2] >> 12 == 15 and l[2] & 1023) for l in chip): return 0.
    return FALSO * falso(alvo, aparelho(toca_chip(chip, dur)), topo)
def toca_pcm(b, dur, meia=False):
    y = np.frombuffer(b, np.int8).astype(float)
    if meia: y = np.stack([(y + np.append(0., y[:-1])) / 2, y], 1).reshape(-1)
    x = np.repeat(y, 4) / E8; return np.pad(x, (0, max(0, int(dur * FB) - len(x))))[:int(dur * FB)]
RU = None
def toca_chip(linhas, dur):
    """ondas quadradas e ruido do chip, em unidades do SNES"""
    global RU
    n = int(dur * FB); s = np.zeros(n); p = QUADRO * FB; pico = CHEIO * QUADRADA * 10 ** (BASE * .75 / 20) / 2 * math.pi / 4; fase = [0.] * 3
    if RU is None: RU = np.random.default_rng(1).choice([-1., 1.], 1 << 20)
    for k, l in enumerate(linhas):
        i, j = int(k * p), min(n, int((k + 1) * p))
        if i >= n: break
        t = np.arange(1, j - i + 1)
        for c in range(3):
            v, per = l[c] >> 12, l[c] & 4095
            if v < 15 and per: f = fase[c] + t * (3579545 / 32 / per / FB); s[i:j] += pico * 10 ** (-v / 10) * np.sign((f % 1) - .5); fase[c] = float(f[-1] % 1)
        v = l[3] & 15
        if v < 15:
            per = l[2] & 1023 if l[2] >> 12 == 15 else 0; ps = min(FB, 3579545 / 32 / per) if per else FB; s[i:j] += pico * 10 ** (-v / 10) * RU[(np.arange(i, j) * (ps / FB)).astype(int)]      # o passo do chiado vem do canal quadrado 2, mudo
    return s
from amostras import PERIODO; _gr = {}
def chip_chiado(yn, yt, rel, f, dur):
    """o chiado do SNES no canal de chiado do chip, no mesmo passo, e o resto em ate 2 ondas quadradas"""
    p = QUADRO * f; L = []; T = EF.tons(yt, f) if (yt ** 2).sum() > .03 * (yn ** 2).sum() else []; q2 = np.concatenate([[0.], np.cumsum(yn ** 2)])
    for k in range(int(dur / QUADRO) + 1):
        a, b = min(len(yn), int(k * p)), min(len(yn), int((k + 1) * p)); N = math.sqrt(max(0., q2[b] - q2[a]) / max(1, b - a)); c = int(rel[min(k, len(rel) - 1)]); per = max(1, min(1023, round(3579545 / 32 / (32000 / PERIODO[c])))) if c else 1
        if per not in _gr: z = toca_chip([(0xF000, 0xF000, 0xF000 | per, 0xF0)] * 30, .5); _gr[per] = float(aparelho(z).std())
        v = max(0, min(15, round(10 * math.log10(_gr[per] / max(N, .5))))); l = [v_ << 12 | min(1023, pe) for pe, v_ in T[k][:2]] if k < len(T) else [0xF000, 0xF000]; L.append((*l, 0xF000 | per, 0xF0 | v))
    return L
def apitos_agudos(x, f, firme=False):
    """o que o som gravado nao alcanca (acima de 6,5 kHz) e e apito: ate 3 ondas quadradas por quadro; ali os harmonicos delas passam de 19 kHz e nao se ouvem"""
    cheio = CHEIO * QUADRADA * 10 ** (BASE * .75 / 20); W = int(.032 * f); w = np.hanning(W); q = np.fft.rfftfreq(8 * W, 1 / f); p = QUADRO * f; r = []; y = np.pad(x, (W, 2 * W))
    for k in range(int(len(x) / p) + 1):
        i = int((k + .5) * p + W / 2); P = abs(np.fft.rfft(y[i:i + W] * w, 8 * W)) * 2 / w.sum(); topo = P.max(); P0 = P.copy(); P[(q < 6600) | (q > 12500)] = 0; l = []
        for _ in range(3):
            j = int(P.argmax()); a = P[j]
            if a < 25 or a < topo * .02: break
            if not firme or a > 4 * np.median(P0[abs(q - q[j]) < 900]): l.append((q[j], EF.volume(2 * a * float(EF.realce(q[j])), cheio) << 12 | round(3579545 / 32 / q[j])))
            P[abs(q - q[j]) < 150] = 0
        r.append(l)
    # firme: pico de chiado nao e apito; apito sai bem acima do que esta em volta e segue no mesmo lugar no quadro vizinho. As duas versoes concorrem, e falso() castiga o bipe que o SNES nao tem
    fica = [[v for f0, v in l if any(abs(f1 / f0 - 1) < .03 for o in (r[max(0, k - 1):k] + r[k + 1:k + 2]) for f1, _ in o)] for k, l in enumerate(r)] if firme else [[v for _, v in l] for l in r]
    return [(*l, *[0xF000] * (3 - len(l)), 0xFF) for l in fica]
def misto(x, f, limpo, n_tom=2):
    """o agudo que o som gravado nao alcanca, quadro a quadro: ate 2 ondas quadradas onde o SNES tem tom e o chiado so com a parte que e chiado mesmo (a mediana do espectro: um som metalico, com muitos tons, tem a mediana baixa).
    O chiado sozinho, com a energia toda, cobria o tinido da espada do Crono e enchia de sopro as pausas de dentro do golpe"""
    cheio = CHEIO * QUADRADA * 10 ** (BASE * .75 / 20); W = int(.024 * f); w = np.hanning(W); N = 8 * W; q = np.fft.rfftfreq(N, 1 / f); p = QUADRO * f; y = np.pad(x, (W, 2 * W)); r = []; faixa = (q > 6500) & (q < 12000); topo = math.sqrt((x ** 2).max())
    F = np.fft.rfft(x); Q = np.fft.rfftfreq(len(x), 1 / f); z = np.fft.irfft(np.where((Q > 6500) & (Q < 12000), F, 0), len(x))
    for k in range(int(len(x) / p) + 1):
        i = int((k + .5) * p + W / 2); P = abs(np.fft.rfft(y[i:i + W] * w, N)) * 2 / w.sum(); P0 = P ** 2; P[(q < 6200) | (q > 12500)] = 0; l = []
        for _ in range(n_tom):
            j = int(P.argmax()); a = P[j]
            if a < 25 or a < limpo * math.sqrt(np.median(P0[abs(q - q[j]) < 900])): break
            l.append((q[j], a)); P[abs(q - q[j]) < 150] = 0
        e = z[int(k * p):int((k + 1) * p)]; s = float(e.std()) if len(e) > 60 else 0.; s *= math.sqrt(min(1., float(np.median(P0[faixa])) / (.693 * float(P0[faixa].mean()) + 1e-9)))
        c = [EF.volume(2 * a * float(EF.realce(h)), cheio) << 12 | round(3579545 / 32 / h) for h, a in l]; c = [v for v in c if v >> 12 < 15]; r.append((*c, *[0xF000] * (3 - len(c)), 0xF0 | (EF.volume(2 * s, EF.RUIDO * 1000) if s > .004 * topo else 15)))
    return r
def pcm(x, corte, larg, rmax, forca=1.):
    y = _reduz(np.append(x, np.zeros(64)), corte, larg, rmax) * E8 * forca; b = np.round(EF.segura(y)).astype(np.int8); return b
def pcm_meia(x, forca=1.):
    y = _reduz(np.append(x, np.zeros(64)), 3000, 450, 2800) * E8 * forca; return np.round(EF.segura(y[::2])).astype(np.int8)
def fixa(n, L):
    """escolhas.json pode dizer em que ponto um som sem fim volta (LACOS: {numero: [comeco, laco]})"""
    p = json.loads(os.environ.get("LACOS", "{}")).get(str(n)); return p and ([m for m in L if abs(m[1] - p[0]) < .01 and abs(m[2] - p[1]) < .02] or [(1., *p)]) or L
def acha_lacos(x, f=32000):
    """candidatos (semelhanca, comeco, laco) em segundos: onde a onda mais se repete depois de cada comeco"""
    r = 8000; y = x[:len(x) // 4 * 4].reshape(-1, 4).mean(1); S = []
    for W in (int(.5 * r), int(1.5 * r)):
        for a in (.12, .3, .6, 1., 1.6, 2.4, 3.4, 4.4):
            z = y[int(a * r):]
            if len(z) < W * 2: break
            u = z[:W]; N = 1 << int(np.ceil(np.log2(2 * len(z)))); c = np.fft.irfft(np.fft.rfft(z, N) * np.conj(np.fft.rfft(u, N)), N)[:len(z) - W + 1]; q = np.concatenate([[0], np.cumsum(z ** 2)]); s = c / np.sqrt((q[W:W + len(c)] - q[:len(c)]) * (u ** 2).sum() + 1e-9)
            for l0, l1 in ((.15, .5), (.5, 1.1), (1.1, 2.2), (2.2, 3.5)):
                i0, i1 = int(l0 * r), min(len(s), int(l1 * r))
                if i1 > i0: k = i0 + int(s[i0:i1].argmax()); S.append((float(s[k]), a, k / r))
    return sorted(S, key=lambda v: -v[0] + .15 * PRECO * 13 * (v[1] + v[2]) + ZUM(1000 if len(x) > 9 * f else 0, v) * .1)[:18]      # os que mais repetem, com desconto para os curtos
def batida(x, f=32000):
    """de quanto em quanto tempo o volume do som bate (segundos), ou None: quem bate no SNES tem de bater no mesmo passo aqui, entao a volta tem de caber um numero inteiro de batidas"""
    q = f // 200; n = len(x) // q; e = np.sqrt((x[:n * q].reshape(n, q) ** 2).mean(1) + 1e-3); l = 20 * np.log10(e / e.max() + 1e-3)[60:]
    if len(l) < 500: return None
    l = l - np.convolve(np.pad(l, 120, "edge"), np.ones(241) / 241, "valid"); c = np.correlate(l, l, "full")[len(l) - 1:]; c = c / (c[0] + 1e-9)
    if l.std() < 1.5: return None
    k = next((k for k in range(24, 300) if c[k] > .5 and c[k] == c[max(0, k - 6):k + 7].max() and c[k] > .93 * c[24:300].max()), None)
    if k is None: return None
    P = float(k)
    for m in (2, 3, 4, 6, 8):
        i = int(round(P * m)); j = c[i - 3:i + 4]
        if len(j) == 7 and j.max() > .3: P = (i - 3 + int(j.argmax())) / m
    return P / 200
CAUDA = 10 ** (-float(os.environ.get("CAUDA_DB", "26")) / 20); PRECO = float(os.environ.get("PRECO_EF", ".1"))      # corte do fim, e quantos dB de distancia vale 1 KB
def loudness(c, x):
    e = lambda v: np.sqrt((v ** 2).mean()); return 20 * math.log10(max(e(c), 1e-3) / e(x))
def ouve_laco(b, I, dur, meia=False): r = b[I:]; return toca_pcm(np.concatenate([b[:I]] + [r] * (int(dur * TAXA / len(r)) + 1)).tobytes(), dur, meia)
def ZUM(n, m): curto = 1.6 if n >= 1000 else .8; return 0. if m[0] > .97 else max(0., curto - m[2]) / curto * 8 * min(1., (1 - m[0]) * 3)
LISTA = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "musica_do_efeito.json")))      # efeito que usa instrumento da musica (lista_ef.py)
def um(n):
    try:
        if n >= 1000:                      # musica de ambiente (vento, zumbido): o som inteiro, como um efeito sem fim
            from spc import toca; from dsp import som; from efeito_exato import R; y = som(R, toca(R, musica=n - 1000, segundos=16.4), n - 1000, 16.4)
        else: y, usa, non = efeito(n, 8.2, lista=LISTA.get(str(n), 6))
        x = y.mean(1); e = np.sqrt(np.convolve(x ** 2, np.ones(640) / 640, "same")); k = np.nonzero(e > max(6, e.max() * CAUDA))[0]
        if not len(k): return n, None
        fim = min(len(x), int(k[-1]) + 320); x = x[:fim].copy(); f = 32000; r_ = min(fim // 3, 1920); x[-r_:] *= np.linspace(1, 0, r_) ** 2; semfim = fim / f > (15.9 if n >= 1000 else 7.9); dur = fim / f; A = desenho(x, f, int(dur / .01)); V = []; a = 0; nota = ""; m = None
        def emenda(b, m, meia=False):       # comeco e volta em pedacos de 64 amostras do motor
            tx, g = (TAXA / 2, 32) if meia else (TAXA, 64); r, at, lt = m; I, L = max(g, round(at * tx / g) * g), max(g, round(lt * tx / g) * g); C = min(L // 4, I, int(.1 * tx)); y = b.astype(float); v = y[I:I + L].copy(); t = np.linspace(0, 1, C); p = 2 if r > .5 else 1
            v[L - C:] = v[L - C:] * np.cos(t * np.pi / 2) ** p + y[I - C:I] * np.sin(t * np.pi / 2) ** p; return np.round(np.concatenate([y[:I], np.clip(v, -127, 127)])).astype(np.int8), I
        if semfim:
            b0 = pcm(x, 6500, 700, 6000); mel = None; A3 = A[::3]
            bt = batida(x); Cs = acha_lacos(x)
            if bt: Cs = [(r, i, max(1, round(l / bt)) * bt) for r, i, l in Cs if l > bt * .7] + [(.5, i, k * bt) for i in (.12, .3) for k in range(1, 9) if .15 <= k * bt <= 2.4]; nota = " bate %.3f s" % bt
            for m in fixa(n, Cs):
                b, a = emenda(b0, m); d = distancia(A3, aparelho(ouve_laco(b, a, dur)), .03); c = sum(d) + PRECO * len(b) / 1024 + ZUM(n, m)
                if mel is None or c < mel[0]: mel = (c, m)
            m = mel[1]; nota += " laco %.2f+%.2f s (%.2f)" % (m[1], m[2], m[0])
        ruido = [(0xF000, 0xF000, 0xF000, 0xF0 | v) for v in EF.agudo(x, f)]
        mistos = [m_ for m_ in (misto(x, f, 3.), misto(x, f, 6.)) if any(l[0] >> 12 < 15 or l[3] & 15 < 15 for l in m_)] if not semfim else []
        apitos = [a_ for a_ in (apitos_agudos(x, f), apitos_agudos(x, f, True)) if any(l[0] >> 12 < 15 for l in a_)]; alvo, topo = tom(x, f), topo_(x, f); _f = {}
        for nome, corte in (("gravado 5,0", (5000, 800, 4500)), ("gravado 5,8", (5800, 700, 5300)), ("gravado 6,5", (6500, 700, 6000))):
            b = pcm(x, *corte); b, a = emenda(b, m) if semfim else (b, 0); s = ouve_laco(b, a, dur) if semfim else toca_pcm(b.tobytes(), dur); V.append((distancia(A, aparelho(s)), nome, b, None, s))
            for apito in apitos if not semfim else []: s2 = s + toca_chip(apito, dur); V.append((distancia(A, aparelho(s2)), nome + " + apitos", b, apito, s2))
            for m_ in mistos: s2 = s + toca_chip(m_, dur); V.append((distancia(A, aparelho(s2)), nome + " + misto", b, m_, s2))
            if not semfim and any(l[3] & 15 < 15 for l in ruido): s2 = s + toca_chip(ruido, dur); V.append((distancia(A, aparelho(s2)), nome + " + ruido", b, ruido, s2))
        if 1:
            b = pcm_meia(x); b, a2 = emenda(b, m, True) if semfim else (b, 0); s = ouve_laco(b, a2, dur, True) if semfim else toca_pcm(b.tobytes(), dur, True); V.append((distancia(A, aparelho(s)), "meia", b, None, s))
            for apito in apitos: s2 = s + toca_chip(apito, dur); V.append((distancia(A, aparelho(s2)), "meia + apitos", b, apito, s2))
            for m_ in mistos: s2 = s + toca_chip(m_, dur); V.append((distancia(A, aparelho(s2)), "meia + misto", b, m_, s2))
        ch = chiado(n) if n < 1000 else None
        if ch:
            L = chip_chiado(ch[0][:fim], ch[1][:fim], ch[2], f, dur); s = toca_chip(L, dur); V.append((distancia(A, aparelho(s)), "chiado do chip", np.zeros(0, np.int8), L, s))
            if (ch[1] ** 2).sum() > .1 * (ch[0] ** 2).sum() and not semfim: L = [(0xF000, 0xF000, *l[2:]) for l in L]; b = pcm(ch[1][:fim], 6500, 700, 6000); s = toca_pcm(b.tobytes(), dur) + toca_chip(L, dur); V.append((distancia(A, aparelho(s)), "gravado 6,5 + chiado do chip", b, L, s))
        if not semfim and dur < 3:
            L = [tuple(v << 12 | min(1023, per) for per, v in l) + (0xFF,) for l in EF.tons(x, f)]; s = toca_chip(L, dur); V.append((distancia(A, aparelho(s)), "quadradas", np.zeros(0, np.int8), L, s))
        # som mais forte do que o teto do chip: empurra contra o limite de volume enquanto o desenho aguentar
        def falso_(v):
            if id(v[3]) not in _f: _f[id(v[3])] = bipe(alvo, topo, v[3], dur)
            return _f[id(v[3])]
        nota_ = lambda v: v[0][0] + v[0][1] + falso_(v) + (.3 if v[1] == "quadradas" else .4 if "apitos" in v[1] else 0) + 1. * max(0, abs(loudness(aparelho(v[4]), x)) - 1) + PRECO * len(v[2]) / 1024
        # dois finalistas gravados (inteiro e meia velocidade) e o melhor sem gravacao; quem escolhe e a segunda parte, ja com o som no formato do cartucho
        F = []
        for meia, tino in ((False, False), (False, True), (True, False), (True, True)):      # tino: com o agudo misturado, tom e chiado (misto)
            W = [v for v in V if len(v[2]) and ("meia" in v[1]) == meia and ("misto" in v[1]) == tino]
            if not W: continue
            m0 = min(W, key=nota_)
            if "chiado" not in m0[1] and loudness(aparelho(m0[4]), x) < -1:
                corte = None if meia else {"5,0": (5000, 800, 4500), "5,8": (5800, 700, 5300), "6,5": (6500, 700, 6000)}[m0[1].split()[1]]
                for g in (1.4, 2., 2.8, 4.):
                    b = pcm_meia(x, g) if meia else pcm(x, *corte, g); b, i_ = emenda(b, m, meia) if semfim else (b, 0); s = ouve_laco(b, i_, dur, meia) if semfim else toca_pcm(b.tobytes(), dur, meia); s = s + (toca_chip(m0[3], dur) if m0[3] else 0); W.append((distancia(A, aparelho(s)), m0[1] + " x%.1f" % g, b, m0[3], s))
            k0 = min(map(nota_, W)); v = next(v for v in W if nota_(v) <= k0 + .1); F.append(dict(modo=v[1] + nota, b=v[2], a=(emenda(np.zeros(len(x)), m, meia)[1] if semfim else 0), chip=v[3], meia=meia))
        if not semfim and dur <= 1: F += [dict(g, cru=True, modo="inteiro, " + g["modo"]) for g in F if not g["meia"]]      # o formato de meio tamanho chia nos bipes (17 dB abaixo do som, contra 36 nos outros): som curto pode ir inteiro, 8 bits
        W = [v for v in V if not len(v[2])]
        if W: v = min(W, key=nota_); F.append(dict(modo=v[1], b=v[2], a=0, chip=v[3], meia=False))
        return n, dict(F=F, A=A, x=float(x.std()), alto=x, dur=dur, pico=float(abs(x).max()), semfim=semfim)
    except Exception as ex:
        import traceback; return n, traceback.format_exc()[-300:]
def escolhe(P, preco=None):
    D = pickle.load(open(P + "/finalistas.pkl", "rb")); ES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "escolhas.json"), encoding="utf8"))["efeitos"]; DM = set(ES["do_motor"]) | {n + 256 for n in ES["do_motor_na_luta"]};      # os que se ouvem toda hora (menus e golpes comuns da luta) pagam menos pelo lugar
    melhor = lambda p: {n: min(d["F"], key=lambda f: f["nota"] + p * (.15 if n in DM else 1) * f["kb"]) for n, d in D.items() if d["F"]}
    for p in (.1, .2, .3, .5, .7, 1.): E = melhor(p); print("preco %.2f: %5.0f KB, distancia media %.2f, acima de 8: %d, acima de 11: %d, inteiros %d meia %d so chip %d" % (p, sum(f["kb"] for f in E.values()), np.mean([f["dist"] for f in E.values()]), sum(f["dist"] > 8 for f in E.values()), sum(f["dist"] > 11 for f in E.values()), sum(bool(f["kb"]) and not f["meia"] for f in E.values()), sum(f["meia"] for f in E.values()), sum(not f["kb"] for f in E.values())))
    E = melhor(PRECO if preco is None else preco); LV = pickle.load(open(P + "/livro.pkl", "rb")); pickle.dump(dict(livro=LV, ef={n: dict(f, dur=D[n]["dur"], pico=D[n]["pico"]) for n, f in E.items()}), open(P + "/efeitos.pkl", "wb")); T = open(P + "/efeitos.txt", "w", encoding="utf-8")
    for n in sorted(E): d = E[n]; T.write("%3d dist %.1f lata %.1f vol %.2f dur %.2f KB %.1f %s | %s\n" % (n, d["dist"], d["lata"], d["vol"], D[n]["dur"], d["kb"], d["modo"], [(f["modo"][:14], round(f["dist"], 1), f["kb"]) for f in D[n]["F"]]))
def partes(f): b, a = f["b"], f["a"]; return [b[:a], b[a:]] if a else [b]
def par(b): return b[:len(b) // 2 * 2]
TERCOS = 100 * 2 ** (np.arange(0, 21) / 3)
def carater(x, r):                                                  # a cada 10 ms, em faixas de 1/3 de oitava: a forca (dB) e quanto a faixa e tom ou chiado (pico contra a media)
    n = int(.032 * r); h = int(.010 * r); x = np.concatenate([np.zeros(n // 2), np.asarray(x, float), np.zeros(n)]); J = np.lib.stride_tricks.sliding_window_view(x, n)[::h] * np.hanning(n); P = (np.abs(np.fft.rfft(J, axis=1)) / n) ** 2; q = np.fft.rfftfreq(n, 1 / r); E, T = [], []
    for a, b in zip(TERCOS[:-1], TERCOS[1:]): p = P[:, (q >= a) & (q < max(b, a + 3 * r / n))] + 1e-4; E.append(10 * np.log10(p.sum(1) + 1)); T.append(10 * np.log10(p.max(1) / np.exp(np.log(p).mean(1))))
    return np.array(E).T, np.array(T).T
def ouvido(x, o):
    """Quanto o som o (no nosso ritmo, FB) difere do SNES (x, 32 kHz): forca de cada faixa a cada 10 ms + metade da diferenca entre tom e chiado"""
    (E0, T0), (E1, T1) = carater(x, 32000), carater(o, FB); n = min(len(E0), len(E1)); E0, T0, E1, T1 = (v[:n] for v in (E0, T0, E1, T1)); piso = E0.max() - 45; e0, e1 = np.maximum(E0, piso), np.maximum(E1, piso); alto = e0 > piso + 15
    e1 = np.maximum(e1 + np.clip(np.median((e0 - e1)[alto]) if alto.any() else 0, -6, 6), piso); w = np.maximum(e0, e1) - piso; w = w / (w.sum() + 1e-9); r = []
    for d in range(-2, 4): k = np.clip(np.arange(n) + d, 0, n - 1); a = float((w * abs(e0 - e1[k])).sum()); r.append((a, a + .5 * float((w * np.minimum(abs(T0 - T1[k]), 25)).sum())))
    return min(r)[1]
def mede(a):
    """nota de um finalista ja no formato do cartucho"""
    A, x, dur, f, Y = a; meia = f["meia"]
    if Y:
        y = [z[1::2] if meia else z for z in Y]; b = np.concatenate(y); s = ouve_laco(b, len(y[0]), dur, meia) if len(y) > 1 else toca_pcm(b.tobytes(), dur, meia)
    else: s = 0
    if f["chip"]: s = s + toca_chip(f["chip"], dur)
    o = aparelho(s); d = distancia(A, o); lo = loudness(o, x); velha = d[0] + d[1] + (bipe(tom(x, 32000), topo_(x, 32000), f["chip"], dur) if f["chip"] else 0) + (.3 if f["modo"] == "quadradas" else .4 if "apitos" in f["modo"] else 0) + max(0, abs(lo) - 1); return d, float(o.std() / x.std()), .5 * velha + .5 * ouvido(x[:128000], o[:int(4 * FB)])      # as duas reguas, meio a meio
if __name__ == "__main__":
    from multiprocessing import Pool; import meio as ME; P = sys.argv[1]; os.makedirs(P, exist_ok=True); t0 = time.time(); N = [int(a) for a in sys.argv[2:]]
    if not N: U, luta = pickle.load(open(P + "/../usados.pkl", "rb")); N = sorted({n for n in U if n != 255} | {0, 1, 2, 64, 8, 135, 186, 10, 140, 142, 153, 154} | {n + 256 for n in luta | {16, 66, 71, 79, 149} if n not in (0, 4, 5, 6, 8, 9, 255)})
    with Pool(8) as p:
        L = p.map(um, N, 1); erros = [(n, d) for n, d in L if isinstance(d, str)]; D = {n: d for n, d in L if isinstance(d, dict)}; print("versoes prontas %.0f s; erros %s; vazios %s" % (time.time() - t0, erros[:3], [n for n, d in L if d is None]), flush=True)
        Q = [(n, i, k) for n in D for i, f in enumerate(D[n]["F"]) if len(f["b"]) and not f.get("cru") for k in range(len(partes(f)))]; som_ = lambda q: par(partes(D[q[0]]["F"][q[1]])[q[2]]); passo = [2 if D[n]["F"][i]["meia"] else 1 for n, i, k in Q]; sons = [som_(q) for q in Q]
        if os.path.exists(P + "/livro.pkl"): LV = pickle.load(open(P + "/livro.pkl", "rb"))
        else:
            am = list(range(0, len(Q), 5)); DG = ME.treina16([sons[i] for i in am], [passo[i] for i in am]); c = [sons[i][:4000] for i in am]; pc = [passo[i] for i in am]
            for v in range(4): DG = ME.refina16(c, ME.todos(p, c, ME.livro(DG), 1, pc), DG, pc)
            print("degraus", DG.tolist()); LV = ME.livro(DG); pickle.dump(LV, open(P + "/livro.pkl", "wb"))
        print("livro %.0f s" % (time.time() - t0), flush=True); S = ME.todos(p, sons, LV, passos=passo); print("codificou %.0f s" % (time.time() - t0), flush=True); S = [ME.fecha(s_, x_, LV, q_) for s_, x_, q_ in zip(S, sons, passo)]; print('nao fecham em zero:', sum(z != 0 for _, z in S)); C = dict(zip(Q, [s_ for s_, _ in S]))
        for (n, i, k), s in C.items(): D[n]["F"][i].setdefault("s", {})[k] = s
        for n in D:
            for f in D[n]["F"]:
                if f.get("cru"): f["s"] = {0: par(f["b"]).tobytes()}
        T_ = [(n, i) for n in D for i in range(len(D[n]["F"]))]; R = p.map(mede, [(D[n]["A"], D[n]["alto"], D[n]["dur"], D[n]["F"][i], [np.frombuffer(D[n]["F"][i]["s"][k], np.int8) if D[n]["F"][i].get("cru") else ME.decodifica(D[n]["F"][i]["s"][k], LV, 2 if D[n]["F"][i]["meia"] else 1) for k in sorted(D[n]["F"][i].get("s", {}))]) for n, i in T_], 4)
    for (n, i), (d, vol, nt) in zip(T_, R): f = D[n]["F"][i]; f.update(dist=d[0], lata=d[1], vol=vol, nota=nt, kb=sum((len(s) + 255) // 256 for s in f.get("s", {}).values()) / 4)
    for n in D: D[n].pop("A"); D[n].pop("alto")
    pickle.dump(D, open(P + "/finalistas.pkl", "wb")); print("medidos %.0f s" % (time.time() - t0)); escolhe(P)

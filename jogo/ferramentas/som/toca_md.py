"""Qualquer musica da ROM no chip de som do Mega Drive, sem tabela a mao: as notas exatas vem de notas_rom.py, os canais sao repartidos por conta, o timbre e o achado por timbre_auto.py e as batidas vao para o banco unico de sons.
python toca_md.py PASTA NOTAS(.pkl) n...   ->  PASTA/mNN/{m.bin partitura, b.bin sons, t.bin tabela}, e o tamanho do banco de todas juntas"""
import sys, os, math, json, struct, pickle, subprocess, collections; sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, AQUI + "/..", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np, amostra16, amostras as A, timbre_auto as TA, eco_snes; from notas_rom import QUADRO, ZONA, PERIODO, Nota; from dsp import envelope
from timbres import ATAQUE; from empacota import empacota
MEIO = float(os.environ.get("MEIO", "0")); TROCA = float(os.environ.get("TROCA", ".8")); ECO_REP = int(os.environ.get("ECO_REP", "0")); SO_AMBIENTE = eval(os.environ.get("SO_AMBIENTE", "(25, 26, 33, 34, 53, 55, 65, 67)")); SECA = float(os.environ.get("SECA", "2.5")); LONGA = float(os.environ.get("LONGA", "2")); CHEIO, BASE, QUADRADA = 5445., 9, .33; GANHO = float(os.environ.get("GANHO", "2.0")); DEGRAU = int(os.environ.get("DEGRAU", "2")); REPETE = 1.6; CAUDA_Q = int(os.environ.get("CAUDA_Q", "90")); SUAVE = os.environ.get("SUAVE", "1") == "1"; PART = {}; CAUDA_DB = float(os.environ.get("CAUDA_DB", "36")); PRECO = float(os.environ.get("PRECO", ".12")); BATIDA = float(os.environ.get("BATIDA", "5")); LUGARES = [i for i in range(1, 125) if i not in (65, 73, 81, 89)]; FORA2 = 196.; NIVEIS, PASSO = 4, 3.
B = json.load(open(TA.ARQ)); B = B if B.get("versao") == TA.VERSAO else {}
def _some():
    v = [2047]
    while v[-1] > 0: v.append(v[-1] - ((v[-1] - 1 >> 8) + 1))
    return np.array(v) / 2047.
SOME = _some()                       # a queda do chip do SNES passo a passo: exponencial ate 1/8 do volume, dali em linha reta ate o silencio
def desce(x, s): return np.maximum(s - ATAQUE[x.a1 & 15], 0)      # a queda so comeca depois do ataque
def queda(x, s): return SOME[np.minimum((desce(x, s) * 32000 / PERIODO[x.a2 & 31]).astype(int), len(SOME) - 1)] if x.cai else np.ones(np.shape(s))
# ---------- cada nota: volume quadro a quadro, lado, e quanto cada tipo de canal erra nela
def prepara(X):
    for x in X:
        x.a1, x.a2 = x.ads[0][1:]
        if len(x.ads) == 1 and x.a2 >> 5 == 7 and x.a2 & 31 and not x.ruido: x.qf = min(x.qf, x.q + math.ceil((ATAQUE[x.a1 & 15] + len(SOME) * PERIODO[x.a2 & 31] / 32000) / QUADRO))      # ja chegou ao silencio: o canal fica livre
        n = max(1, x.qf - x.q); t = (np.arange(n) + .5) * QUADRO; mv = abs(x.E["mv"][0]); e = np.array([c for _, c, _ in x.vol]); d = np.array([c for *_, c in x.vol]); i = np.clip(np.searchsorted([a for a, *_ in x.vol], t, "right") - 1, 0, len(e) - 1)
        w = e[i[:max(1, min(n, 30))]].mean(), d[i[:max(1, min(n, 30))]].mean(); r = w[1] / max(1e-6, sum(w)); x.sil = -1 if r < .3 else 1 if r > .7 else 0         # sil = lado
        x.vol = np.sqrt((e[i] ** 2 + d[i] ** 2) / (1. if x.sil else 2.)) * mv * GANHO                       # de um lado so o chip toca so naquele lado: a mesma potencia
        p = np.array([b for _, b in x.P], float); j = np.clip(np.searchsorted([a for a, _ in x.P], t, "right") - 1, 0, len(p) - 1); x.P = 32000 * p[j] / 4096 * x.cic
        m = np.minimum(t, x.fim - x.t - .001) * 32000; sr = x.a2 & 31
        if len(x.ads) > 1 or x.a2 >> 5 < 7: v = envelope(int(min(n * QUADRO, 60) * 32000) + 64, [(int(a * 32000), b, c) for a, b, c in x.ads], 10 ** 9)[np.minimum(m, 60 * 32000 - 1).astype(int)] / 2047.; k = int(v.argmax()); v[:k] = v[k]; x.ads = v; x.cai = 0.
        else: x.ads = None; x.cai = 1085.75 / PERIODO[sr] if sr else 0.
        E = x.E; f = abs(sum(E["fir"])) * sum(abs(v) for v in E["ev"]) / max(1e-3, sum(abs(v) for v in E["mv"])); x.cauda = float(os.environ.get("CAUDA", ".03")) * min(1., f) if x.eco and E["liga"] and E["d"] else 0.; x.some = max(3., E["d"] / QUADRO / max(.15, -math.log(max(.02, abs(E["fb"] * sum(E["fir"]))))))     # cauda do eco: tamanho e em quantos quadros some
        x.prox = 10 ** 9; k = min(n, 24); s_ = np.concatenate([[0.], np.cumsum(x.vol)]); x.w = float((max((s_[k:] - s_[:-k]) / k) * (6000. if x.ruido else A.forca(x.am))) ** .7 * min(LONGA, x.fim - x.t + .06) ** .6)
def chave(x, modo): return "%d %d %s" % (x.am, ZONA(x.tom), modo)
_psg = {}; AR_ = float(os.environ.get("SOPRO", ".5"))      # quantos dB de erro vale cada dB de sopro acima de -30, que o chip nao faz (timbre_auto.sopro)
def erro_psg(x):
    """a onda quadrada no lugar da amostra: mesma medida dos timbres"""
    k = (x.am, ZONA(x.tom))
    if k not in _psg:
        a = TA.alvo(*k); h = np.arange(1, a["H"] + 1); q = np.where(h % 2, 1. / h, 1e-4) ** 2; T = a["P"][a["fim"]].mean(0) if a["laco"] is not None else a["P"][:12].mean(0); _psg[k] = (float(TA.erro(q[None], T, a["hz"])[0]) if T.sum() > 0 else 20., a)
    return _psg[k][0]
def custo(x, tipo):
    """erro em dB da nota x naquele tipo de canal"""
    if tipo == "psg": return 99. if not 112 < x.hz < 5000 else erro_psg(x) + 1.5 + (2 if x.sil else 0)
    r = B.get(chave(x, tipo)); return 99. if not r else r["erro"] + (MEIO if tipo != "cheio" else 0) + (1.5 if tipo != "cheio" and r["larg"] > 5 else 0) + (2 if tipo != "cheio" and x.sil else 0)
def ar(x):
    """o que o sopro da amostra pesa (dB ao quadrado) se a nota for para o chip, em qualquer canal. So entra na escolha do que gravar: calar a nota nunca pode sair mais barato do que toca-la sem o sopro"""
    r = B.get(chave(x, "cheio")); return min(400., (AR_ * max(0., (r.get("sopro") or -99.) + 30.)) ** 2) if r else 0.
CHIA = float(os.environ.get("CHIA", "18"))
def sujo(x):
    """o que a gravacao pesa (dB ao quadrado): 6 dos degraus de 8 bits e do corte em 6,6 kHz, que num som de vento ou batida ninguem ouve, mais ate CHIA num som afinado e limpo (sino, corda, tecla), onde
    o chiado dos degraus e os agudos refletidos aparecem. Ate a 1.0.4 era 6 para todos, e as sete musicas que mais chiavam eram as que gravavam instrumento afinado"""
    r = B.get(chave(x, "cheio")); return 6. + (CHIA * min(1., max(0., -5. - (r.get("sopro") or -99.)) / 5.) if r and r["larg"] < 20 else 0.)
MUDA = float(os.environ.get('MUDA', '20'))
def especie(t): return 'meio' if t[:4] == 'meio' else t
# ---------- quem toca onde: busca com 40 arranjos vivos, nota por nota
def arruma(X, canais, feixe=40, fixo=None):
    """canais = [(nome, tipo)]. Devolve ({indice da nota: canal}, custo total). Cortar nota que soa, cortar cauda, perder nota e trocar de instrumento tem preco"""
    X = sorted(X, key=lambda x: (x.q, -x.w)); K = len(canais); est = [(0., (None,) * K, None)]; C = [[min(20., custo(x, t)) ** 2 + (MUDA if fixo and fixo.get((x.v, x.am), especie(t)) != especie(t) else 0.) if custo(x, t) < 99 else None for _, t in canais] for x in X]; vivos = []
    gr = [[k for k in range(K) if canais[k][1] == t] for t in dict.fromkeys(t for _, t in canais)]; ficha = lambda s: tuple(tuple(sorted(-1 if s[k] is None else s[k] for k in g)) for g in gr)      # canais do mesmo tipo sao iguais: arranjo que so troca os dois de lugar e o mesmo
    for i, x in enumerate(X):
        vivos = [y for y in vivos if y.qf > x.q]; dobra = 1. if not any(abs(y.hz / x.hz - 1) < .012 for y in vivos) else .3; vivos.append(x); novo = {}
        for c, s, h in est:
            op = [(c + x.w * FORA2 * dobra, s, (i, None, h))]
            for k in range(K):
                if C[i][k] is None: continue
                z = C[i][k]; y = X[s[k]] if s[k] is not None else None; extra = 0.
                if y is not None:
                    if y.q >= x.q: continue
                    if y.qf > x.q: extra = y.w * FORA2 * min(1., 1.3 * (y.qf - x.q) / max(1, y.qf - y.q)) * (.4 if y.v == x.v else 1.)
                    elif y.cauda: extra = y.w * FORA2 * y.cauda * math.exp(-(x.q - y.qf) / y.some)
                    if y.am != x.am or ZONA(y.tom) != ZONA(x.tom): z += TROCA
                else: z += .4
                op.append((c + x.w * z + extra, s[:k] + (i,) + s[k + 1:], (i, k, h)))
            for o in op:
                f = ficha(o[1])
                if f not in novo or novo[f][0] > o[0]: novo[f] = o
        est = sorted(novo.values(), key=lambda o: o[0])[:feixe]
    c, _, h = est[0]; R = {}
    while h: i, k, h = h; R[id(X[i])] = canais[k][0] if k is not None else None
    return R, c
MAR = eval(os.environ.get("MAR", "()"))      # musicas em que as ondas do mar sao o som principal: as ondas (o chiado do SNES) e o fundo delas (a amostra FUNDO) vao gravados inteiros, e o resto no sintetizador
FUNDO = int(os.environ.get("FUNDO", "0")); _onda = {}
def mar(x): return x.ruido or x.am == FUNDO
def onda(k):
    """uma onda (k = relogio do chiado) ou o fundo (k = FUNDO), do comeco ao silencio, com o volume e o eco, tirada do proprio som do SNES. O chiado do Mega Drive tem o grave que o do SNES nao tem
    (ate 18 dB a mais: parecia radio fora do ar), e o fundo, gravado em volta e sem subir nem descer, rangia"""
    if not _onda:
        from spc import toca; from dsp import som; from efeito_exato import R
        N = sorted((x for x in pickle.load(open(sys.argv[2] + "/notas_%02d.pkl" % MAR[0], "rb"))[0] if mar(x)), key=lambda x: x.t); P = {}
        for x in N[1:]: P.setdefault(x.ruido or x.am, x)              # sem a primeira nota de cada um: a do fundo ainda entra mais fraca
        f = max(x.t for x in P.values()) + 5; T = toca(R, musica=MAR[0], segundos=f)
        for c, x in P.items():
            z = som(R, T, MAR[0], f, [x.v]).mean(1)[int(x.t * 32000):][:int(min([4.8] + [b.t - x.t for b in N if b.v == x.v and b.t > x.t + .1]) * 32000)]; e = np.sqrt(np.convolve(z ** 2, np.ones(1600) / 1600, "same"))
            z = z[:int(np.nonzero(e > e.max() * .05)[0].max())].copy(); z[-1920:] *= np.linspace(1, 0, 1920); _onda[c] = z
    return _onda[k]
def reparte(X, limite_kb, no_mar=False):
    """decide o que vira som gravado (batidas e o que nao cabe), o canal 3 inteiro ou em metades, e os canais"""
    G = {}; tam = lambda k: sum(TAM(k, L) for L in [G[k]])
    for x in X:
        if not x.ruido: G.setdefault(som_de(x), []).append(x)
    grava = set(); chiado = [x for x in X if x.ruido]; peso = sum(x.w for x in X) or 1.
    alt = collections.defaultdict(set); [alt[k[0]].add(k[1]) for k in G]
    for k, L in G.items():                # batida (toca uma vez so, em ate 3 alturas, ou e mais chiado do que nota): gravada
        x = L[0]; r = B.get(chave(x, "cheio"))
        if x.am in A.SEM_ALTURA or x.am in FORCA or x.dura < 1e9 and (len(alt[k[0]]) <= 3 and not (CHIA and r and sujo(x) > 6 and math.hypot(custo(x, "cheio"), ar(x) ** .5) < 3) or r and r["larg"] >= 20 or min(math.hypot(custo(x, "cheio"), ar(x) ** .5), 20.) > BATIDA) or r and r["larg"] >= 10 and len(alt[k[0]]) <= 2 and not (CHIA and sujo(x) > 6 and custo(x, "cheio") < 3): grava.add(k)
    por_am = collections.defaultdict(list); [por_am[k[0]].append(k) for k in G]; pam = lambda ks: sum(x.w for k in ks for x in G[k])
    if MUDA:                              # gravado e por instrumento, nunca nota sim, nota nao
        for am, ks in por_am.items():
            g = [k for k in ks if k in grava]
            if g and len(g) < len(ks): grava = (grava | set(ks) if sum(TAM(k, G[k]) for k in ks) / 1024. <= limite_kb else grava) if pam(g) > .5 * pam(ks) else grava - set(ks)
    if no_mar: grava = set(); limite_kb = 0; chiado = []
    def tenta(grava):
        Y = [x for x in X if not x.ruido and som_de(x) not in grava and not (no_mar and mar(x))]; pcm = bool(grava) or no_mar; psg = [("p0", "psg"), ("p1", "psg")] + ([] if chiado or no_mar else [("p2", "psg")]); melhor = None
        for c3 in ([(2, "cheio")], [("3a", "meio_a"), ("3b", "meio_b")]):
            can = [(c, "cheio") for c in (0, 1, 3, 4)] + ([] if pcm else [(5, "cheio")]) + c3 + psg; R, c = arruma(Y, can)
            if MUDA:                      # o mesmo instrumento, na mesma voz do original, toca a musica inteira no mesmo tipo de canal: trocar de voz no meio da melodia se ouve
                T_ = dict(can); W = collections.defaultdict(collections.Counter)
                for x in Y:
                    if R[id(x)] is not None: W[x.v, x.am][especie(T_[R[id(x)]])] += x.w
                R, c = arruma(Y, can, fixo={k: v.most_common(1)[0][0] for k, v in W.items()})
            if melhor is None or c < melhor[1]: melhor = (R, c, Y)
        return melhor[0], melhor[1] + sum(x.w * ar(x) for x in Y), Y
    kb = lambda g: sum(TAM(k, G[k]) for k in g) / 1024.; pg = lambda k: TAM(k, G[k]) / 1024. / max(1, PART.get(k, 1)); base = set(grava); r = tenta(grava)
    vale = lambda r, g: r[1] + PRECO * peso * sum(map(pg, g)) + sum(x.w * (max(20., sujo(x)) if x.eco and x.dura > 9 else sujo(x)) for k in g - (base if not CHIA else set()) for x in G[k])
    melhor = (vale(r, grava), r, set(grava))
    for _ in range(8):                    # o que mais sofre no sintetizador, por KB, passa para som gravado; fica o melhor de todos os passos (o primeiro pode piorar: a gravacao toma um canal)
        R, c, Y = r; d = collections.Counter()
        for x in Y:
            h = R[id(x)]; tipo = {"3a": "meio_a", "3b": "meio_b"}.get(h, "psg" if str(h)[0] == "p" else "cheio"); d[som_de(x)] += x.w * (FORA2 + ar(x) if h is None else min(400., custo(x, tipo) ** 2 + ar(x)) - (max(20., sujo(x)) if x.eco and x.dura > 9 else sujo(x)))
        cand = [k for k in sorted(d, key=lambda k: -d[k] / (pg(k) + 1.)) if d[k] > 0]; pega = set()
        if MUDA:                          # um instrumento inteiro por vez, o que mais ganha por KB
            am = collections.Counter()
            for k in d: am[k[0]] += d[k]
            for a in sorted(am, key=lambda a: -am[a] / (sum(map(pg, por_am[a])) + 1.)):
                if am[a] > 0 and kb(grava | set(por_am[a])) <= limite_kb and len(grava | set(por_am[a])) < 90: pega = set(por_am[a]) - grava; break
            cand = []
        for k in cand:
            if kb(grava | pega | {k}) <= limite_kb and len(grava | pega) < 90: pega.add(k)
            if len(pega) >= (4 if len(grava) < 24 else 10): break
        if not pega: break
        grava = grava | pega; r = tenta(grava); v = vale(r, grava)
        if v < melhor[0]: melhor = (v, r, set(grava))
    _, (R, c, Y), grava = melhor
    return R, grava, chiado, c / peso, G
def volta_vento(s):
    """quanto dura, em segundos, a volta do vento s no SNES; 0 = nao e um vento sozinho, ou a volta e comprida demais"""
    if len(s) > 1 or s[0][0] not in A.VENTO: return 0
    x, l = A.brr(s[0][0]); v = (len(x) - l) / 32000 / (2 ** ((s[0][1] / 8 + A.dados(s[0][0])[0]) / 12) / 4096); return v if .05 < v <= REPETE else 0
def som_de(x):
    """a mesma gravacao serve a todas as notas com a mesma amostra, altura (1/8 de semitom) e envelope"""
    a1, a2 = (x.a1, x.a2) if x.ads is None else (x.a1, x.a2); return (x.am, round(x.tom * 8), ATAQUE[a1 & 15] >= .016 and a1 & 15 or 15, a2 & 31)
def apara(y):
    """tira a cauda que so balanca no ultimo degrau dos 8 bits (vira zumbido) e, se o que passa do ultimo bloco de 256 ja esta 30 dB abaixo do pico, tambem isso: o motor so le de 256 em 256"""
    lim = .03 * abs(y).max(); k = np.nonzero(abs(y) > max(.6, min(1.5, lim)))[0]; n = int(k.max()) + 1 if len(k) else 256; r = n % 256
    if n > 256 and r and abs(y[n - r:n]).max() <= lim: n -= r; y = y.copy(); y[n - 64:n] *= np.linspace(1, 0, 64)
    return y[:n]
def junta_curtos(H, K, tau):
    d = lambda h: min(h["dura"], h["solta"] * QUADRO, 3 * max(tau(c[2]) for c in h["comp"])); C = [dict(h, dura=min(h["dura"], h["solta"] * QUADRO)) for h in H if d(h) < .5]; return sorted(junta(C, K, tau) + [h for h in H if d(h) >= .5], key=lambda h: h["q"])
def TAM(k, L): return 13317. * min(REPETE if L[0].dura > 1e8 and not k[3] else 4., max(min(x.dura, x.fim - x.t + .02, 3.6 * 256 * PERIODO[k[3]] / 32000 if k[3] else 9.) for x in L)) + 256
# ---------- o chip
class Chip:
    ORDEM = (0, 2, 1, 3)
    def __init__(s): s.q, s.saida, s.cache = 0, {}, {}
    def ym(s, p, r, v, sempre=False):
        if not sempre and s.cache.get((p, r)) == v: return
        s.cache[p, r] = v; s.saida.setdefault(s.q, []).append(bytes((0x52 + p, r, v)))
    def psg(s, v): s.saida.setdefault(s.q, []).append(bytes((0x50, v)))
    def op(s, ch, o, base, v): s.ym(ch // 3, base + ch % 3 + 4 * s.ORDEM[o], v)
    def timbre(s, ch, t, ops):
        if t["algo"] is not None: s.ym(ch // 3, 0xB0 + ch % 3, t["fb"] << 3 | t["algo"])
        for o in ops:
            mul, dt, tl, ar, d1, d2, sl, rr = t["ops"][o]
            for b, v in ((0x30, (dt if dt >= 0 else 4 - dt) << 4 | mul), (0x50, ar), (0x60, d1), (0x70, d2), (0x80, sl << 4 | rr)): s.op(ch, o, b, v)
            if o not in dict(t["port"]): s.op(ch, o, 0x40, tl)
    @staticmethod
    def fnum(hz):
        b = 0
        while b < 7 and hz * 2 ** (21 - b) / 53267 >= 1240: b += 1
        return b << 11 | min(2047, round(hz * 2 ** (21 - b) / 53267))
    def altura(s, ch, hz, ops):
        f = s.fnum(hz)
        for p, r, k in ([(ch // 3, 0xA0 + ch % 3, ch)] if ch != 2 else [(0, (0xA9, 0xAA, 0xA8, 0xA2)[o], (2, o)) for o in ops]):
            if s.cache.get(k) != f: s.cache[k] = f; s.ym(p, r + 4, f >> 8, True); s.ym(p, r, f & 255, True)
    def tecla(s, ch, ops): s.ym(0, 0x28, ops << 4 | (ch if ch < 3 else ch + 1), True)
FORCA = eval(os.environ.get("FORCA", "()"))      # amostras que esta receita grava sempre (escolhas.json)
BRISA = float(os.environ.get("BRISA", "0.7"))      # musicas do mar: a gravacao das ondas acaba em 6,6 kHz, e a do SNES vai ate 16; o canal de chiado do chip completa so o topo, com 1/10 da energia da onda
PURA = eval(os.environ.get("PURA", "(18,)"))
PMS = (0., 3.4, 6.7, 10., 14., 20., 40., 80.); VIBRA = float(os.environ.get("VIBRA", ".5"))
def ondula(larg):
    """amostra de conjunto (cordas, coro, orgao) balanca sozinha: a largura das raias dela (eficaz, dai o 1,41 ate o pico), em centesimos, vira a ondulacao do proprio chip (0xB4), senao a nota longa e um apito reto"""
    d = VIBRA * larg; return 0 if d < 2.5 else min(range(1, 7), key=lambda i: abs(math.log(PMS[i] / d)))
def timbre(x, modo):
    """os 4 operadores, com o ataque e a queda que a nota tem no SNES; as quedas foram achadas em r["hz"] e aqui viram registrador na altura da nota"""
    r = B[chave(x, modo)]; hz = x.hz * (2 ** (r["cents"] / 1200) if abs(r["cents"]) > 100 else 1); tx = lambda q: float(TA.taxa(q, hz)); vale = lambda q: float(TA.taxa(q, r["hz"])); cai = x.cai; sobe = max(ATAQUE[x.a1 & 15], r["env"][0]); AR = 31 if sobe <= .008 else min(31, max(2, round(8 + 2 * math.log2(.64 / sobe)))); dt = r["dt"]; mod = dict(r["mod"]); port = dict(r["port"]); seg = x.fim - x.t
    ops = [(1, 0, 127, 31, 0, 0, 0, 13)] * 4; D = {o: [vale(r["envs"][o][0]), r["envs"][o][1] * 3., vale(r["envs"][o][2])] for o in range(4)}; ps = [o for o in port if modo == "cheio" or o == 1]
    if x.dura > 1e8 and x.fim - x.t > SECA:            # amostra em laco nao some sozinha: a queda lenta do ajuste, que serve a nota curta, calaria a nota longa
        for o in range(4): D[o] = [D[o][0], D[o][1], 0.] if D[o][1] and D[o][0] else [0., 0., 0.]
    lenta = 0 < cai and any(abs(tx(TA.ritmo(D[o][2] + cai, hz)) - D[o][2] - cai) * min(seg, 24 / max(D[o][2] + cai, .1)) > 2.5 for o in ps)
    for o in range(4):
        c = cai if o in port and not lenta else 0.; d1, S, d2 = D[o]; q = dt if o < 2 else -dt
        if S and d1: op = (TA.ritmo(d1 + c, hz), TA.ritmo(d2 + c, hz), min(14, round((S + c * S / d1) / 3)))
        else: op = (0, TA.ritmo(d2 + c, hz), 0)
        if o in mod: ops[o] = (r["mul"][o], q, min(127, mod[o]), 31, *op, 13)
        elif o in port: ops[o] = (r["mul"][o], q, 0, AR, *op, 13)
    T = dict(algo=r["alg"], fb=r["fb"], ops=ops, port=tuple(sorted(port.items())), forca=1., lenta=lenta, harm=r["harm"], cents=r["cents"], onda=ondula(r["larg"]))
    if modo != "cheio": ops[2:] = ops[:2]; T.update(algo=4 if modo == "meio_a" else None, port=((1 if modo == "meio_a" else 3, 0),), forca=10 ** (port[1] * .75 / 20))
    return T
_jeito = {}
def jeito(x):
    """quanto a propria amostra soa em cada 8 ms (as cordas crescem, a harpa some)"""
    k = (x.am, ZONA(x.tom))
    if k not in _jeito:
        a = TA.alvo(*k); P = a["P"]; h = np.arange(1, a["H"] + 1); e = np.sqrt((P * TA.ouvido(h * a["hz"])).sum(1)) + 1e-9; e = e / e.max()
        if a["laco"] is not None: e = np.append(e[:a["fim"].start + 1], np.sqrt((e[a["fim"]] ** 2).mean()))
        _jeito[k] = np.maximum(e, .02)
    return _jeito[k]
def alisa(P, D, dur):
    """as voltas do eco, somadas quadro a quadro, viram pancadas de volume no chip (um toc a cada volta), e no SNES elas se fundem numa cauda lisa.
    Fica a energia media de uma volta inteira, sem misturar o que vem antes e depois de a nota acabar"""
    w = max(1, round(D / QUADRO / 2)); n = len(P); c = np.concatenate([[0.], np.cumsum(P)]); a1 = min(n, round(D / QUADRO)); f = min(n, max(a1, round(dur / QUADRO))); Q = P.copy()
    for a, b in ((a1, f), (f, n)):
        i = np.arange(a, b)
        if len(i): e, d = np.maximum(a, i - w), np.minimum(b, i + w + 1); Q[a:b] = (c[d] - c[e]) / (d - e)
    k = max(1, round(dur / QUADRO))
    if k < a1 < n: Q[k:a1] = np.maximum(Q[k:a1], np.geomspace(max(P[k - 1], 1e-12), max(Q[a1], 1e-12), a1 - k + 2)[1:-1])      # nota mais curta que a volta do eco: sem o buraco, que faria a volta soar como outra nota
    p = min(1., max(0., (.2 - D) / .06)); return np.maximum(Q, 1e-12) ** p * np.maximum(P, 1e-12) ** (1 - p)                       # volta demorada (0,2 s) ja se ouve separada no SNES: essa fica como e
def com_eco(x, t, dur, harm):
    """volume do que se ouve (nota mais as voltas do eco, somadas com a fase de cada harmonico) contra o que o chip toca se a nota so continuar"""
    J = jeito(x); ar = max(ATAQUE[x.a1 & 15], .001); L = lambda s: np.where((s >= 0) & (s < dur), J[np.clip((s / .008).astype(int), 0, len(J) - 1)] * np.minimum(1, (s + .004) / ar) * queda(x, s), 0.)
    base = np.maximum(J[np.clip((t / .008).astype(int), 0, len(J) - 1)] * np.minimum(1, (t + .004) / ar) * 10 ** (-x.cai * desce(x, t) / 20), 1e-6); E = x.E; D = E["d"]; r = sum(abs(v) for v in E["ev"]) / max(1e-3, sum(abs(v) for v in E["mv"])) * np.sign(E["ev"][0] or 1); tot = 0.
    for h, p in enumerate(harm):
        if p < .003: continue
        w = 2 * np.pi * x.hz * (h + 1); F = sum(c * np.exp(-1j * w * (7 - i) / 32000) for i, c in enumerate(E["fir"])); z = L(t).astype(complex); g = 1 + 0j
        for k in range(1, 40):
            g = g * F * np.exp(-1j * w * D); y = r * g * E["fb"] ** (k - 1)
            if abs(y) < 2e-3 or k * D > t[-1]: break
            z += y * L(t - k * D)
        tot = tot + p * abs(z) ** 2
    if SUAVE: tot = alisa(np.asarray(tot) + np.zeros(len(t)), D, min(dur, x.dura))
    return np.minimum(np.sqrt(tot / sum(p for p in harm if p >= .003)) / base, 4.)
def nivel(x, b, harm, lenta):
    """volume de cada quadro da nota ate o quadro b, contra o que o chip faz sozinho: volume da partitura, envelope, eco do SNES e cauda"""
    n = max(1, x.qf - x.q); m = max(1, b - x.q); t = (np.arange(m) + .5) * QUADRO; v = x.vol[np.minimum(np.arange(m), n - 1)].copy(); g = (np.arange(m) < n).astype(float)
    if x.ads is not None: v *= x.ads[np.minimum(np.arange(m), n - 1)]
    g = com_eco(x, t, n * QUADRO, harm) if x.eco and x.E["d"] and x.E["liga"] and not x.ruido else g * queda(x, t) / 10 ** (-x.cai * desce(x, t) / 20)
    return v * g * (10 ** (-x.cai * desce(x, t) / 20) if lenta else 1.) * x.h1
def cauda(x, harm, lenta, fim):
    """ate que quadro a tecla fica presa: enquanto o eco se ouve, sem passar da proxima nota do canal"""
    ate = min(fim - 1, x.prox - 1, x.qf + CAUDA_Q)
    if ate <= x.qf or not (x.eco and x.E["d"]): return max(x.q + 1, min(x.qf, ate))
    g = nivel(x, ate, harm, True); u = np.nonzero(g > g.max() * 10 ** (-CAUDA_DB / 20))[0]; return max(min(x.qf, ate), x.q + 1, x.q + int(u.max()) + 1 if len(u) else 0)
def segue(T, s, hz):
    """o mesmo timbre para uma nota que ja soa ha s segundos: entra na hora, no ponto da queda em que estaria"""
    ops = list(T["ops"]); ex = {}
    for o, (mul, dt, tl, ar, d1, d2, sl, rr) in enumerate(T["ops"]):
        q1, q2, S = float(TA.taxa(d1, hz)), float(TA.taxa(d2, hz)), sl * 3.; t1 = S / q1 if q1 and S else 0. if not S else 1e9; e = min(q1 * s, S) + q2 * max(0., s - t1); ex[o] = min(127, round(e / .75)); falta = max(0, round((S - e) / 3)) if s < t1 else 0
        ops[o] = (mul, dt, min(127, tl + ex[o]), 31, d1 if falta else d2, d2, falta, rr)
    return dict(T, ops=ops, port=tuple((o, d + ex[o]) for o, d in T["port"]))
def escreve(X, R, chiado, laco, fim, com_pcm, metades, aperto=0, brisa=0.):
    c = Chip(); ac = {}; por = collections.defaultdict(list)
    def em(q, f, pri=1):
        if q < fim: ac.setdefault(q, []).append((pri, f))
    for x in X:
        if R.get(id(x)) is not None: por[R[id(x)]].append(x)
    tl = {"k": 0}; segura = set()
    for ch, L in por.items():
        L.sort(key=lambda x: x.q)
        for x, y in zip(L, L[1:]): x.prox = y.q
        for x in L:
            f2 = x.P if len(x.P) else np.array([x.hz])
            if str(ch)[0] == "p":
                k = int(ch[1]); a = _psg[x.am, ZONA(x.tom)][1] if (x.am, ZONA(x.tom)) in _psg else TA.alvo(x.am, ZONA(x.tom)); b = cauda(x, a and [1.], True, fim); E = a["P"].sum(1) ** .5; E = E / max(E.max(), 1e-9); s = (np.arange(b - x.q) + .5) * QUADRO; i = np.minimum((s / .008).astype(int), len(E) - 1); g = nivel(x, b, [1.], True) / x.h1 * A.forca(x.am) * E[i] * np.minimum(1, s / max(ATAQUE[x.a1 & 15], .001)); ant = pa = None
                for q in range(b - x.q):
                    z = max(0, min(15, round((20 * math.log10(CHEIO * QUADRADA / max(g[q], .01)) + BASE * .75) / 2))); pe = max(1, min(1023, round(3579545 / 32 / f2[min(q, len(f2) - 1)])))
                    if pe != pa or x.q + q == laco: em(x.q + q, lambda pe=pe, k=k: (c.psg(0x80 | k << 5 | pe & 15), c.psg(pe >> 4))); pa = pe
                    if z != ant or x.q + q == laco: em(x.q + q, lambda z=z, k=k: c.psg(0x90 | k << 5 | z), 2); ant = z
                em(b, lambda k=k: c.psg(0x9F | k << 5), 0); continue
            modo = {"3a": "meio_a", "3b": "meio_b"}.get(ch, "cheio"); T = timbre(x, modo); r = 2 ** (T["cents"] / 1200); h = 2 if ch in ("3a", "3b") else ch; ops, masc = {"3a": ((0, 1), 3), "3b": ((2, 3), 12)}.get(ch, ((0, 1, 2, 3), 15)); b = cauda(x, T["harm"], T["lenta"], fim); g = nivel(x, b, T["harm"], T["lenta"]); z = np.round(20 * np.log10(CHEIO * T["forca"] / np.maximum(g, .3)) / .75).astype(int) + BASE
            def forca(v, h=h, T=T): [c.op(h, o, 0x40, max(0, min(127, v + d))) for o, d in T["port"]]
            def liga(x=x, T=T, h=h, ops=ops, masc=masc, forca=forca, v=int(z[0]), hz=f2[0] * r):
                if h == 2: tl["k"] &= ~masc; c.tecla(2, tl["k"])
                else: c.tecla(h, 0)
                c.timbre(h, T, ops); c.ym(h // 3, 0xB4 + h % 3, {-1: 0x80, 0: 0xC0, 1: 0x40}[x.sil if masc == 15 else 0] | (T["onda"] if masc == 15 else 0)); forca(v); c.altura(h, hz, ops)
                if h == 2: tl["k"] |= masc; c.tecla(2, tl["k"])
                else: c.tecla(h, 15)
            def solta(h=h, masc=masc):
                if h == 2: tl["k"] &= ~masc; c.tecla(2, tl["k"])
                else: c.tecla(h, 0)
            liga.peso = x.w; em(x.q, liga); ant, fa = z[0], f2[0]; T2 = segue(T, (laco - x.q) * QUADRO, x.hz) if x.q < laco < b else T; inteira = x.q < laco and b >= fim - 1 and type(ch) is int and all(T["ops"][o][5] == 0 for o, _ in T["port"])
            if not inteira: em(b, solta, 0)
            if x.q < laco < b:
                v, hz = int(z[laco - x.q]), f2[min(laco - x.q, len(f2) - 1)] * r
                if inteira: segura.add(h); em(laco, lambda v=v, hz=hz, h=h, ops=ops, forca=forca: (forca(v), c.altura(h, hz, ops)), -1)      # soa a repeticao inteira: a tecla fica presa e nada recomeca
                else: em(laco, lambda liga=liga, v=v, hz=hz, T2=T2: liga(v=v, hz=hz, T=T2, forca=lambda v, T2=T2: forca(v, T=T2)), -1)      # ja vinha soando quando a repeticao comeca: recomeca ali, no ponto da queda em que estava
            for q in range(1, b - x.q):
                if abs(z[q] - ant) >= DEGRAU: em(x.q + q, lambda v=int(z[q]), forca=forca, T2=T2 if x.q + q > laco and not inteira else T: forca(v, T=T2), 2); ant = z[q]
                f = f2[min(q, len(f2) - 1)]
                if abs(f / fa - 1) > .0025: em(x.q + q, lambda hz=f * r, h=h, ops=ops: c.altura(h, hz, ops), 2); fa = f
    if chiado:                                     # o chiado do SNES no canal de chiado do chip: o relogio dele vira o do nosso (canal quadrado 2 marca o passo)
        N_ = np.zeros(fim + 1); C_ = np.zeros(fim + 1, int)
        for x in chiado:
            m = min(fim, x.qf) - x.q
            if m <= 0: continue
            t = (np.arange(m) + .5) * QUADRO; g = nivel(x, x.q + m, [1.], True) / x.h1 * np.minimum(1, t / max(ATAQUE[x.a1 & 15], .001)); j = slice(x.q, x.q + m); C_[j] = np.where(g > N_[j], x.ruido, C_[j]); N_[j] = np.sqrt(N_[j] ** 2 + (g * (brisa or 1.)) ** 2)
        ant = pa = None; em(0, lambda: c.psg(0xE7), -1)
        for q in range(fim):
            z = max(0, min(15, round(20 * math.log10(3070 / max(18900 * N_[q], .01)) / 2))) if N_[q] > 0 else 15
            if C_[q]:
                pe = 4 if brisa else max(1, min(1023, round(3579545 / 32 / (32000 / PERIODO[C_[q]]))))      # brisa: o chiado mais rapido (28 kHz), quase todo agudo
                if pe != pa or q == laco: em(q, lambda pe=pe: (c.psg(0xC0 | pe & 15), c.psg(pe >> 4))); pa = pe
            if z != ant or q == laco: em(q, lambda z=z: c.psg(0xF0 | z), 2); ant = z
    def inicio(presas=()):
        c.cache.clear(); tl["k"] = 0; c.ym(0, 0x22, 8 if VIBRA else 0); c.ym(0, 0x27, 0x40); c.ym(0, 0x2B, 0x80 if com_pcm else 0); c.ym(1, 0xB6, 0xC0)
        if metades: c.ym(0, 0xB2, 6 << 3 | 4)
        for h in (0, 1, 2, 3, 4) + (() if com_pcm else (5,)):
            if h not in presas: c.tecla(h, 0)
        if 2 in presas: tl["k"] = 15
        for k in range(4): c.psg(0x9F | k << 5)
    em(0, inicio, -2)
    if laco > 0: em(laco, lambda: inicio(segura), -2)
    if metades and laco > 0 and 2 not in segura: em(fim - 1, lambda: c.tecla(2, 0), 9)      # o canal 3 em metades solta a tecla um quadro antes da volta: a ferramenta joga fora a ordem que nao muda nada na 1a volta, e a nota que cai no ponto da repeticao nao batia de novo
    # a volta: as notas que ja vinham soando quando a repeticao comeca recomecam ali (senao faltariam na segunda passada)
    # o motor le ate 255 bytes por quadro: quando muitas notas comecam juntas, os retoques das outras esperam um quadro, e no aperto as notas mais fracas tambem
    if aperto:
        for q in sorted(ac):
            n = sum(p in (1, -1) for p, _ in ac[q])          # -1 = a nota que recomeca na volta: o quadro da volta tambem se reparte
            if n < 6 - aperto or q + 1 >= fim: continue
            fica = [a for a in ac[q] if a[0] != 2]; vai = [a for a in ac[q] if a[0] == 2]
            if aperto > 1: g = [a for a in fica if a[0] in (1, -1)]; g.sort(key=lambda a: -getattr(a[1], "peso", 9e9)); tira = g[8 - aperto:]; fica = [a for a in fica if a not in tira]; vai = tira + vai
            if vai: ac[q] = fica; ac[q + 1] = vai + ac.get(q + 1, [])
    for q in sorted(ac):
        c.q = q
        for _, f in sorted(ac[q], key=lambda a: a[0]): f()
    return c.saida
def xgm(saida, laco, fim, pasta, justo=True):
    """VGM e depois a ferramenta do SGDK"""
    fim -= justo                           # a ordem de voltar gasta um quadro do motor: sem isto cada repeticao durava 17 ms a mais que no SNES [CERTO: medido no sino, 29/12/2026]
    d = bytearray(b"\x67\x66\0" + struct.pack("<I", 256) + bytes([128]) * 256 + b"\x90\0\x02\0\x2A\x91\0\0\x01\0\x92\0" + struct.pack("<I", 13300)); pos = ant = 0
    for q in sorted(saida.keys() | {laco, fim}):
        e = (q - ant) * 735
        while e: k = min(e, 65535); d += b"\x61" + struct.pack("<H", k); e -= k
        ant = q
        if q == laco: pos = len(d)
        for w in saida.get(q, []): d += w
    d += b"\x66"; h = bytearray(0x40); struct.pack_into("<4sIIII", h, 0, b"Vgm ", 0x40 + len(d) - 4, 0x150, 3579545, 0); struct.pack_into("<IIII", h, 0x18, fim * 735, 0x40 + pos - 0x1C, (fim - laco) * 735, 60); struct.pack_into("<HBBII", h, 0x28, 9, 16, 0, 7670454, 0); struct.pack_into("<I", h, 0x34, 0x0C)
    open(pasta + "/a.vgm", "wb").write(h + d); r = subprocess.run(["java", "-Xmx512m", "-jar", __import__('onde').XGM2TOOL, pasta + "/a.vgm", pasta + "/a.xgm", "-s"], capture_output=True, text=True, stdin=subprocess.DEVNULL); assert r.returncode == 0, r.stdout[-300:] + r.stderr[-300:]
    return open(pasta + "/a.xgm", "rb").read()
def maior_quadro(z):
    from empacota import comando
    x = z[z.index(b"XGM2") + 4:]; u = lambda a: x[a] | x[a + 1] << 8; i = 0x100 + u(2) * 256; d = x[i:i + u(4) * 256]; p = ini = m = 0
    while True:
        n, fim, v = comando(d, p, True); p += n
        if fim and p - ini >= 32 or v: m = max(m, p - ini); ini = p      # o empacotador junta quadros ate 32 bytes: e o pedaco junto que tem de caber
        if v: return m
def chaves(a):
    n, NT = a; X, i, f, tipo = pickle.load(open("%s/notas_%02d.pkl" % (NT, n), "rb")); r = set()
    for x in X:
        if not x.ruido and x.t < f: x.a1, x.a2 = x.ads[0][1:]; r.add(som_de(x))
    return r
def emenda(X, i, f, q0, q1):
    """a nota que abre a repeticao cai uma fracao de quadro antes dela. Arredondada para o quadro anterior, so tocava na primeira volta (8 musicas perdiam o primeiro tempo inteiro); arredondada so de um lado, tocava duas vezes
    seguidas. Aqui cada nota do comeco da repeticao toca uma vez por volta [CERTO: 29/12/2026]"""
    fora = set()
    for x in [x for x in X if abs(x.t - i) < 1.2 * QUADRO]:
        y = min((y for y in X if y is not x and y.v == x.v and y.am == x.am and y.ruido == x.ruido and abs((y.t - f) - (x.t - i)) < QUADRO), key=lambda y: abs((y.t - f) - (x.t - i)), default=None)
        if y is None or y.q >= q1:
            if x.q < q0 and x.t > i - QUADRO: x.q = q0; x.qf = max(x.qf, q0 + 1)
        elif x.q >= q0: fora.add(id(y))
    return [x for x in X if id(x) not in fora]
def poe(p): PART.update(p)
def faz(a):
    n, P, NT, lim = a; X, i, f, tipo = pickle.load(open("%s/notas_%02d.pkl" % (NT, n), "rb")); X = [x for x in X if x.t < f]; [(setattr(x, "fim", min(x.fim, f + .5)), setattr(x, "qf", min(x.qf, round((f + .5) / QUADRO)))) for x in X]; prepara(X); q0, q1 = round(i / QUADRO), round(f / QUADRO)
    if tipo != "acaba" and q0 > 0 and n not in MAR: X = emenda(X, i, f, q0, q1)
    X = [x for x in X if x.q < q1]; vt = [x for x in X if x.am in A.VENTO and not x.ruido]
    if vt and sum(x.w for x in vt) < .005 * sum(x.w for x in X): X = [x for x in X if x.am not in A.VENTO or x.ruido]      # vento que mal se ouve atras da musica: gravado, ele tomaria um canal inteiro das notas
    R, grava, chiado, c, G = reparte(X, lim, n in MAR); H = []; gr = [x for x in X if not x.ruido and som_de(x) in grava and not (n in MAR and mar(x))]
    so = os.environ.get("SO")               # conferencia: so estas vozes soam, com a mesma divisao de canais da musica inteira
    if so: so = {int(c) for c in so}; R = {id(x): R[id(x)] for x in X if id(x) in R and x.v in so}; gr = [x for x in gr if x.v in so]; chiado = [x for x in chiado if x.v in so]
    met = any(v in ("3a", "3b") for v in R.values()); D = "%s/m%02d" % (P, n); os.makedirs(D, exist_ok=True); 
    if n in PURA:                         # musica inteira em ondas puras (aditiva.py): nada gravado
        import aditiva; S_ = aditiva.escreve(X, Chip, q0, q1, CHEIO, BASE); z = xgm(S_, q0, q1, D); z = z if maior_quadro(z) <= 243 else xgm(S_, q0, q1, D, False); return n, z, [], q0, q1, 0., {"ondas puras": 100}, tipo
    for ap, justo in ((a, b) for a in range(5) for b in (True, False)):      # justo = a volta no tempo certo; se o ultimo quadro (onde a ferramenta arruma o chip para a volta) nao couber, ela ganha um quadro so dela
        z = xgm(escreve([x for x in X if id(x) in R], R, [x for x in X if x.ruido] if n in MAR else chiado, q0, q1, bool(gr) or n in MAR, met, ap, BRISA if n in MAR else 0.), q0, q1, D, justo)
        if maior_quadro(z) <= 243: break
    cedo = lambda q: q if q == q0 else q - 1      # o som gravado leva um quadro para sair. So a batida que cai no ponto da repeticao fica nele: um quadro antes, so tocava na primeira volta [CERTO: medido na ROM em 29/12/2026]
    for x in gr:
        base_ = dict(comp=[(lambda k: (k[0], k[1], k[3], 0, k[2]))(som_de(x))], sr=x.a2 & 31, voz=x.v); fim_ = x.fim - x.t < x.dura - .02; E_ = x.E if x.eco and x.E["liga"] else None
        g0 = float(x.vol[:4].max()); q_ = x.q; v = x.vol
        if x.am in A.VENTO and len(v) > 60 and v.max() > 1.4 * max(1e-9, float(np.percentile(v, 5))):      # vento que cresce e some: o som gravado nao muda de volume no meio, entao recomeca em cada degrau de 3 dB (e sopro, nao se ouve a emenda)
            T_ = float(np.percentile(v, 97)); d = -20 * np.log10(np.maximum(v / T_, 1e-3)) / PASSO; niv = None; ini = 0; S_ = []
            for i_, y_ in enumerate(d):
                alvo_ = 9 if y_ > NIVEIS + .4 else int(min(NIVEIS - 1, max(0, round(y_))))
                if niv is None: niv = alvo_
                elif alvo_ != niv and i_ - ini >= 15 and (abs(y_ - niv) > .75 or alvo_ == 9): S_.append((ini, i_, niv)); ini, niv = i_, alvo_
            S_.append((ini, len(v), niv))
            for a_, b_, k_ in S_:
                if k_ < 9: H.append(dict(base_, q=max(0, cedo(x.q + a_)), solta=max(1, b_ - a_) if b_ < len(v) or fim_ else 10 ** 6, dura=min(x.dura, 9.) if b_ == len(v) else 9., g=T_ * 10 ** (-k_ * PASSO / 20), E=E_ if b_ == len(v) else None))
            continue
        if len(v) > 60 and g0 < .25 * v.max():        # entra aos poucos (agua): comeca quando ja se ouve, no nivel que mantem
            g0 = float(np.percentile(v, 70)); q_ = x.q + int(np.argmax(v >= .35 * g0))
        H.append(dict(base_, q=max(0, cedo(q_)), solta=max(1, x.qf - q_) if fim_ else 10 ** 6, dura=min(x.dura, 9.), g=g0, E=E_))
    if n in MAR:                          # o fundo anda solto das ondas: na repeticao ele fica de passo igual, para a volta emendar sem buraco nem recomeco
        F_ = sorted(x.q for x in X if x.am == FUNDO and not x.ruido); a = max(q for q in F_ if q < q0); k = round((q1 - q0) / np.diff(F_).mean()); N_ = [(x.q, x.ruido, x.v) for x in X if x.ruido] + [(q, FUNDO, 5) for q in F_ if q <= a] + [(a + round((q1 - q0) * i / k), FUNDO, 5) for i in range(1, k + 1)]
        H += [dict(q=max(0, q - 1), comp=[(1000 + c, 0, 0, 0, 15)], sr=0, solta=max(1, round(len(onda(c)) / 32000 / QUADRO)), dura=len(onda(c)) / 32000, voz=v, g=GANHO, E=None) for q, c, v in N_]
    H += [dict(h, q=q0, solta=h["solta"] - (q0 - h["q"]) if h["solta"] < 10 ** 6 else 10 ** 6, dura=h["dura"] if h["dura"] > 8.9 else h["dura"] - (q0 - h["q"]) * QUADRO, E=None) for h in H if n not in MAR and h["q"] < q0 - 2 and min(h["dura"] / QUADRO if h["dura"] < 8.9 else 1e9, h["solta"]) > q0 - h["q"] + 40]      # o som longo que cruza o comeco da repeticao toca de novo ali
    H.sort(key=lambda h: h["q"])
    tot = sum(x.w for x in X) or 1; por = collections.Counter()
    for x in X: por["gravado" if id(x) not in R and not x.ruido and not (n in MAR and mar(x)) else "ondas" if n in MAR and mar(x) else "chiado" if x.ruido else {None: "PERDIDA"}.get(R.get(id(x)), "metade" if R[id(x)] in ("3a", "3b") else "quadrada" if str(R[id(x)])[0] == "p" else "cheio")] += x.w / tot
    return n, z, H, q0, q1, c, {k: round(100 * v) for k, v in por.items()}, tipo
def falta(a):
    n, NT = a; X, *_ = pickle.load(open("%s/notas_%02d.pkl" % (NT, n), "rb")); return {(x.am, ZONA(x.tom), m) for x in X if not x.ruido and x.am not in A.SEM_ALTURA for m in ("cheio", "meio_a", "meio_b")}
if __name__ == "__main__":
    from multiprocessing import Pool; from musica_banco import junta, reparte as canais_pcm, insere, reduz; from amostras import nota, bytes8, TAXA
    P, NT = sys.argv[1:3]; N = [int(a) for a in sys.argv[3:]]; os.makedirs(P, exist_ok=True); LIM = float(os.environ.get("LIMITE_KB", "60")); tau = lambda sr: 256 * PERIODO[sr] / 32000 if sr else 9.; ESC = 10 ** (-BASE * .75 / 20) * 8191 / CHEIO / 64
    with Pool(8) as Q:
        F = {k for f in Q.map(falta, [(n, NT) for n in N]) for k in f if "%d %d %s" % k not in B}
        if F or "falta" in os.environ:
            print("timbres que faltam:", len(F)); 
            if "falta" in os.environ: sys.exit()
            if "SEMBUSCA" not in os.environ: TA.guarda(F); B.update(json.load(open(TA.ARQ)))
    if "USA_L" in os.environ: L = pickle.load(open(P + "/L.pkl", "rb"))
    else:
        arq = NT + "/partilha.pkl"
        if not os.path.exists(arq):
            with Pool(8) as Q: pickle.dump(collections.Counter(k for r in Q.map(chaves, [(n, NT) for n in range(1, 83)]) for k in r), open(arq, "wb"))
        with Pool(8, poe, (pickle.load(open(arq, "rb")),)) as Q: L = Q.map(faz, [(n, P, NT, LIM) for n in N], 1)
        pickle.dump(L, open(P + "/L.pkl", "wb"))
        if "SO_L" in os.environ: sys.exit()
    uso = collections.defaultdict(list); rep = {}; CASAS = 63; amb = 0; XS = {}; AMB = {}; dA = os.environ.get("AMBIENTES")
    if dA: AMB = {n - 1000: d["b"][d["a"] * 256:] for n, d in pickle.load(open(dA + "/efeitos.pkl", "rb")).items() if n - 1000 in SO_AMBIENTE}
    for n, z, H, q0, q1, c, por, tipo in L:
        if n in AMB: rep[n] = [], 0; continue
        H = junta_curtos(H, 3, tau)
        for h in list(H):
            E = h.get("E")
            if E and E["d"] > 0:
                r = 20 * math.log10(abs(E["ev"][0] / (E["mv"][0] or 1)) * abs(sum(E["fir"])) + 1e-9); v = 20 * math.log10(abs(E["fb"] * sum(E["fir"])) + 1e-9)
                H += [dict(h, q=h["q"] + round(k * E["d"] / QUADRO), g=h["g"] * 10 ** ((r + v * (k - 1)) / 20), voz=(h["voz"], "eco", k), seco=h["g"]) for k in range(1, 1 + ECO_REP) if r + v * (k - 1) > -15 and h["q"] + round(k * E["d"] / QUADRO) < q1]
        ev, perda = canais_pcm(H, q1, 3, tau); rep[n] = ev, perda
        for i, (q, k, h) in enumerate(ev):
            if h and "seco" not in h: px = next((e[0] for e in ev[i + 1:] if e[1] == k), 10 ** 9); uso[tuple(sorted(h["comp"], key=lambda c: c[3]))].append((h["g"], min(h["dura"], max((3.2 if tau(c[2]) > .5 else 3.6) * tau(c[2]) for c in h["comp"]), (min(px - q, h["solta"]) + 3) * QUADRO)))
    banco = bytearray(); lugar = {}; envo = {}; volta = set()
    for s, us in sorted(uso.items()):
        gm = max(g for g, _ in us)
        if gm < 1e-4: continue               # nota pedida com volume zero
        for cop in range(4):
            meus = [(g, t) for g, t in us if min(15, round(20 * math.log10(gm / max(g, 1e-6)) / PASSO)) // NIVEIS == cop]
            if not meus: continue
            a0 = gm * 10 ** (-cop * NIVEIS * PASSO / 20); t = max(x[1] for x in meus); Y = []
            rep_ = t > REPETE * 1.25 and all(c[0] < 1000 and not c[2] and A.brr(c[0])[1] for c in s); t = REPETE + .25 if rep_ else t
            v_ = volta_vento(s) if rep_ else 0      # vento (amostras.brr): se a volta do proprio SNES cabe, ela mesma, exata, sem emenda
            if v_: t = 2 * v_ + .2
            for am, tom8, sr, db, ar in s:
                if am >= 1000: Y.append(onda(am - 1000) * a0); continue
                y = nota(am, 2 ** ((tom8 / 8 + A.dados(am)[0]) / 12) / 4096, 99, t, sr, a0 * 10 ** (-db / 20), 0, corta=False); Y.append(y * np.minimum(1, np.arange(len(y)) / 32000 / ATAQUE[ar]) if ar < 15 else y)
            y = np.zeros(max(map(len, Y)));
            for w in Y: y[:len(w)] += w
            if rep_:                      # tira o ataque (0,1 s) e emenda o fim no comeco
                if v_: c = max(1, round(v_ * 13316.75 / 64)); k = round(c * 64 * 32000 / 13316.75); y = np.interp(np.arange(k) * v_ * 32000 / k + v_ * 32000, np.arange(len(y)), y)      # tamanho certo: multiplo de 64 pontos nossos
                else: n1 = int(.1 * 32000); n2 = int(.15 * 32000); y = y[n1 - 0:]; n = len(y) - n2; w = np.linspace(0, np.pi / 2, n2); y = np.concatenate([y[:n2] * np.sin(w) + y[n:n + n2] * np.cos(w), y[n2:n]])
                while v_ and len(y) < 3200: y = np.concatenate([y, y])
                y3 = np.concatenate([y[-3200:], y, y[:3200]])
                y = reduz(y3) * ESC; u = round(3200 * 13316.75 / 32000); y = y[u:u + int((len(y) - 2 * u) // 64) * 64]; b = bytes8(y, 1, alto=True); b = bytes((v + 128) & 255 for v in b); lugar[s, cop] = (len(banco), len(b), gm); banco += b; envo[s, cop] = 1; volta.add((s, cop)); continue
            f = min(len(y), 64); y[-f:] *= np.linspace(1, 0, f); y = reduz(y) * ESC; y = apara(y); b = bytes8(y, 1, alto=True); b = bytes((v + 128) & 255 for v in b); lugar[s, cop] = (len(banco), len(b), gm); banco += b; envo[s, cop] = 1
    pickle.dump(({k: v[1] for k, v in lugar.items()}, {n: collections.Counter(tuple(sorted(h["comp"], key=lambda c: c[3])) for q, k, h in rep[n][0] if h and "seco" not in h) for n in rep}), open(P + "/usobanco.pkl", "wb"))
    print("banco das %d musicas: %d sons, %d copias, %.0f KB" % (len(N), len(uso), len(lugar), len(banco) / 1024)); soma = 0
    for n, z, H, q0, q1, c, por, tipo in L:
        if n in AMB:                      # musica que e so ambiente (vento, zumbido): uma gravacao em volta, no primeiro canal
            b = AMB[n]; D = "%s/m%02d" % (P, n); os.makedirs(D, exist_ok=True); x, _, _ = insere(xgm({}, 2, 600, D), [(0, 0, 1)], 600, 2); XS[n] = x
            open(D + "/b.bin", "wb").write(b + b"\0" * (-len(b) % 256)); open(D + "/t.bin", "wb").write(struct.pack(">H", 1) + struct.pack(">HH", 0, len(b) // 64 | 0x8000)); amb += len(b); print("%2d ambiente: volta de %.2f s, %d KB" % (n, len(b) / TAXA, len(b) // 1024)); continue
        ev, perda = rep[n]; ids = {}; E = []; conta = collections.Counter()
        for q, k, h in ev:                # 63 casas por musica (a outra pagina da tabela virou codigo no motor v19): ficam as mais usadas
            if h and "seco" not in h:
                s = tuple(sorted(h["comp"], key=lambda c: c[3])); gm = next((v[2] for (w, _), v in lugar.items() if w == s), None)
                if gm: l = min(15, round(20 * math.log10(gm / max(h["g"], 1e-6)) / PASSO)); conta[s, l // NIVEIS, l % NIVEIS] += h["g"] ** .5
        cabe = {k for k, _ in conta.most_common(CASAS)}
        for q, k, h in ev:
            if h is None: E.append((q, k, 0)); continue
            s = tuple(sorted(h["comp"], key=lambda c: c[3])); gm = next((v[2] for (w, _), v in lugar.items() if w == s), None)
            if gm is None: continue
            niv = lambda g: min(15, round(20 * math.log10(gm / max(g, 1e-6)) / PASSO)); l = niv(h["g"])
            if "seco" in h:
                ld = niv(h["seco"]) // NIVEIS * NIVEIS + 3
                if l - ld > 1: continue
                l = min(l, ld)
            if (s, l // NIVEIS) not in envo: continue
            if (s, l // NIVEIS, l % NIVEIS) not in cabe and (len(cabe) >= CASAS or "seco" in h):
                v_ = [k_ for k_ in cabe if k_[0] == s and k_[1] == l // NIVEIS]
                if not v_: continue
                l = min((k_[1] * NIVEIS + k_[2] for k_ in v_), key=lambda x: abs(x - l))
            cabe.add((s, l // NIVEIS, l % NIVEIS))
            E.append((q, k, ids.setdefault((s, l // NIVEIS, l % NIVEIS), LUGARES[len(ids)] if len(ids) < len(LUGARES) else 0)))
        E.sort(key=lambda e: (e[0], e[2] != 0)); x, fal, q = insere(z, E, q1, q0); D = "%s/m%02d" % (P, n); os.makedirs(D, exist_ok=True); XS[n] = x; b = bytearray(); on = {}; T = []
        for (s, cop, l), i in ids.items():
            if (s, cop) not in on: a, t, _ = lugar[s, cop]; on[s, cop] = (len(b) // 256, t // 64); b += banco[a:a + t]
            a, t = on[s, cop]; T.append(struct.pack(">HH", a, t | l << 13 | ((s, cop) in volta) << 15))
        open(D + "/b.bin", "wb").write(b or bytes(256)); open(D + "/t.bin", "wb").write(struct.pack(">H", len(T)) + b"".join(T))
        print("%2d %s %.0f a %.0f s; erro %.0f; %s; %d sons %d KB; gravados perdidos %.0f dB%s" % (n, tipo, q0 * QUADRO, q1 * QUADRO, c, por, len(ids), len(b) // 1024, 10 * math.log10(perda + 1e-20), " FALTA" if fal else ""))
    from empacota2 import empacota_todas
    with Pool(8) as Q: XS, tab = empacota_todas(XS, Q)
    for n, m in XS.items(): open("%s/m%02d/m.bin" % (P, n), "wb").write(m); soma += len(m)
    open(P + "/timbres.bin", "wb").write(tab); print("partituras: %.0f KB + tabela de timbres %.0f KB (%d); ambientes %.0f KB" % (soma / 1024, len(tab) / 1024, len(tab) // 32, amb / 1024))

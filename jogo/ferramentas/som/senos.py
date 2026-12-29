"""Receitas de ondas puras: os 4 operadores do canal tocam lado a lado (algoritmo 7), cada um num tom de verdade da amostra e com a sua propria queda.
timbre_auto.py supoe que os tons de um instrumento sao 1, 2, 3... vezes a nota. Num sino (amostra 39) eles sao 1,47 2,17 3,0 3,95 5,0; na 32, 0,5 1 2; e a receita saia metalica com uma nota de erro que nao via isso.
Aqui a conta parte do espectro da amostra, sem supor nada, e as duas receitas tocam a mesma nota (0,8 s, do ataque em diante) e sao comparadas com o som do SNES pela regua do ouvido (efeitos_md.ouvido).
Fica a melhor no instrumento todo. python senos.py PASTA_DAS_NOTAS  -> atualiza timbres_auto.json"""
import sys, os, json, math, pickle, glob, collections, numpy as np; AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, AQUI + "/.."]
import notas_rom, amostra16, amostras as A, timbre_auto as TA; from efeitos_md import ouvido, carater, FB
SEG = .8; F2 = 53267        # o passo do chip: a realimentacao depende dele
def onda_snes(am, tom, seg):
    d = A.dados(am); passo = 2 ** ((tom + d[0]) / 12) / 4096; return A.nota(am, passo, 99, seg, 0, 1., 0, corta=False), 32000 * passo * d[1]
def receita(am, tom):
    """(receita no formato de timbres_auto.json, parte da energia que as 4 ondas cobrem)"""
    y, hz = onda_snes(am, tom, 1.3); w = np.hanning(32000); N = 1 << 18; q = np.fft.rfftfreq(N, 1 / 32000); S = sum(abs(np.fft.rfft(y[i:i + 32000] * w, N)) ** 2 for i in (0, 8000)) * 2 / ((w ** 2).sum() * N); W = S * TA.ouvido(q) ** 2; W[(q < 40) | (q > 9000)] = 0; tot = W.sum(); r = []
    if tot <= 0: return None
    for _ in range(10):
        i = int(W.argmax()); k = (q > q[i] * .985 - 2) & (q < q[i] * 1.015 + 2); s = float(W[k].sum() / tot)
        if s < .002: break
        r.append((float((q[k] * S[k]).sum() / S[k].sum() / hz), s)); W[k] = 0
    melhor = None
    for b in np.arange(.25, 2.01, .0025):          # a nota do canal: a que poe multiplos inteiros (ou 1/2) mais perto dos tons que mais se ouvem
        c = []
        for f, s in r:
            m = min([.5] + list(range(1, 16)), key=lambda m: abs(math.log2(f / b / m))); c.append((s * max(0., 1 - (1200 * math.log2(f / b / m) / 45) ** 2), m, f, s))
        c.sort(key=lambda z: -z[0]); u = []
        for z in c:
            if len(u) < 4 and z[0] > 0 and z[1] not in [v[1] for v in u]: u.append(z)
        v = sum(z[0] for z in u)
        if melhor is None or v > melhor[0] + 1e-6: melhor = (v, float(b), u)
    v, b, u = melhor
    if not u: return None
    u.sort(key=lambda z: z[1]); fs = [z[2] * hz for z in u]; todos = sorted(f * hz for f, _ in r); dist = min([b_ - a_ for a_, b_ in zip(todos, todos[1:])] + [170.]); n = int(min(.08, max(.024, 4 / max(dist, 1.))) * 32000); J = np.hanning(n); z = np.concatenate([np.zeros(n // 2), y, np.zeros(n)]); port, envs = [], []
    for o in range(4):
        if o >= len(u): port.append([o, 127]); envs.append([0, 0, 0]); continue
        e = np.exp(-2j * np.pi * fs[o] * np.arange(n) / 32000) * J; a = np.array([abs((z[i:i + n] * e).sum()) for i in range(0, len(y) - n // 2, 256)]) * 2 / J.sum(); db = 20 * np.log10(a + a.max() * 1e-3 + 1e-9); _, d1, sl, d2, niv = TA.curva(db, hz * b); port.append([o, max(-90, min(127, round(-(db.max() + niv - 20 * math.log10(A.dados(am)[2])) / .75)))]); envs.append([int(d1), int(sl), int(d2)])
    usa = sum(z[3] for z in u); alvo = TA.alvo(am, tom)
    return dict(alg=7, hz=float(hz * b), fb=0, mul=[0 if z[1] == .5 else int(z[1]) for z in u] + [1] * (4 - len(u)), dt=0, port=port, mod=[], env=[alvo["sobe"], 0, 0, 0], envs=envs, cents=round(1200 * math.log2(b), 1), larg=0., brilho=0., senos=1, sopro=round(10 * math.log10(max(1e-3, 1 - usa) / max(usa, 1e-3)), 1)), v
def soa(r, hz, seg):
    """a nota no chip, com as quedas de cada operador"""
    n = int(seg * F2); t = np.arange(n) / F2; w = 2 * np.pi * hz * 2 ** (r["cents"] / 1200) * t; tl = [999.] * 4; hz_ = r["hz"]
    for o, v in r["port"] + r["mod"]: tl[o] = v if v < 127 else 999.
    a = []
    for o, (d1, sl, d2) in enumerate(r["envs"]): r1, r2 = float(TA.taxa(d1, hz_)), float(TA.taxa(d2, hz_)); S = sl * 3.; q = np.minimum(r1 * t, S) + r2 * np.maximum(0, t - S / r1) if S and r1 else r2 * t; a.append(10 ** (-(tl[o] * .75 + q) / 20))
    m = [.5 if v == 0 else v for v in r["mul"]]; al = r["alg"]; s1 = np.sin(w * m[0]) * a[0]
    if r["fb"]:
        g = TA.KFB * 2. ** (r["fb"] - 7) / 2; b = (w * m[0]).tolist(); a0 = a[0].tolist(); y1 = y2 = 0.; out = []; sn = math.sin
        for i in range(n): v = sn(b[i] + g * (y1 + y2)) * a0[i]; y2, y1 = y1, v; out.append(v)
        s1 = np.array(out)
    K = TA.K8; S = lambda k, mod: np.sin(w * m[k] * (1 + (r["dt"] * .0012 if k > 1 else 0)) + K * mod) * a[k]; s2 = S(1, s1 if al in (0, 3, 4, 5, 6) else 0); s3 = S(2, (s2 if al in (0, 2) else 0) + (s1 + s2 if al == 1 else 0) + (s1 if al == 5 else 0)); s4 = S(3, (s3 if al <= 4 else 0) + (s1 if al == 2 else 0) + (s2 if al == 3 else 0) + (s1 if al == 5 else 0))
    y = s4 + (s2 if al >= 4 else 0) + (s3 if al >= 5 else 0) + (s1 if al == 7 else 0); at = r["env"][0]; y = y * np.minimum(1, t / (2 * at)) if at > .008 else y; k = int(seg * FB); return np.interp(np.arange(k) / FB, t, y)
def mede(r, am, tom):
    x, hz = onda_snes(am, tom, SEG)
    if x.std() < 1e-9: return None
    u = np.nonzero(abs(x) > abs(x).max() * .003)[0]; x = x[:max(3200, int(u.max()) + 1)]; y = soa(r, hz, len(x) / 32000); return float(ouvido(x * 2000 / x.std(), y * 2000 / (y.std() + 1e-9)))
def alvo_de(am, tom):
    """o que a nota tem de soar: o carater dela no SNES e os harmonicos"""
    x, hz = onda_snes(am, tom, SEG)
    if x.std() < 1e-9: return None
    u = np.nonzero(abs(x) > abs(x).max() * .003)[0]; x = x[:max(3200, int(u.max()) + 1)]; a = TA.alvo(am, tom); T = a["P"][:60].mean(0); return hz, len(x) / 32000, carater(x * 2000 / x.std(), 32000), T, a["hz"], a["sobe"]
def compara(C0, y):
    (E0, T0), (E1, T1) = C0, carater(y, FB); n = min(len(E0), len(E1)); E0, T0, E1, T1 = (v[:n] for v in (E0, T0, E1, T1)); piso = E0.max() - 45; e0, e1 = np.maximum(E0, piso), np.maximum(E1, piso); alto = e0 > piso + 15
    e1 = np.maximum(e1 + np.clip(np.median((e0 - e1)[alto]) if alto.any() else 0, -6, 6), piso); w = np.maximum(e0, e1) - piso; w = w / (w.sum() + 1e-9); return min(float((w * (abs(e0 - e1[k]) + .5 * np.minimum(abs(T0 - T1[k]), 25))).sum()) for d in (-1, 0, 1, 2) for k in [np.clip(np.arange(n) + d, 0, n - 1)])
def nota(r, V):
    """ouvido + erro nos harmonicos: o ouvido, em faixas de 1/3 de oitava, nao ve um tom na posicao errada dentro da faixa; os harmonicos veem"""
    hz, seg, C0, T, hza, _ = V; y = soa(r, hz, seg); s = y.std()
    if s < 1e-9 or not np.isfinite(s): return 99., 1.
    o = compara(C0, y * 2000 / s); m = 53267 // 2; N = 4096; i0 = min(len(y) - 1, int(.03 * FB)); z = y[i0:i0 + int(.45 * FB)]; q = np.fft.rfftfreq(1 << 16, 1 / FB); P = abs(np.fft.rfft(z * np.hanning(len(z)), 1 << 16)) ** 2; h = np.round(q / hza).astype(int); H = len(T); P = np.bincount(np.clip(h, 0, H + 1), P, H + 2)[1:H + 1] + 1e-9; return o + .7 * float(TA.erro(P[None], T, hza)[0]), o
def muda(r, R):
    """uma receita vizinha"""
    r = json.loads(json.dumps(r)); po = [o for o, v in r["port"]]; mo = [o for o, v in r["mod"]]
    for _ in range(R.choice((1, 1, 2, 3))):
        k = R.random()
        if k < .22: o = R.randrange(4); r["mul"][o] = max(0, min(15, r["mul"][o] + R.choice((-2, -1, -1, 1, 1, 2)))) if R.random() < .7 else R.randrange(16)
        elif k < .45 and mo: i = R.randrange(len(mo)); r["mod"][i][1] = max(0, min(127, r["mod"][i][1] + round(R.gauss(0, 7))))
        elif k < .60 and len(po) > 1: i = R.randrange(len(po)); r["port"][i][1] = min(127, r["port"][i][1] + round(R.gauss(0, 6)))
        elif k < .70: r["fb"] = max(0, min(7, r["fb"] + R.choice((-2, -1, 1, 2))))
        elif k < .76:
            al = R.choice((0, 1, 2, 3, 4, 5, 6, 7)); tl = dict(map(tuple, r["mod"])); pt = dict(map(tuple, r["port"])); r["alg"] = al; g = min(pt.values()); r["port"] = [[o, pt.get(o, g + R.randrange(0, 20))] for o in TA.PORT[al]]; r["mod"] = [[o, tl.get(o, R.randrange(20, 60))] for o in range(4) if o not in TA.PORT[al]]; po = [o for o, _ in r["port"]]; mo = [o for o, _ in r["mod"]]
        else:
            o = R.randrange(4); e = r["envs"][o]; j = R.randrange(3)
            if j == 1: e[1] = max(0, min(14, e[1] + R.choice((-3, -1, 1, 3)))); e[0] = e[0] or 12
            else: e[j] = max(0, min(31, e[j] + R.choice((-4, -2, -1, 1, 2, 4))))
            if not e[0]: e[1] = 0
    return r
def na_altura(r, am, tom, V, velha):
    """a mesma receita em outra altura: muda so a frequencia do canal; o volume geral segue o da receita que ja havia (quem o acerta e o 1o harmonico)"""
    return dict(r, hz=V[0] * 2 ** (r["cents"] / 1200), env=[V[5], 0, 0, 0])
def nivela(r, V, am, tom):
    """acerta o volume das portadoras: a mesma forca que a amostra tem, como se ouve"""
    x, hz = onda_snes(am, tom, V[1]); y = soa(r, hz, V[1]) * A.dados(am)[2]; f = lambda z, t: (lambda P, q: float((P * TA.ouvido(np.maximum(q, 60)) ** 2).sum()))(abs(np.fft.rfft(z[:int(.4 * t)], 1 << 16)) ** 2 / t ** 2, np.fft.rfftfreq(1 << 16, 1 / t)); d = round(10 * math.log10(f(y, FB) / f(x, 32000)) / .75); return dict(r, port=[[o, v + d if v < 127 else 127] for o, v in r["port"]])
def apura(k):
    """busca com o ouvido de juiz: parte da receita de hoje e da de ondas puras, em duas alturas do instrumento"""
    am, Z, velhas, n = k; import random; R = random.Random(am)
    try:
        V = {z: alvo_de(am, z) for z in Z}; V = {z: v for z, v in V.items() if v}; c = lambda r: np.mean([nota(na_altura(r, am, z, V[z], None), V[z])[0] for z in list(V)[:2]]); z0 = Z[0]; ini = [velhas[z0]] + [s[0] for s in [receita(am, z0)] if s]; P = sorted(((c(r), i, r) for i, r in enumerate(ini)), key=lambda q: q[0]); g0 = P[0][0]; i = 10
        for g in range(n):
            pai = P[min(len(P) - 1, int(abs(R.gauss(0, 2.2))))][2]; r = muda(pai, R); i += 1; P.append((c(r), i, r)); P.sort(key=lambda q: q[0]); P = P[:10]
        b = P[0][2]; r = {}
        for z in V: r[z] = nivela(na_altura(b, am, z, V[z], None), V[z], am, z)
        return am, {z: (nota(velhas[z], V[z]), nota(r[z], V[z]), r[z]) for z in V}, g0, P[0][0]
    except Exception: import traceback; return am, traceback.format_exc()[-400:], 0, 0
if __name__ == "__main__":
    from multiprocessing import Pool; NT = sys.argv[1]; B = json.load(open(TA.ARQ)); peso = collections.Counter(); voltas = int(os.environ.get("VOLTAS", "500"))
    for f in glob.glob(NT + "/notas_*.pkl"):
        for x in pickle.load(open(f, "rb"))[0]:
            if not x.ruido and x.am not in A.SEM_ALTURA: peso[x.am, notas_rom.ZONA(x.tom)] += 1
    L = []; k_ = lambda a, z: "%d %d cheio" % (a, z)
    for am in sorted({a for a, _ in peso}):
        Z = sorted((z for a, z in peso if a == am and B.get(k_(a, z))), key=lambda z: -peso[am, z])
        if Z and B[k_(am, Z[0])]["larg"] < 20 and not B[k_(am, Z[0])].get("ouvido"): L.append((am, Z, {z: B[k_(am, z)] for z in Z}, voltas))      # as batidas (larg >= 20) sao gravadas
    L.sort(key=lambda l: -len(l[1])); n = 0
    with Pool(8) as p:
        for am, r, _, _ in p.imap_unordered(apura, L, 1):
            if isinstance(r, str) or not r: print("amostra", am, r); continue
            W = sum(peso[am, z] for z in r); m = lambda i, j: sum(peso[am, z] * v[i][j] for z, v in r.items()) / W; troca = m(1, 0) < m(0, 0) - 1.5 and m(1, 1) < m(0, 1); q = next(iter(r.values()))[2]
            print("amostra %3d %s: com harmonicos %.1f -> %.1f, so ouvido %.1f -> %.1f; %d alturas, %d notas; alg %d fb %d mul %s" % (am, "TROCA" if troca else "fica ", m(0, 0), m(1, 0), m(0, 1), m(1, 1), len(r), W, q["alg"], q["fb"], q["mul"]), flush=True)
            if troca:
                for z, v in r.items():
                    velha = B[k_(am, z)]; B[k_(am, z)] = dict(v[2], ouvido=round(v[1][1], 1), erro=round(v[1][1] / 2, 2), harm=velha["harm"], larg=velha["larg"] if v[2]["dt"] else 0., sopro=velha.get("sopro")); n += 1
    # erro = metade da nota do ouvido, a mesma escala dos outros: a conta antiga dava quase zero para sons que ela nem entendia (9, 33 e 38), e eles iam sempre para o sintetizador
    if "SO_VE" not in os.environ: json.dump(B, open(TA.ARQ + ".tmp", "w")); os.replace(TA.ARQ + ".tmp", TA.ARQ)
    print(n, "receitas trocadas")

"""Musica inteira em ondas puras. O sino de Leene (musica 18, amostra 39) sao 4 notas, e os tons de cada uma nao sao 1, 2, 3 vezes a nota: sao 1,46 2,17 3,0 3,95 5,0 6,1.
A receita comum do sintetizador (um canal por nota, tons multiplos) erra esses tons e soa metalica; a gravacao em 8 bits chia quando o sino vai sumindo.
O sintetizador tem 6 canais de 4 ondas, e cada onda tem volume, queda e tecla so dela: sao 24 ondas. Aqui cada altura da musica recebe 24 / alturas ondas, nos tons que mais se ouvem dela na amostra.
As 4 ondas de um canal so podem ficar em multiplos inteiros (1 a 15, ou 1/2) de um tom de base: a conta procura a divisao das 24 em canais que menos desafina (o canal 3 aceita 4 tons soltos).
O volume de cada onda no tempo sai da propria nota do SNES (amostra, queda e eco); a queda do chip leva a maior parte e o volume e retocado quando a diferenca passa de RETOCA dB."""
import sys, os, math, random, collections, numpy as np; AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, AQUI + "/.."]
import amostras as A, timbre_auto as TA
QUADRO = 1 / 59.9228; MULS = [.5] + list(range(1, 16)); RETOCA = float(os.environ.get("RETOCA", "1.2")); FUNDO_DB = 57.; DEGRAU, PISO, CALA = eval(os.environ.get("LADEIRA", "(3.2,.6,(4.,2.))"))
def sinal(x, seg):
    """a nota sozinha, com o eco do SNES, em amplitude da amostra (volume 1)"""
    y = A.nota(x.am, 2 ** ((x.tom + A.dados(x.am)[0]) / 12) / 4096, min(x.dura, x.fim - x.t), seg, x.a2 & 31, 1., 0, corta=False, exata=True); E = x.E
    if not (x.eco and E["liga"] and E["d"]): return y
    D = round(E["d"] * 32000); fir = np.array(E["fir"])[::-1]; n = len(y); buf = np.zeros(n + D); s = np.zeros(n)
    for a in range(0, n, D):
        b = min(n, a + D); w = np.convolve(buf[max(0, a - 7):b], fir)[:b - max(0, a - 7)][-(b - a):] if a else np.convolve(buf[:b], fir)[:b]      # o que entrou ha D amostras
        s[a:b] = w; buf[a + D:b + D] = y[a:b] + E["fb"] * w
    return y + s * E["ev"][0] / (E["mv"][0] or 1)
def tons(am, tom, m):
    """os m tons que mais se ouvem na nota: [(Hz, peso)]"""
    y = A.nota(am, 2 ** ((tom + A.dados(am)[0]) / 12) / 4096, 99, 1.6, 0, 1., 0, corta=False); w = np.hanning(32000); N = 1 << 18; q = np.fft.rfftfreq(N, 1 / 32000); S = sum(abs(np.fft.rfft(y[i:i + 32000] * w, N)) ** 2 for i in (0, 9000, 18000)); W = S * TA.ouvido(q) ** 2; W[(q < 40) | (q > 12000)] = 0; tot = W.sum(); r = []
    for _ in range(m): i = int(W.argmax()); k = (q > q[i] * .985 - 2) & (q < q[i] * 1.015 + 2); r.append((float((q[k] * S[k]).sum() / S[k].sum()), float(W[k].sum() / tot))); W[k] = 0
    return r
def base(f, p):
    """melhor tom de base para um grupo de tons: (desafinacao pesada, base, multiplos)"""
    M = np.array(MULS); B = (f[:, None] / M[None]).ravel(); B = B[(B > 20) & (B < 6000)]; R = np.log2(f[None] / B[:, None]); k = np.abs(R[:, :, None] - np.log2(M)[None, None]).argmin(2); d = 1200 * (R - np.log2(M)[k]); c = (d * p).sum(1) / p.sum(); d = d - c[:, None]; e = (np.minimum(abs(d), 60) ** 1.5 * p ** .5).sum(1); j = int(e.argmin()); return float(e[j]), float(B[j] * 2 ** (c[j] / 1200)), [MULS[i] for i in k[j]], d[j]
def divide(F, P, solto, fica, voltas=9000):
    """reparte as ondas em 6 canais de 4; o canal `solto` nao tem restricao, e fica com as ondas `fica`"""
    R = random.Random(7); n = len(F); C = 6; o = [i for i in range(n) if i not in fica]; R.shuffle(o); o[4 * solto:4 * solto] = fica; G = [o[4 * i:4 * i + 4] for i in range(C)]; mem = {}; livres = [c for c in range(C) if c != solto]
    def e(i, g):
        if i == solto: return 0.
        k = tuple(sorted(g))
        if k not in mem: mem[k] = base(F[list(k)], P[list(k)])[0]
        return mem[k]
    E = [e(i, g) for i, g in enumerate(G)]; melhor = sum(E), [list(g) for g in G]; tot = sum(E)
    for v in range(voltas):
        a, b = R.sample(livres, 2); i, j = R.randrange(4), R.randrange(4); ga, gb = list(G[a]), list(G[b]); ga[i], gb[j] = gb[j], ga[i]; ea, eb = e(a, ga), e(b, gb); d = ea + eb - E[a] - E[b]; T = 60 * (1 - v / voltas) ** 2 + .5
        if d < 0 or R.random() < math.exp(-d / T):
            G[a], G[b] = ga, gb; E[a], E[b] = ea, eb; tot += d
            if tot < melhor[0] - 1e-6: melhor = tot, [list(g) for g in G]
    return melhor[1]
def escreve(X, Chip, laco, fim, CHEIO, BASE):
    """X = notas ja preparadas (toca_md.prepara). Devolve {quadro: [ordens do chip]}"""
    alt = sorted({(x.am, round(float(x.tom), 2)) for x in X}); m = 24 // len(alt); O = [(k, f, w) for k in alt for f, w in tons(k[0], k[1], m)]; O = O + [(None, 1000., 1e-9)] * (24 - len(O)); F = np.array([f for _, f, _ in O]); P = np.array([w for *_, w in O]); lugar = {}; canal = {}
    # quem segura a cauda: as 4 ondas mais fortes no fim da nota vao juntas no canal 3 (o de tons soltos). Cada canal que soa baixinho poe o zumbido dele; com a cauda num so, os outros 5 calam cedo
    fim_ = []
    for i, (k, f, w) in enumerate(O):
        x = next((x for x in X if k and (x.am, round(float(x.tom), 2)) == k), None); y = sinal(x, 2.2)[int(1.5 * 32000):int(2. * 32000)] if x else np.zeros(16000); fim_.append(abs((y * np.hanning(len(y)) * np.exp(-2j * np.pi * f * np.arange(len(y)) / 32000)).sum()) * float(TA.ouvido(f)))
    G = divide(F, P, 2, [int(i) for i in np.argsort(fim_)[::-1][:4]])
    for c, g in enumerate(G):
        if c == 2: canal[c] = None; [lugar.__setitem__(i, (c, o, F[i], 1)) for o, i in enumerate(g)]; continue
        _, b, mu, d = base(F[g], P[g]); canal[c] = b; [lugar.__setitem__(i, (c, o, b, mu[o])) for o, i in enumerate(g)]
    erro = [abs(1200 * math.log2(lugar[i][2] * lugar[i][3] / F[i])) for i in range(24)]; print("ondas puras: %d alturas, %d ondas cada, cobrem %s da energia; desafinacao media %.1f, maior %.1f centesimos" % (len(alt), m, [round(sum(w for k, _, w in O if k == a), 2) for a in alt], np.average(erro, weights=P), max(erro)))
    pr = collections.defaultdict(list); [pr[x.am, round(float(x.tom), 2)].append(x) for x in X]; ac = collections.defaultdict(list); regs = {}; notas = []; soma = collections.defaultdict(lambda: np.zeros(fim + 1))
    for k, L in pr.items():
        L.sort(key=lambda x: x.q); x = L[0]; seg = max(min((y.q if y else fim + 60) - a.q, 300) for a, y in zip(L, L[1:] + [None])) * QUADRO + .1; y = sinal(x, seg); idx = [i for i in range(24) if O[i][0] == k]; fs = sorted(F[idx]); dist = min([b - a for a, b in zip(fs, fs[1:])] + [200.]); n = int(min(.06, max(.02, 3 / dist)) * 32000); J = np.hanning(n); z = np.concatenate([np.zeros(n // 2), y, np.zeros(n)])
        for i in idx:
            c, o, b, mu = lugar[i]; e = np.exp(-2j * np.pi * F[i] * np.arange(n) / 32000) * J; a = np.array([abs((z[j:j + n] * e).sum()) for j in range(0, len(y), 256)]) * 2 / J.sum(); a[:n // 512 + 1] = np.maximum(a[:n // 512 + 1], a[n // 512 + 1])       # a janela borra o ataque
            db = 20 * np.log10(np.maximum(a, 1e-5 * max(a.max(), 1e-9))); i0 = int(db.argmax()); u = np.arange(i0, min(len(db), i0 + 250)); u = u[db[u] > db.max() - 32]; reta = np.polyfit(u * .008, db[u], 1) if len(u) > 20 else (-20., db.max()); d2 = max(1, TA.ritmo(max(1., -reta[0]) * .97, b)); topo = float(min(db.max() + 2, reta[1])); regs[c, o] = (0, 0, d2, mu); r2 = float(TA.taxa(d2, b))      # uma reta so: com o joelho (D1, SL, D2) o menor erro de ritmo do chip vira 10 dB no fim da nota
            t = (np.arange(int(seg / QUADRO)) + .5) * QUADRO; alvo = np.interp(t, np.arange(len(db)) * .008, db); chip = topo - r2 * t
            for x, prox in zip(L, L[1:] + [None]):
                v = max(float(x.vol[:4].max()), 1e-9); q1 = min((prox.q if prox else fim), x.q + len(t), fim); N = max(0, q1 - x.q); cheio = BASE * .75 + 20 * math.log10(CHEIO / v); pede = cheio - alvo[:N]      # pede = quantos dB abaixo do maximo do chip cada quadro devia soar
                notas.append((c, o, x.q, cheio - topo, r2 * t[:N], pede, alvo[:N] < topo - FUNDO_DB)); soma[c][x.q:q1] += (256 * 10 ** (-pede / 20)) ** 2 / 2
    # o conversor do chip (9 bits) soma DEGRAU passos fixos para o lado do sinal: som baixo sai mais alto do que se pediu e com zumbido, e a cauda do sino nao descia (ate 9 dB a mais, medido). O volume do canal inteiro
    # desce o que o degrau vai somar; quando o pedido fica menor que o proprio degrau, o canal cala
    rms = {c: np.sqrt(s) for c, s in soma.items()}; menos = {c: 20 * np.log10(np.maximum(s, .1) / np.maximum(s - DEGRAU, PISO)).clip(0) for c, s in rms.items()}
    for c, o, q0_, comeca, cai, pede, sumiu in notas:
        ac[q0_].append((c, o, round(comeca / .75), True)); mudo = False; dif = 0.
        for d in range(3, len(pede)):
            q = q0_ + d
            if sumiu[d] or rms[c][q] < CALA[c == 2]:
                if not mudo: ac[q].append((c, o, 127, False)); mudo = True
                continue
            tl = pede[d] + menos[c][q] - cai[d]; r = comeca - tl
            if abs(r - dif) > RETOCA and (d + 5 * c + o) % 4 == 0 or mudo: ac[q].append((c, o, round(tl / .75), False)); dif = r; mudo = False
    c = Chip(); tecla = collections.Counter(); op = lambda ch, o, reg, v: c.op(ch, o, reg, v)
    def inicio():
        c.cache.clear(); c.ym(0, 0x22, 0); c.ym(0, 0x27, 0x40); c.ym(0, 0x2B, 0)
        for h in range(6):
            c.tecla(h, tecla[h]) if tecla[h] else c.tecla(h, 0); c.ym(h // 3, 0xB0 + h % 3, 7); c.ym(h // 3, 0xB4 + h % 3, 0xC0)
            for o in range(4):
                if (h, o) in regs: d1, sl, d2, mu = regs[h, o]; [op(h, o, a, v) for a, v in ((0x30, 0 if mu == .5 else mu), (0x50, 31), (0x60, d1), (0x70, d2), (0x80, sl << 4 | 5))]
                if not tecla[h] >> o & 1: op(h, o, 0x40, 127)
            if h == 2: [c.altura(2, F[G[2][o]], (o,)) for o in range(4)]
            else: c.altura(h, canal[h], (0, 1, 2, 3))
        for k in range(4): c.psg(0x9F | k << 5)
    na_volta = {(a[0], a[1]) for a in ac.get(laco, []) if a[3]}      # a nota que cai no ponto da repeticao: a tecla dela solta um quadro antes do fim, senao ela so batia na primeira volta (o motor nao repete ordem que nao muda nada)
    for q in sorted(set(ac) | {0, laco, fim - 1}):
        if q >= fim: break
        c.q = q
        if q == fim - 1:
            for ch in sorted({h for h, _ in na_volta}): tecla[ch] &= ~sum(1 << o for h, o in na_volta if h == ch); c.tecla(ch, tecla[ch])
        if q in (0, laco): inicio()
        novas = [a for a in ac[q] if a[3]]
        for ch in sorted({a[0] for a in novas}): masc = sum(1 << a[1] for a in novas if a[0] == ch); c.tecla(ch, tecla[ch] & ~masc)
        for ch, o, v, _ in ac[q]: op(ch, o, 0x40, max(0, min(127, v)))
        for ch in sorted({a[0] for a in novas}): masc = sum(1 << a[1] for a in novas if a[0] == ch); tecla[ch] |= masc; c.tecla(ch, tecla[ch])
    return c.saida

"""Compara uma musica voz por voz, instrumento por instrumento: volume, harmonicos, duracao e lado. Acha timbre e equilibrio errados que a mistura esconde.
Antes: gravar_original.py N segundos V (para cada voz V) e, com VOZES=V, musica.py N + comparar_som.mega -> out/md_NN_V.npy (ja com o filtro).
Uso: python ferramentas/comparar_vozes.py <musica> [prefixo do npy]   -> tabela e out/harmonicos_NN.json"""
import json, sys, wave
import numpy as np
n, PRE = int(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "out/md_%02d_" % int(sys.argv[1]); sys.argv = sys.argv[:1]
import musica as M
from partitura import Musica
from comparar_som import le
m = Musica(n); ritmo = next(e[3][0] for e in m.vozes[0] if e[1] == "cmd" and e[2] == 0xF0); T = M.tique(n, ritmo); H = 14; ATE = 57
arq_ = M.RAIZ / ("ferramentas/receitas/%02d.json" % n); REC = json.loads(arq_.read_text()) if arq_.exists() else None
if REC: ATE = REC["ate"]
SOLO = [int(v) for v in REC["solo"]] if REC else range(8)      # vozes gravadas sozinhas; as que repetem a partitura de outra vao junto com ela
db = lambda x: 20 * np.log10(np.maximum(x, 1e-3)); guarda = {}


def base(vozes):
    """Instante do tique 0: em cada voz, onde o som comeca menos onde a primeira nota devia estar (mediana). Errar por uma nota repetida da tudo por certo e mede a nota vizinha."""
    r = []
    for x, f, N in vozes:
        y = abs(x).max(1)
        if REC: y[:int(.15 * f)] = 0       # estalo da partida do motor
        if N and y.max() > 100: r.append(np.argmax(y > max(30, y[:int(f * 3 + N[0][0] * T * f)].max() * .08)) / f - N[0][0] * T)
    return float(np.median(r))


def atraso(vozes, base, n_s=7):
    """Instante real de cada nota menos o previsto, a cada 7 s: onde a frequencia das notas mais sobe, com as vozes 0 a 5 juntas. O motor do SNES nao anda reto (na musica 6 atrasa 0,17 s em 56 s): um ajuste unico mede o pedaco errado da nota."""
    C, t0 = [], []
    for x, f, N in vozes:
        x = x.mean(1); W = int(.016 * f)
        for p, z in zip([None] + N, N):
            if z.bateria or z[0] * T > ATE or p is not None and p[2] == z[2] and z[0] - p[0] - p[1] < 12: continue
            e = []
            for t in np.arange(-.3, .3, .004) + z[0] * T + base:
                s = x[max(0, int(t * f)):][:W]; e.append(abs((s * np.hanning(W) * np.exp(-2j * np.pi * z[2] * np.arange(W) / f)).sum()) / W if len(s) == W else 0)
            e = np.log(np.array(e) + 20); d = np.maximum(0, e[4:] - e[:-4]); C.append(np.append(d, np.zeros(4)) / (d.max() + .3)); t0.append(z[0] * T)
    C, t0, X, Y, ant = np.array(C), np.array(t0), [], [], None
    for a in range(0, ATE, n_s):
        r = C[(t0 >= a) & (t0 < a + n_s)]
        if len(r) < 8: continue
        r = r.mean(0); r = r if ant is None else np.where(abs(np.arange(len(r)) - ant) < 18, r, 0); ant = r.argmax(); X.append(a + n_s / 2); Y.append(base + ant * .004 - .3 + .016)
    return lambda t: float(np.interp(t, X, Y)), Y


if __name__ == "__main__":
    S_, M_ = ([(*(le("out/snes_%02d_%d.wav" % (n, v)) if q == "S" else (np.load(PRE + "%d.npy" % v), 44100)), M.notas(m, v)) for v in (SOLO if REC else range(6))] for q in "SM")
    (oa, Ya), (ob, Yb) = atraso(S_, base(S_)), atraso(M_, base(M_))
    print("atraso a cada 7 s: SNES", *("%.3f" % y for y in Ya), "| MD", *("%.3f" % y for y in Yb))
    for v in SOLO:
        if not M.notas(m, v): continue
        a, fa = le("out/snes_%02d_%d.wav" % (n, v)); b = np.load(PRE + "%d.npy" % v); fb = 44100; fim = min(len(a) / fa, len(b) / fb) - 2
        N = [x for x in M.notas(m, v) if x[0] * T < fim]
        if not N: continue
        g = {}
        for k, x in enumerate(N): g.setdefault(("P" if x.bateria else "") + hex(x[3]), []).append((x, (N[k + 1][0] if k + 1 < len(N) else x[0] + 99) - x[0]))
        for i, X in g.items():
            r = {}
            for q, x, f, o in (("S", a, fa, oa), ("M", b, fb, ob)):
                P, h, E, c, h2 = 0, np.zeros(H), [], 0, np.zeros(H)
                for z, livre in X:
                    t = z[0] * T; t += o(t); d = min(z[1], livre) * T
                    if t < 0 or t + .5 > len(x) / f: continue
                    y = x[int(t * f):int((t + min(d, .5)) * f)]; P += (y ** 2).sum() / f; c += 1
                    s = x[int(t * f):int((t + .4) * f)].mean(1); k = int(.02 * f); E.append((s[:len(s) // k * k].reshape(-1, k) ** 2).mean(1)[:18])
                    if d >= .09:
                        for c0, alvo in ((.01, h), (.2, h2)):      # comeco da nota e 0,2 s depois
                            W = int(min(d - .02 - c0, .12) * f)
                            if W < .06 * f: continue
                            y = x[int((t + c0) * f):][:W].mean(1) * np.hanning(W); F = abs(np.fft.rfft(y, 4 * W)) ** 2; p = np.fft.rfftfreq(4 * W, 1 / f)
                            alvo += [F[abs(p - z[2] * j) < min(z[2] * .4, 60)].sum() / W / W for j in range(1, H + 1)]
                r[q] = P, (h, h2), np.sqrt(np.mean(E, 0)), [np.sqrt((x[:, l] ** 2).mean()) for l in (0, 1)]
            (Pa, ha, Ea, la), (Pb, hb, Eb, lb) = r["S"], r["M"]; (pa, pa2), (pb, pb2) = ([10 * np.log10(h / max(y[0].max(), 1e-9) + 1e-6) for h in y] for y in (ha, hb))
            hz = float(np.median([z[2] for z, _ in X])); print("voz %d %-6s amostra %2d n=%3d %4.0f Hz | volume %.2f | lado %+.1f %+.1f dB" % (v, i, X[0][0].amostra, len(X), hz, np.sqrt(Pb / Pa), db(la[0] / la[1]), db(lb[0] / lb[1])))
            
            for nome, p, q in (("no comeco", pa, pb), ("0,2 s depois", pa2, pb2)):
                if p.max() > -50: print("     harmonicos %-12s S" % nome, *("%3d" % x for x in p), "\n                             M", *("%3d" % x for x in q))
            f3 = lambda x: "%3d" % x if np.isfinite(x) else "  -"         # voz que nao soou de um dos lados (a 12): nao derruba a conferencia
            print("     volume/20ms S", *(f3(x) for x in db(Ea / max(Ea.max(), 1e-12))[:16]), "\n                 M", *(f3(x) for x in db(Eb / max(Eb.max(), 1e-12))[:16]))
            guarda["%d %s" % (v, i)] = dict(amostra=X[0][0].amostra, n=len(X), hz=hz, harm=pa.tolist(), tarde=pa2.tolist(), volume=float(np.sqrt(Pb / Pa)), harmM=pb.tolist(), env=[float(x) for x in Ea / Ea.max()], envM=[float(x) for x in Eb / Eb.max()])
    json.dump(guarda, open("out/harmonicos_%02d.json" % n, "w"))

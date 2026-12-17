"""RECEITA DE MUSICA: um comando do SNES ate a conferencia, do jeito aprovado na Feira. Vale para toda musica nova.
Uso: python ferramentas/receita.py N [volume com que o jogo a chama, 0 a 255]
 1. grava do SNES a musica inteira e cada voz sozinha (so na primeira vez);  2. reparte as vozes: canal inteiro para as mais fortes, bateria e som de uma batida so gravados da ROM;
 3. acha o timbre de cada instrumento pelos harmonicos da gravacao;  4. acerta volume e afinacao de cada voz;  5. passa no padrao.py e monta o audio alternado.
As escolhas ficam em receitas/NN.json (apagar para refazer do zero). Depois: acrescentar N a uma cena e compilar."""
import json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent; os.chdir(R); sys.path.insert(0, "ferramentas")
ALVO = 1.55                                     # volume de cada voz contra o numero do SNES (a Feira inteira da 1,57)
N_FIM = 8


def roda(*a, **amb):
    p = subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True, encoding="utf8", errors="replace", env=dict(os.environ, PYTHONIOENCODING="utf8", **amb))
    assert p.returncode == 0 or a[0].endswith("padrao.py"), (a, p.stdout[-800:], p.stderr[-1500:]); return p.stdout


def prepara(n, mestre):
    import musica as M
    from partitura import Musica
    from amostras import brr, dados, PERIODO
    M.VOZES.setdefault(n, {}); M.MESTRE[n] = mestre; M.EQUILIBRIO.pop(n, 0); M.AFINA.pop(n, 0); m = Musica(n); N = {v: M.notas(m, v) for v in range(8)}; N = {v: x for v, x in N.items() if x}
    ritmo = next(e[3][0] for e in m.vozes[0] if e[1] == "cmd" and e[2] == 0xF0); T = M.tique(n, ritmo); volta = next((v for v in m.volta if v), None)
    ate = min(110, max(20, round((volta[1] if volta else max(x[0] + x[1] for X in N.values() for x in X)) * T) + 2))
    solo = {}                                   # a mesma partitura em duas vozes (eco escrito): so se gravam juntas
    for v, X in N.items():
        p = next((s for s in solo if [(x[7], x[1]) for x in N[int(s)]] == [(x[7], x[1]) for x in X]), None)
        if p is None: solo[str(v)] = str(v)
        else: solo[p] += str(v)
    with ThreadPoolExecutor(8) as ex:
        f = [ex.submit(roda, "ferramentas/gravar_original.py", n, ate + 4)] if not Path("out/snes_%02d.wav" % n).exists() else []
        for s, vs in solo.items():
            if not Path("out/snes_%02d_%s.wav" % (n, s)).exists(): f.append(ex.submit(roda, "ferramentas/gravar_original.py", n, ate + 4, vs))
        [x.result() for x in f]
    for s, vs in solo.items():
        for e in ("wav", "npy", "ram"):
            a = Path("out/snes_%02d_%s.%s" % (n, vs, e))
            if len(vs) > 1 and a.exists(): a.replace("out/snes_%02d_%s.%s" % (n, s, e))
    t = np.load("out/snes_%02d.npy" % n); eon = int(np.bitwise_or.reduce(t[60:, 0x4D])) if t[60:, 0x2C].any() else 0
    # o que vai gravado: bateria e amostra que nao repete (uma batida so)
    G = {v: sorted({"P" if x.bateria else hex(x[3]) for x in X if x.bateria or not brr(x.amostra)[1]}) for v, X in N.items()}; G = {v: q for v, q in G.items() if q}
    fica = lambda v, g: [x for x in N[v] if (("P" if x.bateria else hex(x[3])) in G.get(v, ())) == g]
    bate = lambda A, B: sum(min(a[0] + a[1], b[0] + b[1]) > max(a[0], b[0]) for a in A for b in B)
    def separa(G):
        fica = lambda v, g: [x for x in N[v] if (("P" if x.bateria else hex(x[3])) in G.get(v, ())) == g]; grava = {}
        for v in sorted(G, key=lambda v: -len(fica(v, True))):      # dois canais gravados no maximo: com 3 o motor atrasa
            c = min((0, 1), key=lambda c: sum(bate(fica(v, True), fica(w, True)) for w, _ in grava.get(c, []))); grava.setdefault(c, []).append((v, G[v]))
        F = {v: fica(v, False) for v in N}; return grava, {v: x for v, x in F.items() if x}
    grava, F = separa(G)
    def reparte(F):                             # vozes -> canais num trecho da musica
        peso = {v: sum(x[4] * x[1] for x in X) for v, X in F.items()}; lado = {v: any(x[5] <= 40 or x[5] >= 88 for x in X) for v, X in F.items()}
        grupos = []                             # vozes que nunca tocam ao mesmo tempo dividem o canal
        for v in sorted(F, key=lambda v: -peso[v]):
            g = next((g for g in grupos if not any(bate(F[v], F[w]) for w in g)), None); g.append(v) if g else grupos.append([v])
        cheios, reveza = [0, 1, 3, 4] + ([] if grava else [5]), []
        if len(grupos) > len(cheios) + 1:       # o canal 3 vira dois meios canais, para as vozes mais fracas que tocam no centro
            meio = [g for g in reversed(grupos) if not any(lado[v] for v in g)]; meio = (meio + [g for g in reversed(grupos) if g not in meio])[:2]; resto = [g for g in grupos if g not in meio]
            choque = lambda a, b: sum(bate(F[v], F[w]) for v in a for w in b)
            while len(resto) > len(cheios):     # nao cabe: as duas que menos tocam juntas se revezam num meio canal (cada nota acaba quando a outra entra)
                k, g = min(((k, g) for k in (0, 1) for g in resto), key=lambda z: choque(meio[z[0]], z[1])); resto.remove(g); meio[k] = meio[k] + g; reveza += meio[k]
        else: meio, resto, cheios = [], grupos, cheios + [2]
        vozes = {v: c for g, c in zip(resto, cheios) for v in g}; vozes.update({v: c for g, c in zip(meio, ("3a", "3b")) for v in g})
        return vozes, sorted(set(reveza))
    vozes, reveza = reparte(F); trechos, rev_t = [], []
    if len(reveza) > 2 and G:                   # nao cabe: a voz que ja vai gravada (bateria) vai gravada inteira
        G = {v: sorted(q + [hex(i) for i in {x[3] for x in N[v] if not x.bateria}]) for v, q in G.items()}; grava, F = separa(G); vozes, reveza = reparte(F)
    if len(reveza) > 2:                         # TRECHOS: a musica em pedacos, cada um com os seus canais (corta onde muda o grupo de vozes que toca)
        fim_ = max(x[0] + x[1] for X in F.values() for x in X); marcos = sorted({0} | {t for X in F.values() for t in (X[0][0], X[-1][0] + X[-1][1])} - {fim_})
        marcos = [t for t in marcos if t == 0 or t - 0 >= 192]; cortes = [0]
        for t in marcos[1:]:                    # junta pedacos curtos (menos de 4 compassos) ao anterior
            if t - cortes[-1] >= 768: cortes.append(t)
        ant = {}
        for k, a in enumerate(cortes):
            b = cortes[k + 1] if k + 1 < len(cortes) else 10 ** 9
            S = {v: [x for x in X if a <= x[0] < b] for v, X in F.items()}; S = {v: X for v, X in S.items() if X}
            vz, rv = reparte(S); assert len(rv) <= 2, ("vozes demais no trecho", a, rv)
            tipo = lambda c: isinstance(c, int); troca = {}    # o mesmo canal do trecho anterior quando der (troca canais do mesmo tipo entre os grupos)
            for v in sorted(vz, key=lambda v: -sum(x[4] * x[1] for x in S[v])):
                c = vz[v]
                if c not in troca and v in ant and tipo(ant[v]) == tipo(c) and ant[v] in vz.values() and ant[v] not in troca.values(): troca[c] = ant[v]
            for c in sorted(set(vz.values()), key=str):
                if c not in troca: troca[c] = next(d for d in sorted(set(vz.values()), key=str) if tipo(d) == tipo(c) and d not in troca.values())
            vz = {v: troca[c] for v, c in vz.items()}; trechos.append((a, vz)); ant.update(vz)
            if rv: rev_t.append((a, b, rv))
        vozes = {}
        for a, vz in trechos:
            for v, c in vz.items(): vozes.setdefault(v, c)
        reveza = []
    timbres = {}
    for x in (x for X in F.values() for x in X):
        s = str(x.amostra)
        if s in timbres: continue
        y, laco = brr(x.amostra); y = y[:laco] if laco > 320 else y; e = np.array([y[i:i + 160].std() for i in range(0, max(1, len(y) - 159), 160)]); passo = 2 ** ((x[7] + dados(x.amostra)[0]) / 12) / 4096
        k = int(np.argmax(e > .7 * e.max())); t_ = .005 / passo; d = dict(tres=(5, (0, 1, 60), (1, 2, 3), (0, 20, 30), 1.0), a=((0, 1, 60, 1), 1.0), b=((0, 1, 60, 1), 1.0), sobe=round(max(.005, k * t_), 3), pms=2)
        fim = 20 * np.log10(max(1e-3, e[-1] / e.max())); dura = (len(e) - int(e.argmax())) * t_
        if k * t_ < .02 and fim < -4 and dura > .03:            # amostra que bate e cai antes do laco
            d.update(cai=round(min(200, -fim / dura)), degrau=round(min(36, -fim)), inicio=round(min(6, e.max() / max(1, e[len(e) // 4:].mean())), 1))
        timbres[s] = d
    u = t[-1]; sinal = lambda b: (int(b) - 256 if b > 127 else int(b)) / 128
    ecoa = [[v for v in N if eon >> v & 1], round(min(.6, (abs(sinal(u[0x2C])) + abs(sinal(u[0x3C]))) / 2 / max(.05, (abs(sinal(u[0x0C])) + abs(sinal(u[0x1C]))) / 2)), 3), round(min(.8, abs(sinal(u[0x0D]))), 3), max(1, int(u[0x7D]) & 15) * .016] if eon else None
    return dict(usa=True, ecoa=ecoa, mestre=mestre, ate=ate, solo=solo, eco=[v for v in F if eon >> v & 1], vozes={str(v): c for v, c in vozes.items()}, reveza=reveza, trechos=[[a, {str(v): c for v, c in vz.items()}] for a, vz in trechos], reveza_trechos=rev_t, grava={str(c): x for c, x in grava.items()}, equilibrio={}, afina={}, timbres=timbres)


def vozes(n, r, pasta):
    """Gera cada voz nossa sozinha, toca no emulador e compara com a gravacao do SNES."""
    def uma(s):
        a = pasta / ("v" + s); roda("ferramentas/musica.py", n, VOZES=r["solo"][s], SAIDA=str(a)); roda("ferramentas/voz_mega.py", str(a) + ".xgc", pasta / ("n%s.npy" % s), r["ate"], n)
    with ThreadPoolExecutor(8) as ex: list(ex.map(uma, r["solo"]))
    (pasta / "vozes.txt").write_text(roda("ferramentas/comparar_vozes.py", n, pasta / "n"), encoding="utf8"); (pasta / "afina.txt").write_text(roda("ferramentas/afina_vozes.py", n, pasta / "n"), encoding="utf8")
    return json.load(open("out/harmonicos_%02d.json" % n)), json.load(open("out/afina_%02d.json" % n))


if __name__ == "__main__":
    n = int(sys.argv[1]); arq = Path("ferramentas/receitas/%02d.json" % n); pasta = R / ("out/receita_%02d" % n); pasta.mkdir(exist_ok=True)
    def grava(r):                               # troca de uma vez: varias receitas rodam ao mesmo tempo e musica.py le todos os .json
        t = arq.with_suffix(".tmp"); t.write_text(json.dumps(r, indent=1))
        for _ in range(50):
            try: os.replace(t, arq); return
            except PermissionError: time.sleep(.05)
        os.replace(t, arq)
    if not arq.exists(): grava(prepara(n, int(sys.argv[2]) if len(sys.argv) > 2 else 255))
    r = json.loads(arq.read_text()); print("musica", n, "| canais", r["vozes"], "| gravado", r["grava"], "| eco", r["eco"], "| revezam", r["reveza"])
    import ajusta_real
    mais, melhor = {}, (99, r["timbres"])
    for passada in range(N_FIM if r["vozes"] else 0):      # so bateria gravada (a 4, do vazio da 108): nada a ajustar
        try: h, f = vozes(n, r, pasta)
        except AssertionError as erro_:          # poucas notas longas (a 33): nao ha o que medir voz por voz; fica o timbre da amostra e acerta.py faz o resto
            if "comparar_vozes" not in str(erro_) and "afina_vozes" not in str(erro_): raise
            print("sem medida por voz: fica o timbre da amostra"); break
        curva = lambda q: np.clip(20 * np.log10(np.array(q[:11]) + 1e-4), -15, 0)
        # nota da passada: harmonicos (ate 35 dB abaixo do mais forte), volume e ataque; fica a melhor
        erro = lambda x: float(np.mean([min(12, abs(a - b)) for a, b in zip(x["harm"], x["harmM"]) if a > -35])) + float(np.mean(abs(curva(x["env"]) - curva(x["envM"])))); so = {k: x for k, x in h.items() if " P" not in k and x["n"] > 3 and np.isfinite(x["volume"]) and x["volume"] > 0}      # voz muda de um dos lados (a 12): fica fora
        e = sum(erro(x) * x["n"] for x in so.values()) / max(1, sum(x["n"] for x in so.values())); pior = 0
        if passada and e < melhor[0]: melhor = e, json.loads(json.dumps(r["timbres"]))
        if passada < N_FIM - 3:                 # timbre: soma no alvo o que faltou, harmonico por harmonico, e procura de novo
            for s in {x["amostra"] for x in so.values()} - {a for a in {x["amostra"] for x in so.values()} if str(a) not in r["timbres"]}:      # amostra sem timbre (bateria gravada): nao se procura
                X = [x for x in so.values() if x["amostra"] == s]; w = sum(x["n"] for x in X); d = sum((np.array(x["harm"]) - x["harmM"]) * x["n"] for x in X) / w
                d = np.where(np.array(X[0]["harm"]) > -40, d, 0); d = d - d[:2].max(initial=-99) * 0
                if passada: mais[s] = np.clip(mais.get(s, 0) + .7 * np.clip(d, -10, 10), -15, 15)
                tempo = lambda q: next(i + 1 for i, a in enumerate(q) if a >= .7); a, b = (np.mean([tempo(x[q]) for x in X]) for q in ("env", "envM"))
                if abs(a - b) > .4: r["timbres"][str(s)]["sobe"] = round(float(np.clip(r["timbres"][str(s)]["sobe"] * np.clip(a / b, .4, 3), .005, .4)), 3)
                if "cai" in r["timbres"][str(s)]:    # quanto cai nos primeiros 0,2 s
                    a, b = (np.mean([np.polyfit(range(9), curva(x[q])[1:10], 1)[0] for x in X]) for q in ("env", "envM")); r["timbres"][str(s)]["cai"] = round(float(np.clip(r["timbres"][str(s)]["cai"] * np.clip(a / min(b, -.05), .4, 2), 5, 200)))
            for s, t in ajusta_real.procura(n, 0, False, mais).items(): r["timbres"][str(s)].update(t) if str(s) in r["timbres"] else None
        elif passada == N_FIM - 3: r["timbres"] = melhor[1]
        for k, x in h.items():
            q = k.replace("P", ""); juntas = [w for w in r["solo"][k.split()[0]]]; g = ALVO / x["volume"] if np.isfinite(x["volume"]) and x["volume"] > 0 else 1; pior = max(pior, abs(np.log2(g))) if x["n"] > 3 and "P" not in k else pior
            if passada and passada != N_FIM - 3 or "P" in k:
                for w in juntas: c = "%s %s" % (w, q.split()[1]); r["equilibrio"][c] = round(float(np.clip(r["equilibrio"].get(c, 1) * g, *((.8, 1.25) if "P" in k else (.1, 4)))), 2)      # bateria: vale o volume da ROM; batida curta e fora de hora engana a medida
        for k, x in f.items():
            for w in r["solo"][k.split()[0]]: c = "%s %s" % (w, k.split()[1]); r["afina"][c] = round(r["afina"].get(c, 0) + x)
        print("passada", passada + 1, "timbre e ataque: %.1f dB |" % e, "volume mais errado: %.1f dB" % (pior * 6), "| desafinado ate", round(max(map(abs, f.values()), default=0)), "centesimos"); grava(r)
    print(roda("ferramentas/musica.py", n).strip()); print(roda("ferramentas/padrao.py", n)); roda("ferramentas/comparar_som.py", n)

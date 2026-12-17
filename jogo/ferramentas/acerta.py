"""ACABAMENTO DA RECEITA: procura sozinho, em paralelo, os ajustes que deixam a musica mais perto do SNES e grava em receitas/NN.json ("ajuste").
Uso: python ferramentas/acerta.py N [N...]   (o SNES ja gravado e a receita ja feita)
Mede cada tentativa tocada no emulador, com o filtro do aparelho: notas, palco, grave a agudo, volume, pico e o que sobra de 5 a 15 kHz (chiado).
Em cada rodada muda uma coisa por tentativa (volume geral, andamento, chiado dos 8 bits e, por voz, volume, lado e brilho) e fica com a melhor, ate nada melhorar."""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent; os.chdir(R); sys.path.insert(0, "ferramentas")
ALTO = 2                                        # quanto o que sobra acima de 5 kHz pode passar do SNES sem custar


def mede(n, arquivo):
    from comparar_som import le, inicio, filtro, mega, espectro, cromas
    a, fa = le("out/snes_%02d.wav" % n); a = a[inicio(a, fa):]; som = np.nonzero(abs(a).max(1) > 40)[0][-1] / fa; d = min(som, 60)
    cru = mega(n, d + 1, arquivo); b = filtro(cru); b = b[inicio(b, 44100):]; a, b = a[:int(d * fa)], b[:int(d * 44100)]
    lado = lambda z: np.std(z[:, 0] - z[:, 1]) / 2 / max(1, np.std(z.mean(1)))
    X, Y = espectro(a, fa) * (44100 / fa) ** 0, espectro(b, 44100); fx = [10 * np.log10((v / Y.sum() + 1e-9) / (u / X.sum() + 1e-9)) for u, v in zip(X, Y)][:7]
    fx = [0 if max(u / X.sum(), v / Y.sum()) < 10 ** -3 else z for z, u, v in zip(fx, X, Y)]
    alto = lambda Z: 10 * np.log10(Z[7:].sum() / Z.sum() + 10 ** -4.5)
    A, B = cromas(a, fa), cromas(b, 44100); r = []
    J = 300 if d >= 9 else max(50, int((d - 1) * 50))
    for t in (range(1, int(d) - 7, 4) if d >= 9 else [0]):
        p = A[t * 50:t * 50 + J]; r.append(max(float((p * B[t * 50 + k:t * 50 + k + J]).sum() / np.sqrt((p ** 2).sum() * (B[t * 50 + k:t * 50 + k + J] ** 2).sum() + 1e-9)) for k in range(-40, 41) if 0 <= t * 50 + k and t * 50 + k + J <= len(B)))
    T_, K_ = [], []                             # quanto escorrega no tempo contra o SNES (o motor atrasa nas musicas cheias, e a conta do andamento erra ate 1%)
    for t in range(1, int(d) - 7, 2):
        p = A[t * 50:t * 50 + 300]; best = (-1, 0)
        for k in range(-150, 151):
            if 0 <= t * 50 + k and t * 50 + k + 300 <= len(B):
                q = B[t * 50 + k:t * 50 + k + 300]; best = max(best, (float((p * q).sum() / np.sqrt((p ** 2).sum() * (q ** 2).sum() + 1e-9)), k))
        if best[0] > .4: T_.append(t * 50); K_.append(best[1])
    esc = float(np.polyfit(T_, K_, 1)[0]) if len(T_) > 5 else 0.0
    return dict(esc=esc if abs(esc) < .03 else 0.0, notas=float(np.mean(r)), la=float(lado(a)), lb=float(lado(b)), vol=float(b.mean(1).std() / a.mean(1).std()), faixas=[float(x) for x in fx], pico=float(abs(cru).max()), chiado=float(alto(Y) - alto(X)))


def custo(m):
    n, la, lb = m["notas"], m["la"], m["lb"]; fora = lambda x, a, b: max(0, a - x, x - b)
    return (60 * max(0, .856 - n) + 6 * (1 - n) + 25 * fora(lb, .7 * la - .012, 1.5 * la + .012) + 3 * abs(lb - la)
            + 1.2 * sum(max(0, abs(x) - 3.6) for x in m["faixas"]) + .08 * sum(abs(x) for x in m["faixas"])
            + 15 * fora(m["vol"], 1.45, 1.8) + .5 * abs(m["vol"] - 1.6) + (8 if m["pico"] >= 31500 else 0) + .12 * max(0, m["chiado"] - ALTO))


def tenta(n, aj):
    with tempfile.TemporaryDirectory() as d:
        amb = dict(os.environ, AJUSTE=json.dumps(aj), AJUSTE_N=str(n), SAIDA=d + "/m", PYTHONIOENCODING="utf8", JAVA_TOOL_OPTIONS="-Xms16m -Xmx384m -XX:+UseSerialGC -XX:TieredStopAtLevel=1 -XX:CICompilerCount=1 -XX:ReservedCodeCacheSize=32m -XX:CompressedClassSpaceSize=64m")
        p = subprocess.run([sys.executable, "ferramentas/musica.py", str(n)], capture_output=True, env=amb)
        if p.returncode: return None
        p = subprocess.run([sys.executable, __file__, "--mede", str(n), d + "/m.xgc"], capture_output=True, text=True, env=amb)
        if p.returncode: return None
        return json.loads(p.stdout.strip().splitlines()[-1])


def candidatos(n, aj, vozes, rodada, esc):
    def com(**k):
        z = json.loads(json.dumps(aj))
        for c, x in k.items(): z[c] = x
        return z
    def voz(c, v, x): return com(**{c: {**aj.get(c, {}), str(v): x}})
    g = aj.get("ganho", 1); t = aj.get("tique", 1)
    L = [com(ganho=round(g * f, 3)) for f in (.8, .88, .94, 1.06, 1.14, 1.25)] + [com(tique=round(t + x, 5)) for x in (-.006, -.003, -.0012, .0012, .003, .006)] + [com(forma=not aj.get("forma", False))]
    if abs(esc) > .001: L.append(com(tique=round(t / (1 + esc), 5)))
    for v in vozes:
        L += [voz("vol", v, round(aj.get("vol", {}).get(str(v), 1) * f, 3)) for f in (.7, .85, 1.18, 1.4)]
        L += [voz("lado", v, s) for s in (-1, 0, 1) if s != aj.get("lado", {}).get(str(v))]
        L += [voz("brilho", v, aj.get("brilho", {}).get(str(v), 0) + x) for x in (-6, 6, 12)]
    for i, v in enumerate(vozes):               # duas vozes abertas uma para cada lado
        for w in vozes[i + 1:i + 3] if rodada == 0 else []:
            L.append(com(lado={**aj.get("lado", {}), str(v): -1, str(w): 1}))
    return L


def acerta(n, rodadas=5):
    import musica as M
    from partitura import Musica
    arq = Path("ferramentas/receitas/%02d.json" % n); j = json.loads(arq.read_text()); m = Musica(n)
    velha = Path("out/antes/receitas_usadas/%02d.json" % n)          # se a receita de antes comecava mais perto, parte dela
    if velha.exists() and "ajuste" not in j:
        opcoes = [j, dict(json.loads(velha.read_text()), usa=True, ecoa=j.get("ecoa"))]; nota_ = []
        for o in opcoes:
            arq.write_text(json.dumps(o, indent=1)); z = tenta(n, {}); nota_.append(custo(z) if z else 1e9)
        j = opcoes[int(np.argmin(nota_))]; arq.write_text(json.dumps(j, indent=1)); print(n, "parte da receita", ("nova", "de antes")[int(np.argmin(nota_))], ["%.2f" % x for x in nota_], flush=True)
    vozes = [v for v in range(8) if M.notas(m, v)]
    aj = j.get("ajuste", {}); ms = tenta(n, aj); assert ms, "a musica nao converte"; c = custo(ms); ini = c, ms
    tentadas = 1
    with ThreadPoolExecutor(int(os.environ.get("J", "8"))) as ex:
        for k in range(rodadas):
            L = candidatos(n, aj, vozes, k, ms["esc"]); R_ = [(custo(z), i, z) for i, z in enumerate(ex.map(lambda a: tenta(n, a), L)) if z]; tentadas += len(L)
            bons = sorted((x for x in R_ if x[0] < c - .02), key=lambda x: x[:2])
            if not bons: break
            junta = json.loads(json.dumps(aj)); usados = set()                # as melhores mudancas de assuntos diferentes, juntas
            for _, i, _z in bons[:5]:
                for ch, x in L[i].items():
                    if x == aj.get(ch): continue
                    if isinstance(x, dict):
                        for v, y in x.items():
                            if y != aj.get(ch, {}).get(v) and (ch, v) not in usados: junta.setdefault(ch, {})[v] = y; usados.add((ch, v))
                    elif ch not in usados: junta[ch] = x; usados.add(ch)
            zj = tenta(n, junta); tentadas += 1
            if zj and custo(zj) < bons[0][0]: aj, ms, c = junta, zj, custo(zj)
            else: aj, ms, c = L[bons[0][1]], bons[0][2], bons[0][0]
            if c < .9: break
    j["ajuste"] = aj
    t = arq.with_suffix(".tmp"); t.write_text(json.dumps(j, indent=1)); os.replace(t, arq)
    subprocess.run([sys.executable, "ferramentas/musica.py", str(n)], check=True, capture_output=True)
    f = lambda x: "notas %.3f palco %.2f/%.2f vol %.2f faixas %s chiado %+.1f" % (x["notas"], x["lb"], x["la"], x["vol"], " ".join("%+.1f" % y for y in x["faixas"]), x["chiado"])
    print(n, "%d tentativas, custo %.2f -> %.2f\n   antes  %s\n   depois %s" % (tentadas, ini[0], c, f(ini[1]), f(ms)), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--mede": print(json.dumps(mede(int(sys.argv[2]), sys.argv[3])))
    else:
        for n in map(int, sys.argv[1:]): acerta(n)

"""Junta o que os juizes acharam nesta ROM nos placares que a trava (ferramentas/trava.py) le: python -B testes/placares.py rom.bin PASTA [PASTA ...]   -> out/placar/*.json
PASTA: a dos juizes de (placar_m.txt e fotos, trama.txt, gente.txt, anima.txt). A camera vem de out/camera/placar.txt (juiz_camera.py).
Imagem: alem do que o juiz_cenas mede, a distancia do maximo do Mega Drive (teto.py): o erro de cor da nossa tela contra o SNES menos o menor erro que as 512 cores do console permitem, em Lab, na media de
2 x 2 pontos, fora de quem esta na frente. Reprova acima de 2,3, que e a menor diferenca de cor que o olho nota (Mahy, 1994)."""
import sys, re, json, hashlib, time
from pathlib import Path
import numpy as np
from PIL import Image
A = Path(str(__import__('pathlib').Path(__file__).resolve().parents[1])); sys.dont_write_bytecode = True; sys.path[:0] = [str(__import__('pathlib').Path(__file__).resolve().parents[1]) + "/testes/juizes"]
NOTA = 2.3


def tons():
    from teto import NIV, lab
    p = np.array([(r, g, b) for N in NIV for r in N for g in N for b in N]) / 255; return p, lab(p)
def distancia(a):
    """(cena, ponto, nosso erro, menor erro do console) de uma linha do placar_m.txt."""
    P, n, x, y, dx, dy, ks, km = a; from teto import lab
    T, TL = tons(); f = lambda l, k: np.asarray(Image.open(P / f"fotos/{n}_{x}_{y}_{l}{k}.png").convert("RGB"), np.float64)[:224, :256] / 255
    s, m = f("s", ks), f("m", km); g = np.asarray(Image.open(P / f"fotos/{n}_{x}_{y}_g{ks}.png").convert("L"))[:224, :256] > 0
    e = lambda q: q[max(0, dy):224 + min(0, dy), max(0, dx):256 + min(0, dx)]; o = e(s); g = e(g); m = m[max(0, -dy):224 - max(0, dy), max(0, -dx):256 - max(0, dx)]
    c, i = np.unique((o.reshape(-1, 3) * 255).round().astype(int) @ [65536, 256, 1], return_inverse=True); L = lab(np.stack([c >> 16, c >> 8 & 255, c & 255], -1) / 255)
    k = np.concatenate([((L[j:j + 512, None] - TL[None]) ** 2).sum(-1).argmin(1) for j in range(0, len(L), 512)]); piso = T[k][i.ravel()].reshape(o.shape)
    h = lambda q: q[:q.shape[0] // 2 * 2, :q.shape[1] // 2 * 2].reshape(q.shape[0] // 2, 2, q.shape[1] // 2, 2, -1).mean((1, 3)); v = (h(o).sum(-1) > 0) & (h(g[..., None].astype(float))[..., 0] == 0)
    if v.sum() < 200: return n, (x, y), 0., 0., (0., "")
    E = lambda q: float(np.sqrt(((lab(h(q)) - lab(h(o))) ** 2).sum(-1))[v].mean()); B = lambda q: (q[:q.shape[0] // 16 * 16, :q.shape[1] // 16 * 16] * 255).reshape(q.shape[0] // 16, 16, q.shape[1] // 16, 16, 3).mean((1, 3)); a, b, c = B(o), B(m), B(piso)
    def tom(q):                                             # para que lado a cor foge, nos blocos de claridade parecida (regua_tom.py, da outra revisao)
        d = q - a; ok = (a.sum(2) > 90) & (abs(d.mean(2)) < 15); return (d - d.mean(2, keepdims=True))[ok].mean(0) if ok.sum() >= 60 else np.zeros(3)
    t = tom(b); return n, (x, y), E(m), E(piso), (float((t ** 2).sum() ** .5) - float((tom(c) ** 2).sum() ** .5), str(t.round(1).tolist()))      # menos o que o proprio console ja puxa


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); sha = hashlib.sha1(Path(sys.argv[1]).read_bytes()).hexdigest(); R = {k: {} for k in ("imagem", "tom", "clarao", "trama", "gente", "anima", "camera", "falas", "historia", "liso", "tinta", "pisca")}; O = A / "out/placar"; O.mkdir(parents=True, exist_ok=True)
    def poe(j, n, ok, t):
        v = R[j].get(n)
        if v is None or v[0] and not ok: R[j][n] = [bool(ok), t]
    PS = [Path(p) for p in sys.argv[2:]]; T = []; dist = {}
    for P in PS:
        le = lambda a: (P / a).read_text("latin-1").splitlines() if (P / a).exists() else []
        for l in le("placar_m.txt"):
            if q := re.match(r"cena (\d+) em (\d+),(\d+): cor (\d+)% desenho (\d+)% gente (\d+)% \(encaixe (-?\d+),(-?\d+); fotos (\d+),(\d+)", l):
                n, x, y, c, d, g, dx, dy, i, j = map(int, q.groups()); poe("imagem", n, c + d <= 5, f"em {x},{y}: cor {c}% e desenho {d}% diferentes"); T.append((P, n, x, y, dx, dy, i, j))
        for l in le("trama.txt"):
            if q := re.match(r"cena (\d+) em (\d+,\d+): trama ([\d.]+)% parado ([\d.]+)% a mais ([\d.]+)%", l): v = [float(z) for z in q.groups()[2:]]; poe("trama", int(q[1]), max(v) <= 2, f"em {q[2]}: quadriculado {v[0]}%, parado {v[1]}%, mexe a mais {v[2]}%")
        gente = {int(q[1]): q[2] for l in le("gente.txt") if (q := re.match(r"cena (\d+): (.*)", l))}
        for f in P.glob("g_*_m.json"): n = int(f.stem.split("_")[1]); poe("gente", n, n not in gente, gente.get(n, "todos no mesmo lugar")[:160])
        for n, t in gente.items(): poe("gente", n, False, t[:160])
        for l in le("anima.txt"):
            if q := re.match(r"cena (\d+) em \S+ mexe no SNES (\d+) celulas \| paradas no nosso (\d+) \| ritmo diferente (\d+) \| so no nosso (\d+)", l): n, m, a, b, c = map(int, q.groups()); poe("anima", n, max(a, b, c) <= 3, f"de {m} partes que mexem, {a} paradas, {b} em outro ritmo; {c} mexem so no nosso")
        if (P / "falas.txt").exists():                      # juiz_falas: por cena, os textos que ela usa, os medidos no SNES e os diferentes
            med = {}
            for f in P.glob("fa_s?.json"):
                for c_, i_, *_ in json.loads(f.read_text()): med.setdefault(c_, set()).add(i_)
            for f in P.glob("fa_*.json"):
                if q := re.fullmatch(r"fa_(\d+)", f.stem): n = int(q[1]); u = json.loads(f.read_text()); m = len(med.get(n, ())); poe("falas", n, m >= len({i[0] for i in u}), f"{m} de {len(u)} textos comparados" if u else "sem falas")
            for l in le("falas.txt"):
                if q := re.match(r"cena (\d+) texto (.*)", l): poe("falas", int(q[1]), False, "texto " + q[2][:150])
        if (P / "clarao.json").exists():
            for n, (ok, t) in json.loads((P / "clarao.json").read_text()).items(): poe("clarao", int(n), ok, t)
        for j, lim, d in (("liso", 8, "quadrados de 8 x 8 lisos onde o SNES tem desenho"), ("pisca", 6, "blocos de 16 x 16 que piscam so no nosso")):      # juiz_liso.py e juiz_pisca.py
            for n, q in (json.loads((P / f"{j}.json").read_text()) if (P / f"{j}.json").exists() else {}).items():
                for k, v in q.items(): v = v[0] if isinstance(v, list) else v; poe(j, int(n), v <= lim, f"em {k}: {v} {d}")
        for l in le("tinta.txt")[1:]:                       # juiz_tinta.py: a cor somada ou tirada da tela inteira (F1), so nas cenas que usam o comando
            if q := re.match(r"(\d+) (historia \w+): (.*)", l): poe("tinta", int(q[1]), q[3].startswith("igual"), f"{q[2]}: {q[3][:140]}")
        for f in P.glob("fim_m_*.json"): poe("historia", int(f.stem.split("_")[2]), True, "todos os momentos iguais")      # juiz_fim: a cena jogada ate o fim, em cada momento da historia
        for l in (P / "fim.txt").read_text("utf8").split("\nPor caso\n")[-1].splitlines() if (P / "fim.txt").exists() else []:
            if q := re.match(r"cena (\d+) (historia .*)", l): poe("historia", int(q[1]), False, q[2][:160])
    if R["tinta"]:                                          # cena cujo roteiro nao tem o comando: nada a comparar. A que tem e ele nao rodou sozinho fica sem nota (= nao comparado)
        sys.path[:0] = [str(A / "ferramentas")]; from rom import Cena, Roteiro
        for n in {t[1] for t in T}:
            if not any(i[0] == 0xF1 for i in Roteiro(Cena(n).roteiro).cmd.values()): poe("tinta", n, True, "a cena nao usa o comando")
    with ProcessPoolExecutor(6) as ex: D = list(ex.map(distancia, T, chunksize=4))
    for n, p, a, b, tm in D: poe("tom", n, tm[0] <= 4, f"em {p[0]},{p[1]}: puxa {tm[0]:.1f}, RGB {tm[1]}"); dist[n] = max(dist.get(n, (-9,)), (a - b, p, a, b)); poe("imagem", n, a - b <= NOTA, f"em {p[0]},{p[1]}: {a - b:.1f} do maximo do console (nosso erro {a:.1f}, menor possivel {b:.1f})")
    c = A / "out/camera/placar.txt"
    if c.exists():
        L = c.read_text().splitlines(); q = json.loads((c.parent / "cenas.json").read_text())
        for n in q["cenas"] if q["rom"] == sha else []: poe("camera", n, True, "igual")
        if q["rom"] != sha: L = []
        for l in L[1:]:
            if q := re.match(r"\s+cena (\d+) em (.*)", l): poe("camera", int(q[1]), False, q[2][:160])
    for j, v in R.items(): (O / f"{j}.json").write_text(json.dumps(dict(rom=sha, itens={str(k): w for k, w in sorted(v.items())})), "utf8")
    k = np.array([a - b for _, _, a, b, _ in D] or [0]); print("ROM", sha[:8], "|", " | ".join(f"{j}: {sum(w[0] for w in v.values())} de {len(v)}" for j, v in R.items()), "| distancia do maximo: meio %.2f, 90%% %.2f, pior %.2f" % (np.median(k), np.percentile(k, 90), k.max()), "| mais longe:", [(n, round(d[0], 1)) for n, d in sorted(dist.items(), key=lambda q: -q[1][0])[:10]], round(time.time() - t0), "s")

"""Gera da ROM do usuario todo o som do jogo, num comando so:  python ferramentas/som_gera.py [etapa ...]
Le dados_privados/rom.sfc e as escolhas ja feitas (som/escolhas.json, som/timbres_auto.json: numeros da conversao, sem nota, som ou texto do jogo).
Escreve out/som/{notas,musicas,efeitos}, que ferramentas/som_banco.py leva para a ROM. Etapas: notas, ambientes, musicas, efeitos."""
import collections, json, os, pickle, shutil, subprocess, sys, time
from pathlib import Path
F = Path(__file__).resolve().parent; R = F.parent; M = F / "som"; sys.dont_write_bytecode = True; sys.path[:0] = [str(M), str(F)]
O = Path(os.environ.get("CTMD_SOM", R / "out/som")); T = O / "parcial"; ESC = json.loads((M / "escolhas.json").read_text("utf8")); FIXO = dict(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
ESTES = [k for k in os.environ if k in ("LIMITE_KB", "PRECO", "TROCA", "BATIDA", "DEGRAU", "MEIO", "USA_L", "SO", "SO_AMBIENTE", "AMBIENTES", "PRECO_EF", "SECA", "LONGA", "CAUDA", "GANHO", "MUSICA", "LACOS", "MAR", "FUNDO", "CHIA", "SOPRO", "FORCA")]
def roda(modulo, *a, **amb):
    e = {k: v for k, v in os.environ.items() if k not in ESTES} | FIXO | {k: str(v) for k, v in amb.items()}; r = subprocess.run([sys.executable, "-B", "-W", "ignore", str(M / f"{modulo}.py"), *map(str, a)], env=e, cwd=M, capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode: sys.exit(f"som_gera: {modulo} parou\n" + (r.stdout + r.stderr)[-1500:])
    return r.stdout
def notas():
    (O / "notas").mkdir(parents=True, exist_ok=True); roda("notas_rom", O / "notas", *range(1, ESC["musicas"] + 1))
def curtas():                                   # a que nao repete: em quantos quadros acaba
    import notas_rom; r = {}
    for n in range(1, ESC["musicas"] + 1):
        x = pickle.loads((O / f"notas/notas_{n:02d}.pkl").read_bytes())
        if x[3] == "acaba": r[n] = round(float(x[2]) * 59.9228)
    (O / "musicas").mkdir(parents=True, exist_ok=True); (O / "musicas/curtas.json").write_text(json.dumps(r))
def livro(p, degraus):
    import meio; p.mkdir(parents=True, exist_ok=True); (p / "livro.pkl").write_bytes(pickle.dumps(meio.livro(degraus)))
def ambientes():                                # musica que e so ambiente (vento, zumbido): uma gravacao em volta
    a = ESC["ambientes"]; roda("efeitos_md", T / "amb", *(1000 + int(n) for n in a["musicas"]), PRECO_EF=a["PRECO_EF"], LACOS=json.dumps(a["lacos"])); D = pickle.loads((T / "amb/finalistas.pkl").read_bytes()); S = {}
    for n, modo in a["musicas"].items():
        L = [f for f in D[1000 + int(n)]["F"] if not f["meia"] and len(f["b"])]; f = next((f for f in L if f["modo"] == modo), None) or min(L, key=lambda f: f["nota"]); S[1000 + int(n)] = dict(b=bytes(f["b"][f["a"]:]), a=0, modo=f["modo"])
    (T / "ambientes").mkdir(exist_ok=True); (T / "ambientes/efeitos.pkl").write_bytes(pickle.dumps(S))
def junta_extras(A, B):                         # os arranjos a mais usam os sons das outras, com a duracao e a forca que elas ja pedem
    chave = lambda h: tuple(sorted(h["comp"], key=lambda c: c[3])); U = collections.defaultdict(lambda: [0, 0, 0])
    for l in A:
        for h in l[2]: u = U[chave(h)]; u[0] = max(u[0], h["dura"]); u[1] = max(u[1], h["g"]); u[2] = max(u[2], h["solta"])
    for l in B:
        for h in l[2]:
            u = U.get(chave(h))
            if u: h["dura"] = min(h["dura"], u[0]); h["g"] = min(h["g"], u[1]); h["solta"] = min(h["solta"], u[2])
    return A + B
def musicas():
    curtas(); m = ESC["receitas"]; L = {}; am = dict(AMBIENTES=T / "ambientes", SEMBUSCA=1, DEGRAU=ESC["DEGRAU"], MAR=tuple(ESC["mar"]["musicas"]), FUNDO=ESC["mar"]["fundo"], SO_AMBIENTE=tuple(int(n) for n in ESC["ambientes"]["musicas"]))
    for nome, r in m.items():
        p = T / f"m_{nome}"; roda("toca_md", p, O / "notas", *r["musicas"], SO_L=1, **am, **r["ajuste"]); L.update({l[0]: l for l in pickle.loads((p / "L.pkl").read_bytes())})
    x = set(ESC["extras"]); t = junta_extras([L[n] for n in sorted(L) if n not in x], [L[n] for n in sorted(L) if n in x]); (O / "musicas/L.pkl").write_bytes(pickle.dumps(t))
    (O / "musicas/banco.txt").write_text(roda("toca_md", O / "musicas", O / "notas", *sorted(L), USA_L=1, **am), "utf8")
def usados():                                   # os efeitos que algum roteiro ou a luta pede, e os que o motor pede sozinho
    from rom import Cena, Roteiro; import golpes_rom; U = set(); luta = set(golpes_rom.sons_da_luta())
    for c in range(0x1F9):
        try: L = Roteiro(Cena(c).roteiro).cmd.values()
        except Exception: continue
        U |= {i[1] for i in L if i[0] == 0xE8} | {i[2] for i in L if i[0] == 0xEC and i[1] in (0x18, 0x19)}
    U |= {int(n) for n in subprocess.run([sys.executable, "-B", "roteiro_mapa.py", "sons"], cwd=F / "mapas", check=True, capture_output=True, text=True).stdout.split()}      # os dos roteiros dos 8 mapas-mundi (faltavam sete ate a 1.0.4)
    e = ESC["efeitos"]; return sorted({n for n in U if n != 255} | set(e["do_motor"]) | {n + 256 for n in luta | set(e["do_motor_na_luta"]) if n not in e["mudos"]})
def efeitos():
    e = ESC["efeitos"]; p = O / "efeitos"; livro(p, e["degraus"]); N = usados(); roda("efeitos_md", p, *N, PRECO_EF=e["PRECO_EF"]); subprocess.run([sys.executable, "-B", "-c", f"import sys; sys.path[:0] = [{str(M)!r}, {str(F)!r}]; import efeitos_md; efeitos_md.escolhe({str(p)!r}, {e['preco_final']})"], check=True, capture_output=True, cwd=M)
if __name__ == "__main__":
    t0 = time.time(); T.mkdir(parents=True, exist_ok=True)
    for k in sys.argv[1:] or ("notas", "ambientes", "musicas", "efeitos"): t = time.time(); globals()[k](); print(f"som_gera: {k} em {time.time() - t:.0f} s", flush=True)
    print(f"som_gera: {time.time() - t0:.0f} s ao todo -> {O}")

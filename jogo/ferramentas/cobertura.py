"""Mapa de cobertura: tudo que existe na ROM do SNES, contado nas tabelas dela, e o que o porter ja faz de cada coisa.
Uso, da pasta do jogo:
  python ferramentas/cobertura.py              escreve COVERAGE.md (resumo) e out/cobertura.txt (linha por linha)
  python ferramentas/cobertura.py --confere    (a montagem roda) o que falta nas cenas JA CONVERTIDAS tem de estar em ferramentas/faltas_conhecidas.txt;
                                               falta nova para a montagem, com o nome e a cena. --aceita grava a lista de hoje.
Estados: done = o porter faz; partial = entra, mas perde uma parte; missing = nao faz."""
import json, re, struct, sys
from collections import Counter, defaultdict
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(J / "ferramentas"))
from rom import ROM, Cena, Roteiro, u16, baus_rom, saidas, _letra
from roteiros import Traduzido, FAZ
from cenas_feitas import GRUPOS
import efeitos, golpe_dados, golpes_rom
GOLPES_ROM = golpes_rom.usados()

NOME = lambda p, n: "".join(_letra(c) if 0xA0 <= c < 0xF6 and c != 0xEF else " " if c == 0xEF else "" for c in ROM[p:p + n]).strip()
FEITAS = {n for g in GRUPOS for n in g}
CONHECIDAS = J / "ferramentas/faltas_conhecidas.txt"
TRADUZ = (J / "ferramentas/mapas/mundo_regras.py").exists()      # o motor dos mapas-mundi traduzido da ROM: os 8 mapas e os comandos deles
MUNDOS = 8; MUNDOS_FEITOS = sum((J / f"ferramentas/mapas/dados/paletas_{w}.npz").exists() for w in range(MUNDOS)) if TRADUZ else 0                        # mundo.py


def musicas_prontas(): return {n for n in range(1, 256) if all((q := J / f"out/som/musicas/m{n:02d}/{x}.bin").exists() and q.stat().st_size for x in "mbt")}      # as que o som_gera.py deixou prontas no disco
class Cena_:
    """O que a cena n pede da ROM."""
    def __init__(self, n):
        self.n, c = n, Cena(n); r = Roteiro(c.roteiro); ops = list(r.cmd.values()); self.rot = c.roteiro
        self.t = Traduzido(c.roteiro, lambda t, k: 0, lambda t, k: 0, {'na_hora': True})
        self.mus = {x for x in {c.musica} | {i[1] for i in ops if i[0] == 0xEA} | {i[2] for i in ops if i[0] == 0xEC and i[1] in (0x10, 0x11, 0x14)} if 0 < x < 128}
        self.ef = {i[1] for i in ops if i[0] == 0xE8} | {i[2] for i in ops if i[0] == 0xEC and i[1] in (0x18, 0x19)}
        self.ini = {i[1] for i in ops if i[0] == 0x83}; self.lutas = sum(i[0] == 0xD8 for i in ops); self.baus = len(baus_rom(n)); self.total = len(ops)
        self.ops = Counter(f"{i[0]:02X} {i[1]:02X}" if i[0] in (0xEC, 0xFF) else f"{i[0]:02X}" for i in ops)


VAZIAS = []
def le():
    out = {}
    for n in range(512):
        try: out[n] = Cena_(n)
        except (IndexError, KeyError, ValueError, struct.error): VAZIAS.append(n)      # vaga vazia da tabela de cenas; outro erro qualquer e defeito daqui e tem de parar
    return out


_EF = None


def som_pronto(n):
    """O efeito esta entre os que o som_gera.py tirou da ROM ou e um dos que o SNES tambem deixa mudos."""
    global _EF
    if _EF is None:
        import pickle; f = J / "out/som/efeitos/efeitos.pkl"
        if not f.exists(): sys.exit("coverage: out/som is not there yet. Run first: python ferramentas/som_gera.py")
        _EF = {k for k in pickle.loads(f.read_bytes())["ef"] if k < 256} | set(json.loads((J / "ferramentas/som/escolhas.json").read_text("utf8"))["efeitos"]["mudos"])
    return n in _EF


def motor_sem():
    """Comandos que o conversor da por feitos (FAZ) e o motor nao atende: nenhum 'case' com o numero deles em src/roteiro.c. A lista do conversor nao pode valer sozinha."""
    tem = set()
    for i, f in re.findall(r"case 0x([0-9A-Fa-f]{2})(?:\s*\.\.\.\s*0x([0-9A-Fa-f]{2}))?\s*:", (J / "src/roteiro.c").read_text("utf8", errors="ignore")): tem |= set(range(int(i, 16), int(f or i, 16) + 1))
    return FAZ - tem - {0x58, 0xB8}      # estes dois o conversor resolve sozinho (roteiros.py): B8 so escolhe a tabela dos textos, e 58 sai como outro comando


def faltas(cs, mus):
    """{(cena, o que)} das cenas ja convertidas."""
    out, sem = set(), motor_sem()
    for n in sorted(FEITAS):
        c = cs.get(n)
        if not c: continue
        out |= {(n, f"song {m}") for m in c.mus - mus}
        out |= {(n, f"sound effect {e}") for e in c.ef if e != 255 and not som_pronto(e)}
        out |= {(n, f"script command {op:02X} x{q}") for op, q in c.t.fora.items()}
        out |= {(n, f"script command {op:02X}: the engine has no code for it") for op in sem & {int(k[:2], 16) for k in c.ops}}
        out |= {(n, k if k.startswith("enemy") else f"script {k} x{q}") for k, q in c.t.parcial.items()}
    return out


def gente_pequena():
    """O motor pula, sem abrir, os desenhos de gente que estao longe (src/objetos.c, masc_capa).  Isso so vale se nenhum desenho pequeno passar das medidas escritas la: conferir nos desenhos convertidos."""
    c = {k: int(v) for k, v in re.findall(r"#define GENTE_(\w+)\s+(\d+)", (J / "src/objetos.c").read_text("utf8", errors="ignore"))}; dados, quad, ruins = {}, {}, []
    for f in sorted((J / "src").glob("dados*.c")):
        for m in re.finditer(r"(fdados|fquad)_(\d+)\[[^\]]*\][^={]*=\s*\{([^}]*)\}", f.read_text("utf8")): (dados if m[1] == "fdados" else quad)[int(m[2])] = [int(x, 0) for x in m[3].split(",") if x.strip()]
    s8 = lambda v: (v & 127) - (v & 128)
    for n, d in dados.items():
        q = [x for x in quad.get(n, []) if x + 2 < len(d)]
        if not q or max(d[x] & 255 for x in q) > c["PEQ"]: continue
        for x in q:
            if d[x] >> 8 and (-s8(d[x + 1] >> 8) > c["LADO"] or s8(d[x + 2] >> 8) > c["LADO"] or -s8(d[x + 1]) > c["ALTO"] or s8(d[x + 2]) > c["PE"]): ruins.append(n); break
    return len(dados), ruins


def principal():
    cs, mus = le(), musicas_prontas(); fl = sorted(faltas(cs, mus)); texto = [f"{n:3d} {k}" for n, k in fl]
    (J / "out").mkdir(exist_ok=True); (J / "out/faltas.txt").write_text("\n".join(texto) + "\n", "utf8")
    if "--aceita" in sys.argv: CONHECIDAS.write_text("# What the converted scenes still miss (scene, what). Written by: python ferramentas/cobertura.py --aceita\n" + "\n".join(texto) + "\n", "utf8")
    if "--confere" in sys.argv or "--aceita" in sys.argv:
        sabe = {l.rstrip() for l in CONHECIDAS.read_text("utf8").splitlines() if l and l[0] != "#"} if CONHECIDAS.exists() else set()
        novas = [t for t in texto if t not in sabe]
        if novas:
            print("coverage: something these scenes need is NOT converted, and nobody wrote it down yet (scene, what):"); print("\n".join("  " + x for x in novas[:60]))
            print(f"  {len(novas)} in all. Convert it, or accept the list for now: python ferramentas/cobertura.py --aceita"); sys.exit(1)
        n, ruins = gente_pequena()
        if not n or ruins: print(f"coverage: people drawings larger than GENTE_LADO / GENTE_ALTO / GENTE_PE in src/objetos.c ({n} read): {ruins[:20]}"); sys.exit(1)
        print(f"coverage: {len(texto)} known gaps in the converted scenes (ferramentas/faltas_conhecidas.txt)"); return
    rot = {c.rot: c for c in cs.values()}.values(); linhas = []; res = []
    def item(area, nome, estado, nota=""): linhas.append((area, nome, estado, nota))
    def soma(area, o_que):
        q = Counter(l[2] for l in linhas if l[0] == area); res.append((o_que, sum(q.values()), q["done"], q["partial"], q["missing"]))
    for n, c in cs.items():
        f = [k for m, k in fl if m == n]
        item("scene", f"{n}", "missing" if n not in FEITAS else "partial" if f else "done", "; ".join(f))
    soma("scene", "Scenes in the ROM table")
    op, onde, fora = Counter(), defaultdict(set), Counter()
    for c in rot:
        op.update(c.ops); fora.update(c.t.fora_sub)
        for k in c.ops: onde[k].add(c.n)
    for k, q in sorted(op.items()):
        f = fora.get(k, 0); ok = f == 0                          # quem diz e o conversor (roteiros.py), nao uma lista escrita aqui
        item("command", k, "done" if ok else "partial" if f < op[k] else "missing", f"{q} uses in {len(onde[k])} scripts, e.g. scene {min(onde[k])}")
    soma("command", "Kinds of script command")
    tot, no = sum(len(Roteiro(c.rot).cmd) for c in rot), sum(sum(c.t.fora.values()) for c in rot); res.append(("Script commands, one by one", tot, tot - no, 0, no))
    usa = defaultdict(set)
    for c in rot:
        for i in c.ini: usa[i].add(c.n)
    for i in sorted(usa):
        f = sorted({x for k in (i, i + 256) if ("E", k) in GOLPES_ROM for x in golpe_dados.falta("E", k)})
        item("enemy", f"{i:02X} {NOME(0x0C6500 + 11 * i, 11)}", "partial" if f else "done", f"{len(usa[i])} scenes, first {min(usa[i])}" + (", attack lacks " + " ".join(f) if f else ""))
    soma("enemy", "Enemies that some scene loads")
    lut = [c for c in cs.values() if c.lutas]
    for c in lut:
        item("battle", f"scene {c.n}", "missing" if c.n not in FEITAS else "done", "")
    soma("battle", "Scenes with battles")
    for t, q in (("T", "hero tech"), ("G", "enemy tech"), ("I", "item")):
        for n in sorted(k for x, k in GOLPES_ROM if x == t):
            f = golpe_dados.falta(t, n); nome = NOME(0x0C0B5E + 11 * (242 + n), 11) if t == "T" else ""
            item("tech", f"{q} {n:02X} {nome}".rstrip(), "partial" if f else "done", "lacks " + " ".join(f) if f else "")
    soma("tech", "Techs and items in battle (heroes and enemies)")
    m = set().union(*(c.mus for c in rot), *(c.mus for c in cs.values()))
    for x in sorted(m): item("song", f"{x}", "done" if x in mus else "missing", f"{sum(x in c.mus for c in cs.values())} scenes")
    soma("song", "Songs the scenes ask for")
    e = set().union(*(c.ef for c in rot)) - {255}
    for x in sorted(e): item("effect", f"{x}", "done" if som_pronto(x) else "missing", f"{sum(x in c.ef for c in cs.values())} scenes")
    soma("effect", "Sound effects the scripts ask for")
    for n, c in cs.items():
        if c.baus: item("chests", f"scene {n}: {c.baus}", "done" if n in FEITAS else "missing")
    b = sum(c.baus for c in cs.values()); bf = sum(c.baus for n, c in cs.items() if n in FEITAS); res.append(("Chests", b, bf, 0, b - bf))
    for w in range(MUNDOS): item("world map", f"{w}", "done" if w < MUNDOS_FEITOS else "missing")
    soma("world map", "World maps")
    t = 0x020F91                                        # C2:0F91: a tabela de comandos do roteiro dos mapas, ate a primeira rotina dela
    for k in range((u16(t) - (t & 0xFFFF)) // 2): item("world command", f"{k:02X}", "done" if TRADUZ else "partial", f"C2:{u16(t + 2 * k):04X}")
    soma("world command", "Kinds of script command of the world maps")
    tem = lambda *t: all(any(x in f.read_text("utf8", errors="ignore") for f in (J / "src").glob("*.c")) for x in t)      # o codigo diz se o sistema existe
    m7 = sorted(k for k in fora if k[:2] == "FF" and k != "FF 9F")
    fixos = [("save and load", "done" if tem("sram_bloco") else "missing", ""), ("Mode 7 scenes", "partial" if m7 else "done", "script commands missing: " + ", ".join(m7) if m7 else ""),
             ("battle speed, window and sound options", "done", "main menu"), ("New Game +", "missing" if "FF 9F" in fora else "done", "FF 9F" if "FF 9F" in fora else "")]
    for k, s, n in fixos: item("system", k, s, n)
    larg = max(len(x[1]) for x in linhas); (J / "out/cobertura.txt").write_text("\n".join(f"{a:10s} {b:{larg}s} {s:8s} {n}".rstrip() for a, b, s, n in linhas) + "\n", "utf8")
    md = ["# Coverage: what is in the game and what the porter already does", "", "Written by `python ferramentas/cobertura.py` from the tables of your ROM; run it again after each change. The full list, line by line, goes to `out/cobertura.txt`.",
          "`done` means that the converter and the engine handle it. It does **not** mean that it was compared with the SNES: that is what the checkers in `CONTINUING.md` are for.", "",
          "| In the ROM | Total | Done | Partial | Missing |", "| --- | --- | --- | --- | --- |"] + ["| %s | %s |" % (r[0], " | ".join(f"{v:,}" for v in r[1:])) for r in res]
    md += ["", "## Not done as a system", ""] + [f"- **{k}**: {s}" + (f" ({n})" if n else "") for k, s, n in fixos if s != "done"]
    falta_op = sorted(((k, q) for k, q in op.items() if any(l[0] == "command" and l[1] == k and l[2] != "done" for l in linhas)), key=lambda x: -x[1])
    md += ["", "## Script commands not fully handled, most used first", "", "| Command | Uses | Scripts |", "| --- | --- | --- |"] + [f"| `{k}` | {q} | {len(onde[k])} |" for k, q in falta_op]
    md += ["", f"## Gaps inside the {len(FEITAS)} converted scenes: {len(texto)}", "", "The build stops when a new gap shows up that is not in `ferramentas/faltas_conhecidas.txt`.", "", "| Scene | Missing |", "| --- | --- |"]
    por = defaultdict(list)
    for n, k in fl: por[n].append(k)
    md += [f"| {n} | {'; '.join(v)} |" for n, v in sorted(por.items())]
    (J / "COVERAGE.md").write_text("\n".join(md) + "\n", "utf8")
    for r in res: print("%-36s total %6d  done %6d  partial %4d  missing %6d" % r)


if __name__ == "__main__": principal()

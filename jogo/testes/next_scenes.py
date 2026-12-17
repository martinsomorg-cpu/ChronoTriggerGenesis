"""Which scenes come next: the scenes that the converted ones (GRUPOS in ferramentas/converter.py) lead to and that are not converted yet.
It reads only your ROM (rom.py): the exits of each scene and the scene changes of its script (commands DC to E1).
Usage, from the jogo folder:  python testes/next_scenes.py            (all the scenes not converted yet, and where they are reached from)
                              python testes/next_scenes.py 8          (the exits and script scene changes of scene 8)
                              python testes/next_scenes.py --missing          (how many script commands of the converted scenes the engine runs, in total)
                              python testes/next_scenes.py --missing 464 467   (the script commands of those scenes that the engine does not run yet)"""
import ast, sys
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(J / "ferramentas"))
from rom import Cena, Roteiro, saidas


def grupos():
    """GRUPOS read from the text of converter.py (importing it would run the whole conversion)."""
    t = (J / "ferramentas/converter.py").read_text("utf8")
    i = t.index("\nGRUPOS = ") + 1; k = t.index("[", i); d = 0
    for j in range(k, len(t)):
        if t[j] == "#": j2 = t.index("\n", j); continue
        d += t[j] == "["; d -= t[j] == "]"
        if d == 0: break
    expr = "\n".join(l.split("#")[0] for l in t[k:j + 1].split("\n"))
    return ast.literal_eval(expr)


def destinos(c):
    """[(scene, how)] that scene c leads to: its exits and the scene changes in its script."""
    out = [(s[4], "exit") for s in saidas(c)]
    r = Roteiro(Cena(c).roteiro)
    for p in sorted(r.cmd):
        i = r.cmd[p]
        if 0xDC <= i[0] <= 0xE1 and len(i) > 2: out.append(((i[1] | i[2] << 8) & 0x1FF, f"script {i[0]:02X}"))
    return out


if sys.argv[1:2] == ["--missing"]:
    from roteiros import Traduzido                  # the same translation the converter does; 'fora' counts the commands that become 'nada'
    from collections import Counter
    nums = [int(n) for n in sys.argv[2:]] or sorted({c for g in grupos() for c in g})
    total, fora = 0, Counter()
    for n in nums:
        t = Traduzido(Cena(n).roteiro, lambda tab, k: 0, lambda tipo, k: 0, {})
        total += t.total; fora.update(t.fora)
        if sys.argv[2:]:
            f = sorted(t.fora.items(), key=lambda x: -x[1])
            print(f"scene {n}: {t.total} commands, {sum(t.fora.values())} not run yet:", " ".join(f"{op:02X}x{q}" for op, q in f) or "none")
    q = sum(fora.values())
    print(f"{len(nums)} scene(s){'' if sys.argv[2:] else ' converted (GRUPOS)'}: {total} commands, {q} not run yet ({100 * (total - q) / max(total, 1):.1f}% run):",
          " ".join(f"{op:02X}x{k}" for op, k in fora.most_common()) or "none")
    sys.exit()
if len(sys.argv) > 1:
    for n in map(int, sys.argv[1:]):
        print(f"scene {n} (script {Cena(n).roteiro}, song {Cena(n).musica}):")
        for d, como in destinos(n): print(f"  -> {d:3d}  {como}")
    sys.exit()
feitas = {c for g in grupos() for c in g}
PRETAS = (108, 271)                                 # built by converter.py as black screens (271 empty, 108 with people), outside GRUPOS
falta = {}
for c in sorted(feitas):
    for d, como in destinos(c):
        if d not in feitas and d not in PRETAS: falta.setdefault(d, set()).add(f"{c} ({como})")
print(f"{len(feitas)} scenes converted, plus the black screens {PRETAS[0]} and {PRETAS[1]}. Not converted yet, but reached from a converted one:")
for d in sorted(falta): print(f"  {d:3d}  from {', '.join(sorted(falta[d]))}")
print("The world maps are not scenes here (mundo.py); their entrances are in mundo_rom.py.")

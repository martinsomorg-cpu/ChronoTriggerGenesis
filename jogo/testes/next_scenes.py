"""Which scenes come next: the scenes that the converted ones (GRUPOS in ferramentas/converter.py) lead to and that are not converted yet.
It reads only your ROM (rom.py): the exits of each scene and the scene changes of its script (commands DC to E1).
Usage, from the jogo folder:  python testes/next_scenes.py            (all the scenes not converted yet, and where they are reached from)
                              python testes/next_scenes.py 8          (the exits and script scene changes of scene 8)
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
    for n in map(int, sys.argv[2:]):
        t = Traduzido(Cena(n).roteiro, lambda tab, k: 0, lambda tipo, k: 0, {})
        f = sorted(t.fora.items(), key=lambda x: -x[1])
        print(f"scene {n}: {t.total} commands, {sum(t.fora.values())} not run yet:", " ".join(f"{op:02X}x{q}" for op, q in f) or "none")
    sys.exit()
if len(sys.argv) > 1:
    for n in map(int, sys.argv[1:]):
        print(f"scene {n} (script {Cena(n).roteiro}, song {Cena(n).musica}):")
        for d, como in destinos(n): print(f"  -> {d:3d}  {como}")
    sys.exit()
feitas = {c for g in grupos() for c in g}
falta = {}
for c in sorted(feitas):
    for d, como in destinos(c):
        if d not in feitas: falta.setdefault(d, set()).add(f"{c} ({como})")
print(f"{len(feitas)} scenes converted. Not converted yet, but reached from a converted one:")
for d in sorted(falta): print(f"  {d:3d}  from {', '.join(sorted(falta[d]))}")
print("The world maps are not scenes here (mundo.py); their entrances are in mundo_rom.py.")

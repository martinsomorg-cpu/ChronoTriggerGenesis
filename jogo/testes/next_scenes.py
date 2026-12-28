"""Which scenes come next: the scenes that the converted ones (ferramentas/cenas_feitas.py) lead to and that are not converted yet.
It reads only your ROM (rom.py): the exits of each scene and the scene changes of its script (commands DC to E1).
Usage, from the jogo folder:  python testes/next_scenes.py            (all the scenes not converted yet, and where they are reached from)
                              python testes/next_scenes.py 8          (where scene 8 leads, and what it needs that is not done yet)
                              python testes/next_scenes.py --missing 464 467   (the script commands of those scenes that the engine does not run yet)"""
import sys
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(J / "ferramentas"))
from rom import Cena, Roteiro, saidas
from cenas_feitas import GRUPOS


def precisa(n):
    """What scene n asks for that the build does not have yet: one line for each thing, with what to do."""
    import re
    from efeitos import FIXOS, continuo
    from batalha import INIMIGOS
    c = Cena(n); r = Roteiro(c.roteiro); ops = list(r.cmd.values()); out = []
    mus = {c.musica} | {i[1] for i in ops if i[0] == 0xEA} | {i[2] for i in ops if i[0] == 0xEC and i[1] in (0x10, 0x11, 0x14)}
    m = (J / "ferramentas/musica.py").read_text("utf8"); tem = {int(x) for x in re.findall(r"\d+", re.search(r"^USADAS = \{([^}]*)\}", m, re.M)[1])}
    txt = J / "res/musicas.txt"
    if txt.exists(): tem |= {int(x) for x in re.findall(r"\d+", txt.read_text())}
    falta = sorted(x for x in mus if 0 < x < 128 and x not in tem)
    if falta: out.append(f"songs {falta}: python ferramentas/receita.py N, then add N to USADAS in ferramentas/musica.py (until then the scene is silent)")
    ef = sorted({i[1] for i in ops if i[0] == 0xE8} | {i[2] for i in ops if i[0] == 0xEC and i[1] in (0x18, 0x19)})
    sem = [e for e in ef if e not in FIXOS and not (J / f"dados_privados/efeitos/{e:03d}.wav").exists()]
    if sem: out.append(f"sound effects not recorded {sem}: python ferramentas/gravar_efeitos.py {' '.join(map(str, sem))}")
    ini = sorted({i[1] for i in ops if i[0] == 0x83})
    novos = [e for e in ini if e not in INIMIGOS]
    if any(i[0] == 0xD8 for i in ops): out.append(f"battles: {'all enemies known' if not novos else f'enemies not in batalha.py yet: {novos} (without them the scene has no battle)'}")
    from roteiros import Traduzido
    t = Traduzido(c.roteiro, lambda tab, k: 0, lambda tipo, k: 0, {}); f = sorted(t.fora.items(), key=lambda x: -x[1])
    out.append(f"script: {t.total} commands, {sum(t.fora.values())} not run yet" + (": " + " ".join(f"{op:02X}x{q}" for op, q in f) if f else ""))
    return out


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
        for l in precisa(n): print("  needs", l) if not l.startswith("script") else print(" ", l)
    sys.exit()
feitas = {c for g in GRUPOS for c in g}
falta = {}
for c in sorted(feitas):
    for d, como in destinos(c):
        if d not in feitas: falta.setdefault(d, set()).add(f"{c} ({como})")
print(f"{len(feitas)} scenes converted. Not converted yet, but reached from a converted one:")
for d in sorted(falta): print(f"  {d:3d}  from {', '.join(sorted(falta[d]))}")
print("The world maps are not scenes here (mundo.py); their entrances are in mundo_rom.py.")

"""Compares your ROM with the SNES game, scene by scene, and says what is ready. Needs jogo/out/rom.bin (python build.py) and your SNES ROM.
  python testes/judge.py                 every scene that is converted
  python testes/judge.py 5,8,120         only these scenes
Both games run side by side in emulators: picture, characters, animation, texts, story, camera, the first frames of each scene, the menu. The result is out/TRAVA.txt: a scene is ready only when
every judge compared it and none refused it. The pictures of both games stay in out/judge/fotos."""
import os, re, subprocess, sys, time
from pathlib import Path
J = Path(__file__).resolve().parents[1]; P = J / "out/judge"; T = J / "testes"; Q = T / "juizes"; sys.path.insert(0, str(J / "ferramentas")); sys.dont_write_bytecode = True


NAMES = {"imagem": "picture and colours", "tom": "colour pulled to one side", "clarao": "flash when the scene opens", "trama": "checkerboard and still parts", "gente": "characters", "anima": "moving scenery", "camera": "camera",
         "falas": "texts", "historia": "what the script does", "entrada": "scene loading and memory", "menu": "opening and closing the menu", "liso": "drawing that became a flat patch", "tinta": "whole-screen colour", "pisca": "areas that blink"}


def resumo(cs):
    """What out/TRAVA.txt says of these scenes, in one line per judge."""
    import trava
    L = (J / "out/TRAVA.txt").read_text("utf8").split("\n"); no, un, other, porta = {}, {}, set(), set()
    for l in L:
        m = re.match(r"cena (\d+): (reprovado|nao comparado)?:? ?([^:]*)", l)
        if not m or int(m[1]) not in cs: continue
        k = next((k for k, v in trava.JUIZES.items() if v == m[3].strip()), None)
        if k is None: (porta if "leva a cena" in l else other).add(int(m[1])); continue
        (no if m[2] == "reprovado" else un).setdefault(k, []).append(int(m[1]))
    bad = other | {n for d in (no, un) for v in d.values() for n in v}; mostra = lambda v: " ".join(map(str, sorted(set(v))[:15])) + (" ..." if len(set(v)) > 15 else "")
    print(f"\n{len(set(cs) - bad)} of {len(set(cs))} scenes pass everything")
    for d, t in ((no, "refused"), (un, "not compared")):
        for k, v in sorted(d.items(), key=lambda q: -len(q[1])): print(f"  {t:13}{NAMES.get(k, k):42}{len(set(v)):4}  scenes {mostra(v)}")
    if porta: print(f"  {'note':13}{'has a door to a scene that is not in this ROM':42}{len(porta):4}  scenes {mostra(porta)}")
    if other: print(f"  {'missing':13}{'something the converter does not do yet':42}{len(other):4}  scenes {mostra(other)}")


def main():
    if "--help" in sys.argv: print(__doc__); return 0
    from cenas_feitas import GRUPOS
    R, S = J / "out/rom.bin", J / "out/symbol.txt"; todas = [n for g in GRUPOS for n in g if n < 496]; C = sys.argv[1] if len(sys.argv) > 1 else ",".join(map(str, todas))
    if not R.exists(): print("jogo/out/rom.bin does not exist: run python build.py first"); return 1
    pedidas = [int(x) for x in C.split(",")]; fora = [n for n in pedidas if n not in todas]
    if fora: print("not in this ROM (not converted, so not ready):", *fora)
    C = ",".join(str(n) for n in pedidas if n in todas)
    if not C: return 1
    if not (J.parent / "referencia/gabarito").is_dir(): print("the pictures of the original are not here yet: run build.cmd first (step 2 makes them)"); return 1
    (P / "fotos").mkdir(parents=True, exist_ok=True); env = dict(os.environ, CTMD_ROM=str(R), CTMD_SIMB=str(S), CTMD_J=str(J), PYTHONIOENCODING="utf8", OPENBLAS_NUM_THREADS="1"); a = [str(P), str(R), str(S)]
    L = [("picture and colours", Q / "juiz_cenas.py", a + [C]), ("characters", Q / "juiz_gente.py", a + [C]), ("moving scenery", Q / "juiz_anima.py", a + [C]), ("checkerboard and still parts", Q / "juiz_trama.py", [C, str(P)]),
         ("drawing that became a flat patch", T / "juiz_liso.py", [str(P)]), ("areas that blink", T / "juiz_pisca.py", [str(P)]), ("whole-screen colour", T / "juiz_tinta.py", a + [C]), ("picture against the best the console can do", T / "juiz_imagem.py", [str(J), *C.split(",")]), ("colour of each person", T / "juiz_gente_cor.py", [str(P)]),
         ("texts", Q / "juiz_falas.py", a), ("story", Q / "juiz_fim.py", a + [C]), ("first frames of each scene", T / "juiz_entrada.py", [str(P)]), ("camera", T / "juiz_camera.py", [str(R), str(S), C]),
         ("the menu opens in every scene", T / "menu_em_todas.py", [str(P)]), ("result", T / "placares.py", [str(R), str(P)]), ("what is ready", J / "ferramentas/trava.py", [])]
    trava = J / "out/TRAVA.txt"; trava.unlink(missing_ok=True)
    for i, (nome, prog, args) in enumerate(L, 1):
        print(f"[{i:2}/{len(L)}] {nome} ...", end="", flush=True); t = time.time(); log = P / f"{prog.stem}.log.txt"
        with open(log, "wb") as h: c = subprocess.run([sys.executable, "-B", "-X", "utf8", str(prog), *args], cwd=J, env=env, stdout=h, stderr=subprocess.STDOUT).returncode
        print(f" {time.time() - t:.0f} s" + ("" if not c or prog.stem == "trava" else f"  STOPPED with an error: out/judge/{log.name}"))
    if not trava.exists(): print("\nThe result could not be put together. The reason:\n   " + "\n   ".join(log.read_text("utf8", "replace").strip().split("\n")[-4:])); return 1
    resumo([int(x) for x in C.split(",")])
    print("\nThe list, scene by scene: jogo/out/TRAVA.txt"); return 0


if __name__ == "__main__": sys.exit(main())

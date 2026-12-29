"""Tries scenes of the original in a ROM of their own, without touching your build. Run it from the jogo folder:
  python testes/try_scenes.py 84,100,126        converts them, builds a small ROM and compares each one with the SNES game
  python testes/try_scenes.py 84,100 --build    only builds
The copy is in ../try_scenes (removed and made again when you delete it); what did not change is reused, so a second run is quick. The ROM starts like the real game: to go straight to a scene in an
emulator, the judges and ferramentas/pula.py write the scene number in memory."""
import os, re, shutil, subprocess, sys, time
from pathlib import Path
J = Path(__file__).resolve().parents[1]; P = J.parent / "try_scenes"


def run(cmd, log, **amb):
    t = time.time(); print(f"{log} ...", end="", flush=True)
    with open(P / "out" / log, "wb") as h: r = subprocess.run(cmd, stdout=h, stderr=subprocess.STDOUT, cwd=P, env=dict(os.environ, PYTHONIOENCODING="utf8", OPENBLAS_NUM_THREADS="1", **amb)).returncode
    print(f" {time.time() - t:.0f} s" + (" FAILED" if r else ""))
    if r: print("\n".join("   " + l[:180] for l in (P / "out" / log).read_text("utf8", "replace").strip().split("\n")[-8:])); sys.exit(1)


def main():
    a = [x for x in sys.argv[1:] if x[0] != "-"]
    if not a or "--help" in sys.argv: print(__doc__); return 0
    cs = [int(x) for x in a[0].split(",")]; bad = [c for c in cs if not 0 <= c < 496]
    if bad: print("not scenes (0 to 495):", bad); return 1
    if not (J / "out/rom.bin").exists(): print("build the game once first: python build.py"); return 1
    (P / "out").mkdir(parents=True, exist_ok=True)
    for d in ("ferramentas", "src", "res", "motor_som", "testes", "dados_privados", "m7_dados"):
        if (J / d).exists(): shutil.copytree(J / d, P / d, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"), copy_function=lambda o, q: q if os.path.exists(q) and os.path.getmtime(q) == os.path.getmtime(o) else shutil.copy2(o, q))
    for f in ("makefile", "monta.cmd"): shutil.copy2(J / f, P / f)
    for f in (J / "out").glob("*"):
        if f.is_file() and (f.name in ("secoes.txt",) or f.name.startswith(("mundo_", "efeitos", "grupo_5_439", "grupo_434"))): shutil.copy2(f, P / "out")
    if (J / "out/som/efeitos/efeitos.pkl").exists(): (P / "out/som/efeitos").mkdir(parents=True, exist_ok=True); shutil.copy2(J / "out/som/efeitos/efeitos.pkl", P / "out/som/efeitos")      # the coverage asks which sounds exist
    f = P / "ferramentas/cenas_feitas.py"; s = f.read_text("utf8"); i, j = s.index("GRUPOS = ["), s.index("PRETAS =")
    f.write_text(s[:i] + "GRUPOS = " + repr([(5, 439), (434,)] + [(c,) for c in cs if c not in (5, 434, 439)]) + "\n" + s[j:], "utf8")
    run([sys.executable, "-B", "ferramentas/converter.py"], "convert.txt"); run(["cmd", "/c", ".\\monta.cmd"], "build.txt"); print("ROM:", P / "out/rom.bin")
    return 0 if "--build" in sys.argv else subprocess.run([sys.executable, "-B", "testes/judge.py", ",".join(map(str, cs))], cwd=P).returncode


if __name__ == "__main__": sys.exit(main())

"""Builds the whole game from your ROM: captures, conversion, compilation. Run it from the jogo folder:
  python build.py            everything; what did not change since the last time comes from the cache in out\\
  python build.py --from N   starts at step N (see --list)
  python build.py --to N     stops after step N
  python build.py --list     the steps, with the time each one took here the last time
Each step writes its messages to out\\build\\. When something fails, the reason is shown and `report.cmd` packs what an issue needs."""
import json, os, re, subprocess, sys, time
from pathlib import Path

J = Path(__file__).resolve().parent; LOG = J / "out/build"; LOG.mkdir(parents=True, exist_ok=True); (J / "res").mkdir(exist_ok=True); TIMES = LOG / "times.json"
PY = [sys.executable, "-B", "-X", "utf8"]
t = lambda f, *a: PY + ["ferramentas/" + f + ".py", *a]
STEPS = [("check the ROM", t("rom_confere")),
         ("play the original and capture the few screens that are not in the ROM as data", t("make_captures")),
         ("music and sound effects", t("som_gera")),
         ("race, tunnel, clock and filmed scenes", t("m7_dados")),
         ("race rules", t("corrida_regras")),
         ("tables of the original", t("tabelas_rom")),
         ("world maps", t("mundo")),
         ("battle rules, part 1", t("golpe_motor")),
         ("battle rules, part 2", t("regras")),
         ("fog, snow and clouds", t("camada3")),
         ("battle moves", t("golpe_dados")),
         ("screen effects", t("efeitos_tela")),
         ("scenes (the long one)", t("converter")),
         ("coverage: nothing may be missing in silence", t("cobertura", "--confere")),
         ("sound into the cartridge", t("som_banco")),
         ("credits", t("creditos")),
         ("battle screen", t("batalha")),
         ("menus", t("menu_regras")),
         ("filmed scenes, part 1", t("cenas_fita")),
         ("filmed scenes, part 2", t("fita")),
         ("sound driver", t("motor_som")),
         ("compile", ["cmd", "/c", ".\\monta.cmd"])]


sys.stdout.reconfigure(errors="replace")         # an old console cannot show every letter


def clock(s): return f"{int(s) // 60}:{int(s) % 60:02d}"


def main():
    times = json.loads(TIMES.read_text()) if TIMES.exists() else {}
    steps = [(i, n, c) for i, (n, c) in enumerate(STEPS, 1)]
    if "--help" in sys.argv: print(__doc__); return 0
    if "--list" in sys.argv:
        for i, n, _ in steps: print(f"{i:2}  {n}" + (f"  ({clock(times[n])})" if n in times else ""))
        return 0
    start = int(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 1; end = int(sys.argv[sys.argv.index("--to") + 1]) if "--to" in sys.argv else len(STEPS); begin = time.time()
    env = dict(os.environ, PYTHONIOENCODING="utf8"); env.setdefault("OPENBLAS_NUM_THREADS", "1"); java = J.parent / "ferramentas/java/bin"
    if java.exists(): env["PATH"] = f"{java};{env['PATH']}"
    for i, name, cmd in steps:
        if i < start: continue
        if i > end: print("stopped here, as asked"); return 0
        print(f"[{i:2}/{len(STEPS)}] {name} ...", end="", flush=True); log = LOG / f"{i:02d}.txt"; a = time.time()
        with open(log, "wb") as h: code = subprocess.run(cmd, cwd=J, env=env, stdout=h, stderr=subprocess.STDOUT).returncode
        if code:
            print(" FAILED\n"); text = re.sub(r"\x1b\[[0-9;]*[mK]", "", log.read_text("utf8", "replace")).strip().split("\n")
            why = [l for l in text if re.search(r"(?i)\berror:|undefined reference|No such file|\*\*\*|No rule|overflowed|Traceback", l)][:12] if cmd[0] == "cmd" or "monta" in str(cmd) else []      # the compiler warns a lot after the real error
            print("\n".join("    " + l[:200] for l in why or text[-12:]))
            print(f"\nAll the messages of this step: jogo\\out\\build\\{log.name}\nFix it and go on from here: .\\build.cmd --from {i}\nTo ask for help: report.cmd (double click)"); return 1
        times[name] = round(time.time() - a, 1); TIMES.write_text(json.dumps(times)); print(f" {clock(times[name])}")
    r = J / "out/rom.bin"; print(f"\nDone in {clock(time.time() - begin)}. The game: jogo\\out\\rom.bin ({r.stat().st_size / 2**20:.2f} MB)\nTo play: play.cmd   For EverDrive and BlastEm: jogo\\out\\rom_everdrive.bin"); return 0


if __name__ == "__main__": sys.exit(main())

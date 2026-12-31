"""What GitHub checks at each change, with no ROM: every Python file compiles, the links between the documents work and no game data came in.
Run it from the project folder: python check_repo.py"""
import ast, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ALLOWED = {"testrom.bin", "formula.png", "turning_floor.png", "photo_fair.png", "photo_map.png", "photo_battle.png", "photo_menu.png", "photo_trial.png", "photo_race.png", "photo_castle.png", "photo_bridge.png", "Test ROM MD - BlastEm and RW Cartridge.bin", "Test ROM MD - Retroarch and Genesis Plus GX.bin"}
FORBIDDEN = {".sfc", ".smc", ".bin", ".gen", ".md_rom", ".sta", ".srm", ".wav", ".spc", ".pkl", ".npy", ".brr", ".vgm", ".xgm", ".xgc", ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".mp4", ".zip", ".7z", ".npz", ".zx0"}
COLORS = re.compile(r"jogo/ferramentas/mapas/dados/\w+\.npz$")       # which Genesis color each tile of the world maps uses: chosen here, a few KB
MADE = re.compile(r"jogo/src/(dados.*\.[ch]|cenario_.*|rola_.*|batalha_dados\..*|janelas_dados\..*|creditos_dados\.c|fita_dados\..*|golpe_dados\..*|lista_.*\.h|neve_dados\.h|menu_arte\.c|menu_rom\.s|mundo_dados\..*|mundo_rom\.s|regras_rom\.s|tabelas_rom\.h|relogio\.s|motor_som\..*|m7/m7_dados\.s|m7/regras\.c)$|modo7/src/regras\.c$")
LISTS = {"jogo/ferramentas/regras_exec.json", "jogo/ferramentas/menu_regras.json", "jogo/ferramentas/mapas/mundo_regras.json", "jogo/ferramentas/mapas/cortes.json"}      # addresses only
NAMED = re.compile(r"(?<![\w.>*{}-])[A-Za-z]\w{3,}\.(?:py|sh|js|ps1)\b")          # a program that a text or a comment sends people to
OTHERS = {"Node.js", "traduz.py"}          # not files of the repository: a tool, and a program the build writes for itself
SECRET = re.compile(r"[\w.+-]+@(?:gmail|hotmail|outlook|yahoo|icloud)\.\w+|[A-Z]:[\\/]+Users[\\/]+(?!<)\w+|\bgh[pousr]_\w{20,}|AKIA[0-9A-Z]{16}")


def imports(tree, f, own, bad):
    """Every module a program asks for is part of Python, in requirements.txt or in this repository."""
    ok = {"PIL" if l.startswith("pillow") else re.split(r"[=<>~]", l)[0].strip() for l in (ROOT / "requirements.txt").read_text("utf8").split("\n")}
    for n in ast.walk(tree):
        for m in [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and n.module and not n.level else []:
            m = m.split(".")[0]
            if m not in sys.stdlib_module_names and m not in own and m not in ok: bad.append(f"{f}:{n.lineno}: imports {m}, which is not in this repository")


def main():
    files = [Path(p) for p in subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, encoding="utf8").stdout.split("\n") if p]; bad = []
    if not files or "--all" in sys.argv: files = [p.relative_to(ROOT) for p in ROOT.rglob("*") if p.is_file() and not {".git", "__pycache__", "out", "downloads", "SGDK-2.11", "blastem", "emulador-teste", "dados_privados"} & set(p.parts)]      # without git: every file of the folder
    own = {p.stem for p in ROOT.rglob("*.py")} | {p.name for f in files for p in f.parents}
    names = {f.name for f in files}
    inside = {f.as_posix() for f in files} | {p.as_posix() for f in files for p in f.parents}      # what really goes to GitHub, and not what is only on this PC
    for f in files:
        full = ROOT / f
        if not full.exists(): continue
        p = f.as_posix()
        if MADE.match(p): bad.append(f"{f}: the build makes this file from the ROM; it does not come in"); continue
        if f.suffix.lower() in FORBIDDEN and f.name not in ALLOWED and not (COLORS.match(p) and full.stat().st_size < 8192): bad.append(f"{f}: this kind of file can hold game data"); continue
        b = full.read_bytes()
        if b"\0" in b:
            if f.name not in ALLOWED and not COLORS.match(p): bad.append(f"{f}: a file that is not text can hold game data")
            continue
        s = b.decode("utf8", "replace")
        if len(b) > 1_500_000: bad.append(f"{f}: {len(b):,} bytes of text; generated files do not come in")
        if p not in LISTS and (n := len(re.findall(r"(?<![\w.])(?:0x[0-9A-Fa-f]{1,8}|\d{1,5})\s*,", s))) > 1500 and n * 7 > len(s) * .8: bad.append(f"{f}: {n} numbers in a row; looks like data of the game")
        for m in NAMED.finditer(s):
            if m[0] not in names and m[0] not in OTHERS: bad.append(f"{f}: speaks of {m[0]}, which is not in this repository")
        for m in SECRET.finditer(s): bad.append(f"{f}: personal data or key: {m[0][:12]}...")
        if f.suffix == ".py":
            try: imports(ast.parse(s, str(f)), f, own, bad)
            except SyntaxError as e: bad.append(f"{f}:{e.lineno}: {e.msg}")
        if f.suffix == ".md":
            for link in re.findall(r"\]\(([^)\s]+)\)", s) + re.findall(r'<img[^>]*\ssrc="([^"]+)"', s):
                p = link.split("#")[0]
                if p and not re.match(r"\w+:", p) and Path(os.path.normpath(f.parent / p)).as_posix() not in inside: bad.append(f"{f}: broken link {link}")
    print("\n".join(bad) or f"{len(files)} files checked, nothing wrong"); return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())

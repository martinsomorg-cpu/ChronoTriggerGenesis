"""Packs what an issue needs into jogo\\out\\report.zip: versions, the last build messages and the size and SHA-1 of the ROM you built.
No game data goes in, and your user name and folder are taken out of the messages."""
import hashlib, platform, re, subprocess, sys, zipfile
from pathlib import Path

J = Path(__file__).resolve().parent.parent; HOME = Path.home()


sys.stdout.reconfigure(errors="replace")         # an old console cannot show every letter


def clean(s):
    for p in {str(J.parent), str(HOME)}:
        for v in (p.replace("\\", "\\\\"), p, p.replace("\\", "/")): s = re.sub(re.escape(v), "<folder>", s, flags=re.I)
    return re.sub(rf"\b{re.escape(HOME.name)}\b", "<user>", s, flags=re.I) if len(HOME.name) > 2 else s


def run(*c):
    try: r = subprocess.run(c, capture_output=True, text=True, errors="replace", cwd=J); return (r.stdout + r.stderr).strip().split("\n")[0]
    except OSError: return "not found"


def sha(f): return f"{f.name}: {f.stat().st_size:,} bytes, SHA-1 {hashlib.sha1(f.read_bytes()).hexdigest()}" if f.exists() else f"{f.name}: not there"


def main():
    pip = [l for l in subprocess.run([sys.executable, "-m", "pip", "list"], capture_output=True, text=True).stdout.split("\n") if re.match(r"(numpy|pillow)\s", l, re.I)]
    info = [f"project: {run('git', 'log', '-1', '--format=%h %cs')}", f"windows: {platform.platform()}", f"python: {platform.python_version()} {platform.architecture()[0]}", *pip, f"java: {run('java', '-version')}",
            f"cores of the processor: {__import__('os').cpu_count()}", f"compiler: {run(str(J.parent / 'ferramentas/SGDK-2.11/bin/gcc.exe'), '--version')}",
            *(sha(J.parent / "ferramentas/emulador-teste" / n) for n in ("snes9x_libretro.dll", "genesis_plus_gx_libretro.dll")), sha(J / "dados_privados/rom.sfc"), sha(J / "out/rom.bin")]
    out = J / "out/report.zip"; out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("versions.txt", clean("\n".join(info)))
        for f in sorted((J / "out/build").glob("*.txt")): z.writestr("build/" + f.name, clean(f.read_text("utf8", "replace"))[-200_000:])
    print(clean("\n".join(info))); print(f"\nReady: jogo\\out\\{out.name}. Open it and look before you attach it to the issue.")


if __name__ == "__main__": main()

#!/usr/bin/env python3
"""Installs everything the project needs, checks it, and can go all the way to the finished ROM.
Run it from the project folder:
  install.cmd                       install and check
  install.cmd "D:\\my games\\rom.sfc"  the same, puts your ROM in place and builds the game
  install.cmd --check               only say what is missing (downloads nothing)
Run it again at any time: what is ready is skipped. Nothing is installed outside this folder, except the two Python packages."""
import ctypes, hashlib, os, platform, shutil, stat, subprocess, sys, time, urllib.request, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOOLS, GAME = ROOT / "ferramentas", ROOT / "jogo"
MIRROR = os.environ.get("CTG_MIRROR")                    # a folder with the same files, for a PC without internet
NEED_GB = 6

# name, folder, address, bytes (None: the site replaces the file every day), inner folder to drop, {file: SHA-256 (None = only has to exist)}
PACKS = [
    ("SGDK 2.11 (compiler and libraries for the Genesis)", TOOLS / "SGDK-2.11", "https://github.com/Stephane-D/SGDK/releases/download/v2.11/sgdk211.7z", 54060415, "bin/gcc.exe",
     {"bin/gcc.exe": "35eadf621f2bd40c41ee67b5f57c5a80745b55dcae20abb7dfc080aa9c442b03", "bin/rescomp.jar": "502a467047df66b7e4c24023fa2ccdceae3e963aee664ede4bdc28fb0f55e603", "md.ld": None, "lib/libmd.a": None, "res/libres.h": None, "inc/genesis.h": None}),
    ("Java runtime 21 (SGDK uses it to pack the data)", TOOLS / "java", "https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/OpenJDK21U-jre_x64_windows_hotspot_21.0.13.1_2.zip", 49108427, "bin/java.exe",
     {"bin/java.exe": None}),
    ("Snes9x core (runs the original game)", TOOLS / "emulador-teste", "https://buildbot.libretro.com/nightly/windows/x86_64/latest/snes9x_libretro.dll.zip", None, "snes9x_libretro.dll",
     {"snes9x_libretro.dll": None}),
    ("Genesis Plus GX core (runs the port in the tests)", TOOLS / "emulador-teste", "https://buildbot.libretro.com/nightly/windows/x86_64/latest/genesis_plus_gx_libretro.dll.zip", None, "genesis_plus_gx_libretro.dll",
     {"genesis_plus_gx_libretro.dll": None}),
    ("BlastEm 1.0.0 (to play)", TOOLS / "blastem/blastem-win64-1.0.0", "https://www.retrodev.com/blastem/blastem-win64-1.0.0.zip", 3038866, "blastem.exe",
     {"blastem.exe": "348e10d943f8e4a4eb8daf718fa2f475fa09b4b9f7583cdf048ff6e805859e54"}),
]
TESTED = {"snes9x_libretro.dll": "563bbe4bc236f92f2556d18ebd51f0a60232c35fc457700a3a2aa599458f8e5a", "genesis_plus_gx_libretro.dll": "40dffc1c321d492fb57f770df84e769aeccf33d29f9c42ae2c78218470ada54b"}


sys.stdout.reconfigure(errors="replace")         # an old console cannot show every letter


def stop(*lines):
    print("\n[STOPPED]", "\n          ".join(lines)); sys.exit(1)


def sha(f):
    h = hashlib.sha256()
    with open(f, "rb") as a:
        while b := a.read(1 << 20): h.update(b)
    return h.hexdigest()


def missing(folder, files):
    """What is wrong in the folder, or None."""
    for name, want in files.items():
        f = folder / name
        if not f.is_file(): return f"{name} is not there"
        if want and sha(f) != want: return f"{name} is not the expected version"
    return None


def fetch(url, size):
    name = url.rsplit("/", 1)[1]; box = TOOLS / "downloads"; box.mkdir(parents=True, exist_ok=True); f = box / name
    if f.is_file() and size and f.stat().st_size == size: return f
    if MIRROR:
        src = Path(MIRROR) / name
        if not src.is_file(): stop(f"{name} is not in the mirror folder {MIRROR}")
        shutil.copyfile(src, f)
    else:
        part = f.with_name(name + ".part")
        for attempt in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "installer"}), timeout=60) as r, open(part, "wb") as w:
                    total, got = int(r.headers.get("Content-Length") or 0), 0
                    while b := r.read(1 << 18):
                        w.write(b); got += len(b); print(f"\r    {got / 2**20:6.1f} of {total / 2**20:.1f} MB", end="", flush=True)
                print()
                if total and got != total: raise OSError(f"only {got} of {total} bytes came")
                part.replace(f); break
            except OSError as e:
                print(f"\n    download failed ({e}); try {attempt + 1} of 3")
        else: stop(f"could not download {url}", "Check the internet connection, or download it with a browser into", str(box), "and run install.cmd again.")
    if size and f.stat().st_size != size and not MIRROR: f.unlink(); stop(f"{name} came with another size: the site changed the file.", "Please open an issue on GitHub.")
    return f


def wipe(box):
    """Deletes our temporary folder. SGDK brings a read-only folder, and an antivirus may hold a file for a moment: neither may stop the installation."""
    def again(do, path, _):
        try: os.chmod(path, stat.S_IWRITE); do(path)
        except OSError: pass
    for wait in (0, 1, 3):
        time.sleep(wait)
        if not box.exists(): break
        shutil.rmtree(box, onexc=again)


def unpack(f, folder, mark):
    """Opens the package in its own empty folder, finds where `mark` is and copies from there."""
    box = TOOLS / "downloads" / (f.name + "_open")
    wipe(box); box.mkdir(exist_ok=True)
    if f.suffix == ".zip":
        with zipfile.ZipFile(f) as z: z.extractall(box)              # zipfile keeps every path inside the folder
    else:
        tar = Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32/tar.exe"
        r = subprocess.run([str(tar), "-xf", str(f), "-C", str(box)], capture_output=True, text=True) if tar.exists() else None
        if not r or r.returncode:
            seven = next((p for p in (shutil.which("7z"), "C:/Program Files/7-Zip/7z.exe") if p and Path(p).exists()), None)
            if not seven or subprocess.run([seven, "x", "-y", f"-o{box}", str(f)], capture_output=True).returncode:
                stop(f"Windows could not open {f.name}.", "Install 7-Zip (https://www.7-zip.org) and run install.cmd again.")
    hit = sorted(box.rglob(Path(mark).name), key=lambda p: len(p.parts)); hit = [p for p in hit if p.as_posix().endswith(mark)]
    if not hit: stop(f"{f.name} does not have {mark} inside.")
    top = hit[0].parents[len(Path(mark).parts) - 1]; folder.mkdir(parents=True, exist_ok=True)
    shutil.copytree(top, folder, dirs_exist_ok=True); wipe(box)


def has_java():
    try: return subprocess.run(["java", "-version"], capture_output=True).returncode == 0
    except OSError: return False


def the_pc():
    if platform.system() != "Windows": stop("This installer is for Windows. The other systems are not supported yet.")
    if sys.version_info < (3, 12) or ctypes.sizeof(ctypes.c_void_p) != 8: stop(f"Python 3.12 or newer, 64-bit, is needed. This one is {platform.python_version()}, {platform.architecture()[0]}.", "Get it at https://www.python.org")
    if " " in str(ROOT) or not str(ROOT).isascii(): stop(f"The folder is {ROOT}", "The compiler does not work with spaces or accents in the path. Move the project to a short one, such as C:\\ctg")
    free = shutil.disk_usage(ROOT).free / 2**30
    if free < NEED_GB: stop(f"Only {free:.1f} GB free on this disk; the build needs {NEED_GB} GB.")
    print(f"[ok] Python {platform.python_version()}, 64-bit; folder {ROOT}; {free:.0f} GB free")


def packages(check):
    want = [l.split("==") for l in (ROOT / "requirements.txt").read_text().split() if "==" in l]
    from importlib.metadata import version, PackageNotFoundError
    def have(n):
        try: return version(n)
        except PackageNotFoundError: return None
    bad = [n for n, v in want if not have(n)]
    if bad and check: print("[missing] Python packages:", ", ".join(bad)); return False
    if bad and subprocess.run([sys.executable, "-m", "pip", "install", "--only-binary", ":all:", "-r", str(ROOT / "requirements.txt")]).returncode: stop("pip could not install the Python packages (the reason is above).")
    for n, v in want:
        h = version(n) if not bad else subprocess.run([sys.executable, "-c", f"from importlib.metadata import version; print(version('{n}'))"], capture_output=True, text=True).stdout.strip()
        print(f"[ok] {n} {h}" + ("" if h == v else f" (tested with {v})"))
    return True


def tools(check):
    ok = True
    for name, folder, url, size, mark, files in PACKS:
        why = missing(folder, files)
        if why and mark == "bin/java.exe" and has_java(): print("[ok] Java: the one already in Windows"); continue
        if why and check: print(f"[missing] {name}: {why}"); ok = False; continue
        if why:
            print(f"[....] {name}"); unpack(fetch(url, size), folder, mark); why = missing(folder, files)
            if why: stop(f"{name}: {why}, even after installing it.")
        print(f"[ok] {name}")
        for f in files:
            if f in TESTED and sha(folder / f) != TESTED[f]: print(f"     note: a newer build than the one this project was tested with. If a capture step fails, say so in the issue.")
    return ok


def rom(given):
    dest = GAME / "dados_privados/rom.sfc"
    if given:
        src = Path(given)
        if not src.is_file(): stop(f"There is no file at {given}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists(): shutil.copyfile(src, dest)
    if not dest.exists(): print(f"[missing] your ROM. Run: install.cmd \"path of your ROM\""); return False
    r = subprocess.run([sys.executable, "-B", "ferramentas/rom_confere.py", *(["--strip-header"] if dest.stat().st_size % 1024 == 512 else [])], cwd=GAME)
    if r.returncode: dest.unlink() if given else None; stop("This ROM cannot be used (the reason is above).")
    print("[ok] your ROM"); return True


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]; check = "--check" in sys.argv
    if "--help" in sys.argv: print(__doc__); sys.exit()
    the_pc(); ok = packages(check) & tools(check); have = rom(args[0] if args else None)
    if check: print("\nEverything is installed." if ok and have else "\nRun install.cmd to install what is missing."); sys.exit(0 if ok and have else 1)
    if not have: print("\nThe programs are installed. Only your ROM is missing."); sys.exit()
    if args or "--build" in sys.argv: sys.exit(subprocess.run([sys.executable, "-B", "build.py"], cwd=GAME).returncode)
    print("\nAll set. To build the game: build.cmd")

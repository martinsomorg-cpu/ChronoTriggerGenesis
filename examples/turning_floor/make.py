"""A floor that turns and stretches like Mode 7 of the SNES, with the engine of this project and nothing of Chrono Trigger inside.
  python make.py                builds out/rom.bin with a floor drawn right here
  python make.py my_floor.png   the same with your own square picture (512 x 512 is the ideal size; it repeats in every direction)
Needs Python with numpy and pillow (requirements.txt) and SGDK 2.11: the one install.cmd puts in ferramentas/, or the folder in the GDK variable.
How it works, step by step: TECHNICAL_GUIDE.md, part 1."""
import os, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; OUT = HERE / "out"; P = OUT / "project"
sys.dont_write_bytecode = True; sys.path.insert(0, str(ROOT / "modo7/ferramentas"))
import giro_tex as G                                  # the converter of the game: texture, colors, ready pieces of program
from cores import CLARO, lab, palavra


def own_floor():
    """512 x 512 dots: grass, a road that closes a lap, water, and marks that show the turning."""
    y, x = np.mgrid[0:512, 0:512]; r = np.hypot((x - 256) / 1.15, y - 256); im = np.zeros((512, 512, 3), np.uint8)
    im[:] = (56, 128, 48); im[(x // 32 + y // 32) % 2 == 0] = (72, 152, 56)                          # grass
    road = abs(r - 168) < 30; im[road] = (112, 112, 120); im[abs(abs(r - 168) - 29) < 3] = (232, 232, 224)      # road and its edges
    a = np.arctan2(y - 256, x - 256); im[(abs(r - 168) < 2.5) & (np.sin(a * 28) > 0)] = (240, 208, 64)        # middle line
    im[r < 84] = (40, 88, 184); im[(r < 84) & (np.sin(x / 5 + np.sin(y / 9) * 2) > .8)] = (96, 152, 224)       # lake
    im[(r >= 84) & (r < 94)] = (208, 184, 120)                                                           # beach
    s = (abs(y - 256) < 16) & (x > 256) & road; im[s] = np.where(((x // 8 + y // 8) % 2 == 0)[s][:, None], 240, 24)        # start line
    return Image.fromarray(im)


def ball(n):
    """A ball of n x n dots, in the colors 1 to 4 of its palette, cut into tiles in the order of the sprites (top to bottom, then right)."""
    y, x = np.mgrid[0:n, 0:n] + .5; d = np.hypot(x - n / 2, y - n / 2) / (n / 2); b = np.hypot(x - n * .36, y - n * .34) / (n / 2)
    k = np.where(d > 1, 0, np.where(b < .28, 4, np.where(b < .75, 3, np.where(b < 1.1, 2, 1))))
    t = [k[j:j + 8, i:i + 8] for i in range(0, n, 8) for j in range(0, n, 8)]; t = np.stack(t); return (t[:, :, 0::2] << 4 | t[:, :, 1::2]).astype(np.uint8).tobytes()


def nearest(rgb): return palavra(int(((lab(np.array([rgb]) / 255) - lab(CLARO)) ** 2).sum(1).argmin()))


def main():
    gdk = Path(os.environ.get("GDK") or ROOT / "ferramentas/SGDK-2.11")
    if not (gdk / "makefile.gen").exists(): print("SGDK 2.11 not found: run install.cmd once, or put its folder in the GDK variable"); return 1
    shutil.rmtree(P, ignore_errors=True); [(P / d).mkdir(parents=True) for d in ("src", "res", "inc")]
    im = (Image.open(sys.argv[1]).convert("RGB").resize((512, 512), Image.LANCZOS) if len(sys.argv) > 1 else own_floor())

    # 1. The texture. Each dot is a number into a list of colors from 0 to 31, as in the SNES
    q = np.asarray(im).astype(int) >> 3; rgb, T = np.unique(q.reshape(-1, 3), axis=0, return_inverse=True); T = T.reshape(512, 512)
    # 2. Every view the camera can take (scale, height, angle, horizon, y): the converter keeps only the rows some view reads
    views = [(k, 80, a, 56, y) for k in (64, 96, 128, 160, 192) for a in range(0, 1024, 32) for y in range(0, 512, 128)]
    G.D = P / "res"; G.OUT = OUT; G.gera("floor", T, rgb.astype(float), views); G.tabelas((G.PISTA,))
    for f in ("floor_tab.s", "giro_tabelas.s"): shutil.move(P / "res" / f, P / "src" / f)
    # 3. Sky and balls
    sky = [nearest((40 + 24 * i, 88 + 22 * i, 176 + 11 * i)) for i in range(7)]; balls = [ball(n) for n in (8, 16, 24, 32)]
    (P / "res/balls.bin").write_bytes(b"".join(balls)); w = lambda v: ",".join(map(str, v))
    (P / "src/data.s").write_text("    .text\n    .align 2\n    .globl floor_tex, floor_colors, balls, sky_colors, ball_colors\n"
        'floor_tex: .incbin "res/floor_rom.bin"\n    .align 2\nfloor_colors: .incbin "res/floor_cor.bin"\nballs: .incbin "res/balls.bin"\n    .align 2\n'
        f"sky_colors: .word 0,{w(sky)},0,0,0,0,0,0,0,0\nball_colors: .word 0,{w(nearest(c) for c in ((96, 0, 16), (168, 16, 24), (232, 48, 40), (255, 224, 208)))},0,0,0,0,0,0,0,0,0,0,0\n", newline="\n")
    # 4. The engine, exactly as it is in the game, and this example's own files
    for f in ("m7_giro.c", "m7_giro.h", "m7_giro_a.s"): shutil.copy(ROOT / "jogo/src/m7" / f, P / "src" / f)
    for f in ("main.c", "m7_memoria.h"): shutil.copy(HERE / f, P / "src" / f)
    env = dict(os.environ, PATH=str(gdk / "bin") + os.pathsep + os.environ["PATH"]); g = gdk.as_posix()
    # -fno-lto: the assembly shares variables with the C, and the whole-program optimizer would remove or rename them
    r = subprocess.run([str(gdk / "bin/make.exe") if os.name == "nt" else "make", "-f", f"{g}/makefile.gen", f"GDK={g}", "EXTRA_FLAGS=-w", "release", "FLAGS=-w -DSGDK_GCC -m68000 -O2 -fomit-frame-pointer -fno-builtin -ffunction-sections -fdata-sections -fms-extensions -fno-lto "
                        f"-Iinc -Isrc -Ires -I{g}/inc -I{g}/res -B{g}/bin"], cwd=P, env=env, capture_output=True, text=True, errors="replace")
    if r.returncode: print(r.stdout[-3000:], r.stderr[-3000:]); return 1
    for f in ("rom.bin", "symbol.txt"): shutil.copy(P / "out" / f, OUT / f)
    print("ready:", OUT / "rom.bin", f"({(OUT / 'rom.bin').stat().st_size // 1024} KB)"); return 0


if __name__ == "__main__": sys.exit(main())

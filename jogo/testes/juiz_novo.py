"""Jogo novo: modo de luta e nome do Crono, os mesmos botoes nos dois consoles.  26/12/2026     python testes/juiz_novo.py [s|m]  -> out/juiz/novo.txt e novo.png (SNES | nosso)"""
import sys, json, subprocess
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]; P = J / "out/juiz"
SEQ = [("DOWN", 90), ("UP", 90), ("DOWN", 40), ("A", 240), ("A", 90), ("RIGHT", 30), ("A", 30), ("B", 30), ("START", 30)]
NOMES = ["abre"] + [b for b, _ in SEQ]
if len(sys.argv) > 1:
    l = sys.argv[1]; F = []
    if l == "s":
        from original import Original
        o = Original(); roda = o.roda; m = o.u8; foto = o.foto; o.roda(600)
        for q in range(30):
            if m(0x67) == 0x0D: break
            roda(3, "START"); roda(97)
    else:
        import testar as t
        from testar import *
        S = simb; foto = t.foto
        def m(a): g = u16((u32(S["pagina"]) & 0xFFFF) + 2 * (a >> 8)); return u8((g - (a & 255)) & 0xFFFF)
        for alvo in (lambda: var("fita_quadro") <= 590, lambda: var("fita_quadro") >= 600):
            for _ in range(4000):
                if alvo(): break
                roda(1)
        for q in range(30):
            if var("menu_aberto", u8): break
            roda(3, "START"); roda(97)
    roda(200); M = []
    def tira(): foto().convert("RGB").crop((0, 0, 256, 224)).save(P / f"nv_{len(M)}_{l}.png"); M.append([m(0x67), m(0x68), m(0x54), m(0x299F), m(0x2990)] + [m(0x2C23 + i) for i in range(5)])
    tira()
    for b, n in SEQ[:-1]: roda(3, b); roda(n); tira()
    if "d" in sys.argv: (P / f"nv_mem_{l}.bin").write_bytes(bytes(m(a) & 255 for a in range(0x10000)))
    (P / f"nv_{l}.json").write_text(json.dumps(M)); sys.exit()
for l in "sm": (P / f"nv_{l}.json").unlink(missing_ok=True)
for x in [subprocess.Popen([sys.executable, "-B", __file__, l], stdout=subprocess.DEVNULL, stderr=open(P / f"erros_novo_{l}.txt", "w"), cwd=J) for l in "sm"]: x.wait(200)
import re, numpy as np
from PIL import Image, ImageDraw
a, b = [json.loads((P / f"nv_{l}.json").read_text()) for l in "sm"]
src = (J / "testes/juiz_menus.py").read_text(encoding="utf8"); i = src.index("def celulas"); exec(src[i:src.index("if __name__", i)])
im = Image.new("RGB", (3 * 524, 236 * ((len(a) + 2) // 3))); d = ImageDraw.Draw(im); out = []
for k in range(len(a)):
    f = [Image.open(P / f"nv_{k}_{l}.png") for l in "sm"]; n = int(celulas(*[np.asarray(x, np.float32) for x in f]).sum()); X, Y = k % 3 * 524, k // 3 * 236
    im.paste(f[0], (X, Y)); im.paste(f[1], (X + 258, Y)); d.text((X + 3, Y + 225), f"{NOMES[k]} {n}", fill=(255, 255, 0)); out.append(f"{NOMES[k]}={n}" + ("" if a[k] == b[k] else f"!{a[k]}|{b[k]}"))
im.save(P / "novo.png"); (P / "novo.txt").write_text(" ".join(out)); print("est", " ".join(out))

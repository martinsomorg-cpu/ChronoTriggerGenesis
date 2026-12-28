"""As cenas em que o nosso menu nao abre: no SNES ele abre?  python -B testes/menu_snes.py menu.json PASTA_DO_JUIZ   (mesma historia, mesmos botoes)"""
import sys, json, re, subprocess
from pathlib import Path
J = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]; sys.dont_write_bytecode = True
if sys.argv[1] == "s":
    from entra_snes import *
    import ctypes as C, numpy as np
    n, x, y = map(int, sys.argv[3:6]); H = (Path(sys.argv[2]) / "historia.bin").read_bytes(); velho = Path.read_bytes
    def troca(a):
        r = bytearray(velho(a))
        if a.suffix == ".sfc":
            for p in range(SAIDAS + u16(SAIDAS + 10), SAIDAS + u16(SAIDAS + 12), 7): r[p + 3:p + 7] = bytes([n & 255, n >> 8 | 2, x, y])
        return bytes(r)
    Path.read_bytes = troca; o = passeio.Passeio("feira"); Path.read_bytes = velho
    for i, v in enumerate(H): C.c_uint8.from_address(o.ram + 0x10000 + i).value = v
    for _ in range(400):
        if o.u16(0x100) == n: break
        o.roda(1, "DOWN")
    o.roda(160)
    f = lambda: np.asarray(o.foto().convert("RGB").resize((32, 28))).astype(int); r = "nao abriu"
    for _ in range(45):
        a = f(); o.roda(4, "X"); o.roda(60); b = f()
        if o.u16(0x100) != n: r = "saiu"; break
        if (abs(a - b).max(2) > 24).mean() > .6 and b.max() > 60:        # a tela inteira trocou: e o menu se parada, e se o B a traz de volta
            o.roda(20); c = f(); o.roda(4, "B"); o.roda(60); e = f()
            if (abs(b - c).max(2) > 24).mean() < .2 and (abs(b - e).max(2) > 24).mean() > .5: r = "abriu"; break
        o.roda(2, "A"); o.roda(14)
    print("est", json.dumps([n, r]), flush=True); sys.exit()
P = Path(sys.argv[2]); it = json.loads(Path(sys.argv[1]).read_text())["itens"]; o = {}
for l in (P / "placar_m.txt").read_text(encoding="utf-8", errors="replace").splitlines():
    m = re.match(r"cena (\d+) em (\d+),(\d+):", l)
    if m: o.setdefault(int(m[1]), [m[1], m[2], m[3]])
from concurrent.futures import ThreadPoolExecutor
L = [o[int(n)] for n, v in it.items() if not v[0] and int(n) in o]
r = lambda a: subprocess.run([sys.executable, "-B", __file__, "s", str(P), *a], capture_output=True, text=True, errors="replace").stdout
with ThreadPoolExecutor(5) as ex: R = [json.loads(z[4:]) for t in ex.map(r, L) for z in t.splitlines() if z.startswith("est [")]
print("est", len(L), "sem abrir no nosso;", len(R), "vistas no SNES; la abre:", sorted(n for n, v in R if v == "abriu"), "| saiu sozinha:", sorted(n for n, v in R if v == "saiu"))

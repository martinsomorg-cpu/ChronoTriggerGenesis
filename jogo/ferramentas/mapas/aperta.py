"""Aperta e confere: aperta(bytes, pedaco=16384) -> [bytes ZX0 de cada pedaco] (cada um com tamanho par).  Guarda o que ja fez em jogo/out/zx0 (pelo conteudo)."""
import hashlib, subprocess, sys, tempfile, os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
AQ = Path(__file__).resolve().parent; FEITO = Path(os.environ.get("APERTO", AQ.parents[1] / "out/zx0")); FEITO.mkdir(parents=True, exist_ok=True)
def abre(b):
    o = bytearray(); i = 0; fila = 0; m = 0; volta = None; d = 1
    def bit():
        nonlocal i, fila, m, volta
        if volta is not None: v, volta = volta, None; return v
        if not m: fila = b[i]; i += 1; m = 128
        v = 1 if fila & m else 0; m >>= 1; return v
    def g(inv=0):
        v = 1
        while not bit(): v = v << 1 | (bit() ^ inv)
        return v
    lit = True
    while True:
        if lit:
            n = g(); o += b[i:i + n]; i += n
            if not bit():
                n = g()
                for _ in range(n): o.append(o[-d])
                lit = not bit(); continue_ = lit
                if lit: continue
        v = g(1)
        if v == 256: return bytes(o)
        x = b[i]; i += 1; d = (v - 1) * 128 + (127 - (x >> 1)) + 1; volta = x & 1; n = g() + 1
        for _ in range(n): o.append(o[-d])
        lit = not bit()
def um(b, janela=16256):
    f = FEITO / (hashlib.sha1(b + bytes([janela >> 8])).hexdigest() + ".zx0")
    if not f.exists():
        with tempfile.TemporaryDirectory() as t:
            Path(t, "a").write_bytes(b); subprocess.run([sys.executable, "-B", str(AQ / "zx0.py"), t + "/a", t + "/b", str(janela)], check=True); z = Path(t, "b").read_bytes()
        assert abre(z) == b, "o pedaco nao volta igual"; f.write_bytes(z)
    z = f.read_bytes(); return z + b"\0" * (len(z) & 1)
def aperta(b, pedaco=16384):
    with ThreadPoolExecutor(int(os.environ.get("CTMD_PROCESSOS", 4))) as e: return list(e.map(um, [b[i:i + pedaco] for i in range(0, len(b), pedaco)]))

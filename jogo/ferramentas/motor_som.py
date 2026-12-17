"""Monta o motor de som: copia do XGM2 do SGDK (motor_som/) com uma mudanca, o volume dos sons gravados. Gera src/motor_som.s e .h."""
import re, subprocess, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
G = RAIZ.parent / "ferramentas/SGDK-2.11"
saida = RAIZ / "out/drv_xgm2.o80"
r = subprocess.run([str(G / "bin/sjasm.exe"), *["-i%s" % (G / p) for p in ("inc", "src", "inc/snd", "src/snd")], "drv_xgm2.s80", str(saida), str(RAIZ / "out/drv.lst")],
                   cwd=RAIZ / "motor_som", capture_output=True, text=True, stdin=subprocess.DEVNULL)
b = saida.read_bytes()
original = b"".join(int(x, 16).to_bytes(2, "big") for x in re.findall(r"0x([0-9A-Fa-f]{4})", (G / "src/snd/xgm2/drv_xgm2.s").read_text()))
assert "Errors: 0" in r.stdout and len(b) == len(original) == 0x2000, r.stdout
marca = bytes.fromhex("1ACB2FCB2FCB2F47CB2F80")
lugar = [m.start() for m in re.finditer(re.escape(marca), b)]
assert len(lugar) == 2 and not any(b[0x1900:0x1E00]), "motor_som: the sound driver no longer fits in its place in the Z80 memory"
(RAIZ / "src/motor_som.s").write_text(".section .rodata\n    .align 2\n    .global drv_xgm2\ndrv_xgm2:\n" + "".join("    dc.b " + ",".join("0x%02X" % x for x in b[i:i + 16]) + "\n" for i in range(0, len(b), 16)))
(RAIZ / "src/motor_som.h").write_text("// gerado por ferramentas/motor_som.py\n#define MOTOR_VOLUME 0x1FF\n#define MOTOR_CONTA_1 0x%X\n#define MOTOR_CONTA_2 0x%X\n" % tuple(x + 1 for x in lugar))
usado = max(i for i in range(0x1900) if b[i])
print("motor de som: %d bytes livres, original com %d" % (0x1900 - usado - 1, 0x1900 - 1 - max(i for i in range(0x1900) if original[i])))

"""Efeitos da corrida (comandos 96, 97 e 98 do SNES), gravados da propria corrida com a musica 44 calada na copia da ROM: dados/som_150.bin, som_151.bin, som_152.bin (13,3 kHz, 8 bits, blocos de 256).
O zumbido do motor (comando 44) nao e gravado: src/corrida_som.c o toca num canal FM livre.  python som.py"""
import base, sys, tempfile, numpy as np
from pathlib import Path
from base import *
from partitura import ARGS
import original, corre
D = M7/"dados"
def rom_calada(n=44):
    r = bytearray((original.RAIZ/"dados_privados/rom.sfc").read_bytes()); p = r[0x70D18+3*n] | r[0x70D19+3*n] << 8 | (r[0x70D1A+3*n] - 0xC0) << 16
    a, fim = p + 2 + 36, p + 2 + (r[p] | r[p+1] << 8)
    while a < fim:
        if r[a] == 0xC4: r[a+1] = 0
        if r[a] == 0xC5: r[a+2] = 0
        a += 1 + ((2 if r[a] == 0xE8 and r[a+1] == 2 else ARGS.get(r[a], 0)) if r[a] >= 0xC4 else 0)
    f = Path(tempfile.gettempdir())/"m7_calada.sfc"; f.write_bytes(r); return f
def grava(vozes, ate, botoes=None):
    """Som da corrida so com as vozes pedidas (0 a 7) -> amostras (media dos lados), onde cada quadro acaba, taxa."""
    f = rom_calada(); O = original.Original; corre.Original = lambda *x, **k: O(*x, rom=f, **k); o = corre.liga(0)
    o.opcoes = {b"snes9x_sndchan_volume_%d" % (v + 1): b"100" if v in vozes else b"0" for v in range(8)}; o.mudou = True; o.grava = True; o.audio.clear(); A = []
    for q in range(ate): o.roda(1, *[b for b in str(botoes[q]).split("+") if b] if botoes is not None else []); A.append(len(o.audio) // 4)
    return np.frombuffer(bytes(o.audio), np.int16).reshape(-1, 2).astype(float).mean(1), A, o.taxa
if __name__ == "__main__":
    # um processo por gravacao: o emulador nao aceita dois consoles no mesmo
    if len(sys.argv) > 1:
        import efeitos
        n, vozes, q0, q1 = [(150, (6, 7), 90, 140), (151, (4, 5), 270, 380), (152, (4, 5), 524, 610)][int(sys.argv[1])]
        x, A, sr = grava(vozes, q1 + 1, ["UP" if q > 527 else "" for q in range(q1 + 1)]); y = x[A[q0]:A[q1]]; e = np.abs(y) > 12; i, j = np.argmax(e), len(e) - np.argmax(e[::-1]); y = y[max(0, i - 16):j]
        b = efeitos.gravado(y); (D/f"som_{n}.bin").write_bytes(b); print(n, "%.2f s" % (len(y) / sr), "pico", int(np.abs(y).max()), "volume %.0f" % y.std(), len(b) // 256, "blocos")
    else:
        import subprocess
        for k in range(3): print(subprocess.run([sys.executable, __file__, str(k)], check=True, capture_output=True, text=True).stdout.strip().split("\n")[-1])

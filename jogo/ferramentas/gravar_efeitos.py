"""Grava do SNES os efeitos sonoros (comando E8 dos roteiros), um a um, sem musica.
Uso: python ferramentas/gravar_efeitos.py 61 78 ...  ou  tudo   -> dados_privados/efeitos/NNN.wav (32 kHz, estereo)
Poe 'E8 numero' no roteiro de um objeto, dentro da memoria do SNES, e espera o chip calar."""
import ctypes, struct, sys, wave
import numpy as np
from original import Original, RAIZ

LIVRE = 0x1780                                      # sobra depois do roteiro, na memoria 7F2001
MAXIMO = 8                                          # segundos: o que passar disso e som continuo


class Gravador:
    def __init__(self):
        o = self.o = Original(); o.roda(5); o.restaura((RAIZ.parent / "referencia/gabarito/feira.sta").read_bytes()); o.roda(30)
        self.manda(0xEA, 0); o.roda(240); self.base = o.estado()      # musica desligada

    def poe(self, a, *v):
        for k, x in enumerate(v): ctypes.c_uint8.from_address(self.o.ram + a + k).value = x

    def manda(self, *cmd):
        self.poe(0x12001 + LIVRE, *cmd, 0); self.poe(0x1180, LIVRE & 255, LIVRE >> 8)

    def grava(self, n):
        o = self.o; o.restaura(self.base); o.roda(2); self.manda(0xE8, n); o.audio.clear(); o.grava = True; calado = 0
        while len(o.audio) < MAXIMO * o.taxa * 4 and calado < 45:
            a = len(o.audio); o.roda(1); x = np.frombuffer(bytes(o.audio[a:]), np.int16); calado = calado + 1 if np.abs(x).max(initial=0) < 12 else 0
        o.grava = False; x = np.frombuffer(bytes(o.audio), np.int16).reshape(-1, 2); f = np.abs(x).max(1) > 11
        if not f.any(): return x[:0]
        i, j = np.argmax(f), len(f) - np.argmax(f[::-1]); return x[max(0, i - 32):j]


if __name__ == "__main__":
    pasta = RAIZ / "dados_privados/efeitos"; pasta.mkdir(exist_ok=True); g = Gravador(); L = []
    for n in range(256) if sys.argv[1] == "tudo" else map(int, sys.argv[1:]):
        x = g.grava(n); L.append("%3d %5.2f s pico %5d lados %.2f" % (n, len(x) / g.o.taxa, abs(x.astype(int)).max(initial=0), (x[:, 0] - x[:, 1].astype(float)).std() / 2 / max(1, x.mean(1).std()) if len(x) else 0))
        if len(x): w = wave.open(str(pasta / ("%03d.wav" % n)), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(round(g.o.taxa)); w.writeframes(x.tobytes()); w.close()
    (RAIZ / "out/efeitos.txt").write_text("\n".join(L)); print("\n".join(L[:40]))

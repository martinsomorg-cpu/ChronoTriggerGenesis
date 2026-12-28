"""Quanto o ceu (nuvens) e as montanhas andam de lado no SNES, pela foto, e que conta do programa da isso.  -> out/ceu_anda.npz"""
from base import *
import numpy as np
def desloca(a, b):
    """a(x) = b(x + d), numa volta de 256; devolve d e o erro medio que sobra"""
    A = np.fft.fft(a - a.mean(1, keepdims=True), axis=1); B = np.fft.fft(b - b.mean(1, keepdims=True), axis=1); c = np.fft.ifft((np.conj(A) * B).sum(0)).real; d = int(c.argmax()); return d, float(np.abs(a - np.roll(b, -d, 1)).mean())
if __name__ == "__main__":
    for n in ("largada", "vitoria"):
        z = np.load(OUT/f"giro_{n}.npz"); F = z["foto"].astype(np.float32).mean(-1); R = z["ram"].astype(int); u = lambda e: R[:, e] | R[:, e + 1] << 8; br = z["brilho"]; ok = np.nonzero(br == 15)[0]
        ref = F[ok[-1]] if n == "largada" else F[0]; ang, hz = u(0xA0A), u(0xA0C); L = []
        for k in range(0, len(F)):
            h = int(hz[k]); f = F[k] * 15 / max(1, br[k]); L.append((k, h, ang[k], *desloca(f[26:40], ref[26:40]), *desloca(f[h - 11:h - 3], ref[45:53]), int(br[k])))
        L = np.array(L, float); np.savez(OUT/f"ceu_anda_{n}.npz", L=L)
        print(n); [print([round(float(v), 1) for v in l]) for l in L[::12 if n == "largada" else 40]]

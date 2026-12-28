"""Decodifica, da gravacao de filme.py, um plano de blocos do SNES (indices de cor de 256) num quadro."""
import numpy as np
def paginas(z, k):
    v = z["vram"]; ult = {}
    for q, b, i in v[v[:, 0] <= k]: ult[int(b)] = int(i)
    return np.concatenate([z["paginas"][ult[p]] for p in range(64)])
def blocos(v, base_, bpp):
    n = 1024 if bpp < 8 else 512; d = np.frombuffer(bytes(v) * 2, np.uint8)[base_ * 2:base_ * 2 + n * bpp * 8].reshape(n, bpp // 2, 8, 2); b = np.unpackbits(d.reshape(n, bpp // 2, 8, 2, 1), axis=-1); r = np.zeros((n, 8, 8), np.uint8)
    for p in range(bpp // 2): r |= b[:, p, :, 0] << (2 * p) | b[:, p, :, 1] << (2 * p + 1)
    return r
def plano(z, k, n, bpp, pagina=0, com_mapa=False):
    v = paginas(z, k); r = z["reg"][k]; sc = int(r[7 + n]); mapa = np.frombuffer(bytes(v), "<u2")[((sc >> 2) << 10) + pagina * 1024:][:1024].astype(int).reshape(32, 32); base_ = (int(r[0xB + n // 2]) >> 4 * (n & 1) & 15) << 12; t = blocos(v, base_, bpp)
    if com_mapa: return mapa, t
    im = np.zeros((256, 256), np.uint8)
    for y in range(32):
        for x in range(32):
            w = mapa[y, x]; b = t[(w & 1023) % len(t)]; b = b[:, ::-1] if w & 0x4000 else b; b = b[::-1] if w & 0x8000 else b; im[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = np.where(b > 0, b + ((w >> 10 & 7) << bpp if bpp < 8 else 0), 0)
    return im

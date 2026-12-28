"""Material da corrida lido direto da ROM (tabela de blocos comprimidos em FE0000)."""
import base
from base import *
import numpy as np
from rom import ROM, u16, descomprime, tiles, rgb5
TAB = 0x3E0000
def bloco(i):
    """Bloco i da tabela que o programa da corrida usa (i = deslocamento, de 3 em 3)."""
    return descomprime((u16(TAB + i) | ROM[TAB + i + 2] << 16) & 0x3FFFFF)
def textura():
    """Pista inteira, 1024 x 512 (repete a cada 512 na horizontal): indices de cor 0 a 255."""
    px = np.frombuffer(bloco(0x15), np.uint8); n = len(px) // 64
    t = np.zeros((256, 8, 8), np.uint8); t[:n] = px[:n * 64].reshape(n, 8, 8)
    m = np.concatenate([np.frombuffer(bloco(i), np.uint8)[:4096].reshape(64, 64) for i in (0x18, 0x1B)])
    return t[m].transpose(0, 2, 1, 3).reshape(1024, 512)
def cores():
    return rgb5(np.frombuffer(bloco(0x0F)[:512], "<u2").astype(int))
if __name__ == "__main__":
    for i in range(0, 0x30, 3):
        try: b = bloco(i); print("%02X %d bytes"%(i, len(b)))
        except Exception as e: print("%02X %s"%(i,e))
    from ppu import Quadro
    from corre import liga; o = liga(0); o.roda(726); Q = Quadro(o.estado())
    v = Q.vram
    T = np.load(OUT/"textura.npy"); X = textura()
    print("textura igual a memoria de video:", (T == np.tile(X, (1, 2))).all(), (T != np.tile(X,(1,2))).mean())
    print("cores iguais:", (cores() == Q.rgb).all(1).sum(), "de 256; diferentes", np.nonzero((cores() != Q.rgb).any(1))[0].tolist()[:40])
    for i, a in ((0x1E,0x6000),(0x24,0x6800),(0x21,0x6400),(0x12,0x5000),(0x27,0x7000),(0x2A,0x7100)):
        b=bloco(i); w=bytes(v[a*2:a*2+len(b)]); n=min(len(b),0x800 if i in(0x1E,0x21,0x24) else len(b)); print("%02X"%i, len(b), "iguais %.3f"%np.mean(np.frombuffer(b[:n],np.uint8)==np.frombuffer(w[:n],np.uint8)))

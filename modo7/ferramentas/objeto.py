"""Objeto que gira e muda de tamanho (casco de Lavos, comando FF24): textura e cores direto da ROM. Outro objeto = outro desenho: gera(nome, T, centro, cores)."""
import base
from base import *
import numpy as np
from dados_rom import descomprime, rgb5, ROM
D = M7/"dados"
def gera(nome, T, centro, cores):
    """T: indices de 0 (transparente) a 15; centro: o ponto da textura que fica parado (M7X, M7Y no SNES)."""
    t = np.zeros((128, 128), np.uint8); h, w = T.shape; y, x = 64 - centro[1], 64 - centro[0]; t[y:y + h, x:x + w] = T
    (D/f"{nome}.bin").write_bytes(junta((t << 4).tobytes(), t.tobytes()))
    n = np.round(np.asarray(cores) * 7 / 31).astype(int); (D/f"{nome}_cor.bin").write_bytes(b"".join(int(b << 9 | g << 5 | r << 1).to_bytes(2, "big") for r, g, b in n))
SOBRA = 37 * 128                           # as 37 fileiras vazias do fim de uma tabela sao as do comeco da outra (M7O_OUTRA em m7_objeto.h)
def junta(a, b): assert not any(a[-SOBRA:]) and not any(b[:SOBRA]), "o desenho chega perto da borda"; return a + b[SOBRA:]
def lavos():
    b = np.frombuffer(bytes(descomprime(0x3E464A)), np.uint8)[:39 * 32].reshape(39, 8, 4); px = np.stack([b & 15, b >> 4], 3).reshape(39, 8, 8)
    m = np.array([[1,2,3,4,5,6],[7,8,9,10,11,12],[13,14,15,16,17,18],[19,20,21,22,23,24],[25,26,27,28,29,30],[31,32,33,34,35,0],[0,0,37,38,0,0]])
    T = px[m].transpose(0, 2, 1, 3).reshape(56, 48).copy(); c = rgb5(np.frombuffer(bytes(ROM)[0x3E4BBA:0x3E4BBA + 32], "<u2").astype(int)); return T, c
if __name__ == "__main__":
    T, c = lavos(); gera("lavos", T, (25, 27), c); print("cores", [tuple(int(v) for v in x) for x in c[:11]])
    p = OUT/"tex24.npy"
    if p.exists(): print("desenho igual ao do SNES:", (np.load(p)[:56, :48] == T).mean())

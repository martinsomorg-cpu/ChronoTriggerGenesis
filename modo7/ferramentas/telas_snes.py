"""Grava no SNES as telas especiais que nao sao modo 7 (bloco 6b), pelo caminho do proprio jogo: python telas_snes.py 07|2D|161|261|361|461|561 (a pagina e 61)|23|63 -> out/filme_NN.npz (formato de filme.py), uma foto a cada 10 quadros.
A Black Omen (23, 63) trabalha com o que a cena 107 deixou na memoria de video: entra-se nela, com a historia em D3 (7F0000), e o roteiro dela e que chama o comando."""
import sys, numpy as np
from base import *
from corre import liga, partida, poe
from filme import grava
from rom import Roteiro, Cena
Q = {"07": 1500, "2D": 3000, "23": 660, "63": 420}
def cena(n):
    from original import Original
    o = Original(); o.roda(5); o.restaura(partida()); o.roda(1); fim = len(Roteiro(Cena(o.u16(0x100)).roteiro).dados); poe(o, 0x12001 + fim, [0xE0, 107, 0, 8, 8])
    for i in range(64):
        if o.u16(0x1180 + 2 * i) < fim: poe(o, 0x1180 + 2 * i, fim.to_bytes(2, "little"))
    while o.u16(0x100) != 107: o.roda(1); poe(o, 0x10000, [0xD3]); poe(o, 0x10057, [4 if n == "63" else 0])      # 7F0057 com o bit 2 = a demonstracao da abertura (63, com a cortina)
    return o
def abre(n):
    if n in ("23", "63"): return cena(n)
    o = liga(int(n[-2:], 16))
    if n[1:] == "61": poe(o, 0x382, [int(n[0]) - 1])         # a pagina: C3_ResultWord
    return o
if __name__ == "__main__":
    for n in sys.argv[1:]: grava(0, Q.get(n, 200), nome=n, o=abre(n), extra=lambda o, Q: dict(hv=[int(x) for x in list(Q.h[:4]) + list(Q.v[:4])], vel=[o.u8(0xB00), o.u8(0xB02), o.u8(0xB04)]))

"""Grava no SNES o relogio do tempo da Epoch (Mode 7 fora dos comandos FF: aparece com Y durante o voo): todas as epocas, indo e voltando -> out/relogio.npz"""
import base, numpy as np
from base import *
from original import Original
from arquivo_epoch import arquivo_epoch
from ppu import Quadro
def grava(PASSO=100, IDA=5, VOLTA=7, FIM=7):
    o = Original(sram=arquivo_epoch()); o.roda(400); o.roda(4, "START"); o.roda(90); o.roda(4, "START"); o.roda(90); o.roda(4, "A"); o.roda(300); o.roda(8, "UP"); o.roda(16, "RIGHT"); o.roda(6); o.roda(4, "A"); o.roda(110)
    s16 = lambda v: ((np.asarray(v) & 0xFFFF) ^ 0x8000) - 0x8000; r = {k: [] for k in "m cor oam brilho foto fq modo jan".split()}; bt = {}
    for i, b in enumerate("R" * IDA + "L" * VOLTA + "R" * FIM): bt.update({200 + i * PASSO + j: b for j in range(4)})
    N = 200 + PASSO * (IDA + VOLTA + FIM); bt.update({j: "Y" for j in range(6)}); bt.update({N + j: "B" for j in range(6)})
    for k in range(N + 80):
        o.roda(1, bt[k]) if k in bt else o.roda(1); Q = Quadro(o.estado()); r["m"].append([s16(np.asarray(Q.por_linha16(0x1B + i, Q.m7[i]))[:224]) for i in (0, 1)]); r["cor"].append(Q.rgb.copy()); r["oam"].append(np.array(Q.oam)); r["brilho"].append(Q.brilho); r["jan"].append([np.asarray(Q.por_linha(0x26 + i, Q.reg[0x26 + i]))[:224] for i in range(4)]); r["modo"].append(Q.reg[5] & 7)
        if k == 150: vram = np.frombuffer(bytes(Q.vram[:0x10000]), np.uint8).copy(); obsel = Q.reg[1]; print("registros de janela e soma", [hex(x) for x in Q.reg[0x23:0x33]], Q.cor_fixa)
        if k % 10 == 0: r["foto"].append(np.asarray(o.foto().convert("RGB"))[:224, :256]); r["fq"].append(k)
        if k == N - 1: iguais = (np.frombuffer(bytes(Q.vram[:0x10000]), np.uint8) == vram).all()
    np.savez_compressed(OUT/"relogio.npz", vram=vram, obsel=obsel, passo=[200, PASSO, IDA, VOLTA, FIM], **{k: np.array(v) for k, v in r.items()}); print("relogio:", N + 80, "quadros, memoria de video parada:", iguais, "OBSEL %02X" % obsel)
if __name__ == "__main__": grava()

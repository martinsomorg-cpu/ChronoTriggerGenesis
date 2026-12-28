"""Mede uma cena de modo 7 (FF n) no SNES, quadro a quadro: matriz, centro, rolagem, cores e foto.  python analisa.py n(hex) [quadros] [passo] -> out/cena_NN.npz"""
import base, sys, numpy as np
from base import *
from corre import liga
from ppu import Quadro
def mede(n, quadros=1500, passo=1):
    o = liga(n); s16 = lambda a: ((np.asarray(a) & 0xFFFF) ^ 0x8000) - 0x8000; s13 = lambda a: ((np.asarray(a) & 0x1FFF) ^ 0x1000) - 0x1000
    r = dict(q=[], m=[], c=[], s=[], cor=[], foto=[], modo=[], brilho=[], vram=[]); ant = None; vr = []
    for k in range(quadros):
        o.roda(1)
        if k % passo: continue
        Q = Quadro(o.estado()); modo = Q.por_linha(5, Q.reg[5])[:224] & 7
        if not (modo == 7).any(): 
            if len(r["q"]) > 60 and k - r["q"][-1] > 120: break
            continue
        r["q"].append(k); r["modo"].append(modo.astype(np.uint8)); r["brilho"].append(Q.brilho)
        r["m"].append(np.stack([s16(Q.por_linha16(0x1B + i, Q.m7[i]))[:224] for i in range(4)]).astype(np.int16)); r["c"].append(np.stack([s13(Q.centro[0]), s13(Q.centro[1])]))
        r["s"].append(np.stack([s13(Q.por_linha16(0x0D, Q.m7rol[0]))[:224], s13(Q.por_linha16(0x0E, Q.m7rol[1]))[:224]]))
        r["cor"].append((np.asarray(Q.rgb)).astype(np.uint8)); im = np.asarray(o.foto().convert("RGB")); r["foto"].append(im[::im.shape[0] // 224][:224, :256])          # FF26 e entrelacada: a foto vem com 448 linhas
        v = bytes(Q.vram[:0x8000])
        if v != ant: vr.append(v); ant = v
        r["vram"].append(len(vr) - 1)
    np.savez_compressed(OUT/f"cena_{n:02X}.npz", **{k: np.array(v) for k, v in r.items()}, telas=np.array([np.frombuffer(v, np.uint8) for v in vr])); return r, vr
if __name__ == "__main__":
    n = int(sys.argv[1], 16); r, vr = mede(n, *(int(x) for x in sys.argv[2:])); m = np.array(r["m"]); print("%02X quadros com modo 7: %d (%d a %d)" % (n, len(r["q"]), r["q"][0], r["q"][-1]), "memorias de video diferentes", len(vr), "giro", bool(np.abs(m[:, 1:3]).max()), "escala", m[:, 0].min(), m[:, 0].max())

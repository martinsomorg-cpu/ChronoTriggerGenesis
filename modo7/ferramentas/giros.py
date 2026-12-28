"""Grava do SNES os trechos em que a camera gira: a largada e a vitoria (foto, matriz de cada linha, centro, rolagem, brilho e RAM) -> out/giro_NOME.npz.  python giros.py largada|vitoria"""
import base, sys, numpy as np, ctypes as C
from base import *
from corre import liga
from ppu import Quadro
from PIL import Image
nome = sys.argv[1]; ini, fim = {"largada": (92, 300), "vitoria": (1240, 2600)}[nome]; o = liga(0); L = {k: [] for k in "foto mat centro rola brilho ram obj".split()}
for q in range(fim):
    if nome == "vitoria" and q == 1200:
        for a, v in {0x51: 0xD000, 0x53: 7, 0x76: 0x1000, 0x78: 7}.items(): C.memmove(o.ram + a, v.to_bytes(2, "little"), 2)
    o.roda(1)
    if q < ini: continue
    Q = Quadro(o.estado()); L["foto"].append(np.asarray(o.foto().convert("RGB").crop((0, 0, 256, 224))))
    L["mat"].append(np.stack([Q.por_linha16(0x1B + i, Q.m7[i]) for i in range(4)])); L["centro"].append(Q.centro); L["rola"].append((Q.por_linha16(0x0D, Q.m7rol[0])[100], Q.por_linha16(0x0E, Q.m7rol[1])[100])); L["brilho"].append(Q.brilho_reg); L["ram"].append(np.frombuffer(C.string_at(o.ram, 0x2000), np.uint8))
    L["obj"].append(np.array([x[:8] for x in Q.oam]))
np.savez_compressed(OUT/f"giro_{nome}.npz", ini=ini, **{k: np.array(v) for k, v in L.items()})
ks = range(0, fim - ini, 6 if nome == "largada" else 24); w = Image.new("RGB", (256 * 8, 224 * (-(-len(ks) // 8)))); [w.paste(Image.fromarray(L["foto"][k]), (i % 8 * 256, i // 8 * 224)) for i, k in enumerate(ks)]; w.resize((w.width // 2, w.height // 2)).save(OUT/f"giro_{nome}.png")

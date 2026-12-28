"""Lado a lado: poe a camera do SNES (out/ref_NOME.npz) na bancada, quadro a quadro, e grava video e folha.  python lado.py nome"""
import sys, ctypes as C
from md import *
import testar, numpy as np
nome = sys.argv[1]; z = np.load(OUT/f"ref_{nome}.npz"); F, cam = z["foto"], z["cam"]
def poe(n, v):
    for k, b in enumerate((v & 0xFFFF).to_bytes(2, "big")): C.c_uint8.from_address(testar.ram + ((simb[n] + k) ^ 1)).value = b
roda(150); poe("pede_x", var("cam_x")); poe("pede_h", 56); poe("pede", 1); md = []; linhas_ = []
for k, (cx, h) in enumerate(cam):
    poe("pede_x", int(cx)); poe("pede_h", int(h)); at = var("atrasos"); roda(1); (var("atrasos") > at) and print("atraso no quadro", k, "camera", cam[max(0,k-3):k+1].tolist(), linhas_[-3:]); linhas_.append((var("fim_anel"), var("fim_logica"), var("fim_quadro"))); md.append(np.asarray(foto().convert("RGB"))[:224, :256])
print("quadros", len(md), "atrasos", var("atrasos"), "pior linha do anel", var("pior_anel"))
w = max(range(0, 5), key=lambda s: -np.abs(md[60 + s].astype(int)[90:] - F[60].astype(int)[90:]).mean()); print("defasagem entre os dois", w)
md = np.stack(md); n = len(md) - w; J = np.concatenate([F[:n], np.zeros((n, 224, 8, 3), np.uint8), md[w:w + n]], 2)
idx = np.linspace(0, n - 1, 6).astype(int); Image.fromarray(np.concatenate([np.concatenate([J[i] for i in idx[:3]], 0), np.concatenate([J[i] for i in idx[3:]], 0)], 1)).save(OUT/f"lado_{nome}.png")
np.save(OUT/f"lado_{nome}.npy", J)
if len(sys.argv) > 2:                                                       # quadros pedidos, ampliados
    ks = [int(x) for x in sys.argv[2].split(",")]; Image.fromarray(np.concatenate([J[k] for k in ks], 0)).resize((1040, 448 * len(ks)), 0).save(OUT/f"zoom_{nome}.png")
if len(sys.argv) > 3:                                                       # video lado a lado, 60 quadros por segundo
    from multiprocessing.dummy import Pool
    ims = [Image.fromarray(np.repeat(np.repeat(J[k], 2, 0), 2, 1)) for k in range(len(J))]
    ims[0].save(OUT/f"video_{nome}.webp", save_all=True, append_images=ims[1:], duration=[17, 17, 16] * (len(ims) // 3) + [17] * (len(ims) % 3), loop=0, quality=80, method=0); print("video", (OUT/f"video_{nome}.webp").stat().st_size // 1024, "KB")

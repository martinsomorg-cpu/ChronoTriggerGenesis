"""Joga a corrida no Mega Drive com os mesmos botoes gravados no SNES (out/ref_NOME.npz, desde o quadro 293) e grava os dois lado a lado.  python joga.py nome [quadros ampliados] [v]"""
import sys
from md import *
import numpy as np
nome = sys.argv[1]; z = np.load(OUT/f"ref_{nome}.npz"); F, bs, ini = z["foto"], z["botoes"], int(z["ini"]); de = {"X": "C"}
import os
W = int(os.environ.get("DEFASA", "0"))                 # quadros que o nosso lado comeca depois: os botoes entram no mesmo quadro da corrida, e nao da gravacao
while var("quadros") < 190: roda(1)
md, info = [], []
for k in range(len(bs)):
    b = [de.get(x, x) for x in str(bs[max(0, k - W)]).split("+") if x]; roda(1, *b); md.append(np.asarray(foto().convert("RGB"))[:224, :256]); info.append((var("cam_x"), var("horizonte"), var("fim_anel"), var("fim_logica"), var("fim_quadro")))
print("quadros", len(md), "atrasos", var("atrasos"), "pior anel", var("pior_anel"), "logica acaba ate", max(i[3] for i in info if i[3] < 224), "vence", var("corrida", lambda a: u16(a + 2 * 45)))
cam = z["cam"]; w = min(range(0, 9), key=lambda s: sum(abs((int(info[k + s][0]) - int(cam[k][0]) + 512) % 1024 - 512) for k in range(20, len(info) - 9, 7))); print("defasagem", w)
n = len(md) - w; J = np.concatenate([F[:n], np.zeros((n, 224, 8, 3), np.uint8), np.stack(md[w:])], 2)
ks = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0, n // 2]; Image.fromarray(np.concatenate([J[k] for k in ks], 0)).resize((1040, 448 * len(ks)), 0).save(OUT/f"joga_{nome}.png")
if len(sys.argv) > 3:
    ims = [Image.fromarray(np.repeat(np.repeat(j, 2, 0), 2, 1)) for j in J]
    ims[0].save(OUT/f"joga_{nome}.webp", save_all=True, append_images=ims[1:], duration=17, loop=0, quality=75, method=0); print((OUT/f"joga_{nome}.webp").stat().st_size // 1024, "KB")

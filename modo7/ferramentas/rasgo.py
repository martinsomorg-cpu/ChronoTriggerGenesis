"""O feixe alcanca o anel? Mostra cada quadro em movimento e depois parado na mesma camera: as duas imagens tem de ser iguais."""
from md import *
import testar, ctypes as C, numpy as np
def poe(n, v):
    for k, b in enumerate((v & 0xFFFF).to_bytes(2, "big")): C.c_uint8.from_address(testar.ram + ((simb[n] + k) ^ 1)).value = b
roda(150); poe("pede_x", var("cam_x")); poe("pede_h", 56); poe("pede", 1); x = var("cam_x")
def prova(nome, passo, hs):
    global x; pior = []
    for h in hs:
        x += passo; poe("pede_x", x); poe("pede_h", h); antes = var("m7_pendentes"); roda(2); a = np.asarray(foto().convert("RGB")).astype(int); roda(1); b = np.asarray(foto().convert("RGB")).astype(int)
        d = (a != b).any(-1); ruim.extend((h, int(y) - h, round(float(d[y].mean()), 2)) for y in np.nonzero(d[:224].mean(1) > .05)[0][:3] if var('m7_pendentes') == 0 == antes); pior.append(d.mean(1)[:224].max() if var("m7_pendentes") == 0 == antes else 0); tot.append(d[:224].mean())
    print("%-28s linha mais rasgada %.3f  media da tela %.4f  atrasos %d  fim %d pior %d" % (nome, max(pior), np.mean(tot[-len(hs):]), var("atrasos"), var("fim_anel"), var("pior_anel")))
tot = []; ruim = []
prova("parado", 0, [56] * 10); prova("13 por quadro", 13, [56] * 40); prova("18 por quadro", 18, [56] * 40); prova("18 no alto (55)", 18, [55] * 40)
prova("descendo 1 a cada 2", 13, [56 + k // 2 for k in range(62)]); prova("embaixo", 18, [87] * 20); prova("subindo 1 a cada 2", 18, [87 - k // 2 for k in range(64)]); prova("fim", 18, [55] * 20)
print('linhas rasgadas (horizonte, linha do chao, parte):', ruim[:12])

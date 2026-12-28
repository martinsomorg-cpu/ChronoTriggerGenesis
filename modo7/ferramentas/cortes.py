"""Dois defeitos de um quadro so que as medias escondem, na cena 26 (todos os quadros da TV):
ruido = faixas de pontos soltos que nao existem no quadro de antes nem no de depois (corte de camera com a imagem de uma tomada e as cores da outra);
solto = um quadro diferente dentro da mesma imagem do chao (troca de linha atrasada no alto da tela: tudo anda 1 linha).   python cortes.py  -> uma linha CORTES"""
from md import *
import numpy as np
u = lambda s, o=0: C.c_uint16.from_address(ram + simb[s] + o)
def foto(): i, w, h, p = est["img"]; x = np.frombuffer(i, "<u2").reshape(h, p // 2)[:224, :256].astype(np.int16); return np.stack([(x >> 11 & 31) * 8, (x >> 5 & 63) * 4, (x & 31) * 8], -1)
for _ in range(45): u("pede_cena").value = 0x26; roda(1)
u("pede_cena").value = 0; V = []; ruido, solto = [], []
for k in range(3150):
    roda(1); f = foto(); g = f @ np.array([3, 6, 1], np.int16); V = V[-2:] + [(u("vtimer", 2).value - u("filme_t0").value & 0xFFFF, u("giro_imagens").value, f[:96], (np.abs(g[:, 1:] - g[:, :-1]) > 900).mean(1))]
    if len(V) < 3: continue
    (_, ia, a, ra), (t, ib, b, rb), (_, ic, c, rc) = V
    if ((rb > .25) & (np.minimum(ra, rc) < .15)).sum() > 5: ruido.append(t)
    if ia == ib == ic and np.abs(b - a).mean() > 1.5 and np.abs(c - a).mean() < .3: solto.append(t)
print(f"CORTES 26: 3150 quadros; com faixas de ruido {len(ruido)} {ruido[:6]}; soltos dentro de uma imagem {len(solto)} {solto[:6]}; {'REPROVA' if ruido or solto else 'passa'}")

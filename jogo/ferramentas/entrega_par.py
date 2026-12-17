"""Audio para o autor ouvir: a musica inteira no SNES e depois no Mega Drive, no mesmo volume. Uso: python ferramentas/entrega_par.py N segundos "nome do arquivo" """
import sys
import numpy as np
from comparar_som import le, inicio, filtro, mega, grava
n, seg, nome = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]; fb = 44100
a, fa = le("out/snes_%02d.wav" % n); a = a[inicio(a, fa):]; b = filtro(mega(n, seg + 1)); b = b[inicio(b, fb):]; L = int(min(seg, len(a) / fa, len(b) / fb) * fb)
i = np.arange(L) * fa / fb; s = np.stack([np.interp(i, np.arange(len(a)), a[:, c]) for c in (0, 1)], 1); b = b[:L]; s, b = (x * 1900 / x.std() for x in (s, b))
k = min(1, 32000 / max(abs(s).max(), abs(b).max())); F = np.minimum(1, np.arange(L)[::-1] / (fb * .5))[:, None]; grava("entregas/%s.wav" % nome, np.concatenate([s * F, np.zeros((fb, 2)), b * F]) * k, fb)

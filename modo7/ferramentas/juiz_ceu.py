"""Os dois defeitos que a media de quadrados de juiz.py nao ve, na corrida inteira, em TODOS os quadros (depois de FOTOS=1 mesmo_quadro.py):
trama = % das celulas de 8 x 8 com xadrez ou listra de 1 ponto mais forte que no SNES (conta de;
ceu = quantos pontos as nuvens e as montanhas estao fora do lugar em que estao no SNES no mesmo quadro (correlacao de cada faixa entre as duas fotos);
torto = quadros em que o chao salta e volta (um intervalo da TV que passou do fim).
python juiz_ceu.py -> uma linha TRAMA e uma CEU por trecho, out/juiz/ceu.npz; os pares da largada e da vitoria em out/juiz/pares_*.npz"""
import sys
from base import *
import numpy as np
sys.path.insert(0, str(M7.parent/"jogo/testes/juizes")); import juiz_trama as J
from ceu_anda import desloca
M = np.load(OUT/"md_fotos.npy", mmap_mode="r"); z = np.load(OUT/"mesmo_quadro.npz"); c = np.load(OUT/"corrida_snes.npz"); F, R = c["foto"], c["ram"].astype(int); par, i0, fim = z["par"], int(z["i0"]), int(z["fim"])
k1 = next(k for k in range(len(M)) if M[k].max() > 0); k2 = next((k for k in range(fim + 200, len(M)) if M[k].max() < 8), len(M)); g = lambda f: f.astype(np.float32) @ np.array([.3, .59, .11], np.float32); sinal = lambda d, n: (d + n // 2) % n - n // 2
def horizonte(f):                                   # a primeira linha toda escura abaixo das montanhas, na foto
    m = f[60:100].max(1); return 60 + int(np.argmax(m < f[30:60].max() * .25)) if (m < f[30:60].max() * .25).any() else 60
res = {}
for nome, a, b in (("largada", k1, i0), ("corrida", i0, fim), ("vitoria", fim, k2)):
    T, D, C, torto = [], [], 0, []
    for k in range(a, b):
        s, m = F[par[k]], np.asarray(M[k]); e_ = J.excesso(s, m); C = C + e_; T.append(100 * e_.mean()); x, y = g(s), g(m)
        if y.max() > 70 and x.max() > 70:
            nu = sinal(desloca(x[26:40], y[26:40])[0], 128); v = []
            for dy in (0, -1, 1, -2, 2, -3, 3):
                h = horizonte(x); d, e = desloca(x[h - 14:h - 5], y[h - 14 + dy:h - 5 + dy]); v.append((e, sinal(d, 128)))                    # nuvens e montanhas se repetem a cada 128 pontos
            D.append((k, nu, min(v)[1]))
        if a < k < b - 1 and k + 1 < len(M): p, q = g(np.asarray(M[k - 1]))[64:], g(np.asarray(M[k + 1]))[64:]; w = y[64:]; e1, e2 = np.abs(w - p).mean(), np.abs(q - p).mean(); torto += [k] if e1 > 12 and np.abs(w - q).mean() > 12 and e2 < e1 * .5 else []
    T = np.array(T); D = np.array(D); res[nome] = D; o = lambda i: (np.abs(D[:, i]).mean(), int(np.abs(D[:, i]).max()), int(D[np.abs(D[:, i]).argmax(), 0]), 100 * (np.abs(D[:, i]) <= 4).mean())
    print(f"TRAMA {nome}: {len(T)} quadros; media {T.mean():.2f}%; pior {T.max():.2f}% (quadro {a + int(T.argmax())}); acima de 0,3%: {int((T > .3).sum())}; tortos {len(torto)} {torto[:8]}")
    print(f"CEU {nome}: {len(D)} quadros claros; nuvens fora do lugar: media %.1f ponto, pior %d (quadro %d), ate 4 pontos em %.1f%%" % o(1) + "; montanhas: media %.1f, pior %d (quadro %d), ate 4 em %.1f%%" % o(2))
    print('  onde (linha, coluna, % dos quadros):', [(int(q // 32), int(q % 32), round(100 * float(C.ravel()[q]) / len(T))) for q in np.argsort(-C.ravel())[:12]])
    ks = np.arange(a, b)[:: max(1, (b - a) // 200)]
    if nome != "corrida": np.savez(OUT/"juiz"/f"pares_{nome}.npz", S=F[par[ks]], M=np.asarray(M[ks]), k=ks)
np.savez(OUT/"juiz/ceu.npz", **res)

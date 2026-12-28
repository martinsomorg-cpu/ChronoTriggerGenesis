"""Compara duas gravacoes de testes/musicas_som.py: nivel por faixa (dB, B menos A) e deslize no tempo no comeco e no fim (com a semelhanca do volume, r)."""
import sys, glob, os, numpy as np
A, B = sys.argv[1:3]; H = 441
def esp(a): q = np.lib.stride_tricks.sliding_window_view(a, 2048)[::H]; return abs(np.fft.rfft(q * np.hanning(2048), axis=1)).T
def desl(e, g, i, j):
    m = 12; r = {}
    for d in range(-m, m + 1): r[d] = np.corrcoef(e[i + m:j - m], g[i + m + d:j - m + d])[0, 1]
    d = max(r, key=lambda k: np.nan_to_num(r[k], nan=-1)); return d * 10, r[d]
for f in sorted(glob.glob(A + '/*.npy')):
    g = B + '/' + os.path.basename(f)
    if not os.path.exists(g): continue
    X, Y = [esp(np.load(x).astype(float)) for x in (f, g)]; fr = np.arange(1025) * 44100 / 2048; n = min(X.shape[1], Y.shape[1]); X, Y = X[:, :n], Y[:, :n]
    F = lambda Z, u, v: 10 * np.log10((Z[(fr >= u) & (fr < v)] ** 2).mean() + 1e-3); e, h = X.sum(0), Y.sum(0)
    print(os.path.basename(f)[:2], 'dB', ' '.join('%+5.1f' % (F(Y, u, v) - F(X, u, v)) for u, v in ((40, 300), (300, 1200), (1200, 4000), (4000, 9000), (9000, 16000))), '| comeco %4d ms r %.2f | fim %4d ms r %.2f' % (*desl(e, h, 0, n // 2), *desl(e, h, n // 2, n)))

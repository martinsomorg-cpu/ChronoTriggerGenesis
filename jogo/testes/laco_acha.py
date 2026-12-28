"""Procura o laco de um efeito sem fim: menor comeco depois do qual o som se repete, e o tamanho que mais se parece. Uso: python testes/laco_acha.py N..."""
import sys, wave, numpy as np
for n in map(int, sys.argv[1:]):
    w = wave.open('dados_privados/efeitos/%03d.wav' % n); f = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1)
    e = np.array([x[i:i + f // 4].std() for i in range(0, len(x) - f // 4, f // 4)]); print(n, '%.1f s' % (len(x) / f), 'volume a cada .25 s:', ' '.join('%d' % v for v in e[:32]))
    y = x[::4]; r = f / 4; best = []
    for a in (.25, .5, 1, 1.5, 2, 3, 4):
        A = int(a * r); W = int(1.5 * r); 
        if A + W * 2.4 > len(y): continue
        u = y[A:A + W]; N = 1 << 17; F = np.fft.rfft(y[A:A + int(3.6 * r)], N); c = np.fft.irfft(F * np.conj(np.fft.rfft(u, N)), N)[:int(2.05 * r)]
        q = np.concatenate([[0], np.cumsum(y[A:A + int(3.6 * r)] ** 2)]); m = len(c); en = np.sqrt((q[W:W + m] - q[:m]) * (u ** 2).sum() + 1); s = c / en; s[:int(.25 * r)] = 0; k = int(s.argmax()); best.append('%.2f:%.4f(%.2f)' % (a, k / r, s[k]))
    print('    comeco:laco(semelhanca)', ' '.join(best))

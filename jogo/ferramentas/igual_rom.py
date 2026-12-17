"""Duas ROMs nossas tocam a mesma coisa? Compara imagem (todos os quadros) e som, com os mesmos botoes. Para mudancas que nao deviam aparecer.
Uso: python ferramentas/igual_rom.py rom_antiga.bin rom_nova.bin [quadros]"""
import os, subprocess, sys, zlib
import numpy as np
from pathlib import Path
R = Path(__file__).resolve().parent.parent

if sys.argv[1] == "roda":
    os.environ["GPKT_ROM"] = sys.argv[2]
    import testar as t
    t.est["grava"] = True
    bot = {int(a.split(":")[0]): a.split(":")[1] for a in sys.argv[4].split(",") if a}
    h = []
    for q in range(int(sys.argv[3])):
        b = [v for k, v in bot.items() if k <= q < k + 3]
        t.roda(1, *b); h.append(zlib.crc32(t.est["img"][0]))
    np.savez(sys.argv[5], h=np.array(h), a=np.frombuffer(bytes(t.audio), np.int16).reshape(-1, 2))
    sys.exit()

n = int(sys.argv[3]) if len(sys.argv) > 3 else 12500
JOGO = "700:START,900:A,960:A,1000:START,2900:A,2960:A,3020:A,3080:A,3400:DOWN,3500:LEFT,3700:A"
for nome, q, bot in (("demonstracao", n, ""), ("ate o quarto", 5000, JOGO)):
    d = []
    for k, rom in enumerate(sys.argv[1:3]):
        s = str(R / f"out/igual_{k}.npz")
        subprocess.run([sys.executable, __file__, "roda", rom, str(q), bot, s], check=True, stderr=subprocess.DEVNULL)
        d.append(np.load(s))
    a, b = d[0]["h"], d[1]["h"]
    melhor = max(range(-5, 6), key=lambda o: (a[10:-10] == b[10 + o:len(b) - 10 + o]).sum())
    ig = a[10:-10] == b[10 + melhor:len(b) - 10 + melhor]
    x, y = [z["a"].astype(float).mean(1) for z in d]
    m = min(len(x), len(y)); P = 44100 * 2; at, co = [], []
    for i in range(P, m - 2 * P, P * 2):
        u, v = x[i:i + P], y[i:i + P]
        if u.std() < 50: continue
        c = np.fft.irfft(np.fft.rfft(u, 2 * P) * np.conj(np.fft.rfft(v, 2 * P))); k = int(c.argmax()); co.append(c[k] / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-9)); at.append((k if k < P else k - 2 * P) / 44.1)
    # espectro (parte 7): volume por faixa de frequencia em janelas de 50 ms; nao liga para a fase das notas, que muda com o tempo do Z80 e nao se ouve
    W = 2205; F = [np.abs(np.fft.rfft(z[:m // W * W].reshape(-1, W) * np.hanning(W), axis=1)) for z in (x, y)]
    B = np.geomspace(2, W // 2, 25).astype(int); E = [np.log10(np.add.reduceat(f ** 2, B, axis=1)[:, :-1] + 1e3) * 10 for f in F]
    vivo = E[0].max(1) > 60; dif = np.abs(E[0] - E[1]).mean(1)[vivo]
    print(f"{nome}: espectro: janelas de 50 ms com som {vivo.sum()}, diferenca media {dif.mean():.2f} dB, com mais de 3 dB {int((dif > 3).sum())}")
    print(f"{nome}: quadros iguais {ig.sum()} de {len(ig)} (deslocados {melhor}); diferentes em {[int(z) + 10 for z in np.nonzero(~ig)[0][:12]]} | som: atraso {min(at):.1f} a {max(at):.1f} ms, semelhanca minima {min(co):.3f}, mediana {np.median(co):.3f}")

"""Toca musicas na nossa ROM (tela de sons) e compara com a gravacao do SNES (out/snes_NN.wav, de gravar_original.py).
Uso: python ferramentas/comparar_som.py 48 24 ...   -> medidas na tela, out/md_NN.wav (com o filtro do aparelho) e out/compara_NN.wav (SNES e Mega Drive alternados)"""
import sys, wave
import numpy as np

FAIXAS = [(40, 150), (150, 300), (300, 1000), (1000, 2000), (2000, 3000), (3000, 4000), (4000, 5000), (5000, 6500), (6500, 8000), (8000, 10000), (10000, 15000)]


def le(nome):
    w = wave.open(nome); return np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(float), w.getframerate()


def grava(nome, x, f):
    w = wave.open(nome, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(f); w.writeframes(np.clip(x, -32768, 32767).astype(np.int16).tobytes()); w.close()


def espectro(x, f):
    x = x.mean(1); W = int(.093 * f)
    P = sum(abs(np.fft.rfft(x[i:i + W] * np.hanning(W))) ** 2 for i in range(0, len(x) - W, W // 2)); q = np.fft.rfftfreq(W, 1 / f)
    return np.array([P[(q >= a) & (q < b)].sum() for a, b in FAIXAS])


def cromas(x, f):
    x = x.mean(1); W = int(.186 * f); H = f * .02; q = np.fft.rfftfreq(W, 1 / f); z = np.round(12 * np.log2(np.maximum(q, 1) / 65.406)).astype(int); z[q < 60] = -1
    r = np.array([np.bincount(z[(z >= 0) & (z < 72)], (abs(np.fft.rfft(x[int(i * H):int(i * H) + W] * np.hanning(W))) ** 2)[(z >= 0) & (z < 72)], 72) for i in range(int((len(x) - W) / H))])
    r = np.sqrt(r); r = np.log(r / r.mean() + .2); return r - r.mean(0)


def mega(n, segundos, arquivo=None):
    """Poe a musica (res/musica_NN.xgc, mesmo sem recompilar o jogo) no lugar da 30 numa copia da ROM e toca."""
    import json, os
    from pathlib import Path
    if "testar" in sys.modules:                 # o emulador so carrega uma ROM por processo: sem isto a 2a chamada tocava de novo a 1a musica (14/12/2026)
        import subprocess, tempfile
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([sys.executable, "-c", "import sys, numpy as np; sys.path.insert(0, 'ferramentas'); from comparar_som import mega; np.save(sys.argv[1], mega(int(sys.argv[2]), float(sys.argv[3]), sys.argv[4] or None))",
                            d + "/x.npy", str(n), str(segundos), str(arquivo or "")], check=True, stderr=subprocess.DEVNULL, cwd=Path(__file__).resolve().parent.parent)
            return np.load(d + "/x.npy")
    R = Path(__file__).resolve().parent.parent; rom = bytearray((R / "out/rom.bin").read_bytes())
    p = json.loads((R / "out/cartucho.json").read_text())["musica_30"]
    x = Path(arquivo or R / ("res/musica_%02d.xgc" % n)).read_bytes(); rom[p:p + len(x)] = x
    som_ = R / ("out/rom_som_%d.bin" % os.getpid()); som_.write_bytes(rom); os.environ["GPKT_ROM"] = str(som_)
    import testar as t
    som_.unlink()
    n = 30
    t.core.retro_reset(); t.roda(40, "B"); t.roda(60)
    ordem = sorted(map(int, (R / "res/musicas.txt").read_text().split()))
    for _ in range(ordem.index(n)): t.roda(3, "RIGHT"); t.roda(3)
    t.audio.clear(); t.est["grava"] = True; t.roda(3, "A"); t.roda(int(segundos * 60)); t.est["grava"] = False
    return np.frombuffer(bytes(t.audio), np.int16).reshape(-1, 2).astype(float)


def filtro(x, f=44100):                         # o do aparelho: 1a ordem, 3390 Hz
    F = np.fft.rfft(x, axis=0); q = np.fft.rfftfreq(len(x), 1 / f); return np.fft.irfft(F / (1 + 1j * q / 3390)[:, None], len(x), axis=0)


def inicio(x, f):                               # primeiro instante com som
    e = np.abs(x).max(1); return max(0, int(np.argmax(e > max(40, e.max() * .01))) - f // 50)


def compara(n, t0=0, passo=None):
    a, fa = le("out/snes_%02d.wav" % n); a = a[inicio(a, fa):]
    b = filtro(mega(n, len(a) / fa + 1)); fb = 44100; b = b[inicio(b, fb):]
    d = min(len(a) / fa, len(b) / fb); print("== musica", n, "%.0f s" % d)
    # ganho geral igual ao do resto do jogo: so a diferenca entre musicas interessa
    p = passo or max(4, d / 8)
    for k in range(int(d / p)):
        x, y = a[int(k * p * fa):int((k + 1) * p * fa)], b[int(k * p * fb):int((k + 1) * p * fb)]
        X, Y = espectro(x, fa) * (44100 / fa), espectro(y, fb); lado = lambda z: np.std(z[:, 0] - z[:, 1]) / 2 / max(1, np.std(z.mean(1)))
        print("%4d s volume SNES %5d MD/SNES %.2f | lados %.2f %.2f |" % (k * p, x.mean(1).std(), y.mean(1).std() / max(1, x.mean(1).std()), lado(x), lado(y)),
              "diferenca por faixa:", " ".join("%+d" % round(10 * np.log10((v / Y.sum() + 1e-7) / (u / X.sum() + 1e-7))) for u, v in zip(X, Y)))
    A, B = cromas(a, fa), cromas(b, fb); r = []
    for t in np.linspace(1, d - 8, 6):
        i = int(t * 50); x = A[i:i + 300]
        r.append("%ds %.2f %+d ms" % ((t,) + max((float((x * B[i + k:i + k + 300]).sum() / np.sqrt((x ** 2).sum() * (B[i + k:i + k + 300] ** 2).sum() + 1e-9)), k * 20) for k in range(-40, 41) if i + k >= 0 and i + k + 300 <= len(B))))
    print("   notas (semelhanca e atraso):", " | ".join(r))
    g = a[:, :].std() / max(1, b[:int(d * fb)].std()); grava("out/md_%02d.wav" % n, b * g, fb)
    i = np.arange(int(d * fb)) * fa / fb; a2 = np.stack([np.interp(i, np.arange(len(a)), a[:, c]) for c in (0, 1)], 1); bl = []
    for k in range(0, int(d), 8): bl += [a2[k * fb:(k + 8) * fb], np.zeros((fb // 4, 2)), b[k * fb:(k + 8) * fb] * g, np.zeros((fb // 2, 2))]
    grava("out/compara_%02d.wav" % n, np.concatenate(bl), fb)


if __name__ == "__main__":
    if len(sys.argv) == 2: compara(int(sys.argv[1]))
    for a in sys.argv[1:] * (len(sys.argv) > 2):      # um processo por musica: o emulador so carrega uma ROM
        import subprocess; subprocess.run([sys.executable, __file__, a], stderr=subprocess.DEVNULL)

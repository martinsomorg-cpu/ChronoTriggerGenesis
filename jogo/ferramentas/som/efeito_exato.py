"""Os efeitos sonoros direto da ROM: roda o programa de som do SNES com a ordem do efeito e calcula o som exato. python efeitos_rom.py PASTA [n...]  -> PASTA/NNN.wav (32 kHz, 8 s ou ate acabar)
n + 256 = o mesmo numero no segundo bloco de efeitos da ROM."""
import sys, wave, numpy as np; from spc import toca; from dsp import som
R = open(__import__('onde').ROM, "rb").read()
# o eco dos efeitos e o da musica que estiver tocando; sozinhos, vale o da Feira (o mesmo das gravacoes do SNES com que se confere)
ECO = {0x2C: 15, 0x3C: 15, 0x0D: 90, 0x7D: 5, 0x0F: 127, **{r: 0 for r in range(31, 128, 16)}}
def efeito(n, segundos=8.2, musica=None, lista=6):
    """(som, instrumentos que usa). O efeito que pede instrumento de musica (32 em diante) precisa saber de qual musica (lista) sao os instrumentos"""
    T = toca(R, musica=musica, efeito=n & 255, segundos=segundos, troca2f=n > 255, lista=lista); T["log"] = sorted([l for l in T["log"] if l[1] not in ECO] + [(-.05, r, x) for r, x in ECO.items()], key=lambda l: l[0]) if musica is None else T["log"]
    usa = sorted({x for s, r, x in T["log"] if r & 15 == 4 and s > 0}); non = max([x for s, r, x in T["log"] if r == 0x3D] or [0]); return som(R, T, lista, segundos), usa, non
def chiado(n, segundos=8.2, lista=6):
    """(so as vozes de chiado, as outras, relogio do chiado quadro a quadro) ou None se o efeito nao usa o chiado do chip"""
    T = toca(R, efeito=n & 255, segundos=segundos, troca2f=n > 255, lista=lista); T["log"] = sorted([l for l in T["log"] if l[1] not in ECO] + [(-.05, r, x) for r, x in ECO.items()], key=lambda l: l[0]); m = 0
    for s, r, x in T["log"]:
        if r == 0x3D: m |= x
    if not m: return None
    C = [(s, x & 31) for s, r, x in T["log"] if r == 0x6C]; t = np.arange(int(segundos * 60)) / 59.9228; k = np.clip(np.searchsorted([a for a, _ in C], t, "right") - 1, 0, len(C) - 1); A = som(R, T, lista, segundos, [v for v in range(8) if m >> v & 1]).mean(1); B = som(R, T, lista, segundos, [v for v in range(8) if not m >> v & 1]).mean(1); return A, B, np.array([c for _, c in C])[k]
def um(a):
    n, P = a; y, usa, non = efeito(n); e = abs(y).max(1); k = np.nonzero(e > max(8, e.max() / 256))[0]; fim = int(k[-1]) + 640 if len(k) else 0
    if fim:
        w = wave.open("%s/%03d.wav" % (P, n), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(32000); w.writeframes(y[:fim].astype("<i2").tobytes()); w.close()
    return n, fim / 32000., float(e.max()), usa, non
if __name__ == "__main__":
    from multiprocessing import Pool; import os, time; P = sys.argv[1]; os.makedirs(P, exist_ok=True); t = time.time(); N = [int(a) for a in sys.argv[2:]] or range(256)
    with Pool(8) as p: L = p.map(um, [(n, P) for n in N], 2)
    print("%d efeitos; mudos: %s; sem fim (8 s): %d; usam instrumento de musica: %s; com chiado: %d; %.0f s" % (len(L), [l[0] for l in L if not l[1]], sum(l[1] > 7.9 for l in L), [(l[0], [u for u in l[3] if u > 31]) for l in L if any(u > 31 for u in l[3])], sum(l[4] > 0 for l in L), time.time() - t))

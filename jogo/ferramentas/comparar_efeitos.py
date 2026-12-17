"""Conferidor dos efeitos: toca todos na nossa ROM (tela de sons) e compara com as gravacoes do SNES; depois mede se eles atrasam a musica.
Uso: python ferramentas/comparar_efeitos.py ["nome" [numeros]]   -> medidas na tela; com nome, entregas/nome.wav (SNES e Mega Drive, um apos o outro, no volume real)
e entregas/nome - por cima da Feira.wav.  Volume certo: 1,45 vez o numero do SNES, como nas musicas. Distancia: media, em decibeis, da diferenca entre os
desenhos do som (40 faixas, de 10 em 10 ms); ate 6 e muito parecido, acima de 11 reprova."""
import re, sys
import numpy as np
import testar as t
from comparar_som import filtro, grava, le
from efeitos import CORTA

L = [int(x) for x in re.findall(r"\{(\d+), \d+, (?:efeito|NULL)", (t.RAIZ / "src/lista_efeitos.h").read_text())]
M = [int(x) for x in re.findall(r"\{(\d+), ROM_MUSICA", (t.RAIZ / "src/lista_musicas.h").read_text())]
FAIXAS = np.geomspace(100, 13000, 41)
FB = 44100


def toque(b): t.roda(3, b); t.roda(3)
def comeca(m=None):
    t.core.retro_reset(); t.roda(40, "B"); t.roda(60)
    if m is not None: [toque("RIGHT") for _ in range(M.index(m))]
def abre(): t.audio.clear(); t.est["grava"] = True
def fecha(): t.est["grava"] = False; return filtro(np.frombuffer(bytes(t.audio), np.int16).reshape(-1, 2).astype(float))


def desenho(x, f, n):
    x = x.mean(1); W = int(.03 * f); q = np.fft.rfftfreq(4 * W, 1 / f); w = np.hanning(W); r = []
    for k in range(n):
        y = x[int(k * .01 * f):][:W]; P = abs(np.fft.rfft(np.pad(y, (0, W - len(y))) * w, 4 * W)) ** 2 / w.sum() ** 2; r.append([P[(q >= a) & (q < b)].sum() for a, b in zip(FAIXAS, FAIXAS[1:])])
    return np.array(r)


def distancia(a, fa, c):
    n = int(len(a) / fa / .01); A = desenho(a, fa, n); z = A.max() * 1e-5; r = []; d = lambda X: 10 * np.log10(X + z)
    for k in range(-4, 5):
        p = int(abs(k) * .01 * FB); B = desenho(c[p:] if k >= 0 else np.concatenate([np.zeros((p, 2)), c]), FB, n); B *= A.sum() / max(B.sum(), 1)
        w = np.maximum(d(A), d(B)) - 10 * np.log10(z); r.append((abs(d(A) - d(B)) * w).sum() / w.sum())
    return min(r)


def atraso(m, n):                                   # quanto a musica fica para tras depois de 6 vezes o mesmo efeito
    def vai(com):
        comeca(m); abre(); toque("A"); toque("UP"); k = L.index(n); [toque("RIGHT") for _ in range(k)]; t.roda(6 * (24 - k))
        for _ in range(6): t.roda(3, *(["A"] if com else [])); t.roda(97)
        t.roda(540); x = fecha().mean(1); return np.maximum(0, np.diff(np.log([abs(x[i:i + 441]).mean() + 30 for i in range(0, len(x) - 441, 441)])))
    A, B = vai(False), vai(True); e = len(A) - 450
    return max((np.corrcoef(A[e:e + 380], B[e + k:e + 380 + k])[0, 1], k) for k in range(-5, 60) if e + 380 + k <= len(B))[1] * 10


if __name__ == "__main__":
    comeca(); toque("UP"); saida, ruins = [], []
    for n in L:
        a, fa = le(str(t.RAIZ / ("dados_privados/efeitos/%03d.wav" % n))); a = a[:int(CORTA.get(n, 99) * fa)]; abre(); t.roda(3, "A"); t.roda(int((len(a) / fa + .4) * 60)); b = fecha()
        b = b - np.median(b, 0); i = int(np.argmax(abs(b).max(1) > abs(b).max() * .02)); c = b[i:i + int(len(a) / fa * FB)]; v, d = c.mean(1).std() / a.mean(1).std(), distancia(a, fa, c)
        ok = .8 <= v <= 1.6 and d <= 11; ruins += [] if ok else [n]; print("efeito %3d: comeca em %d ms, volume %.2f, distancia %.1f%s" % (n, i / FB * 1000, v, d, "" if ok else "  <- FORA"))
        j = np.arange(len(c)) * fa / FB; s = np.stack([np.interp(j, np.arange(len(a)), a[:, q]) for q in (0, 1)], 1); saida += [] if sys.argv[2:] and str(n) not in sys.argv[2:] else [s * 2.9, np.zeros((FB // 3, 2)), c * 2, np.zeros((FB * 2 // 3, 2))]; toque("RIGHT")
    for m in (6, 24):
        for n in (69, 177, 186): k = atraso(m, n); ruins += ["atraso"] if k > 40 else []; print("musica %d depois de 6 vezes o efeito %d: atraso de %d ms" % (m, n, k))
    print("PASSOU" if not ruins else "FORA: %s" % ruins)
    if len(sys.argv) > 1:
        grava(str(t.RAIZ / "entregas" / (sys.argv[1] + ".wav")), np.concatenate(saida), FB); comeca(6); abre(); toque("A"); t.roda(240); toque("UP")
        for n in L: t.roda(3, "A"); t.roda(87); toque("RIGHT")
        t.roda(180); grava(str(t.RAIZ / "entregas" / (sys.argv[1] + " - por cima da Feira.wav")), fecha() * 2, FB)

"""Amostras de som do original: le da ROM e prepara notas prontas (com volume e eco) para os 3 canais de som gravado do Mega Drive."""
from functools import lru_cache
import numpy as np
from rom import ROM

u16 = lambda a: ROM[a] | ROM[a + 1] << 8
TAXA = 53267 / 4                                # do motor XGM2 (ele mesmo chama de 13300)
PERIODO = [0, 2048, 1536, 1280, 1024, 768, 640, 512, 384, 320, 256, 192, 160, 128, 96, 80, 64, 48, 40, 32, 24, 20, 16, 12, 10, 8, 6, 5, 4, 3, 2, 1]


# Vagas 0 a 8 do motor de som do SNES: amostras pequenas que ficam sempre na memoria do som (a musica 8 usa a 3 e a 4).
# Lidas da memoria do som com a musica 8 tocando (out/snes_119.sta): diretorio em 1E00, afinacao em 1F00, envelope em 1F80 (FF E0 em todas);
# dados na ROM a partir de 0x740B6 (= 4700 no som) [CERTO]
FIXAS = {0: (0x4700, 0x4700, 0xE1, 0x00), 1: (0x4724, 0x473F, 0xC4, 0xC8), 2: (0x477E, 0x4799, 0xE1, 0x00), 3: (0x47AB, 0x47C6, 0xE1, 0x00),
         4: (0x47EA, 0x4805, 0x00, 0x00), 5: (0x4817, 0x4817, 0x7A, 0x00), 6: (0x4829, 0x4844, 0x19, 0x00), 7: (0x4856, 0x4871, 0x00, 0x00),
         8: (0x48B0, 0x48CB, 0x5A, 0x00)}
FIXA = 100                                      # amostra FIXA + k = vaga k


def numero(lista, i):
    """Instrumento i de uma musica (0x20 em diante: os dela, na lista; abaixo: as fixas) -> numero da amostra."""
    return lista[i - 32] if i >= 32 else FIXA + i


def envelope(n):
    """Os 2 bytes do envelope (ADSR) da amostra n."""
    return (0xFF, 0xE0) if n >= FIXA else (ROM[0x70C9C + 2 * n], ROM[0x70C9D + 2 * n])


@lru_cache(None)
def _brr(n):
    p = (ROM[0x70AEA + 3 * n] | ROM[0x70AEB + 3 * n] << 8 | (ROM[0x70AEC + 3 * n] - 0xC0) << 16) + 2 if n < FIXA else 0x740B6 + FIXAS[n - FIXA][0] - 0x4700
    ini, volta = p, p + (u16(0x70BA4 + 2 * n) if n < FIXA else FIXAS[n - FIXA][1] - FIXAS[n - FIXA][0]) // 9 * 9
    out, p1, p2, visto = [], 0, 0, {}
    while True:
        h = ROM[p]; desl, filtro = h >> 4, h >> 2 & 3
        for b in ROM[p + 1:p + 9]:
            for x in (b >> 4, b & 15):
                x = x - 16 if x > 7 else x
                s = (x << desl) >> 1 if desl < 13 else (-2048 if x < 0 else 0)
                if filtro == 1: s += p1 + (-p1 >> 4)
                elif filtro == 2: s += p1 * 2 + (-p1 * 3 >> 5) - p2 + (p2 >> 4)
                elif filtro == 3: s += p1 * 2 + (-p1 * 13 >> 6) - p2 + (p2 * 3 >> 4)
                s = max(-32768, min(32767, s)); s = (s * 2 + 32768 & 65535) - 32768
                p2, p1 = p1, s >> 1
                out.append(s)
        p += 9
        if not h & 1: continue
        if not h & 2: return np.array(out, float), 0
        if not visto: fim, laco = len(out), (volta - ini) // 9 * 16
        if (p1, p2) in visto or len(out) > 384000:
            y = np.array(out, float); a, b = y[laco:fim], y[fim:2 * fim - laco]
            return (y, visto.get((p1, p2), 0)) if len(b) == len(a) and np.abs(a - b).mean() > .2 * np.abs(a).mean() else (y[:fim], laco)      # volta que sai igual (quase todas): basta a primeira
        visto[p1, p2] = len(out); p = volta


def brr(n):
    """Amostra n da ROM (62 ao todo, e as fixas a partir de FIXA) -> (valores, comeco do laco; 0 = toca uma vez so). O chip nao recomeca a conta na volta: segue dos dois ultimos valores. Em quatro das fixas
    (104, 106, 107 e 108: vento, mar) cada volta sai diferente, e o som e um sopro; repetir so a primeira volta dava um apito metalico."""
    x, laco = _brr(n)
    return x.copy(), laco


@lru_cache(None)
def dados(n):
    """(afinacao em semitons, ciclos por amostra, amplitude do 1o harmonico) da amostra n, medidos na ROM."""
    a, b = (ROM[0x70C20 + 2 * n], ROM[0x70C21 + 2 * n]) if n < FIXA else FIXAS[n - FIXA][2:]
    afina = 75 + 12 * np.log2((a + b / 256) / 256 + (a < 128))
    x, laco = brr(n)
    y = np.tile(x[laco:], 8192 // (len(x) - laco) + 1) if 0 < laco < len(x) else x
    y = y[:len(y) // 2 * 2]; t = len(y)
    ac = np.fft.irfft(abs(np.fft.rfft(y - y.mean(), 2 * t)) ** 2)[:t // 2]
    k = int(np.argmax(ac <= 0)); p = [i for i in range(max(k, 5), min(t // 2 - 1, 1200)) if ac[i] > ac[i - 1] and ac[i] >= ac[i + 1]]
    i = next(i for i in p if ac[i] > .9 * max(ac[j] for j in p))
    if 0 < laco < len(x):                       # o laco tem um numero inteiro de ciclos
        z = (len(x) - laco) / round((len(x) - laco) / i); i = z if abs(z - i) < .03 * i else i
    F, q = abs(np.fft.rfft(y * np.hanning(t))) ** 2, np.fft.rfftfreq(t)
    h1 = np.sqrt(F[(q > .55 / i) & (q < 1.45 / i)].sum() * 4 / ((np.hanning(t) ** 2).sum() * t))
    return afina, 1 / i, h1


def instrumentos(musica):
    """Numeros das amostras que a musica usa, na ordem (o primeiro e o instrumento 0x20)."""
    return [u16(0x70E11 + 32 * musica + 2 * k) - 1 for k in range(16) if u16(0x70E11 + 32 * musica + 2 * k)]


def queda_exata(sr):
    """Volume do chip do SNES a cada PERIODO[sr] amostras: cai em retas cada vez mais suaves e chega a zero. A exponencial de nota() fica alta demais no fim (na queda 7 o som acaba em 11 s)."""
    e, r = 2047, []
    while e > 0: r.append(e / 2047); e -= (e - 1 >> 8) + 1
    return np.array(r + [0.])


def nota(n, passo, gate, total, queda, volume, eco=.3125, retorno=.63, corta=True, atraso=.240, exata=False):
    """Toca a amostra n: passo = velocidade (1 = 32000 Hz), gate = segundos com a tecla presa, queda = ritmo do volume (0 a 31)."""
    x, laco = brr(n)
    N = int(total * 32000)
    pos = np.arange(N) * passo
    tam = len(x) - laco
    acabou = pos >= len(x) - 3 if not laco else np.zeros(N, bool)
    pos = np.where(pos >= len(x), laco + (pos - laco) % tam, pos)
    i = pos.astype(int); f = pos - i
    pega = lambda k: x[np.where(k >= len(x), k - tam, k)]
    y = ((1 - f) ** 3 * pega(np.maximum(i - 1, 0)) + (4 - 6 * f ** 2 + 3 * f ** 3) * pega(i) + (1 + 3 * f + 3 * f ** 2 - 3 * f ** 3) * pega(i + 1) + f ** 3 * pega(i + 2)) / 6
    t = np.arange(N) / 32000
    env = np.exp(-t * 32000 / (256 * PERIODO[queda])) if queda else np.ones(N)
    if exata and queda: q = queda_exata(queda); env = np.interp(t * 32000 / PERIODO[queda], np.arange(len(q)), q)
    env = np.where(t < gate, env, np.maximum(0, env * (1 - (t - gate) / .008)))
    y = np.where(acabou, 0, y * env * volume)
    d, e = int(atraso * 32000), eco             # 240 ms nas musicas 15 e 30 (assim foram aprovadas); o do SNES e de 80 ms, volta a 63%
    z = y.copy()
    while d < N and e > .02:
        z[d:] += y[:N - d] * e
        d += int(atraso * 32000); e *= retorno
    if corta: c = int(.025 * 32000); z[-c:] *= np.linspace(1, 0, c)
    return z


def realce(hz):                                 # o aparelho corta agudos (1a ordem, 3390 Hz): quanto subir antes, para sair igual ao SNES
    return (1 + (np.minimum(hz, 6000) / 3390) ** 2) ** .25


def reduz(y, corte=6500, larg=700, rmax=6000):  # 32000 -> 13317 Hz, sem deixar agudo falso; o reforco paga metade do filtro do aparelho: medido no meio do caminho entre o emulador e o aparelho
    n = 1 << int(np.ceil(np.log2(len(y) + 2000)))
    F, f = np.fft.rfft(y, n), np.fft.rfftfreq(n, 1 / 32000)
    F *= (1 + (np.minimum(f, rmax) / 3390) ** 2) ** .25 * np.clip((corte - f) / larg, 0, 1)
    y = np.fft.irfft(F, n)[:len(y)]
    c = np.arange(int(len(y) * TAXA / 32000)) * 32000 / TAXA
    i = np.floor(c).astype(int); d = c - i
    z = np.pad(y, 16); r = 0
    for k in range(-7, 9): r = r + z[i + k + 16] * np.sinc(d - k) * np.cos(np.pi * (d - k) / 18) ** 2
    return r


@lru_cache(None)
def molde():
    """Filtro que tira o chiado dos 8 bits de 1,5 a 5,5 kHz (onde o ouvido mais percebe) e o poe embaixo das notas (ate 1 kHz) e acima de 6 kHz, que o aparelho corta."""
    n = 1024; f = np.fft.rfftfreq(n, 1 / TAXA); d = np.interp(f, [0, 900, 1600, 5300, 6000, 6700], [8, 6, -9, -9, 16, 18]); d -= d.mean()
    c = np.fft.irfft(d * np.log(10) / 20, n); c[1:n // 2] *= 2; c[n // 2 + 1:] = 0      # fase minima
    h = np.fft.irfft(np.exp(np.fft.rfft(c)), n); return h[1:33] / h[0]


def bytes8(y, escala, forma=False, alto=False):             # 8 bits com limite suave; 128 = silencio; forma = o erro do arredondamento vai para onde nao se ouve
    v = y * escala
    j, r = (112, 14) if forma or alto else (90, 34); v = np.where(abs(v) > j, np.sign(v) * (j + r * np.tanh((abs(v) - j) / r)), v)
    if forma:
        h = molde().tolist(); e, r = [0.] * len(h), np.empty(len(v))
        for i, x in enumerate(v.tolist()):
            x += sum(a * b for a, b in zip(h, e)); q = round(x); e = [q - x] + e[:-1]; r[i] = q      # o erro q - x sai na forma 1 + h
        v = np.clip(r, -127, 127)
    b = (np.round(v).astype(int) + 128).astype(np.uint8)
    return bytes(b) + b"\x80" * (-len(b) % 256)

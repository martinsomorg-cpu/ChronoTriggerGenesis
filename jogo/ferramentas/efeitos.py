"""Converte os efeitos sonoros gravados do SNES (gravar_efeitos.py) para o Mega Drive, no mesmo nivel das musicas. Dois jeitos:
som gravado (13,3 kHz, 8 bits) com o agudo acima de 6,5 kHz no ruido do chip; e, para os apitos puros (TONS), os canais de onda quadrada, quadro a quadro:
gravado, apito acima de 1 kHz sai com chiado. Entram os efeitos que os roteiros das cenas em CENAS pedem (comandos E8 e EC 18/19) e os fixos do menu.
Gera res/efeitos.res e src/lista_efeitos.h. MODO=tons ou MODO=gravado forca um jeito so, para comparar (comparar_efeitos.py)."""
import os, re, sys, wave
import numpy as np
from amostras import TAXA, realce, reduz as _reduz


# Efeitos (15/12/2026, o autor ouviu metalico no BlastEm): o DAC do Mega Drive segura cada amostra (13,3 kHz), e o agudo perto de 6,5 kHz
# volta espelhado em 7 a 10 kHz quase no mesmo volume (som de lata). Corte em 5 kHz e realce so ate 4,5 kHz: menos espelho, e a faixa de
# 3 a 6,5 kHz fica no nivel do SNES (antes passava 1 a 2,5 dB). Medido em out/sons/imagens.txt (out/sons_img.py). As musicas nao mudam.
def reduz(y): return _reduz(y, 5000, 800, 4500)
from musica import BASE, CHEIO, ESCALA, QUADRADA, QUADRO, RAIZ
from cenas_feitas import CENAS, PRETAS      # a lista de cenas convertidas
from rom import Cena, Roteiro, baus_bloco

FIXOS = {0: "cursor", 1: "confirma", 2: "pega item", 64: "START e cortina", 8: "demonstracao", **{n: "batalha (batalha.c)" for n in (16, 66, 71, 79, 149)}, 135: "demonstracao", 186: "demonstracao",
         **{n: "demonstracao" for n in (10, 140, 142, 153, 154)},
         **{n + 256: "demonstracao e voo, com os instrumentos de la (so_efeitos.py)" for n in (69, 77, 85, 107, 108, 114, 117, 118, 163)}}
TONS = {3, 85, 151}                                 # escolhidos pela distancia ate o SNES (comparar_efeitos.py): os outros ficam melhores gravados. O 78 (golpe do Frog) em 3 apitos soava como um miado, e o 11 ia junto
CHIADOS = {86, 142, 148, 186}                       # ganham o ruido do chip: o agudo deles e chiado; nos outros e apito, e o ruido piora
NIVEL = 2 * ESCALA                                  # o mesmo das gaivotas, que sao gravadas do mesmo jeito: 1,45 vez o numero do SNES, como as musicas
TETO = 122                                          # 8 bits vao ate 127
RUIDO = .4                                         # ruido do chip no volume 0, na faixa acima de 6,5 kHz, em unidades do SNES (acertado por medida)


def usados():
    """{efeito: ordem} de tudo o que o jogo pede: os roteiros das cenas convertidas, as lutas (golpes_rom.py), o que o proprio motor toca e os da demonstracao. A ordem junta no cartucho os que tocam perto."""
    import golpes_rom
    motor = {int(x, 0) for f in ("batalha", "menu", "roteiro") for x in re.findall(r"\befeito\((?:\w+ == \d+ \? )?(0x\w+|\d+)", (RAIZ / f"src/{f}.c").read_text("utf8"))} | {0x88, 0x89} | {0, 1, 2, 6, 7, 0x55, 0xB5, 0x8A} | {64, 150, 151, 152, 218, 219}
    cenas = [i[1] if i[0] == 0xE8 else i[2] for c in CENAS for i in Roteiro(Cena(c).roteiro).cmd.values() if i[0] == 0xE8 or i[0] == 0xEC and i[1] in (0x18, 0x19)]
    return [n for n in dict.fromkeys([*sorted(FIXOS), *sorted(motor), *sorted(golpes_rom.sons_da_luta()), *cenas]) if n != 255]


def continuo(n):
    if not arq(n).exists(): return True     # 255: o roteiro manda parar, nao e som
    w = wave.open(str(arq(n))); return w.getnframes() >= 7.9 * w.getframerate()


def arq(n): return RAIZ / ("dados_privados/efeitos/%03d.wav" % n)


def le(n):
    w = wave.open(str(RAIZ / ("dados_privados/efeitos/%03d.wav" % n))); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1)
    e = np.array([abs(x[i:i + 320]).max() for i in range(0, len(x), 320)]); fim = (np.nonzero(e > e.max() / 128)[0][-1] + 1) * 320
    return x[:fim], w.getframerate()


# Efeitos que no SNES tocam sem parar (amostra em laco): comeco ate firmar e um laco emendado. Segundos: fim do comeco e tamanho do laco.
# Medido nas gravacoes de 8 s: 108 e ruido constante; 136 firma em 1,2 s e repete a cada 0,282 s; 134 sobe ate 4,3 s e depois fica igual.
LACOS = {108: (.25, 1.0), 134: (4.5, 1.0), 136: (1.25, 3 * .2821),
         # todos os outros sem fim do jogo: o tamanho em que a gravacao mais se repete (semelhanca de 0,6 para cima); os que sao so ruido, 1 s
         65: (0.25, 1.0), 75: (0.25, 1.0), 80: (0.25, 1.0), 84: (0.25, 1.0), 93: (0.35, 1.0), 94: (0.65, .7201), 98: (0.25, 1.0), 100: (0.25, .6869), 109: (0.25, .6341), 113: (0.25, .5742), 117: (0.65, 1.0), 133: (1.05, 1.0), 147: (0.35, 1.0), 155: (0.25, .8337), 160: (0.25, 1.0), 161: (0.25, .8132), 162: (0.55, 1.0), 167: (0.25, 1.9978), 175: (0.85, 1.0), 180: (0.25, 1.6669), 187: (0.25, 1.9978), 190: (0.25, 1.0), 191: (0.25, 1.0), 192: (0.25, 1.9978), 195: (1.25, 1.2584), 203: (0.25, 1.9185), 206: (0.25, .8602), 207: (0.25, 1.0), 208: (0.35, 1.063), 209: (0.25, 1.0), 210: (0.25, 1.0), 217: (1.15, 1.0), 218: (0.25, 1.0), 219: (0.25, 1.0), 224: (0.25, .321), 225: (0.25, .6773), 226: (0.25, 1.0), 232: (0.25, 1.3738), 233: (0.25, 1.0), 254: (0.25, .2667)}


def acha_laco(n):
    """(comeco, laco) em segundos de um efeito sem fim que nao foi medido a mao: o tamanho em que a onda mais se repete; se e chiado, o do sobe e desce do volume; se nem isso, 1 s."""
    x, f = le(n); y = x[::4]; r = f / 4; melhor = (0, 0, 0)
    def repete(y, r, a, L0, L1, W):
        A, W = int(a * r), int(W * r); z = y[A:A + W + int(L1 * r)]; u = z[:W]; N = 1 << int(np.ceil(np.log2(2 * len(z)))); c = np.fft.irfft(np.fft.rfft(z, N) * np.conj(np.fft.rfft(u, N)), N)[:len(z) - W + 1]
        q = np.concatenate([[0], np.cumsum(z ** 2)]); s = c / np.sqrt((q[W:W + len(c)] - q[:len(c)]) * (u ** 2).sum() + 1e-9); v = np.nonzero(s < .3)[0]; s[:max(int(L0 * r), v[0] if len(v) else 0)] = -1; k = int(s.argmax()); return s[k], a, k / r
    for a in (.25, .5, 1, 2): 
        m = repete(y, r, a, .25, 2.05, 1.5)
        if m[0] > melhor[0] + .02: melhor = m
    if melhor[0] >= .6: return melhor[1:]
    P = int(.02 * f); e = np.array([x[i:i + P].std() for i in range(0, len(x) - P, P)]); v = e[12:]
    if v.std() < .15 * v.mean(): return .25, 1.0
    m = max(repete(e - v.mean(), 50, a, .4, 3.6, 3.) for a in (.25, .75)); return m[1:]


def laco(n):
    """(comeco, laco) em bytes do motor, cada um em blocos de 256. O jogo (som.c) toca o comeco e depois repete o laco."""
    x, _ = le(n); a, l = LACOS.get(n) or acha_laco(n); y = reduz(x) * NIVEL
    A, L = max(256, int(round(a * TAXA / 256)) * 256), max(256, int(round(l * TAXA / 256)) * 256); C = min(L // 4, int(.1 * TAXA))
    v = y[A:A + L].copy(); t = np.linspace(0, 1, C)
    v[L - C:] = v[L - C:] * (1 - t) + y[A - C:A] * t          # o fim do laco vira o que vem antes do comeco dele: a volta nao estala
    b = np.round(segura(np.concatenate([y[:A], v]))).astype(np.int8).tobytes()
    return b[:A], b[A:]


def segura(y):
    """Limite por volume, e nao por corte: o ganho desce uns milesimos antes do pico e volta devagar. Cortar a onda punha sons que nao existem em cima dos apitos."""
    a = abs(y); g = np.minimum(1, TETO / np.maximum(a, 1)); W = int(.008 * TAXA); g = np.pad(g, W, mode="edge")
    g = np.min(np.lib.stride_tricks.sliding_window_view(g, 2 * W + 1), axis=1); j = np.hanning(2 * W + 1)[1:-1]; return y * np.convolve(np.pad(g, W - 1, mode="edge"), j / j.sum(), "valid")


def gravado(x):
    y = reduz(np.append(x, np.zeros(64))) * NIVEL; b = np.round(segura(y)).astype(np.int8).tobytes(); return b + b"\0" * (-len(b) % 256)


def volume(y, cheio): return 15 if y < 1 else int(max(0, min(15, round(10 * np.log10(cheio / y)))))      # passos de 2 decibeis


def agudo(x, f):                                    # volume do ruido em cada quadro: a energia do SNES de 6,5 a 12 kHz
    F = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / f); z = np.fft.irfft(np.where((q > 6500) & (q < 12000), F, 0), len(x)); p = QUADRO * f
    return [volume(2 * z[int(k * p):int((k + 1) * p)].std(), RUIDO * 1000) for k in range(int(len(x) / p) + 1) if len(z[int(k * p):int((k + 1) * p)]) > 60]


def tons(x, f):
    """Ate 3 ondas quadradas por quadro. A quadrada so tem harmonicos impares: o 2o de um apito entra sozinho, como outra nota."""
    cheio = CHEIO * QUADRADA * 10 ** (BASE * .75 / 20); W = int(.032 * f); w = np.hanning(W); r, p = [], QUADRO * f; q = np.fft.rfftfreq(8 * W, 1 / f)
    for k in range(int(len(x) / p) + 1):
        i = int((k + .5) * p - W / 2); y = np.array([x[j] if 0 <= j < len(x) else 0 for j in range(i, i + W)]); P = abs(np.fft.rfft(y * w, 8 * W)) * 2 / w.sum(); linha = []
        P[(q < 115) | (q > 12000)] = 0
        for _ in range(3):
            j = int(P.argmax()); a = P[j]
            if a < 25 or linha and a < linha[0][1] * .04: break
            a0 = np.log(P[j - 1:j + 2] + 1e-9); hz = q[j] + (a0[0] - a0[2]) / (2 * (a0[0] - 2 * a0[1] + a0[2])) * q[1]; linha.append((hz, a))
            for h in (1, 3, 5, 7, 9): P[abs(q - hz * h) < 75] *= 0 if h == 1 else max(0, 1 - a / h * realce(hz) / realce(hz * h) / (P[abs(q - hz * h) < 75].max(initial=0) + 1e-9)) if hz * h < 14000 else 1
        r.append([(round(3579545 / 32 / hz), volume(2 * a * realce(hz), cheio)) for hz, a in linha])
    ant = [(0, 15)] * 3; s = []                     # a nota continua no canal em que ja estava
    for linha in r:
        novo = [None] * 3
        for t in linha:
            c = min((c for c in range(3) if novo[c] is None), key=lambda c: abs(np.log((ant[c][0] or 1) / t[0])) if ant[c][1] < 15 else 3 + c); novo[c] = t
        # mudanca minima de periodo ou de volume nao se ouve como nota, e sim como aspereza: fica como estava
        novo = [n and (a[0] if a[1] < 15 and abs(n[0] - a[0]) <= max(1, a[0] * .012) and a[0] < 60 else n[0], a[1] if abs(n[1] - a[1]) <= 1 else n[1]) for n, a in zip(novo, ant)]
        ant = [n or (a[0], 15) for n, a in zip(novo, ant)]; s.append(ant)
    return s


PEDACO = 131072                                     # os sons vao para o cartucho em pedacos deste tamanho, cada um dentro de um banco so (cartucho.py): cabem nas sobras das musicas


if __name__ == "__main__":
    modo, tab, h, pedacos = os.environ.get("MODO"), [], [], [bytearray()]
    for n in usados():
        if not arq(n).exists(): print("efeito %d: mudo no original" % n); continue
        a, linhas = 0, []
        if continuo(n): A, L = laco(n); b, a = A + L, len(A) // 256
        elif n in TONS if not modo else modo == "tons":
            linhas = ["{%s, 0xFF}" % ", ".join("0x%04X" % (v << 12 | per) for per, v in l) for l in tons(*le(n))]; b = b""
        else:
            x, f = le(n); b = gravado(x); linhas = ["{0xF000, 0xF000, 0xF000, 0x%02X}" % (0xF0 | v) for v in agudo(x, f)] if n in CHIADOS or modo == "ruido" else []
            while linhas and linhas[-1].endswith("0xFF}"): linhas.pop()
        if len(pedacos[-1]) + len(b) > PEDACO: pedacos.append(bytearray())
        if linhas: tab.append("static const u16 chip_%03d[][4] = {%s};" % (n, ", ".join(linhas)))
        h.append("{%d, %d, %d, %s, %d, %s}" % (n, a, len(b) // 256, "ROM_EFEITOS_%d + 0x%X" % (len(pedacos) - 1, len(pedacos[-1])) if b else "0", max(1, len(linhas)), "chip_%03d" % n if linhas else "chip_mudo")); pedacos[-1] += b
    for f in (RAIZ / "res").glob("efeitos_*.bin"): f.unlink()
    for k, b in enumerate(pedacos): (RAIZ / ("res/efeitos_%d.bin" % k)).write_bytes(b)
    (RAIZ / "src/lista_efeitos.h").write_text('''// gerado por ferramentas/efeitos.py: numero do original, onde comeca o laco e tamanho (em blocos de 256; laco 0 = toca uma vez), lugar no cartucho, quadros,
// e por quadro os 3 canais de onda quadrada (volume << 12 | periodo) e o ruido
#include "cartucho.h"
typedef struct {u16 numero; u8 laco; u16 blocos; u32 onde; u16 quadros; const u16 (*chip)[4];} Efeito;
static const u16 chip_mudo[][4] = {{0xF000, 0xF000, 0xF000, 0xFF}};
%s
#define N_EFEITOS %d
static const Efeito efeitos[N_EFEITOS] = {%s};
''' % ("\n".join(tab), len(h), ",\n".join(h)))
    print("%d efeitos, %d KB em %d pedacos" % (len(h), sum(map(len, pedacos)) // 1024, len(pedacos)))

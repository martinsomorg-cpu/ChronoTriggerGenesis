"""Converte os efeitos sonoros gravados do SNES (gravar_efeitos.py) para o Mega Drive, no mesmo nivel das musicas. Dois jeitos:
som gravado (13,3 kHz, 8 bits) com o agudo acima de 6,5 kHz no ruido do chip; e, para os apitos puros (TONS), os canais de onda quadrada, quadro a quadro:
gravado, apito acima de 1 kHz sai com chiado. Entram os efeitos que os roteiros das cenas em CENAS pedem (comandos E8 e EC 18/19) e os fixos do menu.
Gera res/efeitos.res e src/lista_efeitos.h. MODO=tons ou MODO=gravado forca um jeito so, para comparar (comparar_efeitos.py)."""
import os, wave
import numpy as np
from amostras import TAXA, realce, reduz as _reduz


# Efeitos (15/12/2026, o autor ouviu metalico no BlastEm): o DAC do Mega Drive segura cada amostra (13,3 kHz), e o agudo perto de 6,5 kHz
# volta espelhado em 7 a 10 kHz quase no mesmo volume (som de lata). Corte em 5 kHz e realce so ate 4,5 kHz: menos espelho, e a faixa de
# 3 a 6,5 kHz fica no nivel do SNES (antes passava 1 a 2,5 dB). Medido em out/sons/imagens.txt (out/sons_img.py). As musicas nao mudam.
def reduz(y): return _reduz(y, 5000, 800, 4500)
from musica import BASE, CHEIO, ESCALA, QUADRADA, QUADRO, RAIZ
from rom import Cena, Roteiro

CENAS = (1, 2, 5, 6, 7, 8, 113, 434, 439, 112, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 468, 480, 108, 129, 130, 131, 132, 198, 199, 200, 201, 202, 203)      # casa, quarto, Feira, 600 d.C. ate o castelo
FIXOS = {0: "cursor", 1: "confirma", 2: "pega item", 64: "START e cortina", 8: "demonstracao", **{n: "batalha (batalha.c)" for n in (16, 66, 71, 79, 149)}, 135: "demonstracao", 186: "demonstracao",
         **{n: "demonstracao" for n in (10, 140, 142, 153, 154)},
         **{n + 256: "demonstracao e voo, com os instrumentos de la (so_efeitos.py)" for n in (69, 77, 85, 107, 108, 114, 117, 118, 163)}}
CORTA = {66: .15, 71: 1.9, 79: 1.7}                                        # segundos: o original manda parar antes do fim
TONS = {3, 11, 78, 85, 151}                         # escolhidos pela distancia ate o SNES (comparar_efeitos.py): os outros ficam melhores gravados
CHIADOS = {86, 142, 148, 186}                       # ganham o ruido do chip: o agudo deles e chiado; nos outros e apito, e o ruido piora
NIVEL = 2 * ESCALA                                  # o mesmo das gaivotas, que sao gravadas do mesmo jeito: 1,45 vez o numero do SNES, como as musicas
TETO = 122                                          # 8 bits vao ate 127
RUIDO = .4                                         # ruido do chip no volume 0, na faixa acima de 6,5 kHz, em unidades do SNES (acertado por medida)


def usados():
    r = {i[1] if i[0] == 0xE8 else i[2] for c in CENAS for i in Roteiro(Cena(c).roteiro).cmd.values() if i[0] == 0xE8 or i[0] == 0xEC and i[1] in (0x18, 0x19)}
    fora = {n for n in r if n not in FIXOS and continuo(n)}
    if fora: print("effects left silent: they loop in the original (looping is not done yet), or they have no recording:", sorted(fora))
    return sorted((r - fora) | set(FIXOS) | set(BAUS))


# Parte fixa do cartucho no limite (15/12/2026): o som gravado de um efeito que so as cenas da Feira em diante pedem vai para o banco de
# cada cena que o usa (converter.py, tabela efs_cena); aqui fica so a onda quadrada e o ruido. A casa e o quarto (abertura) ficam como estavam.
FICAM = (1, 2)
# o bau (roteiro.c, abre_bau) toca o 101 pelo codigo, nao pelo roteiro: vai para o banco das cenas com bau (na parte fixa mudava o som do quarto:
# com ele la, out/igual_quarto.sh dava 59 janelas diferentes; sem ele, 20)
BAUS = {101: (112, 121, 122, 123, 130, 131, 198, 200, 201, 203, 468, 480)}
def por_cena():
    """{efeito: cenas} dos que vao para o banco da cena."""
    uso = {}
    for c in CENAS:
        for i in Roteiro(Cena(c).roteiro).cmd.values():
            if i[0] == 0xE8 or i[0] == 0xEC and i[1] in (0x18, 0x19): uso.setdefault(i[1] if i[0] == 0xE8 else i[2], set()).add(c)
    for n, cs in BAUS.items(): uso.setdefault(n, set()).update(cs)
    return {n: sorted(c) for n, c in uso.items() if n not in FIXOS and n not in TONS and not c & set(FICAM) and not continuo(n)}


def continuo(n):
    if not (RAIZ / ("dados_privados/efeitos/%03d.wav" % n)).exists(): return True     # 255: o roteiro manda parar, nao e som
    w = wave.open(str(RAIZ / ("dados_privados/efeitos/%03d.wav" % n))); return w.getnframes() >= 7.9 * w.getframerate()


def le(n):
    w = wave.open(str(RAIZ / ("dados_privados/efeitos/%03d.wav" % n))); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1)
    if n in CORTA: x = x[:int(CORTA[n] * w.getframerate())] * np.minimum(1, np.linspace(CORTA[n] * 50, 0, int(CORTA[n] * w.getframerate())))
    assert len(x) < 7.9 * 32000, "effect %d is continuous: it needs looping, not done yet" % n
    e = np.array([abs(x[i:i + 320]).max() for i in range(0, len(x), 320)]); fim = (np.nonzero(e > e.max() / 128)[0][-1] + 1) * 320
    return x[:fim], w.getframerate()


# Efeitos que no SNES tocam sem parar (amostra em laco): comeco ate firmar e um laco emendado. Segundos: fim do comeco e tamanho do laco.
# Medido nas gravacoes de 8 s: 108 e ruido constante; 136 firma em 1,2 s e repete a cada 0,282 s; 134 sobe ate 4,3 s e depois fica igual.
LACOS = {108: (.25, 1.0), 134: (4.5, 1.0), 136: (1.25, 3 * .2821)}


def laco(n):
    """(comeco, laco) em bytes do motor, cada um em blocos de 256. Ficam no banco da cena (converter.py); o jogo toca o comeco e depois repete o laco."""
    w = wave.open(str(RAIZ / ("dados_privados/efeitos/%03d.wav" % n))); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1)
    a, l = LACOS[n]; y = reduz(x) * NIVEL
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


if __name__ == "__main__":
    res, h, tab, total, modo = [], [], [], 0, os.environ.get("MODO"); (RAIZ / "res/efeitos").mkdir(exist_ok=True); banco = por_cena(); fixo = 0
    for n in usados():
        if not (RAIZ / ("dados_privados/efeitos/%03d.wav" % n)).exists(): print("effect %d: no recording (silent in the original, or not recorded yet: HOW_TO_USE.md, step 4)" % n); continue
        x, f = le(n)
        if n in TONS if not modo else modo == "tons":
            linhas = ["{%s, 0xFF}" % ", ".join("0x%04X" % (v << 12 | per) for per, v in l) for l in tons(x, f)]; b = b""
        else:
            b = gravado(x); linhas = ["{0xF000, 0xF000, 0xF000, 0x%02X}" % (0xF0 | v) for v in agudo(x, f)] if n in CHIADOS or modo == "ruido" else []
            while linhas and linhas[-1].endswith("0xFF}"): linhas.pop()
            (RAIZ / ("res/efeitos/%03d.bin" % n)).write_bytes(b)
            if n not in banco: res.append('BIN efeito_%03d "efeitos/%03d.bin" 256 256' % (n, n))
        tab.append("static const u16 chip_%03d[][4] = {%s};" % (n, ", ".join(linhas or ["{0xF000, 0xF000, 0xF000, 0xFF}"])))
        fixo += 0 if n in banco else len(b)
        h.append("{%d, %d, %s, %d, chip_%03d}" % (n, len(b) // 256, "efeito_%03d" % n if b and n not in banco else "NULL", max(1, len(linhas)), n)); total += len(b) + 8 * len(linhas)
    (RAIZ / "res/efeitos.res").write_text("\n".join(res) + "\n" if res else "")
    (RAIZ / "src/lista_efeitos.h").write_text('// gerado por ferramentas/efeitos.py: numero do original, tamanho em blocos de 256, som gravado, quadros, e por quadro os 3 canais de onda quadrada (volume << 12 | periodo) e o ruido\n#include "efeitos.h"\n%s\n#define LISTA_EFEITOS %s\n' % ("\n".join(tab), ", ".join(h)))
    print("%d efeitos, %d KB (na parte fixa %d KB; os outros no banco das cenas)" % (len(h), total // 1024, fixo // 1024))

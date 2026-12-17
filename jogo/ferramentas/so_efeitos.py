"""Grava do SNES uma passagem inteira so com os efeitos: troca as notas das musicas por pausas numa copia da ROM e deixa o jogo correr.
Assim cada efeito sai com os instrumentos, o lado e o instante que o jogo usa de verdade (gravado solto na Feira, o mesmo numero pode ser outro som).
Uso: python ferramentas/so_efeitos.py demo|voo   -> out/so_efeitos_demo.npz (som por quadro) e os cortes de CORTES em dados_privados/efeitos/NNN.wav,
com o numero do original + 256, para nao se misturar com o mesmo numero nas outras cenas."""
import sys, wave
import numpy as np
from original import Original, RAIZ
from partitura import ARGS


CORTES = {"demo": (5, {77: (4137, 4166), 85: (6898, 6919), 107: (6919, 6998), 108: (7163, 7285), 114: (9669, 9804), 163: (9804, 9863), 117: (9863, 9896), 118: (9896, 10000)}),
          "voo": (0, {69: (495, 544)})}                # efeito: do quadro tal ao quadro tal da fita; o primeiro numero e quanto a fita comeca depois de ligar


def muda(r, n):
    p = r[0x70D18 + 3 * n] | r[0x70D19 + 3 * n] << 8 | (r[0x70D1A + 3 * n] - 0xC0) << 16
    u = lambda a: r[p + 2 + a] | r[p + 3 + a] << 8
    base = u(0) - 36; fim_tudo = u(2) - base & 0xFFFF; ini = sorted({u(4 + 2 * v) - base & 0xFFFF for v in range(8)}); tam = r[p] | r[p + 1] << 8
    for k, a in enumerate(ini):
        if a >= fim_tudo: continue
        b = p + 2 + a; fim = p + 2 + (ini[k + 1] if k + 1 < len(ini) else min(tam, fim_tudo))
        while b < fim:
            c = r[b]
            if c < 0xC4:
                if c // 14 < 13: r[b] = 13 * 14 + c % 14
            b += 1 + (ARGS.get(c, 0) if c >= 0xC4 else 0)


def grava(qual):
    r = bytearray((RAIZ / "dados_privados/rom.sfc").read_bytes())
    for n in (17, 18, 24, 48): muda(r, n)
    rom = RAIZ / ("out/mudo_%s.sfc" % qual); rom.write_bytes(r); o = Original(rom=rom); n = 11300
    if qual == "voo":
        o.roda(3); o.restaura((RAIZ.parent / "referencia/gabarito/fim_nome.sta").read_bytes()); n = 2000
    o.grava = True; R = []
    for _ in range(n):
        o.audio.clear(); o.roda(1); R.append(bytes(o.audio))
    rom.unlink(); t = np.cumsum([0] + [len(x) // 4 for x in R])
    x = np.frombuffer(b"".join(R), np.int16).reshape(-1, 2); np.savez(RAIZ / ("out/so_efeitos_%s.npz" % qual), x=x, t=t)
    antes, L = CORTES[qual]
    for n, (a, b) in L.items():
        y = x[t[a + antes]:t[b + antes]].astype(float); y *= np.minimum(1, np.arange(len(y))[::-1] / 320)[:, None]
        w = wave.open(str(RAIZ / ("dados_privados/efeitos/%03d.wav" % (n + 256))), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(32040)
        w.writeframes(np.round(y).astype(np.int16).tobytes()); w.close()


if __name__ == "__main__": grava(sys.argv[1])

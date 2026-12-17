"""Grava uma musica tocada pelo SNES, sozinha, para servir de gabarito: som e registradores do chip a cada quadro.
Uso: python ferramentas/gravar_original.py <musica> <segundos> [vozes a tocar, ex.: 45]   -> out/snes_NN.wav e out/snes_NN.npy (quadros x 128)
Troca a musica da Feira pela pedida numa copia da ROM e entra na Feira."""
import sys, wave
import numpy as np
from original import Original, RAIZ
from partitura import ARGS


def grava(n, segundos, vozes=range(8), nome=None):
    nome = nome or 'snes_%02d' % n
    r = bytearray((RAIZ / "dados_privados/rom.sfc").read_bytes())
    r[0x70D18 + 18:0x70D18 + 21] = r[0x70D18 + 3 * n:0x70D1B + 3 * n]
    r[0x70E11 + 32 * 6:0x70E11 + 32 * 7] = r[0x70E11 + 32 * n:0x70E31 + 32 * n]
    r[0x71871 + 36 * 6:0x71871 + 36 * 7] = r[0x71871 + 36 * n:0x71871 + 36 * n + 36]      # a tabela da bateria e por musica: sem isto a gravacao saia com os tambores da Feira
    p = r[0x70D18 + 3 * n] | r[0x70D19 + 3 * n] << 8 | (r[0x70D1A + 3 * n] - 0xC0) << 16
    base = (r[p + 2] | r[p + 3] << 8) - 36
    for v in set(range(8)) - set(vozes):
        ini, fim = (p + 2 + (r[a] | r[a + 1] << 8) - base for a in (p + 6 + 2 * v, p + 8 + 2 * v if v < 7 else p + 4))
        while ini < fim:                        # cala a voz: zera os volumes dela, sem mexer no tempo
            if r[ini] == 0xC4: r[ini + 1] = 0
            if r[ini] == 0xC5: r[ini + 2] = 0
            ini += 1 + ((2 if r[ini] == 0xE8 and r[ini + 1] == 2 else ARGS.get(r[ini], 0)) if r[ini] >= 0xC4 else 0)
    rom = RAIZ / ("out/troca_%s.sfc" % nome); rom.write_bytes(r)
    o = Original(rom=rom); o.roda(5); o.restaura((RAIZ.parent / "referencia/gabarito/mapa1000.sta").read_bytes())
    for b, k in (("", 10), ("LEFT", 31), ("UP", 55), ("RIGHT", 16), ("UP", 30), ("", 10), ("A", 3)): o.roda(k, *[b] * bool(b))
    while o.u16(0x100) != 5 or o.u8(0x1E01) != 6: o.roda(1)
    o.roda(1); tr = []
    e = o.estado(); a = e.find(b"SND:") + 11
    o.grava = True
    for _ in range(int(segundos * o.fps)):
        o.roda(1); e = o.estado(); a = e.find(b"SND:") + 11 + 65536
        if not tr: d = next(k for k in range(900) if e[a + k + 0x5D] == 0x1E and e[a + k + 0x6C] < 0x40 and e[a + k + 0x0C] and e[a + k + 0x7D] < 16)
        tr.append(np.frombuffer(e[a + d:a + d + 128], np.uint8))
        x = o.u8(0x1E00)
        if x and len(tr) > 60: print("ordem de som no quadro", len(tr), hex(x), o.u8(0x1E01))
    np.save(RAIZ / ("out/%s.npy" % nome), np.array(tr))
    (RAIZ / ("out/%s.ram" % nome)).write_bytes(e[a - 65536:a])
    w = wave.open(str(RAIZ / ("out/%s.wav" % nome)), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(round(o.taxa)); w.writeframes(bytes(o.audio)); w.close()
    rom.unlink()
    return np.array(tr)


if __name__ == "__main__":
    vz = [int(c) for c in sys.argv[3]] if len(sys.argv) > 3 else range(8)
    t = grava(int(sys.argv[1]), float(sys.argv[2]), vz, 'snes_%02d_%s' % (int(sys.argv[1]), sys.argv[3]) if len(sys.argv) > 3 else None); x = t[-1]
    print(t.shape, "MVOL", x[12], x[28], "EVOL", x[44], x[60], "EFB", x[13], "EON %02X" % x[0x4D], "EDL", x[0x7D], "FIR", list(x[15::16]), "PMON %02X NON %02X FLG %02X" % (x[0x2D], x[0x3D], x[0x6C]))

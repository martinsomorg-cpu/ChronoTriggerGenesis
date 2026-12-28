"""Entra direto em qualquer cena, no original e na nossa ROM, e poe as duas telas lado a lado. Serve para uma cena nova, antes de haver caminho jogado ate ela.
Uso, na pasta do jogo: python ferramentas/ver_cena.py CENA X Y [quadros] [botoes]   (X, Y em blocos de 16 pontos)   ->   out/ver_CENA.png  (esquerda: SNES)
No original troca, so na memoria do PC, o destino das saidas da feira. O roteiro da cena comeca do zero nas duas: uma cena de historia pode ficar diferente do jogo de verdade."""
import subprocess, sys
from pathlib import Path
from PIL import Image
R = Path(__file__).resolve().parent.parent
if sys.argv[1] == "s":
    import original, passeio
    from rom import SAIDAS, u16
    n, x, y, q = map(int, sys.argv[2:6]); velho = Path.read_bytes
    def troca(arq):                         # todas as saidas da feira (cena 5) levam a cena pedida
        rom = bytearray(velho(arq))
        if arq.suffix == ".sfc":
            for p in range(SAIDAS + u16(SAIDAS + 10), SAIDAS + u16(SAIDAS + 12), 7): rom[p + 3:p + 7] = bytes([n & 255, n >> 8 | 2, x, y])
        return bytes(rom)
    Path.read_bytes = troca; o = passeio.Passeio("feira"); Path.read_bytes = velho
    for _ in range(400):
        if o.u16(0x100) == n: break
        o.roda(1, "DOWN")
    print("SNES: cena", o.u16(0x100)); o.roda(q, *sys.argv[6:]); print("SNES: posicao", o.pos()); o.foto().convert("RGB").crop((0, 0, 256, 224)).save(R / f"out/ver_{n}_s.png")
elif sys.argv[1] == "m":
    from pula import *
    import testar as t
    n, x, y, q = map(int, sys.argv[2:6]); ate_o_quarto(); d = simb["destino"]
    poke16(d, n); poke8(d + 2, 0); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(simb["saindo"], 1); roda(2)
    for _ in range(900):
        if var("cena_atual") == n and not var("saindo", u8): break
        roda(1)
    a = var("atrasos"); roda(q, *sys.argv[6:]); print("nossa: cena", var("cena_atual"), "posicao", onde(), "quadros atrasados", var("atrasos") - a, "de", q); t.foto().save(R / f"out/ver_{n}_m.png")
else:
    n = sys.argv[1]; a = sys.argv[1:4] + [sys.argv[4] if len(sys.argv) > 4 else "200"] + sys.argv[5:]
    for p in [subprocess.Popen([sys.executable, "-B", __file__, l, *a], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) for l in "sm"]:
        print("\n".join(l for l in p.communicate()[0].splitlines() if l.startswith(("SNES", "nossa"))))
    f = [Image.open(R / f"out/ver_{n}_{l}.png").convert("RGB") for l in "sm"]; w = Image.new("RGB", (f[0].width + f[1].width + 8, 224)); w.paste(f[0], (0, 0)); w.paste(f[1], (f[0].width + 8, 0)); w.save(R / f"out/ver_{n}.png")

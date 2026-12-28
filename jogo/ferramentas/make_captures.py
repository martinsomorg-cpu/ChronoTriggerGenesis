"""Captures the three things the converters still take from a running game, by playing your ROM with no window for a few seconds:
  referencia/gabarito/fim_nome.sta   the moment after the first name is confirmed (the flight of the intro is filmed from here)
  referencia/gabarito/mao.png        the little hand of the questions, cut from the bed question in the first house
  referencia/gabarito/feira.sta      the square of the fair: the tools and tests that record any other scene of the original enter it from here
Everything else is read from the ROM as data. This file holds only buttons, positions and frame counts; the same ROM always gives the same captures.
Usage (from the jogo folder):  python ferramentas/make_captures.py [--force] [--out FOLDER]     (what is already there is kept, unless --force)"""
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from original import RAIZ
from passeio import Passeio

GAB = (Path(sys.argv[sys.argv.index("--out") + 1]).resolve() if "--out" in sys.argv else RAIZ.parent) / "referencia/gabarito"

ROUTE = "ULLULLUUUURRU"          # from the village to the fair on the world map, one step of 8 pixels each


class Game(Passeio):
    def pos(self, i=None):
        """Where an object is; with no number, the one the player controls (7E0197)."""
        k = self.u8(0x197) if i is None else 2 * i
        return self.u16(0x1800 + k) / 16, self.u16(0x1880 + k) / 16


def main():
    if not (RAIZ / "dados_privados/rom.sfc").exists(): sys.exit("missing: jogo/dados_privados/rom.sfc (your ROM)")
    state, hand, fair = GAB / "fim_nome.sta", GAB / "mao.png", GAB / "feira.sta"; GAB.mkdir(parents=True, exist_ok=True)
    if state.exists() and hand.exists() and fair.exists() and "--force" not in sys.argv: print("already there (use --force to make them again)"); return
    t0 = time.time(); o = Game(lider=None); image = lambda: np.asarray(o.foto().convert("RGB").crop((0, 0, 256, 224))).astype(int)
    # from power-on: new game, the first name kept as it is
    o.roda(595)
    for b, n in (("START", 300), ("A", 90), ("A", 30), ("DOWN", 12), ("A", 12)): o.roda(2, b); o.roda(n)
    o.roda(2, "START"); o.roda(2); state.write_bytes(o.estado()); print("fim_nome.sta", flush=True)
    # the intro, the bedroom and the ground floor, up to the third hero's name
    for q in range(20000):
        if o.u16(0x100) == 271: break
        o.roda(1)
    else: sys.exit("the bedroom did not come up: is this the USA ROM?")
    for q in range(1900): o.roda(1, *(["A"] if q % 60 < 3 else []))
    o.roda(60); o.vai(320, 143); o.vai(320, 190); o.vai(376, 230); o.roda(80); o.roda(60, "DOWN"); o.roda(100)
    o.aperta("A", 150); o.roda(3, "A"); o.roda(220); o.roda(3, "START"); o.roda(100)
    for _ in range(5): o.roda(120); o.aperta("A", 20)
    o.roda(400); free = o.estado()
    # out of the house, over the world map and into the fair
    o.vai(176, 180); o.vai(176, 206)
    for q in range(900):
        if o.u16(0x100) == 0x1F0: break
        o.roda(1, *(["DOWN"] if q < 60 else []))
    o.roda(267); start = o.estado(); o.restaura(start)
    for d in ROUTE: o.roda(8, {"U": "UP", "D": "DOWN", "L": "LEFT", "R": "RIGHT"}[d])
    o.roda(10); o.roda(3, "A")
    for q in range(1200):
        if o.u16(0x100) == 5: break
        o.roda(1)
    else: sys.exit("the fair did not come up: please open an issue with the file made by report.cmd")
    o.roda(301); fair.write_bytes(o.estado()); print("feira.sta", flush=True); o.restaura(free)
    # the bed: the hand is what changes on the screen when the choice goes from one line to the other
    o.vai(200, 112); o.vai(190, 90); o.vai(150, 60); o.roda(80)
    for p in ((320, 230), (320, 143), (400, 143)): o.vai(*p)
    o.roda(10, "RIGHT"); o.roda(3, "A"); o.roda(122); a = image(); o.roda(3, "DOWN"); o.roda(6); b = image(); m = np.zeros((16, 16), np.uint8)
    for r in range(12):
        for c in range(16):
            if (a[157 + r, 16 + c] != b[157 + r, 16 + c]).any(): m[r, c] = max(1, a[157 + r, 16 + c].max())
    if not 60 < (m > 0).sum() < 160: sys.exit("the hand of the bed question was not found on the screen: please open an issue with the file made by report.cmd")
    Image.fromarray(m).save(hand); print(f"mao.png\ndone in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()

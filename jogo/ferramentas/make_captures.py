"""Makes, by itself, every capture of the original that step 3 of HOW_TO_USE.md asks for.
It powers on your own ROM (jogo/dados_privados) in the snes9x core, with no window, presses the buttons of a fixed route
through the prologue and saves the states, photos and recordings where the converters look for them:
  referencia/gabarito/*.sta, referencia/gabarito/mao.png, referencia/gabarito/menu/ (and menu/desc/),
  jogo/out/snes_bt/, jogo/out/snes_tun/e12720.sta, jogo/out/ef30/*.pkl,
  jogo/dados_privados/som/abertura_gaivotas.wav and jogo/ferramentas/batalha_glifos.npy.
Nothing taken from the ROM is written in this file: only buttons, positions, frame counts and memory addresses.
The emulator is deterministic, so the same ROM always gives the same captures with the same core versions (HOW_TO_USE.md, step 1).

Usage (from the jogo folder):  python ferramentas/make_captures.py [--out FOLDER] [--from STAGE] [--to STAGE] [--list] [--force] [--help]
  --out    root folder to write to (default: the folder that holds jogo/). The work states are cached in jogo/out/capturas/.
  --from   start at this stage, using the cached states of the stages before it.
  --to     stop after this stage.
  --list   print the stages and exit.
  --force  write over the captures that are already there (by default they are kept).
  --help   print this text and exit.
It takes a few minutes (about 4 on a fast PC)."""
import ctypes as C
import os
import pickle
import sys
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from original import RAIZ
from passeio import Passeio
from ppu import Quadro
from mundo_rom import Mundo
from gravar_efeitos import LIVRE
from partitura import ARGS

ROOT = RAIZ.parent
if "--out" in sys.argv:
    _i = sys.argv.index("--out") + 1
    if _i >= len(sys.argv) or sys.argv[_i].startswith("--"):
        sys.exit("--out needs a folder, such as: python ferramentas/make_captures.py --out C:/captures")
    ROOT = Path(sys.argv[_i]).resolve()
GAB = ROOT / "referencia/gabarito"
OUT = ROOT / "jogo/out"
WORK = OUT / "capturas"
o = None                     # the one emulator of this process (two in the same process share the core and break)


class Game(Passeio):
    def pos(self, i=None):
        """Position of an object; with no leader set, of the one the player controls (7E0197)."""
        if i is None and self.lider is None: k = self.u8(0x197)
        else: k = 2 * (self.lider if i is None else i)
        return self.u16(0x1800 + k) / 16, self.u16(0x1880 + k) / 16


# ------------------------------------------------------------------ small helpers
def w8(a, v): C.c_uint8.from_address(o.ram + a).value = v & 255
def w16(a, v): C.c_uint16.from_address(o.ram + a).value = v & 0xFFFF
def scene(): return o.u16(0x100)
def flag0(): return o.u8(0x10000)
def in_battle(): return o.pos() == (0.0, 0.0)     # in a battle the walking objects go to (0, 0)
def photo(): return o.foto().convert("RGB").crop((0, 0, 256, 224))
def image(): return np.asarray(photo()).astype(int)


def mash(n, every=12, start=0):
    """Presses A on one frame out of `every`, for n frames."""
    for k in range(n): o.roda(1, "A") if (k + start) % every == 0 else o.roda(1)


def script(*cmd):
    """Runs one script command of the game right now (it is written in a free spot of the script memory)."""
    for k, x in enumerate(cmd + (0,)): w8(0x12001 + LIVRE + k, x)
    w8(0x1180, LIVRE & 255); w8(0x1181, LIVRE >> 8)


FORCE = "--force" in sys.argv
kept = []


def put(path, data):
    """Writes one output. A capture that is already there is kept (so the ones you have are never lost) unless --force."""
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not FORCE and WORK not in path.parents: kept.append(path); return
    path.write_bytes(data) if isinstance(data, bytes) else data.save(path)


def keep(name): put(GAB / f"{name}.sta", o.estado())
def menu_keep(name): put(GAB / "menu" / f"{name}.sta", o.estado())


def heal():
    """Full HP for the three fighters (the A-every-12-frames fights are close in the cathedral)."""
    for h in (0, 2, 4):
        b = 0x2600 + 0x50 * h; w8(b + 3, o.u8(b + 5)); w8(b + 4, o.u8(b + 6))


# ------------------------------------------------------------------ route steps (the same rules used to make the reference captures)
def fight(saved=None, alive=False):
    """A on 2 frames out of 12 until the battle ends. `saved` gets the state at the start of each battle.
    alive: a hero below half HP gets it back (only for the boss, that A-every-12-frames cannot beat)."""
    if saved is not None: saved.append(o.estado())
    i = 0
    while in_battle() and i < 20000:
        if alive:
            for k in range(3):
                a = 0x5E30 + 0x80 * k; top = o.u16(a + 2)
                if 0 < o.u16(a) < top // 2: w16(a, top)
        o.roda(1, "A") if i % 12 < 2 else o.roda(1); i += 1


def walk(points, saved=None, stop_at_battle=False, alive=False):
    """Walks to each point and wins the battles on the way; stops when the scene changes.
    Points: (x, y), 'o:DIR' (turn), 'h:DIR:N' (hold N frames), 'b:BUTTON' (press, then wait 60), 'w:N' (wait)."""
    c0 = scene()
    for p in points:
        if isinstance(p, str):
            k, v = p.split(":", 1)
            if k == "o": o.roda(2, v)
            elif k == "h": d, n = v.split(":"); o.roda(int(n), *d.split("+"))
            elif k == "b": o.roda(3, v); o.roda(60)
            else: o.roda(int(v))
            if in_battle():
                if stop_at_battle: saved.append(o.estado()); return
                fight(saved, alive)
            continue
        x, y = p
        for _ in range(40):
            ok = o.vai(x, y, m=600)
            if in_battle():
                if stop_at_battle: saved.append(o.estado()); return
                fight(saved, alive); continue
            if ok or scene() != c0: break
            for k in range(120):
                o.roda(1, "A") if k % 12 < 2 else o.roda(1)
                if in_battle():
                    if stop_at_battle: saved.append(o.estado()); return
                    fight(saved, alive); break
        if scene() != c0: break
    o.roda(60)


def hold(spec):
    """'KEY:N,...': holds the keys N frames (A: one press every 12 frames, -: nothing); 'V:x;y' walks there."""
    for part in spec.split(","):
        key, n = part.split(":"); key = key.split("+")
        if key == ["V"]:
            x, y = map(int, n.split(";")); o.vai(x, y, m=300); continue
        for k in range(int(n)):
            if key == ["A"]: o.roda(1, "A") if k % 12 == 0 else o.roda(1)
            elif key == ["-"]: o.roda(1)
            else: o.roda(1, *key)


def route(points):
    """Walks to each point; when stuck (a talk or a battle), presses A for a while and tries again."""
    c0 = scene()
    for x, y in points:
        for _ in range(12):
            if scene() != c0: break
            if o.vai(x, y, m=900): break
            mash(240)
        if scene() != c0: break
    o.roda(120)


def world_go(target, world=1):
    """On a world map, walks to the entrance of a scene and goes in."""
    m = Mundo(world); xy = lambda: (o.u16(0x283), o.u16(0x285))
    D = {(0, -1): "UP", (0, 1): "DOWN", (-1, 0): "LEFT", (1, 0): "RIGHT"}
    c0 = (xy()[0] // 8, xy()[1] // 8); reach = m.alcance(c0)
    doors = [(s[0] & 127, s[1] & 63) for s in m.saidas if s[0] & 128 and (s[3] | (s[4] & 1) << 8) == target]
    pts = [q for q in reach if (q[0] * 8 >> 4, q[1] * 8 >> 4) in doors and m.entrada(*q)]
    for d in min((m.caminho(c0, q) for q in pts), key=len):
        o.roda(8, D[d])
    o.roda(10); o.roda(3, "A"); q0 = o.q
    while scene() in (0x1F0, 0x1F1) and o.q - q0 < 600: o.roda(1)
    o.roda(120)


def steps(*specs):
    """'v:x;y' walk, 'r:x;y' walk (8 tries), 'o:DIR' turn, 'a:N' A every 12 frames, 'b:BUTTON;N' press and wait,
    'h:BUTTON;N' hold, 'B:N' A every 12 frames until the battle ends, 'K:N' the same until the screen goes black, 'w:N' wait."""
    for p in specs:
        k, v = p.split(":")
        if k in "vr":
            x, y = map(int, v.split(";"))
            for _ in range(1 if k == "v" else 8):
                if o.vai(x, y, m=900): break
                o.roda(40)
        elif k == "o": o.roda(2, v)
        elif k == "a": mash(int(v))
        elif k == "b": b, n = v.split(";"); o.roda(3, b); o.roda(int(n))
        elif k == "h": b, n = v.split(";"); o.roda(int(n), b)
        elif k == "B":
            seen = 0
            for i in range(int(v)):
                o.roda(1, "A") if i % 12 == 0 else o.roda(1)
                x = in_battle(); seen |= x
                if seen and not x: break
        elif k == "K":
            for i in range(int(v)):
                o.roda(1, "A") if i % 12 == 0 else o.roda(1)
                if i > 30 and not np.asarray(o.foto().convert("L"))[:224, :256].any(): break
        elif k == "f": pass
        else: o.roda(int(v))


def tech(state, slot, index, down=1, ready=(), pre=0, keep_hp=False, length=330, wait=400, pokes=(), photos=()):
    """In a battle state: only `slot` (and `ready`) get their turn; opens Tech, picks the technique `index` and records,
    from the press that uses it, every sprite of every frame (for efeitos_tec.py). Returns (frames, {frame: photo})."""
    o.restaura(state); o.roda(1)
    for i in range(3):
        h = o.u8(0x2980 + i)
        if h < 7: w8(0x2830 + h, 2)
        w8(0x5E34 + 0x80 * i, 40); w8(0x5E35 + 0x80 * i, 0)
    for a, v in pokes: w8(a, v)
    rec, frames, shots, q = [False], [], {}, [0]

    def run(n, *b, hold_turns=True):
        for _ in range(n):
            if hold_turns:
                for k in range(8):
                    if k != slot and k not in ready: w8(0xAFAB + k, 250)
            o.roda(1, *b); q[0] += 1
            if q[0] in photos: shots[q[0]] = photo()
            if rec[0]:
                qq = Quadro(o.estado()); sp = []
                for i, x, y, w, h, px, pr in qq.objetos():
                    x0, y0, hf, vf, name, prr, pal, big = qq.oam[i]
                    sp.append((i, x, y, w, h, pal, name, pr, hf, vf, (px & 255).astype(np.uint8)))
                frames.append((q[0], o.u8(0x1E01), sp, qq.rgb[128:].copy(), [o.u16(0x5FB0 + 0x80 * k) for k in range(4)], qq.reg[0x31], qq.brilho_reg))

    def full_hp():
        for k in range(3): w8(0x5E30 + 0x80 * k, 60); w8(0x5E31 + 0x80 * k, 0)
    if keep_hp: full_hp()
    for _ in range(pre):                     # only the heroes wait: the enemies use the turn that was already queued
        for k in range(3): w8(0xAFAB + k, 250)
        if keep_hp: full_hp()
        run(1, hold_turns=False)
    w8(0xAFAB + slot, 1)
    for k in ready: w8(0xAFAB + k, 2)
    for _ in range(wait):
        run(1)
        if o.u8(0x1E01) == 66: break
    run(12)
    for _ in range(down): run(3, "DOWN"); run(12)
    run(3, "A"); run(25)
    for _ in range(index): run(3, "DOWN"); run(12)
    run(3, "A"); run(25); rec[0] = True; frames.append(("base", q[0])); run(3, "A"); run(length)
    return frames, shots


def score(frames):
    """0 when an enemy hit sounds after the press (the technique came late), else how many frames have effect sprites."""
    b = frames[0][1]; Q = frames[1:]
    if not Q: return -1
    pals = {s[5] for s in Q[0][2]}; names = {s[6] for s in Q[0][2]}
    if any(som in (71, 103, 76) for q, som, *_ in Q if q - b > 0): return 0
    return sum(any(s[5] not in pals and s[6] not in names and not (s[3] == 8 and s[6] >= 0x180) for s in sp) for q, som, sp, *_ in Q)


def best(tries):
    """Runs each try (state, slot, index, options) and keeps the best scored recording: the SNES does not always let the technique go first."""
    top = None
    for st, slot, index, kw in tries:
        f = tech(st, slot, index, **kw)
        k = score(f[0])
        if top is None or k > top[0]: top = (k, f)
    return top[1]


def cut(frames, end):
    """Keeps the frames up to `end` frames after the press (the end of the technique)."""
    b = frames[0][1]
    return [frames[0]] + [f for f in frames[1:] if f[0] - b <= end]


def muted_rom(song, voices):
    """A copy of the ROM where the fair plays `song` with only `voices` making sound (as gravar_original.py does)."""
    r = bytearray((RAIZ / "dados_privados/rom.sfc").read_bytes()); n = song
    r[0x70D18 + 18:0x70D18 + 21] = r[0x70D18 + 3 * n:0x70D1B + 3 * n]
    r[0x70E11 + 32 * 6:0x70E11 + 32 * 7] = r[0x70E11 + 32 * n:0x70E31 + 32 * n]
    r[0x71871 + 36 * 6:0x71871 + 36 * 7] = r[0x71871 + 36 * n:0x71871 + 36 * n + 36]
    p = r[0x70D18 + 3 * n] | r[0x70D19 + 3 * n] << 8 | (r[0x70D1A + 3 * n] - 0xC0) << 16
    base = (r[p + 2] | r[p + 3] << 8) - 36
    for v in set(range(8)) - set(voices):
        ini, end = (p + 2 + (r[a] | r[a + 1] << 8) - base for a in (p + 6 + 2 * v, p + 8 + 2 * v if v < 7 else p + 4))
        while ini < end:                   # silences the voice: its volumes go to 0, the timing stays
            if r[ini] == 0xC4: r[ini + 1] = 0
            if r[ini] == 0xC5: r[ini + 2] = 0
            ini += 1 + ((2 if r[ini] == 0xE8 and r[ini + 1] == 2 else ARGS.get(r[ini], 0)) if r[ini] >= 0xC4 else 0)
    return bytes(r)


# ------------------------------------------------------------------ the stages
STAGES = []
def stage(fn): STAGES.append(fn); return fn
def own_leader(fn): fn.leader = None; return fn      # stages that follow the object the player controls
def load(name, extra=0): o.restaura((WORK / f"{name}.sta").read_bytes()); o.roda(extra) if extra else None
def save(name): put(WORK / f"{name}.sta", o.estado())


def start_game():
    """From power-on: new game, the first name confirmed with the default."""
    o.roda(595)
    for b, n in (("START", 300), ("A", 90), ("A", 30), ("DOWN", 12), ("A", 12)): o.roda(2, b); o.roda(n)
    o.roda(2, "START"); o.roda(2)


@stage
@own_leader
def opening():
    """Power-on to the first name (fim_nome), then to the bedroom."""
    start_game(); keep("fim_nome"); save("fim_nome")
    while scene() != 271: o.roda(1)
    for q in range(1900): o.roda(1, *(["A"] if q % 60 < 3 else []))
    o.roda(60); save("bedroom")


@stage
@own_leader
def house():
    """The bedroom to the third hero's name screen, then free in the house."""
    load("bedroom")
    o.vai(320, 143); o.vai(320, 190); o.vai(376, 230); o.roda(80); o.roda(60, "DOWN"); o.roda(100)
    o.aperta("A", 150); o.roda(3, "A"); o.roda(120); o.roda(100); keep("nome_hero3")
    o.roda(3, "START"); o.roda(100)
    for _ in range(5): o.roda(120); o.aperta("A", 20)
    o.roda(400); save("house_free")


@stage
@own_leader
def hand():
    """The bed question: the hand of the choices (mao.png)."""
    load("house_free")
    o.vai(200, 112); o.vai(190, 90); o.vai(150, 60); o.roda(80)
    for p in ((320, 230), (320, 143), (400, 143)): o.vai(*p)
    o.roda(10, "RIGHT"); o.roda(3, "A"); o.roda(120)
    o.roda(2); a = image(); o.roda(3, "DOWN"); o.roda(6); b = image()
    m = np.zeros((16, 16), np.uint8)
    for r in range(12):
        for c in range(16):
            if (a[157 + r, 16 + c] != b[157 + r, 16 + c]).any(): m[r, c] = max(1, a[157 + r, 16 + c].max())
    put(GAB / "mao.png", Image.fromarray(m))


@stage
@own_leader
def world_map():
    """Out of the house: the world map (mapa_entrada, mapa1000) and the quadrado of the fair (feira)."""
    load("house_free", 2)
    o.vai(176, 180); o.vai(176, 206)
    k = 0
    while scene() != 0x1F0 and k < 900: o.roda(1, *(["DOWN"] if k < 60 else [])); k += 1
    o.roda(267); keep("mapa_entrada"); e = o.estado()
    o.roda(16, "DOWN"); o.roda(60); keep("mapa1000"); o.restaura(e)
    m = Mundo(0); xy = lambda: (o.u16(0x283), o.u16(0x285))
    D = {(0, -1): "UP", (0, 1): "DOWN", (-1, 0): "LEFT", (1, 0): "RIGHT"}
    goal = min(((x, y) for x in range(44, 62) for y in range(20, 36) if m.entrada(x, y)), key=lambda q: abs(q[0] - 52) + abs(q[1] - 28))
    for d in m.caminho((xy()[0] // 8, xy()[1] // 8), goal): o.roda(8, D[d])
    o.roda(10); o.roda(3, "A")
    while scene() != 5: o.roda(1)
    o.roda(301); keep("feira"); save("fair")


@stage
@own_leader
def fair():
    """From the fair, with a script command: the shop (menu/loja0, menu/loja) and the swordsman's name screen."""
    load("fair"); o.roda(30); script(0xEA, 0); o.roda(240); base = o.estado()      # music off, as in gravar_efeitos.py
    o.restaura(base); o.roda(2); script(0xC8, 0x8C); o.roda(60); menu_keep("loja0"); o.roda(3, "A"); o.roda(40); menu_keep("loja")
    o.restaura(base); o.roda(2); script(0xC8, 0xC4); o.roda(45); keep("nome_hero5")


@stage
@own_leader
def second_hero():
    """The fair to the second hero's name screen (nome_hero2)."""
    load("fair", 2)
    script(0xE0, 439 & 255, 439 >> 8, 24, 20)            # to the quadrado where she is
    while scene() != 439: o.roda(1)
    o.roda(121)
    L = lambda: (o.u16(0x1800 + o.u8(0x197)) / 256, o.u16(0x1880 + o.u8(0x197)) / 256)
    obj = lambda X: (o.u16(0x1800 + X) / 256, o.u16(0x1880 + X) / 256)

    def go(a, b, m=400):
        for _ in range(m):
            x, y = L(); bt = []
            if a - x > .3: bt.append("RIGHT")
            elif x - a > .3: bt.append("LEFT")
            if b - y > .3: bt.append("DOWN")
            elif y - b > .3: bt.append("UP")
            if not bt: return True
            o.roda(1, *bt)
    o.roda(200, "UP"); mash(1200, 10)
    px, py = obj(30)
    for _ in range(3):                                   # the pendant
        go(px, py + 1.0); o.roda(6, "UP"); o.roda(2); o.roda(1, "A"); mash(400, 10)
        if o.u8(0x10054) & 0x20: break
        py += 0.3
    for _ in range(4):
        mx, my = obj(6); go(mx, my + 1); o.roda(4, "UP"); o.roda(1, "A")
        for k in range(900): o.roda(1, "A") if k % 10 == 0 and k < 200 else o.roda(1)
        if flag0() >= 8: break
    keep("nome_hero2"); save("second_name")


@stage
@own_leader
def maquina1():
    """The second name to the time gate: e12720 (the tunnel) and the start of the first battle."""
    load("second_name", 1)
    o.roda(2, "START"); o.roda(30); mash(900, 10)
    w16(0x1802, 392 * 16); w16(0x1882, 28 * 16); o.roda(1); o.roda(40, "UP"); o.roda(60)
    q = 0
    while flag0() != 10 and q < 6000: o.roda(1, "A") if q % 10 == 0 else o.roda(1); q += 1
    o.roda(202)
    for k in range(1500):                                # at the stand of the third hero
        o.roda(1, "A") if k % 10 == 0 else o.roda(1)
        if o.mem(0x210) == 1: break
    lx, ly = o.pos(13); o.vai(lx, ly + 18); o.roda(6, "UP"); o.roda(2, "A"); mash(3000, 10)
    o.vai(72, 120); o.roda(60, "UP"); mash(2500, 10); o.roda(2); save("maquina1")
    got, q = {}, [0]

    def run(n, *b):                                      # counts only these frames, not the walking ones
        for _ in range(n):
            o.roda(1, *b); q[0] += 1
            if q[0] in (12461, 12700): got[q[0]] = o.estado()
    talk = lambda n: [run(1, "A") if k % 10 == 0 else run(1) for k in range(n)]
    for p in ((184, 112), (184, 150), (120, 150), (120, 175)): o.vai(*p)
    run(6, "DOWN"); run(2, "A"); talk(1500)
    for _ in range(6):
        if scene() != 8: break
        talk(1500)
    for p in ((o.pos()[0], 150), (72, 150), (72, 120)): o.vai(*p)
    run(60, "UP"); talk(2300)
    put(OUT / "snes_tun/e12720.sta", got[12700]); put(WORK / "battle0.sta", got[12461])


@stage
def first_battle():
    """The first battle: photos (snes_bt/), the letters of the battle (batalha_glifos.npy) and the state after it."""
    o.restaura((WORK / "battle0.sta").read_bytes()); o.lider = 3
    for q in range(3801):
        o.roda(1, "A") if q % 12 == 0 else o.roda(1)
        if q in (2350, 2420, 2500, 3800): put(OUT / f"snes_bt/{q:05d}.png", photo())
        if q == 2500:
            g = ROOT / "jogo/ferramentas/batalha_glifos.npy"
            if FORCE or not g.exists(): g.parent.mkdir(parents=True, exist_ok=True); np.save(g, np.asarray(Quadro(o.estado()).tiles(0x5000, 2))[0x1A0:0x200])
            else: kept.append(g)
        if q == 3500: save("after_battle")


@stage
def canyon():
    """After the first battle to the world map of the second era (mapa600_entrada)."""
    load("after_battle"); o.lider = 3
    for q in range(900): o.roda(1, "A") if q % 12 == 0 else o.roda(1)
    o.lider = 2; o.roda(30); o.vai(60, 140); o.vai(8, 140)
    for _ in range(300):
        o.roda(1, "LEFT")
        if scene() == 112: break
    o.roda(120); o.lider = 1
    route(R112); o.roda(200); keep("mapa600_entrada"); save("map600")


@stage
def castle():
    """Forest, castle, the queen's room and back to the hall, where the third hero explains (scene 108)."""
    load("map600")
    world_go(119); route(R119); world_go(120); mash(3000); save("castle")
    hold("V:504;445,V:616;445,V:612;400,V:604;300,V:592;165,V:592;140,UP+RIGHT:40,-:60,RIGHT:150,-:60,RIGHT:150,-:60,RIGHT:150,-:120,A:300")
    hold("V:860;780,V:860;913,DOWN:3,A:600,V:860;940,V:830;948,V:676;948,V:676;916,UP:30,A:300,V:676;880,V:676;800,V:650;727,UP:60,A:6000")
    hold("V:676;760,V:676;800,V:678;860,DOWN:60,-:20,DOWN:60,V:676;916,V:676;948,V:830;948,V:860;940,V:860;913,V:860;780,V:872;740,"
         "UP+RIGHT:30,-:90,LEFT:120,-:60,LEFT:120,-:60,LEFT:120,-:120,A:4000")
    hold("V:592;165,V:604;300,V:612;400,V:616;445,V:560;445,A:3000")
    mash(4000); save("s108")


@stage
def cathedral():
    """Out of the castle, the forest from top to bottom and the cathedral (129)."""
    load("s108")
    hold("V:604;300,V:612;400,V:616;445,V:504;445,DOWN:330,V:504;870,V:488;870,DOWN:60,-:250,DOWN:40,-:10")
    world_go(119); route(R119S + [(312, 760)]); world_go(129); save("s129")


@stage
def cathedral_battle():
    """The fight in the cathedral (photos of its message for batalha.py), the swordsman joins, the hidden door (130)."""
    load("s129")
    steps("w:211", "v:128;200", "o:UP", "w:700"); o.roda(2)
    o.roda(2, "X"); o.roda(40); menu_keep("pop2"); o.roda(2, "A"); o.roda(40); menu_keep("st2")
    load("s129"); o.q = 0; shot = {}
    roda0 = o.roda

    def roda(n=1, *b):
        for _ in range(n):
            roda0(1, *b)
            if o.q in MSG_FRAMES: shot[o.q] = photo()
    o.roda = roda
    try:
        steps("w:211", "v:128;200", "o:UP", "B:12000")
    finally:
        o.roda = roda0
    for q, names in MSG_FRAMES.items():
        for name in names: put(OUT / f"snes_bt/{name}", shot[q])
    steps("K:6000", "w:100", "b:START;60", "a:900", "v:46;151", "o:UP", "b:A;600")
    steps("r:60;180", "r:200;180", "r:200;130")
    hold("V:206;136,UP:80,-:150")
    route([(857, 698), (712, 698), (700, 698)]); save("s130b")


@stage
def upstairs():
    """The cathedral's upper hall (131): the menu screens."""
    load("s130b"); heal()
    walk([(864, 700), (864, 572), (732, 572), (732, 564), (716, 564), (716, 556), (636, 556), (640, 556), (640, 90), (640, 50)])
    save("s131")
    steps("r:376;719", "r:376;559", "r:520;559", "r:520;607", "o:UP", "b:A;300", "r:520;559", "r:376;559", "r:352;559",
          "r:352;440", "r:344;407", "o:UP", "h:UP;120")
    save("menu"); menus()


def menus():
    """Every menu screen from the state 'menu' (the party of three in the upper hall)."""
    R = [("RIGHT", 20, None)]
    first = [[("X", 40, "pop"), ("A", 40, "st_c"), ("DOWN", 20, "st_l"), ("DOWN", 20, "st_f")],
             [("X", 40, None), ("A", 40, None), ("A", 40, "eq_c"), ("A", 40, "eq_lista"), ("B", 30, "eq_volta"), ("DOWN", 20, "eq_c_elmo"), ("A", 40, "eq_lista_elmo")],
             [("X", 40, None), ("RIGHT", 20, "pop_it"), ("A", 40, "it"), ("A", 40, "it_m"), ("A", 40, "it_uso")],
             [("X", 40, None)] + R + [("RIGHT", 20, "pop_tec"), ("A", 40, "tec"), ("A", 40, "tec_c"), ("DOWN", 20, "tec_l"), ("DOWN", 20, "tec_f")],
             [("X", 40, None)] + R * 2 + [("RIGHT", 20, "pop_conf"), ("A", 40, "conf")],
             [("X", 40, None)] + R * 3 + [("RIGHT", 20, "pop_troca"), ("A", 40, "troca"), ("A", 40, "troca_a")],
             [("X", 40, None)] + R * 4 + [("RIGHT", 20, "pop_save"), ("A", 40, "save")]]
    for seq in first:
        load("menu", 2)
        for b, n, name in seq:
            o.roda(2, b); o.roda(n)
            if name: menu_keep(name)
    # a bigger inventory (equipment, using an item, a long list): item numbers and counts
    INV = [(0xD6, 1), (0xC6, 1), (0xC7, 2), (0x02, 1), (0x03, 1), (0x7D, 1), (0x5D, 1), (0x97, 1), (0xBD, 5), (0xC0, 2), (0xBE, 1), (0xC8, 1), (0xCD, 1), (0xCF, 1)]
    more = {"eq": [("X", 40, None), ("A", 40, None), ("A", 40, "q_eq"), ("A", 40, "q_lista"), ("DOWN", 20, "q_lista2"), ("A", 40, "q_pos"), ("DOWN", 20, "q_elmo"),
                   ("A", 40, "q_elmo_l"), ("A", 40, "q_elmo_pos"), ("B", 30, "q_volta")],
            "it": [("X", 40, None), ("RIGHT", 20, None), ("A", 40, "i_lista")] + [("DOWN", 12, "i_d%d" % k) for k in range(1, 12)] + [("UP", 12, None)] * 3
                  + [("A", 40, "i_a"), ("A", 40, "i_aa"), ("A", 40, "i_aaa"), ("B", 30, "i_b"), ("B", 30, "i_bb")],
            "eq2": [("X", 40, None), ("A", 40, None), ("A", 40, None), ("DOWN", 20, None), ("DOWN", 20, "q_armad"), ("DOWN", 20, "q_acess"), ("A", 40, "q_acess_l")],
            "org": [("X", 40, None), ("RIGHT", 20, None), ("A", 40, None), ("UP", 20, "o_cima"), ("RIGHT", 20, "o_dir"), ("A", 40, "o_a"), ("A", 40, "o_aa"), ("B", 30, "o_b")]}
    for seq in more.values():
        load("menu", 2)
        for i in range(256): w8(0x2400 + i, 0); w8(0x2500 + i, 0)
        for i, (it, n) in enumerate(INV): w8(0x2400 + i, it); w8(0x2500 + i, n)
        w8(0x2600 + 3, 20)                                    # the first hero with low HP, so that a healing item works
        for b, n, name in seq:
            o.roda(2, b); o.roda(n)
            if name: menu_keep(name)
    # one description per item and per technique (menu/desc/)
    def empty():
        load("menu", 2)
        for i in range(256): w8(0x2400 + i, 0); w8(0x2500 + i, 0)
    for it in list(range(0x95, 0xBC)) + list(range(0xBD, 0xD5)):
        empty(); w8(0x2400, it); w8(0x2500, 1)
        for b, n in (("X", 40), ("RIGHT", 20), ("A", 40)): o.roda(2, b); o.roda(n)
        put(GAB / f"menu/desc/i{it:02x}.sta", o.estado())
    for h in (0, 1, 2, 4):                                     # the second hero takes the third's place when h = 1
        for t in range(3):
            empty()
            if h == 1: w8(0x2981, 1)
            w8(0x2830 + h, 3); w8(0x2837 + h, 0xE0)
            slot = {0: 0, 1: 1, 2: 1, 4: 2}[h]
            for b, n in [("X", 40), ("RIGHT", 20), ("RIGHT", 20), ("A", 40)] + [("DOWN", 20)] * slot + [("A", 40)] + [("DOWN", 20)] * t:
                o.roda(2, b); o.roda(n)
            put(GAB / f"menu/desc/t{h}{t}.sta", o.estado())
    load("menu", 2)                                            # the technique screen with heroes 1, 2 and 3
    for i, h in enumerate([0, 1, 2]): w8(0x2980 + i, h)
    for b, n in [("X", 40), ("RIGHT", 20), ("RIGHT", 20), ("A", 40)]: o.roda(2, b); o.roda(n)
    menu_keep("tec_m")


@stage
def techniques_1():
    """The first fight of scene 132, with three techniques each known before it (efeitos_tec.py: a10, a20, a21)."""
    load("s131"); heal()
    walk(R131); save("s132")
    load("s132")
    for h in range(7): w8(0x2830 + h, 3)
    heal(); saved = []
    walk([(128, 623), (128, 600), (128, 560)], saved, stop_at_battle=True)
    st = saved[0]
    for name, slot, index in (("a10", 1, 0), ("a20", 2, 0), ("a21", 2, 1)):
        put(OUT / f"ef30/{name}.pkl", pickle.dumps(tech(st, slot, index)[0]))


@stage
def chefe1():
    """Scene 132 to the boss (198) and back to the castle: the second hero comes back."""
    load("s132"); heal()
    walk([(128, 623), (128, 600), (128, 560)]); save("s198")
    load("s198"); heal()
    walk([(128, 260), (128, 220), (128, 200)], alive=True)
    if scene() != 198 or not flag0(): sys.exit("the boss fight was lost")
    save("s198c")
    A = lambda n: ["b:A"] * n
    walk(["w:300", (128, 300), (128, 390), (128, 470), (128, 500), "w:200"])
    walk(A(60))
    walk([(520, 472), "o:UP"] + A(10))
    walk([(600, 479), (600, 151), (608, 151), (608, 143), (616, 143), (616, 120)])
    walk([(152, 640), (152, 100), "h:UP:60"])
    walk([(888, 790), (860, 790), (860, 913), "o:DOWN", "b:A", (860, 940), (830, 948), (676, 948), (676, 916), "h:UP:30", "h:A:300",
          (676, 880), (676, 800), (650, 727), "h:UP:60"] + A(40))
    save("s122m")


@stage
def way_back():
    """Out of the castle and back through the forest to the canyon (112)."""
    load("s122m"); A = ["b:A"] * 25
    walk([(656, 687), (656, 727), (680, 727), (680, 911), "o:RIGHT", (688, 935), (696, 935), (696, 943), (864, 943), (864, 839), "o:RIGHT",
          (872, 815), (880, 815), "h:UP:60", "h:LEFT:20", "h:UP:20", "w:100"])
    walk(["h:LEFT:40", "w:90", "h:LEFT:40", "w:90", "h:LEFT:40", "w:120"])
    walk([(592, 159), (592, 300), (604, 300), (612, 390)] + A + [(612, 400), (616, 445), (616, 520), (520, 520), (504, 560), (504, 639),
          (504, 700), (504, 780), (504, 863), "h:DOWN:60", "w:200"])
    world_go(119); route(R119V); world_go(112); save("v112")


@stage
def techniques_2():
    """A fight in the canyon with heroes 1, 2 and 3 (efeitos_tec.py: cyc, aw2, sl, au, aw9; the <Double Technique> title for batalha.py)."""
    def battle(pokes):
        load("v112")
        for a, v in pokes: w8(a, v)
        saved = []; walk(R112V, saved, stop_at_battle=True); return saved[0]
    learned = [(0x2837, 0xC0), (0x2838, 0xC0), (0x2839, 0xC0)]
    a = battle(learned); d = battle(learned + [(0x283E, 0x80)]); put(WORK / "tech_a.sta", a); put(WORK / "tech_d.sta", d)
    waits = (0, 200, 400, 700)
    put(OUT / "ef30/cyc.pkl", pickle.dumps(best([(e, 0, 0, dict(pre=w, keep_hp=True)) for e in (a, d) for w in waits])[0]))
    put(OUT / "ef30/aw2.pkl", pickle.dumps(best([(e, 0, 2, dict(ready=(1,), pre=w, keep_hp=True)) for e in (a, d) for w in waits])[0]))
    lot = dict(keep_hp=True, length=600, wait=600)
    put(OUT / "ef30/sl.pkl", pickle.dumps(cut(tech(a, 0, 1, pre=400, **lot)[0], 200)))
    put(OUT / "ef30/au.pkl", pickle.dumps(cut(tech(a, 2, 0, pre=200, **lot)[0], 314)))
    put(OUT / "ef30/aw9.pkl", pickle.dumps(cut(tech(d, 0, 2, ready=(2,), pre=200, **lot)[0], 435)))      # here the double is the 3rd in the list
    _, shots = tech(a, 1, 1, pre=200, photos=(456,), **lot)
    put(OUT / "snes_bt/tec_dupla.png", shots[456])


@stage
def intro_song():
    """The intro song at sea with the seagulls (dados_privados/som/abertura_gaivotas.wav): song 17, voices 0 to 3, 45 s."""
    import subprocess
    tmp = WORK / "muted.sfc"; put(tmp, muted_rom(17, (0, 1, 2, 3)))
    wav = ROOT / "jogo/dados_privados/som/abertura_gaivotas.wav"; wav.parent.mkdir(parents=True, exist_ok=True)
    if wav.exists() and not FORCE: kept.append(wav); tmp.unlink(); return
    code = f"""import sys, wave; sys.path.insert(0, {str(RAIZ / "ferramentas")!r}); from original import Original
o = Original(rom={str(tmp)!r}); o.roda(5); o.restaura(open({str(GAB / "mapa1000.sta")!r}, "rb").read())
for b, k in (("", 10), ("LEFT", 31), ("UP", 55), ("RIGHT", 16), ("UP", 30), ("", 10), ("A", 3)): o.roda(k, *[b] * bool(b))
while o.u16(0x100) != 5 or o.u8(0x1E01) != 6: o.roda(1)
o.roda(1); o.grava = True; o.roda(int(45 * o.fps))
w = wave.open({str(wav)!r}, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(round(o.taxa)); w.writeframes(bytes(o.audio)); w.close()
"""
    try:
        subprocess.run([sys.executable, "-c", code], check=True)   # another ROM needs its own emulator: a child process
    finally:
        tmp.unlink()


# ------------------------------------------------------------------ route points (the scene's own coordinates, in pixels)
R112 = [(456, 216), (456, 136), (440, 136), (440, 120), (424, 120), (424, 104), (408, 104), (408, 88), (392, 88), (392, 72), (216, 72), (216, 136),
    (200, 136), (200, 168), (184, 168), (184, 184), (152, 184), (152, 216), (136, 216), (136, 376), (296, 376), (296, 440), (328, 440), (328, 520)]
R119 = [(312, 664), (296, 664), (296, 568), (280, 568), (280, 552), (216, 552), (216, 568), (184, 568), (184, 600), (136, 600), (136, 584),
    (120, 584), (120, 568), (136, 568), (136, 488), (152, 488), (152, 472), (184, 472), (184, 456), (200, 456), (200, 440), (216, 440), (216, 424),
    (248, 424), (248, 408), (280, 408), (280, 296), (264, 296), (264, 280), (248, 280), (248, 264), (216, 264), (216, 248), (168, 248), (168, 136),
    (184, 136), (184, 120), (200, 120), (200, 104), (296, 104), (296, 56), (296, 24), (296, 8)]
R119S = [(280, 56), (280, 88), (184, 88), (184, 104), (168, 104), (168, 232), (184, 232), (184, 248), (264, 248), (264, 264), (280, 264), (280, 360),
    (264, 360), (264, 392), (216, 392), (216, 408), (184, 408), (184, 424), (120, 424), (120, 584), (136, 584), (136, 600), (200, 600), (200, 584),
    (216, 584), (216, 568), (232, 568), (232, 552), (312, 552), (312, 744)]
R119V = [(280, 39), (280, 79), (232, 79), (232, 87), (192, 87), (192, 95), (168, 95), (168, 175), (176, 175), (176, 239), (216, 239), (216, 247),
    (256, 247), (256, 255), (280, 255), (280, 343), (272, 343), (272, 351), (264, 351), (264, 383), (216, 383), (216, 407), (192, 407), (192, 415),
    (128, 415), (128, 591), (200, 591), (200, 583), (208, 583), (208, 575), (216, 575), (216, 567), (224, 567), (224, 559), (312, 559), (312, 687),
    (312, 740), (312, 765)]
R112V = [(328, 470), (296, 470), (296, 463), (288, 463), (288, 455), (280, 455), (280, 447), (144, 447), (144, 439), (136, 439), (136, 303),
    (144, 303), (144, 295), (152, 295), (152, 287), (160, 287), (160, 279), (168, 279), (168, 215), (176, 215), (176, 207), (232, 207), (232, 151),
    (240, 151), (240, 143), (248, 143), (248, 135), (256, 135), (256, 127), (280, 127), (280, 119), (288, 119), (288, 111), (296, 111), (296, 103),
    (304, 103), (304, 95), (312, 95), (312, 79), (456, 79), (456, 216), (504, 216), (516, 216)]
R131 = [(376, 719), (376, 559), (536, 559), (536, 679), (600, 679), (600, 647), 'o:UP', 'b:A', (592, 600), (592, 560), (592, 447), (584, 447),
    (584, 423), (552, 423), (552, 319), 'o:UP', 'b:A', (592, 319), (592, 191), (584, 191), (584, 175), (112, 175), (112, 311), (120, 311),
    (120, 423), 'o:UP', 'b:A', (112, 423), (112, 647), (88, 647), (88, 671), (144, 671), (144, 679), (200, 679), (200, 559), (352, 559), (352, 439),
    (344, 439), (344, 431), (272, 431), (272, 335), (272, 327), 'o:UP', 'b:A', (352, 335), (352, 519), (424, 519), (424, 527), (432, 527),
    (432, 535), (536, 535), (536, 679), (600, 679), (600, 647), 'o:UP', 'b:A', (592, 600), (592, 560), (592, 447), (584, 447), (584, 423),
    (592, 423), (592, 191), (584, 191), (584, 175), (352, 175), (352, 87), (352, 60)]
MSG_FRAMES = {1580: ("129_01560.png", "129_tec145.png")}     # the message strip of the fight (batalha.py MSGS 1 and 2)


def main():
    global o
    if "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__); return
    args, i = sys.argv[1:], 0
    while i < len(args):
        if args[i] in ("--out", "--from", "--to"): i += 2
        elif args[i] in ("--list", "--force"): i += 1
        else: sys.exit(f"unknown option: {args[i]} (python ferramentas/make_captures.py --help)")
    if "--list" in sys.argv:
        for s in STAGES: print(f"{s.__name__:18} {s.__doc__.splitlines()[0]}")
        return
    names = [s.__name__ for s in STAGES]
    for k in ("--from", "--to"):
        if k in sys.argv and (sys.argv.index(k) + 1 >= len(sys.argv) or sys.argv[sys.argv.index(k) + 1] not in names):
            sys.exit(f"{k} needs one of the stages: {', '.join(names)}")
    a = names.index(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 0
    b = names.index(sys.argv[sys.argv.index("--to") + 1]) + 1 if "--to" in sys.argv else len(names)
    from rom_confere import confere; confere()     # stops with a clear message if the ROM is missing or the wrong one
    WORK.mkdir(parents=True, exist_ok=True)
    o = Game(lider=1); t00 = time.time()
    for s in STAGES[a:b]:
        t0 = time.time(); o.lider = getattr(s, "leader", 1); o.q = 0
        s()
        print(f"{s.__name__}: ok ({time.time() - t0:.0f} s)", flush=True)
    if kept: print(f"{len(kept)} captures were already there and were kept (use --force to write them again)")
    print(f"done in {(time.time() - t00) / 60:.1f} min. Next: python ferramentas/conferir_entradas.py", flush=True)


if __name__ == "__main__":
    main()

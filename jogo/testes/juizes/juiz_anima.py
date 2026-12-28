"""Animacao do cenario (agua, tochas, luzes) quadro a quadro contra o SNES.  25/12/2026
python juiz_anima.py PASTA rom.bin symbol.txt [cenas]   (precisa de PASTA/historia.bin e PASTA/placar_m.txt, de juiz_cenas.py)
Grava N quadros seguidos nos dois, sem apertar nada, no mesmo ponto de cada cena; por celula de 8 x 8, fora das cobertas por gente:
quantas imagens diferentes ela mostra, e a cada quantos quadros muda.  -> PASTA/anima.txt, anima.png"""
import os, sys, json, re, subprocess, time
from pathlib import Path
J = Path(os.environ.setdefault("CTMD_J", str(Path(sys.argv[2]).resolve().parent.parent) if len(sys.argv) > 2 and sys.argv[2].endswith(".bin") and (Path(sys.argv[2]).resolve().parent.parent / "testes").is_dir() else str(__import__('pathlib').Path(__file__).resolve().parents[2])));      # a pasta da ROM medida: a lista de cenas tem de ser a dela (26/12/2026: vinha sempre da auditoria e acusava cenas que a ROM nao tem)
sys.dont_write_bytecode = True; sys.path.insert(0, str(J / "ferramentas")); N = 128; ESPERA = 150
import numpy as np
def cel(f): a = np.asarray(f.convert("RGB").crop((0, 0, 256, 224)), np.uint8); return a
def resume(F):
    """por celula: imagens diferentes e trocas"""
    F = np.stack(F); g = F.reshape(len(F), 28, 8, 32, 8, 3).transpose(0, 1, 3, 2, 4, 5).reshape(len(F), 896, -1).astype(np.int32); h = (g * (np.arange(g.shape[2]) * 7919 + 13)).sum(2)
    t = (h[1:] != h[:-1]).sum(0); n = np.array([len(np.unique(h[:, i])) for i in range(896)]); return n.reshape(28, 32), t.reshape(28, 32)
if sys.argv[1] == "s":
    import original, passeio
    from rom import SAIDAS, u16
    P = Path(sys.argv[2]); velho = Path.read_bytes
    for n, x, y in json.loads(sys.argv[3]):
        def troca(arq):
            rom = bytearray(velho(arq))
            if arq.suffix == ".sfc":
                for p in range(SAIDAS + u16(SAIDAS + 10), SAIDAS + u16(SAIDAS + 12), 7): rom[p + 3:p + 7] = bytes([n & 255, n >> 8 | 2, x, y])
            return bytes(rom)
        Path.read_bytes = troca; o = passeio.Passeio("feira"); Path.read_bytes = velho
        for _ in range(400):
            if o.u16(0x100) == n and (n != 5 or _ > 10 and max(o.foto().convert('L').resize((16, 14)).getdata()) < 4): break      # a 5 e a cena de partida: so vale quando ela escurece e carrega de novo (no quadro 0 a foto ainda e preta)
            o.roda(1, "DOWN")
        else: sys.exit("nao entrou")
        o.roda(ESPERA); F = []; g = np.zeros((224, 256), bool)
        for k in range(N):
            F.append(cel(o.foto()))
            if k % 32 == 0:
                e = o.estado(); q = []
                for esc in ((), (5,)): o.restaura(e); o.camadas(*esc); o.roda(2); q.append(cel(o.foto()).astype(int))
                g |= np.abs(q[0] - q[1]).sum(2) > 0; o.camadas(); o.restaura(e)
            o.roda(1)
        a, t = resume(F); np.savez_compressed(P / f"an_{n}_s.npz", n=a, t=t, g=g, f=F[0], u=np.stack(F[::8]))
    sys.exit()
if sys.argv[1] == "m":
    P = Path(sys.argv[2]); from pula import *
    import testar as t
    ate_o_quarto(); core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); foto_ = C.create_string_buffer(tam); core.retro_serialize(foto_, C.c_size_t(tam)); hist = (P / "historia.bin").read_bytes()
    for n, x, y in json.loads(sys.argv[3]):
        core.retro_unserialize(foto_, C.c_size_t(tam)); d = simb["destino"]
        for i, b in enumerate(hist): poke8(simb["mem"] + i, b)
        poke16(d, n); poke8(d + 2, 0); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(simb["saindo"], 1); roda(2)
        for _ in range(900):
            if var("cena_atual") == n and not var("saindo", u8): break
            roda(1)
        else: continue
        roda(ESPERA); F = []
        for k in range(N): F.append(cel(t.foto())); roda(1)
        a, tr = resume(F); np.savez_compressed(P / f"an_{n}_m.npz", n=a, t=tr, f=F[0], u=np.stack(F[::8]))
    sys.exit()
if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image, ImageDraw
    P = Path(sys.argv[1]); t0 = time.time(); T = {}
    for l in open(P / "placar_m.txt"):
        if m := re.match(r"cena (\d+) em (\d+),(\d+):", l): T.setdefault(int(m[1]), tuple(map(int, m.groups())))
    sem = []
    if len(sys.argv) > 4: sem = [n for n in map(int, sys.argv[4].split(",")) if n not in T]; T = {n: T[n] for n in map(int, sys.argv[4].split(",")) if n in T}
    T.pop(5, None); T = list(T.values()); env = dict(os.environ, CTMD_ROM=sys.argv[2], CTMD_SIMB=sys.argv[3])
    r = lambda a: subprocess.run([sys.executable, "-B", __file__, *a], stdout=subprocess.DEVNULL, stderr=open(P / "erros_anima.txt", "a"), env=env)
    with ThreadPoolExecutor(7) as ex: list(ex.map(r, [["m", str(P), json.dumps(T[i::3])] for i in range(3)] + [["s", str(P), json.dumps([p])] for p in T]))
    v = lambda m: (lambda p: np.max([p[i:i + 28, j:j + 32] for i in range(3) for j in range(3)], 0))(np.pad(m, 1, mode="edge")); R = []; falta = sem
    for n, x, y in T:
        a, b = P / f"an_{n}_s.npz", P / f"an_{n}_m.npz"
        if not a.exists() or not b.exists(): falta.append(n); continue
        a, b = np.load(a), np.load(b); g = v(a["g"].reshape(28, 8, 32, 8).max((1, 3)).astype(int)) > 0
        s, m = a["n"], b["n"]; mexe = (s > 1) & ~g; par = mexe & (v(m) <= 1); rit = mexe & ~par & (m > 1) & ((a["t"] > b["t"] * 1.5 + 2) | (b["t"] > a["t"] * 1.5 + 2)); mais = (m > 1) & (v(s) <= 1) & ~g
        R.append((int(par.sum()), int(rit.sum()), int(mais.sum()), int(mexe.sum()), n, x, y, float(np.median(a["t"][mexe])) if mexe.any() else 0, float(np.median(b["t"][mexe])) if mexe.any() else 0, a["f"], b["f"], par, rit))
    R.sort(key=lambda r: -sum(r[:3]))
    with open(P / "anima.txt", "w") as f:
        for r in R: print("cena %d em %d,%d: mexe no SNES %d celulas | paradas no nosso %d | ritmo diferente %d | so no nosso %d | trocas em %d quadros: SNES %.0f, nosso %.0f" % (r[4], r[5], r[6], r[3], r[0], r[1], r[2], N, r[7], r[8]), file=f)
        print("sem medida:", falta, file=f)
    print("%d cenas, %.0f s | com cenario que mexe no SNES: %d | com algo parado no nosso: %s | ritmo diferente: %s | sem medida %s" % (len(R), time.time() - t0, sum(r[3] > 3 for r in R), [r[4] for r in R if r[0] > 3], [r[4] for r in R if r[1] > 3], falta))
    E = [r for r in R if r[0] > 3 or r[1] > 3][:18]; im = Image.new("RGB", (3 * 524, 240 * max(1, -(-len(E) // 3)))); d = ImageDraw.Draw(im)
    for i, r in enumerate(E):
        X, Y = i % 3 * 524, i // 3 * 240; z = [r[9].copy(), r[10].copy()]
        for m, c in ((r[11], (255, 0, 0)), (r[12], (255, 255, 0))):
            for q, w in np.argwhere(m):
                for k in z: k[q * 8:q * 8 + 8, w * 8] = k[q * 8, w * 8:w * 8 + 8] = c
        im.paste(Image.fromarray(z[0]), (X, Y)); im.paste(Image.fromarray(z[1]), (X + 258, Y)); d.text((X + 3, Y + 226), "cena %d SNES|nossa  vermelho parado %d  amarelo ritmo %d" % (r[4], r[0], r[1]), fill=(255, 255, 0))
    im.save(P / "anima.png")

"""Juiz da logica das cenas: cada personagem esta no mesmo lugar, parado ou andando, como no SNES? Mesma memoria da historia nos dois.
Uso: python juiz_gente.py PASTA rom.bin symbol.txt [cenas]     ->  PASTA/gente.txt.   PASTA tem de ter o historia.bin do juiz_cenas.py"""
import os, sys, json, subprocess, time
from pathlib import Path
J = Path(os.environ.setdefault("CTMD_J", str(Path(sys.argv[2]).resolve().parent.parent) if len(sys.argv) > 2 and sys.argv[2].endswith(".bin") and (Path(sys.argv[2]).resolve().parent.parent / "testes").is_dir() else str(__import__('pathlib').Path(__file__).resolve().parents[2])));      # a pasta da ROM medida: a lista de cenas tem de ser a dela (26/12/2026: vinha sempre da auditoria e acusava cenas que a ROM nao tem)
sys.dont_write_bytecode = True; sys.path.insert(0, str(J / "ferramentas"))
N, PASSO, ESP = 40, 10, 100
def historia(o): return bytes(o.mem(i) for i in range(0x200))
if sys.argv[1] == "s":
    import passeio, numpy as np
    from rom import SAIDAS, u16
    P = Path(sys.argv[2]); n, x, y = map(int, sys.argv[3:6]); velho = Path.read_bytes
    def troca(arq):
        rom = bytearray(velho(arq))
        if arq.suffix == ".sfc":
            for p in range(SAIDAS + u16(SAIDAS + 10), SAIDAS + u16(SAIDAS + 12), 7): rom[p + 3:p + 7] = bytes([n & 255, n >> 8 | 2, x, y])
        return bytes(rom)
    Path.read_bytes = troca; o = passeio.Passeio("feira"); Path.read_bytes = velho
    for _ in range(400):
        if o.u16(0x100) == n: break
        o.roda(1, "DOWN")
    else: sys.exit()
    o.roda(ESP); r = []
    for _ in range(N): r.append([o.pos(i) for i in range(40)]); o.roda(PASSO)
    if o.u16(0x100) == n: (P / f"g_{n}_s.json").write_text(json.dumps([r, list(historia(o))]))
    sys.exit()
if sys.argv[1] == "m":
    P = Path(sys.argv[2]); from pula import *
    import passeio; o = passeio.Nosso(); ate_o_quarto(); core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); f_ = C.create_string_buffer(tam); core.retro_serialize(f_, C.c_size_t(tam)); hist = (P / "historia.bin").read_bytes()
    for n, x, y in json.loads(sys.argv[3]):
        core.retro_unserialize(f_, C.c_size_t(tam)); d = simb["destino"]
        for i, b in enumerate(hist): poke8(simb["mem"] + i, b)
        poke16(d, n); poke8(d + 2, 0); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(simb["saindo"], 1); roda(2)
        for _ in range(900):
            if var("cena_atual") == n and not var("saindo", u8): break
            roda(1)
        roda(ESP); r = []
        for _ in range(N): r.append([o.pos(i) for i in range(40)]); roda(PASSO)
        if var("cena_atual") == n: (P / f"g_{n}_m.json").write_text(json.dumps([r, list(historia(o))]))
    sys.exit()
from cenas_feitas import GRUPOS
from rom import ROM, CENAS, Cena, Roteiro
from concurrent.futures import ThreadPoolExecutor
P = Path(sys.argv[1]); t0 = time.time(); T = []
for n in ([int(c) for c in sys.argv[4].split(",")] if len(sys.argv) > 4 else [n for g in GRUPOS for n in g if n != 5]):
    h = ROM[CENAS + n * 14:][:14]; z = Cena(n).prop; H, W = z.shape[:2]; L = [(x, y) for y in range(H) for x in range(W) if z[y, x, 2] & 3 and not z[y, x, 2] & 4 and h[10] <= x <= h[12] and h[11] <= y <= h[13]]; L and T.append((n, *L[len(L) // 2]))      # sem chao livre: cena de fundo preto
amb = dict(os.environ, CTMD_ROM=sys.argv[2], CTMD_SIMB=sys.argv[3]); r_ = lambda a: subprocess.run([sys.executable, "-B", __file__, *a], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=amb)
if not os.environ.get('SO_JULGA'):
  with ThreadPoolExecutor(7) as ex: list(ex.map(r_, [["m", str(P), json.dumps(T[i::2])] for i in range(2)] + [["s", str(P), *map(str, p)] for p in T]))
sai = []; tot = [0, 0, 0]
for n, *_ in T:
    a, b = P / f"g_{n}_s.json", P / f"g_{n}_m.json"
    if not a.exists() or not b.exists(): sai.append((n, "sem medida: " + ("SNES" if not a.exists() else "nossa") + " saiu da cena")); continue
    (A, ha), (B, hb) = json.loads(a.read_text()), json.loads(b.read_text()); d = []; A = [[[v - 4096 if v >= 2048 else v for v in p] for p in q] for q in A]    # no SNES a posicao vem sem sinal
    for i in range(min(40, Roteiro(Cena(n).roteiro).n)):                        # so os personagens da cena: o resto e sobra da cena anterior na memoria
        pa = [q[i] for q in A]; pb = [q[i] for q in B]
        if all(p[-1][1] <= -16 or p[-1] == [0, 0] for p in (pa, pb)): continue             # fora de cena nos dois
        ma, mb = (max(abs(q[0] - p[0][0]) + abs(q[1] - p[0][1]) for q in p) for p in (pa, pb)); tot[0] += 1; dist = min(abs(u[0] - v[0]) + abs(u[1] - v[1]) for u in pa for v in pb)
        if ma <= 1 and mb <= 1: ok = dist <= 4; tot[2] += ok
        else: ok = dist <= 20 and (ma > 1) == (mb > 1)
        tot[1] += ok
        if not ok: d.append("obj %d SNES (%d,%d)%s nossa (%d,%d)%s" % (i, *pa[-1], " anda" if ma > 1 else "", *pb[-1], " anda" if mb > 1 else ""))
    m = [i for i in range(0x200) if ha[i] != hb[i]]
    if d or m: sai.append((n, "%d objetos diferentes: %s | memoria da historia diferente em %d: %s" % (len(d), "; ".join(d[:6]), len(m), " ".join("%03X=%02X/%02X" % (i, ha[i], hb[i]) for i in m[:8]))))
open(P / "gente.txt", "w").write("\n".join("cena %d: %s" % s for s in sai))
print("%d cenas, %d personagens: %d iguais ao SNES | cenas com diferenca: %d | %.0f s" % (len(T), tot[0], tot[1], len(sai), time.time() - t0))

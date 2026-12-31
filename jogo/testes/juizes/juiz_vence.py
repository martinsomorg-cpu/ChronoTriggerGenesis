"""Vence cada luta que o roteiro de uma cena pede, nos dois consoles, e confere se a historia segue igual depois.  30/12/2026
python juiz_vence.py PASTA rom.bin symbol.txt [cenas]     (PASTA com o historia.bin do juiz_cenas.py)  -> vence.txt; SO_JULGA=1 so compara
Entra em cada momento da historia que o roteiro distingue (como o juiz_fim), aperta A, deixa os inimigos com 1 de vida e o grupo com 999, e anota: cena, valor da historia, comeco e fim de cada luta."""
import os, sys, json, time, subprocess, ctypes as C
from pathlib import Path
R = Path(__file__).resolve().parent.parent.parent; sys.path[:0] = [str(R / "ferramentas"), str(R / "testes"), str(R / "testes/juizes")]
FILMA, FI = int(os.environ.get("FILMA", 0)), []       # FILMA=30: guarda uma imagem a cada 30 quadros e a vida de cada um, em vence_L_N_V.npz
LIM, DEPOIS, ESPERA = 14000, int(os.environ.get("DEPOIS", 2400)), 1500
if len(sys.argv) > 2 and sys.argv[1] in ("s", "m"):
    LADO, P, CASOS = sys.argv[1], Path(sys.argv[2]), json.loads(sys.argv[3]); sys.argv = ["x", LADO, str(P / "hist"), "1", "1"]
    import historia as h
    from rom import Cena, Roteiro
    H = (P / "historia.bin").read_bytes()
    def grupo_de(n):
        tem = {i[0] for i in Roteiro(Cena(n).roteiro).cmd.values()}; g = [i for i, c in enumerate((0x57, 0x5C, 0x62, 0x6A, 0x68, 0x6C, 0x6D)) if c in tem]
        return (g or [0])[:3]
    if LADO == "s":
        import passeio; from rom import SAIDAS, u16 as r16
        def entra(n, x, y, v):
            velho = Path.read_bytes
            def troca(a):
                r = bytearray(velho(a))
                if a.suffix == ".sfc":
                    for p in range(SAIDAS + r16(SAIDAS + 10), SAIDAS + r16(SAIDAS + 12), 7): r[p + 3:p + 7] = bytes([n & 255, n >> 8 | 2, x, y])
                return bytes(r)
            Path.read_bytes = troca; h.o = o = passeio.Passeio("feira"); Path.read_bytes = velho; pm = lambda a, w: setattr(C.c_uint8.from_address(o.ram + a), "value", w)
            for i, w in enumerate(H): pm(0x10000 + i, w)
            pm(0x10000, v); g = grupo_de(n)
            for i, w in enumerate(g + [0x80] * (3 - len(g))): pm(0x2980 + i, w)
            for _ in range(400):
                if o.u16(0x100) == n: return True
                o.roda(1, "DOWN")
        le = lambda a: h.o.u8(a); poe = lambda a, v: setattr(C.c_uint8.from_address(h.o.ram + a), "value", v); passo = lambda *b: h.o.roda(1, *b)
    else:
        import luta as L; from luta import t; from luta import poke8, poke16, simb, var, u8, roda
        import testar as t_
        h.ate_o_quarto(); INI = str(P / f"vence_{os.getpid()}.sta"); h.salva(INI)
        def entra(n, x, y, v):
            h.carrega(INI); d = simb["destino"]; g = grupo_de(n)
            for i, w in enumerate(H): poke8(simb["mem"] + i, w)
            for i, w in enumerate(g + [255] * (3 - len(g))): poke8(simb["grupo"] + i, w)
            poke8(simb["mem"], v); poke16(d, n); poke8(d + 2, 1); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(simb["saindo"], 1)
            for _ in range(900):
                if var("cena_atual") == n and not var("saindo", u8): return True
                roda(1)
        def le(a):
            try: return u8(L.onde_s(a) & 0xFFFF)
            except KeyError: return 0
        poe = lambda a, v: poke8(L.onde_s(a) & 0xFFFF, v); passo = lambda *b: roda(1, *b)
    for n, x, y, v in CASOS:
        f = P / f"vence_{LADO}_{n}_{v}.json"
        try:
            if not entra(n, x, y, v): f.write_text(json.dumps(dict(ev=[["nao entrou"]]))); continue
            ev = []; c, hi, lu, fim, ini = n, h.mem(0), False, 0, 0
            for q in range(LIM):
                l = bool(h.luta())
                if FILMA and q % FILMA == 0: import numpy as np; FI.append((q, l, [le(0x96F5 + k) and le(0x5E30 + 0x80 * k) | le(0x5E31 + 0x80 * k) << 8 for k in range(11)], np.asarray((h.o.foto if LADO == "s" else t.foto)().convert("RGB").crop((0, 0, 256, 224)).resize((128, 112)))))
                if l and (q - ini) % 30 == 0 and q - ini > 60:
                    h.cura()
                    for k in range(3, 11):
                        w = le(0x5E30 + 0x80 * k) | le(0x5E31 + 0x80 * k) << 8
                        if w > 1: poe(0x5E30 + 0x80 * k, 1); poe(0x5E31 + 0x80 * k, 0)
                passo(*(["A"] if q % (12 if l else 24) < 2 and q > 40 else []))
                if l != lu: lu = l; ev.append([q, "luta" if l else "venceu", h.cena()]); ini = q; fim = q
                if h.cena() != c: c = h.cena(); ev.append([q, "cena", c])
                if h.mem(0) != hi: hi = h.mem(0); ev.append([q, "hist", hi])
                if not l and q - fim > (DEPOIS if fim else ESPERA): break
            if FILMA: np.savez_compressed(f.with_suffix(".npz"), q=[a[0] for a in FI], l=[a[1] for a in FI], v=[a[2] for a in FI], f=np.stack([a[3] for a in FI])); FI.clear()
            f.write_text(json.dumps(dict(ev=ev, q=q, cena=h.cena(), hist=h.mem(0), solto=bool(h.solto()), fala=bool(h.fala()), luta=bool(h.luta()))))
        except Exception as e: f.write_text(json.dumps(dict(ev=[["erro", repr(e)[:200]]])))
        print("LINHA", LADO, n, v, flush=True)
    os._exit(0)
from concurrent.futures import ThreadPoolExecutor
from rom import ROM, CENAS, Cena, Roteiro
P = Path(sys.argv[1]).resolve(); (P / "hist").mkdir(exist_ok=True); env = dict(os.environ, CTMD_ROM=str(Path(sys.argv[2]).resolve()).replace("\\", "/"), CTMD_SIMB=str(Path(sys.argv[3]).resolve()).replace("\\", "/"), OPENBLAS_NUM_THREADS="1", LIMITE="99999"); T = []
for n in ([int(c) for c in sys.argv[4].split(",")] if len(sys.argv) > 4 else range(0x1F0)):
    try: c = Cena(n); r = Roteiro(c.roteiro)
    except Exception: continue
    if not any(i[0] == 0xD8 for i in r.cmd.values()): continue
    z = c.prop; A, W = z.shape[:2]; k = ROM[CENAS + n * 14:][:14]; L = [(x, y) for y in range(A) for x in range(W) if z[y, x, 2] & 3 and not z[y, x, 2] & 4 and k[10] <= x <= k[12] and k[11] <= y <= k[13]]
    if L: T += [(n, *L[len(L) // 2], v) for v in sorted({0} | {i[1] for i in r.cmd.values() if i[0] == 0x18})]
if not os.environ.get("SO_JULGA"):
    LADOS = os.environ.get("LADOS", "sm")       # LADOS=m: o SNES ja medido fica
    for f in P.glob(f"vence_[{LADOS}]_*.json"): f.unlink()
    print("casos", len(T), flush=True); F = [(l, T[i:i + 10]) for i in range(0, len(T), 10) for l in LADOS]
    def um(a): return subprocess.run([sys.executable, "-u", "-B", __file__, a[0], str(P), json.dumps(a[1])], env=env, capture_output=True, timeout=600)
    with ThreadPoolExecutor(8) as p: list(p.map(um, F))
sai = []; N = dict(igual=0, sem_luta=0, so_o_tempo=0, diferente=0, erro=0)
for n, x, y, v in T:
    try: s, m = [json.loads((P / f"vence_{l}_{n}_{v}.json").read_text()) for l in "sm"]
    except Exception: N["erro"] += 1; sai.append(f"{n}/{v}: sem resultado"); continue
    if "cena" not in s or "cena" not in m: N["erro"] += 1; sai.append(f"{n}/{v}: {s['ev'][:1]} {m['ev'][:1]}"); continue
    a, b = [[tuple(e[1:]) for e in d["ev"]] for d in (s, m)]
    if ("luta", n) not in a + b and not any(e[0] == "luta" for e in a + b): N["sem_luta"] += 1; continue
    if a == b and s["solto"] == m["solto"]: N["igual"] += 1; continue
    p = min(len(a), len(b)); t = "so_o_tempo" if a[:p] == b[:p] and any(e[0] == "venceu" for e in a[:p]) else "diferente"; N[t] += 1
    sai.append(f"{t} {n}/{v}: SNES {s['ev'][:9]} fim {s['cena']} hist {s['hist']} solto {s['solto']} luta {s['luta']} | nosso {m['ev'][:9]} fim {m['cena']} hist {m['hist']} solto {m['solto']} luta {m['luta']}")
(P / "vence.txt").write_text(f"{len(T)} casos {N}\n" + "\n".join(sai), encoding="utf8"); print(len(T), N)

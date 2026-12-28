"""A cor somada ou tirada da tela inteira (comando F1): foto dos dois jogos quando a conta chega ao fim, na mesma ordem, em toda cena que usa o comando.  27/12/2026
python testes/juiz_tinta.py PASTA rom.bin symbol.txt [cenas]   -> PASTA/tinta.txt e PASTA/tinta/CENA_K_{s,m}.png      (PASTA com o historia.bin do juiz_cenas.py)
A cena roda sozinha, com A apertado de vez em quando, nos momentos da historia que o roteiro dela distingue. Reprova: media da imagem mais de 12% longe da do SNES (que nao passa de 31), ou evento que so um dos dois tem."""
import os, sys, json, subprocess, ctypes as C
from pathlib import Path
J = Path(os.environ.get("CTMD_J") or Path(__file__).resolve().parent.parent); sys.dont_write_bytecode = True; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]
LIM = int(os.environ.get("LIM", 1500)); botao = lambda q: ["A"] if q % 24 < 2 and q > 40 else []
def corre(cena, foto, anda, cor, casos, volta, lado, P):
    """cor() = (somando?, canais e forca de agora, chegou?)"""
    R = {}
    for n, x, y, h in casos:
        if not volta(n, x, y, h): R[f"{n}_{h}"] = None; continue
        ev, ant, visto = [], 0, 0
        for q in range(LIM):
            if q > 60 and cena() != n: break
            c, luz = cor()
            if c != ant: visto = 0
            visto += 1; ant = c
            if visto == 3 and c and luz == 15 and len(ev) < 6 and (c & 31 >= 8 and c & 31 != (ev[-1][1] + 1 if ev else -1)) and not (ev and ev[-1][1] == c & 31):
                f = foto().convert("RGB"); k = len(ev); f.save(P / f"{n}_{h}_{k}_{lado}.png"); ev.append([q, c & 31, c >> 5, [round(v, 1) for v in __import__("numpy").asarray(f.crop((0, 0, 256, 128)), "f").mean((0, 1)).tolist()]])
            anda(1, *botao(q))
        R[f"{n}_{h}"] = ev
    return R
if len(sys.argv) > 4 and sys.argv[1] in "sm":
    lado, P0 = sys.argv[1], Path(sys.argv[2]); P = P0 / "tinta"; H = (P0 / "historia.bin").read_bytes(); casos = json.loads(sys.argv[3]); nome = sys.argv[4]
    if lado == "s":
        from entra_snes import *
        velho = Path.read_bytes; o = None
        def volta(n, x, y, h):
            global o
            def troca(a):
                r = bytearray(velho(a))
                if a.suffix == ".sfc":
                    for p in range(SAIDAS + u16(SAIDAS + 10), SAIDAS + u16(SAIDAS + 12), 7): r[p + 3:p + 7] = bytes([n & 255, n >> 8 | 2, x, y])
                return bytes(r)
            Path.read_bytes = troca; o = passeio.Passeio("feira"); Path.read_bytes = velho
            for i, v in enumerate(H): C.c_uint8.from_address(o.ram + 0x10000 + i).value = v
            C.c_uint8.from_address(o.ram + 0x10000).value = h
            for _ in range(400):
                if o.u16(0x100) == n and (n != 5 or _ > 10): return True
                o.roda(1, "DOWN")
        R = corre(lambda: o.u16(0x100), lambda: o.foto(), lambda k, *b: o.roda(k, *b), lambda: ((o.u8(0x121) if o.u8(0x121) != 0xE0 or o.u8(0xBE0) != o.u8(0xBDF) else 0), o.u8(0x11C) & 15 if 0 else 15), casos, volta, lado, P)
    else:
        import testar as t_
        from pula import *
        S = simb; ate_o_quarto(); core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); b0 = C.create_string_buffer(tam); core.retro_serialize(b0, C.c_size_t(tam)); D = S["destino"]; T_ = S.get("tinta") or S["tinta.lto_priv.0"]
        def volta(n, x, y, h):
            core.retro_unserialize(b0, C.c_size_t(tam))
            for i, b in enumerate(H): poke8(S["mem"] + i, b)
            poke8(S["mem"], h); poke16(D, n); poke8(D + 2, 1); poke8(D + 3, 0); poke8(D + 4, x); poke8(D + 5, y); poke8(S["saindo"], 1); roda(2)
            for _ in range(700):
                if var("cena_atual") == n and not var("saindo", u8): return True
                roda(1)
        R = corre(lambda: var("cena_atual"), t_.foto, roda, lambda: (u8(T_), 15), casos, volta, lado, P)
    (P / f"{nome}_{lado}.json").write_text(json.dumps(R)); print("feito", flush=True); os._exit(0)
from concurrent.futures import ThreadPoolExecutor
from rom import ROM, CENAS, Cena, Roteiro
P0 = Path(sys.argv[1]).resolve(); P = P0 / "tinta"; P.mkdir(parents=True, exist_ok=True); env = dict(os.environ, CTMD_ROM=sys.argv[2], CTMD_SIMB=sys.argv[3]); casos = []
for n in [int(c) for c in sys.argv[4].split(",")] if len(sys.argv) > 4 else range(512):
    try: c = Cena(n); r = Roteiro(c.roteiro)
    except Exception: continue
    if not any(i[0] == 0xF1 and i[1] for i in r.cmd.values()): continue
    z = c.prop; A, L = z.shape[:2]; h = ROM[CENAS + n * 14:][:14]; pts = [(x, y) for y in range(A) for x in range(L) if z[y, x, 2] & 3 and not z[y, x, 2] & 4 and h[10] <= x <= h[12] and h[11] <= y <= h[13]] or [(16, 16)]
    casos += [(n, *pts[len(pts) // 2], v) for v in sorted({0} | {i[1] for i in r.cmd.values() if i[0] == 0x18})]
for f in [*P.glob('p*_[sm].json'), *P.glob('*_[sm].png')]: f.unlink()          # medida velha nao vale
N = int(os.environ.get("CTMD_PROCESSOS", 4)) // 2 or 1; partes = [casos[i::N] for i in range(N)]
with ThreadPoolExecutor(2 * N) as ex: list(ex.map(lambda a: subprocess.run([sys.executable, "-B", __file__, a[0], str(P0), json.dumps(partes[a[1]]), f"p{a[1]}"], stdout=subprocess.DEVNULL, stderr=open(P / f"erros_{a[0]}{a[1]}.txt", "w"), env=env, cwd=J), [(l, i) for i in range(N) for l in "sm"]))
S_, M_ = [{k: v for i in range(N) if (P / f"p{i}_{l}.json").exists() for k, v in json.loads((P / f"p{i}_{l}.json").read_text()).items()} for l in "sm"]; ruins, quietas, out = set(), 0, []
for n, _, _, h in casos:
    a, b = S_.get(f"{n}_{h}"), M_.get(f"{n}_{h}")
    if a is None or b is None: out.append(f"{n} historia {h:02X}: SEM MEDIDA {'SNES' if a is None else 'nossa'}"); ruins.add(n); continue
    if not a and not b: quietas += 1; continue
    f = [f"eventos {[e[1] for e in a]} x {[e[1] for e in b]}"] if [e[1] for e in a] != [e[1] for e in b] else []
    for k, (u, v) in enumerate(zip(a, b)):
        d = max(abs(p - q) for p, q in zip(u[3], v[3])) / 2.55
        if d > 12: f.append(f"foto {k} (forca {u[1]}): SNES {u[3]} nossa {v[3]}")
    if f: ruins.add(n)
    out.append(f"{n} historia {h:02X}: " + ("; ".join(f) or f"igual em {len(a)}"))
out.insert(0, f"{len(casos)} casos em {len({c[0] for c in casos})} cenas; {quietas} em que o comando nao roda sozinho; {len(ruins)} cenas com diferenca: {' '.join(map(str, sorted(ruins)))}"); (P0 / "tinta.txt").write_text("\n".join(out), encoding="utf8"); print("\n".join(out))

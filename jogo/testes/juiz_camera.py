"""Onde a camera fica depois de entrar em cada cena, contra o SNES: python -B testes/juiz_camera.py rom.bin symbol.txt [cenas] [pontos por cena]   -> out/camera/placar.txt
Entra por ate PONTOS lugares nos dois consoles, com a mesma memoria da historia, e guarda a camera (em 8x8) e o lider por 300 quadros. Passa se as paradas da camera sao as mesmas e na mesma ordem.
O lado do SNES fica guardado em out/camera/s_*.json (so depende da ROM do SNES)."""
import sys, os, subprocess, json, time
from pathlib import Path
A = Path(str(__import__('pathlib').Path(__file__).resolve().parents[1])); D = A / "out/camera"; sys.dont_write_bytecode = True; sys.path[:0] = [str(A / "ferramentas"), str(A / "testes")]; os.chdir(A); PASSOS, CADA = 40, 8
if sys.argv[1] == "s":
    import passeio
    from rom import SAIDAS, u16
    velho = Path.read_bytes
    for n, x, y in json.loads(sys.argv[2]):
        def troca(a):
            r = bytearray(velho(a))
            if a.suffix == ".sfc":
                for p in range(SAIDAS + u16(SAIDAS + 10), SAIDAS + u16(SAIDAS + 12), 7): r[p + 3:p + 7] = bytes([n & 255, n >> 8 | 2, x, y])
            return bytes(r)
        Path.read_bytes = troca; o = passeio.Passeio("feira"); Path.read_bytes = velho; r = []
        for _ in range(400):
            if o.u16(0x100) == n and (n != 5 or o.u16(0x1800 + 2 * o.lider) >> 8 == 255): break      # a 5 e a cena de partida: vale quando ela e carregada de novo
            o.roda(1, "DOWN")
        else: r = None
        if r is not None:
            for q in range(PASSOS):
                l = next((k for k in range(1, 48) if o.u8(0x1100 + 2 * k) == 0), 1); r.append((o.u16(0x100), o.u16(0x1D0A) & 255, o.u16(0x1D0E) & 255, o.u16(0x1800 + 2 * l) >> 8, o.u16(0x1880 + 2 * l) >> 8)); o.roda(CADA)
        (D / f"s_{n}_{x}_{y}.json").write_text(json.dumps(r))
    os._exit(0)
if sys.argv[1] == "m":
    K = json.loads(sys.argv[2]); H = (D / "historia.bin").read_bytes()
    import pula as p, ctypes as C
    S = p.simb; p.ate_o_quarto(); p.core.retro_serialize_size.restype = C.c_size_t; tam = p.core.retro_serialize_size(); b0 = C.create_string_buffer(tam); p.core.retro_serialize(b0, C.c_size_t(tam)); R = {}
    for n, x, y in K:
        p.core.retro_unserialize(b0, C.c_size_t(tam)); d = S["destino"]; [p.poke8(S["mem"] + i, b) for i, b in enumerate(H)]
        p.poke16(d, n); p.poke8(d + 2, 0); p.poke8(d + 3, 0); p.poke8(d + 4, x); p.poke8(d + 5, y); p.poke8(S["saindo"], 1); p.roda(2)
        for _ in range(900):
            if p.var("cena_atual") == n: break
            p.roda(1)
        else: continue
        r = []; T = p.var("tam_obj")
        for q in range(PASSOS):
            l = p.var("lider", p.u8); b = S["obj"] + T * (0 if l == 255 else l); r.append((p.var("cena_atual"), p.var("cam_x") >> 3 & 255, p.var("cam_y") >> 3 & 255, p.u16(b) >> 8, p.u16(b + 2) >> 8)); p.roda(CADA)
        R[f"{n}_{x}_{y}"] = r
    (D / sys.argv[3]).write_text(json.dumps(R)); os._exit(0)
def paradas(r, n, m=3):
    """(camera, quantas amostras) dos lugares onde ela ficou m amostras ou mais, dentro da cena; o que vem antes de a cena existir nao conta."""
    v = [q[1:3] for q in r if q[0] == n]; s = []
    for c in v:
        if s and s[-1][0] == c: s[-1][1] += 1
        else: s.append([c, 1])
    return [tuple(c) for c, k in s if k >= m and (tuple(c) != (0, 0) or c == s[-1][0] or k >= 10)]
if __name__ == "__main__":
    from rom import ROM, CENAS, Cena
    from concurrent.futures import ThreadPoolExecutor
    rom, sim = [str(Path(a).resolve()) for a in sys.argv[1:3]]; D.mkdir(parents=True, exist_ok=True); t0 = time.time(); NP = int(sys.argv[4]) if len(sys.argv) > 4 else 1; T = []
    if not (D / "historia.bin").exists():
        import passeio; o = passeio.Passeio("feira"); (D / "historia.bin").write_bytes(bytes(o.mem(i) for i in range(0x200)))
    for n in [int(c) for c in sys.argv[3].split(",")]:
        h = ROM[CENAS + n * 14:][:14]; z = Cena(n).prop; Hh, W = z.shape[:2]; L = [(x, y) for y in range(Hh) for x in range(W) if z[y, x, 2] & 3 and not z[y, x, 2] & 4 and (h[10] & 128 or h[10] <= x <= h[12] and h[11] <= y <= h[13])]; pts = []
        for x, y in L[len(L) // 3:] + L[:len(L) // 3]:
            if all(abs(x - a) >= 11 or abs(y - b) >= 9 for a, b in pts): pts.append((x, y))
        T += [(n, *p) for p in pts[:NP]]
    env = dict(os.environ, CTMD_ROM=rom, CTMD_SIMB=sim); falta = [p for p in T if not (D / "s_{}_{}_{}.json".format(*p)).exists()]; K = 6
    f = lambda a: subprocess.run([sys.executable, "-B", __file__, *a], stdout=subprocess.DEVNULL, stderr=open(D / "erros.txt", "a"), env=env)
    with ThreadPoolExecutor(K) as ex: list(ex.map(f, [("s", json.dumps(falta[i:i + 8])) for i in range(0, len(falta), 8)] + [("m", json.dumps(T[i::3]), f"m{i}.json") for i in range(3)]))
    M = {}; [M.update(json.loads((D / f"m{i}.json").read_text())) for i in range(3)]; bom, ruim, sem = 0, [], []
    for p in T:
        n = p[0]; a = D / "s_{}_{}_{}.json".format(*p); s = json.loads(a.read_text()) if a.exists() else None; m = M.get("%d_%d_%d" % p)
        if not s or not m or sum(q[0] == n for q in s) < 6: sem.append(p); continue
        velha = tuple(next(q[1:3] for q in s if q[0] == n)); ok = False
        for q in (3, 5):                                    # uma parada curta pode ter 2 amostras num e 3 no outro
            ps, pm = paradas(s, n, q), paradas(m, n, q)
            if len(ps) > 1 and ps[0] == velha != (pm or [0])[0]: ps = ps[1:]      # o SNES ja diz a cena nova enquanto a camera ainda e a da cena de antes
            k = min(len(ps), len(pm)); ok |= ps[:k] == pm[:k] and (k > 0 or not ps and not pm)
        if ok: bom += 1
        else: ruim.append((p, ps[:4], pm[:4]))
    (D / "cenas.json").write_text(json.dumps(dict(rom=__import__("hashlib").sha1(Path(rom).read_bytes()).hexdigest(), cenas=sorted({p[0] for p in T} - {p[0] for p in sem}))))
    L = [f"camera: {bom} iguais de {bom + len(ruim)}; sem comparar {len(sem)}: {sem[:20]}"] + ["  cena %d em %d,%d: SNES %s nossa %s" % (*p, a, b) for p, a, b in ruim]; (D / "placar.txt").write_text("\n".join(L)); print("\n".join(L[:40])); print(round(time.time() - t0), "s")

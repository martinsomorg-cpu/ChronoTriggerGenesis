"""Juiz de imagem: cada cena pronta, em ate PONTOS lugares, contra o SNES (nao contra a nossa ROM antiga).
Uso: python juiz_cenas.py PASTA rom.bin symbol.txt [cenas,separadas ou ""] [outra_rom.bin outro_symbol.txt]   ->  PASTA/placar_m.txt, piores_m.png (e _n para a outra)
Entra direto na cena nos dois, com a mesma memoria da historia, espera, tira 6 fotos de cada, acha o melhor par e o melhor encaixe, e mede celula por celula (8x8):
cor = celulas com cor media longe do SNES (mais de 40 de 255); desenho = celulas com detalhe que nao bate; gente = cor nas celulas cobertas por personagens."""
import os, sys, subprocess, json, time
from pathlib import Path
J = Path(os.environ.setdefault("CTMD_J", str(Path(sys.argv[2]).resolve().parent.parent) if len(sys.argv) > 2 and sys.argv[2].endswith(".bin") and (Path(sys.argv[2]).resolve().parent.parent / "testes").is_dir() else str(__import__('pathlib').Path(__file__).resolve().parents[2])));      # a pasta da ROM medida: a lista de cenas tem de ser a dela (26/12/2026: vinha sempre da auditoria e acusava cenas que a ROM nao tem)
sys.dont_write_bytecode = True; sys.path.insert(0, str(J / "ferramentas"))
PONTOS = 5; ESPERA = 150; FOTOS = 6; PASSO = 16
if sys.argv[1] == "s":
    import original, passeio
    from rom import SAIDAS, u16
    P = Path(sys.argv[2]); n, x, y = map(int, sys.argv[3:6]); velho = Path.read_bytes
    def troca(arq):
        rom = bytearray(velho(arq))
        if arq.suffix == ".sfc":
            for p in range(SAIDAS + u16(SAIDAS + 10), SAIDAS + u16(SAIDAS + 12), 7): rom[p + 3:p + 7] = bytes([n & 255, n >> 8 | 2, x, y])
        return bytes(rom)
    Path.read_bytes = troca; o = passeio.Passeio("feira"); Path.read_bytes = velho
    import numpy as np
    for _ in range(400):                                    # a feira (5) sai para ela mesma: espera a tela escurecer
        if o.u16(0x100) == n and (n != 5 or _ > 10 and max(o.foto().convert('L').resize((16, 14)).getdata()) < 4): break      # a 5 e a cena de partida: so vale quando ela escurece e carrega de novo (no quadro 0 a foto ainda e preta)
        o.roda(1, "DOWN")
    else: sys.exit("nao entrou")
    o.roda(ESPERA)
    if o.u16(0x100) != n: sys.exit("saiu sozinha")
    f = lambda: o.foto().convert("RGB").crop((0, 0, 256, 224))
    for k in range(FOTOS):
        e = o.estado(); a = f(); a.save(P / f"fotos/{n}_{x}_{y}_s{k}.png"); g = []
        for esc in ((), (5,)): o.restaura(e); o.camadas(*esc); o.roda(2); g.append(np.asarray(f(), np.int16))
        Image_ = type(a); __import__("PIL.Image").Image.fromarray((abs(g[0] - g[1]).sum(2) > 0).astype("u1") * 255).save(P / f"fotos/{n}_{x}_{y}_g{k}.png"); o.camadas(); o.restaura(e); o.roda(PASSO)
    sys.exit()
if sys.argv[1] == "m":
    P = Path(sys.argv[2]); L = sys.argv[4]; from pula import *
    import testar as t
    ate_o_quarto(); core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); foto_ = C.create_string_buffer(tam); core.retro_serialize(foto_, C.c_size_t(tam))
    hist = (P / "historia.bin").read_bytes()
    for n, x, y in json.loads(sys.argv[3]):
        core.retro_unserialize(foto_, C.c_size_t(tam)); d = simb["destino"]
        for i, b in enumerate(hist): poke8(simb["mem"] + i, b)
        poke16(d, n); poke8(d + 2, 0); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(simb["saindo"], 1); roda(2)
        for _ in range(900):
            if var("cena_atual") == n and not var("saindo", u8): break
            roda(1)
        else: continue
        roda(ESPERA)
        if var("cena_atual") != n: continue
        for k in range(FOTOS): t.foto().convert("RGB").crop((0, 0, 256, 224)).save(P / f"fotos/{n}_{x}_{y}_{L}{k}.png"); roda(PASSO)
    sys.exit()
import numpy as np
from PIL import Image, ImageDraw
from concurrent.futures import ThreadPoolExecutor
def compara(a, b, gente):
    """a = SNES, b = nossa. Melhor deslocamento de ate 8 pontos; devolve (cor %, desenho %, dx, dy)."""
    la, lb = a.mean(2), b.mean(2); m = None
    for dy in range(-8, 9):
        for dx in range(-8, 9):
            A = la[max(0, dy):224 + min(0, dy), max(0, dx):256 + min(0, dx)]; B = lb[max(0, -dy):224 - max(0, dy), max(0, -dx):256 - max(0, dx)]
            e = abs(A[::3, ::3] - B[::3, ::3]).mean()
            if m is None or e < m[0]: m = e, dx, dy
    _, dx, dy = m; A = a[max(0, dy):224 + min(0, dy), max(0, dx):256 + min(0, dx)]; B = b[max(0, -dy):224 - max(0, dy), max(0, -dx):256 - max(0, dx)]
    h, w = A.shape[0] // 8, A.shape[1] // 8; c = lambda X: X[:h * 8, :w * 8].reshape(h, 8, w, 8, 3).transpose(0, 2, 1, 3, 4)
    CA, CB = c(A), c(B); cor = np.sqrt(((CA.mean((2, 3)) - CB.mean((2, 3))) ** 2).mean(-1)); ga, gb = CA.mean(-1), CB.mean(-1); sa, sb = ga.std((2, 3)), gb.std((2, 3))
    r = ((ga - ga.mean((2, 3), keepdims=True)) * (gb - gb.mean((2, 3), keepdims=True))).mean((2, 3)) / (sa * sb + 1e-6); des = ((sa > 6) | (sb > 6)) & ((r < .5) | (abs(sa - sb) > 14))
    G = c(np.repeat(gente[max(0, dy):224 + min(0, dy), max(0, dx):256 + min(0, dx), None], 3, 2)).mean((2, 3, 4)) > .5
    return 100 * (cor[~G] > 40).mean(), 100 * des[~G].mean(), 100 * (cor[G] > 40).mean() if G.sum() > 3 else 0., dx, dy
def julga(P, p, L):
    n, x, y = p; ab = {l: [np.asarray(Image.open(f), np.float32) for k in range(FOTOS) if (f := P / f"fotos/{n}_{x}_{y}_{l}{k}.png").exists()] for l in ("s", L)}
    if not ab["s"] or not ab[L]: return p, None
    pares = [(i, j) for i in range(len(ab["s"])) for j in range(len(ab[L]))]; e = lambda q: abs(ab["s"][q[0]][::4, ::4] - ab[L][q[1]][::4, ::4]).mean(); q = min(pares, key=e)
    return p, (*compara(ab["s"][q[0]], ab[L][q[1]], np.asarray(Image.open(P / f"fotos/{n}_{x}_{y}_g{q[0]}.png"), np.float32) / 255), *q, float(ab["s"][q[0]].mean()), float(ab[L][q[1]].mean()))
if __name__ == "__main__":
    P = Path(sys.argv[1]); (P / "fotos").mkdir(parents=True, exist_ok=True); t0 = time.time()
    from cenas_feitas import GRUPOS
    from rom import ROM, CENAS, Cena
    T = []; ENT = {}
    if os.environ.get("ENTRADAS"):          # ENTRADAS=1 (Auditoria, 27/12): primeiro os lugares por onde o jogo entra na cena de verdade (portas do mapa e comandos DC a E1 dos roteiros), do mais usado ao menos usado; depois os do chao
        from rom import Roteiro, SAIDAS
        from collections import Counter
        w = lambda a: ROM[a] | ROM[a + 1] << 8; E = {}
        for n in range(512):
            L = [(w(q + 3) & 0x1FF, ROM[q + 5], ROM[q + 6]) for q in range((SAIDAS & 0xFF0000) + w(SAIDAS + 2 * n), (SAIDAS & 0xFF0000) + w(SAIDAS + 2 * n + 2), 7)] if n < 496 else []
            try: L += [((c[1] | c[2] << 8) & 0x1FF, c[3], c[4]) for c in Roteiro(Cena(n).roteiro).cmd.values() if 0xDC <= c[0] <= 0xE1]
            except Exception: pass
            for d, x, y in L: E.setdefault(d, Counter())[x, y] += 1
        ENT = {d: [p for p, _ in c.most_common()] for d, c in E.items()}
    for n in ([int(c) for c in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] else [n for g in GRUPOS for n in g]):
        h = ROM[CENAS + n * 14:][:14]; z = Cena(n).prop; H, W = z.shape[:2]; L = [(x, y) for y in range(H) for x in range(W) if z[y, x, 2] & 3 and not z[y, x, 2] & 4 and (h[10] & 128 or h[10] <= x <= h[12] and h[11] <= y <= h[13])]; pts = []
        for x, y in ENT.get(n, []):
            if x < W and y < H and all(abs(x - a) >= 4 or abs(y - b) >= 4 for a, b in pts): pts.append((x, y))
        for x, y in L[len(L) // 3:] + L[:len(L) // 3]:
            if all(abs(x - a) >= 11 or abs(y - b) >= 9 for a, b in pts): pts.append((x, y))
        T += [(n, *p) for p in pts[:PONTOS]]
    quer = [int(c) for c in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] else [n for g in GRUPOS for n in g]; sem = sorted(set(quer) - {t[0] for t in T})
    if sem: print("ATENCAO, cenas SEM NENHUM PONTO, fora do placar:", len(sem), sem, flush=True)      # antes ficavam de fora sem avisar (26/12)
    print(len(T), "pontos", flush=True); roms = [("m", *sys.argv[2:4])] + ([("n", *sys.argv[5:7])] if len(sys.argv) > 6 else [])
    import passeio; o = passeio.Passeio("feira"); (P / "historia.bin").write_bytes(bytes(o.mem(i) for i in range(0x200)))
    roda_ = lambda a, amb=None: subprocess.run([sys.executable, "-B", __file__, *a], stdout=subprocess.DEVNULL, stderr=open(P / "erros.txt", "a"), env=dict(os.environ, **(amb or {})))
    with ThreadPoolExecutor(7) as ex:
        list(ex.map(lambda a: roda_(*a), [(["m", str(P), json.dumps(T[i::3]), l], dict(CTMD_ROM=r, CTMD_SIMB=b)) for l, r, b in roms for i in range(3)] + [(["s", str(P), *map(str, p)],) for p in T]))
    from concurrent.futures import ProcessPoolExecutor
    for L, rom, _ in roms:
        with ProcessPoolExecutor(6) as ex: R = list(ex.map(julga, [P] * len(T), T, [L] * len(T)))
        ruim = [(p, r) for p, r in R if r]; ruim.sort(key=lambda a: -sum(a[1][:3])); falta = [p for p, r in R if not r]
        with open(P / f"placar_{L}.txt", "w") as f:
            for p, r in ruim: print("cena %d em %d,%d: cor %.0f%% desenho %.0f%% gente %.0f%% (encaixe %d,%d; fotos %d,%d; claridade SNES %.0f nossa %.0f)" % (*p, *r), file=f)
            print("sem foto:", falta, file=f)
        v = np.array([r[:3] for _, r in ruim]); print("%s: medidos %d, sem foto %d, %.0f s | medias: cor %.1f%%, desenho %.1f%%, gente %.1f%% | pontos com cenario ate 5%% errado: %d" % (rom, len(ruim), len(falta), time.time() - t0, *v.mean(0), (v[:, :2].sum(1) <= 5).sum()))
        fo = Image.new("RGB", (520 * 3, 240 * 8)); D = ImageDraw.Draw(fo); ja = {}; esc = []
        for p, r in ruim:
            if ja.setdefault(p[0], 0) < 1: esc.append((p, r)); ja[p[0]] += 1
        for i, (p, r) in enumerate(esc[:24]):
            X, Y = i % 3 * 520, i // 3 * 240
            for l, k, d in (("s", r[5], 0), (L, r[6], 258)): fo.paste(Image.open(P / "fotos/{}_{}_{}_{}{}.png".format(*p, l, k)), (X + d, Y))
            D.text((X + 3, Y + 226), "cena %d (%d,%d) SNES|nossa cor %.0f desenho %.0f gente %.0f" % (*p, r[0], r[1], r[2]), fill=(255, 255, 0))
        fo.save(P / f"piores_{L}.png")

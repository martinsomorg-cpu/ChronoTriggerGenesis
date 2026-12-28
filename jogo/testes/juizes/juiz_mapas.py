"""Mapas-mundi: os 8 do jogo, em ate 6 lugares cada, contra o SNES: imagem, para onde o jogador anda, e o que se mexe.  25/12/2026
python juiz_mapas.py PASTA rom.bin symbol.txt   -> mapas.txt, mapas.png (SNES | nosso)
Entra pela mesma saida nos dois; compara celula por celula (como juiz_cenas.py); depois anda 48 quadros para cada lado e compara a posicao; grava 128 quadros seguidos e compara o que muda."""
import os, sys, json, subprocess, time
from pathlib import Path
J = Path(os.environ.setdefault("CTMD_J", str(Path(sys.argv[2]).resolve().parent.parent) if len(sys.argv) > 2 and sys.argv[2].endswith(".bin") and (Path(sys.argv[2]).resolve().parent.parent / "testes").is_dir() else str(__import__('pathlib').Path(__file__).resolve().parents[2])));      # a pasta da ROM medida: a lista de cenas tem de ser a dela (26/12/2026: vinha sempre da auditoria e acusava cenas que a ROM nao tem)
sys.dont_write_bytecode = True; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes"), str(Path(__file__).parent)]
LADOS = ("DOWN", "LEFT", "UP", "RIGHT")
def pontos(n):
    from mundo_rom import Mundo
    m = Mundo(n); s = []
    for a in m.saidas:
        for dx, dy in ((1, 2), (1, 3), (1, 4), (0, 2), (2, 2), (1, 1), (0, 3), (2, 3), (3, 2), (-1, 2)):
            x, y = (a[0] & 127) * 2 + dx, (a[1] & 63) * 2 + dy
            if x < 192 and y < 128 and m.livre(x, y) and not m.entrada(x, y): s.append((x, y)); break
    s = sorted(set(s)); out = s[:1]
    while s and len(out) < min(6, len(s)): out.append(max(s, key=lambda p: min((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 for q in out)))
    return out
def mede(P, L, n, k, roda, foto, pos):
    import numpy as np
    f = lambda: foto().convert("RGB").crop((0, 0, 256, 224))
    for j in range(5): f().save(P / f"mm_{n}_{k}_{L}{j}.png"); roda(13)
    if k == 0:
        v = []
        for _ in range(128): roda(1); v.append(np.asarray(f().convert("L")))
        v = np.stack(v).reshape(128, 28, 8, 32, 8).transpose(0, 1, 3, 2, 4).reshape(128, 28, 32, 64); np.savez_compressed(P / f"mm_{n}_{L}.npz", muda=(v[1:] != v[:-1]).any(-1).sum(0), n=[[len({v[q, a, b].tobytes() for q in range(128)}) for b in range(32)] for a in range(28)])
    r = [pos()]
    for b in LADOS: roda(48, b); roda(20); r.append(pos())
    return r
if __name__ == "__main__" and sys.argv[1] == "s":
    P = Path(sys.argv[2]); n = int(sys.argv[3]); from entra_snes import entra; R = []
    for k, (x, y) in enumerate(json.loads(sys.argv[4])):
        o = entra(0x1F0 + n, x, y)
        if o.u16(0x100) != 0x1F0 + n: R.append(None); continue
        o.roda(240); R.append(mede(P, "s", n, k, lambda q, *b: o.roda(q, *b), o.foto, lambda: (o.u16(0x283), o.u16(0x285))))
    (P / f"mm_{n}_s.json").write_text(json.dumps(R)); sys.exit()
if __name__ == "__main__" and sys.argv[1] == "m":
    import ctypes as C
    P = Path(sys.argv[2]); from pula import *
    import testar as t
    n = int(sys.argv[3])
    ate_o_quarto(); core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); b0 = C.create_string_buffer(tam); core.retro_serialize(b0, C.c_size_t(tam)); R = []
    for k, (x, y) in enumerate(json.loads(sys.argv[4])):
        core.retro_unserialize(b0, C.c_size_t(tam)); d = simb["destino"]
        poke16(d, 0x1F0 + n); poke8(d + 2, 0); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(simb["saindo"], 1); roda(2)
        for _ in range(900):
            if var("cena_atual") == 0x1F0 + n and not var("saindo", u8): break
            roda(1)
        else: R.append(None); continue
        roda(240); R.append(mede(P, "m", n, k, lambda q, *b: roda(q, *b), t.foto, lambda: (var("mundo_x"), var("mundo_y"))))
    (P / f"mm_{n}_m.json").write_text(json.dumps(R)); sys.exit()
if __name__ == "__main__":
    import numpy as np
    from PIL import Image, ImageDraw
    from concurrent.futures import ThreadPoolExecutor
    P = Path(sys.argv[1]); t0 = time.time(); env = dict(os.environ, CTMD_ROM=sys.argv[2], CTMD_SIMB=sys.argv[3]); pt = {n: pontos(n) for n in range(8)}; feitos = list(range(8))
    v_ = sys.argv; sys.argv = ["x", "nada"]; import importlib.util as iu; e_ = iu.spec_from_file_location("jc", Path(__file__).with_name("juiz_cenas.py")); fonte = Path(__file__).with_name("juiz_cenas.py").read_text(encoding="utf-8"); i0 = fonte.index("def compara("); i1 = fonte.index("def julga("); exec(fonte[i0:i1]); sys.argv = v_
    r = lambda a: subprocess.run([sys.executable, "-B", __file__, *a], stdout=open(P / f"mm_saida_{a[0]}{a[2]}.txt", "w"), stderr=subprocess.STDOUT, env=env, cwd=J)
    with ThreadPoolExecutor(8) as ex: list(ex.map(r, [["s", str(P), str(n), json.dumps(pt[n])] for n in range(8)] + [["m", str(P), str(n), json.dumps(pt[n])] for n in feitos]))
    out, fol = [], []
    for n in range(8):
        ab = [json.loads(f.read_text()) if (f := P / f"mm_{n}_{l}.json").exists() else [] for l in "sm"]
        if n not in feitos: out.append(f"mapa {n}: NAO FEITO na nossa ({len(pt[n])} lugares fotografados no SNES)"); continue
        for k, p in enumerate(pt[n]):
            if k >= len(ab[1]) or not ab[0][k] or not ab[1][k]: out.append(f"mapa {n} em {p}: sem medida"); continue
            F = [[np.asarray(Image.open(P / f"mm_{n}_{k}_{l}{j}.png"), np.float32) for j in range(5)] for l in "sm"]; i, j = min(((i, j) for i in range(5) for j in range(5)), key=lambda q: abs(F[0][q[0]][::4, ::4] - F[1][q[1]][::4, ::4]).mean())
            c, d, g, dx, dy = compara(F[0][i], F[1][j], np.zeros((224, 256))); a, b = ab[0][k], ab[1][k]; an = [(L, [a[z + 1][0] - a[z][0], a[z + 1][1] - a[z][1]], [b[z + 1][0] - b[z][0], b[z + 1][1] - b[z][1]]) for z, L in enumerate(LADOS)]
            out.append(f"mapa {n} em {p}: cor {c:.0f}% desenho {d:.0f}% (encaixe {dx},{dy}) posicao {a[0]} x {b[0]}; andar: " + ("igual" if all(x == y for _, x, y in an) else "; ".join(f"{l} {x} x {y}" for l, x, y in an if x != y))); fol.append((n, p, c, d, F[0][i], F[1][j]))
        z = [np.load(P / f"mm_{n}_{l}.npz") for l in "sm"]; A, B = z[0]["muda"], z[1]["muda"]; out.append(f"mapa {n} em {pt[n][0]}: celulas que se mexem: SNES {(A > 0).sum()}, nosso {(B > 0).sum()}; paradas so na nossa {((A > 2) & (B == 0)).sum()}; ritmo diferente (mais de 40%) {((A > 6) & (B > 0) & (abs(A - B) > .4 * A)).sum()}")
    (P / "mapas.txt").write_text("\n".join(out)); print("\n".join(out)); print("%.0f s" % (time.time() - t0)); im = Image.new("RGB", (3 * 522, 4 * 240)); dr = ImageDraw.Draw(im)
    for q, (n, p, c, d, a, b) in enumerate(fol[:12]):
        X, Y = q % 3 * 522, q // 3 * 240; im.paste(Image.fromarray(a.astype("u1")), (X, Y)); im.paste(Image.fromarray(b.astype("u1")), (X + 258, Y)); dr.text((X, Y + 226), f"mapa {n} em {p}: cor {c:.0f}% desenho {d:.0f}%", fill=(255, 255, 0))
    im.save(P / "mapas.png")

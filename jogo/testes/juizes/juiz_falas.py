"""Falas: cada texto das cenas prontas, letra por letra na tela, nos dois consoles, com o tempo de cada pagina.  25/12/2026
python juiz_falas.py PASTA rom.bin symbol.txt [cenas]    (precisa de historia.bin e placar_m.txt do juiz_cenas.py)   -> falas.txt, falas.png (as piores: SNES em cima, nosso embaixo)
Injeta o mesmo comando de fala nos dois; texto = pontos claros da caixa; tempo = quadros ate a ultima letra de cada pagina."""
import os, sys, json, subprocess, time, re, ctypes as C
from pathlib import Path
J = Path(os.environ.setdefault("CTMD_J", str(Path(sys.argv[2]).resolve().parent.parent) if len(sys.argv) > 2 and sys.argv[2].endswith(".bin") and (Path(sys.argv[2]).resolve().parent.parent / "testes").is_dir() else str(__import__('pathlib').Path(__file__).resolve().parents[2])));      # a pasta da ROM medida: a lista de cenas tem de ser a dela
sys.dont_write_bytecode = True; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]
HEROIS = ["Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus"]; letra = lambda c: ord(c) - 65 + 0xA0 if c < "a" else ord(c) - 97 + 0xBA
def usadas(n):
    import roteiros
    from rom import Cena, Roteiro, fala, instrucao
    d, op = {}, {}; r = Cena(n).roteiro; v = roteiros.Traduzido(r, lambda t, k: d.setdefault((t, k), len(d)), lambda a, b: 0, {"na_hora": 1})
    c = list(v.codigo); R = Roteiro(r)
    for p, i in R.cmd.items():                      # qual comando usa cada texto (com escolha ou nao): os traduzidos guardam o numero novo
        if i[0] in (0xBB, 0xC0, 0xC1, 0xC2, 0xC3, 0xC4) and p in v.onde:
            q = v.onde[p]
            if c[q] == i[0]: op.setdefault(c[q + 1] << 8 | c[q + 2], (i[0], c[q + 3] if i[0] in (0xC0, 0xC3, 0xC4) else 0))
    out = []
    for (t, k), i in d.items():
        s = fala(t & 0x3FFFFF, k); w = [int(z, 16) for z in re.findall(r"<W([0-9A-F]{2})>", s)]
        if i in op: out.append((i, t, k, op[i][1] if op[i][0] in (0xC0, 0xC3, 0xC4) else -1, max(w, default=0) + 17 * max(pausas(t, k), default=0), s))
    return out
def pausas(t, k):
    """os codigos 03 n do texto cru: pausa de n x 16 quadros; 03 00 = fecha sozinha [CERTO, medido no SNES]"""
    from rom import ROM, u16
    p = (t & 0x3F0000) + u16((t & 0x3FFFFF) + 2 * k); out = []
    while ROM[p]:
        c = ROM[p]; p += 1
        if c in (1, 2, 0x12): p += 1
        elif c == 3:
            if not ROM[p]: out.append(0); break
            out.append(ROM[p]); p += 1
    return out
def grava(passo, foto, viva, espera, LIM=2600):
    """roda ate a caixa fechar; devolve [(quadro da 1a letra, da ultima, 'A' ou 'auto', mascara)]"""
    import numpy as np
    LIMIAR = 175 - 1.1 * np.arange(96)[:, None]; dentro = 0; limpo = True
    pag, q, ant, muda, ini, maxi, solta = [], 0, None, 0, None, 0, 0; ja = False; cresce = 0; guarda = None
    while q < LIM:
        passo(["A"] if solta else []); solta = max(0, solta - 1); q += 1
        v = viva()
        if q > 12 and not v: break
        dentro = dentro + 1 if v == 2 else 0
        if dentro < 2: continue
        a = np.asarray(foto().convert("L").crop((24, 128, 248, 224))); m = a > LIMIAR; m[:8] = False; m[78:] = False; s = int(m.sum())
        if not limpo:                               # a pagina velha some linha por linha: so conta a nova depois de tudo apagado
            if s > 4: continue
            limpo = True
        if ant is None or (m != ant).any():
            if s < maxi * .5 and guarda is not None: pag.append((ini, cresce, "A" if ja else f"auto {q - cresce}", guarda)); maxi = 0; ini = None; guarda = None; limpo = s <= 4; ant = m; ja = False; muda = q; continue
            muda = q
            if s and ini is None: ini = q
            if s > maxi: cresce = q
            maxi = max(maxi, s); ant = m
            if s and s >= maxi: guarda = m
        elif q - muda == 26 + espera and s: solta = 2; ja = True
        elif q - muda > 200 + espera: break
    if guarda is not None: pag.append((ini, cresce, "A" if ja else f"auto {q - cresce}", guarda))
    return pag, q
def pacote(R):
    import numpy as np
    return [(c, i, q, [(a, b, k, np.packbits(m).tobytes().hex()) for a, b, k, m in pg]) for c, i, (pg, q) in R]
if __name__ == "__main__" and sys.argv[1] == "conta":       # no jogo inteiro: quantos textos tem pausa, e quantos o conversor le errado
    from rom import Cena
    tot, pau, ruim, vis = 0, 0, 0, set()
    for n in range(512):
        try: u = usadas(n)
        except Exception as e: continue
        for i, t, k, esc, w, s in u:
            if (t, k) in vis: continue
            vis.add((t, k)); q = pausas(t, k); tot += 1; pau += bool(q); ruim += bool([z for z in q if z])
    print("textos", tot, "com codigo 03:", pau, "com pausa lida errado:", ruim); sys.exit()
if __name__ == "__main__" and sys.argv[1] == "s":
    from gravar_efeitos import Gravador
    P = Path(sys.argv[2]); g = Gravador(); o = g.o; R = []; o.restaura(g.base)
    for h, nm in enumerate(HEROIS):
        for k in range(6): C.c_uint8.from_address(o.ram + 0x2C23 + 6 * h + k).value = letra(nm[k]) if k < len(nm) else 0
    C.c_uint8.from_address(o.ram + 0x10200).value = 0xBD; g.base = o.estado()
    for c in json.loads(sys.argv[3]):
        for i, t, k, esc, w, s in json.loads((P / f"fa_{c}.json").read_text()):
            o.restaura(g.base); o.roda(2); tt = t | 0xC00000; g.manda(0xB8, tt & 255, tt >> 8 & 255, tt >> 16 & 255, *((0xC4, k, esc) if esc >= 0 else (0xC2, k)))
            R.append((c, i, grava(lambda b: o.roda(1, *b), o.foto, lambda: (o.u8(0x129) != 0) + (6 <= o.u8(0x129) <= 12), w)))
    (P / f"fa_s{sys.argv[4]}.json").write_text(json.dumps(pacote(R))); sys.exit()
if __name__ == "__main__" and sys.argv[1] == "m":
    import ctypes as C
    P = Path(sys.argv[2]); from pula import *
    import testar as t
    nc = [[k for k in simb if k.split(".")[0] == z] for z in ("corte_on", "corte_off")]; inteira = lambda: not (nc[0] and nc[1]) or t.u16(simb[nc[1][0]]) - t.u16(simb[nc[0][0]]) >= 78      # a caixa que o video mostra, nao a que o jogo ja pediu: numa cena lenta sao 1 ou 2 quadros de diferenca (27/12/2026)
    S = simb; ate_o_quarto(); core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); b0 = C.create_string_buffer(tam); core.retro_serialize(b0, C.c_size_t(tam)); hist = (P / "historia.bin").read_bytes(); onde_ = json.loads((P / "fa_onde.json").read_text()); R = []
    for c in json.loads(sys.argv[3]):
        core.retro_unserialize(b0, C.c_size_t(tam)); d = S["destino"]; x, y = onde_[str(c)]
        for i, b in enumerate(hist): poke8(S["mem"] + i, b)
        for h, nm in enumerate(HEROIS):
            for k in range(6): poke8(S["nome_heroi"] + 6 * h + k, letra(nm[k]) - 0xA0 if k < len(nm) else 255)
        poke16(d, c); poke8(d + 2, 0); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(S["saindo"], 1); roda(2)
        for _ in range(900):
            if var("cena_atual") == c and not var("saindo", u8): break
            roda(1)
        else: print("nao entrou", c); continue
        roda(20)
        for _ in range(1500):
            if not var("fala_estado", u8) and not var("brilho", u8) in (0,): break
            roda(2, "A"); roda(6)
        O, T, n = S["obj"], var("tam_obj"), len(range(8)); lug = S["item_qtd"]; B = 64
        b1 = C.create_string_buffer(tam); core.retro_serialize(b1, C.c_size_t(tam))
        from rom import Cena, Roteiro
        nob = Roteiro(Cena(c).roteiro).n
        for i, _, _, esc, w, s in json.loads((P / f"fa_{c}.json").read_text()):
            cg = [0xC4, i >> 8, i & 255, esc, 0xB2] if esc >= 0 else [0xC2, i >> 8, i & 255, 0xB2]; b = O; b2 = C.create_string_buffer(tam)
            for mais in range(8):                       # desde a 1.0.3 o motor nao para no fim de cada quadro: no meio de uma conta com o personagem 0, o que se escreve nele se perde. Confere, e tenta 1 quadro depois
                core.retro_unserialize(b1, C.c_size_t(tam)); roda(mais)
                for k in range(nob): poke8(O + T * k + 20, 1)
                for k, v in enumerate(cg): poke8(lug + B + k, v)
                poke8(S["mem"] + 0x200, 0xBD); ptr = 0xE0FF0000 | lug
                for k in range(4): poke8(S["cod"] + k, ptr >> (24 - 8 * k))
                for k, v in ((20, 0), (21, 0), (42, B >> 8), (43, B), (16, 0), (23, 0), (27, 0), (19, 1)): poke8(b + k, v)
                core.retro_serialize(b2, C.c_size_t(tam)); roda(6); pegou = var("fala_estado", u8) != 0; core.retro_unserialize(b2, C.c_size_t(tam))
                if pegou: break
            R.append((c, i, grava(lambda b: roda(1, *b), t.foto, lambda: (var("fala_estado", u8) != 0) + (2 <= var("fala_estado", u8) <= 4 and inteira()), w)))
    (P / f"fa_m{sys.argv[4]}.json").write_text(json.dumps(pacote(R))); sys.exit()
if __name__ == "__main__":
    import numpy as np
    from PIL import Image, ImageDraw
    from concurrent.futures import ThreadPoolExecutor
    P = Path(sys.argv[1]); t0 = time.time(); env = dict(os.environ, CTMD_ROM=sys.argv[2], CTMD_SIMB=sys.argv[3]); onde = {}
    for l in (P / "placar_m.txt").read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"cena (\d+) em (\d+),(\d+):", l)
        if m: onde.setdefault(int(m[1]), [int(m[2]), int(m[3])])
    cen = [int(c) for c in sys.argv[4].split(",")] if len(sys.argv) > 4 else sorted(onde); (P / "fa_onde.json").write_text(json.dumps(onde)); tot = {}; TX = {}
    for c in cen:
        u = usadas(c); (P / f"fa_{c}.json").write_text(json.dumps(u)); tot[c] = len(u); TX.update({(c, i[0]): i[5] for i in u})
    cen = [c for c in cen if tot[c]]; print("cenas", len(cen), "textos", sum(tot.values())); N = 4; g = [[] for _ in range(N)]
    for c in sorted(cen, key=lambda c: -tot[c]): min(g, key=lambda z: sum(tot[k] for k in z)).append(c)
    r = lambda a: subprocess.run([sys.executable, "-B", __file__, *a], stdout=open(P / f"fa_saida_{a[0]}{a[3]}.txt", "w"), stderr=subprocess.STDOUT, env=env, cwd=J)
    with ThreadPoolExecutor(8) as ex: list(ex.map(r, [[l, str(P), json.dumps(z), str(k)] for k, z in enumerate(g) for l in "sm"]))
    d = {l: {(c, i): (q, pg) for k in range(N) if (P / f"fa_{l}{k}.json").exists() for c, i, q, pg in json.loads((P / f"fa_{l}{k}.json").read_text())} for l in "sm"}
    tela = lambda h: np.unpackbits(np.frombuffer(bytes.fromhex(h), np.uint8))[:96 * 224].reshape(96, 224).astype(bool); L, ruins, ritmo = [], [], []; ok = 0
    for k in sorted(d["s"]):
        if k not in d["m"]: L.append(f"cena {k[0]} texto {k[1]}: sem medida na nossa"); continue
        a, b = d["s"][k][1], d["m"][k][1]; erro = []
        a, b = [[p for z, p in enumerate(v) if not (z == 0 and p[2][0] == "a" and int(p[2][5:]) <= 3)] for v in (a, b)]      # primeira "pagina" que some em ate 3 quadros e brilho do cenario visto antes de a caixa abrir (cena 85, 27/12/2026), nao texto
        if len(a) != len(b): erro.append(f"paginas {len(a)} x {len(b)}")
        for z, (p, q) in enumerate(zip(a, b)):
            A, B = tela(p[3]), tela(q[3]); dif = min(int((np.roll(A, (dy, dx), (0, 1)) ^ B).sum()) for dy in range(-2, 3) for dx in range(-2, 3)); 
            if dif > .06 * max(60, A.sum()): erro.append(f"pagina {z + 1}: {dif} pontos de {int(A.sum())}"); ruins.append((dif, k, z, A, B))
            if p[2][0] != q[2][0] or p[2][0] == 'a' and abs(int(p[2][5:]) - int(q[2][5:])) > 8: erro.append(f"pagina {z + 1}: passa {p[2]} x {q[2]}")
            ritmo.append((p[1] - p[0], q[1] - q[0], p[0] - (a[z - 1][1] if z else 0), q[0] - (b[z - 1][1] if z else 0), k, z))
        if erro: L.append(f"cena {k[0]} texto {k[1]}: " + "; ".join(erro) + "  | " + TX[k][:90])
        else: ok += 1
    R = np.array([x[:4] for x in ritmo], float).reshape(-1, 4); cab = [f"textos iguais: {ok} de {len(d['s'])}", f"quadros por pagina, SNES x nosso (media): escrever {R[:, 0].mean():.1f} x {R[:, 1].mean():.1f}; abrir/virar {R[:, 2].mean():.1f} x {R[:, 3].mean():.1f}",
        "paginas com tempo de escrita diferente em mais de 3 quadros: %d de %d" % ((abs(R[:, 0] - R[:, 1]) > 3).sum(), len(R))] + ["  cena %d texto %d pagina %d: %d x %d" % (*x[4], x[5] + 1, x[0], x[1]) for x in sorted(ritmo, key=lambda x: -abs(x[0] - x[1]))[:12]]
    (P / "falas.txt").write_text("\n".join(cab + L), encoding="utf-8"); print("\n".join(cab + L[:40])); print("%.0f s" % (time.time() - t0)); ruins.sort(key=lambda x: -x[0]); im = Image.new("RGB", (4 * 232, 5 * 214)); dr = ImageDraw.Draw(im)
    for i, (dif, k, z, A, B) in enumerate(ruins[:20]):
        X, Y = i % 4 * 232, i // 4 * 214; im.paste(Image.fromarray(A.astype("u1") * 255), (X, Y)); im.paste(Image.fromarray(B.astype("u1") * 255), (X, Y + 98)); dr.text((X, Y + 197), f"cena {k[0]} texto {k[1]} pag {z + 1}: {dif}", fill=(255, 255, 0))
    im.save(P / "falas.png")

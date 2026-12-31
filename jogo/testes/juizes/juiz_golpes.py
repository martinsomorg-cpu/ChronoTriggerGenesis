"""Golpes: a mesma luta (cena 132, 2 Naga-ettes e 2 Henches), o mesmo grupo e os mesmos botoes nos dois consoles, golpe por golpe.  25/12/2026
python juiz_golpes.py PASTA rom.bin symbol.txt [golpes]   -> golpes.txt, golpe_NOME.png (SNES em cima, nosso embaixo)
Mede: quando o golpe acaba, quando cada um perde ou ganha vida, e a imagem a cada 2 quadros (celulas de 8 x 8 longe do SNES, alem do que ja muda parado)."""
import os, sys, json, subprocess, time
from pathlib import Path
J = Path(os.environ.setdefault("CTMD_J", str(Path(sys.argv[2]).resolve().parent.parent) if len(sys.argv) > 2 and sys.argv[2].endswith(".bin") and (Path(sys.argv[2]).resolve().parent.parent / "testes").is_dir() else str(__import__('pathlib').Path(__file__).resolve().parents[2])));      # a pasta da ROM medida: a lista de cenas tem de ser a dela
sys.dont_write_bytecode = True; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]
D_, CENA, POS, QUANTOS = "DOWN", 132, (8, 61), int(os.environ.get("QUADROS", 520))      # 440 cortava o golpe seguinte do inimigo, que cai no quadro 439 do SNES
# nome: (grupo, vaga de quem usa, linha do menu 0 Att 1 Tech 2 Item, posicao na lista, vagas prontas junto)
GOLPES = dict(ataque_crono=((0, 1, 2), 0, 0, 0, ()), ataque_marle=((0, 1, 2), 1, 0, 0, ()), ataque_lucca=((0, 1, 2), 2, 0, 0, ()), ataque_frog=((0, 4, 2), 1, 0, 0, ()), cyclone=((0, 1, 2), 0, 1, 0, ()), slash=((0, 1, 2), 0, 1, 1, ()),
              aura=((0, 1, 2), 1, 1, 0, ()), provoke=((0, 1, 2), 1, 1, 1, ()), flame_toss=((0, 1, 2), 2, 1, 0, ()), hypno_wave=((0, 1, 2), 2, 1, 1, ()), slurp=((0, 4, 2), 1, 1, 0, ()), slurp_cut=((0, 4, 2), 1, 1, 1, ()),
              lightning=((0, 1, 2), 0, 1, 2, ()), ice=((0, 1, 2), 1, 1, 2, ()), fire=((0, 1, 2), 2, 1, 2, ()), water=((0, 4, 2), 1, 1, 2, ()),
              item=((0, 1, 2), 0, 2, 0, ()))
# qualquer tecnica pelo numero dela (rom, C0:C15C4), as duplas e triplas tambem: tNN = Crono, Marle e Lucca; tNN_g = o grupo (t43_042 = Crono, Frog e Lucca); tNN_g_v = quem usa. Escolhe a 3a tecnica da lista (um inimigo) e troca o numero
# e os parceiros na fila (93F3 e 93F4), a mesma nos dois consoles
def tec(n):
    a = n[1:].split('_'); g = tuple(int(c) for c in a[1]) if len(a) > 1 else (0, 1, 2); v = int(a[2]) if len(a) > 2 else 0; return (g, v, 1, 2 if g[v] < 5 else 0, tuple(k for k in range(3) if k != v))
for n_ in ','.join(sys.argv[1:]).split(','):
    if n_[:1] == 't' and len(n_) > 2 and all(c in '0123456789ABCDEF' for c in n_[1:3]): GOLPES[n_] = tec(n_)
for k in range(4): GOLPES[f"inimigo_{k}"] = ((0, 1, 2), 3 + k, -1, 0, ())
def corre(le, poe, roda, foto, nome, P, L):
    import numpy as np
    gr, vaga, linha, idx, juntos = GOLPES[nome]; w = lambda a: le(a) | le(a + 1) << 8; g = lambda: np.asarray(foto().convert("RGB").crop((0, 0, 256, 224)).resize((128, 112), 4), np.uint8)
    for k in range(400):
        if le(0x96F5) == 1 and le(0x96F5 + 3) == 1 and w(0x5E30) and le(0x95D5) in (0, 1, 2, 255): break
        roda(1)
    else: return dict(erro="a luta nao abriu", est=[le(0x96F5 + k) for k in range(8)] + [le(0x95D5)])
    def segura(solto=()):
        for k in range(7):
            if k not in solto: poe(0xAFAB + k, 250)
    def vida():
        for k in range(7):
            v = 300 if k < 3 else 2000
            for a, z in ((0x5E30, v - 100 * (k < 3)), (0x5E32, v)): poe(a + 0x80 * k, z & 255); poe(a + 1 + 0x80 * k, z >> 8)
        for k in range(3): poe(0x5E34 + 0x80 * k, 40); poe(0x5E35 + 0x80 * k, 0); poe(0x5E36 + 0x80 * k, 40); poe(0x5E37 + 0x80 * k, 0)
    vida(); passos = []; solto = {vaga}
    if linha >= 0:
        for q in range(300):            # ate a janela do dono do golpe estar aberta; o Y passa a vez para outro heroi
            segura(solto); [poe(0xAFAB + k, 1) for k in solto if le(0xAFAB + k) > 3]; roda(1)
            if le(0x95D5) == vaga and q > 30: break
            if q % 30 == 29 and le(0x95D5) in (0, 1, 2): roda(3, "TROCA")
        else: return dict(erro="menu nao abriu", ativo=le(0x95D5), atb=[le(0xAFAB + k) for k in range(7)])
        def anda(n):
            for _ in range(n): segura(solto); roda(1)
        solto |= set(juntos); [poe(0xAFAB + k, 1) for k in juntos]; anda(40); vida()
        T_ = int(nome[1:3], 16) if nome[:1] == 't' and nome[1:3].strip('0123456789ABCDEF') == '' else 0; ps = [k for k in range(3) if k != vaga]; par = 0xFF if T_ < 0x39 else 0xF0 | next(k for k in ps if k in juntos) if T_ < 0x66 else ps[0] | ps[1] << 4
        def troca():
            if T_ and w(0x93EE + 7 * vaga) & 0x2040 == 0x2040 and le(0x93F4 + 7 * vaga) != T_:
                poe(0x93F3 + 7 * vaga, par); poe(0x93F4 + 7 * vaga, T_)
        def anda(n):
            for _ in range(n): troca(); segura(solto); roda(1)
        for b in [D_] * linha + ["A"] + [D_] * idx + ["A", "A"][: 2 if linha else 1]:
            for _ in range(3): roda(1, b); troca()
            anda(14); passos.append(g())
    else: poe(0xAFAB + vaga, 1)
    F, V = [], [[w(0x5E30 + 0x80 * k) for k in range(7)]]; ev = []; O = []
    for q in range(QUANTOS):
        segura({vaga} if linha < 0 else ()); roda(1); v = [w(0x5E30 + 0x80 * k) for k in range(7)]
        ev += [(q, k, v[k] - V[-1][k]) for k in range(7) if v[k] != V[-1][k]]; V.append(v); O.append([(le(0x1D0C + k), le(0x1D23 + k)) for k in range(7)])
        if q % 2 == 0: F.append(g())
    np.savez_compressed(P / f"go_{nome}_{L}.npz", F=np.stack(F), passos=np.stack(passos) if passos else np.zeros((0, 112, 128, 3), np.uint8)); longe = [max((x[k] for x in O[:(ev[0][0] + 1 if ev else 200)]), key=lambda z: abs(z[0] - O[0][k][0]) + abs(z[1] - O[0][k][1])) for k in range(7)]      # ate onde cada um vai antes do dano: de onde ele bate
    return dict(ini=O[0], longe=longe, ev=ev, mp=[w(0x5E34 + 0x80 * k) for k in range(3)])
if __name__ == "__main__" and sys.argv[1] == "s":
    import ctypes as C
    P = Path(sys.argv[2]); from entra_snes import entra; R = {}; base = {}
    for nome in sys.argv[3].split(","):
        gr = GOLPES[nome][0]
        if gr not in base:
            o = entra(CENA, *POS, gr); poe = lambda e, v: setattr(C.c_uint8.from_address(o.ram + e), "value", v & 255)
            for h in range(7): poe(0x2830 + h, 2); poe(0x2837 + h, 0xE0)
            for i in range(512): poe(0x2400 + i, 0)
            poe(0x2400, 0xBD); poe(0x2500, 9)
            for k in range(700):
                o.roda(1, "UP")
                if o.u8(0x96F5) == 1 and o.u8(0x96F8) == 1: break
            base[gr] = o, o.estado()
            if sys.argv[4] == "1" and gr == (0, 1, 2): (P / "go_ini.json").write_text(json.dumps([o.u8(0x2600 + i) for i in range(610)]))
        o, e = base[gr]; o.restaura(e); poe = lambda e, v, o=o: setattr(C.c_uint8.from_address(o.ram + e), "value", v & 255)
        R[nome] = corre(o.u8, poe, lambda n, *b: o.roda(n, *["Y" if x == "TROCA" else x for x in b]), o.foto, nome, P, "s"); (P / f"go_{nome}_s.json").write_text(json.dumps(R[nome]))
    sys.exit()
if __name__ == "__main__" and sys.argv[1] == "m":
    import ctypes as C
    P = Path(sys.argv[2]); nomes = sys.argv[3].split(","); sys.argv = ["x", "nada"]; import luta as Lu; from luta import t, s8, sp, simb, poke8, u8, var, roda, entra, ate_o_quarto
    fic = json.loads((P / "go_ini.json").read_text()); base = {}; core = t.core; core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); t.BOT.update(L=10, X=9, Y=2); core.retro_set_controller_port_device(0, 0x201)
    ate_o_quarto(); b0 = C.create_string_buffer(tam); core.retro_serialize(b0, C.c_size_t(tam))
    for nome in nomes:
        gr = GOLPES[nome][0]
        if gr not in base:
            core.retro_unserialize(b0, C.c_size_t(tam))
            for i, k in enumerate(gr): poke8(simb["grupo"] + i, k)
            for i, v in enumerate(fic): poke8(simb["regras_fica"] + 609 - i, v)
            for i in range(256): poke8(simb["item_num"] + i, 0xBD * (i == 0)); poke8(simb["item_qtd"] + i, 9 * (i == 0))
            entra(CENA, *POS, 0); roda(60)
            for k in range(700):
                roda(1, "UP")
                if var("em_batalha", u8): break
            for k in range(600):
                roda(1)
                if s8(0x96F5) == 1 and s8(0x96F8) == 1: break
            b = C.create_string_buffer(tam); core.retro_serialize(b, C.c_size_t(tam)); base[gr] = b
        core.retro_unserialize(base[gr], C.c_size_t(tam)); a0 = var("atrasos"); r = corre(s8, lambda a, v: sp(a, v & 255), lambda n, *b: roda(n, *["Y" if x == "TROCA" else x for x in b]), t.foto, nome, P, "m"); r["atrasos"] = var("atrasos") - a0; (P / f"go_{nome}_m.json").write_text(json.dumps(r))
    sys.exit()
if __name__ == "__main__":
    import numpy as np
    from PIL import Image, ImageDraw
    from concurrent.futures import ThreadPoolExecutor
    P = Path(sys.argv[1]); t0 = time.time(); env = dict(os.environ, CTMD_ROM=sys.argv[2], CTMD_SIMB=sys.argv[3]); quais = sys.argv[4].split(",") if len(sys.argv) > 4 else list(GOLPES)
    for n in quais:
        for l in "sm":
            for f in (P / f"go_{n}_{l}.json", P / f"go_{n}_{l}.npz"): f.exists() and f.unlink()
    r = lambda a: subprocess.run([sys.executable, "-B", __file__, *a], stdout=open(P / f"go_saida_{a[0]}{a[3]}.txt", "w"), stderr=subprocess.STDOUT, env=env, cwd=J)
    r(["s", str(P), "ataque_crono", "1"]); qa = [n for n in quais if GOLPES[n][0] == (0, 1, 2)]; g = [z for z in [qa[i::3] for i in range(3)] + [[n for n in quais if n not in qa]] if z]       # um grupo so por processo: dois emuladores do SNES no mesmo processo se misturam
    with ThreadPoolExecutor(8) as ex: list(ex.map(r, [[l, str(P), ",".join(z), f"p{k}"] for k, z in enumerate(g) for l in "sm"]))
    cel = lambda F: F[:, :112, :128].reshape(len(F), 28, 4, 32, 4, 3).astype(np.float32).mean((2, 4)); out = []
    for n in quais:
        j = {l: json.loads(f.read_text()) if (f := P / f"go_{n}_{l}.json").exists() else dict(erro="parou") for l in "sm"}
        if any("erro" in j[l] for l in "sm"): out.append(f"{n}: SEM MEDIDA  SNES {j['s'].get('erro', 'ok')} | nosso {j['m'].get('erro', 'ok')} {j['s'] if 'erro' in j['s'] else ''}{j['m'] if 'erro' in j['m'] else ''}"); continue
        a, b = [np.load(P / f"go_{n}_{l}.npz") for l in "sm"]; A, B = cel(a["F"])[:, 6:], cel(b["F"])[:, 6:]      # sem a janela de cima
        d = np.stack([np.min([(np.abs(A[q] - B[min(max(q + z, 0), len(B) - 1)]).max(-1) > 40).mean() for z in range(-5, 6)]) for q in range(len(A))]) * 100
        ma, mb = [np.array([(np.abs(X[q] - X[-1]).max(-1) > 40).mean() for q in range(len(X))]) * 100 for X in (A, B)]; fim = [int(np.flatnonzero(m > 1.5).max(initial=0)) * 2 for m in (ma, mb)]
        lg = [(k, *[tuple(j[l]['longe'][k]) for l in 'sm']) for k in range(7) if any(sum(abs(u - v) for u, v in zip(j[l]['ini'][k], j[l]['longe'][k])) > 10 for l in 'sm')]; mal = [x for x in lg if sum(abs(u - v) for u, v in zip(x[1], x[2])) > 12]
        ev = [[(q, k, v) for q, k, v in j[l]["ev"]][:6] for l in "sm"]; out.append(f"{n}: imagem longe do SNES: media {d.mean():.1f}% pior {d.max():.0f}% (quadro {int(d.argmax()) * 2}); acaba em {fim[0]} x {fim[1]}; tela mexida no pico {ma.max():.0f}% x {mb.max():.0f}%; vida (quadro, quem, quanto) {ev[0]} x {ev[1]}; atrasos nossos {j['m'].get('atrasos')}; de onde bate (quem, SNES, nosso) {lg}{' LUGAR ERRADO' if mal else ''}")
        im = Image.new("RGB", (12 * 130, 2 * 114 + 12)); fi = max(fim) // 2 + 4
        for z in range(12):
            q = min(z * max(fi, 12) // 12, len(a["F"]) - 1); im.paste(Image.fromarray(a["F"][q]), (z * 130, 0)); im.paste(Image.fromarray(b["F"][q]), (z * 130, 114)); ImageDraw.Draw(im).text((z * 130, 228), f"{n if not z else ''} {q * 2}", fill=(255, 255, 0))
        im.save(P / f"golpe_{n}.png")
    (P / "golpes.txt").write_text("\n".join(out)); print("\n".join(out)); print("%.0f s" % (time.time() - t0))

"""Menus e lojas: os mesmos botoes nos dois consoles, com o mesmo grupo, itens, fichas e ouro, tela por tela.  25/12/2026
python juiz_menus.py PASTA rom.bin symbol.txt [so estas,sequencias]   -> PASTA/menus.txt, menus_N.png (SNES | nosso, celulas diferentes em vermelho)
Compara a tela (celula de 8 x 8) e a memoria (itens, quantidades, ouro, fichas, grupo) depois de cada botao."""
import os, sys, json, subprocess, time
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.dont_write_bytecode = True; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]
D_, U, L, R = "DOWN", "UP", "LEFT", "RIGHT"
SEQ = {"barra": [R] * 6, "status": ["A", D_, D_, U, "B"], "equipa": ["A", "A", D_, D_, D_, U, U, "A", D_, "A", "B", "B"], "troca_arma": ["A", "A", "A", D_, "A", "B", "B"],
       "itens": [R, "A", D_, D_, D_, "B", R, L, "A"], "usa": [R, "A", "A", D_, "A", "B", "B"], "organiza": [R, "A", "B", R, "A", "B"], "tecnicas": [R, R, "A", "A", D_, "B", D_, "A", D_, "B", "B"],
       "config": [R, R, R, "A", D_, R, D_, R, D_, R, D_, R, "B"], "troca": [R, R, R, R, "A", D_, "A", D_, "A", "B"], "salva": [R] * 5 + ["A", "B"], "fecha": ["B"]}
for k in range(24): SEQ["loja%02d" % k] = ["A", D_, D_, "A", "A", "B", "B", R, "A", D_, "A", "A", "B", "B"] if k < 3 else ["A", D_, D_, D_, "B", "B"]
for k in (0, 1, 3): SEQ["nome%d" % k] = ["A", R, "A", D_, "A", "B", "START", "B", U, L, "A", "START", "A"]
SEQ["hist0"] = ["A", D_, "A", "B", "RIGHT"]; SEQ["hist1"] = [D_, "A", "A", "B", "B"]
SEQ.update({"cura": [R, R, "A", D_, "A", "A", "A", "B", "B"], "dupla": [R, R, "A", D_, R, "A", D_, D_, D_, "A"], "tripla": [R, R, "A", R, R, "A", D_, D_, D_, D_], "hist2": [D_, U, "A", D_, "A"]})
PEDRAS = {"pedra%d" % k: g for k, g in enumerate(((1, 2, 6), (2, 3, 6), (3, 4, 5), (1, 2, 5), (1, 3, 4), (0, 1, 2)))}     # quem usa cada pedra; o ultimo grupo nao usa nenhuma
SEQ.update({n: ["B"] for n in PEDRAS})
def muda(nome):         # o que muda na memoria so para esta sequencia: [(endereco do SNES, valor)]
    r = []
    if nome in ("dupla", "tripla") or nome in PEDRAS: r += [(0x2830 + h, 8) for h in range(7)] + [(0x2837 + h, 0xFF) for h in range(0x1E)] + [(0x2607 + 0x50 * h + k, 60) for h in range(3) for k in (0, 2)]
    if nome in PEDRAS: r += [(0x262A + 0x50 * h, 0xAE + h % 5) for h in range(7)]
    g = (1, 3, 4, 5, 2, 6, 0) if nome == "hist2" else PEDRAS.get(nome)          # a troca de grupo que a historia abre (comando C8 00), com os sete
    return r + ([(0x2980 + i, v) for i, v in enumerate((tuple(g) + (255,) * 9)[:9])] if g else [])
CMD = lambda nome: 0x100 if nome == "hist2" else 0x80 + int(nome[4:]) if nome.startswith("loja") else 0xC0 + int(nome[4:]) if nome.startswith("nome") else 0x100 + 0x40 * int(nome[4:]) if nome.startswith("hist") else 0      # hist0 = C8 00 (troca), hist1 = C8 40 (salvar)
ITENS = [(0x01, 1), (0xBD, 9), (0x02, 1), (0xBE, 5), (0x5C, 2), (0x7C, 1), (0xC4, 3), (0x95, 1), (0x12, 1), (0xBF, 2), (0xC6, 4), (0x5D, 1), (0x7D, 2), (0x96, 1), (0xC7, 1), (0x1F, 1)]
N = 610
def espera(n): return 70 if n < 0 else 78
if sys.argv[1] == "s":
    import ctypes as C
    from gravar_efeitos import Gravador
    P = Path(sys.argv[2]); g = Gravador(); o = g.o; o.restaura(g.base); o.roda(2); u = o.u8
    def poe(e, v): C.c_uint8.from_address(o.ram + e).value = v & 255
    for i in range(512): poe(0x2400 + i, 0)
    for i, (a, b) in enumerate(ITENS): poe(0x2400 + i, a); poe(0x2500 + i, b)
    for i, v in enumerate((0x39, 0x30, 0)): poe(0x2C53 + i, v)
    for i, v in enumerate((0, 1, 2)): poe(0x2980 + i, v)
    for h in range(3): poe(0x2603 + 0x50 * h, 40 + h); poe(0x2830 + h, 3); poe(0x2837 + h, 0xE0)
    base = o.estado(); est = lambda: dict(itens=[u(0x2400 + i) for i in range(512)], ouro=[u(0x2C53 + i) for i in range(3)], ficha=[u(0x2600 + i) for i in range(N)], grupo=[u(0x2980 + i) for i in range(3)])
    (P / "menu_ini.json").write_text(json.dumps(dict(est(), nomes=[[u(0x2C23 + 6 * h + i) for i in range(5)] for h in range(7)])))
    for nome in sys.argv[3].split(","):
        o.restaura(base); T = []
        for a, v in muda(nome): poe(a, v)
        if CMD(nome): g.manda(0xC8, CMD(nome) & 255)
        else: o.roda(3, "X")
        for k, b in enumerate([None] + SEQ[nome]):
            if b: o.roda(3, b)
            o.roda(espera(k - 1) + (60 if k == 0 else 0))
            for j in range(3): o.foto().convert("RGB").crop((0, 0, 256, 224)).save(P / f"me_{nome}_{k}_s{j}.png"); o.roda(7)
            T.append(dict(est(), mapas=[bytes(u(b + i) for i in range(0x800)).hex() for b in (0x2E00, 0x3600, 0x3E00)]))
        (P / f"me_{nome}_s.json").write_text(json.dumps(T))
    sys.exit()
if sys.argv[1] == "m":
    import ctypes as C
    P = Path(sys.argv[2]); from pula import *
    import testar as t, roteiros
    from rom import Cena, Roteiro, instrucao
    t.BOT.update(X=10); core.retro_set_controller_port_device(0, 0x201); ini = json.loads((P / "menu_ini.json").read_text()); S = simb; ate_o_quarto(); entra(5, 43, 30, 0); roda(200)
    fic = S["regras_fica"] + t.__dict__.get("FIC", 0)
    import re; FICA = int(re.search(r"#define\s+REGRAS_FICA\s+(\d+|0x[0-9A-Fa-f]+)", (J / "src/regras.h").read_text(encoding="utf-8", errors="replace") + (J / "src/regras_dados.h").read_text(encoding="utf-8", errors="replace") if (J / "src/regras_dados.h").exists() else (J / "src/regras.h").read_text(encoding="utf-8", errors="replace")).group(1), 0)
    f_ = lambda i: S["regras_fica"] + FICA - 1 - i
    for i, v in enumerate(ini["itens"]): poke8(S["item_num" if i < 256 else "item_qtd"] + (i & 255), v)
    for i, v in enumerate(ini["ouro"]): poke8(S["ouro"] + 3 - i, v)
    for i, v in enumerate(ini["ficha"]): poke8(f_(i), v)
    for i, v in enumerate(ini["grupo"]): poke8(S["grupo"] + i, v)
    for h in range(7):
        for i, v in enumerate(ini["nomes"][h]): poke8(S["nome_heroi"] + 6 * h + i, v - 0xA0 if v >= 0xA0 and v != 0xEF else 255)
    core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); base = C.create_string_buffer(tam); core.retro_serialize(base, C.c_size_t(tam))
    pag = lambda a: (u16((u32(S["pagina"]) & 0xFFFF) + 2 * (a >> 8)) - (a & 255)) & 0xFFFF
    def est():
        if not u8(S["menu_aberto"]): return est_fora()
        z = lambda a, n: [u8(pag(a + i)) for i in range(n)]
        return dict(itens=z(0x2400, 512), ouro=z(0x2C53, 3), ficha=z(0x2600, 512) + est_fora()['ficha'][512:], grupo=z(0x2980, 3))
    est_fora = lambda: dict(itens=[u8(S["item_num" if i < 256 else "item_qtd"] + (i & 255)) for i in range(512)], ouro=[u8(S["ouro"] + 3 - i) for i in range(3)], ficha=[u8(f_(i)) for i in range(N)], grupo=[u8(S["grupo"] + i) for i in range(3)])
    def loja(n):            # o comando C8 num roteiro da cena, como em testes/juiz_comandos.py
        d = bytes([0xC8, n, 0xB2]); cmds, p = {}, 0
        while p < len(d): i = instrucao(d, p); cmds[p] = i; p += len(i)
        class Q:
            def __init__(s, k): s.n, s.cmd, s.funcoes, s.dados = 1, dict(cmds), [], d
            alvo = staticmethod(Roteiro.alvo)
        v = roteiros.Roteiro; roteiros.Roteiro = Q
        try: cg = list(roteiros.Traduzido(0, lambda a, b: 0, lambda a, b: 0, {"na_hora": 1}).codigo)
        finally: roteiros.Roteiro = v
        lug = (u32(S["cob"]) & 0xFFFF) + 5600; B = 64
        for i, v in enumerate(cg): poke8(lug + B + i, v)
        ptr = (u32(S["cob"]) & 0xFFFF0000) | lug
        for k in range(4): poke8(S["cod"] + k, ptr >> (24 - 8 * k))
        O, T = S["obj"], var("tam_obj")
        for i in range(Roteiro(Cena(5).roteiro).n): poke8(O + T * i + 20, 1)
        b = O + T * 9
        global tira; ro = Path(sys.argv[1] if 0 else os.environ['CTMD_ROM']).read_bytes()[:0xFFF00]
        def tira():
            pc = 2; o = ro.index(bytes(cg[pc:])); ptr = o - pc - B; print('est pc', cg, hex(o), file=sys.stderr)
            for k in range(4): poke8(S['cod'] + k, ptr >> (24 - 8 * k) & 255)
        for k, v in ((20, 0), (21, 0), (42, B >> 8), (43, B), (16, 0), (23, 0), (27, 0), (19, 1)): poke8(b + k, v)
    for nome in sys.argv[3].split(","):
        core.retro_unserialize(base.raw, C.c_size_t(tam)); roda(2); T = []
        for a, v in muda(nome): poke8(f_(a - 0x2600) if a < 0x2980 else S["grupo"] + a - 0x2980 if a < 0x2983 else S["reserva"] + a - 0x2983, v)
        if CMD(nome): loja(CMD(nome) & 255)
        else: roda(3, "X")
        for k, b in enumerate([None] + SEQ[nome]):
            if b: roda(3, b)
            roda(espera(k - 1) + (60 if k == 0 else 0))
            if CMD(nome) and not k: tira()
            for j in range(3): t.foto().convert("RGB").crop((0, 0, 256, 224)).save(P / f"me_{nome}_{k}_m{j}.png"); roda(7)
            T.append(est()); q0 = u32(S["vtimer"]); roda(6); T[-1]["travou"] = u32(S["vtimer"]) == q0 or not u8(S["brilho"])      # a cena tem de voltar viva e acesa depois do menu
            if u8(S["menu_aberto"]):           # os mapas da memoria (o texto escrito) e a tela desenhada de novo, do zero: as celulas tem de dar o mesmo desenho
                T[-1]["mapas"] = [bytes(u8(pag(b + i)) for i in range(0x800)).hex() for b in (0x2E00, 0x3600, 0x3E00)]
                def chaves():
                    a, g = u32(S["nome_a"]) & 0xFFFF, u32(S["G"]) & 0xFFFF; v = [u16(a + 2 * i) for i in range(896)]; return [(x & 0xF800, u32(g + 4 * ((x & 0x7FF) - 1))) if x & 0x7FF else 0 for x in v]
                a = chaves(); poke8(S["menu_refaz"], 1); roda(100); z = chaves(); T[-1]["velhas"] = sum(x != y and not (y and not y[1]) and not (x and not x[1]) for x, y in zip(a, z))      # chave 0 = a lista de desenhos prontos foi esvaziada no meio (tela do nome)
        (P / f"me_{nome}_m.json").write_text(json.dumps(T))
    sys.exit()
import numpy as np
from PIL import Image, ImageDraw
from concurrent.futures import ThreadPoolExecutor
def celulas(a, b):
    c = lambda X: X.reshape(28, 8, 32, 8, 3).transpose(0, 2, 1, 3, 4); A, B = c(a), c(b); cor = np.abs(A.mean((2, 3)) - B.mean((2, 3))).max(-1) > 40; ga, gb = A.mean(-1), B.mean(-1); sa, sb = ga.std((2, 3)), gb.std((2, 3))
    r = ((ga - ga.mean((2, 3), keepdims=True)) * (gb - gb.mean((2, 3), keepdims=True))).mean((2, 3)) / (sa * sb + 1e-6); return cor | (((sa > 12) | (sb > 12)) & ((r < .6) | (abs(sa - sb) > 25)))
if __name__ == "__main__":
    P = Path(sys.argv[1]); t0 = time.time(); quais = sys.argv[4].split(",") if len(sys.argv) > 4 else list(SEQ); env = dict(os.environ, CTMD_ROM=sys.argv[2], CTMD_SIMB=sys.argv[3])
    r = lambda a: subprocess.run([sys.executable, "-B", __file__, *a], stdout=subprocess.DEVNULL, stderr=open(P / f"erros_menus_{a[0]}{a[2][:6]}.txt", "w"), env=env, cwd=J)
    for q in quais:
        for l in "sm": (P / f"me_{q}_{l}.json").unlink(missing_ok=True)          # medida velha nao vale
    n = 4; partes = [quais[i::n] for i in range(n) if quais[i::n]]; r(["s", str(P), partes[0][0]])       # primeiro a memoria de partida
    with ThreadPoolExecutor(8) as ex: list(ex.map(r, [[l, str(P), ",".join(p)] for l in "sm" for p in partes]))
    out, folhas = [], []
    for nome in quais:
        if not all((P / f"me_{nome}_{l}.json").exists() for l in "sm"): out.append(f"{nome}: SEM MEDIDA"); continue
        a, b = [json.loads((P / f"me_{nome}_{l}.json").read_text()) for l in "sm"]; q = []; antes = None
        if any(z.get("travou") for z in b): out.append(f"{nome}: TRAVOU no passo {next(k for k, z in enumerate(b) if z.get('travou'))} !")
        for k, bot in enumerate(["abre"] + SEQ[nome]):
            f = [[np.asarray(Image.open(P / f"me_{nome}_{k}_{l}{j}.png"), np.float32) for j in range(3)] for l in "sm"]; m = min((celulas(x, y) for x in f[0] for y in f[1]), key=lambda z: z.sum()); mem = [c for c in ("itens", "ouro", "ficha", "grupo") if a[k][c] != b[k][c]]
            if "mapas" in b[k]:
                d = sum(x != y and not (0xD4 <= x <= 0xDD and 0xD4 <= y <= 0xDD and not i and 0x500 < n < 0x5A0) for i in (0, 1) for n, (x, y) in enumerate(zip(*(bytes.fromhex(z[k]["mapas"][i]) for z in (a, b)))))       # menos os algarismos do relogio: a espera ate abrir nao e a mesma; mem += [f"texto{d}"] if d else []; mem += [f"velhas{b[k]['velhas']}"] if b[k]["velhas"] else []
            q.append((bot, int(m.sum()), mem)); folhas.append((nome, k, bot, f[0][0], f[1][0], m))
        out.append(f"{nome}: " + " ".join(f"{b_}={n_}{'!' + '+'.join(m_) if m_ else ''}" for b_, n_, m_ in q))
    (P / "menus.txt").write_text("\n".join(out)); print("\n".join(out)); print("%.0f s; numero = celulas diferentes de 896; ! = memoria diferente" % (time.time() - t0))
    folhas = [f for f in folhas if f[5].sum() > 12]
    for g in range(0, len(folhas), 18):
        im = Image.new("RGB", (3 * 524, 240 * 6)); d = ImageDraw.Draw(im)
        for i, (nome, k, bot, x, y, m) in enumerate(folhas[g:g + 18]):
            X, Y = i % 3 * 524, i // 3 * 240; y = y.copy()
            for r_, c_ in np.argwhere(m): y[r_ * 8:r_ * 8 + 8, c_ * 8] = y[r_ * 8, c_ * 8:c_ * 8 + 8] = (255, 0, 0)
            im.paste(Image.fromarray(x.astype(np.uint8)), (X, Y)); im.paste(Image.fromarray(y.astype(np.uint8)), (X + 258, Y)); d.text((X + 3, Y + 226), f"{nome} passo {k} ({bot}): {int(m.sum())} celulas", fill=(255, 255, 0))
        im.save(P / f"menus_{g // 18}.png")

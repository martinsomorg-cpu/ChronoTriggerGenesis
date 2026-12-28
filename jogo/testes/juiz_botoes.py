"""Os botoes fora do menu, nos dois jogos: a troca de grupo pelo Y (so da historia 49 em diante), a escolha de botoes da Configuracao valendo na cena
(menu, troca e correr) e o Y que muda a caixa de fala de lugar.   python testes/juiz_botoes.py PASTA [s|m]   (PASTA = a de juiz_menus.py: usa menu_ini.json)
O mapa do mundo usa a mesma pergunta (mundo.c); aqui so se confere a cena."""
import sys, os, json, subprocess
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]; P = Path(sys.argv[1]).resolve(); R = {}
PADRAO = [0x80, 8, 0x40, 8, 2, 4, 0x10, 0x20]; TROCADO = [0x80, 8, 4, 0x20, 2, 0x40, 0x10, 0x20]      # menu no Y, troca no X, correr no L
def corre_tudo(volta, historia, mapa, aperta, modo, caixa, fala, x, lado="LEFT"):
    for nome, h, mp, bot in (("Y na historia 48", 0x48, PADRAO, "Y"), ("Y na historia 49", 0x49, PADRAO, "Y"), ("X", 0x49, PADRAO, "X"), ("trocado: Y", 0x49, TROCADO, "Y"), ("trocado: X", 0x49, TROCADO, "X")):
        volta(); historia(h); mapa(mp); aperta(4, bot); aperta(150); R[nome] = modo()
    for nome, mp, bot in (("andar", PADRAO, []), ("correr B", PADRAO, ["B"]), ("trocado: correr B", TROCADO, ["B"]), ("trocado: correr L", TROCADO, ["L"])):
        volta(); mapa(mp); a = x(); aperta(16, lado, *bot); R[nome] = abs(x() - a)
    volta(); historia(0); fala(); aperta(60); q = [caixa()]
    for _ in range(3): aperta(3, "Y"); aperta(20); q.append(caixa())
    R["caixa muda de lugar com Y"] = [a != b for a, b in zip(q, q[1:])]; R["lugares da caixa"] = len(set(q))
if len(sys.argv) > 2 and sys.argv[2] == "s":
    import ctypes as C
    from gravar_efeitos import Gravador
    g = Gravador(); o = g.o; u = o.u8; poe = lambda e, v: setattr(C.c_uint8.from_address(o.ram + e), "value", v & 255)
    o.restaura(g.base); o.roda(2); ini = json.loads((P / "menu_ini.json").read_text())
    for e, k in ((0x2400, "itens"), (0x2C53, "ouro"), (0x2980, "grupo")): [poe(e + i, v) for i, v in enumerate(ini[k])]
    base = o.estado(); QUEM = [None]
    def pos():
        z = [o.u16(0x1800 + 2 * i) for i in range(16)]; return z
    def x():
        if QUEM[0] is None:
            e = o.estado(); a = pos(); o.roda(20, "LEFT"); b = pos(); o.restaura(e); QUEM[0] = max(range(16), key=lambda i: abs(a[i] - b[i]) if abs(a[i] - b[i]) < 2000 else 0)
        return pos()[QUEM[0]] / 16
    corre_tudo(lambda: (o.restaura(base), o.roda(2)), lambda h: poe(0x10000, h), lambda m: [poe(0x2993 + i, v) for i, v in enumerate(m)], lambda n, *b: o.roda(n, *b), lambda: u(0x67) if u(0x67) != 128 else "cena",
         lambda: u(0x126), lambda: g.manda(0xC2, 0), x)
    print("est", json.dumps(R)); sys.exit()
if len(sys.argv) > 2:
    from pula import *
    import testar as t, roteiros
    from rom import Roteiro, instrucao
    t.BOT.update(X=10, Y=9, L=11); core.retro_set_controller_port_device(0, 0x201); S = simb; ate_o_quarto(); entra(5, 43, 30, 0); roda(200); ini = json.loads((P / "menu_ini.json").read_text())
    for i, v in enumerate(ini["grupo"]): poke8(S["grupo"] + i, v)
    import ctypes as C
    core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); base = C.create_string_buffer(tam); core.retro_serialize(base, C.c_size_t(tam)); T = var("tam_obj")
    pag = lambda a: (u16((u32(S["pagina"]) & 0xFFFF) + 2 * (a >> 8)) - (a & 255)) & 0xFFFF
    def fala():
        lug = (S["mem"] & 0xFFFF) + 0x380; B = 64; b = S["obj"]
        for i, v in enumerate([0xC2, 0, 0, 0xB2]): poke8(lug + B + i, v)
        for k in range(4): poke8(S["cod"] + k, (0xE0FF0000 | lug) >> (24 - 8 * k))
        for i in range(u8(S["n_obj"])):                            # os outros esperam (B2): o roteiro deles nao mora mais aqui, e o que houvesse na memoria travaria o jogo
            for k, v in ((20, 0), (21, 0), (42, B >> 8), (43, B + 3 * (i > 0)), (16, 0), (23, 0), (27, 0), (19, 1)): poke8(b + T * i + k, v)
    lider = lambda: S["obj"] + T * u8(S["lider"])
    corre_tudo(lambda: (core.retro_unserialize(base.raw, C.c_size_t(tam)), roda(2)), lambda h: poke8(S["mem"], h), lambda m: [poke8(S["config"] + 3 + i, v) for i, v in enumerate(m)], lambda n, *b: roda(n, *b),
         lambda: u8(pag(0x67)) if u8(S["menu_aberto"]) else "cena", lambda: u16(S["caixa_on"]), fala, lambda: t.s16(lider()) / 16, "RIGHT")
    print("est", json.dumps(R)); sys.exit()
r = {}
for l in "sm":
    t = subprocess.run([sys.executable, "-B", __file__, str(P), l], capture_output=True, cwd=J).stdout.decode("latin1"); z = [x for x in t.splitlines() if x.startswith("est {")]; r[l] = json.loads(z[0][4:]) if z else {}
ruins = 0
for k in r["s"] or r["m"]:
    a, b = r["s"].get(k), r["m"].get(k); igual = a == b or (isinstance(a, float) and isinstance(b, float) and abs(a - b) <= 4); ruins += not igual; print("est", k, "SNES", a, "nosso", b, "" if igual else "DIFERENTE")
print("est total diferentes", ruins)

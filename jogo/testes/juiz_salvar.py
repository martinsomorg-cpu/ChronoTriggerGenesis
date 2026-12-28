"""Salvar, desligar e continuar: os mesmos arquivos (do SNES de verdade, referencia/saves) e os mesmos botoes nos dois consoles.  26/12/2026
python testes/juiz_salvar.py [arquivo.srm] [vaga]  -> out/juiz/salvar.txt e salvar.png (SNES | nosso); s|m arquivo vaga nome = um lado so
1. liga com o arquivo, abre a tela dos arquivos, anda no cursor, abre a vaga; compara a tela e a memoria que volta (itens, fichas, grupo, ouro, nomes, historia, cena e lugar).
2. salva na vaga 3 pelo menu e compara o arquivo, byte por byte.   3. desliga, liga de novo com o arquivo salvo e abre a vaga 3."""
import os, sys, json, subprocess, ctypes as C
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]; P = J / "out/juiz"; P.mkdir(parents=True, exist_ok=True)
BL = [(0x2400, 0x5B0), (0x2C23, 0x33), (0x400, 0x10), (0x100, 0x10), (0x10000, 0x200), (0x27E, 2), (0x290, 0x11), (0x2C7C, 0x1E)]
NOME = ["itens/fichas/grupo/config", "nomes/ouro", "relogio", "lugar", "historia", "voo1", "voo2", "cursor da luta"]
if len(sys.argv) < 2 or sys.argv[1] not in "sm":
    from PIL import Image
    A = sys.argv[1] if len(sys.argv) > 1 else str(J.parent / "referencia/saves/ctsave01-kidnapping.srm"); V = sys.argv[2] if len(sys.argv) > 2 else "0"; out = []
    def par(de_s, de_m, vaga, nome):
        for l in "sm": (P / f"sv_{nome}_{l}.srm").unlink(missing_ok=True)
        pr = [subprocess.Popen([sys.executable, "-B", __file__, l, str(d), vaga, nome], stdout=subprocess.DEVNULL, stderr=open(P / f"erros_salvar_{l}.txt", "w"), cwd=J) for l, d in (("s", de_s), ("m", de_m))]
        for x in pr: x.wait(280)
        a, b = [(P / f"sv_{nome}_{l}.srm").read_bytes() for l in "sm"]
        # o acaso (vaga +5EE), o quadro e o segundo do relogio, e a soma que muda com eles: andam sozinhos
        d = [i for i in range(0x2000) if a[i] != b[i]]; vaga3 = [i for i in d if i < 0x1E00]
        out.append(f"{nome}: {len(d)} bytes diferentes de 8192: " + " ".join(f"{i:04X}(vaga {i // 0xA00} +{i % 0xA00:03X}) {a[i]:02X}|{b[i]:02X}" for i in d[:12]))
    par(A, A, V, "ida")
    par(P / "sv_ida_m.srm", P / "sv_ida_m.srm", "2", "volta")          # o arquivo gravado pelo nosso jogo abre nos dois consoles
    im = Image.new("RGB", (4 * 520, 5 * 230))
    for n, (nome, k) in enumerate([("ida", k) for k in range(15)] + [("volta", k) for k in range(5)]):
        for j, l in enumerate("sm"):
            f = P / f"sv_{nome}_{k}_{l}.png"
            if f.exists(): im.paste(Image.open(f), (n % 4 * 520 + j * 258, n // 4 * 230))
    im.save(P / "salvar.png"); (P / "salvar.txt").write_text("\n".join(out), encoding="utf8"); print("est", "\nest ".join(out)); sys.exit()
if sys.argv[1] == "s":
    from original import Original
    srm, vaga, saida = sys.argv[2], int(sys.argv[3]), sys.argv[4]; o = Original(srm); roda, u = o.roda, o.u8
    foto = lambda n: o.foto().convert("RGB").crop((0, 0, 256, 224)).save(P / f"sv_{saida}_{n}_s.png")
    roda(600)
    for q in range(9):
        if u(0x67) == 0x0E: break
        roda(3, "START"); roda(97)
    roda(120); foto(0)
    for k in range(3): roda(3, "DOWN"); roda(40); foto(1 + k)
    for q in range(5):
        if u(0x54) == vaga: break
        roda(3, "UP"); roda(40)
    roda(3, "A"); roda(420); foto(4)
    core = o.core; sr = lambda: C.string_at(core.retro_get_memory_data(0), 8192); abre = "X"; mem = lambda: [bytes(u(a + i) for i in range(n)).hex() for a, n in BL]
else:
    srm, vaga, saida = sys.argv[2], int(sys.argv[3]), sys.argv[4]
    import testar as t
    from testar import *
    t.BOT.update(X=10); core.retro_set_controller_port_device(0, 0x201); S = simb; foto = lambda n: t.foto().convert("RGB").crop((0, 0, 256, 224)).save(P / f"sv_{saida}_{n}_m.png")
    d = Path(srm).read_bytes(); p = core.retro_get_memory_data(0); C.memmove(p, bytes(v for b in d[:8192] for v in (b, b)), 16384)
    while var("fita_quadro") > 590: roda(1)
    while var("fita_quadro") < 600: roda(1)
    q = 0
    while not var("menu_aberto", u8): roda(3, "START"); roda(57); q += 1; assert q < 40, "a tela dos arquivos nao abriu"
    roda(150); foto(0)
    for k in range(3): roda(3, "DOWN"); roda(60); foto(1 + k)
    m = lambda a: u8((u32(S["menu_base"]) & 0xFFFF) - a); print("est cursor", m(0x54))
    for q in range(5):
        if m(0x54) == vaga: break
        roda(3, "UP"); roda(60)
    roda(3, "A"); roda(420); foto(4); print("est cena", hex(var("cena_atual")), "ruim", [hex(u32(S["menu_ruim"] + 4 * i)) for i in range(u8(S["menu_ruim_n"]))])
    sr = lambda: C.string_at(p, 16384)[1::2]; abre = "X"; mem = None
if saida != "volta":
    roda(3, abre); roda(200); foto(5)
    for k in range(5): roda(3, "RIGHT"); roda(110)
    foto(6)
    for k, b in enumerate(["A", "DOWN", "DOWN", "A", "UP", "UP", "A", "A"][:int(os.environ.get("ATE", 8))]): roda(3, b); roda(110); foto(7 + k)
    if sys.argv[1] == "m": print("est ruim", [hex(u32(S["menu_ruim"] + 4 * i)) for i in range(u8(S["menu_ruim_n"]))])
(P / f"sv_{saida}_{sys.argv[1]}.srm").write_bytes(sr())

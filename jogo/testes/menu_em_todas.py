"""Abre e fecha o menu em todas as cenas do jogo de hoje: codigo de erro, memoria que sobrou, e se a cena volta igual (o fundo antes e depois).  python testes/menu_em_todas.py PASTA"""
import sys, re, json, subprocess
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]; P = Path(sys.argv[1]).resolve()
if len(sys.argv) > 2:
    lista = json.loads(sys.argv[2]); from pula import *
    import testar as t
    t.BOT.update(X=10); core.retro_set_controller_port_device(0, 0x201); S = simb; ate_o_quarto(); H = (P / 'historia.bin').read_bytes()      # a mesma historia do SNES: sem ela a conversa da mae (cena 2) nao e a mesma
    feito, luta = set(), -1; import ctypes as C; core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); limpo = C.create_string_buffer(tam); core.retro_serialize(limpo, C.c_size_t(tam))
    for c, x, y, ult in ((c, x, y, i == len(e) - 1) for c, e in lista for i, (x, y) in enumerate(e)):
        if c in feito: continue
        core.retro_unserialize(limpo, C.c_size_t(tam))        # uma cena nao suja a seguinte
        for i, b in enumerate(H): poke8(S['mem'] + i, b)
        entra(c, x, y, 0); roda(160); abriu = 0
        for _ in range(45):                        # tenta o menu; se nao abriu, avanca a conversa e tenta de novo (menu_snes.py faz igual)
            roda(4, "X")
            for _ in range(30):                    # em cena grande o menu demora mais para abrir: apertar A cedo demais entrava num quadro dele
                roda(3)
                if u8(S["em_batalha"]): abriu = 2; break      # esta entrada comeca uma luta: nela nao ha menu, como no SNES
                if u8(S["menu_aberto"]): abriu = 1; break
            if abriu: break
            roda(2, "A"); roda(14)
        if abriu != 1:                             # tenta a entrada seguinte da mesma cena; conta como falha so se nenhuma abre
            if abriu == 2: luta = c
            if ult: print("est", json.dumps([c, "luta" if luta == c else "nao abriu", 0, 0]))
            continue
        feito.add(c)
        roda(130); e = u32(S["menu_ruim"]) if u8(S["menu_ruim_n"]) else 0; cab = u16((u32(S["L"]) & 0xFFFF)) and 1; roda(4, "B"); roda(170); q0 = u32(S["vtimer"]); roda(6); print("est", json.dumps([c, "travou" if u32(S["vtimer"]) == q0 else "aberto ainda" if u8(S["menu_aberto"]) else "voltou" if u8(S["brilho"]) else "voltou apagada", e, u16(S["menu_livre"])]), flush=True)
    sys.exit()
o = {}
for l in (P / "placar_m.txt").read_text(encoding="utf-8", errors="replace").splitlines():
    m = re.match(r"cena (\d+) em (\d+),(\d+):", l)
    if m and int(m[1]) < 496 and len(o.setdefault(int(m[1]), [int(m[1]), []])[1]) < 3: o[int(m[1])][1].append((int(m[2]), int(m[3])))
for v in o.values(): v[1].sort(key=lambda e: e == (255, 255))      # 255,255 e a entrada sem lugar (cena contada, em geral sem comando)
L = list(o.values()); fs = [subprocess.Popen([sys.executable, "-B", __file__, str(P), json.dumps(L[i::4])], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=J) for i in range(4)]; r = []
for f in fs:
    t = f.communicate()[0].decode("latin1"); r += [json.loads(z[4:]) for z in t.splitlines() if z.startswith("est [")]
    if "Traceback" in t: print(t[t.index("Traceback"):][-500:])
import hashlib, os
(J / "out/placar").mkdir(exist_ok=True); (J / "out/placar/menu.json").write_text(json.dumps({"rom": hashlib.sha1(Path(os.environ.get("CTMD_ROM", J / "out/rom.bin")).read_bytes()).hexdigest(), "itens": {**{str(c): [False, "travou ou nao terminou"] for c in o}, **{str(z[0]): [z[1] in ("voltou", "luta") and not z[2], str(z[1:])] for z in r}}}))
r.sort(key=lambda z: z[3]); ruins = [z for z in r if z[1] not in ("voltou", "luta") or z[2]]; print("est", len(L), "cenas;", len(r), "medidas;", sum(z[1] == "luta" for z in r), "comecam em luta (sem menu); com problema:", ruins[:20]); print("est menos memoria livre com o menu aberto (cena, bytes):", [(z[0], z[3]) for z in r if z[1] == "voltou"][:8])

"""Ate onde a pilha do programa desce, em cada cena: andando, correndo, nas lutas que aparecem e com o menu aberto. Ela tem 2560 bytes (0xF600 a 0xFFFF); se passar disso pisa no fim da
memoria livre e o jogo trava mais tarde, em outro lugar (na 329, ao abrir o menu).
python testes/juiz_pilha.py SAIDA.json LUGARES.json      LUGARES: [[cena, x, y], ...]. CTMD_ROM e CTMD_SIMB escolhem outra ROM"""
import sys, os, json, random, subprocess
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]; FUNDO, ALTO, K = 0xF600, 0xFC00, 7
if len(sys.argv) < 4:
    from concurrent.futures import ThreadPoolExecutor
    f = lambda k: subprocess.run([sys.executable, "-B", __file__, *sys.argv[1:3], str(k)], capture_output=True, cwd=J).stdout.decode("utf8", "replace")
    with ThreadPoolExecutor(K) as ex: L = [json.loads(l[4:]) for r in ex.map(f, range(K)) for l in r.split("\n") if l.startswith("est ")]
    L.sort(key=lambda q: q[3]); Path(sys.argv[1]).write_text(json.dumps(L)); ruins = [q for q in L if q[3] < FUNDO]
    print(len(L), "lugares,", sum(q[4] for q in L), "com luta,", sum(q[5] for q in L), "com menu; passam do fim:", len(ruins), "cenas", sorted({q[0] for q in ruins})[:60])
    print("folga minima", L[0][3] - FUNDO, "bytes; piores", [(q[:3], q[3] - FUNDO, "luta" if q[4] else "") for q in L[:12]], "| so lutas", [(q[:3], q[3] - FUNDO) for q in L if q[4]][:5]); sys.exit(bool(ruins))
from pula import *
import ctypes as C, testar as t
t.BOT.update(X=10); core.retro_set_controller_port_device(0, 0x201)
S = simb; ate_o_quarto(); core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); limpo = C.create_string_buffer(tam); core.retro_serialize(limpo, C.c_size_t(tam))
DIR = [("RIGHT",), ("RIGHT", "DOWN"), ("DOWN",), ("DOWN", "LEFT"), ("LEFT",), ("LEFT", "UP"), ("UP",), ("UP", "RIGHT")]
for c, x, y in json.loads(Path(sys.argv[2]).read_text())[int(sys.argv[3])::K]:
    core.retro_unserialize(limpo, C.c_size_t(tam)); poke8(S["mem"], 0xA8); entra(c, x, y, 0); roda(40)
    if var("cena_atual") != c: continue
    for a in range(FUNDO, FUNDO + 0x400, 2): poke16(a, 0xA5A5)
    poke16(FUNDO - 2, 0); rd = random.Random(c * 1000 + x * 50 + y); luta = menu = 0
    for _ in range(12):
        d = rd.choice(DIR); b = ("B",) if rd.random() < .75 else ()
        for _ in range(rd.randrange(8, 40)):
            if var("cena_atual") != c or var("saindo", u8): break
            if u8(S["em_batalha"]): luta = 1; roda(3, "A"); roda(5); continue
            roda(1, *d, *b)
    if not luta and var("cena_atual") == c and not var("saindo", u8):
        roda(4, "X"); roda(90); menu = int(u8(S["menu_aberto"]) != 0); roda(40); roda(4, "DOWN"); roda(8); roda(4, "A"); roda(50); roda(4, "B"); roda(40); roda(4, "B"); roda(90)
    a = FUNDO
    while a < ALTO and u16(a) == 0xA5A5: a += 2
    print("est", json.dumps([c, x, y, a if u16(FUNDO - 2) == 0 else FUNDO - 2, luta, menu]), flush=True)
sys.stdout.flush(); os._exit(0)

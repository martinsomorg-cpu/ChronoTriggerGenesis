"""O cenario que entra pelas beiradas da tela enquanto o Crono corre: em cada cena ele corre por um caminho sorteado (8 direcoes), para, e a imagem e comparada com a mesma tela montada de
novo do zero (abrir e fechar o menu refaz tudo). Uma fileira de cenario errada ou faltando aparece como uma faixa de celulas diferentes.
python testes/juiz_bordas.py PASTA [cenas]      CTMD_ROM e CTMD_SIMB escolhem outra ROM; as imagens das piores ficam em PASTA/bordas.png (antes | depois do menu)"""
import sys, os, re, json, random, subprocess
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]; P = Path(sys.argv[1]).resolve()
if len(sys.argv) > 3:
    from pula import *
    import testar as t, ctypes as C
    t.BOT.update(X=10); core.retro_set_controller_port_device(0, 0x201); S = simb; ate_o_quarto()
    core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); limpo = C.create_string_buffer(tam); core.retro_serialize(limpo, C.c_size_t(tam)); DIR = [("RIGHT",), ("RIGHT", "DOWN"), ("DOWN",), ("DOWN", "LEFT"), ("LEFT",), ("LEFT", "UP"), ("UP",), ("UP", "RIGHT")]
    for c, x, y in json.loads(sys.argv[3]):
        core.retro_unserialize(limpo, C.c_size_t(tam)); poke8(S["mem"], 0xA8); entra(c, x, y, 0); roda(60)
        if var("cena_atual") != c: continue
        rd = random.Random(c * 1000 + x * 50 + y); cx, cy = s16(S["cam_x"]), s16(S["cam_y"]); andou = 0
        for _ in range(14):
            d = rd.choice(DIR); b = ("B",) if rd.random() < .75 else ()
            for _ in range(rd.randrange(8, 40)):
                if var("cena_atual") != c or var("saindo", u8) or u8(S["em_batalha"]): break
                roda(1, *d, *b)
            a, e = s16(S["cam_x"]), s16(S["cam_y"]); andou += abs(a - cx) + abs(e - cy); cx, cy = a, e
        roda(12); a, e = s16(S["cam_x"]), s16(S["cam_y"])
        if var("cena_atual") != c or var("saindo", u8) or u8(S["em_batalha"]) or not andou: continue
        f0 = [t.foto().convert("RGB").crop((0, 0, 256, 208))]
        for _ in range(7): roda(9); f0.append(t.foto().convert("RGB").crop((0, 0, 256, 208)))      # o que se mexe sozinho muda de uma para outra
        roda(4, "X"); n = 0
        while not u8(S["menu_aberto"]) and n < 90: roda(1); n += 1
        if not u8(S["menu_aberto"]): continue
        roda(130); roda(4, "B"); n = 0
        while u8(S["menu_aberto"]) and n < 300: roda(1); n += 1
        roda(60)
        if (s16(S["cam_x"]), s16(S["cam_y"])) != (a, e): continue
        f1 = []
        for _ in range(8): f1.append(t.foto().convert("RGB").crop((0, 0, 256, 208))); roda(9)
        B = lambda f: [[f.crop((i * 8, j * 8, i * 8 + 8, j * 8 + 8)).tobytes() for i in range(32)] for j in range(26)]; X = [B(f) for f in f0]; Y = [B(f) for f in f1]
        ruim = [(i, j) for j in range(26) for i in range(32) if not {q[j][i] for q in X} & {q[j][i] for q in Y}]       # nenhuma das 8 fotos de antes igual a nenhuma das 8 de depois
        if len(ruim) > 5: P.mkdir(exist_ok=True); f0[-1].save(P / f"b_{c}_{x}_{y}_0.png"); f1[0].save(P / f"b_{c}_{x}_{y}_1.png")
        print("est", json.dumps([c, x, y, andou, len(ruim)]), flush=True)
    sys.stdout.flush(); os._exit(0)
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
P.mkdir(parents=True, exist_ok=True); L = json.loads(Path(os.environ["LUGARES"]).read_text()) if "LUGARES" in os.environ else []
so = set(map(int, sys.argv[2].split(","))) if len(sys.argv) > 2 and sys.argv[2] else None; L = [q[:3] for q in L if not so or q[0] in so]; K = 7
def um(k):
    r = subprocess.run([sys.executable, "-B", __file__, str(P), "", json.dumps(L[k::K])], capture_output=True, cwd=J).stdout.decode("utf8", "replace"); return [json.loads(l[4:]) for l in r.split("\n") if l.startswith("est ")]
with ThreadPoolExecutor(K) as ex: T = sorted((q for r in ex.map(um, range(K)) for q in r), key=lambda q: -q[4])
(P / "bordas.json").write_text(json.dumps(T)); print(len(L), "pedidos,", len(T), "medidos,", sum(q[3] for q in T), "pontos de camera;", sum(q[4] > 5 for q in T), "com mais de 5 celulas diferentes; piores", T[:12])

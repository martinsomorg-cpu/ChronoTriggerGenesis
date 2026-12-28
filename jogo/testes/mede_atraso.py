"""O jogo fica lento em alguma cena?  python testes/mede_atraso.py PASTA rom.bin symbol.txt [saida.json]
Entra em cada ponto do placar_m.txt do juiz da imagem, espera 60 quadros e anda 60 para cada lado: quantos quadros da TV passaram sem o jogo andar um passo. Escreve do pior para o melhor."""
import sys, json, subprocess, os
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]; P = Path(sys.argv[1]).resolve()
if len(sys.argv) > 5:
    lista = json.loads(sys.argv[5]); import ctypes as C; from pula import *
    S = simb; ate_o_quarto(); H = (P / "historia.bin").read_bytes() if (P / "historia.bin").exists() else b""
    core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); base = C.create_string_buffer(tam); core.retro_serialize(base, C.c_size_t(tam))
    for c, x, y in lista:
        core.retro_unserialize(base, C.c_size_t(tam)); d = S["destino"]
        for i, b in enumerate(H): poke8(S["mem"] + i, b)
        poke16(d, c); poke8(d + 2, 0); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(S["saindo"], 1); roda(2)
        for _ in range(1200):
            if var("cena_atual") == c and not var("saindo", u8) and var("brilho", u8): break
            roda(1)
        roda(20); a0 = var("atrasos"); n = 0; partes = []
        for b in ((), ("RIGHT",), ("DOWN",), ("LEFT",), ("UP",)):
            a1 = var("atrasos"); k = 0
            for _ in range(60):
                if var("cena_atual") != c or var("saindo", u8): break
                roda(1, *b); k += 1
            partes.append((var("atrasos") - a1) & 0xFFFF); n += k
        print("est", json.dumps([c, x, y, n, (var("atrasos") - a0) & 0xFFFF, partes]), flush=True)
    os._exit(0)
from concurrent.futures import ThreadPoolExecutor
import re
L = [tuple(map(int, m)) for m in dict.fromkeys(re.findall(r"cena (\d+) em (\d+),(\d+):", (P / "placar_m.txt").read_text("utf8", "replace")))]
env = dict(os.environ, CTMD_ROM=str(Path(sys.argv[2]).resolve()).replace("\\", "/"), CTMD_SIMB=str(Path(sys.argv[3]).resolve()).replace("\\", "/")); K = int(os.environ.get("K", 4))
r_ = lambda k: subprocess.run([sys.executable, "-B", __file__, str(P), "", "", "", json.dumps(L[k::K])], capture_output=True, env=env, cwd=J).stdout.decode("utf8", "replace")
with ThreadPoolExecutor(K) as ex: R = [json.loads(l[4:]) for t in ex.map(r_, range(K)) for l in t.split("\n") if l.startswith("est ")]
R = sorted((r for r in R if r[3] >= 60), key=lambda r: -r[4] / r[3]); G = [100 * r[4] / r[3] for r in R]
print(f"{len(R)} pontos | atraso acima de 20%: {sum(g > 20 for g in G)}, 10 a 20%: {sum(10 < g <= 20 for g in G)}, 3 a 10%: {sum(3 < g <= 10 for g in G)} | media {sum(G) / max(1, len(G)):.1f}%")
for r, g in zip(R, G):
    if g > 5: print(f"{r[0]} em {r[1]},{r[2]}: {g:.0f}% ({r[5]})")
if len(sys.argv) > 4: Path(sys.argv[4]).write_text(json.dumps(R))

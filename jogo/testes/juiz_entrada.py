"""A entrada de cada cena e limpa? Da tela preta ate o brilho todo, nenhum quadro pode ser mais claro que os seguintes (cena nova com cor velha, pedaco montado pela metade).
CTMD_ROM=.. CTMD_SIMB=.. python -B testes/juiz_entrada.py PASTA_DO_JUIZ [cena,cena]      (as posicoes saem de placar_m.txt)"""
import sys, os, re, json, ctypes as C
from pathlib import Path
R = Path(__file__).resolve().parents[1]; P = Path(sys.argv[1]); QUAIS = {int(a) for a in sys.argv[2].split(",")} if len(sys.argv) > 2 else None
sys.dont_write_bytecode = True; sys.path[:0] = [str(R / "ferramentas"), str(R / "testes")]
o = {}
for l in open(P / "placar_m.txt", encoding="utf8", errors="replace"):
    m = re.match(r"cena (\d+) em (\d+),(\d+):", l)
    if m and int(m[1]) < 496 and (not QUAIS or int(m[1]) in QUAIS): o.setdefault(int(m[1]), (int(m[2]), int(m[3])))
import numpy as np
from pula import *
S = simb; ate_o_quarto(); d = S["destino"]; H = (P / "historia.bin").read_bytes()
core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); limpo = C.create_string_buffer(tam); core.retro_serialize(limpo, C.c_size_t(tam)); ruins = []
for c, (x, y) in o.items():
    core.retro_unserialize(limpo, C.c_size_t(tam))
    for i, b in enumerate(H): poke8(S["mem"] + i, b)
    poke16(d, c); poke8(d + 2, 1); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(S["saindo"], 1); L = []; F = []
    for q in range(260):
        roda(1); a = np.asarray(foto().convert("L").resize((64, 56))).astype(float); L.append(a.mean()); F.append(a)
        if var("cena_atual") == c and not var("saindo", u8) and u8(S["brilho"]) == 15: break
    e = [q for q in range(1, len(L) - 1) if L[q] > L[q - 1] + 1 and L[q] > L[q + 1] + 1]            # sobe e desce: clarao de um quadro
    if e: ruins.append((c, e, [round(L[q], 1) for q in e], round(L[-1], 1)))
q = {c: t for c, *t in ruins}; (P / "clarao.json").write_text(json.dumps({c: [c not in q, f"clarao nos quadros {q[c][0]}" if c in q else "limpa"] for c in o}))
print("est", len(o), "cenas;", len(ruins), "com clarao na entrada:", ruins[:400], flush=True); os._exit(0)

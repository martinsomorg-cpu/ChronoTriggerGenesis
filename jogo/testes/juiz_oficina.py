"""A oficina (C ao ligar escolhe a cena) e a tela de erro (versao, cena e endereco): python testes/juiz_oficina.py [rom.bin symbol.txt] [PASTA]   -> duas fotos e o que passou"""
import os, sys, subprocess
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.dont_write_bytecode = True; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]
if len(sys.argv) > 2 and sys.argv[1].endswith(".bin"): os.environ["CTMD_ROM"], os.environ["CTMD_SIMB"] = sys.argv[1:3]; del sys.argv[1:3]
P = Path(sys.argv[1]) if len(sys.argv) > 1 else J / "out/oficina"; P.mkdir(parents=True, exist_ok=True)
import testar as t
from pula import roda, var, poke16, simb
import pula
roda(130, "C"); roda(20)
for k in range(4): roda(3, "RIGHT"); roda(3)                 # 1 -> 5, a praca da Feira
t.foto().save(P / "oficina.png"); roda(3, "START"); roda(400); c = var("cena_atual"); t.foto().save(P / "cena.png"); print("est cena escolhida 5, entrou em", c, flush=True)
poke16(simb["cena"], 0); poke16(simb["cena"] + 2, 1); roda(60); t.foto().save(P / "erro.png")
import numpy as np; a = np.asarray(t.foto().convert("L")).astype(int); print("est tela de erro:", "aparece" if (a > 150).mean() > .02 else "NAO aparece", flush=True); os._exit(0 if c == 5 else 1)

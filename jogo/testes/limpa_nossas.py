"""Antes de medir: tira da pasta dos juizes o que foi tirado da NOSSA ROM anterior (as do SNES ficam) e confere que a ROM liga. Sem isto, uma ROM que nem ligava era julgada pelas fotos da anterior e passava.
python -B testes/limpa_nossas.py PASTA rom.bin symbol.txt cenas      sai com 1 se a ROM nao liga"""
import os, re, sys
from pathlib import Path
P = Path(sys.argv[1]); C = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else None; n = 0
MODELOS = ((P / "fotos", r"(\d+)_\d+_\d+_m\d+\.png"), (P, r"an_(\d+)_m\.npz"), (P, r"g_(\d+)_m\.json"), (P, r"fa_m()\d+\.json"), (P, r"fim_m_(\d+)_\d+\.json"), (P / "tinta", r"(\d+)_\w+_m\.(?:json|png)"))
for pasta, m in MODELOS:
    if not pasta.is_dir(): continue
    for f in list(os.scandir(pasta)):
        q = re.fullmatch(m, f.name)
        if q and (C is None or not q[1] or q[1] in C): os.unlink(f.path); n += 1
print("est medidas velhas da nossa ROM tiradas:", n, flush=True)
os.environ.update(CTMD_ROM=sys.argv[2], CTMD_SIMB=sys.argv[3], CTMD_J=str(Path(sys.argv[2]).resolve().parent.parent)); sys.dont_write_bytecode = True
J = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(J / "testes"), str(J / "ferramentas")]; os.chdir(J)
from pula import *
ate_o_quarto(); roda(120); ok = var("cena_atual") == 2 or var("cena_atual") > 0; print("est a ROM liga:", "sim, cena" if ok else "NAO, cena", var("cena_atual"), flush=True); os._exit(0 if ok else 1)

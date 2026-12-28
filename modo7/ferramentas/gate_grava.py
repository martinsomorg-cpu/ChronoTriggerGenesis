"""Grava no SNES a FF 9B (cena 172) para o gate9b.py: python gate_grava.py -> out/antes_9b_X.sta, out/t9b_X.npz (X = quem vai com o Crono e o Frog: 2 inteira, 1, 3 e 5 so as cores) e out/t9b.npz"""
import subprocess, sys
from pathlib import Path
F = Path(__file__).resolve().parent; J = F.parents[1] / "jogo"
for x in "2135":
    for p, a, d in ((F / "cena9b.py", [x], J), (F / "grava9b.py", [x], F)): subprocess.run([sys.executable, str(p), *a], cwd=d, check=True)
subprocess.run([sys.executable, str(F / "ve9g.py")], cwd=F, check=True)

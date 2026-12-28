"""Jogo ao acaso (mesma semente): conta quadros atrasados em 3000 quadros de inclinar, acelerar e frear."""
from md import *
import random
random.seed(7); roda(320); a0, q0 = var("atrasos"), var("quadros"); q = 0; fins = []
while q < 2200:
    b = random.choice([(), ("C",), ("A",), ("B",), ("C", "DOWN"), ("A", "UP"), ("UP",), ("DOWN",), ("B", "UP"), ("B", "C")]); n = random.randint(2, 70)
    for _ in range(n): roda(1, *b); fins.append(var("fim_quadro"))
    q += n
print("quadros", var("quadros") - q0, "de", q, "atrasos", var("atrasos") - a0, "pior fim do anel", var("pior_anel"), "fim do quadro depois da linha 224:", sum(224 <= f < 262 for f in fins), "maior", max(f for f in fins))

"""Pausa com Start na luta (CD:3E44): metade da luz, tudo e o som parados, e o proximo Start devolve tudo; e o reinicio no meio da luta.
CTMD_ROM=.. CTMD_SIMB=.. python testes/pausa_luta.py [cena x y]     (a cena tem de comecar uma luta sozinha; padrao 96 24 8)"""
import os, sys; sys.path[:0] = ["ferramentas", "testes"]
import numpy as np
from pula import *; from pula import entra, ate_o_quarto
import testar
c, px, py = map(int, sys.argv[1:4]) if len(sys.argv) > 3 else (96, 24, 8); ruim = 0
def diz(t, ok):
    global ruim; ruim += not ok; print("est", "ok  " if ok else "ERRO", t, flush=True)
def imagem(): return np.asarray(testar.foto().convert("RGB")).astype(int)
def forca(q):                                                # o volume medio de q quadros, sem apertar nada
    testar.audio.clear(); testar.est["grava"] = True; roda(q); testar.est["grava"] = False; a = np.frombuffer(bytes(testar.audio), "<i2").astype(float); return float(np.sqrt((a ** 2).mean())) if len(a) else 0.
ate_o_quarto(); entra(c, px, py)
for _ in range(400):
    roda(10)
    if var("em_batalha", u8): break
diz("a luta comeca", var("em_batalha", u8) != 0); roda(400); m = simb["mem"] if "regras_base" not in simb else None
for _ in range(60):                                          # fora de clarao e de golpe
    if var("brilho", u8) == 15: break
    roda(5)
s0 = forca(60); a0, b0 = imagem(), var("brilho", u8); roda(3, "START"); roda(40); a1, b1 = imagem(), var("brilho", u8); s1 = forca(60); roda(120); a2 = imagem()
diz(f"luz pela metade ({b0} -> {b1}; imagem {a0.mean():.1f} -> {a1.mean():.1f})", b1 == b0 >> 1 and .25 < a1.mean() / a0.mean() < .7)
diz(f"imagem parada por 180 quadros ({int((a1 != a2).any(2).sum())} pontos mudam)", (a1 == a2).all())
diz(f"som parado (volume {s0:.0f} -> {s1:.0f})", s0 > 50 and s1 < s0 * .05)
roda(3, "START"); roda(40); s2 = forca(60); b2 = var("brilho", u8); diz(f"volta a luz e o som (luz {b2}, volume {s2:.0f})", b2 == b0 and s2 > 50)
q = [imagem() for _ in range(6) if roda(20) or 1]; diz("a luta anda de novo", any((x != q[0]).any() for x in q[1:]))
q0 = u16(simb["quadros_jogo"] + 2); roda(40, "A", "B", "C", "START") if len(sys.argv) < 5 else roda(40, "Z", "C", "MODE", "START"); roda(30); q1 = u16(simb["quadros_jogo"] + 2); diz(f"reinicia no meio da luta ({q0} -> {q1})", q1 < q0)
print("est", "tudo certo" if not ruim else f"{ruim} erros", flush=True); os._exit(ruim > 0)

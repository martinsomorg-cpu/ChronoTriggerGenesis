"""Tunel do tempo (comandos FF80 a FF83). No SNES tudo nele e conta, nada e desenho guardado; aqui tambem.
Fundo: cada linha da tela mostra um degrade que se repete, com escala fixa (so depende da linha) e deslocamento senoidal que anda com o tempo; em cima, uma estrela de 256 raios que so troca de cores.
python tunel.py -> dados/tunel.bin (a estrela, 224 blocos) e dados/tunel_tab.s; com out/cena_80.npz e out/obj80.npy presentes, confere com o SNES."""
import base
from base import *
import numpy as np, sys
A = np.array([int(149479 / (abs(y - 111.5) + 9.9) + .5) for y in range(224)])          # escala de cada linha (256 = 1 para 1)
SENO = np.floor(63.8 * np.sin(np.arange(64) * np.pi / 32)).astype(int)                   # deslocamento de cada fileira do mapa, em blocos
def estrela():
    t = np.zeros((128, 128), int)
    for k in range(65):
        a = k * np.pi / 128; b = -2.15 + .13 * np.sin(k * np.pi / 8); c = [-1.13, .3][k > 0]
        for r in range(180):
            x, y = int(r * np.cos(a) + 1e-9), int(r * np.sin(a) + 1e-9)
            if x < 128 and y < 128: t[y, x] = int(np.floor(c + .5 + b * r + r * r / 128)) % 15 + 1
    return t
def blocos(t): h, w = t.shape; u = t.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).reshape(-1, 64).astype(np.uint8); return (u[:, 0::2] << 4 | u[:, 1::2]).tobytes()
if __name__ == "__main__":
    t = estrela(); D = M7/"dados"; (D/"tunel.bin").write_bytes(blocos(t[:112])); per = [int(2 ** 25 / a + .5) for a in A]        # uma volta do degrade, em 1/128 de ponto da tela
    w = lambda n, v: f"{n}:\n" + "".join("    .word " + ",".join(map(str, v[i:i+14])) + "\n" for i in range(0, len(v), 14))
    f = [sum(15 << 4 * (31 - x) for x in range(32) if x >= v) for v in range(33)]; f += [v ^ (1 << 128) - 1 for v in f]              # iris: linha de 32 pontos preta a partir do ponto v, e o contrario
    (D/"iris_tab.s").write_text("    .globl iris_faixa\n    .align 2\niris_faixa:\n" + "".join("    .long " + ",".join("0x%08X" % (v >> k & 0xFFFFFFFF) for k in (96, 64, 32, 0)) + "\n" for v in f), newline="\n")
    linhas = []
    for y in range(224): c = (int(A[y]) * (y - 111)) >> 8; linhas += [c & 511, 16384 - per[y] * 3 // 8, per[y] >> 7, per[y]]           # altura no mapa, lugar do pico, passo por bloco, volta
    (D/"tunel_tab.s").write_text("    .globl tunel_escala, tunel_linhas, tunel_seno, tunel_estrela\n    .align 2\n" + w("tunel_escala", A.tolist()) + w("tunel_linhas", linhas) + w("tunel_seno", SENO.tolist()) + 'tunel_estrela: .incbin "dados/tunel.bin"\n    .align 2\n', newline="\n")
    try: z = np.load(OUT/"cena_80.npz"); s = np.load(OUT/"obj80.npy")
    except FileNotFoundError: sys.exit()
    m = z["m"][300, 0].astype(int); print("escala: maior diferenca", np.abs(m - A).max(), "em", int(np.abs(m - A).argmax()), "; estrela igual em %.0f%% dos pontos" % (100 * (np.abs((s - t + 7) % 15 - 7) <= 1)[:112].mean()))

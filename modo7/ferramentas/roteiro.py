"""Roteiros de camera do SNES (0A20): interpretador e copia para o Mega Drive, tudo tirado do programa da corrida (bloco 3 da ROM).
Um roteiro mexe em registradores de 16 bits: 0 escala, 2 altura, 5 angulo (1024 = uma volta), 6 horizonte. python roteiro.py = confere com as gravacoes do SNES."""
import base, sys
from base import *
import numpy as np
from dados_rom import bloco
INICIO = 0x3000
def programa(): return bytes(bloco(3))
TAM = {0xF1: 3, 0xF2: 3, 0xF3: 2, 0xF6: 4, 0xF8: 2, 0xF9: 2, 0xFA: 2, 0xFC: 0, 0xFD: 2, 0xFE: 2, 0xFF: 0}
def roda(P, a, reg, junto=None, limite=3000):
    """Devolve [(escala, altura, angulo, horizonte)] de cada quadro. junto(reg) = tarefa que corre ao lado; o comando F9 a encerra. FA 3495 = comeca a escurecer."""
    p = a - INICIO; volta = {}; out = []; eventos = []; reg = list(reg)
    def quadro():
        nonlocal junto
        if junto: junto(reg)
        out.append((reg[0] & 0xFF, reg[2], reg[5], reg[6]))
    while len(out) < limite:
        o = P[p]; w = P[p + 1] | P[p + 2] << 8
        if o < 0x10: reg[o] = w; p += 3
        elif o < 0x20: reg[o & 15] = (reg[o & 15] + w) & 0xFFFF; p += 3
        elif o & 0xF0 in (0x80, 0x90):                         # repete: guarda o contador; cada volta espera um quadro (0x80 nao espera)
            v = volta.get(o, w) - 1 if o in volta else w; p2 = P[p + 3] | P[p + 4] << 8
            if v == 0 and o in volta: del volta[o]; p += 5
            else: volta[o] = v; p = p2 - INICIO
            quadro()
        elif o == 0xFC: quadro(); p += 1
        elif o in (0xFF, 0xFD): break
        elif o == 0xFE: p = w - INICIO
        else:
            eventos.append((len(out), o, w)); p += 1 + TAM[o]
            if o == 0xF9: junto = None
    return out, eventos
def rumo(reg, n=[0]):
    """416D: a escala vai a A0, o horizonte a 38 (56) e a altura a 90, um passo em 2 de cada 4 quadros."""
    n[0] += 1
    if n[0] & 2: return
    for r, alvo in ((0, 0xA0), (6, 0x38), (2, 0x90)):
        if reg[r] != alvo: reg[r] += 1 if reg[r] < alvo else -1
if __name__ == "__main__":
    P = programa(); m = (OUT/"ram_ini.bin").read_bytes(); print("programa igual ao da RAM:", P[0x1000:0x1300] == m[0x4000:0x4300])
    for nome, a, junto in (("vitoria", 0x41A6, rumo), ("largada", 0x3FAC, None)):
        z = np.load(OUT/f"giro_{nome}.npz"); R = z["ram"].astype(int); u = lambda e: R[:, e] | R[:, e + 1] << 8; i = int(z["ini"])
        S = np.stack([u(0xA00), u(0xA04), u(0xA0A), u(0xA0C)], 1); k0 = next(k for k in range(1, len(S)) if (S[k] != S[k-1]).any())
        L, ev = roda(P, a, [S[0][0], 0, S[0][1], 0, 0, S[0][2], S[0][3]] + [0] * 9, junto); L = np.array(L)
        print(nome, hex(a), len(L), "SNES muda em", k0 + i, S[k0].tolist(), "| nossos", L[:2].tolist(), L[-1].tolist(), [(k, hex(o), hex(w)) for k, o, w in ev])
        best = min(((np.abs(L[:len(S) - d] - S[d:d + len(L)][:len(L[:len(S) - d])]).sum(1) > 0).sum(), d) for d in range(0, 100) if len(S) > d); d = best[1]; n = min(len(L), len(S) - d); print("  melhor encaixe: quadro", d + i, "diferentes", best[0], "de", n)
        e = np.nonzero((L[:n] != S[d:d + n]).any(1))[0][:4]; print("  ", [(int(k), L[k].tolist(), S[d + k].tolist()) for k in e])

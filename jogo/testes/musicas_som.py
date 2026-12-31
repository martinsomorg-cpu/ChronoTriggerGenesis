"""Grava as musicas do cartucho pela tela de sons (B ao ligar). Uso: CTMD_ROM=... CTMD_SIMB=... python testes/musicas_som.py PASTA segundos [indices...]  -> PASTA/NN.npy (mono)"""
import sys, os; sys.path.insert(0, 'ferramentas')
import numpy as np, testar as t
P, seg, L = sys.argv[1], float(sys.argv[2]), [int(a) for a in sys.argv[3:]]
os.makedirs(P, exist_ok=True)
t.roda(90, 'B'); t.roda(20)
at = 0
for i in L:
    while at < i: t.roda(3, 'RIGHT'); t.roda(3); at += 1
    t.est['grava'] = False; t.roda(3, 'B'); t.roda(20); t.audio.clear(); t.est['grava'] = True; t.roda(3, 'A'); t.roda(int(seg * 60))
    np.save('%s/%02d.npy' % (P, i), np.frombuffer(bytes(t.audio), np.int16).reshape(-1, 2).astype(np.int32).mean(1).astype(np.int16)); print('est', i, flush=True)

"""Grava do proprio jogo (nucleo de teste) os recortes do redemoinho do portal em cada fase das cores (88 20 1e 04).
No cartucho o jogo so manda a fase certa (objetos.c, fase_pronta). Roda a historia ate 600 d.C. (out/t12.py) com rec_grava = 1.
Saida: ferramentas/fases_portal.pkl, {(cena, elenco): [n, fase...]} em u32, lido pelo converter.py. Depois: conv_e_monta."""
import sys, pickle
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'ferramentas')); sys.path.insert(0, str(RAIZ / 'out'))
import pula, testar
S = pula.simb
fases = {}                                          # (cena, elenco) -> {(chave, quadro, cor): tiles}
orig = pula.roda
def roda(n=1, *b):
    for _ in range(n):
        orig(1, *b)
        c = pula.var('cena_atual')
        if c not in (8, 113): continue
        pula.poke8(S['rec_grava'], 1)
        if not pula.u8(S['circulo']): continue
        dono = pula.u32(S['rec_dono']) & 0xFFFF; chave = pula.u32(S['rec_chave']) & 0xFFFF; buf = pula.u32(S['rec_buf']) & 0xFFFF
        gi = pula.u32(S['giro']) & 0xFFFF
        for v in range(3):
            d = pula.u8(dono + v)
            if not d: continue
            o = S['obj'] + (d - 1) * 80
            if not pula.u8(o + 78) or pula.u16(o + 76) == 0xFFFF: continue
            g = [pula.u8(S['rec_gi'] + v) - 1]             # a vaga de cor usada no recorte (pode ser a de outro da mesma paleta)
            if g[0] < 0: continue
            n = pula.u8(S['rec_n'] + v)
            cor = bytes(pula.u8(gi + g[0] * 535 + 7 + j) for j in range(16))
            ch = pula.u32(chave + (d - 1) * 4)
            if not ch or n > 32: continue
            t = bytes(pula.u8(buf + v * 32 * 32 + j) for j in range(n * 32))
            fases.setdefault((c, pula.u8(o + 70)), {})[ch, pula.u16(o + 74), cor] = t
pula.roda = roda
exec(open(RAIZ / 'out/t12.py', encoding='utf8').read())
saida = {}
for k, f in fases.items():
    if len(f) < 4: continue                         # so quem gira de verdade
    z = [len(f)]
    for (ch, q, cor), t in f.items():
        z += [ch, q << 16 | len(t) // 32] + [int.from_bytes(cor[i:i + 4], 'big') for i in range(0, 16, 4)]
        z += [int.from_bytes(t[i:i + 4], 'big') for i in range(0, len(t), 4)]
    saida[k] = z
    print('cena', k[0], 'elenco', k[1], 'fases', len(f), 'tiles', sorted({len(t) // 32 for t in f.values()}))
pickle.dump(saida, open(RAIZ / 'ferramentas/fases_portal.pkl', 'wb'))

"""Relogio do tempo da Epoch: as imagens do fundo ondulado, mostrador, letras, nomes e ponteiro -> dados/relogio_tab.s.  Le out/relogio.npz (relogio_grava.py)."""
from base import *
import numpy as np
D = M7/"dados"; z = dict(np.load(OUT/"relogio.npz")); o = z["oam"].astype(int); v = z["vram"]; cor = z["cor"].astype(int)
W = lambda n, x: f"{n}:\n" + "".join("    .word " + ",".join(str(int(q)) for q in x[i:i + 16]) + "\n" for i in range(0, len(x), 16)); BY = lambda n, x: f"{n}:\n" + "".join("    .byte " + ",".join(str(int(q) & 255) for q in x[i:i + 24]) + "\n" for i in range(0, len(x), 24)) + "    .align 2\n"
md = lambda c: (lambda q: q[2] << 9 | q[1] << 5 | q[0] << 1)(np.clip(np.round(np.asarray(c) / 31 * 7), 0, 7).astype(int))
# matriz: A = 256 cos(linha + quadro), B a mesma 32 linhas atras
A, B = z["m"][200, 0].astype(int), z["m"][200, 1].astype(int); y = np.arange(224); FASE = next(f for f in range(256) if np.abs(np.round(256 * np.cos((y + f) * np.pi / 128)) - A).max() <= 2); assert np.abs(np.round(256 * np.cos((y + FASE - 32) * np.pi / 128)) - B).max() <= 2; assert np.abs(z["m"][301, 0].astype(int) - np.round(256 * np.cos((y + FASE + 101) * np.pi / 128))).max() <= 2
# Fundo: 256 pontos x 112 fileiras de 2 linhas, cada ponto pela conta do SNES: u = A x + B y, v = B x + A y (meio em 128, 111).  Cada fileira e uma reta da textura (64 x 32, que se repete) num angulo
# que so depende de linha + quadro; o lugar muda com a linha.  Imagens prontas custariam 1.190 KB: aqui cada um dos 128 angulos guarda alguns FIOS (retas compridas), e a fileira e o pedaco do fio que passa pelo lugar certo.
# Os 15 tons do SNES viram 8 classes, cada uma com DUAS cores em xadrez: no modo de sombra os degraus tem 18 de 255, e a media de duas da meio degrau; elas se afastam em canais opostos, e o olho nao ve a trama.
mp = v[0:0x8000:2].reshape(128, 128); px = v[1:0x8000:2].reshape(256, 8, 8); T = px[mp].transpose(0, 2, 1, 3).reshape(1024, 1024); assert (T[:32, :64] == T[32:64, 64:128]).all(); T = T[:32, :64]; assert 1 <= T.min() and T.max() <= 15
hist = np.bincount(T.ravel(), minlength=16)[1:] + 1.; cc = cor[40:2000:16, 1:16].astype(float); FQ = lambda a, b: (hist[None, a:b, None] * (cc[:, a:b] - (cc[:, a:b] * hist[None, a:b, None]).sum(1, keepdims=True) / hist[a:b].sum()) ** 2).sum()
best = {(0, 0): (0, [])}
for n in range(1, 9):
    for e in range(1, 16):
        op = [(best[n-1, q][0] + FQ(q, e), best[n-1, q][1] + [(q, e)]) for q in range(e) if (n-1, q) in best]
        if op: best[n, e] = min(op)
CL = best[8, 15][1]; de = np.zeros(16, int); print("classes", CL)
for j, (a, b) in enumerate(CL): de[a+1:b+1] = j
def fios():
    TOL = float(__import__('os').environ.get('TOL', '1.6')); rr = np.arange(112); fio, onde_, lugar, erro_ = bytearray(), [], np.zeros((128, 112), int), []
    for n in range(128):
        a, b = np.cos((2 * n + 1) * np.pi / 128), np.cos((2 * n + 1 - 32) * np.pi / 128); p = np.stack([-128 * a + b * (2 * rr + 1 - 111), -128 * b + a * (2 * rr + 1 - 111)], 1) % [64, 32]; falta = np.ones(112, bool); tt = np.arange(4096); fs = []
        while falta.any():                       # o fio que cobre mais fileiras por ponto guardado (a menos de TOL pontos da textura do lugar exato)
            m = None; idx = np.nonzero(falta)[0]
            for s0 in idx[::max(1, len(idx) // 12)]:
                o = p[s0] - [a * (s0 & 1), b * (s0 & 1)]; d = (o + np.outer(tt, [a, b]) - p[idx][:, None] + [32, 16]) % [64, 32] - [32, 16]; ok = (np.hypot(d[..., 0], d[..., 1]) < TOL) & ((idx[:, None] + tt) % 2 == 0)      # xadrez: o ponto par do fio cai no ponto par da fileira par
                pr = np.where(ok.any(1), ok.argmax(1), 10 ** 6); q = np.sort(pr); g_ = np.arange(1, len(q) + 1) / (q + 260); k = int(g_.argmax())
                if m is None or g_[k] > m[0]: m = (g_[k], o, int(q[k]), pr)
            _, o, L, pr = m; falta[idx[pr <= L]] = False; w = np.floor(o + np.outer(np.arange((L + 260 + 3) // 4 * 4), [a, b])).astype(int); fs.append(de[T[w[:, 1] % 32, w[:, 0] % 64]])
        c = np.concatenate(fs); ini = np.concatenate([np.arange(q, q + len(f) - 259) for q, f in zip(np.cumsum([0] + [len(f) for f in fs]), fs)]); J = np.lib.stride_tricks.sliding_window_view(c, 256)[ini]
        for r in rr:                             # de todos os pedacos de todos os fios do angulo, o de desenho mais parecido
            X = np.arange(256); w = de[T[np.floor(p[r, 1] + b * X).astype(int) % 32, np.floor(p[r, 0] + a * X).astype(int) % 64]]; k = ini % 2 == r % 2; e = np.abs(J[k].astype(int) - w).mean(1); m = int(e.argmin()); lugar[n, r] = ini[k][m]; erro_.append(e[m])
        i = (c * 2 + (np.arange(len(c)) & 1)).astype(np.uint8); onde_.append(len(fio)); fio += (i[0::2] << 4 | i[1::2]).tobytes()
    (D/"relogio.bin").write_bytes(fio); assert lugar.max() < 65536; print("fios: %d KB, erro medio %.2f classe de 8, pior fileira %.2f" % (len(fio) // 1024, np.mean(erro_), max(erro_)))
    return onde_, lugar
onde_, lugar = fios()
# cores do fundo: uma amostra a cada 16 quadros
Yl = np.array([.3, .59, .11]); PASSOS = np.array(list(__import__("itertools").product((-1, 0, 1, 2), repeat=3)))
NV = np.array([0, 16, 32, 48.5, 66.5, 83.5, 98, 115])      # os 8 tons da sombra como o emulador os mostra
L1, L2, TOM = [float(v) for v in __import__('os').environ.get('DUPLA', '6,6,5').split(',')]      # diferenca de claridade aceita no par, castigo do que passa dela e do tom errado
def dupla(alvo):            # dois tons de sombra (0 a 7 por canal) cuja media e a cor pedida (0 a 255)
    O = np.floor(alvo / 16.4).astype(int) + PASSOS; O = O[(O.min(1) >= 0) & (O.max(1) < 8)]; a, b = np.triu_indices(len(O)); d = NV[O[a]] - NV[O[b]]; e = (np.array([1.2, 1.6, 1.]) * ((NV[O[a]] + NV[O[b]]) / 2 - alvo) ** 2).sum(1) + L2 * np.maximum(np.abs(d @ Yl) - L1, 0) ** 2 + TOM * ((lambda g: g - (g @ Yl)[:, None])((NV[O[a]] + NV[O[b]]) / 2 - alvo) ** 2).sum(1) + .02 * (d ** 2).sum(1) + 200 * (np.abs(d).max(1) > 19) + 14 * (np.abs(d).max(1) == 0)
    k = int(e.argmin()); return sorted((O[a[k]].tolist(), O[b[k]].tolist()), key=lambda q: np.dot(q, Yl))
def alvo_(k, a, b): c = (cor[k][a+1:b+1] * hist[a:b, None]).sum(0) / hist[a:b].sum() * 255 / 31; return np.minimum(c * min(1, 115 / max(c.max(), 1)) ** .7, 115)      # tom acima do teto da sombra: baixa os tres canais, para nao mudar de cor
def tons(k): return [q[2] << 9 | q[1] << 5 | q[0] << 1 for a, b in CL for q in dupla(alvo_(k, a, b))]
cs = [q for k in range(36, 2100, 16) for q in tons(k)]
# blocos de sprite
base_ = (int(z["obsel"]) & 7) << 14; b_ = np.unpackbits(v[base_:base_ + 16384].reshape(512, 2, 8, 2), axis=-1, bitorder="big").reshape(512, 2, 8, 2, 8); TT = (b_[:, 0, :, 0] | b_[:, 0, :, 1] << 1 | b_[:, 1, :, 0] << 2 | b_[:, 1, :, 1] << 3).astype(np.uint8)
pontos = lambda q: ((q[:, ::2] << 4) | q[:, 1::2]).astype(np.uint8).tobytes()
S = o[190]; S = S[S[:, 1] < 224]; dial = S[S[:, 6] == 4]; blob = b"".join(pontos(TT[t + d]) for t in dial[:, 4] for d in (0, 16, 1, 17)); ds = [q for i, s in enumerate(dial) for q in (s[1] + 128, 5 << 8, i * 4, s[0] + 128)]
assert (dial[:, 2:4] == 0).all() if dial[:, 2:4].any() == 0 else True
eras = [(1290, "65M"), (1090, "12000"), (190, "600"), (290, "1000"), (390, "1999"), (490, "2300"), (590, "Fim")]; let = {}; E = []
def bloco(t):
    if t not in let: let[t] = len(let)
    return let[t]
[bloco(t) for t in range(78, 85)]
sp = lambda k: tuple((int(q), int(z["jan"][k, 0][q]), int(z["jan"][k, 1][q])) for q in range(60, 170) if z["jan"][k, 1][q] >= z["jan"][k, 0][q])
nomes = []
for k, n in eras:
    s = o[k]; s = s[(s[:, 1] < 224) & (s[:, 6] == 0)]; linha = [q for q in s if 78 <= q[4] <= 84]; txt = [q for q in s if not 78 <= q[4] <= 84]; assert [q[4] for q in linha] == [79, 79, 81] + [83] * (len(linha) - 4) + [84], n; nomes.append((linha[0], len(linha), txt))
P0 = {n: sp(k) for k, n in eras}; cam = []
for k in range(1395, 1900):
    s = sp(k)
    if s and (not cam or cam[-1] != s): cam.append(s)
ini = cam.index(P0["65M"]); cam = cam[ini:]; pos = [cam.index(P0[n]) for _, n in eras]; print("ponteiro:", len(cam), "posicoes; descanso", pos); assert pos == sorted(pos) and len(set(cam)) == len(cam)
faltam = {sp(k) for k in range(150, 2100)} - set(cam); print("formas fora do caminho:", len(faltam))
pt, pi = [], []
for s in cam:
    x0 = min(q[1] for q in s); y0 = s[0][0]; assert max(q[2] for q in s) - x0 < 48 and len(s) <= 48 and [q[0] for q in s] == list(range(y0, y0 + len(s))); pi.append(len(pt)); pt += [x0, y0, len(s)] + [q for _, a, b in s for q in (a - x0, b - x0)]
    if len(pt) & 1: pt.append(0)
s = "    .align 2\n" + "".join(f"    .globl relogio_{n}\n" for n in "fundo fio lugar cores blocos letras mostrador eras pont pontp pal".split()) + "relogio_fio: .incbin \"dados/relogio.bin\"\nrelogio_fundo:\n" + "".join(f"    .long relogio_fio+{q}\n" for q in onde_) + W("relogio_lugar", lugar.ravel())
s += W("relogio_cores", [len(cs) // 16] + cs) + W("relogio_mostrador", [len(dial)] + ds) + W("relogio_pal", [0] + [md(cor[190][192 + i]) for i in range(1, 16)] + [0] + [md(cor[190][128 + i]) for i in range(1, 15)] + [0x666]) + BY("relogio_pont", pt) + W("relogio_pontp", pi)
for i, (l, n, txt) in enumerate(nomes): s += W(f"relogio_t{i}", [len(txt)] + [q for t in txt for q in (t[1] + 128, bloco(int(t[4])), t[0] + 128)])
s += "relogio_eras:\n" + "".join(f"    .long relogio_t{i}\n    .word {l[0] + 128},{l[1] + 128},{l[3]},{n},{pos[i]},0\n" for i, (l, n, _) in enumerate(nomes))
let_ = sorted(let, key=let.get); (D/"relogio_spr.bin").write_bytes(blob + b"".join(pontos(TT[t]) for t in let_)); s += f"relogio_blocos: .incbin \"dados/relogio_spr.bin\"\nrelogio_letras: .word {len(dial) * 4},{len(let_)},{FASE - 200 & 255}\n    .align 2\n"; (D/"relogio_tab.s").write_text(s, newline="\n")
print("letras", len(let_), "blocos", len(dial) * 4, "KB", ((D/"relogio.bin").stat().st_size + (D/"relogio_spr.bin").stat().st_size + len(pt) + len(cs) * 2) // 1024, "fase", FASE, "vira do mostrador", dial[:, 2:4].any())

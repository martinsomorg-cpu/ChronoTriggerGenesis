"""Dados da FF 9B (o portal que leva o grupo depois da luta com o Magus, cena 172; programa 5 do modulo C3): python gate9b.py -> dados/gate9b.s e dados/gate9b_*.bin
Precisa de out/t9b.npz (ve9g.py) e out/t9b_1/2/3/5.npz (cena9b.py e grava9b.py). A sala, as cores e o que varia por quadro vem da gravacao; os quadros das pessoas e as listas de poses, da ROM."""
import numpy as np, math, sys
from base import *
from ppu import Quadro
DADOS = OUT.parent / "dados"; ROMS = open(OUT.parent.parent / "jogo/dados_privados/rom.sfc", "rb").read(); E4 = 0x240000
w16 = lambda a: int.from_bytes(ROMS[a:a+2], "little"); l24 = lambda a: int.from_bytes(ROMS[a:a+3], "little") & 0x3FFFFF
z = np.load(OUT/"t9b_2.npz"); q = z["q"]; D = z["dp"]; foto = z["foto"]; g = np.load(OUT/"t9b.npz"); gq = g["q"]; Q0 = 72; T = 1231 - Q0; GATE_LADO1 = 461      # onde comecam as pecas na memoria de video (cena_gate.c)
at = lambda k: D[k - int(q[0])]; gt = {int(a): i for i, a in enumerate(gq)}; mos, h3, cor3 = g["mos"] >> 4, g["h3"], g["cor"]
cg = z["cg"].astype(int); vram = z["vram"]
def tiles(base, bpp, n):
    a = vram[base:base + n * 8 * bpp].reshape(n, bpp // 2, 8, 2); b = np.unpackbits(a[..., None], axis=-1); return (b * (1 << np.arange(bpp)).reshape(1, bpp // 2, 1, 2, 1)).sum((1, 3)).astype(np.uint8)
# ---- a sala: indice de cor do SNES por ponto (0 = transparente)
mapa = g["mapa"][0].ravel()[:1024].reshape(32, 32).astype(int); t4 = tiles(0x2000, 4, 1024)
def celula(m):
    p = t4[m & 1023]; p = p[:, ::-1] if m & 0x4000 else p; p = p[::-1] if m & 0x8000 else p; return np.where(p, p + (m >> 10 & 7) * 16, 0)
sala = np.concatenate([np.concatenate([celula(int(m)) for m in l], 1) for l in mapa]); rgb = cg[sala].astype(float); 
fim = max(y for y in range(224) if foto[30][y].max() > 8) + 1; print("linhas visiveis", fim, "pontos transparentes na sala", int((sala[:224] == 0).sum()))
tela = np.roll(rgb, -1, 0)[:224]; transp = np.roll(sala, -1, 0)[:224] == 0
if (np.abs(tela[:200] - foto[30][:200] / 255 * 31).mean() > 2): print("ATENCAO: a sala nao bate com a foto", np.abs(tela[:200] - foto[30][:200] / 255 * 31).mean())
def mosaico(im, n): y, x = np.arange(im.shape[0]) // n * n, np.arange(im.shape[1]) // n * n; return im[y][:, x]
telas = [np.where(transp[..., None], tela, (tela + mosaico(tela, n)) / 2) for n in range(1, 9)]
for t in telas: t[fim:] = 0
PISO = float(__import__('os').environ.get('PISO', 0.9)); chao = lambda a: np.maximum(0, a - PISO * np.clip(1 - a.max(-1, keepdims=True) / 14, 0, 1))      # o preto da sala no SNES e (2,2,2), que aqui vira 0: os tons escuros descem junto, para a parede guardar o relevo contra o fundo
telas = [chao(t) for t in telas]; rgb = chao(rgb)
# ---- duas paletas (PAL0 com 11 cores livres: 1 a 4 sao do portal)
md = lambda c: np.clip(np.floor(np.asarray(c, float) * 7 / 31 + 0.5), 0, 7).astype(int)
TODAS = np.array([(r, g_, b) for r in range(8) for g_ in range(8) for b in range(8)])
def dist(a, c):                                  # erro entre a cor pedida (0 a 7, com fracao) e as do Mega: brilho, cada canal e o tom
    d = np.asarray(a, float)[:, None] - np.asarray(c, float)[None]; A = np.asarray(a, float)[:, None]; perde = lambda i, j: np.where((d[..., i] - d[..., j]) * (A[..., i] - A[..., j]) > 0, 2.0, 1.0); return (d ** 2 * [.6, 1.2, .3]).sum(-1) + perde(0, 1) * (d[..., 0] - d[..., 1]) ** 2 + .5 * perde(2, 1) * (d[..., 2] - d[..., 1]) ** 2
def junta(cores, pesos, n):                      # as n cores do Mega que melhor servem: poe uma por vez a que mais ajuda, depois troca enquanto melhora
    A = np.array(cores, float); w = np.array(pesos, float); k = np.argsort(-w)[:3000]; A, w = A[k], w[k]; D = dist(A, TODAS); L = []; m = D[:, 0] * 1.0      # o preto do fundo ja existe
    for _ in range(n): j = int((np.minimum(D, m[:, None]) * w[:, None]).sum(0).argmin()); L.append(j); m = np.minimum(m, D[:, j])
    for _ in range(3):
        for i in range(n): r = D[:, [0] + L[:i] + L[i+1:]].min(1); L[i] = int((np.minimum(D, r[:, None]) * w[:, None]).sum(0).argmin())
    return sorted({tuple(int(v) for v in TODAS[j]) for j in L if j}, key=sum)
blk = lambda im: im.reshape(im.shape[0] // 8, 8, im.shape[1] // 8, 8, -1).transpose(0, 2, 1, 3, 4).reshape(-1, 64, im.shape[2])
amostra = np.concatenate([blk(telas[k]) for k in (0, 1, 3, 7)]) * 7 / 31; peso = np.where(amostra.max(-1) > 0.9, 1.0, 0.0)
def cabe(P, a): d = dist(a.reshape(-1, 3), [(0, 0, 0)] + P).reshape(*a.shape[:2], -1); return d.argmin(-1), d.min(-1)
med = (amostra * peso[..., None]).sum(1) / np.maximum(peso.sum(1), 1)[:, None]; dono = (med[:, 0] > med[:, 2]).astype(int); cheio = peso.sum(1) > 0
for volta in range(6):
    P = []
    for k, n in ((0, 11), (1, 15)):
        a = amostra[(dono == k) & cheio].reshape(-1, 3); a = a[a.max(1) > 0.9]; c, m = np.unique(np.round(a * 2) / 2, axis=0, return_counts=True); P.append(junta(c, m, n))
    dono = np.stack([cabe(p, amostra)[1].sum(1) for p in P]).argmin(0)
print("paletas", len(P[0]), len(P[1]), "erro medio", round(float(np.sqrt(np.stack([cabe(p, amostra)[1].sum(1) for p in P]).min(0).mean() / 64 / 7)), 3))
# ---- blocos
class Banco:
    def __init__(s): s.t = {}; s.L = []
    def poe(s, b):                               # b: 8x8 de indices; devolve (numero, viradas)
        for f, v in ((0, b), (0x800, b[:, ::-1]), (0x1000, b[::-1]), (0x1800, b[::-1, ::-1])):
            n = s.t.get(v.tobytes())
            if n is not None: return n, f
        s.t[b.tobytes()] = len(s.L); s.L.append(b.copy()); return len(s.L) - 1, 0
    def bytes(s): a = np.array(s.L, np.uint8).reshape(-1, 32, 2); return (a[..., 0] << 4 | a[..., 1]).astype(np.uint8).tobytes()
def pinta(im):                                   # tela -> (paleta, indices) por casa
    a = blk(im) * 7 / 31; r = [cabe(p, a) for p in P]; k = np.stack([e.sum(1) for _, e in r]).argmin(0); i = np.where(k[:, None] == 0, r[0][0] + 4 * (r[0][0] > 0), r[1][0]); return k, i.reshape(-1, 8, 8).astype(np.uint8)
S = ["    .globl gate_tela, gate_blocos, gate_peca, gate_pecas, gate_pecas_n, gate_quadro, gate_onda, gate_fundo, gate_cor, gate_corpo, gate_pose, gate_portal", "    .align 2"]; W = lambda L: "\n".join("    .word " + ",".join(str(int(v) & 0xFFFF) for v in L[i:i+16]) for i in range(0, len(L), 16))
def arq(nome, b): (DADOS / f"gate9b_{nome}.bin").write_bytes(bytes(b)); return f'.incbin "dados/gate9b_{nome}.bin"'
tot = []; Lt = []; mapas = b""; blocos = b""
for im in telas:                                 # mapa com numero de bloco a partir de 1 (0 = vazio); o C soma a base do lado que nao esta na tela
    k, i = pinta(im); B = Banco(); m = []
    for kk, b in zip(k, i):
        if not b.any(): m.append(0); continue
        n, f = B.poe(b); m.append((n + 1) | f | int(kk) << 13)
    Lt.append((len(blocos), len(B.L))); mapas += np.array(m, ">u2").tobytes(); blocos += B.bytes(); tot.append(len(B.L))
assert max(tot) < GATE_LADO1, max(tot); print("blocos por tela", tot, len(blocos) // 1024, "KB")
# pecas: as casas da sala inteira (32 x 32), com 1, 2, 4 e 8 pontos de mosaico; o escuro fica vazado
k, i = pinta(rgb); B = Banco(); pal = [np.array([(0, 0, 0)] * 5 + P[0] + [(0, 0, 0)] * 15)[:16], np.array([(0, 0, 0)] + P[1] + [(0, 0, 0)] * 15)[:16]]; pecas = []
for n in (1, 2, 4, 8):
    m = []
    for c in range(1024):
        b = i[c]; b = b[np.arange(8) // n * n][:, np.arange(8) // n * n]; b = np.where(pal[k[c]][b].max(-1) <= 1, 0, b).astype(np.uint8)
        if (sala[c // 32 * 8:c // 32 * 8 + 8, c % 32 * 8:c % 32 * 8 + 8] == 0).all(): m.append(0x8000)       # casa sem nada: o fundo aparece inteiro, sem a metade
        elif not b.any(): m.append(0)
        else: x, f = B.poe(b); m.append((x + GATE_LADO1) | f | int(k[c]) << 13)
    pecas += m
print("blocos das pecas", len(B.L), len(B.L) / 32, "KB")
# ---- o que muda por quadro: a, b do giro, mosaico, raio, lugar e lado de cada um
def sen(a): v = int(abs(math.sin((a & 1023) * 2 * math.pi / 1024)) * 255.999); return v if (a & 1023) >= 512 else -v
def par(v, e): p = (abs(v) * (e >> 2 & 63) & 0xFFFF) >> 3; return p if v >= 0 else -p
U = lambda d, a: int(d[a]) | int(d[a + 1]) << 8; quadros = []; onda = []; musica = 0
for t in range(T):
    d = at(Q0 + t - 3 if t >= 3 else Q0); e = at(Q0 + t - 1); a = U(d, 0xA0A); s = U(d, 0xA00) & 255; f = at(Q0 + t); L = [par(sen(a + 256), s) & 0xFFFF, par(sen(a), s) & 0xFFFF]; igual = (a & 1023) == 512 and s >> 2 == 8
    if not musica and at(Q0 + t)[0x38A] == 0x3A: musica = t
    m = int(mos[gt[Q0 + t]]); xy = [int(v) for r in range(3) for v in (e[0x54 + 22 * r], e[0x55 + 22 * r])]; faces = sum((int(e[0x65 + 22 * r]) & 3) << 2 * r for r in range(3))
    quadros.append(L + [m << 8 | int(f[0x3F])] + [xy[0] << 8 | xy[1], xy[2] << 8 | xy[3], xy[4] << 8 | xy[5], faces << 8 | igual | next((k for k in range(3) if (cor3[gt[Q0 + t]][21:24] == cg[[21 + (i + k) % 3 for i in range(3)]]).all()), 0) << 1])      # bits 1 e 2: a volta das cores do portal
anda = [t for t in range(T) if not quadros[t][6] & 1]; r_ = [x[2] & 255 for x in quadros]; corta = max(t for t in range(1, T) if r_[t] == max(r_)) + 1; print("anda de", anda[0], "a", anda[-1], "corta", corta, "paradas no meio", anda[-1] - anda[0] + 1 - len(anda)); print("musica 58 no quadro", musica, "| igual ao original em", sum(x[6] & 1 for x in quadros), "de", T)
H = np.stack([h3[gt[Q0 + t]] for t in range(T)]).astype(int) & 15; ok = np.mean([(H[t + 1][:-1] == H[t][1:]).mean() for t in range(260, T - 1, 9)]); print("onda: linha y do quadro t+1 = linha y+1 do t:", round(float(ok), 3))
onda = np.concatenate([H[260][:1].repeat(0), [H[t][0] for t in range(T)], H[T - 1][1:]]); onda = np.concatenate([onda, np.repeat(onda[-1:], 8)])[:(T + 224 + 1) // 2 * 2]
# ---- o desenho do portal: 16 x 16, repetido
m3 = g["map3"][100].astype(int); nb = 0x7000 * 0; t2 = None
base3 = int(np.frombuffer(g["t3"][100], np.uint8).size); t2 = np.frombuffer(g["t3"][100], np.uint8); a = t2.reshape(-1, 1, 8, 2); b = np.unpackbits(a[..., None], axis=-1); t2 = (b * np.array([1, 2]).reshape(1, 1, 1, 2, 1)).sum((1, 3)).astype(np.uint8)
def c3(m): p = t2[m & 1023]; p = p[:, ::-1] if m & 0x4000 else p; return p[::-1] if m & 0x8000 else p
pad = np.concatenate([np.concatenate([c3(int(m3[y, x])) for x in (0, 1)], 1) for y in (0, 1)]); print("portal: indices", np.unique(pad, return_counts=True))
pad = np.where(pad == 0, 4, pad); fundo = []
for h in range(16):
    for y in range(16):
        l = np.roll(pad[(y + 1 + h) & 15], -h); fundo += [int(l[j]) << 12 | int(l[j+1]) << 8 | int(l[j+2]) << 4 | int(l[j+3]) for j in range(0, 16, 4)]
# ---- pessoas
AN = [0x41, 0x35, 0x22, 0x34, 0x03, 0x00, 0x3C]; pos = []; corpo = {}
for s in range(7):
    f = w16(E4 + 0x2600 + 2 * s); qq = (w16(E4 + 0x2602 + 2 * s) - f) // 2; d = w16(E4 + 0x2800 + 2 * s)
    for face in range(4):
        p = E4 + f + [0, qq // 2, qq, qq + qq // 2][face] + 4 * AN[s]; r = E4 + d + 4 * AN[s]; j = 0; L = []
        while ROMS[p + j] != 0xFF and j < 4: L.append((s, ROMS[p + j], ROMS[r + j])); corpo.setdefault((s, ROMS[p + j]), len(corpo)); j += 1
        pos.append(L)
def quadro(s, n):
    tl, fr = l24(E4 + 0x2000 + 3 * s), l24(E4 + 0x2300 + 3 * s) + n * 40; T8 = []
    for j in range(16):
        e = w16(fr + 2 * j); a = np.frombuffer(ROMS, np.uint8, 32, tl + (e & 0x7FF) * 32).reshape(1, 2, 8, 2); b = np.unpackbits(a[..., None], axis=-1); b = (b * np.array([1, 2, 4, 8]).reshape(1, 2, 1, 2, 1)).sum((1, 3))[0].astype(np.uint8); T8.append(b[:, ::-1] if e & 0x4000 else b)
    o = [int(v) if v < 128 else int(v) - 256 for v in ROMS[fr + 32:fr + 40]]; return [T8[k] for j in range(4) for k in (2 * j, 2 * j + 8, 2 * j + 1, 2 * j + 9)], o
cores_p = {0: cg[208:224], 4: cg[224:240], 6: cg[144:160]}
for x in (1, 2, 3, 5): cores_p[x] = np.load(OUT/f"t9b_{x}.npz")["cg"][240:256].astype(int)
def conj(sets, n):                               # paleta comum e a troca de indices de cada um
    us = {s: np.bincount(np.concatenate([np.array(quadro(s, f)[0]).ravel() for (a, f) in corpo if a == s]), minlength=16) for s in sets}; c = [md(cores_p[s][i]) for s in sets for i in range(1, 16) if us[s][i]]; p = [us[s][i] for s in sets for i in range(1, 16) if us[s][i]]
    un = {}; [un.__setitem__(tuple(a), un.get(tuple(a), 0) + b) for a, b in zip(c, p)]; J = junta(list(un), list(un.values()), n - 1); J += [(0, 0, 0)] * (15 - len(J)); usa = np.array(J[:n], float)
    return J, {s: np.array([0] + [int((((cores_p[s][i] * 7 / 31 - usa) ** 2) * [2, 4, 1]).sum(1).argmin()) + 1 for i in range(1, 16)], np.uint8) for s in sets}
P2, tr = conj((0, 6), 15); P3 = {}; trx = {}
for x in (1, 2, 3, 5): P3[x], r = conj((4, x), 13); trx[4, x] = r[4]; tr[x] = r[x]
desenhos = []; ofs = {}; dxy = []; ordem = sorted(corpo, key=corpo.get); vezes = {}
for (s, n) in ordem:
    b, o = quadro(s, n); vezes[s, n] = len(desenhos); dxy.append(o)
    for x in ((1, 2, 3, 5) if s == 4 else (0,)): c = np.stack(b); c = (trx[4, x] if s == 4 else tr[s])[c].reshape(-1, 32, 2); desenhos.append((c[..., 0] << 4 | c[..., 1]).astype(np.uint8).tobytes())
print("quadros de pessoas", len(ordem), "desenhos", len(desenhos), len(desenhos) // 2, "KB")
cram = lambda c: int(c[2]) << 9 | int(c[1]) << 5 | int(c[0]) << 1
v = cg[21:24].astype(float); print("cores do portal", v.tolist()); po = [[cram(np.clip(np.round(c * f * 7 / 31), 0, 7)) for c in v] for f in (1, 2)]
C = [[0] + [0] * 3 + [0] + [cram(c) for c in P[0]], [0] + [cram(c) for c in P[1]], [0] + [cram(c) for c in P2]]; C = [c + [0] * (16 - len(c)) for c in C] + [([0] + [cram(c) for c in P3[x]])[:16] for x in (1, 2, 3, 5)]
S += ["gate_tela:                               | mapas das 8 telas (28 x 32)", arq("tela", mapas), "gate_blocos:                             | e onde comecam os blocos de cada uma: deslocamento e quantos"] + [f"    .long gate_bl+{a}\n    .long {n}" for a, n in Lt]
S += ["gate_peca:", W(pecas), "gate_pecas_n:", W([len(B.L)]), "gate_quadro:", W([v for l in quadros for v in l]), "gate_fundo:", W(fundo), "gate_cor:", W([v for c in C for v in c]), "gate_portal:", W(po[0] + po[1])]
S += ["gate_onda:", W([int(v) << 7 for v in onda]), "gate_recorte:"] + ["    .long " + ",".join(str((0xFFFFFFFF << (32 - 4 * v) & 0xFFFFFFFF if v else 0) ^ x) for v, x in ((max(0, min(8, i - 128)), 0),)) + "," + str((1 << 4 * max(0, min(8, i - 128))) - 1) for i in range(257)] + [ "gate_corpo:                              | por quadro de pessoa: primeiro desenho e 4 pares x, y"] + [W([vezes[k]]) + "\n    .byte " + ",".join(str(v & 255) for v in o) for k, o in zip(ordem, dxy)]
S += ["gate_pose:                               | 7 pessoas x 4 lados x 4: quadro (255 = volta) e tempo", "    .byte " + ",".join(f"{corpo[L[j][0], L[j][1]]},{L[j][2]}" if j < len(L) else "255,0" for L in pos for j in range(4)), "    .align 2"]
S += ["gate_pecas:", arq("pecas", B.bytes()), "gate_bl:", arq("blocos", blocos), "gate_pessoas:", arq("pessoas", b"".join(desenhos))]
S = [__import__("re").sub(r" +\|.*$", "", l) for l in S]
rm = max(x[2] & 255 for x in quadros); S += ["gate_meia:", arq("meia", bytes(max(0, min(255, math.isqrt(r * r - y * y))) if y < r else 0 for r in range(rm + 1) for y in range(112)))]; print("maior raio", rm)
S[0] += ", gate_pessoas, gate_recorte, gate_meia"; (DADOS / "gate9b.s").write_text("\n".join(("" if l.endswith(":") or ":  " in l or l.startswith("    ") else "    ") + l for l in S) + "\n", "utf8")
(DADOS / "gate9b.h").write_text(f"#define GATE_T {T}\n#define GATE_MUSICA {musica}\n#define GATE_LINHAS {fim}\n#define GATE_LADO1 {GATE_LADO1}\n#define GATE_ANDA {anda[0]}\n#define GATE_PARA {anda[-1]}\n#define GATE_CORTA {corta}\n"); print("quadros", T, "maior tela", max(tot))

"""Material do motor de giro (src/m7_giro.c), tirado da ROM: a pista em 3 reducoes (1/2, 1/4 e 1/8), cada ponto ja com o par de cores do Mega Drive, a paleta e as tabelas.
A textura e guardada em espiral: a linha v comeca onde a v-1 acaba (andar 256 pontos para o lado = descer 1), para a volta na horizontal nao custar nada.
Outra cena = outra textura, outra paleta e outros roteiros:  gera(nome, T, rgb, poses)."""
import base
from base import *
import numpy as np
from cores import lab, CLARO, escolhe, palavra, MD, LAB_MD
D = M7/"dados"
GRUPOS = [2] * 20 + [3] * 8; assert sum(GRUPOS) == 64              # fileiras vizinhas que dividem a mesma escala (o erro nas pontas fica abaixo de 1 ponto)
def grupos_(G=GRUPOS):
    q = 0
    for g in G: yield range(q, q + g); q += g
class FormaLivre:
    """Qualquer escala por linha: S(y) = escala na linha y quando a camera pede 256. A linha da tela que mostra o ponto que a camera olha vem em cada pose, no lugar da altura."""
    def __init__(s, nome, S, perto=512, grupos=GRUPOS, alturas=None):
        s.grupos = grupos; assert sum(grupos) == 64; n = len(S); a, e = divmod(n, 64); assert 2 <= a <= 4; s.alturas = [a + 1] * e + [a] * (64 - e) if S[0] < S[-1] or a < 3 else [a] * (64 - e) + [a + 1] * e
        if alturas: assert sum(alturas) == n and len(alturas) == 64; s.alturas = list(alturas)
        y = 0; s.nome, s.fil, s.linhas, s.perto, s.pivo, s.q0 = nome, [], n, perto, 256, None
        for h in s.alturas: s.fil.append((y + (h - 1) / 2, h)); y += h
        v = [float(np.mean(S[int(r - (h - 1) / 2):int(r + (h - 1) / 2) + 1])) for r, h in s.fil]; s.S = [np.mean([v[k] for k in g]) / 256 for g in grupos_(grupos)]; s.v = v
class Forma:
    """Como as 64 fileiras do motor cobrem a tela, do horizonte para baixo: quantas linhas cada uma ocupa e o q0 da perspectiva (escala = K * 255 / (linha + q0))."""
    def __init__(s, nome, alturas, q0, grupos=GRUPOS):
        s.grupos = grupos; assert sum(grupos) == len(alturas) <= 72; y = 0; s.nome, s.alturas, s.q0, s.fil = nome, alturas, q0, []
        for a in alturas: s.fil.append((y + (a - 1) / 2, a)); y += a
        s.linhas, s.perto, s.pivo = y, 512, 223 + q0
        s.S = [K_ * 255 / (np.mean([s.fil[k][0] for k in g]) + q0) for K_ in (1,) for g in grupos_(grupos)]; s.w = [4080 * (1 - s.pivo / (r + q0)) for r, _ in s.fil]
PISTA = Forma("pista", [2] * 24 + [3] * 40, 24)
def grupos_por(alt, tol=6):
    """Junta fileiras vizinhas na mesma escala enquanto o erro na borda da tela ficar em ate tol pontos."""
    y = np.cumsum([0] + alt[:-1]) + (np.array(alt) - 1) / 2; g = [1, 1]; i = 2      # as duas primeiras, sozinhas, sao as pretas do horizonte
    while i < len(alt):
        q = 1
        while i + q < len(alt) and q < 8 and 128 * (y[i+q] - y[i]) / 2 / ((y[i+q] + y[i]) / 2 + 24) <= tol: q += 1
        g.append(q); i += q
    return g
_A = [2] * 36 + [3, 3, 2] * 12; PISTA72 = Forma("pista72", _A, 24, grupos_por(_A))      # corrida: 9 faixas de 2-2-2-2 linhas e 12 de 3-3-2, para cada faixa de 8 linhas (sprites dos brancos) ter fileiras inteiras
NMIN, NMAX = 6, 66
import os
CONTRASTE = float(os.environ.get("CONTRASTE", ".12"))
def reduz(T, rgb, f):
    a = (rgb[T] / 31.) ; h, w, _ = a.shape; return a.reshape(h // f, f, w // f, f, 3).mean((1, 3))
PESO = np.array([1, 1.6, 1.6])                                                 # o tom conta mais que o brilho: marrom nao pode virar cinza
LM = lab(CLARO) * PESO
IGUAL, CROMA = 0, 1                      # castigo do par de duas cores iguais (vira bloco: juiz_aspecto.py) e reforco do colorido do alvo (so no que ja tem cor: pedra cinza continua cinza)
GRAO = float(os.environ.get('GRAO26', '18'))      # quanto (de 255) os pares de um mesmo tom podem se afastar em claridade
LISO = None                              # limite da diferenca de brilho dentro de um par (de 255); 9,6 = o quadriculado nao aparece (juiz_trama.py)
def custo(L, A, B, MA, MB): return ((L - lab((A + B) / 2) * PESO) ** 2).sum(-1) + CONTRASTE * (MA - MB)[..., 0] ** 2 + CONTRASTE * .2 * ((MA - MB)[..., 1:] ** 2).sum(-1) + (0 if LISO is None else 4 * np.maximum(0, np.abs((A - B) @ np.array([.3, .59, .11])) * 238 - LISO) ** 2 + 60 * np.maximum(0, np.abs(A - B).max(-1) * 7 - 1.01) + IGUAL * (np.abs(A - B).max(-1) == 0))
def paleta(alvos, n=15):
    """15 cores escolhidas ja contando que cada ponto vai ser um par delas lado a lado."""
    c = (alvos * 15).round().astype(int); u, i = np.unique(c, axis=0, return_inverse=True); h = np.bincount(i.ravel()).astype(float); k = np.argsort(-h)[:150]; c_ = np.nonzero(h > h.sum() * 2e-4)[0]; c_ = c_[np.argsort(-u[c_].sum(1))[:12]]; k = np.unique(np.append(k, c_)) if paleta.forca < .5 else k; h = h[k] ** paleta.forca; L = lab(u[k] / 15) * PESO
    todos = np.stack([custo(L[:, None], CLARO[a], CLARO, LM[a], LM) for a in range(512)], 1).astype(np.float32)      # [alvo, cor a, cor b]
    P = []
    def melhor(Q):
        base_ = todos[:, Q][:, :, Q].min((1, 2)) if Q else np.full(len(h), 1e9); novo = np.minimum(todos[:, Q].min(1), todos[:, range(512), range(512)]) if Q else todos[:, range(512), range(512)]
        c = h @ np.minimum(base_[:, None], novo); m = int(c.argmin()); return m, c[m]
    if paleta.forca < .5: P = [int(((CLARO - np.percentile(u[c_] / 15, 60, axis=0)) ** 2).sum(1).argmin())]; print('presa', P[0])      # a cor mais clara fica presa: na conta geral ela perdia o lugar e a nuvem branca saia azul
    pr = len(P)
    for _ in range(n - pr): P.append(melhor(P)[0])
    ant = 1e18
    for _ in range(8):
        for z in range(pr, n): Q = P[:z] + P[z+1:]; m, e = melhor(Q); P[z] = m
        if e >= ant - 1e-6: break
        ant = e
    return P
paleta.forca = .75                       # abaixo disso, cores raras (nuvens da Terra) pesam mais, e os tons mais claros entram na conta mesmo sendo poucos
def pares(P): a, b = np.triu_indices(len(P)); return a, b
def pinta(im, P):
    P = np.array(P); a, b = pares(P); c = (im * 62).round().astype(int); u, i = np.unique(c.reshape(-1, 3), axis=0, return_inverse=True)
    k = np.concatenate([custo((lab(x / 62) * PESO)[:, None], CLARO[P[a]], CLARO[P[b]], LM[P[a]], LM[P[b]]).argmin(1) for x in np.array_split(u, 20)])[i].reshape(im.shape[:2])
    if IGUAL:                            # grao, como em giro_sombra.py: cada tom sai em tres pares, espalhados ponto a ponto, com a media no tom certo
        from giro_sombra import ruido
        Yy = np.array([.3, .59, .11]); m = (CLARO[P[a]] + CLARO[P[b]]) / 2 * 255; ym = m @ Yy; cz = m.mean(1); liso = (a == b); K = []
        for x in np.array_split(u, 20):
            n = custo((lab(x / 62) * PESO)[:, None], CLARO[P[a]], CLARO[P[b]], LM[P[a]], LM[P[b]]); p = n.argmin(1); r = np.arange(len(x)); z = x / 62 * 255; falta = z - m[p]; d = m[None] - m[p][:, None]; dd = d ** 2 @ Yy + 1e-6
            t = np.clip((d * falta[:, None]) @ Yy / dd, .38, .5) * (dd > 1); e = falta[:, None] - t[..., None] * d; longe = 1e6 * (np.abs(ym[None] - ym[p][:, None]) > GRAO) + .3 * (n - n.min(1, keepdims=True)); croma = lambda e: 2 * ((e - e.mean(-1, keepdims=True)) ** 2).sum(-1)
            q = ((e ** 2).sum(-1) + croma(e) + 60 * (dd < 1) + longe).argmin(1); e = m[None] - z[:, None]
            o = ((e ** 2).sum(-1) + croma(e) + longe + 400 * (np.abs(cz[None] - cz[p][:, None]) < 2) + 400 * (np.abs(cz[None] - cz[q][:, None]) < 2) + 250 * liso[None]).argmin(1); ok = np.abs(ym[o] - ym[p]) <= GRAO; o = np.where(ok, o, p); K.append(np.stack([p, q, o, t[r, q] * 1000], 1))
        p, q, o, t = np.concatenate(K)[i.ravel()].T; t = t / 1000; z = ruido(*im.shape[:2]).ravel(); k = np.where(z < t, q, np.where((z - t) / (1 - t) < .5, o, p)).astype(int).reshape(im.shape[:2])
    a, b = a + 1, b + 1
    return (a[k] << 4 | b[k]).astype(np.uint8)                    # sempre na mesma ordem: a rolagem de linha do motor desloca as linhas impares 1 ponto e vira xadrez
def nivel(S): return 0 if S <= 512 else 1 if S <= 1024 else 2
def faixa(poses, F=PISTA, volta=(0, 0, 0)):
    """Fileiras da textura usadas em cada reducao, por todas as poses (escala, altura, angulo, horizonte, y do foco[, forma[, x]]), e as colunas usadas na primeira."""
    lo, hi = [9e9] * 3, [-9e9] * 3; ul, uh = 9e9, -9e9
    for p in {tuple(p) for p in poses}:
        K, h, a, hz, fy = p[:5]; f = p[5] if len(p) > 5 else F; fx = p[6] if len(p) > 6 else 0; t = a * np.pi / 512; ct, st = np.cos(t), np.sin(t)
        for g, s in zip(grupos_(f.grupos), f.S):
            S = min(2047, K * s); hh = 0 if f.q0 is None else h; L = nivel(S); L = max(L, int(S > f.perto))
            for k in g:
                if f.fil[k][0] + hz > 225: continue
                w = float(np.clip(f.v[k] * (f.fil[k][0] - h) / 16, -32000, 32000)) if f.q0 is None else 4080 * (1 - (f.pivo - hz) / (f.fil[k][0] + f.q0)); m = K * w / 4096; d = S / 256 * 130; v = fy - hh * ct - m * ct; e = abs(st) * d; u = fx - hh * st - m * st
                if volta[L]: v = (v // (2 << L)) % volta[L] * (2 << L)          # o motor poe o meio da fileira sempre na mesma volta da textura
                lo[L] = min(lo[L], (v - e) / (2 << L) - (5 if volta[L] else 2)); hi[L] = max(hi[L], (v + e) / (2 << L) + (6 if volta[L] else 3))
                if not L: ul, uh = min(ul, u - abs(ct) * d), max(uh, u + abs(ct) * d)
    faixa.colunas = faixa.conteudo or (ul, uh); return [(int(np.floor(a)), int(np.ceil(b))) if b > a else (0, 0) for a, b in zip(lo, hi)]
faixa.conteudo = None
def tocado(poses, F, volta, fx, tab, n):
    """Que bytes da textura alguma pose le (com 2 pontos de folga em volta): o resto e furo, onde outro dado pode morar."""
    us = np.zeros(n + 2048, bool); x = np.arange(-130, 131, 1.0)
    for p in {tuple(p) for p in poses}:
        K, h, a, hz, fy = p[:5]; f = p[5] if len(p) > 5 else F; X = p[6] if len(p) > 6 else 0; t = a * np.pi / 512; ct, st = np.cos(t), np.sin(t)
        for g, s in zip(grupos_(f.grupos), f.S):
            S = min(2047, K * s); hh = 0 if f.q0 is None else h; L = max(nivel(S), int(S > f.perto)); q = 2 << L; o, lo = tab[L]
            for k in g:
                if f.fil[k][0] + hz > 225: continue
                w = float(np.clip(f.v[k] * (f.fil[k][0] - h) / 16, -32000, 32000)) if f.q0 is None else 4080 * (1 - (f.pivo - hz) / (f.fil[k][0] + f.q0)); m = K * w / 4096; v = (fy - hh * ct - m * ct) / q; u = (X - hh * st - m * st) / q
                if volta[L]: v = v % volta[L]
                for sg in (1, -1):
                    vv = np.floor(v + sg * st * S / 256 * x / q).astype(int); uu = np.floor(u - 0 + ct * S / 256 * x / q).astype(int)
                    for du in (-2, -1, 0, 1, 2):
                        c = ((uu + du + 128) >> 8) if False else 0; i = o + (vv - lo) * 256 + ((uu + du) % 256 if L < 0 else (uu + du - (int(np.floor(u)) // 256) * 256)); 
                        for dv in (-256, 0, 256): us[np.clip(i + dv, 0, n + 2047)] = True
    return us[:n]
def encurta(poses, F, im, fx, volta, passo, MARGEM=10):
    """Cada metade da fileira anda para um lado so: a que sobe e, sem espaco antes, comeca uma volta adiante (m7_giro_a.s, .Lvolta). Assim a textura que da a volta guarda a sobra so no fim.
    Devolve, por reducao: (primeira, ultima + 1, mascara, fileira a partir da qual o meio cabe sem pular) ou None, quando nao encolhe."""
    r = []
    for L in range(3):
        P = volta[L] or 0; H = len(im[L]) if fx[L][1] > fx[L][0] else 0
        if H and not P: P = next((q for q in (32, 64, 128, 256, 512) if H % q == 0 and q < fx[L][1] - fx[L][0] and (im[L] == np.roll(im[L], q, 0)).all()), 0)
        if not P: r.append(None); continue
        E = 0
        for p in {tuple(p) for p in poses}:
            f = p[5] if len(p) > 5 else F; st = abs(np.sin(p[2] * np.pi / 512))
            for g, s in zip(grupos_(f.grupos), f.S):
                S = min(2047, p[0] * s)
                if max(nivel(S), int(S > f.perto)) == L and any(f.fil[k][0] + p[3] <= 225 for k in g): E = max(E, (st + 1 / 128) * S / 256 * 130 / (2 << L))
        E = int(np.ceil(E)) + 1; n = (-MARGEM, P + E + MARGEM); r.append((*n, P - 1, E) if E < 128 * 256 // passo[L] and n[1] - n[0] < fx[L][1] - fx[L][0] else None)
    return r
def variantes():
    """Pedacos de programa que preenchem 16 pontos da tela: um para cada passo (n meios pontos da textura em 16 pontos da tela). O programa da fileira cobre meia tela e roda duas vezes."""
    s = []
    for n in range(NMIN, NMAX + 1):
        for k in range(16):
            j = int((k + .5) * n / 16); d = k * 4 + (k >> 2) * 4 + 2
            s += [0x3768, 2 * j, d]                                                 # move.w 2j(a0),d(a3)
        s += [0x41E8, 2 * n, 0x4E75]                                         # lea 2n(a0),a0 / rts
    return s
ENCURTA = True      # ENCURTA = False: cena com texturas de nevoa (o limite vale para a textura da tabela)
CHEIO = CLARO; import os; MEDE = os.environ.get('MEDE')
def gera(nome, T, rgb, poses, F=PISTA, sombra=False, pronta=None):
    """sombra: a cena liga o modo de sombra do Mega Drive e o chao fica em prioridade baixa: cada cor sai com metade do brilho, e os degraus escuros ficam duas vezes mais finos.  pronta: (as 15 cores, funcao que pinta), de giro_sombra.py"""
    global CLARO, LM
    CLARO = CHEIO * (.5 if sombra else 1); LM = lab(CLARO) * PESO
    niveis = [reduz(T, rgb, 2 << L) for L in range(3)]; niveis = [np.clip(x.mean(-1, keepdims=True) + (x - x.mean(-1, keepdims=True)) * (1 + (CROMA - 1) * np.clip((np.ptp(x, -1)[..., None] - .15) / .25, 0, 1)), 0, 1) for x in niveis] if CROMA != 1 else niveis; fx = faixa(poses, F); H = [len(x) for x in niveis]
    if len(T) == 1024 and (T == np.roll(T, 512, 0)).all(): H = [h // 2 for h in H]
    fv = faixa(poses, F, H); volta = [h if b - a < d - c else 0 for h, (a, b), (c, d) in zip(H, fv, fx)]; antes = sum(d - c for c, d in fx) // 4; fx = [v if m else x for v, x, m in zip(fv, fx, volta)]; print("fileiras usadas em cada reducao", fx, "voltas", volta, "KB antes", antes)
    L = next(k for k in range(3) if fx[k][1] > fx[k][0]); im = niveis[L]; lo, hi = fx[L]; usa = im[np.arange(lo, hi) % len(im)]; P, pinta_ = pronta or (paleta(usa.reshape(-1, 3)), pinta); print("cores", [tuple(int(x) for x in MD[p]) for p in P])
    if LISO is not None:                     # pares lisos arredondam sempre para o mesmo lado: o alvo dos tons escuros se desloca ate a media do chao pintado bater com a da textura
        cz = np.vstack([[[0] * 3], .75 * CLARO[P] + .25 * MD[P] / 7.5]); x = niveis[L][::2, ::2]; m = (x.mean(-1) < .3); d = np.zeros(3)
        for _ in range(12): k = pinta_(np.clip(x + d * m[..., None], 0, 1), P); r = (cz[k >> 4] + cz[k & 15]) / 2; d = np.clip(d + .5 * (x[m] - r[m]).mean(0), -.09, .09)
        print("deslocamento dos escuros", d.round(3)); p0 = pinta_; pinta_ = lambda im, P: p0(np.clip(im + d * (im.mean(-1) < .3)[..., None], 0, 1), P)
    blob, tab, passo = bytearray(), [], [256] * 3
    for L, (im, (lo, hi)) in enumerate(zip(niveis, fx)):
        k = pinta_(im, P); H, W = k.shape
        if hi <= lo: tab.append((0, 0)); continue
        if W > 256:                          # a volta da textura nao cabe em 256 pontos: guarda so as colunas usadas, cada uma no seu lugar da espiral
            c = int((faixa.colunas[0] + faixa.colunas[1]) / 4); assert faixa.colunas[1] - faixa.colunas[0] <= 512, "colunas demais"; n = np.zeros((H, 256), np.uint8); q = np.arange(c - 128, c + 128); n[:, q % 256] = k[:, q % W]; k, W = n, 256
        p = 128 if L and (W % 128 == 0 or 128 % W == 0) and (k == np.roll(k, 128, 1)).all() else 256; passo[L] = p      # a reducao que se repete a cada 128 pontos anda 128 por fileira: metade do tamanho
        if volta[L] and p == 128: lo, hi = lo - 4, hi + 4
        v = np.arange(lo, hi)[:, None]; u = np.arange(p)[None]; tab.append((len(blob), lo)); blob += k[(v + (u >= p // 2)) % H, u % W].tobytes()
    if MEDE: us = tocado(poses, F, volta, fx, tab, len(blob)); cort = [o for o, _ in tab] + [len(blob)]; print("TOCADO", nome, "%.0f%% de %d KB" % (us.mean() * 100, len(blob) // 1024), "por reducao", [("%.0f%%" % (us[a:b].mean() * 100), (b - a) // 1024, k_.shape[1] if 0 else "") for a, b in zip(cort, cort[1:]) if b > a]); return niveis, P, blob, tab
    (D/f"{nome}.bin").write_bytes(blob); (D/f"{nome}_cor.bin").write_bytes(b"".join(int(x).to_bytes(2, "big") for x in [0] + [palavra(p) for p in P]))
    # o .bin inteiro fica para as contas de cor (filme_md.py); para a ROM vai o _rom.bin, sem a sobra de um dos lados
    fim = [(lo + ((min([t[0] for t, f in zip(tab[L + 1:], fx[L + 1:]) if f[1] > f[0]] + [len(blob)]) - o) // p)) if fx[L][1] > fx[L][0] else 0 for L, ((o, lo), p) in enumerate(zip(tab, passo))]
    pintada = [np.frombuffer(bytes(blob[o:o + (f - lo) * p]), np.uint8).reshape(-1, p) if f else np.zeros((0, p), np.uint8) for (o, lo), p, f in zip(tab, passo, fim)]
    enc = encurta(poses, F, niveis, [(lo, f) for (_, lo), f in zip(tab, fim)], volta, passo) if ENCURTA else [None] * 3; curta, tab2, lim = bytearray(), [], []
    for L, (x, (o, lo), p) in enumerate(zip(pintada, tab, passo)):
        if enc[L]:
            a, b, m, E = enc[L]; n = m + 1; i = (np.arange(a, b) - lo) % n; assert len(x) >= n and (x[:len(x) - n] == x[n:]).all(), "a textura nao se repete"; print("encurta", nome, L, len(x), "->", b - a, "fileiras de", p); x = x[i]; lo, volta[L] = a, n; lim.append(str(E))
        else: lim.append("0")
        tab2.append((len(curta), lo) if len(x) else (0, 0)); curta += x.tobytes()
    (D/f"{nome}_rom.bin").write_bytes(curta); tab_, tab = tab, tab2
    with open(D/f"{nome}_tab.s", "w") as f: f.write(f"    .globl {nome}_tab\n    .align 2\n{nome}_tab: .long " + ",".join(f"{nome}_tex+{o - lo * p}" for (o, lo), p in zip(tab, passo)) + "\n    .word " + ",".join(str(h - 1 if h else 65535) for h in volta) + "," + ",".join("7" if p == 128 else "8" for p in passo) + "\n" + "    .word " + ",".join(lim) + "\n"); tab = tab_
    from PIL import Image
    k = pinta_(niveis[0][30:200], P); C = np.vstack([[[0] * 3], MD[P] * (18.2 if sombra else 36.4)]); j = np.stack([C[k >> 4], C[k & 15]], 2).reshape(k.shape[0], -1, 3).repeat(2, 0)
    Image.fromarray(np.vstack([j, (np.repeat(np.repeat(niveis[0][30:200], 2, 0), 2, 1) * 255)]).astype("uint8")).save(OUT/f"{nome}.png")
    print(nome, len(blob) // 1024, "KB"); return niveis, P, blob, tab
W_ = lambda n, v: f"{n}:\n" + "".join("    .word " + ",".join(map(str, v[i:i+14])) + "\n" for i in range(0, len(v), 14))
def texto_forma(F):
    n = "giro_forma_" + F.nome; l = [x for g, s in zip(F.grupos, F.S) for x in (g, min(65535, int(s * 2048 + .5)))]
    livre = F.q0 is None; inv = [int(4080 * 256 / (r + F.q0) + .5) for r, _ in F.fil] if not livre else [x for v, (r, _) in zip(F.v, F.fil) for x in (int(round(min(v, 8000))), int(round(2 * r)))]
    return W_(n + "_g", l + [0]) + W_(n + "_i", inv) + f"{n}_a: .byte " + ",".join(map(str, list(F.alturas) + [255, 255])) + f"\n    .align 2\n    .globl {n}\n{n}: .long {n}_g,{n}_i,{n}_a\n    .word {F.pivo},{F.linhas}\n    .long {int(F.perto * 2048)},{n + '_i' if livre else 0}\n"
def tabelas(formas=(PISTA,)):
    with open(D/"giro_tabelas.s", "w") as f:
        f.write("    .globl giro_variantes, giro_seno\n    .align 2\n" + W_("giro_seno", [int(round(16384 * np.sin(k * np.pi / 512))) for k in range(1280)]) + W_("giro_variantes", variantes()))
        for F in formas: f.write(texto_forma(F))
LONGE = float(os.environ.get('LONGE', '2'))        # nevoa a partir da qual a textura de perto fica de fora
def gera_nevoa(nome, T, rgb, poses, F, C, nevoa, brancos):
    """Textura do chao que gira com a nevoa pronta.  C: as 16 cores; nevoa: {grupo: quanto o SNES tira de cada canal (0 a 31)}, os pretos inteiros = 13 para cima"""
    import giro_sombra as G; gi = [g for g, n in enumerate(F.grupos) for _ in range(n)]; blob, guarda = bytearray(), {}; passo = [256, 128, 128]
    def usa(grupos, longe=False):              # longe: so da segunda reducao para cima (a primeira custa uns 80 KB por nevoa e serve a menos de 1/4 dessas fileiras): o motor le o 1 no lugar do endereco
        lo, hi = [9e9] * 3, [-9e9] * 3
        for K, h, a, hz, fy in {tuple(p) for p in poses}:
            t = a * np.pi / 512; ct, st = np.cos(t), np.sin(t)
            for k, (r, _) in enumerate(F.fil):
                if gi[k] not in grupos or r + hz > 225: continue
                S = min(2047, K * F.S[gi[k]]); L = max(nivel(S), int(S > F.perto), int(longe)); m = K * 4080 * (1 - (F.pivo - hz) / (r + F.q0)) / 4096; e = abs(st) * S / 256 * 130; v = fy - h * ct - m * ct; lo[L] = min(lo[L], (v - e) / (2 << L) - 3); hi[L] = max(hi[L], (v + e) / (2 << L) + 4)
        return [(int(np.floor(a)), int(np.ceil(b))) if b > a else None for a, b in zip(lo, hi)]
    def grava(tira, faixas, longe=False):
        r = []
        for L, fx in enumerate(faixas):
            if not fx: r.append(None); continue
            k = G.pinta2(*[np.maximum(x - tira / 31, 0) for x in G.metades(T, rgb, 2 << L)], C, brancos(tira)); H, W = k.shape; p = passo[L]; assert W in (128, 256) or (k == np.roll(k, 128, 1)).all()
            v = np.arange(*fx)[:, None]; u = np.arange(p)[None]; b = k[(v + (u >= p // 2)) % H, u % W].tobytes(); o = guarda.setdefault(b, len(blob)); r.append(o - fx[0] * p)
            if o == len(blob): blob.extend(b)
        q = next(x for x in r if x is not None); return [f"{nome}_tex+{q if x is None else x}" if i or not longe else "1" for i, x in enumerate(r)]
    tab = grava(0, usa([g for g in range(len(F.grupos)) if g not in nevoa])); igual = {e: grava(e, usa([g for g in nevoa if nevoa[g] == e], e >= LONGE), e >= LONGE) for e in sorted(set(nevoa.values())) if e < 13}; nev = [igual[e] for g, e in sorted(nevoa.items()) if e < 13]      # grupos com a mesma nevoa usam a mesma textura
    (D/f"{nome}.bin").write_bytes(blob); (D/f"{nome}_cor.bin").write_bytes(b"\0\0" + b"".join(int(palavra(p)).to_bytes(2, "big") for p in C[1:]))
    with open(D/f"{nome}_tab.s", "w") as f: f.write(f"    .globl {nome}_tab, {nome}_nevoa\n    .align 2\n{nome}_tab: .long " + ",".join(tab) + f"\n    .word 65535,65535,65535,8,7,7\n    .word 0,0,0\n{nome}_nevoa: .long " + ",".join(x for g in nev for x in g) + ",0\n")
    print(nome, len(blob) // 1024, "KB com a nevoa")
if __name__ == "__main__":
    from dados_rom import textura, cores
    import roteiro as R
    P = R.programa(); vit = R.roda(P, 0x41A6, [0x60, 0x50, 0, 0, 0, 0, 0x38] + [0] * 9, R.rumo)[0]; lar = R.roda(P, 0x3FAC, [0] * 5 + [0, 0x38] + [0] * 9)[0]
    vit += R.roda(P, 0x41A6, [0x7F, 0x6F, 0, 0, 0, 0, 0x57] + [0] * 9, R.rumo)[0]; tabelas((PISTA, PISTA72))
    import giro_sombra, cor_perto as K; poses = [(k, h, a, hz, 248) for k, h, a, hz in vit + lar]; T, rgb = textura(), cores(); C = K.prepara({n: giro_sombra.metades(T, rgb, 1 << n) for n in (1, 2, 3)}, T, rgb); nev = K.nevoa(PISTA72); K.linhas(PISTA72, nev); giro_sombra.pinta2 = K.pinta
    gera_nevoa("giro_pista", T, rgb, poses, PISTA72, C, nev, lambda e: K.LIMIAR - e / 31 * .8 if e else K.LIMIAR)
    # roteiros da camera, tais como estao no programa do SNES
    a, b = 0x3FAC - 0x3000, 0x4300 - 0x3000; (D/"roteiros.bin").write_bytes(P[a:b])

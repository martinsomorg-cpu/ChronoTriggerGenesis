"""Cores do chao que gira na corrida (largada e volta da vitoria), no modo de sombra e sem quadriculado.
- 14 cores escuras + o preto (0) + o branco no indice 14. As de 8 em diante so entram como a segunda cor de um par: assim o bit alto de cada byte diz se ali ha branco, e o motor acha os brancos com um teste so. Por que o 14: um sprite que copia o proprio chao mostra so o indice 14 com brilho cheio (regra do video do Mega Drive), e o resto continua igual.
- Um ponto pode juntar duas cores lado a lado so quando elas tem quase a mesma claridade: o tom fica no meio e o olho nao ve listra.
- E quase nunca uma cor so: o chao do SNES tem grao de 1 ponto, e a cor chapada em pares de 2 x 3 linhas vira bloco.
- A nevoa do horizonte vem pronta em texturas proprias, uma por grupo de fileiras (giro_nevoa): degraus finos, sem gastar tempo.
Le a pista da ROM; grava dados/giro_pista_luz.s (as fileiras pretas e as linhas de cada faixa de 8) e pinta para giro_tex.py."""
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import base
from base import *
import numpy as np
from cores import lab, SOMBRA, CLARO, MD
Y = np.array([.3, .59, .11]); LIM = 7.5; IDX = [i for i in range(1, 16) if i != 14]; BRANCO = 14; LIMIAR = 19.5; LISA = float(os.environ.get('LISA', '75'))      # LISA: castigo do ponto de uma cor so. O chao do SNES tem grao de 1 ponto; dois tons quase iguais lado a lado (menos de 7,5 de 255: um passo so de verde ja passa) fazem o mesmo, e a cor chapada vira bloco (juiz_aspecto.py)
CAND = [p for p in range(512) if np.ptp(MD[p]) <= 2 and not (MD[p].max() <= 3 and MD[p][1] > MD[p][2] and MD[p][1] >= MD[p][0])]      # os tons escuros do SNES ali sao marrons ou cinza: sem verde-oliva no horizonte
MASC = np.array([(a, b) for a in range(16) for b in range(16)])
# Os degraus de brilho variam: o aparelho tem os de cores.py; quase todo emulador, degraus iguais. As cores servem aos dois, com mais peso para o do aparelho. O tom conta mais que a claridade: a estrada nao pode sair amarela.
TELAS = [(SOMBRA, (SOMBRA * 255) @ Y), (MD / 14., (MD / 14. * 255) @ Y)]; PT = (.75, .25); PESO = np.array([1, 1.5, 1.5]); lb = lambda x: lab(x) * PESO
def metades(T, rgb, f):
    """A textura reduzida f vezes, com o ponto da esquerda e o da direita de cada par: as duas metades do quadrado f x f.  A ordem dos dois so vale com a camera de frente; nas outras direcoes sobra o grao do chao (uma textura por direcao foi testada: 1,4 MB a mais e a mesma medida)."""
    a = rgb[T] / 31.; h, w, _ = a.shape; a = a.reshape(h // f, f, w // f, f, 3); return a[:, :, :, f // 2:].mean((1, 3)), a[:, :, :, :f // 2].mean((1, 3))
def pares_alvo(T, rgb, n=260):
    """Pares de tons (esquerda, direita) mais comuns do chao, com peso; os brancos ficam de fora."""
    v = []
    for f in (2, 4):
        v.append(np.concatenate(metades(T, rgb, f), 2).reshape(-1, 6))
    v = (np.concatenate(v) * 15.5).round().astype(int); u, h = np.unique(v, axis=0, return_counts=True); u = u * 2.; k = (u[:, :3] + u[:, 3:]) @ Y / 2 < LIMIAR; u, h = u[k], h[k].astype(float); u = np.minimum(u, 31)
    # junta os parecidos: os n mais comuns, e cada um dos outros soma no mais perto
    A = np.concatenate([lb(u[:, :3] / 31), lb(u[:, 3:] / 31)], 1); w = h ** .8; c = [int(w.argmax())]; dist = ((A - A[c[0]]) ** 2).sum(1)
    for _ in range(n - 1): c.append(int((w * dist).argmax())); dist = np.minimum(dist, ((A - A[c[-1]]) ** 2).sum(1))
    q = np.concatenate([((x[:, None] - A[c][None]) ** 2).sum(-1).argmin(1) for x in np.array_split(A, 40)]); H = np.bincount(q, weights=h, minlength=n) ** .85; return u[c], H / H.sum()
W1, W2, SOLTA = 1.0, float(os.environ.get("W2", ".25")), float(os.environ.get("SOLTA", ".25"))      # peso do tom medio do par e do detalhe (cada ponto no seu lugar); quanto do contraste do SNES o par pode passar de LIM
PODE = np.array([a < int(os.environ.get("ESQ", "8")) and a != 14 and b != 14 for a, b in MASC])      # de 8 em diante so como ponto da direita: o motor acha o branco (14) pelo bit alto do byte
VIVO = float(os.environ.get('VIVO', '1.15'))      # os degraus do Mega Drive puxam os tons fracos para o cinza: pede um pouco mais de cor para sair a do SNES (juiz_aspecto.py)
# A pista do SNES alterna faixas de cinza esverdeado e de bege, quase da mesma claridade: sozinha, a procura juntava as duas numa cor so e a estrada saia lisa (juiz_aspecto.py, "grosso").
ESTRADA = {1: (6, 6, 6), 2: (6, 7, 6), 3: (7, 7, 6), 4: (7, 6, 6), 5: (1, 1, 1)}      # cores presas a ela (a 5 e o cinza mais escuro, para a passagem do horizonte); o teto da sombra (7) fica pouco abaixo do bege, entao o tom da pista baixa ESC para os dois caberem com a diferenca do SNES
ESC = float(os.environ.get('ESC', '.96')); LIVRES = [i for i in IDX if i not in ESTRADA]
def pista(x): k = np.clip((x @ Y - 11.5) / 1., 0, 1)[..., None] * (np.ptp(x, -1)[..., None] < 4); return x * (1 - k * (1 - ESC))
def vivo(x, k=None): m = x.mean(-1, keepdims=True); return np.clip(m + (x - m) * (k or VIVO), 0, 31)
def notas(al, C):
    """erro de cada par de tons do SNES (n x 6, de 0 a 31) com cada um dos 256 pares de cores"""
    t = 0; L_, R_ = pista(vivo(al[:, :3])), pista(vivo(al[:, 3:])); dl = np.abs((L_ - R_) @ Y) * 255 / 31
    for f, (S, L) in zip(PT, TELAS):
        c = lb(S[C]); m = lb((S[C][:, None] + S[C][None]) / 2).reshape(256, 3); a, b, z = lb(L_ / 31), lb(R_ / 31), lb((L_ + R_) / 62); q = lambda x, y: ((x[:, None] - y[None]) ** 2).sum(-1); da, db = q(a, c), q(b, c)
        dif = np.abs(L[C][:, None] - L[C][None]).ravel(); t = t + f * (W1 * q(z, m) + W2 / 2 * (da[:, :, None] + db[:, None]).reshape(len(al), 256) + 4 * np.maximum(dif[None] - LIM - SOLTA * dl[:, None], 0) ** 2)
    D_ = MD[C].astype(int); x = D_[:, None] - D_[None]; torta = ((np.abs(x).max(-1) > 1) | ((x > 0).any(-1) & (x < 0).any(-1))).ravel(); return t + 30 * torta[None] + LISA * (C[:, None] == C[None]).ravel()[None]
def escolhe2(u, h, semente, N=5000):
    """u: pares de tons, ja com os da nevoa.  Fica com as 14 cores que menos erram."""
    rng = np.random.default_rng(semente); med = (u[:, :3] + u[:, 3:]) @ Y / 2; GR = [np.nonzero(med > 11)[0], np.nonzero((med <= 11) & (med > 5))[0], np.nonzero(med <= 5)[0]]
    def nota(C):
        d = notas(u, C); d[:, ~PODE] = 1e9; q = d.argmin(1); t = (h * d[np.arange(len(d)), q]).sum()
        for g in GR:
            for f, (S, _) in zip(PT, TELAS): m = lb((S[C][:, None] + S[C][None]) / 2).reshape(256, 3); z = lb(pista(vivo((u[g, :3] + u[g, 3:]) / 2)) / 31); t += 4 * f * h[g].sum() * (((h[g, None] * (m[q[g]] - z)).sum(0) / h[g].sum()) ** 2).sum()
        return t
    C = np.zeros(16, int); C[IDX] = rng.choice(CAND, 14); C[BRANCO] = 511
    for i, c in ESTRADA.items(): C[i] = int(np.nonzero((MD == c).all(1))[0][0])
    e = nota(C); m = (e, C.copy())
    for it in range(N):
        Q = C.copy(); z = rng.random()
        if z < .1: a, b = rng.choice(LIVRES, 2, replace=False); Q[a], Q[b] = Q[b], Q[a]
        elif z < .75: j = rng.choice(LIVRES); w = np.clip(MD[Q[j]].astype(int) + rng.integers(-1, 2, 3), 0, 7); Q[j] = int(np.nonzero((MD == w).all(1))[0][0])
        if z < .75 and z >= .1 and Q[j] not in CAND: continue
        elif z >= .75: Q[rng.choice(LIVRES)] = rng.choice(CAND)
        f = nota(Q)
        if f < e or rng.random() < np.exp((e - f) / max(e * .02 * (1 - it / N), 1e-9)): C, e = Q, f
        if e < m[0]: m = (e, C.copy())
    return m
GRAO = float(os.environ.get('GRAO', '9'))      # quanto (de 255) os dois pares misturados num mesmo tom podem se afastar em claridade
MINIMO = float(os.environ.get('MINIMO', '.3'))      # o segundo par entra ao menos nesta parte dos pontos, mesmo quando o tom cai certo num so: chapado, o chao vira bloco
TERCEIRO = float(os.environ.get('TERCEIRO', '.45'))
def ruido(h, w): y, x = np.indices((h, w)); return (52.9829189 * ((.06711056 * x + .00583715 * y) % 1)) % 1
def mistura(u, C):
    """Para cada tom (n x 6, de 0 a 31): o melhor par de cores, um segundo par do outro lado do tom e a parte que cabe a ele. Espalhados na textura, os dois dao o tom exato e o grao que o chao do SNES tem."""
    A = SOMBRA[C]; m = ((A[:, None] + A[None]) / 2).reshape(256, 3) * 255; ym = m @ Y; ruim = np.where(PODE, 0, 1e9); p, q, t, o = [], [], [], []; cz = m.mean(1)
    for x in np.array_split(u, max(1, len(u) // 2000)):
        n = notas(x, C) + ruim; a = n.argmin(1); z = pista(vivo((x[:, :3] + x[:, 3:]) / 2)) * 255 / 31; falta = z - m[a]
        d = m[None] - m[a][:, None]; dd = (d ** 2 @ Y) + 1e-6; k = np.clip((d * falta[:, None]) @ Y / dd, MINIMO, .5) * (dd > 1); resto = ((falta[:, None] - k[..., None] * d) ** 2 * [1, 1, 1.2]).sum(-1) + 2 * ((falta[:, None] - k[..., None] * d) @ np.array([1, -1, 0])) ** 2      # o que ainda falta depois de misturar
        resto = resto + 60 * (dd < 1) + ruim + np.where(np.abs(ym[None] - ym[a][:, None]) > GRAO, 1e6, 0) + .08 * (n - n.min(1, keepdims=True)); b = resto.argmin(1); r = np.arange(len(x))
        e_ = m[None] - z[:, None]; tr = (e_ ** 2 * [.6, 1.2, .6]).sum(-1) + 2 * ((e_ - e_.mean(-1, keepdims=True)) ** 2).sum(-1) + ruim + .5 * (n - n.min(1, keepdims=True)) + 400 * (np.abs(cz[None] - cz[a][:, None]) < 2) + 400 * (np.abs(cz[None] - cz[b][:, None]) < 2) + 250 * (C[:, None] == C[None]).ravel()[None]; o.append(tr.argmin(1)); p.append(a); q.append(b); t.append(k[r, b])      # o terceiro: perto do tom pedido, so para dois vizinhos sairem iguais menos vezes
    return np.concatenate(p), np.concatenate(q), np.concatenate(t), np.concatenate(o)
def pinta2(l, r, C, limiar=None):
    """l, r: as duas metades (0 a 1) -> bytes"""
    c = np.concatenate([l, r], 2); c = (c * 62).round().astype(int); u, i = np.unique(c.reshape(-1, 6), axis=0, return_inverse=True); C = np.where(np.arange(16) == BRANCO, 0, C); p, q, t, o = mistura(np.minimum(u / 2., 31), C); med = (u[:, :3] + u[:, 3:]) @ Y / 4; i = i.ravel()
    limiar = limiar or LIMIAR; z = ruido(*l.shape[:2]).ravel(); k = np.where(z < t[i], q[i], np.where((z - t[i]) / (1 - t[i]) < TERCEIRO, o[i], p[i])); v = np.where(med[i] > limiar, BRANCO * 17, k).reshape(l.shape[:2]).astype(np.uint8); w = v == BRANCO * 17; quase = (med > limiar - 3.5)[i].reshape(w.shape)
    for e in (0, 1):                                  # risco branco de longe sem falhas de 1 ou 2 pontos
        perto = lambda s: np.roll(w, s, e) | np.roll(w, 2 * s, e)
        v[perto(1) & perto(-1) & quase] = BRANCO * 17
    a, b = v >> 4, v & 15; y, x = np.indices(v.shape); vira = ((y * 5 + x * 3 + (y * x >> 1)) % 7 < 3) & (a < 8) & (b < 8)      # a ordem do par muda de ponto para ponto da textura: grao, como no SNES, e nao listras em pe
    return np.where(vira & (v != BRANCO * 17), b << 4 | a, v).astype(np.uint8)
def _dois(a): return escolhe2(*a)
def prepara2(T, rgb, F, N=6000):
    """As 16 cores do chao que gira (com a nevoa pronta na textura) e a nevoa de cada grupo de fileiras; grava as tabelas de giro_pista_luz.s"""
    from multiprocessing import Pool
    gi = [g for g, n in enumerate(F.grupos) for _ in range(n)]; esc = {}
    for (r, _), g in zip(F.fil, gi):
        if r < 28: esc.setdefault(g, []).append(max(0, 14 - r / 2))
    esc = {g: float(np.mean(v)) for g, v in esc.items()}; esc = {g: 14. if F.grupos[g] == 1 else e for g, e in esc.items()}; u, h = pares_alvo(T, rgb, 160); U, H = [u], [h]; k = np.argsort(-h)[:70]      # as fileiras sozinhas (as 2 primeiras) sao quase pretas no SNES: pretas, e nem se desenham
    for g, e in esc.items():
        if e < 13: U.append(np.maximum(u[k] - e, 0)); H.append(h[k] / h[k].sum() * .07)
    with Pool(4) as p: R = p.map(_dois, [(np.concatenate(U), np.concatenate(H), s, N) for s in range(4)])
    e, C = min(R, key=lambda r: r[0]); C = C.copy(); print("nota", [round(float(r[0]), 1) for r in R]); print("cores", [tuple(int(v) for v in MD[c]) for c in C]); print("nevoa", esc)
    bl = np.array([17, 19, 20]); peso = np.bincount(T.ravel(), minlength=256)[bl]; alvo = lab(rgb[bl] / 31); C[BRANCO] = int((peso[:, None] * ((alvo[:, None] - lab(CLARO)[None]) ** 2).sum(-1)).sum(0).argmin()); print("branco", MD[C[BRANCO]])
    L = []; lin = [k for k, a in enumerate(F.alturas) for _ in range(a)]; W = lambda v: "".join("    .word " + ",".join(map(str, v[i:i + 24])) + "\n" for i in range(0, len(v), 24)); n = sum(F.grupos[g] for g, e in esc.items() if e >= 13)
    for b in range(21): L += [(lin[min(b * 8 + i, len(lin) - 1)] >> 3) * 1024 + (lin[min(b * 8 + i, len(lin) - 1)] & 7) * 4 for i in range(8)]
    (M7/"dados/giro_pista_luz.s").write_text("/* feito por ferramentas/giro_sombra.py */\n    .globl giro_pista_escuro, giro_pista_linhas\n    .align 2\ngiro_pista_escuro: .long " + "0," * n + "0xFFFFFFFF\ngiro_pista_linhas:\n" + W(L) + "    .align 2\n", newline="\n"); return C, esc

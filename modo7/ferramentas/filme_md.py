"""Conversor de filmes de modo 7: pega a gravacao inteira de uma cena (out/filme_NN.npz) e gera tudo o que src/cena_filme.c toca: chao (motor de giro), sprites, cores e fundos, no tempo do SNES.
python filme_md.py NN -> dados/filme_NN.s e .bin; relatorio out/filme_NN.txt"""
import base, sys, itertools
from base import *
import pickle
import numpy as np
import cenas as C, giro_tex as G
from filme_spr import separa, tiles_obj
D = M7/"dados"; MARGEM = 24
AGULHA = lambda s: s[6] == 2 and s[4] in (65, 66, 67, 68, 70, 72, 74, 75, 76, 100, 101)           # ponteiros do painel da FF26: o resto do painel fica no plano A
# partes: tipo, primeiro quadro, ultimo + 1. blocos: faixas livres para as figuras. linhas: paletas livres para os sprites (0 = chao)
FILMES = {
 "26": dict(carga=12, passo=1, estavel=(1130, 2900), agulha=AGULHA, fora=lambda s: s[6] in (0, 2, 3) and not AGULHA(s), partes=[("giro", 47, 3154)], linhas=(2, 3), guarda=30, blocos=[(812, 1280)], extra="filme_26", atras=lambda p: p == 1),
 "2A": dict(carga=2, junto={0: ("2B", 0)}, gravacao="2Af", atraso=1000, partes=[("giro", 1060, 5658), ("lua", 5658, 9540), ("estrelas", 9540, 10346), ("ampliado", 10346, 11365), ("terra", 11365, 16080)], linhas=(1, 2, 3), blocos=[(513, 1536)]),
 "2E": dict(usa={0: "2B_1", 2: "2A_3"}, partes=[("giro", 7621, 9540), ("estrelas", 9540, 10346), ("ampliado", 10346, 11365), ("terra", 11365, 16080)], linhas=(1, 2, 3), blocos=[(513, 1536)], gravacao="2Ef", atraso=7470,
             guarda=60, chao_ate=9340, apaga=8600),         # em 8600 o chao fica preto e so as luzes continuam acesas
 "2B": dict( usa={0: "2A_0"}, junto={1: ("2E", 0)}, gravacao="2Bf", atraso=700, partes=[("giro", 768, 2670), ("giro", 2670, 5621)], linhas=(1, 2, 3), blocos=[(513, 1536)]),
}
# telas especiais do bloco 6b (gravadas por telas_snes.py); 161 a 561 = as cinco paginas de nomes da FF 61
FILMES.update({"07": dict(partes=[("quadro", 34, 1490)], linhas=(3,), blocos=[(600, 1536)]), "2D": dict(partes=[("fim2d", 31, 2990)], linhas=(2,), blocos=[(1400, 1536)], fora=lambda s: True), "23": dict(partes=[("omen", 20, 631)], linhas=(1,), blocos=[(1508, 1536)], direita=True),
 **{f"{p}61": dict(partes=[("quadro", 22, 139)], linhas=(3,), blocos=[(600, 1536)]) for p in range(1, 6)}})
TEXTO = lambda s: s[6] == 7 and s[4] >= 256
def abre(n):
    """A gravacao. As do final foram refeitas pelo roteiro verdadeiro, com a abertura do tamanho certo (filme.py --final): os quadros continuam contados como nas primeiras, por isso entram atrasados."""
    cf = FILMES[n]; z = dict(np.load(OUT/f"filme_{cf.get('gravacao', n)}.npz")); S = cf.get("atraso", 0)
    if S:
        assert S % 10 == 0; v = z["vram"].copy(); v[v[:, 0] > 0, 0] += S; z["vram"] = v; z["foto"] = np.concatenate([np.repeat(z["foto"][:1], S // 10, 0), z["foto"]]); z["fq"] = np.arange(len(z["foto"])) * 10; z["q"] = np.arange(len(z["q"]) + S)
        for k in "reg m c s oam cor brilho fixa modo".split(): z[k] = np.concatenate([np.repeat(z[k][:1], S, 0), z[k]])
    return z
def fatia(z, a, b, agulha=None):
    """A gravacao no formato que cenas.py mede, so com os quadros a .. b-1."""
    v = z["vram"]; tel, visto, idx, ult = [], {}, [], {}; j = 0
    for k in range(b):
        while j < len(v) and v[j][0] <= k: ult[int(v[j][1])] = int(v[j][2]); j += 1
        if k < a: continue
        c = tuple(ult[p] for p in range(32))
        if c not in visto: visto[c] = len(tel); tel.append(np.concatenate([z["paginas"][p] for p in c]))
        idx.append(visto[c])
    class Fotos:
        def __len__(s): return b - a
        def __getitem__(s, k): return z["foto"][np.minimum((np.asarray(k) + a + 6) // 10, len(z["foto"]) - 1)]
    def agulhas(k):                     # pontos cobertos por ponteiros no quadro k: ali o painel de baixo nao se ve
        m = np.zeros((224, 256), bool); t = tiles_obj(z, a + k)
        for x, y, hf, vf, nn, _, p, b_ in ([int(v) for v in s] for s in z["oam"][a + k]):
            if x <= -16 or x >= 256 or y >= 224 or not agulha((x, y, hf, vf, nn, 0, p, b_)): continue
            q = np.block([[t[nn], t[nn + 1]], [t[nn + 16], t[nn + 17]]]) if b_ else t[nn]; q = q[:, ::-1] if hf else q; q = q[::-1] if vf else q; w = m[y:y + len(q), max(x, 0):x + len(q)]; w |= q[:w.shape[0], :w.shape[1]] > 0
        return m
    return dict(agulhas=agulhas if agulha else None, m=z["m"][a:b], modo=z["modo"][a:b] & 7, c=z["c"][a:b], s=z["s"][a:b], brilho=z["brilho"][a:b], cor=z["cor"][a:b], vram=np.array(idx), telas=np.array(tel), foto=Fotos(), base=a + 1)          # a foto guardada no quadro k mostra os registradores do quadro k-1
def luz(z, k): return z["cor"][k].astype(float) * z["brilho"][k] / 15 / 31                     # cores do SNES na tela, 0 a 1
def md(c): return np.clip(np.round(np.asarray(c) * 7), 0, 7).astype(int)
def prepara(n, i, z, a, b):
    f = fatia(z, a, b, FILMES[n].get('agulha')); f['claro'] = n in ('2A', '2B', '2E'); f['ceu'] = {'2A': 24, '2B': 24, '2E': 28}.get(n); f['estavel'] = [q - a for q in FILMES[n]['estavel']] if 'estavel' in FILMES[n] else None; f['modo'] = f['modo'].copy(); f['modo'][max(0, (FILMES[n]['chao_ate'] if a < FILMES[n].get('chao_ate', 0) < b else b) - a):] = 0
    tipo, motivo, x = C.classifica(n, f); assert tipo, motivo; return f, f"{n}_{i}", "giro plano" if tipo == "objeto" else tipo, x
def chao(n, i, z, a, b, dobra=False):
    """Parte de giro: textura, camera e as 15 cores do chao em cada quadro (cada claridade do SNES vira uma reta aplicada as 15 cores escolhidas)."""
    f, nome, tipo, x = prepara(n, i, z, a, b); G.paleta.forca = float(__import__('os').environ.get('FORCA', '.2')) if dobra else .75; G.LISO = float(__import__("os").environ.get("LISO", "9.6")) if n == "26" or dobra else None; G.ENCURTA = n != "26"; G.IGUAL, G.CROMA = [float(__import__("os").environ.get(q, v)) if n == "26" else r for q, v, r in (("IGUAL", "150", 0), ("CROMA", "1.2", 1))]; cf = FILMES[n]; usa = cf.get("usa", {}).get(i); jt = cf.get("junto", {}).get(i)
    if jt: m, k_ = jt; p = FILMES[m]["partes"][k_]; zz = abre(m); g_, nm, tp, xx = prepara(m, k_, zz, p[1], p[2]); jt = C.converte(nm, g_, tp, *xx, so_poses=True, com_camada=False); assert isinstance(jt, tuple), jt
    r = C.converte(nome, f, tipo, *x, com_camada=n in ("02", "26"), dobra=dobra, junto=jt, usa=usa); assert isinstance(r, dict), r
    P = np.frombuffer((D/f"cena_{usa or nome}_cor.bin").read_bytes(), ">u2")[1:].astype(int); P = np.stack([P >> 1 & 7, P >> 5 & 7, P >> 9 & 7], 1) / 7
    T = x[1]; C.camada.mapa = T, np.load(OUT/f"junto_{usa or nome}.npz")["cor"], P; h = np.bincount(T.ravel(), minlength=256); U = np.nonzero(h > 40)[0]; w = np.sqrt(h[U]); cr = np.load(OUT/f"junto_{usa or nome}.npz")["cor"][U] / 31.; pal = np.zeros((b - a, 15, 3)); ant = None
    dq = np.load(OUT/f"junto_{usa or nome}.npz"); dobro = 2 if dq["escuro"] else 1; tx = np.frombuffer((D/f"cena_{usa or nome}.bin").read_bytes(), np.uint8); uso = (np.bincount(tx >> 4, minlength=16) + np.bincount(tx & 15, minlength=16))[1:].astype(float); uso /= uso.sum(); hh = h[U] / h[U].sum(); teta = np.full(3, .5)
    for k in range(b - a):
        y = luz(z, a + k)[U]; ch = y.tobytes()
        if ch != ant:
            q = np.zeros((15, 3))
            for c in range(3):
                X, Y = cr[:, c], y[:, c]; mx, my = (w * X).sum() / w.sum(), (w * Y).sum() / w.sum(); vv = (w * (X - mx) ** 2).sum(); g = (w * (X - mx) * (Y - my)).sum() / vv if vv > 1e-9 else 0; g = max(g, 0); q[:, c] = P[:, c] * g + my - g * mx
            if n == '2E': q[P < .05] = 0; q[(P < .2) & (P >= .05)] *= .9      # o preto continua preto: e ele que separa mata de campo
            if n in ('2A', '2B', '2E'):       # chao quase preto: o ponto de arredondamento acompanha o brilho medio do SNES, em vez de ficar no meio
                for c in range(3):
                    alvo = (hh * y[:, c]).sum() * 7 * dobro; e = lambda v: abs((uso * np.clip(np.floor(np.maximum(q[:, c], 0) * 7 + v), 0, 7)).sum() - alvo); m = min(np.arange(.05, 1, .05), key=lambda v: (round(e(v), 3), abs(v - .5)))
                    if e(m) < e(teta[c]) * .7: teta[c] = m
                    q[:, c] = np.clip(np.floor(np.maximum(q[:, c], 0) * 7 + teta[c]), 0, 7) / 7
            ant = ch
        pal[k] = P * (P.max(1) > .6)[:, None] * (a + k < 9500) if a <= FILMES[n].get('apaga', 0) <= a + k else q
    ini = int(np.load(OUT/f"rot_{nome}.npy")[0]); return dict(tipo=0, simbolo=f"cena_{nome}", pal=pal, atraso=ini, info=r)
def figuras(n, z, a, b, fora):
    F, L = separa(z, a, b, lambda s: not fora(s), TEXTO); return F, L
def corta(im):
    """Figura -> sprites do Mega Drive (dx, dy, largura, altura em blocos) cobrindo so os blocos com desenho."""
    h, w = -(-im.shape[0] // 8), -(-im.shape[1] // 8); p = np.zeros((h * 8, w * 8), np.uint8); p[:im.shape[0], :im.shape[1]] = im; t = p.reshape(h, 8, w, 8).transpose(0, 2, 1, 3); c = t.any((2, 3)); r = []
    while c.any():
        y = np.nonzero(c.any(1))[0][0]; m = None
        for x in range(max(0, int(np.nonzero(c[y])[0][0]) - 0), int(np.nonzero(c[y])[0][0]) + 1):
            for lh in range(1, 5):
                for lw in range(1, 5):
                    q = c[y:y + lh, x:x + lw]
                    if q.shape != (lh, lw): continue
                    v = q.sum() - .45 * (lh * lw - q.sum()) + (.3 if lh * lw > 1 else 0)
                    if m is None or v > m[0]: m = (v, x, lw, lh)
        _, x, lw, lh = m; r.append((x * 8, y * 8, lw, lh, np.concatenate([t[yy, xx] for xx in range(x, x + lw) for yy in range(y, y + lh)]))); c[y:y + lh, x:x + lw] = False
    return r
CREDITOS = False
def paletas(F, L, z, a, linhas, fixos, cabem=15, manda=None):
    """Reparte as cores dos sprites pelas paletas livres e segue cada uma no tempo. fixos: paletas tomadas por outra coisa em certo periodo {linha: (de, ate)}."""
    cs = [set(np.unique(f[f > 0]).tolist()) for f in F]; vistas = [set().union(*[cs[i] for i, _, _ in l]) for l in L] if CREDITOS else []
    N = len(L); vida, uso = {}, {}; cor_f = [np.unique(f[f > 0]) for f in F]; cnt = [np.bincount(f.ravel(), minlength=256) for f in F]
    for k, l in enumerate(L):
        for i, _, _ in l:
            for c in cor_f[i]: c = int(c); vida.setdefault(c, [k, k])[1] = k; uso[c] = uso.get(c, 0) + int(cnt[i][c])
    pals = sorted({c >> 4 for c in vida}); vp = {p: (min(vida[c][0] for c in vida if c >> 4 == p), max(vida[c][1] for c in vida if c >> 4 == p)) for p in pals}; nc = {p: sum(c >> 4 == p for c in vida) for p in pals}
    junto = lambda p, q: vp[p][0] - 4 <= vp[q][1] and vp[q][0] - 4 <= vp[p][1]; melhor = None
    for at in itertools.product(linhas, repeat=len(pals)) if not manda else [tuple(manda[p] for p in pals)]:
        e = 0
        for l in linhas:
            m = [p for p, x in zip(pals, at) if x == l]; e += max([0] + [max(0, sum(nc[q] for q in m if junto(p, q)) - (cabem if l == 3 else 15)) for p in m]); e += sum(99 for p in m if l in fixos and vp[p][0] <= fixos[l][1] and fixos[l][0] <= vp[p][1])
        e += .01 * sum(l != p % 4 for p, l in zip(pals, at))
        if melhor is None or e < melhor[0]: melhor = (e, dict(zip(pals, at)))
    linha = melhor[1]; ks = np.arange(0, N); traj = np.stack([luz(z, a + k)[128:] for k in range(0, N, 4)]); tr = lambda c, k: luz(z, a + k)[128 + c]
    onde, donos = {}, {}
    for l in linhas:
        m = [[c] for c in vida if linha[c >> 4] == l]; vd = lambda g: (min(vida[c][0] for c in g), max(vida[c][1] for c in g))
        def carga(m): return max([0] + [sum(vd(h)[0] - 4 <= t <= vd(h)[1] + 4 for h in m) for t in {vd(g)[0] for g in m}])
        while carga(m) > (cabem if l == 3 else 15):
            d = [(float((np.abs(np.average([traj[va // 4:vb // 4 + 1, c] for c in g], 0, [uso[c] for c in g]) - np.average([traj[va // 4:vb // 4 + 1, c] for c in h], 0, [uso[c] for c in h])) ** 2).mean() * min(sum(uso[c] for c in g), sum(uso[c] for c in h)) ** .5), i, j) for i, g in enumerate(m) for j, h in enumerate(m[:i]) for va, vb in [(min(vd(g)[0], vd(h)[0]), max(vd(g)[1], vd(h)[1]))]]
            _, i, j = min(d); m[j] = m[j] + m[i]; del m[i]
        livre = [-9] * 16
        for g in sorted(m, key=lambda g: vd(g)[0]):
            s = next(i for i in range(1, 16) if livre[i] < vd(g)[0] - 2); livre[s] = vd(g)[1] + 4
            for c in g: onde[c] = (l, s)
            donos.setdefault((l, s), []).append((*vd(g), g))
    pal = np.zeros((N, 64, 3))
    for (l, s), dn in donos.items():
        for i, (v0, v1, g) in enumerate(dn):
            de = 0 if i == 0 else dn[i - 1][1] + 3; ate = N if i == len(dn) - 1 else dn[i][1] + 3
            vale = np.arange(N)          # sem sprite na tela, a cor ja fica com o valor do proximo uso: no chao que gira o credito novo chega com a imagem, uns quadros antes da troca, e aparecia aceso com a cor do anterior
            if CREDITOS:
                us = [k for k in range(v0, v1 + 1) if any(c in vistas[k] for c in g)]
                for x, y in zip(us, us[1:]): vale[x + min(6, (y - x) // 2) + 1:y] = y
            for k in range(de, ate): kk = int(vale[min(max(k, v0), v1)]); pal[k, l * 16 + s] = np.average([z["cor"][a + kk][128 + c] for c in g], 0, [uso[c] for c in g]) / 31 * z["brilho"][a + k] / 15
    return onde, pal, melhor[0]
def aloca(usos, tam, faixas, fixos=()):
    """Lugar na memoria de video para cada periodo de uso de cada figura. usos: [(de, ate, figura)]; faixas(de, ate) = (primeiro, ultimo + 1)."""
    pos, vivos = [], []
    for de, ate, f in usos:
        fx = faixas(de, ate); lo, hi = fx[0][0], fx[-1][1]; oc = sorted([(p, p + tam[g]) for d2, a2, g, p in vivos if d2 <= ate and de <= a2] + [(a[1], b[0]) for a, b in zip(fx, fx[1:])] + [(p, p + m) for d2, a2, p, m in fixos if d2 <= ate and de <= a2]); q = lo
        for x, y in oc:
            if x >= hi or y <= q: continue
            if x - q >= tam[f]: break
            q = max(q, y)
        assert q + tam[f] <= hi, f"falta memoria de video: figura {f} de {tam[f]} blocos no quadro {de}"
        vivos.append((de, ate, f, q)); pos.append(q)
    return pos
def ceu(z, a, b):
    """Cor do ceu acima do horizonte (cor 0): a mais comum das linhas 4 a 20 da foto, dobrada porque o chao escuro usa o modo sombra."""
    r = np.zeros(b - a, int); fq = z["fq"]
    for i in np.nonzero((fq >= a) & (fq < b))[0]:
        S = np.hypot(*z["m"][fq[i]][:2].astype(float)); c = np.median(z["foto"][i][4:21].reshape(-1, 3), 0) / 255 if np.ptp(S[100:220]) > 8 and z["modo"][fq[i]][100] == 7 else np.zeros(3); c = np.clip(np.round(c * 14 + .15), 0, 7).astype(int); r[max(0, fq[i] - a):] = c[2] << 9 | c[1] << 5 | c[0] << 1
    return r
def gera(n):
    global CREDITOS; CREDITOS = n in ("2A", "2B", "2E")
    cf = FILMES[n]; z = abre(n); P = cf["partes"]; a, b = P[0][1], P[-1][2]; N = b - a
    if "sem_texto_ate" in cf: o = z["oam"].copy(); m = (o[..., 6] == 7) & (np.arange(len(o)) < cf["sem_texto_ate"])[:, None]; o[..., 1][m] = 230; z["oam"] = o
    rel = []; s = ["    .align 2\n"]; blob = bytearray()
    partes = []
    for i, (tipo, x, y) in enumerate(P): partes.append(chao(n, i, z, x, y, tipo == "ampliado") if tipo in ("giro", "ampliado") else __import__("filme_fundos").FUNDOS[tipo](n, i, z, x, y))
    estrela = [(x, y) for t, x, y in P if t == "estrelas"]
    F, L = figuras(n, z, a, b, lambda q: cf.get("fora", lambda q: False)(q) or bool(estrela) and q[6] == 1 and q[4] < 112)
    L = [L[k - k % cf.get("passo", 1)] for k in range(len(L))]
    if "direita" in cf: F, L = [np.ones((224, 8), np.uint8)], [[(0, 248, 0)]] * N          # as 8 colunas da direita ficam pretas, como a janela do SNES
    if P[-1][0] == "terra":              # "The End": o SNES soma a luz das letras a da Terra, entao elas nascem invisiveis; aqui so entram quando ja sao mais claras que o fundo
        for k in range(15300 - a, N): y = luz(z, a + k); L[k] = [q for q in L[k] if np.average(y[128 + np.unique(F[q[0]][F[q[0]] > 0]) if F[q[0]].max() < 128 else np.unique(F[q[0]][F[q[0]] > 0])].max(0), weights=(3, 6, 1)) > .3]
    for t_, x, y in P:                   # creditos por cima da Terra: no SNES a luz das letras se soma a do fundo e elas somem claras; aqui, quando ja estao mais escuras que as nuvens, saem de cena em vez de virar letras pretas
        if t_ in ("ampliado", "terra"):
            for k in range(x - a, y - a):
                v = luz(z, a + k)[128:]; L[k] = [q for q in L[k] if (F[q[0]].max() & 127) < 112 or np.average(v[np.unique(F[q[0]][F[q[0]] > 0] & 127)].max(0), weights=(3, 6, 1)) > .35]
    onde, pal, erro = paletas(F, L, z, a, cf["linhas"], {l: (x - a, y - a) for p in partes for l, x, y in p.get("linhas", [])}, *((13, {1: 3, 2: 2, 4: 3}) if n == "26" else (13,) if n == "07" else ()));      # na 26 a paleta 3 so usa 13 cores: a 14 e a 15 sao os operadores de luz rel.append("cores de sprite que precisaram ser juntadas: %d" % erro)
    for p, (_, x, y) in zip(partes, P):
        q = p["pal"]
        for l in range(q.shape[1] // 15): pal[x - a:y - a, l * 16 + 1:l * 16 + 16] = q[:, l * 15:l * 15 + 15] if l == 0 else np.where(q[:, l * 15:l * 15 + 15] < 0, pal[x - a:y - a, l * 16 + 1:l * 16 + 16], q[:, l * 15:l * 15 + 15])
    esc, extras = [], []
    def afim(U, P_, ref):                # cores P_ escolhidas no quadro ref, levadas aos outros quadros pela reta que leva as cores U do SNES
        U = np.array(U); X = z["cor"][ref][U] / 31.; q = np.zeros((N, len(P_), 3)); ant = r = None
        for k in range(N):
            y = luz(z, a + k)[U]
            if y.tobytes() != ant: ant = y.tobytes(); mx, my = X.mean(0), y.mean(0); g = np.maximum(((X - mx) * (y - my)).sum(0) / ((X - mx) ** 2).sum(0), 0); r = P_ * g + my - g * mx
            q[k] = r
        return q
    if "extra" in cf: extras, esc = __import__(cf["extra"]).extra(n, z, a, b, pal, afim)
    for p, (_, x, y) in zip(partes, P): extras += [(max(0, t + x - a), q, d) for t, q, d in p.get("blocos", [])]; esc += [(max(0, t + x - a), e, w_) for t, e, w_ in p.get("escritas", [])]
    esc.sort(key=lambda e: e[0])
    # figuras
    S, tam = [], []; lut = np.zeros(256, np.uint8)
    for c, (l, q) in onde.items(): lut[c] = q
    for f in F:
        r = corta(f); base_ = 0; t = []
        for dx, dy, w, h, px in r: t.append((dy, (w - 1) << 2 | h - 1, base_ | (0 if cf.get('atras', lambda p: False)(int(f.max()) >> 4) else 0x8000), dx)); base_ += w * h
        px = lut[np.concatenate([q[4] for q in r]).reshape(-1, 8)]; S.append((onde[int(f.max())][0], t, len(blob))); tam.append(base_); blob += ((px[:, ::2] << 4) | px[:, 1::2]).astype(np.uint8).tobytes()
    # usos: periodos separados por mais de 10 s contam como usos diferentes
    us, ab = [], {}
    for k, l in enumerate(L):
        for f, _, _ in l:
            if f in ab and k - us[ab[f]][1] < cf.get("guarda", 600): us[ab[f]][1] = k
            else: ab[f] = len(us); us.append([k, k, f])
    ped, prox = [], 1 << 30             # de tras para a frente: cada carga termina antes de a seguinte precisar comecar (uns 11 blocos por quadro) e 5 quadros antes de a figura aparecer
    for k, e, f in sorted(us, reverse=True): prox = min(min(prox, k - 5) - tam[f] / cf.get('carga', 4) - .25, k - 14 - tam[f] // 24, k - 5 - tam[f] / 2.2 if tam[f] >= 64 else k); ped.append((int(prox), e + MARGEM, f, k))
    ped.sort()
    faixas = lambda x, y: [(960, 1536)] if any(x < t - a + 30 and y > q - a - 30 for q, t in estrela) else cf["blocos"]
    pos = aloca([p[:3] for p in ped], tam, faixas, [(t - 20, N, q, len(d) // 32) for t, q, d in extras if q > 512]); carga, fila = [], 0
    for (t, e, f, k), p in zip(ped, pos): carga.append((max(0, t), f, p))
    # por figura, o bloco atual muda se ela for recarregada noutro lugar: cada uso vira um numero
    num = {}; usosf = {}
    for i, (t, e, f, k) in enumerate(ped): usosf.setdefault(f, []).append((k, e, i))
    acha = lambda f, k: next(i for q, e, i in reversed(usosf[f]) if q <= k)
    ev, ant, pior = bytearray(), [], (0, 0); ut = 0
    for k, l in enumerate(L):
        at = [(acha(f, k), x, y) for f, x, y in l]
        if at == ant and k: continue
        dt = k - ut
        while dt > 250: ev += bytes([250, 255]); dt -= 250
        ut = k; ev += bytes([dt, len(at)])
        for i, q in enumerate(at):
            v = ant[i] if i < len(ant) else None
            if v == q: ev.append(0)
            elif v and v[0] == q[0] and abs(v[1] - q[1]) < 8 and abs(v[2] - q[2]) < 8: ev.append(0x40 | (q[1] - v[1] & 15) << 0); ev.append(q[2] - v[2] & 255)
            else: ev += bytes([0x80 | q[0] >> 8, q[0] & 255, q[1] + 64 >> 1, (q[1] + 64 & 1) << 7 | 0, q[2] + 64 & 255, q[2] + 64 >> 8])
        ant = at; g = np.zeros(400, int); gp = np.zeros(400, int); tot = 0
        for i, x, y in at:
            for dy, t, _, dx in S[ped[i][2]][1]: h, w = (t & 3) + 1, (t >> 2) + 1; g[y + dy + 64:y + dy + 64 + h * 8] += 1; gp[y + dy + 64:y + dy + 64 + h * 8] += w * 8; tot += 1
        pior = (max(pior[0], tot), max(pior[1], int(g[64:288].max())), *( [max(pior[2], int(gp[64:288].max()))] if len(pior) > 2 else [int(gp[64:288].max())]))
    ev += bytes([255, 254]); rel.append("sprites: %d figuras, %d usos, %d KB de blocos; pior quadro %d sprites, pior linha %d sprites e %d pontos (limites 64, 16 e 256)" % (len(F), len(ped), len(blob) // 1024, *pior))
    # cores
    m = md(pal); w = m[..., 2] << 9 | m[..., 1] << 5 | m[..., 0] << 1; w[:, ::16] = 0; w[:, 0] = ceu(z, a, b) if n in ('2A', '2B') else 0
    if n == '26': w[3036 - a:, 0] = w[3036 - a:, 1]          # no clarao, o fundo atras das frestas tambem e branco
    ce, va = [], np.full(64, -1); ut = 0
    for k in range(N):
        d = np.nonzero(w[k] != va)[0]
        if len(d): ce += [k, len(d)] + [x for i in d for x in (int(i) * 2, int(w[k][i]))]; va = w[k].copy()
    ce += [65535, 0]; nome = f"filme_{n}"; W = lambda v: "".join("    .word " + ",".join(map(str, v[i:i + 16])) + "\n" for i in range(0, len(v), 16)); BY = lambda v: "".join("    .byte " + ",".join(map(str, v[i:i + 24])) + "\n" for i in range(0, len(v), 24))
    s.append(f"{nome}_lista:\n" + BY(ev) + "    .align 2\n")
    for f, (l, t, o) in enumerate(S): s.append(f"{nome}_f{f}: .word {len(t)}\n" + W([x for dy, tt, bb, dx in t for x in (dy, tt << 8, bb | l << 13, dx)]))
    uu = [(t, i, f"{nome}_f{f}", S[f][2], p, tam[f]) for i, (t, f, p) in enumerate(carga)]
    for t, q, d in extras: uu.append((t, 9999, "0", len(blob), q, len(d) // 32)); blob += d
    s.append(f"{nome}_partes:\n" + "".join(f"    .long {p['simbolo']}\n    .word {p['tipo']},{y - a},{x - a + p.get('atraso', 0)},0\n" for p, (_, x, y) in zip(partes, P)) + "    .long 0\n    .word 65535,65535,0,0\n")
    s.append(f"    .globl {nome}\n{nome}: .long {nome}_partes,{nome}_usos,{nome}_lista,{nome}_cores,{nome}_ordem,{nome}_escritas\n    .word {N},{len(carga)}\n")
    inc = "".join(f'    .include "dados/cena_{n}_{i}_tab.s"\n' for i, p in enumerate(partes) if p["tipo"] == 0) + "".join(p.get("texto", "") for p in partes)
    (OUT/f"{nome}.pkl").write_bytes(pickle.dumps(dict(texto=inc + "".join(s), blocos=bytes(blob), usos=uu, quando=[k for _, _, _, k in ped], cores=ce, escritas=[(int(t), int(e), [int(x) for x in w_]) for t, e, w_ in esc]))); rel.append("listas %d KB, cores %d KB (%d trocas)" % (len(ev) // 1024, len(ce) * 2 // 1024, sum(1 for k in range(1, N) if (w[k] != w[k - 1]).any())))
    for p, q in zip(partes, P): rel.append(f"{q}: {p.get('info')}")
    (OUT/f"{nome}.txt").write_text("\n".join(rel) + "\n", encoding="utf8"); print(n, "\n  ".join(rel))
if __name__ == "__main__":
    for n in sys.argv[1:]: gera(n)
    __import__("filme_banco").junta()

"""Conversor geral das cenas de modo 7: roda a cena no SNES (so com a ROM), mede a matriz de cada linha em cada quadro, escolhe a parte do motor que serve e gera os dados.
python cenas.py [NN ...] -> dados/cena_NN*.bin, dados/cenas_tab.s e o relatorio out/cenas.txt (o que passou, o que nao passou e por que)."""
import base, sys
from base import *
import numpy as np
import giro_tex as G
D = M7/"dados"
CENAS = {"02": ("pendulo e titulo", 900), "24": ("casco de Lavos no espaco", 1900), "26": ("Lavos no subsolo", 1700), "2A": ("fogos sobre a ilha (final)", 1500), "2E": ("voo noturno (final)", 900), "80": ("tunel do tempo", 1000), "60": ("corrida da abertura", 500)}
def grava(n):
    p = OUT/f"cena_{n}.npz"
    if not p.exists():
        import subprocess; subprocess.run([sys.executable, str(M7/"ferramentas/analisa.py"), n, str(CENAS.get(n, ("", 1500))[1])], check=True, capture_output=True)
    return dict(np.load(p))                           # tudo na memoria: ler do arquivo compactado a cada quadro e muito lento
def textura(z, k):
    t = z["telas"][z["vram"][k]]; return t[1::2].reshape(256, 8, 8)[t[0::2].reshape(128, 128)].transpose(0, 2, 1, 3).reshape(1024, 1024)
def mede(z):
    """Por quadro: escala com sinal de cada linha, angulo, e o ponto da textura no meio da linha 112."""
    m = z["m"].astype(float); r = []
    for k in range(len(m)):
        A, B, C, E = m[k]; S = np.hypot(A, B); l = (z["modo"][k] == 7) & (S > 3) & (S < 8000)
        if z.get("ceu") and np.ptp(S[100:220]) > 8: l[:z["ceu"]] = False          # as linhas de cima sao ceu liso: o SNES apaga o chao distante
        if l.sum() < 48 or not z["brilho"][k] and z["brilho"].max(): r.append(None); continue
        if np.abs(np.hypot(C, E) / np.maximum(S, 1) - 1)[l].max() > .12 or np.abs((A * C + B * E) / np.maximum(S * S, 1))[l].max() > .12: r.append("a matriz deforma (nao e so giro e escala)"); continue
        ref = l & (S < np.median(S[l]) * 1.5 + 1); t = np.arctan2(-B, -A); a = np.angle(np.exp(1j * t[ref]).mean()); l &= np.cos(t - a) > .5
        c, s = z["c"][k].astype(float), z["s"][k].astype(float); x0, y0 = c[0] - s[0], c[1] - s[1] - 1
        if np.ptp(x0[l]) > 1 or np.ptp(y0[l]) > 1: r.append("o centro muda no meio da tela"); continue
        q = np.nonzero(l)[0]; r.append((np.where(l, S, 0), a, c[0], c[1], x0[q[0]], y0[q[0]], q[0], q[-1]))
    return r
def visto(z, ks):
    """Pontos da textura que o SNES chega a mostrar (com 3 de folga): o resto da memoria de video pode ser lixo de outra cena."""
    v = np.zeros((1024, 1024), bool); y = np.arange(224); x = np.arange(0, 256, 2)[None]
    for k in ks:
        A, B, C, E = z["m"][k].astype(int); cx, cy = z["c"][k].astype(int); sx, sy = z["s"][k].astype(int); l = z["modo"][k] == 7
        dx = x + sx[:, None] - cx; dy = (y + 1 + sy - cy)[:, None]; v[(((C[:, None] * dx + E[:, None] * dy >> 8) + cy) & 1023)[l], (((A[:, None] * dx + B[:, None] * dy >> 8) + cx) & 1023)[l]] = True
    for e in (0, 1):
        for d in (1, 2): v |= np.roll(v, d, e) | np.roll(v, -d, e)
    return v
def camada(n, z, rot):
    """O que o SNES pinta parado por cima ou embaixo do modo 7 (painel) e a claridade por linha (nevoa), numa camada so do Mega Drive. Devolve os quadros em que ela aparece."""
    ks = [x[0] for x in rot]; ks = [k for k in ks if z['estavel'][0] <= k < z['estavel'][1]] if z.get('estavel') else ks[-len(ks) // 4:]; v = z["s"][:, 1, 215]; vr = int(np.median(v[ks])); ks = [k for k in ks if abs(v[k] - vr) < 5]; ks = [k for k in ks if (k + z['base']) % 10 == 0][::2] if 'base' in z else ks[::12]; crua = z["foto"][ks].astype(int); f = np.stack([np.roll(a, v[k] - vr, 0) for a, k in zip(crua, ks)]); med = np.median(f, 0)
    if z.get("agulhas"):                                # ponto coberto por ponteiro nao conta
        M = np.stack([np.roll(z["agulhas"](k), v[k] - vr, 0) for k in ks]); f = np.where(M[..., None], np.nan, f.astype(float)); med = np.where(M.all(0)[..., None], med, np.nan_to_num(np.nanmedian(f, 0))); f = np.where(M[..., None], med, f)
    par = np.percentile(np.abs(f - med).max(3), 88, axis=0) <= 16
    fora = z["modo"][ks[0]] != 7; fora[:112] = False
    if fora.sum() < 16: return None
    lin = np.nonzero(fora & (np.abs(med).max((1, 2)) > 40))[0]; topo = lin[0]; painel = np.zeros((224, 256), bool); painel[topo:] = True
    for y in range(topo - 1, 60, -1):                   # o painel sobe pelas linhas do modo 7: do primeiro ao ultimo ponto parado que nao e nevoa
        q = np.nonzero(par[y] & (med[y].min(-1) < 200) & (med[y].max(-1) > 0) & (np.abs(med[y] - med[y, 0]).max(-1) > 24))[0]; dentro = painel[y + 1]
        q = q[dentro[np.clip(q - 6, 0, 255)] | dentro[np.clip(q + 6, 0, 255)] | dentro[q]] if y < topo - 1 else q
        if len(q) < 8: break
        painel[y, q[0]:q[-1] + 1] = True
    nev = np.array([0 if painel[y].all() else np.percentile(np.median(crua[:, y][:, ~painel[y]].min(-1), 0), 10) / 246 for y in range(224)]); nev = np.where(nev < .16, 0, nev)
    G.CLARO = G.CHEIO; G.LM = G.lab(G.CLARO) * G.PESO
    # 15 cores do painel: branco, cinza da nevoa e preto fixos; as outras por troca, uma a uma, medindo tom e brilho (conta de paleta() do chao)
    lab_ = lambda c: G.lab(c) * G.PESO; todas = np.array([(r, g, b) for r in range(8) for g in range(8) for b in range(8)]); Lt = lab_(todas / 7.); us, inv_ = np.unique(np.clip(np.round(med / 8), 0, 31).astype(int) @ [1024, 32, 1], return_inverse=True); inv_ = inv_.reshape(224, 256)
    ct = np.bincount(inv_[painel], minlength=len(us)) ** .85; cr_ = np.stack([us // 1024, us // 32 % 32, us % 32], 1) * 8 / 246.; cr_ = np.clip(cr_.mean(1, keepdims=True) + (cr_ - cr_.mean(1, keepdims=True)) * 1.1, 0, 1); DI = ((lab_(cr_)[:, None] - Lt[None]) ** 2).sum(-1); n_ = lambda *c: c[0] * 64 + c[1] * 8 + c[2]; P = [n_(7, 7, 7), n_(6, 6, 6), n_(0, 0, 0)]
    while len(P) < 15: P.append(int((ct @ np.minimum(DI, DI[:, P].min(1)[:, None])).argmin()))
    for _ in range(6):
        for q in range(3, 15): R = P[:q] + P[q+1:]; P[q] = int((ct @ np.minimum(DI, DI[:, R].min(1)[:, None])).argmin())
    c3 = todas[np.array(P)[DI[:, P].argmin(1)]][inv_]; P = todas[P]
    im = ((c3[:, :, None] - P[None, None]) ** 2).sum(-1).argmin(-1) + 1; nev = nev.reshape(112, 2).mean(1).repeat(2); camada.nev = nev; cinza = 1 + int(((P - 6) ** 2).sum(1).argmin()); im = np.where(painel, im, np.where(nev > .93, 1, np.where(nev > float(os.environ.get('CINZA', '9')), cinza, 0))[:, None]).astype(np.uint8)      # nevoa: so o trecho quase todo branco e pintado; o resto e do motor (paletas e operador de luz), sem pontilhado
    t = im.reshape(28, 8, 32, 8).transpose(0, 2, 1, 3).reshape(896, 64); u, inv = np.unique(np.vstack([np.zeros((1, 64), np.uint8), t]), axis=0, return_inverse=True); inv = inv.ravel()[1:]
    assert not u[0].any() and len(u) <= 700
    blob = b"".join((0xA000 | 513 + int(i)).to_bytes(2, "big") for i in inv) + ((u[:, ::2] << 4) | u[:, 1::2]).astype(np.uint8).tobytes()
    (D/f"cena_{n}_sobre.bin").write_bytes(len(u).to_bytes(2, "big") + b"".join(int(b << 9 | g << 5 | r << 1).to_bytes(2, "big") for r, g, b in np.vstack([[0, 0, 0], P])) + blob)
    alvo = med[painel]; claro = [y for y in range(topo) if nev[y] > .8 and not painel[y].any()]
    ve = np.array([v[k] - vr if abs(v[k] - vr) < 5 and np.abs(np.roll(z["foto"][k].astype(int), v[k] - vr, 0)[painel] - alvo).mean() < 60 and (not claro or z["foto"][k][claro].min(-1).mean() > 180) else 99 for k in range(len(z["foto"]))]); camada.tiles = len(u); q = np.nonzero(ve < 99)[0]
    for i, j in zip(q[:-1], q[1:]):                     # falhas curtas (ponteiro girando, clarao): a camada continua
        if 1 < j - i < 40: ve[i + 1:j] = ve[i]
    if len(q) and q[0] < 60: ve[:q[0]] = ve[q[0]]                             # a cena acende com o painel ja no lugar
    if len(q) and len(ve) - q[-1] < 150: ve[q[-1] + 1:] = ve[q[-1]]          # clarao do fim: o painel fica ate o ultimo quadro
    return ve
def classifica(n, z):
    R = mede(z); ruins = [x for x in R if isinstance(x, str)]; bons = [(k, x) for k, x in enumerate(R) if isinstance(x, tuple)]
    if len(ruins) > len(R) * .05: return None, max(set(ruins), key=ruins.count), None
    if not bons: return None, "nenhum quadro com modo 7 aceso", None
    T = textura(z, bons[len(bons) // 2][0]); plano = np.mean([np.ptp(x[0][x[0] > 0]) <= 3 for _, x in bons]) > .9
    fundo = np.bincount(T.ravel()).argmax(); y, x = np.nonzero(T != fundo)
    if plano and np.ptp(y) < 64 and np.ptp(x) < 64: return "objeto", "objeto de %d x %d pontos" % (np.ptp(x) + 1, np.ptp(y) + 1), (bons, T)
    return ("giro plano" if plano else "giro"), "", (bons, T)
def reta(v, tol, volta=None):
    """Caminho de um valor, quadro a quadro, em trechos retos que nunca erram mais que tol: [(quadro, valor, passo por quadro)]."""
    v = np.array(v, float); r = []; i = 0
    if volta: d = np.diff(v); v = v + np.concatenate([[0], -np.cumsum(np.round(d / volta))]) * volta
    while i < len(v):
        lo, hi, j = -1e9, 1e9, i + 1; y = round(v[i])
        while j < len(v):
            a, b = max(lo, (v[j] - tol - y) / (j - i)), min(hi, (v[j] + tol - y) / (j - i))
            if a > b: break
            lo, hi, j = a, b, j + 1
        r.append((i, y, 0 if j == i + 1 else 0 if lo <= 0 <= hi else (lo + hi) / 2)); i = j
    return r
def texto_reta(nome, r): return f"{nome}: .word " + "\n    .word ".join("%d,%d,%d,%d" % (t, (y + 32768) % 65536 - 32768, (int(round(p * 65536)) >> 16) & 0xFFFF, int(round(p * 65536)) & 0xFFFF) for t, y, p in r) + "\n    .word 65535,0,0,0\n"
def trilhas(nome, R):
    s, b = "", 0
    for i, (tol, volta) in enumerate(((.6, None), (.6, 1024), (.7, 1024), (.7, 1024), (.7, None))): r = reta([x[i] for x in R], tol, volta); s += texto_reta(f"{nome}_t{i}", r); b += len(r) * 8 + 8
    ev = [(k, x[5], x[6]) for k, x in enumerate(R) if not k or x[5:] != R[k - 1][5:]]; return s + f"{nome}_ev: .word " + ",".join("%d,%d,%d" % e for e in ev) + ",65535,0,0\n    .align 2\n", b + len(ev) * 6 + 6
# cena 26, com o painel: linhas finas e uma textura por fileira na nevoa (linhas 80 a 108 e 132 a 156); atras do branco (108 a 132), fileiras grossas (filme_26.py)
FILEIRAS_26 = [2] * 14 + [1] * 14 + [6] + [1] * 12 + [2] * 2; ALTURAS_26 = [3] * 24 + [2] * 18 + [4] * 6 + [2] * 12 + [3] * 4
def converte(n, z, tipo, bons, T, com_camada=True, dobra=False, so_poses=False, junto=None, usa=None):
    """junto: (formas, poses, visto) de outra cena que mostra o mesmo mapa, para a textura servir as duas.  usa: nome da cena dona da textura."""
    if dobra: T = np.kron(T[:512, :512], np.ones((2, 2), T.dtype)); bons = [(k, (S * 2, a, cx * 2, cy * 2, *r)) for k, (S, a, cx, cy, *r) in bons]          # desenho muito ampliado: a reducao 1/2 do motor vira o desenho inteiro
    formas, rot, ant = [], [], None                    # formas: [S normalizado, y0, primeira, ultima]
    per = 512 if (T == np.roll(T, 512, 1)).all() and (T == np.roll(T, 512, 0)).all() else 1024
    for k, (S, a, cx, cy, x0, y0, l0, l1) in bons:
        if tipo == "giro plano":                       # sem perspectiva: qualquer ponto serve de centro; usa sempre o meio da tela
            e = np.median(S[S > 0]); dx, dy = 128 - x0, 111.5 - y0; c, s = -np.cos(a) * e / 256, -np.sin(a) * e / 256; cx, cy = cx + c * dx + s * dy, cy - s * dx + c * dy; y0, l0, l1 = 111.5, 0, 223; S = np.full(224, e); f = e / 256
        else:
            if abs(x0 - 128) > 2: return "o centro sai do meio da tela numa cena com perspectiva"
            f = None
        q = None
        if formas and np.median(S[S > 0]) < 24 and tipo == "giro": q = rot[-1][1]; v = (S > 0) & (formas[q][0] > 0); r = np.median(S[v] / formas[q][0][v])          # quase zero: a escala do SNES tem poucos degraus, a forma e a de antes
        for i, (s, yy, a0, a1) in enumerate(formas if q is None else []):
            v = (S > 0) & (s > 0) & (s < 1200); r = np.median(S[v] / s[v]) if v.sum() > 40 else 0
            if r and np.mean(np.abs(S[v] / (s[v] * r) - 1) < .04 + 1.5 / S[v]) > .85 and (S > 0)[a0:a1 + 1].mean() > .8: q = i; break
        if q is None:
            if len(formas) == 60: return "a perspectiva muda o tempo todo"
            r = np.median(S[S > 0]) / 256 if tipo != "giro" else 1; formas.append((S / r, y0, l0, l1)); q = len(formas) - 1
        rot.append((k, q, r * 256, a / np.pi * 512 % 1024, cx % 1024, cy % 1024, (y0 + 512) % 1024 - 512))
    usadas = [i for i in range(len(formas)) if sum(x[1] == i for x in rot) > 5]; rot = [x for x in rot if x[1] in usadas]
    if len(usadas) > 8: return "mais de 8 formas de perspectiva"
    for i in usadas:                                   # a escala da camera fica em ate 240: com 256 a conta de 16 bits do motor estoura
        g = max(x[2] for x in rot if x[1] == i) / 240; formas[i] = (formas[i][0] * g,) + tuple(formas[i][1:]); rot = [x if x[1] != i else x[:2] + (x[2] / g,) + x[3:] for x in rot]
    F = []
    for i in usadas:
        s, y0, l0, l1 = formas[i]; l0 &= ~1; v = np.arange(l0, 224); s = s[l0:l1 + 1].copy(); ok = s > 0; s = np.interp(np.arange(len(s)), np.nonzero(ok)[0], np.minimum(s[ok], 2047))
        if len(s) < 128: s = np.concatenate([s, np.full(128 - len(s), s[-1])])
        F.append((G.FormaLivre(f"c{n}_{len(F)}", s, 512, *((FILEIRAS_26, ALTURAS_26) if n == "26_0" and not F else ())), l0))
    ordem = {u: j for j, u in enumerate(usadas)}; poses = lambda: [(e, round(h) - F[ordem[q]][1], a, F[ordem[q]][1], round(y / 4) * 4, F[ordem[q]][0], round(x / 4) * 4) for _, q, e, a, x, y, h in rot]
    soma = [int(z["cor"][x[0]].astype(int)[np.unique(T)].sum()) for x in rot]; k = rot[int(np.argsort(soma)[int(len(soma) * (.98 if z.get('claro') else .5))])][0]; converte.ref = k          # paleta do quadro de brilho mediano: nem clarao nem escurecimento
    cor = z["cor"][k].astype(int); aviso = ""
    if cor[np.unique(T)].max() < 2:
        if n in ("2A", "2B"): from dados_rom import bloco, rgb5; cor = rgb5(np.frombuffer(bytes(bloco(0x33))[:512], "<u2").astype(int)); aviso = "; o SNES mostra este chao todo preto: usei a paleta noturna do bloco 033 [SUPOSICAO]"
        else: aviso = "; chao todo preto na gravacao"
    if so_poses: return [f for f, _ in F], poses(), visto(z, [x[0] for x in rot[::3]])
    G.faixa.conteudo = None; v = visto(z, [x[0] for x in rot[::3]]); v = np.kron(v[:512, :512], np.ones((2, 2), bool)) if dobra else v; v = v | junto[2] if junto else v; proprias, outras = poses, junto[1] if junto else []; poses = lambda: proprias() + outras; todas = [f for f, _ in F] + (junto[0] if junto else []); fundo = np.bincount(T[v]).argmax(); xs = np.nonzero(((cor[T] != cor[fundo]).any(2) & v).any(0))[0]
    if v.mean() < .8: T = np.where(v, T, fundo)
    if not usa and per == 1024 and np.ptp(xs) < 500:               # desenho pequeno sobre fundo liso: a janela fica nele, se a copia vizinha (a cada 512) nunca aparece
        for f in todas: f.perto = 512
        G.faixa(poses()); u = G.faixa.colunas; print("colunas vistas", u, "desenho", xs[0], xs[-1])
        if u[0] >= xs[-1] - 511 and u[1] <= xs[0] + 511: G.faixa.conteudo = (int(xs[0]), int(xs[-1]))
    if not usa and per == 1024 and not G.faixa.conteudo:           # ate que escala a janela de 512 colunas da reducao 1/2 chega
        for p in (512, 400, 320, 256, 200, 160, 128, 0):
            for f in todas: f.perto = p
            G.faixa(poses()); u = G.faixa.colunas
            if u[1] - u[0] <= 500: break
    escuro = not dobra and np.percentile(cor[T[::4, ::4]].max(-1), 95) < 14; im = T[:, :512] if per == 512 else T
    if escuro and np.percentile(cor[T[::4, ::4]].max(-1), 95) < 6: m = cor.mean(1, keepdims=True); cor = np.where(cor.max(1, keepdims=True) < 8, np.clip(1.1 * (m + 1.6 * (cor - m)), 0, 31), cor)      # quase preto: sem reforcar o tom, o arredondamento do Mega Drive troca verde por amarelo
    if usa:
        q = np.load(OUT/f"junto_{usa}.npz"); escuro = bool(q["escuro"]); (D/f"cena_{n}_tab.s").write_text("")
        for f, _ in F: f.perto = int(q["perto"])
    else: G.gera(f"cena_{n}", im, cor, poses(), sombra=escuro); np.savez(OUT/f"junto_{n}.npz", escuro=escuro, perto=F[0][0].perto, cor=z["cor"][converte.ref])
    ve = camada(n, z, rot) if com_camada else None; fim = rot[-1][0]; j = 0; R = []
    for k in range(rot[0][0], fim + 1):                # por quadro da TV: escala, angulo, x, y, linha do ponto olhado, (forma e painel, horizonte)
        while j + 1 < len(rot) and rot[j + 1][0] <= k: j += 1
        _, q, e, a, x, y, h = rot[j]; q = ordem[q]; R.append((max(1, e), a % 1024, x, y, h - F[q][1], q | (0x100 | (int(ve[k]) & 15) << 12 if ve is not None and ve[k] < 99 else 0), F[q][1]))
    np.save(OUT/f"rot_{n}.npy", np.array([rot[0][0], fim])); cam, bytes_ = trilhas(f"cena_{n}", R)
    tab = (D/f"cena_{n}_tab.s"); tab.write_text(tab.read_text() + "".join(G.texto_forma(f) for f, _ in F) + cam + f"cena_{n}_formas: .long " + ",".join("giro_forma_" + f.nome for f, _ in F) + f"\n    .globl cena_{n}\ncena_{n}: .long cena_{usa or n}_tab,cena_{usa or n}_cor,cena_{n}_formas,cena_{n}_ev,{f'cena_{n}_sobre' if ve is not None else 0}\n    .long {",".join(f'cena_{n}_t{i}' for i in range(5))}\n    .word {len(R)},{int(escuro or n[:2] == '26')}\n{f'cena_{n}_sobre: .incbin "dados/cena_{n}_sobre.bin"' if ve is not None else ""}\n" + ("" if usa else f"cena_{n}_cor: .incbin \"dados/cena_{n}_cor.bin\"\ncena_{n}_tex: .incbin \"dados/cena_{n}_rom.bin\"\n    .align 2\n"), newline="\n")
    return dict(formas=len(F), quadros=len(R), kb=(bytes_ + (0 if usa else (D/f"cena_{n}.bin").stat().st_size)) // 1024, aviso=aviso + (f"; camada parada por cima com {camada.tiles} blocos (ponteiros do painel nao se mexem)" if ve is not None else ""), perto=F[0][0].perto, per=per)
PROPRIAS = {"2E": "giro (src/cena_voo.c), camera por formula, 20 imagens/s", "80": "tunel (src/cena_tunel.c): cada linha e um degrade que so rola, 60 quadros/s", "24": "objeto (src/m7_objeto.c), 60 quadros/s", "60": "o mesmo programa da corrida (src/cena_corrida.c): anel a 60 quadros/s e giro a 20 imagens/s"}
if __name__ == "__main__":
    L, inc = [], []
    for n in sys.argv[1:] or CENAS:
        nome = CENAS.get(n, ("?",))[0]; z = grava(n); tipo, motivo, x = classifica(n, z)
        if n in PROPRIAS: L.append(f"{n} {nome}: PASSOU, com cena propria: {PROPRIAS[n]}. Classificacao automatica: {tipo or motivo}"); continue
        if tipo is None: L.append(f"{n} {nome}: NAO PASSOU: {motivo}"); continue
        r = converte(n, z, tipo, *x)
        if isinstance(r, str): L.append(f"{n} {nome}: NAO PASSOU: {r}"); continue
        inc.append(n); L.append(f"{n} {nome}: PASSOU no motor de giro ({tipo}), {r['formas']} forma(s), {r['quadros']} quadros, {r['kb']} KB, reducao 1/2 ate a escala {r['perto']}{r['aviso']}")
    (OUT/"cenas.txt").write_text("\n".join(L) + "\n", encoding="utf8"); print("\n".join(L))
    if not sys.argv[1:]: (D/"cenas_tab.s").write_text("".join(f'    .include "dados/cena_{n}_tab.s"\n' for n in inc), newline="\n")

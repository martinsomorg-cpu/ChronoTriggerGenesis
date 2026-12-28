"""Juiz das cenas de Mode 7: a cena inteira no Mega Drive contra a gravacao do SNES, em TODAS as fotos da gravacao (uma a cada 10 quadros; na corrida, todos os quadros).
python juiz.py 26|2A|2B|2E|80|81|82|83|24|E0|corrida  -> uma linha JUIZ, out/juiz/CENA.npz e out/juiz/CENA.png (os 6 piores quadros: cima SNES, baixo Mega).
A tela e cortada em quadrados de 16 x 16 pontos e cada um vira a sua cor media (o pontilhado do Mega Drive some, como na TV). Medidas, de 0 a 255:
  erro = diferenca media dos quadrados; pior quadro = o maior erro de um quadro inteiro; mancha = a maior diferenca de um quadrado so (acusa figura ou letra que falta).
  no tempo = em quantos quadros a foto do SNES mais parecida e a do mesmo instante, ou a troca por outra melhora menos de 0,5.
Reprova um quadro: erro acima de 20, ou mancha acima de 90 (um quadrado inteiro que falta).  CTMD_ROM e CTMD_SIMB escolhem a ROM."""
import sys
CENA = sys.argv[1]
import numpy as np
from base import *
sys.path.insert(0, str(M7.parent/"jogo/testes/juizes")); import juiz_trama as J_     # quadriculado e listras: a media dos quadrados nao ve
from PIL import Image
BRANCO = 1 if CENA == 'corrida' else 255 / 238       # o branco cheio de cada gravacao: nas cenas, 238 no Mega Drive e 255 no SNES; na corrida, 240 e 239, ja na mesma escala
bl = lambda f: np.asarray(f, np.float32)[:224, :256].reshape(14, 16, 16, 16, 3).mean((1, 3))
D = range(-2, 5)                                    # folga em quadros entre o contador e a foto: uma so para a cena toda
def fecha(S, M, ks, fs, fm):
    """S, M: quadrados do SNES e do Mega, alinhados; ks: quadro de cada um; fs, fm: fotos sob pedido."""
    M = np.minimum(M * BRANCO, 255)
    e = np.abs(S - M).mean((1, 2, 3)); m = np.abs(S - M).mean(-1).max((1, 2)); n = len(e); viz = np.full((n, 11), 1e9)
    for j, d in enumerate(range(-5, 6)):
        i = np.arange(n); q = i + d; v = (q >= 0) & (q < n); viz[v, j] = np.abs(S[q[v]] - M[i[v]]).mean((1, 2, 3))
    tempo = e - viz.min(1) < .5; mau = (e > 20) | (m > 90); p = np.argsort(-(e / 20 + m / 90))[:6]
    print(f"JUIZ {CENA}: {n} quadros de {n}; erro medio {e.mean():.1f}; pior quadro {e.max():.1f} (quadro {ks[int(e.argmax())]}); pior mancha {m.max():.0f} (quadro {ks[int(m.argmax())]}); no tempo {100 * tempo.mean():.1f}%; reprovados {int(mau.sum())} {[int(ks[i]) for i in np.nonzero(mau)[0][:12]]}", flush=True)
    tr = np.array([100 * J_.excesso(fs(i), fm(i)).mean() for i in range(n)]); print(f"TRAMA {CENA}: {n} fotos; media {tr.mean():.2f}%; pior {tr.max():.2f}% (quadro {ks[int(tr.argmax())]})")
    p_ = range(0, n, max(1, n // 400)); np.savez_compressed(OUT/"juiz"/f"pares_{CENA}.npz", S=np.stack([fs(i) for i in p_]), M=np.stack([fm(i) for i in p_]), k=np.array([ks[i] for i in p_]))      # para juiz_trama.py e juiz_aspecto.py
    np.savez_compressed(OUT/"juiz"/f"{CENA}.npz", S=S.astype(np.uint8), M=M.astype(np.uint8), e=e, m=m, ks=np.array(ks), tempo=tempo, mau=mau)
    Image.fromarray(np.concatenate([np.concatenate([fs(i) for i in p], 1), np.concatenate([fm(i) for i in p], 1)]).astype(np.uint8)).save(OUT/"juiz"/f"{CENA}.png"); print("   piores", [(int(ks[i]), round(float(e[i]), 1), round(float(m[i]))) for i in p])
if CENA == "corrida":                               # depois de FOTOS=1 mesmo_quadro.py
    M_ = np.load(OUT/"md_fotos.npy", mmap_mode="r"); z = np.load(OUT/"mesmo_quadro.npz"); F = np.load(OUT/"corrida_snes.npz")["foto"]; par = z["par"]; i0, fim = int(z["i0"]), int(z["fim"]); k1 = next(k for k in range(len(M_)) if M_[k].max() > 0)
    k2 = next((k for k in range(fim + 200, len(M_)) if M_[k].max() < 8), len(M_))      # a cena acaba quando a tela apaga (a bancada recomeca a corrida em seguida)
    for nome, a, b in (("largada", k1, i0), ("corrida", i0, fim), ("vitoria", fim, k2)):
        CENA = nome; ks = list(range(a, b)); fecha(np.stack([bl(F[par[k]]) for k in ks]), np.stack([bl(M_[k]) for k in ks]), ks, lambda i: F[par[ks[i]]], lambda i: M_[ks[i]])
    sys.exit()
from md import *
u = lambda s, o=0: C.c_uint16.from_address(ram + simb[s] + o); botao = {}
def foto_md(): i, w, h, p = est["img"]; x = np.frombuffer(i, "<u2").reshape(h, p // 2)[:224, :256].astype(int); return np.stack([(x >> 11) * 255 // 31, (x >> 5 & 63) * 255 // 63, (x & 31) * 255 // 31], -1).astype(np.uint8)
if CENA in ("26", "2A", "2B", "2E", "07", "2D", "23") or CENA[1:] == "61":
    import filme_md; P = filme_md.FILMES[CENA]["partes"]; a, fim = P[0][1], P[-1][2]; z = filme_md.abre(CENA); tempo_ = lambda: (u("vtimer", 2).value - u("filme_t0").value & 0xFFFF) + a; u("filme_pula").value = 0
elif CENA == "E0":
    z = dict(np.load(OUT/"relogio.npz")); n_, IDA, VOLTA, FIM = 100, *[int(x) for x in z["passo"][2:]]; tempo_ = lambda: u("relogio_t").value + 36; a = 36; fim = 2000 + int(np.nonzero(z["brilho"][2000:] == 0)[0][0])      # ate a tela apagar: dali em diante o SNES ja mostra o mapa
    for i, b in enumerate("R" * IDA + "L" * VOLTA + "R" * FIM): botao.update({200 + i * n_ + j: "RIGHT" if b == "R" else "LEFT" for j in range(4)})
    botao.update({200 + (IDA + VOLTA + FIM) * n_ + j: "B" for j in range(6)})
elif CENA == "24": z = dict(np.load(OUT/"filme_24.npz")); b = np.nonzero(z["brilho"])[0]; a, fim = int(b[0]), int(b[-1]); tempo_ = lambda: u("objeto_t").value + a
else: z = dict(np.load(OUT/f"filme_{CENA}.npz")); b = np.nonzero(z["brilho"])[0]; a, fim = int(b[0]), int(b[-1]); tempo_ = lambda: u("tunel_t").value + a
if CENA in ("24", "80", "81", "82", "83"): D = range(-140, 141) if CENA != "24" else range(-60, 200)      # o contador destas nao nasce no primeiro quadro aceso: acha a folga uma vez
FS, fq = z["foto"], z["fq"].tolist(); quer = [q for q in fq if a <= q < fim]; SB = {q: bl(FS[fq.index(q)]) for q in quer}
for _ in range(45): u("pede_cena").value = int(CENA, 16); roda(1)
u("pede_cena").value = 0; G, Fm, parado, ant = {}, {}, 0, -1; largo = len(D) > 20
for _ in range(20000):
    t = tempo_(); parado = parado + 1 if t == ant else 0
    if t >= fim + max(D) or parado > 90 and t > a + 60: break
    ant = t
    if t not in G and (largo or (t + 2) % 10 < len(D)): f = foto_md(); G[t] = bl(f); Fm[t] = f if (t % 2 == 0 or not largo or CENA == '24') and len(Fm) < 12000 else None
    roda(1, botao[t]) if t in botao else roda(1)
perto = lambda t: t if t in G else min(G, key=lambda x: abs(x - t)); am = quer[::max(1, len(quer) // 60)]
d = min(D, key=lambda d: np.mean([np.abs(SB[q] - G[perto(q + d)]).mean() for q in am])); print("folga do contador", d, "quadros; o Mega chegou a", max(G), "de", fim)
fecha(np.stack([SB[q] for q in quer]), np.stack([G[perto(q + d)] for q in quer]), quer, lambda i: FS[fq.index(quer[i])], lambda i: Fm[perto(quer[i] + d)] if Fm.get(perto(quer[i] + d)) is not None else Fm[min((t for t in Fm if Fm[t] is not None), key=lambda t: abs(t - quer[i] - d))])

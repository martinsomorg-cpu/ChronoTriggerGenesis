"""Vista e tamanho das motos com a camera girando: a caixa de cada moto (pela cor) no SNES e no Mega, foto a foto. A vista trocada na hora errada muda a caixa.
Passa quando 90% das fotos ficam a ate 4 pontos de largura e de altura.  python juiz_motos.py out/juiz/pares_largada.npz out/juiz/pares_vitoria.npz"""
import sys, numpy as np
from pathlib import Path
def pontos(f, q): return caixa(f, q, True)
def caixa(f, q, conta=False):
    w = f[84:192].astype(float); w *= 250 / max(60, np.percentile(f[:192], 99.5));     # no escurecer, a cor volta ao cheio antes de medir
    r, g, b = w[..., 0], w[..., 1], w[..., 2]
    m = (b > r * 1.9 + 16) & (b > g * 1.3 + 8) if q == 0 else (r > g * 1.7 + 20) & (b > g * 1.5 + 14)       # azul do jogador; rosa do rival
    if conta: return int(m.sum())
    if m.sum() < 12: return None
    cresce = lambda p, k: np.any([np.roll(p, (i, j), (0, 1)) for i in range(-k, k + 1) for j in range(-k, k + 1)], 0)
    c = np.cumsum(np.cumsum(np.pad(m, ((13, 12), (13, 12))).astype(int), 0), 1); s = c[24:, 24:] - c[:-24, 24:] - c[24:, :-24] + c[:-24, :-24]; s = s[:m.shape[0], :m.shape[1]] * m      # onde a cor e mais cheia
    p = np.zeros_like(m); p[np.unravel_index(s.argmax(), m.shape)] = True; n = 0
    while p.sum() != n: n = p.sum(); p = cresce(p, 3) & m      # 3 pontos: com 2, na vista de frente, so um lado da moto do SNES era medido (a caixa dele saltava sozinha em 6,5% das fotos)
    y, x = np.nonzero(p); return (np.percentile(x, 98) - np.percentile(x, 2), np.percentile(y, 98) - np.percentile(y, 2)) if len(x) >= 12 else None      # o pedaco inteiro em volta dele
for a in sys.argv[1:]:
    z = np.load(a); nome = Path(a).stem.replace("pares_", "")
    for q, quem in ((0, "jogador"), (1, "rival"))[:2 if nome == "largada" else 1]:
        d = [(int(k), np.subtract(c, s)) for k, S, M in zip(z["k"], z["S"], z["M"]) if np.percentile(S[:192], 99.5) > 190 for s, c in [(caixa(S, q), caixa(M, q))] if s and c]      # so com a tela clara: no escurecer a cor da moto muda e a caixa medida por ela nao vale
        if len(d) < 20: continue
        e = np.array([np.abs(v).max() for _, v in d]); ok = (e <= 4).mean(); print(f"MOTOS {nome} {quem}: {len(d)} fotos; {ok:.0%} na vista e no tamanho; pior {e.max():.0f} pontos (quadro {d[int(e.argmax())][0]}); {'so informa: aqui a camera nao gira, e a caixa muda quando as motos se cruzam' if nome == 'corrida' else 'passa' if ok >= .9 else 'REPROVA'}")
    for q, quem in ((0, "jogador"), (1, "rival")):          # moto que so aparece num dos dois (achado da Correcoes: na volta da vitoria o rival atravessava a tela so no Mega)
        p = [(int(k), *[(n >= 12, n < 4) for n in (pontos(S, q), pontos(M, q))]) for k, S, M in zip(z["k"], z["S"], z["M"]) if np.percentile(S[:192], 99.5) > 190]
        so = [k for k, s, m in p if s[0] and m[1] or m[0] and s[1]]; seg = mx = 0; ant = None
        for k in so: seg = seg + 1 if ant is not None and k - ant <= 2 else 1; mx = max(mx, seg); ant = k
        print(f"MOTOS {nome} {quem} presente nos dois: {len(p)} fotos, {len(so)} diferentes, {mx} seguidas {so[:6]}; {'passa' if mx <= 5 else 'REPROVA'}")

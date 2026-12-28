"""As cores do chao que gira e do ceu em cada um dos 16 brilhos do SNES, ja arredondadas para as 8 claridades do Mega Drive: o par escolhido guarda o tom (marrom nao vira cinza, cinza nao vira amarelo) e a media da tela fica igual a do SNES.
python apaga_cores.py -> dados/apaga_cor.bin: 16 brilhos x (16 cores do chao + 16 do ceu)"""
import os, sys; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
from base import *
import os, numpy as np, itertools
D = M7/"dados"
def le(n): w = np.frombuffer((D/n).read_bytes(), ">u2")[:16].astype(int); return np.stack([w >> 1 & 7, w >> 5 & 7, w >> 9 & 7], 1)
def usa(n): x = np.frombuffer((D/n).read_bytes(), np.uint8); return (np.bincount(x >> 4, minlength=16) + np.bincount(x & 15, minlength=16)).astype(float)
Y = np.array([.3, .59, .11])
JUNTO, JUNTO_CEU = [float(v) for v in os.environ.get("JUNTO", "120,1.2").split(",")]      # quanto custa duas cores vizinhas virarem uma so no escuro: a imagem viraria blocos
SALPICO = float(os.environ.get('SALPICO', '2'))
def custo(e): y = e @ Y; return y ** 2 + 2.5 * ((e - y[..., None]) ** 2).sum(-1)      # erro de claridade e de tom
def junta(P): return np.triu(~(P[:, None] == P[None]).all(-1), 1)      # duas cores que viram uma so apagam o desenho das nuvens
def arruma(P, w, b):
    if b == 15: return P
    q = P * b / 15; w = w / w.sum(); op = [np.array(list(itertools.product(*[sorted({int(np.floor(v)), int(np.ceil(v))}) for v in c]))) for c in q]; r = np.round(q).astype(int)
    forte = ((P[:, 0] > P[:, 1]) | (P[:, 2] > P[:, 0]) & (P[:, 2] > P[:, 1])) & (np.ptp(P, 1) * 10 > P.max(1) * 3)      # so marrom e azul guardam o tom no escuro; bege, amarelado e esverdeado viram cinza: com tao poucos degraus sairiam amarelos ou rosa
    op = [o[((o[:, 0] > o[:, 1]) & (o.min(1) > 0) | (o[:, 2] > o[:, 0]) & (o[:, 2] > o[:, 1]) | (np.ptp(o, 1) == 0))] if m else np.repeat(np.arange(8)[:, None], 3, 1) for o, m in zip(op, forte)]; op = [o if len(o) else np.repeat(np.arange(8)[:, None], 3, 1) for o in op]
    op = [o[np.abs(o - c).max(1) < 1.4] for o, c in zip(op, q)]; op = [o[(o[:, 0] >= o[:, 1]) & (o[:, 0] >= o[:, 2])] if ((o[:, 0] >= o[:, 1]) & (o[:, 0] >= o[:, 2])).any() else o for o in op]; r = np.array([o[np.abs(o - c).sum(1).argmin()] for o, c in zip(op, q)])
    f = lambda r: (w * custo(r - q)).sum() + 6 * custo((w[:, None] * (r - q)).sum(0)) + JUNTO_CEU * (np.minimum(w[:, None], w[None]) * junta(P) * (r[:, None] == r[None]).all(-1)).sum()
    for _ in range(20):
        ant = r.copy()
        for j in range(1, 16):
            v = []
            for o in op[j]: t = r.copy(); t[j] = o; v.append(f(t))
            r[j] = op[j][int(np.argmin(v))]
        if (r == ant).all(): break
    return r
def chao(b):
    """O chao (modo de sombra): cada par de cores usado na pista tem de dar o tom do SNES naquele brilho, sem que as duas cores do par se afastem em claridade (viraria listra)."""
    from cores import lab, SOMBRA, CLARO, MD
    PT = np.array([1, 1, 1]) + np.array([0, 1, 1]) * float(os.environ.get("TOM", "3")); P = le("giro_pista_cor.bin"); ind = lambda c: int(c[0] + 8 * c[1] + 64 * c[2]); assert (MD[ind((1, 2, 3))] == (1, 2, 3)).all(); C = [ind(c) for c in P]
    if b == 15: return P
    TELAS = ((SOMBRA, CLARO), (MD / 14., MD / 7.)); luz = lambda i, c, z=0: TELAS[z][i == 14][c]; alvo = [np.array([luz(i, c, z) for i, c in enumerate(C)]) * b / 15 for z in (0, 1)]; x = np.frombuffer((D/"giro_pista.bin").read_bytes(), np.uint8); u, n = np.unique(x, return_counts=True); A = np.append(u >> 4, np.arange(16)); B = np.append(u & 15, np.arange(16)); w = np.append(n / n.sum(), np.full(16, .004)); L = [lab((a[A] + a[B]) / 2) * PT for a in alvo]
    q = P * b / 15; op = [[ind(c) for c in itertools.product(*[range(max(0, int(np.floor(v)) - 1), min(7, int(np.ceil(v)) + 1) + 1) for v in p]) if np.ptp(c) <= max(1, np.ptp(p)) and c[0] >= c[1] >= c[2]] for p in q]; r = [ind(np.round(c)) for c in q]
    _y = (alvo[0][A] + alvo[0][B]) / 2 @ Y * 15 / b if b else A * 0.; partes = [g for g in ((_y > .33) & (A != 14), (_y <= .33) & (_y > .13)) if w[g].sum() > 0]      # a estrada e a terra: o tom medio de cada uma tem de bater, senao a estrada sai amarela
    usados = (w > .02) & (A != 14) & (B != 14); claro = [np.max(((a[A] + a[B]) / 2 @ Y * 255)[usados]) for a in alvo]
    def f(r):
        t = 0
        for z in (0, 1):
            S = np.array([luz(i, c, z) for i, c in enumerate(r)]); l = S @ Y * 255; m = (((S[A] + S[B] - alvo[z][A] - alvo[z][B]) / 2) * w[:, None]).sum(0) @ Y * 255; falta = .7 * (alvo[z][14] @ Y * 255 - claro[z]) - (l[14] - np.max(((l[A] + l[B]) / 2)[usados])); t += sum(12 * (((lab((S[A] + S[B]) / 2) * PT - L[z]) * w[:, None])[g].sum(0) ** 2 / w[g].sum()).sum() for g in partes) * (.75, .25)[z]; t += (.3 * m ** 2 + max(0, falta) ** 2) * (.75, .25)[z]      # o brilho medio bate, e o branco nao some na estrada
            dy = (l[A] + l[B] - (alvo[z][A] + alvo[z][B]) @ Y * 255) / 2; t += SALPICO * sum((w[g] * np.maximum(np.abs(dy[g] - (w[g] * dy[g]).sum() / w[g].sum()) - 3, 0) ** 2).sum() for g in partes) * (.75, .25)[z]      # os tres pares do grao de cada tom (giro_sombra.py, mistura) escurecem juntos: afastados, o chao sai rajado
            t += (w * (((lab((S[A] + S[B]) / 2) * PT - L[z]) ** 2).sum(-1) + 1.5 * np.maximum(np.abs(l[A] - l[B]) - 9.6, 0) ** 2 + 150 * (np.abs(l[A] - l[B]) > 10.5) * (A != 14) * (B != 14) + JUNTO * (A != B) * (l[A] == l[B]))).sum() * (.75, .25)[z]
        return t
    r = [min(o, key=lambda i: np.abs(MD[i] - v).sum()) for o, v in zip(op, q)]      # so cinzas e marrons, como o chao do SNES: nada de verde ou azul que pisca de um degrau para o outro
    rng = np.random.default_rng(1); e = f(r); m = (e, list(r)); N = 16000      # recozimento: trocar uma cor por vez parava em estrada amarela ou listrada
    for it in range(N):
        t_ = list(r)
        for _ in range(1 + (rng.random() < .4)): j = rng.integers(1, 16); t_[j] = op[j][rng.integers(len(op[j]))]
        g = f(t_)
        if g < e or rng.random() < np.exp((e - g) / max(m[0] * .08 * (1 - it / N), 1e-9)): r, e = t_, g
        if e < m[0]: m = (e, list(r))
    r = m[1]
    if b in (4, 8, 11, 13): print("chao", b, "nota %.1f" % f(r), [tuple(int(v) for v in MD[c]) for c in r])
    return MD[np.array(r)]
def brilho(b):
    r_ = b""
    for cor, blocos in (("giro_pista_cor.bin", "giro_pista.bin"), ("ceu_cor.bin", "ceu_blocos.bin")):
        P = le(cor); w = usa(blocos); w[0] = 0; r = chao(b) if cor[0] == "g" else arruma(P, w, b); r[0] = np.round(P[0] * b / 15); r_ += b"".join(int(z << 9 | g << 5 | v << 1).to_bytes(2, "big") for v, g, z in r)
        if b in (4, 8, 11): print(cor, b, "media pedida", (w[:, None] * P * b / 15).sum(0) / w.sum(), "feita", (w[:, None] * r).sum(0) / w.sum())
    return r_
if __name__ == "__main__":
    from multiprocessing import Pool
    with Pool(4) as p: blob = b"".join(p.map(brilho, range(16), chunksize=1))
    (D/"apaga_cor.bin").write_bytes(blob); print(len(blob), "bytes")

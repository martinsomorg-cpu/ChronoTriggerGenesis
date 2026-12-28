"""Ceu da corrida: nuvens (plano B, paradas) e montanhas com arvores (plano A, descem com o horizonte). Cores normais, paleta 1."""
import base
from base import *
import numpy as np
from ppu import Quadro
from corre import liga
from trama import pares, procura, SALTO_CEU
from cores import lab, CLARO, LAB_MD, escolhe, distancias, palavra, MD
def camadas():
    o = liga(0); o.roda(726); Q = Quadro(o.estado()); r = bytearray(Q.reg); tela = Q.imagem(15)
    Q.reg[5] = int(Q.por_linha(5, 0)[10])
    c1, c3 = Q.camada(0)[0], Q.camada(2)[0]
    nuv = Q.rgb[Q.painel(1)[0]]; nuv0 = Q.painel(1)[0]
    mont = (c1 > 0) | (c3 > 0)
    Q.reg = r
    sem = bytearray(Q.reg); Q.reg[0x2C] &= ~16; Q.reg[0x2D] &= ~16; limpa = Q.imagem(15); Q.reg = sem
    return Q, limpa, mont, nuv, nuv0
def bl(a):
    """Bloco 8 x 8 -> 32 bytes do Mega Drive."""
    a = a.reshape(-1).astype(np.uint8); return (a[0::2] << 4 | a[1::2]).tobytes()
def vira(a, h, v): return a[::-1 if v else 1, ::-1 if h else 1]
class Banco:
    """Blocos sem repeticao (com espelho)."""
    def __init__(self): self.b, self.id = [], {}
    def poe(self, a):
        for h in (0, 1):
            for v in (0, 1):
                k = self.id.get(bl(vira(a, h, v)))
                if k is not None: return k | h << 11 | v << 12
        self.id[bl(a)] = len(self.b); self.b.append(bl(a)); return len(self.b) - 1
def escolhe_ceu(A, mA, B, brancos, hb, N=30000):
    """15 cores do Mega Drive e, em cada celula das 4 fileiras de cima das nuvens (nenhuma montanha passa por elas), cor normal ou na sombra: a sombra tem degraus com metade do tamanho.
    Erro contra o SNES em duas telas (aparelho e emulador de degraus iguais) e um castigo quando dois tons vizinhos do SNES viram a mesma cor: e isso que deixa a nuvem em manchas."""
    B = B.copy(); u, inv = np.unique(np.concatenate([A[mA], B.reshape(-1, 3), np.round(brancos * 31).astype(int)]), axis=0, return_inverse=True); inv = inv.ravel(); nA, n = int(mA.sum()), len(u); iA = np.full(A.shape[:2], -1); iA[mA] = inv[:nA]; iB = inv[nA:nA + B.shape[0] * 256].reshape(B.shape[:2]); PES = np.array([1, 1.6, 1.6]); u_ = u - u.mean(1, keepdims=True); al = lab(np.clip(u - u_ + 1.35 * u_, 0, 31) / 31) * PES      # um pouco mais de cor no alvo: os degraus puxam para o cinza
    cel = lambda y, x: min(vira(iB[y * 8:y * 8 + 8, x * 8:x * 8 + 8], h, v).tobytes() for h in (0, 1) for v in (0, 1)); chaves = [cel(y, x) for y in range(4) for x in range(32)]; ch = sorted(set(chaves)); qual = np.array([ch.index(c) for c in chaves]); R = np.zeros((len(ch), 128)); R[qual, np.arange(128)] = 1; livres = [(y, x) for y in range(4) for x in range(32)]      # blocos iguais no SNES (com espelho) ficam iguais aqui
    def grupo(c): h = np.bincount(c[c >= 0].ravel(), minlength=n).astype(float); v = np.zeros((n, n)); [np.add.at(v, (p[k], q[k]), 1.) for p, q in ((c[:, 1:], c[:, :-1]), (c[1:], c[:-1])) for k in [(p >= 0) & (q >= 0) & (p != q)]]; return h, v + v.T
    G = [grupo(iB[y * 8:y * 8 + 8, x * 8:x * 8 + 8]) for y, x in livres]; f = [grupo(iA), grupo(iB[32:42])]; H = np.array([g[0] for g in G]); V = np.array([g[1] for g in G]).reshape(len(G), -1); hf = f[0][0] * 1.5 + f[1][0]; hf += .25 * hb.sum() / hb.sum() * 0 + np.bincount(inv[nA + B.shape[0] * 256:], weights=hb / hb.sum(), minlength=n) * .12 * (H.sum() + hf.sum()); vf = (f[0][1] * 1.5 + f[1][1]).ravel()
    from cores import SOMBRA
    dist = lambda S: ((al[:, None] - (lab(S) * PES)[None]) ** 2).sum(-1); Dn, Ds = .5 * dist(CLARO) + .5 * dist(MD / 7.), .5 * dist(SOMBRA) + .5 * dist(MD / 14.); longe = np.minimum(((al[:, None] - al[None]) ** 2).sum(-1), 60.)
    Yn, Ys = (100 * (MD / 7.) @ np.array([.3, .59, .11]), 50 * (MD / 7.) @ np.array([.3, .59, .11])); yu = 100 * (u / 31) @ np.array([.3, .59, .11]); dy = np.abs(yu[:, None] - yu[None])      # contraste que o SNES nao tem vira trama
    def nota(P, det=False):
        qn, qs = Dn[:, P].argmin(1), Ds[:, P].argmin(1); en, es = Dn[np.arange(n), P[qn]], Ds[np.arange(n), P[qs]]; mn, ms = ((q[:, None] == q[None]) * longe * .25 + .6 * np.maximum(np.abs(y[P[q]][:, None] - y[P[q]][None]) - dy, 0) ** 2 for q, y in ((qn, Yn), (qs, Ys))); cn, cs = H @ en + V @ mn.ravel(), H @ es + V @ ms.ravel(); cn, cs = R @ cn, R @ cs; t = np.minimum(cn, cs).sum() + hf @ en + vf @ mn.ravel()
        return (t, qn, qs, (cs < cn)[qual]) if det else t
    rng = np.random.default_rng(3); P = rng.choice(512, 15, replace=False); P[0] = 511; e = nota(P); m = (e, P.copy())
    for it in range(N):
        Q = P.copy(); z = rng.integers(1, 15); w = MD[Q[z]].astype(int) + rng.integers(-1, 2, 3) if rng.random() < .6 else rng.integers(0, 8, 3); w = np.clip(w, 0, 7); w[2] = min(w[2], w[0]); Q[z] = int(np.nonzero((MD == w).all(1))[0][0]); g = nota(Q)
        if g < e or rng.random() < np.exp((e - g) / max(e * .02 * (1 - it / N), 1e-9)): P, e = Q, g
        if e < m[0]: m = (e, P.copy())
    P = m[1]; t, qn, qs, s = nota(P, True); som = np.zeros((12, 32), bool); som[:4] = s.reshape(4, 32); sm = np.repeat(np.repeat(som, 8, 0), 8, 1); print("nota do ceu %.0f, celulas na sombra %d de 128" % (t, s.sum()))
    return [int(p) for p in P], np.where(mA, qn[np.maximum(iA, 0)] + 1, 0), np.where(sm, qs[iB], qn[iB]) + 1, som
if __name__ == "__main__":
    from PIL import Image
    Q, tela, mont, nuv, nuv0 = camadas()
    mont[48:56] = True                                                      # as 8 linhas de baixo tapam as nuvens inteiras
    A, B = tela[32:56], nuv[1:97]                                           # A: linhas 32 a 55; B: linhas 0 a 95
    todos = np.concatenate([A[mont[32:56]], B.reshape(-1, 3)]); c, h = np.unique(todos, axis=0, return_counts=True)
    from pista import tela as chao, textura, cores_snes, BRANCOS, linhas                # a faixa branca da pista usa estas mesmas cores: entra na escolha
    T, rgb = textura(), cores_snes(); hb = np.zeros(256)
    for y, Y, _ in linhas(56): hb += np.bincount(T[Y], minlength=256)
    br = np.array(BRANCOS); alvo = np.concatenate([lab(c / 31), lab(rgb[br] / 31)]); hh = np.concatenate([h / h.sum(), .25 * hb[br] / hb[br].sum()])
    P, a, b, som = escolhe_ceu(tela[32:56], mont[32:56], B, rgb[br] / 31, hb[br])
    cheio = 1 + int(np.argmax(MD[np.array(P)].sum(1))); b[42:58] = cheio      # faixa branca lisa: os pontos um tiquinho mais escuros do SNES (27 e 29 de 31) cairiam um degrau inteiro do Mega Drive e virariam marcas cinza
    # cabem 148 blocos: os pares mais parecidos (na mesma luz) viram um so
    cor_ = lab((MD / 7.)[np.array([0] + P)]); cor_[0] = 999; onde = [(a, y, x, 0) for y in range(3) for x in range(32)] + [(b, y, x, bool(som[y, x])) for y in range(12) for x in range(32)]; bk = Banco(); ids = [bk.poe(m[y*8:y*8+8, x*8:x*8+8]) & 0x7FF for m, y, x, _ in onde]
    while len(set(ids)) > 146:
        cn = np.bincount(ids); us = np.nonzero(cn)[0]; T_ = {i: next((m[y*8:y*8+8, x*8:x*8+8], s_) for k, (m, y, x, s_) in enumerate(onde) if ids[k] == i) for i in us}; me = (1e18,)
        for i in us:
            for j in us:
                if i == j or T_[i][1] != T_[j][1] or cn[i] > cn[j]: continue
                for h in (0, 1):
                    for v in (0, 1): d = cn[i] * ((cor_[T_[i][0]] - cor_[vira(T_[j][0], h, v)]) ** 2).sum(); me = min(me, (d, int(i), int(j), h, v))
        d, i, j, h, v = me; print("junta blocos, erro %.0f" % d)
        for k, (m, y, x, _) in enumerate(onde):
            if ids[k] == i: c = m[y*8:y*8+8, x*8:x*8+8]; e_ = min(((np.abs(vira(vira(T_[j][0], h, v), p, q).astype(int) - c) > 0).sum(), p, q) for p in (0, 1) for q in (0, 1)); m[y*8:y*8+8, x*8:x*8+8] = vira(vira(T_[j][0], h, v), e_[1], e_[2]); ids[k] = j
    bk = Banco(); vazio = bk.poe(np.zeros((8, 8), int))
    mA = [[bk.poe(a[y*8:y*8+8, x*8:x*8+8]) for x in range(32)] for y in range(3)]; mB = [[bk.poe(b[y*8:y*8+8, x*8:x*8+8]) for x in range(32)] for y in range(12)]; print(len(bk.b), 'blocos'); assert len(bk.b) <= 148
    mA = [[t | 0x8000 for t in l] for l in mA]; mB = [[t | (0 if som[y, x] else 0x8000) for x, t in enumerate(l)] for y, l in enumerate(mB)]      # sem prioridade = na sombra
    D = M7/"dados"; (D/"ceu_blocos.bin").write_bytes(b"".join(bk.b))
    (D/"ceu_mapa.bin").write_bytes(b"".join(int(v).to_bytes(2, "big") for l in mA + mB for v in l))
    (D/"ceu_cor.bin").write_bytes(b"".join(int(x).to_bytes(2, "big") for x in [0] + [palavra(p) for p in P]))
    print("ceu:", len(bk.b), "blocos; cores", [tuple(int(v) for v in MD[p]) for p in P])
    f = np.zeros((56, 256, 3)); sm = np.repeat(np.repeat(som, 8, 0), 8, 1)[:56]; f = np.where(sm[..., None], (MD / 14.)[np.array([0] + P)][b[:56]], (MD / 7.)[np.array([0] + P)][b[:56]]); f[32:56] = np.where(mont[32:56][..., None], (MD / 7.)[np.array([0] + P)][a], f[32:56])
    Image.fromarray((np.vstack([tela[:56] / 31, f]) * 255).astype("uint8")).resize((768, 336), 0).save(OUT/"ceu.png")

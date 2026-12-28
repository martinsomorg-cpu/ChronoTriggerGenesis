"""A neve (camada 3 que anda, misturada por cima de tudo, com quase todos os pontos da mesma cor): os flocos e o passo de cada cena, tirados da ROM -> src/neve_dados.h (src/neve.c desenha).
O cenario leva a cor que fica no ponto quase o tempo todo (cena_grande.py); os flocos, que sao o resto, vao em pecas de 32 x 32 por cima.   python ferramentas/neve.py"""
from pathlib import Path
import numpy as np
import cena_grande as G, rom

J = Path(__file__).resolve().parent.parent


def flocos(n):
    """[(linhas de 32 bits do desenho, cor na tela)], passo x, passo y, segue a camera; ou None"""
    z = rom.Cena(n)
    if len(z.camada) < 3 or not z.cabecalho[3]: return None
    G.acerta_camadas(z, n); S = G.soltas(z)
    if not z.pesos or len(z.pesos) != 1 or z.pesos[0][2] != 1. or S[2][0] == 2: return None      # so quando uma cor sozinha toma o ponto quase o tempo todo
    px = z.pixels(2)[0]; fundo = z.pesos[0][0]; u, c = np.unique(px, return_counts=True); c = c / px.size; luz = lambda v: int(z.cor[v].sum())
    if not all((px == np.roll(px, 64, a)).all() for a in (0, 1)): return None                    # nuvem: desenho grande, nao e floco
    v = max((int(v) for v in u if v != fundo and v), key=lambda v: (luz(v) > luz(fundo), luz(v)))
    if luz(v) <= luz(fundo): return None
    telas, conta = z.cabecalho[4:6]; meio = 2 if conta & 64 else 1
    z.vivas = {}; G.media(z); q = np.stack([np.bincount(z.pixels(k)[0].reshape(-1), minlength=128) for k in (0, 1)]).astype(float); q[:, ::16] = 0; q *= np.stack([c.max(1) > 8 for c in z.cork])
    chao = max((z.cork[k][i].astype(float) for k, i in np.argwhere(q >= .05 * q.sum())), key=lambda c: c.sum(), default=z.cork[0][0].astype(float))      # a mais clara das cores comuns do cenario, com a neve ja na conta
    d = (z.cor[v].astype(float) - z.cor[fundo]) / meio; m7 = lambda c: np.rint(c * 7 / 31).astype(int)
    d = tuple(int(a) for a in np.clip(np.maximum(m7(chao + d), m7(chao) + 1), 0, 7))                # a cor do floco (0 a 7): quanto ele clareia no SNES, e pelo menos um tom do Mega Drive
    # O floco daqui e opaco e o do SNES e meio transparente: com todos, a tela virava um chuvisco em quadrados (262). Ficam os tracos que somam 5% dos pontos, sorteados sempre do mesmo jeito.
    m = px[:32, :32] == v; tr = [(y, x) for y in range(32) for x in range(32) if m[y, x] and (not x or not m[y, x - 1])]; q = np.zeros_like(m)
    for i in np.random.default_rng(1).permutation(len(tr)):
        if q.sum() >= 51: break
        y, x = tr[i]
        for k in range(x, min(32, x + 2)):
            if not m[y, k]: break
            q[y, k] = True
    return tuple(int("".join("01"[int(b)] for b in l), 2) for l in q), d, S[2][1], S[2][2], int(S[2][0] == 1)


def gera():
    F, L = [], []
    for n in range(512):
        try: r = flocos(n)
        except (IndexError, KeyError, ValueError): continue
        if not r: continue
        if r[0] not in F: F.append(r[0])
        L.append((n, F.index(r[0]), *r[2:], *r[1]))
    t = "// gerado por ferramentas/neve.py: os flocos da camada 3 (32 x 32, um bit por ponto) e o passo dela em cada cena, em 1/16 de ponto\n"
    t += f"#define N_NEVE {len(L)}\nstatic const u32 neve_desenho[{max(1, len(F))}][32] = {{" + ",\n".join("{" + ",".join("0x%08X" % a for a in f) + "}" for f in F or [(0,) * 32]) + "};\n"
    t += "static const struct {u16 cena; u8 desenho; s8 px, py; u8 segue, r, g, b;} neve_cenas[N_NEVE + 1] = {" + ", ".join("{%d,%d,%d,%d,%d,%d,%d,%d}" % l for l in L) + (", " if L else "") + "{0xFFFF}};\n"
    f = J / "src/neve_dados.h"
    if not f.exists() or f.read_text("utf8") != t: f.write_text(t, "utf8", newline="\n")
    print("neve:", len(F), "desenhos;", "cenas", [l[0] for l in L])


if __name__ == "__main__": gera()

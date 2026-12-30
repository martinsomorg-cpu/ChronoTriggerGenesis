"""As caixas de fala e as janelas da luta nos oito estilos do menu Config (src/janelas_dados.c/h). Tudo sai da ROM: 20 desenhos de 8 x 8 (FF:9E10 + 640 por estilo) e
8 cores (FF:B210 + 16 por estilo), com o degrade que o SNES soma em cada linha. O estilo 0 e o mesmo que o converter.py faz. Os desenhos ficam no banco das regras da luta
(regras.h, LUTAD): desenha_caixas o abre pelo tempo de copiar. So as cores ficam na parte fixa, porque o corte da tela as le a qualquer hora.
O que se repete nao vai: do mapa da caixa, 6 colunas (as do meio voltam de 4 em 4); uma mao so, igual nos oito; e o que a barra de tempo tapa, tambem igual. A ROM tem o limite de 15 MB do Mega EverDrive X7.
As cores 1 a 4, 6 e 8 estao sempre no mesmo lugar: sao as das letras, das sombras e dos nomes apagados."""
import re
from pathlib import Path

import numpy as np
from PIL import Image

import batalha
import mistura
from cores import CLARO, MD, SOMBRA, palavra
from rom import ROM, rgb5, tiles

JOGO = Path(__file__).resolve().parent.parent
CX_A, FIXAS, PRETO2, CINZA = 80, [0, 73 * 7, 73 * 6, 73 * 5], 73, None      # CINZA: o do estilo 0, que nele a busca escolheu
COLUNAS = [0] + [1 + (x - 1 & 3) for x in range(1, 31)] + [31]
cor_md = lambda P: [int(sum(int(v) << 1 + 4 * k for k, v in enumerate(MD[c]))) for c in P]


def arte(s):
    """A caixa de fala inteira (80 x 256 cores do SNES), com a textura e o degrade"""
    t0 = 0x3F9E10 + 640 * s; idx = tiles(ROM[t0:t0 + 640], 4); pal = rgb5(np.frombuffer(ROM[0x3FB210 + 16 * s:0x3FB210 + 16 * s + 16], "<u2")); a = np.zeros((CX_A, 256), int)
    for y in range(10):
        for c in range(32):
            if y in (0, 9): b = 8 * (y > 0); t = b if c == 0 else b + 3 if c == 31 else b + (1 if c & 1 else 2)
            elif c in (0, 31): t = (4 if y & 1 else 6) + (c == 31)
            else: t = ((12, 13, 16, 17) if y & 1 else (14, 15, 18, 19))[(c - 1) & 3]
            a[y * 8:y * 8 + 8, c * 8:c * 8 + 8] = idx[t]
    return np.clip(pal[a & 7] + (8 - np.arange(CX_A) // 5)[:, None, None], 0, 31), idx, pal


def celulas(rgb):
    """As duas posicoes da caixa: em cima, alinhada aos tiles, e embaixo, 3 linhas deslocada"""
    j = np.concatenate([np.concatenate([rgb, np.zeros((8, 256, 3))]), np.concatenate([np.zeros((3, 256, 3)), rgb, np.zeros((5, 256, 3))])])
    return j.reshape(22, 8, 32, 8, 3).transpose(0, 2, 1, 3, 4).reshape(704, 64, 3).astype(int)


def paleta(cel, fixas, vezes=5):
    """Como mistura.paleta_unica, com as cores que servem a este estilo (la so entram as acinzentadas)"""
    u, i = np.unique(np.concatenate(cel), axis=0, return_inverse=True); v = u / 31; tab = (CLARO, SOMBRA)
    H = np.stack([np.bincount(x, minlength=len(u)) for x in i.reshape(-1, 64)]).astype(float); C, inv, F = np.unique(H, axis=0, return_inverse=True, return_counts=True); F = F ** .7
    peso = (C * F[:, None]).sum(0); sh = (C @ v.mean(1) / 64 < .25).astype(int); P = None; nota_cor = np.zeros(512)
    for t in tab:                           # as candidatas: as mais perto das cores que mais aparecem
        d = np.stack([mistura.erro(v - t[c]) for c in range(512)], 1)
        for k in np.argsort(-peso)[:160]: nota_cor[np.argsort(d[k])[:8]] += peso[k]
    serve = [int(c) for c in np.argsort(-nota_cor)[:72] if nota_cor[c] > 0]
    for _ in range(vezes):
        h = [(C[sh == k] * F[sh == k, None]).sum(0) for k in (0, 1)]
        nota = lambda S: sum((h[k] * mistura.custo(v, tab[k][S])[0]).sum() for k in (0, 1))
        P = list(fixas) if P is None else P
        while len(P) < 15: P.append(min((nota(P + [c]), c) for c in serve if c not in P)[1])
        a = nota(P)
        for k in range(len(fixas), 15):
            r = min((nota(P[:k] + [c] + P[k + 1:]), c) for c in serve if c not in P)
            if r[0] < a - 1e-9: a = r[0]; P[k] = r[1]
        novo = (C @ mistura.custo(v, SOMBRA[P])[0] < C @ mistura.custo(v, CLARO[P])[0]).astype(int)
        if (novo == sh).all(): break
        sh = novo
    return P, sh[np.asarray(inv).ravel()]


def caixa(s, cabe):
    """(paleta, tiles, mapa) da caixa de fala no estilo s; no maximo 'cabe' desenhos: passando disso, o mais parecido com outro sai"""
    rgb, _, _ = arte(s); cel = celulas(rgb); fixas = FIXAS + [PRETO2, CINZA]; P, sh = paleta(list(cel), fixas)
    r = P[6:]; P = FIXAS + [r[0], PRETO2, r[1], CINZA] + r[2:]                 # os lugares de sempre: 6 = quase preto, 8 = cinza
    cx = [(mistura.celula_md(x, (SOMBRA if k else CLARO)[P])[0] + 1).astype(int) for x, k in zip(cel, sh)]; banco, mapa = {}, []
    for c, k in zip(cx, sh): mapa.append((int(1 - k) << 15 | 3 << 13, banco.setdefault(c.tobytes(), len(banco))))
    T = [np.frombuffer(b, int) for b in banco]; de = list(range(len(T)))
    while len(set(de)) > cabe:
        vivos = sorted(set(de)); A = np.stack([CLARO[P][T[i] - 1] for i in vivos]); D = ((A[:, None] - A[None]) ** 2).sum((-1, -2)); D[np.arange(len(vivos)), np.arange(len(vivos))] = 1e9
        i, j = np.unravel_index(D.argmin(), D.shape); de = [vivos[i] if x == vivos[j] else x for x in de]
    vivos = sorted(set(de)); return P, np.stack([T[i] for i in vivos]).reshape(-1, 8, 8), [a | vivos.index(de[t]) for a, t in mapa], rgb


def hexas(v): return ",".join("0x%X" % x for x in v)


def longos(t): return [int("".join("%X" % v for v in l), 16) for l in np.asarray(t).reshape(-1, 8)]


def main():
    global CINZA
    pal0, tiles0, mapa0 = batalha.dados_c(); cabe = len(tiles0) // 8; codigo = lambda c: next(i for i in range(512) if cor_md([i])[0] == c)
    P0 = [codigo(c) for c in pal0[1:]]; CINZA = P0[7]; assert P0[:4] == FIXAS and P0[5] == PRETO2, "a caixa do converter.py mudou as cores fixas"
    mao = np.array(Image.open(JOGO.parent / "referencia/gabarito/mao.png")).astype(float) / 255
    deg = [[int(v) for v in l.split(",")] for l in re.findall(r"\{((?:\d,){7}\d)\}", (JOGO / "src/tela.c").read_text("utf8").split("degraus[16][8]")[1].split("};")[0])]; assert len(deg) == 16
    meia = lambda c: 0 if c == 0x222 else sum((0, 1, 1, 2, 2, 2, 3, 3)[c >> k & 7] << k for k in (1, 5, 9)); brilho = lambda p: [sum(deg[b][c >> k & 7] << k for k in (1, 5, 9)) for b in range(16) for c in p]
    pals, caixas, luta, prova, maos, tapas = [], [], [], [], set(), set()
    for s in range(8):
        if s: P, T, mapa, rgb = caixa(s, cabe); t_ = longos(T)
        else: P, t_, mapa, rgb = P0, tiles0, mapa0, arte(0)[0]
        md = [0] + cor_md(P); L = CLARO[P] @ [.3, .59, .11] + 10 * (CLARO[P].max(1) - CLARO[P].min(1) > .1); m = np.where(mao > 0, 1 + abs(mao[..., None] - L).argmin(-1), 0)
        pals += brilho(md) + brilho([0xCCC if i == 2 else 0x666 if i == 4 else meia(c) for i, c in enumerate(md)])
        assert len(t_) // 8 <= cabe; maos.add(hexas(longos(m.reshape(2, 8, 2, 8).transpose(2, 0, 1, 3)))); q = np.array(mapa).reshape(22, 32)
        assert (np.delete(q[:, COLUNAS] - q, 10, 0) == 0).all(), "o mapa da caixa nao se repete de 4 em 4 colunas"; caixas.append((hexas(t_), "{caixa_%d,{%s}}" % (s, hexas(q[:, [0, 1, 2, 3, 4, 31]].ravel()))))
        perto = lambda c: 1 + int(mistura.erro(CLARO[P] - CLARO[c]).argmin()); f, b = batalha.desenhos_janela(md, s, *(perto(P0[k - 1]) if s else k for k in (10, 11, 14))); luta.append(f); tapas.add(b)
        q = np.array(mapa).reshape(22, 32); I = np.array([[int(h, 16) for h in "%08X" % l] for l in t_]).reshape(-1, 8, 8); v = np.where((q >> 15 & 1)[..., None, None, None] == 1, CLARO[P][I[q & 0x7FF] - 1], SOMBRA[P][I[q & 0x7FF] - 1]).transpose(0, 2, 1, 3, 4).reshape(176, 256, 3)
        prova.append(np.hstack([rgb / 31, v[:80]])); print("  janela", s, "desenhos", len(t_) // 8, "cores", hexas(md[1:]))
    Image.fromarray((np.vstack(prova) * 255).astype("uint8")).save(JOGO / "out/janelas.png")
    assert len(maos) == len(tapas) == 1, "a mao ou a barra mudou de um estilo para outro"
    c = ["// Gerado por ferramentas/janelas.py: nao editar a mao.", '#include "jogo.h"', '#include "regras.h"', '#include "janelas_dados.h"', "",
         "const u16 pal_janela[8 * 512] = {%s};      // por estilo: as 16 cores em cada brilho da tela e, depois, as do clarao forte (tela.c)" % hexas(pals),
         "const u32 caixa_mao[32] LUTAD = {%s}, barra_tapa[2][9][6] LUTAD = {%s};" % (*maos, *tapas), *("static const u32 caixa_%d[%d] LUTAD = {%s};" % (s, t.count(",") + 1, t) for s, (t, _) in enumerate(caixas)),
         "const Caixa caixas[8] LUTAD = {\n%s};" % ",\n".join(m for _, m in caixas), "const Fundo fundos[8] LUTAD = {\n%s};" % ",\n".join(luta)]
    (JOGO / "src/janelas_dados.c").write_text("\n".join(c) + "\n", encoding="latin1")
    (JOGO / "src/janelas_dados.h").write_text("\n".join(["// Gerado por ferramentas/janelas.py: nao editar a mao.", "#ifndef JANELAS_DADOS_H", "#define JANELAS_DADOS_H", "extern const u16 pal_janela[8 * 512];",
        "typedef struct { const u32 *tiles; u16 mapa[22 * 6]; } Caixa;       // a caixa de fala; do mapa, as colunas 0 a 4 e a 31. Alguns estilos tem menos de N_TILES_CAIXA desenhos: o que vem depois e copiado e ninguem usa", "#define COLUNA_CAIXA(x) (!(x) ? 0 : (x) == 31 ? 5 : 1 + (((x) - 1) & 3))",
        "extern const Caixa caixas[8]; extern const u32 caixa_mao[32], barra_tapa[2][9][6];       // so com o banco das regras a vista; a mao das perguntas e o que a barra de tempo tapa (cheia e meia, vazia)",
        "typedef struct { u32 jan[9 * 6 * 8], rot[2][6][3], cheia[9][6], meia[9][6], vazia[9][6]; } Fundo;     // as janelas da luta: fundo (linhas 0 a 5, a de cima; 6 a 8, a de baixo; 6 colunas), HP e MP, barra de tempo",
        "extern const Fundo fundos[8];", "#endif"]) + "\n", encoding="latin1")
    print("janelas: os oito estilos nas falas e na luta")


if __name__ == "__main__": main()

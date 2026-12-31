"""Converte o jogo original (lido direto da ROM por rom.py) em tabelas C para o jogo.
Roda so no PC. Uso: python ferramentas/converter.py   (gera src/dados.c e src/dados.h)"""
import os, sys
if "--grupos" in sys.argv: os.environ["OPENBLAS_NUM_THREADS"] = "1"     # ajudante de converte_junto(): um processador para cada um
import re
from collections import Counter
import numpy as np
from PIL import Image
from rom import dicionario, CENAS, Cena, Personagem, ROM, Roteiro, baus_bloco, baus_rom, fala, nomes_herois, coberta, portas, rgb5, saidas, tiles, u16, copias, copias_vivas, telas_do_roteiro
from cores import CLARO, LAB_MD, MD, SOMBRA, distancias, escolhe, lab, palavra, reparte
from fichas import Ficha, Banco as fichas_banco
import aperta, portal
import bisect
import lugares
import roteiros
import numera
from types import SimpleNamespace
import perda
import json
import mistura
import luz
from roteiros import CONHECIDOS, HEROI, Traduzido, tem_luta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BASE_TILE = 16            # primeiro tile livre na VRAM (SGDK usa 0..15)
cab = ["#ifndef DADOS_H", "#define DADOS_H", "#include <genesis.h>"]


MENU = 330 * 1024                                          # o programa e os desenhos do menu moram no banco 12
BANCO_EF, EFEITOS_TEC = 13, 468 * 1024     # banco das lutas: efeitos das tecnicas (golpe_dados.py) e os sons de qualquer luta (260 KB); se passar, a montagem para em "banco13 cheio"
BANCO_REGRAS, REGRAS = 11, 316 * 1024                # as regras da luta traduzidas da ROM (regras.py: 184 KB) e a parte nossa que conversa com elas (regras.c, batalha.c). Durante a luta a vaga 3 e trocada por ele a cada quadro


FIGURAS = 2                                         # vaga (numero do banco % 4) dos desenhos da gente


class Bancos:
    """Reparte os dados das cenas pelos bancos de 512 KB do cartucho (ver cartucho.py). O banco 0 aqui quer dizer 'parte fixa'.
    Uma cena enxerga ate 4 bancos, um em cada vaga (numero do banco % 4)."""
    def __init__(self):
        self.linhas, self.uso, self.cena, self.atual = {0: ['#include "dados.h"']}, {}, None, 0
        self.minimo = 0                                     # menor lugar que serve (os mapas-mundi passam do tamanho que pedem)
        self.luta = False                                   # cena com batalha: a vaga 1 e dos efeitos das tecnicas (batalha.c, EF_BANCO), a cena nao pode por nada seu nela

    def espaco(self, n):                                    # quanto ainda cabe no banco n
        return 0x80000 - 4096 - self.uso.get(n, 0) - (EFEITOS_TEC if n == BANCO_EF else REGRAS if n == BANCO_REGRAS else MENU if n == 12 else 0)

    def novo(self):
        n = max(self.uso, default=1) + 1
        self.uso[n], self.linhas[n] = 0, ['#include "dados.h"']
        return n

    def cabe(self, n, som=False):                           # a cena atual pode usar o banco n?
        if n and n % 4 == FIGURAS: return False             # a janela 4 e das figuras, trocada a cada copia
        if self.luta and n % 4 == BANCO_EF % 4 and n != BANCO_EF: return False
        if som and self.luta and n % 4 == BANCO_REGRAS % 4: return False     # o Z80 le o som a qualquer hora, e nas lutas essa vaga e das regras boa parte do quadro
        return n == 0 or all(b == n or b % 4 != n % 4 for b in self.cena)

    def em(self, vaga, tam):
        """Banco da vaga pedida para tam bytes. Cenario na 0, desenhos na FIGURAS (trocada na hora do uso), roteiro e falas na 3. Se a cena ja usa outro banco dessa vaga, sem espaco, vai para outra."""
        for v in (vaga, 3, 1, 0):
            ja = [b for b in self.cena or () if b and b % 4 == v and v != FIGURAS]
            if v != vaga and (vaga == FIGURAS or v == 1 and self.luta): continue
            for n in ja or sorted(self.uso):
                if n and n % 4 == v and tam <= self.espaco(n):
                    if v != FIGURAS: self.cena.add(n)
                    return n
            if not ja:
                n = next(n for n in range(4 + v, 999, 4) if n not in self.uso and tam <= self.espaco(n)); self.uso[n], self.linhas[n] = 0, ['#include "dados.h"']
                if v != FIGURAS: self.cena.add(n)
                return n
        raise RuntimeError(f"nenhuma janela da cena tem {tam} bytes: {sorted(self.cena)}")

    def figura(self, tam):                                  # banco das figuras para tam bytes
        while True:
            for n in sorted(self.uso):
                if n % 4 == FIGURAS and tam <= self.espaco(n): return n
            self.novo()

    def livres(self):                                       # vagas que a cena ainda nao usa
        return 3 - len({b % 4 for b in self.cena if b})

    def escolhe(self, tam, folga=0, som=False):
        """Banco para tam bytes que a cena atual precisa enxergar. folga: espaco que precisa sobrar (o resto da cena vem depois)."""
        tam = max(tam, self.minimo)
        for _ in range(16):
            for n in sorted(self.uso, key=lambda b: (b not in self.cena, -b)):
                if self.cabe(n, som) and tam + folga <= self.espaco(n):
                    self.cena.add(n)
                    return n
            if not self.livres(): break
            self.novo()
        raise RuntimeError(f"a cena nao enxerga mais bancos: {sorted(self.cena)} usados {[self.uso.get(b) for b in sorted(self.cena)]}, faltam {tam}")


bancos = Bancos()
MESMO_ROTEIRO = {}                                   # codigo do roteiro -> banco
LUZES = []                                          # parte 13: cenas com luz por cima da gente
CUSTO, CENA_AGORA = {}, ['inicio']                  # bytes de cartucho por grupo de cenas (so para o relatorio)


def arredonda_dobro(v):
    """As cores de dobro_cN (0 a 62 por canal) na cor do Mega mais parecida para o olho: canal por canal, o cinza arroxeado das pedras virava verde (217 e 241)."""
    v = np.asarray(v, float).reshape(-1, 3); fim = v.copy(); nivel = [0, 4, 8, 13, 17, 22, 26, 31]
    for i, c in enumerate(v):
        if c[0] == 255 or not c.any(): continue
        k = int(((LAB_MD - lab(np.minimum(c, 31)[None] / 31.)[0]) ** 2).sum(1).argmin())
        fim[i] = [c[j] if MD[k][j] == 7 and c[j] > 31 else nivel[MD[k][j]] for j in range(3)]
    return fim


def poe(texto, tam=0):                                      # escreve uma declaracao no banco atual
    bancos.linhas[bancos.atual].append(texto)
    if bancos.atual:
        bancos.uso[bancos.atual] += tam
        CUSTO[CENA_AGORA[0]] = CUSTO.get(CENA_AGORA[0], 0) + tam




def poe_em(b, texto, tam):                                 # tabela que so uma cena usa: escrita junto das da parte fixa, guardada no banco b
    if not b: return poe(texto)
    bancos.linhas[0].append(texto.replace("={", f" BANCO({b})={{", 1)); bancos.uso[b] += tam; CUSTO[CENA_AGORA[0]] = CUSTO.get(CENA_AGORA[0], 0) + tam


def vetor(tipo, nome, vals, fmt="{}", dim="", alinha=0):
    vals = list(vals)
    linhas = [",".join(fmt.format(v) for v in vals[i:i + 24]) for i in range(0, len(vals), 24)]
    d = dim or f"[{len(vals)}]"
    onde = f" BANCO({bancos.atual})" if bancos.atual else ""
    if alinha: onde += f" __attribute__((aligned({alinha})))"        # uma copia para o video nao pode atravessar um pedaco de 128 KB
    poe(f"const {tipo} {nome}{d}{onde}={{\n" + ",\n".join(linhas) + "};", alinha + len(vals) * (int(tipo[1:]) // 8) + 2)
    cab.append(f"extern const {tipo} {nome}{d};")


def longos(idx):          # [n, 8, 8] indices -> 8 longos por tile
    a = np.asarray(idx).reshape(-1, 8).astype(np.int64)
    return [int(v) for v in (a << np.arange(28, -4, -4)).sum(1)]


def luz_apagada(d, q):
    """As vagas 'q' sao luzes da camada 3 somadas ao cenario, numa cena com facho (FE ou FF 9x)? Entao a cor de cada uma SEM a luz: enquanto a janela esta ligada o SNES so soma a camada 3 dentro dela
    (80: as luzinhas da Feira ficam apagadas ate o FF 9C) [CERTO: medido no SNES, 27/12]. Senao, None."""
    soma, peso = np.zeros((len(q), 3)), np.zeros(len(q)); luz = np.zeros(len(q))
    for c in d.cs:
        cm = Roteiro(c.z.roteiro).cmd.values()
        if c.z.solta or c.z.pesos or not cena_grande.video(c.z)[0] >> 4 & 4 or not any(i[0] == 0xFE or i[0] == 0xFF and 0x90 <= i[1] < 0xA0 for i in cm): continue
        cena_grande.VIVAS.clear(); cena_grande._VIVA.clear(); com, C = [], cena_grande.Cena
        class SemLuz(C):
            def __init__(s, *a): super().__init__(*a); s.t3 = np.zeros_like(s.t3)
        try:
            for K in (C, SemLuz): cena_grande.Cena = K; x = cena_grande.celulas(c.n, copias_vivas(c.n), baus=[tuple(b) for b in c.baus]); com.append(x.a[:, 0])
        finally: cena_grande.Cena = C
        w = np.asarray(c.mapa).reshape(2, -1); t, e = cena_grande.peca(w[0]), w[0] >> 11 & 3; T = np.asarray(d.tiles)[t, 0].copy()
        if len(T) != len(com[1]): continue
        T[e & 1 > 0] = T[e & 1 > 0][:, :, ::-1]; T[e & 2 > 0] = T[e & 2 > 0][:, ::-1]; T = T.reshape(-1, 64); sombra = (w[0] | w[1]) & 0x8000 == 0
        for n, (p, j) in enumerate(q):
            m = (T == j + 1) & ((w[0] >> 13 & 3) == p)[:, None]
            for so in (0, 1):
                v = com[1][m & (sombra == so)[:, None]]; peso[n] += len(v); v = v[(v > 0) & (v < cena_grande.VIVO)]; luz[n] += len(v); soma[n] += (cena_grande.rgb_de(v) * (1 + so)).sum(0)
    if not peso.sum() or (luz < .5 * peso).any() or not luz.all(): return None
    return [int(cena_grande.perto_md(int(np.minimum(31, np.rint(s / k)).astype(int) @ [1, 32, 1024]))) for s, k in zip(soma, luz)]


def repouso(d):
    """A cor de cada vaga viva enquanto as luzes estao apagadas (luz_apagada), para o fino.mancha: {(paleta, posicao): cor}"""
    guarda = list(cena_grande.VIVAS), dict(cena_grande._VIVA); r = {}; fundos = {ch for c in d.cs for ch in c.z.fundo_cor}
    for ch in sorted({c for c, _ in d.vivas.values()} - fundos, key=repr):
        if ch[0]: q = sorted(i for i, (c, _) in d.vivas.items() if c == ch); r.update(zip(q, luz_apagada(d, q) or ()))
    cena_grande.VIVAS[:] = guarda[0]; cena_grande._VIVA.clear(); cena_grande._VIVA.update(guarda[1])      # a conta de cima monta as cenas de novo e troca as cores vivas desta conversao
    return r


def compasso_gira(c, ch):                             # as cores deste compasso so giram (tipos 2 e 3)? A copia da ROM (1 e 8) desfaz um 2E terminado, o giro nao
    pal, w, T = cena_grande.ROM[cena_grande.CENAS + c.n * 14 + 3], lambda a: cena_grande.ROM[a] | cena_grande.ROM[a + 1] << 8, []
    if pal >= 88: return False
    p = 0x3DFA77 + w(0x3DF9C7 + 2 * pal)
    for reg in range(6):
        t, u = cena_grande.ROM[p] >> 4, cena_grande.ROM[p] & 15
        if not t: p += 1; continue
        n, cada = cena_grande.ROM[p + 2:p + 4]
        if (cada, n + 1 if t in (2, 3) else u + 1) == tuple(ch[:2]) and (len(ch) < 4 or ch[3] == reg): T.append(t in (2, 3))
        p += 4 if t in (2, 3) else 7 if t == 1 else 8 + u
    return bool(T) and all(T)


cor_md = lambda pal: [0] + [palavra(k) for k in pal] + [0] * (15 - len(pal))

# ---------------------------------------------------------------- cenarios (32x29 tiles, como a tela do SNES)
# A luz da janela, do lampiao e do fogao e uma camada somada por cima: ja vai somada nas cores.
LC, LL = 32, 29
FUNDO = 3 | 1 << 5 | 1 << 10


def plano(cena, k, col, lin, troca, luz):
    """Cores (RGB de 5 bits, -1 = transparente) e prioridade de cada tile de uma camada."""
    px, pr = cena.pixels(k)
    px, pr = px.copy(), pr.copy()
    if troca:
        for (x0, y0, x1, y1, xd, yd) in troca:
            for m in (px, pr):
                m[yd * 16:(yd + y1 - y0 + 1) * 16, xd * 16:(xd + x1 - x0 + 1) * 16] = \
                    m[y0 * 16:(y1 + 1) * 16, x0 * 16:(x1 + 1) * 16].copy()
    corta = lambda m: m[lin * 8:(lin + LL) * 8, col * 8:(col + LC) * 8]
    px, pr = corta(px), corta(pr)
    c = cena.cor[px] + 0
    if luz is not None:
        l3, _ = cena.pixels(2)
        l3 = np.roll(l3, (-luz[1], -luz[0]), (0, 1))
        l3 = corta(l3)
        c = np.minimum(31, c + cena.cor[l3] * (l3 > 0)[..., None])
    c = np.where((px > 0)[..., None], c, -1)
    em = lambda m: m.reshape(LL, 8, LC, 8, -1).transpose(0, 2, 1, 3, 4).reshape(LL * LC, 8, 8, -1)
    return em(c), em(pr)[:, 0, 0, 0]


def cenario(nome, cena, col, lin, estados, fixas, mesma=None):
    """Sem pontilhado: cada celula usa a cor normal ou o modo de sombra do Mega Drive.
    Como o bit de prioridade passa a escolher claro ou sombra, quem cobre os personagens sai na tabela 'frente'
    (bit 0 = camada A, bit 1 = camada B) e o jogo poe essas celulas por cima deles como sprites.
    mesma: (x0, y0, x1, y1) em tiles da camada 1 que devem ficar no claro e numa paleta so (viram um personagem, como o cobertor)."""
    As, Bs, fs = [], [], []
    for t, luz in estados:
        (a, pa), (b, pb) = [plano(cena, k, col, lin, t, luz) for k in (0, 1)]
        a, b = [np.where(c[..., 0] < 0, -1, c[..., 0] | c[..., 1] << 5 | c[..., 2] << 10) for c in (a, b)]
        tro = (pb == 1) & (pa == 0)                         # no SNES esse fundo passa na frente da outra camada
        a, b = np.where(tro[:, None, None], b, a), np.where(tro[:, None, None], a, b)
        f = np.where(tro | (pa == 1), 1, 0) | np.where((pa == 1) & (pb == 1), 2, 0)
        As.append(a), Bs.append(np.where((a >= 0) & ~((f & 2) > 0)[:, None, None], -1, b)), fs.append(f)
    A, B, f = np.concatenate(As), np.concatenate(Bs), np.concatenate(fs)
    f &= np.where((A >= 0).any((1, 2)), 3, 2) & np.where((B >= 0).any((1, 2)), 3, 1)
    u = np.unique(np.concatenate([A.ravel(), B.ravel()]))
    u = u[u >= 0]
    rgb = np.stack([u & 31, u >> 5 & 31, u >> 10], -1)
    H = [np.stack([np.bincount(np.searchsorted(u, c[c >= 0]), minlength=len(u)) for c in X]).astype(float) for X in (A, B)]
    w = np.maximum(1, (H[0] + H[1]).sum(0)) ** -.12          # cores raras (flores, aro do prato) tambem contam
    w[u == FUNDO] = 1                                       # o escuro em volta dos comodos sai sempre no tom reservado (ver reparte)
    junto = np.zeros((len(estados), LL, LC), bool)
    if mesma:
        junto[:, mesma[1] - lin:mesma[3] - lin, mesma[0] - col:mesma[2] - col] = True
    junto = junto.ravel()
    pal, sh, pa, pb, erro = reparte(H[0] * w, H[1] * w, rgb, fixas, junto, (len(estados), LL, LC))
    # Nos sprites a cor 14 ignora a sombra. Celula na sombra que passa na frente vira sprite, entao nao pode usar essa cor:
    # a posicao 14 fica com a cor menos usada nessas celulas, e quem sobrar vai para a segunda mais parecida.
    ds = distancias(rgb, True)
    for p in (0, 1):
        pal[p] = list(pal[p]) + [0] * (15 - len(pal[p]))
        uso = np.zeros(15)
        for h, q, bit in ((H[0], pa, 1), (H[1], pb, 2)):
            k = (sh == 1) & ((f & bit) > 0) & (q == p)
            uso += np.bincount(ds[:, pal[p]].argmin(1), weights=h[k].sum(0), minlength=15)
        m = int(uso.argmin())
        pal[p][13], pal[p][m] = pal[p][m], pal[p][13]
    vetor("u16", f"pal_{nome}", cor_md(pal[0]) + cor_md(pal[1]), "0x{:X}")
    lut = [[1 + distancias(rgb, s)[:, p].argmin(1) for p in pal] for s in (False, True)]
    sem14 = [1 + (ds[:, p] + 1e9 * (np.arange(len(p)) == 13)).argmin(1) for p in pal]
    banco, mapa, finais = {np.zeros((8, 8), int).tobytes(): 0}, [], []
    N = LL * LC
    for e in range(len(estados)):
        for X, P in ((A, pa), (B, pb)):
            for i in range(e * N, e * N + N):
                d = int(P[i])
                t = np.where(X[i] < 0, 0, (sem14 if sh[i] and f[i] else lut[sh[i]])[d][np.searchsorted(u, np.maximum(X[i], u[0]))])
                finais.append(t)
                for flip in range(4):                       # aproveita tiles espelhados
                    v = t[::-1] if flip & 2 else t
                    v = v[:, ::-1] if flip & 1 else v
                    n = banco.get(v.astype(int).tobytes())
                    if n is not None:
                        break
                else:
                    flip, n = 0, banco.setdefault(t.astype(int).tobytes(), len(banco))
                mapa.append(int(1 - sh[i]) << 15 | (d << 13 | (flip >> 1) << 12 | (flip & 1) << 11 | (n + BASE_TILE) if n else 0))
    vetor("u32", f"tiles_{nome}", longos(np.array([np.frombuffer(b, int).reshape(8, 8) for b in banco])), "0x{:X}")
    vetor("u16", f"mapa_{nome}", mapa, "0x{:X}")
    vetor("u8", f"frente_{nome}", f)
    cab.append(f"#define N_TILES_{nome.upper()} {len(banco)}")
    print(nome, "tiles", len(banco), "diferenca media %.1f" % erro, "na sombra %d%%" % (100 * sh.mean()))
    # folha de conferencia: original em cima, convertido embaixo (out/cores_<nome>.png)
    ver = []
    for e in range(len(estados)):
        k = slice(e * N, e * N + N)
        o = np.where(A[k] >= 0, A[k], np.maximum(B[k], 0))
        m, fa, fb = np.zeros((N, 8, 8, 3)), np.array(finais[2 * e * N:(2 * e + 1) * N]), np.array(finais[(2 * e + 1) * N:(2 * e + 2) * N])
        for X, P in ((fb, pb[k]), (fa, pa[k])):
            for i in range(N):
                tom = np.vstack([[0, 0, 0], (SOMBRA if sh[k][i] else CLARO)[pal[P[i]]]])
                m[i] = np.where((X[i] > 0)[..., None], tom[X[i]], m[i])
        ver.append([c.reshape(LL, LC, 8, 8, 3).transpose(0, 2, 1, 3, 4).reshape(LL * 8, LC * 8, 3) for c in (np.stack([o & 31, o >> 5 & 31, o >> 10], -1) / 31, m)])
    if "--grupos" not in sys.argv: Image.fromarray((np.vstack([np.hstack([v[j] for v in ver]) for j in (0, 1)]) * 255).astype("uint8")).save(RAIZ / f"out/cores_{nome}.png")
    tela1 = np.array(finais[:N]).reshape(LL, LC, 8, 8).transpose(0, 2, 1, 3).reshape(LL * 8, LC * 8)
    return len(banco), tela1, int(pa[junto][0]) if mesma else 0


# ---------------------------------------------------------------- personagens
cab.append("""typedef struct {const u32 *tiles; const u16 *quadros, *dados; const u8 *seq, *dur; u16 passos, pedacos; u8 banco;} Ficha;      // tiles: um desenho so para o jogo inteiro, nos bancos das figuras (janela 4, aberta na copia); banco 0 = pronta, num banco da propria cena
typedef struct {const Ficha *ficha; const u8 *cores; u8 pal, portal;} Elenco;     // portal: o redemoinho, com o fundo escuro na cor 13 (ferramentas/portal.py)
typedef struct {const u8 *codigo; const u16 *funcoes; u8 objetos, crono;} Roteiro;
typedef struct {u8 x, y, larg, alt; u16 cena; u8 dir, desvio, px, py;} Saida;
typedef struct {u16 passos[8]; const u32 *dados; u8 quadro[8], num, de, n, caixa[4];} AnimaCena;     // desenhos do cenario que se mexem: um registro do SNES (cena_grande.animacoes)
typedef struct {const u8 *vagas; const u16 *cores; u8 cada, estados, n;} CorViva;      // cores do cenario que mudam sozinhas, por compasso (cena_grande.cores_vivas)
typedef struct {u8 x, y, w, h; u16 de; u8 cheia, nada;} AreaCena;      // pedaco do mapa que o roteiro muda (remendos.py), em blocos; de: onde comeca a lista de linhas dela em 'remendos' (desenho por desenho; cada uma diz onde esta a linha)
typedef struct {const u16 *trechos, *mapa, *linhas, *desenhos; u16 n, alt; u8 modo; s8 px, py; u8 bit; const u8 *trocas;} CamadaSolta;      // camada que anda sozinha no plano de tras (cena_grande.py): mapa de 64 x alt celulas; modo: 0 = solta, 1 = segue a camera, 2 = metade dela
typedef struct {const CamadaSolta *solta; const AreaCena *areas; const u16 *remendos; const u8 *copias; u16 n_areas; const CorViva *vivas; const u8 *metas; u16 cobre_de; const u16 *lugar; const AnimaCena *anima; const u8 *receitas; const u32 *ingredientes, *prontas; const u16 *quatro; const u8 *tab_par, *tab_cor, *tab_luz; const u8 *fonte3; const u16 *mapas, *indice, *pecas, *blocos, *metades; u16 alt_b, larg, alt, topo; u8 n_par, folga, muitas, banco_f, esq, dir, cima, fim, n_anima, n_vivas, volta; const u32 *tintas; const u8 *dobro, *claro;} Rola;     // cenario com rolagem (cena_grande.py)
typedef struct {u16 numero, n_tiles; const u32 *tiles; const u16 *mapa; const u8 *frente; const u16 *pal, *pal_gente; s16 cam_x, cam_y;
    const u8 *colisao, *col_tab; u8 larg, alt; const Roteiro *roteiro; const Elenco *elenco; const Saida *saidas; u8 n_saidas; const u16 *falas; u8 bancos[4]; const Rola *rola; u8 musica, col_est, lim[4];} Cena;     // musica: a do cabecalho da cena no original (255 = continua a que toca)
#define BANCO(n) __attribute__((section(".banco" #n)))""")


def quadro(p, f):
    return {k: v for k, v in p.quadro(f).items() if v < 13}


guardados = {}


def vetor_unico(tipo, nome, dados, fmt=None):
    """Como vetor(), mas o que ja esta igual no mesmo banco (cenas do mesmo mapa) nao entra de novo."""
    dados = [int(v) for v in dados]; k = (bancos.atual, tipo, tuple(dados))
    if k in guardados: cab.append(f"#define {nome} {guardados[k]}")
    else: guardados[k] = nome; vetor(tipo, nome, dados, *([fmt] if fmt else []))


fichas, FICHAS = {}, []


def ficha(p, nome=None, desenhos=None, lut=None):
    """Guarda o conjunto de graficos, uma vez so para o jogo inteiro, e devolve o nome dele: os desenhos e as listas de quadros num banco das figuras."""
    k = nome or (p.graf, p.mont, p.an) + ((tuple(lut),) if lut is not None else ())
    if k not in fichas:
        f, n = Ficha(p, desenhos, lut), sum(map(len, fichas.values())); fichas[k] = [(f"ficha_{n}", f, 0)]; f.vira = lut is None; FICHAS.append((n, f))      # os desenhos entram no fim, em emite_fichas()
        antes = bancos.atual; bancos.atual = 0; vetor_unico("u8", f"fseq_{n}", f.seq); vetor_unico("u8", f"fdur_{n}", f.dur); cab.append(f"extern const Ficha ficha_{n};"); bancos.atual = antes
    return fichas[k][0][0]


def trechos(ws):
    """Pedacos seguidos do conjunto (n, n + 1, ...) com o mesmo espelho viram uma palavra: 3 bits de cima = quantos vem depois do primeiro (coze.s, pinta_pecas)."""
    r = []
    for w in ws:
        if r and r[-1] >> 13 < 7 and (r[-1] & 0x1FFF) + (r[-1] >> 13) + 1 == w and w & 0x7FF: r[-1] += 0x2000
        else: r.append(w)
    return r


class Posto(dict):
    """Numero do pedaco na lista comum; so entra na lista quando um quadro que fica o pede."""
    def __init__(self, b, lista): self.b, self.lista = b, lista
    def __missing__(self, k): self[k] = v = self.b.poe(self.lista[k]); return v
SEM_USO = [0]
def emite_fichas():
    """Conjuntos que tem desenhos em comum (o mesmo boneco com outros movimentos, por exemplo) dividem uma lista de desenhos, ate 2.048 por lista."""
    lotes = []
    for n, f in sorted(FICHAS, key=lambda x: -len(x[1].banco.lista)):
        meus = [min(v.tobytes() for v in ((t, t[:, ::-1], t[::-1], t[::-1, ::-1]) if f.vira else (t,))) for t in f.banco.lista]; m = set(meus); melhor = max(lotes, key=lambda L: len(L["q"] & m) if L["vira"] == f.vira and len(L["q"] | m) <= 2000 else -1, default=None)
        if melhor is None or melhor["vira"] != f.vira or len(melhor["q"] | m) > 2000 or len(melhor["q"] & m) < 8: melhor = dict(vira=f.vira, q=set(), fs=[]); lotes.append(melhor)
        melhor["q"] |= m; melhor["fs"].append((n, f))
    antes = bancos.atual; soma = 0
    for L in lotes:
        b, partes, vistos = fichas_banco(espelho=L["vira"]), [], {}
        for n, f in L["fs"]:
            para = Posto(b, f.banco.lista); dados, inicio, ja = [], [], {}
            # fica no cartucho o que alguma animacao do conjunto ou algum roteiro (AC) mostra; os herois ficam inteiros. O resto o jogo do SNES tem e nunca usa
            uso = POSES.get(f"ficha_{n}"); uso = None if uso is None or None in uso else uso | {int(v) for v in f.seq if v != 255} | {0}
            for nq, i in enumerate(f.inicio):
                if uso is not None and nq not in uso: inicio.append(0); SEM_USO[0] += 1; continue
                s, q = f.dados[i] >> 8, f.dados[i] & 255; assert q <= 96, f"figura {n}, quadro {nq}: {q} desenhos, e a montagem so tem lugar para 96 (objetos.c, ANTES)"; w = [para[v & 0x7FF] ^ v & 0x1800 if v & 0x7FF else 0 for v in f.dados[i + 3 + 2 * s:i + 3 + 2 * s + q]]; w = tuple(f.dados[i:i + 3 + 2 * s] + trechos(w))
                if w not in ja: ja[w] = len(dados); dados += w
                inicio.append(ja[w])
            while uso is not None and len(inicio) > 128 and not inicio[-1] and len(inicio) - 1 not in uso: inicio.pop()      # a ponta da tabela so de quadros que ninguem mostra (a 201 tem 5.124)
            partes.append((n, f, inicio, dados))
        bancos.atual = k = bancos.figura(len(b.lista) * 32 + sum(2 * len(i) + 2 * len(d) + 8 for _, _, i, d in partes) + 64); t = L["fs"][0][0]; soma += len(b.lista) * 32
        vetor("u32", f"ftiles_{t}", longos(np.array(b.lista)), "0x{:X}")
        for n, f, inicio, dados in partes:
            bancos.atual = k; vetor_unico("u16", f"fquad_{n}", inicio); vetor_unico("u16", f"fdados_{n}", dados, "0x{:X}"); bancos.atual = 0
            poe(f"const Ficha ficha_{n}={{ftiles_{t},fquad_{n},fdados_{n},fseq_{n},fdur_{n},{len(f.dur)},{f.max_pedacos},{k}}};")
    bancos.atual = antes; print("gente:", SEM_USO[0], "quadros que nenhuma animacao nem roteiro mostra ficaram fora;", len(FICHAS), "conjuntos em", len(lotes), "listas de desenhos,", soma >> 10, "KB")


def ficha_pronta(p, cores):
    """Como ficha(), mas cada quadro ja sai inteiro e nas cores da cena: o jogo so copia. Gasta um pouco mais de cartucho e quase nada de tempo."""
    k = ("pronta", p.graf, p.mont, p.an, tuple(cores))
    copias = fichas.setdefault(k, [])
    for nome_f, f, b in copias:
        if bancos.cabe(b) and (b == 0 or b in bancos.cena or bancos.livres() >= 2):       # guarda vaga para os dados da propria cena
            bancos.cena.add(b)
            return nome_f
    f, n, lut = copias[0][1] if copias else Ficha(p), sum(map(len, fichas.values())), np.array(list(cores) + [0] * 16)[:16]
    todos, onde, dados, inicio = [], {}, [], []
    for i in f.inicio:
        s, q = f.dados[i] >> 8, f.dados[i] & 255
        ws = tuple(f.dados[i + 3 + 2 * s:i + 3 + 2 * s + q])
        if ws not in onde:
            onde[ws] = len(todos)
            for w in ws:
                t = f.banco.lista[w & 0x7FF]
                t = t[:, ::-1] if w & 0x800 else t
                todos.append(lut[t[::-1] if w & 0x1000 else t])
        inicio.append(len(dados))
        dados += f.dados[i:i + 3 + 2 * s] + [onde[ws]]
    antes = bancos.atual
    bancos.atual = bancos.escolhe(len(todos) * 32 + (len(dados) + len(inicio)) * 2 + len(f.seq) + len(f.dur) + 64)
    copias.append((f"ficha_{n}", f, bancos.atual))
    vetor("u32", f"ftiles_{n}", longos(np.array(todos or [np.zeros((8, 8), int)])), "0x{:X}")
    vetor("u16", f"fquad_{n}", inicio)
    vetor("u16", f"fdados_{n}", dados, "0x{:X}")
    vetor("u8", f"fseq_{n}", f.seq)
    vetor("u8", f"fdur_{n}", f.dur)
    bancos.atual = antes
    poe(f"const Ficha ficha_{n}={{ftiles_{n},fquad_{n},fdados_{n},fseq_{n},fdur_{n},{len(f.dur)},{f.max_pedacos},0}};")
    cab.append(f"extern const Ficha ficha_{n};")
    return copias[-1][0]


def paleta_de(nome, grupo, vagas=15):
    """Uma paleta para varios personagens. grupo: (nome, personagem, quadros usados)."""
    cs = np.concatenate([p.cor[:13] for _, p, _ in grupo])
    h = np.zeros(len(cs))
    for i, (_, p, fs) in enumerate(grupo):
        g = np.zeros(13)
        for f in fs:
            for v in quadro(p, f).values():
                g[v] += 1
        g[0] = 0
        h[i * 13:i * 13 + 13] = g / g.sum()
    D = distancias(cs)
    pal = escolhe(h, D, vagas)
    vetor("u16", nome, cor_md(pal), "0x{:X}")
    print(nome, "cores", len(pal), "diferenca media %.1f" % (h @ D[:, pal].min(1) / h.sum()) ** .5)
    return pal, [[0] + [int(v) + 1 for v in D[i * 13 + 1:i * 13 + 13, pal].argmin(1)] for i in range(len(grupo))]


crono, mae, gato = Personagem(0, 0), Personagem(1, 37), Personagem(1, 59)
pal_crono, (lc,) = paleta_de("pal_crono", [("crono", crono, list(range(34)) + [121, 122, 159, 160, 161, 162, 163, 164])], 13)        # 14 e 15 desta paleta sao comandos de luz e sombra nos sprites
pal_gente, (lm, lg) = paleta_de("pal_gente", [("mae", mae, range(21)), ("gato", gato, range(22))])
FIXAS = [pal_gente, pal_crono]                             # o cenario tambem pode usar as cores deles
quarto, casa = Cena(2), Cena(1)
bancos.cena = set()
bancos.atual = bancos.escolhe(60000)
if "--grupos" not in sys.argv:                              # o ajudante de converte_junto() so faz o grupo dele: 17 segundos a menos em cada um
    n1, tela_quarto, pal_cob = cenario("quarto", quarto, 32, 2, [(None, None), ([(51, 50, 59, 60, 19, 2)], (304, 272))], FIXAS, (51, 15, 55, 18))
    n2, _, _ = cenario("cozinha", casa, 0, 0, [(None, (0, 0))], FIXAS)
bancos.atual = 0

# ---------------------------------------------------------------- cenas com rolagem e as vizinhas delas: cores proprias para o cenario e para a gente
import hashlib, pickle
import cena_grande, fino, reaviva
LUZ = {}                                                # cenas com luz presa a tela (luz_presa.py)
HEROIS = {0x57: 0, 0x5C: 1, 0x62: 2}                       # quem pode estar no grupo ate aqui
CORES_CENA = dict(AREA=.7, CROMA=1., MEDIA=8., TEXTURA=3., seed=16)     # busca de 15/12/2026: erro 13,2 contra 14,8; o chao da Feira deixou de puxar para o verde
OUTRAS = (dict(AREA=1., sementes=16), dict(AREA=1., RARO=0., sementes=16), dict(AREA=1., RARO=0., MEDIA=3., sementes=16), dict(MEDIA=3., TEXTURA=6., sementes=16))      # so para a cena que nao passa na primeira (perda.py)


PESO_HEROI = {1: 3., 4: 3.}                                 # a Marle e o Frog tem as cores mais longe das dos outros


def herois_de(n):
    """Os herois (sem o Crono, que tem a paleta dele) que podem estar no grupo na cena n."""
    from cenas_feitas import PRONTAS
    if n in CATEDRAL: return [2, 4]
    if n in COM_FROG: return [1, 2, 4]
    if n in PRONTAS: return [1, 2]
    cs = list(Roteiro(Cena(n).roteiro).cmd.values())
    return sorted(({HEROI[i[0]] for i in cs if i[0] in HEROI} | {i[1] for i in cs if i[0] == 0x80 and i[1] < 7}) - {0}) or [1, 2]      # 80 n: o heroi n, se estiver no grupo


def pessoas(nums):
    """Quem aparece nas cenas, com o peso de cada cor."""
    ps = {}
    for n in nums:                                          # os herois que podem estar no grupo ali: AUSENTES e COM_FROG nas primeiras cenas da historia; nas outras, os que o roteiro carrega
        for h in herois_de(n): ps[0, h] = PESO_HEROI.get(h, 1.)
    for n in nums:
        for i in Roteiro(Cena(n).roteiro).cmd.values():
            if i[0] in (0x81, 0x82, 0x83):
                ps[{0x81: 0, 0x82: 1, 0x83: 2}[i[0]], i[1]] = PESO_GENTE.get((i[1], i[0]), 1.)
    return ps


# Redemoinho do portal (NPC 87 e 88, cenas 8 e 113): no SNES e um degrade de 9 azuis que gira (paleta 2 dos sprites, medido em
# out/snes_portal.txt). Com peso normal ele ficava com as cores do cenario e saia azul claro com manchas bege (15/12/2026, o autor
# achou o portal feio). Peso alto e lugar garantido na paleta da gente.
PESO_GENTE = {(87, 0x82): 2.5, (88, 0x82): 2.5}
FICA_GENTE = {(1, 87), (1, 88)}


def mede_gente(ps):
    cs, hs = [], []
    for (t, n), w in ps.items():
        p = Personagem(t, n); g = np.zeros(13)
        for f in range(min(24, len(p.quadros))):
            for v in quadro(p, f).values():
                g[v] += 1
        g[0] = 0
        cs.append(p.cor[:13]), hs.append(w * g / max(1, g.sum()))
    return np.stack(cs), np.stack(hs)




TROCA_LUZ = .7                                              # quem entra na luz ou na sombra so muda de linha de cores se o erro medio cair 30% ou mais
def com_desenho(p, D, pals, h, pal):
    """A paleta escolhida pela cor media pode apagar o desenho: o cogumelo da floresta (inimigo 5E) ficava com 3 cores e sem sombra. Se ela perde quase metade do contraste entre pontos vizinhos,
    vale a que guarda o desenho, desde que tenha mais cores e perca bem menos (cinco casos no jogo; vistos ao lado do SNES em 28/12/2026)."""
    from cores import LAB_MD, lab
    h = h / max(1e-9, h.sum()); usa = [i for i in range(1, 13) if h[i] > .01]; de = lambda k: np.array(pals[k])[D[:, pals[k]].argmin(1)]; quantas = lambda k: len({int(v) for v in de(k)[usa]})
    if quantas(pal) > 4 or len({tuple(p.cor[i]) for i in usa}) < 6: return pal
    A = np.zeros((13, 13))
    for f in range(min(40, len(p.quadros))):
        q = quadro(p, f)
        for (x, y), v in q.items():
            for u in (q.get((x + 1, y), 0), q.get((x, y + 1), 0)):
                if u and v and u != v: A[u, v] += 1; A[v, u] += 1
    longe = lambda L: ((L[:, None] - L[None]) ** 2).sum(-1) ** .5; d = longe(lab(np.asarray(p.cor[:13]) / 31)); perde = lambda k: float((A * np.maximum(0, d - longe(LAB_MD[de(k)]))).sum() / max(1e-9, (A * d).sum()))
    if perde(pal) < .45: return pal
    b = min((k for k in range(4) if len(pals[k])), key=lambda k: h @ D[:, pals[k]].min(1) + (30 * perde(k)) ** 2)
    if quantas(b) <= quantas(pal) or perde(b) > .6 * perde(pal): return pal
    print("  desenho guardado:", (p.tipo, p.n) if hasattr(p, "tipo") else "", "paleta", pal, "->", b, "contraste perdido %.2f -> %.2f, cores %d -> %d" % (perde(pal), perde(b), quantas(pal), quantas(b))); return b


def arquivo_grupo(nums):
    """Onde fica guardada a conversao do grupo: o nome muda quando muda algo que ela usa."""
    fonte = b"".join((RAIZ / "ferramentas" / f).read_bytes() for f in ("cena_grande.py", "remendos.py", "refina.py", "reaviva.py", "fita.py", "cores.py", "perda.py", "aperta.py", "lugares.py", "relevo.py")); import revisa; fonte += (RAIZ / "ferramentas/revisa.py").read_bytes() if revisa.CENAS & set(nums) else b""
    ps = pessoas(nums)
    return RAIZ / ("out/grupo_" + "_".join(map(str, nums)) + "_" + hashlib.md5(fonte + (repr((sorted(ps.items()), [copias(n) for n in nums], sorted(CORES_CENA.items()))) + (repr([baus_bloco(n) for n in nums]) if any(baus_bloco(n) for n in nums) else "") + (repr([portas(n) for n in nums]) if any(portas(n) for n in nums) else "")).encode()).hexdigest()[:8] + ".pkl")



def quem_tinta(z, i):
    """cena_grande.quem_tinta, com a gente da cena repartida: o SNES da as paletas 0 a 4 na ordem em que cada fonte de cor aparece (C0:721C). O comando que so alcanca as primeiras
    muda a gente se elas sao metade ou mais das fontes da cena; senao fica como esta, porque aqui todos dividem as mesmas cores (415: so a 0 e a 1, e ninguem do palacio muda)."""
    q, vagas = cena_grande.quem_tinta(i), min(5, (i[2] + i[3] + 2 - 0x80) // 16)
    if not q & 1 or vagas >= 5: return q
    fontes = {Personagem(c[0] - 0x81, c[1]).cor[:16].tobytes() for c in Roteiro(z.roteiro).cmd.values() if c[0] in (0x82, 0x83)}
    return q if 2 * vagas >= min(5, len(fontes)) else q & ~1

def arquivo_conta(nums):
    """Onde fica guardada a numeracao do grupo (numera.py)."""
    a = arquivo_grupo(nums); return a.with_name(a.name.replace("grupo_", "conta_").replace(".pkl", "_" + hashlib.md5((RAIZ / "ferramentas/numera.py").read_bytes()).hexdigest()[:6] + ".pkl"))


def grupo_numerado(nums):
    """grupo_cenas() com os lugares na memoria de video repartidos de modo que o numero do desenho diga o lugar."""
    d, arq = grupo_cenas(nums), arquivo_conta(nums)
    for c in d.cs: c.lugar_velho = c.lugar
    if arq.exists() and arq.stat().st_mtime >= arquivo_grupo(nums).stat().st_mtime - 1:      # grupo refeito com o mesmo nome: a conta velha nao serve
        d.conta, d.conta_an, qual, lugs = pickle.loads(arq.read_bytes())
        for c, (l, k) in zip(d.cs, qual): c.lugar, c.conta = lugs[l], k
        return d
    numera.numera(d); lugs = {}
    qual = [(lugs.setdefault(np.asarray(c.lugar).tobytes(), len(lugs)), c.conta) for c in d.cs]
    arq.write_bytes(pickle.dumps((d.conta, d.conta_an, qual, [np.frombuffer(b, np.asarray(d.cs[0].lugar).dtype) for b in lugs]))); return d


def na_volta(d, c, K=12):
    """cena_grande.imagem com a cor que pisca na media da volta. [CERTO, medido na 80] No primeiro estado as luzes sao cinza-escuras: a nota reprovava a dosagem certa por causa delas e a tenda azul saia roxa."""
    from cores import CLARO, SOMBRA
    t = np.zeros((2, 4, 16, 3)); w0 = np.asarray(c.mapa).reshape(2, c.h, c.w)
    for p, x in enumerate(d.pal): t[0, p, 1:len(x) + 1], t[1, p, 1:len(x) + 1] = CLARO[x], SOMBRA[x]
    for (p, j), (_, o) in d.vivas.items():
        q = [o[k * len(o) // K] for k in range(K)]; t[0, p, j + 1], t[1, p, j + 1] = CLARO[q].mean(0), SOMBRA[q].mean(0)
    s = np.broadcast_to(((w0[0] | w0[1]) & 0x8000 == 0)[..., None, None], (c.h, c.w, 8, 8)).astype(int); fim = np.zeros((c.h, c.w, 8, 8, 3))
    for w in (w0[1], w0[0]):
        x = d.tiles[cena_grande.peca(w), 0]; x = np.where((w >> 11 & 1)[..., None, None] > 0, x[..., ::-1], x); x = np.where((w >> 12 & 1)[..., None, None] > 0, x[..., ::-1, :], x)
        p = np.broadcast_to((w >> 13 & 3)[..., None, None], x.shape); fim = np.where((x > 0)[..., None], t[s, p, x], fim)
    v = np.where(c.a[:, 0] > 0, c.a[:, 0], c.b[:, 0]).reshape(c.h, c.w, 8, 8); r = cena_grande.rgb_de(v).astype(float)
    for i, (_, e) in enumerate(cena_grande.VIVAS): r[v == cena_grande.VIVO + i] = np.asarray(e).mean(0)
    vira = lambda x: x.transpose(0, 2, 1, 3, 4).reshape(c.h * 8, c.w * 8, 3); return vira(r / 31), vira(fim)


def sem_nevoa(d, c, nums):
    """As 64 cores com a camada 3 fora da conta, ou None se ela nao muda a imagem. Na primeira: 0x8000 = e esta tabela; 0x4000 = o cenario mora na sombra do video, que sai junto."""
    import copy
    z = c.z; px = z.pixels
    if len(z.camada) < 3 or (z.solta and z.solta.k == 2): return None
    a, s = copy.copy(z), copy.copy(z); vazio = lambda k: [np.zeros_like(m) for m in px(2)] if k == 2 else px(k); s.pixels = vazio
    s.pesos = s.pesos2 = None; s.cabecalho = list(z.cabecalho); t = z.cabecalho[4]; s.cabecalho[4], s.cabecalho[5] = (t | t >> 4) & 3, 0      # na magia o SNES larga tambem a soma das camadas da cena (394)
    A, S = cena_grande.composta(a), cena_grande.composta(s); us, u = c.uso; soma, conta = {}, {}
    S[2] = np.where(A[0] > 0, S[2], np.where((S[0] > 0) & ~((S[3] == 1) & (S[1] == 0) & S[4]), S[0], S[2]))      # o plano de tras mostra o que se ve ali: na 394 as duas camadas somadas moram nele, e sem a soma a da frente cobre a outra
    for k in (0, 2):
        v, x = np.unique(A[k], return_inverse=True); x = x.reshape(-1); q = cena_grande.rgb_de(S[k]).reshape(-1, 3).astype(float); w = np.bincount(x); t = np.stack([np.bincount(x, q[:, j]) for j in range(3)], 1)
        for i, y, z_ in zip(v, w, t): soma[int(i)] = soma.get(int(i), 0) + z_; conta[int(i)] = conta.get(int(i), 0) + y
    vivo = u >= cena_grande.VIVO; antes = cena_grande.rgb_de(np.where(vivo, 1, u)).astype(float); sem = np.array([soma[int(i)] / conta[int(i)] if int(i) in soma else r for i, r in zip(u, antes)]); us = us * ~vivo
    t = us.sum(1); muda = np.abs(sem - antes).mean(1) @ us.sum(0) / max(1e-9, us.sum()); b = us @ sem / np.maximum(t, 1e-9)[:, None]; b0 = us @ antes / np.maximum(t, 1e-9)[:, None]
    if muda < 1.: return None
    fundo = [v if x else y for v, x, y in zip(cor_md(distancias(b).argmin(1).tolist())[1:], t > 0, cor_md(d.pal[0]) + cor_md(d.pal[1]))]
    for p, j in d.vivas: fundo[16 * p + j + 1] = 1
    luz_ = np.array([[v >> k & 7 for k in (1, 5, 9)] for v in cor_md(d.pal[0]) + cor_md(d.pal[1])]).sum(1) * 31 / 7; sombra = t[luz_ > 1.5 * b0.sum(1) + 4].sum() > .05 * t.sum()
    gente, crono = cor_md(d.gente), cor_md(globals()["pal_crono"])
    if d.tinge:
        cru, h = mede_gente(pessoas(nums)); D = distancias(cena_grande.tingida(d.tinge, cru).reshape(-1, 3))[:, list(d.gente)]; x = D.argmin(1); h = h.ravel(); cru = cru.reshape(-1, 3)
        for j in range(len(d.gente)):
            m = x == j
            if h[m].sum() > 0: gente[j + 1] = cor_md(distancias((h[m] @ cru[m] / h[m].sum())[None]).argmin(1).tolist())[1]
    seca = [int(v) for v in fundo] + [0] * (16 - len(gente)) + [int(v) for v in gente] + [0] * (16 - len(crono)) + [int(v) for v in crono]; assert len(seca) == 64, len(seca)
    seca[0] = 0x8000 | (0x4000 if sombra else 0) | int(cor_md(distancias(z.cor[:1].astype(float)).argmin(1).tolist())[1])
    resta = np.abs(np.array([[v >> k & 7 for k in (1, 5, 9)] for v in fundo]) * 31 / 7 - b).mean(1) @ t / max(1e-9, t.sum()); print("  sem nevoa na magia: cena", c.n, "muda %.1f de 31, sombra %d, erro das cores %.1f" % (muda, sombra, resta)); return seca


def grupo_cenas(nums):
    """Converte as cenas 'nums' com as mesmas cores. Guarda em out/ para nao refazer sem precisar."""
    ps, arq = pessoas(nums), arquivo_grupo(nums)
    if arq.exists():
        return pickle.loads(arq.read_bytes())
    cena_grande.VIVAS.clear(); cena_grande._VIVA.clear()    # os codigos das cores vivas valem so dentro do grupo: o mesmo resultado, um grupo por processo ou muitos
    cs = [cena_grande.celulas(n, copias_vivas(n), baus=baus_bloco(n) + [(x, y) for g in portas(n) for x, y, _ in g]) for n in nums]
    tg = {cena_grande.tinge_gente(c.z) for c in cs}; tg = tg.pop() if len(tg) == 1 else None        # nevoa na frente das pessoas: as cores delas e as do Crono ja entram misturadas
    pal_crono = globals()["pal_crono"] if tg is None else distancias(cena_grande.tingida(tg, CLARO[globals()["pal_crono"]] * 31)).argmin(1).tolist()
    cor, h = mede_gente(ps); cor = cor if tg is None else cena_grande.tingida(tg, cor); D = distancias(cor.reshape(-1, 3)).reshape(len(ps), 13, 512)
    gente = escolhe(h.ravel(), D.reshape(-1, 512), 15)
    for volta in range(2):                                  # primeiro uma conta rapida, para saber quem fica bem com as cores do cenario ou do Crono
        d = cena_grande.converte(cs, gente, pal_crono, sementes=(6, 16)[volta], **CORES_CENA)
        pals = [[v for j, v in enumerate(d.pal[p]) if (p, j) not in d.vivas] for p in (0, 1)] + [list(gente), list(pal_crono)]      # a gente nao usa cor viva
        erro = np.array([[(h[i] @ D[i][:, p].min(1, initial=1e6)) / max(1e-9, h[i].sum()) for p in pals] for i in range(len(ps))])
        if not volta:
            fica = erro.argmin(1) == 2
            for k in PESO_HEROI:
                if (0, k) in ps: fica[list(ps).index((0, k))] = True
            for k in FICA_GENTE & set(ps): fica[list(ps).index(k)] = True
            gente = escolhe((h * np.where(fica, 1, .05)[:, None]).ravel(), D.reshape(-1, 512), 15)
    foto = lambda c: [(x * 255).astype("uint8") for x in (na_volta if getattr(d, "aperto", {}) and d.vivas else cena_grande.imagem)(d, c)]      # so quem passou pelo aperto: nos outros a escolha de sempre
    def aperta_todas(): d.aperto = getattr(d, 'aperto', {}) | {c.n: (*r, aperta.LUGARES(c)) for c in cs if (r := aperta.aperta(d, c))}      # a janela com mais desenhos do que a memoria de video guarda: junta os parecidos antes de julgar
    def nota(): aperta_todas(); return sum(max(0., perda.sobra(perda.mede(*f))) + 20 * max(0., perda.detalhe(*f) - .05) for f in map(foto, cs))      # detalhe: as celulas em que o desenho miudo sumiu (o chao da 466)
    melhor = nota(), {}                                     # a imagem perdeu mais que o olho perdoa: tenta as outras dosagens (a cor que cobre muito vale mais) e fica com a melhor
    for outra in OUTRAS:
        if melhor[0] <= 0: break
        d = cena_grande.converte(cs, gente, pal_crono, **CORES_CENA | outra); melhor = min(melhor, (nota(), outra), key=lambda x: x[0]); ultima = outra
    else:
        if melhor[1] is not ultima: d = cena_grande.converte(cs, gente, pal_crono, **dict(sementes=16) | CORES_CENA | melhor[1]); aperta_todas()
    dose = dict(sementes=16) | CORES_CENA | melhor[1]; parada = lambda c, f=cena_grande.imagem: [(x * 255).astype("uint8") for x in f(d, c)]      # as duas versoes medidas do mesmo jeito: a cor viva na media da volta escondia a espiral da 159, que so existe em cada passo
    def olho(): v = [reaviva.olho(*parada(c)) for c in cs]; return np.array([v, [reaviva.olho(*parada(c, na_volta)) for c in cs] if d.vivas else v, [fino.liso(*parada(c)) for c in cs]])
    pisca, m1, ap1, primeira = fino.piscam(d), olho(), bool(getattr(d, "aperto", {})), pickle.dumps((d, cs), -1)
    d = cena_grande.converte(cs, gente, pal_crono, segunda=True, **dose); segunda = d.segunda      # a segunda busca das cores, com a dosagem que ganhou (reaviva.py): so fica se a imagem pronta melhora
    if segunda:                                             # ... no conjunto do grupo, e sem cena que piore ou perca desenho (159: a espiral da areia movedica sumia)
        n2, m2 = nota(), olho(); q = int(ap1 or bool(d.aperto)); (o1, l1), (o2, l2) = m1[[q, 2]], m2[[q, 2]]; segunda = n2 <= melhor[0] + .3 * len(cs) and o2.sum() < .98 * o1.sum() and bool((o2 <= 1.03 * o1).all() and (l2 <= l1 + .01).all()); p2 = fino.piscam(d); parou = sorted({c for (c, _), v in pisca.items() if p2.get((c, _), 0) < .9 * v}); segunda = segunda and not parou      # nem cena em que uma cor deixe de piscar (a neve da 244, a luz da 295)
        print("  segunda busca na imagem pronta: de longe %.2f -> %.2f, miudo %.2f -> %.2f, lisas %.3f -> %.3f:" % (o1.mean(), o2.mean(), melhor[0], n2, l1.max(), l2.max()), "param de piscar %s" % parou if parou else "", "fica" if segunda else "volta a primeira")
    if not segunda: d, cs = pickle.loads(primeira)
    del primeira
    if d.aperto:                                            # faltou lugar na memoria de video: prova com os dois planos juntos onde da
        d1, cs1, n1 = d, cs, nota(); print("  aperto", d.aperto, "nota %.2f" % n1); cs = [cena_grande.celulas(n, copias_vivas(n), baus=baus_bloco(n) + [(x, y) for g in portas(n) for x, y, _ in g], funde=n in d1.aperto) for n in nums]
        d = cena_grande.converte(cs, gente, pal_crono, segunda=segunda, **dose); n2 = nota(); print("  com os planos juntos", d.aperto, "nota %.2f" % n2)
        if n1 - n2 < .5: d, cs = d1, cs1                    # juntar os planos cria desenhos que nenhum outro usa: nestes grupos custava 88 KB por menos de meio ponto [CERTO, 27/12]
    print("  imagem: passa do limite", round(melhor[0], 2), melhor[1])
    d.tinge, d.crono = tg, list(pal_crono)
    d.gente, d.erro = list(gente), dict(zip(ps, erro.min(1) ** .5))
    print("cenas", nums, "pecas", len(d.tiles), "gente: erro", {k: round(float(v)) for k, v in d.erro.items()})
    d.repouso = repouso(d); fino.acaba(d)     # duas paletas na mesma celula e trama no escuro
    for (p, j), v in repouso(d).items():                    # no instante em que a lampada pisca apagada, ela some no cenario, como no SNES: a cor de tras, com as celulas acesas ja na conta
        ch, o = d.vivas[p, j]; d.vivas[p, j] = ch, tuple(v if e == o[0] else e for e in o); d.pal[p][j] = v
    print("cenas", nums, "listas de lugares:", lugares.junta(d))
    for c in cs:
        o, f = cena_grande.imagem(d, c)
        Image.fromarray((np.hstack([o, f]) * 255).astype("uint8")).save(RAIZ / f"out/cores_{c.n}.png")
        del c.a, c.b, c.bi, c.re
    del d.pr
    arq.write_bytes(pickle.dumps(d))
    return d


from cenas_feitas import GRUPOS, PRETAS, PRONTAS
# Herois que a historia garante fora do grupo nestas cenas (600 d.C., antes do castelo: so o Crono). Cada copia da Marle e da Lucca nas
# cores de uma cena custa ~140 KB de cartucho, e o emulador de teste (Genesis Plus GX) so abre ROM de ate 10 MB [SUPOSICAO: conferir no castelo]
AUSENTES = {c: {1, 2} for c in (112, 113, 114, 115, 116, 117, 118, 119)}
CATEDRAL = (129, 130, 131, 132, 198, 199, 200, 201, 202, 203)
VOLTA600 = (112, 113, 114, 115, 116, 117, 118, 119)              # a Marle e a Lucca voltam por elas depois do castelo: ficha unica dos herois com a tabela de cores da cena, como na Catedral [CERTO: out/f113.png]
SEM_LUZ = (131, 203)                                         # a luz por cima da gente existe no SNES, mas estas duas foram aprovadas sem ela (nao cabia no banco); na 131 ela custa uns 14% a mais de quadros atrasados
PRONTOS_LUTA = (132,)                                        # parte 13: cenas em que a Lucca e o Frog usam a ficha pronta
COM_FROG = CATEDRAL + (120,)                                    # o Frog no grupo: na 120 ele volta com o grupo depois do Yakra e se despede na escada [CERTO: out/vsai_s]
AUSENTES.update({c: {1} for c in CATEDRAL})                    # a Marle sumiu no passado (comeco da 121) e so volta depois da Catedral [CERTO]       # a praca rola entre as duas; as outras, cada uma com as suas cores


GB_POR_GRUPO = 2.                                          # o maior pico de um ajudante, medido
def memoria_livre():
    """Memoria livre do PC, em GB (a fisica e a que ainda pode ser pedida, a menor)."""
    try:
        import ctypes
        class M(ctypes.Structure): _fields_ = [("n", ctypes.c_ulong), ("uso", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ("fis", "fis_l", "pag", "pag_l", "vir", "vir_l", "ext")]
        m = M(n=ctypes.sizeof(M)); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return min(m.fis_l, m.pag_l) / 2 ** 30
    except (AttributeError, OSError): return 99.
def converte_junto():
    """Os grupos que ainda nao estao em out/ sao convertidos por varios ajudantes ao mesmo tempo (este mesmo programa com --grupos). O resultado e o mesmo de um por um."""
    import subprocess
    falta = [g for g in GRUPOS if not arquivo_conta(g).exists()]
    n = min(len(falta), int(os.environ.get("CTMD_PROCESSOS", 0)) or max(1, min(8, (os.cpu_count() or 2) // 2, int(memoria_livre() / GB_POR_GRUPO))))
    if n < 2: return
    print("convertendo", len(falta), "grupos de cenas,", n, "ao mesmo tempo", flush=True)
    fila, vivos, passo, outra = sorted(falta, key=len, reverse=True), [], 0, []
    while fila or vivos or any(not arquivo_conta(g).exists() for g in outra):
        if not fila and not vivos: n, fila = 1, [g for g in outra if not arquivo_conta(g).exists()]
        while fila and len(vivos) < n:
            g = fila.pop(0); vivos.append((g, subprocess.Popen([sys.executable, __file__, "--grupos", "_".join(map(str, g))], stdout=subprocess.DEVNULL)))
        for g, p in vivos[:]:
            try: r = p.wait(.5)
            except subprocess.TimeoutExpired: continue
            vivos.remove((g, p)); passo += 1
            if r:                                           # quase sempre falta de memoria com varios ao mesmo tempo: os outros seguem, e este tenta de novo sozinho no fim
                if n == 1 or g in outra: [q.kill() for _, q in vivos]; sys.exit(f"converter: a conversao do grupo {g} falhou (a mensagem de erro esta logo acima)")
                print("  grupo", g, "falhou: tenta de novo no fim, sozinho", flush=True); outra.append(g); continue
            print("  grupo", passo, "de", len(falta), "pronto:", g, flush=True)


if "--grupos" in sys.argv:
    grupo_numerado(tuple(map(int, sys.argv[-1].split("_")))); sys.exit()
converte_junto()
feitas = [grupo_numerado(g) for g in GRUPOS]
BAUS_CEL = {}                                               # cena -> [(x, y, conteudo, numero, 8 celulas: camada 1 e 2, 2x2 cada)] do bau aberto
for d in feitas:
    for c in d.cs:
        if not getattr(c, "baus", ()): continue
        lst, onde = [], dict(zip(c.baus, c.bau_folha))
        # as portas automaticas usam o mesmo caminho dos baus: numero com o bit 15 = porta, conteudo 1 = o bloco que a faz abrir
        for x, y, v, i in [b for b in baus_rom(c.n) if b[:2] in baus_bloco(c.n)] + [(x, y, k, 0x8000 | j) for j, g in enumerate(portas(c.n)) for x, y, k in g]:
            if onde[x, y] >= 0: lst.append((x, y, v, i, [onde[x, y]]))
        BAUS_CEL[c.n] = lst
livre = max([n1, n2] + [int(c.lugar[c.lugar < cena_grande.MEXE].max()) - BASE_TILE + 1 for d in feitas for c in d.cs])
cab.append(f"#define TILE_LIVRE {BASE_TILE + livre}\n#define TILE_MEXE {cena_grande.MEXE}")
print("cenario ocupa ate", BASE_TILE + livre)

# cobertor: no original e um personagem atras do cenario que apaga o Crono deitado; aqui usa os pixels do proprio cenario
cob = [(x, y) for x, y in Personagem(1, 150).quadro(0)]
ficha(None, "cobertor", [{(x, y): int(tela_quarto[144 + y - 16, 424 + x - 256]) for x, y in cob}])

# ---------------------------------------------------------------- letras (12x12): mascara da letra e da sombra
ORD = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!?/“”:&()'.,=-+%♫ ♥…∞#"
FONTE, NG = 0x3F2F60, 84
assert len(ORD) == NG
letras = []
for i in range(NG):
    o, e = FONTE + i * 24, FONTE + (176 + i // 2) * 24
    for y in range(12):
        a, b = [ROM[o + 2 * y + k] << 4 | (ROM[e + 2 * y + k] >> (0 if i & 1 else 4)) & 15 for k in (0, 1)]
        for m in (a & b, a ^ b):                            # cor 3 = letra; 1 e 2 = sombra
            v = sum(15 << 4 * x for x in range(12) if m >> x & 1)
            letras += [v >> 16, (v & 0xFFFF) << 16]
    if ORD[i] == "M":
        print("M comeca na linha", next(y for y in range(12) if letras[i * 48 + y * 4]), "0x%08X" % letras[i * 48 + 4 * 4])
vetor("u32", "letras", letras, "0x{:X}")
larg = list(ROM[0x260E6:0x260E6 + NG])
larg[ORD.index(" ")] = larg[ORD.index(" ")] or 4
vetor("u8", "letra_larg", larg)

# ---------------------------------------------------------------- falas
# 0 a 83 letras; E0 a E7 nomes, E8 a EA nome de quem esta na vaga 1 a 3 do grupo; F6 = botao e linha nova; F9 n = pausa de n x 15 quadros; FA = passa ou fecha sozinho; FB = recuo; FC = linha; FD = pagina; FF = fim
NOMES = nomes_herois()
ORDEM = ["CRO", "MAR", "LUC", "ROB", "FRO", "AYL", "MAG", "SIL"]
CODIGO = {"BR": [0xFC], "INDENT": [0xFB], "PAGE": [0xFD], "AUTO": [0xFA], "FECHA": [0xFA], "BOTAO": [0xF6]}


def codificar(t):
    out, x = [], 0
    for ped in re.split(r"(<[A-Z0-9_]+>)", t):
        if not ped:
            continue
        if ped[0] != "<":
            c = [ORD.index(z) for z in ped]
            x += sum(larg[z] for z in c)
        elif ped[1:3] == "PT":                               # quem esta na vaga do grupo na hora (C2:5B70)
            c = [0xE8 + int(ped[3]) - 1]
            x += max(sum(larg[ORD.index(z)] for z in n) for n in NOMES)
        elif ped[1:-1] in ORDEM:
            i = ORDEM.index(ped[1:-1])
            c = [0xE0 + i]
            x += sum(larg[ORD.index(z)] for z in NOMES[i])
        elif re.fullmatch(r"<W[0-9A-F]{2}>", ped):
            c = [0xF9, int(ped[2:4], 16)]
        elif ped == "<LEENE>":                          # nome fixo da princesa no original americano (ROM 0x26146) [CERTO]
            c = [ORD.index(z) for z in "Nadia"]
            x += sum(larg[z] for z in c)
        elif ped == "<ITM>":                            # nome do item guardado em 7F0200 pelo roteiro (4F xx 00 logo antes) (fala.c)
            c = [0xF7]
            x += 8 * 9
        elif ped[1:4] == "NUM":                             # numero guardado pelo roteiro
            c = [0xF8, int(ped[4:-1]) // 8]
            x += 8 * c[1] * 3
        elif ped[1:-1] in CODIGO:
            c = CODIGO[ped[1:-1]]
            x = x + 16 if ped == "<INDENT>" else 0
        else:
            print("aviso: variavel de texto por fazer", ped)
            c = []
        out += c
        assert x <= 244, "linha de fala larga demais: " + t
    return out + [0xFF]


DICIO = [[ORD.index(z) for z in w] for w in dicionario() if len(w) > 1 and "<" not in w]; assert len(DICIO) <= 0xE0 - NG      # os codigos entre as letras e os nomes
_POR = {}
for _i, _w in enumerate(DICIO): _POR.setdefault(_w[0], []).append((_i, _w))
vetor("u8", "dicio", [v for w in DICIO for v in w + [0xFF]]); _o = [0]
for _w in DICIO: _o.append(_o[-1] + len(_w) + 1)
vetor("u16", "dicio_onde", _o[:-1])


def encurta(v):
    """Troca os trechos que estao no dicionario do original por um codigo so (NG em diante); fica com a divisao mais curta. Os argumentos de F8 e F9 nao entram."""
    v, n = list(v), len(v); preso = {k + 1 for k in range(n - 1) if v[k] in (0xF8, 0xF9)}; custo, salto = [0] * (n + 1), [None] * n
    for k in range(n - 1, -1, -1):
        custo[k], salto[k] = 1 + custo[k + 1], (1, v[k])
        if k in preso: continue
        for i, w in _POR.get(v[k], ()):
            if v[k:k + len(w)] == w and not any(j in preso for j in range(k, k + len(w))) and 1 + custo[k + len(w)] < custo[k]: custo[k], salto[k] = 1 + custo[k + len(w)], (len(w), NG + i)
    r, k = [], 0
    while k < n: r.append(salto[k][1]); k += salto[k][0]
    return r


FIM = "That place is not in<BR>this ROM.<PAGE>Press A to start again."
# baus (C01E5E): a mensagem do SNES na caixa, linha 2 [CERTO: fotos out/bau_123_s, out/bau_200g_s]
BAU_ITEM, BAU_OURO, BAU_VAZIO = [fala(0x1EFF00, k) for k in range(3)]     # tabela dos baus do SNES (DE:FF00): "Got 1 <ITM>!", "Found <NUM16>G!", "Empty!" [CERTO]
FALAS_GERAIS = [fala(0x370000, 5), FIM, BAU_ITEM, BAU_OURO, BAU_VAZIO]         # a primeira: a mae acordando o Crono, no escuro
import confere_falas, letras
def falas_contadas():
    """Todas as falas pedidas por roteiro. As poucas que nenhuma cena de verdade usa e apontam para fora do texto (a tabela nao e a dela) ficam de fora da contagem."""
    fora = []
    for n, tab, k in confere_falas.falas_do_jogo():
        try: yield encurta(codificar(fala(tab & 0x3FFFFF, k)))
        except (IndexError, AssertionError) as e: fora.append((n, k, repr(e)[:50]))
    if fora: print("falas fora da contagem das letras:", len(fora), fora[:8])
LETRAS = letras.Letras(list(falas_contadas()) + [codificar(t) for t in FALAS_GERAIS])
assert len(LETRAS.tab) < 65536; vetor("u8", "fala_tab", LETRAS.tab); vetor("u16", "fala_onde", LETRAS.onde)
def junta_falas(textos):
    """Onde comeca cada fala (em bytes, a partir do comeco da lista) e as falas, uma vez cada, em codigos (letras.py)."""
    onde, ja, corpo = [], {}, []
    for t in textos:
        v = tuple(LETRAS.fecha(t)); assert LETRAS.abre(v) == list(t)
        if v not in ja: ja[v] = 2 * len(textos) + len(corpo); corpo += v
        onde.append(ja[v])
    assert 2 * len(textos) + len(corpo) < 65536; corpo += [0] * (len(corpo) & 1); return onde + [a << 8 | b for a, b in zip(corpo[::2], corpo[1::2])] or [0]


# A arma no desenho do Crono: a ficha dele ja sai nas cores da paleta 3, entao as cores 13 a 15 (a arma) viram 3 numeros que o corpo nunca usa:
# o lugar da paleta que sobrou e o 14 e o 15. O jogo troca os tres pela cor da arma na copia (objetos.c, arma_pinta), so nos quadros com arma.
lc += [next(i for i in range(1, 14) if i not in lc), 14, 15]
vetor("u8", "arma_crono", [sum(1 << b for b in range(8) if 8 * k + b < len(crono.quadros) and any((crono.t[w & 0x3FF] > 12).any() for _, _, ws in crono.quadros[8 * k + b] for w in ws)) for k in range((len(crono.quadros) + 7) // 8)])
# ---------------------------------------------------------------- cenas: roteiro, elenco, saidas
IGUAL = tuple(range(16))
CORES = {("crono",): (IGUAL if lc[:13] == list(range(13)) else tuple(lc), 3)}
tabelas_cor, cenas, comandos, n_falas = {}, [], [0, 0], 0
GENTE_PRONTA = set()                                # (cena, tipo, personagem) com a ficha ja pintada: gasta uns 10 KB cada


def cores_animadas(n_rot):
    """Personagens cujo objeto usa o comando 88 (cores do proprio desenho mudando): (tipo, numero) como no elenco."""
    from rom import Roteiro
    r = Roteiro(n_rot)
    inicios = sorted({p for o in r.funcoes for p in o} | {len(r.dados)})
    out = set()
    for o in range(r.n):
        ps = [p for p in sorted(r.cmd) if any(f <= p < next(q for q in inicios if q > f) for f in set(r.funcoes[o]))]
        ops = [r.cmd[p] for p in ps]
        if not any(i[0] == 0x88 for i in ops):
            continue
        for i in ops:
            if i[0] in (0x57, 0x5C, 0x62, 0x6A, 0x68, 0x6C, 0x6D):
                out.add((0, {0x57: 0, 0x5C: 1, 0x62: 2, 0x6A: 3, 0x68: 4, 0x6C: 5, 0x6D: 6}[i[0]]))
            elif i[0] == 0x80:
                out.add((0, i[1]))
            elif i[0] in (0x81, 0x82, 0x83):
                out.add(({0x81: 0, 0x82: 1, 0x83: 2}[i[0]], i[1]))
    return out


def poses_do_roteiro(n_rot):
    """(tipo, numero) -> os quadros que o comando AC pede direto, sem animacao. Objeto sem desenho proprio conhecido: vale para todos da cena."""
    from rom import Roteiro
    r = Roteiro(n_rot); inicios = sorted({p for o in r.funcoes for p in o}); de = {}; todos = set()
    for p, i in r.cmd.items():
        k = bisect.bisect_right(inicios, p) - 1; donos = {o for o in range(r.n) if inicios and k >= 0 and inicios[k] in r.funcoes[o]} or set(range(r.n))
        for o in donos:
            q = de.setdefault(o, (set(), set()))
            if i[0] == 0xAC: q[1].add(i[1])
            elif i[0] in roteiros.HEROI: q[0].add((0, roteiros.HEROI[i[0]]))
            elif i[0] in (0x80, 0x81, 0x82, 0x83): q[0].add(({0x80: 0, 0x81: 0, 0x82: 1, 0x83: 2}[i[0]], i[1]))
    for g, _ in de.values(): todos |= g
    saida = {}
    for g, ps in de.values():
        for c in g or todos: saida.setdefault(c, set()).update(ps)
    return saida


POSES = {}                                                  # nome da ficha -> quadros pedidos direto pelos roteiros



sons_banco = {}                                     # (tipo, numero) -> [(nome, banco)]


def som_do_banco(tipo, n, dados):
    """Som gravado num banco que a cena enxerga. Se ja existe num banco que serve, usa o mesmo; senao entra uma copia (como em ficha())."""
    copias = sons_banco.setdefault((tipo, n), [])
    for nome, b in copias:
        if bancos.cabe(b, True) and (b in bancos.cena or bancos.livres() >= 2):
            bancos.cena.add(b); return nome
    dados = dados() if callable(dados) else dados
    nome, bancos.atual = f"{tipo}_{n}_{len(copias)}", bancos.escolhe(len(dados) + 512, som=True)
    poe(f"const u8 {nome}[] __attribute__((aligned(256))) BANCO({bancos.atual})={{" + ",".join(str(v) for v in dados) + "};", len(dados) + 256)
    cab.append(f"extern const u8 {nome}[];"); copias.append((nome, bancos.atual))
    return nome


PAGINA, CONTAS, TABELAS, PESO_LUGAR = 2048, set(), [0, 0], [0, 0]


def arruma(ts, usa):
    """Os desenhos ts na ordem em que cada lista de lugares (usa[lista, desenho]) ocupa o trecho mais curto: tenta varias ordens das listas."""
    if len(usa) == 1 or not ts: return sorted(ts)
    from itertools import permutations
    U = usa[:, ts]; n = len(U); sorte = np.random.default_rng(1); ps = list(permutations(range(n))) if n < 6 else [sorte.permutation(n) for _ in range(300)]; melhor = None
    for p in ps:
        V = U[list(p)]; de, ate = V.argmax(0), n - 1 - V[::-1].argmax(0); o = np.lexsort((np.arange(len(ts)), ate, de)); W = V[:, o]
        m = sum(int(np.ptp(np.nonzero(w)[0])) + 1 for w in W if w.any())
        if melhor is None or m < melhor[0]: melhor = m, o
    return [ts[k] for k in melhor[1]]


def paginas(d, u):
    """Mais de 2.048 desenhos no grupo: reparte em paginas de 2.048, de modo que os 4 desenhos de cada metade de bloco fiquem na mesma. Desenho usado em duas paginas
    entra nas duas. O primeiro de cada pagina e o vazio. Devolve as metades com o numero dentro da pagina, a pagina de cada uma e a ordem dos desenhos."""
    pags, onde, novos = [{0: 0}], np.zeros(len(u), int), np.zeros_like(u); num = lambda w: int(cena_grande.peca(int(w)))
    for i, b in enumerate(u):
        ts = {num(w) for w in b}; faltam = [len(ts - p.keys()) for p in pags]
        bons = [k for k, p in enumerate(pags) if len(p) + faltam[k] <= PAGINA]
        if not bons: pags.append({0: 0}); bons = [len(pags) - 1]; faltam.append(4)
        k = min(bons, key=lambda k: (faltam[k], k)); onde[i] = k
        for t in sorted(ts): pags[k].setdefault(t, len(pags[k]))
    pags = [{t: j for j, t in enumerate([0] + arruma(sorted(t for t in p if t), d.usa_))} for p in pags]
    for i, b in enumerate(u): novos[i] = [int(w) & 0xF800 | pags[onde[i]][num(w)] for w in b]
    assert len(pags) <= 8, (d.cs[0].n, "desenhos demais no grupo", len(d.tiles))
    ordem = np.zeros(PAGINA * (len(pags) - 1) + len(pags[-1]), int)
    for k, p in enumerate(pags): ordem[k * PAGINA:k * PAGINA + len(p)] = list(p)
    print("cenas", [c.n for c in d.cs], len(d.tiles), "desenhos em", len(pags), "paginas:", len(ordem))
    return novos, onde, ordem


def paginas_conta(d, u):
    """Como paginas(), com os numeros de numera.py: o desenho que mora no lugar s so pode ser 129 + s + k x N. Os que so aparecem nas outras cenas do grupo enchem os buracos."""
    N, de = d.conta, 1 + numera.MEXEM; cabem = PAGINA - de; lug = next(np.asarray(c.lugar) for c in d.cs if c.conta); da, fora = np.zeros(len(d.tiles), bool), np.zeros(len(d.tiles), bool)
    for c in d.cs: (da if c.conta else fora)[cena_grande.peca(np.asarray(c.mapa))] = True
    da[0] = False; mexe = {k: 1 + i for i, k in enumerate(d.conta_an)}; num = lambda w: int(cena_grande.peca(int(w))); pags, onde = [], np.zeros(len(u), int); da[list(mexe)] = False
    s_de = lambda t: int(lug[t]) - cena_grande.BASE
    def cabe(p, f):                                         # os desenhos novos f entram na pagina p?
        if p["total"] + sum(t not in mexe for t in f) > cabem: return False
        q = {}
        for t in f:
            if da[t]: s = s_de(t); q[s] = q.get(s, 0) + 1
        return all(s + N * (p["alt"].get(s, 0) + k - 1) < cabem for s, k in q.items())
    for i, b in enumerate(u):
        ts = sorted({num(w) for w in b} - {0}); bons = [(len(f), k, f) for k, p in enumerate(pags + [dict(t=set(), alt={}, total=0)]) if cabe(p, f := [t for t in ts if t not in p["t"]])]; _, k, f = min(bons, key=lambda x: x[:2])
        if k == len(pags): pags.append(dict(t=set(), alt={}, total=0))
        p = pags[k]; onde[i] = k; p["t"] |= set(f); p["total"] += sum(t not in mexe for t in f)
        for t in f:
            if da[t]: s = s_de(t); p["alt"][s] = p["alt"].get(s, 0) + 1
    if len(pags) > 8: return None
    ordem, tudo, ult, nums = np.zeros(PAGINA * len(pags), int), np.zeros(PAGINA * len(pags), int), 0, []
    for k, p in enumerate(pags):
        n, alt = {0: 0} | {t: mexe[t] for t in p["t"] if t in mexe}, {}
        for t in sorted((t for t in p["t"] if da[t]), key=lambda t: (not fora[t], t)): s = s_de(t); n[t] = de + s + N * alt.get(s, 0); alt[s] = alt.get(s, 0) + 1      # os que as outras cenas tambem usam ficam nos numeros baixos
        usados = set(n.values()); vagos = (v for v in range(de, PAGINA) if v not in usados)
        for t in arruma(sorted(t for t in p["t"] if t not in n), d.usa_): n[t] = next(vagos)
        for t, v in n.items():
            tudo[k * PAGINA + v] = t
            if t not in mexe: ordem[k * PAGINA + v] = t; ult = max(ult, k * PAGINA + v)
        nums.append(n)
    novos = np.array([[int(w) & 0xF800 | nums[onde[i]][num(w)] for w in b] for i, b in enumerate(u)], int).reshape(np.shape(u))
    return novos, onde, ordem[:ult + 1], tudo


def chao_util(p):
    """Os 3 bytes do chao [n, 3] so com o que o jogo usa (objetos.c, celula): chaos que dao na mesma viram um, e o mapa se repete mais.
    Primeiro: a forma (6 bits de cima; os 2 de baixo sao do desenho). Segundo: frente (40), parede da luta (80) e empurrao (0F, se a forca nao for 0). Terceiro: a metade de cada lado da forma (07 e 38), frente e parede."""
    p = p.astype(np.uint8).copy(); f, a, b = p[:, 0] >> 2, p[:, 1], p[:, 2]; a &= 0xCF; a[(a & 0x0C) == 0] &= 0xC0; outro = b >> 3 & 7
    um = f == 1; b[um] = b[um] & 0xC0 | outro[um]; f[um | (f > 30) | ((f > 1) & (f < 30) & (outro == (b & 7)))] = 0; so = (f == 0) | (f == 30); b[so] &= 0xC7; p[:, 0], p[:, 1], p[:, 2] = f << 2, a, b
    return p


def em_blocos(d):
    """O mapa das cenas do grupo em blocos de 16x16, como no SNES. d.metades: 4 celulas (2x2) de uma camada; d.blocos: metade da camada A, metade da B, e quem cobre a gente
    (2 bits por celula) junto com o chao de pisar; em cada cena c.indice: o bloco de cada lugar da cena inteira, por estado. Tudo que e igual no grupo entra uma vez so.
    Os baus abertos viram blocos tambem: BAUS_CEL passa a guardar o numero do bloco."""
    ps = [chao_util(np.concatenate([c.chao0.reshape(3, -1).T] + [e[3:].reshape(3, -1).T for s in c.areas for e in s.estados[1:]])) for c in d.cs]; ks = []
    chao, qual = np.unique(np.concatenate(ps), axis=0, return_inverse=True); qual = qual.reshape(-1); o = 0
    for c, p in zip(d.cs, ps):
        H, W = c.chao0.shape[1:]; assert not (c.alt & 1 or c.w & 1 or c.topo & 1) and W * 2 == c.w and c.topo + c.alt <= H * 2, (c.n, "mapa que nao comeca em bloco inteiro", c.chao0.shape, c.w, c.topo, c.alt)
        m = np.asarray(c.mapa).reshape(2, c.h, c.w); q = lambda x: x.reshape(c.h // 2, 2, W, 2).transpose(0, 2, 1, 3).reshape(-1, 4).astype(np.int64); f = q(np.asarray(c.frente)) & 3; vz = [q(m[p]) & 0x7FF for p in (0, 1)]; assert not ((f > 0) & ~((f & 1 > 0) & (vz[0] > 0) | (f & 2 > 0) & (vz[1] > 0))).any(), (c.n, "celula que devia passar na frente da gente esta vazia: a cobertura se perdeu"); ch = qual[o:o + len(p)]; o += len(p)
        b = np.concatenate([q(m[0]), q(m[1]), (f << np.array([0, 2, 4, 6])).sum(-1)[:, None]], 1); nv = c.alt // 2 * W      # os blocos da parte que aparece e, depois, os da folha
        k = np.zeros((H * W, 10), np.int64); k[:, 9] = ch[:H * W]; a = c.topo // 2 * W; k[a:a + nv, :9] = b[:nv]; ks.append(k); r = H * W      # fora da parte que aparece so existe o chao
        c.de_area = []
        for s in c.areas:
            for fo in s.folha: n = fo.size; k = np.zeros((n, 10), np.int64); k[:, 9] = ch[r:r + n]; r += n; v = fo.reshape(-1); k[v >= 0, :9] = b[nv + v[v >= 0]]; ks.append(k); c.de_area.append(v == -1)
        for x in BAUS_CEL.get(c.n, ()): ks.append(np.append(b[nv + x[4][0]], 0)[None])
    tam = [len(k) for k in ks]; ks = np.concatenate(ks); fora = np.zeros(len(ks), bool); p = 0; it = iter(tam)      # lugar que nao e da area: nao vira bloco
    for c in d.cs:
        p += next(it)
        for v in c.de_area: n = next(it); fora[p:p + n] = v; p += n
        for _ in BAUS_CEL.get(c.n, ()): p += next(it)
    u, x = np.unique(ks[~fora], axis=0, return_inverse=True); o = np.argsort(u[:, 8] != 0, kind="stable"); u, x = u[o], np.argsort(o)[x.reshape(-1)]; d.cobre_de = int((u[:, 8] == 0).sum())      # os blocos em que nada cobre a gente vem primeiro: o numero ja diz (objetos.c, cobre)
    qual = np.full(len(ks), -1); qual[~fora] = x
    met, qm = np.unique(np.concatenate([u[:, :4], u[:, 4:8]]), axis=0, return_inverse=True); qm = qm.reshape(2, -1)
    # so entram os desenhos que alguma cena usa; em ordem de quem os usa, para a lista de lugares de cada cena ser um trecho curto (faixa_de_lugares)
    listas = {}; lug_conta = [c.lugar for c in d.cs]
    for c in d.cs: c.lugar = c.lugar_velho
    for c in d.cs: k = np.asarray(c.lugar).tobytes(); listas[k] = listas.get(k, False) | np.isin(np.arange(len(d.tiles)), cena_grande.peca(np.asarray(c.mapa)))
    usa = np.stack(list(listas.values())); usa[:, 0] = False; usados = np.nonzero(usa.any(0))[0].tolist(); mexe = [i for i in usados if d.anda[i]]; usados = arruma([i for i in usados if not d.anda[i]], usa) + sorted(mexe, key=lambda i: (d.anda[i], i))
    ordem = np.array([0] + usados); d.muitas, pag, n_par = int(len(ordem) > PAGINA), np.zeros(len(met), int), 1 + len(usados) - len(mexe); d.usa_ = usa
    # os desenhos da camada solta nao estao em bloco nenhum (o mapa dela vai a parte, solta_da_cena), mas precisam de numero e de receita: entram como metades a mais, que saem no fim
    n_met = len(met); so = np.unique(np.concatenate([np.zeros(1, int)] + [cena_grande.peca(np.asarray(c.mapa)).reshape(2, c.h, c.w)[1, c.z.solta.linha:].reshape(-1) for c in d.cs if c.z.solta])); so = np.setdiff1d(so, cena_grande.peca(met))
    if len(so): met = np.concatenate([met, np.stack([so] + [0 * so] * 3, 1).astype(met.dtype)])
    # duas formas de numerar: a conta de numera.py, ou uma lista de lugares por cena; fica a que ocupa menos cartucho
    def pesa(ordem, lugs, tudo): return 4 * (ordem - 1) + sum(2 * len(q) for l in {np.asarray(l).tobytes(): l for l in lugs}.values() for q, _ in faixas_de_lugares(SimpleNamespace(conta=False, rom_lugar=np.asarray(l)[tudo])))
    d.rec_de, tudo, velha = 1, None, (*paginas(d, met),) if d.muitas else None
    P0 = pesa(len(velha[2]) if velha else n_par, [c.lugar for c in d.cs], velha[2] if velha else ordem)
    for c, l in zip(d.cs, lug_conta): c.lugar = l
    nova = paginas_conta(d, met); P1 = pesa(len(nova[2]) - numera.MEXEM * (len(nova[3]) == PAGINA), [c.lugar for c in d.cs if not c.conta], nova[3]) if nova else 1 << 30
    print("cenas", [c.n for c in d.cs], len(d.tiles), "desenhos; numeros com a conta", len(nova[2]) if nova else 0, "bytes: listas", P0, "conta", P1); PESO_LUGAR[0] += P0; PESO_LUGAR[1] += min(P0, P1)
    if P1 < P0:
        met, pag, ordem, tudo = nova; d.muitas = int(len(tudo) > PAGINA); n_par = len(ordem)
        if not d.muitas: d.rec_de = 1 + numera.MEXEM          # os numeros dos que se mexem nao tem receita: a lista comeca depois deles
    else:
        for c in d.cs: c.lugar, c.conta = c.lugar_velho, False
        if velha: met, pag, ordem = velha
    if P1 < P0 or velha: pass
    else: novo = np.zeros(len(d.tiles), int); novo[ordem] = np.arange(len(ordem)); met = met & 0xF800 | novo[cena_grande.peca(met)]
    met, pag = met[:n_met], pag[:n_met]
    assert len(u) <= 10922 and len(met) <= 8192, (d.cs[0].n, "blocos demais no grupo", len(u), len(met))
    metas, qual_m = np.unique(u[:, 8:10], axis=0, return_inverse=True); qual_m = qual_m.reshape(-1); d.metas = np.concatenate([metas[:, :1], chao[metas[:, 1]]], 1)      # quem cobre a gente e os 3 bytes do chao
    largo = d.muitas or len(metas) > 256 or len(met) > 4096 or len(u) > 4096; assert len(metas) < 16384       # 4 bytes por bloco: metade A << 4 | meta >> 4, metade B << 4 | meta & 15; o grupo grande demais usa 6
    d.metades, d.blocos = met, np.stack([qm[0] << 3 | pag[qm[0]], qm[1] << 3 | pag[qm[1]], qual_m], 1) if largo else np.stack([qm[0] << 4 | qual_m >> 4, qm[1] << 4 | qual_m & 15], 1)
    d.rom_ordem = [int(i) for i in (ordem if d.muitas else ordem[:n_par])]; d.rom_rec = [d.rec[i] for i in d.rom_ordem]; d.muitas = int(largo)
    p, it, vez = 0, iter(tam), lambda v: np.where(v < 0, 0xFFFF, v * d.blocos.shape[1] * 2)
    for c in d.cs:
        def proximo(): nonlocal p; n = next(it); p += n; return qual[p - n:p]
        c.indice = proximo().copy(); assert c.indice.min() >= 0; c.rom_lugar = np.asarray(c.lugar)[ordem if tudo is None else tudo]; c.remendos = [vez(proximo()) for _ in c.de_area]
        for x in BAUS_CEL.get(c.n, ()): x[4][:] = [int(proximo()[0])]
    ped = []                                                # o mapa de cada cena em pedacos de 4 x 2 blocos: os iguais entram uma vez so no grupo
    for c in d.cs: H, W = c.chao0.shape[1:]; m = np.pad(c.indice.reshape(H, W), ((0, -H % 2), (0, -W % 4)), "edge"); ped.append(m.reshape(-(-H // 2), 2, -(-W // 4), 4).transpose(0, 2, 1, 3).reshape(-1, 8))
    d.pecas, q = np.unique(np.concatenate(ped), axis=0, return_inverse=True); q = q.reshape(-1).astype(np.uint16); d.pecas = d.pecas.astype(np.uint16)
    if len(u) > 4096: d.muitas = 2; assert len(d.pecas) < 65536                                   # 'pecas' com uma palavra por bloco
    else:                                                                                         # 4 blocos em 3 palavras (jogo.h, QUARTO)
        assert len(d.pecas) * 12 < 32768, (d.cs[0].n, "pedacos demais"); x = d.pecas.astype(int).reshape(-1, 4); d.pecas = (np.stack([x[:, 3] >> 8, x[:, 3] >> 4 & 15, x[:, 3] & 15], 1) << 12 | x[:, :3]).astype(np.uint16)
    fil = []                                                # as fileiras de pedacos de todas as cenas do grupo numa lista so: a que ja esta la (inteira, no meio de outra) nao entra de novo
    for c, p in zip(d.cs, ped): w = -(-c.chao0.shape[2] // 4); fil.append(["".join(map(chr, l + 0x10000)) for l in q[:len(p)].reshape(-1, w).astype(int)]); q = q[len(p):]
    lista = ""
    for l in sorted({l for f in fil for l in f}, key=lambda l: (-len(l), l)):
        if l not in lista: k = next((k for k in range(len(l) - 1, 0, -1) if lista.endswith(l[:k])), 0); lista += l[k:]
    assert len(lista) < 65536; d.mapas = np.array([ord(v) - 0x10000 for v in lista], np.uint16)
    for c, f in zip(d.cs, fil): c.indice = np.array([lista.index(l) for l in f], np.uint16)



def faixas_de_lugares(c):
    """Por pagina de desenhos, o trecho da lista de lugares que a cena usa e onde ele comeca. O desenho 0 (vazio) nao passa pela lista (rola.c)."""
    r = []
    if c.conta: return []
    for p in range(0, len(c.rom_lugar), PAGINA): q = c.rom_lugar[p:p + PAGINA]; i = np.nonzero(q)[0]; r.append((q[i[0]:i[-1] + 1], int(i[0])) if len(i) else ([0], 0))
    return r


def remendos_da_cena(c):
    """As areas do mapa que o roteiro muda (remendos.py) e o que cada copia faz: destino em blocos (x, y, largura, altura), quantas areas, e para cada uma: tamanho (2 bytes), area,
    quantas outras areas ela consulta (numero e quantos desenhos cada uma tem) e a tabela do desenho novo, por desenho de agora dela e das outras."""
    n, L = c.n, copias_vivas(c.n)
    if not L: return "0,0,0,0,"
    de, ar, linhas, fila, onde = 0, [], [], [], {}
    it = iter(c.remendos)
    for s in c.areas:
        ar.append(f"{{{s.x},{s.y},{s.w},{s.h},{de},{int(cena_grande.area_cheia(s))},0}}"); de += (len(s.estados) - 1) * s.h
        for _ in s.estados[1:]:
            for l in next(it).reshape(s.h, s.w).tolist():
                l = tuple(l)
                if l not in onde: onde[l] = len(fila); fila += l
                linhas.append(onde[l])
    assert de < 65536 and len(ar) <= 150 and len(L) < 256, (n, "areas ou copias demais", de, len(ar), len(L)); H, W = c.chao0.shape[1:]; b, pos = b"", []
    for vista, ps in zip(c.vistas, c.partes):
        assert len(ps) <= 150; pos.append(len(L) * 2 + len(b)); b += bytes([*vista, len(ps)])
        for i, outras, regra in ps:
            ns = [len(c.areas[j].estados) for j in outras]; t = np.full([len(c.areas[i].estados)] + ns, 255, np.uint8)
            for k, v in regra.items(): t[k] = v
            q = bytes([i, len(outras)]) + b"".join(bytes([j, k]) for j, k in zip(outras, ns)) + t.tobytes(); b += (len(q) + 2).to_bytes(2, "big") + q
    assert len(L) * 2 + len(b) < 65536; vetor("u8", f"copias_c{n}", b"".join(p.to_bytes(2, "big") for p in pos) + b); assert de + len(fila) < 65536; vetor("u16", f"remendos_c{n}", [de + v for v in linhas] + fila or [0])
    poe_em(bancos.atual, f"static const AreaCena areas_c{n}[]={{" + ",".join(ar) + "};", 8 * len(ar) + 2)
    return f"areas_c{n},(const u16 *)remendos_c{n},copias_c{n},{len(ar)},"


TINGIDAS = []                                               # (cena, paleta do Crono com a nevoa na frente)
SOLTAS = {}                                                 # banco -> {8 celulas seguidas de uma camada solta: numero}
def solta_da_cena(c, d):
    """A camada que anda sozinha, no plano de tras: as palavras prontas do mapa dela (64 celulas de largura) e os desenhos, que ficam sempre na memoria de video."""
    s, antes_b = c.z.solta, bancos.atual
    if c.z.paradas: PENDENTE.append((c.n, f"camada {[k + 1 for k in c.z.paradas]} anda sozinha no SNES e aqui fica parada"))
    if not s: return "0,"
    hs, ws = s.celulas.shape; W = np.asarray(c.mapa).reshape(2, c.h, c.w)[1, s.linha:].reshape(-1)[:hs * ws].reshape(hs, ws); t = cena_grande.peca(W); onde = np.zeros(len(d.tiles), int); onde[np.asarray(d.rom_ordem)] = np.arange(len(d.rom_ordem))       # o numero do desenho, como nas metades
    lug = np.asarray(c.lugar)[t]; P = np.tile(np.where(t > 0, W & 0x7800 | lug, 0), (1, 64 // ws)); u = [int(i) for i in np.unique(t) if i and not d.anda[i]]
    pool, L = SOLTAS.setdefault(bancos.atual, {}), []
    for t8 in P.reshape(-1, 8):
        t8 = tuple(int(v) for v in t8)
        if t8 not in pool: pool[t8] = len(pool); bancos.uso[bancos.atual] += 16
        L.append(pool[t8])
    assert not u or all(onde[i] >= d.rec_de for i in u), (c.n, "desenho da camada solta sem receita")
    L, ql = np.unique(np.array(L).reshape(-1, 8), axis=0, return_inverse=True); vetor_unico("u16", f"soltam_c{c.n}", L.reshape(-1)); vetor_unico("u16", f"soltal_c{c.n}", ql.reshape(-1)); vetor_unico("u16", f"soltad_c{c.n}", [v for i in u for v in (onde[i], c.lugar[i])] or [0])
    # copias do roteiro (E4, E5) dentro dela: o ceu da 432 vira fogo, a porta da 165 abre. (numero da copia, origem x, y, largura, altura, destino x, y), em blocos
    ab, lb = hs // 2, ws // 2; Q = [(k, x, y, u1 - x + 1, v1 - y + 1, dx + e, dy) for k, (x, y, u1, v1, dx, dy, pl) in enumerate(copias_vivas(c.n)) if (pl >> s.k & 1) and pl < 256 and u1 < lb and v1 < ab and dx < lb and dy < ab for e in range(0, 32, lb)]
    assert len(Q) <= 16, (c.n, "copias demais na camada solta"); tr = f"soltat_c{c.n}" if Q else "0"
    if Q: vetor("u8", tr, [len(Q)] + [v for q in Q for v in q])
    poe_em(bancos.atual, f"static const CamadaSolta solta_c{c.n}={{trechos_b{antes_b},soltam_c{c.n},soltal_c{c.n},soltad_c{c.n},{len(u)},{hs},{s.modo},{s.px},{s.py},{1 << s.k},{tr}}};", 38)
    return f"&solta_c{c.n},"


PESO = {}                                                   # grupo -> bytes de cada parte do cenario
PENDENTE = []                                               # (cena, o que nao saiu como no SNES): ver confere_tudo
for d in feitas:
    for n, (r0, r1, r2, cabem) in d.aperto.items():
        print(f"cena {n}: {r0} desenhos ao mesmo tempo, cabem {cabem}; juntei {r1} (erro medio {r2})"); PENDENTE.append((n, f"{r0} desenhos ao mesmo tempo na tela, cabem {cabem}: juntou {r1} parecidos, erro {r2}"))
def tabelas_cozinha(d, pares):
    """As tabelas de cores das receitas como a rotina coze.s as le. As mais usadas: um byte por par de pontos. As outras: de 16 em 16, entrelacadas. As que somam a camada 3 ficam numa lista propria."""
    so = {t: i for i, t in enumerate(dict.fromkeys(pares + [t for i, (f, g, t) in zip(d.rom_ordem, d.rom_rec) if g == cena_grande.VAZIO and i not in d.prontos]))}
    com = {t: i for i, t in enumerate(dict.fromkeys(t for i, (f, g, t) in zip(d.rom_ordem, d.rom_rec) if g != cena_grande.VAZIO and i not in d.prontos))}
    assert len(so) < 1022 and len(com) < 1022, (d.cs[0].n, "tabelas demais", len(so), len(com))
    n = len(pares); par = np.zeros(n * 256, np.uint8); cor, luz_ = np.zeros((-(-(len(so) - n) // 16) * 256), np.uint8), np.zeros((-(-len(com) // 4) * 256), np.uint8)
    for t, i in so.items():
        T = d.tabs[t][0]
        if i < n: par[i * 256:i * 256 + 256] = (T[:, None] << 4 | T[None]).reshape(-1); continue
        i -= n; cor[(i >> 4) * 256 + (i & 15) + np.arange(16) * 16] = T * 17         # a cor nas duas metades do byte
    for t, i in com.items():
        for k in range(4): luz_[(i >> 2) * 256 + ((i & 3) << 2) + k + np.arange(16) * 16] = d.tabs[t][k] * 17
    return so, com, par, cor, luz_


def casa_tabelas(d):
    """Duas tabelas de cores que so diferem em cores que nenhum desenho delas usa viram uma. O desenho montado sai igual."""
    vale = [i for i in dict.fromkeys(d.rom_ordem) if i and i not in d.junto and not d.anda[i]]; uso = {}
    for i in vale:
        f, g, t = d.rec[i]; k = (g != cena_grande.VAZIO, t); m = uso.setdefault(k, np.zeros((4, 16), bool)); m[(d.fonte3[g].astype(int) & 3 if k[0] else 0), d.fonte[f].astype(int) & 15] = True
    para, novas = {}, {False: [], True: []}; n0 = len(uso)
    for (com, t), m in sorted(uso.items(), key=lambda x: (-x[1].sum(), x[0])):
        T = np.asarray(d.tabs[t]).copy()
        for e in novas[com]:
            if not ((e[0] != T) & e[1] & m).any(): e[0][m] = T[m]; e[1] |= m; para[com, t] = e[2]; break
        else: novas[com].append([T, m.copy(), len(d.tabs) + sum(map(len, novas.values()))]); para[com, t] = novas[com][-1][2]
    extra = sorted((e for L in novas.values() for e in L), key=lambda e: e[2]); assert [e[2] for e in extra] == list(range(len(d.tabs), len(d.tabs) + len(extra)))
    d.tabs = list(d.tabs) + [e[0] for e in extra]
    for i in vale: f, g, t = d.rec[i]; d.rec[i] = (f, g, para[g != cena_grande.VAZIO, t])
    d.rom_rec = [d.rec[i] for i in d.rom_ordem]; return n0, len(extra)


FILEIRA = float(os.environ.get("FILEIRA", 60))                                                # linhas de TV (de 262) que a fileira nova pode custar, na media da cena; os 10% piores, ate 1,6 vez isto
FILEIRA_DE = {281: 50.}                                    # a selva (281, 282 e 339): a revisa.py troca desenhos prontos por receitas, e com o limite de todas correr ficava mais pesado que antes
PRONTAS, FILEIRAS = [], [float(v) for v in os.environ.get("FILEIRAS", "").split()]          # medida: quantos prontos com outros limites
def prontas(d, FILEIRA=FILEIRA):
    """Montar um desenho da receita custa de 2,6 a 7,5 linhas de TV (coze.s), e uma cena cheia de desenhos unicos (a Feira) nao tem essa sobra. Os que mais pesam nas fileiras que entram,
    nos 4 sentidos, vao prontos para o cartucho (32 bytes em vez de 4), so ate a fileira ficar barata; ou a tabela deles ganha a forma rapida (um byte por par de pontos), se render mais por byte.
    Devolve os prontos, quais deles vao com 2 bits por ponto (ate 4 cores) e as tabelas na forma rapida."""
    n = len(d.tiles); usa = np.zeros(n, bool); usa[d.rom_ordem] = True; tira = {i for i in d.junto if usa[i]}; tab = np.array([t if g == cena_grande.VAZIO else -1 for _, g, t in d.rec] + [-1] * n)[:n]
    custo = np.array([7.5 if g != cena_grande.VAZIO else 5.2 for _, g, t in d.rec] + [0] * n)[:n]; custo[np.asarray(d.anda) > 0] = 0; quatro = {i for i in tira if len(np.unique(d.tiles[i, 0])) <= 4}; par = []
    custo[list(tira)] = 0; custo[list(quatro)] = 3.; JA, JL = cena_grande.JA, cena_grande.JL
    for c in d.cs:
        P = cena_grande.peca(np.asarray(c.mapa).reshape(2, c.h, c.w))[:, :c.alt]; F = []
        for Q, A, L in ((P, JA, JL), (P.transpose(0, 2, 1), JL, JA)):
            for x in range(0, max(1, Q.shape[2] - L + 1), 12):
                for y in range(max(0, Q.shape[1] - A)):
                    for nova, velha in ((Q[:, y + A, x:x + L], Q[:, y:y + A, x:x + L]), (Q[:, y, x:x + L], Q[:, y + 1:y + 1 + A, x:x + L])): F.append(np.setdiff1d(nova, velha))
        vezes = np.zeros(n)
        for e in F: vezes[e] += 1
        while F:
            m = np.array([custo[e].sum() for e in F])
            if max(m.mean(), np.percentile(m, 90) / 1.6) <= FILEIRA: break
            peso = vezes * custo / np.where(np.isin(np.arange(n), list(quatro)), 14., 32.); o = np.argsort(-peso, kind="stable")[:20]; o = o[peso[o] > 0]
            fora = (tab >= 0) & (custo > 2.6); ganho = np.bincount(tab[fora], vezes[fora] * 2.6, minlength=1) / 224; k = int(ganho.argmax())
            if len(par) < 255 and len(o) and ganho[k] > peso[o].mean(): par.append(k); custo[fora & (tab == k)] = 2.6; continue
            if not len(o): break
            custo[o] = 0; tira |= set(o.tolist()); quatro -= set(o.tolist())
    return tira, quatro, par


FONTES, FONTE_DE, FONTE3 = [], {}, {}                                   # os desenhos do SNES, uma copia so para todas as cenas que usam o mesmo conjunto
def junta_fontes(ds):
    """Os desenhos das camadas 1 e 2 entram uma vez no jogo inteiro (uma lista por conjunto, ate 4.096). Os da camada 3 (ate 1.022 por lista), uma vez por banco, porque os dois precisam aparecer juntos."""
    usa = lambda d: len({f for k, i in enumerate(d.rom_ordem) if i not in d.prontos for f in (d.rom_rec[k][0],)})
    for d in sorted(ds, key=lambda d: (-usa(d), d.cs[0].n)):
        ts = ROM[CENAS + d.cs[0].n * 14:][1:3]; us = [d.rom_rec[k] for k, i in enumerate(d.rom_ordem) if i not in d.prontos]
        a, b = {d.fonte[f].tobytes() for f, _, _ in us}, {d.fonte3[q].tobytes() for _, q, _ in us if q != cena_grande.VAZIO}
        F = max((F for F in FONTES if len(a | F["a"].keys()) <= 4096 and len(a & F["a"].keys()) >= min(16, len(a))), key=lambda F: len(a & F["a"].keys()), default=None)
        if F is None: F = dict(ts=ts[0], a={}, f3={}, banco=0, nome=f"{ts[0]}_{len(FONTES)}"); FONTES.append(F)
        for v in sorted(a): F["a"].setdefault(v, len(F["a"]))
        F["f3"].setdefault(ts[1], set()).update(b); FONTE_DE[id(d)] = F, ts[1]
    ks = sorted(FONTES, key=lambda F: (-max([0] + [len(v) for v in F["f3"].values()]), F["nome"])); lotes = []
    for F in ks:                                            # cada lote cabe num banco
        for L in lotes:
            m = {k: L["b"].get(k, set()) | v for k, v in F["f3"].items() if v}
            if L["n"] + len(F["a"]) * 32 + sum(len(v) * 32 for v in ({**L["b"], **m}).values()) < 0x80000 - 8192 and all(len(v) <= 1022 for v in m.values()): break
        else: L = dict(n=0, b={}, F=[]); lotes.append(L); m = {k: v for k, v in F["f3"].items() if v}
        L["n"] += len(F["a"]) * 32; L["b"].update(m); L["F"].append(F)
    dt = ds[0].fonte.dtype; le = lambda L: np.stack([np.frombuffer(x, dt).reshape(8, 8) for x in L])
    for L in lotes:
        bancos.atual = b = bancos.em(FIGURAS, L["n"] + sum(len(v) * 32 for v in L["b"].values()) + 4096)
        for F in L["F"]: F["banco"] = b; vetor("u32", f"fontes_{F['nome']}", longos(le(F["a"])) if F["a"] else [0], "0x{:X}")
        for k, v in L["b"].items(): FONTE3[k, b] = {x: i for i, x in enumerate(sorted(v))}; vetor("u8", f"fonte3_{k}_b{b}", le(sorted(v)).reshape(-1, 2).astype(int) @ np.array([1, 16]))
    bancos.atual = 0; print("desenhos do SNES:", sum(L["n"] for L in lotes) >> 10, "KB das camadas 1 e 2,", sum(len(v) for v in FONTE3.values()) >> 5, "KB da camada 3, em", len(lotes), "bancos")


def limites(n, w, h):
    """Ate onde o lider e a camera vao na cena: esquerda, cima, direita, baixo (cabecalho, C0:A4DD); 128 = o mapa inteiro."""
    z = ROM[CENAS + n * 14 + 10:][:4]
    return (0, 0, w - 1, h - 1) if z[0] & 128 else tuple(z)


def funcoes_magras(fs):
    """As 16 funcoes de cada objeto: quase todas apontam para o mesmo lugar da anterior. Por objeto, onde comeca; ali, 16 bits (ligado = muda nesta funcao) e so os enderecos que mudam."""
    n = len(fs) // 16; ini, r, ja = [], [], {}
    for o in range(n):
        q = [int(v) for v in fs[o * 16:o * 16 + 16]]; m = [k == 0 or q[k] != q[k - 1] for k in range(16)]; b = (sum(1 << k for k in range(16) if m[k]), *(q[k] for k in range(16) if m[k]))
        if b not in ja: ja[b] = n + len(r); r += b
        ini.append(ja[b])
    return ini + r


def cena_completa(nome, numero, cena, cam, estados, n_tiles, so_herois=False, cores_de=None, tiles=None, rola="0", chao_de="", onde=0):
    """cores_de: as 4 paletas da cena; cada pessoa usa a que combina mais com ela."""
    global n_falas
    elenco, usadas = {}, {}

    def indice_fala(tab, k):
        return usadas.setdefault((tab, k), len(usadas))

    def indice_elenco(tipo, n):
        return elenco.setdefault((tipo, n), len(elenco))

    if hasattr(cena, 'cabecalho') and telas_do_roteiro(cena.cabecalho, cena.roteiro)[4] >> 4 & 3 == 3: estados = {**estados, 'dobra': True}      # F1
    if hasattr(cena, 'cabecalho') and coberta(numero): estados = {**estados, 'dobra': True}      # a mesma marca, sem a tabela dobro_cN: o F1 nao tinge o cenario (tela.c, clarao_coberto)
    t = Traduzido(cena.roteiro, indice_fala, indice_elenco, estados)
    if t.sem_copia and rola != "0": raise ValueError(f"cena {numero}: copia de mapa sem area {t.sem_copia}")
    comandos[0] += t.total
    comandos[1] += sum(t.fora.values())
    linhas = []
    gira = cores_animadas(cena.roteiro); roteiro_cru = Roteiro(cena.roteiro)
    # No SNES o 88 20 gira a paleta, e todo desenho com a mesma paleta gira junto (o redemoinho do portal sao 2 objetos, 87 e 88,
    # e o roteiro so manda girar o 87). Quem tem as mesmas cores de alguem que gira entra no grupo dele: divide a vaga de cor (pal bits 2-4).
    grupo_de = {}
    if cores_de and gira:
        por_cor, vezes = {}, {}
        for i in roteiro_cru.cmd.values():             # dois objetos com o mesmo desenho tambem dividem a paleta (49, 134, 416)
            if i[0] in (0x82, 0x83): vezes[i[0] - 0x81, i[1]] = vezes.get((i[0] - 0x81, i[1]), 0) + 1
        for k in elenco:
            if k[0] and k != (1, 150):
                por_cor.setdefault(Personagem(*k).cor[:16].tobytes(), []).append(k)
        for ks in por_cor.values():
            if (len(ks) > 1 or vezes.get(ks[0], 0) > 1) and set(ks) & gira and len(set(grupo_de.values())) < 7:
                g = len(set(grupo_de.values())) + 1
                for k in ks: grupo_de[k] = g
        gira = gira | set(grupo_de)
        if grupo_de: print("cena", numero, "gira", sorted(gira), "grupos", grupo_de)
    luz_m, luz_linhas = (luz.mapa(cena) if cores_de and hasattr(cena, "cabecalho") and numero not in SEM_LUZ and not getattr(cena, "tinge", None) else None), {}     # parte 13: raios de luz por cima da gente; a nevoa que ja entrou nas cores (tinge) nao conta de novo: 23 cenas com a gente desbotada
    poses_cena = poses_do_roteiro(cena.roteiro)
    for tipo, n in elenco:
        no_portal = bool(cores_de) and portal.tem(roteiro_cru, tipo, n)
        pre = 0
        if (tipo, n) == (1, 150) or so_herois and tipo:
            f, cores, pal = ficha(None, "cobertor"), IGUAL, pal_cob | 0x40     # 0x40: mascara feita do cenario; o 8E 00 nao a esconde
        else:
            p, pre = Personagem(tipo, n), 0
            # O redemoinho do portal guarda as cores do desenho (troca na copia), e nao o quadro ja pintado: no pintado as cores repetidas
            # do degrade (ida e volta) viravam a mesma e as 13-15 (que o 88 8D poe na hora) ficavam transparentes (manchas do cenario)
            # da Catedral (129) em diante os herois usam uma ficha so com a tabela de cores da cena (troca na copia): as prontas, uma por cena,
            # passavam dos 16 MB que o emulador de teste abre (a musica 17 do comeco ficava fora e o titulo pulava) [CERTO]
            # Parte 10 (16/12/2026): o Crono, a Marle e a Lucca usam a ficha unica em todas as cenas (as prontas, ~70 KB cada, se repetiam por banco: ~2 MB)
            # parte 13: na 132 (a luta mais pesada) a Lucca e o Frog voltam a ficha pronta da cena: a copia vai direto do cartucho, sem a troca byte a byte
            pronta_luta = tipo == 0 and n in (2, 4) and numero in PRONTOS_LUTA
            f = ficha(p, f"portal_{n}", portal.desenhos(n)) if no_portal else None if cores_de and (numero, tipo, n) in GENTE_PRONTA else ficha(p, lut=lc if (tipo, n) == (0, 0) and list(lc) != list(range(len(lc))) else None)      # a pronta, nas cores da cena, so onde a troca na copia atrasa o quadro
            if f: POSES.setdefault(f, set()).update({None} if tipo == 0 else poses_cena.get((tipo, n), set()))
            if (tipo, n) == (0, 0):
                cores, pal = lc, 3
                # parte 11: a ficha do Crono ja sai nas cores da paleta 3 e sem espelho (lut=lc). O jogo copia o pedaco direto
                # (8 palavras longas); a tabela lc (0x20) so serve ao giro 88 (troca_girada). Custa ~12 KB na parte fixa
                if f is not None and list(lc) != list(range(len(lc))):
                    pre = 0x20
            elif cores_de:
                pcor = cena_grande.tingida(getattr(cena, 'tinge', None), p.cor); d13, hh = luz.dist_gente(pcor[:13]), sum(mede_gente({k: 1})[1][0] for k in ([k for k in grupo_de if grupo_de[k] == grupo_de[tipo, n]] if (tipo, n) in grupo_de else [(tipo, n)]))      # quem divide a cor fica na mesma paleta
                pal = min(range(4), key=lambda k: hh @ d13[:, cores_de[k]].min(1) * (1 if k == 2 else 1.02))
                if tipo and not no_portal and (tipo, n) not in grupo_de and not getattr(cena, 'tinge', None): pal = com_desenho(p, d13, cores_de, hh, pal)
                cores = [0] + [int(v) + 1 for v in d13[1:, cores_de[pal]].argmin(1)]
                if (tipo, n) in grupo_de or tipo == 0 or no_portal:      # heroi: 13 a 15 sao a arma; os outros: as 15 cores (as 13-15 o roteiro troca: 88 8D)
                    cores = [0] + [int(v) + 1 for v in luz.dist_gente(pcor[:16])[1:, cores_de[pal]].argmin(1)]
            else:                                           # todos na paleta da gente, pela cor mais parecida
                cores, pal = [0] + [int(v) + 1 for v in distancias(p.cor[:13])[1:, pal_gente].argmin(1)], 2
        cores = tuple(list(cores) + [0] * (16 - len(cores)))
        if f is None:
            if tipo == 0 and (n > 2 and not (n == 4 and numero in COM_FROG) or n in AUSENTES.get(numero, ())):      # ali ainda nao entraram no grupo: so o lugar deles na lista (o Frog entra na 129)
                linhas.append(f"{{&{ficha(None, 'cobertor')},0,2}}")
            elif (tipo, n) in gira:                         # comando 88: o jogo troca as cores na copia, por este mapa
                if cores not in tabelas_cor:
                    tabelas_cor[cores] = f"cores_{len(tabelas_cor)}"
                    antes_c = bancos.atual; bancos.atual = 0; vetor("u8", tabelas_cor[cores], cores); bancos.atual = antes_c      # na parte fixa: serve a cenas de bancos diferentes
                linhas.append(f"{{&{ficha_pronta(p, cores)},{tabelas_cor[cores]},{pal | 0x80 | grupo_de.get((tipo, n), 0) << 2}" + (",1" if no_portal else "") + "}")
            else:
                linhas.append(f"{{&{ficha_pronta(p, cores)},0,{pal}}}")
            continue
        if cores not in tabelas_cor:
            tabelas_cor[cores] = f"cores_{len(tabelas_cor)}"
            antes_c = bancos.atual; bancos.atual = 0; vetor("u8", tabelas_cor[cores], cores); bancos.atual = antes_c      # na parte fixa: serve a cenas de bancos diferentes
        if luz_m is not None and cores_de and not ((tipo, n) == (1, 150) or so_herois and tipo):     # parte 13: as cores dele na luz (luz.py)
            b = pal                                         # a linha de cores que serve de dia pode nao ter a cor dele na sombra: a bola verde da 339 ficava marrom debaixo das arvores
            if tipo and not no_portal and (tipo, n) not in grupo_de and luz_m[3] >= .85:      # raio que so pega parte do corpo (o rei da 200, 70%): fica a de sempre
                dl, hh = luz.dist_gente(luz.clareia(np.asarray(p.cor[:13]), luz_m[1], luz_m[2])), mede_gente({(tipo, n): 1})[1][0]; quer = lab(luz.clareia(np.asarray(p.cor[:13]), luz_m[1], luz_m[2]) / 31); peso_ = hh / max(1e-9, hh.sum())
                tom_ = lambda k: float(((peso_ @ (LAB_MD[np.array(cores_de[k])[dl[:, cores_de[k]].argmin(1)]] - quer)) ** 2).sum()); erra = lambda k: hh @ dl[:, cores_de[k]].min(1) + 2 * hh.sum() * tom_(k); b = min((k for k in range(4) if len(cores_de[k])), key=erra)
                if erra(b) < TROCA_LUZ * erra(pal): print("  outra linha de cores na luz ou na sombra: cena", numero, "pessoa", (tipo, n), pal, "->", b, "erro %.1f -> %.1f, tom %.1f -> %.1f, coberto %.2f" % (erra(pal), erra(b), tom_(pal), tom_(b), luz_m[3]))
                else: b = pal
            luz_linhas[len(linhas)] = list(luz.lista(p.cor[:16], cores, cores_de[b], luz_m[1], luz_m[2], (tipo, n) == (0, 0) and pre == 0x20)) + [16 | b << 2 if b != pal else 0]      # o 17o byte: a linha de cores (objetos.c, luz_ve)
        linhas.append(f"{{&{f},{tabelas_cor[cores]},{pal | grupo_de.get((tipo, n), 0) << 2 | pre}" + (",1" if no_portal else "") + "}")
    textos, funcs = [encurta(codificar(fala(tab & 0x3FFFFF, k))) for tab, k in usadas], funcoes_magras(t.funcoes); com_luz = luz_m is not None and bool(luz_m[0].any())
    tam3 = sum(map(len, textos)) + 8 * len(textos) + len(t.codigo) + 2 * len(funcs) + (cena.prop.size if rola == "0" else 0) + (luz_m[0].size // 8 + 24 * len(linhas) if com_luz else 0) + 2048 
    k3 = tuple(t.codigo); b3 = MESMO_ROTEIRO.get(k3, 0); mesmo = b3 and b3 % 4 == 3 and tam3 <= bancos.espaco(b3) and bancos.cabe(b3)       # outra cena com o mesmo roteiro: no banco dela, para o que e igual entrar uma vez so
    if mesmo: bancos.cena.add(b3)
    bancos.atual = MESMO_ROTEIRO[k3] = b3 if mesmo else bancos.em(3, tam3)
    vetor_unico("u16", f"falas_{nome}", junta_falas(textos))
    n_falas += len(usadas)
    vetor_unico("u8", f"cod_{nome}", t.codigo)
    vetor_unico("u16", f"func_{nome}", funcs)
    crono = next((o for o in range(t.n) if t.codigo[t.funcoes[o * 16]:][:2] == [0x57, 0] or
                 any(t.codigo[k:k + 2] == [0x57, 0] for k in range(t.funcoes[o * 16], t.funcoes[o * 16 + 1]))), 1)      # sem o Crono (108): o objeto 1, vazio
    s = saidas(numero)
    col_est, colisao = 0, f"colisao_{nome},coltab_{nome}"
    if rola == "0":
        chao, qual = np.unique(cena.prop.reshape(-1, 3), axis=0, return_inverse=True)
        vetor_unico("u8", f"colisao_{nome}", qual.reshape(-1)); vetor_unico("u8", f"coltab_{nome}", chao.reshape(-1))       # o numero do chao em cada bloco e a lista dos 3 bytes
    else: col_est, colisao = 0, f"(const u8 *)indice_{nome},{chao_de}"               # com rolagem o chao vem dentro do bloco (em_blocos)
    if luz_linhas and com_luz:                              # parte 13: mapa da luz e tabelas claras, num banco da cena que a luta nao troca (vaga 1)
        tam = luz_m[0].size // 8 + 18 * len(set(map(tuple, luz_linhas.values()))) + 4 * len(linhas) + 64
        # o 13 (efeitos das tecnicas) fica na vaga 1 tambem na luta
        bl = [b for b in sorted(bancos.cena) if b and ((b % 4 != 1 or b == BANCO_EF) and tam <= bancos.espaco(b))]
        if not bl:                                          # nenhum dos bancos da cena serve: outro, em vaga livre que nao seja a 1
            serve = lambda b: b % 4 != 1 and b not in bancos.cena and bancos.cabe(b) and tam <= bancos.espaco(b)
            bl = [b for b in sorted(bancos.uso, reverse=True) if serve(b)]
            for _ in range(4 if any(all(b % 4 != v for b in bancos.cena) for v in (0, 2, 3)) and not bl else 0):
                b = bancos.novo()
                if serve(b): bl = [b]; break
            bancos.cena.update(bl[:1])
        if bl:
            antes = bancos.atual; bancos.atual = bl[0]
            vetor_unico("u8", f"luzm_{nome}", np.packbits(luz_m[0].reshape(-1) > 0, bitorder="little"))
            feitas_l = {}
            for i, L in sorted(luz_linhas.items()):
                if tuple(L) not in feitas_l:
                    feitas_l[tuple(L)] = f"luzt_{nome}_{len(feitas_l)}"
                    vetor_unico("u8", feitas_l[tuple(L)], L)
            poe(f"const u8 *const luzs_{nome}[] BANCO({bancos.atual})={{" + ",".join(feitas_l[tuple(luz_linhas[i])] if i in luz_linhas else "0" for i in range(len(linhas))) + "};", 4 * len(linhas) + 2)
            bancos.atual = antes
            LUZES.append(f"{{{numero | luz.atras(cena) << 15},luzm_{nome},luzs_{nome}}}"); cab.append(f"extern const u8 luzm_{nome}[];\nextern const u8 *const luzs_{nome}[];")
            print(nome, "luz", int(luz_m[0].sum()), "blocos, cor", luz_m[1].round(1), "tabelas", len(feitas_l), "banco", bl[0])
        else:
            print(nome, "luz: sem banco fora da vaga 1", {b: bancos.uso[b] for b in bancos.cena})
    bancos.atual = 0
    poe(f"static const Roteiro rot_{nome}={{cod_{nome},func_{nome},{t.n},{crono}}};"); poe_em(onde, f"static const Elenco elenco_{nome}[]={{{','.join(linhas)}}};", 16 * len(linhas) + 2)
    poe_em(onde, f"static const Saida sai_{nome}[]={{" + ",".join("{%s}" % ",".join(map(str, x)) for x in s) + "};", 12 * len(s) + 2)
    h, w = cena.prop.shape[:2]
    vagas = ",".join(str(next((b for b in bancos.cena if b % 4 == v), 0)) for v in range(4))
    lim = "{%s}" % ",".join(map(str, limites(numero, w, h)))
    cenas.append(f"{{{numero},{n_tiles},{tiles or "tiles_" + nome},{f"mapa_{nome},frente_{nome}" if rola == "0" else "0,0"},pal_{nome},{"gente_" + nome if cores_de else "pal_gente"},{cam[0]},{cam[1]},{colisao},{w},{h},"
                 f"&rot_{nome},elenco_{nome},sai_{nome},{len(s)},falas_{nome},{{{vagas}}},{rola},{ROM[CENAS + numero * 14]},{int(col_est)},{lim}}}")
    print(nome, "roteiro", t.n, "objetos", len(t.codigo), "bytes; por fazer", {"%02X" % k: v for k, v in t.fora.items()})


cena_completa("quarto", 2, quarto, (256, 16), {(19, 18, 27, 28, 19, 2): 0, (51, 50, 59, 60, 19, 2): 1}, n1)
cena_completa("cozinha", 1, casa, (0, 0), {}, n2)

for d in feitas:
    em_blocos(d); n_t = casa_tabelas(d); TABELAS[0] += n_t[0]; TABELAS[1] += n_t[1]; d.prontos, d.quatro, d.pares = prontas(d, FILEIRA_DE.get(d.cs[0].n, FILEIRA)); PRONTAS.append((len(d.prontos), len(d.quatro), len(d.pares), sum(i in d.junto for i in d.rom_ordem)) + tuple(prontas(d, v)[:0] or tuple(map(len, prontas(d, v))) for v in FILEIRAS))
junta_fontes(feitas)
for d in feitas:
    g = "_".join(str(c.n) for c in d.cs)
    CENA_AGORA[0] = g
    bancos.cena, bancos.luta = set(), any(tem_luta(c.z.roteiro) for c in d.cs)
    quatro, pares = d.quatro, d.pares; pr = d.prontos - quatro; num_pr = {i: 0xFF0000 | k for k, i in enumerate(sorted(pr))} | {i: 0xFE0000 | k for k, i in enumerate(sorted(quatro))}; so, com, tab_par, tab_cor, tab_luz = tabelas_cozinha(d, pares)
    pesa = dict(receitas=len(d.rom_rec) * 3, metades=d.metades.size * 2, blocos=d.blocos.size * 2 + d.metas.size, tabelas=tab_par.size + tab_cor.size + tab_luz.size, prontos=len(pr) * 32 + len(quatro) * 18, solta=sum(9000 * bool(c.z.solta) for c in d.cs), pedacos=d.pecas.nbytes,
                mapas=sum(c.indice.nbytes for c in d.cs) + d.mapas.nbytes, lugares=sum({id(c.lugar): sum(len(q) * 2 for q, _ in faixas_de_lugares(c)) for c in d.cs}.values()), copias=sum(sum(x.size for x in c.remendos) for c in d.cs), animacao=sum(len(d.ciclo[i]) for c in d.cs for i in c.an) * 32)
    PESO[g] = pesa; tam = sum(pesa.values()) + 4000 + 700 * len(d.cs)
    if tam > 300000: print("grupo pesado", g, {k: v >> 10 for k, v in pesa.items()})
    tam += 1536 * len(d.cs)                                 # elenco, rola, animacoes, saidas e areas de cada cena (poe_em)
    bt = bancos.em(0, tam); USOU = (g, bt, bancos.uso[bt], tam); F, k3 = FONTE_DE[id(d)]; bancos.atual = bt      # os desenhos do SNES moram na janela das figuras, trocada na hora do uso
    f_nome, bf, F3 = f"fontes_{F['nome']}", F["banco"], FONTE3.get((k3, F["banco"]), {}); f3_nome = f"fonte3_{k3}_b{bf}"; f_num, f3_num = [F["a"].get(x.tobytes()) for x in d.fonte], [F3.get(x.tobytes()) for x in d.fonte3]
    # receita em 3 bytes: 12 bits do par (camada 3 + 1, tabela de cores), 12 do desenho do SNES. Par FF0 a FFF: ja vem pronto; FE0 a FEF: pronto com ate 4 cores (o resto e o numero dele, 16 bits)
    rec = [num_pr[i] if i in num_pr else (f_num[f], 0 if q == cena_grande.VAZIO else f3_num[q] + 1, (so if q == cena_grande.VAZIO else com)[t]) for i, (f, q, t) in list(zip(d.rom_ordem, d.rom_rec))[d.rec_de - 1:]]
    ing = {p: k for k, p in enumerate(sorted({v[1:] for v in rec if type(v) is tuple}))}; assert len(ing) < 0xFE0 and len(pr) < 65536, (cs, len(ing), len(pr))
    vetor("u32", f"ingredientes_g{g}", [a << 16 | b for a, b in ing] or [0]); vetor("u8", f"receitas_g{g}", [x for v in rec for x in ((ing[v[1:]] << 12 | v[0]) if type(v) is tuple else v).to_bytes(3, "big")])
    if pr: vetor("u32", f"prontas_g{g}", longos(np.stack([d.tiles[i, 0] for i in sorted(pr)])), "0x{:X}", alinha=32); print("grupo", g, "desenhos prontos", len(pr), "de", len(d.rec), "| de mistura", len(d.junto))
    if quatro:                                              # ate 4 cores: as cores (4 bits cada) e 2 bits por ponto
        L4 = []
        for i in sorted(quatro): x = d.tiles[i, 0]; cs4 = np.unique(x); z = np.searchsorted(cs4, x).reshape(-1, 8); v = [int(q) for q in cs4] + [0] * (4 - len(cs4)); L4 += [v[0] << 12 | v[1] << 8 | v[2] << 4 | v[3]] + (z @ (1 << np.arange(14, -1, -2))).tolist()
        vetor("u16", f"quatro_g{g}", L4, "0x{:X}")
    vetor("u16", f"metades_g{g}", d.metades.reshape(-1), "0x{:X}"); vetor("u16", f"blocos_g{g}", d.blocos.reshape(-1), "0x{:X}"); vetor("u8", f"metas_g{g}", d.metas.reshape(-1)); vetor("u16", f"pecas_g{g}", d.pecas.reshape(-1)); vetor("u16", f"mapas_g{g}", d.mapas)
    vetor("u8", f"tabpar_g{g}", tab_par)
    if tab_cor.size: vetor("u8", f"tabcor_g{g}", tab_cor)
    if tab_luz.size: vetor("u8", f"tabluz_g{g}", tab_luz)
    vivas = []; fundos = {ch: v for c in d.cs for ch, v in c.z.fundo_cor.items()}; chaves = sorted({c for c, _ in d.vivas.values()} | set(fundos))
    for k, ch in enumerate(chaves):
        q = sorted(i for i, (c, _) in d.vivas.items() if c == ch); assert (0 < ch[0] or len(ch) > 2) and ch[0] < 256 and ch[1] < 256
        fu = [int(cena_grande.perto_md(v)) for v in fundos[ch]] if ch in fundos else None
        fora = luz_apagada(d, q) if ch[0] and not fu else None; fora and print("  luzes apagadas pelo facho no grupo", g, dict(zip(q, fora)))
        vetor("u8", f"vagas_g{g}_{k}", [p * 16 + j + 1 for p, j in q] + [0] * (fu is not None)); vetor("u16", f"viva_g{g}_{k}", [palavra(x) for e in range(ch[1]) for x in [d.vivas[i][1][e] for i in q] + ([fu[e]] if fu else [])] + [palavra(x) for x in fora or ()], "0x{:X}")
        vivas.append(f"{{vagas_g{g}_{k},viva_g{g}_{k},{ch[0]},{ch[1]},{len(q) + (fu is not None) + 128 * all(compasso_gira(c, ch) for c in d.cs) + 64 * bool(fora)}}}")
    if vivas: bancos.atual = 0; poe(f"static const CorViva vivas_g{g}[]={{" + ",".join(vivas) + "};"); bancos.atual = bt
    for c in d.cs:
        n = c.n
        if c is not d.cs[0] and bancos.uso[bt] - USOU[2] > tam: print('grupo', g, 'passou do espaco pedido:', bancos.uso[bt] - USOU[2], tam)
        bancos.cena, bancos.atual = {bt}, bt
        vetor_unico("u16", f"indice_c{n}", c.indice)
        lug = faixas_de_lugares(c); lug_c = f"lugar_c{n}_0-{lug[0][1]}" if lug else f"conta_{d.conta}"
        for p, (q, _) in enumerate(lug): vetor_unico("u16", f"lugar_c{n}_{p}", q)
        if c.conta:
            CONTAS.add(d.conta)
            if d.muitas: lug_c = f"(const u16 *)contas_{d.conta}"
        elif d.muitas: poe(f"const u16 *const lugares_c{n}[] BANCO({bt})={{" + ",".join(f"lugar_c{n}_{p}-{o}" for p, (_, o) in enumerate(lug)) + "};", 4 * len(lug) + 2); cab.append(f"extern const u16 *const lugares_c{n}[];"); lug_c = f"(const u16 *)lugares_c{n}"
        pecas, quadros, animas = cena_grande.peca(np.asarray(c.mapa).reshape(2, c.h, c.w)), [], []
        for r in c.an_regs:                                 # por registro: os desenhos dele, os quadros prontos e onde aparecem (longe da tela, nao precisa mandar)
            grupo = [i for i in c.an if int(d.anda[i]) == 1 + r.num]
            if not grupo: continue
            assert [int(c.lugar[i]) - cena_grande.MEXE for i in grupo] == list(range(int(c.lugar[grupo[0]]) - cena_grande.MEXE, int(c.lugar[grupo[0]]) - cena_grande.MEXE + len(grupo)))
            ls, cs_ = np.nonzero(np.isin(pecas, grupo).any(0)); caixa = [0, 0, c.w - 1, c.alt - 1] if len(ls) and ls.max() >= c.alt else [int(v) for v in (cs_.min(), ls.min(), cs_.max(), ls.max())]      # na folha: pode aparecer em qualquer area
            assert max(caixa) < 256
            quadros = [d.ciclo[i][q] for q in range(len(r.quadros)) for i in grupo]; vetor_unico("u32", f"mexe_c{n}_{len(animas)}", longos(np.stack(quadros)))
            animas.append(f"{{{{{','.join(map(str, r.passos))}}},mexe_c{n}_{len(animas)},{{{','.join(map(str, r.qual))}}},{r.num},{int(c.lugar[grupo[0]]) - cena_grande.MEXE},{len(grupo)},{{{','.join(map(str, caixa))}}}}}")
        vetor_unico("u16", f"pal_c{n}", cor_md(d.pal[0]) + cor_md(d.pal[1]), "0x{:X}")
        vetor_unico("u16", f"gente_c{n}", cor_md(d.gente), "0x{:X}")
        bancos.atual = 0
        if animas: poe_em(bt, f"static const AnimaCena anima_c{n}[]={{" + ",".join(animas) + "};", 36 * len(animas) + 2)
        e, di, t, f = c.limites
        bancos.atual = bt; rem_c = solta_da_cena(c, d) + remendos_da_cena(c); bancos.atual = 0
        if getattr(c.z, 'luz', None) is not None: LUZ[n] = c.z
        parte, sobra, lista = {}, {}, []                    # 2E 4x e 5x que muda so parte das cores do cenario: a lista de quais e, na cor de mistura que escurece, o que sobra dela (resto_cor.py)
        import resto_cor
        for i in cena_grande.tintas(c.z):
            if i[2] < 0x80 and i[1] == 0x50 and (i[2], i[3]) not in sobra: sobra[i[2], i[3]] = resto_cor.resto(c, i[2], i[3], {16 * p + j + 1: v[0] for (p, j), v in d.vivas.items()})
        for i in cena_grande.tintas(c.z):
            if i[2] < 0x80:
                b, usadas = c.mascaras[i[2], i[3]]; s = sobra.get((i[2], i[3]))
                if s or b != usadas or quem_tinta(c.z, i) != cena_grande.quem_tinta(i):
                    tn = [s[0] if s else b] + ([s[1][k] << 16 | s[1][k + 1] for k in range(0, 32, 2)] if s and i[1] == 0x50 else [])
                    k = next((k for k in range(len(lista) - len(tn) + 1) if lista[k:k + len(tn)] == tn), len(lista)); lista += tn if k == len(lista) else []; assert k < 256, ("tintas", n)
                    parte[i] = k, quem_tinta(c.z, i) | (4 if len(tn) > 1 else 0)
        if parte: poe(f"static const u32 tintas_c{n}[]={{" + ",".join("0x%X" % b for b in lista) + "};")
        dobro = 0                                           # F1 que dobra a cor do cenario (tela.c): o dobro da cor do SNES em cada uma das 32, 0 a 62; 255 = cor viva, fica com a conta comum
        if cena_grande.telas_do_roteiro(c.z.cabecalho, c.z.roteiro)[4] >> 4 & 3 == 3 and any(i[0] == 0xF1 and i[1] for i in Roteiro(c.z.roteiro).cmd.values()):
            us_, u_ = c.uso; cor_ = cena_grande.rgb_de(u_).astype(float); m_ = us_ @ cor_ * 2 / np.maximum(us_.sum(1), 1e-9)[:, None]
            for p, j in d.vivas: m_[16 * p + j + 1] = 255
            m_ = arredonda_dobro(m_)
            dobro = f"dobro_c{n}"; poe(f"static const u8 {dobro}[]={{" + ",".join(str(int(round(v))) for v in m_.reshape(-1)) + "};"); print("  o F1 dobra a cor da cena", n)
        claro = 0                                           # 2E 4x sobre quase todo o cenario (tela.c): a cor do SNES em dobro (0 a 62) e quanto ela sobe com o clarao inteiro, em cada uma das 32
        fx = [i for i in Roteiro(c.z.roteiro).cmd.values() if i[0] == 0x2E and i[1] >> 4 == 4 and i[2] < 0x80 and i[3] >= 0x28 and max(i[4] >> 4, i[4] & 15) > 2]
        if fx:
            import copy
            us_, u_ = c.uso; cor_ = cena_grande.rgb_de(np.where(u_ < cena_grande.VIVO, u_, 1)).astype(float); g_ = np.ones(len(u_)); dn_ = np.unique(np.concatenate([np.arange(i[2], min(128, i[2] + i[3])) for i in fx]))
            if not c.z.pesos:                               # quantas camadas cada cor soma: o cenario inteiro refeito com as cores do comando 8 tons acima e 8 abaixo
                zp_ = copy.copy(c.z); zp_.vivas = {}; an_ = cena_grande.composta(zp_); sobe = {}
                for de_ in (8, -8):
                    z_ = copy.copy(zp_); z_.cor = z_.cor.copy(); z_.cor[dn_] = np.clip(z_.cor[dn_].astype(int) + de_, 0, 31); dp_ = cena_grande.composta(z_)
                    for k_ in (0, 2):
                        v_, x_ = np.unique(an_[k_], return_inverse=True); x_ = x_.reshape(-1); w_ = np.bincount(x_)
                        dif = np.abs(cena_grande.rgb_de(dp_[k_]).astype(float) - cena_grande.rgb_de(an_[k_])).max(-1).reshape(-1); m_ = np.bincount(x_, dif) / w_ / 8
                        for a_, b_ in zip(v_, m_): sobe[int(a_)] = max(sobe.get(int(a_), 0), float(b_))
                g_ = np.array([sobe.get(int(k_), 1.) for k_ in u_])
            t_ = np.maximum(us_.sum(1), 1e-9)[:, None]; b_ = us_ @ cor_ / t_; s_ = us_ @ np.maximum(0, 31 * np.minimum(g_, 2)[:, None] - cor_) / t_; b_ *= 2
            if c.nada < .02: s_[0] = 31                      # sem fundo vazio, o preto da cena e desenho e clareia junto (107, 242)
            for p, j in d.vivas: b_[16 * p + j + 1] = 255
            pt_ = np.array([[v_ >> k_ & 7 for k_ in (1, 5, 9)] for v_ in cor_md(d.pal[0]) + cor_md(d.pal[1])]).sum(1) * 31 / 7; tt_ = t_[:, 0]; so_ = tt_ * (pt_ > 1.5 * b_[:, :3].sum(1) / 2 + 4)      # a cor da paleta vale o dobro da que se ve: mora na sombra do video
            if so_.sum() > .05 * tt_.sum() or (us_[:, g_ > 1.5].sum() > .05 * tt_.sum()):      # sem sombra e sem soma de camadas a conta comum da o mesmo
                claro = f"claro_c{n}"; poe_em(bt, f"static const u8 {claro}[]={{" + ",".join(str(int(round(v))) for v in np.hstack([b_, s_]).reshape(-1)) + "};", 194); print("  clarao na cena", n, "| na sombra %.0f%%, somam duas camadas %.0f%%" % (100 * so_.sum() / tt_.sum(), 100 * us_[:, g_ > 1.5].sum() / tt_.sum()))
        if any(i[0] == 0xD8 for i in Roteiro(c.z.roteiro).cmd.values()):      # a magia com camada 3 tira a nevoa da cena
            seca = sem_nevoa(d, c, [x.n for x in d.cs])
            if seca is not None:
                assert not claro, ("clarao e nevoa na mesma cena", n); poe_em(bt, f"static const u16 seca_c{n}[]={{" + ",".join("0x%X" % v for v in seca) + "};", 128); claro = f"(const u8 *)seca_c{n}"
        if any(sobra.values()): print("  sobra de cor na cena", n, [q for q, s in sobra.items() if s], len(lista) * 4, "bytes")
        poe_em(bt, f"static const Rola rola_c{n}={{{rem_c}{f'vivas_g{g}' if vivas else 0},metas_g{g},{d.cobre_de},{lug_c},{f'anima_c{n}' if animas else '0'},receitas_g{g}-{3 * (d.rec_de - 1)},ingredientes_g{g},{f'prontas_g{g}' if pr else 0},{f'quatro_g{g}' if quatro else 0},tabpar_g{g},{f'tabcor_g{g}' if tab_cor.size else 0},{f'tabluz_g{g}' if tab_luz.size else 0},{f3_nome if F3 else 0},mapas_g{g},indice_c{n},pecas_g{g},blocos_g{g},metades_g{g},{c.z.prop.shape[0]},{c.w},{c.alt},{c.topo},{len(tab_par) // 256},{c.folga},{d.muitas},{bf},{e},{di},{t},{f},{len(animas)},{len(vivas)},{int(c.z.volta)},{f'tintas_c{n}' if parte else 0},{dobro},{claro}}};", 180)
        if d.tinge: TINGIDAS.append((n, cor_md(d.crono))); c.z.tinge = d.tinge
        cena_completa(f"c{n}", n, c.z, (0, 0), {'cheia': c.nada < .02} | {t: k for k, t in enumerate(copias(n))} | {('cor', i): (chaves.index(ch), e) for i, (ch, e) in getattr(c.z, 'troca_cor', {}).items() if ch in chaves} | {('tinta', i): v for i, v in parte.items()}, max([0] + [int(v) + 1 for v in c.lugar if v >= cena_grande.MEXE]), cores_de=[[luz.VIVA if (p, j) in d.vivas else v for j, v in enumerate(d.pal[p])] for p in (0, 1)] + [d.gente, d.crono], tiles=f_nome, rola=f"&rola_c{n}", onde=bt, chao_de="0")
print("prontos, 2 bits, pares, obrigatorios:", [sum(p[k] for p in PRONTAS) for k in range(4)], *(f"| {v}: {[sum(p[4 + i][k] for p in PRONTAS) for k in range(3)]}" for i, v in enumerate(FILEIRAS)))
cab.append(f"typedef struct {{u16 cena, pal[16];}} Tingida; extern const Tingida tingidas[]; \n#define N_TINGIDAS {len(TINGIDAS)}")
poe("const Tingida tingidas[]={" + ",".join("{%d,{%s}}" % (n, ",".join(map(str, p))) for n, p in TINGIDAS or [(0xFFFF, [0])]) + "};")
for b, q in SOLTAS.items(): bancos.atual, antes_f = b, bancos.uso[b]; vetor("u16", f"trechos_b{b}", [v for t in q for v in t], "0x{:X}"); bancos.uso[b] = antes_f + 2      # o tamanho ja foi contado
bancos.atual, bancos.luta = 0, False                        # parte 13: cenas com raios de luz por cima da gente (luz.py)
cab.append("typedef struct {u16 cena; const u8 *mapa; const u8 *const *tab;} LuzCena;   // mapa: 1 bit por bloco de 16x16, ligado onde ha luz; tab: por desenho do elenco, a troca clara (0 = nao muda)")
poe("const LuzCena luz_cenas[]={" + ",".join(LUZES + ["{0xFFFF,0,0}"]) + "};")
cab.append(f"extern const LuzCena luz_cenas[];\n#define N_LUZ_CENAS {len(LUZES)}")
bancos.atual = 0                                            # baus: na parte fixa (poucos bytes), lidos ao desenhar e ao abrir
for n in sorted({c.n for d in feitas for c in d.cs}):            # sem desenho no mapa: abre igual, e nada muda na tela (bloco FFFF)
    b_ = [(x, y, v, i, [0xFFFF]) for x, y, v, i in baus_rom(n) if (x, y) not in baus_bloco(n)]
    if b_: BAUS_CEL[n] = BAUS_CEL.get(n, []) + b_
for n, lst in sorted(BAUS_CEL.items()):
    vetor("u16", f"baus_c{n}", [w for x, y, v, i, cel in lst for w in [x | y << 8, i, v] + cel], "0x{:X}")
poe("const BausCena baus_cenas[]={" + ",".join(f"{{{n},{len(l)},baus_c{n}}}" for n, l in sorted(BAUS_CEL.items())) + "};")
cab.append("typedef struct {u16 cena, n; const u16 *b;} BausCena;   // b: por bau, x | y << 8, numero (bit em 7F0001), conteudo e o bloco do bau aberto")
cab.append(f"extern const BausCena baus_cenas[];\n#define N_BAUS_CENAS {len(BAUS_CEL)}\n#define BAU_PALAVRAS 4")
print("baus", {n: len(l) for n, l in BAUS_CEL.items()})


class Escura:
    """Cena toda preta, que so existe pelo roteiro (a 271: o sonho, e o sino do comeco)."""
    def __init__(self, n):
        self.roteiro, self.prop = u16(CENAS + n * 14 + 8) & 0x3FF, np.zeros((16, 16, 3), np.uint8)


bancos.cena = set()
bancos.atual = bancos.escolhe(4000)
vetor("u32", "tiles_escuro", [0] * 8), vetor("u16", "mapa_escuro", [0] * (2 * LC * LL)), cab.append("#define frente_escuro ((const u8 *)mapa_escuro)"), vetor("u16", "pal_escuro", [0] * 32)
cena_completa("escuro", 271, Escura(271), (0, 0), {}, 1, so_herois=True)
for n_ in PRETAS:                                           # cenas pretas com gente (108: a Marle no vazio, depois da chegada da Lucca)
    cab.append("".join(f"#define {q}_e{n_} {q}_escuro\n" for q in ("mapa", "frente", "pal")))
    cena_completa(f"e{n_}", n_, Escura(n_), (0, 0), {}, 1, tiles="tiles_escuro")
poe("const Cena cenas[]={" + ",\n".join(cenas) + "};")
cab.append(f"extern const Cena cenas[];\n#define N_CENAS {len(cenas)}")
bancos.atual = 0
for N in sorted(CONTAS): vetor("u16", f"conta_{N}", numera.lista(N)); poe(f"const u16 *const contas_{N}[8]={{" + ",".join([f"conta_{N}"] * 8) + "};"); cab.append(f"extern const u16 *const contas_{N}[8];")
emite_fichas(); print("lugares e receitas KB", PESO_LUGAR[0] >> 10, "->", PESO_LUGAR[1] >> 10); print("tabelas de cores", TABELAS[0], "->", TABELAS[1])
for k, c in fichas.items():                                 # copias: mesma ficha em mais de um banco (a cena so enxerga 4)
    if len(c) > 1 or k[0] == "pronta": print("  ficha", k[:4] if k[0] == "pronta" else k, "cores", hash(k[-1]) % 1000 if k[0] == "pronta" else "-", "copias", [(nm, b) for nm, _, b in c])
print("custo por cena KB", {k: v // 1024 for k, v in CUSTO.items()})
print("fichas", len(fichas), sum(f.bytes() for c in fichas.values() for _, f, _ in c) // 1024, "KB | bancos", bancos.uso)

# ---------------------------------------------------------------- caixa de dialogo (256x80, com a textura e o degrade do original)
CX_A = 80
idx = tiles(ROM[0x3F9E10:0x3F9E10 + 20 * 32], 4)
pal_cx = rgb5(np.frombuffer(ROM[0x3FB210:0x3FB210 + 32], "<u2"))
impar, par = (12, 13, 16, 17), (14, 15, 18, 19)
arte = np.zeros((CX_A, 256), int)
for y in range(10):
    for c in range(32):
        if y in (0, 9):
            b = 0 if y == 0 else 8
            t = b if c == 0 else b + 3 if c == 31 else b + (1 if c & 1 else 2)
        elif c in (0, 31):
            t = (4 if y & 1 else 6) + (c == 31)
        else:
            t = (impar if y & 1 else par)[(c - 1) & 3]
        arte[y * 8:y * 8 + 8, c * 8:c * 8 + 8] = idx[t]
rgb = np.clip(pal_cx[arte] + (8 - np.arange(CX_A) // 5)[:, None, None], 0, 31)      # o original clareia em cima e escurece embaixo
# Duas posicoes: em cima (alinhada aos tiles) e embaixo (3 linhas deslocada). Cada tile usa cor normal ou sombra.
# As letras sao sprites, por isso continuam brancas em cima dos tiles na sombra.
fixas = [0, 73 * 7, 73 * 6, 73 * 5]                         # preto e os brancos das letras
junta = np.concatenate([np.concatenate([rgb, np.zeros((8, 256, 3))]), np.concatenate([np.zeros((3, 256, 3)), rgb, np.zeros((5, 256, 3))])])
cel = junta.reshape(22, 8, 32, 8, 3).transpose(0, 2, 1, 3, 4).reshape(704, 64, 3).astype(int)
PCX, sh = mistura.paleta_unica(list(cel), fixas + [73])
# a batalha escreve as letras com o indice 6 (sombra, quase preto) e o 8 (cinza): os lugares deles sao fixos
cinza = min((c for c in PCX if c not in fixas + [73]), key=lambda c: abs(CLARO[c] - np.array([.53, .53, .6])).sum())
resto = [c for c in PCX if c not in fixas + [73, cinza]]; PCX = fixas + [resto[0], 73, resto[1], cinza] + resto[2:]
cxs = [mistura.celula_md(x, (SOMBRA if k else CLARO)[PCX])[0] + 1 for x, k in zip(cel, sh)]
banco, mapa = {}, []
for c, k in zip(cxs, sh): mapa.append(int(1 - k) << 15 | 3 << 13 | banco.setdefault(c.astype(int).tobytes(), len(banco)))
vetor("u32", "tiles_caixa", longos(np.array([np.frombuffer(b, int).reshape(8, 8) for b in banco])), "0x{:X}")
vetor("u16", "mapa_caixa", mapa, "0x{:X}")
cab.append(f"#define N_TILES_CAIXA {len(banco)}")
print("caixa tiles", len(banco), "na sombra %d%%" % (100 * sh.mean()))
ver = np.stack([(SOMBRA if k else CLARO)[PCX][c - 1] for c, k in zip(cxs, sh)]).reshape(22, 32, 8, 8, 3).transpose(0, 2, 1, 3, 4).reshape(176, 256, 3)
Image.fromarray((np.hstack([rgb / 31, ver[:80]]) * 255).astype("uint8")).save(RAIZ / "out/cores_caixa.png")
mao = np.array(Image.open(RAIZ.parent / "referencia/gabarito/mao.png")).astype(float) / 255      # a maozinha das perguntas, tirada da tela do SNES
luz_cx = CLARO[PCX] @ [.3, .59, .11] + 10 * (CLARO[PCX].max(1) - CLARO[PCX].min(1) > .1)
mao = np.where(mao > 0, 1 + abs(mao[..., None] - luz_cx).argmin(-1), 0)
vetor("u32", "tiles_mao", longos(mao.reshape(2, 8, 2, 8).transpose(2, 0, 1, 3)), "0x{:X}")
mais_perto = lambda c: 1 + ((np.asarray(c)[..., None, :] - CLARO[fixas]) ** 2).sum(-1).argmin(-1)
vetor("u16", "pal_caixa", cor_md(PCX), "0x{:X}")
_deg = [[int(v) for v in l.split(",")] for l in re.findall(r"\{((?:\d,){7}\d)\}", (RAIZ / "src/tela.c").read_text("utf8").split("degraus[16][8]")[1].split("};")[0])]; assert len(_deg) == 16
vetor("u16", "pal_caixa_b", [sum(_deg[b][int(c) >> k & 7] << k for k in (1, 5, 9)) for b in range(16) for c in ([0] * 16 + [int(v) for v in cor_md(PCX)])[-16:]], "0x{:X}")      # a caixa em cada brilho da tela
_meia = lambda c: 0 if c == 0x222 else sum((0, 1, 1, 2, 2, 2, 3, 3)[c >> k & 7] << k for k in (1, 5, 9))
_pcx = [0xCCC if i == 2 else 0x666 if i == 4 else _meia(c) for i, c in enumerate(([0] * 16 + [int(v) for v in cor_md(PCX)])[-16:])]; vetor("u16", "pal_caixa_c", [sum(_deg[b][c >> k & 7] << k for k in (1, 5, 9)) for b in range(16) for c in _pcx], "0x{:X}")      # e no clarao forte, com a sombra do video desligada: o fundo pela metade; 2 e 4 sao as cores das letras
tom = lambda v: int(mais_perto(np.clip([v] * 3, 0, 31) / 31)) * 0x11111111
vetor("u32", "cor_letra", [tom(31)] * CX_A, "0x{:X}")      # no SNES as 4 linhas tem o mesmo branco (230)
vetor("u32", "cor_sombra", [tom(2 + min(0, 8 - y // 5)) for y in range(CX_A)], "0x{:X}")

# ---------------------------------------------------------------- falas fora das cenas
vetor("u16", "falas_gerais", junta_falas([codificar(t) for t in FALAS_GERAIS]))
cab.append(f"#define ALGARISMO_0 {ORD.index('0')}")
cab.append("#define FALA_ACORDA 0x8000\n#define FALA_FIM 0x8001\n#define FALA_BAU 0x8002\n#define FALA_OURO 0x8003\n#define FALA_VAZIO 0x8004")
poe("const u8 nomes[][8]={" + ",".join("{%s}" % ",".join(map(str, ([ORD.index(c) for c in n] + [255] * 8)[:8])) for n in NOMES) + "};")
cab.append("extern const u8 nomes[][8];")
from rom import ROM as _R
_IT = 0x0C0B5E                                       # nomes dos itens no original: 11 bytes, o 1o e o icone [CERTO: 0x77 Blue Vest, 0xBD Tonic, 0xCF Speed Tab]
def _nome_item(n):
    b = [0x4F if c in (0xEF, 0xFF) else c - 0xA0 for c in _R[_IT + 11 * n + 1:_IT + 11 * n + 11]]
    while b and b[-1] == 0x4F: b.pop()
    return (b + [255] * 11)[:11]
poe("const u8 nomes_itens[256][11]={" + ",".join("{%s}" % ",".join(map(str, _nome_item(n))) for n in range(256)) + "};")
cab.append("extern const u8 nomes_itens[256][11];")

# ---------------------------------------------------------------- mapa-mundi
import mundo
bancos.minimo = 230000; mundo.exporta(vetor, poe, cab, bancos, longos, codificar, BASE_TILE); bancos.minimo = 0
cheios = {b: bancos.uso[b] for b in bancos.uso if bancos.espaco(b) < 0}
if cheios: raise ValueError(f"bancos cheios: {cheios}")
vetor("u8", "mundo_em_obra", codificar("(em obra)"))

# ---------------------------------------------------------------- tabelas de movimento da ROM: direcao, seno e angulo
for nome, tipo, ini, n in (("direcao", "u8", 0xF700, 256), ("seno", "s8", 0xF800, 256), ("angulos", "u8", 0xF300, 1024)):
    d = np.frombuffer(ROM[ini:ini + n], np.int8 if tipo == "s8" else np.uint8)
    vetor(tipo, nome, [int(v) for v in d])
(RAIZ / "out/peso_cenario.json").write_text(json.dumps(PESO), "utf8")
(RAIZ / "out/pendente.json").write_text(json.dumps(PENDENTE), "utf8")      # a trava (trava.py) nao deixa sair como pronta
cab.append("#endif")
for f in (RAIZ / "src").glob("dados_*.c"):
    f.unlink()
for n, linhas in bancos.linhas.items():
    (RAIZ / (f"src/dados_{n}.c" if n else "src/dados.c")).write_text("\n".join(linhas) + "\n", "utf8")
import luz_presa; luz_presa.grava(LUZ)
(RAIZ / "src/dados.h").write_text("\n".join(cab) + "\n", "utf8")

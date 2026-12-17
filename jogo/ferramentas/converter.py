"""Converte o jogo original (lido direto da ROM por rom.py) em tabelas C para o jogo.
Roda so no PC. Uso: python ferramentas/converter.py   (gera src/dados.c e src/dados.h)"""
import re
import numpy as np
from PIL import Image
from rom import CENAS, Cena, Personagem, ROM, Roteiro, fala, rgb5, saidas, tiles, u16
from cores import CLARO, MD, SOMBRA, distancias, escolhe, palavra, reparte
from fichas import Ficha
import luz
from roteiros import CONHECIDOS, Traduzido
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BASE_TILE = 16            # primeiro tile livre na VRAM (SGDK usa 0..15)
cab = ["#ifndef DADOS_H", "#define DADOS_H", "#include <genesis.h>"]


class Bancos:
    """Reparte os dados das cenas pelos bancos de 512 KB do cartucho (ver cartucho.py). O banco 0 aqui quer dizer 'parte fixa'.
    Uma cena enxerga ate 4 bancos, um em cada vaga (numero do banco % 4)."""
    def __init__(self):
        self.linhas, self.uso, self.cena, self.atual = {0: ['#include "dados.h"']}, {}, None, 0

    def novo(self):
        n = max(self.uso, default=1) + 1
        self.uso[n], self.linhas[n] = 0, ['#include "dados.h"']
        return n

    def cabe(self, n):                                      # a cena atual pode usar o banco n?
        return n == 0 or all(b == n or b % 4 != n % 4 for b in self.cena)

    def livres(self):                                       # vagas que a cena ainda nao usa
        return 4 - len({b % 4 for b in self.cena if b})

    def escolhe(self, tam, folga=0):
        """Banco para tam bytes que a cena atual precisa enxergar. folga: espaco que precisa sobrar (o resto da cena vem depois)."""
        for _ in range(16):
            for n in sorted(self.uso, key=lambda b: (b not in self.cena, -b)):
                if self.cabe(n) and self.uso[n] + tam + folga <= 0x80000 - 4096:
                    self.cena.add(n)
                    return n
            if not self.livres(): break
            self.novo()
        raise RuntimeError(f"the scene no longer sees enough banks: {sorted(self.cena)} used {[self.uso.get(b) for b in sorted(self.cena)]}, {tam} bytes missing")


bancos = Bancos()
LUZES = []                                          # parte 13: cenas com luz por cima da gente
CUSTO, CENA_AGORA = {}, ['inicio']                  # bytes de cartucho por grupo de cenas (so para o relatorio)


def poe(texto, tam=0):                                      # escreve uma declaracao no banco atual
    bancos.linhas[bancos.atual].append(texto)
    if bancos.atual:
        bancos.uso[bancos.atual] += tam
        CUSTO[CENA_AGORA[0]] = CUSTO.get(CENA_AGORA[0], 0) + tam


DEPOIS_EFEITOS = {"ftiles_1", "ftiles_3", "ftiles_7"}    # na parte fixa, depois dos efeitos (cartucho.py, EFEITOS): o codigo cresce sem mexer no som


def vetor(tipo, nome, vals, fmt="{}", dim=""):
    vals = list(vals)
    linhas = [",".join(fmt.format(v) for v in vals[i:i + 24]) for i in range(0, len(vals), 24)]
    d = dim or f"[{len(vals)}]"
    onde = f" BANCO({bancos.atual})" if bancos.atual else ""
    if not onde and nome in DEPOIS_EFEITOS: onde = ' __attribute__((section(".depois_efeitos")))'
    poe(f"const {tipo} {nome}{d}{onde}={{\n" + ",\n".join(linhas) + "};", len(vals) * (int(tipo[1:]) // 8) + 2)
    cab.append(f"extern const {tipo} {nome}{d};")


def longos(idx):          # [n, 8, 8] indices -> 8 longos por tile
    a = np.asarray(idx).reshape(-1, 8).astype(np.int64)
    return [int(v) for v in (a << np.arange(28, -4, -4)).sum(1)]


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
    Image.fromarray((np.vstack([np.hstack([v[j] for v in ver]) for j in (0, 1)]) * 255).astype("uint8")).save(RAIZ / f"out/cores_{nome}.png")
    tela1 = np.array(finais[:N]).reshape(LL, LC, 8, 8).transpose(0, 2, 1, 3).reshape(LL * 8, LC * 8)
    return len(banco), tela1, int(pa[junto][0]) if mesma else 0


# ---------------------------------------------------------------- personagens
cab.append("""typedef struct {const u32 *tiles; const u16 *quadros, *dados; const u8 *seq, *dur; u16 passos, pedacos;} Ficha;
typedef struct {const Ficha *ficha; const u8 *cores; u8 pal; const u32 *fases;} Elenco;     // fases: recortes prontos do redemoinho do portal (ferramentas/fases_portal.py)
typedef struct {const u8 *codigo; const u16 *funcoes; u8 objetos, hero1;} Roteiro;
typedef struct {u8 x, y, larg, alt; u16 cena; u8 dir, desvio, px, py;} Saida;
typedef struct {const u16 *lugar; const u32 *mexe; const u8 *bits; u16 larg_b, larg, alt, topo; u8 esq, dir, cima, fim, n_mexe[2], tempos[2][4], caixa[2][4];} Rola;     // cenario com rolagem (cena_grande.py)
typedef struct {u16 numero, n_tiles; const u32 *tiles; const u16 *mapa; const u8 *frente; const u16 *pal, *pal_gente; s16 cam_x, cam_y;
    const u8 *colisao; u8 larg, alt; const Roteiro *roteiro; const Elenco *elenco; const Saida *saidas; u8 n_saidas; const u8 *const *falas; u8 bancos[4]; const Rola *rola; u8 musica, col_est;} Cena;     // musica: a do cabecalho da cena no original (255 = continua a que toca)
#define BANCO(n) __attribute__((section(".banco" #n)))""")


def quadro(p, f):
    return {k: v for k, v in p.quadro(f).items() if v < 13}


fichas = {}


def ficha(p, nome=None, desenhos=None, lut=None):
    """Guarda o conjunto de graficos e devolve o nome dele. Herois ficam na parte fixa; os outros, num banco que a cena enxergue
    (se ja esta num banco que bate com outro da cena, entra de novo)."""
    k = nome or (p.graf, p.mont, p.an) + ((tuple(lut),) if lut is not None else ())
    copias = fichas.setdefault(k, [])
    for nome_f, f, b in copias:
        if bancos.cabe(b) and (b == 0 or b in bancos.cena or bancos.livres() >= 2):       # guarda vaga para os dados da propria cena
            if b:
                bancos.cena.add(b)
            return nome_f
    if True:
        f, n = copias[0][1] if copias else Ficha(p, desenhos, lut), sum(map(len, fichas.values()))
        antes = bancos.atual
        bancos.atual = 0 if p and p.graf <= 6 else bancos.escolhe(f.bytes() + 64)
        copias.append((f"ficha_{n}", f, bancos.atual))
        vetor("u32", f"ftiles_{n}", longos(np.array(f.banco.lista)), "0x{:X}")
        vetor("u16", f"fquad_{n}", f.inicio)
        vetor("u16", f"fdados_{n}", f.dados, "0x{:X}")
        vetor("u8", f"fseq_{n}", f.seq)
        vetor("u8", f"fdur_{n}", f.dur)
        bancos.atual = antes
        poe(f"const Ficha ficha_{n}={{ftiles_{n},fquad_{n},fdados_{n},fseq_{n},fdur_{n},{len(f.dur)},{f.max_pedacos}}};")
        cab.append(f"extern const Ficha ficha_{n};")
    return copias[-1][0]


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
    poe(f"const Ficha ficha_{n}={{ftiles_{n},fquad_{n},fdados_{n},fseq_{n},fdur_{n},{len(f.dur)},{f.max_pedacos}}};")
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


hero1, mae, gato = Personagem(0, 0), Personagem(1, 37), Personagem(1, 59)
pal_hero1, (lc,) = paleta_de("pal_hero1", [("hero1", hero1, list(range(34)) + [121, 122, 159, 160, 161, 162, 163, 164])], 13)        # 14 e 15 desta paleta sao comandos de luz e sombra nos sprites
pal_gente, (lm, lg) = paleta_de("pal_gente", [("mae", mae, range(21)), ("gato", gato, range(22))])
FIXAS = [pal_gente, pal_hero1]                             # o cenario tambem pode usar as cores deles
quarto, casa = Cena(2), Cena(1)
bancos.cena = set()
bancos.atual = bancos.escolhe(60000)
n1, tela_quarto, pal_cob = cenario("quarto", quarto, 32, 2, [(None, None), ([(51, 50, 59, 60, 19, 2)], (304, 272))], FIXAS, (51, 15, 55, 18))
n2, _, _ = cenario("cozinha", casa, 0, 0, [(None, (0, 0))], FIXAS)
bancos.atual = 0

# ---------------------------------------------------------------- cenas com rolagem e as vizinhas delas: cores proprias para o cenario e para a gente
import hashlib, pickle
import cena_grande
HEROIS = {0x57: 0, 0x5C: 1, 0x62: 2}                       # quem pode estar no grupo ate aqui
# cena -> mapas inteiros que o roteiro troca (comando E5: x0, y0, x1, y1, xd, yd, camadas). Tenda do Bekkler: o palco abre (A) e, no jogo do fogo, mais um
# pedaco (C, sempre depois de A). A terceira copia (00 00 0f 00 00 09, camadas 0x30) so muda o chao de pisar, nao a imagem [SUPOSICAO].
_A, _C = (0x0C, 0x0E, 0x0F, 0x0F, 0x06, 0x02, 3), (0x07, 0x0E, 0x07, 0x0F, 0x05, 0x02, 1)
# Castelo (120, 121, 122): a porta grande abre ao ser tocada (E5, A) ou ja aberta na volta (E4, A). Na 120 as copias B e C (portas do lado) rodam
# sempre na entrada, antes da tela acender: ficam no estado 0 e o comando nao faz nada [CERTO: obj0.f1 da 120 sem condicao].
_P120, _B120, _C120 = (0x03, 0x00, 0x05, 0x02, 0x1E, 0x26, 0x3B), (0x00, 0x09, 0x00, 0x0C, 0x0E, 0x23, 0x3B), (0x00, 0x09, 0x00, 0x0C, 0x32, 0x21, 0x3B)
_P121, _P122 = (0x03, 0x20, 0x05, 0x22, 0x14, 0x36, 0x3B), (0x03, 0x20, 0x05, 0x22, 0x29, 0x36, 0x3B)
# Cozinha (123): o prato do balcao (7,0C: nada, 38, 36 ou o 2x2 3E em 6,0C) e a comida do soldado (0F,0C) mudam cada um por si. Estado = prato + 4 * soldado;
# a copia vira (mascara, valor): o roteiro so troca os bits dela (roteiros.py e o E4/E5 do roteiro.c)
_K123, _P38, _P36, _P3E, _R1, _R2 = ((0x3E, 1, 0x3F, 2, 0x0F, 0x0C, 0x41), (0x38, 0, 0x38, 0, 7, 0x0C, 0x41), (0x36, 0, 0x36, 0, 7, 0x0C, 0x41), (0x3E, 1, 0x3F, 2, 6, 0x0C, 0x41),
                                     (0x0F, 5, 0x0F, 5, 7, 0x0C, 0x41), (0x0F, 5, 0x10, 6, 6, 0x0C, 0x41))
# Catedral: a porta escondida da 129 (o orgao, obj13: E5; ja aberta na volta, obj0: E4) e a da 198 (Chefe1), uma copia so cada [CERTO: out/rot_129.txt, rot_198.txt]
_P129, _P198 = (0x27, 0x01, 0x28, 0x04, 0x0C, 0x04, 0x3B), (0x3E, 0x1F, 0x3E, 0x1F, 0x03, 0x09, 0x3B)
TROCAS = {434: ((), (_A,), (_A, _C)), 120: ((_B120, _C120), (_B120, _C120, _P120)), 121: ((), (_P121,)), 122: ((), (_P122,)), 129: ((), (_P129,)), 198: ((), (_P198,)),
          123: tuple(tuple(x for x in ((), (_P38,), (_P36,), (_P3E,))[k & 3]) + ((_K123,) if k & 4 else ()) for k in range(8))}
ESTADOS = {434: {_A[:6]: 1, _C[:6]: 2}, 120: {_P120[:6]: 1}, 121: {_P121[:6]: 1}, 122: {_P122[:6]: 1}, 129: {_P129[:6]: 1}, 198: {_P198[:6]: 1},
           123: {_P38[:6]: (3, 1), _P36[:6]: (3, 2), _P3E[:6]: (3, 3), _R1[:6]: (3, 0), _R2[:6]: (3, 0), _K123[:6]: (4, 4)}}   # copia pedida pelo roteiro -> estado do cenario
CORES_CENA = dict(AREA=.7, CROMA=1., MEDIA=8., seed=16)     # busca de 15/12/2026 (out/procura_cor.py): erro 13,2 contra 14,8; o chao da Feira deixou de puxar para o verde


def pessoas(nums):
    """Quem aparece nas cenas, com o peso de cada cor."""
    ps = {(0, 1): 3., (0, 2): 1.}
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


rom_u16 = lambda a: ROM[a] | ROM[a + 1] << 8


def baus_rom(n):
    """Baus da cena na ROM (F5:F000, 4 bytes cada: x, y em blocos de 16 e o conteudo) com o numero de cada um (o bit em 7F0001, C0:A7BC) [CERTO: lido no SNES].
    Conteudo: bit 15 = ouro (o resto vezes 2: 0x8032 = 100G, "Found 100G!" na 200); bit 14 = nada (C01E5E); senao o item (7F0200 = 0xC0 no Item2 da 123)."""
    a, b = rom_u16(0x35F000 + 2 * n), rom_u16(0x35F002 + 2 * n); out = []
    for i in range((b - a) // 4):
        e = ROM[0x350000 + a + 4 * i:][:4]
        out.append((e[0], e[1], e[2] | e[3] << 8, (a - rom_u16(0x35F000)) // 4 + i))
    return out


def baus_bloco(n):
    """Os baus que sao bloco FE da camada 1 (o SNES so desenha esses; os outros sao gatilhos do roteiro)."""
    z = Cena(n)
    return [(x, y) for x, y, v, i in baus_rom(n) if y < z.camada[0].shape[0] and x < z.camada[0].shape[1] and z.camada[0][y, x] & 0xFF == 0xFE]


def grupo_cenas(nums):
    """Converte as cenas 'nums' com as mesmas cores. Guarda em out/ para nao refazer sem precisar."""
    fonte = b"".join((RAIZ / "ferramentas" / f).read_bytes() for f in ("cena_grande.py", "refina.py", "fita.py", "cores.py"))
    ps = pessoas(nums)
    arq = RAIZ / ("out/grupo_" + "_".join(map(str, nums)) + "_" + hashlib.md5(fonte + (repr((sorted(ps.items()), [TROCAS.get(n) for n in nums], sorted(CORES_CENA.items()))) + (repr([baus_bloco(n) for n in nums]) if any(baus_bloco(n) for n in nums) else "")).encode()).hexdigest()[:8] + ".pkl")
    if arq.exists():
        return pickle.loads(arq.read_bytes())
    cor, h = mede_gente(ps); D = distancias(cor.reshape(-1, 3)).reshape(len(ps), 13, 512)
    cs = [cena_grande.celulas(n, TROCAS.get(n, ((),)), baus=baus_bloco(n)) for n in nums]
    gente = escolhe(h.ravel(), D.reshape(-1, 512), 15)
    for volta in range(2):                                  # primeiro uma conta rapida, para saber quem fica bem com as cores do cenario ou do Hero1
        d = cena_grande.converte(cs, gente, pal_hero1, sementes=(6, 16)[volta], **CORES_CENA)
        pals = [d.pal[0], d.pal[1], list(gente), list(pal_hero1)]
        erro = np.array([[(h[i] @ D[i][:, p].min(1)) / h[i].sum() for p in pals] for i in range(len(ps))])
        if not volta:
            fica = erro.argmin(1) == 2
            fica[list(ps).index((0, 1))] = True
            for k in FICA_GENTE & set(ps): fica[list(ps).index(k)] = True
            gente = escolhe((h * np.where(fica, 1, .05)[:, None]).ravel(), D.reshape(-1, 512), 15)
    d.gente, d.erro = list(gente), dict(zip(ps, erro.min(1) ** .5))
    print("cenas", nums, "pecas", len(d.tiles), "gente: erro", {k: round(float(v)) for k, v in d.erro.items()})
    for c in cs:
        o, f = cena_grande.imagem(d, c)
        Image.fromarray((np.hstack([o, f]) * 255).astype("uint8")).save(RAIZ / f"out/cores_{c.n}.png")
        del c.a, c.b
    del d.pr
    arq.write_bytes(pickle.dumps(d))
    return d


GRUPOS = [(5, 439), (6,), (7,), (8,), (434,), (113,), (112,), (114,), (115,), (116,), (117,), (118,), (119,), (120,), (121,), (122,), (123,), (124,), (468,), (480,), (129,), (130,), (131,), (132,), (198,), (199,), (200,), (201,), (202,), (203,),
          # parte 10 (16/12/2026): o resto dos mapas de 1000 e 600 d.C. do prologo; casas do mesmo mapa (60, 61, 83, 84, 140) juntas nas mesmas cores
          (1, 2, 12, 13, 14), (15, 16, 17, 18), (52, 53, 54, 56), (50, 51, 55), (3, 9), (4, 10), (19, 20), (32, 133, 135)]
# Herois que a historia garante fora do grupo nestas cenas (600 d.C., antes do castelo: so o Hero1). Cada copia da Hero2 e da Hero3 nas
# cores de uma cena custa ~140 KB de cartucho, e o emulador de teste (Genesis Plus GX) so abre ROM de ate 10 MB [SUPOSICAO: conferir no castelo]
AUSENTES = {c: {1, 2} for c in (112, 113, 114, 115, 116, 117, 118, 119)}
CATEDRAL = (129, 130, 131, 132, 198, 199, 200, 201, 202, 203)
VOLTA600 = (112, 113, 114, 115, 116, 117, 118, 119)              # a Hero2 e a Hero3 voltam por elas depois do castelo: ficha unica dos herois com a tabela de cores da cena, como na Catedral [CERTO: out/f113.png]
PRONTOS_LUTA = (132,)                                        # parte 13: cenas em que a Hero3 e o Hero5 usam a ficha pronta (bat32.py)
COM_HERO5 = CATEDRAL + (120,)                                    # o Hero5 no grupo: na 120 ele volta com o grupo depois do Chefe1 e se despede na escada [CERTO: out/vsai_s]
AUSENTES.update({c: {1} for c in CATEDRAL})                    # a Hero2 sumiu no passado (comeco da 121) e so volta depois da Catedral [CERTO]       # a praca rola entre as duas; as outras, cada uma com as suas cores
feitas = [grupo_cenas(g) for g in GRUPOS]
BAUS_CEL = {}                                               # cena -> [(x, y, conteudo, numero, 8 celulas: camada 1 e 2, 2x2 cada)] do bau aberto
for d in feitas:
    for c in d.cs:
        if not getattr(c, "baus", ()): continue
        E, A = c.estados, c.alt; ult = c.mapa[:, (E - 1) * A:E * A]; lst = []
        for x, y, v, i in baus_rom(c.n):
            if (x, y) not in c.baus: continue
            l0, c0 = 2 * y - c.topo, 2 * x
            lst.append((x, y, v, i, [int(ult[p, l0 + r, c0 + k]) for p in (0, 1) for r in (0, 1) for k in (0, 1)]))
        BAUS_CEL[c.n] = lst
        c.mapa = c.mapa[:, :(E - 1) * A]; c.frente = c.frente[:(E - 1) * A]; c.estados = E - 1; c.h = (E - 1) * A
livre = max([n1, n2] + [int(c.lugar[c.lugar < cena_grande.MEXE].max()) - BASE_TILE + 1 for d in feitas for c in d.cs])
cab.append(f"#define TILE_LIVRE {BASE_TILE + livre}\n#define TILE_MEXE {cena_grande.MEXE}")
print("cenario ocupa ate", BASE_TILE + livre)

# cobertor: no original e um personagem atras do cenario que apaga o Hero1 deitado; aqui usa os pixels do proprio cenario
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
# 0 a 83 letras; E0 a EF nomes; F9 n = pausa; FA = passa sozinho; FB = recuo; FC = linha; FD = pagina; FF = fim
NOMES = ["Hero1", "Hero2", "Hero3", "Hero4", "Hero5", "Hero6", "Hero7", "Hero1"]       # o ultimo e como a Hero6 chama o Hero1
ORDEM = ["CRO", "MAR", "LUC", "ROB", "FRO", "AYL", "MAG", "APE"]
PT = {"PT1": "CRO", "PT2": "MAR", "PT3": "LUC"}                                     # ate a sessao 2, o grupo e fixo
CODIGO = {"BR": [0xFC], "INDENT": [0xFB], "PAGE": [0xFD], "AUTO": [0xFA]}


def codificar(t):
    out, x = [], 0
    for ped in re.split(r"(<[A-Z0-9_]+>)", t):
        if not ped:
            continue
        if ped[0] != "<":
            c = [ORD.index(z) for z in ped]
            x += sum(larg[z] for z in c)
        elif PT.get(ped[1:-1], ped[1:-1]) in ORDEM:
            i = ORDEM.index(PT.get(ped[1:-1], ped[1:-1]))
            c = [0xE0 + i]
            x += sum(larg[ORD.index(z)] for z in NOMES[i])
        elif re.fullmatch(r"<W[0-9A-F]{2}>", ped):
            c = [0xF9, int(ped[2:4], 16)]
        elif ped == "<RAINHA>":                          # nome fixo da princesa no original americano (ROM 0x26146) [CERTO]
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
        assert x <= 244, "dialogue line too wide: " + t
    return out + [0xFF]


# ---------------------------------------------------------------- cenas: roteiro, elenco, saidas
IGUAL = tuple(range(16))
CORES = {("hero1",): (IGUAL if lc == list(range(13)) else tuple(lc), 3)}
tabelas_cor, cenas, comandos, n_falas = {}, [], [0, 0], 0
import efeitos
lacos = []                                          # efeitos em laco de cada cena (som.c)
efs_cena, ef_banco = [], efeitos.por_cena()         # som gravado dos efeitos que ficam no banco de cada cena que os usa (efeitos.py)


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


# Recortes prontos do redemoinho do portal, gravados do proprio jogo por ferramentas/fases_portal.py: (cena, elenco) -> u32[]
FASES = {}
if (RAIZ / "ferramentas/fases_portal.pkl").exists():
    FASES = pickle.load(open(RAIZ / "ferramentas/fases_portal.pkl", "rb"))


def cena_completa(nome, numero, cena, cam, estados, n_tiles, so_herois=False, cores_de=None, tiles=None, rola="0"):
    """cores_de: as 4 paletas da cena; cada pessoa usa a que combina mais com ela."""
    global n_falas
    elenco, usadas = {}, {}

    def indice_fala(tab, k):
        return usadas.setdefault((tab, k), len(usadas))

    def indice_elenco(tipo, n):
        return elenco.setdefault((tipo, n), len(elenco))

    t = Traduzido(cena.roteiro, indice_fala, indice_elenco, estados)
    comandos[0] += t.total
    comandos[1] += sum(t.fora.values())
    linhas = []
    gira = cores_animadas(cena.roteiro)
    # No SNES o 88 20 gira a paleta, e todo desenho com a mesma paleta gira junto (o redemoinho do portal sao 2 objetos, 87 e 88,
    # e o roteiro so manda girar o 87). Quem tem as mesmas cores de alguem que gira entra no grupo dele: divide a vaga de cor (pal bits 2-4).
    grupo_de = {}
    if cores_de and gira:
        por_cor = {}
        for k in elenco:
            if k[0] and k != (1, 150):
                por_cor.setdefault(Personagem(*k).cor[:16].tobytes(), []).append(k)
        for ks in por_cor.values():
            if len(ks) > 1 and set(ks) & gira and len(set(grupo_de.values())) < 7:
                g = len(set(grupo_de.values())) + 1
                for k in ks: grupo_de[k] = g
        gira = gira | set(grupo_de)
        if grupo_de: print("cena", numero, "gira", sorted(gira), "grupos", grupo_de)
    luz_m, luz_linhas = (luz.mapa(cena) if cores_de and hasattr(cena, "cabecalho") else None), {}     # parte 13: raios de luz por cima da gente
    for tipo, n in elenco:
        if FASES.get((numero, len(linhas))):            # cores do redemoinho girando, ja recortadas no circulo (o 68000 nao da conta)
            fz = FASES[numero, len(linhas)]
            antes = bancos.atual
            bancos.atual = bancos.escolhe(len(fz) * 4 + 64)     # num banco que a cena enxerga: na parte fixa nao cabe
            vetor("u32", f"fases_{nome}_{len(linhas)}", fz, "0x{:X}")
            bancos.atual = antes
            fases_nome = f"fases_{nome}_{len(linhas)}"
        else:
            fases_nome = None
        pre = 0
        if (tipo, n) == (1, 150) or so_herois and tipo:
            f, cores, pal = ficha(None, "cobertor"), IGUAL, pal_cob | 0x40     # 0x40: mascara feita do cenario; o 8E 00 nao a esconde
        else:
            p, pre = Personagem(tipo, n), 0
            # O redemoinho do portal guarda as cores do desenho (troca na copia), e nao o quadro ja pintado: no pintado as cores repetidas
            # do degrade (ida e volta) viravam a mesma e as 13-15 (que o 88 8D poe na hora) ficavam transparentes (manchas do cenario)
            # da Catedral (129) em diante os herois usam uma ficha so com a tabela de cores da cena (troca na copia): as prontas, uma por cena,
            # passavam dos 16 MB que o emulador de teste abre (a musica 17 do comeco ficava fora e o titulo pulava) [CERTO]
            # Parte 10 (16/12/2026): o Hero1, a Hero2 e a Hero3 usam a ficha unica em todas as cenas (as prontas, ~70 KB cada, se repetiam por banco: ~2 MB)
            # parte 13: na 132 (a luta mais pesada) a Hero3 e o Hero5 voltam a ficha pronta da cena: a copia vai direto do cartucho, sem a troca byte a byte
            pronta_luta = tipo == 0 and n in (2, 4) and numero in PRONTOS_LUTA
            f = None if cores_de and (tipo, n) not in grupo_de and (pronta_luta or not (tipo == 0 and n in (0, 1, 2)) and not (tipo == 0 and 0 < n < 7 and numero in CATEDRAL) and not (tipo == 0 and n == 4 and numero in COM_HERO5)) else ficha(p, lut=lc if (tipo, n) == (0, 0) and list(lc) != list(range(len(lc))) else None)
            if (tipo, n) == (0, 0):
                cores, pal = lc, 3
                # parte 11: a ficha do Hero1 ja sai nas cores da paleta 3 e sem espelho (lut=lc). O jogo copia o pedaco direto
                # (8 palavras longas); a tabela lc (0x20) so serve ao giro 88 (troca_girada). Custa ~12 KB na parte fixa
                if f is not None and list(lc) != list(range(len(lc))):
                    pre = 0x20
            elif cores_de:
                d13, hh = distancias(p.cor[:13]), mede_gente({(tipo, n): 1})[1][0]
                pal = min(range(4), key=lambda k: hh @ d13[:, cores_de[k]].min(1) * (1 if k == 2 else 1.02))
                cores = [0] + [int(v) + 1 for v in d13[1:, cores_de[pal]].argmin(1)]
                if (tipo, n) in grupo_de:                   # as 15 cores (as 13-15 o roteiro troca: 88 8D)
                    cores = [0] + [int(v) + 1 for v in distancias(p.cor[:16])[1:, cores_de[pal]].argmin(1)]
            else:                                           # todos na paleta da gente, pela cor mais parecida
                cores, pal = [0] + [int(v) + 1 for v in distancias(p.cor[:13])[1:, pal_gente].argmin(1)], 2
        cores = tuple(list(cores) + [0] * (16 - len(cores)))
        if f is None:
            if tipo == 0 and (n > 2 and not (n == 4 and numero in COM_HERO5) or n in AUSENTES.get(numero, ())):      # ainda nao entram no grupo: so o lugar deles na lista (o Hero5 entra na 129)
                linhas.append(f"{{&{ficha(None, 'cobertor')},0,2}}")
            elif (tipo, n) in gira:                         # comando 88: o jogo troca as cores na copia, por este mapa
                if cores not in tabelas_cor:
                    tabelas_cor[cores] = f"cores_{len(tabelas_cor)}"
                    vetor("u8", tabelas_cor[cores], cores)
                linhas.append(f"{{&{ficha_pronta(p, cores)},{tabelas_cor[cores]},{pal | 0x80 | grupo_de.get((tipo, n), 0) << 2}" + (f",{fases_nome}" if fases_nome else "") + "}")
            else:
                linhas.append(f"{{&{ficha_pronta(p, cores)},0,{pal}}}")
            continue
        if cores not in tabelas_cor:
            tabelas_cor[cores] = f"cores_{len(tabelas_cor)}"
            vetor("u8", tabelas_cor[cores], cores)
        if luz_m is not None and cores_de and not ((tipo, n) == (1, 150) or so_herois and tipo):     # parte 13: as cores dele na luz (luz.py)
            luz_linhas[len(linhas)] = luz.lista(p.cor[:16], cores, cores_de[pal], luz_m[1], luz_m[2], (tipo, n) == (0, 0) and pre == 0x20)
        linhas.append(f"{{&{f},{tabelas_cor[cores]},{pal | grupo_de.get((tipo, n), 0) << 2 | pre}" + (f",{fases_nome}" if fases_nome else "") + "}")
    bancos.atual = bancos.escolhe(len(t.codigo) + cena.prop.size + 60000)
    for i, (tab, k) in enumerate(usadas):
        vetor("u8", f"fala_{nome}_{i}", codificar(fala(tab & 0x3FFFFF, k)))
    poe(f"const u8 *const falas_{nome}[] BANCO({bancos.atual})={{" + ",".join(f"fala_{nome}_{i}" for i in range(len(usadas))) + "};", 4 * len(usadas) + 2)
    cab.append(f"extern const u8 *const falas_{nome}[];")
    n_falas += len(usadas)
    vetor("u8", f"cod_{nome}", t.codigo)
    vetor("u16", f"func_{nome}", t.funcoes)
    hero1 = next((o for o in range(t.n) if t.codigo[t.funcoes[o * 16]:][:2] == [0x57, 0] or
                 any(t.codigo[k:k + 2] == [0x57, 0] for k in range(t.funcoes[o * 16], t.funcoes[o * 16 + 1]))), 1)      # sem o Hero1 (108): o objeto 1, vazio
    s = saidas(numero)
    col = [cena.prop]                                        # o chao de pisar de cada estado do cenario: a copia do roteiro com camadas 0x10/0x20 muda tambem a colisao [SUPOSICAO: os 3 bytes]
    for tro in TROCAS.get(numero, ((),)) if any(q & 0x30 for tr in TROCAS.get(numero, ()) for *_, q in tr) else ():
        p = cena.prop.copy()
        for x0, y0, x1, y1, xd, yd, q in tro:
            if q & 0x30: p[yd:yd + y1 - y0 + 1, xd:xd + x1 - x0 + 1] = p[y0:y1 + 1, x0:x1 + 1].copy()
        col.append(p)
    col_est = len(col) > 1
    vetor("u8", f"colisao_{nome}", np.concatenate([c.reshape(-1) for c in (col[1:] if col_est else col)]))
    for n in sorted({i[1] for i in Roteiro(cena.roteiro).cmd.values() if i[0] == 0xE8} & set(efeitos.LACOS)):
        a, l = efeitos.laco(n)                               # efeito em laco: no banco da cena, que o Z80 enxerga enquanto ela esta aberta
        bancos.atual = bancos.escolhe(len(a) + len(l) + 512)
        poe(f"const u8 laco_{nome}_{n}[] __attribute__((aligned(256))) BANCO({bancos.atual})={{" + ",".join(str(v) for v in a + l) + "};", len(a) + len(l) + 256)
        cab.append(f"extern const u8 laco_{nome}_{n}[];")
        lacos.append(f"{{{numero},{n},laco_{nome}_{n},{len(a) // 256},{len(l) // 256}}}")
    for n in sorted(k for k, v in ef_banco.items() if numero in v):
        if not (RAIZ / ("dados_privados/efeitos/%03d.wav" % n)).exists(): continue
        b = efeitos.gravado(efeitos.le(n)[0])                # o mesmo de res/efeitos/NNN.bin
        bancos.atual = bancos.escolhe(len(b) + 512)
        poe(f"const u8 ef_{nome}_{n}[] __attribute__((aligned(256))) BANCO({bancos.atual})={{" + ",".join(str(v) for v in b) + "};", len(b) + 256)
        cab.append(f"extern const u8 ef_{nome}_{n}[];")
        efs_cena.append(f"{{{numero},{n},ef_{nome}_{n}}}")
    if luz_linhas:                                          # parte 13: mapa da luz e tabelas claras, num banco da cena que a luta nao troca (vaga 1)
        tam = luz_m[0].size + 512 * len(set(map(tuple, luz_linhas.values()))) + 4 * len(linhas) + 64
        # o 13 (efeitos das tecnicas, efeitos_tec.py: ~200 KB fora desta conta) fica na vaga 1 tambem na luta
        bl = [b for b in sorted(bancos.cena) if b and (b % 4 != 1 and bancos.uso[b] + tam <= 0x80000 - 4096 or b == 13 and bancos.uso[b] + tam <= 0x80000 - 4096 - 240 * 1024)]
        if bl:
            antes = bancos.atual; bancos.atual = bl[0]
            vetor("u8", f"luzm_{nome}", luz_m[0].reshape(-1))
            feitas_l = {}
            for i, L in sorted(luz_linhas.items()):
                if tuple(L) not in feitas_l:
                    feitas_l[tuple(L)] = f"luzt_{nome}_{len(feitas_l)}"
                    vetor("u8", feitas_l[tuple(L)], luz.tabela(L))
            poe(f"const u8 *const luzs_{nome}[] BANCO({bancos.atual})={{" + ",".join(feitas_l[tuple(luz_linhas[i])] if i in luz_linhas else "0" for i in range(len(linhas))) + "};", 4 * len(linhas) + 2)
            bancos.atual = antes
            LUZES.append(f"{{{numero},luzm_{nome},luzs_{nome}}}"); cab.append(f"extern const u8 luzm_{nome}[];\nextern const u8 *const luzs_{nome}[];")
            print(nome, "luz", int(luz_m[0].sum()), "blocos, cor", luz_m[1].round(1), "tabelas", len(feitas_l), "banco", bl[0])
        else:
            print(nome, "luz: sem banco fora da vaga 1", {b: bancos.uso[b] for b in bancos.cena})
    bancos.atual = 0
    poe(f"static const Roteiro rot_{nome}={{cod_{nome},func_{nome},{t.n},{hero1}}};\nstatic const Elenco elenco_{nome}[]={{{','.join(linhas)}}};")
    poe(f"static const Saida sai_{nome}[]={{" + ",".join("{%s}" % ",".join(map(str, x)) for x in s) + "};")
    h, w = cena.prop.shape[:2]
    vagas = ",".join(str(next((b for b in bancos.cena if b % 4 == v), 0)) for v in range(4))
    cenas.append(f"{{{numero},{n_tiles},{tiles or "tiles_" + nome},mapa_{nome},frente_{nome},pal_{nome},{"gente_" + nome if cores_de else "pal_gente"},{cam[0]},{cam[1]},colisao_{nome},{w},{h},"
                 f"&rot_{nome},elenco_{nome},sai_{nome},{len(s)},falas_{nome},{{{vagas}}},{rola},{ROM[CENAS + numero * 14]},{int(col_est)}}}")
    print(nome, "roteiro", t.n, "objetos", len(t.codigo), "bytes; por fazer", {"%02X" % k: v for k, v in t.fora.items()})


cena_completa("quarto", 2, quarto, (256, 16), {(19, 18, 27, 28, 19, 2): 0, (51, 50, 59, 60, 19, 2): 1}, n1)
cena_completa("cozinha", 1, casa, (0, 0), {}, n2)

for d in feitas:
    g = "_".join(str(c.n) for c in d.cs)
    CENA_AGORA[0] = g
    n_par = int((d.anda == 0).sum())
    bancos.cena = set()
    bt = bancos.escolhe(n_par * 32 + sum(c.mapa.size * 2 + c.frente.size + len(d.tiles) * 2 + len(c.an) * 128 for c in d.cs) + 2000, 160000)    # sobra para roteiro, falas, gente e efeitos da cena
    bancos.atual = bt
    vetor("u32", f"tiles_g{g}", longos(d.tiles[:n_par, 0]), "0x{:X}")
    for c in d.cs:
        n = c.n
        bancos.cena, bancos.atual = {bt}, bt
        vetor("u16", f"mapa_c{n}", c.mapa.reshape(2, c.estados, c.alt, c.w).transpose(1, 0, 2, 3).reshape(-1), "0x{:X}")
        vetor("u8", f"frente_c{n}", c.frente.reshape(-1))
        larg_b = c.w // 8 + 2                               # uma linha de bits por linha de celulas: tem algo que cobre gente?
        b = np.zeros((c.h, larg_b * 8), np.uint8); b[:, :c.w] = c.frente.reshape(c.h, c.w) > 0
        vetor("u8", f"bits_c{n}", np.packbits(b, axis=1, bitorder="little").reshape(-1))
        vetor("u16", f"lugar_c{n}", c.lugar)
        vetor("u32", f"mexe_c{n}", longos(d.tiles[c.an].transpose(1, 0, 2, 3).reshape(-1, 8, 8)) or [0], "0x{:X}")
        vetor("u16", f"pal_c{n}", cor_md(d.pal[0]) + cor_md(d.pal[1]), "0x{:X}")
        vetor("u16", f"gente_c{n}", cor_md(d.gente), "0x{:X}")
        bancos.atual = 0
        e, di, t, f = c.limites
        tempos = [list(x) for x in (c.tempos + [(4,) * 4, (4,) * 4])[:2]]
        mexe = [sum(int(d.anda[i]) == k for i in c.an) for k in (1, 2)]
        caixa = []                                          # onde aparecem os desenhos que se mexem, por grupo: longe da tela, nao precisa mandar
        pecas = np.asarray(c.mapa).reshape(2, c.estados, c.alt, c.w) & 0x7FF
        for k in (1, 2):
            grupo = [i for i in c.an if int(d.anda[i]) == k]
            ls, cs_ = np.nonzero(np.isin(pecas, grupo).any((0, 1))) if grupo else ((), ())
            caixa.append([int(min(cs_)), int(min(ls)), int(max(cs_)), int(max(ls))] if len(cs_) else [255, 255, 0, 0])
        poe(f"static const Rola rola_c{n}={{lugar_c{n},mexe_c{n},bits_c{n},{larg_b},{c.w},{c.alt},{c.topo},{e},{di},{t},{f},{{{mexe[0]},{mexe[1]}}},{{{{{','.join(map(str, tempos[0]))}}},{{{','.join(map(str, tempos[1]))}}}}},{{{{{','.join(map(str, caixa[0]))}}},{{{','.join(map(str, caixa[1]))}}}}}}};")
        cena_completa(f"c{n}", n, c.z, (0, 0), ESTADOS.get(n, {"na_hora": 1} if n in CATEDRAL and n not in TROCAS else {}), n_par, cores_de=[d.pal[0], d.pal[1], d.gente, list(pal_hero1)], tiles=f"tiles_g{g}", rola=f"&rola_c{n}")

bancos.atual = 0                                            # parte 13: cenas com raios de luz por cima da gente (luz.py)
cab.append("typedef struct {u16 cena; const u8 *mapa; const u8 *const *tab;} LuzCena;   // mapa: 1 por bloco de 16x16 com luz; tab: por desenho do elenco, a troca clara (0 = nao muda)")
poe("const LuzCena luz_cenas[]={" + ",".join(LUZES + ["{0xFFFF,0,0}"]) + "};")
cab.append(f"extern const LuzCena luz_cenas[];\n#define N_LUZ_CENAS {len(LUZES)}")
bancos.atual = 0                                            # baus: na parte fixa (poucos bytes), lidos ao desenhar e ao abrir
for n, lst in sorted(BAUS_CEL.items()):
    vetor("u16", f"baus_c{n}", [w for x, y, v, i, cel in lst for w in [x | y << 8, i, v] + cel], "0x{:X}")
poe("const BausCena baus_cenas[]={" + ",".join(f"{{{n},{len(l)},baus_c{n}}}" for n, l in sorted(BAUS_CEL.items())) + "};")
cab.append("typedef struct {u16 cena, n; const u16 *b;} BausCena;   // b: por bau, x | y << 8, numero (bit em 7F0001), conteudo e 8 celulas do bau aberto")
cab.append(f"extern const BausCena baus_cenas[];\n#define N_BAUS_CENAS {len(BAUS_CEL)}\n#define BAU_PALAVRAS 11")
print("baus", {n: len(l) for n, l in BAUS_CEL.items()})


class Escura:
    """Cena toda preta, que so existe pelo roteiro (a 271: o sonho, e o sino do comeco)."""
    def __init__(self, n):
        self.roteiro, self.prop = u16(CENAS + n * 14 + 8) & 0x1FF, np.zeros((16, 16, 3), np.uint8)


bancos.cena = set()
bancos.atual = bancos.escolhe(4000)
vetor("u32", "tiles_escuro", [0] * 8), vetor("u16", "mapa_escuro", [0] * (2 * LC * LL)), vetor("u8", "frente_escuro", [0] * (LC * LL)), vetor("u16", "pal_escuro", [0] * 32)
cena_completa("escuro", 271, Escura(271), (0, 0), {}, 1, so_herois=True)
for n_ in (108,):                                           # cenas pretas com gente (108: a Hero2 no vazio, depois da chegada da Hero3)
    cab.append("".join(f"#define {q}_e{n_} {q}_escuro\n" for q in ("mapa", "frente", "pal")))
    cena_completa(f"e{n_}", n_, Escura(n_), (0, 0), {}, 1, tiles="tiles_escuro")
poe("const Cena cenas[]={" + ",\n".join(cenas) + "};")
cab.append(f"extern const Cena cenas[];\n#define N_CENAS {len(cenas)}")
cab.append("typedef struct {u16 cena; u8 numero; const u8 *dados; u8 comeco, laco;} Laco;      // efeito em laco: comeco e laco em blocos de 256, um atras do outro\nextern const Laco lacos[];")
poe("const Laco lacos[]={" + ",".join(lacos + ["{0xFFFF,0,NULL,0,0}"]) + "};")
cab.append("typedef struct {u16 cena; u8 numero; const u8 *dados;} EfCena;      // som gravado de efeito no banco da cena (o tamanho vem da lista de efeitos)\nextern const EfCena efs_cena[];")
poe("const EfCena efs_cena[]={" + ",".join(efs_cena + ["{0xFFFF,0,NULL}"]) + "};")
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
cod = cel @ np.array([1, 32, 1024])
u, iu = np.unique(cod, return_inverse=True)
iu = iu.reshape(cod.shape)
tu = np.stack([u & 31, u >> 5 & 31, u >> 10], -1)
def d_caixa(tons):                                          # o degrade manda; so cinza e cinza-azulado, sem manchas
    e = tu[:, None] / 31 - tons
    d = (e * e).sum(-1) + PESO_LUZ * (e @ np.array([.3, .59, .11])) ** 2
    d[:, ~((MD[:, 0] <= MD[:, 1]) & (MD[:, 1] <= MD[:, 2]) & (MD[:, 2] - MD[:, 0] <= 2))] = 1e3
    return d


PESO_LUZ = 4
Ds = [d_caixa(CLARO), d_caixa(SOMBRA)]
H = np.stack([np.bincount(c, minlength=len(u)) for c in iu]).astype(float)
sh = (H @ Ds[1].min(1) < H @ Ds[0].min(1)).astype(int)
for _ in range(20):
    PCX = fixas + escolhe(np.concatenate([H[sh == k].sum(0) for k in (0, 1)]), np.concatenate(Ds), 11, fixas)
    sh = (H @ Ds[1][:, PCX].min(1) < H @ Ds[0][:, PCX].min(1)).astype(int)
lut = [1 + d[:, PCX].argmin(1) for d in Ds]
banco, mapa = {}, []
for c, k in zip(iu, sh):
    mapa.append(int(1 - k) << 15 | 3 << 13 | banco.setdefault(lut[k][c].astype(int).tobytes(), len(banco)))
vetor("u32", "tiles_caixa", longos(np.array([np.frombuffer(b, int).reshape(8, 8) for b in banco])), "0x{:X}")
vetor("u16", "mapa_caixa", mapa, "0x{:X}")
cab.append(f"#define N_TILES_CAIXA {len(banco)}")
print("caixa tiles", len(banco), "na sombra %d%%" % (100 * sh.mean()))
ver = np.stack([(SOMBRA if k else CLARO)[PCX][lut[k][c] - 1] for c, k in zip(iu, sh)]).reshape(22, 32, 8, 8, 3).transpose(0, 2, 1, 3, 4).reshape(176, 256, 3)
Image.fromarray((np.hstack([rgb / 31, ver[:80]]) * 255).astype("uint8")).save(RAIZ / "out/cores_caixa.png")
mao = np.array(Image.open(RAIZ.parent / "referencia/gabarito/mao.png")).astype(float) / 255      # a maozinha das perguntas, tirada da tela do SNES
luz_cx = CLARO[PCX] @ [.3, .59, .11] + 10 * (CLARO[PCX].max(1) - CLARO[PCX].min(1) > .1)
mao = np.where(mao > 0, 1 + abs(mao[..., None] - luz_cx).argmin(-1), 0)
vetor("u32", "tiles_mao", longos(mao.reshape(2, 8, 2, 8).transpose(2, 0, 1, 3)), "0x{:X}")
mais_perto = lambda c: 1 + ((np.asarray(c)[..., None, :] - CLARO[fixas]) ** 2).sum(-1).argmin(-1)
vetor("u16", "pal_caixa", cor_md(PCX), "0x{:X}")
tom = lambda v: int(mais_perto(np.clip([v] * 3, 0, 31) / 31)) * 0x11111111
vetor("u32", "cor_letra", [tom(27 + 8 - y // 5) for y in range(CX_A)], "0x{:X}")
vetor("u32", "cor_sombra", [tom(2 + min(0, 8 - y // 5)) for y in range(CX_A)], "0x{:X}")

# ---------------------------------------------------------------- falas fora das cenas
FIM = "Fim desta parte!<BR>A porta vai levar ao mapa.<PAGE>Aperte A para jogar de novo."
# baus (C01E5E): a mensagem do SNES na caixa, linha 2 [CERTO: fotos out/bau_123_s, out/bau_200g_s]
BAU_ITEM, BAU_OURO, BAU_VAZIO = [fala(0x1EFF00, k) for k in range(3)]     # tabela dos baus do SNES (DE:FF00): "Got 1 <ITM>!", "Found <NUM16>G!", "Empty!" [CERTO]
lista = [fala(0x370000, 5), FIM, BAU_ITEM, BAU_OURO, BAU_VAZIO]         # a primeira: a mae acordando o Hero1, no escuro
for i, t in enumerate(lista):
    vetor("u8", f"fala_{i}", codificar(t))
poe("const u8 *const falas_gerais[]={" + ",".join(f"fala_{i}" for i in range(len(lista))) + "};")
cab.append(f"#define ALGARISMO_0 {ORD.index('0')}")
cab.append("extern const u8 *const falas_gerais[];\n#define FALA_ACORDA 0x8000\n#define FALA_FIM 0x8001\n#define FALA_BAU 0x8002\n#define FALA_OURO 0x8003\n#define FALA_VAZIO 0x8004")
poe("const u8 nomes[][8]={" + ",".join("{%s}" % ",".join(map(str, ([ORD.index(c) for c in n] + [255] * 8)[:8])) for n in NOMES) + "};")
cab.append("extern const u8 nomes[][8];")
from rom import ROM as _R
_IT = 0x0C0B5E                                       # nomes dos itens no original: 11 bytes, o 1o e o icone [CERTO: 0x77 Blue Vest, 0xBD Item1, 0xCF Speed Tab]
def _nome_item(n):
    b = [0x4F if c in (0xEF, 0xFF) else c - 0xA0 for c in _R[_IT + 11 * n + 1:_IT + 11 * n + 11]]
    while b and b[-1] == 0x4F: b.pop()
    return (b + [255] * 11)[:11]
poe("const u8 nomes_itens[256][11]={" + ",".join("{%s}" % ",".join(map(str, _nome_item(n))) for n in range(256)) + "};")
cab.append("extern const u8 nomes_itens[256][11];")

# ---------------------------------------------------------------- mapa-mundi
import mundo
mundo.exporta(vetor, poe, cab, bancos, longos, codificar, BASE_TILE)
vetor("u8", "mundo_em_obra", codificar("(em obra)"))

# ---------------------------------------------------------------- tabelas de movimento da ROM: direcao, seno e angulo
for nome, tipo, ini, n in (("direcao", "u8", 0xF700, 256), ("seno", "s8", 0xF800, 256), ("angulos", "u8", 0xF300, 1024)):
    d = np.frombuffer(ROM[ini:ini + n], np.int8 if tipo == "s8" else np.uint8)
    vetor(tipo, nome, [int(v) for v in d])
cab.append("#endif")
for f in (RAIZ / "src").glob("dados_*.c"):
    f.unlink()
for n, linhas in bancos.linhas.items():
    (RAIZ / (f"src/dados_{n}.c" if n else "src/dados.c")).write_text("\n".join(linhas) + "\n", "utf8")
(RAIZ / "src/dados.h").write_text("\n".join(cab) + "\n", "utf8")

# ---------------------------------------------------------------- placar
from musica import ESPECIAIS, VOZES
todos = [len(Roteiro(n).cmd) for n in {Cena(c).roteiro for c in (1, 2)}]
(RAIZ / "PLACAR.md").write_text(f"""# Placar (gerado pelo conversor)

| Item | No jogo | Total |
|---|---|---|
| Cenas | {len(cenas)} | 512 |
| Roteiros | {len(todos)} | 497 |
| Falas | {n_falas + 1} | 4.341 |
| Conjuntos de personagens | {len(fichas) - 1} | 264 |
| Comandos dos roteiros dessas cenas que o jogo executa | {comandos[0] - comandos[1]} | {comandos[0]} |
| Musicas | {len(VOZES) + len(ESPECIAIS)} | 83 |
""", "utf8")


# rampas de colisao, lidas da ROM (o objetos.c inclui este .h)
_rampa = lambda n, a: "static const u8 rampa_%s[22] = {%s};\n" % (n, ",".join(map(str, ROM[a:a + 22])))
(RAIZ / "src/rampa_dados.h").write_text("// gerado por ferramentas/converter.py\n" + _rampa("desl", 0x9BF5) + _rampa("soma", 0x9C0B) + _rampa("sinal", 0x9C21))

"""Cenas em que o SNES usa truques que o Mega Drive nao tem (girar e aproximar, rolagem por coluna): aqui a imagem ja sai pronta, em celulas."""
import math
import numpy as np
from tomada import NADA, dobra

ROLOS = 6                                           # quadros que cada desenho do pendulo e da estrada fica na tela (10 por segundo)


def celulas(self, tela, h=0, v=0):
    """tela: tintas 232 x 264 ja alinhadas -> 29 x 33 numeros de desenho."""
    t = dobra(tela)
    return np.array([self.tipo(x) for x in t.reshape(-1, 64)]).reshape(29, 33)


VAZIA = lambda: np.full((232, 264), NADA)


class Pendulo:
    """O disco vem desenhado em varias posicoes e anda pela rolagem do plano; a haste e uma linha inclinada pela rolagem de cada linha da tela."""
    CX, CY = 30.5, 144.                             # centro do disco no desenho original

    def __init__(self, ROLOS=ROLOS):
        self.k, self.n = None, ROLOS
        self.canvas = {}

    def matriz(self, Q):
        a, b, c, d = Q.m7
        (cx, cy), h, v = Q.centro, Q.m7rol[0], Q.m7rol[1]
        return a, b, c, d, cx, cy, h, v

    def tex(self, Q):
        Y, X = np.mgrid[0:256, 0:64]
        n = Q.vram[(Y >> 3) * 256 + (X >> 3) * 2].astype(int)
        return Q.vram[(n * 64 + (Y & 7) * 8 + (X & 7)) * 2 + 1].astype(int)

    def desenha(self, Q, m):
        """Disco, gargalo e ponta na escala e no angulo de m, com o centro do disco em (128, 96) de uma folha de 256 x 256."""
        a, b, c, d = m
        T = self.tex(Q)
        y, x = np.mgrid[0:256, 0:256]
        X = np.floor((a * (x - 128) + b * (y - 96)) / 256 + self.CX).astype(int)
        Y = np.floor((c * (x - 128) + d * (y - 96)) / 256 + self.CY).astype(int)
        ok = (X >= 0) & (X < 64) & (Y >= 107) & (Y < 212)
        p = np.where(ok, T[np.clip(Y, 0, 255), np.clip(X, 0, 63)], 0)
        return np.where(p > 0, p, NADA)

    def tela(self, Q):
        a, b, c, d, cx, cy, h, v = self.matriz(Q)
        det = a * d - b * c
        u, w = (self.CX - cx) * 256, (self.CY - cy) * 256
        return (d * u - b * w) / det + cx - h, (a * w - c * u) / det + cy - v - 1      # centro do disco na tela

    def haste(self, Q, fim):
        a, b, c, d, cx, cy, h, v = self.matriz(Q)
        x0 = (256 * (30 - cx) - b * (1 + v - cy)) / a - h + cx
        larg = max(2, min(5, round(2 * 256 / a)))
        col = [6 if i * a / 256 < 1 else 3 for i in range(larg)]
        return x0, -b / a, col

    def __call__(self, tom, Q, o, q):
        if Q.modo != 7 or not Q.m7[0]:
            return (0, 0, np.zeros((29, 33), int)), (0, 0, np.zeros((29, 33), int))
        a, b, c, d = Q.m7
        R = 70 * 256 / math.hypot(a, b)
        if self.k is not None:
            a0, b0, q0 = self.k
            e = math.hypot((a - a0), (b - b0)) / 256 * 70 * (256 / math.hypot(a, b)) ** 1
        if self.k is None or (q - self.k[2] >= self.n and e > .7) or (a, b) == (256, 0) != self.k[:2]:
            # o desenho serve para os proximos quadros: usa a posicao do meio deles, se ja se sabe
            f = self.futuro.get(q + self.n // 2, (a, b, c, d)) if hasattr(self, "futuro") else (a, b, c, d)
            if (a, b) == (256, 0) or not f[0]:
                f = (a, b, c, d)
            self.k = (f[0], f[1], q)
            g = self.desenha(Q, f)
            t = dobra(g)
            self.cel = np.array([tom.tipo(x) for x in t.reshape(-1, 64)]).reshape(32, 32)
        x, y = self.tela(Q)
        # folha de 32 x 32 celulas num plano de 64 x 64
        h, v = (128 - round(x)) & 511, (96 - round(y)) & 511
        if h >= 512 - 300: h -= 512
        if v >= 512 - 300: v -= 512
        ids = np.zeros((29, 33), int)
        for i in range(29):
            for j in range(33):
                l, k = v // 8 + i, h // 8 + j
                if 0 <= l < 32 and 0 <= k < 32:
                    ids[i, j] = self.cel[l, k]
        x0, inc, col = self.haste(Q, 0)
        t = np.full((8, 8), NADA)
        for i, z in enumerate(col):
            t[:, i] = z
        n = tom.tipo(t.ravel())
        hb = np.zeros((29, 33), int)
        hb[:max(0, min(29, math.ceil((y - 25 * 256 / math.hypot(a, b)) / 8) + 1)), 0] = n
        tom.linhas = (1, x0, inc)
        return (h & 511, v & 511, ids), (0, 0, hb)


def titulo(tom, Q, o, q):
    """Logotipo: letreiro (rolagem por coluna) na frente, pendulo parado atras."""
    b = VAZIA()
    if Q.modo == 7:
        c, _ = Q.camada(0)
        if Q.reg[0x2C] & 1:
            b[:224, :256] = np.where(c > 0, c, NADA)
        return (0, 0, np.zeros((29, 33), int)), (0, 0, celulas(tom, b))
    c, _ = Q.camada(1)
    b[:224, :256] = np.where(c > 0, c | 1 << 8, NADA)
    a, h = VAZIA(), Q.h[0] & 7
    if Q.reg[0x2C] & 1:
        c, _ = Q.camada(0)
        a[:224, h:h + 256] = np.where(c > 0, c, NADA)
    return (Q.h[0] & 511, 0, celulas(tom, a)), (0, 0, celulas(tom, b))


def rgb(c):
    """RGB de 5 bits -> tinta de cor pronta."""
    t = 0x8000 | c[..., 0] | c[..., 1] << 5 | c[..., 2] << 10
    return np.where(t == 0xFFFF, 0xFFDE, t)


class Estrada:
    """A pista gira e se aproxima: cada imagem dela vem pronta, 10 por segundo. Nuvens e montanhas rolam de verdade, a 60."""
    HORIZONTE = 56

    def __init__(self, n=ROLOS):
        self.n, self.k = n, None

    def __call__(self, tom, Q, o, q):
        if self.HORIZONTE // 8 * 8 != self.HORIZONTE or 5 not in Q.linha:
            z = np.zeros((29, 33), int)
            Q.pronta = True
            return (0, 0, z), (0, 0, z)
        r = bytearray(Q.reg)
        Q.pronta = True
        if self.k is None or q - self.k >= self.n:
            Q.reg[0x2C] &= ~16; Q.reg[0x2D] &= ~16; Q.reg[0x2E] = Q.reg[0x2F] = 0
            m = Q.imagem(15)
            Q.reg = bytearray(r)
            b = VAZIA()
            b[self.HORIZONTE:224, :256] = rgb(m[self.HORIZONTE:224])
            self.k = q
            self.id = celulas(tom, b)
            tom.fotos.append((q, int(self.id.max())))
        Q.reg[5] = int(Q.por_linha(5, 0)[10])
        ceu = tom.painel(Q, [1])                                # nuvens
        (c, _), (g, _), (f, _) = Q.painel(2), Q.painel(0), Q.camada(1)
        luz = Q.rgb[f[:, 4]]                                    # cor das nuvens em cada linha, que se mistura com a montanha
        a = np.full((64, 512), NADA)
        h2, v2, h0, v0 = [int(z[20]) for k in (2, 0) for z in Q.rolagem(k)]
        y, x = np.mgrid[0:self.HORIZONTE, 0:512]
        m = c[(y + 1 + v2) % c.shape[0], x % c.shape[1]]
        a[:self.HORIZONTE] = np.where(m > 0, rgb((Q.rgb[m] + luz[:self.HORIZONTE, None]) // 2), NADA)
        m = g[(y + 1 + v0) % g.shape[0], x % g.shape[1]]
        a[:self.HORIZONTE] = np.where(m > 0, rgb(Q.rgb[m]), a[:self.HORIZONTE])
        ch = a.tobytes()
        if ch not in self.__dict__.setdefault("serras", {}):
            self.serras[ch] = np.array([tom.tipo(z) for z in dobra(a).reshape(-1, 64)]).reshape(8, 64)
        n = self.HORIZONTE // 8
        ids = self.id.copy()
        ids[:n] = self.serras[ch][:n][:, (np.arange(33) + (h2 & 511) // 8) % 64]
        h1, v1 = int(Q.rolagem(1)[0][20]) & 511, (int(Q.rolagem(1)[1][20]) + 1) & 511
        fundo = ceu[np.ix_((np.arange(29) + v1 // 8) % 64, (np.arange(33) + h1 // 8) % 64)].copy()
        fundo[n + 1:] = 0
        Q.reg = bytearray(r)
        Q.reg[0x31] = 0
        tom.linhas = (3, self.HORIZONTE, h2 & 511)
        return (0, 0, ids, (n, h2 & 511)), (h1, v1 & 7, fundo)


class Tunel:
    """Tunel do tempo (FF 81): o SNES desenha em modo 7 com o quadro mudando a cada linha, e o desenho se repete a cada 128 quadros (medido: out/tun_ciclo.py).
    Aqui: as fotos de uma volta, uma a cada PASSO quadros, tiradas com o brilho todo; o escurecer e o clarear ficam com o brilho da fita."""
    CICLO, N, BASE = 128, 25, 12900                     # 25 fotos por volta, cada uma 5 ou 6 quadros (com 32 a fita nao cabe na janela de 2 MB do cartucho; foto de 3 quadros chegava antes de ser copiada)
    fase = staticmethod(lambda q: (q - Tunel.BASE) % Tunel.CICLO * Tunel.N // Tunel.CICLO)

    def __init__(self, fotos):
        self.fotos, self.ids, self.k = fotos, {}, None

    def __call__(self, tom, Q, o, q):
        Q.pronta = True
        f = self.fase(q)
        if f != self.k:
            if f not in self.ids:
                b = VAZIA()
                b[:224, :256] = rgb(self.fotos[f])
                self.ids[f] = celulas(tom, b)
            self.k = f
            tom.fotos.append((q, int(self.ids[f].max())))
        return (0, 0, self.ids[f], (0, 0)), (0, 0, np.zeros((29, 33), int))


SOME = 260                                          # rolagem que leva a linha para a parte vazia do mapa


class Palacio:
    """O palacio aparece tremendo, como no SNES: cada coluna de blocos mostra outra coluna do desenho (a lista esta no mapa 3), e uma linha sim, outra nao,
    anda alguns pontos; as linhas se revezam a cada quadro."""

    def __init__(self, Q, Qc):
        """Q: quadro com o palacio ja formado; Qc: o mesmo, para o ceu."""
        c, _ = Q.camada(0)
        f, _ = Q.camada(1)
        self.ceu = 0
        v = Q.linha.get(0x10)
        rol = Q.rolagem(1)[1]
        self.ceu = int(np.nonzero(rol != rol[0])[0][0])        # primeira linha do mar
        a = VAZIA()
        a[:224, :256] = np.where(c > 0, c, NADA)
        self.topo = int(np.nonzero((c[:211, :256] > 0).any(1))[0][0]) // 8            # primeira fileira com palacio
        z, r = np.arange(224)[:, None] < self.ceu, bytearray(Q.reg)
        if 8 in Q.linha:                            # acima do horizonte, outro mapa: a lua e o ceu
            Q.reg[8] = int(Q.por_linha(8, Q.reg[8])[10])
        g = Q.painel(1)[0]
        Q.reg = r
        f[:self.ceu, :256] = g[np.ix_((np.arange(self.ceu) + int(rol[10]) + 1) % g.shape[0], (np.arange(256) + int(Q.rolagem(1)[0][10])) % g.shape[1])]
        a[:224, :256] = np.where(z & (a[:224, :256] == NADA), f | 1 << 8, a[:224, :256])
        self.a = a
        self.usadas = np.unique(c[:211, :256][c[:211, :256] > 0])
        mar = np.bincount(f[self.ceu:211].ravel(), minlength=256).astype(float)
        mar[0] = 0
        self.mar = mar / mar.sum()

    def __call__(self, tom, Q, o, q):
        if not hasattr(self, "ida"):
            self.ida = celulas(tom, self.a)
            c, _ = Q.painel(1)
            self.mapas = {}
        Q.media = tuple((self.mar @ Q.rgb).round().astype(int)) if Q.reg[0x2D] & 2 and Q.reg[0x30] & 2 else None
        rol = Q.rolagem(1)[1]
        v = (int(rol[200]) + 1) & 1023
        ch = hash(Q.vram.tobytes())
        if ch not in self.mapas:
            # o mapa do mar pode ser outro abaixo da linha do horizonte
            r = bytearray(Q.reg)
            if 8 in Q.linha:
                Q.reg[8] = int(Q.por_linha(8, Q.reg[8])[200])
            c, _ = Q.painel(1)
            Q.reg = r
            c = np.tile(c, (512 // c.shape[0], 512 // c.shape[1]))
            t = dobra(np.where(c > 0, c | 1 << 8, NADA))
            u, inv = np.unique(t.reshape(-1, 64).astype(np.uint16).view("V128").ravel(), return_inverse=True)
            self.mapas[ch] = np.array([tom.tipo(np.frombuffer(x.tobytes(), np.uint16)) for x in u])[inv].reshape(64, 64)
        p = self.mapas[ch]
        h = Q.h[1] & 511
        ids = p[np.ix_((np.arange(29) + v // 8) % 64, (np.arange(33) + h // 8) % 64)].copy()
        ids[:max(0, self.ceu // 8 - 1)] = 0
        w = Q.mapa(2)[(Q.v[2] >> 3) % 32]
        rh = Q.rolagem(0)[0] & 7
        passo = int(rh[150:160].max())
        tom.linhas = (2, passo, self.ceu, int(rh[150] == 0)) if passo else None
        if passo and Q.media is not None and np.median(Q.rgb[self.usadas].max(-1)) < 17:           # ainda transparente (o SNES soma o palacio ao mar): uma linha de palacio, uma so de mar; as de palacio seguem tremendo
            Q.fio = True
            tom.linhas = (2, SOME, self.ceu, self.ceu & 1, passo if (self.ceu & 1) == int(rh[150] == 0) else 0)
        ida, n = self.ida.copy(), self.ida.shape[1]
        for col in range(1, n):
            e = int(w[(col - 1 + (Q.h[2] >> 3)) % 32])
            ida[self.topo:, col] = self.ida[self.topo:, (col + ((e & 0x3FF) >> 3 if e & 0x2000 else 0)) % 32]
        return (0, 0, ida), (h, v & 511, ids)


def golpe(q):
    """As duas faixas vermelhas do golpe em X contra a Chefe3 (o original pinta com a janela de cores): pontos acesos no quadro q."""
    if not 4131 <= q <= 4228:
        return None
    y, x = np.mgrid[0:224, 0:256]
    g = min(5.5, (q - 4129) * .55)
    de = lambda pares: np.interp(q, *zip(*pares))
    a = (abs(x - 120) < g) & (y <= 176) & (y >= de([(4131, 160), (4136, 137), (4142, 113), (4152, 82), (4156, 69)]))
    c = 96.8 + (x - 78) * .3667
    b = (abs(y - c) < g * 1.06) & (x + (y - c) * .3667 >= de([(4131, 207), (4138, 150), (4142, 130), (4146, 122), (4152, 91), (4156, 80), (4160, 76)]) + 2) & (x + (y - c) * .3667 <= 207)
    return a | b

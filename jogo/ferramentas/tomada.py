"""Primeira metade da 'fita': olha o original quadro a quadro e anota, para cada cena sem jogador (titulo, demonstracao, voo),
que pedacos de cenario e de personagem aparecem, onde, e com que cores. Quem transforma isso em dados do Mega Drive e fita.py."""
import numpy as np
from ppu import Quadro

NADA = 0xFFFF                                       # ponto transparente
PALAVRA = lambda cg, camada, sub=0: cg | camada << 8 | sub << 11       # 'tinta': cor do SNES, camada de onde veio e cor somada por cima


def dobra(c):
    """[h, w] -> [h/8, w/8, 64]"""
    h, w = c.shape
    return c.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).reshape(h // 8, w // 8, 64)


def cor_de(Q, tintas):
    """RGB de 5 bits de cada tinta neste quadro, ja com as somas e subtracoes de cor do SNES (sem o brilho)."""
    t = np.asarray(tintas, int)
    if getattr(Q, "pronta", False) and (t & 0x8000).any():                          # cor pronta (cenas com efeitos por linha)
        r = np.zeros((len(t), 3), int)
        d = t & 0x8000 > 0
        r[d] = np.stack([t[d] & 31, t[d] >> 5 & 31, t[d] >> 10 & 31], -1)
        if (~d).any():
            r[~d] = cor_de(Q, t[~d])
        return r
    cg, k, sub = t & 255, t >> 8 & 7, t >> 11
    arco = getattr(Q, "arco", None)
    c, ads, fixa = Q.rgb[cg].astype(int), Q.reg[0x31], np.array(Q.cor_fixa)
    soma = (ads >> k & 1 > 0) & ~((k == 4) & (cg < 192)) & (k < 6)
    if Q.reg[0x30] >> 4 & 3 == 3:
        soma &= False
    usa = bool(Q.reg[0x30] & 2)
    b = np.where((usa & (sub > 0))[:, None], Q.rgb[sub], fixa)
    if getattr(Q, "media", None) is not None and usa:   # o que se ve atraves dela, em media
        b = np.where((sub > 0)[:, None], b, np.array(Q.media))
    if getattr(Q, "fio", False) and usa:              # so aparece linha sim, linha nao: em dobro, para a soma dar certo
        c = np.where((k == 0)[:, None], c * 2, c)
    s = c - b if ads & 0x80 else c + b
    meio = (ads & 0x40 > 0) & (~usa | (sub > 0))
    s = np.where(np.broadcast_to(meio, soma.shape)[:, None], np.maximum(s, 0) >> 1, s)
    s = np.where(soma[:, None], s, c)
    if getattr(Q, "vidro", False):                  # visto em pontos alternados com o fundo: em media, fundo + cor
        s[k == 6] = Q.rgb[cg[k == 6]] if ads & 0x40 else 1.5 * Q.rgb[cg[k == 6]] + 2
    elif getattr(Q, "raio", None) is not None:
        s[k == 6] = Q.raio
    elif arco is not None and (k == 6).any():
        s[k == 6] = Q.rgb[cg[k == 6]] + 10               # so para escolher as tres posicoes da paleta: a cor de verdade muda a cada poucas linhas da tela (arco_iris)
    s = np.where((k == 5)[:, None], s * 1.4, s)     # fundo quase preto: no Mega Drive, o primeiro degrau acima do preto
    return np.clip(s, 0, 31)


def arco_iris(y):
    """Cor somada ao sapo gigante numa linha da tela, contada a partir do vermelho: vermelho, azul e verde a cada 96 linhas."""
    y = np.asarray(y, float)
    f = lambda c: np.maximum(0, 31 - 2 * np.abs((y - c + 48) % 96 - 48))
    return np.stack([f(0), f(64), f(32)], -1)


class Paleta:                                       # so o que cor_de usa
    def __init__(self, Q):
        self.rgb, self.reg, self.cor_fixa, self.media = Q.rgb, bytes(Q.reg), Q.cor_fixa, getattr(Q, "media", None)
        self.pronta = getattr(Q, "pronta", False)
        self.arco, self.raio, self.vidro = [getattr(Q, n, None) for n in ("arco", "raio", "vidro")]; self.fio = getattr(Q, "fio", False)


class Tomada:
    """A e B: camadas do SNES que vao em cada plano (a primeira da lista manda na rolagem). sub: camada somada, presa ao cenario."""

    def __init__(self, nome, ini, fim, A, B, sub=None, obj=True, passo=1, **extra):
        self.nome, self.ini, self.fim, self.A, self.B, self.sub, self.obj, self.passo, self.extra = nome, ini, fim, A, B, sub, obj, passo, extra
        self.tipos, self.lista = {}, []                     # desenho de 8x8 (tintas) -> numero
        self.blocos, self.lista_blocos = {}, []             # personagem: (w, h, tintas)
        self.quadros = []                                   # por quadro: rolagem, celulas, personagens, cores, brilho
        self.cores, self.cores_de = {}, []
        self._painel, self._soltos = {}, {}
        self.rasgo, self.fotos = None, []                   # fotos: (quadro, ...) em que a imagem inteira da pista troca
        self.huds, self.lista_huds = {}, []                 # quadro de batalha: pedacos da foto
        self.tipo(np.full(64, NADA))

    def tipo(self, c):
        k = c.astype(np.uint16).tobytes()
        n = self.tipos.get(k)
        if n is None:
            n = self.tipos[k] = len(self.lista)
            self.lista.append(c.astype(int))
        return n

    def painel(self, Q, camadas):
        """Numero do desenho de cada celula do plano inteiro (na posicao da primeira camada da lista)."""
        k0 = camadas[0]
        des = tuple(((Q.h[k] - Q.h[k0]) & 511, (Q.v[k] - Q.v[k0]) & 511) for k in camadas + ([self.sub] if self.sub is not None else []))
        tm = Q.reg[0x2C] | Q.reg[0x2D]
        ch = (tuple(camadas), des, tm, bytes(Q.reg[5:13]), hash(Q.vram.tobytes()))
        if ch in self._painel:
            return self._painel[ch]
        lay = {}
        for k, (dx, dy) in zip(camadas + ([self.sub] if self.sub is not None else []), des):
            c, p = Q.painel(k)
            c, p = np.tile(c, (512 // c.shape[0], 512 // c.shape[1])), np.tile(p, (512 // p.shape[0], 512 // p.shape[1]))
            lay[k] = np.roll(c, (-dy, -dx), (0, 1)), np.roll(p, (-dy, -dx), (0, 1))
        out = np.full((512, 512), NADA)
        m3 = Q.reg[5] & 8
        ordem = ([(2, 0)] + ([] if m3 else [(2, 1)]) + [(1, 0), (0, 0), (1, 1), (0, 1)] + ([(2, 1)] if m3 else []))
        for k, pr in ordem:
            if k in camadas and tm >> k & 1:
                c, p = lay[k]
                m = (c > 0) & (p == pr)
                out[m] = c[m] | k << 8
        if self.sub is not None:
            s = lay[self.sub][0]
            m = (s > 0) & (out != NADA)
            out[m] |= s[m] << 11
        tinta = dobra(out)
        u, inv = np.unique(tinta.reshape(-1, 64).astype(np.uint16).view("V128").ravel(), return_inverse=True)
        num = np.array([self.tipo(np.frombuffer(x.tobytes(), np.uint16)) for x in u])
        r = self._painel[ch] = num[inv].reshape(64, 64)
        return r

    def plano(self, Q, camadas):
        """(rolagem x, rolagem y, 29 x 33 numeros) do que aparece na tela."""
        if not camadas:
            return 0, 0, np.zeros((29, 33), int)
        h, v = Q.h[camadas[0]] & 511, (Q.v[camadas[0]] + 1) & 511
        p = self.painel(Q, camadas)
        return h, v, p[np.ix_((np.arange(29) + v // 8) % 64, (np.arange(33) + h // 8) % 64)]

    @staticmethod
    def troca(Q, pa, pb):
        """Onde a segunda camada tem prioridade e a primeira nao, as duas trocam de plano: no Mega Drive a prioridade ja serve para a sombra."""
        (c, p), (d, r) = Q.camada(0), Q.camada(1)
        h, v = pa[0] % 8, pa[1] % 8
        cel = lambda x: np.pad(x, ((v, 8 - v), (h, 8 - h))).reshape(29, 8, 33, 8).any((1, 3))
        m = cel((d > 0) & (r == 1) & (c > 0) & (p == 0)) & ~cel((c > 0) & (p == 1))
        return np.where(m, pb[2], pa[2]), np.where(m, pa[2], pb[2])

    def gente(self, Q, tela):
        """Personagens: (numero do bloco, x, y, espelho), do da frente para o de tras, sem o que o cenario cobre."""
        out = []
        if not (Q.reg[0x2C] | Q.reg[0x2D]) & 16 or not self.obj:
            return out
        obs = Q.objetos()
        if not obs:
            return out
        if self.extra.get("junta"):
            obs = self.agrupa(obs)
        tampa = tela(Q)
        some = np.zeros((224, 256), bool)                   # personagem atras do cenario esconde os que estao atras dele
        for i, x, y, w, h, px, pr in obs:
            f = self.extra.get("filtro_obj")
            if f and not f(i, x, y, px, pr):
                continue
            y0, y1, x0, x1 = max(0, y), min(224, y + h), max(0, x), min(256, x + w)
            t = np.where(px > 0, px | 4 << 8, NADA)
            if tampa is not None:
                m = np.zeros((h, w), bool)
                m[y0 - y:y1 - y, x0 - x:x1 - x] = (tampa[y0:y1, x0:x1] > pr) | some[y0:y1, x0:x1]
                some[y0:y1, x0:x1] |= (m & (px > 0))[y0 - y:y1 - y, x0 - x:x1 - x]
                if (m & (px > 0)).any():
                    t[m] = NADA
            v = (t != NADA).reshape(h // 8, 8, w // 8, 8).any((1, 3))
            if not v.any():
                continue
            ls, cs = np.nonzero(v.any(1))[0], np.nonzero(v.any(0))[0]
            t, yy, xx = t[ls[0] * 8:ls[-1] * 8 + 8, cs[0] * 8:cs[-1] * 8 + 8], y + ls[0] * 8, x + cs[0] * 8
            self.corta(t, xx, yy, out)
        return out

    @staticmethod
    def agrupa(obs):
        """Junta os pedacos que se tocam num desenho so: o Mega Drive aceita menos personagens por tela que o SNES."""
        obs = list(obs)
        mudou = True
        while mudou:
            mudou, k = False, 0
            while k + 1 < len(obs):
                i, x, y, w, h, p, pr = obs[k]
                _, x2, y2, w2, h2, p2, pr2 = obs[k + 1]
                if pr == pr2 and (x == x2 and w == w2 and h + h2 <= 32 and (y + h == y2 or y2 + h2 == y) or y == y2 and h == h2 and w + w2 <= 32 and (x + w == x2 or x2 + w2 == x)):
                    em_pe = x == x2 and w == w2
                    par = [p, p2] if (y < y2 if em_pe else x < x2) else [p2, p]
                    t = np.vstack(par) if em_pe else np.hstack(par)
                    obs[k:k + 2] = [(i, min(x, x2), min(y, y2), t.shape[1], t.shape[0], t, pr)]
                    mudou = True
                k += 1
        return obs

    def corta(self, t, xx, yy, out):
        """Corta um desenho em blocos de ate 32x32, o maior personagem do Mega Drive, e poe em out."""
        if True:
            for b in range(0, t.shape[0], 32):
                for a in range(0, t.shape[1], 32):
                    z = t[b:b + 32, a:a + 32]
                    if not (z != NADA).any() or yy + b >= 224 or xx + a >= 256 or yy + b + z.shape[0] <= 0 or xx + a + z.shape[1] <= 0:
                        continue
                    op = [z, z[:, ::-1], z[::-1], z[::-1, ::-1]]
                    ks = [q.astype(np.uint16).tobytes() for q in op]
                    e = min(range(4), key=lambda j: ks[j])
                    ch = (z.shape, ks[e])
                    n = self.blocos.get(ch)
                    if n is None:
                        n = self.blocos[ch] = len(self.lista_blocos)
                        self.lista_blocos.append(op[e].astype(int))
                    out.append((n, xx + a, yy + b, e))

    def soltos(self, Q, k, jeito):
        """Desenhos da camada k viram personagens. jeito: 'claro' = so clareia o que esta embaixo (tintas da camada 7)."""
        if not (Q.reg[0x2C] | (Q.reg[0x2D] if jeito != "arco" else 0)) >> k & 1:
            return []
        c, _ = Q.painel(k)
        if jeito == "vidro" and not Q.reg[0x31] & 0x40 and Q.rgb[np.unique(c[c > 0])].max(initial=0) < 12:
            return []                                       # quase apagado: os pontos alternados pesariam mais que a cor
        ch = hash(c.tobytes())
        if ch not in self._soltos:
            cel = (dobra(c) > 0).any(-1)
            H, W = cel.shape
            if cel.mean() > .6:                             # memoria de video sendo trocada: o SNES nao chega a mostrar
                cel = np.zeros_like(cel)
            visto, caixas = np.zeros_like(cel), []
            for y, x in zip(*np.nonzero(cel)):
                if visto[y, x]:
                    continue
                pilha, g = [(y, x)], []
                visto[y, x] = True
                while pilha:
                    a, b = pilha.pop()
                    g.append((a, b))
                    for i, j in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                        if 0 <= i < H and 0 <= j < W and cel[i, j] and not visto[i, j]:
                            visto[i, j] = True
                            pilha.append((i, j))
                g = np.array(g)
                a, b, i, j = *g.min(0), *(g.max(0) + 1)
                m = np.zeros_like(c, bool)
                for u, v in g:
                    m[u * 8:u * 8 + 8, v * 8:v * 8 + 8] = True
                t = np.where(m & (c > 0), c | {"claro": 7, "arco": 6, "vidro": 6}.get(jeito, k) << 8, NADA)
                if jeito == "vidro":
                    t[np.indices(t.shape).sum(0) % 2 > 0] = NADA
                t = t[a * 8:i * 8, b * 8:j * 8]
                # tira as bordas vazias, para gastar menos
                ls, cs = np.nonzero((t != NADA).any(1))[0], np.nonzero((t != NADA).any(0))[0]
                t = t[ls[0]:ls[-1] + 1, cs[0]:cs[-1] + 1]
                y0, x0 = a * 8 + ls[0], b * 8 + cs[0]
                t = np.pad(t, ((0, -t.shape[0] % 8), (0, -t.shape[1] % 8)), constant_values=NADA)
                caixas.append((int(x0), int(y0), t))
            self._soltos[ch] = caixas
        out, fim = [], 224 if self.extra.get("alto") else 212
        H, W = c.shape
        for x, y, t in self._soltos[ch]:
            x, y = (x - Q.h[k]) % W, (y - Q.v[k] - 1) % H
            for yy in (y, y - H):
                for xx in (x, x - W):
                    if xx < 256 and yy < fim and xx + t.shape[1] > 0 and yy + t.shape[0] > 0:
                        self.corta(t, xx, yy, out)
        return [s for s in out if s[1] < 256 and s[2] < fim]

    def tampa(self, Q):
        """Para cada ponto da tela, a menor prioridade de personagem que ainda fica atras do cenario... mais um."""
        t = np.zeros((224, 256), int)
        tm = Q.reg[0x2C]
        for k in (1, 0):
            if tm >> k & 1 and Q.modo in (0, 1):
                c, p = Q.camada(k)
                t[(c > 0) & (p == 0)] = np.maximum(t[(c > 0) & (p == 0)], 2)        # na frente dos de prioridade 0 e 1
                t[(c > 0) & (p == 1)] = 3                                            # e dos de 2
        if tm >> 2 & 1 and Q.modo == 1 and self.sub != 2 and not self.extra.get("solta"):
            c, p = Q.camada(2)
            m = (c > 0) & (p == 1)
            t[m] = 4 if Q.reg[5] & 8 else np.maximum(t[m], 1)
        return t

    def visiveis(self, s):
        """Tira da lista quem esta inteiro atras de outros."""
        cheio, out = np.zeros((288, 320), bool), []         # com uma folga de 32 pontos em volta
        for b, x, y, e in s:
            m = self.lista_blocos[b] != NADA
            m = m[:, ::-1] if e & 1 else m
            m = m[::-1] if e & 2 else m
            c = cheio[y + 32:y + 32 + m.shape[0], x + 32:x + 32 + m.shape[1]]
            m = m[:c.shape[0], :c.shape[1]]
            if (m & ~c).any():
                out.append((b, x, y, e))
                c |= m
        return out

    def acha_arco(self, Q, foto):
        """Em que linha esta o vermelho do arco-iris do sapo, pela foto."""
        c, _ = Q.camada(2)
        c, f = c[56:211], foto[56:211].astype(int) >> 3
        m = c > 0
        if m.sum() < 60:
            return None
        base, y = Q.rgb[c[m]], np.nonzero(m)[0] + 56
        e = [np.abs(np.clip(base + arco_iris(y - d).astype(int), 0, 31) - f[m]).clip(0, 8).sum() for d in range(96)]
        return int(np.argmin(e))

    def olha(self, o, q):
        Q, arco = Quadro(o.estado()), None
        if self.extra.get("solta", (0, ""))[1] == "arco" and Q.reg[0x2C] & 4:
            d = self.acha_arco(Q, np.asarray(o.foto().convert("RGB").resize((256, 224))))
            self._arco = getattr(self, "_arco", 0) if d is None else d
            Q.arco, arco = True, (4, self._arco)            # como no original, as cores mudam com a linha da tela: a fita diz onde esta o vermelho
        raio = __import__("fontes").golpe(q) if "raio" in self.extra else None
        if raio is not None:                                # golpe de luz: uma cor so, medida na foto
            Q.raio = np.median(np.asarray(o.foto().convert("RGB").resize((256, 224)))[raio] >> 3, 0).astype(int)
        Q.vidro = self.extra.get("solta", (0, ""))[1] == "vidro"
        tela, self.linhas = self.extra.get("fonte"), None
        if tela:
            pa, pb = tela(self, Q, o, q)
        else:
            pa, pb, self.linhas = self.plano(Q, self.A), self.plano(Q, self.B), arco
            if self.A == [0] and self.B == [1] and pa[:2] == pb[:2]:
                a, b = self.troca(Q, pa, pb)
                pa, pb = (*pa[:2], a), (*pb[:2], b)
        s = self.gente(Q, self.extra.get("tampa", lambda z: self.tampa(z)))
        ch = (bytes(Q.cg.astype(np.uint16)), Q.reg[0x30], Q.reg[0x31], Q.cor_fixa, getattr(Q, "media", None), getattr(Q, "arco", None), getattr(Q, "fio", False), tuple(getattr(Q, "raio", ())))
        if ch not in self.cores:
            self.cores[ch] = len(self.cores_de)
            self.cores_de.append(Paleta(Q))
        if self.extra.get("solta"):
            n = 0
            if "hud" in self.extra and Q.vidro:             # os numeros do golpe continuam legiveis na frente do cristal
                num = lambda z: int(self.lista_blocos[z[0]][self.lista_blocos[z[0]] != NADA][0]) >> 4 == 0x48
                s = [z for z in s if num(z)] + [z for z in s if not num(z)]
                n = sum(map(num, s))
            s = s[:n] + self.soltos(Q, *self.extra["solta"]) + s[n:]
        if raio is not None:
            self.corta(np.where(raio, 6 << 8 | 1, NADA), 0, 0, s)
        if len(s) > 50:
            s = self.visiveis(s)
        self.quadros.append([pa, pb, s, self.cores[ch], 15, None, self.cortina(Q), None, self.linhas])
        return Q

    def cortina(self, Q):
        """Faixa visivel da tela (esquerda, direita, bordas rasgadas: 1 = esquerda, 2 = direita) quando uma cortina preta esta passando."""
        if not Q.reg[0x2E] & 3:
            return None
        m = ~Q.janela(0)[:211]
        if m[:, 2:254].all():
            return None
        if not m.any():
            return 256, 256, 0
        e, d = np.where(m.any(1), m.argmax(1), 256), np.where(m.any(1), 256 - m[:, ::-1].argmax(1), 0)
        a, b = int(np.median(e)), int(np.median(d))
        for x, z in ((e, a), (d, b)):
            if 90 < z < 160 and np.ptp(x):
                self.rasgo = x - z
        return a if a > 1 else 0, b if b < 255 else 256, int(a > 1 and np.ptp(e) > 0) + 2 * int(b < 255 and np.ptp(d) > 0)

    def hud(self, q, foto):
        """Quadro de batalha: abre e fecha do meio para as pontas, 2 linhas por quadro."""
        a, b, y = self.extra["hud"]                         # primeiro e ultimo quadro com ele na tela; primeira linha
        if not a <= q <= b:
            return None
        k = min(q - a, b - q)
        on, off = max(y, y + 22 - 2 * k), min(y + 48, y + 26 + 2 * k)
        f = foto[y:y + 48].copy() if off - on == 48 else None
        if f is not None:
            n = self.huds.setdefault(f.tobytes(), len(self.lista_huds))
            if n == len(self.lista_huds):
                self.lista_huds.append(f)
        else:
            n = -1
        return on, off, n

    def brilho(self, o, Q, perto):
        """Nas lutas o registrador fica em 0 (o brilho e trocado a cada linha): ai, confere pela foto no comeco e no fim."""
        if not np.frombuffer(o.img[0], np.uint8).any():
            return 0
        b = Q.brilho or (Q.confere(o.foto())[1] if perto else 15)
        return b if b < 14 or Q.brilho else 15              # 14 e 15 quase nao se distinguem na foto

    def grava(self, o):
        """o tem de estar no quadro ini."""
        for q in range(self.ini, self.fim):
            if q > self.ini:
                o.roda(1)
            Q = self.olha(o, q)
            self.quadros[-1][4] = self.brilho(o, Q, q - self.ini < 100 or self.fim - q < 50)
            if "hud" in self.extra:
                self.quadros[-1][7] = self.hud(q, np.asarray(o.foto().convert("RGB").resize((256, 224))))
            if self.extra.get("guarda", False) or (q - self.ini) % 40 == 20:
                self.quadros[-1][5] = np.asarray(o.foto().convert("RGB").resize((256, 224))).copy()
        self._painel, self._soltos = {}, {}
        self.extra.pop("fonte", None)                       # nao cabe no arquivo
        return self

"""Personagens no formato do jogo: cada conjunto de graficos entra uma vez na ROM, com as cores originais (1 a 12),
e os quadros so dizem quais pedacos de 8x8 usar. O jogo troca as cores na hora, conforme a cena."""
import numpy as np

ESPELHO_H, ESPELHO_V = 0x0800, 0x1000                       # mesmos bits do video do Mega Drive
VAZIO = np.zeros((8, 8), np.uint8).tobytes()


class Banco:
    """Pedacos de 8x8 sem repeticao, contando os espelhados."""
    def __init__(self, espelho=True):
        self.n, self.lista, self.espelho = {VAZIO: 0}, [np.zeros((8, 8), np.uint8)], espelho

    def poe(self, t):
        for f in range(4 if self.espelho else 1):     # sem espelho (Hero1, parte 11): o jogo copia o pedaco direto, sem virar
            v = t[:, ::-1] if f & 1 else t
            v = v[::-1] if f & 2 else v
            n = self.n.get(v.tobytes())
            if n is not None:
                return n | (ESPELHO_H if f & 1 else 0) | (ESPELHO_V if f & 2 else 0)
        self.n[t.tobytes()] = n = len(self.lista)
        self.lista.append(t.copy())
        return n


def camadas(pecas, tiles):
    """Separa as pecas de um quadro em grades de 8x8. Pecas da mesma grade se juntam; a primeira da lista fica na frente."""
    grades = []                                             # [(fase, {(coluna, linha): desenho 8x8})], da frente para tras
    for x, y, ws in pecas:
        cel = {}
        for c, w in enumerate(ws):
            if (w & 0x3FF) >= len(tiles):
                continue
            t = np.where(tiles[w & 0x3FF] < 13, tiles[w & 0x3FF], 0).astype(np.uint8)
            t = t[:, ::-1] if w & 0x4000 else t
            t = t[::-1] if w & 0x8000 else t
            if t.any():
                cel[(x >> 3) + (c & 1), (y >> 3) + (c >> 1)] = t
        if not cel:
            continue
        fase = (x & 7, y & 7)
        for f, g in reversed(grades):                       # so junta se nenhuma grade de outra fase ficar no meio
            if f == fase:
                for k, t in cel.items():
                    g[k] = np.where(g[k] > 0, g[k], t) if k in g else t
                break
            fx, fy = fase
            if any(abs(a * 8 + f[0] - c * 8 - fx) < 8 and abs(b * 8 + f[1] - d * 8 - fy) < 8 for a, b in g for c, d in cel):
                grades.append((fase, cel))
                break
        else:
            grades.append((fase, cel))
    return grades


def retangulos(cel):
    """Cobre as celulas com sprites de ate 4x4 pedacos, gastando o minimo de sprites."""
    falta, out = set(cel), []
    while falta:
        melhor = None
        for (c, l) in falta:
            for w in range(1, 5):
                for h in range(1, 5):
                    for c0 in {c, c - w + 1}:
                        for l0 in {l, l - h + 1}:
                            k = {(a, b) for a in range(c0, c0 + w) for b in range(l0, l0 + h)}
                            g = len(k & falta)
                            nota = (g - .35 * (w * h - g), -w * h, -c0, -l0)
                            if melhor is None or nota > melhor[0]:
                                melhor = (nota, c0, l0, w, h, k)
        out.append(melhor[1:5])
        falta -= melhor[5]
    return out


class Ficha:
    def __init__(self, p=None, quadros=None, lut=None):
        """p: Personagem da ROM. quadros: desenhos prontos {(x, y): cor} no lugar dos da ROM.
        lut: cores ja trocadas no cartucho e pedacos sem espelho (Hero1, parte 11: a copia vira 8 palavras longas por pedaco)."""
        self.banco, self.inicio, self.dados, self.max_pedacos, self.sprites = Banco(lut is None), [], [], 1, []
        lut = None if lut is None else np.array(list(lut) + [0] * 16, np.uint8)[:16]
        lista = [camadas(q, p.t) for q in p.quadros] if quadros is None else [self._pixels(q) for q in quadros]
        for grades in lista:
            sp, td = [], []
            for (fx, fy), cel in grades:
                for c0, l0, w, h in retangulos(cel):
                    sp.append((c0 * 8 + fx, l0 * 8 + fy, (w - 1) << 2 | (h - 1)))
                    td += [self.banco.poe(cel[c, l] if lut is None else lut[cel[c, l]]) if (c, l) in cel else 0 for c in range(c0, c0 + w) for l in range(l0, l0 + h)]
            self.inicio.append(len(self.dados))
            xs = [x for x, _, _ in sp] or [0]
            ys = [y for _, y, _ in sp] or [0]
            x1 = max([x + (t >> 2) * 8 + 7 for x, _, t in sp] or [0])
            y1 = max([y + (t & 3) * 8 + 7 for _, y, t in sp] or [0])
            self.dados += [len(sp) << 8 | len(td), (min(xs) & 255) << 8 | min(ys) & 255, (x1 & 255) << 8 | y1 & 255]
            for x, y, t in sp:
                assert -128 <= x < 128 and -128 <= y < 128
                self.dados += [(x & 255) << 8 | y & 255, t]
            self.dados += td
            self.sprites.append(len(sp))
            self.max_pedacos = max(self.max_pedacos, len(td))
        self.seq, self.dur = (p.seq, p.dur) if p else (bytes(16), bytes([60, 0, 0, 0]))

    @staticmethod
    def _pixels(q):
        cel = {}
        for (x, y), c in q.items():
            cel.setdefault((x >> 3, y >> 3), np.zeros((8, 8), np.uint8))[y & 7, x & 7] = c
        return [((0, 0), cel)]

    def bytes(self):
        return len(self.banco.lista) * 32 + (len(self.dados) + len(self.inicio)) * 2 + len(self.seq) + len(self.dur)

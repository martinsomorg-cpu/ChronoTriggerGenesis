"""As falas saem em codigos de Huffman que dependem da letra anterior: metade do cartucho, e o jogo le uma letra por vez (fala.c, decifra). As contagens saem de todas as falas da ROM."""
import heapq
from collections import Counter, defaultdict


def tamanhos(c):
    """simbolo -> quantos bits. Um simbolo so: nenhum bit."""
    if len(c) == 1: return {next(iter(c)): 0}
    h = [(v, s, (s,)) for s, v in c.items()]; heapq.heapify(h); t = Counter()
    while len(h) > 1:
        a, b = heapq.heappop(h), heapq.heappop(h)
        for s in a[2] + b[2]: t[s] += 1
        heapq.heappush(h, (a[0] + b[0], min(a[1], b[1]), a[2] + b[2]))
    return dict(t) if max(t.values()) <= 16 else tamanhos({s: v + max(1, sum(c.values()) >> 15) for s, v in c.items()})       # o jogo le ate 16 bits por codigo


class Letras:
    def __init__(self, textos):
        """textos: listas de codigos, cada uma terminada por FF. A letra anterior da primeira e FF."""
        C = defaultdict(Counter)
        for t in textos:
            a = 0xFF
            for b in t: C[a][b] += 1; a = b
        geral = Counter(); [geral.update(c) for c in C.values()]; tg = tamanhos(geral); proprio = {}
        for a, c in C.items():                              # letra rara: a tabela dela custaria mais do que poupa; usa a geral
            t = tamanhos(c)
            if sum(v * (tg[s] - t[s]) for s, v in c.items()) / 8 > len(c) + 1 + max(t.values()): proprio[a] = t
        resto = Counter(); [resto.update(c) for a, c in C.items() if a not in proprio]
        self.tab, self.onde, self.cod = [], [0] * 256, {}
        for a, t in [(None, tamanhos(resto) if resto else {0xFF: 0})] + sorted(proprio.items()):
            de = len(self.tab); ordem = sorted(t, key=lambda s: (t[s], s)); m = max(t.values()); contas = [sum(v == k for v in t.values()) for k in range(1, m + 1)]; assert max(contas or [0]) < 256
            self.tab += [m] + contas + ordem; cod, n, k = {}, 0, 0
            for s in ordem: n <<= t[s] - k; k = t[s]; cod[s] = (n, k); n += 1
            for b in (range(256) if a is None else [a]): self.onde[b], self.cod[b] = de, cod

    def fecha(self, t):
        """Os bytes de uma fala, do bit mais alto para o mais baixo."""
        assert t[-1] == 0xFF and 0xFF not in t[:-1], "a fala acaba no primeiro FF"
        n, k, a = 0, 0, 0xFF
        for b in t:
            assert b in self.cod[a], ("par de letras que nenhuma fala da ROM tem", a, b)
            v, q = self.cod[a][b]; n, k, a = n << q | v, k + q, b
        z = -k % 8; return list((n << z).to_bytes((k + z) // 8 or 1, "big"))

    def abre(self, d):
        """O contrario, como o jogo faz: para conferir."""
        bits = (d[k >> 3] >> (7 - (k & 7)) & 1 for k in range(len(d) * 8)); r, a = [], 0xFF
        while True:
            c = self.onde[a]; m = self.tab[c]; s, n, p = c + 1 + m, 0, 0
            if m:
                for k in range(m):
                    n = n << 1 | next(bits); q = self.tab[c + 1 + k]
                    if n - p < q: break
                    s += q; p = p + q << 1
                s += n - p
            a = self.tab[s]; r.append(a)
            if a == 0xFF: return r

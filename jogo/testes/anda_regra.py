"""A regra de andar do jogo (C0:8B5D a 9B9A, a mesma do src/objetos.c), em Python, para o robo da historia achar o caminho como o Crono anda de verdade."""
from collections import deque
from rom import Cena, Roteiro, saidas, baus_bloco
DESL = [130,2,2,130,129,1,1,129,131,3,3,131,129,1,1,129,131,3,3,131,130,2]; SOMA = [61,3,3,61,125,3,195,61,62,35,3,29,61,195,3,125,30,3,35,61,61,3]; SINAL = [0,0,255,255]*5 + [0,0]
LG = 0x70; D4 = {"UP": (0, -16), "DOWN": (0, 16), "LEFT": (-16, 0), "RIGHT": (16, 0)}
class Regra:
    def __init__(s, n):
        s.n = n; s.p = [[tuple(int(v) for v in c) for c in l] for l in Cena(n).prop]; s.H = len(s.p); s.W = len(s.p[0]); s.barra = set(); s.viz = {}; s.usa_alt = False; s.alt = {}; s.fechada = set(); s.falhou = set(); s.baus = set(baus_bloco(n)) if n < 0x1F0 else set()
        for i in Roteiro(Cena(n).roteiro).cmd.values():        # E4 e E5: pedacos do mapa que o roteiro troca (portas que abrem, pontes, passagens)
            if i[0] in (0xE4, 0xE5):
                x0, y0, x1, y1, dx, dy = i[1:7]
                for y in range(y0, y1 + 1):
                    for x in range(x0, x1 + 1):
                        if y < s.H and x < s.W: s.alt.setdefault((dx + x - x0, dy + y - y0), []).append(s.p[y][x])
    def lado(s, f, x, y):
        fx, fy = x & 255, y & 255
        if f == 0: return 1
        if f == 1: return 0
        if f < 24:
            i = f - 2; t = fx >> (DESL[i] & 7)
            if DESL[i] & 0x80: t = ~t & 255
            return not (SINAL[i] ^ (SOMA[i] + t - (fy >> 2)) & 255) & 0x80
        return {24: fx >= 128, 25: fy >= 128, 26: not (fx < 128 and fy >= 128), 27: not (fx >= 128 and fy >= 128), 28: not (fx >= 128 and fy < 128), 29: not (fx < 128 and fy < 128)}.get(f, True)
    def prova(s, x, y):
        bx, by = x >> 8, y >> 8
        if (bx, by) in s.barra or (bx, by) in s.fechada or (bx, by) in s.baus: s.a = s.b = s.m = 0; return 1
        r = s.prova1(x, y, s.p[by][bx] if 0 <= bx < s.W and 0 <= by < s.H else None)
        if r and s.usa_alt:
            for c in s.alt.get((bx, by), ()):
                r = s.prova1(x, y, c)
                if not r: break
        return r
    def prova1(s, x, y, c):
        s.a = s.b = s.m = 0
        if c is not None:
            s.a, s.b = c[1], c[2]; s.m = c[2]; f = c[0] >> 2
            if f != 30 and not s.lado(f, x, y): s.m >>= 3
        if s.m & 4: return s.nv == 3
        n = s.m & 3; return n == 0 or (n != 3 and s.nv != 3 and n != s.nv)
    def vale(s, x, y, ax, ay):
        if s.prova(x + ax, y + ay): return 0, 0
        if not s.m & 4: s.nv = s.m & 3
        return ax, ay
    def de_lado(s, x, y, ax):
        px = x + ax + (LG if ax > 0 else -LG); P = s.prova
        if P(px, y):
            if P(px, y - LG): return 0, 0
            if not P(px, y - 16): return (0, 0) if P(px, y - LG - 16) else s.vale(x, y, ax, -16)
            return (0, 0) if P(px - ax, y - LG - 16) else s.vale(x, y, 0, -16)
        if not P(px, y - LG): return s.vale(x, y, ax, 0)
        if P(px, y + 16): return 0, 0
        if not P(px, y - LG + 16): return s.vale(x, y, ax, 16)
        return (0, 0) if P(px - ax, y + 16) else s.vale(x, y, 0, 16)
    def em_pe(s, x, y, ay):
        py = y + ay - (LG if ay < 0 else 0); P = s.prova
        if P(x - LG, py):
            if P(x + LG, py): return 0, 0
            if not P(x + 16 - LG, py): return (0, 0) if P(x + LG + 16, py) else s.vale(x, y, 16, ay)
            return (0, 0) if P(x + LG + 16, py - ay) else s.vale(x, y, 16, 0)
        if not P(x + LG, py): return s.vale(x, y, 0, ay)
        if not P(x - 16 + LG + 1, py): return (0, 0) if P(x - LG - 16, py) else s.vale(x, y, -16, ay)
        return (0, 0) if P(x - LG - 16, py - ay) else s.vale(x, y, -16, 0)
    def anda(s, x, y, nv, d, n=8):
        s.nv = nv; dx, dy = D4[d]
        for _ in range(n):
            ax, ay = s.de_lado(x, y, dx) if dx else s.em_pe(x, y, dy)
            if not (ax or ay): break
            x += ax; y += ay
        return x, y, s.nv
    def nivel(s, x, y):
        """O andar em que ele esta, pelo chao debaixo do pe; no chao que serve aos dois (3) e na divisa (4) vale o ultimo que se soube."""
        for px, py in ((x, y), (x, y - 1), (x - LG, y), (x + LG, y), (x, y - LG)):
            s.nv = 3
            if not s.prova(px, py) and not s.m & 4 and s.m & 3 in (1, 2): s.ult = s.m & 3; return s.ult
        return getattr(s, "ult", 1)
    def rota(s, x, y, nv, alvo, evita=(), limite=60000, perto=False, gente=()):
        """Direcoes de 8 em 8 pontos ate o pe cair num bloco de alvo. perto: aceita o ponto alcancavel mais perto do alvo."""
        k0 = (x, y, nv); vem = {(x >> 7, y >> 7, nv): (None, None, k0)}; f = deque([k0]); alvo = set(alvo); melhor = (1 << 30, None); tx, ty = next(iter(alvo))
        ach = None
        while f and len(vem) < limite:
            e = f.popleft(); q = (e[0] >> 7, e[1] >> 7, e[2]); b = (e[0] >> 8, e[1] >> 8)
            if b in alvo: ach = q; break
            d = min(abs(e[0] / 256 - a[0] - .5) + abs(e[1] / 256 - a[1] - .5) for a in alvo) if perto else 0
            if perto and d < melhor[0]: melhor = (d, q)
            for t in D4:
                if (q[0], q[1], t) in s.falhou: continue       # ja tentou este passo e nao andou
                g = s.viz.get((e, t))
                if g is None:
                    g = s.anda(*e, t)
                    for _ in range(3):                  # escorregou e ficou na mesma casa: continua no mesmo lado
                        if g == e or (g[0] >> 7, g[1] >> 7, g[2]) != (e[0] >> 7, e[1] >> 7, e[2]): break
                        g = s.anda(*g, t)
                    s.viz[(e, t)] = g
                r = (g[0] >> 7, g[1] >> 7, g[2]); gb = (g[0] >> 8, g[1] >> 8)
                if r in vem or gb in evita and gb not in alvo: continue
                if gente and gb not in alvo:           # a caixa de quem barra (223 para cada lado do ponto de prova): so nao entra quem vem de fora
                    vx, vy = {"UP": (0, -0x80), "DOWN": (0, 0x10), "LEFT": (-0x80, -0x40), "RIGHT": (0x80, -0x40)}[t]
                    if any(abs(g[0] + vx - a) <= 223 and abs(g[1] + vy - b_) <= 223 and abs(g[0] - a) + abs(g[1] - b_) < abs(e[0] - a) + abs(e[1] - b_) for a, b_ in gente): continue
                vem[r] = (q, t, g); f.append(g)
        if ach is None: ach = melhor[1] if perto else None
        if ach is None: return None
        c = []
        while vem[ach][0] is not None: c.append((vem[ach][1], vem[ach][2])); ach = vem[ach][0]
        return c[::-1]

"""Empacota as partituras de todas as musicas juntas: os timbres vao para uma tabela so (cada um uma vez no cartucho) e o corte dos pedacos e o de menor tamanho.
Formato do motor v20: o de antes (LLLMMMMM, bytes soltos, distancia) mais 02 LO HI = 30 bytes do timbre: HI:LO sem os 5 bits baixos = endereco na janela 8000-FFFF; bits 0-4 de LO = banco de 32 KB dentro da tabela.
empacota_todas({n: xgm}) -> ({n: partitura}, tabela). A tabela fica em endereco multiplo de 32768 e o 68000 escreve endereco >> 15 em MOTOR_TIMBRES (motor_volume.h)."""
import os, sys, collections; TEMPO = float(os.environ.get("TEMPO", ".4"))      # cada pedaco tambem gasta tempo do Z80: vale isto em bytes
import sys, collections; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))); from empacota import comando, blocos, casas
def timbres(d, fm=True):
    """{posicao: 30 bytes} de cada comando que carrega um timbre"""
    r = {}; p = 0
    while fm and p < len(d):
        k, _, v = comando(d, p, True)
        if d[p] >> 4 == 2: r[p + 1] = bytes(d[p + 1:p + 31]); assert k == 31, k
        p += k
        if v: break
    return r
def ficha(k): e = 0x8000 | (k * 32 & 0x7FFF); return bytes((2, e & 0xE0 | k * 32 >> 15, e >> 8))
def compacta(d, ini, partes, base, T, I):
    out = bytearray(); ult = collections.defaultdict(list); feito = ini; N = len(d); M = {}
    def poe(tok, lit=0):
        """uma pagina de 256 bytes nunca e cruzada no meio de um pedaco (e ali que o motor troca de banco)"""
        while True:
            a = base + len(out)
            if a >> 8 == a + len(tok) - 1 >> 8: out.extend(tok); return
            cabe = min(255 - (a & 255), lit); cabe -= cabe > 0 and cabe == lit and tok[0] & 31 == 2      # sobrar so "repete 2" viraria a ficha do timbre
            out.append(cabe << 5 | 1); out.extend(tok[1:1 + cabe]); tok = bytes(((lit - cabe) << 5 | tok[0] & 31,)) + tok[1 + cabe:]; lit -= cabe
            if tok == b"\0": return
    for a, b in partes:
        for p in range(a, b):                     # o maior pedaco repetido nos ultimos 255 bytes
            m = dist = 0
            for q in reversed(ult[bytes(d[p:p + 2])]):
                if p - q > 255: break
                n = 2
                while n < 31 and p + n < b and d[q + n] == d[p + n]: n += 1
                if n > m: m, dist = n, p - q
                if m == 31: break
            M[p] = (min(m, b - p), dist); L = ult[bytes(d[p:p + 2])]; L.append(p)
            if len(L) > 300: del L[:150]
        f = {b: (0, None)}
        g = lambda q, mi: min(((f[q + m][0] + 1, m) for m in range(max(mi, M[q][0] - 3), M[q][0] + 1)), default=(9e9, 0)) if q < b and M[q][0] >= mi else (9e9, 0)
        for p in range(b - 1, a - 1, -1):
            best = (9e9, None)
            if p in T and T[p] in I and p + 30 <= b: best = (3 + TEMPO + f[p + 30][0], ("t", I[T[p]]))
            for l in range(min(7, b - p) + 1):
                c, m = g(p + l, 3 if l == 0 else 2); k = 1 + l + TEMPO
                if k + c < best[0]: best = (k + c, (l, m))
                if l and k + f[p + l][0] < best[0]: best = (k + f[p + l][0], (l, 0))
            f[p] = best
        p = a
        while p < b:
            l, m = f[p][1]
            if l == "t": poe(ficha(m)); p += 30; continue
            q = p + l; poe(bytes((l << 5 | m,)) + bytes(d[p:q]) + (bytes((-M[q][1] & 255,)) if m else b""), l); p = q + m
        out.append(0)
    return out
def descompacta(z, tab):
    out = bytearray(); p = 0
    while p < len(z):
        h = z[p]; p += 1; l, m = h >> 5, h & 31
        if h == 2: e = (z[p + 1] << 8 | z[p] & 0xE0) & 0x7FFF | (z[p] & 31) << 15; out += tab[e:e + 30]; p += 2; continue
        out += z[p:p + l]; p += l
        if m > 1:
            k = 256 - z[p] if z[p] else 256; p += 1
            for _ in range(m): out.append(out[-k])
    return out
def partes(x):
    u = lambda a: x[a] | x[a + 1] << 8; assert x[:4] == b"XGM2"; x = casas(x)[4:]; s = 0x100 + u(2) * 256; f = u(4) * 256; return x[:s], x[s:s + f], x[s + f:s + f + u(6) * 256]
def fluxo(d, fm, I, tab):
    d, p, r = bytearray(d), 0, None
    while r is None:
        n, _, volta = comando(d, p, fm)
        if volta: r = p
        p += n
    d = d[:p]; alvo = int.from_bytes(d[r + 1:r + 4], "little"); alvo = 0 if alvo == 0xFFFFFF else alvo; T = timbres(d, fm)
    antes = compacta(d, 0, blocos(d, fm, 0, alvo), 0, T, I); d[r + 1:r + 4] = len(antes).to_bytes(3, "little"); z = antes + compacta(d, alvo, blocos(d, fm, alvo, p), len(antes), T, I)
    assert descompacta(antes, tab) == d[:alvo] and descompacta(z[len(antes):], tab) == d[alvo:]; return z + bytes(-len(z) % 256)
def uma(a):
    n, x, I, tab = a; c, F, P = partes(x); F, P = fluxo(F, True, I, tab), fluxo(P, False, I, tab); c = bytearray(c); c[1] = 8; c[4:6] = (len(F) // 256).to_bytes(2, "little"); c[6:8] = (len(P) // 256).to_bytes(2, "little"); return n, bytes(c + F + P)
def empacota_todas(X, Q=None, minimo=2):
    C = collections.Counter(t for x in X.values() for t in timbres(partes(x)[1]).values()); L = [t for t, k in C.most_common() if k >= minimo]; assert len(L) < 32768; tab = b"".join(t + b"\0\0" for t in L); I = {t: k for k, t in enumerate(L)}
    return dict((Q.imap_unordered if Q else map)(uma, [(n, x, I, tab) for n, x in X.items()])), tab

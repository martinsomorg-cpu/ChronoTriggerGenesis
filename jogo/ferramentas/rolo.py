"""Rolo: compressor de fita, para o que o Mega le em ordem durante a cena (listas de sprites, cores, letras).  So bytes, para abrir aos poucos (rolo_ em src/cena_filme.c).
0nnnnnnn = n + 1 bytes novos | 1nnndddd dddddddd = copia n + 3 (n = 7: mais um byte, + 10) de tras d + 1 (ate 4096), nunca mais de 128 bytes de uma vez | a escolha e a de menor tamanho (programacao dinamica)"""
def aperta(b, janela=2048, antes=b""):
    # antes: o que ja esta aberto logo atras na memoria (tambem pode ser copiado)
    A = len(antes); b = bytes(antes) + bytes(b); N = len(b); prox = {}; melhor = [None] * N; tab = {}
    # o maior pedaco igual em cada ponto (qualquer comprimento menor serve com a mesma distancia)
    for i in range(N):
        k = b[i:i + 3]; L = 0; D = 0
        if len(k) == 3:
            v = tab.setdefault(k, [])
            for p in reversed(v[-400:]):
                if i - p > janela: break
                n = 3
                while n < 128 and i + n < N and b[p + n] == b[i + n]: n += 1
                if n > L:
                    L, D = n, i - p
                    if n == 128: break
            v.append(i)
        melhor[i] = (L, D)
    INF = 1 << 60; c = [INF] * (N + 1); c[N] = 0; e = [None] * N
    lit = [INF] * (N + 1)
    for i in range(N - 1, A - 1, -1):
        bst, es = INF, None
        for n in range(1, min(128, N - i) + 1):          # n bytes novos
            v = 1 + n + c[i + n]
            if v < bst: bst, es = v, (0, n)
        L, D = melhor[i]
        for n in range(3, L + 1):
            v = 2 + (n >= 10) + c[i + n]
            if v < bst: bst, es = v, (D, n)
        c[i], e[i] = bst, es
    o = bytearray(); i = A
    while i < N:
        D, n = e[i]
        if not D: o.append(n - 1); o += b[i:i + n]
        else:
            m = min(n - 3, 7); o += bytes([0x80 | m << 4 | (D - 1) >> 8, (D - 1) & 255]) + (bytes([n - 10]) if m == 7 else b"")
        i += n
    assert abre(bytes(o), antes) == bytes(b); return bytes(o)
def abre(z, antes=b""):
    o = bytearray(antes); i = 0
    while i < len(z):
        t = z[i]; i += 1
        if t < 128: o += z[i:i + t + 1]; i += t + 1
        else:
            n = (t >> 4 & 7) + 3; d = ((t & 15) << 8 | z[i]) + 1; i += 1
            if n == 10: n += z[i]; i += 1
            for _ in range(n): o.append(o[-d])
    return bytes(o)

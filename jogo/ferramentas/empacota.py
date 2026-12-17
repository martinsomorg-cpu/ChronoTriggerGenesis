"""Compacta uma musica XGM2 do jeito que o motor de som le. Substitui a etapa .xgm -> .xgc da ferramenta do SGDK,
que perde o ponto de repeticao quando a entrada ja e .xgm (a musica parava no fim em vez de voltar)."""
TAM_FM = {1: 2, 2: 31, 3: 3, 4: 1, 5: 1, 6: 1, 7: 1, 8: 3, 9: 2, 10: 2, 11: 2, 12: 2, 13: 2}


def comando(d, p, fm):
    """(tamanho, termina um quadro?, repeticao?) do comando em p."""
    b, a, x = d[p], d[p] >> 4, d[p] & 15
    if fm:
        if a == 0: return (2 if x == 15 else 1), True, False
        if a == 14: return 1 + 2 * ((x & 7) + 1), False, False
        if a == 15: return {0: 1, 8: 2, 9: 2, 15: 4}.get(x, 1), x in (0, 15), x == 15
        return TAM_FM[a], a in (8, 11, 13), False
    if a == 0: return {14: 2, 15: 4}.get(x, 1), True, x == 15
    if a < 4: return 2, a == 3 or a == 1 and x & 1 == 1, False
    if a < 8 or a > 11: return 1, x & 8 == 8, False
    return 1, False, False


def blocos(d, fm, p, ate):
    """Corta no fim de um quadro, com 32 bytes ou mais; cada bloco enche de uma vez a memoria do motor (256 bytes)."""
    out, ini = [], p
    while p < ate:
        n, fim, _ = comando(d, p, fm); p += n
        if fim and p - ini >= 32 or p >= ate:
            assert p - ini <= 255, ("quadro grande demais", p - ini)
            out.append((ini, p)); ini = p
    return out


def compacta(d, ini, partes, base):
    """LZ: LLLMMMMM, LLL bytes soltos, distancia. Uma pagina de 256 bytes nunca e cruzada no meio de um pedaco."""
    out = bytearray()
    def solta(lit, m=0, dist=0):
        tam = 1 + len(lit) + (m > 0); a = base + len(out)
        if a >> 8 != a + tam - 1 >> 8:
            cabe = 255 - (a & 255); out.append(cabe << 5 | 1); out.extend(lit[:cabe]); lit = lit[cabe:]
        if m or lit: out.append(len(lit) << 5 | m); out.extend(lit)
        if m: out.append(-dist & 255)
    for a, b in partes:
        p, lit = a, b""
        while p < b:
            m, dist = 0, 0
            for k in range(1, min(255, p - ini) + 1):
                n = 0
                while n < 31 and p + n < b and d[p - k + n] == d[p + n]: n += 1
                if n > m: m, dist = n, k
            if m >= 3: solta(lit, m, dist); lit = b""; p += m
            else:
                if len(lit) == 7: solta(lit); lit = b""
                lit += d[p:p + 1]; p += 1
        if lit: solta(lit)
        out.append(0)
    return out


def descompacta(z, p=0):
    out = bytearray()
    while p < len(z):
        h = z[p]; p += 1; l, m = h >> 5, h & 31
        out += z[p:p + l]; p += l
        if m > 1:
            k = 256 - z[p] if z[p] else 256; p += 1
            for _ in range(m): out.append(out[-k])
    return out


def fluxo(d, fm):
    d, p, r = bytearray(d), 0, None
    while r is None:
        n, _, volta = comando(d, p, fm)
        if volta: r = p
        p += n
    d = d[:p]; alvo = int.from_bytes(d[r + 1:r + 4], "little")
    if alvo == 0xFFFFFF: alvo = 0
    antes = compacta(d, 0, blocos(d, fm, 0, alvo), 0)
    d[r + 1:r + 4] = len(antes).to_bytes(3, "little")
    z = antes + compacta(d, alvo, blocos(d, fm, alvo, p), len(antes))
    assert descompacta(antes) == d[:alvo] and descompacta(z[len(antes):]) == d[alvo:]
    return z + bytes(-len(z) % 256)


def empacota(x):
    u = lambda a: x[a] | x[a + 1] << 8
    assert x[:4] == b"XGM2"; x = x[4:]
    som, fm = 0x100 + u(2) * 256, u(4) * 256
    F, P = fluxo(x[som:som + fm], True), fluxo(x[som + fm:som + fm + u(6) * 256], False)
    cab = bytearray(x[:som]); cab[1] = 8; cab[4:6] = (len(F) // 256).to_bytes(2, "little"); cab[6:8] = (len(P) // 256).to_bytes(2, "little")
    return bytes(cab + F + P)

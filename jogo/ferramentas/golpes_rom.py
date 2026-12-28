"""Roteiros dos golpes do jogo inteiro, lidos da ROM (o interpretador original fica em C1:4C9E, com a tabela de comandos em C1:7A6B).
Tipos: A = ataque de heroi (por heroi: normal, critico e o terceiro da tabela), T = tecnica de heroi, E = ataque basico de inimigo (2 por inimigo),
G = tecnica de inimigo, I = item. Cada golpe: roteiro, desenhos, paletas; os roteiros tem ate 16 trilhas (0 autor, 1 e 2 ajudantes, 3 alvo,
4 todos os alvos, 8 a 15 sprites do efeito) em duas versoes (a segunda e usada no segundo golpe da mesma acao, 7E:A0B3).
Uso: python ferramentas/golpes_rom.py [G 0x4E]   (sem nada: o resumo do jogo inteiro)"""
import collections, sys
from rom import ROM
w = lambda a: ROM[a] | ROM[a + 1] << 8
TAM = {2: 2, 3: 2, 4: 2, 5: 2, 6: 2, 0x10: 3, 0x12: 2, 0x13: 4, 0x14: 2, 0x15: 3, 0x16: 3, 0x18: 2, 0x19: 3, 0x1B: 2, 0x1C: 2, 0x1D: 2, 0x1E: 2, 0x20: 2, 0x22: 3, 0x23: 2, 0x24: 2, 0x25: 2,
       0x26: 3, 0x30: 3, 0x31: 2, 0x32: 2, 0x33: 2, 0x34: 2, 0x37: 2, 0x3A: 3, 0x3B: 2, 0x3C: 2, 0x3D: 2, 0x3E: 2, 0x3F: 2, 0x40: 2, 0x41: 3, 0x42: 2, 0x43: 4, 0x45: 2, 0x46: 2, 0x47: 2, 0x48: 2,
       0x49: 3, 0x5F: 2, 0x60: 2, 0x61: 4, 0x62: 4, 0x63: 4, 0x64: 4, 0x69: 2, 0x6B: 2, 0x6C: 3, 0x72: 2, 0x73: 2, 0x74: 2, 0x75: 2, 0x76: 3, 0x77: 2, 0x78: 2, 0x79: 2, 0x7A: 3, 0x7B: 3, 0x81: 2,
       0x82: 2, 0x83: 2, 0x84: 2, 0x85: 2, 0x98: 3, 0x9A: 3, 0x9C: 3, 0xA4: 3, 0xA8: 2, 0xA9: 2, 0xC0: 5, 0xC1: 4, 0xC2: 5, 0xC3: 4, 0xC4: 3, 0xC5: 2, 0xD2: 2, 0xD7: 3, 0xD8: 4, 0xD9: 2}
SOLTOS = {1, 0x2F, 0x4B, 0x4C, *range(0x56, 0x5D), 0x7E, 0x7F, *range(0x86, 0x98), *range(0x9E, 0xA2), 0xA3, 0xA6, 0xA7, *range(0xAA, 0xC0), *range(0xC6, 0xD0)}   # todos fazem o mesmo que o 01: fim do golpe
# tipo: (tabela dos cabecalhos, bytes de cada, quantos, tabela dos roteiros, banco)
TIPOS = {"A": (None, 0, 21, 0xD5EC6, 0xE0000), "T": (0xD45A6, 7, 128, 0xD5EF0, 0xE0000), "E": (0xD4926, 6, 512, 0xD5FF0, 0xD0000), "G": (0xD5526, 7, 256, 0xD61F0, 0xD0000),
         "I": (0xD5C26, 7, 32, 0xD63F0, 0xE0000)}


def cabecalho(t, n):
    """(roteiro, desenho 1, desenho 2, montagem, paleta, cores do ciclo, efeito de tela) do golpe n do tipo t"""
    tab, k, q, _, _ = TIPOS[t]
    return tuple(ROM[tab + k * n:tab + k * n + k])


def tamanho(p):
    return 1 + (ROM[p + 1] & 15) if ROM[p] == 0x80 else TAM.get(ROM[p], 1)


def trilhas(t, r):
    """[{trilha: endereco}, {trilha: endereco}] do roteiro r (numero na tabela do tipo t); None = vazio"""
    p = w(TIPOS[t][3] + 2 * r); b = TIPOS[t][4]
    if p == 0xFFFF: return None
    p |= b; q = p + 4; L = []
    for m in (ROM[p] << 8 | ROM[p + 1], ROM[p + 2] << 8 | ROM[p + 3]):
        D = {}
        for i in range(16):
            if m << i & 0x8000: D[i] = b | w(q); q += 2
        L.append(D)
    return L


def comandos(a, sub=0):
    """[(endereco, nivel, bytes)] da trilha que comeca em a, com as sub-rotinas (1E) abertas no lugar"""
    L = []
    while len(L) < 900:
        n = tamanho(a); c = ROM[a:a + n]; L.append((a, sub, c))
        if c[0] >= 0xDB or c[0] in SOLTOS or c[0] == 0 or c[0] == 0x1F: break
        if c[0] == 0x1E and sub < 3: L += comandos(0xE0000 | w(0xE0000 + 2 * c[1]), sub + 1)
        a += n
    return L


def usados():
    """todos os golpes que existem: {(tipo, n): roteiro}"""
    U = {}
    for t in "TEGI":
        for n in range(TIPOS[t][2]):
            r = cabecalho(t, n)[0]
            if t == "T" and n == 0 or w(TIPOS[t][3] + 2 * r) == 0xFFFF: continue
            U[t, n] = r
    return U


def sons(t, n):
    """os efeitos sonoros que o golpe n do tipo t toca: 78 a 7B do roteiro (7C e 7D sao o som da arma: sons_das_armas) e DC e E4 do efeito de tela"""
    import efeitos_tela as et
    L = [c for D in trilhas(t, n if t == "A" else cabecalho(t, n)[0]) or [] for a in D.values() for _, _, c in comandos(a)]
    r = {c[1] for c in L if 0x78 <= c[0] <= 0x7B}
    if t != "A": r |= {b[1] for k in ROM[et.FX + 4 * cabecalho(t, n)[-1]:et.FX + 4 * cabecalho(t, n)[-1] + 2] if k < et.N_ROT for _, b in et.roteiro(k) if b[0] in (0xDC, 0xE4)}
    return r


def sons_das_armas(): return set(ROM[0xD6D4C:0xD6D4C + 0x60]) | set(ROM[0xD6DAC:0xD6DAC + 0x60])


def sons_da_luta():
    """todos os efeitos que uma luta pode pedir: cada golpe, tecnica, item e inimigo do jogo (o 255 manda calar)"""
    return {s for t, n in usados() for s in sons(t, n)} | {s for i in range(19) for s in sons("A", i)} | sons_das_armas()


if __name__ == "__main__":
    if len(sys.argv) > 2:
        t, n = sys.argv[1], int(sys.argv[2], 0); r = n if t == "A" else cabecalho(t, n)[0]
        if t != "A": print("cabecalho", cabecalho(t, n))
        for k, D in enumerate(trilhas(t, r)):
            for i, a in D.items(): print("AB"[k], i, "%05X" % a, " ".join("|" * s + c.hex() for _, s, c in comandos(a)))
    else:
        C = collections.Counter(); R = {(t, r) for (t, n), r in usados().items()} | {("A", i) for i in range(19)}; ruins = []
        for t, r in sorted(R):
            O = {c[0] for D in trilhas(t, r) for a in D.values() for _, _, c in comandos(a)}
            if any(o >= 0xDB for o in O): ruins.append((t, r))
            for o in O: C[o] += 1
        print(len(R), "roteiros;", len(C), "comandos diferentes:", " ".join("%02X:%d" % x for x in sorted(C.items())))
        print("roteiros com comando que nao existe:", ruins[:40], len(ruins))
        print("bytes: CE", hex(0x0F48E), "trilhas B:", sum(1 for t, r in R if trilhas(t, r)[1]))

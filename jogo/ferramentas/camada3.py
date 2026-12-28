"""A camada 3 dos efeitos de tela dos golpes (cristal, aneis, fogo...), lida da ROM: CD:0EBD (carga), CD:107D (mapas) e CF:8000 (desenhos).
pagina(e, k) -> 256 x 256 pontos, 0 a 3 = conjunto de cores A, 4 + 1 a 3 = conjunto B.  Uso: python camada3.py efeito... -> out/golpes/camada3_NN.png"""
import sys, functools
import numpy as np
from rom import ROM
w = lambda a: ROM[a] | ROM[a + 1] << 8
SEM_TELA = {0x7B, 0x7C, 0x7D, 0x7E, 0x7F, 0x86}
def registro(e): a = 0x11A233 + 6 * e; return dict(paginas=ROM[a] & 63, conjunto=ROM[a + 1] | (ROM[a] >> 6 & 1) << 8, mapa=w(a + 2), linhas=ROM[a + 5], x=ROM[a + 4])
@functools.lru_cache(None)
def desenhos(conj):
    """256 desenhos de 8 x 8: quatro grupos de 64 (conj, +2, +4, +6), a lista em CF:8000 e os pontos em CF:0000"""
    T = np.zeros((256, 8, 8), np.uint8)
    for g in range(4):
        for i in range(64):
            v = w(0xF8000 + 128 // 2 * (conj + 2 * g) + 2 * i); a = 0xF0000 + 8 * (v & 0x1FFF); b = np.frombuffer(bytes(ROM[a:a + 16]), np.uint8).reshape(8, 2)
            t = np.unpackbits(b[:, 0:1], axis=1) + 2 * np.unpackbits(b[:, 1:2], axis=1)
            if v & 0x4000: t = t[:, ::-1]
            if v & 0x8000: t = t[::-1]
            T[64 * g + i] = t
    for k in (0xEE, 0xEF, 0xFE, 0xFF): T[k] = 0
    return T
def paginas(e):
    r = registro(e); T = desenhos(r["conjunto"]); R = []; conta = 0
    for n in range(r["paginas"]):
        a = 0x110000 | w(0x11A575 + 2 * (r["mapa"] + n)); passo = ROM[a]; bits = ROM[a + 1:a + 33]; p = a + 1 + 2 * r["linhas"]; P = np.zeros((256, 256), np.uint8)
        for c in range(16 * r["linhas"]):
            if not bits[c >> 3] << (c & 7) & 0x80: continue
            v = ROM[p]
            if passo & 0x80:
                conta += 1; p += 1
                if conta & 31 == 0: p -= 32
            else: p += passo
            t = (v & 7) * 2 + (v & 0x38) * 4; f = ROM[0xFE200 + r["conjunto"] + (t >> 4)] >> (t >> 1 & 7) & 1
            q = np.vstack([np.hstack([T[t], T[t + 1]]), np.hstack([T[t + 16], T[t + 17]])])
            if v & 0x40: q = q[:, ::-1]
            if v & 0x80: q = q[::-1]
            y, x = c >> 4, c & 15; P[16 * y:16 * y + 16, 16 * x:16 * x + 16] = np.where(q, q + 4 * f, 0)
        R.append(P)
    return R
def cores(e): return [[w(0x116000 + 8 * k + 2 * i) if k != 255 else 0 for i in range(4)] for k in ROM[0x116240 + 4 * e + 2:0x116240 + 4 * e + 4]]
def dados(poe, c, h, BANCO):
    """Para src/camada3.c: os desenhos distintos (2 bits), a lista de cada efeito os blocos de 2 x 2 e que bloco vai em cada lugar de cada pagina. Pagina que enche a tela (mais de 700 celulas) fica de fora: e tinta ou forma, nao desenho"""
    glob, bits, regs, de, lista, pags, cels, guard, blocos, feitas = {}, [], [], [], [], [], [], {}, [], {}
    vira = lambda t: [(t, 0), (t[:, ::-1], 0x800), (t[::-1], 0x1000), (t[::-1, ::-1], 0x1800)]
    for e in range(0x8B):
        ch = bytes(ROM[0x11A233 + 6 * e:0x11A233 + 6 * e + 6])
        if e in SEM_TELA: de.append(255); continue
        if ch in guard: de.append(guard[ch]); continue
        loc, minha, pp, blo = {}, [], [], {(0, 0, 0, 0): 0}
        for P in paginas(e):
            T = P.reshape(32, 8, 32, 8).swapaxes(1, 2); on = T.any((2, 3)); ys, xs = np.nonzero(on)
            if not len(ys) or len(ys) > 700: pp.append((0, 0, 0, 1 if len(ys) else 0, 0)); continue
            x0, x1, y0, y1 = xs.min() >> 1, (xs.max() >> 1) + 1, ys.min() >> 1, (ys.max() >> 1) + 1
            def um(t):
                if not t.any(): return 0
                b = int(t.max() > 3); v = min(((u & 3).tobytes(), f) for u, f in vira(t)); k = (v[0], b)
                if k not in loc:
                    if v[0] not in glob:
                        glob[v[0]] = len(glob); m = np.frombuffer(v[0], np.uint8).reshape(8, 8); bits.extend(int(z) for r in m for z in (np.packbits(r & 1)[0], np.packbits(r >> 1)[0]))
                    loc[k] = len(minha); minha.append(glob[v[0]] | b << 15)
                return loc[k] + 1 | v[1] | b << 13
            q = []
            for y in range(y0, y1):
                for x in range(x0, x1): q.append(blo.setdefault(tuple(um(T[2 * y + a, 2 * x + b]) for a in (0, 1) for b in (0, 1)), len(blo)))
            q = bytes(q); onde = feitas.setdefault(q, len(cels))
            if onde == len(cels): cels += list(q)
            chapa = (P[16 * y0:16 * y1, 16 * x0:16 * x1] > 0).mean() > .97 and y1 - y0 >= 8      # um quadrado todo pintado: com janela, o que se ve e a forma da janela
            pp.append((int(x0) + 128 * int(chapa), int(y0), int(x1 - x0), int(y1 - y0), onde))
        if not minha: guard[ch] = 255; de.append(255); continue
        guard[ch] = len(regs); de.append(len(regs)); assert len(blo) < 256; regs.append((len(lista), len(minha), len(pp), len(pags), len(blocos) // 4)); blocos += [w_ for b_ in blo for w_ in b_]; lista += minha; pags += pp
    from efeitos_tela import roteiro, FX
    media, m_ini = [], []                              # a cor media dessa pagina, de 0 a 14 por canal
    usa, cheia = [], []                     # por efeito: tem forma de luz no roteiro? ; a pagina que enche a tela: cor que mais aparece (conjunto e indice, bits 5 a 7) e quanto da tela ela cobre (0 a 31)
    for e in range(0x8B):
        ops = set()
        for k in ROM[FX + 4 * e:FX + 4 * e + 2]:
            if k != 255: ops |= {b[0] for _, b in roteiro(k)}
        usa.append(int(bool(ops & {0x8B, 0xA1, 0xAE, 0xBA, 0xBB, 0xBE, 0xAC, 0xD9, 0xDA, 0xF4, 0xB8})))
        q = [P for P in paginas(e) if P.reshape(32, 8, 32, 8).any((1, 3)).sum() > 700] if e not in SEM_TELA else []
        m_ini.append(len(media))
        if not q: cheia.append(0); media.append(0); continue
        n = np.bincount(np.concatenate([P.ravel() for P in q]), minlength=8); cs = [x for y in cores(e) for x in y]; peso = [0 if not k & 3 else n[k] * (sum(cs[k] >> z & 31 for z in (0, 5, 10)) + 1) for k in range(8)]
        n8 = [n[k] if k & 3 else 0 for k in range(8)]; claros = [k for k in range(8) if n8[k] >= .15 * sum(n8)] or [3]; claro = max(claros, key=lambda k: (sum(cs[k] >> z & 31 for z in (0, 5, 10)), n8[k]))       # a mais clara das que pesam
        for P in paginas(e):
            m = np.bincount(P.ravel(), minlength=8); media.append(0 if m[0] + m[4] > m.sum() * .1 else sum(min(14, round(sum(int(m[k]) * (cs[k] >> 5 * z & 31) for k in range(8)) / int(m.sum()) * 14 / 31)) << 4 * z for z in range(3)))
        cheia.append(claro << 5 | min(31, int(32 * (n[1:4].sum() + n[5:8].sum()) / n.sum())))
    ef = 0x6A; m = np.packbits(paginas(ef)[0][:16, :16] > 0, axis=1); poe("u8", "gd_fx_padrao", [ef] + [int(m[8 * (k >> 1) + y, k & 1]) for k in range(4) for y in range(8)], 1)      # o anel de coracoes: a pagina de tras e um desenho que se repete a cada 16 pontos, e so aparece dentro da forma
    poe("u8", "gd_fx_forma", [1 if e in (0, 2, 18, 72, 118) else x for e, x in enumerate(usa)], 1); poe("u8", "gd_fx_cheia", cheia, 1); m_ini.append(len(media)); poe("u16", "gd_fx_media_ini", m_ini, 2); poe("u16", "gd_fx_media", media, 2)
    lista = [v | (0x4000 if sum(bin(bits[(v & 0x3FFF) * 16 + i] | bits[(v & 0x3FFF) * 16 + i + 1]).count("1") for i in range(0, 16, 2)) < 32 else 0) for v in lista]       # bit 14: menos da metade do desenho coberta
    poe("u8", "gd_c3_de", de, 1); poe("u8", "gd_c3_bits", bits, 1, 11); poe("u16", "gd_c3_lista", lista, 2, 11); poe("u8", "gd_c3_cel", cels, 1, 11); poe("u16", "gd_c3_bloco", blocos, 2, 11)      # banco 11 = o das regras (BANCO_REGRAS): camada3.c abre com banco5(1)
    h.append("typedef struct { u16 lista; u8 n, n_pag; u16 pag, bloco; } GC3; typedef struct { u8 x, y, w, h; u32 cel; } GC3Pag;      // w = 0: pagina vazia (h = 0) ou que enche a tela (h = 1)")
    for tipo, nome, v in (("GC3", "gd_c3_reg", regs), ("GC3Pag", "gd_c3_pag", pags)):
        c.append(f"const {tipo} {nome}[{len(v)}] BANCO({BANCO if tipo == "GC3" else 11}) = {{" + ",".join("{" + ",".join(map(str, p)) + "}" for p in v) + "};"); h.append(f"extern const {tipo} {nome}[{len(v)}];")
    print("camada 3: efeitos", len(regs), "desenhos", len(glob), "celulas", len(cels), "KB", (len(bits) + 2 * len(lista) + len(cels) + 2 * len(blocos) + 8 * len(regs) + 8 * len(pags)) // 1024)
if __name__ == "__main__":
    from PIL import Image
    for s in sys.argv[1:]:
        e = int(s, 16); P = paginas(e); A, B = cores(e); rgb = np.array([[(c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8] for c in A + B], np.uint8); rgb[0] = 0
        n = len(P); col = min(n, 6); lin = -(-n // col); I = np.zeros((lin * 258, col * 258, 3), np.uint8) + 60
        for k, p in enumerate(P): y, x = k // col * 258, k % col * 258; I[y:y + 256, x:x + 256] = rgb[p]
        Image.fromarray(I).resize((I.shape[1] // 2, I.shape[0] // 2)).save(f"out/golpes/camada3_{e:02X}.png"); C = {t.tobytes() for p in P for t in p.reshape(32, 8, 32, 8).swapaxes(1, 2).reshape(-1, 8, 8)}
        print(f"{e:02X}", registro(e), "cores", [[f"{c:04X}" for c in x] for x in (A, B)], "blocos 8x8 distintos", len(C), "cheios por pagina", [int((p.reshape(32, 8, 32, 8).any((1, 3))).sum()) for p in P])

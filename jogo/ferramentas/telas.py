"""As duas telas de escolha do comeco (Battle Mode e nome do Hero1): fotografa as camadas no SNES, converte e gera src/telas_dados.c/.h.
Fundo e caixas = plano; letras, mao e setas = sprites (assim as caixas ficam quase todas no modo sombra, que tem mais tons).
Uso: python ferramentas/telas.py"""
import numpy as np
from PIL import Image
from cores import CLARO, LAB_MD, SOMBRA, escolhe, lab, palavra
from original import RAIZ, Original
from ppu import Quadro
from rom import ROM

ORD = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!?/“”:&()'.,=-+%♫ ♥…∞#"       # a mesma de converter.py
GRADE = ["ABCDEFGHIJ", "KLMNOPQRST", "UVWXYZ!?/#", "abcdefghij", "klmnopqrst", "uvwxyz=-+%", "0123456789", "“”:&()'., "]
def _texto_rom(a):
    from rom import _letra
    t = ""
    while ROM[a]:
        t += "\n" if ROM[a] == 5 else _letra(ROM[a]); a += 1
    return tuple(t.split("\n"))
TEXTOS = [_texto_rom(0x3FCF73), _texto_rom(0x3FCFA1)]     # lidos da ROM do usuario
BG1, BG2, BG3 = 0x1E, 0x1D, 0x1B       # o que tirar para sobrar so aquela camada


def fotografa():
    """Estados do original: Battle Mode com cada texto, nome com o aviso e nome sem o aviso."""
    o = Original()
    o.roda(1380)
    o.roda(3, "START")
    o.roda(250)
    r = [o.estado()]
    o.roda(3, "DOWN")
    o.roda(60)
    r.append(o.estado())
    o.roda(3, "A")
    o.roda(150)
    r.append(o.estado())
    o.roda(3, "A")
    o.roda(60)
    return r + [o.estado()]


def camadas(Q, tira):
    """Imagem de 5 bits sem as camadas pedidas."""
    r, li = Q.reg, Q.linha.get(0x2C)
    Q.reg = bytearray(r)
    Q.reg[0x2C] &= ~tira & 255
    if li:
        Q.linha[0x2C] = [[v & ~tira & 255 for v in w] for w in li]
    im = np.array(Q.imagem(15)).astype(int)
    if li:
        Q.linha[0x2C] = li
    Q.reg = r
    return im


def erro_caixa(c, tons):                            # a luz manda; a cor nao pode puxar para verde nem roxo
    e = c[:, None] / 31 - tons
    luz = e @ np.array([.3, .59, .11])
    return luz ** 2 * 6 + ((e - luz[..., None]) ** 2).sum(-1) * 5


class Banco:
    def __init__(self):
        self.t, self.l = {bytes(64): (0, 0)}, [np.zeros((8, 8), np.uint8)]

    def poe(self, x):
        x = x.astype(np.uint8)
        if x.tobytes() not in self.t:
            for e, z in enumerate((x, x[:, ::-1], x[::-1], x[::-1, ::-1])):
                self.t.setdefault(z.tobytes(), (len(self.l), e))
            self.l.append(x)
        return self.t[x.tobytes()]


# retratos das outras telas de nome: heroi -> ponto de partida guardado com a tela aberta (referencia/gabarito)
RETRATOS = {1: "nome_hero2", 2: "nome_hero3", 4: "nome_hero5"}    # Hero5: tela aberta na 129 (bt129c_fim + 450 quadros)

celula = lambda im, l, c: im[l * 8:l * 8 + 8, c * 8:c * 8 + 8].reshape(-1, 3)


def paleta(x, n=15):
    u, ct = np.unique(x.reshape(-1, 3), axis=0, return_counts=True)
    k = u.any(1)
    return escolhe(ct[k] ** .7, ((lab(u[k] / 31)[:, None] - LAB_MD) ** 2).sum(-1), n)


def paletas_caixa(ims, livre, forca=None):
    """Duas paletas: a das celulas em cor normal e a das celulas na sombra. forca: por imagem, as celulas que tem de ficar em cor normal (menu_jogo, parte 9)."""
    cel = [celula(im, l, c) for im, k in zip(ims, livre) for l in range(28) for c in range(32) if not k(l, c) and celula(im, l, c).any()]
    fz = np.array([(l, c) in f for im, k, f in zip(ims, livre, forca or [()] * len(ims)) for l in range(28) for c in range(32) if not k(l, c) and celula(im, l, c).any()], bool)
    u, i = np.unique(np.concatenate(cel), axis=0, return_inverse=True)
    H = np.stack([np.bincount(x, minlength=len(u)) for x in i.reshape(-1, 64)]).astype(float)
    Ds = [erro_caixa(u, t) for t in (CLARO, SOMBRA)]
    sh = (H @ Ds[1].min(1) < H @ Ds[0].min(1)).astype(int) & ~fz
    for _ in range(30):
        P = [escolhe(H[sh == k].sum(0), Ds[k], 15) for k in (0, 1)]
        novo = (H @ Ds[1][:, P[1]].min(1) < H @ Ds[0][:, P[0]].min(1)).astype(int) & ~fz
        if (novo == sh).all():
            break
        sh = novo
    print("caixas: %d%% na sombra, cores %d + %d" % (100 * sh.mean(), len(P[0]), len(P[1])))
    return P


def converte(im, outra, B, p_outra, pal, n_luz, luz, sombra):
    """outra(l, c): celula da arte colorida, que usa a paleta p_outra (cores pal). As demais: caixa, na paleta n_luz ou na 3 (sombra)."""
    mapa, ver = np.zeros((28, 32), int), np.zeros((224, 256, 3))
    for l in range(28):
        for c in range(32):
            x = celula(im, l, c)
            if not x.any():
                continue
            s = 0
            if outra(l, c):
                D, q, cor = ((lab(x / 31)[:, None] - LAB_MD[pal]) ** 2).sum(-1), p_outra, CLARO[pal]
            else:
                a, b = erro_caixa(x, CLARO)[:, luz], erro_caixa(x, SOMBRA)[:, sombra]
                s = int(b.min(1).sum() < a.min(1).sum())
                D, q, cor = (b, 3, SOMBRA[sombra]) if s else (a, n_luz, CLARO[luz])
            i = D.argmin(1)
            v = x.any(1)
            ver[l * 8:l * 8 + 8, c * 8:c * 8 + 8] = (cor[i] * v[:, None]).reshape(8, 8, 3)
            n, e = B.poe(np.where(v, 1 + i, 0).reshape(8, 8))
            mapa[l, c] = (1 - s) << 15 | q << 13 | (e >> 1) << 12 | (e & 1) << 11 | n
    return mapa, ver


if __name__ == "__main__":
    bm, bm2, aviso, nome = [Quadro(e) for e in fotografa()]
    # ---------------------------------------------------------------- fundos
    arte = [camadas(q, BG1) for q in (bm, aviso, nome)]
    cx = [camadas(q, BG2) for q in (bm, aviso, nome)]
    e_logo, e_rosto = lambda l, c: l < 15, lambda l, c: 2 <= l < 8 and 11 <= c < 17
    I = [np.where((np.arange(224) < 120)[:, None, None], arte[0], cx[0]), cx[1].copy(), cx[2].copy()]
    for k in (1, 2):
        I[k][16:64, 88:136] = arte[2][16:64, 88:136]
    B = Banco()
    logo, rosto = paleta(I[0][:120]), paleta(I[2][16:64, 88:136])
    luz, sombra = paletas_caixa(I, (e_logo, e_rosto, e_rosto))
    M = [converte(I[0], e_logo, B, 1, logo, 2, luz, sombra)] + [converte(x, e_rosto, B, 2, rosto, 1, luz, sombra) for x in I[1:]]
    # ---------------------------------------------------------------- sprites: mao, setas, letras e textos
    objs = [(x, y, nome.rgb[px] * (px > 0)[..., None], px > 0) for _, x, y, w, h, px, pr in nome.objetos()]
    mao = next(o for o in objs if o[1] > 60)
    setas = sorted([o for o in objs if o[1] <= 60], key=lambda o: o[1])
    letras, cheio = arte[2], (camadas(nome, 0x14) != camadas(nome, 0x15)).any(-1)
    y0 = 80 + min(y % 16 for y in range(80, 208) if cheio[y, 40:].any())
    x0 = np.nonzero(cheio[80:208, 40:].any(0))[0][0] + 40
    alt = max((y - y0) % 16 for y in range(y0, 216) if cheio[y, 40:].any())
    print("grade em", x0, y0, "altura", alt + 1, "nome em", *[np.nonzero(cheio[8:72, 140:].any(k))[0][0] + d for k, d in ((0, 140), (1, 8))], "setas", [o[:2] for o in setas], "mao", mao[:2])
    grade = [(letras[y0 + 16 * l:y0 + 16 * l + 8, x0:x0 + 160], cheio[y0 + 16 * l:y0 + 16 * l + 8, x0:x0 + 160]) for l in range(8)]
    textos = []
    for q in (bm, bm2, aviso):
        t, m = camadas(q, BG3), (camadas(q, 0x10) != camadas(q, 0x14)).any(-1)
        y, x = [np.nonzero(m.any(k))[0] for k in (1, 0)]
        print("texto: linhas", y[0], y[-1], "colunas", x[0], x[-1])
        ty = y[0]
        textos += [(t[ty + 16 * k:ty + 16 * k + 16, x[0]:x[0] + 192], m[ty + 16 * k:ty + 16 * k + 16, x[0]:x[0] + 192]) for k in (0, 1)]
    pecas = [(o[2], o[3]) for o in [mao] + setas] + grade + textos
    c = np.concatenate([a[m] for a, m in pecas])
    dedo = escolhe(*(lambda u, n: (n ** .5, ((lab(u / 31)[:, None] - LAB_MD) ** 2).sum(-1)))(*np.unique(c, axis=0, return_counts=True)), 15)

    def tiles(a, m):                                # coluna por coluna, como os sprites; pecas de 32 pontos de largura no maximo
        i = np.where(m, 1 + ((lab(a / 31)[..., None, :] - LAB_MD[dedo]) ** 2).sum(-1).argmin(-1), 0)
        i = np.pad(i, ((0, -i.shape[0] % 8), (0, -i.shape[1] % 8)))
        return i.reshape(i.shape[0] // 8, 8, i.shape[1] // 8, 8).transpose(2, 0, 1, 3).reshape(-1, 8, 8)

    W, H = [], []

    def poe(tipo, nome_v, v, hexa=True):
        W.append("const %s %s[%d]={%s};" % (tipo, nome_v, len(v), ",".join(("0x%X" if hexa else "%d") % z for z in v)))
        H.append("extern const %s %s[%d];" % (tipo, nome_v, len(v)))

    poe("u32", "telas_tiles", [int("".join("%X" % v for v in r), 16) for r in np.stack(B.l[1:]).reshape(-1, 8)])
    soltos = np.concatenate([tiles(*p) for p in pecas[:11]])
    poe("u32", "telas_soltos", [int("".join("%X" % v for v in r), 16) for r in soltos.reshape(-1, 8)])
    poe("u32", "telas_textos", [int("".join("%X" % v for v in r), 16) for r in np.concatenate([tiles(*p) for p in textos]).reshape(-1, 8)])
    for nome_m, (m, _) in zip(("telas_bm", "telas_aviso", "telas_nome"), M):
        poe("u16", nome_m, m.ravel())
    cor = lambda p: ([0] + [palavra(i) for i in p] + [0] * 15)[:16]
    poe("u16", "telas_pal_bm", cor(dedo) + cor(logo) + cor(luz) + cor(sombra))
    poe("u16", "telas_pal_nome", cor(dedo) + cor(luz) + cor(rosto) + cor(sombra))
    poe("u8", "telas_grade", [ORD.index(x) for x in "".join(GRADE)], False)
    larg = lambda x: ROM[0x260E6 + ORD.index(x)] or 4
    for k, (u, v) in enumerate(TEXTOS):
        poe("u8", "telas_passos%d" % k, [larg(x) for x in u] + [0xFC] + [larg(x) for x in v] + [0xFF], False)
    rostos = ["{NULL,NULL}"] * 7
    for k, e in RETRATOS.items():
        im = camadas(Quadro((RAIZ.parent / f"referencia/gabarito/{e}.sta").read_bytes()), BG1)[16:64, 88:136]
        pr = paleta(im)
        i = np.where(im.any(-1), 1 + ((lab(im / 31)[..., None, :] - LAB_MD[pr]) ** 2).sum(-1).argmin(-1), 0)
        poe("u32", "telas_rosto%d" % k, [int("".join("%X" % v for v in r), 16) for r in i.reshape(6, 8, 6, 8).transpose(0, 2, 1, 3).reshape(-1, 8)])
        poe("u16", "telas_pal_rosto%d" % k, cor(pr))
        rostos[k] = "{telas_rosto%d,telas_pal_rosto%d}" % (k, k)
    W.append("const Rosto telas_rostos[7]={%s};" % ",".join(rostos))
    H[:0] = ["typedef struct {const u32 *tiles; const u16 *pal;} Rosto;"]
    H.append("extern const Rosto telas_rostos[7];")
    topo = "// gerado por ferramentas/telas.py\n"
    (RAIZ / "src/telas_dados.c").write_text(topo + "#include <genesis.h>\n#include \"telas_dados.h\"\n" + "\n".join(W) + "\n")
    (RAIZ / "src/telas_dados.h").write_text(topo + "\n".join(H) + "\n")
    print("tiles", len(B.l) - 1, "soltos", len(soltos), "larguras", [(sum(map(larg, u)), sum(map(larg, v))) for u, v in TEXTOS])
    V = Image.new("RGB", (768, 448))
    for i, (im, (_, v)) in enumerate(zip(I, M)):
        V.paste(Image.fromarray((im * 255 // 31).astype(np.uint8)), (i * 256, 0))
        V.paste(Image.fromarray((v * 255).astype(np.uint8)), (i * 256, 224))
    V.save(RAIZ / "out/telas.png")

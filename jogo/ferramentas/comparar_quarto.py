"""Joga a cena do quarto na nossa ROM e na original com os mesmos botoes e compara quadro a quadro.
Uso: python ferramentas/comparar_quarto.py <imagem.png>"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from testar import *
from original import Original

REF = RAIZ.parent / "referencia/gabarito"
aperta = lambda q: ["A"] if q % 60 < 3 else []
INICIO, FIM = 401, 1770
TRAVA = {*range(670, 677), *range(686, 689)}
# quadro do original em que a tela comeca a acender
VER = [420, 466, 480, 535, 640, 690, 775, 1015, 1300, 1480, 1540, 1620, 1720, 1765]

o = Original(); o.roda(5); o.restaura((REF / "quarto.sta").read_bytes())
for q in range(INICIO): o.roda(1, *aperta(q))
ate_o_quarto()
A, T = simb["obj"], var("tam_obj")
pos = lambda i: (s16(A + i * T), s16(A + i * T + 2))
dif, fotos, caixas = {}, [], []
NOSSO = DELES = {"hero1": 1, "mae": 8, "gato": 9}
for q in range(INICIO, FIM):
    o.roda(1, *aperta(q))
    if q in TRAVA: continue                     # o SNES para o jogo inteiro enquanto troca os desenhos da cortina
    roda(1, *aperta(q))
    for n in NOSSO:
        p, r = pos(NOSSO[n]), (o.u16(0x1800 + 2 * DELES[n]), o.u16(0x1880 + 2 * DELES[n]))
        if r[0] < 512 * 16 and u8(A + NOSSO[n] * T + 7):
            d = max(abs(p[0] - r[0]), abs(p[1] - r[1])) / 16
            if d > dif.get(n, (0,))[0]: dif[n] = (d, q, (p[0] / 16, p[1] / 16), (r[0] / 16, r[1] / 16))
    u = np.array(foto().convert("RGB"))[171, :4].max() > 40
    v = np.array(o.foto().convert("RGB"))[171, :4].max() > 40
    if not caixas or caixas[-1][1:] != (v, u): caixas.append((q, v, u))
    if q in VER: fotos.append((q, o.foto().convert("RGB"), foto().convert("RGB")))
print("caixa na tela (quadro, SNES, Mega Drive):", [(q, int(a), int(b)) for q, a, b in caixas])
print("maior diferenca de posicao (pixels):", dif)
for q, a, b in fotos:
    x, y = np.array(a).astype(int), np.array(b.crop((0, 0, 256, 224))).astype(int)
    if x[171, :4].max() > 40 and x[131, 128].min() > 100:                     # caixa aberta: a borda de cima tem de cair na mesma linha
        for l in (131, 132, 133): assert np.abs(x[l, 128] - y[l, 128]).max() < 40, ("borda da caixa fora do lugar", q, l, y[l, 128])
        assert y[130, :40].max() == 0, ("sujeira acima da caixa", q)
    print(q, "tela", b.size, "diferenca media de cor %.1f de 255" % np.abs(x - y).mean(), "pixels muito diferentes %.2f%%" % (100 * (np.abs(x - y).max(-1) > 60).mean()))
L = 4
W = Image.new("RGB", (512 * L, 224 * ((len(fotos) + L - 1) // L)))
for k, (q, a, b) in enumerate(fotos):
    ImageDraw.Draw(a).text((3, 212), "SNES %d" % q, fill=(255, 255, 0)); ImageDraw.Draw(b).text((3, 212), "Mega Drive", fill=(255, 255, 0))
    W.paste(a, (k % L * 512, k // L * 224)); W.paste(b, (k % L * 512 + 256, k // L * 224))
W.save(sys.argv[1])
# cama na tela contra a folha do conversor (sem personagem na frente): pega cor que muda quando o cenario vira sprite
folha = np.array(Image.open(RAIZ / "out/cores_quarto.png").convert("RGB")).astype(int)[232:]
for q, b in ((420, 0), (640, 0), (1015, 256)):
    y = np.array(next(f[2] for f in fotos if f[0] == q).convert("RGB")).astype(int)[88:94, 152:184]
    assert np.abs(y - folha[89:95, 152 + b:184 + b]).max() <= 4, ("cabeceira da cama com cor errada", q)

"""Joga a abertura (titulo e demonstracao sem apertar nada; telas de escolha, voo, falas no escuro e quarto com os mesmos botoes) na nossa ROM e compara
com as telas do SNES guardadas em referencia/gabarito/abertura (grava as que faltarem).
Uso: python ferramentas/comparar_abertura.py <imagem.png>   -> folha com SNES e Mega Drive lado a lado; na tela, a diferenca media de cor de cada ponto"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from testar import *
from original import Original

PASTA = RAIZ.parent / "referencia/gabarito/abertura"; PASTA.mkdir(exist_ok=True)
DEMO = [300, 700, 1240, 1620, 1980, 2400, 2600, 2900, 3200, 3500, 3800, 4100, 4300, 4600, 4900, 5200, 5400, 5700, 6000, 6300, 6600, 6900, 7200,
        7500, 7700, 7900, 8200, 8500, 8700, 9100, 9300, 9500, 9700, 9900, 10100, 10300, 10500, 10700, 10900]
VOO = [200, 400, 700, 1000, 1300, 1500, 2050]
fotos = []


def snes(nome, o):
    f = PASTA / (nome + ".png")
    if not f.exists(): o.foto().convert("RGB").save(f)
    return Image.open(f).convert("RGB")


def poe(nome, o): fotos.append((nome, snes(nome, o), foto().convert("RGB").crop((0, 0, 256, 224))))


o = Original()
for q in range(1, DEMO[-1] + 1):
    o.roda(1)
    while var("fita_quadro") < q: roda(1)
    if q in DEMO: poe("demo_%05d" % q, o)
core.retro_reset(); o.core.retro_reset()
for q in range(600): o.roda(1)
while var("fita_quadro") > 590: roda(1)
while var("fita_quadro") < 600: roda(1)
for b, n, nome in (("START", 300, "escolha_luta"), ("DOWN", 60, "escolha_luta_2"), ("A", 90, "nome_aviso"), ("A", 30, "nome"), ("DOWN", 12, "nome_2"), ("A", 12, "nome_3")):
    for e in (roda, o.roda): e(2, b); e(n)
    poe(nome, o)
o.restaura((PASTA.parent / "fim_nome.sta").read_bytes()); roda(2, "START")       # daqui em diante, o nome e o nosso: so o voo e o quarto
while var("fita_quadro") > 94: roda(1)
while var("fita_quadro") < 94: roda(1)
o.roda(94); q = 94
for v in VOO:
    while q < v: o.roda(1); roda(1); q += 1
    poe("voo_%04d" % v, o)
ruim = []
for nome, a, b in fotos:
    x, y = (np.array(i).astype(float) for i in (a, b)); d = abs(x - y).mean()
    # borrado: o que se ve de longe, sem contar o quadriculado das nuvens e do cristal
    X, Y = (np.array(i.resize((32, 28), Image.BOX)).astype(float) for i in (a, b)); e = abs(X - Y).max(-1)
    print("%-16s diferenca media %.1f   maior diferenca num bloco de 8x8 %d" % (nome, d, e.max())); ruim += [nome] if d > 20 else []
L = 5
W = Image.new("RGB", (512 * L, 224 * ((len(fotos) + L - 1) // L)))
for k, (nome, a, b) in enumerate(fotos):
    ImageDraw.Draw(a).text((3, 212), "SNES " + nome, fill=(255, 255, 0)); ImageDraw.Draw(b).text((3, 212), "Mega Drive", fill=(255, 255, 0))
    W.paste(a, (k % L * 512, k // L * 224)); W.paste(b, (k % L * 512 + 256, k // L * 224))
W.save(sys.argv[1]); print("PASSOU" if not ruim else "OLHAR: %s" % ruim)

"""Toca a fita no emulador de teste e compara a memoria de video com a que o conversor preparou, a cada PASSO quadros.
Uso: python ferramentas/conferir_fita.py demo|voo [passo] [ultimo quadro]"""
import contextlib, io, pickle, sys
import numpy as np
import fita
from cenas_fita import DEMO, PASTA, VOO

qual, passo, ultimo = sys.argv[1], int((sys.argv[2:] or [15])[0]), int((sys.argv[3:] or [99999])[0])
F, antes = fita.Fita(), 2
F.espera = []
cenas = sorted(dict(demo=DEMO, voo=VOO)[qual], key=lambda c: c[1])
ultimo = min(ultimo, cenas[-1][2] - 4)
F.guarda = {q + k: None for q in range(cenas[0][1] + 5, ultimo, passo) for k in (0, 1)}
with contextlib.redirect_stdout(io.StringIO()):
    for c in cenas:
        F.excesso = 0
        antes = F.cena(pickle.load(open(PASTA / (c[0] + ".md"), "rb")), c[1], antes) + 1
    F.confere()
import testar as T

if qual == "voo":                                   # passa pelo titulo e pelas duas telas de escolha
    while T.var("fita_quadro") < 600:
        T.roda(1)
    for bot, n in (("START", 200), ("A", 60), ("A", 10), ("START", 3)):
        T.roda(2, bot); T.roda(n)
    while T.var("fita_quadro") > 94:
        T.roda(1)

C, n = T.C, T.core.retro_serialize_size()
b, onde, total = C.create_string_buffer(n), None, 0
troca = lambda x: np.frombuffer(x, np.uint8).reshape(-1, 2)[:, ::-1].tobytes()
for q in sorted(F.guarda)[::2]:
    while T.var("fita_quadro") < q + 1:
        T.roda(1)
    T.core.retro_serialize(b, n)
    e, certo = b.raw, []
    for v, mapas in (F.guarda[q], F.guarda[q + 1] or F.guarda[q]):
        w = bytearray((v.reshape(-1, 64)[:, ::2] << 4 | v.reshape(-1, 64)[:, 1::2]).astype(np.uint8).tobytes())
        for a, m in mapas.items():
            w[a:a + 4096] = m.astype(">u2").tobytes()
        certo.append(np.frombuffer(bytes(w), ">u2"))
    if onde is None:
        for k in range(1, 1200):
            s = troca(certo[0][k * 16:k * 16 + 16].tobytes())
            if len(set(s)) > 12 and e.count(s) == 1:
                onde = e.find(s) - k * 32
                break
    if onde is None:
        continue
    g = np.frombuffer(troca(e[onde:onde + 65536]), ">u2")
    ruim = (g != certo[0]) & (g != certo[1])
    ruim[0xA000 // 2:0xC000 // 2] = ruim[0xD000 // 2:0xE000 // 2] = ruim[0xF000 // 2:] = False        # mapa vazio, quadro de batalha, rolagem e personagens
    if qual == "voo":                               # o que a fita ainda nao usou guarda restos das telas de antes
        ruim[:0xA000 // 2] &= np.repeat(certo[0][:0xA000 // 2].reshape(-1, 16).any(1), 16)
    k = np.nonzero(ruim)[0]
    if len(k):
        total += 1
        print(q, len(k), "palavras:", [hex(2 * x) for x in k[:6]])
print("quadros com diferenca:", total, "de", len(F.guarda) // 2, "atrasos", T.var("fita_atrasos"), "estouros", T.var("fita_estouros"))

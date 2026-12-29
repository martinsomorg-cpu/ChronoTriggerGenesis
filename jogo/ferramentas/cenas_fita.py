"""As cenas sem jogador da abertura: que quadros do original, que camadas em cada plano. alto: o original mostra as 224 linhas (nas outras a imagem acaba na 211).
Grava o que tomada.py ve em out/fita/ (demora; so refaz o que falta).
Uso: python ferramentas/cenas_fita.py [cena ...]"""
import hashlib, pickle, sys
from multiprocessing import Pool
from pathlib import Path
from original import RAIZ, Original
from ppu import Quadro
from tomada import Tomada
import fontes

PASTA = RAIZ / "out/fita"
DEMO = [("titulo", 140, 2166, [], [], dict(fonte="titulo", junta=True, alto=1)),
        ("nomes1", 2790, 2910, [0], [], dict(junta=True)), ("nomes2", 4500, 4618, [0], [], dict(junta=True)), ("nomes3", 5530, 5646, [0], [], dict(junta=True)),
        ("nomes4", 7512, 7630, [0], [], dict(junta=True)), ("nomes5", 8778, 8894, [0], [], dict(junta=True)),
        ("zeal", 2277, 2506, [1], [0], dict(alto=1)), ("blackbird", 2528, 2780, [0], [1], {}), ("tanque", 2942, 3270, [0], [1], {}),
        ("julgamento", 3310, 3573, [0], [1], dict(sub=2)), ("flea", 3622, 4478, [0], [1], dict(hud=(3955, 4344, 8), raio=True)), ("caca", 4650, 4925, [0], [1], {}),
        ("fabrica", 4949, 5097, [0], [1], {}), ("fogo", 5138, 5483, [0], [1], dict(alto=1)), ("castelo", 5677, 6434, [0, 2], [1], {}),
        ("ozzie", 6483, 7460, [0], [1], dict(solta=(2, "arco"), junta=True, hud=(6710, 7352, 8))), ("robos", 7670, 7989, [0], [1], {}), ("futuro", 8025, 8308, [0], [1], dict(solta=(3, ""), alto=1)),
        ("corrida", 8370, 8750, [], [], dict(fonte="estrada", alto=1)), ("palacio", 8950, 9240, [], [], dict(fonte="palacio", alto=1)),
        ("zombor", 9304, 10145, [0], [1], dict(solta=(2, "vidro"), hud=(9548, 10098, 160))), ("dactyl", 10222, 10451, [0], [1], dict(alto=1)), ("epoch", 10508, 10783, [0], [1], {}),
        ("mapa", 10834, 11060, [0], [1], dict(solta=(2, "vidro"), alto=1))]
VOO = [("voo", 94, 1635, [0], [1], dict(solta=(2, "vidro"), alto=1))]
# Tunel do tempo (FF 81, cena 8 -> 113): gravado do gabarito (retrato out/snes_tun/e12720.sta, numeracao dele)
TUNEL = [("tunel", 12720, 13600, [], [], dict(fonte="tunel", alto=1, obj=False))]


MUSICA, EFEITO, VOLUME = 1, 2, 3
SONS = dict(                                        # ordens que o original manda ao chip de som, no mesmo quadro (as repetidas tambem); efeito + 256 = o do bloco da luta, que a demonstracao carrega. No voo o bloco e o comum: o 69 sao os fogos da Feira, com o instrumento 32 da musica 17
    demo=[(90, VOLUME, 255), (106, MUSICA, 48), (2144, VOLUME, 0x4000), (2166, MUSICA, 0), (2168, VOLUME, 255), (2170, MUSICA, 124)] + [(q, EFEITO, n) for q, n in (
        (2277, 186), (2747, 186), (2923, 255), (2939, 186), (3102, 135), (3144, 8), (3269, 255), (3948, 8), (4137, 333), (4295, 255), (4443, 186), (4644, 186),
        (5020, 154), (5454, 186), (5671, 186), (6546, 153), (6570, 154), (6703, 8), (6898, 341), (6919, 363), (6998, 364), (7094, 364), (7163, 364), (7304, 255),
        (7425, 186), (7663, 186), (7751, 140), (7777, 142), (7811, 10), (7819, 10), (7827, 10), (7851, 10), (7867, 140), (7875, 140), (7883, 10), (7891, 10),
        (7911, 140), (7931, 140), (7947, 140), (8278, 186), (8381, 186), (8717, 186), (8931, 255), (8957, 186), (9205, 186), (9237, 255), (9301, 186), (9541, 8),
        (9669, 370), (9804, 419), (9863, 373), (9896, 374), (10043, 255), (11024, 186), (11057, 255))] + [(11124, MUSICA, 0)],       # a musica acaba aqui; o que soa some como no original
    voo=[(84, VOLUME, 255), (86, MUSICA, 17)] + [(q, EFEITO, 69) for q in (
        472, 495, 544, 560, 592, 600, 664, 688, 735, 752, 783, 791, 855, 880, 928, 944, 975, 984, 1047, 1072,
        1120, 1135, 1168, 1175, 1239, 1263, 1311, 1327, 1360, 1367, 1432, 1456, 1504, 1519, 1552, 1559, 1624)] + [(1600, VOLUME, 0x2000), (1640, MUSICA, 0)],
    tunel=[])


def sons(fita):
    return [(q, (a, b)) for q, a, b in SONS[fita]]


def estados():
    """Estado do original no comeco de cada cena."""
    PASTA.mkdir(parents=True, exist_ok=True)
    o, q = Original(), 0
    for n, a, *_ in sorted(DEMO, key=lambda c: c[1]):
        if a < q:
            raise SystemExit("cenas fora de ordem")
        o.roda(a - q)
        q = a
        (PASTA / (n + ".sta")).write_bytes(o.estado())
    o.restaura((RAIZ.parent / "referencia/gabarito/fim_nome.sta").read_bytes())
    o.roda(VOO[0][1])
    (PASTA / "voo.sta").write_bytes(o.estado())


def grava(c):
    n, a, b, A, B, x = c
    o = Original()
    o.roda(5)
    o.restaura((PASTA / (n + ".sta")).read_bytes())
    e = o.estado()
    f = x.get("fonte")
    if f == "titulo":
        F = fontes.Pendulo()
        F.futuro = {}
        for q in range(a + 1, 700):
            o.roda(1)
            F.futuro[q] = Quadro(o.estado()).m7
        x["fonte"] = lambda t, Q, o, q: (F if q < 690 else fontes.titulo)(t, Q, o, q)
    elif f == "estrada":
        x["fonte"] = fontes.Estrada()
    elif f == "tunel":                              # as fotos de uma volta do tunel, ja com o brilho todo
        import numpy as np
        T, fotos = fontes.Tunel, {}
        o.roda(T.BASE - a)
        for k in range(T.CICLO):
            if T.fase(T.BASE + k) not in fotos:
                fotos[T.fase(T.BASE + k)] = np.asarray(o.foto().convert("RGB").resize((256, 224))).astype(int) >> 3
            o.roda(1)
        o.restaura(e)
        x["fonte"] = T(fotos)
    elif f == "palacio":
        o.roda(9200 - a)
        Q = Quadro(o.estado())
        x["fonte"] = fontes.Palacio(Q, Q)
    o.restaura(e)
    o.roda(1)                                       # a foto so existe depois de um quadro
    t = Tomada(n, a + 1, b, A, B, **x).grava(o)
    pickle.dump(t, open(PASTA / (n + ".pkl"), "wb"))
    return "%s desenhos %d blocos %d (%d tiles) personagens %d cores %d" % (n, len(t.lista), len(t.lista_blocos), sum(z.size // 64 for z in t.lista_blocos), max(len(f[2]) for f in t.quadros), len(t.cores_de))


if __name__ == "__main__":
    quer = sys.argv[1:]
    v = hashlib.md5(b"".join(q.read_bytes().replace(b"\r\n", b"\n") for q in map(Path(__file__).with_name, ("cenas_fita.py", "tomada.py", "ppu.py", "fontes.py", "fita.py", "cores.py", "rolo.py")))).hexdigest(); m = PASTA / "versao.txt"
    velha = not m.exists() or m.read_text() != v                          # feitas por outra versao destes programas: grava tudo de novo, e o fita.py refaz as pecas (as dele ficam mais velhas que a captura). Fica aqui porque mexer no fita.py renomeia os grupos do converter.py
    if not all((PASTA / (c[0] + ".sta")).exists() for c in DEMO + VOO):
        estados()
    L = [c for c in DEMO + VOO if (c[0] in quer if quer else velha or not (PASTA / (c[0] + ".pkl")).exists())]
    with Pool(min(8, len(L) or 1)) as p:
        for r in p.imap_unordered(grava, sorted(L, key=lambda c: c[1] - c[2])):
            print(r, flush=True)
    if not quer: m.write_text(v)

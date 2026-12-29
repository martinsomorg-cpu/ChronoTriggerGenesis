"""Timbres do Mega Drive para cada instrumento do original, escolhidos pelos harmonicos medidos na amostra da ROM.
Operador: (multiplo, desafino, TL, ataque, decai 1, decai 2, nivel, solta). port = portadoras e quanto cada uma fica abaixo da nota.
"cheio" = canal inteiro; "meio" = 2 operadores, para duas notas no mesmo canal. forca = amplitude do 1o harmonico com TL 0."""

# instrumento na musica -> (afinacao, ciclos por amostra, amplitude do 1o harmonico)
AMOSTRA = {15: {0x20: (73.45, .0301, 9100), 0x21: (79.8, 1 / 48, 13500), 0x22: (79.76, 1 / 24, 23900)},
           30: {0x20: (73.5, .0301, 9100), 0x21: (79.75, 1 / 48, 13500), 0x22: (75, .0276, 20500), 0x23: (72.75, 1 / 64, 10000)}}

FLAUTA = dict(algo=7, fb=0, forca=1.1, port=((0, 0), (1, 17), (2, 42), (3, 47)), queda=3,
              ops=[(1, 0, 0, 16, 0, 5, 0, 11), (2, 0, 0, 17, 0, 5, 0, 11), (3, 0, 0, 17, 0, 6, 0, 11), (4, 0, 0, 17, 0, 6, 0, 11)])
HARPA = dict(algo=7, fb=0, forca=1.0, port=((0, 0), (1, 27), (2, 18), (3, 46)), queda=9,
             ops=[(1, 0, 0, 31, 0, 8, 0, 12), (2, 0, 0, 31, 0, 8, 0, 12), (3, 0, 0, 31, 0, 8, 0, 12), (5, 0, 0, 31, 0, 8, 0, 12)])
HARPA2 = dict(algo=4, fb=0, forca=.95, ops=[(2, 0, 44, 31, 0, 8, 0, 12), (1, 0, 0, 31, 0, 8, 0, 12)] * 2)
CORDAS = dict(algo=4, fb=6, forca=1.0, port=((1, 0), (3, 0)), pms=2,
              ops=[(1, 0, 26, 31, 0, 0, 0, 11), (1, 2, 0, 15, 0, 5, 0, 11), (1, 0, 26, 31, 0, 3, 0, 11), (1, -3, 0, 15, 0, 5, 0, 11)])
CORDAS2 = dict(algo=4, fb=6, forca=.55, pms=2,
               ops=[(1, 0, 26, 31, 0, 0, 0, 11), (1, 1, 0, 15, 0, 5, 0, 11), (1, 0, 26, 31, 0, 0, 0, 11), (1, -1, 0, 15, 0, 5, 0, 11)])
FLAUTA_ECO = dict(fb=0, forca=.93, ops=[(1, 0, 43, 16, 0, 5, 0, 9), (1, 0, 0, 14, 0, 5, 0, 8)] * 2)

ASSOBIO = dict(algo=4, fb=0, forca=.82, pms=2, ops=[(1, 0, 66, 18, 0, 5, 0, 11), (1, 0, 0, 16, 0, 5, 0, 11)] * 2)
# as mesmas cordas, mas crescendo devagar
CORDAS_LENTAS = dict(CORDAS, ops=[(1, 0, 26, 31, 0, 0, 0, 8), (1, 2, 0, 8, 0, 6, 0, 6), (1, 0, 26, 31, 0, 0, 0, 8), (1, -3, 0, 8, 0, 6, 0, 6)])

TIMBRES = {15: {0x20: dict(cheio=CORDAS_LENTAS), 0x22: dict(meio=ASSOBIO)},
           30: {0x20: dict(cheio=CORDAS, meio=CORDAS2), 0x21: dict(cheio=HARPA, meio=HARPA2), 0x22: dict(cheio=FLAUTA, eco=FLAUTA_ECO)}}
# instrumentos tocados com a amostra original: (numero da amostra na ROM, ritmo da queda de volume)
GRAVADO = {15: {0x21: (23, 13)},
           30: {0x21: (23, 13), 0x23: (55, 0)}}

# bateria: nota no original -> (instrumento, semitom, lado 0 a 128)
BATERIA = {24: {0: (0x27, 71, 92), 2: (0x25, 63, 42), 7: (0x24, 56, 64)},
           6: {2: (0x25, 62, 42), 3: (0x27, 75, 14), 4: (0x28, 76, 64), 7: (0x24, 55, 64), 8: (0x26, 68, 110), 11: (0x24, 59, 85)}}

# Ajuste por amostra da ROM, achado por ajusta_timbre.py: par = (realimentacao, multiplo do modulador, TL do modulador, multiplo da portadora).
# cheio = (par 1, par 2, quanto cada um fica abaixo, forca); a e b = metades do canal 3 (par, forca)
# sobe = segundos ate o volume cheio; cai = decibeis por segundo da propria amostra ate o nivel "degrau" (em decibeis abaixo do inicio)
CHIP = {
    43: dict(cheio=((6, 1, 26, 1), (0, 1, 26, 1), 0, 0, 1.0), a=((6, 1, 26, 1), .55), b=((0, 1, 17, 1), .6), sobe=.057, desafina=2, pms=2),
    17: dict(cheio=((4, 2, 26, 1), (0, 1, 20, 4), 0, 0, .47), sobe=.08, pms=2),
    24: dict(cheio=((6, 1, 14, 1), (0, 1, 35, 3), 8, 0, .36), sobe=.005),
    23: dict(cheio=((6, 1, 14, 1), (0, 2, 44, 1), 20, 0, 1.2), b=((0, 1, 47, 1), .93), sobe=.005),
    18: dict(cheio=((0, 1, 62, 1), (0, 1, 23, 2), 0, 36, 1.0), sobe=.005, cai=110, degrau=15, inicio=6),
    57: dict(cheio=((5, 1, 14, 1), (0, 5, 41, 3), 0, 0, .47), sobe=.04, pms=2),
    28: dict(cheio=((4, 2, 20, 1), (0, 1, 17, 3), 0, 4, .62), a=((4, 1, 14, 1), .62), b=((0, 1, 23, 5), .17), sobe=.1, pms=2),
    49: dict(cheio=((6, 1, 23, 1), (0, 2, 41, 1), 16, 0, 1.24), sobe=.016, pms=2),
    25: dict(cheio=((0, 1, 44, 1), (0, 1, 17, 1), 0, 28, 1.0), sobe=.005),
    27: dict(cheio=((6, 2, 41, 1), (0, 2, 32, 4), 0, 20, 1.22), a=((6, 1, 20, 1), 1.12), b=((0, 2, 38, 1), 1.0), sobe=.005, cai=32, degrau=9, inicio=1.4),
}
# Ajustes proprios de uma musica, (musica, amostra): harmonicos da gravacao do SNES, e nao da amostra (ajusta_real.py); forca acertada voz por voz contra o SNES
# tres = (algoritmo, (realimentacao, multiplo, TL) do modulador, multiplos das 3 portadoras, quanto cada uma fica abaixo, forca): senoides nos primeiros harmonicos e um modulador so
# para os de cima. Realimentacao 5 ou 6 em nota aguda deixa um zumbido parado do 6o harmonico em diante (som de metal, reprovado em 14/12/2026)
CHIP.update({
    (6, 49): dict(tres=(5, (6, 2, 50), (1, 2, 7), (0, 58, 54), 1.14), b=((0, 2, 50, 1), 1.14), sobe=.016, pms=2),
    (6, 28): dict(tres=(6, (6, 1, 16), (1, 3, 5), (0, 3, 8), .76), a=((5, 1, 26, 1), .59), sobe=.12, grave=1, pms=2),
    (6, 27): dict(tres=(5, (0, 7, 56), (1, 2, 3), (0, 22, 20), .99), a=((0, 2, 44, 1), 1.19), b=((0, 2, 44, 1), 1.19), sobe=.005, cai=45, degrau=9),
    (6, 25): dict(tres=(5, (6, 3, 48), (1, 2, 3), (0, 15, 32), 1.01), sobe=.005),
})
CHIP.update({
    (48, 18): dict(tres=(5, (6, 2, 70), (1, 2, 4), (0, 33, 66), 1.03), sobe=.005, cai=70, degrau=12, inicio=6),
    (48, 57): dict(tres=(6, (6, 1, 16), (1, 3, 8), (0, 0, 23), .76), sobe=.026, pms=2),
    (48, 43): dict(tres=(5, (6, 3, 46), (1, 2, 3), (0, 0, 9), .94), a=((6, 1, 36, 1), .63), b=((0, 1, 34, 1), .41), sobe=.045, pms=2),
})
CHIP.update({
    (24, 43): dict(tres=(5, (0, 4, 42), (1, 2, 4), (0, 7, 18), .89), sobe=.045, pms=2),
    (24, 17): dict(tres=(5, (6, 1, 26), (1, 3, 4), (0, 12, 10), .51), sobe=.04, pms=2),
    (24, 24): dict(tres=(5, (5, 1, 28), (1, 7, 8), (0, 29, 25), .28), sobe=.005),
})
CHIP.update({
    (1, 18): dict(tres=(5, (6, 3, 78), (1, 2, 3), (0, 37, 46), 1.0), a=((6, 1, 60, 1), 1.0), b=((0, 1, 60, 1), 1.0), sobe=.005, cai=42, degrau=21, inicio=6),
    (1, 22): dict(tres=(5, (6, 1, 42), (1, 4, 9), (0, 39, 70), .86), sobe=.05, pms=2),
    (1, 43): dict(tres=(6, (5, 1, 22), (1, 2, 8), (0, 0, 35), .59), sobe=.09, pms=2),
})
import json
from pathlib import Path
RECEITA = {(int(f.stem), int(a)): t for f in (Path(__file__).parent / "receitas").glob("*.json") for a, t in json.loads(f.read_text())["timbres"].items()}      # de receita.py
ATAQUE = [4.1, 2.6, 1.5, 1.0, .64, .38, .26, .16, .096, .064, .04, .024, .016, .01, .006, 0]     # segundos, do chip do SNES


def do_chip(amostra, modo, ar, sr, n=0, solta=11, hz=0, lenta=False):
    """Monta o timbre de uma amostra: modo = cheio, meio_a ou meio_b; ar e sr = ataque e queda pedidos pela musica (None = os da amostra); solta = ritmo do fim da nota; "grave" = nota grave sobe mais devagar, como a amostra."""
    from math import log2
    from rom import ROM
    from amostras import PERIODO, envelope
    c = RECEITA.get((n, amostra)) or CHIP.get((n, amostra)) or CHIP[amostra]
    ar = envelope(amostra)[0] & 15 if ar is None else ar
    sr = envelope(amostra)[1] & 31 if sr is None else sr
    sobe, cai = max(ATAQUE[ar], c["sobe"] * (660 / hz) ** .4 if c.get("grave") else c["sobe"]), 1085.75 / PERIODO[sr] if sr else 0
    lenta = lenta and 0 < cai < 4; queda = 0 if lenta else cai
    AR = min(31, max(2, round(8 + 2 * log2(.64 / sobe))))
    ritmo = lambda db: min(31, max(0, round((4 * log2(db / .87) + 4) / 2))) if db > .4 else 0
    d1, sl = (ritmo(c["cai"]), round(c["degrau"] / 3)) if "cai" in c else (0, 0)
    ops = lambda p, des: [(p[1], 0, p[2], 31, 0, 0, 0, 11), (p[3], des, 0, AR, d1, ritmo(queda), sl, solta)]
    r = dict(algo=4, fb=0, pms=c.get("pms", 0), sobe=sobe, cai=cai, sr=sr, lenta=lenta); k = c.get("inicio", 1)
    if modo == "cheio" and "tres" not in c:
        a, b, na, nb, f = c["cheio"]; des = c.get("desafina", 1)
        return dict(r, fb=a[0], ops=ops(a, des) + ops(b, -des), port=((1, na), (3, nb)), forca=f / k)
    if modo == "cheio" and "tres" in c:
        alg, (fb, m1, tl), mult, baixo, f = c["tres"]
        return dict(r, algo=alg, fb=fb, ops=[(m1, 0, tl, 31, 0, 0, 0, 11)] + [(m, 0, 0, AR, d1, ritmo(queda), sl, solta) for m in mult], port=tuple(zip((1, 2, 3), baixo)), forca=f / k)
    p, f = c[modo[-1]]
    return dict(r, fb=p[0], algo=4 if modo == "meio_a" else None, ops=ops(p, 0) * 2, forca=f / k)

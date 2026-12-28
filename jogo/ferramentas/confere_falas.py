"""Todas as falas do jogo passam pelo leitor (rom.fala)? Lista os codigos usados, as que param e as letras que nao temos: python ferramentas/confere_falas.py"""
import re, sys
from collections import Counter
from rom import CENAS, Cena, Roteiro, fala, u16


def falas_do_jogo():
    """(cena, tabela, numero) de cada fala pedida por roteiro, uma vez so."""
    vis = set()
    for n in range(512):
        try: R = Roteiro(Cena(n).roteiro)
        except Exception: continue
        tab = None
        for _, i in sorted(R.cmd.items()):
            if i[0] == 0xB8: tab = i[1] | i[2] << 8 | i[3] << 16
            if tab and i[0] in (0xBB, 0xC0, 0xC1, 0xC2, 0xC3, 0xC4, 0xC8) and (tab, i[1]) not in vis: vis.add((tab, i[1])); yield n, tab, i[1]


if __name__ == "__main__":
    C, erro, letras, k = Counter(), [], Counter(), 0
    for n, tab, i in falas_do_jogo():
        k += 1
        try: t = fala(tab & 0x3FFFFF, i)
        except Exception as e: erro.append((n, hex(tab), i, repr(e)[:60])); continue
        C.update(re.sub("W..$", "Wnn", x) for x in re.findall("<([A-Z0-9]+)>", t)); letras.update(re.sub("<[A-Z0-9]+>", "", t))
    print(k, "falas;", len(erro), "com erro", erro[:12]); print(dict(C)); print("letras:", "".join(sorted(letras)))

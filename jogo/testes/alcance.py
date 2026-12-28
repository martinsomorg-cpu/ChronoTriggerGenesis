"""Inventario do que se alcanca a pe: chao dos mapas-mundi (ROM) + saidas e trocas de cena dos roteiros.  python -B testes/alcance.py [saida.md]
Parte da casa do Crono (1000 d.C.) e do portal de Truce Canyon (600 d.C.). Nao abre o que so a historia abre: conta como 'fecha pela historia'."""
import sys; from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / "ferramentas")]; sys.dont_write_bytecode = True
import numpy as np
from rom import saidas, Cena, Roteiro
from cenas_feitas import CENAS
import mundo as M
def mapa(n):
    m = M.pega(n=n).m
    S = [(s[0] & 127, s[1] & 63, s[3] | (s[4] & 1) << 8, bool(s[0] & 128)) for s in m.saidas]
    return m.chao, S
def anda(chao, S, cx, cy):
    """Alaga o mapa em passos de 8 pontos a partir de (cx, cy). A mesma conta de mundo.c: as duas celulas debaixo do jogador livres; em cima das duas de entrada, e a saida daquele bloco."""
    A, L = chao.shape; livre = lambda cy, cx: not (chao[cy % A, (cx - 1) % L] | chao[cy % A, cx % L]) & 3
    dentro = {(s[0], s[1]): s for s in sorted(S, key=lambda s: s[3])}      # no mesmo bloco vale a entrada ligada
    visto = {(cy % A, cx % L)}; f = list(visto); achou = {}
    while f:
        cy, cx = f.pop()
        if chao[cy % A, (cx - 1) % L] & chao[cy % A, cx % L] & 4 and (k := (cx % L >> 1, (cy + 1) % A >> 1)) in dentro: achou[k] = dentro[k]
        for a, b in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            a %= A; b %= L
            if (a, b) not in visto and livre(a, b): visto.add((a, b)); f.append((a, b))
    return achou
def trocas(n):
    """[(destino, como, x, y)]: saidas do chao e comandos do roteiro DD a E1 (cena | direcao, x, y)."""
    s = [(o[4], "saida", o[7], o[8]) for o in saidas(n)]
    if n < 496: s += [((i[1] | i[2] << 8) & 0x1FF, f"roteiro {i[0]:02X} em {p:04X}", i[3], i[4]) for p, i in Roteiro(Cena(n).roteiro).cmd.items() if 0xDC <= i[0] <= 0xE1]
    return s
DEPOIS = {(119, 135): "a lembranca do Cyrus (comando E0 em 084F, so com o bit 2 de 7F:0057)"}      # troca de cena entre cenas convertidas que so acontece depois do prologo
if __name__ == "__main__":
    MAPAS = {496: mapa(0), 497: mapa(1)}; veio = {1: "comeco"}; f = [1]; roteiro = {}; fora = {}; fechada = {}
    so_saida = "tudo" not in sys.argv
    while f:
        n = f.pop(0)
        for d, como, x, y in trocas(n):
            if d in MAPAS:
                c, S = MAPAS[d]
                for s in anda(c, S, x, y).values():       # o mapa recebe o lugar em pedacos de 8
                    if not s[3]: fechada.setdefault(s[2], f"mapa {d} em {s[0]},{s[1]}"); continue
                    if s[2] not in veio: veio[s[2]] = f"mapa {d} (vindo da {n})"; f.append(s[2])
            elif d >= 496: roteiro.setdefault(d, []).append((n, como))
            elif (n, d) in DEPOIS and como != "saida": roteiro.setdefault(d, []).append((n, como))
            elif como == "saida" or n in CENAS and d in CENAS:
                if d not in veio: veio[d] = f"{como} da {n}"; f.append(d)
            else: roteiro.setdefault(d, []).append((n, como))
    V = {d for d in veio if d < 496}; quem = lambda v: ", ".join(f"{a} ({b})" for a, b in v[:4])
    L = ["# Lugares do prologo", "", "Gerado por `testes/alcance.py` a partir da ROM: anda no mapa-mundi, segue as saidas do chao e os comandos de troca de cena, comecando na 1. Nao editar a mao.", "",
         "| Cena | Como se chega | Estado |", "|---|---|---|"]
    L += [f"| {d} | {veio[d]} | {'pronto' if d in CENAS else 'FALTA'} |" for d in sorted(V)]
    L += ["", "## Entradas do mapa que existem e estao desligadas no comeco (a historia liga depois)", "", "| Cena | Onde | Estado |", "|---|---|---|"]
    L += [f"| {d} | {v} | {'convertida' if d in CENAS else 'depois do prologo'} |" for d, v in sorted(fechada.items()) if d not in V]
    L += ["", "## Cenas so pedidas por comando do roteiro, sem conversao", "", "| Cena | Quem pede |", "|---|---|"] + [f"| {d} | {quem(v)} |" for d, v in sorted(roteiro.items()) if d not in V and d not in CENAS]
    L += ["", f"Total: {len(V)} cenas alcancadas; sem conversao: {sorted(V - set(CENAS))}; convertidas e nao alcancadas: {sorted(set(CENAS) - V)}"]
    for a in sys.argv[1:]: Path(a).write_text("\n".join(L) + "\n", encoding="utf8")
    print("est", L[-1]); print("est fechadas:", {d: v for d, v in fechada.items() if d not in V}); print("est so por roteiro:", {d: v[:3] for d, v in sorted(roteiro.items()) if d not in V and d not in CENAS})

"""Junta o que os filmes tem de igual, sem mudar um ponto da imagem: um banco so de blocos (cada bloco diferente uma vez; cada figura vira pedacos dele),
as linhas de texto uma vez so, e cada troca de cor em uma palavra.  Le out/filme_NN.pkl (filme_md.py) e grava dados/filme_NN.s, filme_banco.bin e filme_banco.s.  No fim refaz tudo e compara."""
import pickle, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "aperto")); import rolo
def lista_apertada(t):                  # a lista de sprites vai no formato do rolo.py: abre aos poucos, em ordem, durante a cena
    m = re.search(r"(filme_\w+_lista:\n)((?:    \.byte .*\n)+)", t); b = bytes(int(x) for x in re.findall(r"\d+", m[2].replace(".byte", ""))); z = rolo.aperta(b, 1024); z += b"\0" * (len(z) & 1)
    tot_lista[0] += len(b); tot_lista[1] += len(z); return t[:m.start(2)] + "".join("    .byte " + ",".join(map(str, z[i:i + 24])) + "\n" for i in range(0, len(z), 24)) + t[m.end(2):]
tot_lista = [0, 0]
R = Path(__file__).parent.parent; D, OUT = R/"dados", R/"out"
FILMES = ("2B", "2A", "2E", "26", "07", "2D", "23", "161", "261", "361", "461", "561")
def W(v): return "".join("    .word " + ",".join(map(str, v[i:i + 16])) + "\n" for i in range(0, len(v), 16))
def junta():
    P = {n: pickle.loads((OUT/f"filme_{n}.pkl").read_bytes()) for n in FILMES if (OUT/f"filme_{n}.pkl").exists()}
    banco, onde, corr, ondec = [], {}, [], {}; linhas, ondel = [], {}
    def pedacos(b):
        x = [b[i:i + 32] for i in range(0, len(b), 32)]; i = 0; r = []; novo = False
        while i < len(x):
            p = max(onde.get(x[i], ()), key=lambda p: next((n for n in range(len(x) - i) if p + n >= len(banco) or banco[p + n] != x[i + n]), len(x) - i), default=None)
            if p is None:
                p = len(banco); banco.append(x[i]); onde.setdefault(x[i], []).append(p); n = 1
                if novo and r[-1][0] + r[-1][1] == p: r[-1][1] += 1; i += 1; continue
                novo = True
            else: n = next((n for n in range(len(x) - i) if p + n >= len(banco) or banco[p + n] != x[i + n]), len(x) - i); novo = False
            r.append([p, n]); i += n
        c = tuple(v for a in r for v in a)
        if c not in ondec: ondec[c] = len(corr); corr.extend(c)
        return ondec[c]
    def linha(w):                       # n, alto comum, n bytes (0 = vazio); sem alto comum: 0x8000 | n e as palavras
        k = tuple(w)
        if k not in ondel:
            ondel[k] = len(linhas); alto = {x >> 8 for x in w if x}
            if len(alto) <= 1 and all(x & 255 for x in w if x): b = [x & 255 for x in w] + [0] * (len(w) & 1); linhas.extend([len(w), (alto.pop() if alto else 0) << 8] + [b[i] << 8 | b[i + 1] for i in range(0, len(b), 2)])
            else: linhas.extend([0x8000 | len(w)] + list(w))
        return ondel[k]
    tot = {}
    for n, p in P.items():
        nome = f"filme_{n}"; ce, i, c = p["cores"], 0, []
        while ce[i] != 65535:
            c += ce[i:i + 2]
            for q, v in zip(ce[i + 2:i + 2 + 2 * ce[i + 1]:2], ce[i + 3:i + 3 + 2 * ce[i + 1]:2]): q >>= 1; assert v & ~0xEEE == 0; c.append(v | (q & 15) << 12 | (q >> 4 & 1) | (q >> 5) << 4)
            i += 2 + 2 * ce[i + 1]
        U = [(t, f, pedacos(p["blocos"][o:o + 32 * m]), q, m, o) for t, _, f, o, q, m in p["usos"]]; E = [(t, e, linha(w)) for t, e, w in p["escritas"]]
        s = f"{nome}_cores:\n" + W(c + [65535, 0]) + f"{nome}_escritas:\n" + "".join(f"    .word {t},{e},{o}\n" for t, e, o in E) + "    .word 65535,0,0\n"
        s += f"{nome}_usos:\n" + "".join(f"    .long {f},filme_corridas+{c_ * 2}\n    .word {t},{q},{m},0\n" for t, f, c_, q, m, _ in U) + f"    .long 0,0\n    .word 65535,0,0,0\n{nome}_ordem: .word " + ",".join(str(i) for i in sorted(range(len(U)), key=lambda i: U[i][0])) + ",65535\n"
        (D/f"{nome}.s").write_text(lista_apertada(p["texto"]) + s, newline="\n"); tot[n] = (U, E, c)
    b = b"".join(banco); (D/"filme_banco.bin").write_bytes(b); (D/"filme_banco.s").write_text("    .align 2\n    .globl filme_banco\n    .globl filme_linhas\nfilme_corridas:\n" + W(corr) + "filme_linhas:\n" + W(linhas) + "    .balign 32\nfilme_banco: .incbin \"dados/filme_banco.bin\"\n    .align 2\n", newline="\n")
    # prova: refaz do jeito que o Mega le e compara com o original
    for n, p in P.items():
        U, E, c = tot[n]
        for _, _, o, _, m, bo in U:
            x = b""
            while len(x) < 32 * m: x += b[corr[o] * 32:(corr[o] + corr[o + 1]) * 32]; o += 2
            assert x == p["blocos"][bo:bo + 32 * m]
        for (_, _, o), (_, _, w) in zip(E, p["escritas"]):
            k = linhas[o] & 0x7FFF; assert w == (linhas[o + 1:o + 1 + k] if linhas[o] & 0x8000 else [(y and y | linhas[o + 1]) for y in [linhas[o + 2 + i // 2] >> (0 if i & 1 else 8) & 255 for i in range(k)]])
    print("listas de sprites: %d bytes -> %d" % tuple(tot_lista))
    antes = sum(len(p["blocos"]) for p in P.values())
    print("banco dos filmes: %d blocos, %d KB (antes %d); pedacos %d KB, linhas de texto %d KB" % (len(banco), len(b) // 1024, antes // 1024, len(corr) * 2 // 1024, len(linhas) * 2 // 1024))
if __name__ == "__main__": junta()

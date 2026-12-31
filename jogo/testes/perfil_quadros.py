"""perfil_quadros.py CENA X Y HIST [BOTOES] [QUADROS] : quadro a quadro, o que se perdeu, quantas palavras de copia havia e o que o programa fazia (ROM de medir: tambem as rotinas)"""
import sys, os, re, bisect, collections
A = sys.argv[1:]; sys.path[:0] = ["ferramentas", "testes"]; c, x, y, h = map(int, A[:4]); b = [] if len(A) < 5 or A[4] == "-" else A[4].split("+"); N = int(A[5]) if len(A) > 5 else 60; sys.argv = ["x", "nada"]
from pula import *
SI = sorted((int(m[1], 16), m[2]) for m in re.finditer(r"^([0-9a-f]+) [tTwW] (\S+)", open(os.environ["CTMD_SIMB"]).read(), re.M) if int(m[1], 16) < 0x100000); AD = [a for a, _ in SI]
ate_o_quarto(); S = simb; d = S["destino"]; poke8(S["mem"], h); poke16(d, c); poke8(d + 2, 0); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(S["saindo"], 1); roda(2)
for _ in range(900):
    if var("cena_atual") == c and not var("saindo", u8) and var("brilho", u8): break
    roda(1)
roda(60, *b)
if "perfil_on" in S: poke16(S["perfil_on"], 1); roda(2, *b); M = S["menu_texto"]; ant = u16(M)
a0 = var("atrasos"); jo = u32(S["quadros_jogo"])
for q in range(N):
    roda(1, *b); a = var("atrasos"); T = collections.Counter(); j1 = u32(S["quadros_jogo"])
    if "perfil_on" in S:
        i = u16(M); k = ant
        while k != i and 2 <= i < 90: j = bisect.bisect_right(AD, (u16(M + k) << 4) + 15) - 1; T[SI[j][1].split(".")[0]] += 1; k = k + 2 if k + 2 < 90 else 2
        ant = i
    print("LINHA", q, "PERDEU" if a != a0 else "      ", "jogo", j1 - jo, "fila", var("fila_agora"), "carga", var("carga_ultima"), "pend", u8(S["pendente"]), "leve", u8(S["leve_modo"]), " ".join(f"{k}{v}" for k, v in T.most_common(7))); a0 = a; jo = j1
sys.stdout.flush(); os._exit(0)

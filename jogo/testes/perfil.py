"""perfil.py CENA X Y HIST [BOTOES[,BOTOES]] [QUADROS] : onde o tempo da tela vai, numa ROM feita com MEDIR=-DPERFIL.  31/12/2026
CTMD_ROM e CTMD_SIMB apontam a ROM de medir. Uma amostra a cada 6 a 9 linhas de TV; o endereco (de 16 em 16) vira o nome da funcao. BRUTO=1 mostra tambem os trechos dentro das 8 mais pesadas."""
import sys, os, re, bisect, collections
A = sys.argv[1:]; sys.path[:0] = ["ferramentas", "testes"]; c, x, y, h = map(int, A[:4]); B = [b.split("+") if b != "-" else [] for b in (A[4] if len(A) > 4 else "-,RIGHT,DOWN,LEFT,UP").split(",")]; N = int(A[5]) if len(A) > 5 else 120; sys.argv = ["x", "nada"]
from pula import *
import ctypes as C
SI = sorted((int(m[1], 16), m[2]) for m in re.finditer(r"^([0-9a-f]+) [tTwW] (\S+)", open(os.environ["CTMD_SIMB"]).read(), re.M) if int(m[1], 16) < 0x100000); AD = [a for a, _ in SI]
ate_o_quarto(); S = simb; d = S["destino"]; poke8(S["mem"], h); poke16(d, c); poke8(d + 2, 0); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(S["saindo"], 1); roda(2)
for _ in range(900):
    if var("cena_atual") == c and not var("saindo", u8) and var("brilho", u8): break
    roda(1)
roda(40); core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); p1 = C.create_string_buffer(tam); core.retro_serialize(p1, C.c_size_t(tam)); T = collections.Counter(); F = collections.Counter(); R = []
for b in B:
    core.retro_unserialize(p1, C.c_size_t(tam)); roda(8, *b); poke16(S["perfil_on"], 1); roda(2, *b); M = S["menu_texto"]; ant = u16(M); a0 = var("atrasos"); q = 0
    for _ in range(N):
        if var("cena_atual") != c or var("saindo", u8): break
        roda(1, *b); q += 1; i = u16(M); k = ant
        while k != i and 2 <= i < 90:
            a = u16(M + k) << 4; j = bisect.bisect_right(AD, a + 15) - 1; T[SI[j][1]] += 1; F[(SI[j][1], a)] += 1; k = k + 2 if k + 2 < 90 else 2
        ant = i
    R.append((" ".join(b) or "parado", q, (var("atrasos") - a0) & 0xFFFF))
n = sum(T.values()); print("LINHA", c, (x, y), h, "perdidos", R, "amostras", n); print("LINHA", ", ".join(f"{k} {100 * v / n:.1f}" for k, v in T.most_common(26)))
if os.environ.get("BRUTO"):
    for k, _ in T.most_common(8): print("LINHA  ", k, " ".join(f"{a:x}:{100 * v / n:.1f}" for (f, a), v in sorted(F.items()) if f == k and v * 200 > n))
sys.stdout.flush(); os._exit(0)

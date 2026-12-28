"""O menu guarda a memoria do SNES em pedacos (FITA, TEXTO e FICAM de ferramentas/menu_regras.py). Este juiz anda pelo menu do ORIGINAL e lista os enderecos
que ele muda e que ficam fora dos pedacos: escrever ali, no Mega, cai em cima de outra coisa (foi assim que o Crono da loja ganhou o desenho da Marle: 1058).
python testes/juiz_mapa_memoria.py PASTA   (PASTA = a de juiz_menus.py)"""
import sys, re, json, subprocess
from pathlib import Path
AQUI = Path(__file__).resolve().parent; P = Path(sys.argv[1]).resolve()
if len(sys.argv) > 2:
    src = (AQUI / "juiz_menus.py").read_text(encoding="utf8"); args = sys.argv[2]; (P / "vel_snes").mkdir(exist_ok=True); sys.argv = ["juiz_menus.py", "s", str(P / "vel_snes"), args]
    src = src.replace("            for j in range(3): o.foto()", '''            global MEM
            import ctypes as C_
            atual = C_.string_at(o.ram, 0x10000)
            if k: MUDOU.update(i for i in range(0x10000) if atual[i] != MEM[i])
            MEM = atual
            for j in range(0): o.foto()''', 1)
    src = src.replace("    sys.exit()\nif sys.argv[1] == \"m\"", "    print('est', json.dumps(sorted(MUDOU)))\n    sys.exit()\nif sys.argv[1] == \"m\"", 1); assert "MUDOU)))" in src
    exec(compile(src.replace("            global MEM\n", ""), "js", "exec"), {"__name__": "__main__", "__file__": str(AQUI / "juiz_menus.py"), "MUDOU": set(), "MEM": b""}); sys.exit()
r = (AQUI.parent / "ferramentas/menu_regras.py").read_text(encoding="utf8"); tem = [z for n in ("FITA", "TEXTO", "FICAM") for z in eval(re.search(n + r" = (\[.*?\])", r, re.S)[1])]
j = (AQUI / "juiz_menus.py").read_text(encoding="utf8"); g = {}; exec(j[j.index("D_, U, L, R ="):j.index("CMD = lambda")], g); S = list(g["SEQ"])
fs = [subprocess.Popen([sys.executable, __file__, str(P), ",".join(S[i::4])], stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for i in range(4)]; M = set()
for f in fs:
    t = f.communicate()[0].decode("latin1"); l = [x for x in t.splitlines() if x.startswith("est [")]
    if not l: print("SEM MEDIDA", t[-600:])
    else: M |= set(json.loads(l[0][4:]))
fora = sorted(a for a in M if not any(i <= a < f for i, f in tem)); g = []
CONHECE = {0x920: "sprites, o motor faz os dele", 0x921: "idem", 0x1A81: "bonecos, o motor faz os dele", 0x9404: "tabela por linha dos bonecos"}      # conferidos em out/menu/menu_rom.c: o codigo traduzido nao os toca
perto = [a for a in fora if any(f <= a < f + 8 for i, f in tem) and a not in CONHECE]; print("logo depois do fim de um pedaco (erro):", " ".join(f"{a:04X}" for a in perto) or "nenhum")
for a in fora:
    if g and a - g[-1][1] <= 8: g[-1][1] = a; g[-1][2] += 1
    else: g.append([a, a, 1])
print(len(S), "caminhos;", len(M), "enderecos mudaram;", len(fora), "fora dos pedacos:"); (P / 'mapa_memoria.txt').write_text(" ".join(f"{a:04X}-{b:04X}({n})" for a, b, n in g))

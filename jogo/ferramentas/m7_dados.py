"""The filmed scenes, the race, the tunnel and the clock (Mode 7), all from your ROM: runs modo7/ferramentas/gera_tudo.py and puts what it made where the game reads it. python ferramentas/m7_dados.py [--keep]"""
import os, re, shutil, subprocess, sys
from pathlib import Path
J = Path(__file__).resolve().parents[1]; M7 = J.parent / "modo7"
if "--keep" not in sys.argv or not (M7 / "dados/relogio_cores_jogo.s").exists():
    for a in (["ferramentas/gera_tudo.py", "--sem-rom"], ["ferramentas/relogio_cores.py"]):
        if subprocess.run([sys.executable, "-B", str(M7 / a[0]), *a[1:]], cwd=M7, env=dict(os.environ, CTMD_RAIZ=str(J.parent))).returncode: sys.exit("the Mode 7 step stopped: " + a[0])
def escreve(f, t):
    t = t if isinstance(t, bytes) else t.encode("utf8"); f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists() or f.read_bytes() != t: f.write_bytes(t)
for f in (M7 / "src").glob("*.[chs]"):
    for n in re.findall(r'#include "\.\./dados/([^"]+)"', f.read_text("utf8")): shutil.copy2(M7 / "dados" / n, J / "src/m7" / n)
# ---- os dados: cada cena enxerga so as vagas dela. 0 = parte fixa; 70 e 71 = corrida, tunel e objeto (vagas 4 e 5); 72 = FF 9B (vaga 2); 76 a 78 = filmes (vagas 2 a 4)
ONDE = {0: "giro_tabelas.s casco_tab.s", 70: "giro_pista.bin motos.bin giro_pista_tab.s giro_pista_luz.s giro_pista_cor.bin apaga_cor.bin roteiros.bin placar.bin motos_tab.s motos_cor_eu.bin motos_cor_ele.bin",
        71: "pista_tab.s pista_cor.bin ceu_cor.bin ceu_mapa.bin ceu_blocos.bin pista_linhas.bin marcas_tab.s marcas.bin tunel_tab.s iris_tab.s lavos_cor.bin lavos.bin",
        76: "filme_banco.bin filme_2B.s filme_2E.s filme_07.s filme_2D.s filme_23.s filme_161.s filme_261.s filme_361.s filme_461.s filme_561.s", 72: "gate9b.s gate9b_tela.bin", 77: "filme_2A.s", 78: "filme_banco.s filme_26.s"}
de = {n: k for k, v in ONDE.items() for n in v.split()}; partes = {k: [] for k in ONDE}; globais, D = [], J / "m7_dados"; usados = set()
bruto = (M7 / "src/dados.s").read_text("utf8")
FB = (M7 / "dados/filme_banco.s").read_text("utf8"); corte = FB.index("    .balign 32\nfilme_banco: .incbin"); assert FB[corte:].count("\n") <= 3       # as tabelas num banco, os desenhos no outro (juntos passam de 512 KB)
def leva(texto):
    texto = re.sub(r'^.*\.include "dados/([^"]+)".*$', lambda m: leva((M7 / "dados" / m[1]).read_text("utf8")).replace('"m7_dados/', '"dados/'), texto, flags=re.M)
    for n in re.findall(r'\.incbin "dados/([^"]+)"', texto): shutil.copy2(M7 / "dados" / n, D / n); usados.add(n)
    return texto.replace('"dados/', '"m7_dados/')
D.mkdir(exist_ok=True); rotulos_fim = {}
for l in bruto.splitlines():
    l = l.strip()
    if l.startswith(".macro") or not l: 
        if l: break
        continue
    if l.startswith(".globl"): globais.append(l); continue
    m = re.match(r'\.include "dados/(.+)"', l); q = re.match(r'(\w+): \.incbin "dados/(.+)"', l); e = re.match(r"(\w+_fim):$", l)
    if m and m[1].startswith("relogio"): continue
    if m: t = FB[:corte] if m[1] == "filme_banco.s" else (M7 / "dados" / m[1]).read_text("utf8"); partes[de[m[1]]] += ["    .align 2", leva(t)]; ult = de[m[1]]
    elif q: partes[de[q[2]]] += ["    .align 2", leva(l)]; ult = de[q[2]]
    elif e: partes[ult].append(l)
    else: assert l in (".section .rodata", ".align 2"), l
partes[76] += ["    .align 2", leva(FB[corte:])]
s = "/* gerado por modo7/jogo/integra_m7.py */\n" + "\n".join("    " + g for g in globais) + "\n"
for k, v in partes.items(): s += f'    .section {".rodata" if not k else f".banco{k},{chr(34)}a{chr(34)}"}\n' + "\n".join(v) + "\n"
escreve(J / "src/m7/m7_dados.s", s)
for f in D.glob("*.bin"):
    if f.name not in usados: f.unlink()

# ---- a montagem
RA = (M7 / "src/relogio_a.s").read_text("utf8"); i = RA.index("relogio_desenha:"); RA = RA[i:RA.index("/* Ponteiro", i)]; RT = (M7 / "dados/relogio_tab.s").read_text("utf8"); fora = "pal eras pont pontp".split()
RT = "\n".join(l for l in RT.splitlines() if not re.search(r"globl relogio_(pal|eras|pontp?)\b", l)); blocos = re.split(r"(?m)^(?=relogio_\w+:)", RT); RT = "".join(b for b in blocos if not re.match(r"relogio_(pal|cores|eras|pontp?|t\d):", b)) + "\n" + (M7 / "dados/relogio_cores_jogo.s").read_text("utf8")
for n in ("relogio.bin", "relogio_spr.bin"): shutil.copy2(M7 / "dados" / n, D / n)
escreve(J / "src/relogio.s", "/* gerado por modo7/jogo/integra_m7.py */\n    .text\n    .align 2\n    .globl relogio_desenha\n" + RA + '    .section .banco60,"a"\n' + RT.replace('"dados/', '"m7_dados/') + "\n")
import rolo
def velho(n): return (D / n).read_bytes()
def grava(f, t): f.write_bytes(t if isinstance(t, bytes) else t.encode("utf8"))
def lista(nums, w=16): return "".join("    .word " + ",".join(map(str, nums[i:i + w])) + "\n" for i in range(0, len(nums), w))
def unicos(b):                                       # os blocos sem repetir, e onde comeca cada um
    o, ids, r = bytearray(), {}, []
    for i in range(0, len(b), 32):
        t = b[i:i + 32]
        if t not in ids: ids[t] = len(o); o += t
        r.append(ids[t])
    assert len(o) < 65536; return bytes(o), r
def abre(z, n):                                      # o mesmo que rolo_a.s
    o = bytearray(); i = 0
    while len(o) < n:
        c = z[i]; i += 1
        if c < 128: o += z[i:i + c + 1]; i += c + 1; continue
        d = (c & 15) << 8 | z[i]; i += 1; k = (c >> 4 & 7) + 3
        if k == 10: k += z[i]; i += 1
        for _ in range(k): o.append(o[-d - 1])
    return bytes(o)
def aperta(b): z = bytes(rolo.aperta(b, 4096)); assert abre(z, len(b)) == b; return z
f = J / "src/m7/m7_dados.s"; s = f.read_bytes().decode("utf8").replace("\r\n", "\n"); antes = depois = 0
def t(a, b):
    global s; assert s.count(a) == 1, (s.count(a), a[:90]); s = s.replace(a, b)
# motos
b = velho("motos.bin"); L = [int(x) for x in re.findall(r"\.long motos_blocos\+(\d+)", s)]; N = 96; f0 = L[N]       # os 96 de lado ficam como estao; as outras vistas viram listas
u = bytearray(b[:f0]); ids = {b[i:i + 32]: i for i in range(f0 - 32, 8160, -32)}; r = []
for i in range(f0, len(b), 32):
    k = b[i:i + 32]
    if k not in ids: ids[k] = len(u); u += k
    r.append(ids[k] - 8192)                          # contados de motos_blocos + 8192 (cena_corrida.c), para caber em 16 bits
assert len(u) - 8192 <= 65536 and L == sorted(L); u = bytes(u); n = len(L)
s = re.sub(r"(    \.long motos_blocos\+\d+\n)+", lambda m: lista([x // 32 if i < N else (x - f0) // 32 for i, x in enumerate(L)]), s, count=1); assert "motos_blocos+" not in s
t('motos_blocos: .incbin "m7_dados/motos.bin"', 'motos_blocos: .incbin "m7_dados/motos.bin"\n    .align 2\nmotos_lista:\n' + lista(r)); t(".globl motos_tam_g,", ".globl motos_blocos, motos_lista, motos_tam_g,"); grava(D / "motos.bin", u); antes += len(b); depois += len(u) + 2 * len(r)
# marcas: cada parada apertada
b = velho("marcas.bin"); z = bytearray(); P = re.findall(r"marcas_blocos\+(\d+)\n\s+\.word \d+,(\d+)", s); assert P
for j, (o, n) in enumerate(P):
    t(f"marcas_blocos+{o}\n", f"marcas_blocos+@{len(z)}\n"); d = b[int(o):int(o) + int(n) * 32]; z += d if j == len(P) - 1 else aperta(d)      # a ultima nao cabe aberta na memoria (m7.c)
    z += bytes(len(z) & 1)
s = s.replace("marcas_blocos+@", "marcas_blocos+"); grava(D / "marcas.bin", bytes(z)); antes += len(b); depois += len(z)
# portal
b = velho("gate9b_pessoas.bin"); u, r = unicos(b); grava(D / "gate9b_pessoas.bin", u); antes += len(b); depois += len(u) + 2 * len(r)
t('gate_pessoas:\n    .incbin "m7_dados/gate9b_pessoas.bin"', 'gate_pessoas_b:\n    .incbin "m7_dados/gate9b_pessoas.bin"\n    .align 2\ngate_pessoas:\n' + lista(r))
for nome, tam in (("tela", 1792), ("meia", 112)):
    b = velho(f"gate9b_{nome}.bin"); z = bytearray(); o = []
    if nome == "tela": z += b[:tam]                      # a primeira tela vem aberta: ela e lida com a imagem apagada, e abrir atrasava a cena 1 quadro
    for i in range(0, len(b), tam):
        o.append(len(z))
        if i or nome != "tela": z += aperta(b[i:i + tam])
    grava(D / f"gate9b_{nome}.bin", bytes(z)); antes += len(b); depois += len(z) + 2 * len(o)
    t(f'gate_{nome}:\n    .incbin "m7_dados/gate9b_{nome}.bin"', f'gate_{nome}_de:\n{lista(o)}' + ('gate_tela0:\n' if nome == 'tela' else '') + f'gate_{nome}:\n    .incbin "m7_dados/gate9b_{nome}.bin"\n    .align 2')
t(".globl gate_tela,", ".globl gate_pessoas_b, gate_tela0, gate_tela_de, gate_meia_de, gate_tela,"); grava(f, s)

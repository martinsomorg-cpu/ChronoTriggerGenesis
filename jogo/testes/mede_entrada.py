"""Quanto cada cena demora para montar e quanta memoria sobra: python testes/mede_entrada.py PASTA rom.bin symbol.txt [saida.json]
PASTA tem o placar_m.txt do juiz (de onde sai a lista de cenas e pontos). De cada cena: quadros com a tela apagada na troca, memoria livre e maior pedaco livre (o menu precisa de um seguido),
menor pilha livre, e se a memoria ficou inteira. Reprova memoria estragada e cena que nao acende."""
import sys, re, json, subprocess, os
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]; P = Path(sys.argv[1]).resolve()
if len(sys.argv) > 5:
    lista = json.loads(sys.argv[5]); import ctypes as C; from pula import *
    import ctypes as C
    S = simb; ate_o_quarto(); H = (P / "historia.bin").read_bytes() if (P / "historia.bin").exists() else b""
    bend = int(re.search(r"^([0-9a-f]+) B _bend$", Path(sys.argv[3]).read_text(), re.M)[1], 16) & 0xFFFF
    def anda():
        a = (bend + 1) & ~1; livre = maior = 0
        while a < 0xF600 and u16(a):
            n = u16(a) & ~1
            if not u16(a) & 1: livre += n; maior = max(maior, n)
            a += n
        return livre, maior, a == 0xF5FE
    tam = core.retro_serialize_size(); base = C.create_string_buffer(tam); core.retro_serialize(base, C.c_size_t(tam))
    for c, x, y in lista:
        core.retro_unserialize(base.raw, C.c_size_t(tam)); roda(2)            # cada cena parte do mesmo estado: a que trava nao estraga a medida das outras
        for i, b in enumerate(H): poke8(S["mem"] + i, b)
        for _ in range(1500):
            if not var("saindo", u8): break                     # (cada cena parte do estado limpo: trocar no meio de uma luta automatica o jogo nunca faz)
            roda(1)
        for i in range(0xF600 + 0x20, 0xFA00, 2): poke16(i, 0xA55A)          # marca o fundo da pilha
        d = S["destino"]; poke16(d, c); poke8(d + 2, 0); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(S["saindo"], 1); escuro = 0; k = 0
        for k in range(1500):
            roda(1); b = var("brilho", u8); escuro += not b
            if var("cena_atual") == c and not var("saindo", u8) and b: break
        roda(60); p = 0
        for i in range(0xF620, 0xFA00, 2):
            if u16(i) != 0xA55A: break
            p += 2
        q0 = u32(S["vtimer"]); roda(6); print("est", json.dumps([c, x, y, escuro, *anda(), p, u32(S["vtimer"]) != q0, var("cena_atual")]), flush=True)
    os._exit(0)
o = {}
for l in (P / "placar_m.txt").read_text(encoding="utf-8", errors="replace").splitlines():
    m = re.match(r"cena (\d+) em (\d+),(\d+):", l)
    if m: o.setdefault(int(m[1]), [int(m[1]), int(m[2]), int(m[3])])
L = list(o.values()); env = dict(os.environ, CTMD_ROM=sys.argv[2], CTMD_SIMB=sys.argv[3])
fs = [subprocess.Popen([sys.executable, "-B", __file__, str(P), sys.argv[2], sys.argv[3], "-", json.dumps(L[i::4])], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=J, env=env) for i in range(4)]; r = []
for f in fs:
    t = f.communicate()[0].decode("latin1"); r += [json.loads(z[4:]) for z in t.splitlines() if z.startswith("est [")]
    if "Traceback" in t: print(t[t.index("Traceback"):][-400:])
if len(sys.argv) > 4: Path(sys.argv[4]).write_text(json.dumps(r))
v = sorted(z[3] for z in r); ruim = [z[:4] + z[6:] for z in r if not z[6] or not z[8] or z[3] > 200]; falta = sorted(set(o) - {z[0] for z in r})
os.environ["CTMD_ROM"] = sys.argv[2]
import hashlib
(J / "out/placar").mkdir(exist_ok=True); (J / "out/placar/entrada.json").write_text(json.dumps({"rom": hashlib.sha1(Path(os.environ.get("CTMD_ROM", J / "out/rom.bin")).read_bytes()).hexdigest(), "itens": {**{str(c): [False, "sem medida"] for c in o}, **{str(z[0]): [z[6] and z[8] and z[3] <= 200, f"{z[3]} quadros apagada, {z[4]} livres"] for z in r}}}))
print("est", len(L), "cenas,", len(r), "medidas; escuro em quadros: meio", v[len(v) // 2], "pior", v[-1], "| as 8 piores", [(z[0], z[3]) for z in sorted(r, key=lambda z: -z[3])[:8]])
print("est menor memoria livre", [(z[0], z[4], z[5]) for z in sorted(r, key=lambda z: z[4])[:6]], "| menor pilha livre", [(z[0], z[7]) for z in sorted(r, key=lambda z: z[7])[:4]])
print("est memoria estragada ou parada:", ruim, "| sem medida:", falta); sys.exit(bool(ruim or falta))

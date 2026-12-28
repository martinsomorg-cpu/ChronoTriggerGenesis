"""Robo que joga ao acaso, para achar travamento: entra em cada lugar das cenas, em cada momento da historia que o roteiro dela distingue, e aperta botoes sorteados (anda, fala, corre, menu, luta, sai por portas).
python -B testes/robo.py rom.bin symbol.txt PASTA_DOS_JUIZES [cenas|todas] [quadros=2400] [semente=1]     -> out/robo/robo.txt e uma foto de cada queda
PASTA_DOS_JUIZES: a de juiz_cenas (placar_m.txt diz por onde se entra; historia.bin e a memoria da historia).  CTMD_PROCESSOS diz quantos ao mesmo tempo (padrao 4).
Queda = a tela de erro (oficina.c deixa a linha dela no comeco da memoria). Parado = 900 quadros sem o jogo andar nem um passo. A mesma semente repete os mesmos botoes.  ROBO_ERRO=1 estraga um endereco de proposito: todas as jogadas tem de cair."""
import json, os, random, re, subprocess, sys, time
from pathlib import Path
J = Path(__file__).resolve().parents[1]; SAI = J / "out/robo"; sys.dont_write_bytecode = True; sys.path[:0] = [str(J / "testes"), str(J / "ferramentas")]
if len(sys.argv) > 1 and sys.argv[1] == "joga":
    os.environ.update(CTMD_ROM=sys.argv[2], CTMD_SIMB=sys.argv[3], CTMD_J=str(Path(sys.argv[2]).resolve().parent.parent)); os.chdir(J); casos, Q, SEM = json.load(open(sys.argv[4])), int(sys.argv[6]), int(sys.argv[7]); hist = Path(sys.argv[5]).read_bytes()
    from pula import *
    import testar as t_
    ate_o_quarto(); core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); b0 = C.create_string_buffer(tam); core.retro_serialize(b0, C.c_size_t(tam))
    for n, x, y, h in casos:
        core.retro_unserialize(b0, C.c_size_t(tam)); a = random.Random(f"{SEM} {n} {x} {y} {h}")
        for i, b in enumerate(hist): poke8(simb["mem"] + i, b)
        poke8(simb["mem"], h); d = simb["destino"]; poke16(d, n); poke8(d + 2, a.randrange(4)); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(simb["saindo"], 1)
        q = parado = 0; v = None; fim = ""; vistas = set(); lutas = 0; em = 0; ult = []
        while q < Q:
            if os.environ.get("ROBO_ERRO") and q > 300: poke16(simb["cena"], 0); poke16(simb["cena"] + 2, 1)      # erro de proposito: prova que o robo ve
            k = a.random(); dirs = a.choice((["UP"], ["DOWN"], ["LEFT"], ["RIGHT"], ["UP", "RIGHT"], ["DOWN", "LEFT"])); passos = a.randrange(6, 70)
            b = dirs + (["B"] if a.random() < .4 else []) if k < .55 else ["A"] if k < .85 else list(a.choice((("C",), ("C",), ("B",), ("START",), ("START", "A"), ("START", "B"))))  if k < .93 else []
            if b and b[0] in ("A", "C", "START"): passos = 3
            roda(passos, *b); roda(a.randrange(1, 8)); q += passos + 4; ult = (ult + [f"{'+'.join(b) or '-'}*{passos}"])[-12:]
            if bytes(u8(i) for i in range(5)) == b"CTMD ": fim = "QUEDA " + bytes(u8(i) for i in range(48)).split(b"\0")[0].decode("latin1"); break
            z = (var("quadros_jogo", u32), var("cena_atual"), var("saindo", u8)); parado = 0 if z != v else parado + passos + 4; v = z; vistas.add(z[1]); e = var("em_batalha", u8); lutas += e and not em; em = e
            if parado > 900 and not var("menu_aberto", u8): fim = "PARADO"; break
        if fim: t_.foto().convert("RGB").save(SAI / f"{n}_{x}_{y}_{h:02X}.png")
        print("est", json.dumps([n, x, y, h, q, fim, len(vistas), int(lutas), ult if fim else []]), flush=True)
    os._exit(0)
rom, sim, P = sys.argv[1], sys.argv[2], Path(sys.argv[3]); op = dict(a.split("=") for a in sys.argv[4:] if "=" in a); quais = next((a for a in sys.argv[4:] if "=" not in a), "todas"); SAI.mkdir(parents=True, exist_ok=True); t0 = time.time()
from rom import Cena, Roteiro
quer = None if quais == "todas" else {int(c) for c in quais.split(",")}; T = []; momentos = {}
for l in open(P / "placar_m.txt", encoding="utf8"):
    m = re.search(r"cena (\d+) em (\d+),(\d+)", l)
    if not m or "sem entrada" in l or (quer and int(m[1]) not in quer): continue
    n, x, y = map(int, m.groups()); T.append((n, x, y))
    if n not in momentos: momentos[n] = sorted({0} | {i[1] for i in Roteiro(Cena(n).roteiro).cmd.values() if i[0] == 0x18})
hb = (P / "historia.bin").read_bytes()[0]; vez = {}; casos = []
for n, x, y in T: k = vez[n] = vez.get(n, -1) + 1; M = momentos[n]; casos.append((n, x, y, M[k % len(M)] if k else hb))
for n, M in momentos.items():                               # os momentos que os lugares nao cobriram
    ja = {c[3] for c in casos if c[0] == n}; p = [c for c in casos if c[0] == n][0]; casos += [(n, p[1], p[2], h) for h in M if h not in ja]
K = int(os.environ.get("CTMD_PROCESSOS", 4)); procs = []
for k in range(K):
    f = SAI / f"casos_{k}.json"; f.write_text(json.dumps(casos[k::K])); procs.append(subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()), "joga", rom, sim, str(f), str(P / "historia.bin"), op.get("quadros", "2400"), op.get("semente", "1")], stdout=open(SAI / f"saida_{k}.txt", "w"), stderr=subprocess.STDOUT))
for p in procs: p.wait()
R = [json.loads(l[4:]) for k in range(K) for l in open(SAI / f"saida_{k}.txt", errors="replace") if l.startswith("est [")]; ruim = [r for r in R if r[5]]
L = [f"{len(R)} de {len(casos)} jogadas em {len({r[0] for r in R})} cenas, {sum(r[4] for r in R) // 3600} minutos de jogo, {sum(r[7] for r in R)} lutas: {sum(r[5].startswith('QUEDA') for r in R)} quedas, {sum(r[5] == 'PARADO' for r in R)} paradas | {time.time() - t0:.0f} s"] + [f"cena {r[0]} em {r[1]},{r[2]} historia {r[3]:02X} quadro {r[4]}: {r[5]} | {' '.join(r[8])}" for r in ruim]
(SAI / "robo.txt").write_text("\n".join(L) + "\n", encoding="utf8"); print("\n".join(l[:200] for l in L[:40])); sys.exit(bool(ruim) or len(R) < len(casos))

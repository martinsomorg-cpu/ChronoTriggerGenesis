"""Musica e efeitos sonoros de cada cena, em cada momento da historia, contra o SNES: que musica toca, quando troca, e que efeitos a cena pede.  26/12/2026
python juiz_musica.py PASTA rom.bin symbol.txt [cenas]      (PASTA com o historia.bin do juiz_cenas.py)  -> musica.txt e musica.json (placar para a trava: {cena: [passou, texto]})
SNES: o pedido que o jogo deixa em 7E:1E00 (comando, numero, volume, lado), lido a cada quadro; o mesmo efeito pedido duas vezes seguidas conta uma. Nosso: 'tocando' e o ultimo efeito pedido (som.c)."""
import os, sys, json, subprocess, time, ctypes as C
from pathlib import Path
J = Path(os.environ.setdefault("CTMD_J", str(Path(sys.argv[2]).resolve().parent.parent) if len(sys.argv) > 2 and sys.argv[2].endswith(".bin") and (Path(sys.argv[2]).resolve().parent.parent / "testes").is_dir() else str(__import__('pathlib').Path(__file__).resolve().parents[2])));      # a pasta da ROM medida: a lista de cenas tem de ser a dela (26/12/2026: vinha sempre da auditoria e acusava cenas que a ROM nao tem)
sys.dont_write_bytecode = True; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]
LIM, CADA = int(os.environ.get("LIM", 900)), 1
botao = lambda q: ["A"] if q % 24 < 2 and q > 40 else []
def acende(foto, passo, pronto):                   # o relogio dos dois comeca quando a tela da cena nova acende: carregar leva tempos diferentes
    claro = lambda: max(foto().convert("L").resize((16, 14)).getdata()) > 12
    for _ in range(300):
        if not claro(): break
        passo()
    for _ in range(300):
        if pronto() and claro(): break
        passo()
# quarto numero: 7E:29AE, a musica que o jogo guarda como a atual (C0:1B53 e o comando EA); 0 = silencio. quinto: na luta (a memoria dos personagens zera)
if len(sys.argv) > 4 and sys.argv[1] == "s":
    from entra_snes import *
    P = Path(sys.argv[2]); H = (P / "historia.bin").read_bytes()
    for n, x, y, h, nob in json.loads(sys.argv[3]):
        velho = Path.read_bytes
        def troca(a):
            r = bytearray(velho(a))
            if a.suffix == '.sfc':
                for p in range(SAIDAS + u16(SAIDAS + 10), SAIDAS + u16(SAIDAS + 12), 7): r[p + 3:p + 7] = bytes([n & 255, n >> 8 | 2, x, y])
            return bytes(r)
        Path.read_bytes = troca; o = passeio.Passeio('feira'); Path.read_bytes = velho
        for i, v in enumerate(H): C.c_uint8.from_address(o.ram + 0x10000 + i).value = v
        C.c_uint8.from_address(o.ram + 0x10000).value = h
        r0 = []; le3 = lambda: [0 if not i and o.u8(0x1E00) >= 0x80 else o.u8(0x1E01 + i) for i in range(3)] + [o.u8(0x29AE) % 255, int(not any(o.u16(0x1800 + 2 * i) or o.u16(0x1880 + 2 * i) for i in range(nob)))]
        for _ in range(400):
            if o.u16(0x100) == n and (n != 5 or _ > 10 and max(o.foto().convert('L').resize((16, 14)).getdata()) < 4): break      # a 5 e a cena de partida: so vale quando ela escurece e carrega de novo (no quadro 0 a foto ainda e preta)
            o.roda(1, 'DOWN'); r0.append(le3())
        else: continue
        acende(o.foto, lambda: (o.roda(1), r0.append(le3())), lambda: o.u16(0x100) == n); r = []
        for q in range(LIM):
            if q > 60 and o.u16(0x100) != n: break
            if q % CADA == 0: r.append(le3())
            o.roda(1, *botao(q))
        (P / f"mus_s_{n}_{h}.json").write_text(json.dumps([q, o.u16(0x100), r, r0]))
    sys.exit()
if len(sys.argv) > 4 and sys.argv[1] == "m":
    P = Path(sys.argv[2]); from pula import *
    S = simb; ate_o_quarto(); core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); b0 = C.create_string_buffer(tam); core.retro_serialize(b0, C.c_size_t(tam)); H = (P / "historia.bin").read_bytes(); core.retro_unserialize.restype = C.c_bool
    K = json.loads(sys.argv[4])                                    # onde cada campo mora no Objeto
    for n, x, y, h, nob in json.loads(sys.argv[3]):
        core.retro_unserialize(b0, C.c_size_t(tam)); d = S["destino"]; quarto = [var("tocando", u8), var("ef_vezes", u16)]
        for i, b in enumerate(H): poke8(S["mem"] + i, b)
        poke8(S["mem"], h); poke16(d, n); poke8(d + 2, 1); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(S["saindo"], 1); roda(2)
        import testar as t_; acende(t_.foto, lambda: roda(1), lambda: var("cena_atual") == n and not var("saindo", u8))
        if var("cena_atual") != n: continue
        r = []
        for q in range(LIM):
            if q > 60 and (var("cena_atual") != n or var("saindo", u8)): break
            r.append([var("tocando", u8), var("ef_ultimo", u16), var("ef_vezes", u16), int(var("em_batalha", u8) != 0)])
            roda(1, *botao(q))
        (P / f"mus_m_{n}_{h}.json").write_text(json.dumps([q, var("cena_atual"), r, quarto]))
    sys.exit()
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from cenas_feitas import GRUPOS
from rom import ROM, CENAS, Cena, Roteiro
P = Path(sys.argv[1]).resolve(); t0 = time.time(); env = dict(os.environ, CTMD_ROM=sys.argv[2], CTMD_SIMB=sys.argv[3]); T = []; RT = {}
for n in ([int(c) for c in sys.argv[4].split(",")] if len(sys.argv) > 4 else [n for g in GRUPOS for n in g]):
    c = Cena(n); z = c.prop; H, W = z.shape[:2]; h = ROM[CENAS + n * 14:][:14]; r = RT[n] = Roteiro(c.roteiro)
    L = [(x, y) for y in range(H) for x in range(W) if z[y, x, 2] & 3 and not z[y, x, 2] & 4 and h[10] <= x <= h[12] and h[11] <= y <= h[13]]
    if not L: continue
    m = sorted({0} | {i[1] for i in r.cmd.values() if i[0] == 0x18})                 # momentos da historia: um em cada intervalo
    T += [(n, *L[len(L) // 2], v, r.n) for v in m]
print("cenas", len(RT), "casos", len(T), flush=True)
if not os.environ.get("SO_JULGA"):
    K = json.loads(os.environ.get("CAMPOS", '{"visivel": 7, "dir": 8, "anim": 28}'))
    for f in P.glob("mus_[sm]_*.json"):
        if len(sys.argv) <= 4 or int(f.stem.split("_")[2]) in RT: f.unlink()
    r_ = lambda a: subprocess.run([sys.executable, "-B", __file__, a[0], str(P), json.dumps(a[1]), json.dumps(K)], stdout=open(P / f"mus_saida_{a[0]}{a[2]}.txt", "w"), stderr=subprocess.STDOUT, env=env, cwd=J)
    with ThreadPoolExecutor(8) as ex: list(ex.map(r_, [(l, T[k::4], k) for k in range(4) for l in "sm"]))
def muda(r): return [(i, v) for i, v in enumerate(r) if not i or v != r[i - 1]]
casos, placar = [], {}
for n, x, y, h, nob in T:
    a, b = P / f"mus_s_{n}_{h}.json", P / f"mus_m_{n}_{h}.json"
    if not a.exists() or not b.exists(): casos.append((n, h, "sem medida")); continue
    qa, ca, A, A0 = json.loads(a.read_text()); qb, cb, B, *QT = json.loads(b.read_text()); m_q, v_q = QT[0] if QT else (15, -1);        # a musica e a conta de efeitos com que o nosso saiu do quarto (27/12, 10h: o comeco pela 271 deixa outra musica e outro efeito)
    L = min(len(A), len(B)); e = []
    la = next((i for i, v in enumerate(A) if i > 5 and v[4] and not A[i - 1][4]), None); lb = next((i for i, v in enumerate(B) if v[3]), None)
    if la is not None or lb is not None: A, B = A[:la], B[:lb]; L = min(len(A), len(B))          # a luta tem conferidor proprio
    ms = [v[3] for v in A[:L]]; mb = [v[0] for v in B[:L]]; eb = {B[i][1] & 255 for i in range(1, L) if B[i][2] != B[i - 1][2]} - {0, 255}; eb |= {B[0][1] & 255} - {0, 255} if B and B[0][1] < 256 and B[0][2] != v_q else set()          # o que foi pedido antes de a tela acender (o 325 e o ultimo do quarto)
    P0 = A0[0][3] if A0 else 6; E_MUSICA = lambda v: v[0] == v[3] and v[2] < 0x40 and v[0] not in eb
    if ROM[CENAS + n * 14] & 0x80: mb = [P0 if v == m_q and ms[i] == P0 else v for i, v in enumerate(mb)]   # a cena mantem a musica de antes, e cada console chegou com a sua (a do quarto aqui)
    dif = [i for i in range(L) if ms[i] != mb[i]]
    if len(dif) > 45: e.append(f"musica: SNES {sorted({ms[i] for i in dif})} nossa {sorted({mb[i] for i in dif})} em {100 * len(dif) // L}% do tempo, desde o quadro {dif[0]}")
    es = {v[0] for i, v in muda(A0 + A[:L]) if i and not E_MUSICA(v) and v[2] >= 0x40 and v[0] not in (0, 255)}
    if es - eb: e.append(f"efeito que falta: {sorted(es - eb)}")
    baixo = {v[0] for i, v in muda(A0 + A[:L])}                                  # pedidos la com volume baixo tambem contam: nao sao 'a mais' (27/12/2026)
    if eb - es - baixo: e.append(f"(a conferir) efeito a mais: {sorted(eb - es - baixo)}")
    casos.append((n, h, "; ".join(e)))
for n in RT: r = [f"{h:02X}: {t}" for m, h, t in casos if m == n and t]; placar[str(n)] = [all(t.split(': ', 1)[1].startswith('(a conferir)') for t in r), " | ".join(r)[:300]]
import hashlib
(P / "musica.json").write_text(json.dumps({"rom": hashlib.sha1(Path(sys.argv[2]).read_bytes()).hexdigest(), "itens": placar}))
R = f"{len(casos)} casos em {len(RT)} cenas: {sum(not t for *_, t in casos)} iguais; cenas com musica diferente {len({n for n, h, t in casos if 'musica:' in t})}, com efeito faltando {len({n for n, h, t in casos if 'falta:' in t})}, com efeito a mais {len({n for n, h, t in casos if 'a mais' in t})}, sem medida {sum(t == 'sem medida' for *_, t in casos)} | {time.time() - t0:.0f} s"
(P / "musica.txt").write_text(R + "\n" + "\n".join(f"cena {n} historia {h:02X}: {t}" for n, h, t in casos if t), encoding="utf8"); print(R)

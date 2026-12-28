"""Cena jogada ate o fim, apertando A nos dois consoles, em cada momento da historia que o roteiro dela distingue (comando 18).  26/12/2026
python juiz_fim.py PASTA rom.bin symbol.txt [cenas]      (PASTA com o historia.bin do juiz_cenas.py)  -> fim.txt (e fim_s*.json, fim_m*.json); SO_JULGA=1 so compara
Guarda a cada 2 quadros: lugar, direcao, animacao e se aparece, de cada personagem; e quando cada fala abre. Compara com o tempo acertado pelas falas."""
import os, sys, json, subprocess, time, ctypes as C
from pathlib import Path
J = Path(os.environ.setdefault("CTMD_J", str(Path(sys.argv[2]).resolve().parent.parent) if len(sys.argv) > 2 and sys.argv[2].endswith(".bin") and (Path(sys.argv[2]).resolve().parent.parent / "testes").is_dir() else str(__import__('pathlib').Path(__file__).resolve().parents[2])));      # a pasta da ROM medida: a lista de cenas tem de ser a dela (26/12/2026: vinha sempre da auditoria e acusava cenas que a ROM nao tem)
sys.dont_write_bytecode = True; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]
LIM, CADA = int(os.environ.get("LIM", 1800)), 2
FILME = int(os.environ.get("FILME", 0))            # a cada quantos quadros guardar a tela (juiz_filme.py compara): 0 = so lugares e falas
def grupo_de(n):                                   # quem entra na cena: so o Crono; se o roteiro nao carrega o Crono (depois que ele morre), ou com GRUPO=3, os tres primeiros que ele carrega
    from rom import Cena, Roteiro
    tem = {i[0] for i in Roteiro(Cena(n).roteiro).cmd.values()}; g = [i for i, c in enumerate((0x57, 0x5C, 0x62, 0x6A, 0x68, 0x6C, 0x6D)) if c in tem]
    return (g or [0])[:3] if os.environ.get("GRUPO") == "3" or g and g[0] else [0]
def cola(r, bruto, sem): return r[-1][0] if 0 < sem < 3 and r and r[-1][0] & 1 else bruto      # fala que vem logo depois da outra: o SNES deixa 0 ou 1 quadro fechado entre as duas e o nosso 1, e a amostra de 2 em 2 ora via, ora nao (80, 28/12). Ate 2 quadros nao conta, nos dois (com 6 juntava falas separadas)
def quadro(foto): return foto().convert("RGB").crop((0, 0, 256, 224)).resize((64, 56), 4).tobytes()
def guarda_filme(P, l, n, h, F):
    if FILME: import numpy as np; np.savez_compressed(P / f"filme_{l}_{n}_{h}.npz", np.frombuffer(b"".join(F), np.uint8).reshape(-1, 56, 64, 3))
botao = lambda q: ["A"] if q % 24 < 2 and q > 40 else []
def acende(foto, passo, pronto):                   # o relogio dos dois comeca quando a tela da cena nova acende: carregar leva tempos diferentes
    def claro(): f = list(foto().convert("L").resize((16, 14)).getdata()); return sum(f) > 5 * len(f) or max(f) > 60      # so conta como acesa a tela que se ve: com o limite antigo (12) um resto quase preto acertava os relogios em momentos diferentes (90 a 93, 240, 433, 460)
    for _ in range(300):
        if not claro(): break
        passo()
    for _ in range(1000):
        if pronto() and claro(): break
        passo()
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
        g_ = grupo_de(n)
        if g_ != [0]:
            for i, v in enumerate(g_ + [0x80] * (3 - len(g_))): C.c_uint8.from_address(o.ram + 0x2980 + i).value = v
        for _ in range(400):
            if o.u16(0x100) == n and (n != 5 or _ > 10 and max(o.foto().convert('L').resize((16, 14)).getdata()) < 4): break      # a 5 e a cena de partida: so vale quando ela escurece e carrega de novo (no quadro 0 a foto ainda e preta)
            o.roda(1, 'DOWN')
        else: continue
        acende(o.foto, lambda: o.roda(1), lambda: o.u16(0x100) == n); r = []; F = []; Fi = []
        q = -1; vida = o.u8(0x153); igual = 0; corte = None; carga = 0; sem = 9      # $0153 troca a cada quadro da cena; quando a musica nova sobe para o chip de som o SNES para uns 48 quadros, e o nosso nao: essa parada sai da conta
        while q + 1 < LIM:
            q += 1
            if o.u8(0x153) == vida:
                igual += 1
                if igual == 1: corte = q, len(r), len(F)
            else:
                if 12 <= igual <= 120: carga += igual; q = corte[0]; del r[corte[1]:]; del F[corte[2]:]
                igual = 0
            vida = o.u8(0x153)
            if q > 60 and o.u16(0x100) != n: break
            sem = 0 if o.u8(0x129) else sem + 1
            if q % CADA == 0: r.append([cola(r, int(o.u8(0x129) != 0) | (((o.u8(0x126) & 3) << 2 | o.u8(0x12E) >> 1 << 4) if o.u8(0x129) and o.u8(0x126) else 0), sem)] + [(o.u16(0x1800 + 2 * i) // 16, o.u16(0x1880 + 2 * i) // 16, o.u8(0x1600 + 2 * i) & 3, o.u8(0x1680 + 2 * i), int(0 < o.u8(0x1A81 + 2 * i) < 0x80 and o.u8(0x1100 + 2 * i) < 7)) for i in range(nob)])
            if os.environ.get("FILA"):       # quantos roteiros ficaram para o quadro seguinte ($0174: fila do C0:5A46) e o facho do FE (gancho 6)
                pts = [o.u8(0x361 + 2 * i) for i in range(4)]
                Fi.append((o.u8(0x139), C.c_uint8.from_address(o.ram + 0x11CE8).value, max(pts) - min(pts), (o.u8(0x175) < 0x80) + sum(o.u8(0x1080 + 2 * i) < 0x80 for i in range(C.c_uint8.from_address(o.ram + 0x12000).value)) if o.u8(0x175) < 0x80 else 0, C.c_uint8.from_address(o.ram + 0x12000).value))
            if FILME and q % FILME == 0: F.append(quadro(o.foto))
            o.roda(1, *(botao(q) if not 12 <= igual <= 120 else ()))
        if os.environ.get("FILA"): (P / f"fila_{n}_{h}.json").write_text(json.dumps(Fi))
        guarda_filme(P, "s", n, h, F); (P / f"fim_s_{n}_{h}.json").write_text(json.dumps([q, o.u16(0x100), r]))
    sys.exit()
if len(sys.argv) > 4 and sys.argv[1] == "m":
    P = Path(sys.argv[2]); from pula import *
    S = simb; ate_o_quarto(); core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); b0 = C.create_string_buffer(tam); core.retro_serialize(b0, C.c_size_t(tam)); H = (P / "historia.bin").read_bytes(); core.retro_unserialize.restype = C.c_bool
    K = json.loads(sys.argv[4])                                    # onde cada campo mora no Objeto
    for n, x, y, h, nob in json.loads(sys.argv[3]):
        core.retro_unserialize(b0, C.c_size_t(tam)); d = S["destino"]
        for i, b in enumerate(H): poke8(S["mem"] + i, b)
        g_ = grupo_de(n)
        if g_ != [0]:
            for i, v in enumerate(g_ + [255] * (3 - len(g_))): poke8(S["grupo"] + i, v)
        poke8(S["mem"], h); poke16(d, n); poke8(d + 2, 1); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(S["saindo"], 1); roda(2)
        import testar as t_; acende(t_.foto, lambda: roda(1), lambda: var("cena_atual") == n and not var("saindo", u8))
        if var("cena_atual") != n: continue
        r = []; F = []; sem = 9; O, T = S["obj"], var("tam_obj")
        for q in range(LIM):
            if q > 60 and (var("cena_atual") != n or var("saindo", u8)): break
            sem = 0 if var("fala_estado", u8) else sem + 1
            if q % CADA == 0: r.append([cola(r, int(var("fala_estado", u8) != 0) | 2 * int(var("em_batalha", u8) != 0) | ((2 - u8(S["caixa_no_alto"])) << 2 | u8(S["caixa_quem"]) << 4 if var("fala_estado", u8) else 0), sem)] + [(s16(b) // 16, s16(b + 2) // 16, u8(b + K["dir"]) & 3, u8(b + K["anim"]), int(u8(b + K["visivel"]) != 0 and u8(b + 6) < 7)) for b in (O + T * i for i in range(nob))])
            if FILME and q % FILME == 0: F.append(quadro(t_.foto))
            roda(1, *botao(q))
        guarda_filme(P, "m", n, h, F); (P / f"fim_m_{n}_{h}.json").write_text(json.dumps([q, var("cena_atual"), r]))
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
    for f in P.glob("fim_[sm]_*.json"):
        if len(sys.argv) <= 4 or int(f.stem.split("_")[2]) in RT: f.unlink()
    r_ = lambda a: subprocess.run([sys.executable, "-B", __file__, a[0], str(P), json.dumps(a[1]), json.dumps(K)], stdout=open(P / f"fim_saida_{a[0]}{a[2]}.txt", "w"), stderr=subprocess.STDOUT, env=env, cwd=J)
    with ThreadPoolExecutor(8) as ex: list(ex.map(r_, [(l, T[k::4], k) for k in range(4) for l in os.environ.get("LADOS", "sm")]))
def falas(r): return [i for i in range(1, len(r)) if r[i][0] & 1 and not r[i - 1][0] & 1]
LD = [0, 0, 0]; sai, tot, N = [], [0, 0], {"dura": 0, "falas": 0, "gente": 0, "sem": 0, "igual": 0, "luta": 0}
JAN = 12                                                                            # 24 quadros para cada lado
for n, x, y, h, nob in T:
    a, b = P / f"fim_s_{n}_{h}.json", P / f"fim_m_{n}_{h}.json"
    if not a.exists() or not b.exists(): N["sem"] += 1; sai.append((9e9, f"cena {n} historia {h:02X}: sem medida ({'SNES' if not a.exists() else 'nossa'})")); continue
    (qa, ca, A), (qb, cb, B) = json.loads(a.read_text()), json.loads(b.read_text()); fa, fb = falas(A), falas(B); e = []
    # a nossa marca liga no pedido e a do SNES ao zerar a memoria, 72 quadros depois (medido em 30 casos, 26 entre 58 e 82); se a luta guarda a musica (bit 7 do segundo byte do D8) nao ha a parada de 48 quadros para carregar a nova, e sao 24 a 30 (13 casos)
    # na luta o SNES reaproveita a memoria dos personagens (tudo zero): compara ate ela comecar, e so se comecou nos dois
    la = next((i for i, q in enumerate(A) if i > 5 and not any(any(v) for v in q[1:]) and any(any(v) for v in A[i - 1][1:])), None); lb = next((i for i, q in enumerate(B) if q[0] & 2), None)
    if (la is None) != (lb is None): e.append(f"luta: SNES {'nao' if la is None else f'em {2 * la}'}, nossa {'nao' if lb is None else f'em {2 * lb}'}"); N["luta"] += 1
    elif la is not None and min(abs(la - lb - 36), abs(la - lb - 13)) > max(20, .05 * la): e.append(f"luta comeca em {2 * la} x {2 * lb} quadros"); N["luta"] += 1
    if la is not None or lb is not None: A, B = A[:la], B[:lb]; qa = qb = LIM; fa = [i for i in fa if i < len(A)]; fb = [i for i in fb if i < len(B)]
    if (qa < LIM) != (qb < LIM): e.append(f"sai da cena: SNES {'nao' if qa >= LIM else f'em {qa} para {ca & 0x1FF}'}, nossa {'nao' if qb >= LIM else f'em {qb}'}"); N["dura"] += 1
    elif qa < LIM and abs(qa - qb) > max(40, .05 * qa): e.append(f"dura {qa} x {qb} quadros"); N["dura"] += 1
    if len(fa) != len(fb) and abs(len(fa) - len(fb)) > (qa >= LIM): e.append(f"falas {len(fa)} x {len(fb)}"); N["falas"] += 1
    if len(fa) == len(fb):                              # a HORA de cada fala, contada do fim da anterior: contar so quantas sao escondia fala 180 quadros adiantada (80, 27/12)
        def espera(r, f): return [2 * (x - (next((j for j in range(f[i - 1], x) if not r[j][0] & 1), x) if i else 0)) for i, x in enumerate(f)]
        ho = [(i + 1, x, y) for i, (x, y) in enumerate(zip(espera(A, fa), espera(B, fb))) if abs(x - y) > max(16, .12 * x)]
        if ho: e.append("hora da fala " + ", ".join(f"{i}: SNES {x}, nossa {y}" for i, x, y in ho[:4])); N["hora"] = N.get("hora", 0) + 1
    def lado(r, i):                                    # 1 = em cima, 2 = embaixo; e quem fala. Vale o ultimo valor com a caixa aberta: nos primeiros quadros ainda esta o da fala anterior
        v = None
        for q in r[i:i + 40]:
            if not q[0] & 1: break
            if q[0] & 12: v = (q[0] >> 2 & 3, q[0] >> 4)
        return v
    for i, (x_, y_) in enumerate(zip(fa, fb)):
        p_, q_ = lado(A, x_), lado(B, y_)
        if not (p_ and q_): continue
        if not any(z[p_[1] + 1][4] for z in A[:x_ + 8] if len(z) > p_[1] + 1): LD[2] += p_[0] != q_[0]; continue      # quem nunca apareceu: no SNES vale o resto de memoria da tela anterior ($0A80 nunca e limpo), que muda com o caminho de quem joga
        LD[0] += 1; LD[1] += p_[0] != q_[0]; p_[0] != q_[0] and e.append(f"caixa da fala {i + 1}: SNES {'em cima' if p_[0] == 1 else 'embaixo'} (obj {p_[1]}), nossa {'em cima' if q_[0] == 1 else 'embaixo'} (obj {q_[1]}), no quadro {2 * x_}")
    k = min(len(fa), len(fb)); xa, xb = [0] + fa[:k] + [len(A)], [0] + fb[:k] + [len(fb) and len(B) or len(B)]
    if k: xa[-1] = fa[k - 1] + min(len(A) - fa[k - 1], len(B) - fb[k - 1]); xb[-1] = fb[k - 1] + xa[-1] - fa[k - 1]
    else: xa[-1] = xb[-1] = min(len(A), len(B))
    t = np.arange(5, max(31, xa[-1])); u = np.interp(t, xa, xb).astype(int); ruins = 0
    sorteio = {i for i in range(nob)} if any(c[0] == 0x7F for c in RT[n].cmd.values()) else set()
    for i in range(nob):                               # 33: pose de quem espera, sorteada nos dois (C0:A1E9; 249 cenas la, 252 aqui)
        PA = np.array([q[i + 1] for q in A]); PB = np.array([q[i + 1] for q in B]); PA[PA[:, 3] == 33, 3] = 0; PB[PB[:, 3] == 33, 3] = 0; PA[:, :2] = np.where(PA[:, :2] >= 2048, PA[:, :2] - 4096, PA[:, :2]); s = PA[np.minimum(t, len(PA) - 1)]; ok = np.zeros((4, len(t)), bool)
        fora = lambda M: ((M[:, 1] <= -16) | (M[:, 0] <= -16)).all() or not M[:, 4].any()
        if fora(s) and fora(PB): continue                                               # guardado fora da cena, ou nunca aparece, nos dois
        for w in range(-JAN, JAN + 1):
            m = PB[np.clip(u + w, 0, len(PB) - 1)]; v = m[:, 4] == s[:, 4]; p = np.abs(m[:, :2] - s[:, :2]).max(1) <= 4; dd = m[:, 2] == s[:, 2]; an = m[:, 3] == s[:, 3]; nv = s[:, 4] == 0
            ok |= np.stack([v, v & (p | nv), v & (p & dd | nv), v & (p & dd & an | nv)])
        tot[0] += 1; r = 100 * (1 - ok.mean(1))
        if r[3] > 8:
            j = next(c for c in range(4) if r[c] > 8 or c == 3); q = int(np.argmax(~ok[j])); w = PB[min(u[q], len(PB) - 1)]; ruins += 1
            e.append(f"obj {i}: {('aparece', 'lugar', 'direcao', 'animacao')[j]} difere em {r[j]:.0f}% do tempo, desde o quadro {2 * t[q]}: SNES {s[q].tolist()} nossa {w.tolist()}" + (" (cena com sorteio)" if sorteio else ""))
        else: tot[1] += 1
    N["gente"] += ruins > 0; N["igual"] += not e
    if e: sai.append((len(e), f"cena {n} historia {h:02X} ({qa} x {qb} quadros, falas {len(fa)} x {len(fb)}): " + "; ".join(e)))
cab = f"{len(T)} casos em {len(RT)} cenas: {N['igual']} iguais, {N['sem']} sem medida | duracao ou saida diferente {N['dura']}, falas {N['falas']}, hora da fala {N.get('hora', 0)}, luta diferente {N['luta']}, gente {N['gente']} | personagens iguais {tot[1]} de {tot[0]} | caixas de fala do lado certo {LD[0] - LD[1]} de {LD[0]} (e {LD[2]} de quem nunca aparece, que no SNES dependem da tela anterior) | {time.time() - t0:.0f} s"
import re                                                                           # a mesma diferenca em varios momentos da historia vira uma linha so
G = {}
for _, l in sai:
    m = re.match(r"cena (\d+) historia (\w+)", l)
    for i, k, pc, q, s_, n_ in re.findall(r"obj (\d+): (\w+) difere em (\d+)% do tempo, desde o quadro (\d+): SNES (\[.*?\]) nossa (\[.*?\])", l): G.setdefault((k, int(m[1]), int(i)), []).append((m[2], pc, q, s_, n_))
gr = [f"{k}: cena {c} obj {i}, historia {','.join(x[0] for x in v)}: {v[0][1]}% do tempo, desde o quadro {v[0][2]}: SNES {v[0][3]} nossa {v[0][4]}" for (k, c, i), v in sorted(G.items())]
(P / "fim.txt").write_text(cab + "\n\nPor personagem [x, y, direcao, animacao, aparece]\n" + "\n".join(gr) + "\n\nPor caso\n" + "\n".join(s for _, s in sai), encoding="utf-8"); print(cab); print("diferencas por personagem:", len(gr))

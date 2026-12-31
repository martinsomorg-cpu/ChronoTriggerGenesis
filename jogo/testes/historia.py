"""Robo da historia: joga do comeco, capitulo por capitulo, no SNES e no nosso, com os mesmos planos, e acusa onde o jogo nao deixa continuar.
python -B testes/historia.py s|m PASTA DE ATE        (planos em testes/historia_planos.py; CTMD_ROM e CTMD_SIMB escolhem a ROM)
Cada plano termina quando a historia (7F:0000) ou a cena chega onde devia. Guarda o estado e a memoria da historia de cada um: PASTA/s_N.sta, m_N.sta, s_N.json, m_N.json, fotos em s_N_*.png.
O robo acha o caminho sozinho pelo chao da ROM, aprende onde nao passa, le as falas com A e luta com A (o HP do grupo e reposto nos dois: o que se confere e a historia, nao a dificuldade)."""
import sys, os, re, json, time, functools, subprocess, ctypes as C
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
J = Path(__file__).resolve().parents[1]; os.chdir(J); sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]; sys.dont_write_bytecode = True
L, P, DE, ATE = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); P.mkdir(parents=True, exist_ok=True); sys.argv = ["x", "nada", "-"]
T0 = time.time(); LIMITE = float(os.environ.get("LIMITE", 85))
class Emperrou(Exception): pass


if L == "s":
    from passeio import Passeio
    o = Passeio("fim_nome")
    def poe(a, v): C.c_uint8.from_address(o.ram + a).value = v & 255
    roda_, foto, cena, mem, mundo = o.roda, o.foto, (lambda: o.u16(0x100) & 0x1FF), o.mem, (lambda: (o.u16(0x283), o.u16(0x285)))
    def lider(): return next((k for k in range(1, 60) if o.u8(0x1100 + 2 * k) == 0), 1)
    def obj(i): return o.u16(0x1800 + 2 * i) / 16, o.u16(0x1880 + 2 * i) / 16
    tipo = lambda i: o.u8(0x1100 + 2 * i) if o.u8(0x1A81 + 2 * i) & 127 else 255
    fala = lambda: o.u8(0x129) != 0
    luta = lambda: o.u8(0x1100) in () or (o.u8(0x96F5) == 1 and o.u16(0x1E00) & 0 == 0 and em_luta_s())
    def em_luta_s(): return o.u8(0x1D0C) != 0 and o.pos(lider()) == (0.0, 0.0)
    solto = lambda: cena() not in (0, 108) and o.u8(0x11F) != 0 and o.u8(0x162) == 0 and o.u8(0x129) == 0 and (o.u8(0x119) == 15 or o.u8(0x117) > 127 and o.u8(0x119) > 1)
    def cura():
        for k in range(3):
            for a, v in ((0x5E30, 999), (0x5E32, 999)): poe(a + 0x80 * k, v); poe(a + 1 + 0x80 * k, v >> 8)
    grupo = lambda: [o.u8(0x2980 + i) for i in range(3)]; ouro = lambda: o.u8(0x2C53) | o.u8(0x2C54) << 8 | o.u8(0x2C55) << 16
    itens = lambda: sorted((o.u8(0x2400 + i), o.u8(0x2500 + i)) for i in range(256) if o.u8(0x2400 + i))
    salva = lambda f: Path(f).write_bytes(o.estado()); carrega = lambda f: o.restaura(Path(f).read_bytes())
    luz = lambda: o.u8(0x119); andar = lambda: o.u8(0x155) or 1
else:
    from luta import *
    import testar as t, md_estado, luta as _l
    MAPA[:] = [(int(a, 16), int(b, 16), r, int(d), int(c, 16)) for a, b, r, d, c in re.findall(r'\(a\) >= (0x[0-9A-F]+) && \(a\) < (0x[0-9A-F]+) \? (RM|RF) - (-?\d+) \+ (0x[0-9A-F]+)', _l._m)]
    poe = None; foto, mem = t.foto, (lambda i: u8(simb["mem"] + i)); roda_ = t.roda; cena = lambda: var("cena_atual") & 0x1FF; mundo = lambda: (var("mundo_x"), var("mundo_y"))
    lider = lambda: var("lider", u8)
    def obj(i): a = simb["obj"] + i * var("tam_obj"); return t.s16(a) / 16, t.s16(a + 2) / 16
    def tipo(i): a = simb["obj"] + i * var("tam_obj"); return u8(a + 6) if i < var("n_obj", u8) and u8(a + 84) else 255
    fala = lambda: var("fala_estado", u8) != 0; luta = lambda: var("em_batalha", u8) != 0
    solto = lambda: bool(var("explora", u8)) and not var("fala_estado", u8) and not var("saindo", u8) and not var("menu_aberto", u8) and var("lider", u8) != 255 and var("brilho", u8) == 15
    B_ = {}
    def onde8(a):
        for i, f, r, d, c in MAPA:
            if i <= a < f:
                if r not in B_: B_[r] = (u32(S_("regras_base")) if r == "RM" else S_("regras_fica") + 609)
                return B_[r] - d + c - a
    def cura():
        B_.clear()
        for k in range(3):
            for a, v in ((0x5E30, 999), (0x5E32, 999)): poke8(onde8(a + 0x80 * k) & 0xFFFF, v & 255); poke8(onde8(a + 1 + 0x80 * k) & 0xFFFF, v >> 8)
    grupo = lambda: [u8(simb["grupo"] + i) for i in range(3)]; ouro = lambda: var("ouro", u32)
    itens = lambda: sorted((u8(simb["item_num"] + i), u8(simb["item_qtd"] + i)) for i in range(256) if u8(simb["item_num"] + i))
    luz = lambda: var("brilho", u8); ANDAR = int(re.search(r'^([0-9a-f]+) B nivel', Path(os.environ.get('CTMD_SIMB', 'out/symbol.txt')).read_text(), re.M)[1], 16) & 0xFFFF; andar = lambda: u8(ANDAR) or 1        # o andar em que o lider esta (static do objetos.c)
    salva, carrega = md_estado.salva, md_estado.carrega

from rom import Cena, saidas
from mundo_rom import Mundo
from historia_planos import PLANOS
Q, D4, FS, LOG = [0], {(0, -1): "UP", (0, 1): "DOWN", (-1, 0): "LEFT", (1, 0): "RIGHT"}, [], []
def diz(*a): LOG.append(" ".join(map(str, a))); print("LINHA", L, f"{time.time() - T0:.0f}s q{Q[0]}", *a, flush=True)
def tira(r=""): FS.append((foto().convert("RGB").crop((0, 0, 256, 224)), f"{r} c{cena()} h{mem(0)} q{Q[0]}"))
SALTO, ONDE, ESCURO = [0], [None], [-99]                               # a mesma cena tambem tem portas para ela mesma: conta quando o lider salta de lugar
def roda(n=1, *b):
    for _ in range(n):
        roda_(1, *b); Q[0] += 1
        l = lider(); ESCURO[0] = Q[0] if luz() < 3 else min(ESCURO[0], Q[0])
        if l != 255 and cena() < 0x1F0:
            p = obj(l); a = ONDE[0]; ONDE[0] = (cena(), p)
            if a and a[0] == cena() and abs(a[1][0] - p[0]) + abs(a[1][1] - p[1]) > 64 and Q[0] - ESCURO[0] < 40: SALTO[0] += 1        # so conta com a tela apagada: no fim da luta o lider tambem salta
        if Q[0] % 600 == 0: tira()
        if time.time() - T0 > LIMITE: raise Emperrou("tempo do teste")
from anda_regra import Regra
import random; SORTE = random.Random(7)
RG, GENTE, EV = {}, {}, [0]                                       # EV: quantas vezes o jogo tomou o controle
def regra(n): return RG.setdefault(n, Regra(n))
def ao_vivo(R):
    """No SNES a parede de agora esta na memoria (escadas e grades que o roteiro troca): 7E:30C0, 7000 e 7040, 256 por linha de blocos."""
    if L != "s": return
    b = C.string_at(o.ram + 0x3000, 0x8000); v = [[(b[y * 256 + 0xC0 + x], b[0x4000 + y * 256 + x], b[0x4040 + y * 256 + x]) for x in range(R.W)] for y in range(R.H)]
    if v != R.p: R.p = v; R.viz.clear()
def cru(i=None):                                       # posicao em 1/16 de ponto
    x, y = obj(lider() if i is None else i); return int(x * 16), int(y * 16)
def pessoas():
    r = [i for i in range(1, 60) if tipo(i) in range(3, 0x80)]
    return r or [lider()]
bloco = lambda: (cru()[0] >> 8, cru()[1] >> 8)
def saidas_de(n, menos=()): return {(s[0] + a, s[1] + b) for s in saidas(n) if s[4] not in menos for a in range(s[2]) for b in range(s[3])}
def briga():
    diz("luta em", cena()); tira("luta"); q = Q[0]; sa = SALTO[0]
    while luta():
        cura(); roda(3, "A"); roda(9)
        if Q[0] - q > 40000: raise Emperrou("luta sem fim")
    diz("luta acabou", Q[0] - q, "quadros"); roda(30); SALTO[0] = sa
def passa(limite=6000, ate=None):
    """Sem controle: le as falas com A (START nas telas de nome) ate o jogo devolver o controle ou 'ate' valer."""
    q = Q[0]; k = calmo = 0
    if not solto(): EV[0] += 1
    while Q[0] - q < limite:
        if ate and ate(): return True
        if luta(): briga(); q = Q[0]
        calmo = calmo + 1 if solto() else 0
        if calmo > 6 and not ate: return True
        if calmo > 40: return False
        if calmo: roda(4); continue
        k += 1; roda(3, "START" if k % 8 == 0 and (not fala() or k > 80) else "A"); roda(9)
    raise Emperrou(f"sem controle por {limite} quadros")
def anda(para, limite=16000, perto=False, evita=None, so_ate=False):
    """Vai a pe ate um dos blocos 'para' da cena atual. Devolve 'cena' se ela mudou, 'perto' se parou no ponto alcancavel mais proximo."""
    n = cena(); q = Q[0]; para = set(para); R = regra(n); falhas = 0; preso = {}; sa = SALTO[0]; ev = saidas_de(n) - para if evita is None else evita
    while Q[0] - q < limite:
        if cena() != n or SALTO[0] != sa: return "cena"
        if luta(): briga(); continue
        if not solto():
            passa(ate=lambda: cena() != n or solto())
            if so_ate: return "parou"
            continue
        if bloco() in para: return "chegou"
        ao_vivo(R); x, y = cru(); gente = [cru(i) for i in GENTE.get(n, ())]; c = R.rota(x, y, andar(), para, ev, gente=gente)
        if c is None and R.alt and not R.usa_alt: R.usa_alt = True; R.viz.clear(); continue
        if c is None and perto and R.fechada and falhas < 3: R.fechada.clear(); R.barra.clear(); R.viz.clear(); GENTE.pop(n, 0); falhas += 1; continue
        if c is None and perto: c = R.rota(x, y, andar(), para, ev, perto=True, gente=gente)
        if c is None:
            if falhas < 6 and (R.barra or GENTE.get(n) or R.fechada or R.falhou): R.barra.clear(); R.falhou.clear(); R.fechada.clear() if falhas % 2 else None; R.viz.clear(); GENTE.pop(n, 0); falhas += 1; roda(60); continue
            raise Emperrou(f"sem caminho na cena {n} de {bloco()} para {sorted(para)[:4]}")
        if not c: return "perto"
        if os.environ.get("VER"): diz("rota", n, (x, y), "->", [(d[0], a[0], a[1]) for d, a in c[:5]], len(c))
        if time.time() - T0 > LIMITE: raise Emperrou("tempo do teste")
        for d, alvo in c:
            parado = 0; ant = ini = cru(); k = 0
            while k < 24 and cena() == n and SALTO[0] == sa and solto() and not luta():
                p = cru()
                if abs(p[0] - alvo[0]) + abs(p[1] - alvo[1]) < 0x10: break
                roda(1, d); k += 1; parado = parado + 1 if cru() == ant else 0; ant = cru()
                if parado > 14: break
            if cena() != n or SALTO[0] != sa or not solto() or luta(): break
            if k >= 24 and abs(cru()[0] - ini[0]) + abs(cru()[1] - ini[1]) < 0x20: parado = 99       # empurra e volta: tambem e parede
            if parado > 14:
                p = cru(); R.falhou.add((p[0] >> 7, p[1] >> 7, d)); dx, dy = {"LEFT": (-1, 0), "RIGHT": (1, 0), "UP": (0, -1), "DOWN": (0, 1)}[d]; f = (p[0] + dx * 0x90 >> 8, p[1] + dy * 0x90 - (0x70 if dy < 0 else 0) >> 8)
                if f == bloco(): f = (f[0] + dx, f[1] + dy)
                g = min((abs(cru(i)[0] - p[0]) + abs(cru(i)[1] - p[1]), i) for i in pessoas())       # quem ficou na frente vira parede (onde estiver) ate o robo ficar sem caminho
                porta = {(cru(g[1])[0] >> 8, (cru(g[1])[1] >> 8) + k) for k in (-1, 0, 1)} & set(R.alt)       # objeto que e porta: abre ao encostar
                if g[0] < 0x280 and not porta and g[1] not in GENTE.setdefault(n, set()): GENTE[n].add(g[1])
                elif not porta and f not in R.alt or preso.get(f, 0) > 2: R.barra.add(f); R.viz.clear()
                else:
                    preso[f] = preso.get(f, 0) + 1; roda(60)
                    if preso[f] > 1 and not porta:                # o roteiro fechou (ou ainda nao abriu) o pedaco inteiro
                        R.fechada |= {k for k in R.alt if abs(k[0] - f[0]) <= 3 and k[1] == f[1]}; R.viz.clear()
                roda(3, "A"); roda(10)
                if solto() and cena() == n: roda(20)
                preso[bloco()] = preso.get(bloco(), 0) + 1; preso[0] = preso.get(0, 0) + 1
                if preso[0] % 5 == 0: R.barra.clear(); R.falhou.clear() if preso[0] % 25 == 0 else None; R.viz.clear(); GENTE.pop(n, 0)        # quem barrava ja pode ter saido dali
                if preso[bloco()] % 3 == 0:            # preso no mesmo canto: solta-se para um lado qualquer
                    for _ in range(3): roda(16, SORTE.choice(["UP", "DOWN", "LEFT", "RIGHT"])) if solto() and cena() == n else None
                break
            if abs(cru()[0] - alvo[0]) + abs(cru()[1] - alvo[1]) > 0x60: break
    raise Emperrou(f"andou {limite} quadros sem chegar, cena {n} em {bloco()}")
def vizinhos(x, y): return [(x + dx, y + dy) for dx, dy in D4]
@functools.lru_cache(None)
def marcas(n, i):
    """Os bytes da memoria da historia que a conversa (f1) do objeto i liga ou desliga: 65/66 bit,aa em 7F00aa (bit 7 = 7F01aa)."""
    t = subprocess.run([sys.executable, "-B", str(RAIZ / "ferramentas/ver_roteiro.py"), str(n)], capture_output=True).stdout.decode("utf8", "replace"); m = re.search(rf"== obj{i}\.f1\b(.*?)(?=\n\s*== obj|\Z)", t, re.S)
    return sorted({int(a, 16) + (0x100 if int(b, 16) & 0x80 else 0) for b, a in re.findall(r"\n\s*\w{4} 6[56] (\w\w) (\w\w)", m[1] if m else "")} | ({0} if m and re.search(r"\n\s*\w{4} 5a ", m[1]) else set()))
def fala_com(i, vezes=1):
    """Encosta no objeto i, vira para ele e aperta A ate abrir a conversa."""
    n = cena(); A = marcas(n, i); h0 = [mem(k) for k in A] + [mem(0)]; perto_ = lambda: abs(cru(i)[0] - cru()[0]) + abs(cru(i)[1] - cru()[1]) < 0x300; mudou = lambda: h0 != [mem(k) for k in A] + [mem(0)]
    falou = 0; feito = lambda: cena() != n or mudou() or falou > (3 if A else 0)        # a conversa certa mexe na memoria dela; se nao tem o que mexer, basta ter falado
    for t in range(14):
        x, y = cru(i); b = (x >> 8, y >> 8); m = cru()
        if abs(m[0] - x) + abs(m[1] - y) > 0x1C0:
            if anda([v for v in vizinhos(*b)] + ([(b[0], b[1] + 2), (b[0], b[1] - 2)] if t > 5 else []), perto=True) == "cena": return
            if not solto(): passa(); falou += not A and perto_()
            if feito(): return
        for k in range(48):                            # alinha com ele: de lado ou em pe, conforme o eixo que ja esta mais perto
            x, y = cru(i); m = cru(); dx, dy = x - m[0], y - m[1]; pe = (abs(dx) < abs(dy)) != (t % 4 == 3)
            if not solto() or cena() != n or abs(dx if pe else dy) < 0x30: break
            roda(1, ("RIGHT" if dx > 0 else "LEFT") if pe else ("DOWN" if dy > 0 else "UP"))
        if not solto(): passa(); falou += 1
        if feito(): return
        x, y = cru(i); m = cru(); d = ("RIGHT" if x > m[0] else "LEFT") if abs(x - m[0]) > abs(y - m[1]) else ("DOWN" if y > m[1] else "UP")
        roda(8, d); roda(3); roda(3, "A"); roda(14)
        if feito(): return        # apanhar um objeto so muda a memoria da historia
        if luta(): briga(); return
        if not solto(): passa(); falou += 1
        if feito(): return
    if falou: return
    raise Emperrou(f"o objeto {i} nao respondeu na cena {cena()}")
def segura(n, *b):
    """Segura os botoes por ate n quadros; para quando o jogo toma o controle ou a cena muda."""
    c = cena()
    for _ in range(n):
        if cena() != c or not solto(): return
        roda(1, *b)
def mexe(d, a=None):
    """Vira para o lado d e aperta A no que esta na frente (alavanca, orgao, painel). a: o byte da memoria da historia que tem de mudar."""
    v = mem(a) if a is not None else None
    for t in range(6):
        roda(16, d); roda(3); roda(3, "A"); roda(20)
        if luta(): briga()
        if not solto(): passa()
        if a is None or mem(a) != v: return
        roda(4 + t, ("LEFT", "RIGHT")[t % 2])
    raise Emperrou(f"nada respondeu para {d}")
def encosta(i):
    """Anda de encontro ao objeto i ate acontecer alguma coisa."""
    n = cena(); e = EV[0]
    for t in range(12):
        x, y = cru(i); m = cru()
        if abs(m[0] - x) + abs(m[1] - y) > 0x1C0:
            if anda(vizinhos(x >> 8, y >> 8), perto=True) == "cena": return
            if not solto() or EV[0] != e: return
        for k in range(30):
            x, y = cru(i); m = cru(); d = ("RIGHT" if x > m[0] else "LEFT") if abs(x - m[0]) > abs(y - m[1]) else ("DOWN" if y > m[1] else "UP"); roda(1, d)
            if not solto() or cena() != n: return
    raise Emperrou(f"encostar no objeto {i} nao fez nada na cena {cena()}")
def sai(destino, qual=None):
    n = cena(); S = {(s[0] + a, s[1] + b) for s in [s for s in saidas(n) if s[4] == destino][slice(qual, None if qual is None else qual + 1)] for a in range(s[2]) for b in range(s[3])}
    if not S: raise Emperrou(f"a cena {n} nao tem saida para {destino}")
    sa = SALTO[0]; foi = lambda: cena() != n or destino == n and SALTO[0] != sa        # uma cena falada tambem muda o lider de lugar: so vale como porta se o destino e a propria cena
    for t in range(8):
        r = anda(S, perto=t > 1)
        if r != "cena":
            x, y = cru(); e = min(S, key=lambda s: abs(s[0] - (x >> 8)) + abs(s[1] - (y >> 8))); L_ = [d for d, v in (("UP", e[1] < y >> 8), ("DOWN", e[1] > y >> 8), ("LEFT", e[0] < x >> 8), ("RIGHT", e[0] > x >> 8)) if v] or ["DOWN", "UP", "LEFT", "RIGHT"]
            for d in L_:
                for k in range(40):
                    if foi(): break
                    roda(1, d)
                if foi(): break
            if not espera(foi, 40): roda(3, "A"); roda(20)
        if foi(): break
    if not foi(): raise Emperrou(f"a saida da {n} para {destino} nao abriu")
    espera(lambda: solto() or cena() >= 0x1F0 and mundo() != (0, 0), 900); diz("saiu da", n, "para", cena())
def talvez(f, *a):
    """Passo que so existe num dos caminhos: se nao der, segue."""
    try: F[f](*a)
    except Emperrou as e: diz('talvez:', str(e)[:90])
def espera(o_que, limite=1200):
    q = Q[0]
    while Q[0] - q < limite:
        if o_que(): return True
        roda(1)
    return False
MD = {}
def mapa(alvo):
    """No mapa-mundi, a pe ate a entrada da cena 'alvo'."""
    roda(90); nm = cena() - 0x1F0; m = MD.setdefault(nm, Mundo(nm)); de = (mundo()[0] // 8, mundo()[1] // 8); c0 = cena()
    al = m.alcance(de); es = {(s[0] & 127, s[1] & 63) for s in m.saidas if s[0] & 128 and (s[3] | (s[4] & 1) << 8) == alvo}
    pts = [q for q in al if (q[0] * 8 >> 4, q[1] * 8 >> 4) in es and m.entrada(*q)]
    if not pts: raise Emperrou(f"mapa {nm}: de {de} nao se chega a {alvo}")
    cam = min((m.caminho(de, q) for q in pts), key=len); para = tuple(8 * a for a in de)
    for d in cam:
        para = (para[0] + 8 * d[0], para[1] + 8 * d[1])
        for _ in range(60):
            x, y = mundo(); e = (para[0] - x, para[1] - y)
            if e == (0, 0) or cena() != c0: break
            roda(1, ("RIGHT" if e[0] > 0 else "LEFT") if e[0] else ("DOWN" if e[1] > 0 else "UP"))
    for _ in range(12):
        if cena() != c0: break
        roda(3, "A"); roda(30)
    if not espera(lambda: cena() == alvo, 400): raise Emperrou(f"mapa {nm}: nao entrou na {alvo}, em {mundo()}")
    espera(solto, 600); diz("entrou na", alvo)
F = dict(mexe=lambda *a: mexe(*a), talvez=lambda f, *a: talvez(f, *a), segura=lambda n, *b: segura(n, *b), tenta=lambda d: anda(saidas_de(cena()) & {(s[0] + a, s[1] + b) for s in saidas(cena()) if s[4] == d for a in range(s[2]) for b in range(s[3])}, so_ate=True), encosta=encosta, fala=fala_com, sai=sai, mapa=mapa, vai=lambda *b: anda(b), passa=lambda n=6000: passa(n), espera=lambda n: roda(n), hist=lambda h, n=6000: exige(passa(n, lambda: mem(0) >= h), f'a historia parou em {mem(0)}, esperava {h}'), cena=lambda c, n=6000: exige(passa(n, lambda: cena() == c), f'ficou na cena {cena()}, esperava {c}'),
         aperta=lambda *b: (roda(3, *b), roda(30)))
def exige(ok, o_que):
    if not ok: raise Emperrou(o_que)
def folha(nome):
    from PIL import Image, ImageDraw
    if not FS: return
    fs = FS[-40:]; im = Image.new("RGB", (8 * 194, 184 * -(-len(fs) // 8))); g = ImageDraw.Draw(im)
    for i, (f, r) in enumerate(fs): im.paste(f.resize((192, 168)), (i % 8 * 194, i // 8 * 184 + 12)); g.text((i % 8 * 194, i // 8 * 184), r, fill="yellow")
    im.save(P / nome); FS.clear()
def guarda(k, nome, erro=""):
    d = dict(plano=k, nome=nome, erro=erro, cena=cena(), hist=mem(0), pos=list(mundo() if cena() >= 0x1F0 else obj(lider()) if lider() != 255 else (0, 0)), quadros=Q[0], grupo=grupo(), ouro=ouro(), itens=itens(), mem=bytes(mem(i) for i in range(0x200)).hex(), log=LOG[:])
    (P / f"{L}_{k}.json").write_text(json.dumps(d)); salva(str(P / f"{L}_{k}{'_erro' if erro else ''}.sta")); folha(f"{L}_{k}.png"); LOG.clear()
def principal():
    if DE == 0:
        if L == "m": ate_o_quarto()
    else: carrega(str(P / f"{L}_{DE - 1}.sta")); roda(1)
    for k in range(DE, ATE + 1):
        nome, passos = PLANOS[k]; diz("== plano", k, nome); volta = str(P / f"{L}_volta_{os.getpid()}.sta"); salva(volta)
        for vez in range(4):                       # emperrou por azar de caminho: volta ao comeco do trecho e tenta com outra sorte
            Q[0] = 0
            try:
                for a in passos: F[a[0]](*a[1:])
                break
            except Exception as e:
                import traceback
                tira("ERRO"); diz("EMPERROU" if vez == 3 else "de novo", repr(e)[:160], 'barra', sorted(regra(cena()).barra)[:5] if cena() < 0x1F0 else '', 'gente', GENTE.get(cena()), "cena", cena(), "em", bloco() if lider() != 255 else None, "hist", mem(0), "solto", solto(), "fala", fala(), "luta", luta())
                if not isinstance(e, Emperrou): diz(traceback.format_exc()[-400:].replace("\n", " | "))
                if vez == 3 or time.time() - T0 > LIMITE or not isinstance(e, Emperrou): guarda(k, nome, repr(e)[:200]); Path(volta).unlink(); os._exit(1)
                carrega(volta); RG.clear(); GENTE.clear(); SORTE.seed(70 + vez); ONDE[0] = None; roda(1 + 7 * vez)
        tira("fim"); diz("ok", k, nome, "cena", cena(), "hist", mem(0), "quadros", Q[0]); guarda(k, nome); Path(volta).unlink()
    os._exit(0)
if __name__ == "__main__": principal()

"""Junta o que se repete no codigo traduzido do SNES (saida de traduz_regras.py, em C), sem mudar o que ele faz.  27/12/2026
No SNES uma rotina cai dentro de outra, ou entra no meio dela; o tradutor da a cada entrada uma funcao inteira, e o trecho comum sai repetido.
Aqui as linhas de duas funcoes que fazem o mesmo e seguem para o mesmo lugar viram uma so: a funcao unida tem uma entrada numerada para cada uma.
junta(texto de C, minimo) -> (texto novo, resumo).  minimo: letras de C repetidas para valer a pena (3 letras = 1 byte, mais ou menos)."""
import re
def cai(t):             # a linha segue para a de baixo?  (nao, se o ultimo comando for um goto ou return solto)
    return not re.fullmatch(r"\s*(goto L_\w+|return)", re.split(r"[;}]", t.rstrip("; "))[-1])


def le(s):
    p = re.split(r"^static void ((?:SEC )?)(f_\w+)\(void\)\{", s, flags=re.M); cabeca, F = p[0], []
    for sec, n, b in zip(p[1::3], p[2::3], p[3::3]):
        if b.startswith(";"): cabeca += f"static void {sec}{n}(void){{{b}"; continue
        i = b.rindex("\n}"); L = b[:i].split("\n"); assert L[1].startswith("goto L_"), (n, L[1][:60]); F.append((n, L[0], L[1][5:-1], L[2:], b[i + 2:]))
    return cabeca, F


def nos(F):             # cada linha: (texto sem o rotulo, com os saltos trocados por numeros; para onde vai)
    N, de = [], {}
    for n, _, ent, ls, _ in F:
        lab = {}; ini = len(N)
        for i, l in enumerate(ls):
            m = re.match(r"(L_\w+): ?", l)
            if m: lab[m[1]] = ini + i
        for i, l in enumerate(ls):
            t = re.sub(r"^L_\w+: ?", "", l); c = cai(t); al = []
            if c and i + 1 == len(ls): t += " return;"; c = False
            if not c: t = re.sub(r"goto (L_\w+)[; ]*$", lambda m: al.append(lab[m[1]]) or "", t)          # o salto do fim e so a ordem das linhas
            fim = bool(al); outros = []
            t = re.sub(r"goto (L_\w+);", lambda m: outros.append(lab[m[1]]) or f"goto @{len(outros) - 1};", t)
            if c: assert i + 1 < len(ls), (n, l[:80]); al = [ini + i + 1]
            N.append((t, tuple(outros), al[0] if al else -1))
        de[n] = (ini, lab[ent], len(ls))
    return N, de


def classes(N):         # as linhas iguais: comeca pelo texto e separa enquanto os destinos forem diferentes
    ids = {}; c = [ids.setdefault((t, len(o), p < 0), len(ids)) for t, o, p in N]; k = len(ids)
    while 1:
        ids = {}; c = [ids.setdefault((c[i], tuple(c[x] for x in o), c[p] if p >= 0 else -1), len(ids)) for i, (t, o, p) in enumerate(N)]
        if len(ids) == k: return c
        k = len(ids)


def junta(s, minimo=500, maximo=60000, sozinhas=()):          # sozinhas: rotinas que depois sao trocadas por outras ou editadas pelo nome
    cabeca, F = le(s); N, de = nos(F); C = classes(N); peso = lambda i: len(N[i][0]) + 4; tem = {n: {C[i]: i for i in range(a, a + q)} for n, (a, _, q) in de.items()}
    tam = {n: sum(map(peso, t.values())) for n, t in tem.items()}; onde = {}
    for n, t in tem.items():
        for c in t if n not in sozinhas else (): onde.setdefault(c, []).append(n)
    grupo = {n: [n] for n in tem}; conj = {n: dict(t) for n, t in tem.items()}; dono = {n: n for n in tem}
    while 1:            # junta primeiro os dois grupos com mais em comum
        par = {}
        for c, l in onde.items():
            g = sorted({dono[n] for n in l})
            if len(g) > 1 and len(g) < 40:
                p = peso(tem[l[0]][c])
                for i in range(len(g)):
                    for j in range(i): par[g[j], g[i]] = par.get((g[j], g[i]), 0) + p
        soma = lambda g: sum(map(peso, conj[g].values()))
        r = [(v, a, b) for (a, b), v in par.items() if v >= minimo and soma(a) + soma(b) - v <= maximo]
        if not r: break
        v, a, b = max(r); grupo[a] += grupo.pop(b); conj[a].update({c: i for c, i in conj.pop(b).items() if c not in conj[a]})
        for n in grupo[a]: dono[n] = a
    por = {f[0]: f for f in F}; saida = []; feitas = set(); ganho = 0; ns = 0
    for n, ini, ent, ls, resto in F:
        g = grupo[dono[n]]
        if len(g) == 1: saida.append(f"static void {SEC(s)}{n}(void){{{ini}\ngoto {ent};\n" + "\n".join(ls) + "\n}" + resto); continue
        if dono[n] in feitas: continue
        feitas.add(dono[n]); ns += len(g); ganho += sum(tam[x] for x in g) - sum(map(peso, conj[dono[n]].values()))
        ordem, vai = [], set()                          # as linhas na ordem de cada funcao; as ja postas nao se repetem
        for x in g:
            a, _, q = de[x]
            for i in range(a, a + q):
                if C[i] not in vai: vai.add(C[i]); ordem.append(i)
        prox = {C[i]: C[ordem[k + 1]] if k + 1 < len(ordem) else None for k, i in enumerate(ordem)}; T = []; alvo = {C[de[x][1]] for x in g}
        for i in ordem:
            t, o, p = N[i]; t = re.sub(r"goto @(\d+);", lambda m: f"goto J_{C[o[int(m[1])]]};", t); alvo |= {C[x] for x in o}
            if p >= 0 and prox[C[i]] != C[p]: t += f" goto J_{C[p]};"; alvo.add(C[p])
            T.append((C[i], t))
        loc = ini_local(por[g[0]][1]); u = "u" + g[0][1:]
        corpo = [f"static void {SEC(s)}__attribute__((noinline, noclone)) {u}(u16 q_){{{loc}\nswitch(q_){{"]
        for k, x in enumerate(g):
            assert ini_local(por[x][1]) == loc; e = por[x][1][len(loc):]
            corpo.append((f"case {k}: " if k + 1 < len(g) else "default: ") + f"{e}goto J_{C[de[x][1]]};")
        corpo.append("}"); corpo += [(f"J_{c}: " if c in alvo else "") + (t or ";") for c, t in T]
        saida.append("\n".join(corpo) + "\n}" + resto)
        saida += [f"static void {SEC(s)}{x}(void){{{u}({k});}}\n" for k, x in enumerate(g)]
    # os prototipos das unidas nao precisam: cada uma sai antes das que a chamam pelo numero
    return cabeca + "".join(saida), f"{len(F)} funcoes, {sum(tam.values())} letras; {ns} juntas em {len(feitas)}, {ganho} letras a menos"


BAND = "NVZC"
PHP = re.compile(r"PUSHB\(\(N\?128:0\)\|\(V\?64:0\)\|(\d+)\|\(Z\?0:2\)\|C\);")
PLP = "tv=PULLB();N=tv&128;V=tv>>6&1;Z=(tv&2)?0:1;C=tv&1;"
MEXE = re.compile(r"PUSH([BW])\(|PULL([BW])\(\)|\bS\+=(\d+);|\bR([BW])S\((0x\w+)\)|\b(f_\w+)\(\)|\b[RW][BW]S\(|\bS\b")
NIVEIS = 10
TUDO = "de fora"


def usa_band(t):        # (bandeiras lidas antes de escritas, bandeiras escritas com certeza) numa linha
    le_, poe, certo = set(), set(), not re.search(r"\b(if|switch|else|case)\b", t)
    for c in re.split(r"[;{}]", t):
        m = re.match(r"\s*([NVZC])=(?!=)", c); r = c[m.end():] if m else c
        le_ |= {x for x in re.findall(r"\b[NVZC]\b", r)} - poe
        if m and certo: poe.add(m[1])
    return le_, poe


def gestos(t):          # o que a linha faz com a pilha simulada, na ordem: (tipo, tamanho, inicio, fim no texto)
    r = []
    for m in MEXE.finditer(t):
        if m[1]:
            k, d = m.end(), 1
            while d: d += (t[k] == "(") - (t[k] == ")"); k += 1
            assert t[k] == ";", t; r.append(("poe", 1 + (m[1] == "W"), m.start(), k + 1))
        elif m[2]: r.append(("tira", 1 + (m[2] == "W"), m.start(), m.end()))
        elif m[3]: r.append(("larga", int(m[3]), m.start(), m.end()))
        elif m[4]: r.append(("le" if int(m[5], 16) == 1 else "ruim", 1 + (m[4] == "W"), m.start(), m.end()))
        elif m[6]: r.append(("chama", m[6], m.start(), m.end()))
        else: r.append(("ruim", 0, m.start(), m.end()))
    return r


def tira_pilha(s, le_fora="", conta_=None, trocadas=(), passa=False):
    """Duas economias que nao mudam nenhuma conta do codigo traduzido:
    1) as bandeiras (N V Z C) de uma rotina para outra, contadas no jogo inteiro: o tradutor, por seguranca, devolve as quatro em toda saida e as guarda em todo PHP. Aqui uma funcao so devolve as que alguem que a chama usa, e so recebe as que usa;
    2) a pilha do SNES: se em todos os caminhos de uma funcao cada valor guardado e tirado por ela mesma, sempre na mesma altura, ele vira uma variavel dela (w0 a w9) em vez de passar pela memoria. O PHP cujas bandeiras ninguem usa depois do PLP sai inteiro.
    le_fora: bandeiras que o codigo escrito a mao le na volta: um texto (de qualquer rotina) ou {rotina: bandeiras}. conta_: um dicionario que recebe (as que cada rotina usa na entrada, as que tem de devolver).
    Rotina que nao esta neste texto (as cortadas, escritas a mao) ou que depois e trocada (trocadas): recebe todas, como antes. Ela pode nao mexer numa bandeira, e ai o que foi mandado e o que volta.
    passa: o tradutor nao manda bandeira nenhuma para as cortadas, so le na volta (o que a ultima rotina tiver deixado). Com passa, manda as que alguem usa depois. Nos menus ninguem usa (queixa conferida em 27/12): fica desligado."""
    cabeca, F = le(s); N, de = nos(F); estranha = set(); FL = set(BAND); EV = [gestos(t) for t, _, _ in N]
    def anda(n):        # -> None (pilha incomum) ou grupos: ([(linha, gesto, nivel) que poem], [idem que tiram], serve)
        ini, ent, q = de[n]; visto = set(); w = [(ent, ())]; niv, liga, ruim = {}, {}, set()
        def marca(e, l):
            if niv.setdefault(e, l) != l: ruim.add(e)
        while w:
            i, p = w.pop()
            if (i, p) in visto: continue
            visto.add((i, p)); t, o, px = N[i]
            if len(visto) > 60000 or len(p) > 40: return None
            for j, (tipo, k, _, _) in enumerate(EV[i]):
                e = (i, j)
                if tipo == "chama":
                    if k in estranha: return None
                elif tipo == "ruim": return None
                elif tipo == "poe": marca(e, (len(p), "")); p += ((e, "h"), (e, "l")) if k == 2 else ((e, "b"),); liga.setdefault(e, set())
                else:                                   # a pilha e contada de byte em byte: uma palavra guardada pode sair em duas metades
                    if len(p) < k: return None
                    l = liga.setdefault(e, set()); c = p[len(p) - k:]; l |= {x[0] for x in c}
                    if tipo != "larga":
                        if k == 2 and (c[0][0] != c[1][0] or c[0][1] != "h"): ruim.add(e); marca(e, (0, ""))
                        else: marca(e, (len(p) - k - (c[0][1] == "l" and k == 1), {"l": "&255", "h": ">>8", "b": ""}[c[0][1]] if k == 1 else ""))
                    if tipo != "le": p = p[:len(p) - k]
            if px < 0 and re.search(r"return;[; ]*$", t) and p: return None
            for d in o + ((px,) if px >= 0 else ()): w.append((d, p))
        pai = {}
        def raiz(x):
            while pai.setdefault(x, x) != x: x = pai[x]
            return x
        for e, l in liga.items():
            for x in l: pai[raiz(e)] = raiz(x)
            raiz(e)
        g = {}
        for e in liga: g.setdefault(raiz(e), []).append(e)
        r = []
        for l in g.values():
            l.sort(); P = [e for e in l if EV[e[0]][e[1]][0] == "poe"]; Q = [e for e in l if EV[e[0]][e[1]][0] != "poe"]
            r.append((P, Q, {e: niv.get(e, (0, "")) for e in l}, not ruim & set(l) and all(niv.get(e, (0, ""))[0] < NIVEIS for e in l)))
        return r
    while 1:                # a funcao que devolve a pilha diferente estraga a conta de quem a chama
        novas = {n for n in de if n not in estranha and anda(n) is None}
        if not novas: break
        estranha |= novas
    G = {}; de_php, de_plp, U = {}, {}, {}
    for n in de:
        for k, (P, Q, nv, bom) in enumerate(anda(n) if n not in estranha else []):
            g = (n, k); G[g] = (P, Q, nv, bom); php = [e for e in P if PHP.fullmatch(N[e[0]][0].strip())]; plp = [e for e in Q if N[e[0]][0].startswith(PLP)]
            U[g] = set() if bom and len(php) == len(P) and all(e in plp or EV[e[0]][e[1]][0] == "larga" for e in Q) else set(FL)
            for e in php: de_php[e[0]] = g
            for e in plp: de_plp[e[0]] = g
    INI = {n: set(re.findall(r"\b([NVZC])=g\1;", ini)) for n, ini, *_ in F}; IN = {n: set() for n in de}; IN[TUDO] = set(FL); OUT = {n: set(le_fora.get(n, "") if isinstance(le_fora, dict) else le_fora) for n in de}; I = []
    for i, (t, o, px) in enumerate(N):
        poe = set(re.findall(r"\bg([NVZC])=\1;", t)); traz = set(re.findall(r"\b([NVZC])=g\1;", t)); r = re.sub(r"\bg([NVZC])=\1;|\b([NVZC])=g\2;", "", t); cham = {x for x in re.findall(r"\b(f_\w+)\(\)", t)}
        volta = bool(re.search(r"return;[; ]*$", t)); u, d = usa_band(r)
        if traz or cham: assert not u and not d, t[:200]
        assert not (poe and not cham and not volta and "mt_" not in t), t[:200]
        if re.search(r"(?<![\w.])(?!f_|if\b|while\b|switch\b|return\b)[a-z]\w*\([^()]*\);", r) and ((poe or traz) and not volta or passa and volta) or cham & set(trocadas): cham = cham | {TUDO}
        I.append((poe, traz, cham, volta, u, d, tuple(o) + ((px,) if px >= 0 else ())))
    vivo = [set() for _ in N]
    while 1:
        mudou = False
        for n, (ini, ent, q) in de.items():
            anda_ = True
            while anda_:
                anda_ = False
                for i in range(ini + q - 1, ini - 1, -1):
                    poe, traz, cham, volta, u, d, dest = I[i]; fora = set().union(*[vivo[x] for x in dest]) if dest else set()
                    if i in de_plp:
                        k = de_plp[i]
                        if not fora <= U[k]: U[k] |= fora; anda_ = mudou = True
                        v = set()
                    elif i in de_php: v = U[de_php[i]] | fora
                    else:
                        for f in cham:
                            if f in OUT and not (fora & traz) <= OUT[f]: OUT[f] |= fora & traz; mudou = True
                        v = (u | ((OUT[n] if volta else fora & traz) if passa and TUDO in cham else set()) | (fora - traz - d) | (poe & (set().union(*[IN[f] for f in cham if f in IN]) if cham else set())) | (poe & OUT[n] if volta and not cham else set()))
                    if v != vivo[i]: assert v >= vivo[i]; vivo[i] = v; anda_ = True
            x = vivo[ent] & INI[n]
            if x != IN[n]: IN[n] = x; mudou = True
        if not mudou: break
    if conta_ is not None: conta_.update({n: (set(FL) if n in trocadas else IN[n], OUT[n]) for n in de})
    texto = {}; conta = [0, 0, 0, 0]; dono = {i: n for n, (a, _, q) in de.items() for i in range(a, a + q)}; troca = {}
    for g, (P, Q, nv, bom) in G.items():
        so_php = all(e[0] in de_php for e in P)
        if not bom: conta[3] += len(P); continue
        conta[0 if so_php and not U[g] else 1] += len(P)
        for e in P + Q: troca.setdefault(e[0], []).append((e[1], None if so_php and not U[g] else (f"(w{nv[e][0]}{nv[e][1]})" if nv[e][1] else f"w{nv[e][0]}"), U[g] if e[0] in de_php and all(x[0] in de_plp or EV[x[0]][x[1]][0] == "larga" for x in Q) else None))
    for i, l in troca.items():
        t = N[i][0]
        for j, w, u in sorted(l, reverse=True):
            tipo, k, x, y = EV[i][j]
            if tipo == "poe":
                v = t[x + 6:y - 2]
                if u is not None: v = "|".join(z for b, z in (("N", "(N?128:0)"), ("V", "(V?64:0)"), ("Z", "(Z?0:2)"), ("C", "C")) if b in u)
                n_ = f"{w}={'(u8)' if k == 1 else ''}({v});" if w else ""
            elif tipo == "larga": n_ = ""
            elif w: n_ = w
            else: assert t.startswith(PLP); n_ = ""; t = t[len(PLP):]; continue
            t = t[:x] + n_ + t[y:]
        texto[i] = t
    for i, (t, o, px) in enumerate(N):
        poe, traz, cham, volta, u, d, dest = I[i]
        if poe or traz or passa and TUDO in cham:
            fora = set().union(*[vivo[x] for x in dest]) if dest else set(); fica = set().union(*[IN[f] for f in cham if f in IN]) if cham else OUT[dono[i]] if volta else FL
            x = re.sub(r"\bg([NVZC])=\1; ?", lambda m: m[0] if m[1] in fica else "", texto.get(i, t)); x = re.sub(r"\b([NVZC])=g\1; ?", lambda m: m[0] if m[1] in fora else "", x); x = "".join(f"g{b}={b}; " for b in BAND if passa and TUDO in cham and b in (OUT[dono[i]] if volta else fora & traz) - poe) + x; conta[2] += (len(texto.get(i, t)) - len(x)) // 5; texto[i] = x
    saida = [cabeca]
    for n, ini, ent, ls, resto in F:
        a = de[n][0]; L = []; ini = re.sub(r"\b([NVZC])=g\1;", lambda m: m[0] if m[1] in IN[n] else "", ini)
        for k, l in enumerate(ls):
            if a + k in texto:
                m = re.match(r"(L_\w+: ?)?(.*)$", l, re.S); velho = m[2]; g = re.search(r"goto L_\w+;[; ]*$", velho) if N[a + k][2] >= 0 and not cai(velho) else None
                x = texto[a + k]; al = [y for y in re.findall(r"goto (L_\w+);", velho)]; x = re.sub(r"goto @(\d+);", lambda z: f"goto {al[int(z[1])]};", x); l = (m[1] or "") + x + (" " + g[0] if g else "")
                if not l[len(m[1] or ""):].strip(): l = (m[1] or "") + ";"
            L.append(l)
        saida.append(f"static void {SEC(s)}{n}(void){{{ini}\ngoto {ent};\n" + "\n".join(L) + "\n}" + resto)
    return "".join(saida), f"pilha do SNES: {conta[0]} valores saem, {conta[1]} viram variaveis, {conta[3]} ficam; {conta[2]} idas e voltas de bandeiras a menos; {len(estranha)} funcoes de pilha incomum ficam como estao {sorted(estranha)[:4]}"


def SEC(s): return "SEC " if "static void SEC f_" in s else ""
def ini_local(ini): return ini[:ini.index("LOCAIS;") + 7]


if __name__ == "__main__":
    import sys
    t, r = tira_pilha(open(sys.argv[1]).read()); print(r); t, r = junta(t, int(sys.argv[3]) if len(sys.argv) > 3 else 500); open(sys.argv[2], "w").write(t); print(r)

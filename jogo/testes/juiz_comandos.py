"""Juiz dos comandos de roteiro: cada comando corre no SNES e na nossa ROM, com os mesmos operandos e a mesma memoria, e o resultado e comparado
(variaveis, historia, objetos, itens, grupo, ouro e camera), em varios momentos.
python testes/juiz_comandos.py [COMANDOS em hexa, ou vazio = todos] [VEZES]     saida: out/juiz/comandos.txt"""
import json, random, subprocess, sys
from pathlib import Path
sys.path[:0] = ['ferramentas', 'testes']
CENA, CX, CY = 5, 43, 30          # uma cena com muita gente na tela
import os
QUADROS = eval(os.environ.get('QUADROS', '[1, 2, 3, 6, 12, 25, 50, 100]'))
# operandos: o objeto*2, p vaga*2, v variavel, b byte, w palavra, c comparacao, j desvio, x y bloco perto, f quadros, m endereco 7F (2 bytes), L endereco de 3 bytes,
# d direcao, h heroi, i item, t bit, s velocidade, u angulo, a desenho, n 0 a 7, q objeto de teste, C comparacao + metade de cima
FORMAS = dict(l.split(':') for l in """0A:o 0B:o 0C:o 0D:B 0E:n 0F: 17: 1B: 1D: A6:d 1E:o 1F:o 25:o 26:o A8:o A9:P 12:vbcj 13:vwcj 14:vvcj 15:vvcj 16:bbCj 18:bj 1A:bj 27:oj 28:oj 2D:j 30:j 31:j
34:j 35:j 36:j 37:j 38:j 39:j D2:hj CF:hj C9:ij CC:wj 19:v 1C:m 20:v 21:ovv 22:Pvv 23:ov 24:Pv 48:Lv 49:Lv 4A:Lb 4B:Lw 4C:Lv 4D:Lv 4E:LD 4F:bv 50:wv 51:vv 52:vv 53:mv 54:mv 56:bm 58:vm 59:vm 5A:b 55:v
5B:bv 5D:vv 5E:vv 5F:bv 60:wv 61:vv 63:tv 64:tv 65:Tb 66:Tb 67:bv 69:bv 6B:bv 6F:nv 71:v 72:v 73:v 75:v 76:v 77:v 7A:xyf 7C:o 7D:o 7E: 84:b 87:n 89:s 8A:v 8B:xy 8C:VV 8D:XY 8E:b 90: 91: 92:uf 9C:uf 9D:vv
96:xy 97:VV 98:of 99:Pf 9A:xyf A0:xy A1:VV 94:o 95:P 9E:o 9F:P B5:o B6:P 8F:P AA:a AB:a AC:a AE: B3: B4: B7:an A7:Q AD:f B9: BA: BC: BD: B1: B2: C7:v CA:i CB:i CD:w CE:w D0:h D1:h D3:h D4:h D5:hi D6:h D7:iv
F8: F9: FA: E6:EEKf F0:b F2: F1:Bb F3: 33:n 2A: 2B: 2C:nn 47:b 7F:v D9:zzz""".split() for l in [l])


def caso(op, r, n_obj, eu, x0, y0):
    """(bytes do programa): o comando, e depois marca por onde o roteiro seguiu."""
    a, d = [], None
    for f in FORMAS[op]:
        if f == 'o': a.append(2 * r.choice([k for k in range(1, n_obj)]))
        elif f == 'p': a.append(2 * r.choice([0, 0, 1, 2]))
        elif f == 'P': a.append(0)                         # so quem esta no grupo: com vaga vazia o SNES le lixo
        elif f == 'Q': a.append(6)
        elif f in 'v': a.append(r.randrange(8, 120))
        elif f == 'V': a.append((4, 5)[sum(1 for q in FORMAS[op][:len(a)] if q == 'V')])       # variaveis 4 e 5: um bloco perto
        elif f == 'b': a.append(r.choice([0, 1, 0x7F, 0x80, 0xFF, r.randrange(256)]))
        elif f == 'B': a.append(r.randrange(2))
        elif f == 'w': a += [r.randrange(256), r.randrange(256)]
        elif f == 'c': a.append(r.randrange(8))
        elif f == 'C': a.append(r.randrange(7) | r.choice([0, 0x80]))
        elif f == 'j': d = len(a); a.append(0)
        elif f == 'x': a.append(x0 + r.randrange(-3, 4))
        elif f == 'y': a.append(y0 + r.randrange(-3, 4))
        elif f == 'z': a += [(x0 + r.randrange(-3, 4)) | r.choice([0, 0x80]), (y0 + r.randrange(-3, 4)) | r.choice([0, 0x80])]
        elif f == 'X': a += [r.randrange(256), x0 + r.randrange(-3, 4)]
        elif f == 'Y': a += [r.randrange(256), y0 + r.randrange(-3, 4)]
        elif f == 'f': a.append(r.randrange(1, 40))
        elif f == 'm': m = r.choice([r.randrange(0, 0x1FE), r.randrange(0x210, 0x2F0)]); a += [m & 255, m >> 8]
        elif f == 'L':
            m = r.choice([0x7F0000 + r.randrange(0, 0x1F0), 0x7F0000 + r.randrange(0x210, 0x2E0), 0x7E0200 + r.randrange(4)] + ([0x7E2603 + 0x50 * r.randrange(7), 0x7E2C53, 0x7E2980] if op in ('48', '49') else []))
            a += [m & 255, m >> 8 & 255, m >> 16]
        elif f == 'D': k = r.randrange(1, 6); a += [k + 2, 0] + [r.randrange(256) for _ in range(k)]
        elif f == 'd': a.append(r.randrange(4))
        elif f == 'h': a.append(r.randrange(7))
        elif f == 'i': a.append(r.randrange(1, 0xF2))
        elif f == 't': a.append(r.randrange(8))
        elif f == 'T': a.append(r.randrange(8) | r.choice([0, 0x80]))
        elif f == 's': a.append(r.choice([8, 16, 24, 32, 48, 64, 128]))
        elif f == 'u': a.append(r.randrange(256))
        elif f == 'a': a.append(r.randrange(2))               # parado e andando: os outros desenhos so entram na nossa ROM quando um roteiro os usa
        elif f == 'n': a.append(r.randrange(8))
        elif f == 'E': a.append(r.choice([0, 8, 16, 32, 240, 224]))
        elif f == 'K': a.append(r.choice([1, 7]))
    fim = [0x4F, 0x55, 2, 0xB2]
    if d is not None:                                        # desvio: o pulo cai na segunda marca
        a[d] = len(a) - d + len(fim)
        return [int(op, 16)] + a + fim + [0x4F, 0xAA, 2, 0xB2]
    if op == 'F1' and not a[0]: a = [0]
    return [int(op, 16)] + a + fim


ANDA = set('8F 92 94 95 96 97 98 99 9A 9C 9D 9E 9F A0 A1 B5 B6 7A'.split())
def antes_de(op, r):
    """Comandos de andar: metade dos casos com o jeito de andar mudado antes (0D trava, 0E chega em cima, 89 velocidade, 0C/7D nao)."""
    if op not in ANDA or r.random() < .5: return []
    return [0x0D, r.randrange(4), 0x0E, r.randrange(4), 0x89, r.choice([16, 16, 24, 32, 64])]


def snes(casos):
    from entra_snes import entra
    o = entra(CENA, CX, CY); o.roda(200)
    import ctypes as C
    def poe(e, v): C.c_uint8.from_address(o.ram + e).value = v & 255
    u, base, sai = o.u8, o.estado(), []
    from rom import Cena, Roteiro
    r = Roteiro(Cena(CENA).roteiro); onde = len(r.dados) + 8
    if casos is None:
        g = [(i, u(0x1100 + 2 * i), u(0x1801 + 2 * i), u(0x1881 + 2 * i), u(0xF00 + 2 * i)) for i in range(r.n)]
        return dict(resto=[(u(0x1100 + 2 * i), u(0x1600 + 2 * i), u(0x1A00 + 2 * i), u(0x1000 + 2 * i) & 0x7F, int(0 < u(0x1A81 + 2 * i) < 0x80), u(0x1B01 + 2 * i), u(0x1C80 + 2 * i), u(0x1C81 + 2 * i), int(u(0xF00 + 2 * i) > 0)) for i in range(r.n)], objetos=g, n=r.n, lider=u(0x97) >> 1, pos=[(o.u16(0x1800 + 2 * i), o.u16(0x1880 + 2 * i)) for i in range(r.n)], hist=[o.mem(i) for i in range(512)],
                    fichas=[u(0x2600 + i) for i in range(560)], itens=[u(0x2400 + i) for i in range(512)], ouro=[u(0x2C53 + i) for i in range(3)], grupo=[u(0x2980 + i) for i in range(9)], cam=(u(0x1D0A), u(0x1D0E)))
    for c in casos:
        o.restaura(base); e = c['eu']
        andam = [1] if c['op'] == 'D9' else []        # o lider (objeto 1) anda com o comando
        for i in range(r.n): poe(0x1000 + 2 * i, u(0x1000 + 2 * i) & 0x7F | (0 if i in andam else 0x80)); [poe(e_ + 2 * i, 0) for e_ in (0x1A01, 0x1A80, 0x1900, 0x1901, 0x1980, 0x1981, 0x1B80)]
        for i, v in enumerate(c['mem']): poe(0x10000 + i, v)
        poe(0x1F8, 77)
        for i, v in enumerate(c['itens']): poe(0x2400 + i, v)
        for i, v in enumerate(c['prog']): poe(0x12001 + onde + i, v)
        for k in range(8): poe(0x1C00 + 2 * e, 0)
        poe(0x1180 + 2 * e, onde); poe(0x1181 + 2 * e, onde >> 8); poe(0x1000 + 2 * e, u(0x1000 + 2 * e) & 0x7F); poe(0x1001 + 2 * e, 1)
        fotos, q = [], 0
        for f in QUADROS:
            o.roda(f - q, *c['bot'].get('s', [])); q = f
            ob = [(u(0x1100 + 2 * i), u(0x1600 + 2 * i), o.u16(0x1800 + 2 * i), o.u16(0x1880 + 2 * i), int(0 < u(0x1A81 + 2 * i) < 0x80), u(0x1A00 + 2 * i), u(0x1000 + 2 * i) & 0x7F) for i in range(r.n)]
            fotos.append(dict(mem=[o.mem(i) for i in range(1024)], num=[u(0x200 + i) for i in range(6)], ob=ob, itens=[u(0x2400 + i) for i in range(512)], ouro=[u(0x2C53 + i) for i in range(3)],
                              grupo=[u(0x2980 + i) for i in range(9)], ficha=[u(0x2600 + i) for i in range(560)], cam=(u(0x1D0A), u(0x1D0E))))
        sai.append(fotos)
    return sai


def mega(casos, ini):
    sys.argv = ['x', 'nada']
    import luta; S0 = luta.S_; from luta import S_ as _s
    from luta import t, u8, u16, u32, poke8, roda, simb, ate_o_quarto, entra
    import ctypes as C, roteiros, functools; S_ = functools.lru_cache(None)(S0)
    from rom import Cena, Roteiro
    ate_o_quarto(); M = simb['mem']
    for i, v in enumerate(ini['hist']): poke8(M + i, v)
    entra(CENA, CX, CY, 0); roda(200)
    O, T, r = S_('obj'), t.var('tam_obj'), Roteiro(Cena(CENA).roteiro)
    core = t.core; core.retro_serialize_size.restype = C.c_size_t; n = core.retro_serialize_size(); base = C.create_string_buffer(n); core.retro_serialize(base, C.c_size_t(n))
    cod = u32(S_('cod')); from pathlib import Path as P
    import inspect
    lug = (u32(S_('cob')) & 0xFFFF) + 5600
    rom = P('out/juiz/rom.bin').read_bytes(); sai = []
    verd = roteiros.Traduzido(Cena(CENA).roteiro, lambda a, b: 0, lambda a, b: 0, {'na_hora': 1}); tam = len(verd.codigo) + 40
    # o codigo da cena esta numa vaga trocavel: copia pela propria ROM (o banco e o do desvio); so os objetos dormem, e o que testamos usa o programa novo
    esc = lambda e, v: poke8(e, v & 255)
    from types import SimpleNamespace as NS
    for c in casos:
        core.retro_unserialize(base.raw, C.c_size_t(n)); e = c['eu']
        prog = c['prog']; cmds, p = {}, 0
        from rom import instrucao
        d = bytes(prog)
        class R:
            def __init__(s, k): s.n, s.cmd, s.funcoes, s.dados = 1, dict(CM), [], d
            alvo = staticmethod(Roteiro.alvo)
        CM = {}; B = 64
        while p < len(d): i = instrucao(d, p); CM[p] = i; p += len(i)
        velho = roteiros.Roteiro; roteiros.Roteiro = R
        try: tr = roteiros.Traduzido(0, lambda a, b: 0, lambda a, b: 0, {'na_hora': 1})
        finally: roteiros.Roteiro = velho
        cg = list(tr.codigo)
        # os desvios sao absolutos: somam o lugar do programa
        for p_, i in CM.items():
            from rom import DESVIO
            if i[0] in DESVIO:
                q = tr.onde[p_]; k = q + (1 if cg[q] in (0x10,) else 1 + DESVIO[i[0]]); v = (cg[k] << 8 | cg[k + 1]) + B; cg[k], cg[k + 1] = v >> 8, v & 255
        for i in range(r.n): esc(O + T * i + 20, 0 if i == 1 and c['op'] == 'D9' else 1); [esc(O + T * i + k, 0) for k in (4, 5, 16, 17, 23, 27, 80)]; [esc(O + T * i + k, v) for k, v in zip((6, 8, 15, 18, 7, 35, 36, 37, 84), ini['resto'][i])]
        for i, v in enumerate(c['mem']): esc(M + i, v)
        esc(S_('sorteado'), 77)
        for i, v in enumerate(c['itens']): esc(S_('item_num' if i < 256 else 'item_qtd') + (i & 255), v)
        for i, v in enumerate(ini['ouro'][::-1]): esc(S_('ouro') + 1 + i, v)
        for i, v in enumerate(ini['fichas']): esc(S_('regras_fica') + 609 - i, v)
        for i, v in enumerate(ini['grupo']): esc((S_('grupo') + i) if i < 3 else S_('reserva') + i - 3, 0xFF if v & 0x80 else v)
        for i in range(r.n):
            for k, v in enumerate(ini['pos'][i]): esc(O + T * i + 2 * k, v >> 8); esc(O + T * i + 2 * k + 1, v)
        for k, v in enumerate(ini['cam']): esc(S_('cam_x' if not k else 'cam_y'), v * 8 >> 8); esc(S_('cam_x' if not k else 'cam_y') + 1, v * 8)
        for i, v in enumerate(cg): esc(lug + B + i, v)
        ptr = (u32(S_('cob')) & 0xFFFF0000) | lug
        for k in range(4): esc(S_('cod') + k, ptr >> (24 - 8 * k))
        b = O + T * e; esc(b + 20, 0); esc(b + 21, 0); esc(b + 42, B >> 8); esc(b + 43, B); esc(b + 16, 0); esc(b + 23, 0); esc(b + 27, 0); esc(b + 19, 1)
        fotos, q = [], 0
        for f in QUADROS:
            roda(f - q, *c['bot'].get('m', [])); q = f
            ob = [(u8(O + T * i + 6), u8(O + T * i + 8), u16(O + T * i), u16(O + T * i + 2), u8(O + T * i + 7), u8(O + T * i + 15), u8(O + T * i + 18)) for i in range(r.n)]
            fotos.append(dict(mem=[u8(M + i) for i in range(1024)], num=[u8(M + 1024 + i) for i in range(6)], ob=ob, itens=[u8(S_('item_num' if i < 256 else 'item_qtd') + (i & 255)) for i in range(512)],
                              ouro=[u8(S_('ouro') + 3 - i) for i in range(3)], grupo=[(lambda v: 0x80 if v == 0xFF else v)(u8(S_('grupo') + i if i < 3 else S_('reserva') + i - 3)) for i in range(9)],
                              ficha=[u8(S_('regras_fica') + 609 - i) for i in range(560)], cam=(u16(S_('cam_x')) >> 3, u16(S_('cam_y')) >> 3)))
        sai.append(fotos)
    return sai


if __name__ == '__main__':
    P = Path('out/juiz')
    if sys.argv[1:2] in (['--s'], ['--m']):
        L = sys.argv[1]; k = sys.argv[2]
        casos = json.loads((P / f'com_casos{k}.json').read_text()) if (P / f'com_casos{k}.json').exists() and k != 'ini' else None
        v = snes(casos) if L == '--s' else mega(casos, json.loads((P / 'com_ini.json').read_text()))
        (P / (f'com_ini.json' if casos is None else f'com{L[2]}{k}.json')).write_text(json.dumps(v)); sys.exit()

    ops = [q.upper() for q in sys.argv[1].split(',')] if len(sys.argv) > 1 and sys.argv[1] else list(FORMAS)
    vezes = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    eu_ = [sys.executable, '-B', __file__]
    if not (P / 'com_ini.json').exists(): subprocess.run(eu_ + ['--s', 'ini'], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    ini, casos = json.loads((P / 'com_ini.json').read_text()), []
    # objetos que se pode comparar: gente na tela, no mesmo lugar nos dois
    boa = [g[0] for g in ini['objetos'] if g[1] == 4 and g[4]]
    for op in ops:
        for k in range(vezes):
            r = random.Random(f'{op}{k}'); eu = boa[k % len(boa)]; x0, y0 = ini['pos'][eu][0] >> 8, ini['pos'][eu][1] >> 8
            mem = [r.randrange(256) for _ in range(1024)]
            for v, q in ((4, x0), (5, y0)): mem[0x200 + 2 * v] = q + r.randrange(-3, 4); mem[0x201 + 2 * v] = 0
            mem[0x20C] &= 3; mem[0x3FC] = 0        # 7F03FC: conta do D9
            itens = [0] * 512
            for j in r.sample(range(1, 240), 40): z = r.randrange(256); itens[z] = j; itens[256 + z] = r.randrange(1, 100)
            casos.append(dict(op=op, eu=eu, prog=antes_de(op, r) + caso(op, r, ini['n'], eu, x0, y0), mem=mem, itens=itens, bot={}))
    N = 3; partes = [casos[i::N] for i in range(N)]; pr = []
    for i, c in enumerate(partes):
        (P / f'com_casos{i}.json').write_text(json.dumps(c))
        for L in ('--s', '--m'): pr.append((L, subprocess.Popen(eu_ + [L, str(i)], stderr=open(P / f'com_erro{L[2]}{i}.txt', 'w'), stdout=subprocess.DEVNULL)))
    for L, q in pr: q.wait()
    ruins, saida = {}, []
    for i, c in enumerate(partes):
        a, b = (json.loads((P / f'com{L}{i}.json').read_text()) for L in 'sm')
        for k, (cs, fa, fb) in enumerate(zip(c, a, b)):
            dif = []
            for q, s, m in zip(QUADROS, fa, fb):
                for n in s:
                    if n == 'mem' and cs['op'] == 'D9': s[n][0x3FC] = m[n][0x3FC]     # a conta do D9 do SNES; a nossa fica em roteiro.c
                    if n == 'ob':
                        for j, (x, y) in enumerate(zip(s[n], m[n])):
                            if cs['op'] == '0C' and j != cs['eu']: continue      # acordou: segue a vida dela
                            if x[0] in (7, 128) and y[0] == x[0]: continue        # quem nao tem desenho ou esta fora
                            for nome, u, v in zip(('tipo', 'olha', 'x', 'y', 'visivel', 'vel', 'compasso'), x, y):
                                if u != v: dif.append((q, f'obj{"" if j != cs["eu"] else " EU"} {j} {nome}', u, v))
                    elif n == 'ficha' and cs['op'] == 'D5': dif += [(q, f'ficha[{j:X}]', u, v) for j, (u, v) in enumerate(zip(s[n], m[n])) if u != v and j % 80 < 0x2B]       # os numeros derivados o SNES so refaz no menu
                    elif n == 'cam' and all(abs(u - v) <= 1 for u, v in zip(s[n], m[n])): pass        # a camera do SNES anda um quadro depois
                    elif list(s[n]) != list(m[n]): dif += [(q, f'{n}[{j:X}]', u, v) for j, (u, v) in enumerate(zip(s[n], m[n])) if u != v][:4]
            ruins.setdefault(cs['op'], []).append(bool(dif))
            if dif: saida.append(f"{cs['op']} obj {cs['eu']} prog {bytes(cs['prog']).hex()} | " + '; '.join(f'q{q} {n}: SNES {u} nossa {v}' for q, n, u, v in dif[:7]) + (f' ... {len(dif)}' if len(dif) > 7 else ''))
    (P / 'comandos.txt').write_text('\n'.join(saida), encoding='utf8')
    vistos = set()
    for l in saida:
        if l[:2] not in vistos: vistos.add(l[:2]); print(l[:190])
    print('comandos', len(ruins), 'iguais em todos os casos', sum(not any(v) for v in ruins.values()), '| diferentes:', ' '.join(f'{k}({sum(v)}/{len(v)})' for k, v in ruins.items() if any(v)))

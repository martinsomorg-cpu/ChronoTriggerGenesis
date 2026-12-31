"""Todo F1 (cor na tela inteira) do jogo, disparado direto no roteiro da cena, nos dois consoles. juiz_tinta.py so ve os que rodam sozinhos (15 de 162).
python testes/juiz_clarao.py PASTA [cenas]      CTMD_ROM/CTMD_SIMB escolhem a nossa ROM; REUSA=1 usa o SNES ja medido; ate 8 processos.
Cada caso: a cena com 240 quadros, tudo parado, o objeto dono do comando pula para ele; uma imagem a cada 10 quadros, 16 imagens. Nota: a maior diferenca media por bloco de 32 pontos, menos a que ja havia antes do clarao."""
import sys, os, json, subprocess, ctypes as C; from pathlib import Path; import numpy as np
sys.path[:0] = ['ferramentas', 'testes']
from rom import ROM, CENAS, Cena, Roteiro, SAIDAS, u16 as r16
NF, PASSO = 16, 10
OP = int(os.environ.get('COMANDO', 'F1'), 16)      # COMANDO=2E: as luzes que mexem nas cores do cenario (2E 4x clareia, 5x escurece), em vez do F1
def casos():
    L = []
    for n in range(512):
        try: c = Cena(n); r = Roteiro(c.roteiro)
        except Exception: continue
        f = sorted((v, ob) for ob, q in enumerate(r.funcoes) for v in q if isinstance(v, int)); vistos = set(); K = []
        ordem = sorted(r.cmd); inicios = set()
        for o, i in sorted(r.cmd.items()):
            if i[0] != OP or tuple(i[:5]) in vistos: continue
            if OP == 0xF1 and not (i[1] and i[1] & 31) or OP == 0x2E and i[1] >> 4 not in (4, 5): continue
            vistos.add(tuple(i[:5])); d = [ob for v, ob in f if v <= o]
            if OP == 0x2E:                          # varias luzes seguidas: comeca na primeira
                q = ordem.index(o)
                while q and r.cmd[ordem[q - 1]][0] == 0x2E: q -= 1
                o = ordem[q]
                if o in inicios: continue
                inicios.add(o); d = [ob for v, ob in f if v <= o]
            if d: K.append((o, d[-1], list(i)))
        if not K: continue
        z = c.prop; h = ROM[CENAS + n * 14:][:14]; pts = [(x, y) for y in range(z.shape[0]) for x in range(z.shape[1]) if z[y, x, 2] & 3 and not z[y, x, 2] & 4 and h[10] <= x <= h[12] and h[11] <= y <= h[13]]
        L.append((n, *(pts[len(pts) // 2] if pts else (8, 8)), K))
    return L
def lugar(tr, rom, cod):
    """O roteiro traduzido aqui, sem os dados do conversor, pode ter outro tamanho que o da ROM (copias de mapa que so o conversor conhece). Devolve a funcao que leva o lugar do comando no SNES ao lugar dele no codigo da ROM."""
    from difflib import SequenceMatcher
    a = bytes(tr.codigo); base = max(range(cod & 0x7FFFF, len(rom), 0x80000), key=lambda b: sum(x == y for x, y in zip(a[:200], rom[b:b + 200]))); r = rom[base:base + len(a) + 600]
    blocos = [q for q in SequenceMatcher(None, a, r, False).get_matching_blocks() if q.size > 2]
    def acha(p):
        k = tr.onde[p]; antes = [k - q.a + q.b for q in blocos if q.a <= k - 1 < q.a + q.size and q.size > 5]      # o comando de antes e igual nos dois: o nosso vem logo depois dele (a luz do cenario pode ter outra forma)
        if antes and (OP == 0x2E or r[antes[0]:antes[0] + 2] == a[k:k + 2]): return antes[0]
        perto = [k - q.a + q.b for q in blocos if q.a - 12 <= k <= q.a + q.size + 12]; bons = [v + d for v in perto for d in range(-6, 7) if r[v + d:v + d + 2] == a[k:k + 2]]
        return min(bons, key=lambda v: min(abs(v - w) for w in perto)) if bons else None
    return acha
def tira(foto): a = np.asarray(foto().convert('RGB').crop((0, 0, 256, 224)), np.float32); return a.reshape(7, 32, 8, 32, 3).mean((1, 3)), a[::4, ::4].astype(np.uint8)
def corre(lado, L, P):
    H = Path('out/historia/historia.bin').read_bytes()
    if lado == 's':
        import passeio; velho = Path.read_bytes
        for n, x, y, K in L:
            def troca(a):
                r = bytearray(velho(a))
                if a.suffix == '.sfc':
                    for p in range(SAIDAS + r16(SAIDAS + 10), SAIDAS + r16(SAIDAS + 12), 7): r[p + 3:p + 7] = bytes([n & 255, n >> 8 | 2, x, y])
                return bytes(r)
            Path.read_bytes = troca; o = passeio.Passeio('feira'); Path.read_bytes = velho; poe = lambda a, v: setattr(C.c_uint8.from_address(o.ram + a), 'value', v & 255); u = o.u8
            for i, v in enumerate(H): poe(0x10000 + i, v)
            poe(0x10000, 0)
            for _ in range(400):
                if o.u16(0x100) == n: break
                o.roda(1, 'DOWN')
            o.roda(240); b = o.estado(); R = []; ficou = o.u16(0x100) == n
            for onde, e, _ in K if ficou else []:
                o.restaura(b)
                for i in range(u(0x12000)): poe(0x1000 + 2 * i, u(0x1000 + 2 * i) & 0x7F | (0 if i == e else 0x80)); [poe(k + 2 * i, 0) for k in (0x1A01, 0x1A80, 0x1900, 0x1901, 0x1980, 0x1981, 0x1B80)]
                for k in range(8): poe(0x1C00 + 2 * e, 0)
                F = [tira(o.foto)]; poe(0x1180 + 2 * e, onde); poe(0x1181 + 2 * e, onde >> 8); poe(0x1001 + 2 * e, 1)
                for _ in range(NF): o.roda(PASSO); F.append(tira(o.foto))
                R.append(F)
            np.savez(P / f'{n}_s.npz', b=np.array([[f[0] for f in F] for F in R]), f=np.array([[f[1] for f in F] for F in R]))
    else:
        import pula, testar as t, roteiros; core, simb, var, roda, poke8, poke16, u8, ate_o_quarto = (getattr(pula, k) for k in 'core simb var roda poke8 poke16 u8 ate_o_quarto'.split())
        NOSSA = Path(os.environ.get('CTMD_ROM', 'out/rom.bin')).read_bytes(); ate_o_quarto(); core.retro_serialize_size.restype = C.c_size_t; T_ = core.retro_serialize_size(); guarda = lambda: (lambda b: (core.retro_serialize(b, C.c_size_t(T_)), b)[1])(C.create_string_buffer(T_)); volta = lambda b: core.retro_unserialize(b, C.c_size_t(T_)); b0 = guarda(); O, T, d = simb['obj'], t.var('tam_obj'), simb['destino']
        for n, x, y, K in L:
            volta(b0)
            for i, v in enumerate(H): poke8(simb['mem'] + i, v)
            poke8(simb['mem'], 0); poke16(d, n); poke8(d + 2, 1); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(simb['saindo'], 1); roda(2)
            for _ in range(700):
                if var('cena_atual') == n and not var('saindo', u8): break
                roda(1)
            roda(240); b = guarda(); R = []; tr = roteiros.Traduzido(Cena(n).roteiro, lambda a, b: 0, lambda a, b: 0, {'na_hora': 1}); ficou = var('cena_atual') == n; acha = lugar(tr, NOSSA, t.u32(simb['cod'])) if ficou else None
            for onde, e, _ in K if ficou else []:
                volta(b); pc = acha(onde)
                if pc is None: print('sem lugar', n, hex(onde), file=sys.stderr, flush=True); R.append([tira(t.foto)] * (NF + 1)); continue
                for i in range(tr.n): poke8(O + T * i + 20, 0 if i == e else 1); [poke8(O + T * i + z, 0) for z in (4, 5, 16, 17, 23, 27, 80)]
                F = [tira(t.foto)]; q = O + T * e; poke16(q + 42, pc); poke8(q + 21, 0); poke8(q + 16, 0); poke8(q + 19, 1)
                for _ in range(NF): roda(PASSO); F.append(tira(t.foto))
                R.append(F)
            np.savez(P / f'{n}_m.npz', b=np.array([[f[0] for f in F] for F in R]), f=np.array([[f[1] for f in F] for F in R]))
    os._exit(0)
if __name__ == '__main__':
    P = Path(sys.argv[1]); P.mkdir(parents=True, exist_ok=True)
    if os.environ.get('LADO'): corre(os.environ['LADO'], json.loads(os.environ['CASOS']), P)
    L = casos()
    if len(sys.argv) > 2: q = [int(v) for v in sys.argv[2].split(',')]; L = [l for l in L if l[0] in q]
    lados = 'm' if os.environ.get('REUSA') else 'sm'; N = 8 // len(lados)
    R = [subprocess.Popen([sys.executable, '-B', *sys.argv], env=dict(os.environ, LADO=l, CASOS=json.dumps(L[i::N])), stdout=subprocess.DEVNULL, stderr=open(P / f'erro_{l}{i}.txt', 'w')) for l in lados for i in range(N) if L[i::N]]; [r.wait() for r in R]
    notas, fora, sem = [], [], 0; SEM = ''.join(f.read_text() for f in P.glob('erro_m*.txt')) + '\n'
    for n, x, y, K in L:
        try: s, m = (np.load(P / f'{n}_{l}.npz')['b'] for l in 'sm')
        except FileNotFoundError: fora.append(n); continue
        if not len(s) or not len(m): fora.append(n); continue
        for k, (onde, e, i) in enumerate(K):
            if np.abs(m[k] - m[k][:1]).max() == 0 and len(m[k]) > 1 and f'sem lugar {n} {hex(onde)}\n' in SEM: sem += 1; continue
            base = np.abs(s[k][0] - m[k][0]); cresce = lambda a: a - a[:1]
            d = [min(float(np.maximum(np.abs(s[k][j] - m[k][g]) - base, 0).mean()) for g in range(max(1, j - 2), min(NF, j + 2) + 1)) for j in range(1, NF + 1)]; muda = float(np.abs(cresce(s[k])).mean((1, 2, 3)).max())
            notas.append((round(max(d), 1), n, '%x' % onde, '.'.join('%02X' % v for v in i), int(np.argmax(d)) + 1, round(muda, 1)))
    notas.sort(reverse=True); (P / 'notas.json').write_text(json.dumps(notas)); v = [a[0] for a in notas]
    print(f'{len(notas)} claroes em {len({a[1] for a in notas})} cenas; sem medida: {fora} e {sem} sem lugar; media {np.mean(v):.2f}; acima de 8: {sum(a > 8 for a in v)}; acima de 15: {sum(a > 15 for a in v)}')
    for a in notas[:40]: print(*a)

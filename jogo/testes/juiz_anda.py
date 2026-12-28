"""Juiz da caminhada: os mesmos botoes nos dois consoles, na mesma cena, e a posicao do lider comparada quadro a quadro (paredes, rampas, degraus, gente, correr).
python testes/juiz_anda.py CENA X Y [QUADROS] [SEMENTE]          entra na cena pelo bloco (X, Y)
python testes/juiz_anda.py estados SNES.sta MD.sta [QUADROS]     continua de dois estados do mesmo ponto
Direcoes sorteadas, com trechos longos; se der diferenca, acerta a nossa posicao pela do SNES e segue. Mostra cada lugar diferente uma vez."""
import sys, json, subprocess, random, os
sys.path[:0] = ['ferramentas', 'testes']
def botoes(n, seed):
    r, out = random.Random(seed), []
    D = [['UP'], ['DOWN'], ['LEFT'], ['RIGHT'], ['UP', 'LEFT'], ['UP', 'RIGHT'], ['DOWN', 'LEFT'], ['DOWN', 'RIGHT']]
    while len(out) < n:
        d = r.choice(D); k = r.choice([3, 9, 20, 45, 90]); c = ['B'] if r.random() < .3 else []
        out += [d + c] * k + ([[]] * r.choice([0, 0, 1, 5]))
    return out[:n]
def lado(L, a):
    bs = botoes(a['n'], a['seed'])
    if L == 's':
        from passeio import Passeio
        if a.get('snes'): o = Passeio(lider=1); o.restaura(open(a['snes'], 'rb').read())
        else:
            from entra_snes import entra
            o = entra(a['cena'], a['x'], a['y'], a.get('grupo')); hist = [o.u8(0x10000 + i) for i in range(0x200)]; o.roda(150)
        def qual(): return next((k for k in range(1, 48) if o.u8(0x1100 + 2 * k) == 0), 1)       # o lider muda de numero de uma cena para outra
        l = qual()
        import ctypes as C
        pos = lambda: (o.u16(0x1800 + 2 * l), o.u16(0x1880 + 2 * l)); cena = lambda: o.u16(0x100); livre = lambda: o.u8(0x154)
        def fila():                         # os outros dois: onde estao, pose e lado
            f = []
            for t in (1, 2):
                for k in range(1, 48):
                    if o.u8(0x1100 + 2 * k) == t: f.append((o.u16(0x1800 + 2 * k), o.u16(0x1880 + 2 * k), o.u8(0x1680 + 2 * k), o.u8(0x1600 + 2 * k))); break
            return f
        out = [(*pos(), cena(), hist if not a.get('snes') else 0)]
        cam = [0]
        for b in bs: o.roda(1, *b); l = qual(); cam.append([(o.u16(0x1D0A) << 3) & 1023, (o.u16(0x1D0E) << 3) & 1023]); out.append((*pos(), cena(), o.u8(0x155), o.u8(0x1EB) >> 1 if o.u8(0x1EB) < 128 else 255, o.u8(0x1680 + 2 * l), o.u8(0x1600 + 2 * l), fila(), int(o.u8(0x11F) != 0 and o.u8(0x162) == 0 and (o.u8(0x119) == 15 or (o.u8(0x117) > 127 and o.u8(0x119) > 1)))))
        return [out, cam]
    import testar as t
    from testar import var, u8, u16, simb, roda
    from pula import poke8
    ref = json.load(open(a['ref']))[0]
    if a.get('md'): import md_estado; md_estado.carrega(a['md'])
    else:
        from pula import ate_o_quarto, entra
        ate_o_quarto(); [poke8(simb['grupo'] + i, v) for i, v in enumerate(a.get('grupo') or [])]; [poke8(simb['mem'] + i, v) for i, v in enumerate(ref[0][3])]     # a mesma altura da historia
        entra(a['cena'], a['x'], a['y'], 1); roda(150)
    def fila():
        f = []
        for t in (0, 1):
            k = u8(simb['seguidor'] + t)
            if k != 255: b = O + k * T; f.append((u16(b), u16(b + 2), u8(b + 28), u8(b + 8)))
        return f
    T, O = var('tam_obj'), simb['obj']; e = O + var('lider', u8) * T
    def poe(x, y): [poke8(O + var('lider', u8) * T + i, v) for i, v in enumerate((x >> 8, x & 255, y >> 8, y & 255))]
    mexido, ant_c = (u16(e), u16(e + 2)) != tuple(ref[0][:2]), var('cena_atual'); poe(ref[0][0], ref[0][1]); out = [ref[0]]; cam = [0]
    for q, b in enumerate(bs):
        roda(1, *b); e = O + (var('lider', u8) if var('lider', u8) != 255 else 0) * T; cam.append([var('cam_x') & 1023, var('cam_y') & 1023]); x, y, c = u16(e), u16(e + 2), var('cena_atual'); out.append((x, y, c, var('atrasos'), var('nivel', u8), var('encostado', u8), u8(e + 28), u8(e + 8), fila(), int(var('explora', u8) != 0 and (u8(simb['fala_estado']) == 0 or u8(simb['fala_solta']) != 0) and (var('brilho', u8) == 15 or var('saindo', u8) > 1)))); r = ref[q + 1]
        if c != r[2]: break
        if c != ant_c: mexido, ant_c = False, c
        if mexido: cam[-1] = None            # o juiz empurrou o lider nesta cena: a camera ja nao serve de prova
        if (x, y) != tuple(r[:2]) and len(r) > 7 and r[-1] and out[-1][-1]: poe(*r[:2]); mexido = True
    return [out, cam]
if __name__ == '__main__':
    if sys.argv[1] == '-l':
        a = json.load(open(sys.argv[3])); from pathlib import Path; Path(sys.argv[4]).write_text(json.dumps(lado(sys.argv[2], a))); os._exit(0)
    a = {}
    if sys.argv[1] == 'estados': a.update(snes=sys.argv[2], md=sys.argv[3]); resto = sys.argv[4:]
    else: a.update(cena=int(sys.argv[1]), x=int(sys.argv[2]), y=int(sys.argv[3])); resto = sys.argv[4:]
    g = os.environ.get('GRUPO'); a['grupo'] = list(map(int, g.split(','))) if g else None
    a['n'] = int(resto[0]) if resto else 1500; a['seed'] = int(resto[1]) if len(resto) > 1 else 1
    k = f'out/juiz/anda{os.getpid()}'; a['ref'] = k + '_s.json'; json.dump(a, open(k + '.json', 'w'))
    for L in 'sm': subprocess.run([sys.executable, __file__, '-l', L, k + '.json', f'{k}_{L}.json'], stdout=subprocess.DEVNULL, stderr=open(k + '.err', 'w'))
    (s, cs), (m, cm) = [json.load(open(f'{k}_{L}.json')) for L in 'sm']; ruim_c = [q for q in range(1, min(len(cs), len(cm))) if s[q][2] == m[q][2] and cm[q] and s[q][-1] and m[q][-1] and any(abs((a & ~7) - (b & ~7)) not in (0, 8, 1016) for a, b in zip(cs[q], cm[q]))]; bs = botoes(a['n'], a['seed']); dif, andou, mando, lentos, pose, gente = {}, 0, 0, 0, {}, {}
    for q in range(1, min(len(s), len(m))):
        andou += s[q][:2] != s[q - 1][:2]
        if len(s[q]) < 8 or not (s[q][-1] and m[q][-1] and s[q - 1][-1] and m[q - 1][-1]): mando += 1; s[q][:2] = m[q][:2]; continue       # conversa, cena ou troca de cena num dos dois
        if s[q][:2] != m[q][:2] and m[min(q + 1, len(m) - 1)][3] != m[q - 2 if q > 1 else 0][3]: lentos += 1; continue       # o nosso motor perdeu este quadro
        if s[q][:2] == m[q][:2] and s[q][5:7] != m[q][6:8]: pose.setdefault((tuple(s[q][5:7]), tuple(m[q][6:8])), [0, q])[0] += 1
        if s[q][7] != m[q][8]: gente.setdefault(str([[x - y for x, y in zip(i, j)] for i, j in zip(s[q][7], m[q][8])]), [0, q])[0] += 1
        if s[q][:2] != m[q][:2]:
            c = (s[q - 1][0] >> 8, s[q - 1][1] >> 8, '+'.join(bs[q - 1]))
            dif.setdefault(c, [0, q, s[q - 1][:2], [s[q][i] - s[q - 1][i] for i in (0, 1)], [m[q][i] - s[q - 1][i] for i in (0, 1)], s[q][3:], m[q][4:]])[0] += 1
    print('cena', s[0][2], 'comando diferente', mando, 'atrasos', lentos, 'quadros', min(len(s), len(m)) - 1, 'andando', andou, 'iguais', min(len(s), len(m)) - 1 - sum(v[0] for v in dif.values()), 'camera', len(ruim_c), ruim_c[:1], 'fim', s[len(m) - 1][2], m[-1][2])
    for c, v in sorted(dif.items(), key=lambda z: -z[1][0])[:12]: print('  bloco', c[:2], c[2], 'x%d' % v[0], 'q', v[1], 'de', v[2], 'SNES anda', v[3], 'nossa', v[4], 'andar/toque/pose/lado', *v[5:])
    for x in () if os.environ.get('GUARDA') else ('.json', '_s.json', '_m.json', '.err'): os.remove(k + x)
    if pose: print('  pose e lado (SNES, nossa):', sum(v[0] for v in pose.values()), sorted(pose.items(), key=lambda z: -z[1][0])[:5])
    if gente: print('  os outros dois (x, y, pose, lado: SNES menos nossa):', sum(v[0] for v in gente.values()), sorted(gente.items(), key=lambda z: z[1][1])[:3])

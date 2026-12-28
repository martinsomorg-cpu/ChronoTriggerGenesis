"""Juiz das portas que abrem sozinhas: em cada porta das cenas prontas, o lider chega por baixo nos dois consoles e o pedaco da porta e comparado.
python testes/juiz_portas.py [CENA...]     (folha em out/portas.png: antes e depois, SNES | nosso)"""
import sys, os, json, subprocess
sys.path[:0] = ['ferramentas', 'testes']
import numpy as np
from PIL import Image
def lista(cs):
    from rom import portas, Cena
    L = []
    for c in cs:
        for g in portas(c):
            gx = [(x, y) for x, y, k in g if k]; x, y = gx[0]; L.append((c, x, y, len(g)))
    return L
def lado(L, casos, tol=60):
    out = []
    if L == 's':
        from entra_snes import entra
    else:
        import testar as t; from testar import var, u16, simb, roda, foto; from pula import entra as em, ate_o_quarto; ate_o_quarto()
    for i, (c, x, y, n) in enumerate(casos):
        if L == 's': o = entra(c, x, y + 2); o.roda(150); f = o.foto; r = o.roda; p = lambda: o.pos()
        else: em(c, x, y + 2, 1); roda(150); f = foto; r = roda; p = lambda: (u16(simb['obj'] + var('lider', t.u8) * var('tam_obj')) / 16, u16(simb['obj'] + var('lider', t.u8) * var('tam_obj') + 2) / 16)
        a = p(); f().convert('RGB').save(f'out/juiz/porta_{L}{i}a.png'); r(int(os.environ.get('Q', 18)), 'UP'); f().convert('RGB').save(f'out/juiz/porta_{L}{i}b.png'); out.append([a, p()])
    return out
if __name__ == '__main__':
    if sys.argv[1:2] == ['-l']: json.dump(lado(sys.argv[2], json.load(open(sys.argv[3]))), open(sys.argv[4], 'w')); os._exit(0)
    casos = lista([int(a) for a in sys.argv[1:]] or [1, 3, 4, 12, 129, 130, 131]); json.dump(casos, open('out/juiz/portas.json', 'w'))
    ps = [subprocess.Popen([sys.executable, __file__, '-l', L, 'out/juiz/portas.json', f'out/juiz/portas_{L}.json'], stdout=subprocess.DEVNULL, stderr=open(f'out/juiz/portas_{L}.err', 'w')) for L in 'sm']; [q.wait() for q in ps]
    s, m = [json.load(open(f'out/juiz/portas_{L}.json')) for L in 'sm']; W = Image.new('RGB', (4 * 130, 114 * len(casos)))
    for i, c in enumerate(casos):
        I = [[Image.open(f'out/juiz/porta_{L}{i}{k}.png').crop((0, 0, 256, 224)) for k in 'ab'] for L in 'sm']
        mud = [int((np.abs(np.asarray(z[0]).astype(int) - np.asarray(z[1])).max(2) > 40).sum()) for z in I]
        d = float((np.abs(np.asarray(I[0][1]).astype(int) - np.asarray(I[1][1])).max(2) > 60).mean() * 100)
        print(c, 'lider SNES', s[i], 'nosso', m[i], 'pontos que mudaram', mud, 'diferenca final %.1f%%' % d)
        for j, z in enumerate([I[0][0], I[0][1], I[1][0], I[1][1]]): W.paste(z.resize((128, 112)), (j * 130, i * 114))
    W.save('out/portas.png')

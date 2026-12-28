"""Juiz da caminhada em todas as cenas que ja estao no jogo, entrando por cada porta que leva a elas na ROM: python testes/anda_todas.py [QUADROS] [PROCESSOS] [CENA...]"""
import re, subprocess, sys; from concurrent.futures import ThreadPoolExecutor
sys.path[:0] = ['ferramentas', 'testes']
from rom import saidas
N, P = (sys.argv[1:] + ['1500', '4'][len(sys.argv) - 1:])[:2] if len(sys.argv) < 3 else sys.argv[1:3]
prontas = {int(m) for m in re.findall(r'juiz_nao|sai_[a-z_]*?(\d+)\[', open('src/dados.c', encoding='utf8').read()) if m}
quero = set(map(int, sys.argv[3:])) or prontas
E = {}
for c in range(512):
    for s in saidas(c):
        if s[4] in quero: E.setdefault(s[4], set()).add((s[7], s[8]))
L = [(c, x, y) for c in sorted(E) for x, y in sorted(E[c])[:3]]
def um(t):
    r = subprocess.run([sys.executable, 'testes/juiz_anda.py', *map(str, t), N, '3'], capture_output=True, text=True).stdout
    return t, r.strip()
print(len(L), 'entradas;', 'sem porta na ROM:', sorted(quero - set(E)))
soma, fora, lento = [0, 0, 0], 0, 0
with ThreadPoolExecutor(int(P)) as ex:
    for t, r in ex.map(um, L):
        m = re.search(r'diferente (\d+) atrasos (\d+) quadros (\d+) andando (\d+) iguais (\d+)', r)
        if m: d, z, q, a, i = map(int, m.groups()); fora += d; lento += z; soma[0] += q; soma[1] += a; soma[2] += i
        print(t, 'IGUAL' if m and q == i and a else 'SEM ANDAR' if m and not a and q == i else 'DIFERE', r[:900] if not m or q != i else r[:80] + ' ' + ' '.join(z.strip() for z in r.splitlines() if 'pose e lado' in z or 'outros dois' in z), flush=True)
print('TOTAL quadros %d, andando %d, iguais %d' % tuple(soma), 'comando diferente', fora, 'atrasos nossos', lento)

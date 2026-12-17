"""Memoria livre do SGDK (heap) depois do comeco: anda pelos blocos (u16 tamanho, bit 0 = usado). Fila de copias nula = sem memoria."""
import sys, re; sys.path.insert(0,'ferramentas'); sys.path.insert(0,'testes')
from pula import *
txt = open('out/symbol.txt').read()
bend = int(re.search(r"^([0-9a-f]+) B _bend$", txt, re.M)[1], 16) & 0xFFFF
dq = int(re.search(r"^([0-9a-f]+) B dmaQueues$", txt, re.M)[1], 16) & 0xFFFF
def anda():
    a = (bend + 1) & ~1; livre = maior = 0; usados = []
    while a < 0xF600:
        t = u16(a)
        if t == 0: break
        n = t & ~1
        if t & 1: usados.append(n)
        else: livre += n; maior = max(maior, n)
        a += n
    return livre, maior, usados
while var("fita_quadro") < 600: roda(1)
print('menu: fila %x' % u32(dq), 'livre/maior/usados', anda(), flush=True)
l, m, _ = anda()
if not u32(dq) or m < 3074: sys.exit('POUCA MEMORIA: o Battle Mode nao abre (precisa de 3074 seguidos)')

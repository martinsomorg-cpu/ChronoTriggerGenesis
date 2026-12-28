"""Alguem escreve por cima dos desenhos fixos da caixa de texto? Entra em cada cena, anda para os lados e compara a VRAM da caixa com o cartucho.
Uso: python testes/caixa_limpa.py [cenas,separadas]"""
import sys; sys.path.insert(0, 'ferramentas')
import re
from pathlib import Path
from pula import *
from cenas_feitas import CENAS
from rom import ROM as S, CENAS as T, Cena
h = Path('src/dados.h').read_text('utf8'); LIVRE = int(re.search(r'TILE_LIVRE (\d+)', h)[1]); N = int(re.search(r'N_TILES_CAIXA (\d+)', h)[1])
rom = Path('out/rom.bin').read_bytes(); ender = int(re.search(r'^([0-9a-f]+) \w tiles_caixa$', Path('out/symbol.txt').read_text(), re.M)[1], 16); certo = rom[ender:][:N * 32]
core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); buf = C.create_string_buffer(tam)
troca = b''.join(certo[i:i + 2][::-1] for i in range(0, len(certo), 2))
onde_vram = None


def vram():
    global onde_vram
    core.retro_serialize(buf, C.c_size_t(tam)); b = buf.raw
    if onde_vram is None:                   # acha a VRAM dentro do estado pelos proprios desenhos da caixa
        i = b.find(troca); s = i >= 0
        if i < 0: i = b.find(certo)
        if i < 0: return None
        onde_vram = i - LIVRE * 32, s
    i, s = onde_vram; v = b[i + LIVRE * 32:][:N * 32]
    global vazio
    vazio = b[i + 0xA000:][:0x1000]         # o mapa em branco que aparece atras da caixa
    return b''.join(v[k:k + 2][::-1] for k in range(0, len(v), 2)) if s else v


def confere(rotulo):
    v = vram()
    if v is None: sys.exit(rotulo + ': caixa nao achada na VRAM')      # teste que nao mede nada nao pode passar
    ruins = [k for k in range(N) if v[k * 32:k * 32 + 32] != certo[k * 32:k * 32 + 32]]
    if ruins: print(rotulo, 'desenhos da caixa trocados:', ruins[:20], 'de', len(ruins)); return False
    if any(vazio): print(rotulo, 'lixo no mapa em branco atras da caixa:', sum(vazio[k:k + 2] != bytes(2) for k in range(0, 0x1000, 2)), 'casas; sem lugar', var('sem_lugar', u8)); return False
    if var('sem_lugar', u8): print(rotulo, 'desenhos sem lugar na memoria de video:', var('sem_lugar', u8)); return False
    return True


if __name__ == '__main__':
    quais = [int(x) for x in sys.argv[1].split(',')] if len(sys.argv) > 1 else CENAS
    ate_o_quarto(); print('quarto', confere('quarto')); foto_ = C.create_string_buffer(tam); core.retro_serialize(foto_, C.c_size_t(tam)); mal = 0
    for n in quais:
        z = Cena(n); c = S[T + n * 14:][:14]; H, W = z.prop.shape[:2]
        L = [(x, y) for y in range(H) for x in range(W) if z.prop[y, x, 2] & 3 and not z.prop[y, x, 2] & 4 and c[10] <= x <= c[12] and c[11] <= y <= c[13]]
        for x, y in L[::max(1, len(L) // 3)][:3]:
            core.retro_unserialize(foto_, C.c_size_t(tam)); d = simb['destino']
            poke16(d, n); poke8(d + 2, 0); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(simb['saindo'], 1); roda(2)
            ok = True
            for q in range(700):
                b = ((), ('RIGHT',), ('DOWN',), ('LEFT', 'B'), ('UP',), ('A',))[q // 60 % 6]; roda(1, *(b if b != ('A',) or q % 20 < 3 else ()))
                if q % 10 == 9 and var('cena_atual') == n and not var('em_batalha', u8) and not confere(f'cena {n} em {x},{y} quadro {q}'): ok = False; break
            mal += not ok
    print('caixa limpa' if not mal else f'FALHOU em {mal} entradas')

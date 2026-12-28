"""Efeitos de tela dos golpes, lidos da ROM: o segundo interpretador da luta (CD:1609 / CD:1654, tabela de comandos em CD:16B5). Cada efeito tem ate dois roteiros
que andam juntos com o do golpe, mexem nas cores, no tremor e na camada 3 e avisam o golpe pelas mesmas variaveis (E5, D8, A9).
Uso: python ferramentas/efeitos_tela.py [efeito em hexadecimal]   (sem nada: confere o tamanho dos comandos nos roteiros do jogo inteiro)"""
import collections, sys
from rom import ROM
w = lambda a: ROM[a] | ROM[a + 1] << 8
FX, FX_REG, FX_PTR, FX_COR = 0x116240, 0x11A233, 0x11646C, 0x116000      # 4, 6, 2 e 8 bytes por item
N_ROT = 0x92
# bytes de dados depois do comando (80 a F9)
N = {c: 1 for c in range(0x80, 0xFA)}
N |= {0x84: 0, 0x86: 0, 0x89: 4, 0x8A: 4, 0x8E: 7, 0x8F: 3, 0x91: 2, 0x92: 0, 0x93: 3, 0x97: 3, 0x9C: 2, 0xA2: 4, 0xA3: 7, 0xA4: 7, 0xA7: 4, 0xA8: 9, 0xA9: 2, 0xAC: 2, 0xB1: 2, 0xBC: 5,
      0xC0: 8, 0xC2: 5, 0xC3: 0, 0xC6: 7, 0xC9: 0, 0xCA: 2, 0xCB: 2, 0xD5: 2, 0xD6: 2, 0xD8: 2, 0xD9: 2, 0xDA: 2, 0xDF: 3, 0xE1: 0, 0xEA: 2, 0xEF: 0, 0xF8: 2, 0xF9: 2}


def roteiro(n):
    """[(endereco, bytes)] do roteiro n: o primeiro item e o ritmo; segue saltos e listas (D0, D1), sem repetir"""
    a0 = 0x110000 | w(FX_PTR + 2 * n); V = {a0: ROM[a0:a0 + 1]}; F = [a0 + 1]
    while F:
        a = F.pop()
        while a not in V:
            c = ROM[a]
            if c < 0x80: V[a] = ROM[a:a + 1]; a += 1; continue
            if c == 0xFF: V[a] = ROM[a:a + 1]; break
            if c > 0xF9: raise ValueError(f'roteiro {n:02X}: comando {c:02X} em {a:06X}')
            V[a] = ROM[a:a + 1 + N[c]]
            if c in (0xD0, 0xD1):
                q = a + 2; fim = 0x120000
                while q < fim: d = 0x110000 | w(q); F.append(d); fim = min(fim, d) if d > a else fim; q += 2
                V[a] = ROM[a:q]; break
            if c in (0xCA, 0xCB, 0x91): F.append(0x110000 | w(a + 1))
            if c in (0xCA, 0x92): break
            a += 1 + N[c]
    return sorted(V.items())


if __name__ == '__main__':
    if len(sys.argv) > 1:
        e = int(sys.argv[1], 16); print('registro', ROM[FX_REG + 6 * e:FX_REG + 6 * e + 6].hex(' '), 'cores', *(ROM[FX_COR + 8 * k:FX_COR + 8 * k + 8].hex(' ') for k in ROM[FX + 4 * e + 2:FX + 4 * e + 4]))
        for k in ROM[FX + 4 * e:FX + 4 * e + 2]:
            if k != 255: print(f'roteiro {k:02X}:', '  '.join(b.hex(' ') for _, b in roteiro(k)))
        sys.exit()
    C, ruim, dono = collections.Counter(), 0, {}
    for n in range(N_ROT):
        try: L = roteiro(n)
        except ValueError as x: print(x); ruim += 1; continue
        for a, b in L:
            if b[0] >= 0x80: C[b[0]] += 1
            for k in range(a, a + len(b)):
                if dono.setdefault(k, a) != a: ruim += 1; print(f'roteiro {n:02X}: {a:06X} cai no meio de {dono[k]:06X}'); break
    print(N_ROT, 'roteiros,', ruim, 'com erro;', len(dono), 'bytes;', 'usos:', ' '.join(f'{c:02X}:{k}' for c, k in C.most_common()))
    print('buracos', sum(1 for k in range(min(dono), max(dono)) if k not in dono))
if __name__ == "__main__": import neve; neve.gera()        # os flocos da neve (src/neve_dados.h)

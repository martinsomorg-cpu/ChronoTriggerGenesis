"""Traduz os roteiros da ROM para os comandos do jogo (src/roteiro.c).
Os numeros dos comandos continuam os do original; o que muda: desvios viram posicao absoluta, objetos viram indice,
falas e personagens viram indice das nossas tabelas, e comando que ainda nao fazemos vira 'nada' (contado no PLACAR.md)."""
from collections import Counter
from rom import DESVIO, Roteiro
from batalha import INIMIGOS

# comandos que o jogo ja executa do mesmo jeito que o original
FAZ = set(bytes.fromhex("00 02 03 04 05 06 07 08 09 0A 0B 0C 0D 0E 0F 10 11 12 13 14 16 17 18 19 1A 1B 1D 1E 1F 22 21 25 26 27"
                        "48 4C 4F 51 53 56 5A 5B 5D 5F 61 63 64 65 66 67 69 6B 71 73 75 77 7C 7D 84 87 89 8A 8B 8D 8E 90 91"
                        "92 94 95 96 9C 9E 9F A0 A6 A8 A9 AA AB AC AD AE AF B0 B1 B2 B3 B4 B5 B6 B7 B8 B9 BA BC BD BB C0 C1 C2 C3 C4"
                        "88 15 20 24 34 35 36 37 38 39 3F 40 41 42 43 44 58 5E 60 6F 72 7F 8C 97 98 9D C9 CA CB D3 D4 F8"
                        "C8 CC CD CE 55 E2 CF D2 D9 DA DC DD DE DF E0 E1 E3 E4 E5 E7 E8 EA EB ED EE F0 F2 F1 F3 7A F9 FA D1"))
HEROI = {0x57: 0, 0x5C: 1, 0x62: 2, 0x6A: 3, 0x68: 4, 0x6C: 5, 0x6D: 6}
OBJETO = {0x02, 0x03, 0x04, 0x0A, 0x0B, 0x0C, 0x1E, 0x1F, 0x21, 0x25, 0x26, 0x27, 0x7C, 0x7D, 0x94, 0x98, 0x9E, 0xA8, 0xB5}    # 1o operando e objeto*2
PASSA_A_VEZ = {0x47, 0xE7, 0xF1, 0xF3, 0xF4, 0xD8}                      # no original encerram a vez do objeto (4E, E6 e F8 seguem: C0:6846, C0:3DF4, C0:3E5C)
CARREGA, NADA, CEDE = 0x82, 0x01, 0xB1
CONHECIDOS = FAZ | set(HEROI) | {0x81, 0x82, 0x83, 0x80}


def memoria(a):
    """Endereco do SNES -> posicao na nossa memoria de roteiros (1 KB), ou None."""
    return a - 0x7F0000 if 0x7F0000 <= a < 0x7F0400 else 0x400 + a - 0x7E0200 if 0x7E0200 <= a < 0x7E0203 else None


class Traduzido:
    def __init__(self, n, falas, elenco, estados):
        """falas(tabela, n) e elenco(tipo, n) devolvem indices; estados: {operandos de copia de mapa: estado do cenario}."""
        r, self.fora = Roteiro(n), Counter()
        self.total = len(r.cmd)
        self.n, onde, partes, desvios, pos, tabela = r.n, {}, [], [], 0, 0
        ordem = sorted(r.cmd)
        ids = {r.cmd[p][1] for p in ordem if r.cmd[p][0] == 0x83}
        luta = bool(ids & set(INIMIGOS))                # [SUPOSICAO] os outros (113: A6 na vaga 9) nao entram na luta
        for k, p in enumerate(ordem):
            i = r.cmd[p]
            op, a = i[0], list(i[1:])
            onde[p] = pos
            if op == 0xB8:
                tabela, novo = a[0] | a[1] << 8 | a[2] << 16, [NADA]
            elif op in HEROI:
                novo = [0x57, HEROI[op], elenco(0, HEROI[op])]
            elif op == 0x80:                                # o heroi numero a[0], se estiver no grupo: o mesmo que 57/5C/62... [SUPOSICAO]
                novo = [0x57, a[0], elenco(0, a[0])]
            elif op == 0x83:                                # inimigo: carrega o desenho e guarda quem e e a vaga para a batalha (D8)
                novo = [0x83, elenco(2, a[0]), a[0], a[1]]
            elif op == 0xD8 and luta:                       # batalha (src/batalha.c), so onde todos os inimigos ja lutam
                novo = [0xD8] + a
            elif op in (0x81, 0x82):
                novo = [CARREGA, {0x81: 0, 0x82: 1}[op], elenco({0x81: 0, 0x82: 1}[op], a[0])]
            elif op in (0xE4, 0xE5):
                e = estados.get(tuple(a[:6]))
                reg = [a[4] * 2 & 0xFF, (a[2] - a[0] + 1) * 2 & 0xFF, a[5] * 2 & 0xFF, (a[3] - a[1] + 1) * 2 & 0xFF,
                       max(1, bin(a[6] & 7).count('1') + (a[6] & 0x38 > 0))]      # quadros da camera parada ate a troca: 1 por camada + 1 pela colisao [SUPOSICAO: porta da 120 = 3, prato da 123 = 1, medidos]      # celulas de 8 pontos que a copia muda: o E5 so redesenha esse retangulo (roteiro.c, rola.c)
                if e is None and estados.get('na_hora'):      # copia na hora (rola.c): 0x40 + quadros, origem, tamanho e destino em blocos
                    novo = [op, 0x40 | min(reg[4], 15), a[0], a[1], a[2] - a[0] + 1, a[3] - a[1] + 1, a[4], a[5]]
                else: novo = [NADA if op == 0xE4 else CEDE] if e is None else [op, e] + reg if isinstance(e, int) else [op, 0x80 | e[0] << 3 | e[1]] + reg      # (mascara, valor): so os bits dela
            elif op == 0x48 and 0x7E2980 <= (a[0] | a[1] << 8 | a[2] << 16) <= 0x7E2982:      # quem esta em cada vaga do grupo (80 = ninguem): roteiro.c le de 'grupo'
                novo = [0x48, 0x04, 0x04 + a[0] - 0x80, a[3]]
            elif op == 0x48 and 0x7E1100 <= (a[0] | a[1] << 8 | a[2] << 16) < 0x7E1180:      # 7E1100 + 2*objeto: o tipo do objeto (0 a 2 = vaga no grupo; 117: cada um na sua cadeira) [CERTO: 04, 05, 07 e 80 lidos no SNES]
                novo = [0x48, 0x08, (a[0] - 0x00) // 2, a[3]]
            elif op in (0x48, 0x4C):
                m = memoria(a[0] | a[1] << 8 | a[2] << 16)
                if m is None:
                    self.fora[op] += 1
                    novo = [0x4F, 0, a[3]] if op == 0x48 else [NADA]
                else:
                    novo = [op, m >> 8, m & 255, a[3]]
            elif op == 0x58:                                # guarda LOCAL na memoria da historia (C0:69C4)
                m = memoria(0x7F0000 + (a[1] | a[2] << 8))
                novo = [NADA] if m is None else [0x58, a[0], m >> 8, m & 255]
            elif op == 0xEC and a[0] in (0x18, 0x19):         # efeito com volume e lado escolhidos: por enquanto, so o efeito
                novo = [0xE8, a[1]]
            elif op == 0xEC and a[0] == 0x14:                 # musica curta por cima (som.c, toca_vinheta)
                novo = [0xEC, a[1]]
            elif op == 0xFF and a[0] in (0x80, 0x81, 0x90, 0x91):     # janela redonda e tunel do tempo (80/81: main.c, sai_da_cena); (o que mostra quem esta atras do cenario); a iris desenhada fica para depois
                novo = [0xFF] + a
            elif op == 0x2E and (a[0] & 0xF0) in (0x40, 0x50):      # cores do cenario clareando ou escurecendo (tela.c, cor_tela)
                novo = [0x2E] + a
            elif op == 0x49 and (a[0] | a[1] << 8 | a[2] << 16) == 0x7E0105:     # 49: 2 bytes da memoria para a local; 7E:0105 = a cena de onde veio (130: 0xC8/0xCA = voltou da 200/202) [CERTO: out/rot130b.txt e $0105 no SNES]
                novo = [0x49, a[3]]
            elif op in (0x4A, 0x4B):                          # so liga e desliga efeitos do SNES, por enquanto
                m = memoria(a[0] | a[1] << 8 | a[2] << 16)
                novo = [NADA] if m is None else [0x4A, m >> 8, m & 255, a[3]]
            elif op not in FAZ:
                self.fora[op] += 1
                novo = [CEDE if op in PASSA_A_VEZ else NADA]
                assert op not in DESVIO or op in (0x15, 0x28, 0x6E, 0xC9, 0x2D) or 0x30 <= op <= 0x44
                if op in DESVIO:                            # condicao que ainda nao testamos: conta como falsa
                    novo = [0x10, 0, 0]
                    desvios.append((pos + 1, r.alvo(p, i)))
            else:
                if op in OBJETO:
                    a[0] >>= 1
                if op in (0x05, 0x06, 0x07, 0x95, 0x9F, 0xA9, 0xB6, 0x22, 0x24):
                    a[0] >>= 1
                if op in (0xBB, 0xC0, 0xC1, 0xC2, 0xC3, 0xC4):
                    f = falas(tabela, a[0])
                    a = [f >> 8, f & 255] + a[1:]
                if op in DESVIO:
                    a = a[:DESVIO[op]] + [0, 0]
                    desvios.append((pos + 1 + DESVIO[op], r.alvo(p, i)))
                    op = 0x10 if op == 0x11 else op
                novo = [op] + a
            partes.append(novo)
            pos += len(novo)
            # fim de trecho conhecido seguido de buraco: o original nunca passa daqui
            if k + 1 < len(ordem) and ordem[k + 1] != p + len(i) and op not in (0, 0x10):
                partes.append([0])
                pos += 1
        self.onde = onde
        self.codigo = [b for q in partes for b in q]
        for q, alvo in desvios:
            self.codigo[q:q + 2] = [onde[alvo] >> 8, onde[alvo] & 255]
        self.funcoes = [onde[p] for o in r.funcoes for p in o]

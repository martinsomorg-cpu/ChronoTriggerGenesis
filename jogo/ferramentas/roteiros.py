"""Traduz os roteiros da ROM para os comandos do jogo (src/roteiro.c).
Os numeros dos comandos continuam os do original; o que muda: desvios viram posicao absoluta, objetos viram indice,
falas e personagens viram indice das nossas tabelas, e comando que ainda nao fazemos vira 'nada' (contado no PLACAR.md)."""
from collections import Counter
import creditos
from rom import DESVIO, LUZ_APAGA, Roteiro, abertura, escritas_da_abertura

# comandos que o jogo ja executa do mesmo jeito que o original
FAZ = set(bytes.fromhex("00 02 03 04 05 06 07 08 09 0A 0B 0C 0D 0E 0F 10 11 12 13 14 16 17 18 19 1A 1B 1D 1E 1F 22 21 25 26 27"
                        "48 4C 4F 51 53 56 5A 5B 5D 5F 61 63 64 65 66 67 69 6B 71 73 75 77 7C 7D 84 87 89 8A 8B 8D 8E 90 91"
                        "92 94 95 96 9C 9E 9F A0 A6 A8 A9 AA AB AC AD AE AF B0 B1 B2 B3 B4 B5 B6 B7 B8 B9 BA BC BD BB C0 C1 C2 C3 C4"
                        "88 15 20 24 34 35 36 37 38 39 3F 40 41 42 43 44 58 5E 60 6F 72 7F 8C 97 98 9D C9 CA CB D3 D4 F8"
                        "C8 CC CD CE 55 E2 CF D2 D9 DA DC DD DE DF E0 E1 E3 E4 E5 E7 E8 EA EB ED EE F0 F2 F1 F3 7A F9 FA D1"
                        "29 2A 2B 2C 2F 32 FE 23 28 2D 30 31 50 52 76 8F 99 9A A1 A7 C7 D0 D5 D6 D7 E6 F4"))
HEROI = {0x57: 0, 0x5C: 1, 0x62: 2, 0x6A: 3, 0x68: 4, 0x6C: 5, 0x6D: 6}
OBJETO = {0x02, 0x03, 0x04, 0x0A, 0x0B, 0x0C, 0x1E, 0x1F, 0x21, 0x25, 0x26, 0x27, 0x7C, 0x7D, 0x94, 0x98, 0x9E, 0xA8, 0xB5, 0x23, 0x28}    # 1o operando e objeto*2
PASSA_A_VEZ = {0xD8}                                  # os que ainda nao fazemos e que no original encerram a vez do objeto
EC_FEITOS = {0x14, 0x82, 0x83, 0x85, 0x86, 0x88, 0xF0, 0xF2}      # ordens de som prontas (88: a musica escolhe outro trecho, som.c ramo_musica)
FEITO = {0x47: [0x01], 0x7E: [0x7E], 0x33: [0x01]}        # 33 (C0:36F1, 3 cenas): so diz em qual das 8 paletas do SNES as cores do proprio personagem ficam; aqui cada um ja leva as suas. Os outros: nada a fazer no Mega Drive: redesenho pedido (o nosso ja aparece na hora), limite de linha do SNES
CARREGA, NADA, CEDE = 0x82, 0x01, 0xB1
# comandos em que o 1o argumento escolhe o que fazer: os valores que roteiro.c atende (a troca de grupo e o ponto de salvar, 61 usos do C8, ficaram meses sem fazer nada sem ninguem avisar)
ARGS = {0xC8: lambda v: v in (0, 0x40, 0x41) or v >= 0x80 and (v & 0x3F) < (24 if v < 0xC0 else 8),
        0x88: lambda v: not v or v >= 0x80 or v & 0xF0 in (0x20, 0x30, 0x40, 0x50)}
CONHECIDOS = FAZ | set(HEROI) | set(FEITO) | {0x81, 0x82, 0x83, 0x80, 0x1C, 0x54, 0x59, *range(0x48, 0x4F)}


def cor_do_roteiro(i):
    """O comando i (bytes) poe cores prontas na paleta do cenario? (primeira cor, cores de 15 bits), ou None. 2E 8x: C0:4AF3; 4E: copia para Pal_CgramBuf (7E2000) ou Pal_Buf (7E2200)."""
    i = bytes(i)
    if i[0] == 0x2E and i[1] >> 4 == 8: c, d = i[2], i[5:]
    elif i[0] == 0x4E and i[3] == 0x7E and 0x20 <= i[2] < 0x24 and not i[2] & 1: c, d = i[1] >> 1, i[6:]
    elif i[0] == 0x4B and i[3] == 0x7E and i[2] in (0x20, 0x22) and not i[1]: c, d = 0, i[4:]      # so a cor 0, o fundo da tela (172 e 254)
    else: return None
    return (c, [d[k] | d[k + 1] << 8 for k in range(0, len(d) - 1, 2)]) if c < 128 else None


VISTOS = [(0x105, 0x108), (0x110, 0x112), (0x380, 0x384), (0x1100, 0x1180), (0x1600, 0x1700), (0x2142, 0x2143), (0x2600, 0x2862), (0x2980, 0x2989), (0x2C53, 0x2C56), (0x1D1A, 0x1D1E), (0x1D2A, 0x1D2C), (0x1D37, 0x1D3B), (0x29AC, 0x29AD), (0x29AE, 0x29AF), (0x2A21, 0x2A22)]     # 7E: o que roteiro.c (longe_le, longe_poe) conhece


# escritas que no nosso motor nao tem o que fazer, com o motivo: nao sao falta
SEM_EFEITO = {0x0001FA: "topo da pilha do SNES: sobra do jogo (19, 119, 291)", 0x7E0350: "tabela da cortina FF 95, que aqui e refeita a cada uma (26, 125, 173)",
              0x7E04FB: "volume da musica ao sair da troca de grupo: a nossa nao abaixa (172, 174, 447)", 0x7E1E10: "musica da luta que segue a da cena: a ordem de som ja diz (172)",
              0x7E011E: "o acender da entrada ja acabou: a nossa entrada nao depende disso (301)", **{0x7E2000 + a: "a cor da arma repetida na paleta 0: aqui cada personagem ja leva as suas (254, 271)" for a in (*range(0x11A, 0x120), *range(0x1BA, 0x1C0), *range(0x31A, 0x320))},
              0x7E2C23: "nomes de fabrica dos herois: a tela de nome ja os poe (0)"}


PORTAL_COR = [0x4E, 0x3A, 0x20, 0x7E, 8, 0, 0xFF, 0x7F, 0x50, 0x7F, 0xAA, 0x74]      # as cores do redemoinho do portal, as mesmas nas 22 cenas: quem o desenha e objetos.c (portal_quadro)


def memoria(a, n=1):
    """Endereco do SNES -> o que o jogo usa (roteiro.c, longe_le), ou None se um dos n bytes nao tem lugar no nosso motor."""
    if 0x7F0000 <= a and a + n <= 0x7F0400: return a - 0x7F0000
    if 0x7F0400 <= a < 0x7F0580 and (a & 31) + n <= 2: return 0x9D40 + (a - 0x7F0400 >> 5) * 2 + (a & 31)       # o passo do primeiro lugar do ciclo de cada desenho que se mexe (FD:E022): 0 = para ali (rola.c, rola_poe)
    if 0x7E0200 <= a and a + n <= 0x7E0206: return 0x400 + a - 0x7E0200
    b = a & 0xFFFF
    if a >> 16 in (0, 0x7E) and 0x27E <= b and b + n <= 0x2B1: return 0x406 + b - 0x27E
    return 0x8000 | b if a >> 16 in (0, 0x7E) and any(x <= b and b + n <= y for x, y in VISTOS) else None


def tem_luta(n):
    """O roteiro n (Cena.roteiro) tem batalha que o jogo roda? (a mesma regra de Traduzido)"""
    r = Roteiro(n).cmd.values()
    return any(i[0] == 0xD8 for i in r) and any(i[0] == 0x83 for i in r)


class Traduzido:
    def __init__(self, n, falas, elenco, estados):
        """falas(tabela, n) e elenco(tipo, n) devolvem indices; estados: {operandos de copia de mapa: estado do cenario}."""
        self.fora_sub = Counter(); r, self.fora, self.parcial = Roteiro(n), Counter(), Counter()       # fora: nao fazemos; parcial: o comando entra, mas perde uma parte (cobertura.py mostra os dois)
        self.total, self.sem_copia = len(r.cmd), []
        self.n, onde, partes, desvios, pos, tabela = r.n, {}, [], [], 0, 0; abre = escritas_da_abertura(n); na_abertura = {p for p, _ in abertura(r)} if r.funcoes else set(); com_credito = any(c[0] in (0x29, 0x2A, 0x2B, 0x2C) for c in r.cmd.values())      # estas ja entram na imagem da cena (rom.py)
        ordem = sorted(r.cmd)
        ids = {r.cmd[p][1] for p in ordem if r.cmd[p][0] == 0x83}
        luta = bool(ids)                                # todos os 256 inimigos lutam: fichas, ataques e regras vem da ROM (regras.py, golpe_dados.py)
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
            elif op == 0xF1 and a[0]:                       # o tempo cabe em 5 bits (conferido na ROM inteira). 0x40: a tela de baixo e o proprio cenario, a conta dobra a cor dele e a cor fixa nao aparece. 0x20: o fundo vazio do SNES nao aparece nesta cena (ele nao entra na conta), entao todo preto e desenho e leva a tinta (tela.c)
                assert not a[1] & 0x60, a
                novo = [0xF1, a[0], a[1] | (0x40 if estados.get('dobra') else 0) | (0x20 if estados.get('cheia') else 0)]
            elif op == 0x83:                                # inimigo: carrega o desenho e guarda quem e e a vaga para a batalha (D8)
                novo = [0x83, elenco(2, a[0]), a[0], a[1]]
            elif op == 0xD8 and luta:                       # batalha (src/batalha.c)
                novo = [0xD8] + a
            elif op in (0x81, 0x82):
                novo = [CARREGA, {0x81: 0, 0x82: 1}[op], elenco({0x81: 0, 0x82: 1}[op], a[0])]
            elif op in (0xE4, 0xE5):
                e = estados.get(tuple(a[:7]), estados.get(tuple(a[:6]))); nada = a[:2] == a[4:6]      # copia sobre si mesma: nao muda nada
                if e is None and not estados.get('na_hora') and not nada: self.sem_copia.append(tuple(a[:7]))      # o conversor confere: nada some calado
                reg = [a[4] * 2 & 0xFF, (a[2] - a[0] + 1) * 2 & 0xFF, a[5] * 2 & 0xFF, (a[3] - a[1] + 1) * 2 & 0xFF,
                       max(1, bin(a[6] & 7).count('1') + (a[6] & 0x38 > 0))]      # quadros da camera parada ate a troca: 1 por camada + 1 pela colisao [SUPOSICAO: porta da 120 = 3, prato da 123 = 1, medidos]
                novo = [CEDE] if nada or e is None and not estados.get('na_hora') else [op, e or 0] + reg      # o numero da copia (rola.c) ou, nas telas paradas, o desenho do cenario
            elif (op == 0x2E and a[0] >> 4 == 8 or op in (0x4B, 0x4E)) and cor_do_roteiro([op] + a):
                c, vc = cor_do_roteiro([op] + a)[0], estados.get(('cor', bytes([op] + a)))          # (compasso, estado) das cores vivas da cena (cena_grande.estados_cor)
                novo = [0x2E, 0x80, *vc] if vc else [NADA]
                if not vc and op == 0x2E and c in (12, 13, 14, 15): novo = [0x2E, 0x81, creditos.variante(*cor_do_roteiro([op] + a)), 0]      # as cores do texto dos creditos
                if not vc and p not in na_abertura and c in (28, 29, 30, 31) and [op] + a not in (PORTAL_COR, PORTAL_COR[:2] + [0x22] + PORTAL_COR[3:]): self.parcial["2E/4E colours of layer 3 inside the time portal"] += 1
            elif op == 0x4A and a[2] == 0x7E and 0x520 <= a[0] | a[1] << 8 < 0x5B0 and not a[3]:      # para uma cor que muda sozinha
                v = estados.get(('cor', bytes([op] + a))); novo = [0x2E, 0x80, *v] if v else [NADA]
            elif op == 0x29 and LUZ_APAGA in estados: novo = [0xE4, estados[LUZ_APAGA], 0, 128, 0, 128, 1, op] + a      # os creditos ocupam a camada 3: o que ela mostrava some
            elif [op] + a == [0x4A, 0xE0, 0x0B, 0x7E, 0] and LUZ_APAGA in estados: novo = [0xE4, estados[LUZ_APAGA], 0, 128, 0, 128, 1]
            elif op in range(0x48, 0x4F):                     # le ou escreve em qualquer lugar da memoria do SNES
                lugar, dado = a[0] | a[1] << 8 | a[2] << 16, a[5:] if op == 0x4E else a[3:]
                n = 2 if op in (0x49, 0x4B, 0x4D) else len(dado) if op == 0x4E else 1
                m = memoria(lugar, n)
                if m is None:
                    if p not in abre and lugar not in SEM_EFEITO and not (lugar in (0x7E0BD7, 0x7E0BE0) and com_credito): self.parcial[f"{op:02X} {'read of' if op < 0x4A else 'write to'} {lugar:06X} ignored"] += 1
                    novo = [0x50, 0, 0, a[3]] if op == 0x49 else [0x4F, 0, a[3]] if op == 0x48 else [NADA]
                else:
                    novo = [op, m >> 8, m & 255] + ([len(dado)] if op == 0x4E else []) + dado
            elif op in (0x53, 0x54, 0x56, 0x59, 0x1C):        # a mesma memoria, com o endereco curto (7F0000 + m)
                q = {0x53: 0, 0x54: 0, 0x56: 1, 0x59: 1, 0x1C: 0}[op]
                m = memoria(0x7F0000 + (a[q] | a[q + 1] << 8), 1 if op in (0x53, 0x56) else 2)
                assert m is not None, (n, op, a)
                p_ = [m >> 8, m & 255]
                novo = [0x48] + p_ + [a[2]] if op == 0x53 else [0x49] + p_ + [a[2]] if op == 0x54 else [0x4A] + p_ + [a[0]] if op == 0x56 else [0x4D] + p_ + [a[0]] if op == 0x59 else [0x1C] + p_
            elif op in FEITO:
                novo = FEITO[op]
            elif op == 0x58:                                # guarda LOCAL na memoria da historia (C0:69C4)
                m = memoria(0x7F0000 + (a[1] | a[2] << 8))
                if m is None: self.parcial["58 address outside our script memory"] += 1
                novo = [NADA] if m is None else [0x4C, m >> 8, m & 255, a[0]]
            elif op == 0xEC and a[0] in (0x18, 0x19):         # efeito com o lado escolhido: o som gravado do Mega Drive tem um lado so para os tres canais (limite do console)
                novo = [0xE8, a[1]]
            elif op == 0xEC and a[0] in (0x10, 0x11):         # musica, igual ao EA
                novo = [0xEA, a[1]]
            elif op == 0xEC and a[0] in EC_FEITOS:            # som.c
                if a[0] == 0x85: self.parcial["EC 85 song pitch change (only its tempo is done)"] += 1
                novo = [0xEC] + a
            elif op == 0xFF and a[0] in (0, 2, 7, 9, 0x23, 0x24, 0x26, 0x2A, 0x2B, 0x2D, 0x2E, 0x2F, 0x60, 0x61, 0x63, 0x80, 0x81, 0x82, 0x83, 0x90, 0x9B, 0x91, 0x92, 0x93, 0x94, 0x95, 0x96, 0x97, 0x98, 0x99, 0x9A, 0x9E, 0x9F, 0x9C):     # janela redonda e tunel do tempo (80/81: main.c, sai_da_cena); (o que mostra quem esta atras do cenario); a iris desenhada fica para depois
                novo = [0xFF] + a
            elif op == 0x2E and (a[0] & 0xF0) in (0x40, 0x50):      # cores do cenario clareando ou escurecendo (tela.c, cor_tela)
                t = estados.get(('tinta', bytes([op] + a))); novo = [0x2E] + a if t is None else [0x2E, a[0] & 0xF7 | 8, *t, a[3], a[4]]      # so parte das cores: o numero da lista da cena e se a gente vai junto
            elif op in ARGS and not ARGS[op](a[0]):           # o comando existe no motor, mas este valor dele nao: nada pode sumir calado
                self.parcial[f"{op:02X} {a[0]:02X} value our engine ignores"] += 1
                novo = [op] + a
            elif op not in FAZ:
                self.fora[op] += 1; self.fora_sub[f"{op:02X} {a[0]:02X}" if op in (0xEC, 0xFF) and a else f"{op:02X}"] += 1       # com o numero de dentro: cobertura.py
                novo = [CEDE if op in PASSA_A_VEZ else NADA]
                assert op not in DESVIO or op in (0x15, 0x28, 0x6E, 0xC9, 0x2D) or 0x30 <= op <= 0x44
                if op in DESVIO:                            # condicao que ainda nao testamos: conta como falsa
                    novo = [0x10, 0, 0]
                    desvios.append((pos + 1, r.alvo(p, i)))
            else:
                if op in OBJETO:
                    a[0] >>= 1
                if op in (0x05, 0x06, 0x07, 0x95, 0x9F, 0xA9, 0xB6, 0x22, 0x24, 0x8F, 0x99):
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

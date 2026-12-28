"""Compara as regras do Mega Drive com a RAM do SNES, quadro a quadro, com os mesmos botoes.  python confere_regras.py solto|turbo|ff09 ..."""
import sys, pickle, ctypes as C, struct
from md import *
import testar
CAMPOS = "eu.vel eu.acel eu.teto eu.dist_b eu.dist_a eu.pista eu.sobe eu.desce ele.vel ele.acel ele.teto ele.dist_b ele.dist_a ele.pista ele.sobe ele.desce eu_antes eu_atras ele_antes ele_atras pontos turbos turbo solta pensa toque toque_antes dif dif_fim fim quadro inclina meio_b meio_a cam linha".split()
DE = dict(zip(CAMPOS, [0x4A, 0x4C, 0x57, 0x51, 0x53, 0x4E, 0x67, 0x65, 0x6F, 0x71, 0x7C, 0x76, 0x78, 0x73, 0x8C, 0x8A, 0x55, 0x59, 0x7A, 0x7E, 0x69, 0x9A, 0xBA, 0xA0, 0x98, 0xA4, 0xA8, 0x8E, 0xB2, 0xB0, None, 0xAE, 0x9C, 0x9E, 0xA02, 0xA2]))
def campo(c, v):
    a = simb['corrida'] + 2 * CAMPOS.index(c)
    for k, b in enumerate(v.to_bytes(2, 'big')): C.c_uint8.from_address(testar.ram + ((a + k) ^ 1)).value = b
def poe(n, v):
    for k, b in enumerate(v.to_bytes(2, "big")): C.c_uint8.from_address(testar.ram + ((simb[n] + k) ^ 1)).value = b
roda(200); poe("pede", 2); roda(2)
for nome in sys.argv[1:]:
    d = pickle.load(open(OUT/f"cam_{nome}.pkl", "rb")); u = lambda q, a: d[q]["ram"][a] | d[q]["ram"][a + 1] << 8
    ini = next(q for q in range(200, 400) if u(q, 0xBC) == 1 and u(q - 1, 0xBC) == 0); poe("prova", 3 if nome == "ff09" else 1); k = 0
    while var("prova"): roda(1); k += 1; assert k < 900, "a corrida nao comecou"
    roda(1); erros = 0; n = 0; toques = 0
    for q in range(ini, len(d)):
        if u(q, 0xBC) != u(q - 1, 0xBC) + 1 and not u(q, 0xB0): print("  parou no quadro", q, "contador", u(q, 0xBC), "fim", u(q, 0xB0)); break
        if nome == "vence" and q == 1200: campo("eu.dist_b", 0xD000); campo("eu.dist_a", 7); campo("ele.dist_b", 0x1000); campo("ele.dist_a", 7)
        poe("prova_bot", u(q, 6)); poe("prova", 2); roda(2); n += 1
        if var("prova"): roda(1)
        e = [(c, hex(u16(simb["corrida"] + 2 * k)), hex(u(q, DE[c]))) for k, c in enumerate(CAMPOS) if DE[c] and u16(simb["corrida"] + 2 * k) != u(q, DE[c]) and not (c == "fim" and u16(simb["corrida"] + 2 * k) == 3)]     # fim = 3: perdeu (no SNES o programa so sai)
        toques += u(q, 0xA4) == 0
        if e:
            erros += 1
            if erros < 4: print("  quadro", q, e[:8])
            if erros == 4: break
    print(nome, "quadros conferidos", n, "com diferenca", erros, "encostadas", toques, "quadros com botao", sum(u(q, 6) != 0 for q in range(ini, ini + n)))

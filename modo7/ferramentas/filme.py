"""Grava uma cena inteira de modo 7 no SNES, com a musica que o roteiro toca, para o conversor de filmes (filme_md.py): por quadro, registradores, matriz, sprites e cores; memoria de video so quando muda; foto a cada 10.
python filme.py NN quadros [musica] -> out/filme_NN.npz"""
import base, sys, numpy as np
from base import *
from corre import liga, poe
from rom import Roteiro, Cena
from ppu import Quadro
def grava(n, N, mus=None, espera=0, nome=None, o=None, extra=None):
    o = o or liga(n); s16 = lambda a: ((np.asarray(a) & 0xFFFF) ^ 0x8000) - 0x8000; s13 = lambda a: ((np.asarray(a) & 0x1FFF) ^ 0x1000) - 0x1000
    if mus is not None: fim = len(Roteiro(Cena(o.u16(0x100)).roteiro).dados); poe(o, 0x12001 + fim, [0xEA, mus] + [0xAD, 0xFF] * espera + [0xFF, n, 0, 0])
    r = {k: [] for k in "q reg m c s oam cor brilho vram foto fq fixa modo".split()}; blocos, ultimo = [], None; visto = {}
    for k in range(N):
        o.roda(1); Q = Quadro(o.estado()); v = np.frombuffer(bytes(Q.vram[:0x10000]), np.uint8)
        if ultimo is None: muda = np.arange(64)
        else: muda = np.nonzero((v.reshape(64, 1024) != ultimo.reshape(64, 1024)).any(1))[0]
        for b in muda:                                      # paginas de 1 KB que mudaram neste quadro
            p = v[b * 1024:(b + 1) * 1024].tobytes(); r["vram"].append((k, b, visto.setdefault(p, len(visto))))
        ultimo = v; r["q"].append(k); r["reg"].append(bytes(Q.reg[:64])); r["modo"].append(np.asarray(Q.por_linha(5, Q.reg[5]))[:224].astype(np.uint8)); r["brilho"].append(Q.brilho); r["fixa"].append(Q.cor_fixa)
        r["m"].append(np.stack([s16(Q.por_linha16(0x1B + i, Q.m7[i]))[:224] for i in range(4)]).astype(np.int16)); r["c"].append([int(s13(Q.centro[0])), int(s13(Q.centro[1]))])
        r["s"].append(np.stack([s13(Q.por_linha16(0x0D + i, Q.m7rol[i]))[:224] for i in (0, 1)]).astype(np.int16))
        r.update({k_: r.get(k_, []) + [v_] for k_, v_ in extra(o, Q).items()} if extra else {}); r["oam"].append(np.array(Q.oam, np.int16)); r["cor"].append(np.asarray(Q.rgb).astype(np.uint8))
        if k % 10 == 0: im = np.asarray(o.foto().convert("RGB")); r["foto"].append(im[::max(1, im.shape[0] // 224)][:224, ::max(1, im.shape[1] // 256)][:, :256]); r["fq"].append(k)
    np.savez_compressed(OUT / f"filme_{nome or "%02X" % n}.npz", **{k: np.array([np.frombuffer(x, np.uint8) for x in v] if k == "reg" else v) for k, v in r.items() if v}, paginas=np.array([np.frombuffer(p, np.uint8) for p in visto]))
    print("filme %02X: %d quadros, %d paginas" % (n, N, len(visto)))
ESPERA, PONTO = int(__import__("os").environ.get("ESPERA", 700)), int(__import__("os").environ.get("PONTO", "977"), 16)     # quadros de musica antes da cena, e o ponto do roteiro 81 que a chama (977 = 2B, 50A = 2A)
CAMINHO = int(__import__("os").environ.get("CAMINHO", 3))          # 7F006E no mapa 90: 3 = 2E, com os creditos ate o fim; os outros = 2F
def final(ate_modo7=None):
    """O final do jogo pelo roteiro verdadeiro: mapa 81, musica 63, e uns 12 segundos depois a cena 2B; dai 45, 261, 89, 90 e a 2E (com 7F006E = 3).  O contador das paginas de credito passa de uma cena para a outra.
    Primeira vez: anota os quadros em que o modo 7 comeca. Segunda: devolve o console 97 quadros antes do comeco pedido."""
    from original import Original
    from corre import partida
    o = Original(); o.roda(5); o.restaura(partida()); o.roda(1); fim = len(Roteiro(Cena(o.u16(0x100)).roteiro).dados); poe(o, 0x12001 + fim, [0xE0, 81, 0, 8, 8])
    for i in range(64):
        if o.u16(0x1180 + 2 * i) < fim: poe(o, 0x1180 + 2 * i, fim.to_bytes(2, "little"))
    while o.u16(0x100) != 81: o.roda(1)
    o.roda(60); n = len(Roteiro(Cena(81).roteiro).dados); poe(o, 0x12001 + n, [0xEA, 63] + [0xAD, 0xFF] * 4 + [0]); poe(o, 0x1180, n.to_bytes(2, "little")); o.roda(ESPERA); poe(o, 0x1180, (PONTO).to_bytes(2, "little"))
    k, L, ant = 0, [], 0
    while ate_modo7 is None or k < ate_modo7 - 97:
        o.roda(1, *(["A"] if k % 120 < 4 else [])); k += 1
        if o.u16(0x100) == 90: poe(o, 0x1006E, [CAMINHO])
        if ate_modo7 is None:
            m = Quadro(o.estado()); m = (np.asarray(m.por_linha(5, m.reg[5]))[:224] & 7 == 7).any()
            if m and not ant and (not L or k - L[-1] > 3000): L.append(k); print("modo 7 comeca em", k, "mapa", o.u16(0x100), flush=True)
            ant = m
            if len(L) == 2 or k > 12000: (OUT/"final.txt").write_text(" ".join(map(str, L))); return L
    return o
if __name__ == "__main__" and sys.argv[1] == "--final":        # --final = acha os comecos; --final 2B|2E|2A = grava.  A abertura escura de 2A e 2B espera um ponto da musica: o fim e fixo, o comeco estica
    q = {"2B": (0, 5800), "2E": (1, 8900), "2A": (0, 15370)}
    if len(sys.argv) == 2: final()
    else:
        n = sys.argv[2]
        if n == "2A": ESPERA, PONTO = 1000, 0x50A
        i, N = q[n]; grava(0, N, nome=n + "f", o=final(int((OUT/"final.txt").read_text().split()[i]) + 12 if n == "2E" else 98))      # somas: a foto (de 10 em 10 quadros) cai na mesma contagem das primeiras gravacoes
elif __name__ == "__main__": grava(int(sys.argv[1], 16), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else None, int(sys.argv[4]) if len(sys.argv) > 4 else 0, sys.argv[5] if len(sys.argv) > 5 else None)

"""FF 96 (cena 172): o jogo recomeca do logotipo?  python testes/recomeco.py PASTA   (poe o roteiro no comando e fotografa; a memoria tem de voltar ao comeco)"""
import sys; D = sys.argv[1].rstrip("/") + "/"; sys.path[:0] = ["ferramentas", "testes"]
from pula import *
import testar as t
from rom import Cena
p = Cena(172).prop.shape; ate_o_quarto(); roda(60); entra(172, p[1] // 2, p[0] // 2); t.roda(120)
cod = u32(next(int(l[:8], 16) & 0xFFFF for l in open("out/symbol.txt") if l[11:].strip().split(".")[0] == "cod")) & 0x7FFFF; rom = open("out/rom.bin", "rb").read()
c = [i for b in range(0, len(rom), 0x80000) for i in [rom[b + cod:b + cod + 0x3000].find(bytes.fromhex("ff96"))] if i >= 0 and rom[b + cod + i - 2:b + cod + i] == bytes.fromhex("ad3c")]
print("RECOMECO cena antes", t.var("cena_atual"), "candidatos", c); poke16(A + 42, c[0])
for q in (2, 30, 90, 240, 480): t.roda(q); t.foto().convert("RGB").save(D + f"r_{q}.png"); print("RECOMECO +%d" % q, "cena", t.var("cena_atual"), "atrasos", t.var("atrasos"))

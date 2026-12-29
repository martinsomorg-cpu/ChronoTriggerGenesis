"""A memoria das cenas de Mode 7 no mapa de montagem: nenhum byte fixo.  Tudo fica por cima da memoria que a cena do jogo devolve ao fechar (o alto do monte do MEM_alloc, ate MEMORY_HIGH)
e o resto por cima do buffer de texto (menu_texto, 8.320 bytes: o menu e o mapa-mundi ja o usam assim, com a caixa fechada).  Grupos de cenas diferentes dividem o mesmo lugar.
muda(texto do md.ld, onde fica o buffer) -> texto novo.  python m7_ld.py saida.ld [endereco do buffer]"""
import sys, pathlib
FIM = 0xE0FFF5FC                         # MEMORY_HIGH da SGDK (0xE1000000 - STACK_SIZE), menos a marca de fim do monte
AREA = 29952                             # do M7_INI ate FIM; o ASSERT abaixo reprova se faltar
EXTRA = 8184                             # MENU_TEXTO
COMUM = ["m7_giro", "m7_cenas", "m7_memoria"]
GRUPOS = [["cena_corrida", "m7", "m7_anel", "corrida_som", "regras", "roteiro"], ["cena_filme", "filme_fundos", "filme_telas", "m7_estrelas"], ["cena_tunel", "m7_iris"], ["cena_objeto", "m7_objeto"], ["cena_gate"]]
NO_EXTRA = ["luz_extra", "giro_linhas", "mapa_b", "giro_r7"]
def muda(ld, extra):
    s = lambda f, v=(".bss", ".bss.*", "COMMON", ".data", ".data.*"): f"*/m7/{f}.o({' '.join(v)}) "
    t = f"""  .m7_extra {extra} (NOLOAD) : {{ {" ".join(f"*/m7/m7_giro.o(.bss.{v})" for v in NO_EXTRA)} }}
  .m7_comum 0x{FIM - AREA:X} (NOLOAD) : {{ m7_ini = .; */m7/m7_giro.o(.bss.m7_tela) */m7/m7_giro.o(.bss.m7_privada) {"".join(map(s, COMUM))} . = ALIGN(4); m7_cenas_ini = .; }}
"""
    t += "".join(f"  .m7_g{i} m7_cenas_ini (NOLOAD) : {{ {''.join(map(s, g))} m7_g{i}_fim = .; }}\n" for i, g in enumerate(GRUPOS))
    t += f"  m7_extra_ini = ADDR(.m7_extra); m7_extra_fim = m7_extra_ini + SIZEOF(.m7_extra); m7_fim = 0x{FIM:X};\n  ASSERT(SIZEOF(.m7_extra) <= {EXTRA}, \"Mode 7: o buffer de texto nao chega\")\n"
    t += "".join(f"  ASSERT(m7_g{i}_fim <= m7_fim, \"Mode 7: a memoria da cena nao chega (grupo {i})\")\n" for i in range(len(GRUPOS)))
    t += "  ASSERT(_bend + 2570 <= m7_ini, \"Mode 7: variaveis demais no jogo, o tunel nao abre\")\n"        # a fila e a memoria de copias da cena (m7_jogo.c, memoria_dma(32, 2048)) ficam antes dela
    a = "  .data 0xE0FF0000 :"; assert ld.count(a) == 1; return ld.replace(a, t + "\n" + a)
if __name__ == "__main__":
    p = pathlib.Path(sys.argv[1]); ld = (pathlib.Path(__file__).resolve().parents[2] / "ferramentas/SGDK-2.11/md.ld").read_text(); p.write_text(muda(ld, sys.argv[2] if len(sys.argv) > 2 else "0xE0FF5000"))

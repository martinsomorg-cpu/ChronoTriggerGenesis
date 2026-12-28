"""Mapa-mundi: os 8 mapas, o Select, o seletor de epocas e a vista em perspectiva saem da ROM em ferramentas/mapas (instala.py). Quem toca e src/mundo.c, com mundo_motor.c (as regras do original), mapao.c, dial.c e persp.c."""
import sys
from pathlib import Path
from rom import ROM

RAIZ = Path(__file__).resolve().parent.parent
sys.path.append(str(RAIZ / "ferramentas/mapas"))


def exporta(vetor, poe, cab, bancos, longos, codificar, primeiro):
    """Chamado pelo converter.py: o que o resto do jogo usa do mapa fica em dados.c; o resto vai para src/mundo_*."""
    from instala import instala
    cab.append("typedef struct {u8 x, y, nome, dir, desvio, px, py; u16 cena;} Entrada;")
    bancos.atual = 0
    poe("const u8 sorteio[256]={" + ",".join(map(str, ROM[0xFE00:0xFF00])) + "};", 256); cab.append("extern const u8 sorteio[256];")     # na parte fixa: o comando 7F roda em qualquer cena
    instala(RAIZ)


if __name__ == "__main__":
    from instala import instala
    instala(RAIZ)

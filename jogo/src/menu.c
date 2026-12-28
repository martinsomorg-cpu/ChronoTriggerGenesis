// tamanho:
#pragma GCC optimize ("Os", "no-tree-loop-distribute-patterns")
// As escolhas do comeco (modo de luta e nome do Crono) e os nomes dados no meio da historia: as telas sao as do menu do jogo (menu_tela.c, tela 0D).
#include "jogo.h"
u8 modo_espera;                                     // 0 = Active, 1 = Wait
u8 nome_heroi[8][6];                                // letras no codigo das falas, terminadas por 0xFF
void nomes_inicia(void)
{
    u16 i, k;
    for (i = 0; i < 8; i++) for (k = 0; k < 6; k++) nome_heroi[i][k] = k < 5 ? nomes[i][k] : 0xFF;
}

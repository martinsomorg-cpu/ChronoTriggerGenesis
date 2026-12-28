// A memoria das cenas de Mode 7: nenhum byte fixo. O lugar de cada variavel sai de ferramentas/m7_ld.py; aqui ela e pedida, zerada e devolvida.
#include "m7_memoria.h"
extern u8 m7_ini[], m7_fim[], m7_extra_ini[], m7_extra_fim[]; extern u16 filme_para; void giro_inicio(void);
static void *posse;                      // mora na propria area
bool m7_abre(void)                       // antes: a cena do jogo ja fechada, com a memoria dela solta e MEM_pack. FALSE = alguem ainda usa o lugar. Depois dela, filme_pula e filme_toca; so entao m7_cena
{
    u16 n = MEM_getLargestFreeBlock() - 2; u8 *p = MEM_alloc(n);         // todo o resto do monte (a conta da SGDK inclui os 2 bytes do cabecalho): ninguem mais pede memoria durante a cena
    if (!p || p > m7_ini || p + n < m7_fim) { if (p) MEM_free(p); return FALSE; }
    memset(m7_ini, 0, m7_fim - m7_ini); memset(m7_extra_ini, 0, m7_extra_fim - m7_extra_ini); posse = p; filme_para = 0xFFFF; giro_inicio(); return TRUE;
}
void m7_fecha(void) { MEM_free(posse); MEM_pack(); }         // o buffer de texto volta sujo: quem chama limpa

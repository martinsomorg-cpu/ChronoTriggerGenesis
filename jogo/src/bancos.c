// Troca de bancos do cartucho: a ROM passa de 4 MB, mas o processador so enxerga 4. O mapa esta explicado em ferramentas/cartucho.py.
// Vagas 2 a 5 = dados da cena (so mudam com a tela preta e sem copia pendente); vaga 6 = musica (so muda com a anterior ja parada); vaga 7 = efeito sonoro (so muda com o canal dele calado: som.c).
#include "jogo.h"
#include "cartucho.h"

__attribute__((used, externally_visible)) const u8 banco_fisico[] = {BANCOS_FISICOS};       // o lugar de cada banco na ROM (cartucho.py)
void bancos_inicia(void) { SYS_resetBanks(); }

void abre_cena(const u8 *bancos)            // 0 = vaga que a cena nao usa
{
    u16 v;
    for (v = 0; v < 4; v++) if (bancos[v]) SYS_setBank(2 + v, banco_fisico[bancos[v]]);
}

const u8 *abre_fita(u32 onde)               // as fitas e as pecas delas ficam juntas: 4 bancos seguidos
{
    const u16 b = ROM_FITA_DEMO >> 19;
    u16 v;
    for (v = 0; v < 4; v++) SYS_setBank(2 + v, b + v);
    return (const u8 *)(0x100000 + (onde - ((u32)b << 19)));
}

const u8 *abre_bloco(u32 onde)              // um arquivo de ate 2 bancos (o menu do jogo), nas vagas 2 e 3
{
    SYS_setBank(2, onde >> 19); SYS_setBank(3, (onde >> 19) + 1);
    return (const u8 *)(0x100000 | (onde & 0x7FFFF));
}

const u8 *abre_musica(u32 onde)
{
    SYS_setBank(6, onde >> 19);
    return (const u8 *)(0x300000 | (onde & 0x7FFFF));
}

const u8 *abre_som(u32 onde)
{
    SYS_setBank(7, onde >> 19);
    return (const u8 *)(0x380000 | (onde & 0x7FFFF));
}

// Troca de bancos do cartucho: a ROM passa de 4 MB, mas o processador so enxerga 4. O mapa esta explicado em ferramentas/cartucho.py.
// Vagas 2 a 5 = dados da cena (so mudam com a tela preta e sem copia pendente); vagas 6 e 7 = musica (so mudam com a anterior ja parada).
#include "jogo.h"
#include "cartucho.h"

void bancos_inicia(void) { SYS_resetBanks(); }

void abre_cena(const u8 *bancos)            // 0 = vaga que a cena nao usa
{
    u16 v;
    for (v = 0; v < 4; v++) if (bancos[v]) SYS_setBank(2 + v, bancos[v]);
}

const u8 *abre_fita(u32 onde)               // as fitas e as pecas delas ficam juntas: 4 bancos seguidos
{
    const u16 b = ROM_FITA_TILES >> 19;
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
    SYS_setBank(6, onde >> 19); SYS_setBank(7, (onde >> 19) + 1);
    return (const u8 *)(0x300000 | (onde & 0x7FFFF));
}

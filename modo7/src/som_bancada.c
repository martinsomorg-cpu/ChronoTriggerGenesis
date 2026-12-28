// So na bancada: musica e efeitos pelo motor XGM2 que vem no SGDK. No jogo, quem atende estes pedidos e o som.c dele.
#include "bancada.h"
#include "corrida_som.h"
extern const u8 som_150[], som_150_fim[], som_151[], som_151_fim[], som_152[], som_152_fim[], som_064[], som_064_fim[], musica_44[], musica_27[];
volatile u16 som_mudo, som_pedidos[8], som_n;                                    // testes
void corrida_musica(u16 n)
{
    if (som_mudo || (n && n != 44 && n != 27)) return;
    XGM2_stop(); if (n) XGM2_play(n == 44 ? musica_44 : musica_27);
}
void corrida_efeito(u16 n)
{
    const u8 *a = n == 150 ? som_150 : n == 151 ? som_151 : n == 152 ? som_152 : som_064, *b = n == 150 ? som_150_fim : n == 151 ? som_151_fim : n == 152 ? som_152_fim : som_064_fim;
    som_pedidos[som_n++ & 7] = n; if (!som_mudo) XGM2_playPCMEx(a, b - a, SOUND_PCM_CH3, 15, FALSE, FALSE);
}

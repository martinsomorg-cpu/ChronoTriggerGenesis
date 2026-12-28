// Bancada. Ao ligar: a corrida (com turbo; na vez seguinte, sem). Segurando ao ligar, ou ao apertar START: A = final 2E, B = tuneis, C = relogio do tempo e casco de Lavos, cima = final 2B, baixo = Lavos no subsolo, esquerda = final 2A, direita = Black Omen, "the future refused to change", estrelas com The End e nomes (uma de cada vez). START volta ao comeco.
#include "bancada.h"
#include "m7_memoria.h"
extern volatile u16 filme_pula;
u16 joy_;
bool bancada_sai_com(u16 j) { static u16 antes = BUTTON_START; u16 a = antes; antes = joy_ = j; return (joy_ & ~a & BUTTON_START) != 0; }
bool bancada_sai(void) { return bancada_sai_com(JOY_readJoypad(JOY_1)); }
volatile u16 pede_cena;                  // os testes escrevem aqui o numero do comando FF que querem ver
int main(bool h)
{
    u16 volta = 0, j, tun = 0, esp = 0; static const u16 telas[] = { 0x23, 0x07, 0x2D, 0x161 }; XGM2_loadDriver(TRUE); for (j = 0; j < 4; j++) SYS_doVBlankProcess(); JOY_update(); j = JOY_readJoypad(JOY_1);
    while (TRUE) {
        u16 n = pede_cena; pede_cena = 0;
        if (!n) n = j & BUTTON_A ? 0x2E : j & BUTTON_B ? 0x80 + (tun++ & 3) : j & BUTTON_C ? (tun++ & 1 ? 0xE0 : 0x24) : j & BUTTON_UP ? 0x2B : j & BUTTON_DOWN ? 0x26 : j & BUTTON_LEFT ? 0x2A : j & BUTTON_RIGHT ? telas[esp++ & 3] : volta++ & 1 ? 0x09 : 0x00;
        { const u16 p = filme_pula; DMA_setMaxQueueSize(32); DMA_setBufferSize(2048); MEM_pack(); if (!m7_abre()) SYS_die("m7_abre"); filme_pula = p; }
        m7_cena(n & 0xFF, n >> 8 ? n >> 8 : 2, 0x7B); m7_fecha(); SYS_doVBlankProcess(); JOY_update(); j = JOY_readJoypad(JOY_1);
    }
}

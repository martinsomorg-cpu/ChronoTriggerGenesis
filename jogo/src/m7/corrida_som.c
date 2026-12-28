#include "corrida_som.h"
#define CANAL 2                          // canal FM 3 (parte 0)
#ifndef VOLUME_MOTOR
#define VOLUME_MOTOR 20                  // atenuacao de cada uma das duas senoides, em passos de 0,75 dB
#endif
static u8 ligado; static u16 conta;
static void ym(u8 r, u8 v)               // espera contada, em vez de perguntar ao chip se ele esta livre: 17 ciclos depois do endereco e 83 depois do dado
{
    vu8 *p = (vu8 *)0xA04000; u16 i = 8;
    p[0] = r; asm volatile("nop\n\tnop\n\tnop\n\tnop"); p[1] = v;
    asm volatile("1: dbra %0,1b" : "+d" (i) : : "cc");
}
void corrida_som_passo(u16 passo)        // quadros contados do comeco do giro, como no SNES (quadro 90 da cena)
{
    if (passo == 1 || passo == 61 || passo == 121) corrida_efeito(150);
    if (passo == 181) corrida_efeito(151);
    if (passo == 201) corrida_motor_liga();
}
void corrida_motor_liga(void)            // duas senoides quase iguais (as vozes 6 e 7 do SNES tocam a mesma onda com 0,35 % de diferenca)
{
    static const u8 base[7] = { 0x30, 0x40, 0x50, 0x60, 0x70, 0x80, 0x90 };
    u16 i, k; bool preso = Z80_getAndRequestBus(TRUE);
    for (i = 0; i < 4; i++) for (k = 0; k < 7; k++) {
        const u8 v[7] = { i == 1 ? 0x31 : 0x01, i < 2 ? VOLUME_MOTOR : 127, 31, 0, 0, 0x0F, 0 };
        ym(base[k] + CANAL + i * 4, v[k]);
    }
    ym(0xB0 + CANAL, 7); ym(0xB4 + CANAL, 0xC0); ym(0xA4 + CANAL, 4 << 3 | 1); ym(0xA0 + CANAL, 0xA8); ym(0x28, 0xF0 | CANAL);
    *(vu8 *)0xA04000 = 0x2A;             // o motor da musica conta com o chip apontado para o som gravado
    if (!preso) Z80_releaseBus();
    ligado = 1; conta = 0;
}
void corrida_motor_para(void)
{
    bool preso;
    if (!ligado) return;
    ligado = 0; preso = Z80_getAndRequestBus(TRUE); ym(0x28, CANAL); *(vu8 *)0xA04000 = 0x2A; if (!preso) Z80_releaseBus();
}
void corrida_motor(u16 vel)
{   // medido no SNES: altura = 2455 + 19,1 por unidade de velocidade (0,0697 Hz cada), tremendo 2 ou 6 % para cada lado, um valor por quadro; a tremida cresce no primeiro segundo e meio
    static const u8 treme[16] = { 0, 1, 0, 1, 0, 0, 1, 2, 3, 2, 3, 2, 1, 0, 1, 0 };       // 0 e 1 = mais e menos 2 %, 2 e 3 = mais e menos 6 %
    u16 f, d, t; bool preso;
    if (!ligado) return;
    f = 421 + ((u16)((vel >> 8) * 210) >> 6); t = treme[conta & 15]; d = f >> 6; if (conta < 32) d >>= 1; else if (t & 2 && conta >= 96) d = f >> 4;
    if (t & 1) f -= d; else f += d;
    if (++conta == 0x8000) conta = 96;
    preso = Z80_getAndRequestBus(TRUE);
    ym(0xA4 + CANAL, 4 << 3 | f >> 8); ym(0xA0 + CANAL, f); *(vu8 *)0xA04000 = 0x2A;
    if (!preso) Z80_releaseBus();
}

// Tunel do tempo (FF80 a FF83), a 60 quadros por segundo e quase sem dados: o degrade de cada linha e desenhado uma vez na memoria de video,
// na escala daquela linha, e depois so a rolagem de cada linha muda. A estrela fica no outro plano e so troca de cores.
// Os dois planos ficam na sombra do Mega Drive: e a soma pela metade que o SNES faz.
#include "m7_memoria.h"
#include "bancada.h"
#include "m7_iris.h"
extern const u16 tunel_escala[224]; extern const s16 tunel_linhas[224][4], tunel_seno[64], giro_seno[]; extern const u8 tunel_estrela[];
#define B_TUNEL 1
#define B_ESTRELA (B_TUNEL + 896)
static const u8 trama[4][4] = { { 0, 8, 2, 10 }, { 12, 4, 14, 6 }, { 3, 11, 1, 9 }, { 15, 7, 13, 5 } };
#define rol ((s16 (*)[2])((u8 *)m7_tela + 5120))    // [224]
 static u16 cor[32];
static void desenha(void)                // metade esquerda do degrade, com o pico na borda direita; a outra metade e a mesma, virada
{
    u8 *b = (u8 *)m7_tela, (*tom)[4][4][128] = (void *)(b + 1024); u16 y, x, l, i, k, q;      // tom[fino][linha da trama][coluna da trama][lugar na volta] = cor de 1 a 14, ou 0 (aparece a estrela)
    for (q = 0; q < 2; q++) for (k = 0; k < 4; k++) for (i = 0; i < 4; i++) for (l = 0; l < 64; l++) {
        s16 v = 31 - (s16)l, t = trama[k][i], n = 0;                    // v: 31 = pico, 0 = preto.  Pontos vizinhos usam sempre cores diferentes (as impares e as pares de cada degrau), de media igual a do SNES: sem blocos
        if (q ? v >= 12 : v * 16 > t * 13 + 6) { n = v <= 13 ? 0 : q ? (v - 12) / 3 : ((v - 13) * 8 + (t & 7) * 3) / 24; if (n > 6) n = 6; n = n * 2 + 1 + (t >> 3); }
        tom[q][k][i][l] = tom[q][k][i][127 - l] = i & 1 ? n << 4 : n;       // x cresce para a esquerda: os pares sao o ponto da direita do byte
    }
    for (y = 0; y < 224; y++) {
        u32 a = (u32)tunel_escala[y] << 14, f = 0; const u8 (*t)[128] = tom[tunel_escala[y] > 2600][y & 3]; u8 *p = b + 31 * 32 + ((y & 7) << 2);     // no meio da tela a volta do degrade tem poucos pontos: sem trama
        for (x = 32; x; x--, p -= 32) {     // o lugar na volta anda em 7.25 bits
            u8 c;
            #define PAR(n, o) c = t[n][f >> 25]; f += a; c |= t[n + 1][f >> 25]; f += a; p[o] = c;
            PAR(0, 3) PAR(2, 2) PAR(0, 1) PAR(2, 0)
        }
        if ((y & 7) == 7) DMA_doDma(DMA_VRAM, b, (B_TUNEL + (y >> 3) * 32) * 32, 512, 2);
    }
}
volatile u16 tunel_fim, tunel_t;                  // linha da tela em que a conta do quadro acaba, e o quadro (para os testes)
static u16 anel[30];            // contas que nao mudam, feitas uma vez
static void prepara(void)
{
    u16 i; for (i = 0; i < 30; i++) { u16 j = i % 15, z = j < 8 ? j * 4 : 60 - j * 4; if (z > 28) z = 28; anel[i] = z >> 2 << 9; }        // estrela: 0 4 8 .. 31 .. 8, andando 2 casas por quadro
}
static void cores(u16 t)
{
    static const u16 azul[14] = { 0xA00,0x800, 0xC00,0x800, 0xC00,0xA00, 0xE00,0xA00, 0xE00,0xC00, 0xE00,0xE00, 0xE00,0xE00 };      // 7 degraus de 2 cores.  O SNES soma o degrade com a estrela; aqui ele a cobre, e o azul dela vem somado na tabela
    static const u8 peso[7] = { 0, 1, 4, 10, 17, 25, 30 };      // magenta e verde de cada degrau (0 a 31), medidos nas fotos do SNES
    u16 i, c = giro_seno[(t * 4 + 256 - 284) & 1023] / 128 + 128, d = 256 - c; const u16 *a = anel + (t * 2) % 15;         // 0 a 256: de verde a magenta em 256 quadros
    for (i = 0; i < 15; i++) cor[1 + i] = *a++;
    for (i = 0; i < 14; i++) { u16 p = peso[i >> 1], m = i & 1 ? 40 : 8; cor[17 + i] = azul[i] | (((p * d >> 4) + m) >> 6) << 5 | (((p * c >> 4) + m) >> 6) << 1; }       // magenta e verde trocam; o azul fica
}
static void rolagem(u16 t, u16 y, u16 fim)
{
    s16 (*r)[2] = rol + y; const s16 (*l)[4] = tunel_linhas + y; u16 c = 116 + 4 * t;
    for (; y < fim; y++, l++, r++) {
        s16 h; if (y == 112) c = 504 - 4 * t;
        h = (*l)[1] - (*l)[2] * tunel_seno[((u16)((*l)[0] + c) >> 3) & 63]; if (h < 0) h += (*l)[3];
        (*r)[0] = (h >> 7) - 256;
    }
}
// Quadro em que a iris comeca a fechar, contado do acender, e se o brilho pulsa: FF80, FF81, FF82 e FF83, medidos no SNES (out/filme_80 a 83). A cena acaba 94 quadros depois.
static const u16 fecha[4] = { 672, 160, 64, 672 };
static const u8 pulso[54] = { 7,14,14,12,12,10,8,8,6,6,4,2,2,1,1,1,2,2,3,3,4,5,5,6,6,7,8,8,9,9,10,11,11,12,12,13,14,14,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15 };
static void apaga(u16 b) { u16 i; static u8 n[8]; for (i = 0; i < 8; i++) n[i] = (i * b * 2 + 15) / 30; for (i = 0; i < 32; i++) cor[i] = n[cor[i] >> 9 & 7] << 9 | n[cor[i] >> 5 & 7] << 5 | n[cor[i] >> 1 & 7] << 1; }
void cena_tunel(u16 qual)
{
    u16 x, y, m[64], t = 0;
    prepara(); bancada_tela(); VDP_setEnable(FALSE); VDP_setHilightShadow(TRUE); PAL_setColors(0, cor, 32, CPU);
    DMA_doDma(DMA_VRAM, (void *)tunel_estrela, B_ESTRELA * 32, 224 * 16, 2); desenha();
    for (y = 0; y < 28; y++) {
        for (x = 0; x < 32; x++) { m[x] = TILE_ATTR_FULL(PAL1, 0, 0, 0, B_TUNEL + y * 32 + x); m[63 - x] = m[x] | 0x800; }
        DMA_doDma(DMA_VRAM, m, 0xC000 + y * 128, 64, 2);
        for (x = 0; x < 16; x++) { u16 q = y < 14 ? 13 - y : y - 14; m[16 + x] = TILE_ATTR_FULL(PAL0, 0, y < 14, 0, B_ESTRELA + q * 16 + x); m[15 - x] = m[16 + x] | 0x800; }
        DMA_doDma(DMA_VRAM, m, 0xE000 + y * 128, 32, 2);
    }
    iris_liga(1136, TILE_ATTR_FULL(PAL2, 1, 0, 0, 0)); PAL_setColor(47, 0); iris_conta(iris_raio[0], FALSE); iris_envia(0xD000); rolagem(0, 0, 224); cores(0); if (qual == 3) apaga(pulso[0]); SYS_doVBlankProcess(); VDP_setEnable(TRUE);
    while (!bancada_sai()) {
        static u16 y0, y1; if (!y1) y1 = 224;                    // linhas da rolagem que mudaram: com a iris grande, metade da tela em cada quadro, para sobrar conta e copia para a borda dela
        SYS_disableInts(); while (!(*(vu16 *)0xC00004 & 8));
        DMA_doDma(DMA_VRAM, rol + y0, 0xD400 + y0 * 4, (y1 - y0) * 2, 2); DMA_doDma(DMA_CRAM, cor, 0, 32, 2); iris_envia(0xD000); SYS_enableInts(); iris_n = iris_bytes = 0; JOY_update();
        if (++t == fecha[qual] + 94) break;
        tunel_t = t; x = t - fecha[qual];
        y0 = 0; y1 = 224; if ((t >= 21 && t < 31) || (t > fecha[qual] + 20 && x < 32)) { if (t & 1) y0 = 112; else y1 = 112; }
        rolagem(t, y0, y1); cores(t); if (qual == 3) { apaga(pulso[t % 54]); if (t >= 756) apaga(t >= 766 ? 0 : 15 - (t - 755) * 3 / 2); }
        if (t <= IRIS_QUADROS) iris_conta(iris_raio[t - 1], FALSE); else if (t == IRIS_QUADROS + 1) iris_conta(255, FALSE); else if (--x < 32)      // um quadro depois do contador, como no SNES
            iris_conta(x < 30 ? iris_raio[x] - 2 : x == 30 ? 126 : 255, TRUE);
        tunel_fim = *(vu16 *)0xC00008 >> 8; while (*(vu16 *)0xC00004 & 8);         // se a conta acabou dentro do intervalo, espera o proximo
    }
    VDP_setEnable(FALSE);
}

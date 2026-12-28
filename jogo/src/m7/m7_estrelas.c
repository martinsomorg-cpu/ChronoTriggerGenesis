#include "m7_estrelas.h"
#define linha M7_EM(m7_privada, 1024, u32)          // 224
#define inverso M7_EM(m7_privada, 1920, u16)        // 128
#define forma ((u32 (*)[8][2])((u8 *)m7_privada + 2176))      // [16]
 static u16 sorte;
extern void estrelas_passo(Estrela *, u16 n, const u32 *linhas, const u16 *inversos, const u32 *formas, u16 *sorteio, s16 vz, s16 vx, s16 vy);
void estrelas_liga(u16 bloco, const u8 *f)
{
    u16 i, x; Estrela *e = estrelas; if (!sorte) sorte = 0x5A3C;
    for (i = 0; i < 224; i++) { u16 a = bloco * 32 + ((i >> 3) << 10) + ((i & 7) << 2); linha[i] = VDP_WRITE_VRAM_ADDR(a); }
    for (i = 0; i < 128; i++, e++) { inverso[i] = 4194304UL / (i + 128) + 1; e->x = random(); e->y = random(); e->z = random() & 127; e->ty = 255; }
    for (i = 0; i < 16; i++, f += 4) for (x = 0; x < 8; x++) { u16 k; for (k = 0; k < 2; k++) { u32 v = (u32)f[k * 2] << 28; if (x < 7) v |= (u32)f[k * 2 + 1] << 24; forma[i][x][k] = v >> (x * 4); } }       // na borda do bloco ela perde a coluna de fora
    DMA_doVRamFill(bloco * 32, ESTRELAS_BLOCOS * 32, 0, 1); DMA_waitCompletion(); VDP_setAutoInc(2);
}
void estrelas_anda(u16 de, u16 ate, s16 vz, s16 vx, s16 vy) { if (ate > de) estrelas_passo(estrelas + de, ate - de, linha, inverso, forma[0][0], &sorte, vz, vx, vy); }
void estrelas_apaga(u16 de, u16 ate)
{
    for (; de < ate; de++) { Estrela *e = estrelas + de; if (e->ty < 224) { *(vu32 *)0xC00004 = linha[e->ty] + ((u32)(e->tx & 0xF8) << 18); *(vu32 *)0xC00000 = 0; if ((e->ty & 7) != 7) *(vu32 *)0xC00000 = 0; } e->ty = 255; }
}

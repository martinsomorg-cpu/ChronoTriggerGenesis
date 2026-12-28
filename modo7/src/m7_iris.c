#include "m7_iris.h"
const u8 iris_raio[IRIS_QUADROS] = { 4,4,5,6,7,8,9,10,12,13,15,17,19,21,23,26,29,32,35,39,43,48,53,60,67,75,85,97,111,128 };
#define borda ((u32 (*)[8])((u8 *)m7_tela + 6144))            // [8 x 16]
u16 iris_n, iris_bytes; static u16 base, atr;  extern const u32 iris_faixa[66][4];
void iris_liga(u16 bloco, u16 atributo)
{
    u16 i; for (i = 0; i < 128; i++) ((u32 *)borda)[i] = 0xFFFFFFFF;
    base = bloco; atr = atributo; DMA_doDma(DMA_VRAM, borda, bloco * 32, 256, 2); iris_n = iris_bytes = 0;
}
void iris_conta(u16 r, bool dentro)
{
    static u8 w[128]; u16 bx, by, n = 0, e = 0; VDPSprite *s = iris_sprites; const u32 (*faixa)[4] = iris_faixa + (dentro ? 33 : 0);
    {                                                    // meia largura de cada linha: pontos com (x+1/2)2 + (y+1/2)2 <= r2, so com somas
        s16 d; s16 dx = (r - 1) * 2, dy = 0; u16 y, x = r; u8 *p = w; d = r - 1;         // d = r2 - (x-1/2)2 - (y+1/2)2, sem o meio ponto que sobra
        for (y = 128; y; y--) { while (d < 0 && x) { d += dx; dx -= 2; x--; } *p++ = x; dy += 2; d -= dy; }
    }
    for (by = 0; by < 4; by++) for (bx = 0; bx < 4; bx++) {
        u16 x0 = bx << 5, a = w[by << 5], b = w[(by << 5) + (by == 3 ? 15 : 31)], t; const u8 *p = w + (by << 5); s16 X = 128 + 128 + x0, Y = 128 + 112 + (by << 5);
        if (dentro ? b >= x0 + 32 : a <= x0) t = base; else if (dentro ? a <= x0 : b >= x0 + 32) continue;
        else if (e > 112) t = base; else {
            u32 *d = borda[e]; u16 l, m = by == 3 ? 16 : 32, c1 = by == 3 ? 16 : 32, c2 = c1 * 2, c3 = c1 * 3;                 // com muita borda, desenha de duas em duas linhas: a conta tem de caber no quadro
            if (r < 48) for (l = m; l; l--) { s16 v = *p++ - x0; const u32 *f = faixa[v <= 0 ? 0 : v >= 32 ? 32 : v]; d[0] = *f++; d[c1] = *f++; d[c2] = *f++; d[c3] = *f; d++; }
            else for (l = m >> 1; l; l--) { s16 v = *p - x0; const u32 *f = faixa[v <= 0 ? 0 : v >= 32 ? 32 : v]; u32 k; p += 2; k = *f++; d[0] = k; d[1] = k; k = *f++; d[c1] = k; d[c1 + 1] = k; k = *f++; d[c2] = k; d[c2 + 1] = k; k = *f; d[c3] = k; d[c3 + 1] = k; d += 2; }
            t = base + 16 + e; e += by == 3 ? 8 : 16;
        }
        #define POE(xx, yy, f) s->y = yy; s->size = by == 3 ? 13 : 15; s->link = ++n; s->attribut = atr | (f) | t; s->x = xx; s++;
        POE(X, Y, 0) POE(512 - 32 - X, Y, 0x800) { s16 Z = 480 - (by == 3 ? 16 : 32) - Y; POE(X, Z, 0x1000) POE(512 - 32 - X, Z, 0x1800) }
    }
    if (n) s[-1].link = 0; else { s->y = 0; s->x = 0; s->size = 0; s->link = 0; n = 1; }
    iris_n = n; iris_bytes = e << 5;
}
void iris_envia(u16 v)
{
    if (iris_bytes) DMA_doDma(DMA_VRAM, borda, (base + 16) * 32, iris_bytes >> 1, 2);
    if (iris_n) DMA_doDma(DMA_VRAM, iris_sprites, v, iris_n << 2, 2);
}

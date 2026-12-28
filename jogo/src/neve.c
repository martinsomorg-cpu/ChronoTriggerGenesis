// Neve que cai (camada 3 do SNES, misturada por cima de tudo): os flocos dela em pecas de 32 x 32, no passo do SNES. O desenho e as cenas saem da ROM (ferramentas/neve.py).
// Vao no fim da lista de pecas: numa linha cheia o console deixa de mostrar o floco, nunca o personagem. Uma em cada tres casas fica vazia, para sobrar linha para os outros.
#include "jogo.h"
#include "neve_dados.h"
#define TILE_NEVE (VAZIO / 32 - 16)          // TETO_OBJ, em objetos.c, guarda o lugar
static u8 pronta;

u8 neve_aqui(void) { u8 i; if (!cena) return 0; for (i = 0; i < N_NEVE; i++) if (neve_cenas[i].cena == cena->numero) return i + 1; return 0; }

static u8 carrega(u8 k)                      // os flocos na cor do cenario mais perto da que o SNES mostra
{
    u32 *b = DMA_allocateAndQueueDma(DMA_VRAM, TILE_NEVE * 32, 256, 2); const u32 *const d = neve_desenho[neve_cenas[k].desenho]; s16 melhor = 99; u8 i, c = 1;
    if (!b) return FALSE;
    for (i = 1; i < 32; i++) if (i != 16)
    {
        const u16 v = PAL_getColor(i); const s16 l = abs((s16) (v >> 1 & 7) - neve_cenas[k].r) + abs((s16) (v >> 5 & 7) - neve_cenas[k].g) + abs((s16) (v >> 9 & 7) - neve_cenas[k].b);
        if (l < melhor) { melhor = l; c = i; }
    }
    for (i = 0; i < 128; i++)
    {
        const u8 q = d[i & 31] >> (24 - (i >> 5 << 3)); u32 v = 0; u8 k;
        for (k = 0; k < 8; k++) v = v << 4 | (q << k & 0x80 ? c & 15 : 0);
        b[i] = v;
    }
    pronta = c < 16 ? 1 : 2; return TRUE;
}

u16 neve_sprites(u16 n)
{
    const u8 k = neve_aqui(); u16 *p, a, m; s16 x, y, sx, sy;
    if (!k) return n;
    if (!brilho) pronta = 0;
    if (!pronta) { if (brilho == 15) carrega(k - 1); return n; }
    sx = (s32) neve_cenas[k - 1].px * (s32) quadros_jogo >> 4; sy = (s32) neve_cenas[k - 1].py * (s32) quadros_jogo >> 4;
    if (neve_cenas[k - 1].segue) { sx += cam_x + abalo_x; sy += cam_y + abalo_y; }
    a = TILE_ATTR_FULL(pronta - 1, TRUE, 0, 0, TILE_NEVE); m = (u16) ((sx >> 5) + (sy >> 5) + 6000) % 3; p = (u16 *) &vdpSpriteCache[n];
    for (y = -(sy & 31); y < 224; y += 32, m = m == 2 ? 0 : m + 1)
    {
        u8 q = m;
        for (x = -(sx & 31); x < 256; x += 32, q = q == 2 ? 0 : q + 1)
        {
            if (!q) continue;
            if (n >= 62) return n;
            *p++ = y + 0x80; *p++ = SPRITE_SIZE(4, 4) << 8 | ++n; *p++ = a; *p++ = x + 0x80;
        }
    }
    return n;
}

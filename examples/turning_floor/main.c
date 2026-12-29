// A floor that turns and stretches, on a Mega Drive with no helper chip.
// Left and right: turn. Up and down: go and come back. A and B: farther and closer. C: stop and start by itself.
#include <genesis.h>
#include "m7_giro.h"

extern const u8 *const floor_tab[3];                       // the three reductions of the texture (make.py)
extern const u16 floor_colors[16], sky_colors[16], ball_colors[16];
extern const u8 balls[];
void giro_inicio(void);

// Video memory, in tiles of 32 bytes. The engine itself uses D000 (sprites) and D800 to DFFF (its two tables of horizontal scroll)
#define T_FLOOR0 1                                         // first picture of the floor: 256 tiles
#define T_FLOOR1 257                                       // second picture
#define T_SKY    513                                       // 7 flat tiles
#define T_BALL   520                                       // 1 + 4 + 9 + 16 tiles
#define HORIZON  56                                        // always even

static const s16 place[6][2] = { { 256, 88 }, { 256, 424 }, { 63, 256 }, { 449, 296 }, { 120, 130 }, { 392, 382 } };      // where the balls stand on the floor
volatile u16 pictures, frames;                             // for whoever wants to measure: new pictures of the floor and pictures of the TV

static void video(void)
{
    u16 y, x, m[64]; u32 t[8];
    VDP_setEnable(FALSE);
    VDP_setScreenWidth256(); VDP_setPlaneSize(64, 32, FALSE);
    VDP_setBGAAddress(0xC000); VDP_setBGBAddress(0xE000); VDP_setSpriteListAddress(0xD000); VDP_setHScrollTableAddress(0xD400); VDP_setWindowAddress(0xF000);
    VDP_setScrollingMode(HSCROLL_LINE, VSCROLL_PLANE); VDP_setBackgroundColor(0);
    DMA_doVRamFill(0, 0, 0, 1); DMA_waitCompletion(); VDP_setAutoInc(2);
    for (y = 0; y < 7; y++) {                              // the sky: 7 rows of plane A, each in one color
        for (x = 0; x < 8; x++) t[x] = 0x11111111UL * (y + 1);
        DMA_doDma(DMA_VRAM, t, (T_SKY + y) * 32, 16, 2);
        for (x = 0; x < 64; x++) m[x] = TILE_ATTR_FULL(PAL1, 0, 0, 0, T_SKY + y);
        DMA_doDma(DMA_VRAM, m, 0xC000 + y * 128, 64, 2);
    }
    DMA_doDma(DMA_VRAM, (void *)balls, T_BALL * 32, 30 * 16, 2);
    PAL_setColors(0, floor_colors, 16, CPU); PAL_setColors(16, sky_colors, 16, CPU); PAL_setColors(32, ball_colors, 16, CPU);
}

static u16 sprites(const GiroCamera *c, VDPSprite *l)
{   // giro_acha says where a point of the floor falls on the screen, and the scale there. Nearer first: they cover the others
    static const u8 first[4] = { 0, 1, 5, 14 }; u16 i, j, n = 0, scale; s16 x, y;
    for (i = 0; i < 6; i++) {
        VDPSprite s; u16 k;
        if (!giro_acha(c, place[i][0], place[i][1], &x, &y, &scale) || y > 232 || x < -16 || x > 272) continue;
        k = scale > 900 ? 0 : scale > 450 ? 1 : scale > 260 ? 2 : 3;                 // size: 8, 16, 24 or 32 dots
        s.x = x + 128 - 4 * (k + 1); s.y = y + 128 - 8 * (k + 1); s.size = SPRITE_SIZE(k + 1, k + 1); s.link = 0; s.attribut = TILE_ATTR_FULL(PAL2, 1, 0, 0, T_BALL + first[k]);
        for (j = n++; j && l[j - 1].y + 8 * ((l[j - 1].size & 3) + 1) < s.y + 8 * (k + 1); j--) l[j] = l[j - 1];
        l[j] = s;
    }
    if (!n) { l[0].x = l[0].y = 0; l[0].size = 0; l[0].attribut = 0; n = 1; }         // never an empty list: a copy of zero bytes is, for the video chip, one of 128 KB
    for (i = 0; i < n; i++) l[i].link = i + 1 < n ? i + 1 : 0;
    return n;
}

int main(bool hard)
{
    GiroCamera c = { 96, 80, 0, HORIZON, 88, 256 }; VDPSprite l[8]; u16 t = vtimer, before = 0, now; bool alone = TRUE; s32 x = (s32)88 << 14, y = (s32)256 << 14;
    video(); giro_inicio(); giro_liga(floor_tab, T_FLOOR0, T_FLOOR1, &giro_forma_pista, HORIZON); VDP_setEnable(TRUE);
    while (TRUE) {
        u16 d = vtimer - t; s16 go = 0; if (d > 8) d = 8; t += d; frames = vtimer;          // how many TV pictures passed: the speed does not depend on how fast the floor is drawn
        JOY_update(); now = JOY_readJoypad(JOY_1); if (now & ~before & BUTTON_C) alone = !alone; before = now;
        if (now & (BUTTON_DIR | BUTTON_A | BUTTON_B)) alone = FALSE;
        if (alone) { go = 2; c.angulo += d; }                                          // circles, and slowly farther and closer
        if (now & BUTTON_LEFT) c.angulo -= 4 * d;
        if (now & BUTTON_RIGHT) c.angulo += 4 * d;
        if (now & BUTTON_UP) go = 3;
        if (now & BUTTON_DOWN) go = -3;
        if ((now & BUTTON_A) && c.escala < 190) c.escala += d;
        if ((now & BUTTON_B) && c.escala > 66) c.escala -= d;
        c.angulo &= 1023;                                                             // 1024 = one full turn
        x += (s32)giro_sen(c.angulo) * go * (s16)d >> 1; y += (s32)giro_cos(c.angulo) * go * (s16)d >> 1;      // 16384 = 1: positions with 14 bits of fraction
        x &= (512L << 14) - 1; y &= (512L << 14) - 1; c.x = x >> 14; c.y = y >> 14;
        giro_quadro(&c, l, sprites(&c, l));                                            // draws in RAM and queues the copy; waits if the previous picture has not gone yet
        pictures = giro_imagens;
    }
}

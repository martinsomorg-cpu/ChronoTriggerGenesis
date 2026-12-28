// O casco de Lavos no espaco (FF24), a cena inteira: ele chega girando de muito longe, some, passa rente a camera e cai na Terra. Trajeto medido no SNES quadro a quadro (out/filme_24.npz); as estrelas seguem as regras do original.
#include "bancada.h"
#include "m7_objeto.h"
#include "m7_estrelas.h"
#include "m7_giro.h"
extern const u8 lavos_tex[], casco_estrela[64], terra_blocos[]; extern const u16 lavos_cor[16], casco_cor[32], terra_tam[4], terra_mapa[]; extern const struct { u16 t; s8 z, x, y, nada; } casco_vel[];
#define B_CASCO 1
#define B_ESTRELA 64                     // um quadro inteiro: 896 blocos
#define B_TERRA 960
#define B_GRANDE 1080                    // duas imagens de 16 x 14 blocos; antes delas, 16 blocos lisos no mesmo lugar
volatile u16 objeto_fim, objeto_t;
static u16 (*fundo)[32];                  // plano A parado: so a Terra
static void linka(VDPSprite *s) { u16 i; for (i = 0; i < 4; i++) s[i].link = i < 3 ? i + 1 : 0; }
// Casco enorme, em pontos de 8: cada bloco da tela e uma cor so. Monta o mapa da tela inteira
static void blocao(u16 (*m)[32], s16 co, s16 se, s16 x0, s16 y0)
{
    s16 passo[32]; u16 x, y; s32 u = (s32)co * (4 - x0), v = -(s32)se * (4 - x0), fu = (s32)se * (4 - y0), fv = (s32)co * (4 - y0);
    for (x = 0; x < 32; x++) { passo[x] = ((v >> 8) << 7) + (u >> 8); u += co * 8; v -= se * 8; }
    for (y = 0; y < 28; y++) {
        s16 o = ((fv >> 8) << 7) + (fu >> 8) + 64 * 128 + 64; const s16 *p = passo; u16 *d = m[y]; const u16 *f = fundo[y];
        for (x = 32; x; x--, f++) { u16 a = o + *p++; u8 c = a < 16384 ? lavos_tex[a] : 0; *d++ = c ? (c >> 4) + TILE_ATTR_FULL(PAL2, 0, 0, 0, B_GRANDE) : *f; }
        fu += se * 8; fv += co * 8;
    }
}
// Casco grande: 128 x 112 pontos no canto de cima, a direita, com pontos de 2; so o circulo que ele ocupa (31 pontos da textura para cada lado)
extern void m7_objeto_dobro(const u8 *tex, const s16 *passo, const u16 *onde, u8 *dest, u16 n);
static void grande(u8 *d, s16 co, s16 se, s16 x0, s16 y0, u16 esc)
{
    s16 passo[64], r = 31 * 256 / esc, w = r, dd = r, dy; u16 onde[64], i, y; u8 larg[128]; s32 u = (s32)co * (129 - x0), v = -(s32)se * (129 - x0), fu = (s32)se * (1 - y0), fv = (s32)co * (1 - y0);
    for (i = 0; i < 64; i++) { passo[i] = ((v >> 8) << 7) + (u >> 8); onde[i] = (i >> 2 << 5) + (i & 3); u += co * 2; v -= se * 2; }
    for (y = 0; y < 128; y++) { while (dd < 0 && w) { w--; dd += 2 * w + 1; } larg[y] = w; dd -= 2 * y + 1; }        // meia largura do circulo em cada linha
    memset(d, 0, 7168);
    for (y = 0; y < 56; y++, fu += se * 2, fv += co * 2) {
        s16 e, f; dy = y * 2 - y0; if (dy < 0) dy = -dy; if (dy > r || dy > 127) continue;
        e = (x0 - larg[dy] - 128) >> 1; f = (x0 + larg[dy] - 128 + 1) >> 1; if (e < 0) e = 0; if (f > 64) f = 64; if (f <= e) continue;
        m7_objeto_dobro(lavos_tex + (((fv >> 8) << 7) + (fu >> 8) + 64 * 128 + 64), passo + e, onde + e, d + (y >> 2) * 512 + ((y & 3) << 3), f - e);
    }
}
static void poe_fundo(const u16 (*f)[32]) { u16 y; for (y = 0; y < 28; y++) DMA_doDma(DMA_VRAM, (void *)f[y], 0xC000 + y * 128, 32, 2); }
static void clareia(u16 b)               // brilho de 0 a 15, como o do SNES
{
    u16 c[48], i, v; static u8 n[8]; for (i = 0; i < 8; i++) n[i] = (i * b * 2 + 15) / 30;
    for (i = 0; i < 48; i++) { v = i < 32 ? casco_cor[i] : lavos_cor[i - 32]; if (!(i & 15)) v = 0; c[i] = n[v >> 9 & 7] << 9 | n[v >> 5 & 7] << 5 | n[v >> 1 & 7] << 1; }
    DMA_doDma(DMA_CRAM, c, 0, 48, 2);
}
void cena_objeto(void)
{
    u8 *b = giro_memoria(), *g = b + 2048; VDPSprite s[4]; u16 t = 0, i, ang, foi = 0, vaga = 0, y, x, e = 0, antes; u16 m[16]; s16 px = 128, py = 112, vz = 0, vx = 0, vy = 0;
    bancada_tela(); clareia(0); estrelas_liga(B_ESTRELA, casco_estrela); fundo = (void *)(b + 10240);
    for (y = 0; y < 28; y++) { for (x = 0; x < 32; x++) fundo[y][x] = TILE_ATTR_FULL(PAL1, 0, 0, 0, B_ESTRELA + y * 32 + x); DMA_doDma(DMA_VRAM, fundo[y], 0xE000 + y * 128, 32, 2); }
    memset(fundo, 0, 1792); for (y = 0; y < terra_tam[2]; y++) for (x = 0; x < terra_tam[1]; x++) { u16 k = terra_mapa[y * terra_tam[1] + x]; if (k) fundo[y + terra_tam[3]][x] = TILE_ATTR_FULL(PAL0, 0, 0, 0, B_TERRA - 1 + k); }
    DMA_doDma(DMA_VRAM, (void *)terra_blocos, B_TERRA * 32, terra_tam[0] * 16, 2);
    for (i = 0; i < 16; i++) memset(b + i * 32, i * 17, 32);
    DMA_doDma(DMA_VRAM, b, B_GRANDE * 32, 256, 2); *(vu32 *)0xC00004 = 0x40000010; *(vu32 *)0xC00000 = 0; memset(b, 0, 896); DMA_doDma(DMA_VRAM, b, 0xD400, 448, 2);
    SYS_doVBlankProcess(); antes = vtimer;
    while (!bancada_sai()) {             // t = 0 e o quadro 38 da gravacao; a cena segue o relogio da TV, mesmo quando uma imagem leva mais de um quadro
        s16 esc, co, se; bool perto = t >= 1173 && t < 1212, some = t >= 1561;       // perto: o casco e maior que os sprites
        while (t >= casco_vel[e].t) { vz = casco_vel[e].z; vx = casco_vel[e].x; vy = casco_vel[e].y; e++; }
        if (t < 1173) { i = t & 1 ? 0 : 64; estrelas_anda(i, i + 64, vz * 2, vx * 2, vy * 2); }          // metade em cada quadro, com o passo dobrado
        esc = t < 119 ? 3828 : t < 173 ? 3828 - (t - 119) * 64 : t < 1073 ? 383 : t < 1127 ? 383 + (t - 1073) * 64 : t < 1173 ? 3828 : (t - 1173) * 7;
        ang = (512 + 22 * t) & 1023; if (t >= 1173) { px = 249 - (t - 1173) / 2; py = 27 + (t - 1173) / 2; }
        co = ((s32)giro_cos(ang) * esc) >> 14; se = ((s32)giro_sen(ang) * esc) >> 14;
        if (perto) { if (t >= 1184) grande(g, co, se, px, py, esc); else blocao((void *)g, co, se, px, py); } else if (!some) m7_objeto(b, lavos_tex, co, se, -se, co);
        m7_objeto_sprites(s, perto || some ? -100 : px, py, TILE_ATTR_FULL(PAL2, 1, 0, 0, B_CASCO)); linka(s);
        objeto_fim = *(vu16 *)0xC00008 >> 8; SYS_disableInts(); while (!(*(vu16 *)0xC00004 & 8));
        if (!perto && !some) DMA_doDma(DMA_VRAM, b, B_CASCO * 32, M7O_BYTES / 2, 2);
        DMA_doDma(DMA_VRAM, s, 0xD000, 16, 2); if (t < 96) clareia(t / 6); else if (t >= 1628 && t < 1716) clareia(15 - (t - 1622) / 6);
        if (perto && t < 1184) poe_fundo((void *)g);
        else if (perto) {
            if (!foi) { foi = 1; poe_fundo((void *)fundo); }
            DMA_doDma(DMA_VRAM, g, (B_GRANDE + vaga) * 32, 224 * 16, 2);
            for (y = 0; y < 14; y++) { for (x = 0; x < 16; x++) m[x] = TILE_ATTR_FULL(PAL2, 0, 0, 0, B_GRANDE + vaga + y * 16 + x); DMA_doDma(DMA_VRAM, m, 0xC020 + y * 128, 16, 2); }
            vaga ^= 224;
        } else if (foi == 1) { foi = 2; poe_fundo((void *)fundo); }
        SYS_enableInts(); JOY_update(); objeto_t = t; while (*(vu16 *)0xC00004 & 8);
        i = vtimer - antes; antes = vtimer; t += i ? i : 1; if (t >= 1746) break;
    }
    VDP_setEnable(FALSE);
}

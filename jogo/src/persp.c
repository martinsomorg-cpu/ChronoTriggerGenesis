// tamanho:
#pragma GCC optimize ("Os", "no-tree-loop-distribute-patterns")
// O mapa de 1000 d.C. em perspectiva (C6:E90F do SNES, Mode 7 com uma matriz por par de linhas): a cena que mostra onde ficam as coisas.
// A conta de cada par de linhas e a do original; a figura sai em 128 x 112 pontos de 2 x 2, em duas imagens que se revezam, e so a parte de cada fileira que cai no mapa e desenhada.
#include "jogo.h"
#include "mundo_motor.h"
#include "mundo.h"
#include "mundo_dados.h"
#include "persp.h"
#define B_(a) (mr_base[-(s16)(a)])
#define W_(a) (*(u16 __attribute__((may_alias)) *)(mr_base - (s16)(a) - 1))
#define T_FIG    1                           // duas imagens de 14 fileiras x 32
u16 persp_v __attribute__((used));
#define T_CEU    (T_FIG + 896)
extern void *tela_dela;
#define P ((Persp *)tela_dela)
extern s16 *mapao_p, *mapao_t; void mapao_linha(void); extern vu8 espera_copia;
static void aponta(u16 v) { mapao_p = mapao_t + (v < 224 ? (v + 1) >> 1 : 0); VDP_setAutoInc(0); *(vu32 *)0xC00004 = VDP_WRITE_VSRAM_ADDR((u32)0); *(vu16 *)0xC00000 = *mapao_p++; }
static void vblank_(void) { if (espera_copia || !mapao_t) VDP_setHInterrupt(FALSE); else aponta(224); }
// n blocos de 4 pontos.  d0 = resto de v : u (8.8), d1 = v, d2 e d3 = os passos.  A textura: u na parte alta do endereco, v na baixa
void persp_fileira(const u8 *tex, u8 *par, u8 *impar, u32 uv, u32 v, u32 passo, u32 passo_v, u32 n);
#define PONTO_(r) " move.w %d0,%d4\n move.b %d1,%d4\n move.b (%a0,%d4.w),(" r ")+\n add.l %d2,%d0\n addx.b %d3,%d1\n"
__asm__(".globl persp_fileira\npersp_fileira:\n movem.l %d2-%d5/%a2,-(%sp)\n movem.l 24(%sp),%a0-%a2\n movem.l 36(%sp),%d0-%d3\n moveq #32,%d5\n sub.w 54(%sp),%d5\n mulu #48,%d5\n jmp 1f(%pc,%d5.w)\n"
"1:\n .rept 32\n" PONTO_("%a1") PONTO_("%a1") PONTO_("%a2") PONTO_("%a2") " .endr\n movem.l (%sp)+,%d2-%d5/%a2\n rts\n");
static inline s16 baixo(s32 a, s16 b)       // a / b (b > 0), arredondado para baixo
{ return a >= 0 ? divs(a, b) : -(s16)divs(-a + b - 1, b); }
static bool corta(s32 x, s16 d, s32 fim, s16 *de, s16 *ate)      // em que blocos 0 <= x + bloco * d < fim; FALSE = em nenhum
{
    s32 y = x + ((s32)d << 5); s16 a = 0, b = 31; const bool volta = d < 0;
    if (volta) { d = -d; x = fim - 1 - x; y = fim - 1 - y; }      // espelha: agora x so cresce
    if (y < 0 || x >= fim) return FALSE;
    if (x < 0) { a = baixo(-x, d); if (a > *de) *de = a; }
    if (y >= fim) { b = baixo(fim - 1 - x, d); if (b < *ate) *ate = b; }
    return TRUE;
}
static void apaga_(u16 *a, u16 *b, s16 n) { while (n-- > 0) { *a++ = 0; *b++ = 0; } }
static void fileira(u16 j, u8 *a, u8 *b)
{
    const u16 r = mulu(P->t, j); const u16 pa = (u16)(P->pa + r) >> 8, pb = (u16)(P->pb + r) >> 8;
    const u16 ma = divu(P->c, pa), mb = divu(P->s, pa), mc = divu(P->s, pb), md = divu(P->c, pb);
    const s16 A = P->sinal & 1 ? -ma : ma, B = P->sinal & 2 ? -mb : mb, C = P->sinal & 2 ? mc : -mc, D = P->sinal & 1 ? -md : md, y = (j << 1) - 224;
    s32 u = muls(B, y) - ((s32)A << 7) + ((s32)(P->x - 16) << 8), v = muls(D, y) - ((s32)C << 7) + ((s32)(P->y - 48) << 8); s16 de = 0, ate = 31;
    if (!corta(u, A << 3, 96L << 8, &de, &ate) || !corta(v, C << 3, 128L << 8, &de, &ate) || de > ate) { apaga_((u16 *)a, (u16 *)b, 32); return; }
    if (de) { u += muls(A << 3, de); v += muls(C << 3, de); apaga_((u16 *)a, (u16 *)b, de); }
    if (ate < 31) apaga_((u16 *)(a + (ate << 1) + 2), (u16 *)(b + (ate << 1) + 2), 31 - ate);
    u += 8 << 8;
    { const s16 pu = A << 1, pv = C << 1; persp_fileira(persp_mapa, a + (de << 1), b + (de << 1), (u32)(u8)v << 24 | (u16)u, (u8)(v >> 8), (u32)(u8)pv << 24 | (u16)pu, (u8)(pv >> 8), ate - de + 1); }
}
static bool olha(void)                      // a camera andou? guarda a vista nova
{
    const u16 T = mr_ef.grade_em, g = W_(T + 0x22); const u16 v[6] = {g, W_(T + 0x24), W_(T + 0x26) << 8 | (W_(T + 0x28) & 255), W_(T + 0x2A), W_(T + 0x2C), W_(T + 0x1A)}; s16 c, s; u16 b, d; u8 i, m = 0;
    for (i = 0; i < 6; i++) if (P->vista[i] != v[i]) { P->vista[i] = v[i]; m = 1; }
    if (!m) return FALSE;
    c = dial_seno[(g + 256) & 1023]; s = dial_seno[g & 1023]; P->sinal = (c < 0) | (s < 0) << 1; c = abs(c); s = abs(s); if (c > 255) c = 255; if (s > 255) s = 255;
    P->c = mulu(c, v[1] & 255); P->s = mulu(s, v[1] & 255); P->t = persp_passos[v[5] >> 0 & 31];
    P->pa = (v[2] & 0xFF00) - 56 * P->t; P->pb = (v[2] << 8) - 56 * P->t;
    b = divu(P->s, v[2] >> 8); d = divu(P->c, v[2] & 255); b = mulu(0x70, b) >> 8; d = mulu(0x70, d) >> 8;
    P->x = v[3] + (P->sinal & 2 ? -b : b); P->y = v[4] + (P->sinal & 1 ? -d : d); return TRUE;
}
void persp_abre(void *memoria)              // com a tela preta
{
    u16 i, y; u8 k; tela_dela = memoria; memset(P, 0, sizeof(Persp)); P->vista[0] = 0xFFFF; P->na_tela = 1; mapao_t = NULL;
    VDP_setEnable(FALSE); VDP_setHilightShadow(FALSE); VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_PLANE); VDP_setAutoInc(2);
    VDP_fillTileData(0, 0, T_CEU, TRUE); VDP_loadTileData(persp_ceu, T_CEU, 28, DMA);
    VDP_fillTileMapRect(BG_A, 0, 0, 0, 64, 32); VDP_fillTileMapRect(BG_B, 0, 0, 0, 64, 32);
    for (y = 0; y < 28; y++) { VDP_fillTileMapRectInc(BG_A, T_FIG + (y << 5), 0, y, 32, 1); VDP_fillTileMapRect(BG_B, TILE_ATTR_FULL(PAL1, 0, 0, 0, T_CEU + y), 0, y, 32, 1); }
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0); VDP_setVerticalScroll(BG_B, 0);
    for (k = 0; k < 2; k++) for (i = 0; i < 116; i++) P->rola[k][i] = (k ? 112 : 0) - i;
    memset(paleta, 0, 128); for (i = 0; i < 48; i++) paleta[i] = persp_cores[i];
    SYS_setHIntCallback((VoidCallback *)mapao_linha); SYS_setVIntCallback(vblank_); VDP_setHIntCounter(1); VDP_setEnable(TRUE);
}
// Desenha ate a TV chegar perto do fim da tela.  As fileiras k, k + 8, k + 16... vao juntas para o video, em duas copias.
// Com a camera andando, so as fileiras pares, cada uma copiada em duas; parada, a imagem e refeita inteira.
void persp_passo(u8 *ma, u8 *mb)
{
    const u32 t0 = vtimer; u8 nesta = 0; persp_v = GET_VCOUNTER;
    while (!P->pronta)
    {
        const u16 v = GET_VCOUNTER; u8 *const a = P->vez ? mb : ma;
        if (vtimer != t0 || (v >= 190 && v < 224)) return;
        if (!P->andando)                    // comeca uma imagem
        {
            if (olha()) P->meia = P->era_meia = TRUE; else if (P->era_meia) P->meia = P->era_meia = FALSE; else return;
            P->andando = TRUE; P->k = 0; P->linha = 0;
        }
        else if (!P->meia && !P->linha && olha()) { P->meia = P->era_meia = TRUE; P->k = 0; }      // andou no meio da nitida: larga e comeca a nova
        if (!P->linha && nesta == 2) return;                       // as duas memorias ja esperam a copia
        fileira(P->k + (P->linha << 3), a + (P->linha << 6), a + 14 * 64 + (P->linha << 6));
        if (++P->linha < 14) continue;
        {
            const u32 vai = ((u32)(T_FIG + (P->na_tela ? 0 : 448)) << 5) + (P->k << 2); u8 i;
            for (i = 0; i <= P->meia; i++) { DMA_queueDma(DMA_VRAM, a, vai + (i << 2), 14 * 32, 32); DMA_queueDma(DMA_VRAM, a + 14 * 64, vai + (i << 2) + 2, 14 * 32, 32); }
        }
        nesta++; P->linha = 0; P->vez ^= 1; P->k += P->meia ? 2 : 1;
        if (P->k >= 8) { P->andando = FALSE; P->pronta = TRUE; }
    }
}
void persp_mostra(void)                     // logo depois do quadro
{
    if (P->pronta) { P->pronta = FALSE; P->na_tela ^= 1; }
    mapao_t = P->rola[P->na_tela]; VDP_setHInterrupt(TRUE); aponta(GET_VCOUNTER);
}
void persp_fecha(void)
{
    mapao_t = NULL; VDP_setHInterrupt(FALSE); VDP_setHIntCounter(0); VDP_setAutoInc(2); cortes_volta();
    VDP_setHilightShadow(TRUE); VDP_setVerticalScroll(BG_A, 0); mr_ef.grade = 0;
}

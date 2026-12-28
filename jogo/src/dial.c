// tamanho:
#pragma GCC optimize ("Os", "no-tree-loop-distribute-patterns")
// O seletor de epocas da Epoch (C2:6A34, modo 8): as ondas que giram atras, o relogio com o ponteiro e os nomes. As tarefas (o controle, os nomes e o giro das cores)
// sao as do jogo, traduzidas; aqui fica a imagem. As ondas (modo7/ferramentas/relogio.py): 256 x 112 pontos de 1 x 2; cada fileira e copiada do fio do seu angulo, 5 grupos de 8 fileiras por
// quadro, em duas imagens que se revezam, na sombra do Mega (o dobro de degraus de cor). O mostrador e de sprites: num plano, os blocos dele tirariam as ondas da sombra.
#include "jogo.h"
#include "mundo_motor.h"
#include "mundo.h"
#include "mundo_dados.h"
#define B_(a) (mr_base[-(s16)(a)])
#define W_(a) (*(u16 __attribute__((may_alias)) *)(mr_base - (s16)(a) - 1))
#define COLUNAS  33
#define FILEIRAS 14                          // de blocos
#define PASSO    5                           // fileiras por quadro
#define T_ONDA   1                           // duas imagens de 14 fileiras x 33
#define T_RELOGIO (T_ONDA + 2 * FILEIRAS * COLUNAS)
#define N_RELOGIO 64
#define T_NOMES  (T_RELOGIO + N_RELOGIO)
#define T_MAO    (T_NOMES + N_NOMES)         // duas de 36
#define A_ROLA   0xB800                      // rolagem de lado, linha a linha: uma tabela por imagem, 0x400 cada
extern const u16 relogio_cores[], relogio_mostrador[], relogio_letras[]; extern const u8 relogio_blocos[];
extern void relogio_desenha(u8 *dest, s16 *rolagem, u16 angulo, u16 fileira);
#define TAREFA   0xC30                       // a do seletor: a primeira livre (as quatro de antes ficam para as baixas)
typedef struct
{
    u8 onda[PASSO * COLUNAS * 32]; s16 lado[224];           // as fileiras prontas deste quadro, e a rolagem de lado da imagem inteira
    u8 dp[0x100], ram[0x1B30 - 0x900];
    u32 mao[36 * 8];
    s16 rola[2][116];
    u16 angulo, giro; s16 mao_x, mao_y; u16 mao_pos; u8 mao_vez, na_tela, k, fim;
} Dial;
_Static_assert(sizeof(Dial) <= 15600 && T_MAO + 72 <= A_ROLA / 32, "seletor: nao cabe");
extern const MundoMapa *mr_mapa; extern bool mr_so_regras; extern void aplica_brilho(void);
extern void *tela_dela;
#ifndef FASE
#define FASE 8                              // quadros entre montar e mostrar
#endif
#ifndef FASE_COR
#define FASE_COR 0
#endif
#define D ((Dial *)tela_dela)
extern s16 *mapao_p, *mapao_t; void mapao_linha(void); extern vu8 espera_copia;
static void aponta(u16 v) { mapao_p = mapao_t + (v < 224 ? (v + 1) >> 1 : 0); VDP_setAutoInc(0); *(vu32 *)0xC00004 = VDP_WRITE_VSRAM_ADDR((u32)0); *(vu16 *)0xC00000 = *mapao_p++; }
static void vblank_(void) { if (mapao_t) *(vu16 *)0xC00004 = 0x8D00 | (A_ROLA + (D->na_tela ? 0x400 : 0)) >> 10; if (espera_copia || !mapao_t) VDP_setHInterrupt(FALSE); else aponta(224); }
static void fileiras(void)                  // as proximas PASSO fileiras de blocos da imagem que vai aparecer
{
    const u16 n = min(PASSO, FILEIRAS - D->k); u16 i; const u16 t = (((u16)(D->giro - 896) >> 2) + FASE) >> 1;
    for (i = 0; i < n; i++) relogio_desenha(D->onda + mulu(i, COLUNAS * 32), D->lado + ((D->k + i) << 4), (t + ((D->k + i) << 3)) & 127, (D->k + i) << 3);
    DMA_queueDma(DMA_VRAM, D->onda, (T_ONDA + mulu((D->na_tela ? 0 : FILEIRAS) + D->k, COLUNAS)) << 5, mulu(n, COLUNAS * 16), 2);
    if ((D->k += n) == FILEIRAS) { DMA_queueDma(DMA_VRAM, D->lado, A_ROLA + (D->na_tela ? 0 : 0x400), 224, 4); D->k = 0; }
}
static void mao(void)                       // C2:6CC1: o triangulo do ponteiro (ponta a 40 do eixo, base de 8), girado e pintado linha a linha
{
    static const s8 forma[6] = {0, -40, -4, 0, 4, 0}; const u16 pos = W_(TAREFA + 0x18) & 1023; s16 x[3], y[3], x0, y0, y1, i, l; const s16 c = dial_seno[(pos + 256) & 1023], s = dial_seno[pos];
    if (pos == D->mao_pos) return;
    D->mao_pos = pos;
    for (i = 0; i < 3; i++) { const s16 dx = forma[i * 2], dy = forma[i * 2 + 1]; x[i] = 0x84 * 16 + (s16)((muls(dx, c) + muls(dy, s)) >> 4); y[i] = 0x70 * 16 + (s16)((muls(dy, c) - muls(dx, s)) >> 4); }      // em 1/16 de ponto
    x0 = min(x[0], min(x[1], x[2])) >> 4; y0 = min(y[0], min(y[1], y[2])) >> 4; y1 = max(y[0], max(y[1], y[2])) >> 4; D->mao_x = x0; D->mao_y = y0;
    memset(D->mao, 0, sizeof(D->mao));
    for (l = 0; l <= y1 - y0 && l < 48; l++)
    {
        const s16 yy = ((y0 + l) << 4) + 8; s16 a = 0x7FFF, b = -0x7FFF;
        for (i = 0; i < 3; i++)
        {
            const s16 j = i == 2 ? 0 : i + 1, ya = y[i], yb = y[j]; s16 q;
            if ((yy < ya) == (yy < yb)) continue;
            q = x[i] + (s16)divs(muls(x[j] - x[i], yy - ya), yb - ya); if (q < a) a = q; if (q > b) b = q;
        }
        if (a > b) continue;
        a = ((a + 8) >> 4) - x0; b = ((b + 8) >> 4) - x0; if (b <= a) b = a + 1; if (b > 48) b = 48;
        for (; a < b; a++)
        {
            const u16 co = a >> 3, r = l >> 3, q = r < 3 ? r : r - 3; const u16 t = (r < 3 ? 0 : 18) + (co < 4 ? co * 3 : 12 + (co - 4) * 3) + q; u8 *const p = (u8 *)(D->mao + (t << 3) + (l & 7)) + ((a & 7) >> 1);
            *p |= a & 1 ? 0x0F : 0xF0;
        }
    }
    D->mao_vez ^= 1; DMA_queueDma(DMA_VRAM, D->mao, (T_MAO + (D->mao_vez ? 36 : 0)) << 5, 36 * 16, 2);
}
#define PECA_(px, py, tam, at) { VDP_setSpriteFull(n, px, py, tam, at, n + 1); n++; }
static u8 desenhos(void)                    // os nomes (a fila do motor, na ordem do SNES) e o ponteiro
{
    u8 n = 0, k; 
    for (k = mr_prox[64]; k != 64; k = mr_prox[k])
    {
        const MrDesenho *const d = &mr_fila[k]; const u8 *q = c3_animas - 0xE000 + (u16)d->quadro; u8 m;
        if ((u16)d->quadro == RELOGIO_Q) continue;                  // o relogio: abaixo
        for (m = *q++; m; m--, q += 4) if (n < 70)
        {
            const s16 px = (s16)d->x + (s8)q[0], py = (s16)d->y + (s8)q[1]; const u16 w = q[3] << 8 | q[2];
            if (px > -8 && px < 256 && py > -8 && py < 224) PECA_(px, py, SPRITE_SIZE(1, 1), TILE_ATTR_FULL(PAL1, 1, w >> 15, w >> 14 & 1, T_NOMES + dial_nome_de[w & 127]))
        }
    }
    { const u16 t = T_MAO + (D->mao_vez ? 36 : 0); const s16 x = D->mao_x, y = D->mao_y;
      PECA_(x, y, SPRITE_SIZE(4, 3), TILE_ATTR_FULL(PAL1, 1, 0, 0, t)) PECA_(x + 32, y, SPRITE_SIZE(2, 3), TILE_ATTR_FULL(PAL1, 1, 0, 0, t + 12))
      PECA_(x, y + 24, SPRITE_SIZE(4, 3), TILE_ATTR_FULL(PAL1, 1, 0, 0, t + 18)) PECA_(x + 32, y + 24, SPRITE_SIZE(2, 3), TILE_ATTR_FULL(PAL1, 1, 0, 0, t + 30)) }
    { const u16 *q = relogio_mostrador; for (k = *q++; k; k--, q += 4) PECA_(q[3] - 128, q[0] - 128, q[1] >> 8, TILE_ATTR_FULL(PAL2, 1, 0, 0, T_RELOGIO + q[2])) }
    return n;
}
static void cores(void)
{
    static const u16 de[3] = {0x920, 0xA20, 0xAA0}; u16 i, k; u16 *p = paleta;
    i = (((u16)(D->angulo - 896) >> 2) + FASE_COR) >> 4; i %= relogio_cores[0] * 2 - 2; if (i >= relogio_cores[0]) i = relogio_cores[0] * 2 - 2 - i;      // as cores das ondas vao e voltam
    memcpy(p, relogio_cores + 1 + (i << 4), 32); p += 16;
    for (k = 1; k < 3; k++) for (i = 0; i < 16; i++) { const u16 c = W_(de[k] + i * 2); *p++ = dial_nivel[c & 31] | dial_nivel[32 + (c >> 5 & 31)] << 4 | dial_nivel[c >> 10 & 31] << 8; }
    paleta[31] = 0x888;                     // o ponteiro: o SNES soma este cinza ao que esta atras
}
static void quadro_(bool regras)
{
    u16 h = 0; u8 n; bool troca = FALSE;
    if (regras)
    {
        const u32 agora = vtimer; static u32 antes; u8 passos = D->fim == 0xFF ? 1 : agora - antes; if (passos > 4) passos = 4; if (!passos) passos = 1; antes = agora; if (D->fim == 0xFF) D->fim = 0;
        if (botoes & BUTTON_RIGHT) h |= 1; if (botoes & BUTTON_LEFT) h |= 2; if (botoes & BUTTON_DOWN) h |= 4; if (botoes & BUTTON_UP) h |= 8;
        for (; passos; passos--)            // um quadro perdido: as regras andam mais uma vez
        {
            B_(0xF6) = B_(0xF0) = acao_nova; B_(0xF7) = B_(0xF1) = h & ~B_(0xF9); B_(0xF8) = B_(0xF2) = acao_ctl; B_(0xF9) = B_(0xF3) = h;
            mr_so_regras = passos > 1; mr_quadro(); D->angulo += 4; if (B_(0x4C) & 2) troca = TRUE; acao_nova = 0;
        }
        mr_so_regras = FALSE;
    }
    { const u8 l = B_(0x1D) & 0x80 ? 0 : B_(0x1D) & 15; if (troca) cores(); if (l != brilho || troca) clareia(l, 0); }
    mao(); n = desenhos(); som_quadro();
    fileiras();
    fecha_sprites(n);
    if (!D->k) { D->na_tela ^= 1; D->giro = D->angulo; }
    mapao_t = D->rola[D->na_tela]; VDP_setHInterrupt(TRUE); aponta(GET_VCOUNTER);
}
static const MundoMapa mapa_dial = {.ciclo = dial_cores, .n_ciclo = 512};      // o giro das cores le daqui (no SNES, 7E:C000)
void dial(void *memoria)
{
    static const u16 lugar[7] = {0x1D9, 0x1F2, 0x1F7, 0x1F0, 0x1F1, 0x1F4, 0x1F3}, onde[7] = {0xFF80, 0, 0x64, 0xCC, 0x130, 0x198, 0x200};
    const MundoMapa *const mapa = mr_mapa; u16 i, y; u8 k; const u16 aqui = W_(0x100) & 0x1FF;
    tela_dela = memoria; memset(D, 0, sizeof(Dial)); mapao_t = NULL; D->mao_pos = 0xFFFF; D->fim = 0xFF;
    memcpy(D->dp, mr_base - 0xFF, 0x100); memcpy(D->ram, mr_base - 0x1B2F, sizeof(D->ram));
    VDP_setEnable(FALSE); VDP_setHilightShadow(TRUE); VDP_setScrollingMode(HSCROLL_LINE, VSCROLL_PLANE); VDP_setAutoInc(2);
    VDP_fillTileData(0, 0, T_RELOGIO, TRUE); VDP_loadTileData((const u32 *)relogio_blocos, T_RELOGIO, N_RELOGIO, DMA); VDP_loadTileData(dial_nomes, T_NOMES, N_NOMES, DMA);
    VDP_fillTileMapRect(BG_A, 0, 0, 0, 64, 32); VDP_fillTileMapRect(BG_B, 0, 0, 0, 64, 32);
    for (y = 0; y < 28; y++) VDP_fillTileMapRectInc(BG_A, T_ONDA + mulu(y, COLUNAS), 0, y, COLUNAS, 1);
    DMA_doVRamFill(A_ROLA, 0x800, 0, 1); VDP_waitDMACompletion(); VDP_setAutoInc(2); VDP_setVerticalScroll(BG_B, 0);
    for (k = 0; k < 2; k++) for (i = 0; i < 116; i++) D->rola[k][i] = (k ? 112 : 0) - i;
    // as tarefas, na ordem do original (C2:7389)
    memset(mr_base - 0x1B2F, 0, 0x1010); B_(0x5E) = B_(0x5F) = 0; mr_mapa = &mapa_dial;
    for (i = 0; i < 512; i++) B_(0x920 + i) = dial_cores[i];
    for (i = 0x20; i < 0x2C; i += 2) W_(i) = 0;                    // sem rolagem: os nomes moram na tela
    B_(0x1D) = 0; W_(0x4E) = 0x1AF0;
    mr.X = 0x6AC8; mr_chama(mr_nasce_);
    for (k = 0; k < 6 && aqui != lugar[k] && !(k == 5 && aqui == 0x1F6); k++);
    B_(TAREFA + 2) = 1; B_(TAREFA + 0x22) = k; W_(TAREFA + 0x18) = W_(TAREFA + 0x14) = onde[k]; B_(0x1BB7) = k;      // C2:6AD7
    mr.X = 0x74B8; mr.AL = 0xC2; mr_chama(mr_semeia_); mr.X = 0x7504; mr.AL = 0xC2; mr_chama(mr_semeia_);
    for (k = 0; k < 7; k++) { W_(0x4E) = 0x1AF0; B_(0x1AF0 + 0x22) = k; mr.X = 0x7143; mr_chama(mr_nasce_); }
    mr.X = 0x74AE; mr.AL = 0xC2; mr_chama(mr_semeia_);
    memset(paleta, 0, 128); cores(); clareia(0, 0); D->angulo = 896; D->giro = 896; D->na_tela = 1; fecha_sprites(0);
    SYS_setHIntCallback((VoidCallback *)mapao_linha); SYS_setVIntCallback(vblank_); VDP_setHIntCounter(1); VDP_setEnable(TRUE);
    while (B_(0x27C) == 8) quadro_(TRUE);
    mr.X = 0x74B3; mr.AL = 0xC2; mr_chama(mr_semeia_);
    while (brilho) quadro_(TRUE);
    mapao_t = NULL; VDP_setHInterrupt(FALSE); VDP_setHIntCounter(0); VDP_setAutoInc(2); fecha_sprites(0); cortes_volta();
    VDP_setHScrollTableAddress(VDP_getHScrollTableAddress()); VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_PLANE); VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0); VDP_setVerticalScroll(BG_B, 0); VDP_setVerticalScroll(BG_A, 0);
    memcpy(mr_base - 0xFF, D->dp, 0x100); memcpy(mr_base - 0x1B2F, D->ram, sizeof(D->ram)); mr_mapa = mapa; mr_n = 0;
}

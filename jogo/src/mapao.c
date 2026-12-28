// tamanho:
#pragma GCC optimize ("Os", "no-tree-loop-distribute-patterns")
// O mapa do Select (C2:631F do SNES, Mode 7): o mapa-mundi inteiro visto de cima, que se afasta a partir do heroi e volta para ele.
// No SNES sao 32 passos so de tamanho, sem giro. Aqui: a imagem de 96 x 128 pontos sai das celulas do mapa; cada passo gera um pequeno programa em 68000 que
// estica uma fileira na largura, e cada fileira e desenhada uma vez so: quem a estica na altura e a rolagem vertical, trocada a cada linha da TV.
#include <genesis.h>
#include "jogo.h"
#include "mundo.h"
#include "mundo_motor.h"
#include "mundo_dados.h"
#include "tabelas_rom.h"
#define T_VAZIO  0
#define T_DEGRAU 1                           // 28 tiles: o fundo que vai do preto ao azul
#define T_VAGA   32                          // duas imagens que se revezam, de 9 x 32 tiles
#define T_FIM    608                         // a imagem parada: 16 x 26
#define T_MEIO   1024                        // e a do tamanho 3: 16 x 32
#define T_LETRA  1968
#define T_MARCA  1992
#define A_MAPA   0xE000
#define NOME_T   12
#define NOME_Y   186
#define FILEIRAS 40                          // quantas fileiras de pontos cabem por vez
typedef struct
{
    u32 saida[FILEIRAS * 32];               // 4 KB: vai para o video de uma vez
    u8 pic[128][48];                         // o mapa: dois pontos por byte
    u16 cod[1300];
    s16 rola[2][226];
    u32 letra[NOME_T * 2 * 8];
    u16 x0, y0, na_tela, fim_y; u8 vaga;      // na_tela: 0 e 1 = as que se revezam, 2 = a do tamanho 3, 3 = a parada
} Mapao;
_Static_assert(sizeof(Mapao) <= 15600, "mapa do Select: nao cabe");
void *tela_dela;      // a memoria da tela especial aberta (Select, seletor ou perspectiva): uma por vez
#define M ((Mapao *)tela_dela)
#define X0 (M->x0)
#define Y0 (M->y0)
s16 *mapao_p __attribute__((used)), *mapao_t;      // onde esta a rolagem da proxima linha, e a tabela inteira da imagem que esta na tela
extern const MundoMapa *mr_mapa; extern void aplica_brilho(void);
void mapao_linha(void);
// fechada: a ultima linha e o intervalo da TV vem quase juntos, e o intervalo rearmava o ponteiro no meio daqui
__asm__(".globl mapao_linha\nmapao_linha:\n move.w #0x2700,%sr\n move.l %a0,-(%sp)\n move.l mapao_p,%a0\n move.w (%a0)+,0xC00000\n move.l %a0,mapao_p\n move.l (%sp)+,%a0\n rte");
static void aponta(u16 v)                    // v: a linha da TV agora (224 = no intervalo; no aviso do intervalo o contador ainda pode dizer 223)
{ mapao_p = mapao_t + (v < 224 ? v + 1 : 0); VDP_setAutoInc(0); *(vu32 *)0xC00004 = VDP_WRITE_VSRAM_ADDR((u32)0); *(vu16 *)0xC00000 = *mapao_p++; }
extern vu8 espera_copia;
static void vblank_(void) { if (espera_copia || !mapao_t) VDP_setHInterrupt(FALSE); else aponta(224); }
static void celulas(bool parada)             // o mapa de tiles do plano A inteiro, montado em M->saida: a imagem parada sozinha, ou as outras tres
{
    u16 *c = (u16 *)M->saida, x, y;
    for (y = 0; y < 32; y++) for (x = 0; x < 64; x++)
        if (parada) *c++ = y < 16 && x >= 3 && x < 29 ? T_FIM + y * 26 + x - 3 : 0;
        else *c++ = x < 32 ? (y < 18 ? T_VAGA + (y << 5) + x : 0) : y < 16 ? T_MEIO + (y << 5) + x - 32 : 0;
}
static void quadro_(u8 n, u8 qual, s16 *t)   // manda tudo para o video, espera a TV, troca de imagem se for outra e religa a rolagem por linha
{
    if ((qual == 3) != (M->na_tela == 3)) { celulas(qual == 3); DMA_queueDma(DMA_VRAM, M->saida, A_MAPA, 2048, 2); }
    som_quadro(); fecha_sprites(n);
    if (qual != M->na_tela)
    {
        VDP_setAutoInc(2); VDP_setHorizontalScroll(BG_A, qual == 2 ? 256 : 0); if (qual == 3) VDP_setVerticalScroll(BG_A, M->fim_y);
        M->na_tela = qual;
    }
    mapao_t = t; if (t) { VDP_setHInterrupt(TRUE); aponta(GET_VCOUNTER); }      // nesta ordem: escrever num registrador troca o endereco que o aponta deixou
}
// ---- o programa de uma fileira: para cada 8 pontos da tela, junta os pontos do mapa que caem ali
static void gera(u16 A)
{
    u16 *c = M->cod; const s16 bx = ((s32)A * (-2 * (s16)X0) & ~63) + ((s16)X0 << 8) - (16 << 8);      // tudo em 1/256 de ponto
    s32 u8_; s16 u, x, x1, par = -1; u16 col = 0; u8 aberto = FALSE;
    *c++ = 0x7E00;                          // d7 = 0
    // o primeiro ponto do mapa que aparece
    u8_ = bx; x = 0; if (u8_ < 0) { x = divu(-u8_ + A - 1, A); u8_ += (u32)x * A; }
    u = u8_ >> 8;
    while (x - (s16)(col << 3) >= 8 && col < 32) { *c++ = 0x2747; *c++ = col << 5; col++; }
    if (x & 7 && col < 32) { *c++ = 0x7600; aberto = TRUE; }
    while (x < 256 && u < 96)
    {
        u8 r; x1 = x; do { x1++; u8_ += A; } while ((s16)(u8_ >> 8) == u && x1 < 256);
        if ((u >> 1) != par) { par = u >> 1; *c++ = 0x7000; *c++ = 0x1028; *c++ = par; *c++ = 0xD040; *c++ = 0xD040; *c++ = 0x2231; *c++ = 0; *c++ = 0x2432; *c++ = 0; }
        r = u & 1 ? 2 : 1;
        while (x < x1)
        {
            const u16 fim = (col + 1) << 3; const u16 ate = x1 < fim ? x1 : fim; const u8 a = x & 7, b = ate - (col << 3);
            if (!a && b == 8) { *c++ = 0x2740 | r; *c++ = col << 5; }
            else
            {
                u32 m = 0xFFFFFFFF >> (a << 2); if (b < 8) m &= ~(0xFFFFFFFF >> (b << 2));
                if (!aberto) { *c++ = 0x2600 | r; *c++ = 0x0283; *c++ = m >> 16; *c++ = m; aberto = TRUE; }
                else { *c++ = 0x2800 | r; *c++ = 0x0284; *c++ = m >> 16; *c++ = m; *c++ = 0x8684; }
                if (b == 8) { *c++ = 0x2743; *c++ = col << 5; aberto = FALSE; }
            }
            x = ate; if (x == fim) col++;
        }
        u = u8_ >> 8;
    }
    if (aberto && col < 32) { *c++ = 0x2743; *c++ = col << 5; col++; }
    for (; col < 32; col++) { *c++ = 0x2747; *c++ = col << 5; }
    *c = 0x4E75;
}
static void NO_INLINE fileiras(u16 v, u16 n)
{
    const u8 *p = M->pic[v]; u16 k;
    for (k = 0; k < n; k++, p += 48)
    {
        register const u8 *a0 asm("a0") = p; register const u32 *a1 asm("a1") = (const u32 *)mapao_kh; register const u32 *a2 asm("a2") = (const u32 *)mapao_kl; register u32 *a3 asm("a3") = M->saida + ((k >> 3) << 8) + (k & 7); register const u16 *a4 asm("a4") = M->cod;
        asm volatile("jsr (%4)" : : "a"(a0), "a"(a1), "a"(a2), "a"(a3), "a"(a4) : "d0", "d1", "d2", "d3", "d4", "d7", "cc", "memory");
    }
}
// ---- a altura: que fileira aparece em cada linha da TV. Devolve a primeira e a quantidade
static u16 alturas(u16 D, s16 *t, u16 base, u16 *de)      // base: linha do plano em que a imagem comeca
{
    s16 b = ((s32)D * -(s16)Y0 & ~63) + ((s16)Y0 << 8) - (48 << 8); s32 k = D; u16 y; s16 v0 = 0, v1 = -1;
    v0 = (s16)((b + (D & ~63)) >> 8); if (v0 < 0) v0 = 0;
    for (y = 0; y < 224; y++, k += D)
    {
        const s16 v = (b + (k & ~63)) >> 8;
        if (v >= 0 && v < 128) { v1 = v; *t++ = base + v - v0 - y; } else *t++ = 200 - y;
    }
    t[0] = t[-1]; *de = v0; return v1 - v0 + 1;
}
static const u8 div_[32] = {ROM_MAPAO_DIV};
#define A_(p) (2040 / div_[p])
#define D_(p) (2040 / (div_[p] >> 1))
#define P_MEIO 28
static void pronta(u16 passo, u16 tile, u16 col, u16 larg)      // uma imagem inteira, antes de a tela acender
{
    u16 k, i; gera(A_(passo));
    for (k = 0; k < 128; k += FILEIRAS)
    {
        const u16 q = 128 - k < FILEIRAS ? 128 - k : FILEIRAS; fileiras(k, q);
        for (i = 0; i < q >> 3; i++) DMA_doDma(DMA_VRAM, M->saida + (i << 8) + (col << 3), (tile + ((k >> 3) + i) * larg) << 5, larg << 4, 2);
    }
}
static u8 marcas(u8 n, u16 t, const s16 *ep)   // o ponto do heroi (branco) e o da Epoch (amarelo): 16 quadros cada um, o segundo 8 depois
{
    t &= 31;
    if (t < 16) { VDP_setSpriteFull(n, (X0 << 1) - 4 - 0, Y0 - 4, SPRITE_SIZE(1, 1), TILE_ATTR_FULL(PAL3, 1, 0, 0, T_MARCA), n + 1); n++; }
    if (ep && t >= 8 && t < 24) { VDP_setSpriteFull(n, (ep[0] >> 3) + 28, (ep[1] >> 3) + 44, SPRITE_SIZE(1, 1), TILE_ATTR_FULL(PAL3, 1, 0, 0, T_MARCA + 1), n + 1); n++; }
    return n;
}
static void passo_(u16 p, u8 luz)            // um passo do meio do caminho, desenhado na hora
{
    u16 de, n, k; const u8 outra = M->vaga ^ 1; const u16 tile = T_VAGA + outra * 288; s16 *const t = M->rola[outra];
    gera(A_(p)); n = alturas(D_(p), t, outra * 72, &de); if (n > 72) n = 72;
    for (k = 0; k < n; k += FILEIRAS)
    {
        const u16 q = n - k < FILEIRAS ? n - k : FILEIRAS;
        fileiras(de + k, q); DMA_queueDma(DMA_VRAM, M->saida, (tile + ((k >> 3) << 5)) << 5, ((q + 7) >> 3) << 9, 2);
        if (k + FILEIRAS < n) quadro_(0, M->na_tela, mapao_t);
    }
    if (brilho != luz) { if (!luz) { VDP_setHInterrupt(FALSE); VDP_setAutoInc(2); } clareia(luz, 0); }      // o preto vai direto a memoria de cor: sem a rolagem por linha no meio
    M->vaga = outra; quadro_(0, outra, t);
}
// px, py: o heroi no mapa; epoch: onde ela esta, ou NULL; nome: o texto da epoca, que comeca no ponto nome_x da tela
void mapao(void *memoria, u16 px, u16 py, const s16 *epoch, const u8 *nome, u16 nome_x)
{
    u16 i, j, x, y, t0, t; const u8 q = mr_qual; const u8 *const cam = mr_mapa->camadas; const u16 *const ta = mapao_tab + (q << 9), *const tb = ta + 256; Solta s;
    tela_dela = memoria; memset(M, 0, sizeof(Mapao)); X0 = (px >> 4) + 16; Y0 = (py >> 3) + 48; mapao_t = NULL; M->vaga = 0; M->na_tela = 0;
    // o mapa em pontos: a camada de cima (1) por cima da de baixo (2). Na tabela: cima << 8 | baixo; 0x80 = nao mexe, 0 = apaga
#define PONTO_(i, sai) { u16 v = tb[PAG8(cam, (i) + 6144)]; const u16 w = ta[PAG8(cam, i)]; if (!(w & 0x8000)) v = (v & 0x00FF) | (w & 0xFF00); if (!(w & 0x80)) v = (v & 0xFF00) | (w & 0xFF); if (v & 0x8000) v &= 0xFF; if (v & 0x80) v &= 0xFF00; sai = v; }
    for (i = 0, y = 0; y < 64; y++) for (x = 0; x < 48; x++, i += 2)
    {
        u8 *const d = &M->pic[y << 1][x]; u16 a, b; PONTO_(i, a) PONTO_(i + 1, b)
        a = a << 4 | b; d[0] = a >> 8; d[48] = a;
    }
    if (mr_mapa->onde) for (i = 0; i < mr_mapa->n_vagas; i++)      // as celulas que a historia trocou
    {
        const u16 c = mr_mapa->lugar[i], v = tb[mr_celula(1, c)], w = ta[mr_celula(0, c)]; u8 *d = &M->pic[(c / 96) << 1][(c % 96) >> 1];
        for (j = 0; j < 2; j++, d += 48) { const u8 sh = j ? 0 : 8, A = v >> sh, B = w >> sh, f = B & 0x80 ? (A & 0x80 ? 0 : A) : B; if (c & 1) *d = (*d & 0xF0) | f; else *d = (*d & 15) | f << 4; }
    }
    VDP_setEnable(FALSE); VDP_setHilightShadow(FALSE); VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_PLANE); VDP_setAutoInc(2);
    VDP_fillTileData(0, 0, 1, TRUE); VDP_loadTileData(mapao_degrau, T_DEGRAU, 28, DMA); VDP_loadTileData(mapao_marca, T_MARCA, 2, DMA);
    for (y = 0; y < 32; y++) VDP_fillTileMapRect(BG_B, TILE_ATTR_FULL(PAL1, 0, 0, 0, T_DEGRAU + (y < 28 ? y : 27)), 0, y, 64, 1);
    VDP_setHorizontalScroll(BG_B, 0); VDP_setVerticalScroll(BG_B, 0); VDP_setHorizontalScroll(BG_A, 0);
    celulas(FALSE); DMA_doDma(DMA_VRAM, M->saida, A_MAPA, 2048, 2);
    pronta(31, T_FIM, 3, 26); pronta(P_MEIO, T_MEIO, 0, 32);
    alturas(D_(31), M->rola[0], 0, &i); for (y = 0; y < 224 && M->rola[0][y] == 200 - (s16)y; y++); M->fim_y = i - y;      // a parada: uma fileira por linha, sem trocar nada no meio da tela
    memset(paleta, 0, 128); for (i = 0; i < 15; i++) paleta[1 + i] = mapao_cores[q * 15 + i]; for (i = 0; i < 7; i++) paleta[17 + i] = (i + 1) << 9;
    for (i = 0; i < 15; i++) paleta[49 + i] = mapao_pal[i];
    s.t = nome; s.volta = NULL; s.x = 0; while (escreve_solta(&s, M->letra, NOME_T, 1, 2, 8)); VDP_loadTileData(M->letra, T_LETRA, NOME_T * 2, DMA);
    clareia(0, 0); fecha_sprites(0); VDP_setEnable(TRUE);
    SYS_setHIntCallback((VoidCallback *)mapao_linha); SYS_setVIntCallback(vblank_); VDP_setHIntCounter(0);
#ifdef MAPAO_PARA
    { extern vu16 mapao_teste; while (mapao_teste) { t = mapao_teste - 1; if (t <= 24) passo_(t, 15); else { if (brilho != 15) clareia(15, 0); quadro_(0, t < 31 ? 2 : 3, t < 31 ? (alturas(D_(P_MEIO), M->rola[M->vaga], 0, &i), M->rola[M->vaga]) : NULL); } } }
#endif
    // afasta: 32 passos, um por quadro; a luz sobe um ponto a cada dois quadros
    passo_(0, 0); t0 = vtimer;
    while ((t = vtimer - t0) < 38)
    {
        const u8 l = t >> 1 > 15 ? 15 : t >> 1;
        if (t <= 24) passo_(t, l);
        else { if (brilho != l) clareia(l, 0); if (t < 29) { if (M->na_tela != 2) alturas(D_(P_MEIO), M->rola[M->vaga ^ 1], 0, &i); quadro_(0, 2, M->rola[M->vaga ^ 1]); } else quadro_(0, 3, NULL); }
    }
    clareia(15, 0);
    for (t0 = vtimer; ; )                      // parado: o nome da epoca e os pontos, ate o botao de voltar
    {
        u8 n = 0; t = vtimer - t0;
        n = marcas(n, t, epoch);
        for (i = 0; i < 3 && (i << 5) < s.x; i++) { VDP_setSpriteFull(n, nome_x + (i << 5), NOME_Y, SPRITE_SIZE(4, 2), TILE_ATTR_FULL(PAL3, 1, 0, 0, T_LETRA + (i << 3)), n + 1); n++; }
        quadro_(n, 3, NULL);
        if (acao_nova & 0x08) break;
    }
    for (t0 = vtimer; (t = vtimer - t0) < 40; )      // e volta: a luz comeca a descer no nono quadro
    {
        const u8 l = t < 8 ? 15 : t >= 38 ? 0 : 15 - ((t - 8) >> 1);
        if (t >= 7) passo_(t > 31 ? 0 : 31 - t, l);
        else if (t >= 3) { if (M->na_tela != 2) alturas(D_(P_MEIO), M->rola[M->vaga ^ 1], 0, &i); quadro_(0, 2, M->rola[M->vaga ^ 1]); } else quadro_(0, 3, NULL);
    }
    mapao_t = NULL; VDP_setHInterrupt(FALSE); VDP_setAutoInc(2);               // antes de escrever as cores: a rolagem por linha escreveria na memoria de cor (2 quadros de lixo)
    clareia(0, 0); quadro_(0, M->na_tela, NULL); quadro_(0, M->na_tela, NULL);
    mapao_t = NULL; VDP_setHInterrupt(FALSE); VDP_setAutoInc(2); cortes_volta();
    VDP_setHilightShadow(TRUE); VDP_setHorizontalScroll(BG_A, 0); VDP_setVerticalScroll(BG_A, 0);
}

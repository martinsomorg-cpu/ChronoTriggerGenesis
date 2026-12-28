// FF 92 a 95: a cena abre ou fecha com uma cortina de borda rasgada (C3:01E4, WinFx_StepWipe). No SNES e a janela 2, com um limite por linha de TV; aqui e o plano de janela do
// Mega Drive, preto e na frente de tudo, com a largura trocada a cada 4 linhas (o console so aceita de 16 em 16 pontos). 92 abre da esquerda, 93 da direita, 94 fecha da esquerda, 95 da direita.
#include "jogo.h"
extern u32 menu_texto[];                    // fala.c: livre com a caixa fechada; a fala tira a cortina
#define LINHAS 53                           // 212 linhas de 4 em 4
#define QUADROS 32
#define T_PRETO (TILE_TEXTO + 255)
typedef struct { u8 v[LINHAS], tab[2][LINHAS + 1]; u8 modo, quadro, qual; u16 mapa[128]; u32 peca[8]; u16 caixa[22 * 32]; } Cortina;
#define K ((Cortina *)(menu_texto + 1500))  // depois dos creditos (creditos.c)
u8 cortina_on;                              // 0 = nao ha, 1 = andando, 2 = acabou, 3 = apagando
const u8 *cortina_tab;                      // o que a interrupcao de linha le (tela.c)

static void mapa_preto(void)
{
    u16 i;
    for (i = 0; i < 8; i++) K->peca[i] = 0xFFFFFFFF;        // a cor 15 da paleta 3 e preta: num plano ela e uma cor comum (so nos sprites e que vira sombra)
    for (i = 0; i < 128; i++) K->mapa[i] = TILE_ATTR_FULL(PAL3, 1, 0, 0, T_PRETO);
    DMA_queueDma(DMA_VRAM, K->peca, T_PRETO * 32, 16, 2);
    for (i = 0; i < 7; i++) DMA_queueDma(DMA_VRAM, K->mapa, VDP_getWindowAddress() + i * 256, 128, 2);
}
static void tabela(void)                    // o valor do registrador 11: 0 a 16 = preto a esquerda ate ali; 80 + n = preto dali para a direita
{
    u8 *t = K->tab[K->qual ^= 1]; u16 i; const u8 dir = (K->modo == 0 || K->modo == 3) ? 0x80 : 0;
    for (i = 0; i < LINHAS; i++) t[i] = dir | ((K->v[i] + 8) >> 4);
    t[LINHAS] = 0; cortina_tab = t;
}
// A cena so dentro de um retangulo (facho.c, 87): o preto de cima, de baixo e do lado maior e o plano de janela; o resto da borda sao sprites pretos.
typedef struct { u16 mapa[128]; u32 peca[8]; u8 tab[2][LINHAS + 1]; u8 qual, de; } Janela;
#define J ((Janela *)menu_texto)            // a parte que os creditos nao usam
void cortina_desde(u16 n) { J->de = n; }    // os sprites antes deste (as letras dos creditos) ficam na frente do preto
bool cortina_janela(u8 x0, u8 y0, u8 x1, u8 y1)       // TRUE: o plano cobre a direita; os sprites completam a esquerda
{
    u8 *t; u16 i; const bool dir = 255 - x1 > x0; const u8 v = dir ? 0x80 | ((x1 + 16) >> 4) : x0 >> 4;
    if (cortina_on != 4)
    {
        for (i = 0; i < 8; i++) J->peca[i] = 0xFFFFFFFF;
        for (i = 0; i < 128; i++) J->mapa[i] = TILE_ATTR_FULL(PAL3, 1, 0, 0, T_PRETO);
        DMA_queueDma(DMA_VRAM, J->peca, T_PRETO * 32, 16, 2);
        for (i = 0; i < 7; i++) DMA_queueDma(DMA_VRAM, J->mapa, VDP_getWindowAddress() + i * 256, 128, 2);
        cortina_on = 4; J->qual = 0;
    }
    t = J->tab[J->qual ^= 1];
    for (i = 0; i < LINHAS; i++) t[i] = i * 4 + 3 < y0 || i * 4 > y1 || x1 <= x0 ? 16 : v;
    t[LINHAS] = 0; if (!cortina_tab) cortina_tab = t; return dir;
}
void cortina_fim(void) { if (!cortina_on) return; cortina_on = 0; cortina_tab = NULL; desenha_caixas(); }
#include "cortina_cenas.h"
bool cortina_vem(void) { u16 i; for (i = 0; i < sizeof(COM_CORTINA) / 2; i++) if (COM_CORTINA[i] == cena_atual) return TRUE; return FALSE; }        // a cena abre com ela
static void solta(void)                     // a janela sai e a caixa de fala volta para o lugar dela, no apagamento seguinte
{
    u16 i; cortina_on = 0; cortina_tab = NULL; for (i = 0; i < 22 * 32; i++) K->caixa[i] = mapa_caixa[i] + TILE_CAIXA;
    DMA_queueDma(DMA_VRAM, K->caixa, VDP_getWindowAddress() + 64, 320, 2); DMA_queueDma(DMA_VRAM, K->caixa + 11 * 32, VDP_getWindowAddress() + 16 * 64, 352, 2);
}
bool cortina(u8 modo)                       // chamada a cada quadro pelo comando; TRUE quando acabou
{
    if (cortina_on == 2) { if (modo < 2) { solta(); return TRUE; } clareia(0, 0); cortina_on = 3; return FALSE; }       // fecha: primeiro as cores apagam, no quadro seguinte a janela sai
    if (cortina_on == 3) { cortina_fim(); return TRUE; }
    if (!cortina_on)
    {
        creditos_fim(); K->modo = modo; K->quadro = 0; K->qual = 0; memset(K->v, modo & 1 ? 255 : 0, LINHAS);
        mapa_preto(); cortina_on = 1;
    }
    return FALSE;
}
void cortina_quadro(void)                   // uma vez por passo do jogo
{
    u16 i = 0;
    if (cortina_on != 1) return;
    if (++K->quadro >= QUADROS - (K->modo >> 1)) { cortina_on = 2; return; }
    while (i < LINHAS)                      // trechos de 3 a 34 linhas, cada um andando de 8 a 11 pontos (9 a 12 quando desce)
    {
        const u16 a = random(); u8 n = ((a & 31) + 3 + 2) >> 2; const u8 p = (a >> 8 & 3) + 8 + (K->modo & 1);
        for (; n && i < LINHAS; n--, i++) { const u8 v = K->v[i]; K->v[i] = K->modo & 1 ? (v > p ? v - p : 0) : (v < 255 - p ? v + p : 255); }
    }
    if (K->quadro > 1) tabela();             // o preto e o mapa dela chegam no fim do primeiro quadro
    if (K->modo < 2 && K->quadro == 2) clareia(15, 0);        // o gancho do SNES poe o brilho no maximo com a tela coberta
}
void cortina_sprites(u16 n)                 // quem encosta na parte preta passa para tras dela
{
    u16 i;
    if (!cortina_tab) return;
    if (cortina_on == 4) cortina_tab = J->tab[J->qual];      // so agora, junto com os sprites deste quadro
    for (i = cortina_on == 4 ? J->de : 0; i < n; i++)
    {
        VDPSprite *s = &vdpSpriteCache[i]; const s16 x = (s->x & 511) - 128, y = (s->y & 1023) - 128; const u16 l = (s->sizeH + 1) * 8, a = (s->sizeV + 1) * 8;
        s16 j = (y < 0 ? 0 : y) >> 2; const s16 fim = (y + a - 1) >> 2; const u8 *t = cortina_tab;
        for (; j <= fim && j < LINHAS; j++) { const s16 e = (t[j] & 0x1F) << 4; if (t[j] & 0x80 ? x + (s16)l > e : x < e) { s->attribut &= 0x7FFF; break; } }
    }
}

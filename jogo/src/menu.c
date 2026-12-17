// As duas telas de escolha do comeco: Battle Mode (Active/Wait) e nome do Hero1. Arte em telas_dados.c (ferramentas/telas.py);
// tempos, sons e regras dos botoes medidos no original.
#pragma GCC optimize("Os")                  // a parte fixa do cartucho esta no limite; estas telas nao correm contra o tempo
#include "jogo.h"
#include "telas_dados.h"

#define T_FUNDO   1
#define T_SOLTOS  (T_FUNDO + sizeof(telas_tiles) / 32)
#define T_MAO     T_SOLTOS
#define T_SETA    (T_SOLTOS + 4)
#define T_GRADE   (T_SOLTOS + 12)                   // 8 linhas de 20 tiles; cada letra usa o primeiro tile do seu par
#define T_TEXTO   (T_SOLTOS + sizeof(telas_soltos) / 32)
#define T_ROSTO   T_TEXTO                           // no lugar do aviso, que so o Hero1 tem
#define COLUNAS   24                                // largura do texto, em tiles
#define VAZIA     0xFF

u8 modo_espera;                                     // 0 = Active, 1 = Wait
u8 nome_heroi[7][6];                                // letras no codigo das falas, terminadas por 0xFF
static u32 (*texto)[8];                             // o que ja apareceu do texto (2 linhas x 24 colunas x 2 tiles)
static u16 n_spr;
static u8 segurando;

static void espera_ate(u32 quando) { while ((s32)(vtimer - quando) < 0) { som_quadro(); fecha_quadro(); } }

static void poe(s16 x, s16 y, u8 tam, u16 tile)
{
    VDP_setSpriteFull(n_spr, x, y, tam, TILE_ATTR_FULL(PAL0, 1, 0, 0, tile), n_spr + 1);
    n_spr++;
}

static void passa(void)                             // fim de um quadro: sprites, som, video e controle
{
    if (!n_spr) poe(-64, -64, 0, 0);
    VDP_setSpriteLink(n_spr - 1, 0);
    VDP_updateSprites(n_spr, DMA_QUEUE);
    som_quadro();
    fecha_quadro();
    n_spr = 0;
}

static void poe_texto(s16 y)
{
    u16 l, c;
    for (l = 0; l < 2; l++)
        for (c = 0; c < COLUNAS; c += 4) poe(40 + c * 8, y + l * 16, SPRITE_SIZE(4, 2), T_TEXTO + (l * COLUNAS + c) * 2);
}

static void mostra_fundo(const u16 *mapa, u8 modo) { VDP_setTileMapDataRectEx(BG_B, mapa, 0, 0, 0, 32, 28, 32, modo); }

static void carrega(const u16 *mapa, const u16 *pal)    // com a tela preta
{
    memcpy(paleta, pal, 128);
    clareia(0, 0);
    VDP_loadTileData(telas_tiles, T_FUNDO, sizeof(telas_tiles) / 32, DMA);
    VDP_loadTileData(telas_soltos, T_SOLTOS, sizeof(telas_soltos) / 32, DMA);
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE);
    mostra_fundo(mapa, DMA);
}

static u16 setas_do_controle(void)                  // direcional com repeticao: 32 quadros, depois a cada 5
{
    const u16 d = botoes & (BUTTON_UP | BUTTON_DOWN | BUTTON_LEFT | BUTTON_RIGHT);
    if (botoes_novos & d) { segurando = 32; return botoes_novos & d; }
    if (!d) { segurando = 0; return 0; }
    if (segurando && !--segurando) { segurando = 5; return d; }
    return 0;
}

// ------------------------------------------------------------------ Battle Mode
static const u8 *passo;
static u8 linha, coluna;

static void comeca_texto(void)
{
    memset(texto, 0, COLUNAS * 4 * 32);
    DMA_queueDma(DMA_VRAM, texto, T_TEXTO * 32, COLUNAS * 4 * 16, 2);
    passo = modo_espera ? telas_passos1 : telas_passos0;
    linha = coluna = 0;
}

static void escreve_texto(void)                     // duas letras por quadro
{
    const u32 (*de)[8] = (const u32 (*)[8])telas_textos + (modo_espera * 2 + linha) * COLUNAS * 2;
    u32 (*para)[8] = texto + linha * COLUNAS * 2;
    u16 ate = coluna, t, y, n;
    if (*passo == 0xFF) return;
    if (*passo == 0xFC) { passo++; linha = 1; coluna = 0; escreve_texto(); return; }
    for (n = 2; n-- && *passo < 0xFC;) ate += *passo++;
    for (t = coluna >> 3; t <= ate >> 3 && t < COLUNAS; t++)
    {
        const s16 so = ate - t * 8;                 // pontos desta coluna que ja aparecem
        const u32 m = so >= 8 ? 0xFFFFFFFF : so <= 0 ? 0 : ~(0xFFFFFFFF >> (so * 4));
        for (y = 0; y < 16; y++) para[t * 2 + (y >> 3)][y & 7] = de[t * 2 + (y >> 3)][y & 7] & m;
    }
    t = coluna >> 3;
    n = min(ate >> 3, COLUNAS - 1) - t + 1;
    DMA_queueDma(DMA_VRAM, para[t * 2], (T_TEXTO + linha * COLUNAS * 2 + t * 2) * 32, n * 32, 2);
    coluna = ate;
}

static void quadro_bm(void)
{
    poe(88, 83 + modo_espera * 16, SPRITE_SIZE(2, 2), T_MAO);
    poe_texto(138);
    passa();
}

static void battle_mode(u32 acende)
{
    s16 i;
    modo_espera = 0;
    carrega(telas_bm, telas_pal_bm);
    comeca_texto();
    espera_ate(acende);
    for (i = 2; ; i += 2)
    {
        if (i <= 16) clareia(min(i, 15), 0);
        escreve_texto();
        quadro_bm();
        if (i < 16) continue;
        if (botoes_novos & BUTTON_A) break;
        if (setas_do_controle() & (BUTTON_UP | BUTTON_DOWN))
        {
            modo_espera ^= 1;
            efeito(0);
            comeca_texto();
            quadro_bm();
        }
    }
    for (i = 13; i > 0; i -= 2) { clareia(i, 0); escreve_texto(); quadro_bm(); }
    clareia(0, 0); passa();
}

// ------------------------------------------------------------------ nome
static u16 tile_da_letra(u8 c)
{
    u16 i;
    for (i = 0; i < 80; i++) if (telas_grade[i] == c) return T_GRADE + i * 2;
    return 0;
}

static u8 nome[5], onde, col, lin, aviso;

static void quadro_nome(void)
{
    u16 l, c, t;
    poe(36 + col * 16, 83 + lin * 16, SPRITE_SIZE(2, 2), T_MAO);
    poe(156 + onde * 8, 22, SPRITE_SIZE(2, 2), T_SETA);
    poe(156 + onde * 8, 46, SPRITE_SIZE(2, 2), T_SETA + 4);
    for (c = 0; c < 5; c++) if (nome[c] != VAZIA && (t = tile_da_letra(nome[c]))) poe(160 + c * 8, 40, SPRITE_SIZE(1, 1), t);
    if (aviso) poe_texto(107);
    for (l = 0; l < 8; l++)
        if (!aviso || l == 0 || l > 3)              // o aviso cobre as linhas 1 a 3
            for (c = 0; c < 5; c++) poe(52 + c * 32, 84 + l * 16, SPRITE_SIZE(4, 1), T_GRADE + l * 20 + c * 4);
    passa();
}

static void tela_do_nome(u8 heroi, u32 acende)
{
    s16 i;
    u16 d;
    aviso = !heroi;                                 // so a primeira tela explica os botoes
    carrega(aviso ? telas_aviso : telas_nome, telas_pal_nome);
    if (aviso) VDP_loadTileData((const u32 *)((const u32 (*)[8])telas_textos + COLUNAS * 8), T_TEXTO, COLUNAS * 4, DMA);
    else
    {
        VDP_loadTileData(telas_rostos[heroi].tiles, T_ROSTO, 36, DMA);
        memcpy(&paleta[32], telas_rostos[heroi].pal, 32); clareia(0, 0);
        for (i = 0; i < 6; i++) VDP_fillTileMapRectInc(BG_B, TILE_ATTR_FULL(PAL2, 1, 0, 0, T_ROSTO + i * 6), 11, 2 + i, 6, 1);
    }
    for (i = 0; i < 5; i++) nome[i] = nomes[heroi][i];
    onde = col = lin = 0;
    quadros_jogo = 0;                               // a carga, com a tela preta, nao conta como atraso
    espera_ate(acende);
    for (i = 2; ; i += 2)
    {
        if (i <= 16) clareia(min(i, 15), 0);
        quadro_nome();
        if (i < 16) continue;
        d = setas_do_controle();
        if (aviso)                                  // qualquer botao fecha o aviso
        {
            if (!botoes_novos) continue;
            aviso = FALSE; efeito(0); mostra_fundo(telas_nome, DMA_QUEUE);
            continue;
        }
        if (botoes_novos & BUTTON_START) break;
        if (d)
        {
            if (d & BUTTON_RIGHT) col = col == 9 ? 0 : col + 1;
            else if (d & BUTTON_LEFT) col = col ? col - 1 : 9;
            if (d & BUTTON_DOWN) lin = (lin + 1) & 7;
            else if (d & BUTTON_UP) lin = (lin - 1) & 7;
            efeito(0);
        }
        if (botoes_novos & BUTTON_A)
        {
            const u16 k = lin * 10 + col;
            nome[onde] = k == 79 ? VAZIA : telas_grade[k];
            if (onde < 4) onde++;
            efeito(0);
        }
        else if (botoes_novos & BUTTON_B)
        {
            if (onde == 4 && nome[4] != VAZIA) { nome[4] = VAZIA; efeito(0); }
            else if (onde) { nome[--onde] = VAZIA; efeito(0); }
        }
    }
}

static void fecha_nome(u8 heroi)                    // some a tela e guarda o que foi escrito
{
    s16 i;
    for (i = 13; i > 0; i -= 2) { clareia(i, 0); quadro_nome(); }
    clareia(0, 0); passa();
    for (i = 0; i < 5; i++) nome_heroi[heroi][i] = nome[i] == VAZIA ? ESPACO : nome[i];       // como no original, os espacos contam
}

void menus(u32 acende)                              // devolve com a tela preta; acende = instante em que o Battle Mode aparece
{
    texto = MEM_alloc(COLUNAS * 4 * 32);
    segurando = 0;
    battle_mode(acende);
    tela_do_nome(0, vtimer + 10);
    fecha_nome(0);
    MEM_free(texto);
}

void nomes_inicia(void)
{
    u16 i, k;
    for (i = 0; i < 7; i++) for (k = 0; k < 6; k++) nome_heroi[i][k] = k < 5 ? nomes[i][k] : 0xFF;
}

void nomeia(u8 heroi, u32 acende)                   // no meio da historia; entra e sai com a tela preta
{
    segurando = 0; n_spr = 0;
    tela_do_nome(heroi, acende);
    fecha_nome(heroi);
}

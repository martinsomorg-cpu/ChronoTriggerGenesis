// Mapa-mundi: anda de 8 em 8 pontos, com nuvens, gaivotas, barcos, nomes dos lugares e musica por regiao. As regras foram lidas no programa do original (banco C2)
// e as tabelas saem de ferramentas/mundo.py. Tem laco proprio: so volta quando o jogador entra num lugar.
#include "jogo.h"

#define COLUNAS 192                         // do mapa, em pedacos de 8
#define LINHAS  128
#define LARG    (COLUNAS * 8)
#define ALT     (LINHAS * 8)
#define T_TERRA 16                          // na memoria de video
static const MundoDef *M;                   // o mapa aberto (0 = 1000 d.C., 1 = 600 d.C.; ferramentas/mundo.py)
static u16 T_PECA, T_NUVEM, T_NOME;         // na memoria de video, depois do terreno
#define NOME_L  20                          // largura maxima de um nome, em tiles
#define NOME_Y  66
#define BRANCO  1                           // na paleta 3
#define PRETO   2
enum {AN_PARADO, AN_ANDA = 4, AN_ESPERA = 12, AN_GAIVOTA, AN_BARCO, AN_LUZ, AN_LETREIRO, AN_LETREIRO_ANO};      // ordem de ANIMA, em ferramentas/mundo.py

typedef struct {const AnimaMapa *a; u8 passo, tempo, pe;} Anima;
typedef struct {s32 x, y, vx, vy; Anima an; u8 viva;} Gaivota;

s16 mundo_x, mundo_y;                       // pes do jogador, em pontos; globais para o robo de teste
static s16 ver_x, ver_y;                    // canto da tela no mapa
static s16 nuvem_x, nuvem_y;
static u16 parado, quieto, relogio, nasce, musica_espera;
static u8 ctl_espera, rumo_, falta, nome, nome_largo, fase, sorte, n_nasce, musica_agora, aviso, nome_espera;
static Anima eu, barco, luz;
static Gaivota gaivota[5];
static u16 *copia;                          // linhas e colunas do mapa a caminho da memoria de video
static u32 *letreiro;
static const struct {u16 x, y;} barcos[2] = {{0x1F0, 0x150}, {0x190, 0x3C0}};

static u8 sorteia(void) { return sorteio[sorte++]; }

static void comeca(Anima *a, u8 n)
{
    a->a = &M->animas[n]; a->passo = 0; a->tempo = a->a->passos[0].dura;
    if (a->a->passos[0].pe < 2) a->pe = a->a->passos[0].pe;
}

static void passa(Anima *a)
{
    if (!a->tempo || --a->tempo) return;
    if (++a->passo >= a->a->n) a->passo = a->a->volta;
    a->tempo = a->a->passos[a->passo].dura;
    if (a->a->passos[a->passo].pe < 2) a->pe = a->a->passos[a->passo].pe;
}

static inline u8 chao(u16 x, u16 y)         // pedaco de 8, dando a volta
{
    if (x >= COLUNAS) x = (s16)x < 0 ? x + COLUNAS : x - COLUNAS;
    return M->chao[(u16)(y & (LINHAS - 1)) * COLUNAS + x];
}

static inline s16 volta_x(s16 x) { return x < 0 ? x + LARG : x >= LARG ? x - LARG : x; }

// ------------------------------------------------------------------ cenario
static void coluna(s16 c, u8 ja)            // c: coluna do mapa; manda as 32 linhas que o plano guarda em volta da tela
{
    u16 i, p, l = ((ver_y + 1) >> 3) - 1;
    const u16 *m;
    u16 *d = copia;
    if (c < 0) c += COLUNAS; else if (c >= COLUNAS) c -= COLUNAS;
    for (p = 0; p < 2; p++, d += 32)
    {
        for (i = 0; i < 32; i++, l++)
        {
            m = &M->mapa[(p ? (u32)COLUNAS * LINHAS : 0) + (u16)(l & (LINHAS - 1)) * COLUNAS + c];
            d[l & 31] = *m;
        }
        l -= 32;
        const u16 onde = (p ? VDP_BG_B : VDP_BG_A) + ((c & 63) << 1);
        if (ja) { DMA_doDma(DMA_VRAM, d, onde, 32, 128); }
        else DMA_queueDma(DMA_VRAM, d, onde, 32, 128);
    }
}

static void linha(s16 l)
{
    u16 i, p;
    u16 *d = copia + 64;
    s16 c0 = (ver_x >> 3) - 8;
    if (c0 < 0) c0 += COLUNAS;
    l &= LINHAS - 1;
    for (p = 0; p < 2; p++, d += 64)
    {
        const u16 *m = &M->mapa[(p ? (u32)COLUNAS * LINHAS : 0) + (u16)l * COLUNAS];
        s16 c = c0;
        for (i = 0; i < 64; i++) { d[c & 63] = m[c]; if (++c == COLUNAS) c = 0; }
        DMA_queueDma(DMA_VRAM, d, (p ? VDP_BG_B : VDP_BG_A) + ((l & 31) << 7), 64, 2);
    }
}

static void rola(void)
{
    VDP_setHorizontalScroll(BG_A, -ver_x); VDP_setHorizontalScroll(BG_B, -ver_x);
    VDP_setVerticalScroll(BG_A, ver_y + 1); VDP_setVerticalScroll(BG_B, ver_y + 1);       // o SNES nao mostra a primeira linha
}

// ------------------------------------------------------------------ nomes
static Solta solta;

static void escreve_nome(const u8 *t)       // some na hora; o novo aparece 12 quadros depois, como no original, e nesse tempo as letras sao desenhadas aos poucos
{
    nome_largo = 0; nome_espera = t ? 12 : 0;
    solta.t = t; solta.volta = NULL; solta.x = 0;
}

static void cuida_nome(void)
{
    if (!nome_espera) return;
    if (--nome_espera == 11) memset(letreiro, 0, NOME_L * 2 * 32);
    else if (nome_espera > 1) escreve_solta(&solta, letreiro, NOME_L, BRANCO, PRETO, 2);
    else if (nome_espera) DMA_queueDma(DMA_VRAM, letreiro, T_NOME * 32, NOME_L * 2 * 16, 2);
    else nome_largo = solta.x;
}

static const Entrada *lugar(void)           // a entrada debaixo do jogador
{
    const Entrada *e = M->entradas;
    u8 i, x = mundo_x >> 4, y = mundo_y >> 4;
    const s16 cx = mundo_x >> 3, cy = (mundo_y >> 3) - 1;
    if (!(chao(cx - 1, cy) & chao(cx, cy) & 2)) return NULL;
    for (i = 0; i < M->n_entradas; i++, e++) if (e->x == x && e->y == y) return e;
    return NULL;
}

// ------------------------------------------------------------------ personagens
static u16 desenha(u16 n, const Anima *a, s16 x, s16 y)          // x, y: pes na tela
{
    const QuadroMapa *q = &M->quadros[a->a->passos[a->passo].quadro];
    u8 i;
    if (x < -32 || x > 288 || y < -32 || y > 272) return n;
    for (i = 0; i < q->n; i++, n++)
        VDP_setSpriteFull(n, x + q->p[i].x, y + q->p[i].y, SPRITE_SIZE(2, 2),
                          TILE_ATTR_FULL(PAL3, 1, q->p[i].vira >> 1 & 1, q->p[i].vira & 1, T_PECA + q->p[i].peca * 4), n + 1);
    return n;
}

static u16 desenha_nuvens(u16 n)
{
    const Nuvem *v = M->nuvem;
    u16 i, c;
    for (i = 0; i < M->n_nuvens && n < 78; i++, v++)      // parte 12: o Mega Drive tem 80 sprites (passar disso escreve fora da tabela)
    {
        s16 x = (v->x - nuvem_x) & 511, y = (v->y - nuvem_y - 1) & 255;
        u16 t = T_NUVEM + v->tile;
        if (x > 448) x -= 512;
        if (y > 224) y -= 256;
        if (x >= 256 || y >= 224) continue;
        for (c = 0; c < v->larg; c += 4, x += 32)
        {
            const u16 l = min(4, v->larg - c);
            if (x > -32 && x < 256 && n < 79) { VDP_setSpriteFull(n, x, y, SPRITE_SIZE(l, v->alt), TILE_ATTR_FULL(PAL3, 1, 0, 0, t), n + 1); n++; }
            t += l * v->alt;
        }
    }
    return n;
}

static u16 desenha_cobertura(u16 n)         // o que passa na frente do jogador: o bit de prioridade ja serve para a sombra, entao essas celulas viram sprites
{
    const s16 x0 = (mundo_x - 8) >> 3, x1 = (mundo_x + 7) >> 3, y0 = (mundo_y - 17) >> 3, y1 = (mundo_y - 1) >> 3;
    s16 x, y;
    for (y = y0; y <= y1; y++)
        for (x = x0; x <= x1; x++)
        {
            const u8 c = chao(x, y) >> 2 & 3;
            u16 p;
            if (!c) continue;
            const u32 k = (u16)(y & (LINHAS - 1)) * COLUNAS + (x < 0 ? x + COLUNAS : x >= COLUNAS ? x - COLUNAS : x);
            for (p = 0; p < 2; p++)
                if (c >> p & 1)
                {
                    const u16 w = M->mapa[k + (p ? (u32)COLUNAS * LINHAS : 0)];
                    if (w & 0x7FF) { VDP_setSpriteFull(n, x * 8 - mundo_x + 128, y * 8 - mundo_y + 111, SPRITE_SIZE(1, 1), w, n + 1); n++; }
                }
        }
    return n;
}

static u16 desenha_tudo(void)
{
    u16 n = 0, i, x;
    if (nome_largo)
        for (i = 0, x = 128 - (nome_largo >> 1); i < (u16)(nome_largo + 8) >> 3; i += 4, x += 32, n++)
            VDP_setSpriteFull(n, x, NOME_Y, SPRITE_SIZE(4, 2), TILE_ATTR_FULL(PAL3, 1, 0, 0, T_NOME + i * 2), n + 1);
    if (parado >= 120)
    {
        Anima a; comeca(&a, mem[0] >= 0x12 ? AN_LETREIRO_ANO : AN_LETREIRO);     // [SUPOSICAO: o ano fica sabido na historia 12; visto 0C e 12]
        n = desenha(n, &a, 8, 192);
    }
    if (M->extras) n = desenha_nuvens(n);
    if (M->extras)
    {
    for (i = 0; i < 5; i++)
        if (gaivota[i].viva) n = desenha(n, &gaivota[i].an, volta_x((s16)(gaivota[i].x >> 16) - ver_x + 64) - 64, (s16)(((s16)(gaivota[i].y >> 16) - ver_y + 64) & (ALT - 1)) - 64);
    for (i = 0; i < 2; i++) n = desenha(n, &barco, volta_x(barcos[i].x - ver_x + 64) - 64, (s16)((barcos[i].y - ver_y + 64) & (ALT - 1)) - 64);
    n = desenha(n, &luz, volta_x(952 - ver_x + 64) - 64, (s16)((368 - ver_y + 64) & (ALT - 1)) - 64);
    }
    n = desenha_cobertura(n);
    n = desenha(n, &eu, 128, 112);
    return M->extras ? n : desenha_nuvens(n);   // parte 12: em 600 as nuvens sao sombra (cor 15): por ultimo, para nao apagar quem esta na frente
}

static void move_gaivotas(void)             // cinco de cada vez, uma a cada 12 quadros; as proximas, 960 quadros depois
{
    u8 i;
    Gaivota *g = gaivota;
    for (i = 0; i < 5; i++, g++)
    {
        u16 x, y;
        if (!g->viva) continue;
        passa(&g->an);
        g->x += g->vx; g->y += g->vy;
        x = volta_x((s16)(g->x >> 16) - ver_x + 16); y = ((s16)(g->y >> 16) - ver_y + 16) & (ALT - 1);
        if (x >= 0x120 || y >= 0x110) g->viva = FALSE;
    }
    if (nasce) { nasce--; return; }
    g = &gaivota[n_nasce];
    g->x = (s32)((ver_x & ~7) + 64 + (sorteia() & 127)) << 16; g->y = (s32)((ver_y & ~7) + 256) << 16;
    i = sorteia() & 15;
    g->vx = M->voo[i][0]; g->vy = M->voo[i][1];
    comeca(&g->an, AN_GAIVOTA); g->viva = TRUE;
    nasce = 11;
    if (++n_nasce == 5) { n_nasce = 0; nasce += 960; }
}

// ------------------------------------------------------------------ musica
static u8 musica_daqui(void)                // a regiao de Vila1 tem uma, o resto do mapa outra
{
    if (M->musica) return M->musica;        // 600 d.C.: uma so (2) no mapa inteiro
    const u8 z = M->chao[(u16)((((mundo_y >> 4) - 1) << 1) & (LINHAS - 1)) * COLUNAS + ((mundo_x >> 4) << 1)] >> 4 & 3;
    return z == 1 ? 30 : 1;
}

static void cuida_musica(void)
{
    if (musica_espera) { musica_espera--; return; }      // a regiao so volta a ser olhada quando a conta acaba
    if (musica_daqui() == musica_agora) return;
    musica_agora = musica_daqui();          // como no original: e a da regiao em que entrou, mesmo que ja tenha saido dela quando comecar
    troca_musica(musica_agora);
    musica_espera = 70;                     // medido: a musica nova entra 60 quadros depois do comando de abaixar
}

// ------------------------------------------------------------------ jogador
static void anda(void)
{
    static const s8 px[4] = {0, 0, -1, 1}, py[4] = {-1, 1, 0, 0};
    static const u16 bot[4] = {BUTTON_UP, BUTTON_DOWN, BUTTON_LEFT, BUTTON_RIGHT};
    u8 d;
    if (!falta && !ctl_espera)              // o controle so vale 4 quadros depois de clarear (SNES, castelo -> mapa: anda a partir do quadro 964) [CERTO]
    {
        for (d = 0; d < 4; d++) if (botoes & bot[d]) break;
        if (d < 4)
        {
            const s16 cx = (mundo_x >> 3) + px[d], cy = (mundo_y >> 3) + py[d] - 1;
            if (!((chao(cx - 1, cy) | chao(cx, cy)) & 1))
            {
                if (rumo_ != d || eu.a < &M->animas[AN_ANDA] || eu.a >= &M->animas[AN_ESPERA]) comeca(&eu, AN_ANDA + d * 2 + (eu.pe & 1));
                rumo_ = d; falta = 8; parado = quieto = 0;
            }
            else d = 4;
        }
        if (d == 4 && eu.a >= &M->animas[AN_ANDA] && eu.a < &M->animas[AN_ESPERA]) comeca(&eu, AN_PARADO + rumo_);
    }
    if (!falta)
    {
        if (quieto < 1000 && ++quieto == 240) comeca(&eu, AN_ESPERA);
        return;
    }
    falta--;
    mundo_x = volta_x(mundo_x + px[rumo_]); mundo_y = (mundo_y + py[rumo_]) & (ALT - 1);
    ver_x = volta_x(ver_x + px[rumo_]); ver_y = (ver_y + py[rumo_]) & (ALT - 1);
    nuvem_x += px[rumo_]; nuvem_y += py[rumo_];
    if (px[rumo_] > 0 && (ver_x & 7) == 1) coluna((ver_x >> 3) + 32, FALSE);
    if (px[rumo_] < 0 && (ver_x & 7) == 7) coluna(ver_x >> 3, FALSE);
    if (py[rumo_] > 0 && ((ver_y + 1) & 7) == 1) linha(((ver_y + 1) >> 3) + 28);
    if (py[rumo_] < 0 && ((ver_y + 1) & 7) == 7) linha((ver_y + 1) >> 3);
}

static void um_quadro(void)                 // tudo menos o jogador
{
    relogio++;
    if (!(relogio & 3)) nuvem_x--;
    if (!(relogio & 7)) nuvem_y++;
    if (++fase >= 40) fase = 0;
    if (fase % 10 == 0) { memcpy(paleta, &M->pal[fase / 10 * 64], 128); aplica_brilho(); }      // o brilho da agua
    passa(&eu); passa(&barco); passa(&luz);
    if (M->extras) move_gaivotas();
    rola();
    atualiza_brilho();
    som_quadro();
    fecha_sprites(desenha_tudo());
}

static void volta_menu(void)                // parte 9: depois do menu (X), o mapa de volta como estava (tiles, planos, cores e rolagem)
{
    u16 i;
    abre_cena(M->bancos);
    DMA_flushQueue();
    VDP_loadTileData(M->tiles, T_TERRA, M->n_tiles, DMA);
    VDP_loadTileData(M->pecas, T_PECA, M->n_pecas * 4, DMA);
    VDP_loadTileData(M->nuvens, T_NUVEM, M->n_tiles_nuvem, DMA);
    for (i = 0; i < 64; i++) coluna((ver_x >> 3) + i - 8, TRUE);
    VDP_setAutoInc(2);
    memcpy(paleta, &M->pal[fase / 10 * 64], 128); aplica_brilho();
    rola();
    nome = 0; escreve_nome(NULL);
}

const Entrada *mundo(u8 qual, u8 x, u8 y, u8 dir)
{
    const Entrada *e = NULL;
    u16 i;
    const u32 t = vtimer;
    M = &mundos[qual < N_MUNDOS ? qual : 0];
    T_PECA = T_TERRA + M->n_tiles; T_NUVEM = T_PECA + M->n_pecas * 4; T_NOME = T_NUVEM + M->n_tiles_nuvem;
    abre_cena(M->bancos);
    copia = MEM_alloc(192 * 2); letreiro = MEM_alloc(NOME_L * 2 * 32);
    mundo_x = x * 8; mundo_y = y * 8; rumo_ = dir;
    ver_x = volta_x(mundo_x - 128); ver_y = (mundo_y - 112) & (ALT - 1);
    nuvem_x = nuvem_y = parado = quieto = nome_espera = relogio = nasce = musica_espera = falta = nome = nome_largo = fase = n_nasce = aviso = sorte = 0;
    memset(gaivota, 0, sizeof(gaivota));
    eu.pe = 0; comeca(&eu, AN_PARADO + dir); comeca(&barco, AN_BARCO); comeca(&luz, AN_LUZ);
    quadros_jogo = 0;
    clareia(0, 0);
    VDP_setEnable(FALSE);
    DMA_flushQueue();
    VDP_loadTileData(M->tiles, T_TERRA, M->n_tiles, DMA);
    VDP_loadTileData(M->pecas, T_PECA, M->n_pecas * 4, DMA);
    VDP_loadTileData(M->nuvens, T_NUVEM, M->n_tiles_nuvem, DMA);
    for (i = 0; i < 64; i++) coluna((ver_x >> 3) + i - 8, TRUE);
    VDP_setAutoInc(2);
    memcpy(paleta, M->pal, 128); aplica_brilho();
    rola();
    VDP_setEnable(TRUE);
    musica_agora = musica_daqui();
    // o SNES so clareia depois de mandar a musica nova ao chip de som: a 2 (600 d.C.) leva 22 quadros a mais que a 1 (castelo -> mapa: preto 867-934) [CERTO];
    // com a mesma musica ja tocando nao ha envio [SUPOSICAO]
    const u16 espera = 43 + (musica_agora == 2 && musica_tocando() != 2 ? 21 : 0);
    toca_musica(musica_agora);
    while (vtimer - t < espera) { som_quadro(); fecha_sprites(0); }   // como no original: 46 quadros no preto, depois clareia de dois em dois
    clareia(15, 2);
    quadros_jogo = 0;
    while (TRUE)
    {
        if (parado < 120) parado++;         // conta tambem andando, desde o comeco do ultimo passo
        if (clareando()) ctl_espera = 4; else if (ctl_espera) ctl_espera--;
        anda();
        cuida_nome();
        if (aviso && !--aviso) { nome = 0; escreve_nome(NULL); }
        if (!falta) { e = lugar(); if (!aviso && nome != (e ? e->nome : 0)) { nome = e ? e->nome : 0; escreve_nome(nome ? M->nomes[nome] : NULL); } }
        if (!falta && !ctl_espera && !clareando() && botoes_novos & BUTTON_X) { menu_jogo_com(um_quadro, volta_menu); continue; }   // parte 9: o menu tambem no mapa [SUPOSICAO: com o jogador parado]
        if (!falta && e && !ctl_espera && botoes_novos & BUTTON_A)
        {
            if (existe_cena(e->cena)) break;
            escreve_nome(mundo_em_obra); aviso = 100;
        }
        cuida_musica();
        um_quadro();
    }
    um_quadro();
    clareia(0, 1);
    while (brilho) um_quadro();
    for (i = 0; i < 30; i++) um_quadro();   // medido: 41 quadros no preto, contando a carga do lugar
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0);
    fecha_sprites(0);
    MEM_free(copia); MEM_free(letreiro);
    return e;
}

// Imagem: cortes no meio da tela, cores, brilho, cenario e o relogio do jogo.
#include "jogo.h"

vu16 atrasos, pior_linha, carga_ultima;                   // medicao: se um quadro atrasar, o jogo so engasga e conta
vu32 quadros_jogo;
u16 paleta[64];                             // cores da cena
static u16 pal_tela[64];                    // as mesmas, com o brilho do momento
u8 brilho, estado;
u8 copia_cedo;                              // usado pela fita, que copia muita coisa por quadro
static u8 alvo, ritmo, conta_brilho, cores_novas;
u16 botoes, botoes_novos, botoes_desde;

// ------------------------------------------------------------------ cortes da tela
// Como no original: a imagem acaba na linha 211 e a caixa de dialogo aparece em qualquer linha, com paleta propria.
// Interrupcoes por quadro: linhas 2 e 5 (so preparam), comeco da caixa, fim da caixa, fim da imagem.
#define FIM_IMAGEM 211
const u16 *pal_corte = pal_caixa;
vu16 caixa_on, caixa_off;            // linhas pedidas pelo jogo (0 = sem caixa)
vu16 caixa2_on, caixa2_off;          // segunda faixa, mais abaixo (a batalha usa: quadro de cima e caixa de baixo ao mesmo tempo)
static u16 corte_on, corte_off, corte2_on, corte2_off;
static vu8 corte_fase, cortes_ligados;
static u16 fundo_reg;                       // endereco do mapa do fundo, como o registrador do video quer

static void cores_direto(const u16 *c)      // 16 cores na paleta 3, o mais rapido possivel
{
    vu32 *d = (vu32 *)0xC00000;
    const u32 *p = (const u32 *)c;
    *(vu32 *)0xC00004 = 0xC0600000;
    *d = *p++; *d = *p++; *d = *p++; *d = *p++; *d = *p++; *d = *p++; *d = *p++; *d = *p;
}
#define TELA(liga)   *(vu16 *)0xC00004 = (liga) ? 0x8174 : 0x8134
#define JANELA(liga) *(vu16 *)0xC00004 = (liga) ? 0x9280 : 0x9200
#define CONTA(n)     *(vu16 *)0xC00004 = 0x8A00 | (n)
#ifdef PERFIL                               // medicao de desenvolvimento: a cada 4 linhas de TV anota onde o programa esta (make com -DPERFIL)
__attribute__((used, externally_visible)) u16 *perfil;   // usa a memoria da fita, livre fora dela
vu16 perfil_on;
void *fita_memoria(void);                           // contagem por pedaco de 64 bytes do programa
void perfil_hint(void);
__asm__(".globl perfil_hint\nperfil_hint:\n movem.l %d0/%a0,-(%sp)\n move.l 10(%sp),%d0\n lsr.l #5,%d0\n cmp.l #4095,%d0\n bhi 1f\n add.l %d0,%d0\n move.l perfil,%a0\n addq.w #1,(%a0,%d0.l)\n1: movem.l (%sp)+,%d0/%a0\n rte");
#endif

// Troca as 16 cores da paleta 3 entre a linha atual e a outra, so nos intervalos entre linhas.
// Fora deles o Mega Drive de verdade (e o BlastEm) pinta pontinhos coloridos na tela a cada cor escrita.
#ifndef FIM_DA_LINHA
#define FIM_DA_LINHA 0x88      // contador horizontal em que comeca a troca (medido no BlastEm)
#endif
static void NO_INLINE troca_cores(const u16 *cores, u32 janela, u16 tela)     // janela: dois registradores (janela e mapa do fundo)
{
    asm volatile(
        "lea 0xC00004,%%a1\n lea 0xC00000,%%a0\n lea 0xC00009,%%a2\n"
        "move.w #0x8134,%%d0\n move.l #0xC0600000,%%d1\n movem.l (%0)+,%%d2-%%d5\n moveq #%c3,%%d6\n"
        "1: cmp.b (%%a2),%%d6\n bls.s 1b\n"
        "2: cmp.b (%%a2),%%d6\n bhi.s 2b\n"
        "move.w %%d0,(%%a1)\n move.l %%d1,(%%a1)\n"
        "move.l %%d2,(%%a0)\n move.l %%d3,(%%a0)\n move.l %%d4,(%%a0)\n move.l %%d5,(%%a0)\n"
        "move.l %1,(%%a1)\n move.l #0xC0700000,(%%a1)\n movem.l (%0),%%d2-%%d5\n"
        "3: cmp.b (%%a2),%%d6\n bls.s 3b\n"
        "4: cmp.b (%%a2),%%d6\n bhi.s 4b\n"
        "move.l %%d2,(%%a0)\n move.l %%d3,(%%a0)\n move.l %%d4,(%%a0)\n move.l %%d5,(%%a0)\n"
        "move.w %2,(%%a1)\n"
        : "+a"(cores) : "r"(janela), "r"(tela), "i"(FIM_DA_LINHA - 256) : "d0", "d1", "d2", "d3", "d4", "d5", "d6", "a0", "a1", "a2", "cc", "memory");
}

static void apaga_no_fim_da_linha(void)
{
    vu8 *h = (vu8 *)0xC00009;
    while (*h >= FIM_DA_LINHA);
    while (*h < FIM_DA_LINHA);
    TELA(FALSE);
}

// Arco-iris do sapo gigante: abaixo do quadro de batalha, as cores 1 a 3 da paleta 3 mudam a cada PASSO_ARCO linhas, no fim da linha.
static const u16 (*arco_novo)[3], (*arco)[3], *arco_agora;
static u16 arco_vermelho;
static u8 arco_fase, arco_falta, arco_vez;

void poe_arco(const u16 (*tabela)[3], u16 vermelho) { arco_novo = tabela; arco_vermelho = vermelho; }

// So cabem duas cores por linha sem deixar pontinho na borda (medido no BlastEm): as tres se revezam, duas a cada vez.
static void NO_INLINE troca_arco(void)
{
    static const u32 onde[4] = {0xC0620000, 0xC0640000, 0xC0660000, 0xC0620000};
    u32 a, b;
    u16 c, d;
    if (arco_vez == 0) { a = onde[0]; b = onde[1]; c = arco_agora[0]; d = arco_agora[1]; arco_vez = 1; }
    else if (arco_vez == 1) { a = onde[2]; b = onde[3]; c = arco_agora[2]; d = arco_agora[0]; arco_vez = 2; }
    else { a = onde[1]; b = onde[2]; c = arco_agora[1]; d = arco_agora[2]; arco_vez = 0; }
    asm volatile(
        "lea 0xC00004,%%a1\n lea 0xC00000,%%a0\n moveq #%c4,%%d6\n move.l %0,(%%a1)\n"
        "1: cmp.b 5(%%a1),%%d6\n bls.s 1b\n"
        "2: cmp.b 5(%%a1),%%d6\n bhi.s 2b\n"
        "nop\n nop\n move.w %1,(%%a0)\n move.l %2,(%%a1)\n move.w %3,(%%a0)\n"
        : : "d"(a), "d"(c), "d"(b), "d"(d), "i"(FIM_DA_LINHA - 256) : "d6", "a0", "a1", "cc", "memory");
}

static void passa_arco(void)
{
    arco_agora += PASSO_ARCO * 3; arco_fase += PASSO_ARCO;
    if (arco_fase >= 96) { arco_fase -= 96; arco_agora -= 96 * 3; }
}

HINTERRUPT_CALLBACK corte_linha(void)
{
    if (corte_fase == 4 && arco && arco_falta)      // primeiro o caso que se repete muito
    {
        if (!--arco_falta) CONTA(255);
        troca_arco();
        passa_arco();
        return;
    }
    switch (corte_fase++)
    {
        case 0:
            if (corte_on) CONTA(corte_on - 7);
            else { apaga_no_fim_da_linha(); CONTA(255); }
            break;
        case 1:
            CONTA(corte_off - corte_on - 1);
            break;
        case 2:
            troca_cores(pal_corte, 0x92808400 | VAZIO >> 13, 0x8174);
            if (corte2_on) { CONTA(corte2_on - corte_off - 1); corte_fase = 5; break; }    // segunda faixa: fases 5 a 8 (a 3 fica como era: o tempo dela acerta o arco)
            CONTA(arco ? PASSO_ARCO - 1 : corte_off < FIM_IMAGEM ? FIM_IMAGEM - corte_off : 255);
            break;
        case 3:
            if (arco) { pal_tela[49] = arco_agora[0]; pal_tela[50] = arco_agora[1]; pal_tela[51] = arco_agora[2]; }
            troca_cores(&pal_tela[48], 0x92008400 | fundo_reg, corte_off < FIM_IMAGEM ? 0x8174 : 0x8134);
            if (arco) passa_arco(); else CONTA(255);
            break;
        case 4:
            apaga_no_fim_da_linha();
            break;
        case 5:                             // fecha a primeira faixa e conta ate a segunda
            troca_cores(&pal_tela[48], 0x92008400 | fundo_reg, 0x8174);
            CONTA(corte2_off - corte2_on - 1);
            break;
        case 6:
            troca_cores(pal_corte, 0x92808400 | VAZIO >> 13, 0x8174);
            CONTA(corte2_off < FIM_IMAGEM ? FIM_IMAGEM - corte2_off : 255);
            break;
        case 7:
            troca_cores(&pal_tela[48], 0x92008400 | fundo_reg, corte2_off < FIM_IMAGEM ? 0x8174 : 0x8134);
            CONTA(255);
            break;
        case 8:
            apaga_no_fim_da_linha();
            break;
    }
}

static void corte_quadro(void)              // no comeco de cada apagamento vertical
{
    if (!cortes_ligados) return;
    JANELA(FALSE);
    *(vu16 *)0xC00004 = 0x8400 | fundo_reg;
    if (corte_on && corte_fase < 4) cores_direto(&pal_tela[48]);     // so se algum corte se perdeu
    corte_on = caixa_on; corte_off = caixa_off; corte_fase = 0;
    arco = corte_on && corte_off < FIM_IMAGEM ? arco_novo : 0;
    corte2_on = corte_on && !arco && caixa2_on > corte_off + 2 ? caixa2_on : 0; corte2_off = caixa2_off;
    if (arco)
    {
        arco_fase = (u16)(corte_off + PASSO_ARCO / 2 + 96 - arco_vermelho) % 96;
        arco_agora = arco[arco_fase]; arco_vez = 0;
        arco_falta = (FIM_IMAGEM + 1 - corte_off) / PASSO_ARCO - 1;
    }
    CONTA(corte_on ? 1 : FIM_IMAGEM - 2);
    TELA(TRUE);
#ifdef PERFIL
    if (perfil_on) { perfil = (u16 *)fita_memoria() + 5120; SYS_setHIntCallback((VoidCallback *)perfil_hint); VDP_setHInterrupt(1); *(vu16 *)0xC00004 = 0x8A03; }
#endif
}

void cortes_volta(void) { SYS_setHIntCallback(corte_linha); SYS_setVIntCallback(corte_quadro); }

void liga_cortes(u8 liga)
{
    cortes_ligados = liga;
    corte_fase = 9;
    VDP_setAutoInc(2);                      // a troca de cores no meio da tela conta com isso
    VDP_setHInterrupt(liga);
}

// ------------------------------------------------------------------ brilho (0 a 15, como no SNES)
static const u8 degraus[16][8] = {          // o nivel do Mega Drive mais perto de cor x brilho / 15 (os degraus dele nao sao iguais)
    {0,0,0,0,0,0,0,0},
    {0,0,0,0,0,0,0,0},
    {0,0,0,0,0,0,1,1},
    {0,0,0,0,1,1,1,1},
    {0,0,0,1,1,1,1,1},
    {0,0,1,1,1,1,2,2},
    {0,0,1,1,1,2,2,2},
    {0,0,1,1,2,2,2,3},
    {0,1,1,1,2,2,3,4},
    {0,1,1,2,2,3,3,4},
    {0,1,1,2,2,3,4,5},
    {0,1,1,2,3,3,4,5},
    {0,1,2,2,3,4,5,6},
    {0,1,2,3,3,4,5,6},
    {0,1,2,3,4,5,6,7},
    {0,1,2,3,4,5,6,7},};

// F1: cor somada (ou tirada) a tela toda, como o COLDATA do SNES: bits 7-5 = azul, verde, vermelho; 4-0 = quanto (C0:3D07, passo em C0:1F5A) [CERTO]
static u8 tinta, tinta_alvo, tinta_ritmo, tinta_conta, tinta_tira;

// 2E 4X/5X: as cores do cenario (ou dos personagens) clareiam (4) ou escurecem (5) aos poucos, cada canal fora da mascara (bits: 1 vermelho,
// 2 verde, 4 azul). SNES (C0:4A4E, vaga em $0520): cor * k / 256 (5) ou cor + (31 - cor) * k / 256 (4); k anda 8 a cada 'vel' quadros
// do comeco ao alvo e para quando falta 8 ou menos; a ultima cor fica [CERTO: medido na 122, a Hero2 sumindo, out/cor2e.npz]
static u8 mat_modo, mat_mask, mat_k, mat_alvo, mat_vel, mat_conta, mat_bg, mat_spr;

u16 cor_mat(u16 c, u8 modo, u8 mask, u8 k)  // uma cor do Mega Drive (3 bits por canal)
{
    u8 j;
    for (j = 0; j < 3; j++)
        if (!(mask & (1 << j)))
        {
            u16 v = ((c >> (1 + 4 * j)) & 7) * 31 / 7;
            v = modo == 5 ? v * k >> 8 : v + ((31 - v) * k >> 8);
            c = (c & ~(7 << (1 + 4 * j))) | (u16)((v * 7 + 15) / 31) << (1 + 4 * j);
        }
    return c;
}

void cor_tela(u8 m, u8 de, u8 n, u8 ka, u8 v)       // 2E m de n ka v
{
    mat_modo = m >> 4; mat_mask = m & 7; mat_k = (ka >> 4) * 0x11; mat_alvo = (ka & 15) * 0x11; mat_vel = v; mat_conta = 1;
    mat_bg = de < 0x80; mat_spr = de + n > 0x80;
    aplica_brilho();
}

static void atualiza_mat(void)
{
    s16 d;
    if (!mat_vel || ++mat_conta < mat_vel) return;
    mat_conta = 0; d = (s16)mat_alvo - mat_k;
    if (d <= 8 && d >= -8) { mat_vel = 0; return; }
    mat_k += d > 0 ? 8 : -8;
    aplica_brilho();
}

void aplica_brilho(void)                    // chamar tambem depois de mudar 'paleta'
{
    const u8 *tab = degraus[brilho];
    u16 i;
    const u16 *a = paleta;
    u16 *b = pal_tela;
    const u8 q = tinta & 31;
    for (i = 0; i < 64; i++)
    {
        u16 c = *a++;
        if (mat_modo && (i & 15) && (i < 32 ? mat_bg : mat_spr)) c = cor_mat(c, mat_modo, mat_mask, mat_k);
        c = tab[(c >> 1) & 7] << 1 | tab[(c >> 5) & 7] << 5 | tab[(c >> 9) & 7] << 9;
        if (q && (i & 15))                  // o fundo (cor 0) fica de fora, como no original (0BE0 = 17: camadas 1, 2, 3 e sprites)
        {
            u8 k;
            for (k = 0; k < 3; k++)
                if (tinta & (0x20 << k))    // vermelho, verde, azul: o SNES soma em 5 bits (0 a 31), aqui 0 a 7
                {
                    const s16 v = ((c >> (1 + 4 * k)) & 7) * 31 / 7 + (tinta_tira ? -q : q);
                    c = (c & ~(7 << (1 + 4 * k))) | (u16)((v < 0 ? 0 : v > 31 ? 31 : v) * 7 / 31) << (1 + 4 * k);
                }
        }
        *b++ = c;
    }
    cores_novas = TRUE;
}

void pinta_tela(u8 cor, u8 ritmo)           // F1 cor ritmo; cor 0 = desliga. ritmo: bit 7 = tirar; 0 = na hora
{
    if (!cor) { tinta = tinta_alvo = tinta_ritmo = 0; aplica_brilho(); return; }
    tinta_tira = ritmo >> 7; ritmo &= 0x7F;
    tinta_alvo = cor;
    if (!ritmo) { tinta = cor; aplica_brilho(); return; }
    tinta = (cor & 0xE0) | (tinta & 31);
    tinta_ritmo = tinta_conta = ritmo;
    aplica_brilho();
}

u8 pintando(void) { return tinta != tinta_alvo; }

static void atualiza_tinta(void)            // um passo a cada ritmo+1 quadros
{
    if (tinta == tinta_alvo) return;
    if (tinta_conta) { tinta_conta--; return; }
    tinta_conta = tinta_ritmo;
    tinta += tinta < tinta_alvo ? 1 : -1;
    aplica_brilho();
}

void clareia(u8 para, u8 passo)
{
    alvo = para; ritmo = conta_brilho = passo;
    if (!passo) { brilho = para; aplica_brilho(); }
}

u8 clareando(void) { return brilho != alvo; }

void atualiza_brilho(void)
{
    if (brilho == alvo || --conta_brilho) return;
    conta_brilho = ritmo;
    brilho += alvo > brilho ? 1 : -1;
    aplica_brilho();
}

// ------------------------------------------------------------------ cenario
void mostra_estado(u8 e)
{
    const u16 *m;
    if (e == estado) return;
    estado = e;
    if (cena->rola) { rola_estado(); return; }
    m = cena->mapa + e * 1856;
    VDP_setTileMapDataRect(BG_A, m + 64, 0, 2, 32, 22, 32, DMA_QUEUE);
    VDP_setTileMapDataRect(BG_B, m + 928 + 64, 0, 2, 32, 22, 32, DMA_QUEUE);
}

void carrega_cenario(void)                  // com a tela desligada
{
    const u16 *m = cena->mapa + estado * 1856;
    if (cena->rola) { rola_refaz(); goto resto; }
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0);
    VDP_loadTileData(cena->tiles, 16, cena->n_tiles, DMA);
    VDP_setTileMapDataRect(BG_A, m, 0, 0, 32, 29, 32, DMA);
    VDP_setTileMapDataRect(BG_B, m + 928, 0, 0, 32, 29, 32, DMA);
    VDP_setVerticalScroll(BG_A, 1);         // o SNES nao mostra a primeira linha
    VDP_setVerticalScroll(BG_B, 1);
resto:
    mat_modo = mat_vel = 0;
    memcpy(paleta, cena->pal, 64);
    memcpy(&paleta[32], cena->pal_gente, 32);
    memcpy(&paleta[48], pal_hero1, 32);
    desenha_caixas();
}

void desenha_caixas(void)                   // a batalha usa a camada da caixa e as letras dela; depois poe de volta
{
    u16 x, y;
    VDP_loadTileData(tiles_caixa, TILE_CAIXA, N_TILES_CAIXA, DMA);
    VDP_loadTileData(tiles_mao, TILE_MAO, 4, DMA);
    for (y = 0; y < 22; y++)                // a caixa fica desenhada nas duas posicoes; os cortes de tela mostram uma delas
        for (x = 0; x < 32; x++)
            if (y != 10) VDP_setTileMapXY(WINDOW, mapa_caixa[y * 32 + x] + TILE_CAIXA, x, y < 10 ? 1 + y : 5 + y);
}

void tira_caixa(void)                       // limpa a camada da caixa (a fita usa para o quadro de batalha)
{
    VDP_clearPlane(WINDOW, TRUE);
}

static u16 mascara(u16 n, s16 y, s16 h)
{
    while (h > 0)
    {
        u16 a = h > 32 ? 4 : (h + 7) >> 3;
        VDP_setSpriteFull(n, -127, y, SPRITE_SIZE(1, a), TILE_ATTR_FULL(0, 0, 0, 0, 0), n + 1); n++;
        VDP_setSpriteFull(n, -128, y, SPRITE_SIZE(1, a), TILE_ATTR_FULL(0, 0, 0, 0, 0), n + 1); n++;
        y += 32; h -= 32;
    }
    return n;
}

u16 mascara_caixa(u16 n)             // sprite em x = 0 apaga os outros naquelas linhas: e assim que a caixa fica na frente
{
    if (!caixa_on) return n;
    n = mascara(n, caixa_on, caixa_off - caixa_on);
    return caixa2_on ? mascara(n, caixa2_on, caixa2_off - caixa2_on) : n;
}

// ------------------------------------------------------------------ um quadro
#define PARTE 80                            // palavras que cabem numa linha de TV sem imagem, com folga (tela de 256 pontos)
#define CABE (34 * PARTE)                   // o que cabe no intervalo da TV, ja sem as linhas gastas pela interrupcao

vu16 fim_copia;                             // linha de TV em que a ultima copia acabou
vu16 fila_agora;                            // medicao: fila de copias deste quadro, em palavras
static DMAOpInfo *proxima_copia;
static u16 faltam_copias;

static inline __attribute__((always_inline)) void manda(const DMAOpInfo *d)
{
    vu32 *c = (vu32 *)0xC00004;
    vu16 *cw = (vu16 *)0xC00004;
    cw[0] = d->regLenL; cw[0] = d->regLenH;
    c[0] = d->regAddrMStep;
    c[0] = d->regAddrHAddrL;
    cw[0] = d->regCtrlWrite >> 16; cw[0] = d->regCtrlWrite;
}

static inline __attribute__((always_inline)) u16 tamanho(const DMAOpInfo *d) { return (d->regLenL & 0xFF) | d->regLenH << 8; }

// Adianta copias na faixa preta, da linha 211 a 222. Nenhuma pode atravessar a linha 224: no instante em que o intervalo da TV comeca, o Genesis Plus GX
// perde o resto da copia. A que nao cabe e partida em duas. Aqui o Z80 precisa parar (o motor de som so evita o cartucho no intervalo da TV), e som
// parado falha: por isso so nos quadros em que a fila nao cabe no intervalo, e so pelo tempo que falta.
__attribute__((used, externally_visible)) u16 vezes_cedo;    // testes: quantas vezes a copia comecou antes do intervalo
static void copia_cedo_o_que_sobra(void)
{
    vu32 *c = (vu32 *)0xC00004;
    vu16 *cw = (vu16 *)0xC00004;
    for (; faltam_copias; faltam_copias--, proxima_copia++)
    {
        DMAOpInfo *d = proxima_copia;
        const u16 v = GET_VCOUNTER;
        u16 tam = tamanho(d), cabe = v < 222 ? (222 - v) * PARTE : 0;
        if (!cabe) return;
        if (tam >= cabe)
        {
            const u32 alvo = d->regCtrlWrite;
            if ((alvo & 0xC0000000) == 0x40000000 && !(alvo & 0x70))      // so as da memoria de video se partem
            {
                const u16 passo = d->regAddrMStep & 0xFF;
                u32 de = (d->regAddrHAddrL & 0x7F00FF) | (d->regAddrMStep >> 8 & 0xFF00);
                u16 para = (alvo >> 16 & 0x3FFF) | alvo << 14;
                c[0] = 0x93009400 | (u32)(cabe & 0xFF) << 16 | cabe >> 8;
                c[0] = d->regAddrMStep;
                c[0] = d->regAddrHAddrL;
                cw[0] = alvo >> 16; cw[0] = alvo;
                tam -= cabe; de += cabe; para += cabe * passo;
                d->regLenL = 0x9300 | (tam & 0xFF); d->regLenH = 0x9400 | tam >> 8;
                d->regAddrMStep = 0x96008F00 | (de & 0xFF00) << 8 | passo;
                d->regAddrHAddrL = 0x97009500 | (de & 0x7F0000) | (de & 0xFF);
                d->regCtrlWrite = VDP_DMA_VRAM_ADDR((u32)para);
            }
            return;
        }
        manda(d);
    }
}

void fecha_quadro(void)                     // espera o intervalo da TV, manda tudo para o video e le o controle
{
    static u32 ultimo;
    u16 v, carga, i, fila = 0;
    u32 q;
    proxima_copia = dmaQueues; faltam_copias = DMA_getQueueSize();
    if (n_cen_pecas)                        // as pecas do cenario (rola.c) vao depois das do SGDK, na mesma fila: cabe, a fila tem 320 lugares
    {
        DMAOpInfo *q = &dmaQueues[faltam_copias];
        if (faltam_copias + n_cen_pecas > 320) n_cen_pecas = 320 - faltam_copias;
        for (i = 0; i < n_cen_pecas; i++, q++)
        {
            const u32 de = cen_pecas_de[i] & 0xFFFFFF; const u16 para = cen_pecas_para[i];
            q->regLenL = 0x9300 | cen_pecas_de[i] >> 24; q->regLenH = 0x9400;
            q->regAddrMStep = 0x96008F02 | ((de << 7) & 0xFF0000);
            q->regAddrHAddrL = 0x97009500 | ((de >> 1) & 0x7F00FF);
            q->regCtrlWrite = VDP_DMA_VRAM_ADDR((u32)para);
        }
        faltam_copias += n_cen_pecas; n_cen_pecas = 0;
    }
    for (i = 0; i < faltam_copias; i++) { fila += tamanho(&dmaQueues[i]); }
    fila_agora = fila;
    v = GET_VCOUNTER;
    carga = v < 224 ? v + 38 : 0;           // linhas de TV usadas, de 262 (0 = acabou antes de a imagem comecar)
    if (carga > pior_linha && quadros_jogo > 2) pior_linha = carga;
    carga_ultima = carga;
    if (copia_cedo && cortes_ligados && fila > CABE)
    {                                       // a imagem acaba na linha 211: da para comecar a copiar antes
        const u16 linhas = (fila - CABE) / PARTE + 2, de = linhas > 8 ? 214 : 222 - linhas;
        while (GET_VCOUNTER >= 224);        // terminou tudo ainda no intervalo anterior: espera a imagem comecar
        while (GET_VCOUNTER < de - 12);
        // Avisa o motor de som 12 linhas antes (ele termina a leitura do cartucho que estiver fazendo, ~0,75 ms) e segue tocando do que
        // guardou. Antes o Z80 era parado aqui: o som gravado ficava mudo um pedaco de cada quadro, e o mar e as gaivotas do voo arranhavam.
        Z80_enableBusProtection(); vezes_cedo++;
        while (corte_fase < 5 && GET_VCOUNTER < 214);
        while (GET_VCOUNTER < de);
        q = vtimer;
        SYS_disableInts();
        copia_cedo_o_que_sobra();
        SYS_enableInts();
        while (vtimer == q);
    }
    else VDP_waitVInt();                    // nao usar SYS_doVBlankProcess: com a tela apagada na linha 211 ele acorda antes da hora
    // Avisado, o motor de som segue tocando do que ja tem guardado e nao usa o cartucho: nao e preciso parar o Z80 (o SGDK para)
    Z80_enableBusProtection();
    for (; faltam_copias; faltam_copias--, proxima_copia++) if (tamanho(proxima_copia)) manda(proxima_copia);
    v = fim_copia = GET_VCOUNTER;
    if (cores_novas && (u16)(v - 200) >= 33) 
    {
        const u32 de = (u32)pal_tela >> 1;
        *(vu32 *)0xC00004 = 0x93409400;
        *(vu32 *)0xC00004 = 0x96008F02 | (de & 0xFF00) << 8;
        *(vu32 *)0xC00004 = 0x97009500 | (de & 0x7F0000) | (de & 0xFF);
        static vu32 ordem = 0xC0000080;     // a ultima metade tem de sair da memoria, senao alguns aparelhos erram a copia
        *(vu16 *)0xC00004 = ordem >> 16; *(vu16 *)0xC00004 = ordem;
        cores_novas = FALSE;
    }
    Z80_disableBusProtection();
    DMA_clearQueue();
    *(vu16 *)0xC00004 = 0x8F02;
    if (cores_novas)                        // antes da linha 232, cada cor trocada deixa um pontinho na faixa preta ou na borda (so o BlastEm e o aparelho mostram)
    {
        while ((u16)(GET_VCOUNTER - 200) < 33);
        const u32 *p = (const u32 *)pal_tela;
        *(vu32 *)0xC00004 = 0xC0000000;
        for (i = 0; i < 32; i++) *(vu32 *)0xC00000 = *p++;
        cores_novas = FALSE;
    }
    SYS_doVBlankProcessEx(IMMEDIATELY);
    if (quadros_jogo > 2 && vtimer - ultimo > 1) atrasos += vtimer - ultimo - 1;
    ultimo = vtimer;
    quadros_jogo++;
    v = JOY_readJoypad(JOY_1);
    botoes_novos = v & ~botoes;
    botoes_desde |= botoes_novos;           // como o $51 do original: so os comandos 3F a 44 apagam
    botoes = v;
}

vu16 n_sprites;                             // medicao
void fecha_sprites(u16 n)                   // n sprites prontos, ligados um no outro
{
    n_sprites = n;
    if (n) VDP_setSpriteLink(n - 1, 0);
    else { VDP_setSpriteFull(0, -64, -64, 0, 0, 0); n = 1; }
    VDP_updateSprites(n, DMA_QUEUE);
    fecha_quadro();
}

#ifdef MEDE
void marca(u8 k);
#else
#define marca(k)
#endif
void quadro(void)
{
    u16 n;
    atualiza_brilho();
    atualiza_tinta();
    atualiza_mat();
    n = mascara_caixa(desenha_texto(batalha_sprites(0)));
    marca(4);
    { extern u16 desenha_linhas; const u16 v0 = GET_VCOUNTER; n = desenha_objetos(n); desenha_linhas = (GET_VCOUNTER - v0) & 255; }
    marca(5);
    fecha_sprites(n);
}

void tela_inicia(void)
{
    VDP_setScreenWidth256();                // a mesma largura de tela do SNES
    VDP_setPlaneSize(64, 32, TRUE);
    VDP_setWindowOff();
    VDP_setHilightShadow(TRUE);
    fundo_reg = VDP_getBGBAddress() >> 13;
    DMA_doVRamFill(VAZIO, 0x1000, 0, 1);
    VDP_waitDMACompletion();
    VDP_setAutoInc(2);
    SYS_setHIntCallback(corte_linha);
    SYS_setVIntCallback(corte_quadro);
    PAL_setColors(0, palette_black, 64, CPU);
}

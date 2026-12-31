// A primeira tela, so ao ligar: imita a que o proprio Mega Drive mostra antes dos jogos ("PRODUCED BY OR UNDER LICENSE FROM SEGA ENTERPRISES LTD."), mas diz a verdade. Texto escolhido pelo Lucas
// em 31/12/2026. As letras tem os mesmos pontos das da tela original, comparadas uma a uma com a imagem dela (320 x 224); so os dois pontos e o parentese nao existem la. Como na original: uns 3 segundos,
// nenhum botao pula, e o botao Reset nao mostra de novo (boot/sega.s; no Genesis Plus GX a original tambem so entra ao ligar).
// Mora numa secao so dela: solta no meio do codigo, a area fixa do cartucho estourava (o motor de som vem logo depois, alinhado em 32 KB) [CERTO: montado dos dois jeitos em 31/12/2026].

#define MARCA (*(vu8 *)0xA1000F)            // registro da porta serial do controle 1, que ninguem usa: guarda um numero enquanto a memoria e apagada no recomeco
#define RECOMECO 0x5A
#define CURTO static __attribute__((noinline, optimize("Os"), section(".gcc_except_table.lic_c")))
#define LIC_D __attribute__((section(".gcc_except_table.lic_d")))
#define LIC_TILE 16                             // logo depois dos do sistema; tela_inicia encontra tudo apagado, como antes
#define BOTOES (BUTTON_A | BUTTON_B | BUTTON_C | BUTTON_START)

static const char LIC_D lic_ordem[] = "ABCDEFGILMNOPRSTUY.:(";
static const u8 LIC_D lic_letra[][7] = {
    {0x7C, 0xC6, 0xC6, 0xC6, 0xFE, 0xC6, 0xC6}, {0xFC, 0xC6, 0xC6, 0xFC, 0xC6, 0xC6, 0xFC}, {0xFE, 0xC6, 0xC6, 0xC0, 0xC6, 0xC6, 0xFE}, {0xFC, 0xC6, 0xC6, 0xC6, 0xC6, 0xC6, 0xFC},      // A B C D
    {0xFE, 0xC0, 0xC0, 0xFC, 0xC0, 0xC0, 0xFE}, {0xFE, 0xC0, 0xC0, 0xFC, 0xC0, 0xC0, 0xC0}, {0xFE, 0xC6, 0xC0, 0xCE, 0xC6, 0xC6, 0xFE}, {0x38, 0x38, 0x38, 0x38, 0x38, 0x38, 0x38},      // E F G I
    {0x60, 0x60, 0x60, 0x60, 0x60, 0x60, 0x7E}, {0xC6, 0xEE, 0xFE, 0xD6, 0xC6, 0xC6, 0xC6}, {0xC6, 0xE6, 0xF6, 0xDE, 0xCE, 0xC6, 0xC6}, {0xFE, 0xC6, 0xC6, 0xC6, 0xC6, 0xC6, 0xFE},      // L M N O
    {0xFE, 0xC6, 0xC6, 0xFE, 0xC0, 0xC0, 0xC0}, {0xFE, 0xC6, 0xC6, 0xFC, 0xC6, 0xC6, 0xC6}, {0xFE, 0xC6, 0xC0, 0xFE, 0x06, 0xC6, 0xFE}, {0xFE, 0x38, 0x38, 0x38, 0x38, 0x38, 0x38},      // P R S T
    {0xC6, 0xC6, 0xC6, 0xC6, 0xC6, 0xC6, 0xFE}, {0xC6, 0xC6, 0xC6, 0x6C, 0x38, 0x38, 0x38}, {0x00, 0x00, 0x00, 0x00, 0x00, 0x60, 0x60}, {0x00, 0x30, 0x30, 0x00, 0x30, 0x30, 0x00},      // U Y . :
    {0x0C, 0x18, 0x30, 0x30, 0x30, 0x18, 0x0C},      // (
};
static const char LIC_D lic_linhas[3][26] = {"NOT PRODUCED BY OR", "UNDER LICENSE FROM", "SEGA ENTERPRISES LTD. :("};

CURTO void lic_poe(bool mostra)                // FALSE: apaga o que escreveu
{
    u32 d[8]; u16 i, r, b;
    for (i = 0; i < sizeof(lic_ordem) - 1; i++)
    {
        for (r = 0; r < 8; r++) for (d[r] = 0, b = 0; mostra && r < 7 && b < 8; b++) d[r] = d[r] << 4 | (lic_letra[i][r] >> (7 - b) & 1);
        VDP_loadTileData(d, LIC_TILE + i, 1, CPU);
    }
    for (i = 0; i < 3; i++)
    {
        const char *const l = lic_linhas[i]; const u16 n = strlen(l);
        for (r = 0; r < n; r++) if (l[r] != ' ') { for (b = 0; lic_ordem[b] != l[r]; b++); VDP_setTileMapXY(BG_A, mostra ? TILE_ATTR_FULL(PAL0, 0, 0, 0, LIC_TILE + b) : 0, 20 - (n >> 1) + r, 11 + i * 2); }
    }
}

__attribute__((used, externally_visible)) void sem_licenca_pula(void) { MARCA = RECOMECO; }      // o jogo volta sozinho ao comeco (derrota, fim da demonstracao): ai a tela nao aparece de novo

CURTO void sem_licenca(void)
{
    const u32 t = vtimer; const u16 cor = PAL_getColor(1);
    if (MARCA == RECOMECO) { MARCA = 0xFF; return; }
    lic_poe(TRUE); VDP_waitVSync(); PAL_setColor(0, 0); PAL_setColor(1, 0xEEE);
    while (vtimer - t < 180) VDP_waitVSync();
    PAL_setColor(1, 0); lic_poe(FALSE);
    for (JOY_update(); JOY_readJoypad(JOY_1) & BOTOES; JOY_update()) VDP_waitVSync();        // quem ficou apertando para pular solta antes: o aperto nao pula a abertura
    PAL_setColor(1, cor); vtimer = t;       // o jogo comeca com o relogio de sempre
}

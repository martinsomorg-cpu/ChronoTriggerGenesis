// tamanho:
#pragma GCC optimize ("Os", "no-tree-loop-distribute-patterns")
// Toca a 'fita': cenas sem jogador (titulo, demonstracao, voo sobre o mapa), preparadas no PC por ferramentas/fita.py a partir do original.
// A cada quadro vem uma palavra dizendo o que muda (bits) e os dados de cada mudanca. Aqui so se copia: quase tudo vai por DMA no intervalo da TV.
#include "jogo.h"

enum {F_CENA = 1, F_ROLA = 2, F_SOBE = 4, F_MAPA = 8, F_COR = 16, F_BRILHO = 32, F_GENTE = 64, F_SOM = 128, F_COR_CAIXA = 256, F_CAIXA = 512, F_LINHAS = 1024, F_FIM = 2048, F_FOTO = 4096};
enum {L_RETA, L_HASTE, L_TREME, L_HORIZONTE};       // rolagem por linha

#define PEDACO 3072                                 // igual ao de ferramentas/fita.py
vu16 livre_fita, livre_total, fita_ok;                            // medicao: memoria que sobra com a fita tocando
#define MAX_FOTO 520
#define FILA 320                                    // copias por quadro; igual ao de ferramentas/fita.py
typedef struct {s16 x, y; u16 tam, attr;} Peca;
typedef struct { const u8 *de; u8 *para, *fim; } Rolo;
extern void rolo_anda(Rolo *r, u16 n);              // rolo_a.s: abre mais n bytes
typedef struct {
    Peca pecas[2][64];
    u16 dados[2][PEDACO];
    Rolo rolo;                                      // o pedaco que esta abrindo
    u8 livre[MAX_FOTO * 2 + 3200 - sizeof(Rolo)];   // era da corrida gravada; o tamanho desta memoria fica igual, porque o golpe e o recorte contam com ele
    s16 linhas[224][2];
} Memoria;                                          // so existe enquanto a fita toca

static Memoria *m;

void *fita_memoria(void) { return m; }

void fita_reserva(void)                             // a memoria da fita fica guardada desde o comeco: pedir na hora falhava com a memoria picada
{
    if (!m) m = MEM_alloc(sizeof(Memoria));
    livre_fita = MEM_getLargestFreeBlock(); livre_total = MEM_getFree(); fita_ok = m != NULL;
}
void fita_solta(void) { if (m) MEM_free(m); m = NULL; }      // as cenas de Mode 7 usam o monte inteiro (m7_jogo.c)
static u8 lado, n_pecas, muda_gente, cheio, folga;
static const u16 *p;
static const u8 *fita;
static u16 pedaco;
static s16 rola[4], alt[2], larg[2];
static u16 linha[5];
static u16 pal_hud[16];
static u8 alta, linha_arco, teto;                                     // brilho maximo enquanto a cena some por causa do jogador
vu16 fita_atrasos, fita_estouros, fita_quadro;      // para o robo

static u8 acabou(void) { return pedaco * 4 >= ((const u32 *)fita)[0]; }

static void abre(u8 b)                              // comeca a abrir o pedaco seguinte. Primeiro o tamanho dele aberto; com o bit 15, veio sem apertar e e lido direto do cartucho (os que nao dava tempo de abrir)
{
    const u8 *d = fita + ((const u32 *)fita)[pedaco++]; Rolo *r = &m->rolo; const u16 n = *(const u16 *)d;
    r->fim = r->para = (u8 *)m->dados[b] + (b ? 0 : sizeof(m->dados[0])); r->de = d + 2;      // o lugar 0 e cheio ate o fim: quem abre no lugar 1 ainda copia pedacos dele
    if (n & 0x8000) return;
    if (b) r->fim += n; else r->para -= n;
}
static const u16 *comeca(u8 b)                      // o pedaco aberto por ultimo
{
    const u8 *d = fita + ((const u32 *)fita)[pedaco - 1]; const u16 n = *(const u16 *)d;
    return n & 0x8000 ? (const u16 *)(d + 2) : b ? m->dados[1] : m->dados[1] - (n >> 1);
}
static u8 abrindo(void) { return m->rolo.para < m->rolo.fim; }

static u16 troca_gente(void)                        // monta a lista nova a partir da anterior; ver Fita.gente no conversor
{
    const Peca *a = m->pecas[lado];
    Peca *b = m->pecas[lado ^ 1];
    u16 n = 0, c, k, at;
    s16 dx, dy;
    while ((c = *p++) != 0xFFFF)
    {
        k = c & 0xFFF;
        switch (c >> 12)
        {
            case 0: while (k--) { *b++ = *a++; n++; } break;
            case 1:
                c = *p++; dx = (s8)(c >> 8); dy = (s8)c;
                while (k--) { *b = *a++; b->x += dx; b->y += dy; b++; n++; }
                break;
            case 2:
                while (k--) { c = *p++; at = *p++; b->x = (s16)*p++; b->y = c & 0x3FF; b->tam = c >> 2 & 0xF00; b->attr = at; b++; n++; }
                break;
            case 3:
                c = *p++; dx = (s8)(c >> 8); dy = (s8)c;
                while (k--) { *b = *a++; b->x += dx; b->y += dy; b->attr = *p++; b++; n++; }
                break;
            default: a += k; break;
        }
    }
    lado ^= 1;
    return n;
}

static void poe_sprites(void)
{
    const Peca *a = m->pecas[lado];
    u16 i, n = mascara_caixa(0);
    VDPSprite *s = &vdpSpriteCache[n];
    for (i = 0; i < n_pecas; i++, s++, a++) { s->y = a->y; s->size_link = a->tam | ++n; s->attribut = a->attr; s->x = a->x; }
    if (!n) { s->y = 0; s->size_link = 0; s->attribut = 0; s->x = 1; n = 1; s++; }
    s[-1].size_link &= 0xFF00;
    VDP_updateSprites(n, DMA_QUEUE);
}

static void faz_linhas(void)
{
    s16 (*l)[2] = m->linhas;
    u16 i;
    if (linha[0] == L_HASTE)                        // a haste do pendulo e uma coluna reta entortada
    {
        s32 x = (u32)linha[1] << 16 | linha[2];
        const s32 d = (u32)linha[3] << 16 | linha[4];
        for (i = 0; i < 224; i++, l++, x += d)
        {
            const s16 v = x >> 16;
            (*l)[0] = rola[0]; (*l)[1] = v < -16 ? -16 : v > 260 ? 260 : v;
        }
    }
    else if (linha[0] == L_TREME)                   // uma linha sim, outra nao; trocam a cada quadro
    {
        u32 *d = (u32 *)l;
        const u32 v[2] = {(u32)(u16)-linha[4] << 16 | (u16)rola[2], (u32)(u16)-linha[1] << 16 | (u16)rola[2]};
        for (i = 0; i < linha[2]; i++) *d++ = (u16)rola[2];
        for (; i < 224; i++) *d++ = v[(i ^ linha[3] ^ 1) & 1];
    }
    else
    {
        u32 *d = (u32 *)l, v = (u32)linha[2] << 16 | (u16)rola[2];
        for (i = 0; i < linha[1]; i++) *d++ = v;
        v = (u32)(u16)rola[0] << 16 | (u16)rola[2];
        for (; i < 224; i++) *d++ = v;
    }
    DMA_queueDma(DMA_VRAM, m->linhas, VDP_getHScrollTableAddress(), alta ? 448 : 424, 2);
}

static void um_quadro(u16 c)
{
    u16 n, d;
    if (c & F_CENA)
    {
        alta = *p++ >> 15;
        liga_cortes(!alta);                     // cenas em que o original mostra as 224 linhas
    }
    if (c & F_ROLA)
    {
        memcpy(rola, p, 8); p += 4;
        alt[0] = rola[1]; alt[1] = rola[3];         // junto com o resto do quadro, no intervalo da TV
        DMA_queueDma(DMA_VSRAM, alt, 0, 2, 2);
    }
    if (c & F_SOBE)
        for (n = *p++; n--;) { d = p[1] << 4; DMA_queueDma(DMA_VRAM, (void *)(p + 2), p[0] << 5, d, 2); p += 2 + d; }      // os desenhos vem aqui mesmo
    if (c & F_MAPA)
        while ((d = *p++))
        {
            n = *p++;
            DMA_queueDma(DMA_VRAM, (void *)p, d, n & 0x7FFF, n & 0x8000 ? 128 : 2);
            p += n & 0x7FFF;
        }
    if (c & F_COR)
    {
        for (n = *p++; n--;) { d = *p++; memcpy(&paleta[d >> 8], p, (d & 255) * 2); p += d & 255; }
        if (!(c & F_BRILHO)) clareia(brilho, 0);
    }
    if (c & F_BRILHO) { clareia(min(*p, teto), 0); p++; }
    if (c & F_GENTE) { n_pecas = troca_gente(); muda_gente = TRUE; }
    if (c & F_SOM)
        while ((d = *p++))
        {
            n = *p++;
            if (d == 1) { if (n != 55) toca_musica(n); }     // a 55 gravada no tunel da Feira: o SNES segue com a 24 (15/12/2026); so a volta pela 113 a toca (roteiro.c)
            else if (d == 2) efeito(n); else volume_musica(n >> 8, n);
        }
    if (c & F_COR_CAIXA) { memcpy(pal_hud, p, 32); p += 16; }
    if (c & F_CAIXA) { caixa_on = *p++; caixa_off = *p++; muda_gente = TRUE; }
    if (c & F_LINHAS)
    {
        if (*p == 4 || linha_arco) { poe_arco(*p == 4 ? fita_arco : NULL, p[1]); linha_arco = *p == 4; p += 5; }
        else {
        if (!linha[0] != !*p) VDP_setScrollingMode(*p ? HSCROLL_LINE : HSCROLL_PLANE, VSCROLL_PLANE);
        memcpy(linha, p, 10); p += 5;
        }
    }
    if (linha[0]) { if (c & (F_ROLA | F_LINHAS)) faz_linhas(); }
    else if (c & (F_ROLA | F_LINHAS)) { larg[0] = rola[0]; larg[1] = rola[2]; DMA_queueDma(DMA_VRAM, larg, VDP_getHScrollTableAddress(), 2, 2); }
}

static void limpa(void)                             // tela preta e vazia
{
    liga_cortes(FALSE);
    VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_PLANE);
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0);
    VDP_setVerticalScroll(BG_A, 0); VDP_setVerticalScroll(BG_B, 0);
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE);
}

// A demonstracao so ouve o controle nestes trechos (quadros da fita; medido no original): no titulo um botao leva ao menu, nas cenas
// volta ao titulo. Cada cena some do seu jeito.
// some = escurece aos poucos; preto, mudo = quadros depois do botao; pula = para o pendulo voltar no tempo certo
typedef struct {u16 de, ate; u8 fim, some, preto, mudo, pula;} Janela;
static const Janela janelas[] = {      // em cada fita: a primeira linha vale para o titulo, as outras duas para a corrida e o palacio (o resto da demonstracao sao cenas, e o roteiro delas ouve o botao)
    {156, 2158, FITA_MENU, TRUE, 17, 17, 0}, {65535, 65535, 0, 0, 0, 0, 0}, {80, 390, FITA_TITULO, FALSE, 27, 40, 90}, {65535, 65535, 0, 0, 0, 0, 0}, {80, 290, FITA_TITULO, FALSE, 29, 38, 91}, {65535, 65535, 0, 0, 0, 0, 0}};
static const Janela janelas_velhas[] __attribute__((unused)) = {{156, 2158, FITA_MENU, TRUE, 17, 17, 0}, {2290, 2490, FITA_TITULO, TRUE, 16, 24, 91}, {4030, 4350, FITA_TITULO, FALSE, 14, 14, 10},
    {5150, 5470, FITA_TITULO, TRUE, 16, 24, 91}, {6790, 7350, FITA_TITULO, FALSE, 14, 14, 10}, {8030, 8300, FITA_TITULO, TRUE, 16, 24, 91},
    {8420, 8730, FITA_TITULO, FALSE, 27, 40, 90}, {9000, 9210, FITA_TITULO, FALSE, 29, 38, 91}, {9630, 10100, FITA_TITULO, FALSE, 14, 14, 10},
    {10230, 10440, FITA_TITULO, TRUE, 16, 24, 91}, {10840, 11040, FITA_TITULO, TRUE, 16, 24, 91}, {65535, 65535, 0, 0, 0, 0, 0}};
u32 fita_aperto;
u8 fita_pula;
u16 fita_ate;                               // para a fita neste quadro (0: ate o fim)

u8 fita_toca(u32 onde, u8 demo, s16 pula)
{
    u16 parado = 0, c;
    u32 v;
    u8 fim = FITA_FIM, novo = FALSE, sai = 0;
    const Janela *j = janelas + (demo > 1 ? demo : 0);      // demo: 1 = titulo, 2 = corrida, 4 = palacio
    memset(paleta, 0, 128); clareia(0, 0);
    if (DMA_getMaxQueueSize() < FILA) DMA_setMaxQueueSize(FILA);
    DMA_setMaxTransferSize(0);
    fita_on = TRUE; n_cen_pecas = n_cen_col = 0; fita_reserva();
    n_pecas = lado = cheio = folga = 0; muda_gente = TRUE; caixa_on = 0; linha[0] = linha_arco = 0;
    memset(rola, 0, 8);
    fita = abre_fita(onde); pedaco = 0; teto = 15;
    abre(0); rolo_anda(&m->rolo, 0xFFFF); p = comeca(0);
    fita_quadro = fita_atrasos = fita_estouros = 0;
    limpa(); VDP_setEnable(FALSE); DMA_doVRamFill(0, 1280 * 32, 0, 1); VDP_waitDMACompletion(); VDP_setAutoInc(2); VDP_setEnable(TRUE);
    tira_caixa();
    pal_corte = pal_hud;
    liga_cortes(TRUE);
    copia_cedo = TRUE;
    while (TRUE)
    {
        v = vtimer;
        c = 0x8000;
        if (parado) parado--;
        else
        {
            c = *p++;
            if (!c) { if (!folga) abre(cheio ^ 1); rolo_anda(&m->rolo, 0xFFFF); cheio ^= 1; folga = 0; novo = TRUE; p = comeca(cheio); c = *p++; }
            if (c & 0x8000)
            {
                parado = (c & 0x7FFF) - 1;
                if (pula > 0) { const u16 k = min(parado, (u16)pula); parado -= k; pula -= k; fita_quadro += k; }
            }
            else if (c == F_FIM) break;
            else um_quadro(c);
        }
        if (muda_gente) { poe_sprites(); muda_gente = FALSE; }
        som_quadro();
        // na sobra de cada quadro vai abrindo o pedaco seguinte (o atual so pode ser trocado depois que o video copiou tudo dele)
        if (novo) novo = FALSE;                     // o pedaco anterior ainda vai ser copiado no fim deste quadro
        else {
            if (!folga && !acabou()) { abre(cheio ^ 1); folga = 1; }
            while (folga && abrindo() && (u8)(GET_VCOUNTER + 32) < 238) rolo_anda(&m->rolo, 128);
        }
        fecha_quadro();
        fita_quadro++;
        if (fita_ate && fita_quadro >= fita_ate) break;
        if (vtimer - v > 1) fita_atrasos++;
        c = fim_copia;
        if (c > 1 && c < 200) fita_estouros++;      // a copia passou do intervalo da TV
        if (!demo) continue;
        if (sai)
        {
            sai++;
            if (sai >= j->preto) break;
            if (j->some) { teto = 16 - sai; if (brilho > teto) clareia(teto, 0); }
        }
        else
        {
            if (fita_quadro > j->ate) j++;
            if (fita_quadro >= j->de && (botoes_novos & (BUTTON_A | BUTTON_B | BUTTON_START)))
            {
                sai = 1; fim = j->fim; fita_pula = j->pula; fita_aperto = vtimer;
                if (fim == FITA_MENU) volume_musica(6, 0);
            }
        }
    }
    // deixa a tela limpa para a proxima parte
    clareia(0, 0); n_pecas = 0; caixa_on = 0; poe_arco(NULL, 0);
    poe_sprites();
    fecha_quadro();
    limpa();
    pal_corte = pal_caixa_b + (brilho << 4);
    copia_cedo = FALSE;
    if (sai)
    {
        while (vtimer - fita_aperto < j->mudo) { som_quadro(); fecha_quadro(); }
        volume_musica(0, 0); toca_musica(0); efeito(255);      // aqui o original corta, sem deixar as notas soarem
    }
    return fim;
}

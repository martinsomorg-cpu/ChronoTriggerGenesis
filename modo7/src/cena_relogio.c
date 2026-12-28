// Relogio do tempo da Epoch (Y durante o voo): o fundo ondula em Mode 7 e o jogador escolhe a epoca.  Nao e um comando FF: quem chama e o programa do mapa.
#include "m7_memoria.h"
#include "bancada.h"
extern struct { u16 jmp; void (*addr)(void); } hintCaller;     // do SGDK (sys.c)
typedef struct { const u16 *texto; s16 x, y; u16 baixo, n, pos, z; } Era;      // nome da epoca: linha que sai do mostrador (duas diagonais, canto, retas) e letras
extern const u8 relogio_blocos[], relogio_pont[]; extern const u16 relogio_cores[], relogio_mostrador[], relogio_pal[], relogio_pontp[], relogio_letras[]; extern const Era relogio_eras[];
extern u16 le_controle(void); extern void relogio_linha(void), relogio_desenha(u8 *dest, s16 *rolagem, u16 angulo, u16 fileira), ponteiro_pinta(u32 *dest, const u8 *trechos, u16 linhas);
#define FILEIRAS 14                     // de blocos: 112 fileiras de pontos, 2 linhas cada
#define COLUNAS 33
#define IMAGEM (FILEIRAS * COLUNAS * 16)        // em palavras
#define PARTE 2580                      // palavras por intervalo: 3 intervalos por imagem
#define B_FUNDO 1                       // duas telas de 462 blocos, uma embaixo da outra no plano
#define B_SPR 925
#define B_PONT 1040                      // dois desenhos do ponteiro, 36 blocos cada
#define ADIANTE 4                       // quadros entre montar e mostrar, mais meia imagem
#define desenho ((u8 *)m7_tela)                     // a imagem que vai para o video: quando a ultima parte sai, a seguinte ja pode ser montada por cima
#define rolagem M7_EM(m7_tela, IMAGEM * 2, s16)     // 224
#define pont M7_EM(m7_privada, 0, u32)              // 288
#define spr M7_EM(m7_privada, 1152, VDPSprite)      // 40
volatile u16 relogio_prontas, relogio_conta, relogio_rola, relogio_imagens, relogio_fim;      // relogio_fim: linha mais tardia em que o intervalo acabou (contador do video, 224 a 255; 256 ou mais = passou da hora)
 static volatile u16 enviadas; static u16 tela; static u16 cor[48]; static volatile bool pronto; static bool pinta, muda, muda_cor; static u16 luz_v, cor_v, giro_v; static u16 estado_v, era_v, n_spr, vez, ult, t0, era, velha, estado, passo_, pos, pos_v, luz, joy_v, saida, livres; volatile u16 relogio_t, relogio_era;
static u16 letra(u16 i) { return B_SPR + relogio_letras[0] + i; }
static u16 apaga(u16 c) { return luz == 16 ? c : (((c >> 9 & 7) * luz + 8) >> 4) << 9 | (((c >> 5 & 7) * luz + 8) >> 4) << 5 | (((c >> 1 & 7) * luz + 8) >> 4) << 1; }
static void poe(s16 y, u16 tam, u16 bl, s16 x) { VDPSprite *s = &spr[n_spr++]; s->y = y; s->size = tam; s->link = n_spr; s->attribut = bl; s->x = x; }
static void nome(const Era *e, s16 q)   // q = quadro do crescimento (2 por pedaco); as letras aparecem no fim
{
    static const u8 meio[2] = { 4, 6 }; s16 i, v = e->baixo ? 1 : -1; u16 a = TILE_ATTR(PAL2, 1, e->baixo, 0); const u16 *t = e->texto;     // letras 0 a 6 = blocos 78 a 84 do SNES
    if (q < 0) return; if (q >= e->n * 2 + 2) { q = e->n * 2 + 1; if (e == &relogio_eras[era]) for (i = *t++; i; i--, t += 3) poe(t[0], 0, TILE_ATTR(PAL2, 1, 0, 0) | letra(t[1]), t[2]); }
    for (i = 0; i < 2 && q >= i * 2; i++) poe(e->y + v * 8 * i, 0, a | letra(q == i * 2 ? 0 : 1), e->x - 8 * i);
    if (q >= 4) poe(e->y + v * 16, 0, a | letra(q > 7 ? 3 : q - 4), e->x - 16);
    for (i = 3; i < e->n && q >= 8 + (i - 3) * 2; i++) { s16 r = q - 8 - (i - 3) * 2; poe(e->y + v * 16, 0, a | letra(r > 1 && i < e->n - 1 ? 5 : r ? meio[1] : meio[0]), e->x - 16 + 8 * (i - 2)); }
}
static void passo(void)                 // um quadro da TV: controle, ponteiro, nomes, cores
{
    u16 i, j, n; const u16 *m = relogio_mostrador, *c; const u8 *p; if (pronto || (u16)vtimer == ult) return; ult = vtimer; relogio_t = ult - t0;
    j = le_controle(); n = j & ~joy_v; joy_v = j;
    if (!saida) {
        if (luz < 16) luz++; else if (!estado) {
            if (n & (BUTTON_A | BUTTON_C)) saida = 1; else if (n & (BUTTON_B | BUTTON_START)) saida = 2;
            else if (j & (BUTTON_RIGHT | BUTTON_LEFT)) { s16 d = j & BUTTON_RIGHT ? 1 : -1, k = era; do k += d; while (k >= 0 && k < 7 && !(livres >> k & 1)); if (k >= 0 && k < 7) { velha = era; era = k; estado = 1; } }
        }
    } else if (luz) luz--;
    if (estado == 1) { if (pos == relogio_eras[era].pos) { estado = 2; passo_ = 0; } else pos += pos < relogio_eras[era].pos ? 1 : -1; }
    else if (estado == 2 && ++passo_ > relogio_eras[era].n * 2 + 2 && passo_ > relogio_eras[velha].n * 2 + 2) estado = 0;
    if (luz != luz_v) { luz_v = luz; cor_v = 0xFFFF; for (i = 0; i < 32; i++) cor[16 + i] = apaga(relogio_pal[i]); }
    if (!(relogio_t & 15)) cor_v = 0xFFFF;
    n = ((relogio_t + 18) >> 3) % 7; if (n != giro_v || cor_v == 0xFFFF) { giro_v = n; for (i = 0; i < 7; i++) { cor[25 + n] = apaga(relogio_pal[9 + i]); if (++n == 7) n = 0; } muda_cor = TRUE; }      // o aro do mostrador: 7 cores que andam uma casa a cada 8 quadros, como no SNES
    if (estado == 2 || estado_v != estado || era_v != era || pos != pos_v) {      // so refaz a lista de sprites quando algo se mexeu
    muda = TRUE; estado_v = estado; era_v = era; n_spr = 0;
    if (estado == 2) { nome(&relogio_eras[velha], relogio_eras[velha].n * 2 + 1 - passo_); nome(&relogio_eras[era], passo_); } else nome(&relogio_eras[estado ? velha : era], estado ? relogio_eras[velha].n * 2 + 1 : 99);
    if (estado == 1) { const u16 *t = relogio_eras[velha].texto; for (i = *t++; i; i--, t += 3) poe(t[0], 0, TILE_ATTR(PAL2, 1, 0, 0) | letra(t[1]), t[2]); }
    p = relogio_pont + relogio_pontp[pos]; if (pos != pos_v) { pos_v = pos; vez ^= 1; ponteiro_pinta(pont, p + 3, p[2]); pinta = TRUE; }
    for (i = 0; i < 4; i++) poe(p[1] + 128 + (i >> 1) * 24, 10, TILE_ATTR(PAL2, 1, 0, 0) | (B_PONT + vez * 36 + i * 9), p[0] + 128 + (i & 1) * 24);
    for (i = *m++; i; i--, m += 4) poe(m[0], m[1] >> 8, TILE_ATTR(PAL1, 1, 0, 0) | (B_SPR + m[2]), m[3]);
    spr[n_spr - 1].link = 0; }
    if (cor_v == 0xFFFF) { cor_v = 0; muda_cor = TRUE;
    i = (relogio_t >> 4) % (relogio_cores[0] * 2 - 2); if (i >= relogio_cores[0]) i = relogio_cores[0] * 2 - 2 - i; c = relogio_cores + 1 + i * 16;      // as cores vao e voltam
    for (i = 0; i < 16; i++) cor[i] = apaga(*c++); }
    pronto = TRUE;
}
static volatile u16 gatilho;
static inline void manda(const void *de, u32 para, u16 n)        // copia direta, sem as contas de DMA_doDma: aqui cada linha do intervalo conta.  para: comando do video; a ultima palavra sai da RAM
{
    vu16 *const c = (vu16 *)0xC00004; u32 a = (u32)de >> 1; *(vu32 *)c = 0x93009400 | (u32)(n & 255) << 16 | n >> 8; *(vu32 *)c = 0x95009600 | (a & 255) << 16 | (a >> 8 & 255); *c = 0x9700 | (a >> 16 & 127);
    *c = para >> 16; gatilho = para; *c = gatilho;
}
#define VIDEO(e) (0x40000080 | (u32)((e) & 0x3FFF) << 16 | (e) >> 14)
static void intervalo(void)            // tudo o que vai para o video.  Uma imagem nova a cada 3 quadros da TV (4 ou 5 enquanto o ponteiro anda)
{
    u16 n = PARTE, v; vu16 *const c = (vu16 *)0xC00004;
    Z80_enableBusProtection(); *c = 0x8F02;
    if (pronto) {
        if (muda_cor) { manda(cor, 0xC0000080, 48); muda_cor = FALSE; n -= 80; }
        if (muda) { manda(spr, VIDEO(0xD000), n_spr * 4); muda = FALSE; n -= 320; }
        if (pinta) { manda(pont, VIDEO((B_PONT + vez * 36) * 32), 576); pinta = FALSE; n -= 640; }
        pronto = FALSE;
    }
    if (enviadas < IMAGEM + 224) {
        u16 m = relogio_prontas * COLUNAS * 16 - enviadas; if (enviadas < IMAGEM) { if (m > n) m = n; if (m) { manda(desenho + enviadas * 2, VIDEO((B_FUNDO + (tela ^ 1) * FILEIRAS * COLUNAS) * 32 + enviadas * 2), m); enviadas += m; n -= m; } }
        if (enviadas == IMAGEM && n >= 224) { *c = 0x8F04; manda(rolagem, VIDEO((tela ? 0xD400 : 0xD800) + 2), 224); *c = 0x8F02; enviadas = IMAGEM + 224; tela ^= 1; relogio_imagens++; *c = tela ? 0x8D36 : 0x8D35; }
    }
    relogio_rola = tela * FILEIRAS * 8; relogio_conta = relogio_rola; *c = 0x8F00; *(vu32 *)c = 0x40020010; *(vu16 *)0xC00000 = relogio_rola; Z80_disableBusProtection(); v = *(vu8 *)0xC00008; if (v < 224) v += 256; if (v > relogio_fim) relogio_fim = v;      // daqui ao fim da tela so a interrupcao de linha escreve no video: cada fileira do desenho ocupa 2 linhas
}
u16 cena_relogio(u16 agora, u16 abertas)       // epoca em que a nave esta (0 a 6) e quais da para escolher (bits); devolve a escolhida ou 0xFFFF
{
    u16 i = 0, y, l[COLUNAS];
    bancada_tela(); VDP_setHilightShadow(TRUE); VDP_setScrollingMode(HSCROLL_LINE, VSCROLL_PLANE); for (i = 0; i < 64; i++) PAL_setColor(i, 0);
    DMA_doVRamFill(0xC000, 0x3000, 0, 1); DMA_waitCompletion(); DMA_doVRamFill(0, 32, 0, 1); DMA_waitCompletion(); VDP_setAutoInc(2);
    for (y = 0; y < FILEIRAS * 2; y++) { for (i = 0; i < COLUNAS; i++) l[i] = B_FUNDO + y * COLUNAS + i; DMA_doDma(DMA_VRAM, l, VDP_BG_B + y * 128, COLUNAS, 2); }      // prioridade baixa: o fundo fica na sombra (degraus de cor com metade do tamanho); mostrador, nomes e ponteiro tem prioridade
    DMA_doDma(DMA_VRAM, (void *)relogio_blocos, B_SPR * 32, (relogio_letras[0] + relogio_letras[1]) * 16, 2);
    era = velha = agora; livres = abertas; estado = saida = luz = vez = tela = 0; enviadas = IMAGEM + 224; relogio_prontas = FILEIRAS; pinta = pronto = FALSE; pos = relogio_eras[era].pos; pos_v = 0xFFFF; joy_v = 0xFFFF; luz_v = estado_v = era_v = giro_v = 0xFFFF; muda = muda_cor = FALSE; relogio_imagens = relogio_fim = 0; relogio_era = agora;
    SYS_disableInts(); t0 = ult = vtimer; hintCaller.addr = relogio_linha; SYS_setVIntCallback(intervalo); VDP_setHIntCounter(0); VDP_setHInterrupt(TRUE); SYS_enableInts();
    while (!saida || luz) {
        passo(); relogio_era = era;
        if (enviadas == IMAGEM + 224) { relogio_prontas = 0; enviadas = 0; i = ((u16)vtimer - t0 + relogio_letras[2] + 36 + ADIANTE) >> 1; }      // a imagem do momento em que ela vai aparecer
        if ((y = relogio_prontas) < FILEIRAS) { relogio_desenha(desenho + y * COLUNAS * 32, rolagem + y * 16, (i + y * 8) & 127, y * 8); relogio_prontas = y + 1; }
    }
    SYS_disableInts(); VDP_setHInterrupt(FALSE); SYS_setVIntCallback(NULL); SYS_setHIntCallback(NULL); VDP_setAutoInc(2); VDP_setHScrollTableAddress(0xD400); SYS_enableInts(); return saida == 1 ? era : 0xFFFF;
}

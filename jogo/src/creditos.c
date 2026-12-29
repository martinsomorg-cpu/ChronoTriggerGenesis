// tamanho:
#pragma GCC optimize ("Os", "no-tree-loop-distribute-patterns")
// O texto dos creditos por cima da cena, nos finais: comandos 29, 2A, 2B, 2C, 2F, 32 e E6 (camada 3). No SNES e a camada 3, um mapa de 64 linhas de 32 letras de 8 x 8 (duas telas: a segunda embaixo da primeira ou, sem o bit 7 do comando 29, a direita dela); aqui, sprites de
// ate 32 x 8, com as letras nos lugares de memoria de video das letras da caixa de fala. Com a caixa aberta (a mae fala por baixo dos creditos na cena 2), elas passam para um pedaco
// cedido pelos personagens, o mesmo que os efeitos dos golpes usam (objetos.c).
// O SNES chega a guardar 41 linhas e mostrar 22: so as que estao na tela ganham pecas (o pior caso dos 37 roteiros, na 270: 58 sprites e 204 pecas).
#include "jogo.h"
extern u32 menu_texto[];                    // fala.c: a memoria das letras da caixa
extern const u8 cred_texto[], cred_blocos; extern const u16 cred_bloco[]; extern const u32 cred_letras[5][32][8];
#define PECAS 255                           // no lugar das falas; a ultima peca de la e o preto da cortina (cortina.c)
#define CEDIDAS 96                          // com a caixa aberta: um bloco saindo e outro entrando (cena 2: 68)
#define MAX_L 20                            // letras numa linha (creditos.py confere)
typedef struct { u16 t; u8 col, n, cor : 4, posta : 4, u[MAX_L / 4]; } Linha;       // onde esta no texto, coluna, letras, cores, onde estao as pecas (0 nao tem, 1 no lugar das falas, 2 no cedido) e a primeira peca de cada sprite
typedef struct {
    Linha l[64];
    s16 x, y; s8 dx, dy, ax, ay; u8 conta, col, lin, pede, cor, vez; u16 pos, perdidas;       // perdidas: o que nao coube (os testes leem: tem de ser 0)
    u8 usa[2][32]; u16 cedido; u8 prox[2], larga, falta;             // um bit por peca
} Creditos;
static Creditos *C;                         // no monte, so enquanto a cena mostra creditos
u8 creditos_on;

static u8 ve(const u8 *usa, u16 p) { return usa[p >> 3] >> (p & 7) & 1; }
static void tira(Linha *l)                  // devolve as pecas
{
    u8 i, k, w;
    if (!l->posta) return;
    for (i = 0; i * 4 < l->n; i++) { w = min(4, l->n - i * 4); if (l->u[i] < PECAS) for (k = 0; k < w; k++) { const u8 p = l->u[i] + k; C->usa[l->posta - 1][p >> 3] &= ~(1 << (p & 7)); } }
    l->posta = 0;
}
static u16 base_de(u8 onde) { return onde ? C->cedido : TILE_TEXTO; }
static u8 reserva_pecas(u8 onde, u8 w)            // w pecas seguidas: procura do ultimo lugar para a frente e da uma volta; 255 = nao ha agora
{
    u8 *const usa = C->usa[onde]; const u16 fim = onde ? CEDIDAS : PECAS; u16 u = C->prox[onde]; u8 k, volta = 0;
    for (;; u += k + 1)
    {
        if (u + w > fim) { if (volta) return 255; volta = 1; u = 0; }
        for (k = 0; k < w && !ve(usa, u + k); k++);
        if (k == w) break;
    }
    for (k = 0; k < w; k++) usa[(u + k) >> 3] |= 1 << ((u + k) & 7);
    C->prox[onde] = u + w; return u;
}
static void manda(const Linha *l, u8 i, u8 w)       // letra por letra, direto do cartucho
{
    const u8 *s = cred_texto + l->t + i * 4; u8 k; const u16 p = base_de(l->posta - 1) + l->u[i];
    for (k = 0; k < w; k++) DMA_queueDma(DMA_VRAM, (void *)cred_letras[l->cor][s[k]], (p + k) * 32, 16, 2);
}
static void poe(Linha *l)                   // reserva as pecas da linha e manda as letras
{
    const u8 onde = fala_estado ? 1 : 0, *s = cred_texto + l->t; u8 i, k, w;
    u32 *const d = menu_texto + 1024 + (C->vez++ & 3) * 256, *q = d; const u32 *a;
    if (onde) { if (C->cedido == 0xFFFF && (C->cedido = objetos_tile_efeito(CEDIDAS)) == 0xFFFF) C->cedido = 0xFFFE; if (C->cedido == 0xFFFE) { C->perdidas++; return; } }       // FFFE: ja pediu e nao ha
    else for (i = 0; i < l->n; i++) { a = cred_letras[l->cor][s[i]]; for (k = 8; k; k--) *q++ = *a++; }       // sem fala, a memoria das letras dela esta livre: a linha vai em copias de 4 letras
    memset(l->u, 255, sizeof(l->u)); l->posta = onde + 1;
    for (i = 0; i * 4 < l->n; i++)
    {
        w = min(4, l->n - i * 4); l->u[i] = reserva_pecas(onde, w);
        if (l->u[i] == 255) C->falta = TRUE; else if (onde) manda(l, i, w); else DMA_queueDma(DMA_VRAM, d + i * 32, (TILE_TEXTO + l->u[i]) * 32, w * 16, 2);
    }
}
static void completa(void)                  // a tela quase cheia deixa buracos pequenos: o pedaco que nao coube tenta de novo a cada quadro, ainda fora da tela
{
    u8 r, i; C->falta = FALSE;
    for (r = 0; r < 64; r++)
    {
        Linha *l = &C->l[r];
        if (l->posta) for (i = 0; i * 4 < l->n; i++) if (l->u[i] == 255) { const u8 w = min(4, l->n - i * 4); if ((l->u[i] = reserva_pecas(l->posta - 1, w)) == 255) C->falta = TRUE; else manda(l, i, w); }
    }
}
void creditos_comeca(u8 b)                  // 29: carrega as letras e acha o bloco (C0:3E84). O bit 7 escolhe como as duas telas do mapa se juntam (Field_Unk0BE9 -> BG3SC)
{
    const bool larga = !(b & 0x80);
    b &= 0x7F; if (!creditos_on) C = MEM_alloc(sizeof(Creditos)); if (!C) return;       // sem memoria: a cena segue sem o texto
    memset(C, 0, sizeof(Creditos)); C->cedido = 0xFFFF; C->larga = larga; C->pos = cred_bloco[b < cred_blocos ? b : 0]; creditos_on = TRUE; aplica_brilho();
}
void creditos_fim(void) { if (creditos_on) { MEM_free(C); C = NULL; creditos_on = FALSE; aplica_brilho(); } }
void creditos_limpa(u8 metade) { u8 r; if (creditos_on) for (r = 0; r < 32; r++) { Linha *l = &C->l[r + metade * 32]; tira(l); l->n = 0; } }       // 2A: linhas 0 a 31; 2B: 32 a 63
void creditos_lugar(u8 x, u8 y) { if (creditos_on) { C->ax = C->ay = 0; C->x = x * 8; C->y = y * 8; } }              // 2C
void creditos_linha(u8 col, u8 lin) { if (creditos_on) { C->col = col; C->lin = lin; } }                             // 2F
void creditos_escreve(void) { if (creditos_on) C->pede = TRUE; }                                                     // 32
void creditos_cor(u8 v) { if (creditos_on) C->cor = min(v, 4); }
void creditos_desliza(s8 x, s8 y, u8 camadas, u8 quadros) { if (creditos_on) { if (camadas & 4) { C->dx = x; C->dy = y; } C->conta = quadros; } }      // E6

static void escreve(void)                   // uma linha por quadro, ate o fim do bloco (Field_ServiceUnk54)
{
    const u8 *t = cred_texto + C->pos, col = C->col & 31; u8 n = 0, de = 0, ate = 0; Linha *l = &C->l[C->lin & 63];
    while (t[n] < 0xFE) { if (t[n]) { if (!ate) de = n; ate = n + 1; } n++; }
    tira(l); if (col + ate > 32) ate = 32 - col;
    l->n = ate > de ? min(ate - de, MAX_L) : 0; l->t = C->pos + de; l->col = col + de; l->cor = C->cor;
    C->pos += n + 1; C->lin++; if (t[n] == 0xFF) { C->pede = FALSE; C->lin++; }
}
static s16 anda(s8 *a, s8 d)                // 1/16 de ponto: C0:91AC guarda o resto com o sinal
{
    const s8 v = *a + d; const s16 p = v < 0 ? -((-(s16)v) >> 4) : v >> 4;
    *a = v - p * 16; return p;
}
static s16 altura(u8 r) { s16 y; if (C->larga) { y = ((r & 31) * 8 - C->y) & 255; return y > 232 ? y - 256 : y; } y = (r * 8 - C->y) & 511; return y > 488 ? y - 512 : y; }
static u16 lado(const Linha *l, u8 r) { return C->larga ? (l->col * 8 + (r & 32) * 8 - C->x) & 511 : (l->col * 8 - C->x) & 255; }
static bool a_vista(const Linha *l, u8 r, u8 m)     // na tela ou a m pontos dela
{
    const s16 y = altura(r); u16 x;
    if (y >= 212 + m || y <= -8 - m) return FALSE;
    if (!C->larga) return TRUE;
    x = lado(l, r); return x < 256 + m || x + l->n * 8 > 512 - m;
}
void creditos_quadro(void)                  // uma vez por passo do jogo
{
    u8 r, n = 0;
    if (!creditos_on) return;
    C->x += anda(&C->ax, C->dx); C->y += anda(&C->ay, C->dy);
    if (C->conta && !--C->conta) C->dx = C->dy = 0;
    if (C->pede) escreve();
    // Uma passada so pelas 64 linhas, com a altura somada de 8 em 8: eram tres, e cada uma refazia a conta da altura (40 linhas de TV por passo, medido em 29/12/2026)
    Linha *l = C->l; u8 novas[2], q = 0; u16 y = C->larga ? -C->y & 255 : -C->y & 511; const u16 volta = C->larga ? 255 : 511;
    for (r = 0; r < 64; r++, l++, y = (y + 8) & volta)
    {
        if (!l->n && !l->posta) continue;
        if (l->posta) { if (((y >= 212 + 14 && y <= volta + 1 - 8 - 14) || C->larga) && !a_vista(l, r, 14)) tira(l); if (l->posta) continue; }
        if (q < 2 && l->n && !(y >= 212 + 10 && y <= volta + 1 - 8 - 10) && a_vista(l, r, 10)) novas[q++] = r;
    }
    if (C->falta && !(vtimer & 7)) completa();
    if (fala_estado) for (r = 0; r < 64 && n < 2; r++) { Linha *l = &C->l[r]; if (l->posta == 1) { tira(l); poe(l); n++; } }       // a caixa vai usar o lugar: as copias e os sprites trocam no mesmo quadro
    for (r = 0; r < q && n < 2; r++, n++) poe(&C->l[novas[r]]);
}
u16 creditos_sprites(u16 n)
{
    u8 r, i;
    if (!creditos_on) return n;
    const Linha *l = C->l; const u16 volta = C->larga ? 511 : 255;
    for (r = 0; r < 64; r++, l++)
    {
        s16 y; u16 x;
        if (!l->posta) continue;
        y = altura(r); if (y >= 212 || y <= -8) continue;
        x = lado(l, r);
        for (i = 0; i * 4 < l->n; i++, x += 32)
        {
            const s16 z = x & volta; const u8 w = min(4, l->n - i * 4) - 1; const u16 t = TILE_ATTR_FULL(PAL3, 1, 0, 0, (l->posta == 2 ? C->cedido : TILE_TEXTO) + l->u[i]);
            if (l->u[i] == 255) { C->perdidas++; continue; }
            if (z < 256) { if (n < 63) { VDP_setSpriteFull(n, z, y, w << 2, t, n + 1); n++; } else C->perdidas++; }
            if (z > volta - 31) { if (n < 63) { VDP_setSpriteFull(n, z - volta - 1, y, w << 2, t, n + 1); n++; } else C->perdidas++; }
        }
    }
    return n;
}

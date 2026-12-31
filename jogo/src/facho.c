// Janela de cor do SNES: a cor do F1 somada so dentro de uma forma, por cima de tudo. FE = quatro pontos que andam em linha reta (fachos de luz); FF 97 = circulo que cresce, FF 98 = encolhe.
// No Mega Drive: sprites na frente de tudo, com a ultima cor da paleta 1 (o conversor a deixa livre, cena_grande.facho). Forca cheia = cor chapada; menos = malha de pontos.
// Uma faixa de 32 linhas por vez: as duas bordas com pecas proprias, o miolo com uma peca cheia de 32x32. Tudo cabe em 64 lugares da memoria de video.
#include "jogo.h"
#define TILE0 576                           // cena_grande.teto: os 64 ultimos lugares do cenario
#define CHEIOS 16                           // um bloco cheio de 32x32
#define LUGARES 64
#define MAX_S 28
static struct {
    s16 p[8], v[8];                         // X e Y de cada ponto, x 256, e o passo
    u8 modo, conta, sujo, tom, raio, raio_max, n;      // modo: 0 nada, 1 quatro pontos, 2 circulo crescendo, 3 encolhendo, 4 parado, 5 e 6 eclipse
    struct {u8 x, y, tam, t;} s[MAX_S];
} F;
#include "janela_cenas.h"
#include "luz_presa.h"
#define TILE_LUZ 544                        // cena_grande.teto: 96 lugares nas cenas com luz
extern bool cortina_janela(u8 x0, u8 y0, u8 x1, u8 y1); extern void cortina_desde(u16 n);
extern u16 *rola_temp(u16 n);
// Montar o facho leva mais de meio quadro de TV, e a imagem anterior pode estar pronta esperando o intervalo: sem olhar no meio da conta ela perdia a vez (era a perda da 321 e da 494)
#define VEZ { if (pendente) copia_se_der(16); }
#define JANELA (facho_on == 3 && F.modo == 1)
u8 facho_on;                                // 1: a tinta (F1) so vale dentro da forma; 2 e 3: disco escuro do eclipse, sem nada com a tinta

void facho_limpa(void) { facho_on = F.modo = F.n = 0; }
void facho_refaz(void) { if (F.modo == 10) F.sujo = 6; if (facho_on) F.sujo = 1, F.tom = 255; }       // a memoria de video foi usada por outra tela
static void liga(u8 modo) { F.modo = modo; F.sujo = 1; if (!facho_on) { facho_on = brilho < 15 ? 4 : TRUE; F.tom = 255; F.n = 0; aplica_brilho(); } }

void facho_pontos(const u8 *a)              // FE quadros, X0 de, X0 ate, Y0 de, Y0 ate, X1... (C0:3F26)
{
    const u8 q = *a++; u8 i;
    for (i = 0; i < 8; i++, a += 2) { F.p[i] = a[0] << 8; F.v[i] = q ? (((s32)a[1] - a[0]) << 8) / q : 0; }
    for (i = 0; COM_JANELA[i] != 0xFFFF; i++) if (COM_JANELA[i] == cena_atual) { if (!facho_on) { facho_on = 3; F.tom = 255; F.n = 0; } F.modo = 1; F.conta = q; F.sujo = 1; aplica_brilho(); return; }
    F.conta = q; liga(1);
}
static const u16 COM_DISCO[] = {76, 77, 78, 96, 151, 254, 308, 332, 334, 363, 414, 419, 420, 421, 423, 65535};
#define DISCO (F.modo >= 7 && F.modo < 10)                 // FF 90: 7 cresce, 8 encolhe, 9 parado
bool facho_disco(u8 x, u8 y, u8 r)          // FF 90 numa cena sem portal: TRUE = e dele. r 0: FF 91
{
    u8 i;
    if (!r) { if (DISCO) F.modo = 8; return DISCO; }
    for (i = 0; COM_DISCO[i] != cena_atual; i++) if (COM_DISCO[i] == 0xFFFF) return FALSE;
    F.p[0] = x << 8; F.p[1] = y << 8; F.raio = 0; F.raio_max = min(r, 64); liga(7); return TRUE;
}
u8 facho_no_disco(void) { return DISCO; }
u8 facho_cena_disco(void) { u8 i; for (i = 0; COM_DISCO[i] != 0xFFFF; i++) if (COM_DISCO[i] == cena_atual) return TRUE; return FALSE; }
static void sprite(s16 x, u8 y, u8 col, u8 lin, u8 t);
static void janela(void)                    // o retangulo de fora a fora dos quatro pontos
{
    u8 x0 = 255, y0 = 255, x1 = 0, y1 = 0, i; s16 a, b, x; u16 y; bool dir;
    for (i = 0; i < 8; i += 2) { const u8 px = (u16)F.p[i] >> 8, py = (u16)F.p[i + 1] >> 8; x0 = min(x0, px); x1 = max(x1, px); y0 = min(y0, py); y1 = max(y1, py); }
    dir = cortina_janela(x0, y0, x1, y1); if (x1 <= x0) return;
    if (dir) { a = 0; b = x0; } else { a = x1 + 1; b = 256; }                              // o lado todo de sprites
    const u16 fim = (y1 | 3) + 1;            // o plano muda de 4 em 4 linhas da tela, e os sprites saem uma linha acima
    for (y = y0 & ~3; y <= fim; y += 32)
    {
        const u8 lin = min(4, (u8)(((fim - y) >> 3) + 1));
        if (dir) for (x = b - 32; x > a - 32; x -= 32) sprite(x, y, 4, lin, 0); else for (x = a; x < b; x += 32) sprite(x, y, 4, lin, 0);
        if (dir ? (x1 + 1) & 15 : x0 & 15) sprite(dir ? x1 + 1 : x0 - 16, y, 2, lin, 0);   // o que falta ate o passo de 16 pontos do plano
    }
}
void facho_circulo(u8 x, u8 y, u8 r) { F.p[0] = x << 8; F.p[1] = y << 8; F.raio = 0; F.raio_max = r; liga(2); }
// O eclipse do Death Peak (C0:2514 e C0:2589). FF 99 (cena 265): a camada 3, um disco escuro que o E6 empurra devagar por cima do sol, so aparece dentro de um circulo; FF 9A (429): o mesmo circulo, preto, na
// frente de tudo. Nos dois o ceu (camada 2) pula para a metade de baixo do mapa dele (rola.c, solta_salta). [CERTO: WinFx_Fixed*, Map_Unk1D8DFixed a 1D91Fixed, e o disco medido no mapa: centro 71,5 x 455,5, raio 39]
void facho_eclipse(bool cheio)
{
    F.p[0] = (143 - 2 * 29) * 8; F.p[1] = (911 - 2 * 448) * 8; F.v[0] = F.v[1] = 0; F.conta = 0; F.modo = cheio ? 6 : 5; F.sujo = 1; F.tom = 255; F.n = 0;
    facho_on = cheio ? 3 : 2; solta_salta(256); aplica_brilho();
}
void facho_empurra(s8 x, s8 y, u8 quadros) { if (F.modo == 5) { F.v[0] = -x; F.v[1] = -y; F.conta = quadros; } }     // E6 na camada 3
void facho_encolhe(void) { if (F.modo) F.modo = 3; }
void facho_apaga(void) { facho_limpa(); pinta_tela(0, 0); }        // FF 9C e o fim do circulo que encolhe: a cor da conta tambem volta a zero (C0:238A)

static const u32 malha[5][4] = {{0, 0, 0, 0}, {0xF000F000, 0, 0x00F000F0, 0}, {0xF0F0F0F0, 0x0F0F0F0F, 0xF0F0F0F0, 0x0F0F0F0F}, {0xFFF0FFF0, 0xFFFFFFFF, 0xF0FFF0FF, 0xFFFFFFFF}, {0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF}};

static void disco(u8 *a, u8 *b, s16 cx, s16 cy, u8 r, bool corta)       // corta: fica so o que tambem esta dentro do que ja havia
{
    s16 w = r, d; u8 i;
    for (d = 0; d <= r; d++)
    {
        while (w && (u16)(w * w) + (u16)(d * d) > (u16)(r * r)) w--;
        for (i = 0; i < 2; i++) { const s16 l = i ? cy - d : cy + d; if (l >= 0 && l < 224) { const u8 e = max(cx - w, 0), f = min(cx + w, 255); a[l] = corta ? max(a[l], e) : e; b[l] = corta ? min(b[l], f) : f; } }
    }
}
static __attribute__((optimize("O2"), noinline)) void contorno(u8 *a, u8 *b)          // em cada linha, do ponto mais a esquerda ao mais a direita (C3, WinFx_BuildQuad; o circulo: WinFx_BuildCircle)
{
    u16 y; u8 i;
    memset(a, 255, 224); memset(b, 0, 224);
    if (F.modo == 5) { disco(a, b, (F.p[0] + 8) >> 4, (F.p[1] + 8) >> 4, 39, FALSE); disco(a, b, 124, 6, 41, TRUE); return; }      // a lua, so dentro do circulo do sol
    if (F.modo == 6) { disco(a, b, 124, 6, 39, FALSE); return; }
    if (F.modo != 1)
    {
        const u8 r = F.raio; const s16 cx = (u16)F.p[0] >> 8, cy = (u16)F.p[1] >> 8; const u16 r2 = r * r; s16 w = r, d;
        for (d = 0; d <= r; d++)
        {
            while (w && (u16)(w * w) + (u16)(d * d) > r2) w--;
            for (i = d < (r >> 1) - (r & 1) ? 0 : 1; i < 2; i++) { const s16 l = i ? cy - d : cy + d; if (l >= 0 && l < 224) { a[l] = max(cx - w, 0); b[l] = min(cx + w, 255); } }
        }
        return;
    }
    for (i = 0; i < 4; i++)
    {
        const u8 j = i * 2, k = (j + 2) & 7; u8 x0 = (u16)F.p[j] >> 8, y0 = (u16)F.p[j + 1] >> 8, x1 = (u16)F.p[k] >> 8, y1 = (u16)F.p[k + 1] >> 8; s16 passo; u16 x; const u16 fim = 223;
        if (y0 > y1) { u8 t = x0; x0 = x1; x1 = t; t = y0; y0 = y1; y1 = t; }
        if (y0 == y1) { if (y0 < 224) { a[y0] = min(a[y0], min(x0, x1)); b[y0] = max(b[y0], max(x0, x1)); } continue; }
        passo = (((s32)x1 - x0) << 7) / (y1 - y0);          // x 128: a diferenca de 255 cabe em 16 bits
        x = (x0 << 7) | 63;
        {
            u32 z = (u32)x << 9; const u32 p = (u32)(s32)passo << 9; u8 *pa = a + y0, *pb = b + y0; u16 n = min(y1, fim + 1) > y0 ? min(y1, fim + 1) - y0 : 0;       // x >> 7 fica na metade de cima: sem deslocar
            while (n)
            {
                u16 k = min(n, 64); n -= k; VEZ
                for (; k; k--, z += p) { const u8 v = z >> 16; if (v < *pa) *pa = v; pa++; if (v > *pb) *pb = v; pb++; }
            }
            if (y1 <= fim) { a[y1] = min(a[y1], x1); b[y1] = max(b[y1], x1); }
        }
    }
    for (y = 0; y < 224 && a[y] > b[y]; y++) ;                  // a primeira e a ultima linha ficam vazias (C3:0EFA)
    if (y < 224) { a[y] = 255; b[y] = 0; for (y = 223; y && a[y] > b[y]; y--) ; a[y] = 255; b[y] = 0; }
}

// As pecas de um pedaco de borda, coluna por coluna: as mascaras saem de tabela
static const u32 DE_LA[8] = {0xFFFFFFFF, 0x0FFFFFFF, 0x00FFFFFF, 0x000FFFFF, 0x0000FFFF, 0x00000FFF, 0x000000FF, 0x0000000F}, ATE_LA[8] = {0xF0000000, 0xFF000000, 0xFFF00000, 0xFFFF0000, 0xFFFFF000, 0xFFFFFF00, 0xFFFFFFF0, 0xFFFFFFFF};
// Cada fatia de 8 linhas: ate onde vao as bordas nela (l0 a l1 a esquerda, r0 a r1 a direita) e quantas linhas tem forma. A peca toda vazia ou toda cheia sai de uma vez: so a que a borda corta vai linha por linha
typedef struct {u8 l0, l1, r0, r1, tem, n;} Fatia;
static __attribute__((optimize("O2"), noinline)) u32 *borda(u32 *d, const u8 *a, const u8 *b, const Fatia *f0, s16 x, u8 col, u8 lin, const u32 *m)
{
    const u32 m0 = m[0], m1 = m[1], m2 = m[2], m3 = m[3];
    for (; col--; x += 8)
    {
        const Fatia *f = f0; const u8 *pa = a, *pb = b; u8 k;
        for (k = lin; k--; f++, pa += 8, pb += 8)
        {
            if (!f->tem || f->l0 > x + 7 || f->r1 < x) { *d++ = 0; *d++ = 0; *d++ = 0; *d++ = 0; *d++ = 0; *d++ = 0; *d++ = 0; *d++ = 0; continue; }
            const bool esq = f->l1 > x, dir = f->r0 < x + 7;
            if (f->tem == 8 && !(esq && dir))
            {
                u8 l;
                if (!esq && !dir) { *d++ = m0; *d++ = m1; *d++ = m2; *d++ = m3; *d++ = m0; *d++ = m1; *d++ = m2; *d++ = m3; continue; }
                if (esq) for (l = 0; l < 8; l++) { const s16 e = pa[l] - x; *d++ = e <= 0 ? m[l & 3] : e > 7 ? 0 : m[l & 3] & DE_LA[e]; }
                else for (l = 0; l < 8; l++) { const s16 e = pb[l] - x; *d++ = e >= 7 ? m[l & 3] : e < 0 ? 0 : m[l & 3] & ATE_LA[e]; }
                continue;
            }
            u8 l;
            for (l = 0; l < f->n; l++)
            {
                const s16 i = pa[l], j = pb[l], e = i - x, g = j - x;     // de e ate g, dentro desta coluna de 8 pontos
                u32 v = 0;
                if (e <= 7 && g >= 0 && i <= j) { v = m[l & 3]; if (e > 0) v &= DE_LA[e]; if (g < 7) v &= ATE_LA[g]; }
                *d++ = v;
            }
            for (; l < 8; l++) *d++ = 0;
        }
    }
    return d;
}
typedef struct {u8 l0, wl, wr, alt, lin, fina, estreito; s16 x, zr;} Pedaco;
static bool pedaco(Pedaco *p, const Fatia *f, s16 y, s16 y1, u8 h)            // as medidas de um pedaco de h linhas; FALSE: nao tem forma nele
{
    u8 l0 = 255, l1 = 0, r0 = 255, r1 = 0, k; const u8 alt = min(h, y1 - y + 1), lin = (alt + 7) >> 3; s16 x;
    for (k = lin; k--; f++) if (f->tem) { l0 = min(l0, f->l0); l1 = max(l1, f->l1); r0 = min(r0, f->r0); r1 = max(r1, f->r1); }
    if (l0 > r1) return FALSE;
    l0 &= ~1; p->wl = ((l1 - l0) >> 3) + 1; x = l0 + (p->wl << 3);
    if (x + 8 > r0) { p->wl = ((r1 - l0) >> 3) + 1; p->wr = 0; p->zr = x; }     // estreito: as duas bordas na mesma peca
    else { p->zr = x + ((r0 + 1 - x) & ~7); p->wr = r1 < p->zr ? 0 : ((r1 - p->zr) >> 3) + 1; }
    p->fina = (alt >> 3) < lin || lin == 1 ? 4 : 0;                             // a fileira que nao enche os 8 pontos tem peca propria
    p->l0 = l0; p->x = x; p->alt = alt; p->lin = lin; p->estreito = x + 8 > r0;
    return TRUE;
}
static const u8 PASSO[4] = {32, 16, 8, 16};          // as bordas nao cabem: pedacos mais baixos, que acompanham melhor a linha inclinada; o ultimo aceita degraus
static __attribute__((optimize("O2"), noinline)) u8 escolhe(const Fatia *fat, s16 y_ini, s16 y1)                          // o primeiro passo em que tudo cabe, sem desenhar nada (antes desenhava, jogava fora e recomecava: ate 5 quadros de TV na 494)
{
    u8 q; Pedaco p; s16 y;
    for (q = 0; q < 3; q++)
    {
        const u8 h = PASSO[q]; const Fatia *f = fat; u8 t = CHEIOS, n = 0;
        for (y = y_ini; y <= y1; y += h, f += h >> 3)
        {
            if (!pedaco(&p, f, y, y1, h)) continue;
            if (t + (p.wl + p.wr) * p.lin + p.fina > LUGARES) break;
            t += (p.wl + p.wr) * p.lin; n += (p.wl + 3) >> 2;
            if (!p.wr && p.estreito) continue;
            n += (p.wr + 3) >> 2;
            if (p.x >= p.zr) continue;
            n += ((u8)((p.zr - p.x + 31) >> 5)) * (p.lin == 1 || !p.fina ? 1 : 2); t += p.fina;
        }
        if (y <= y1) continue;
        return n >= MAX_S ? 3 : q;
    }
    return 3;
}
static void sprite(s16 x, u8 y, u8 col, u8 lin, u8 t)
{
    if (F.n >= MAX_S) return;
    F.s[F.n].x = x; F.s[F.n].y = y; F.s[F.n].tam = (col - 1) << 2 | (lin - 1); F.s[F.n++].t = t;
}
static u32 *disco_monta(u32 *d)             // os blocos do quarto de baixo, a direita: 0 junto do centro, 1 ao lado, 2 embaixo, 3 o canto (r ate 64); so os que a borda corta tem pecas
{
    const u8 r = F.raio, cx = (u16)F.p[0] >> 8, cy = (u16)F.p[1] >> 8, n = r > 32 ? 4 : 1; u8 meia[64], b, i, c, l, t = CHEIOS; s16 w = r;
    for (i = 0; i < 64; i++) { if (i > r) { meia[i] = 0; continue; } while (w && (u16)(w * w) + (u16)(i * i) > (u16)(r * r)) w--; meia[i] = w; }
    for (b = 0; b < n; b++)
    {
        const u8 x0 = b & 1 ? 32 : 0, *m = meia + (b & 2 ? 32 : 0); u8 k = 0;
        if (m[0] <= x0) continue;
        if (m[31] < x0 + 32)
        {
            for (c = 0; c < 4; c++) for (l = 0; l < 32; l++) { const s16 f = m[l] - x0 - (c << 3); *d++ = f <= 0 ? 0 : f > 7 ? 0xFFFFFFFFUL : 0xFFFFFFFFUL << ((8 - f) << 2); }
            k = t; t += 16;
        }
        for (i = 0; i < 4 && F.n < MAX_S; i++)                                      // i: bit 0 = lado esquerdo, bit 1 = metade de cima
        {
            const s16 x = i & 1 ? cx - x0 - 32 : cx + x0, y = i & 2 ? cy - (b & 2 ? 64 : 32) : cy + (b & 2 ? 32 : 0);
            if (x <= -32 || x > 255 || y <= -32 || y > 223) continue;
            F.s[F.n].x = x; F.s[F.n].y = y; F.s[F.n].tam = 15 | i << 4 | (x < 0) << 6 | (y < 0) << 7; F.s[F.n++].t = k;
        }
    }
    return d;
}
static __attribute__((optimize("O2"), noinline)) u8 monta(void)                       // FALSE: nao houve memoria neste quadro; tenta no outro
{
    const u8 forca = tinta_agora(); const u8 tom = F.modo > 4 || JANELA ? 4 : !(forca & 31) ? 0 : (forca & 31) < 10 ? 1 : (forca & 31) < 18 ? 2 : (forca & 31) < 26 ? 3 : 4;
    u8 *a, *b; u32 *base, *d; s16 y, y1; u8 t = CHEIOS; const u32 *m;
    if (!F.sujo && tom == F.tom) return TRUE;
    // Montar o facho leva ate metade do quadro. Numa cena que esta perdendo quadros (89, 90, 494) ele muda de forma um quadro sim, outro nao, e todo o resto anda liso; antes a imagem inteira caia pela metade
    {
        static u16 atr0; static u8 pesado, vez;
        if (atrasos != atr0) { atr0 = atrasos; pesado = 90; } else if (pesado) pesado--;
        if (pesado && tom == F.tom && (vez ^= 1)) return TRUE;
    }
    if (!(a = (u8 *)rola_temp(224 + (LUGARES - CHEIOS) * 16 + 256))) return FALSE;
    b = a + 224; base = (u32 *)(b + 224); m = malha[tom];
    if (tom != F.tom) { u16 i; for (i = 0; i < 128; i++) base[i] = m[i & 3]; DMA_queueDma(DMA_VRAM, base, TILE0 * 32, 256, 2); base += 128; F.tom = tom; }
    if (JANELA) { F.sujo = 0; F.n = 0; janela(); return TRUE; }
    if (DISCO) { F.sujo = 0; F.n = 0; d = disco_monta(base); if (d != base) DMA_queueDma(DMA_VRAM, base, (TILE0 + CHEIOS) * 32, (d - base) << 1, 2); return TRUE; }
    F.sujo = 0; F.n = 0; contorno(a, b); d = base;
    for (y = 0; y < 224 && a[y] > b[y]; y++) ;
    for (y1 = 223; y1 > y && a[y1] > b[y1]; y1--) ;
    const s16 y_ini = y & ~1; const u8 n_fat = y > y1 ? 0 : (y1 - y_ini + 8) >> 3; Fatia fat[29], *f; u8 h, tenta;
    {
        const u8 *pa = a + y_ini, *pb = b + y_ini; s16 falta = y1 - y_ini + 1;
        for (f = fat; f < fat + n_fat; f++, falta -= 8)
        {
            u8 l0 = 255, l1 = 0, r0 = 255, r1 = 0, tem = 0, l;
            if (!(falta & 56)) VEZ
            f->n = min(8, falta);
            for (l = f->n; l; l--) { const u8 i = *pa++, j = *pb++; if (i > j) continue; tem++; if (i < l0) l0 = i; if (i > l1) l1 = i; if (j < r0) r0 = j; if (j > r1) r1 = j; }
            f->l0 = l0; f->l1 = l1; f->r0 = r0; f->r1 = r1; f->tem = tem;
        }
    }
    VEZ tenta = escolhe(fat, y_ini, y1); h = PASSO[tenta];
    for (y = y_ini, f = fat; y <= y1; y += h, f += h >> 3)
    {
        Pedaco p; s16 l, x; u8 lin, cheias;
        if (!pedaco(&p, f, y, y1, h)) continue;
        lin = p.lin; cheias = lin == 1 ? 0 : p.alt >> 3;
        if (t + (p.wl + p.wr) * lin + p.fina > LUGARES)                                    // nao cabe nem assim: contorno em degraus de 8 pontos com a peca cheia
        {
            for (l = 0; l < lin; l++) { const u8 k = min(y + l * 8 + 4, y1); s16 c; for (c = a[k] & ~1; c < b[k]; c += 32) sprite(c, y + l * 8, min(4, ((b[k] - c) >> 3) + 1), 1, 0); }
            continue;
        }
        VEZ d = borda(d, a + y, b + y, f, p.l0, p.wl, lin, m);
        for (l = 0; l < p.wl; l += 4) { const u8 c = min(4, p.wl - l); sprite(p.l0 + l * 8, y, c, lin, t); t += c * lin; }
        if (!p.wr && p.estreito) continue;
        VEZ d = borda(d, a + y, b + y, f, p.zr, p.wr, lin, m);
        for (l = 0; l < p.wr; l += 4) { const u8 c = min(4, p.wr - l); sprite(p.zr + l * 8, y, c, lin, t); t += c * lin; }
        if (p.x >= p.zr) continue;
        for (x = p.x; x < p.zr; x += 32) { const u8 c = min(4, (p.zr - x) >> 3); if (cheias) sprite(x, y, c, cheias, 0); if (p.fina) sprite(x, y + cheias * 8, c, 1, t); }
        if (p.fina) { for (l = 0; l < 32; l++) { const u8 k = cheias * 8 + (l & 7); *d++ = k < p.alt && a[y + k] <= b[y + k] ? m[l & 3] : 0; } t += 4; }
    }
    if (d != base) DMA_queueDma(DMA_VRAM, base, (TILE0 + CHEIOS) * 32, (d - base) << 1, 2);
    return TRUE;
}

u8 facho_prende(void)                    // montar a tabela do FE custa uma linha de tela por linha de altura, e o SNES so roda roteiro enquanto sobra tempo no quadro (C0:5A46): facho de umas 120 linhas,
{                                           // ou menos em cena cheia, para todos eles ate acabar [CERTO: medido no SNES em 21 cenas e 13 alturas, 27/12:; a 80 depende disso]
    u8 i, y0 = 255, y1 = 0;
    if (facho_on && F.modo == 1 && F.conta)
    {
        for (i = 1; i < 8; i += 2) { const u8 y = (u16)F.p[i] >> 8; y0 = min(y0, y); y1 = max(y1, y); }
        if (y1 - y0 + n_obj >= 126) { F.raio = 255; return 1; }
    }
    if (F.raio != 255 || (facho_on && F.modo != 1)) return 0;
    F.raio = 0; return 2;                   // acabou de soltar: o relogio de cada um seguiu contando na espera, e ele roda duas vezes seguidas (C0:59D9)
}
void facho_passo(void)                      // um passo dele, sem desenhar
{
    u8 i;
    if (!facho_on) return;
    if (F.modo == 1 && F.conta) { F.conta--; for (i = 0; i < 8; i++) F.p[i] += F.v[i]; F.sujo = 1; }
    else if (F.modo == 5)
    {
        const s16 x = (F.p[0] + 8) >> 4, y = (F.p[1] + 8) >> 4;
        F.p[0] += F.v[0]; F.p[1] += F.v[1]; if (F.conta && !--F.conta) F.v[0] = F.v[1] = 0;
        if ((F.p[0] + 8) >> 4 != x || (F.p[1] + 8) >> 4 != y) F.sujo = 1;
    }
    else if (F.modo == 7) { if (F.raio < F.raio_max) { F.raio++; F.sujo = 1; } else F.modo = 9; }
    else if (F.modo == 8) { if (F.raio) { F.raio--; F.sujo = 1; } else { facho_limpa(); aplica_brilho(); } }
    else if (F.modo == 2) { if (F.raio < F.raio_max) { F.raio++; F.sujo = 1; } else F.modo = 4; }
    else if (F.modo == 3) { if (F.raio) { F.raio--; F.sujo = 1; } else facho_apaga(); }
}
// A luz presa a tela das 392 a 394: um octogono de sombra no meio, montado com um quarto espelhado (luz_presa.py)
static void luz_quadro(void)
{
    u8 i;
    if (!F.modo) for (i = 0; LUZ_CENAS[i] != 0xFFFF; i++) if (LUZ_CENAS[i] == cena_atual) { F.modo = 10; F.sujo = 6; }
    if (F.modo == 10 && F.sujo && DMA_queueDma(DMA_VRAM, (void *)(luz_pontos + (F.sujo - 1) * 128), (TILE_LUZ + (F.sujo - 1) * 16) * 32, 256, 2)) F.sujo--;      // 16 lugares por quadro
}
u16 luz_sprites(u16 n)
{
    u16 *p = (u16 *)&vdpSpriteCache[n]; u8 i, k;
    if (F.modo != 10 || F.sujo) return n;
    for (i = 0; i < 8; i++) for (k = 0; k < 4 && n < 64; k++)
    {
        const u8 x = LUZ_PECAS[i][0], y = LUZ_PECAS[i][1];
        *p++ = (k & 2 ? 127 - 32 - y : 127 + y) + 0x80; *p++ = 15 << 8 | ++n; *p++ = TILE_ATTR_FULL(PAL3, TRUE, k >> 1, k & 1, TILE_LUZ + (i < 3 ? 0 : (i - 2) * 16)); *p++ = (k & 1 ? 128 - 32 - x : 128 + x) + 0x80;
    }
    return n;
}
void facho_quadro(void) { luz_quadro(); if (facho_on == 4 && brilho == 15) { facho_on = TRUE; aplica_brilho(); } if (facho_on && monta()) facho_passo(); }       // uma vez por quadro (C0:2409): desenha, depois anda

static u16 facho_poe(u16 n)
{
    u16 *p = (u16 *)&vdpSpriteCache[n]; u8 i;
    if (JANELA) cortina_desde(n);
    if (!facho_on || DISCO || facho_on == 4 || !F.tom || F.tom == 255) return n;
    for (i = 0; i < F.n && n < 64; i++) { *p++ = F.s[i].y + 0x80 - 1; *p++ = F.s[i].tam << 8 | ++n; *p++ = TILE_ATTR_FULL(PAL1, TRUE, 0, 0, TILE0 + F.s[i].t); *p++ = F.s[i].x + 0x80; }
    return n;
}
// FE e FF 97 depois da gente na lista (atras dela); o eclipse (5 e 6) e a janela da 87 na frente
u16 facho_sprites(u16 n) { return F.modo <= 4 && !JANELA ? n : facho_poe(n); }
static u16 facho_disco_sprites(u16 n);
u16 facho_atras(u16 n) { return F.modo <= 4 && !JANELA ? facho_poe(n) : facho_disco_sprites(n); }
static u16 facho_disco_sprites(u16 n)                      // o disco do FF 90: depois da gente na lista, para ela ficar por cima
{
    u16 *p = (u16 *)&vdpSpriteCache[n]; u8 i;
    if (!DISCO || !facho_on || facho_on == 4 || F.tom == 255) return n;
    for (i = 0; i < F.n && n < 64; i++) { const u8 q = F.s[i].tam; *p++ = F.s[i].y + 0x80 - 1 - (q & 0x80 ? 256 : 0); *p++ = (q & 15) << 8 | ++n; *p++ = TILE_ATTR_FULL(PAL1, TRUE, q >> 5 & 1, q >> 4 & 1, TILE0 + F.s[i].t); *p++ = F.s[i].x + 0x80 - (q & 0x40 ? 256 : 0); }
    return n;
}

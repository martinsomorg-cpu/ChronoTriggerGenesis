#include "jogo.h"
#include "golpe_dados.h"
#include "regras.h"
#include "fita_dados.h"
#include "efeito_tela.h"
// A camada 3 dos golpes (cristal do Ice, aneis do Hypno Wave, raios, chamas). No SNES ela soma por cima de tudo; aqui ela fica no plano da frente.
// Enquanto o golpe carrega, o cenario do plano da frente passa para o de tras (onde ha dos dois, fica o da frente, que era o que se via) e os desenhos
// do efeito entram nos lugares de cenario que a janela nao usa: a camera nao anda na luta. No fim o mapa e refeito, duas fileiras por quadro.
#pragma GCC optimize("O2")
#include "eras.h"
#define CEL 33
#define FIL 28
#define ALTO 0x8000
#define F_GRUPOS 44                         // grupos de 4 desenhos para cada uma das duas vezes de uma forma
#define F_LINHAS 14                         // fileiras de uma forma feitas por quadro
// A forma nova se desenha na metade do plano que esta fora da tela (o plano tem 64 celulas de largura) e aparece inteira de uma vez, quando a rolagem troca de metade.
#define VOLTA(v) ((((v) + 256) & 511) - 256)
typedef struct { u32 claro[FIL]; u8 base[64], usado[20]; FxTela *f; GC3 reg; u32 fil; s16 x, y; u8 k, n, pag, cor[2], pal[2], ks[2][4], c0, c1, tremeu, alx, aly, grande, chao[3]; FxForma lista[FX_FORMAS], posta[FX_FORMAS]; u32 fila[2]; u8 fgr[2], lado, fag, fn, fk, fpal, fvez, flin, forma, fxor, fusado, faixa[4], ex[2], opaca, padrao, terc, terc_k, banho, fsomb, junta_, pn, pj, dup, limpa, cini; s8 nx, ny, pcx, pcy; u16 terc_cor; } C3;      // claro: celulas em cor normal (as outras estao em sombra); fil, c0, c1: o que esta desenhado
extern void *rola_rascunho(void); extern s16 rola_canto(u8 y); extern void rola_toma(u16 l), rola_fileira(u8 k, u16 *a, u16 *b), rola_rolagem(s16 *v); 
enum {C3_NADA, C3_VE, C3_LUGAR, C3_ARRUMA, C3_JUNTA, C3_CORES, C3_CARGA, C3_PRONTA, C3_DEVOLVE, C3_SEM};      // SEM: so o tremor
static u8 fase;
#define COR(i) (q->cini != 0xFF ? q->cini : q->f->cor[i])
#define CORTA 8                              // junta_: a pagina so aparece dentro da forma, cortada ponto a ponto
_Static_assert(sizeof(C3) <= 392, "o rascunho da rolagem nao chega");
extern s16 rola_solta_d(u8 y); extern void rola_solta_prende(u8 *usado), rola_solta_larga(void);
#define CB(y) (rola_canto(y) + rola_solta_d(y))      // onde o canto da janela cai no plano de tras (a camada solta tem o mapa dela)
#define Q ((C3 *)rola_rascunho())
bool sombra_ligada(void); extern u8 cena_na_sombra; void cor_livre(u8 k, u16 c); extern u8 pal_min; u16 cor_da_cena(u16 c); u32 estado_da_cena(void);

static void manda(u16 plano, s16 c, s16 l, const u16 *d, u16 n)       // n celulas a partir da coluna c, com a volta do plano
{
    const u16 onde = plano + ((l & 31) << 7), a = 64 - (c & 63);
    DMA_queueDma(DMA_VRAM, (void *)d, onde + ((c & 63) << 1), n > a ? a : n, 2);
    if (n > a) DMA_queueDma(DMA_VRAM, (void *)(d + a), onde, n - a, 2);
}
// 90 do efeito de tela: o mosaico do SNES, que o Mega nao tem. Com blocos de 8 ou de 16 pontos cada celula vira uma peca de uma cor so (a do canto dela); os tamanhos
// 2 a 7 pediriam refazer os desenhos todos a cada 4 quadros, e a imagem fica como esta. giros: 0 = o tamanho na tela, 1 = a proxima fileira + 1.
// O plano de tras de uma camada solta (ceu, agua, parede ao longe) nao segue o mapa da cena: le o que esta na tela, e rola_solta_refaz devolve
__attribute__((section(".gcc_except_table.tela_c"), noinline)) bool c3_fileira(u8 l)                       // a fileira l da janela volta a ser a da cena nos dois planos
{
    u16 *a = DMA_allocateTemp(CEL), *b = DMA_allocateTemp(CEL); if (!a || !b) return FALSE;
    rola_fileira(l, a, b); if (luta_pede[2] & 1) era_fileira(l, a, b);
    manda(VDP_BG_A, rola_canto(0), rola_canto(1) + l, a, CEL); if (!cena->rola->solta) manda(VDP_BG_B, rola_canto(0), rola_canto(1) + l, b, CEL);
    return TRUE;
}
static void mosaico_cor(u16 *d, u8 n, u8 g, u16 tile)
{
    vu32 *const ctrl = (vu32 *)0xC00004; vu16 *const dado = (vu16 *)0xC00000; u8 c;
    for (c = 0; c < n; c++)
    {
        const u16 w = d[c]; u16 x = 0;
        if (g == 2 && c & 1) { d[c] = d[c - 1]; continue; }
        if (w & 0x7FF) { u16 sr; SEM_CORTE(sr); *ctrl = VDP_READ_VRAM_ADDR((u32)(((w & 0x7FF) << 5) + (w & 0x1000 ? 28 : 0) + (w & 0x800 ? 2 : 0))); x = *dado; COM_CORTE(sr); x = w & 0x800 ? x & 15 : x >> 12; }
        d[c] = x ? (w & 0xE000) | (tile + x) : 0;
    }
}
void fx_mosaico(FxTela *f)
{
    extern void rola_solta_refaz(void); const bool solto = cena->rola && cena->rola->solta; u8 g = f->raio_c4 > 10 ? 2 : f->raio_c4 > 4 ? 1 : 0; u16 n;
    if (solto && g == 1 && f->giros[0] == 2) g = 2;         // de 16 para 8 o desenho de antes ja nao esta la: a camada solta espera a volta
    if (g != f->giros[0])
    {
        if (!f->giros[0] && g) { u32 *t = DMA_allocateTemp(16 * 16); if (!t) return; for (n = 0; n < 128; n++) t[n] = (n >> 3) * 0x11111111UL; DMA_queueDma(DMA_VRAM, t, f->tile * 32, 256, 2); }
        if (!g && solto) rola_solta_refaz();
        f->giros[0] = g; f->giros[1] = 1;
    }
    for (n = 0; n < (solto && g ? 4 : 7) && f->giros[1]; n++)
    {
        const u8 k = f->giros[1] - 1, q = g == 2 ? k & ~1 : k; u16 *a = DMA_allocateTemp(CEL), *b = DMA_allocateTemp(solto ? 64 : CEL);
        if (!a || !b) return;
        rola_fileira(q, a, b); if (g) mosaico_cor(a, CEL, g, f->tile);
        manda(VDP_BG_A, rola_canto(0), rola_canto(1) + k, a, CEL);
        if (!solto) { if (g) mosaico_cor(b, CEL, g, f->tile); manda(VDP_BG_B, rola_canto(0), rola_canto(1) + k, b, CEL); }
        else if (g)
        {
            u8 c; vu16 *const dado = (vu16 *)0xC00000;
            VDP_setAutoInc(2);
            for (c = 0; c < 64; ) { u16 sr; SEM_CORTE(sr); *(vu32 *)0xC00004 = VDP_READ_VRAM_ADDR((u32)(VDP_BG_B + (q << 7) + (c << 1))); do b[c] = *dado; while (++c & 7); COM_CORTE(sr); }
            mosaico_cor(b, 64, g, f->tile); DMA_queueDma(DMA_VRAM, b, VDP_BG_B + (k << 7), 64, 2);
        }
        f->giros[1] = k + 1 < (solto ? 32 : 29) ? k + 2 : 0;
    }
}
static u8 misto, andou, gx, gy, esconde; static s16 parou_x, parou_y;      // gx, gy: quantos pontos a grade do cenario esta para a esquerda e para cima do canto da tela
bool c3_limpa(void);
static u8 rolou;                            // a rolagem deste quadro ja foi pedida
static u8 onda_liga;                        // 1: a tabela por linha ja foi para o video; 2: e ele ja a usa
static bool ondula(const s16 *v)            // 8F: cada linha do plano com o seu desvio, como a tabela por linha do SNES
{
    const FxTela *f = Q->f; s16 *t, *d, m[112]; u16 i; u8 a = f->onda_ang; const u8 modo = f->onda_quem & 3;
    if (!f->onda_quem || !f->onda_amp || !(d = t = (s16 *)DMA_allocateTemp(448))) return FALSE;
    if (modo == 1) for (i = 0; i < 112; i++) m[i] = i & 16 ? f->onda_amp : -(s16)f->onda_amp;
    else for (i = 0; i < 112; i++, a += modo ? 1 : f->onda_quem & 15) if (i >= 64 && !modo) m[i] = m[i - 64]; else m[i] = -(s16)(muls(seno[a], f->onda_amp) >> 7);
    {
        const u32 base = (u32)(u16)v[0] << 16 | (u16)v[1]; const bool na = f->onda_quem & 0x80, nb = f->onda_quem & 0x60; u32 *l = (u32 *)d;
        for (i = 0; i < 112; i++, l += 2)
        {
            u32 p = base; if (na) p = (u32)(u16)(v[0] + m[i]) << 16 | (u16)p; if (nb) p = (p & 0xFFFF0000) | (u16)(v[1] + m[i]);
            l[0] = l[1] = p;                // a onda do 8F se repete a cada 128 linhas
        }
    }
    DMA_queueDma(DMA_VRAM, t, VDP_HSCROLL_TABLE, 448, 2);
    if (onda_liga == 1) { onda_liga = 2; VDP_setScrollingMode(HSCROLL_LINE, VSCROLL_PLANE); } else if (!onda_liga) onda_liga = 1;
    return TRUE;
}
static void rolagem_(bool efeito_)
{
    rolou = 1;
    s16 *v = (s16 *)DMA_allocateTemp(4); if (!v) return;
    rola_rolagem(v);
    if (efeito_ && misto && !andou && (!Q->junta_ || (!gx && gy < 2))) { if (Q->lado) v[0] += 256; }      // parado: na grade do cenario
    else if (efeito_) { v[0] = (Q->x & 7) - (rola_canto(0) << 3) + (Q->lado ? 256 : 0); v[2] = (rola_canto(1) << 3) - (Q->y & 7); }
    v[0] -= treme_x; v[1] -= treme_x; v[2] += treme_y; v[3] += treme_y;
    if (efeito_ && ondula(v)) ;
    else { if (onda_liga == 2) { VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_PLANE); } onda_liga = 0; DMA_queueDma(DMA_VRAM, v, VDP_HSCROLL_TABLE, 2, 2); }
    DMA_queueDma(DMA_VSRAM, v + 2, 0, 2, 2);
}
void conta_sombra(void)              // quanto do cenario esta na sombra do video: 4 fileiras de amostra (tela.c, aplica_brilho)
{
    extern u8 cena_na_sombra; u16 a[CEL], b[CEL]; u8 k, c, sim = 0, nao = 0, outras = 0, topo = 0;
    rola_fileira(3, a, b); for (c = 0; c < CEL; c++) if ((a[c] | b[c]) & 0x7FF && (a[c] | b[c]) & ALTO) topo++;       // o ceu claro la em cima (261) nao pode descer pela metade
    for (k = 8; k < 26; k += 5) { rola_fileira(k, a, b); for (c = 0; c < CEL; c++) if ((a[c] | b[c]) & 0x7FF) { if ((a[c] | b[c]) & ALTO) nao++; else { sim++; if ((a[c] & 0x7FF ? a[c] : b[c]) & 0x4000) outras++; } } }
    cena_na_sombra = sim >> 1 > nao ? (outras > sim >> 3 ? 2 : 1) | (nao <= sim >> 3 && topo < CEL / 2 ? 4 : 0) : 0;        // mais de dois tercos; 4: quase toda (tela.c, CLARAO_CEDO); 2: e parte dela nas paletas dos bonecos, que nao podem descer pela metade
}
void c3_comeca(FxTela *f, u8 n, s16 x, s16 y)         // x, y: o alvo, na tela
{
    C3 *q;
    if (cena->rola) conta_sombra();
    if (!cena->rola) { cedo_luta = 0, fase = C3_NADA; if (n != 0xFF && gd_c3_de[n] != 0xFF) fx_falta = 0x300 | n; return; }
    q = Q;
    if (n == 0xFF || (gd_c3_de[n] == 0xFF && !gd_fx_forma[n])) { if (!fase) { memset(q, 0, sizeof(*q)); fase = C3_SEM; } return; }
    memset(q, 0, sizeof(*q)); q->f = f; if (gd_c3_de[n] != 0xFF) q->reg = gd_c3_reg[gd_c3_de[n]];
    q->padrao = n == gd_fx_padrao[0];
    if (gd_fx_forma[n]) { q->forma = 1; q->fila[1] = 0xFFFFFFFF; f->formas.lista = q->lista; }
    { extern u8 fx_cor_abre(u8 n); q->cini = gd_c3_de[n] != 0xFF && q->forma ? fx_cor_abre(n) : 0xFF; }
    if (gd_c3_de[n] != 0xFF) q->opaca = fx_abre_chapada(n);
    q->pn = q->pj = 0xFF; q->junta_ = n == 0x02 || n == 0x22 || n == 0x48 ? 1 : n == 0x63 || n == 0x6D ? 2 : 0; if (q->junta_ && q->reg.n <= 100) q->junta_ |= 4; if (q->forma && (n == 0x31 || n == 0x17)) q->junta_ = CORTA;       // a forma e o desenho aparecem na mesma hora: os dois saem juntos de forma_passo
    cedo_luta = 1; if (cena->rola->solta) rola_solta_prende(q->usado);
    q->pag = 0xFF; q->usado[0] |= 1; q->alx = x < 8 ? 1 : x > 240 ? 30 : x >> 3; q->aly = y < 40 ? 5 : y > 208 ? 26 : y >> 3; fase = C3_VE; esconde = 0;
}
static void fileira(u8 k, u16 *a, u16 *b)   // o que se ve nas duas camadas; a camada solta (o ceu ou a agua) nao segue o mapa: vale o que esta na tela agora
{
    u8 c; rola_fileira(k, a, b);
    if (cena->rola->solta)
        for (c = 0; c < CEL; c++) { u16 sr; SEM_CORTE(sr); *(vu32 *)0xC00004 = VDP_READ_VRAM_ADDR((u32)(VDP_BG_B + (((CB(1) + k) & 31) << 7) + (((CB(0) + c) & 63) << 1))); b[c] = *(vu16 *)0xC00000; COM_CORTE(sr); }
}
#define USADO(g) (q->usado[(g) >> 3] >> ((g) & 7) & 1)       // grupos de 4 desenhos; ate a juncao, 'claro' guarda quais dos 640 a janela usa
#define MARCA(g) q->usado[(g) >> 3] |= 1 << ((g) & 7)
// Se ainda falta lugar, o cenario que a janela de luta cobre fica de fora enquanto dura o golpe (esconde: 1 = janela em cima, 2 = embaixo); no fim ele volta antes do resto
extern vu16 caixa_on, caixa_off;
static bool coberta(u8 k) { const s16 l = (k << 3) - 1; return esconde && l >= caixa_on && l + 8 <= caixa_off; }
static void olha(C3 *q)                     // antes de mexer: quais desenhos a janela usa e quantas celulas tem as duas camadas
{
    u16 a[CEL], b[CEL], d = q->fn, ua = 0, ub = 0; u8 c, *const bm = (u8 *)q->claro;
    if (!q->k) for (c = 0; c < 160; c++) if (USADO(c)) bm[c >> 1] |= c & 1 ? 0xF0 : 15;        // os da camada solta nao podem mudar de lugar
    if (coberta(q->k)) { q->k++; return; }
    fileira(q->k++, a, b);
    for (c = 0; c < CEL; c++)
    {
        const u16 v = a[c] & 0x7FF, w = b[c] & 0x7FF;
        if (v < 640) { MARCA(v >> 2); bm[v >> 3] |= 1 << (v & 7); }
        if (w < 640) { MARCA(w >> 2); bm[w >> 3] |= 1 << (w & 7); }
        if (v && w && (v != ua || w != ub)) { d++; ua = v; ub = w; }
    }
    q->fn = min(d, 255);
}
#define SEM_CORTE(s) asm volatile("move.w %%sr,%0\n ori.w #0x0700,%%sr" : "=d" (s) : : "cc")
#define COM_CORTE(s) asm volatile("move.w %0,%%sr" : : "d" (s) : "cc")
static void le_desenho(u16 x, u32 *d)       // como aparece na tela (ja virado). De 8 em 8 bytes: o corte da janela de luta nao pode esperar
{
    u32 *p = d, c = VDP_READ_VRAM_ADDR((u32)(u16)((x & 0x7FF) << 5)); u16 sr, i;
    for (i = 4; i; i--, c += 8UL << 16) { SEM_CORTE(sr); *(vu32 *)0xC00004 = c; *p++ = *(vu32 *)0xC00000; *p++ = *(vu32 *)0xC00000; COM_CORTE(sr); }
    if (x & 0x800)
    {
        const u32 m = 0x0F0F0F0F; p = d; i = 7;
        asm volatile("1: move.l (%0),%%d0\n ror.w #8,%%d0\n swap %%d0\n ror.w #8,%%d0\n move.l %%d0,%%d1\n and.l %2,%%d1\n lsl.l #4,%%d1\n lsr.l #4,%%d0\n and.l %2,%%d0\n or.l %%d1,%%d0\n move.l %%d0,(%0)+\n dbra %1,1b" : "+a" (p), "+d" (i) : "d" (m) : "d0", "d1", "cc", "memory");
    }
    if (x & 0x1000) for (i = 0; i < 4; i++) { const u32 v = d[i]; d[i] = d[7 - i]; d[7 - i] = v; }
}
static void funde(u8 *d, const u8 *o, const u8 *t)      // o desenho o, nas cores da tabela t, nos pontos vazios de d
{
    u16 n = 31;
    asm volatile("moveq #0,%%d0\n moveq #15,%%d2\n1: move.b (%1)+,%%d0\n beq.s 2f\n move.w %%d0,%%d1\n lsr.w #4,%%d1\n and.w %%d2,%%d0\n move.b (%3,%%d1.w),%%d1\n lsl.b #4,%%d1\n move.b (%3,%%d0.w),%%d0\n and.b %%d2,%%d0\n or.b %%d1,%%d0\n or.b %%d0,(%0)+\n dbra %2,1b\n bra.s 3f\n2: addq.l #1,%0\n dbra %2,1b\n3:"
        : "+a" (d), "+a" (o), "+d" (n) : "a" (t) : "d0", "d1", "d2", "cc", "memory");
}
static void poe_desenho(u16 t, const u32 *f)
{
    u8 i; u32 c = VDP_WRITE_VRAM_ADDR((u32)(u16)(t << 5)); u16 sr;
    for (i = 4; i; i--, c += 8UL << 16) { SEM_CORTE(sr); *(vu32 *)0xC00004 = c; *(vu32 *)0xC00000 = *f++; *(vu32 *)0xC00000 = *f++; COM_CORTE(sr); }
}
// O golpe pede grupos de 4 desenhos seguidos. Se faltam, os grupos quase vazios se esvaziam: os desenhos deles vao para as vagas soltas dos outros (sempre ha mais de 100) e a juncao escreve o mapa com os lugares novos.
// A lista de mudancas (ate 64: de, para) mora no proprio video, nos dois primeiros grupos do efeito, que so recebem o desenho deles depois
#define MUDA 64
static void lista_muda(C3 *q, u32 *t, bool poe) { u8 i; for (i = 0; i < MUDA; i += 8) { const u16 l = (q->base[i >> 5] << 2) + (i >> 3 & 3); if (poe) poe_desenho(l, t + i); else if (i < q->fpal) le_desenho(l, t + i); } }
static u8 arruma(C3 *q, s16 e, u8 *ev, u32 *tab)
{
    static const u8 um[16] = {0, 1, 1, 2, 1, 2, 2, 3, 1, 2, 2, 3, 2, 3, 3, 4}; u8 *const bm = (u8 *)q->claro, conta[160]; u8 g, p, n = 0, m = 0, i, j; s16 vagas = 0; u16 l = 4;
    for (g = 0; g < 160; g++) { conta[g] = um[bm[g >> 1] >> (g & 1 ? 4 : 0) & 15]; if (conta[g] && conta[g] < 4) vagas += 4 - conta[g]; }
    for (p = 1; p < 4; p++) for (g = 1; g < 160 && n < e; g++) if (conta[g] == p && m + p <= MUDA && vagas >= 4) { ev[n++] = g; conta[g] = 0; vagas -= 4; m += p; }
    for (i = m = 0; i < n; i++) for (g = ev[i], j = 0; j < 4; j++) if (bm[g >> 1] >> ((g & 1 ? 4 : 0) + j) & 1)
    {
        while (!conta[l >> 2] || bm[l >> 3] >> (l & 7) & 1) l++;
        bm[l >> 3] |= 1 << (l & 7); rola_toma(l); tab[m++] = (u32)(4 * g + j) << 16 | l;
    }
    q->fpal = m; return n;
}
static void muda_lugar(C3 *q)               // copia os desenhos para os lugares novos, alguns por quadro
{
    u32 tab[MUDA], d[8]; u8 v; lista_muda(q, tab, FALSE);
    for (v = 0; v < 12 && q->k < q->fpal && !(v > 3 && TARDE(80)); v++, q->k++) { le_desenho(tab[q->k] >> 16, d); poe_desenho(tab[q->k], d); }
    if (q->k == q->fpal) { q->k = 0; fase = C3_JUNTA; }
}
static __attribute__((noinline)) void traduz(C3 *q, u16 *a, u16 *b)          // as celulas de uma fileira com os lugares novos
{
    u32 tab[MUDA]; u8 sai[20], i, c, p; lista_muda(q, tab, FALSE); memset(sai, 0, 20);
    for (i = 0; i < q->fpal; i++) { const u16 g = tab[i] >> 18; sai[g >> 3] |= 1 << (g & 7); }
    for (p = 0; p < 2; p++, a = b) for (c = 0; c < CEL; c++)
    {
        const u16 t = a[c] & 0x7FF; if (t >= 640 || !(sai[t >> 5] >> (t >> 2 & 7) & 1)) continue;
        for (i = 0; i < q->fpal; i++) if ((u16)(tab[i] >> 16) == t) { a[c] = (a[c] & 0xF800) | (u16)tab[i]; break; }
    }
}
static u32 cheios(u32 x) { x |= x >> 1; x |= x >> 2; x &= 0x11111111; return (x << 4) - x; }       // F onde ha ponto
// de uma paleta para outra: a cor mais perto (4 bits de baixo) e quanto ela erra (4 de cima). Tres trocas guardadas na memoria das formas, que so entram depois, e uma na ponta livre de base
_Static_assert(sizeof(((C3 *)0)->posta) >= 51, "troca_pal guarda 3 x 17 bytes");
static const u8 *troca_pal(C3 *q, u8 de, u8 para, const u8 *fica)       // fica: a que esta em uso nao sai
{
    const u8 n = (q->junta_ & 4 ? q->reg.n * 2 : q->reg.n) <= 46 * 4 ? 4 : 3, k = 0x80 | de << 2 | para; u8 *t, i, z;
    #define GUARDA(i) ((i) == 3 ? q->base + 47 : (u8 *)q->posta + 17 * (i))
    for (i = 0; i < n; i++) if (*GUARDA(i) == k) return GUARDA(i) + 1;
    do { if (q->fk >= n) q->fk = 0; t = GUARDA(q->fk); q->fk++; } while (t + 1 == fica);
    *t++ = k; t[0] = 0;
    {
        static const u8 quadrado[15] = {49, 36, 25, 16, 9, 4, 1, 0, 1, 4, 9, 16, 25, 36, 49}; u8 alvo[45], *a = alvo; const u8 nz = para == 3 ? 13 : 15; const u16 *c = &paleta[para << 4 | 1];
        for (z = nz; z; z--) { const u16 v = *c++; *a++ = (v & 14) >> 1; *a++ = (u8)v >> 5; *a++ = v >> 9 & 7; }
        c = &paleta[de << 4 | 1];
        for (i = 1; i < 16; i++)
        {
            const u16 v = *c++; const u8 *r = quadrado + 7 - ((v & 14) >> 1), *g = quadrado + 7 - ((u8)v >> 5), *b = quadrado + 7 - (v >> 9 & 7); u8 m = 255, falta = nz; a = alvo;
            for (z = nz; z; z--) { u8 d = r[*a++]; d += g[*a++]; d += b[*a++]; if (d < m) { m = d; falta = z; if (!d) break; } }
            m = (m + 1) >> 1; t[i] = min(m, 15) << 4 | (nz + 1 - falta);
        }
    }
    return t;
}
static u16 vaga_fundo(C3 *q)                // um desenho livre, de cima para baixo; 0: acabaram
{
    u8 i;
    if (!(q->n & 3)) { u8 g = q->fag; do { if (g <= q->flin) return 0; g--; } while (q->usado[g >> 3] >> (g & 7) & 1); q->fag = g; q->usado[g >> 3] |= 1 << (g & 7); for (i = 0; i < 4; i++) rola_toma(4 * g + i); }
    return (q->fag << 2) + (q->n++ & 3);
}
static u16 dois_num(C3 *q, u16 x, u16 y)    // a celula x na frente da celula y: um desenho com os dois
{
    u32 f[8], g[8], m[8], tudo = 0xFFFFFFFF, algum = 0, sobra = 0; u8 i, k; const u8 pf = x >> 13 & 3, pg = y >> 13 & 3; u16 t; u8 *F = (u8 *)f, *G = (u8 *)g;
    le_desenho(x, f);
    for (i = 0; i < 8; i++) { const u32 v = m[i] = cheios(f[i]); tudo &= v; algum |= v; }
    if (!~tudo) return x;
    if (!algum) return y;
    le_desenho(y, g);
    for (i = 0; i < 8; i++) sobra |= g[i] &= ~m[i];
    if (!sobra) return x;
    if (!(t = vaga_fundo(q)))               // sem lugar: fica a que cobre mais
    {
        s16 n = 0; for (i = 0; i < 32; i++) { if (F[i] & 0xF0) n++; if (F[i] & 15) n++; if (G[i] & 0xF0) n--; if (G[i] & 15) n--; }
        return n >= 0 ? x : y;
    }
    k = pf;
    if (pf == pg) for (i = 0; i < 8; i++) f[i] |= g[i];
    else                                    // nas cores da frente ou nas de tras: a que erra menos, por metade das linhas
    {
        const u8 *vai = troca_pal(q, pg, pf, NULL), *vem = troca_pal(q, pf, pg, vai); u16 ef = 0, eg = 0; u8 b;
        for (i = 0; i < 32; i += i == 15 ? 1 : 5) { b = F[i]; eg += (vem[b >> 4] & 0xF0) + (vem[b & 15] & 0xF0); b = G[i]; ef += (vai[b >> 4] & 0xF0) + (vai[b & 15] & 0xF0); }       // 8 dos 32 bytes, um por fileira
        if (eg < ef) { funde(G, F, vem); poe_desenho(t, g); return pg << 13 | t; }
        funde(F, G, vai);
    }
    poe_desenho(t, f); return k << 13 | t;
}
static void junta(C3 *q)                    // uma fileira: o que se via nas duas camadas vai todo para a de tras
{
    u16 *a = DMA_allocateTemp(CEL), *b = DMA_allocateTemp(CEL), vx[CEL], vy[CEL], vt[CEL]; u32 cl = 0; u8 c, i, n = 0; const u8 k = q->k;
    if (!a || !b) return;
    if (coberta(k)) { memset(a, 0, CEL * 2); memset(b, 0, CEL * 2); } else fileira(k, a, b);
    if (q->fpal) traduz(q, a, b);
    for (c = 0; c < CEL; c++)
    {
        const u16 x = a[c], y = b[c]; const u16 alto = (x | y) & 0x7FF ? (x | y) & ALTO : ALTO;      // onde nao ha nada (as beiradas), nunca em sombra: no clarao elas clareiam como o resto
        if (x & 0x7FF && y & 0x7FF)
        {
            for (i = 0; i < n; i++) if (vx[i] == x && vy[i] == y) break;
            if (i == n) { vx[n] = x; vy[n] = y; vt[n++] = dois_num(q, x, y) & 0x7FFF; }
            b[c] = vt[i];
        }
        else b[c] = (x & 0x7FF ? x : y) & 0x7FFF;
        a[c] = alto;
        if (alto && c < 32) cl |= 1UL << c;
    }
    q->claro[k] = cl; if (!coberta(k)) misto |= cl == 0xFFFFFFFF ? 1 : !cl ? 2 : 3;
    manda(VDP_BG_A, rola_canto(0), rola_canto(1) + k, a, CEL); manda(VDP_BG_B, CB(0), CB(1) + k, b, CEL);
    q->k++;
}
static void mede(C3 *q)                     // efeito que toma a tela (aneis, ondas) fica atras da gente: no SNES ele soma e deixa ver quem esta ali; um cristal ou um raio fica na frente
{
    u8 i; for (i = 0; i < q->reg.n_pag; i++) { const GC3Pag *p = &gd_c3_pag[q->reg.pag + i]; if (p->w >= 10 && p->h >= 9) q->grande = TRUE; }
}
static void acha_lugar(C3 *q)
{
    u8 g, k = 0, i, quer = min((q->fn + 3) >> 2, 40), lim = 160, livres = 0, ne = 0, ev[64], falta = ((q->junta_ & 4 ? q->reg.n * 2 : q->reg.n) + 3) >> 2; u32 tab[MUDA];
    q->fn = 0; for (g = 1; g < 160; g++) if (!USADO(g)) livres++;
    if (livres > 1 && falta > 2 && livres < falta + quer) ne = arruma(q, min(falta + quer - livres, falta - 2), ev, tab);
    if (livres + ne < falta && q->junta_ & 4) { q->junta_ &= 3; falta = (q->reg.n + 3) >> 2; }        // nao cabem os dois jogos de desenhos do efeito: vai com um
    if (livres + ne < falta && !esconde && caixa_on && caixa_off - caixa_on >= 40)
    {
        esconde = caixa_on < 100 ? 1 : 2; memset(q->claro, 0, sizeof(q->claro)); memset(q->usado, 0, sizeof(q->usado)); q->usado[0] = 1; if (cena->rola->solta) rola_solta_prende(q->usado);
        q->k = q->fpal = 0; fase = C3_VE; return;
    }
    if (livres + ne < falta) { fx_falta = 0x400 | (livres + ne); fase = C3_DEVOLVE; q->k = q->fpal = 0; return; }
    for (g = 1; g < 160 && k < 2 && k < falta; g++) if (!USADO(g)) { MARCA(g); q->base[k++] = g; livres--; }
    for (i = 0; i < ne && k < falta; i++) q->base[k++] = ev[i];
    for (g = 1; g < 160 && k < falta; g++) if (!USADO(g)) { MARCA(g); q->base[k++] = g; livres--; }
    if (q->fpal) lista_muda(q, tab, TRUE);
    k = livres;                             // do que sobrou, o fim da memoria vai para as celulas com as duas camadas; com formas, elas levam a parte maior
    if (q->forma) k = k > 2 * F_GRUPOS + (k >> 2) ? k - 2 * F_GRUPOS : k >> 2;
    for (quer = min(quer, k); quer; quer--) do lim--; while (USADO(lim));
    fase = q->fpal ? C3_ARRUMA : C3_JUNTA; misto = andou = 0; { s16 v[4]; rola_rolagem(v); gx = (-v[0] - (rola_canto(0) << 3)) & 7; gy = (v[2] - (rola_canto(1) << 3)) & 7; } q->k = q->n = 0; q->fag = 160; q->flin = lim; g = 1;
    if (q->forma)                           // o que sobrar, ate 2 x F_GRUPOS, para as bordas das formas
    {
        u8 g0 = g;
        for (k = 0; g < lim && k < 2 * F_GRUPOS; g++) if (!(q->usado[g >> 3] >> (g & 7) & 1)) { for (i = 0; i < 4; i++) rola_toma(4 * g + i); k++; }
        q->fn = k >> 1; if (q->fn < 6) { fx_falta = 0x500 | k; q->forma = 0; q->f->formas.lista = NULL; return; }
        for (g = g0, k = 0; k < 1; g++) if (!(q->usado[g >> 3] >> (g & 7) & 1)) { q->fgr[0] = g; k++; }
        for (k = 1; k <= q->fn; g++) if (!(q->usado[g >> 3] >> (g & 7) & 1)) { q->fgr[1] = g; k++; }          // a segunda metade comeca depois das fn primeiras
    }
}
bool c3_cheia(u8 n, u8 pag) { const GC3 *r = &gd_c3_reg[gd_c3_de[n]]; bool s; u8 a; if (pag >= r->n_pag) return FALSE; a = banco5(1); s = !gd_c3_pag[r->pag + pag].w && gd_c3_pag[r->pag + pag].h; banco5(a); return s; }
bool c3_desenho(u8 n, u8 pag) { const GC3 *r = &gd_c3_reg[gd_c3_de[n]]; const u8 a = banco5(1); const GC3Pag *p = &gd_c3_pag[r->pag + pag]; const bool s = p->w && !(p->x & 0x80); banco5(a); return s; }
static void ve_chao(C3 *q)                 // a cor media do chao em volta do alvo, de 0 a 14 por canal: no SNES a camada 3 soma com ela
{
    vu32 *const ctrl = (vu32 *)0xC00004; vu16 *const dado = (vu16 *)0xC00000; u16 s[3] = {0, 0, 0}; u8 c, l, i, k;
    const u8 lado = q->terc ? 5 : 3;             // aneis cheios: o chao do disco todo, uma celula a cada quatro
    for (l = 0; l < lado; l++) for (c = 0; c < lado; c++)
    {
        s16 lin = q->aly - 2 + l, col = q->alx - 1 + c; u16 w, t[4];
        if (q->junta_ || (q->forma && (q->f->n == 0x16 || q->f->n == 0x1A || q->f->n == 0x4D))) { lin = 5 * l + 5; col = 7 * c + 2; } else if (lado > 3) { lin += 3 * l - 6; col += 3 * c - 7; lin = lin < 0 ? 0 : min(lin, FIL - 1); col = col < 0 ? 0 : min(col, 31); }
        SYS_disableInts();
        *ctrl = VDP_READ_VRAM_ADDR((u32)(VDP_BG_B + (((CB(1) + lin) & 31) << 7) + (((CB(0) + col) & 63) << 1))); w = *dado;
        for (i = 0; i < 4; i++) { *ctrl = VDP_READ_VRAM_ADDR((u32)(((w & 0x7FF) << 5) + 10 * i)); t[i] = *dado; }
        SYS_enableInts();
        const u8 claro = q->claro[lin] >> col & 1 ? 2 : 1;
        for (i = 0; i < 4; i++) for (k = 0; k < 4; k++, t[i] >>= 4) if (t[i] & 15) { const u16 v = paleta[(w >> 13 & 3) << 4 | (t[i] & 15)]; s[0] += (v >> 1 & 7) * claro; s[1] += (v >> 5 & 7) * claro; s[2] += (v >> 9 & 7) * claro; }
    }
    for (i = 0; i < 3; i++) q->chao[i] = divu(s[i] + (lado > 3 ? 200 : 0), lado > 3 ? 400 : q->grande ? 432 : 144);      // o grande cobre chao de todo tipo: pesa pouco
}
static u8 chao_agora(const C3 *q, u8 i)      // o chao do canal i com o clarao ou o escuro deste momento
{
    if (q->terc && !estado_da_cena()) return q->chao[i];
    const u16 c = cor_da_cena((q->chao[0] & 14) | (q->chao[1] & 14) << 4 | (q->chao[2] & 14) << 8);
    return (c >> (4 * i) & 14) + (c >> (4 * i) & 14 ? q->chao[i] & 1 : 0);
}
// As cores que rodam (Hypno Wave) pedem um lugar exato para cada uma das tres: 62, 63 e o da paleta 3 que os bonecos e o cenario menos usam agora
static void conta_uso(u16 *uso, u16 t)
{
    u32 d[8]; const u16 *p = (const u16 *)d; u8 i; le_desenho(t & 0x7FF, d);
    for (i = 0; i < 16; i++) { u16 w = *p++; uso[w & 15]++; w >>= 4; uso[w & 15]++; w >>= 4; uso[w & 15]++; uso[w >> 4]++; }
}
static void acha_terceira(C3 *q)
{
    vu32 *const ctrl = (vu32 *)0xC00004; vu16 *const dado = (vu16 *)0xC00000; u16 uso[16], w[4], ult = 0; u8 i, k, l, c; const u16 sat = VDP_getSpriteListAddress();
    memset(uso, 0, sizeof(uso)); i = 0; l = 0;
    do
    {
        SYS_disableInts(); *ctrl = VDP_READ_VRAM_ADDR((u32)(sat + 8 * i)); for (k = 0; k < 4; k++) w[k] = *dado; SYS_enableInts();
        if ((w[2] >> 13 & 3) == 3 && (w[0] & 0x3FF) >= 128 && (w[0] & 0x3FF) < 352) for (c = ((w[1] >> 10 & 3) + 1) * ((w[1] >> 8 & 3) + 1), k = 0; k < c; k++) conta_uso(uso, w[2] + k);
        i = w[1] & 127;
    } while (i && ++l < 80);
    for (l = 0; l < FIL; l += 2) for (c = 0; c < 32; c += 2)               // do cenario, uma celula de cada quatro
    {
        SYS_disableInts(); *ctrl = VDP_READ_VRAM_ADDR((u32)(VDP_BG_B + (((CB(1) + l) & 31) << 7) + (((CB(0) + c) & 63) << 1))); w[0] = *dado; SYS_enableInts();
        if ((w[0] >> 13 & 3) == 3 && w[0] != ult) { conta_uso(uso, w[0]); conta_uso(uso, w[0]); ult = w[0]; }
    }
    if (q->junta_ & 3)                      // a cor da paleta que o desenho vai usar nao pode sair do lugar
    {
        const u16 a = gd_fx_cor[4 * COR(0) + 1]; u16 men = 0xFFFF;
        for (l = k = 1; l < 14; l++) { const u16 v = paleta[48 + l]; const s16 r = (v & 14) - (a & 14), g = (v >> 4 & 14) - (a >> 4 & 14), b = (v >> 8 & 14) - (a >> 8 & 14); const u16 d = r * r + g * g + b * b; if (d < men) { men = d; k = l; } }
        uso[k] = 0xFFFF;
    }
    for (k = 1, i = 2; i < 14; i++) if (uso[i] < uso[k]) k = i;
    if (uso[k] <= 96) { q->terc = k; q->terc_cor = paleta[48 + k]; }
}
static u16 soma_tom(u8 a, u8 b)               // dois tons de 0 a 14 somados como a tela os mostra: os degraus do Mega nao sao iguais, o primeiro e o mais alto
{
    static const u8 tom[15] = {0, 25, 49, 68, 87, 103, 119, 133, 146, 160, 174, 190, 206, 231, 255}; const u16 s = tom[min(a, 14)] + tom[min(b, 14)]; u8 k = 14;
    while (k && s <= tom[k - 1]) k -= 2;
    return k;
}
#define ESCURA(v) (((v) >> 1 & 7) < 2 && ((v) >> 5 & 7) < 2 && ((v) >> 9 & 7) < 2)
static void cores_(C3 *q)                   // as tres cores de cada conjunto, somadas ao chao: a paleta da cena que menos erra, sem repetir cor; a que some no chao fica furada
{
    u8 i, j, p, c, z, ca[3];
    if (!q->opaca) ve_chao(q);
    { u8 t[3]; for (i = 0; i < 3; i++) t[i] = q->opaca ? 0 : chao_agora(q, i); for (i = 0; i < 3; i++) ca[i] = t[i]; }
    for (i = 0; i < 2; i++)
    {
        const bool exata = !i || COR(0) == COR(1); u8 e0 = 0, e1 = 0, par = 0;      // na paleta 3, as duas mais claras saem exatas (62 e 63)
        const u16 *w = gd_fx_cor + 4 * (q->cor[i] = COR(i)) + 1; u16 melhor = 0xFFFF; s8 a[3][3]; u16 nada[3];
        for (j = 0; j < 3; j++) { const u8 v[3] = {(w[j] >> 1 & 7) * 2, (w[j] >> 5 & 7) * 2, (w[j] >> 9 & 7) * 2}; for (nada[j] = c = 0; c < 3; c++) { a[j][c] = min(v[c] + ca[c], 14); nada[j] += (u16)((a[j][c] - ca[c]) * (a[j][c] - ca[c])); } }
        if (exata) { u8 m0 = 0, m1 = 0; for (j = 0; j < 3; j++) { const u8 l = 3 * (w[j] >> 1 & 7) + 6 * (w[j] >> 5 & 7) + (w[j] >> 9 & 7); if (l > m0) { m1 = m0; e1 = e0; m0 = l; e0 = j + 1; } else if (l > m1) { m1 = l; e1 = j + 1; } } if (q->opaca || (q->grande && !ESCURA(w[0]) && !ESCURA(w[1]) && !ESCURA(w[2])))                                // chapada: as tres aparecem; fica sem lugar proprio a que tem a cor mais parecida na paleta 3
            {
                u16 menos = 0xFFFF; u8 fora = 0;
                for (j = 0; j < 3; j++) for (z = 1; z < 14; z++)
                {
                    const u16 v = paleta[48 + z]; const s8 r = (v & 14) - a[j][0], g = (v >> 4 & 14) - a[j][1], b = (v >> 8 & 14) - a[j][2]; const u16 d = (u16)(r * r) + (u16)(g * g) + (u16)(b * b);
                    if (d < menos) { menos = d; fora = j; }
                }
                if (!q->opaca) for (j = 0; j < 3; j++)
                {
                    const u8 o = j == 2 ? 0 : j + 1; const s8 r = a[j][0] - a[o][0], g = a[j][1] - a[o][1], b = a[j][2] - a[o][2]; const u16 d = (u16)(r * r) + (u16)(g * g) + (u16)(b * b);
                    if (d < menos) { menos = d; fora = o; par = j + 1; }
                }
                if (!q->f->n) fora = 2;                       // as bolas da Antipode 3: o miolo enche a tela e tem de sair na cor certa; a da paleta fica com a beira
                if (q->f->n == 0x41) fora = 0;                // o sapo do arco-iris: a do meio e a clara mudam a cada linha
                e0 = fora ? 1 : 2; e1 = fora == 2 ? 2 : 3;
            }
            if (q->junta_ & 3) e0 = e1 = par = 0;
            if (!i) { q->ex[1] = e0; q->ex[0] = e1; q->terc_k = 6 - e0 - e1; if (q->junta_ & 3) { q->terc_k = 3; q->ex[0] = 3 - (q->junta_ & 3); } } }
        for (p = (q->opaca && exata) || q->terc || q->junta_ ? 3 : pal_min; p < 4; p++)
        {
            u16 erro = 0; u8 k[3];
            for (j = 0; j < 3; j++)
            {
                u16 m = q->opaca ? 0xFFFF : nada[j]; k[j] = 0;
                if (q->terc && j + 1 == q->terc_k) { k[j] = q->terc; continue; }
                if (q->junta_ & 3 && ((q->junta_ & 3) == 2 ? w[j] == w[0] : j > 0)) { k[j] = 14; continue; }        // 63 e da forma
                if (q->grande && !q->opaca && ESCURA(w[j])) continue;       // cor escura somada quase nao aparece: deixa ver a cena
                if (p == 3 && (j + 1 == e0 || j + 1 == e1)) { k[j] = j + 1 == e0 ? 15 : 14; continue; }
                if (p == 3 && par && j + 1 != e0 && j + 1 != e1) { k[j] = par == e0 ? 15 : 14; continue; }
                for (z = 1; z < (p == 3 ? 14 : 16); z++)
                {
                    const u16 v = paleta[p << 4 | z]; const s8 r = (v & 14) - a[j][0], g = (v >> 4 & 14) - a[j][1], b = (v >> 8 & 14) - a[j][2]; const u16 d = (u16)(r * r) + (u16)(g * g) + (u16)(b * b);
                    if (d < m && !((j > 0 && k[0] == z && w[0] != w[j]) || (j > 1 && k[1] == z && w[1] != w[j]))) { m = d; k[j] = z; }
                }
                erro += m;
            }
            if (erro < melhor) { melhor = erro; q->pal[i] = p; q->ks[i][0] = 0; q->ks[i][1] = k[0]; q->ks[i][2] = k[1]; q->ks[i][3] = k[2]; }
        }
    }
}
static void carrega_(C3 *q)                  // de 2 bits para 4, nas cores da cena; de 4 em 4 desenhos, com um pedido de copia
{
    u8 v = 12; const u8 fim = q->junta_ & 4 ? q->reg.n * 2 : q->reg.n;
    for (; v && q->n < fim && !(v < 10 && TARDE(120)); v--)
    {
        u8 i = min(4, fim - q->n); u32 *d = (u32 *)DMA_allocateTemp(16 * i);
        if (!d) return;
        DMA_queueDma(DMA_VRAM, d, q->base[q->n >> 2] << 7, 16 * i, 2);
        for (; i; i--, q->n++)
        {
            const bool pinta = q->n >= q->reg.n; const u16 t = gd_c3_lista[q->reg.lista + (pinta ? q->n - q->reg.n : q->n)]; const u8 *s = gd_c3_bits + ((u32)(t & 0x3FFF) << 4), *k = q->ks[t >> 15]; u8 y;
            const u32 c1 = k[1] * 0x11111111UL, c2 = k[2] * 0x11111111UL, cx = c1 ^ c2 ^ k[3] * 0x11111111UL;
            for (y = 8; y; y--) { const u32 m = gd_espalha[*s++], n = gd_espalha[*s++]; u32 w = (m & c1) ^ (n & (c2 ^ (m & cx))); if (pinta) w |= ~(m | n); *d++ = w; }
        }
    }
    if (q->n >= fim) fase = C3_PRONTA;
}
#define CEL_DE(v) ({ const s16 t_ = ((v) & 0x1FF) - 1; u16 r_ = base[t_ >> 2]; r_ += r_; r_ += r_; r_ += t_ & 3; r_ |= (v) & 0x1800; r_ | ((v) & 0x2000 ? p1 : p0); })
static void desenha_(C3 *q, u8 pag)          // a pagina no lugar q->x, q->y (em pontos); so as fileiras que tinham ou vao ter alguma coisa
{
    const GC3Pag *p = pag == 0xFF ? NULL : &gd_c3_pag[q->reg.pag + pag]; const s16 cx = q->x >> 3, cy = q->y >> 3, c0 = rola_canto(0), l0 = rola_canto(1);
    u32 fil = 0; s16 s; u8 x0 = CEL, x1 = 0, i;
    if (p && !p->w) p = NULL;
    if (p) for (i = 0; i < p->w * 2; i++) { const s16 c = (p->x & 15) * 2 + i + cx + 1; if (c < 0 || c > CEL - 1) continue; if (c < x0) x0 = c; if (c >= x1) x1 = c + 1; }        // colunas de -1 a 31, contadas de 0 a 32. A pagina nao da a volta: no SNES as vizinhas dela sao vazias
    if (x0 >= x1) { p = NULL; x0 = CEL; x1 = 0; }
    const u16 p0 = ALTO | q->pal[0] << 13, p1 = ALTO | q->pal[1] << 13; const u8 *const base = q->base; const u16 *const li = gd_c3_lista + q->reg.lista - 1, ralo = q->grande || q->terc ? 0 : 0x4000;
    const u8 a0 = q->fil ? min(x0, q->c0) : x0, a1 = q->fil ? max(x1, q->c1) : x1;
    for (s = -1; s < FIL; s++)
    {
        const u8 y = p ? s - cy - p->y * 2 : 255; const bool tem = p && y < p->h * 2; u16 *d; const u32 bit = 1UL << (s + 1); u32 cl;
        if (tem) fil |= bit;
        if (!tem && !(q->fil & bit)) continue;
        d = DMA_allocateTemp((a1 - a0 + 1) & ~1); if (!d) break;
        { const u8 solto_ = misto && andou && !q->junta_, dj = solto_ ? ((q->x & 7) + gx + 4) >> 3 : 0; const s16 r = s + (solto_ ? ((q->y & 7) + gy + 4) >> 3 : 0); cl = q->claro[r < 0 ? 0 : r > FIL - 1 ? FIL - 1 : r]; if (!dj) cl = cl << 1 | (cl & 1); else if (dj > 1) cl = cl >> 1 | (cl & 0x80000000); } cl >>= a0;
        { static const u32 dois[4] = {0, (u32)ALTO << 16, ALTO, (u32)ALTO << 16 | ALTO}; u32 *e = (u32 *)d; for (i = (a1 - a0 + 1) >> 1; i; i--, cl >>= 2) *e++ = dois[cl & 3]; }      // de duas em duas celulas
        if (tem)
        {
            const u8 *w = gd_c3_cel + p->cel + mulu(y >> 1, p->w); u8 k; const u16 *const bl = gd_c3_bloco + ((u32)q->reg.bloco << 2) + (y & 1) * 2; const s16 c1 = (p->x & 15) * 2 + cx + 1 - a0, larg = a1 - a0;
            for (i = 0; i < p->w; i++) if ((k = *w++))
            {
                const u16 *e = bl + (s16)(k << 2); const s16 c = c1 + (s16)(i << 1);
                if (c >= 0 && c + 1 < larg) { u16 *o = d + c; if (e[0]) o[0] = CEL_DE(e[0]) & (li[e[0] & 0x1FF] & ralo ? o[0] | 0x7FFF : 0xFFFF); if (e[1]) o[1] = CEL_DE(e[1]) & (li[e[1] & 0x1FF] & ralo ? o[1] | 0x7FFF : 0xFFFF); }
                else { if (e[0] && c >= 0 && c < larg) d[c] = CEL_DE(e[0]); if (e[1] && c + 1 == 0) d[0] = CEL_DE(e[1]); }
            }
        }
        manda(VDP_BG_A, c0 - 1 + a0, l0 + s, d, a1 - a0);
    }
    q->fil = fil; q->c0 = x0; q->c1 = x1; q->pag = pag;
}
// ------------------------------------------------------------------ as formas: a fileira vira bits (formas.c), a celula cheia usa um desenho so e cada borda ganha o seu
static bool iguais(const FxForma *a, const FxForma *b) { const u8 *x = (const u8 *)a, *y = (const u8 *)b; u8 n = sizeof(FxForma) * FX_FORMAS; while (n--) if (*x++ != *y++) return FALSE; return TRUE; }
u8 golpe_cor_em(u8 p, u16 c);      // tela.c, golpe.c
#define ARCO 0xFF
#define FILA_CHEIA 1800                     // bytes ja na fila de copia: dali em diante a forma espera o quadro seguinte (os lutadores ainda vao pedir a parte deles)
static u32 *vaga_tile(C3 *q, u32 **g, u16 *t)          // o proximo desenho livre desta vez: um pedido de copia para cada 4
{
    u32 *d; const u8 k = q->n & 3;
    *t = (q->fag << 2) + k;
    if (!*g || !k) { if (!(*g = (u32 *)DMA_allocateTemp((4 - k) * 16))) return NULL; DMA_queueDma(DMA_VRAM, *g, *t << 5, (4 - k) * 16, 2); }
    d = *g; *g += 8;
    if ((q->n++ & 3) == 3) do q->fag++; while (q->usado[q->fag >> 3] >> (q->fag & 7) & 1);
    return d;
}
static u8 vira(u8 b) { b = b >> 4 | b << 4; b = (b >> 2 & 0x33) | (b & 0x33) << 2; return (b >> 1 & 0x55) | (b & 0x55) << 1; }
static void mescla(C3 *q, u16 w, const u8 *e, u32 cc, u32 *d)       // o desenho w da pagina com a forma por tras (e: 8 linhas de bits); os espelhos ficam na celula
{
    const u16 t = gd_c3_lista[q->reg.lista + (w & 0x1FF) - 1]; const u8 *s = gd_c3_bits + ((u32)(t & 0x3FFF) << 4), *k = q->ks[t >> 15]; u8 y;
    const u32 c1 = k[1] * 0x11111111UL, c2 = k[2] * 0x11111111UL, c3 = k[3] * 0x11111111UL;
    if (!cc) { for (y = 0; y < 8; y++) { const u32 m = gd_espalha[*s++], n = gd_espalha[*s++]; const u8 b = e[w & 0x1000 ? 7 - y : y]; d[y] = ((m & ~n & c1) | (n & ~m & c2) | (m & n & c3)) & gd_espalha[w & 0x800 ? vira(b) : b]; } return; }        // so o desenho, cortado pela forma
    for (y = 0; y < 8; y++) { const u32 m = gd_espalha[*s++], n = gd_espalha[*s++]; const u8 b = e[w & 0x1000 ? 7 - y : y]; d[y] = (m & ~n & c1) | (n & ~m & c2) | (m & n & c3) | (gd_espalha[w & 0x800 ? vira(b) : b] & cc & ~(m | n)); }
}
static void bits(const FxFileira *o, u8 c, bool xor, u32 *m)      // a celula c da fileira, 8 linhas de bits
{
    const u32 *z = (const u32 *)(o->m + (c << 3));
    m[0] = m[1] = o->cheia[c] ? 0xFFFFFFFF : 0; if (!o->toca[c]) return;
    if (xor) { m[0] ^= z[0]; m[1] ^= z[1]; } else { m[0] |= z[0]; m[1] |= z[1]; }
}
static u8 conta_janela(const FxForma *f, u8 j, FxConta *c) { FxForma t[FX_FORMAS]; u8 i; memcpy(t, f, sizeof(t)); for (i = 0; i < FX_FORMAS; i++) if ((i & 1) != j) t[i].tipo = 0; return formas_arruma(t, c); }
static void forma_passo_(C3 *q)
{
    FxTela *f = q->f; bool xor = FALSE; const u16 cor = fx_cor_forma(f, &xor); u8 i, tem = 0; const bool arco = cor == FORMA_ARCO, furo = !arco && cor & FORMA_FURO; const u8 k = arco ? ARCO : 15; u32 *g4 = NULL; u16 v; u8 somb = 0; const u8 dup = arco ? 0 : fx_dupla(f), conta_ = f->onde & 2 && f->jan3 ? f->soma : 0; const bool preto_ = dup && f->jan3 && f->janc;
    if (cor || q->junta_ == CORTA) for (i = 0; i < FX_FORMAS; i++) tem |= q->lista[i].tipo;
    if (tem && !arco && !furo && !dup && !preto_ && q->junta_ != CORTA && !(conta_ & 0x80) && (cor & 15) < 3 && (cor >> 4 & 15) < 3 && (cor >> 8 & 15) < 3) tem = 0;        // a luz ja se apagou: chapado, o disco ficava como uma mancha da cor do chao
    if (tem && !arco && q->junta_ != CORTA)                       // a cor vai na paleta (63): quando so ela muda, nada se redesenha
    {
        u16 s = 0;
        if (!(q->fvez & 0x80)) { const u8 a = banco5(1); ve_chao(q); q->fvez |= 0x80; banco5(a); }
        for (i = 0; i < 3; i++) { u8 z = cor >> (4 * i) & 15; const u8 t_ = furo || preto_ ? 0 : chao_agora(q, i); if (conta_ & 0x80) z = z > t_ ? z - t_ : 0; else z += (z > 10 && t_ < 5 ? 0 : t_) + !(furo || preto_); if (conta_ & 0x40) z >>= 1; s |= (min(z, 14) & 14) << (4 * i); }
        // cenario na sombra: a luz que cabe na metade escura fica nela tambem, com a cor em dobro. Com prioridade alta a celula inteira saia da sombra e a beira da forma aparecia em quadrados claros
        somb = cena_na_sombra && !q->padrao && !preto_ && (furo || !(s & 0x888));       // o furo cobre tudo: na sombra ele sai um pouco mais escuro, mas de beira lisa
        if (q->flin ? q->fsomb : somb) { if (!q->junta_ && !dup) cor_livre(62, s); if (sombra_ligada()) s = min((s & 14) << 1 | 2 * !!(s & 14), 14) | min((s >> 4 & 14) << 1 | 2 * !!(s >> 4 & 14), 14) << 4 | min((s >> 8 & 14) << 1 | 2 * !!(s >> 8 & 14), 14) << 8; }
        cor_livre(63, s); if (dup) cor_livre(62, 0);
    }
    if (!q->flin)                           // comeca outra: mudou a forma?
    {
        const bool nova = q->junta_ && (q->pn != q->pj || (q->pn != 0xFF && (q->nx != q->pcx || q->ny != q->pcy)));
        if (!tem && !nova && q->pj == 0xFF && !q->fila[q->lado] && !q->lado) { q->fusado = 0; return; }
        if (!tem && !nova && q->pj != 0xFF && !q->fusado) return;
        if (!nova && dup == q->dup && k == q->fk && xor == q->fxor && tem && somb == q->fsomb && iguais(q->lista, q->posta)) return;
        if (tem) memcpy(q->posta, q->lista, sizeof(q->lista)); else memset(q->posta, 0, sizeof(q->posta));
        q->dup = dup; q->fk = k; q->fxor = xor; q->fsomb = somb; q->fvez ^= 1; q->fusado = tem != 0; q->pj = q->pn; q->pcx = q->nx; q->pcy = q->ny; q->flin = 1; q->n = 0; q->fag = q->fgr[q->fvez & 1]; q->x = q->y = 0;
        if (arco)                           // Aura Whirl: cada 32 linhas uma cor (azul, verde, vermelho), que nasce e morre no preto. As pontas ficam na sombra
        {
            u8 y; cor_livre(62, 0x00E); cor_livre(63, 0x0E0);
            golpe_cor(0xE00, &q->fpal, &q->faixa[0]); q->faixa[1] = 15; q->faixa[2] = 14; q->faixa[3] = golpe_cor_em(3, 0) << 4 | golpe_cor_em(q->fpal, 0);
            for (i = 0; i < 6; i++) { u32 *d = vaga_tile(q, &g4, &v); const u8 e = i < 2 ? q->faixa[3] & 15 : q->faixa[3] >> 4; if (!d) return; for (y = 0; y < 8; y++) d[y] = (!(i & 1) && y < 3 ? e : q->faixa[i >> 1]) * 0x11111111UL; }
        }
        else for (i = 0; i < (q->padrao ? 4 : dup ? 4 : somb ? 2 : 1); i++) { u32 *d = vaga_tile(q, &g4, &v); u8 y; if (!d) { q->flin = 0; return; } for (y = 0; y < 8; y++) d[y] = q->padrao ? gd_espalha[gd_fx_padrao[1 + 8 * i + y]] : i ? 0xEEEEEEEE : 0xFFFFFFFF; if (i > 1 && dup && preto_) d[i == 2 ? 2 : 5] = i == 2 ? 0xEEEEE0EE | (u32)golpe_cor_em(3, 0x666) << 8 : 0xE0EEEEEE | (u32)golpe_cor_em(3, 0x444) << 24; }
    }
    {
        const u8 outro = !q->lado, a = q->flin - 1, b = min(a + (q->junta_ ? FIL : F_LINHAS), FIL), teto = q->fn * 4; const u16 cheio0 = q->fgr[q->fvez & 1] << 2, c0 = rola_canto(0) + (outro ? 32 : 0);
        u16 base = ALTO | 3 << 13, cheio = cheio0; u8 l, c, preto = 0; u32 cc = 0xFFFFFFFF, ce = 0; FxFileira *o = (FxFileira *)DMA_allocateTemp(sizeof(FxFileira) / 2); FxConta conta[FX_FORMAS]; u8 n_f;
        if (!o) return;
        FxFileira *o2 = q->dup ? (FxFileira *)DMA_allocateTemp(sizeof(FxFileira) / 2) : NULL; u8 n_1 = 0; if (q->dup && !o2) return;
        if (q->dup) { n_1 = conta_janela(q->posta, 0, conta); n_f = n_1 + conta_janela(q->posta, 1, conta + n_1); } else n_f = formas_arruma(q->posta, conta);
        const GC3Pag *p = q->pj == 0xFF ? NULL : &gd_c3_pag[q->reg.pag + q->pj]; const u16 p0 = ALTO | q->pal[0] << 13, p1 = ALTO | q->pal[1] << 13; const u8 *const base_ = q->base; u16 pw[32], onde[100];
        if (p && !p->w) p = NULL;
        if (p) for (c = 0; c < q->reg.n && c < 100; c++) onde[c] = (base_[c >> 2] << 2) + (c & 3);
        for (l = a; l < b; l++)
        {
            u16 *d; u32 cl; const u32 bit = 1UL << l;
            if (DMA_getQueueTransferSize() > FILA_CHEIA) return;          // sem lugar neste quadro: segue daqui no proximo
            if (o2) { tem = formas_fileira(conta, n_1, FALSE, l, o); tem |= formas_fileira(conta + n_1, n_f - n_1, FALSE, l, o2); } else tem = n_f && formas_fileira(conta, n_f, q->fxor, l, o);
            const u8 py = p ? q->junta_ == CORTA && p->h == 16 ? (l - q->pcy - p->y * 2) & 31 : l - q->pcy - p->y * 2 : 255; const bool tp = p && py < p->h * 2 && (tem || q->junta_ != CORTA);
            if (!tem && !tp && !(q->fila[outro] & bit)) { q->flin = l + 2; continue; }
            if (!(d = DMA_allocateTemp(32))) return;
            cl = q->claro[l];
            if (q->fk == ARCO)
            {
                const u8 z = l & 3, w = (l >> 2) % 3, ponta = !z || z == 3;
                cc = q->faixa[w] * 0x11111111UL; ce = (w ? q->faixa[3] >> 4 : q->faixa[3] & 15) * 0x11111111UL; preto = !z ? 0x07 : z == 3 ? 0xE0 : 0;
                base = (ponta ? 0 : ALTO) | (w ? 3 : q->fpal) << 13; cheio = (cheio0 + 2 * w + !ponta) | (z == 3 ? 0x1000 : 0);
            }
            { static const u32 dois[4] = {0, (u32)ALTO << 16, ALTO, (u32)ALTO << 16 | ALTO}; u32 *e = (u32 *)d; for (c = 16; c; c--, cl >>= 2) *e++ = dois[cl & 3]; }      // de duas em duas celulas
            if (tp)
            {
                const u8 *w = gd_c3_cel + p->cel + mulu(py >> 1, p->w), *const base = base_; const bool cabe = q->reg.n <= 100; const u16 *const bl = gd_c3_bloco + ((u32)q->reg.bloco << 2) + (py & 1) * 2; s16 x = (p->x & 15) * 2 + q->pcx; u8 i, j, b;
                memset(pw, 0, sizeof(pw));
                for (i = p->w; i; i--, x += 2) if ((b = *w++)) { const u16 *e = bl + (s16)(b << 2); for (j = 0; j < 2; j++) { const u16 z = *e++; const u16 xx = x + j; if (z && xx < 32) { pw[xx] = z; d[xx] = cabe ? onde[(z & 0x1FF) - 1] | (z & 0x1800) | (z & 0x2000 ? p1 : p0) : CEL_DE(z); } } }
            }
            if (q->junta_ == CORTA)
            {
                if (tp) for (c = 0; c < 32; c++) if (pw[c])
                {
                    u32 m[2] = {0, 0}, *t; if (tem && c >= o->c0 && c < o->c1) bits(o, c, q->fxor, m);
                    if (!(m[0] | m[1])) d[c] = q->claro[l] >> c & 1 ? ALTO : 0;
                    else if ((~m[0] | ~m[1]) && q->n < teto && (t = vaga_tile(q, &g4, &v))) { mescla(q, pw[c], (u8 *)m, 0, t); d[c] = (pw[c] & 0x2000 ? p1 : p0) | (pw[c] & 0x1800) | v; }
                }
                tem = 0;
            }
            if (o2 && !q->reg.n) { q->base[2 * l] = tem ? min(o->c0, o2->c0) : 0; q->base[2 * l + 1] = tem ? max(o->c1, o2->c1) : 0; }
            if (tem && o2) for (c = min(o->c0, o2->c0); c < max(o->c1, o2->c1); c++)
            {
                u32 a_[2], b_[2], pr[2], lu[2]; u8 y; const u8 s1 = q->dup >> 2 & 3, s2 = q->dup >> 4 & 3, s3 = q->dup >> 6;
                bits(o, c, FALSE, a_); bits(o2, c, FALSE, b_);
                for (y = 0; y < 2; y++)
                {
                    const u32 x1 = a_[y] & ~b_[y], x2 = b_[y] & ~a_[y], x3 = a_[y] & b_[y];
                    pr[y] = (s1 == 1 ? x1 : 0) | (s2 == 1 ? x2 : 0) | (s3 == 1 ? x3 : 0); lu[y] = (s1 == 2 ? x1 : 0) | (s2 == 2 ? x2 : 0) | (s3 == 2 ? x3 : 0);
                }
                if (!(pr[0] | pr[1] | lu[0] | lu[1])) continue;
                const bool todo = !(~(pr[0] | lu[0]) | ~(pr[1] | lu[1])); const u16 bas = 3 << 13 | (q->fsomb || (!todo && !(lu[0] | lu[1]) && !(q->claro[l] >> c & 1)) ? 0 : ALTO);
                if (todo && !(lu[0] | lu[1])) { const u8 e = (c * 5 + l * 3) & 7; d[c] = bas | (cheio0 + (e == 1 ? 2 : e == 4 ? 3 : 1)); continue; }       // preto: uma celula ou outra com uma estrela
                if (!(~lu[0] | ~lu[1])) { d[c] = bas | cheio0; continue; }
                u32 *t; if (q->n >= teto || !(t = vaga_tile(q, &g4, &v))) { const bool e = ((u8 *)lu)[3] & 0x18; if (e || ((u8 *)pr)[3] & 0x18) d[c] = bas | (cheio0 + !e); continue; }
                for (y = 0; y < 8; y++) t[y] = (gd_espalha[((u8 *)pr)[y]] & 0xEEEEEEEE) | gd_espalha[((u8 *)lu)[y]];
                d[c] = bas | v;
            }
            else if (tem) for (c = o->c0; c < o->c1; c++)
            {
                if (!(o->cheia[c] | o->toca[c])) continue;
                if (tp && pw[c])        // o desenho com a forma por tras
                {
                    u32 m[2], *t; const u32 *z = (u32 *)(o->m + (c << 3));
                    m[0] = m[1] = o->cheia[c] ? 0xFFFFFFFF : 0; if (o->toca[c]) { if (q->fxor) { m[0] ^= z[0]; m[1] ^= z[1]; } else { m[0] |= z[0]; m[1] |= z[1]; } }
                    if (!(~m[0] | ~m[1]) && q->junta_ & 4) { const u8 t_ = (pw[c] & 0x1FF) - 1 + q->reg.n; d[c] = (q->fsomb ? 0 : ALTO) | 3 << 13 | (pw[c] & 0x1800) | ((base_[t_ >> 2] << 2) + (t_ & 3)); continue; }
                    if ((m[0] | m[1]) && q->n < teto && (t = vaga_tile(q, &g4, &v))) { mescla(q, pw[c], (u8 *)m, 0xFFFFFFFF, t); d[c] = (q->fsomb ? 0 : ALTO) | 3 << 13 | (pw[c] & 0x1800) | v; }
                    continue;
                }
                bool ch = o->cheia[c];
                const bool acesa = q->fsomb && !q->junta_ && q->claro[l] >> c & 1; const u16 bas = q->fsomb && !acesa ? base & ~ALTO : base; if (q->fsomb) cc = acesa ? 0xEEEEEEEE : 0xFFFFFFFF;
                if (o->toca[c])
                {
                    u32 *m = (u32 *)(o->m + (c << 3));
                    if (ch) { if (q->fxor) { m[0] = ~m[0]; m[1] = ~m[1]; } else m[0] = m[1] = 0xFFFFFFFF; }
                    ch = !(~m[0] | ~m[1]);
                    if (!ch && (m[0] | m[1]))
                    {
                        u32 *t; u8 y, pt = preto; const u8 *e = (u8 *)m;
                        if (q->n >= teto || !(t = vaga_tile(q, &g4, &v))) ch = e[3] >> 4 & 1;        // acabaram os desenhos: a borda fica em degrau
                        else { if (pt) for (y = 0; y < 8; y++, pt >>= 1) t[y] = gd_espalha[*e++] & (pt & 1 ? ce : cc); else if (q->padrao) { const u8 *r = gd_fx_padrao + 1 + ((c & 1) << 3) + ((l & 1) << 4); for (y = 0; y < 8; y++) t[y] = gd_espalha[*e++ & *r++] & cc; } else for (y = 0; y < 8; y++) t[y] = gd_espalha[*e++] & cc; d[c] = bas | v; continue; }
                    }
                }
                if (ch) d[c] = bas | (q->padrao ? cheio + (c & 1) + ((l & 1) << 1) : cheio + acesa);
            }
            manda(VDP_BG_A, c0, rola_canto(1) + l, d, 32);
            if (tem || tp) q->fila[outro] |= bit; else q->fila[outro] &= ~bit;
            q->flin = l + 2;
        }
        if (b == FIL) { q->flin = 0; q->lado = outro; rolagem_(TRUE); } else q->flin = b + 1;
    }
}
// os desenhos e as paginas moram no banco das regras
static void forma_passo(C3 *q) { if (q->junta_) { const u8 a = banco5(1); forma_passo_(q); banco5(a); } else forma_passo_(q); }
static void cores(C3 *q) { const u8 a = banco5(1); if (!q->terc && ((q->junta_ & 3) == 1 || (!q->opaca && !q->forma && fx_gira(q->f->n)))) acha_terceira(q); mede(q); cores_(q); banco5(a); }
static void carrega(C3 *q) { const u8 a = banco5(1); carrega_(q); banco5(a); }
static void desenha(C3 *q, u8 pag) { const u8 a = banco5(1); desenha_(q, pag); banco5(a); }
void c3_passo(void)                         // uma vez por quadro da luta
{
    C3 *q; u8 v;
    rolou = 0;
    if (!fase) return;
    q = Q;
    if ((cena_na_sombra & 3) == 1 && q->limpa != c3_limpa()) { extern void aplica_brilho(void); q->limpa ^= 1; aplica_brilho(); }
    if (fase == C3_VE) { for (v = 0; v < 8 && q->k < FIL && !(v > 3 && TARDE(80)); v++) olha(q); if (q->k == FIL) { fase = C3_LUGAR; if ((cena_na_sombra & 3) == 1 && (q->reg.n || q->forma)) { extern void golpe_cenario_muda(void); golpe_cenario_muda(); } } }       // as pecas do golpe ficam nas paletas da gente, que nao descem com a do cenario
    else if (fase == C3_LUGAR) acha_lugar(q);
    else if (fase == C3_ARRUMA) muda_lugar(q);
    else if (fase == C3_JUNTA) { const u32 t0 = vtimer; do junta(q); while (q->k < FIL && (vtimer == t0 || (vtimer == t0 + 1 && ({ const u8 l_ = GET_VCOUNTER; l_ >= 224 || l_ < 170; }))));  if (q->k == FIL) { fase = C3_CORES; u8 i; const u8 n = ((q->junta_ & 4 ? q->reg.n * 2 : q->reg.n) + 3) >> 2; for (v = 0; v < n; v++) for (i = 0; i < 4; i++) rola_toma(4 * q->base[v] + i); misto = misto == 3; q->n = q->fag = q->flin = q->fk = q->fpal = 0; memset(q->posta, 0, sizeof(q->posta)); } }
    else if (fase == C3_CORES) { cores(q); fase = C3_CARGA; }
    else if (fase == C3_CARGA) carrega(q);
    else if (fase == C3_PRONTA)
    {
        FxTela *f = q->f; s16 x = VOLTA(-(f->canal[0].x + f->canal[0].sx)), y = VOLTA(-(f->canal[0].y + f->canal[0].sy) - 1);      // CD:07A0: so o primeiro canal rola a camada; o segundo move os bonecos do efeito
        if (f->n == 0x60 && !q->junta_ && f->jan3 == 3 && !f->pagina && f->a_vista & 1 && !q->flin) q->junta_ = CORTA;
        const bool ve = f->tem && f->camadas & 0x44 && (f->nivel >= (!q->terc ? 0x50 : f->nivel_fim ? 0x30 : 0x60) || f->clareia) && f->pagina < q->reg.n_pag;
        const u8 pag = ve && !(q->forma && f->jan3 && q->junta_ != CORTA && (q->padrao || !c3_desenho(f->n, f->pagina))) && !c3_cheia(f->n, f->pagina) && (f->n != 0x60 || q->junta_ || !f->jan3) ? f->pagina : 0xFF; if (pag != 0xFF) q->cini = 0xFF;      // com janela na camada 3 so se ve o que esta dentro da forma
        if (misto && !q->junta_ && pag != 0xFF)
        {
            if (q->pag == 0xFF) { andou = FALSE; parou_x = x; parou_y = y; } else if (x != parou_x || y != parou_y) andou = TRUE;
            if (!andou) { x = (x + gx + 4) & ~7; y = (y + gy + 4) & ~7; }
        }
        if (!q->junta_ && q->forma && pag == 0xFF && q->pag == 0xFF) { forma_passo(q); if (treme_x | treme_y | q->tremeu) { q->tremeu = treme_x | treme_y; rolagem_(TRUE); } return; }
        if (!q->junta_ && (q->fila[q->lado] | q->lado)) { memset(q->lista, 0, sizeof(q->lista)); forma_passo(q); return; }        // a pagina vai entrar: tira a forma antes
        if (f->n == 0x41) poe_arco_luta(q->opaca && pag != 0xFF && f->arco ? fita_arco : NULL, f->arco > 82 ? 178 - f->arco : 82 - f->arco);     // CD:2D1F: uma linha para cima por quadro
        if (pag != 0xFF && !(f->n == 0x41 && f->arco) && (q->pal[0] == 3 || q->pal[1] == 3))
            for (v = 0; v < 3; v++) if (v == 2 ? q->terc : q->ex[v])
            {
                u8 i = v == 2 ? q->terc_k : q->ex[v]; if (q->terc && (i += q->junta_ ? 0 : f->FX_GIRA) > 3) i -= 3;
                const u16 c = fx_nivel_cor(gd_fx_cor[4 * q->cor[q->pal[0] != 3] + i] & 0xEEE); u16 s = 0;
                for (i = 0; i < 3; i++) { const u8 c_ = c >> (4 * i) & 15, t_ = q->opaca ? 0 : chao_agora(q, i), z = c_ + (q->opaca ? 0 : (c_ > 10 && t_ < 5 ? 0 : t_) + 1); s |= (q->terc && !q->opaca ? soma_tom(c >> (4 * i) & 15, chao_agora(q, i)) : min(z, 14) & 14) << (4 * i); }
                if (f->soma & 0x40 && f->onde & 2 && !q->opaca && !q->terc) s = s >> 1 & 0xEEE;        // a conta do video com metade: (cena + desenho) / 2
                cor_livre(v == 2 ? 48 + q->terc : 62 + v, s);
            }
        if (q->junta_ && q->forma) { q->pn = pag; q->nx = (x + 4) >> 3; q->ny = (y + 4) >> 3; forma_passo(q); if (treme_x | treme_y | q->tremeu) { q->tremeu = treme_x | treme_y; rolagem_(TRUE); } return; }
        if (q->terc && f->nivel_passo && q->banho != (f->nivel_fim ? 1 : 2)) { q->banho = f->nivel_fim ? 1 : 2; mat_degrau = 8; cor_tela(0x42, 0x80, 0x80, q->banho == 1 ? 0x08 : 0x80, f->nivel_cada); }     // os aneis somam tambem com a gente: o verde banha os bonecos (as paletas 2 e 3)
        if (ve && q->opaca != fx_chapada(f->camadas, f->onde, f->soma)) { q->opaca = fx_chapada(f->camadas, f->onde, f->soma); q->cor[0] = ~f->cor[0]; }      // so na tela principal: aparece chapada; na outra: soma com o cenario
        if (q->cor[0] != f->cor[0] || q->cor[1] != f->cor[1]) { if (q->pag != 0xFF) desenha(q, 0xFF); cores(q); q->n = 0; fase = C3_CARGA; }
        else if (pag != q->pag || (ve && ((x ^ q->x) & ~7 || (y ^ q->y) & ~7))) { q->x = x; q->y = y; desenha(q, pag); rolagem_(TRUE); }
        else if (ve && (x != q->x || y != q->y)) { q->x = x; q->y = y; rolagem_(TRUE); }
    }
    else if (fase == C3_DEVOLVE)
    {
        if (q->f->n == 0x41) poe_arco(NULL, 0);
        if (!q->k && q->pag != 0xFF) desenha(q, 0xFF);
        if (q->terc && q->k) { cor_livre(48 + q->terc, q->terc_cor); q->terc = 0; if (q->banho) { mat_degrau = 8; cor_tela(0x40, 0x80, 0x80, 0, 0); } }
        q->fila[0] = q->fila[1] = 0; q->lado = 0;
        if (!q->k) { q->tremeu = 0; q->x = q->y = 0; rolagem_(FALSE); q->k = 1; return; }
        for (v = 0; v < 2 && q->k <= FIL; v++, q->k++)
        {
            if (!c3_fileira(esconde == 2 ? FIL - q->k : q->k - 1)) break;
        }
        if (q->k > FIL) { cedo_luta = 0, fase = C3_NADA; if (cena->rola->solta) rola_solta_larga(); }
        return;
    }
    if (!rolou && (treme_x | treme_y | q->tremeu | (fase == C3_PRONTA && (onda_liga || q->f->onda_quem)))) { q->tremeu = treme_x | treme_y; rolagem_(q->pag != 0xFF && fase == C3_PRONTA); }
}
bool c3_sapo(s16 *x, s16 *y) { if (fase != C3_PRONTA || Q->pag == 0xFF) return FALSE; *x = Q->x; *y = Q->y; return TRUE; }     // onde a pagina esta na tela
bool c3_baixa(s16 x, s16 y, bool inimigo)                 // quem esta aqui (nos pes) fica atras do efeito? So quem encosta nele: com prioridade baixa, fora dele, escureceria com a sombra do chao
{
    const C3 *q; u32 m; s16 a, b;
    if (fase == C3_PRONTA && Q->dup && Q->f->jan3 && Q->f->janc) { a = (y - 16) >> 3; x >>= 3; return a >= 0 && a < FIL && x >= Q->base[2 * a] && x < Q->base[2 * a + 1]; }       // Dark Matter: a camada 3 passa na frente de todos, do grupo tambem
    if (!inimigo || fase != C3_PRONTA || (q = Q)->pag == 0xFF || !q->fil || q->grande) return FALSE;
    if (x + 4 < (q->c0 - 1) * 8 + (q->x & 7) || x - 4 > (q->c1 - 1) * 8 + (q->x & 7)) return FALSE;
    a = (y - 32) >> 3; b = (y - 8) >> 3; if (a < -1) a = -1; if (b < a) return FALSE;
    for (m = 0; a <= b; a++) m |= 1UL << (a + 1);
    return (q->fil & m) != 0;
}
u8 c3_terceira(void) { return fase > C3_LUGAR && fase < C3_SEM && Q->terc ? 48 + Q->terc : 0; }     // a cor da paleta 3 emprestada aos aneis: nao leva a luz dos bonecos (tela.c)
// com a sombra do video desligada a celula da camada 3 nao clareia o cenario em volta do desenho (tela.c baixa a paleta do cenario pela metade no lugar dela)
bool c3_limpa(void) { return fase == C3_PRONTA && !Q->terc && ((Q->f->tem && gd_c3_de[Q->f->n] != 0xFF) || (Q->forma && Q->fila[Q->lado] && !Q->fsomb && !Q->padrao && !(Q->dup && Q->f->jan3 && Q->f->janc))); }
bool c3_preto(void) { return fase == C3_PRONTA && Q->dup; }
bool c3_pagina(void) { return fase == C3_PRONTA && Q->pag != 0xFF && Q->fil && !Q->terc; }      // ha um desenho da camada 3 na tela (tela.c)
bool c3_ativa(void) { return fase > C3_NADA && fase < C3_DEVOLVE; }      // a camada 3 esta com o golpe: a nevoa da cena sai (tela.c)
void c3_acaba(void)
{
    if (!fase) return;
    if (fase == C3_SEM) { Q->tremeu = 0; rolagem_(FALSE); cedo_luta = 0, fase = C3_NADA; return; }
    fase = C3_DEVOLVE; Q->k = 0; if (Q->limpa) { extern void aplica_brilho(void); Q->limpa = 0; aplica_brilho(); }
}

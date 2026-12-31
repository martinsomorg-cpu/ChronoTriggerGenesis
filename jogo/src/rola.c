// Cenario maior que a tela: camera, linhas e colunas novas, pecas e desenhos que se mexem. As regras da camera foram lidas no programa do original (C0:99DE e C0:7506).
// Cada peca tem um lugar fixo na memoria de video, calculado no PC (cena_grande.py): duas que aparecem juntas nunca dividem o mesmo lugar.
#include "jogo.h"
#include "regras.h"
#include "golpe_dados.h"
#include "eras.h"
#include "cartucho.h"
#ifdef MEDE
void marca(u8 k);
#else
#define marca(k)
#endif

#ifdef MEDE
vu16 med_r[6]; __attribute__((used, externally_visible)) void med_r_(void) { med_r[5]++; }
#define MR(k) med_r[k]++
#else
#define MR(k)
#endif
#define VE_L 33                             // celulas de 8x8 que aparecem (a imagem acaba na linha 211)
#define VE_A 28
#define E5_SOLTA 3                          // quadros depois da troca do desenho: solta o jogador (porta da 120)
_Static_assert(TILE_LIVRE <= 640, "lugares demais");
static const Rola *r;
static u16 dono[640];                       // peca que esta em cada lugar (o numero vezes 2)
void *rola_empresta(void) { return dono; }   // 1280 bytes para o menu: rola_refaz refaz tudo na volta
static s16 col, lin;                        // canto da janela, em celulas
#define COLUNAS 7
u8 n_cen_col;                               // colunas novas na fila deste quadro
typedef struct { u16 ordem[2][64 + 2], ordem_c[2][32], falta[2 * 34], buf[2][16], solta_l[32], blocos[24]; s16 presa[2]; Coluna colunas[COLUNAS]; } Rasc;     // linhas e colunas a caminho da memoria de video, desenhos que faltam, e
extern void *fita_memoria(void);
_Static_assert(RASC_INI + sizeof(Rasc) <= ANTES_INI, "o rascunho da rolagem nao cabe");
#define rasc ((Rasc *)((u8 *)fita_memoria() + RASC_INI))                        // que linha do mapa da camada solta esta em cada linha do plano de tras (mais 1). Na memoria da fita (objetos.c): rola_refaz refaz tudo depois do menu
static s16 rolagem[4];
static u16 soma_m[12];                      // desenhos que se mexem: cada registro anda sozinho, como no SNES (FD:E022)
static u8 viva_conta[6], viva_est[6]; static struct { u8 para:6, adia:2; } viva_fl;
#define viva_para viva_fl.para
#define adiando viva_fl.adia
//     // cores vivas: quadros desde a ultima troca e o estado de cada compasso
static u8 passo0[12];                       // por registro do SNES: o passo do primeiro lugar do ciclo (so o byte de cima: o de baixo vem da tabela). O roteiro escreve 0 para parar e 1 para andar (7F:0400 + 32 x registro)
static u8 passo_m[12], deve_m[12], fase_m;  // passo: o quadro do ciclo; deve: o quadro mudou mas os desenhos estavam longe da tela
s16 passo_x, passo_y;                       // quanto o jogador andou neste quadro, em 1/16
u8 camera_solta;                            // o roteiro esta mexendo na camera
static u8 alvo_x, alvo_y;
static bool camera_puxa;                  // o E7 ainda leva a camera ao alvo (Map_ScrollToMode = 1)
static u8 e5_fase, e5_n, e5_col, e5_larg, e5_lin, e5_alt, e5_q, e5_troca;     // E5: 1 = camera indo, 2 = parada; e5_q conta os quadros da fase
static u8 lim[4];                          // ate onde a camera vai, em blocos: esquerda, direita, cima e fim (7E:1D1A a 1D1D); o roteiro escreve neles
static s8 solta_px, solta_py;               // passo proprio da camada solta (7E:1D37 a 1D3A)
static s16 e5_ax, e5_ay, ult_dx, ult_dy;    // ult_: o passo da camera no quadro anterior
u8 trava_jogador;
u8 campo_treme, abalo_x, abalo_y, desliza_t, sem_menu, sem_pausa;
s8 desliza_x, desliza_y;                    // E6: 1/16 de ponto por quadro
static u8 desl_fx, desl_fy, abalou;

// O mapa e feito de blocos de 16x16, como no original. indice: o pedaco de 4 x 2 blocos de cada lugar da cena; pecas: os 8 blocos de cada pedaco
// (o numero ja vezes 6). blocos: a metade da camada A, a da camada B, quem cobre a gente e o chao de pisar. metades: 4 palavras de celula cada (2x2);
// o numero da metade vem vezes 8, e os 3 bits de baixo dizem em que pagina de 2.048 desenhos ela esta.
#define MEIO(l) ((l) >> 1)

// Copias de pedacos do mapa pedidas pelo roteiro (E4/E5). O PC faz todas as contas (ferramentas/remendos.py): o mapa tem 'areas', cada uma com varios desenhos prontos
// (o 0 e o mapa de sempre), e cada copia so troca o numero do desenho de uma ou mais areas. Vale para o desenho, para o chao de pisar e para o que cobre a gente.
static void do_bloco(const u16 *b, u8 p, u16 qual, u16 *d, u8 ja);
u8 area_e[MAX_AREAS], areas_on, areas_ver;  // o desenho de cada area; quantas nao estao no de sempre; muda a cada copia
static inline const u16 *bloco_area(const Rola *q, const AreaCena *a, u8 e, u8 x, u8 y)       // o bloco (x, y) do desenho e da area, ou NULL se esse lugar nao e dela
{
    const u16 b = q->remendos[(u16)(q->remendos[(u16)(a->de + mulu(e - 1, a->h) + y)] + x)];
    return b == 0xFFFF ? NULL : (const u16 *)((const u8 *)q->blocos + (u32)b);
}
const u16 *area_bloco(u8 bx, u8 by)         // o bloco que uma copia pos neste lugar do mapa, ou NULL
{
    const Rola *q = cena->rola; const AreaCena *a = q->areas; const u16 *b; u16 i;
    for (i = 0; i < q->n_areas; i++, a++)
        if (area_e[i] && (u8)(by - a->y) < a->h && (u8)(bx - a->x) < a->w && (b = bloco_area(q, a, area_e[i], bx - a->x, by - a->y))) return b;
    return NULL;
}
u8 area_perto(s16 x0, s16 y0, s16 x1, s16 y1)      // alguma area mudada encosta neste retangulo de blocos?
{
    const Rola *q = cena->rola; const AreaCena *a = q->areas; u16 i;
    for (i = 0; i < q->n_areas; i++, a++) if (area_e[i] && y0 < a->y + a->h && y1 >= a->y && x0 < a->x + a->w && x1 >= a->x) return TRUE;
    return FALSE;
}
static u16 solta_quais;                     // copias do roteiro em vigor na camada solta (bit = lugar em CamadaSolta.trocas)
void areas_limpa(void) { facho_limpa(); memset(viva_est, 0, sizeof(viva_est)); memset(area_e, 0, sizeof(area_e)); areas_on = 0; solta_quais = 0; }
static void areas_faixa(u8 p, s16 c, s16 l, u16 *d, s16 n, const u8 desce, u8 ja)       // as areas mudadas por cima de uma faixa ja desenhada em d
{
    const AreaCena *a = r->areas; u16 i;
    for (i = 0; i < r->n_areas; i++, a++)
    {
        if (!area_e[i]) continue;
        const s16 ax = a->x << 1, ay = (a->y << 1) - r->topo, w = a->w << 1, h = a->h << 1;
        s16 k, ate;
        if (desce ? (u16)(c - ax) >= (u16)w : (u16)(l - ay) >= (u16)h) continue;
        k = desce ? ay - l : ax - c; ate = k + (desce ? h : w); if (k < 0) k = 0; if (ate > n) ate = n;
        for (; k < ate; k++)
        {
            const u16 x = (desce ? c : c + k) - ax, y = (desce ? l + k : l) - ay;
            const u16 *const b = bloco_area(r, a, area_e[i], x >> 1, y >> 1);
            if (b) do_bloco(b, p, ((y & 1) << 1) | (x & 1), d + k, ja);
        }
    }
}
static u16 bau_em; static u8 bau_ha;
static void retangulo(s16 c0, s16 l0, u8 w, u8 h);
static void solta_copia(u8 k)               // a que cai no mesmo lugar de outra fica no lugar dela
{
    const u8 *const t = r->solta ? r->solta->trocas : NULL, *q; u16 novo = solta_quais; u8 i, j;
    if (!t) return;
    for (i = 0, q = t + 1; i < *t; i++, q += 7) if (*q == k)
    {
        const u8 *v = t + 1;
        for (j = 0; j < *t; j++, v += 7) if (v[5] == q[5] && v[6] == q[6]) novo &= ~(1 << j);
        novo |= 1 << i;
    }
    if (novo != solta_quais) { solta_quais = novo; memset(rasc->solta_l, 0, sizeof(rasc->solta_l)); }      // solta_poe refaz as linhas, quantas couberem em cada quadro
}
static void solta_trocada(const CamadaSolta *s, u16 l, u16 *d)      // a linha l da camada, ja pronta em d, com as copias por cima
{
    const u8 *q = s->trocas + 1; u16 m = solta_quais;
    for (; m; m >>= 1, q += 7)
    {
        const u16 y = l - (q[6] << 1); u16 x = q[1] << 1, n = q[3] << 1, *p = d + (q[5] << 1);
        if (!(m & 1) || y >= (u16)(q[4] << 1)) continue;
        { const u16 *const m8 = s->mapa + ((u32)s->linhas[y + (q[2] << 1)] << 3); for (; n; n--, x++) *p++ = s->trechos[((u32)m8[x >> 3] << 3) + (x & 7)]; }
    }
}
void copia_mapa(u8 k)                       // a copia k do roteiro: primeiro ve o que muda em todas as areas, depois muda
{
    const u8 *t, *q; u8 n, i, mudou = 0, qual[MAX_AREAS], novo[MAX_AREAS];
    if (!(r = cena->rola)) return;
    solta_copia(k); if (!r->copias) return;
    q = t = r->copias + (r->copias[k * 2] << 8 | r->copias[k * 2 + 1]);      // destino (x, y, largura, altura), quantas areas, e cada uma
    n = t[4]; t += 5;
    for (i = 0; i < n; i++)
    {
        u8 outras; u16 o; const u8 *const fim = t + (t[0] << 8 | t[1]);
        qual[i] = t[2]; outras = t[3]; o = area_e[t[2]];
        for (t += 4; outras; outras--, t += 2) o = mulu(o, t[1]) + area_e[t[0]];
        novo[i] = t[o]; t = fim;
    }
    for (i = 0; i < n; i++)
    {
        u8 *const e = &area_e[qual[i]];
        if (*e == novo[i]) continue;
        if (!*e) areas_on++;
        if (!(*e = novo[i])) areas_on--;
        mudou = 1;
    }
    if (mudou) { areas_ver++; retangulo(q[0] << 1, (q[1] << 1) - r->topo, q[2] << 1, q[3] << 1); }
}

// Baus (C0:A73C e C0:16F0 no SNES): o bloco FE da camada 1 vira FF quando o bit dele em 7F0001 (mem[1..]) esta ligado. O bloco do bau aberto
// vem do conversor (converter.py, BAUS_CEL), ja com as cores e pecas da cena; aqui so entra por cima do mapa, como as copias acima.
static const BausCena *bc;
static u8 portas[4];                        // portas automaticas ja abertas nesta cena (o numero delas tem o bit 15; C0:1649)
static inline u8 bau_aberto(const u16 *b) { if (b[1] & 0x8000) return portas[(b[1] >> 3) & 3] >> (b[1] & 7) & 1; return mem[1 + (b[1] >> 3)] >> (b[1] & 7) & 1; }
       // neste quadro da TV: ha algum bau ou porta aberto na cena? (quase nunca; a lista inteira era lida em cada fileira nova)
static void baus_faixa(u8 p, s16 c, s16 l, u16 *d, s16 n, const u8 desce, u8 ja)
{
    const u16 *b = bc->b;
    u16 i;
    if (bau_em != (u16)vtimer) { bau_em = vtimer; for (bau_ha = 0, i = bc->n; i-- && !bau_ha; b += BAU_PALAVRAS) bau_ha = bau_aberto(b); b = bc->b; }
    if (!bau_ha) return;
    for (i = bc->n; i--; b += BAU_PALAVRAS)
    {
        const s16 cc = (b[0] & 255) << 1, ll = ((b[0] >> 8) << 1) - r->topo; s16 k, ate;
        if (desce ? (u16)(c - cc) > 1 : (u16)(l - ll) > 1) continue;
        k = desce ? ll - l : cc - c; ate = k + 2; if (k < 0) k = 0; if (ate > n) ate = n;
        if (k >= ate || b[3] == 0xFFFF || !bau_aberto(b)) continue;      // FFFF: bau sem desenho no mapa
        for (; k < ate; k++) do_bloco(r->blocos + b[3] + (r->muitas ? b[3] << 1 : b[3]), p, desce ? ((l + k - ll) << 1) + (c - cc) : ((l - ll) << 1) + (c + k - cc), d + k, ja);
    }
}
u8 bau_da_frente(u8 bx, u8 by)              // o bau neste bloco (numero na lista da cena + 1) ou 0
{
    const u16 *b;
    u16 i;
    if (!bc || !cena->rola) return 0;
    for (i = 0, b = bc->b; i < bc->n; i++, b += BAU_PALAVRAS) if (b[0] == (bx | by << 8) && !(b[1] & 0x8000)) return i + 1;
    return 0;
}
const u16 *bau_dados(u8 k) { return bc->b + (k - 1) * BAU_PALAVRAS; }
void bau_desenha(u8 k)                      // acabou de abrir: redesenha as 4 celulas
{
    const u16 *b = bau_dados(k);
    retangulo((b[0] & 255) << 1, ((b[0] >> 8) << 1) - r->topo, 2, 2);
}
void porta_abre(u8 bx, u8 by)               // o passo do lider olha para este bloco: se for porta fechada, abre (C0:1649), com o som 53
{
    const u16 *b, *q;
    u16 i, j;
    u8 x0 = bx, x1 = bx, y0 = by, y1 = by;
    if (!bc || !cena->rola) return;
    for (i = 0, b = bc->b; i < bc->n; i++, b += BAU_PALAVRAS)
    {
        if (b[0] != (bx | by << 8) || !(b[1] & 0x8000) || !b[2] || bau_aberto(b)) continue;
        portas[(b[1] >> 3) & 3] |= 1 << (b[1] & 7);
        for (j = 0, q = bc->b; j < bc->n; j++, q += BAU_PALAVRAS)           // um retangulo so, da porta inteira: bloco a bloco custava ate 3 quadros
            if (q[1] == b[1])
            {
                const u8 x = q[0] & 255, y = q[0] >> 8;
                if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
            }
        retangulo(x0 << 1, (y0 << 1) - r->topo, (x1 - x0 + 1) << 1, (y1 - y0 + 1) << 1);
        efeito(0x53);
        return;
    }
}
// Fila propria das pecas do cenario: a ordem de copia fica pronta aqui (uns 80 ciclos) e fecha_quadro a junta a fila do SGDK.
// Pelo DMA_queueDmaFast cada peca custava ~1.300 ciclos; numa linha nova da 120 eram 17 a 24 pecas, e o quadro passava do tempo [CERTO: medido]
u32 cen_pecas_de[PECAS_MAX];                 // origem no cartucho, com o tamanho em palavras nos 8 bits de cima
u16 cen_pecas_para[PECAS_MAX], n_cen_pecas, cen_palavras;       // e quantas palavras elas somam
static inline __attribute__((always_inline)) void poe_peca(u32 de, u16 para, u16 n)
{
    cen_pecas_de[n_cen_pecas] = de | (u32)n << 24; cen_pecas_para[n_cen_pecas++] = para; cen_palavras += n;
}

// Copia seguida para a memoria de video pela mesma fila. A que nao cabe nela, ou que atravessa um pedaco de 128 KB, vai pelo SGDK
void poe_copia(const void *de, u16 para, u16 n)
{
    const u32 a = (u32)de & 0xFFFFFF;
    if (n > 255 && n < 511) { poe_copia(de, para, 240); poe_copia((const u16 *)de + 240, para + 480, n - 240); return; }
    if (n < 256 && n_cen_pecas < PECAS_MAX - 1 && !((a ^ (a + n + n - 1)) >> 17)) poe_peca(a, para, n);
    else DMA_transfer(DMA_QUEUE, DMA_VRAM, (void *)de, para, n, 2);
}

extern void coze_par(const u8 *fonte, const u8 *tabela, u32 *d), coze_cor(const u8 *fonte, const u8 *tabela, u32 *d), coze_luz(const u8 *fonte, const u8 *tabela, u32 *d, const u8 *f3);     // coze.s
// Os blocos de uma faixa, tirados dos pedacos. As duas camadas usam os mesmos: a segunda ja acha pronto
static u32 blocos_de;
static const u16 *junta_blocos(u16 x, u16 y, u8 n, const u8 desce)
{
    u16 *d = rasc->blocos; const u32 de = (u32)(x | y << 8) << 16 | (u16)(n << 1 | desce | 0x4000); const u16 *i; u8 k;
    if (de == blocos_de) return d;
    blocos_de = de; i = r->indice + (y >> 1);
    if (desce && r->muitas < 2)             // o caso comum, sem contas repetidas: eram uns 500 ciclos por bloco
    {
        const u16 *const mp = r->mapas + (x >> 2); const u8 *const pc = (const u8 *)r->pecas; const u16 q3 = (x & 3) == 3 ? 0 : (x & 3) << 1; u16 e;
        #define PEDACO_(m) (const u16 *)(pc + (s16)((e = mp[m], (u16)(e + e + e)) << 2))
        #define BLOCO_(q) if ((x & 3) == 3) *d++ = QUARTO(q) << 2; else *d++ = *(const u16 *)((const u8 *)(q) + q3) << 2 & 0x3FFC
        const u16 *q;
        if (y & 1) { q = PEDACO_(*i++) + 3; BLOCO_(q); n--; }
        for (; n > 1; n -= 2) { q = PEDACO_(*i++); BLOCO_(q); q += 3; BLOCO_(q); }
        if (n) { q = PEDACO_(*i); BLOCO_(q); }
        if (r->muitas) for (u16 *z = rasc->blocos; z < d; z++) *z += *z >> 1;             // la cada bloco tem 6 bytes, e nao 4 (lugar_bloco)
        return rasc->blocos;
    }
    if (desce)
        for (k = x & 3, x >>= 2, y &= 1; n; y = 0)
        {
            const u16 *q = fileira_de(r, (r->mapas + *i++)[x], y); *d++ = lugar_bloco(r, do_pedaco(r, q, k)); n--;
            if (!y && n) { q += r->muitas > 1 ? 4 : 3; *d++ = lugar_bloco(r, do_pedaco(r, q, k)); n--; }
        }
    else
        for (i = r->mapas + *i + (x >> 2), y &= 1, k = x & 3; n; k = 0)
        {
            const u16 *q = fileira_de(r, *i++, y);
            if (r->muitas < 2 && !k && n >= 4)
            {
                *d++ = q[0] << 2 & 0x3FFC; *d++ = q[1] << 2 & 0x3FFC; *d++ = q[2] << 2 & 0x3FFC; *d++ = QUARTO(q) << 2; n -= 4;
                if (r->muitas) { d[-4] += d[-4] >> 1; d[-3] += d[-3] >> 1; d[-2] += d[-2] >> 1; d[-1] += d[-1] >> 1; }
                continue;
            }
            for (; k < 4 && n; k++, n--) *d++ = lugar_bloco(r, do_pedaco(r, q, k));
        }
    return rasc->blocos;
}

#define RECEITA(t) const u8 *const rc = r->receitas + (u32)(t) + (u32)(t) + (u32)(t); const u16 c12 = rc[0] << 4 | rc[1] >> 4, d12 = (rc[1] & 15) << 8 | rc[2]
static void coze(u16 t, u32 *d)             // o desenho t, montado da receita (converter.py): 12 bits do par (camada 3 + 1, tabela de cores) e 12 do desenho do SNES
{
    RECEITA(t);
    if (c12 >= 0xFE0)               // ate 4 cores: as cores e 2 bits por ponto (converter.py, quatro); a tabela faz dois pontos de cada vez
    {
        const u16 *const s = r->quatro + (u32)mulu((c12 & 15) << 12 | d12, 9); const u16 c = s[0]; const u8 *a = (const u8 *)(s + 1); u8 *z = (u8 *)d, par[16], *p = par; s16 i, k;
        for (i = 12; i >= 0; i -= 4) { const u8 x = c >> i << 4; for (k = 12; k >= 0; k -= 4) *p++ = x | (c >> k & 15); }
        for (i = 15; i >= 0; i--) { const u8 x = *a++; *z++ = par[x >> 4]; *z++ = par[x & 15]; }
        return;
    }
    const u16 *const in = (const u16 *)(r->ingredientes + c12); const u16 f3 = in[0], tab = in[1]; const u8 *const f = (const u8 *)cena->tiles + ((u32)d12 << 5);
    { const u8 b = banco_fisico[r->banco_f]; if (SYS_getBank(4) != b) SYS_setBank(4, b); }      // os desenhos do SNES moram na janela das figuras, trocada na hora do uso
    if (f3) coze_luz(f, r->tab_luz + ((u32)(tab >> 2) << 8) + ((tab & 3) << 2), d, r->fonte3 + ((u32)(f3 - 1) << 5));
    else if (tab < r->n_par) coze_par(f, r->tab_par + (tab << 8), d);
    else { const u16 tab2 = tab - r->n_par; coze_cor(f, r->tab_cor + ((tab2 >> 4) << 8) + (tab2 & 15), d); }
}

static __attribute__((noinline)) void carrega_peca(u16 t, u16 l, u8 ja)        // a peca t vai para o lugar l da memoria de video
{
    MR(3);
    RECEITA(t);
    if (c12 >= 0xFF0)              // ja vem pronto do cartucho (converter.py, prontas)
    {
        const u32 *const q = r->prontas + ((u32)((c12 & 15) << 12 | d12) << 3);
        dono[l] = t << 1;
        if (ja || n_cen_pecas >= PECAS_MAX - 1) { u16 sr; SEM_CORTE(sr); DMA_doDma(DMA_VRAM, (void *)q, l << 5, 16, 2); COM_CORTE(sr); } else poe_peca((u32)q, l << 5, 16);
        return;
    }
    u32 *b = ja || n_cen_pecas >= PECAS_MAX - 1 ? NULL : (u32 *)rola_temp(16);         // o buffer do SGDK zera a cada quadro
    dono[l] = t << 1;
    if (!b) { u32 q[8]; u16 sr; coze(t, q); SEM_CORTE(sr); DMA_doDma(DMA_VRAM, q, l << 5, 16, 2); COM_CORTE(sr); return; }
    coze(t, b); poe_peca((u32)b & 0xFFFFFF, l << 5, 16);        // o byte de cima do endereco e do tamanho
}

// n celulas do mapa a partir de (c, l), em d. desce: uma coluna, para baixo; senao uma linha, para a direita. Le um bloco de cada vez
// (2 celulas). A peca que falta so e anotada, e vai para a fila de copia depois do laco: com a copia dentro dele faltavam registradores e cada coluna
// nova custava 8 linhas de TV a mais
#define ADI_CHEIO 236                       // e ate aqui o pedaco da fileira que ja tem hora para aparecer
#define ADI_LINHA 196                       // a preparacao das fileiras em volta para quando o quadro ja gastou isto, de 262 linhas de TV
// adiando:                          // 1: preparando; 2: acabou o tempo e ficou desenho por montar
static u8 adi_ate;              // ate que linha do quadro vale montar agora
static u8 adi_max;                          // quantos desenhos ainda cabem neste quadro: a copia deles come o comeco do quadro seguinte
extern u32 t_copia;
static inline u16 gasto(void) { const u16 v = GET_VCOUNTER; return vtimer != t_copia ? 254 : v < 224 ? v + 38 : v - 224; }
static void falta_carrega(const u16 *g, const u16 *f, u8 ja)       // as pecas anotadas vao para a fila de copia
{
    for (; g < f; g += 2)
    {
        if (adiando && (!adi_max-- || gasto() >= adi_ate)) { for (; g < f; g += 2) dono[g[1]] = 0xFFFF; adiando = 2; break; }       // fica para o proximo quadro
        carrega_peca(*g >> 1, g[1], ja);
    }
}
extern u32 mapa_desce(u32 pares, u32 sobra, u32 impar, u16 *falta, u16 *d, u8 *don, const u16 *i, const u8 *lug, const u8 *me, const u8 *bl), mapa_anda(u32 pares, u32 sobra, u32 impar, u16 *falta, u16 *d, u8 *don, const u16 *i, const u8 *lug, const u8 *me, const u8 *bl);
extern u32 mapa_desce_m(u32 pares, u32 sobra, u32 impar, u16 *falta, u16 *d, u8 *don, const u16 *i, const u8 *lug, const u8 *me, const u8 *bl), mapa_anda_m(u32 pares, u32 sobra, u32 impar, u16 *falta, u16 *d, u8 *don, const u16 *i, const u8 *lug, const u8 *me, const u8 *bl);      // com muitas paginas, 'lug' e a lista do trecho de cada uma     // mapa.s
_Static_assert(TILE_MEXE == 1408, "mapa.s tem este numero");
static __attribute__((noinline)) void mapa_rapido(u8 p, s16 c, s16 l, u16 *d, u16 n, const u8 desce, u8 ja)
{
    const u16 im = (desce ? l : c) & 1, *i; u16 m; u16 *const falta = rasc->falta;
    if (!n) return;
    i = junta_blocos(MEIO(c), MEIO(l + (s16)r->topo), MEIO(im + n + 1), desce); m = n - im;
    const u8 *const me = (const u8 *)(r->metades + (desce ? c & 1 : (l & 1) << 1)), *const bl = (const u8 *)r->blocos + (p ? 2 : 0);
    const u16 *const f = (const u16 *)(r->muitas ? desce ? mapa_desce_m : mapa_anda_m : desce ? mapa_desce : mapa_anda)(m >> 1, m & 1, im, falta, d, (u8 *)dono, i, (const u8 *)r->lugar, me, bl);
    asm volatile("" : : : "memory");
    if (f != falta) falta_carrega(falta, f, ja);
}
static void do_bloco(const u16 *b, u8 p, u16 qual, u16 *d, u8 ja)       // uma celula (0 a 3) da camada p de um bloco (baus e areas)
{
    const u16 h = METADE(r, b, p), w = r->metades[(h >> 1 & 0x7FFC) + qual], t = (w & 0x7FF) | (h & 7) << 11, l = w & 0x7FF ? LUGAR(r, w, h) : 0;
    if (l < TILE_MEXE && l && dono[l] != t << 1) carrega_peca(t, l, ja);
    *d = (w & 0xF800) | l;
}
static inline void mapa_coluna(u8 p, s16 c, s16 l, u16 *d, u16 n, u8 ja)
{ mapa_rapido(p, c, l, d, n, TRUE, ja); }
static inline void mapa_linha(u8 p, s16 c, s16 l, u16 *d, u16 n, u8 ja)
{ mapa_rapido(p, c, l, d, n, FALSE, ja); }
// n celulas do mapa como estao agora: o mapa de sempre, as copias do roteiro e os baus e portas abertos
static void chao_faixa(u8 p, s16 c, s16 l, u16 *d, s16 n, const u8 desce, u8 ja, u16 i)      // so o que as areas cheias (maiores que a tela, sem buracos) deixam ver: os desenhos de baixo dividem lugar com os delas
{
    const AreaCena *a = r->areas + i;
    if (n <= 0) return;
    if (areas_on) for (; i < r->n_areas; i++, a++)
    {
        if (!a->cheia || !area_e[i]) continue;
        const s16 ax = a->x << 1, ay = (a->y << 1) - r->topo, w = a->w << 1, h = a->h << 1; s16 k, ate;
        if (desce ? (u16)(c - ax) >= (u16)w : (u16)(l - ay) >= (u16)h) continue;
        k = desce ? ay - l : ax - c; ate = k + (desce ? h : w); if (k < 0) k = 0; if (ate > n) ate = n;
        if (k >= ate) continue;
        chao_faixa(p, c, l, d, k, desce, ja, i + 1);
        if (desce) l += ate; else c += ate;
        d += ate; n -= ate; if (n <= 0) return;
    }
    if (desce) mapa_coluna(p, c, l, d, n, ja); else mapa_linha(p, c, l, d, n, ja);
}
static void faixa(u8 p, s16 c, s16 l, u16 *d, s16 n, const u8 desce, u8 ja)
{
    if (areas_on) chao_faixa(p, c, l, d, n, desce, ja, 0); else if (desce) mapa_coluna(p, c, l, d, n, ja); else mapa_linha(p, c, l, d, n, ja);
    if (areas_on) areas_faixa(p, c, l, d, n, desce, ja);
    if (bc) baus_faixa(p, c, l, d, n, desce, ja);
}

// A camada que anda sozinha (ceu, agua, fundo): fica no plano de tras, com rolagem propria, e os desenhos dela nunca saem da memoria de video. O mapa dela se repete.
static s32 solta_x, solta_y;                // em 1/16 de ponto, sem a camera
static s16 empurra_x, empurra_y;            // quanto o E6 ja levou a camera: a camada solta nao vai junto, tem o empurrao dela
static s8 solta_ex, solta_ey;
void rola_desliza(s8 x, s8 y, u8 camadas, u8 quadros)      // E6 (C0:3DF4): empurra as camadas marcadas; sem quadros, ate o proximo
{
    creditos_desliza(x, y, camadas, quadros); if (camadas & 4) facho_empurra(x, y, quadros);
    if (camadas & 1) { desliza_x = x; desliza_y = y; }
    if (camadas == 255 || (cena->rola && cena->rola->solta && camadas & cena->rola->solta->bit)) { solta_ex = x; solta_ey = y; }
    desliza_t = quadros;
}
static s16 solta_cx, solta_cy;              // a camera na entrada (para a que anda na metade)
#define PLANOS (r->solta ? 1 : 2)
static void solta_poe(u8 ja)
{
    const CamadaSolta *const s = r->solta; s16 x = solta_x >> 4, y = solta_y >> 4, l, n;
    if (rasc->presa[0]) { rolagem[1] = rolagem[0] - ((rasc->presa[0] >> 1) << 3); rolagem[3] = rolagem[2] + (rasc->presa[1] << 3); return; }      // golpe com camada 3: parada, com o cenario por cima
    const s16 cx = cam_x - empurra_x, cy = cam_y - empurra_y;
    if (s->modo & 1) { x += cx + abalo_x; y += cy + abalo_y; if (s->modo == 3) { x -= solta_cx; y -= solta_cy; } }      // 3: tem passo proprio e comeca no canto do mapa dela
    else if (s->modo == 2) { x = solta_x >> 5; y = solta_y >> 5; x += (solta_cx >> 1 & ~15) + ((cx - solta_cx) >> 1); y += (solta_cy >> 4 << 3) + ((cy - solta_cy) >> 1); }       // C0:93E1: na metade anda tudo pela metade, tambem o passo dela e o empurrao do E6
    y++;                                    // o SNES nao mostra a primeira linha
    rolagem[1] = -x; rolagem[3] = y;
    for (l = y >> 3, n = 29; n; n--, l++)
    {
        const u16 m = l & (s->alt == 96 ? 0x7FFF : s->alt - 1), q = s->alt == 96 ? (u16)(l + 960) % 96 : m;
        if (rasc->solta_l[l & 31] == q + 1) continue;
        rasc->solta_l[l & 31] = q + 1;
        const u16 *m8 = s->mapa + ((u32)s->linhas[q] << 3); u32 b[32], *z = ja ? b : (u32 *)rola_temp(64); u8 k;       // a linha sao 8 trechos de 8 celulas
        if (!z) { rasc->solta_l[l & 31] = 0; continue; }          // o buffer do SGDK acabou neste quadro: a linha entra no proximo
        { u32 *y8 = z; for (k = 8; k; k--) { const u32 *t = (const u32 *)(s->trechos + ((u32)*m8++ << 3)); *y8++ = *t++; *y8++ = *t++; *y8++ = *t++; *y8++ = *t; } }
        if (solta_quais) solta_trocada(s, q, (u16 *)z);
        asm volatile("" : : "a" (z) : "memory");              // sem isto o compilador joga fora o que so a copia do video le
        if (ja) DMA_doDma(DMA_VRAM, z, VDP_BG_B + ((l & 31) << 7), 64, 2); else poe_copia(z, VDP_BG_B + ((l & 31) << 7), 64);
    }
}
static void solta_inicia(void)
{
    solta_x = solta_y = empurra_x = empurra_y = 0; solta_cx = cam_x; solta_cy = cam_y;
}
void rola_solta_refaz(void) { memset(rasc->solta_l, 0, sizeof(rasc->solta_l)); }       // o plano de tras foi usado para outra coisa: linha por linha ele volta
void solta_salta(s16 y) { if (cena->rola && cena->rola->solta) solta_y = (s32)y << 4; }      // FF 99 e FF 9A (facho.c): o ceu vai de uma vez para outra altura do mapa dele
// camada3.c: a camada para e bate com as celulas do cenario; os desenhos dela ficam marcados como usados
s16 rola_solta_d(u8 y) { return !r->solta || !rasc->presa[0] ? 0 : y ? rasc->presa[1] : rasc->presa[0] >> 1; }
void rola_solta_prende(u8 *usado)
{
    const u16 *q = r->solta->desenhos; u16 n;
    rasc->presa[1] = (rolagem[3] - rolagem[2] + 4) >> 3; rasc->presa[0] = ((rolagem[0] - rolagem[1] + 4) >> 3) * 2 + 1;
    for (n = r->solta->n; n; n--, q += 2) if (q[1] < 640) usado[q[1] >> 5] |= 1 << (q[1] >> 2 & 7);
}
void rola_solta_larga(void) { rasc->presa[0] = 0; rola_solta_refaz(); }
static void solta_desenhos(void)
{
    const CamadaSolta *const s = r->solta; const u16 *q = s->desenhos; u16 n; rasc->presa[0] = 0;
    memset(rasc->solta_l, 0, sizeof(rasc->solta_l));
    for (n = s->n; n; n--, q += 2) carrega_peca(q[0], q[1], TRUE);
    solta_poe(TRUE);
}

static inline s16 dentro(s16 v, s16 tam) { while (v < 0) v += tam; while (v >= tam) v -= tam; return v; }       // a camera saiu do mapa: ele se repete, como no SNES
static void coluna(s16 c, u8 ja)
{
    u16 p; s16 l0 = lin, fim = lin + VE_A, i;
    if (!r->volta) { if (c < 0 || c >= r->larg) return; if (l0 < 0) l0 = 0; if (fim > r->alt) fim = r->alt; }
    const s16 cm = r->volta ? dentro(c, r->larg) : c;
    for (p = 0; p < PLANOS; p++)
    {
        if (pendente) copia_se_der(24);
        u16 *d = ja ? NULL : rola_temp(32); s16 l, n;      // memoria nova a cada chamada: num quadro com passo a mais (main.c) a segunda coluna apagava a primeira, ainda na fila
        if (!d) d = rasc->ordem_c[p];
        for (l = l0; l < fim; l += n)       // a coluna da memoria de video da a volta de 32 em 32
        {
            const s16 lm = r->volta ? dentro(l, r->alt) : l, a = 32 - (l & 31), b = r->alt - lm;
            n = fim - l; if (n > a) n = a; if (n > b) n = b;
            faixa(p, cm, lm, d + (l & 31), n, TRUE, ja);
        }
        for (i = fim > l0 ? fim : l0; i < l0 + 32; i++) d[i & 31] = 0;
        asm volatile("" : : "a" (d) : "memory");
        DMA_transfer(ja ? DMA : DMA_QUEUE, DMA_VRAM, d, (p ? VDP_BG_B : VDP_BG_A) + ((c & 63) << 1), 32, 128);
    }
}

static void linha(s16 l)
{
    u16 p, a; s16 c0 = col, fim = col + VE_L, lm = l;
    if (!r->volta) { if (l < 0 || l >= r->alt) return; if (c0 < 0) c0 = 0; if (fim > r->larg) fim = r->larg; if (fim <= c0) return; }
    else lm = dentro(l, r->alt);
    for (p = 0; p < PLANOS; p++)
    {
        if (pendente) copia_se_der(30);
        u16 *d = rola_temp(64 + 2); if (!d) d = rasc->ordem[p];
        const u16 onde = (p ? VDP_BG_B : VDP_BG_A) + ((l & 31) << 7), n = fim - c0; s16 c, q;
        for (c = c0; c < fim; c += q)
        {
            const s16 cm = r->volta ? dentro(c, r->larg) : c;
            q = min(fim - c, r->larg - cm); faixa(p, cm, lm, d + (c - c0), q, FALSE, FALSE);
        }
        marca(22);
        asm volatile("" : : "a" (d) : "memory");
        a = 64 - (c0 & 63); if (a > n) a = n;
        poe_copia(d, onde + ((c0 & 63) << 1), a);
        if (n > a) poe_copia(d + a, onde, n - a);
        marca(23);
    }
}

static u8 ve_m(u8 k)                        // os desenhos deste grupo podem aparecer na janela?
{
    const u8 *b = r->anima[k].caixa;
    if (r->volta && (col < 0 || lin < 0 || col + VE_L > r->larg || lin + VE_A > r->alt)) return TRUE;
    return b[0] <= col + VE_L && b[2] + 1 >= col && b[1] <= lin + VE_A && b[3] + 1 >= lin;
}

static void mexe(u8 k, u8 ja)               // manda o quadro atual dos desenhos que se mexem
{
    const AnimaCena *const a = &r->anima[k];
    const u32 *const q = a->dados + ((u32)mulu(a->quadro[passo_m[k]], a->n) << 3);
    if (ja) DMA_doDma(DMA_VRAM, (void *)q, (TILE_MEXE + a->de) << 5, a->n << 4, 2); else poe_copia(q, (TILE_MEXE + a->de) << 5, a->n << 4);
    deve_m[k] = 0;
}

// As fileiras e as colunas em volta da janela ficam prontas antes de aparecer, desenhos e mapa, um pedaco de cada vez: quando a camera chega nelas nao ha mais nada a fazer.
// O PC garante que os desenhos delas nao dividem lugar na memoria de video com nada da janela (cena_grande.py, folga), e o plano (64 x 32 celulas) e maior que a janela e as
// quatro fileiras (35 x 30). Antes so os desenhos eram adiantados, e so com sobra de tempo; o mapa se montava inteiro na chegada. Na Feira (uns 200 de 262 linhas de TV por
// quadro) isso dava 65 a 150 linhas num quadro so: um quadro perdido a cada 8 pontos, e o Crono parava e pulava ao correr [CERTO: medido na cena 5, 28/12/2026].
// Os cantos sao de duas fileiras: a de cima e a de baixo vao de col - 1 a col + VE_L, e as dos lados de lin - 1 a lin + VE_A.
#define PARTES 4                            // cada lado: 2 camadas x 2 metades (eram 8: com a conta em maquina, chamar custava mais que contar)
#define META_C 15                           // celulas de cada metade: 15 + 15 nas dos lados, 18 + 17 nas de cima e de baixo
#define META_L 18
static u8 adi[4], adi_lado;                 // partes prontas de cada lado (esquerda, direita, cima, baixo); o lado para onde a camera vai
static void poe_celulas(u8 p, s16 c, s16 l, const u16 *d, u16 n, const u8 desce)      // direto na memoria de video: sao 8 ou 9 palavras fora da janela, e na fila cada copia custa mais que isto
{
    const u16 base = p ? VDP_BG_B : VDP_BG_A;
    while (n)
    {
        u16 q = desce ? 32 - (l & 31) : 64 - (c & 63), k, sr; if (q > n) q = n;
        k = q; n -= q;
        SEM_CORTE(sr);
        *(vu16 *)0xC00004 = desce ? 0x8F80 : 0x8F02;
        *(vu32 *)0xC00004 = VDP_WRITE_VRAM_ADDR((u32)(base + ((l & 31) << 7) + ((c & 63) << 1)));
        do *(vu16 *)0xC00000 = *d++; while (--k);
        *(vu16 *)0xC00004 = 0x8F02;
        COM_CORTE(sr);
        if (desce) l += q; else c += q;
    }
}
static bool tira(u8 lado, u8 p, u8 de, u16 n)      // n celulas da fileira deste lado, da camada p, a partir da celula 'de'. FALSE: acabou o tempo e ficou desenho por montar
{
    const u8 desce = lado < 2; u16 cel[META_L], *b, *d; s16 c, l, i, q;
    MR(0);
    if (desce) { c = lado ? col + VE_L : col - 1; l = lin - 1 + de; }
    else { l = lado == 3 ? lin + VE_A : lin - 1; c = col - 1 + de; }
    b = n > 2 && n_cen_col < COLUNAS && n_cen_pecas < PECAS_MAX - 4 ? rola_temp(n) : NULL; d = b ? b : cel;
    if (r->volta) for (i = 0; i < (s16)n; i += q)
    {
        const s16 cm = dentro(desce ? c : c + i, r->larg), lm = dentro(desce ? l + i : l, r->alt);
        q = desce ? r->alt - lm : r->larg - cm; if (q > (s16)n - i) q = n - i;
        faixa(p, cm, lm, d + i, q, desce, FALSE);
    }
    else
    {
        const s16 a = desce ? l : c; s16 ini = a < 0 ? -a : 0, ate = (desce ? r->alt : r->larg) - a;       // fora do mapa: vazio
        if (ate > (s16)n) ate = n;
        if (desce ? c < 0 || c >= r->larg : l < 0 || l >= r->alt) ate = 0;
        if (ini || ate < (s16)n) memset(d, 0, n + n);
        if (ate > ini) faixa(p, desce ? c : c + ini, desce ? l + ini : l, d + ini, ate - ini, desce, FALSE);
    }
    if (adiando == 2) { MR(1); return FALSE; }
    asm volatile("" : : "a" (d) : "memory");
    if (!b) { poe_celulas(p, c, l, d, n, desce); return TRUE; }
    while (n)
    {
        const u16 onde = (p ? VDP_BG_B : VDP_BG_A) + ((l & 31) << 7) + ((c & 63) << 1); u16 k = desce ? 32 - (l & 31) : 64 - (c & 63);
        if (k > n) k = n;
        if (!desce) poe_copia(d, onde, k);
        else if (n_cen_col < COLUNAS) { Coluna *const z = &rasc->colunas[n_cen_col++]; z->de = d; z->para = onde; z->n = k; cen_palavras += k; }
        else poe_celulas(p, c, l, d, k, TRUE);
        n -= k; d += k; if (desce) l += k; else c += k;
    }
    return TRUE;
}
static bool pedaco(u8 lado, u8 k)           // a parte k deste lado
{
    if (k & 1 && r->solta) return TRUE;
    return lado < 2 ? tira(lado, k & 1, k & 2 ? META_C : 0, META_C) : tira(lado, k & 1, k & 2 ? META_L : 0, k & 2 ? VE_L + 2 - META_L : META_L);
}
static void completa(u8 lado) { while (adi[lado] < PARTES) { MR(2); if (pendente) copia_se_der(14); pedaco(lado, adi[lado]++); } }        // a camera chegou: o que faltou vai agora
static void ponta(u8 lado, u8 n)            // a janela andou uma celula para a direita ou para baixo e as metades contam do outro canto: falta a ultima celula da que ja estava pronta
{
    u8 p, m;
    for (p = 0; p < PLANOS; p++) { m = (adi[lado] + 1 - p) >> 1; if (m == 1) tira(lado, p, n - 1, 1); }     // com as duas prontas falta so o canto, que esta na fileira nova
}
static void anda_janela(u8 nc, u8 nl, s16 c, s16 l)       // a janela anda uma celula, para (c, l). nc: 1 esquerda, 2 direita; nl: 1 cima, 2 baixo
{
    if (nc) completa(nc - 1);
    if (nl) completa(nl + 1);
    col = c; lin = l;
    if (nc) { adi_lado = nc - 1; adi[adi_lado] = 0; adi[adi_lado ^ 1] = PARTES; }        // a que saiu da janela esta pronta
    if (nl) { adi_lado = nl + 1; adi[adi_lado] = 0; adi[adi_lado ^ 1] = PARTES; }
    if (nc == 2) { ponta(2, META_L); ponta(3, META_L); }
    if (nl == 2) { ponta(0, META_C); ponta(1, META_C); }
}
static u8 cota(s16 v, u16 resto, u8 feitas) // quantas partes por quadro para a fileira ficar pronta na hora, com a camera a v pontos por quadro
{
    u8 n = 1; const u8 q = v < 0 ? -v : v, x = v > 0 ? 8 - resto : resto + 1;
    if (!v || feitas >= PARTES) return 0;
    if (q < 8) n = divu(x + q - 1, q);
    return divu(PARTES - feitas + n - 1, n);
}
void rola_adianta(void)                     // no fim do quadro, antes de juntar a fila de copias
{
    u8 q, vez, lado, k, tem[2];
    static u8 espera;
    if (!(r = cena->rola) || menu_aberto || fita_on) return;
    // desenhos que se mexem: num quadro cheio ficam para o proximo, ate 3 vezes; o passo deles (rola_quadro) nao atrasa
    if (gasto() < 225 || espera >= 3) { for (k = espera = 0; k < r->n_anima; k++) if (deve_m[k] && ve_m(k)) mexe(k, FALSE); }
    else espera++;
    if (!r->folga) return;
    if (em_batalha) { memset(adi, 0, sizeof(adi)); return; }        // os golpes usam os lugares e o plano em volta da janela
    adi_max = 16; adi_ate = 255;
    // Para onde a camera anda, a fileira tem hora para aparecer: o que falta dela se divide pelos quadros que restam. Num quadro que ja vai cheio nao: o que faltar vai junto quando a camera chegar
    tem[0] = cota(ult_dx, cam_x & 7, adi[ult_dx > 0]); tem[1] = cota(ult_dy, (cam_y + 1) & 7, adi[2 + (ult_dy > 0)]);
    for (vez = 0; vez < 2; vez++)
        for (lado = vez ? 2 + (ult_dy > 0) : ult_dx > 0, q = tem[vez]; q && adi[lado] < PARTES; q--)
        {
            if (gasto() >= ADI_CHEIO) return;
            adiando = 1; k = pedaco(lado, adi[lado]); adiando = 0;
            if (!k) return;
            adi[lado]++;
        }
    adi_ate = ADI_LINHA;                    // o resto, com o tempo que sobra
    for (vez = 0, lado = adi_lado, q = 4; vez < 4; vez++, lado = (adi_lado + vez) & 3)
        for (; adi[lado] < PARTES; adi[lado]++, q--)
        {
            if (!q || gasto() >= ADI_LINHA) return;
            adiando = 1; k = pedaco(lado, adi[lado]); adiando = 0;
            if (!k) return;
        }
}

Coluna *rola_colunas(void) { return rasc->colunas; }
static void manda_rolagem(void)
{
    rolagem[0] = rolagem[1] = -cam_x - abalo_x; rolagem[2] = rolagem[3] = cam_y + abalo_y + 1 - (r->topo << 3);      // o SNES nao mostra a primeira linha
    if (r->solta) solta_poe(FALSE);
}

void rola_limites(void)                     // antes dos roteiros da cena: eles ja podem mudar tudo isto
{
    const Rola *const q = cena->rola;
    desliza_x = desliza_y = solta_ex = solta_ey = 0; desliza_t = 0;
    viva_para = 0;
    col = lin = -512;                       // a janela ainda e a da cena de antes: o que os roteiros mudarem agora entra inteiro no rola_refaz (a copia pintava por cima da tela nova: 86)
    if (!q) return;
    lim[0] = q->esq; lim[1] = q->dir; lim[2] = q->cima; lim[3] = q->fim;
    if (q->solta) { solta_px = q->solta->px; solta_py = q->solta->py; }
    { u8 k; for (k = 0; k < q->n_anima; k++) passo0[q->anima[k].num] = q->anima[k].passos[0] >> 8; }
}

void rola_poe(u16 m, u8 v)                  // o roteiro escreve na memoria da camera do SNES
{
    if (m >= 0x1D1A && m < 0x1D1E) lim[m - 0x1D1A] = v;
    else if (m >= 0x1D40) { if (m & 1) passo0[(m - 0x1D40) >> 1] = v; }
    else if (m >= 0x1D37 && m < 0x1D3B && cena->rola && cena->rola->solta && cena->rola->solta->bit == (m < 0x1D39 ? 2 : 4)) { if (m & 1) solta_px = v; else solta_py = v; }
}

void rola_inicia(void)                      // depois que o roteiro preparou a cena
{
    const u8 tx = entrada.x >> 8, ty = entrada.y >> 8;       // o SNES usa a entrada, mesmo que o roteiro ja tenha posto o lider em outro lugar (C0:7506 e 7553)
    u16 i;
    r = cena->rola;
    memset(portas, 0, sizeof(portas));
    for (i = 0, bc = NULL, bau_em = ~vtimer; i < N_BAUS_CENAS; i++) if (baus_cenas[i].cena == cena->numero) bc = &baus_cenas[i];
    cam_x = (tx <= lim[0] + 8 ? lim[0] : tx > lim[1] - 8 ? lim[1] - 15 : tx - 8) << 4;
    cam_y = (ty <= lim[2] + 8 ? lim[2] : ty > lim[3] - 6 ? lim[3] - 13 : ty - 8) << 4;
    passo_x = passo_y = 0; desl_fx = desl_fy = 0;
    if (r->solta) solta_inicia();
    camera_solta = FALSE; e5_fase = 0; trava_jogador = FALSE;
    memset(soma_m, 0, sizeof(soma_m)); memset(passo_m, 0, sizeof(passo_m)); memset(deve_m, 0, sizeof(deve_m)); fase_m = 0; memset(viva_conta, 0, sizeof(viva_conta));
}

void rola_refaz(void)                       // a janela inteira, com a tela desligada
{
    s16 c;
    memset(dono, 0, sizeof(dono)); memset(adi, 0, sizeof(adi)); facho_refaz(); blocos_de = 0;
    col = cam_x >> 3; lin = ((cam_y + 1) >> 3) - (s16)r->topo;
    for (c = col; c < col + VE_L; c++) coluna(c, TRUE);
    for (c = 0; c < r->n_anima; c++) mexe(c, TRUE);
    if (r->solta) solta_desenhos();
    manda_rolagem();
    VDP_setHorizontalScroll(BG_A, rolagem[0] - treme_x); VDP_setHorizontalScroll(BG_B, rolagem[1] - treme_x);
    VDP_setVerticalScroll(BG_A, rolagem[2] + treme_y); VDP_setVerticalScroll(BG_B, rolagem[3] + treme_y);
}


static void retangulo(s16 c0, s16 l0, u8 w, u8 h)     // redesenha so estas celulas do mapa (as que estao na janela)
{
    bau_em = vtimer; bau_ha = 1;            // algo acabou de mudar: olha a lista de novo
    s16 c, lb, l1 = l0 + h, lv0 = lin < 0 ? 0 : lin, lv1 = lin + VE_A;
    u8 p;
    if (c0 < col + VE_L + 1 && c0 + w >= col && l0 < lin + VE_A + 1 && l1 >= lin)       // pega as fileiras prontas em volta da janela: a que mudou se refaz
    {
        if (c0 < col) adi[0] = 0;
        if (c0 + w > col + VE_L) adi[1] = 0;
        if (l0 < lin) adi[2] = 0;
        if (l1 > lin + VE_A) adi[3] = 0;
    }
    if (l0 < lv0) l0 = lv0;
    if (l1 > lv1) l1 = lv1;
    if (l1 > r->alt) l1 = r->alt;
    for (; l0 < l1; l0 = lb)                // de 16 em 16 linhas
    {
        lb = min(l0 + 16, l1);
        for (c = c0; c < c0 + w; c++)
        {
            if (c < col || c >= col + VE_L || c < 0 || c >= r->larg) continue;
            for (p = 0; p < PLANOS; p++)
            {
                const u16 a = 32 - (l0 & 31), n = lb - l0, onde = (p ? VDP_BG_B : VDP_BG_A) + ((c & 63) << 1);
                faixa(p, c, l0, rasc->buf[p], n, TRUE, FALSE);
                DMA_transfer(DMA_QUEUE_COPY, DMA_VRAM, rasc->buf[p], onde + ((l0 & 31) << 7), n < a ? n : a, 128);
                if (n > a) DMA_transfer(DMA_QUEUE_COPY, DMA_VRAM, rasc->buf[p] + a, onde, n - a, 128);
            }
        }
    }
}

static void lider_na_tela(u8 *x, u8 *y)     // lugar do lider na tela, so o byte de baixo; fora da vista o original guarda o x de antes e y 223 (0A00 e 0A80)
{
    const Objeto *const o = OBJP(lider); static u8 lx;
    *y = 223;
    if (o->na_tela) { lx = ((o->x - passo_x) >> 4) - cam_x; *y = ((o->y - passo_y) >> 4) - cam_y; }
    *x = lx;
}

static void e5_alvo(void)                   // ate o proximo bloco inteiro: se o roteiro leva a camera (E7), no rumo dela (C0:91AC); senao, para o lado da tela em que o lider esta (C0:885A)
{                                           // [CERTO: 206, a camera descia e o nosso a puxava 32 pontos para tras]
    u8 x = 0, y = 0;
    if (lider != NADA) lider_na_tela(&x, &y);
    e5_ax = (cam_x + ((camera_solta ? alvo_x > cam_x >> 4 : x >= 128) ? 15 : 0)) & ~15; e5_ay = (cam_y + ((camera_solta ? alvo_y > cam_y >> 4 : y >= 136) ? 15 : 0)) & ~15;
}

void rola_copia(u8 n, u8 col, u8 larg, u8 lin, u8 alt, u8 troca)      // E5 com rolagem: o desenho so troca depois que a camera chega a um bloco inteiro
{
    if (!(r = cena->rola)) return;
    e5_n = n; e5_col = col; e5_larg = larg; e5_lin = lin; e5_alt = alt; e5_troca = troca; e5_q = 0; e5_fase = 1;
}

void rola_alinha(void)                      // D8: antes da luta a camera acaba num bloco inteiro, com a cena parada
{
    if (!cena->rola || lider == NADA || e5_fase) return;
    e5_alvo();
    e5_fase = 3; while (cam_x != e5_ax || cam_y != e5_ay) { rola_quadro(); quadro(); } e5_fase = 0;
}

static void passo_e5(s16 *dx, s16 *dy)      // um quadro do E5 (SNES: trava o jogador; o eixo em que a camera ja andava segue sem parar, o outro
{                                           // comeca no quadro seguinte; porta da 120 e prato da 123) [CERTO: medido]
    if (e5_fase == 3) { *dx = e5_ax > cam_x ? 1 : e5_ax < cam_x ? -1 : 0; *dy = e5_ay > cam_y ? 1 : e5_ay < cam_y ? -1 : 0; return; }
    e5_q++;
    if (e5_fase == 1)
    {
        if (e5_q == 1)                      // ate o proximo bloco inteiro, para o lado da tela em que o lider esta (C0:885A); num bloco inteiro ela nao anda
        {
            e5_alvo(); trava_jogador = TRUE;
        }
        if (e5_q >= 2 || ult_dy) *dy = e5_ay > cam_y ? 1 : e5_ay < cam_y ? -1 : 0;
        if (e5_q >= 2 || ult_dx) *dx = e5_ax > cam_x ? 1 : e5_ax < cam_x ? -1 : 0;
        if (!*dx && !*dy && e5_q >= 2) { e5_fase = 2; e5_q = 0; }
        return;
    }
    if (e5_q == e5_troca) copia_mapa(e5_n);
    if (e5_q >= e5_troca + E5_SOLTA) { trava_jogador = FALSE; e5_fase = 0; }
}

static s16 eixo(s16 anda, s16 cam, s16 na_tela, s16 meio, u8 de, u8 ate, u8 tela)       // quanto a camera anda com o lider, num eixo
{
    const s16 b = cam >> 4;
    if (anda > 0)
    {
        if (b + tela > ate) return 0;
        if (b + tela == ate) return (cam & 15) + anda >= 16 ? 0 : anda;
        return na_tela > meio ? anda : 0;
    }
    if (anda < 0)
    {
        if (b < de) return 0;
        if (b == de) return (cam & 15) + anda < 0 ? 0 : anda;
        return na_tela < meio ? anda : 0;
    }
    return 0;
}

u8 camera_vai(u8 tx, u8 ty)                 // comando E7: a camera vai sozinha ate o bloco, 1 ponto por quadro. TRUE = chegou
{
    if (!r) return TRUE;
    camera_solta = camera_puxa = TRUE; alvo_x = tx; alvo_y = ty;
    return cam_x == tx << 4 && cam_y == ty << 4;
}

void camera_volta(void) { camera_solta = FALSE; }

static void poe_estado(const CorViva *v, u8 e)
{
    const u8 n = v->n & 63; const u16 *q = v->cores + mulu(e, n); u8 i;
    for (i = 0; i < n; i++) { if (!(v->n & 128)) cor_solta(v->vagas[i]); cor_viva(v->vagas[i], *q++); }
    cor_viva(0xFF, 0);
}
// Luta final (479): o tunel perde a cor junto com a vida do Lavos (D1:EA4B e EB4C). Uma fileira de cores por oitavo da vida, e de uma para a outra 32 passos, um a cada
// 8 quadros. Os numeros moram nas vagas de cores vivas que esta cena nao usa.
#define TU_DE viva_est[1]                   // fileira de gd_tunel de onde sai: 0 = o verde inteiro, 8 = quase preto, 9 = a dos claroes do fim
#define TU_PARA viva_est[2]                 // e a que vai
#define TU_FALTA viva_est[3]                // passos que faltam
#define TU_PEDE viva_est[4]                 // o fim da luta manda: fileira + 1
#define TU_CONTA viva_conta[1]
void tunel_pede(u8 f) { TU_PEDE = f + 1; TU_FALTA = f == 9 ? 0 : TU_FALTA; }
bool tunel_escuro(void) { return TU_PARA > 6; }
__attribute__((section(".gcc_except_table.tela_c"), noinline)) static u16 anda_cor(u16 x, u16 y, u16 d)    // de x para y, ate d de 31 em cada canal
{
    u16 c = 0, m;
    for (m = 31; ; m <<= 5, d <<= 5) { const u16 p = x & m, q = y & m; c |= q > p ? (q - p > d ? p + d : q) : p - q > d ? p - d : q; if (m == 0x7C00) return c; }
}
Era *era_memoria(void) { return (Era *)soma_m; }        // a 479 nao tem desenho que se mexe, e a entrada na cena ja deixa isto zerado
_Static_assert(sizeof(Era) <= sizeof(soma_m), "a memoria das epocas");
#ifdef ROM_ERAS_0
__attribute__((section(".gcc_except_table.tela_c"), noinline)) u16 tunel_medio(void) { return anda_cor(gd_tunel_medio[TU_DE], gd_tunel_medio[TU_FALTA ? TU_PARA : TU_DE], 32 - TU_FALTA); }     // a cor media dele agora (eras.c)
#endif
static __attribute__((noinline, optimize("O2"), section(".gcc_except_table.tela_c"))) void tunel_passo(const CorViva *v)
{
    static const u8 lugar[14] = {7, 6, 2, 10, 8, 4, 12, 1, 11, 9, 5, 3, 0, 13};      // onde cada cor do nosso tunel cai na roda do SNES
    MEMORIA; const u16 *a, *b; u8 i, k, n;
    era_passo();
    if (!(++TU_CONTA & (TU_PEDE ? 3 : 7)) && (TU_PEDE == 10 || !S(0x5D9B)))       // com um efeito de tela no ar as cores esperam
    {
        if (TU_FALTA) { if (!--TU_FALTA) TU_DE = TU_PARA; era_cores(); }
        else if (TU_PEDE || regras_estado != R_PARADA)
        {
            u8 f = 7;
            if (TU_PEDE) f = TU_PEDE - 1;
            else { const u16 parte = S16(0x5FB2) >> 3, vida = S16(0x5FB0); u16 soma = parte; while (vida >= soma && f) { soma += parte; f--; } }
            if (f != TU_DE) { TU_PARA = TU_PEDE ? f : TU_DE + (f > TU_DE ? 1 : -1); TU_FALTA = 32; }
        }
    }
    if (++viva_conta[0] < (TU_PEDE == 10 ? 1 : v->cada)) return;                  // nos claroes a roda anda todo quadro
    viva_conta[0] = 0; if (++viva_est[0] == v->estados) viva_est[0] = 0;
    if (!TU_DE && !TU_FALTA) { poe_estado(v, viva_est[0]); return; }
    a = gd_tunel + mulu(TU_DE, 14); b = gd_tunel + mulu(TU_FALTA ? TU_PARA : TU_DE, 14); n = 32 - TU_FALTA;
    for (i = 0; i < 14; i++)
    {
        u16 x, y; k = lugar[i] + viva_est[0]; if (k >= 14) k -= 14;
        x = a[k]; y = b[k];
        if (x != y) x = anda_cor(x, y, n);
        cor_viva(v->vagas[i], (x >> 1 & 0xE) | (x >> 2 & 0xE0) | (x >> 3 & 0xE00));
    }
    cor_viva(0xFF, 0);
}
void rola_cor(u8 k, u8 e)                   // 2E 8x e 4E do roteiro: cores do cenario trocadas de uma vez
{
    if ((r = cena->rola) && k < r->n_vivas) { if (e == 255) { viva_para |= 1 << k; return; } viva_est[k] = e; poe_estado(&r->vivas[k], e); }
}

void rola_cores(void)                       // a paleta da cena acabou de ser posta de novo (entrada, volta do menu): cada cor no estado em que estava
{
    const Rola *q = cena->rola; const u16 *c; u8 k, i;
    for (k = 0; k < q->n_vivas; k++) if (viva_est[k]) for (c = q->vivas[k].cores + mulu(viva_est[k], q->vivas[k].n & 63), i = 0; i < (q->vivas[k].n & 63); i++) paleta[q->vivas[k].vagas[i]] = *c++;
}

s16 rola_par[2][4]; u8 rola_vez, mapa_rola; // a rolagem que vai na fila {A, B: para o lado; A, B: para baixo}; o mapa-mundi (mundo.c) usa o mesmo lugar e pede por mapa_rola (1 = para baixo, 2 = as duas), que manda_quadro (tela.c) atende
static void poe_rolagem(void)               // a copia do quadro passado pode ainda nao ter ido (tela.c): cada pedido le o seu lugar
{
    s16 *const q = rola_par[rola_vez ^= 1];
    memcpy(q, rolagem, 8); poe_copia(q, VDP_HSCROLL_TABLE, 2); DMA_queueDma(DMA_VSRAM, q + 2, 0, 2, 2);
}
void rola_quadro(void)                      // uma vez por quadro, depois de mover todo mundo
{
    s16 dx = 0, dy = 0, c, l;
    u8 k;
    if (e5_fase || campo_treme) copia_ja();
    if (!(r = cena->rola)) return;
    if (pendente) sinal_liga();
    // depois do E7, o primeiro passo do jogador pelo controle devolve a camera a ele (SNES, 130: depois da luta do corredor ela segue o Crono)
    if (camera_solta && (passo_x || passo_y) && lider != NADA && (!camera_puxa || (cam_x == alvo_x << 4 && cam_y == alvo_y << 4))) camera_solta = FALSE;
    if (e5_fase) { passo_e5(&dx, &dy); passo_x = passo_y = 0; }
    else if (camera_solta)
    {
        const s16 ax = alvo_x << 4, ay = alvo_y << 4;
        if (camera_puxa) { dx = ax > cam_x ? 1 : ax < cam_x ? -1 : 0; dy = ay > cam_y ? 1 : ay < cam_y ? -1 : 0; if (!dx && !dy) camera_puxa = FALSE; }
    }
    else if (lider != NADA && (passo_x || passo_y))          // so o que o jogador andou pelo controle: quando o roteiro leva o Crono, a camera fica
    {
        u8 lx, ly; lider_na_tela(&lx, &ly);
        dx = eixo(passo_x >> 4, cam_x, lx, 128, lim[0], lim[1], 16);
        dy = eixo(passo_y >> 4, cam_y, ly, 136, lim[2], lim[3], 14);
    }
    if (desliza_x) { const s16 v = desl_fx + desliza_x; dx += v >> 4; empurra_x += v >> 4; desl_fx = v & 15; }
    if (desliza_y) { const s16 v = desl_fy + desliza_y; dy += v >> 4; empurra_y += v >> 4; desl_fy = v & 15; }
    if (r->solta) { solta_x += solta_px + solta_ex; solta_y += solta_py + solta_ey; }
    if (desliza_t && !--desliza_t) desliza_x = desliza_y = solta_ex = solta_ey = 0;
    // F4 (C0:91AC): o contador de quadros do SNES (0400) manda: bit 1 = para baixo, bit 2 = para o lado, um quadro sim e um nao; na borda de cima ou da esquerda do mapa nao treme
    { const u8 q = campo_treme && !(vtimer & 1) ? vtimer : 0; abalo_x = q & 4 && cam_x > 15; abalo_y = q & 2 && cam_y > 15; }
    passo_x = passo_y = 0; ult_dx = dx; ult_dy = dy;
    if (!dx && !dy && (r->solta || abalou != (abalo_x | abalo_y << 1)))
    {
        manda_rolagem();
        poe_rolagem();
    }
    abalou = abalo_x | abalo_y << 1;
    if (dx || dy)
    {
        u8 nc = 0, nl = 0;
        cam_x += dx; cam_y += dy;
        c = cam_x >> 3; l = ((cam_y + 1) >> 3) - (s16)r->topo;
        if (c != col) nc = c > col ? 2 : 1;
        if (l != lin) nl = l > lin ? 2 : 1;
        if (r->folga) { if (nc | nl) anda_janela(nc, nl, c, l); }
        else
        {
            col = c; lin = l;
            if (nc) coluna(nc == 2 ? c + VE_L - 1 : c, FALSE);
            if (nl) linha(nl == 2 ? l + VE_A - 1 : l);
        }
        marca(21);
        manda_rolagem();
        poe_rolagem();
    }
    sinal_manda = FALSE;
    for (k = 0; k < r->n_vivas; k++)        // cores que mudam sozinhas (FD:E39C)
    {
        const CorViva *const v = &r->vivas[k];
        if (luta_pede[2] & 1 && em_batalha) { tunel_passo(v); break; }
        if (!v->cada || viva_para >> k & 1 || ++viva_conta[k] != v->cada) continue;       // cada = 0: so o roteiro troca (rola_cor)
        viva_conta[k] = 0;
        if (++viva_est[k] == v->estados) viva_est[k] = 0;
        poe_estado(v, v->n & 64 && facho_on ? v->estados : viva_est[k]);     // luzes da camada 3: com a janela do facho ligada o SNES so soma a camada dentro dela; a linha depois do ultimo estado e a cor sem a luz
    }
    fase_m = (fase_m + 1) & 3;              // de 2 em 2 quadros, metade dos registros: cada um anda de 4 em 4
    if (!(fase_m & 1))
        for (k = 0; k < r->n_anima; k++)
        {
            const AnimaCena *const a = &r->anima[k];
            if ((a->num < 6) == (fase_m >> 1)) continue;
            const u8 f = (soma_m[k] >> 9) & 7;
            soma_m[k] += f ? a->passos[f] : (u16)passo0[a->num] << 8 | (u8)a->passos[0];
            if (a->quadro[f] != a->quadro[passo_m[k]]) deve_m[k] = 1;
            passo_m[k] = f;
        }
}

// ---- para o efeito de tela dos golpes (camada3.c), que toma o plano da frente com a camera parada
void *rola_rascunho(void) { return rasc->ordem; }       // 392 bytes que so coluna() e linha() usam
s16 rola_canto(u8 y) { return y ? lin : col; }
void rola_toma(u16 l) { dono[l] = 0xFFFF; memset(adi, 0, sizeof(adi)); }             // o desenho deste lugar vai ser outro: quem precisar do antigo carrega de novo
void rola_fileira(u8 k, u16 *a, u16 *b)                 // as VE_L celulas da fileira k da janela nas duas camadas, como o mapa as tem agora
{
    s16 l = lin + k, c0 = col, fim = col + VE_L, c, q; u8 p;
    memset(a, 0, VE_L * 2); memset(b, 0, VE_L * 2);
    if (!r || r != cena->rola) return;      // na preparacao da cena o mapa ainda e o de antes
    if (!r->volta) { if (l < 0 || l >= r->alt) return; if (c0 < 0) c0 = 0; if (fim > r->larg) fim = r->larg; if (fim <= c0) return; }
    else l = dentro(l, r->alt);
    for (p = 0; p < 2; p++) for (c = c0; c < fim; c += q)
    {
        const s16 cm = r->volta ? dentro(c, r->larg) : c;
        q = min(fim - c, r->larg - cm); faixa(p, cm, l, (p ? b : a) + (c - col), q, FALSE, FALSE);
    }
}
void rola_rolagem(s16 *v) { v[0] = rolagem[0]; v[1] = rolagem[1]; v[2] = rolagem[2]; v[3] = rolagem[3]; }

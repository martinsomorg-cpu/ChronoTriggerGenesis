// Cenario maior que a tela: camera, linhas e colunas novas, pecas e desenhos que se mexem. As regras da camera foram lidas no programa do original (C0:99DE e C0:7506).
// Cada peca tem um lugar fixo na memoria de video, calculado no PC (cena_grande.py): duas que aparecem juntas nunca dividem o mesmo lugar.
#include "jogo.h"
#ifdef MEDE
void marca(u8 k);
#else
#define marca(k)
#endif

#define VE_L 33                             // celulas de 8x8 que aparecem (a imagem acaba na linha 211)
#define VE_A 28
#define E5_SOLTA 3                          // quadros depois da troca do desenho: solta o jogador (porta da 120)
_Static_assert(TILE_LIVRE <= 640, "lugares demais");
static const Rola *r;
static u16 dono[640];                       // peca que esta em cada lugar
static s16 col, lin;                        // canto da janela, em celulas
static u16 ordem[2][64 + 2];                // linhas e colunas a caminho da memoria de video
static u16 ordem_c[2][32];
static s16 rolagem[4];
static u8 passo_m[2], falta_m[2], deve_m[2];   // deve: o quadro mudou mas os desenhos estavam longe da tela
s16 passo_x, passo_y;                       // quanto o jogador andou neste quadro, em 1/16
u8 camera_solta;                            // o roteiro esta mexendo na camera
static u8 alvo_x, alvo_y;
static u8 refaz_c = VE_L, copia;            // refaz_c: quantas colunas da janela ja foram redesenhadas depois de E4/E5 (VE_L = nenhuma)
static u8 e5_fase, e5_n, e5_col, e5_larg, e5_lin, e5_alt, e5_q, e5_troca, e5_y0 = 0xFF;      // e5_y0: copia na hora (origem e5_n, e5_y0)     // E5: 1 = camera indo, 2 = parada; e5_q conta os quadros da fase
static s16 e5_ax, e5_ay, ult_dx, ult_dy;    // ult_: o passo da camera no quadro anterior
u8 trava_jogador;

static inline u32 base(void) { return mulu(estado, mulu(r->larg, r->alt)) << 1; }      // mulu: a conta de 32 bits da biblioteca e lenta

// Copias de blocos feitas na hora (E4/E5 das cenas com muitas portas e alavancas, como a 130: cada uma por si, 2^7 estados nao cabem).
// Cada copia e um retangulo de destino que mostra outro lugar do proprio mapa (a origem fica fora da parte que a camera ve); vale para
// o desenho, a colisao e o que cobre a gente. Copia de um destino ja copiado leva a origem dele (35,14 -> 35,09 na 130) [CERTO: rot_130]
static void celulas(const u16 *m, u16 *d, u16 n, u16 passo, u8 ja);
#define MAX_REM 8
u8 rem_n, rem_ver;
static struct { u8 x, y, w, h, sx, sy; } rem[MAX_REM];
u8 rem_bloco(u8 *bx, u8 *by)               // bloco de 16 pontos do destino -> o da origem
{
    u8 i;
    for (i = 0; i < rem_n; i++)
        if ((u8)(*bx - rem[i].x) < rem[i].w && (u8)(*by - rem[i].y) < rem[i].h) { *bx += rem[i].sx - rem[i].x; *by += rem[i].sy - rem[i].y; return 1; }
    return 0;
}
u16 rem_cel(s16 c, s16 l)                   // celula do mapa (l a partir do topo) -> indice de onde ela vem
{
    const Rola *q = cena->rola;
    u8 bx = c >> 1, by = (l + q->topo) >> 1;
    if (rem_bloco(&bx, &by)) { c = (bx << 1) | (c & 1); l = ((by << 1) | ((l + q->topo) & 1)) - q->topo; }
    return mulu(l, q->larg) + c;
}
static void remenda(u8 p, s16 c, s16 la, s16 lb, u16 *d, u8 em_volta, u8 ja)   // coluna c, linhas la..lb-1, ja desenhadas em d: poe as copiadas
{
    u8 i;
    s16 l;
    for (i = 0; i < rem_n; i++)
    {
        s16 r0, r1;
        if ((u8)((c >> 1) - rem[i].x) >= rem[i].w) continue;
        r0 = (rem[i].y << 1) - r->topo; r1 = r0 + (rem[i].h << 1);
        for (l = max(r0, la); l < min(r1, lb); l++)
            celulas(cena->mapa + base() + (p ? mulu(r->larg, r->alt) : 0) + rem_cel(c, l), d + (em_volta ? l & 31 : l - la), 1, 1, ja);
    }
}
static void remenda_l(u8 p, s16 l, s16 ca, u16 n, u16 *d, u8 ja)      // linha l, colunas ca..ca+n-1 em d
{
    u8 i;
    s16 c;
    const u8 by = (l + r->topo) >> 1;
    for (i = 0; i < rem_n; i++)
    {
        if ((u8)(by - rem[i].y) >= rem[i].h) continue;
        for (c = max(rem[i].x << 1, ca); c < min((rem[i].x + rem[i].w) << 1, ca + (s16)n); c++)
            celulas(cena->mapa + base() + (p ? mulu(r->larg, r->alt) : 0) + rem_cel(c, l), d + (c - ca), 1, 1, ja);
    }
}
static void retangulo(s16 c0, s16 l0, u8 w, u8 h);

// Baus (C0:A73C e C0:16F0 no SNES): o bloco FE da camada 1 vira FF quando o bit dele em 7F0001 (mem[1..]) esta ligado. As 8 celulas do bau aberto
// vem do conversor (converter.py, BAUS_CEL), ja com as cores e pecas da cena; aqui so entram por cima do mapa, como as copias acima.
static const BausCena *bc;
static inline u8 bau_aberto(const u16 *b) { return mem[1 + (b[1] >> 3)] >> (b[1] & 7) & 1; }
static void remenda_bau(u8 p, s16 c, s16 la, s16 lb, u16 *d, u8 em_volta, u8 ja)   // coluna c, linhas la..lb-1
{
    const u16 *b = bc->b;
    u16 i;
    for (i = bc->n; i--; b += BAU_PALAVRAS)
    {
        const s16 cc = (b[0] & 255) << 1, ll = ((b[0] >> 8) << 1) - r->topo;
        s16 l;
        if ((u16)(c - cc) > 1 || !bau_aberto(b)) continue;
        for (l = max(ll, la); l < min(ll + 2, lb); l++) celulas(b + 3 + (p << 2) + ((l - ll) << 1) + (c - cc), d + (em_volta ? l & 31 : l - la), 1, 1, ja);
    }
}
static void remenda_bau_l(u8 p, s16 l, s16 ca, u16 n, u16 *d, u8 ja)                // linha l, colunas ca..ca+n-1
{
    const u16 *b = bc->b;
    u16 i;
    for (i = bc->n; i--; b += BAU_PALAVRAS)
    {
        const s16 cc = (b[0] & 255) << 1, ll = ((b[0] >> 8) << 1) - r->topo;
        s16 c;
        if ((u16)(l - ll) > 1 || !bau_aberto(b)) continue;
        for (c = max(cc, ca); c < min(cc + 2, ca + (s16)n); c++) celulas(b + 3 + (p << 2) + ((l - ll) << 1) + (c - cc), d + (c - ca), 1, 1, ja);
    }
}
u8 bau_da_frente(u8 bx, u8 by)              // o bau neste bloco (numero na lista da cena + 1) ou 0
{
    const u16 *b;
    u16 i;
    if (!bc || !cena->rola) return 0;
    for (i = 0, b = bc->b; i < bc->n; i++, b += BAU_PALAVRAS) if (b[0] == (bx | by << 8)) return i + 1;
    return 0;
}
const u16 *bau_dados(u8 k) { return bc->b + (k - 1) * BAU_PALAVRAS; }
void bau_desenha(u8 k)                      // acabou de abrir: redesenha as 4 celulas
{
    const u16 *b = bau_dados(k);
    retangulo((b[0] & 255) << 1, ((b[0] >> 8) << 1) - r->topo, 2, 2);
}
void copia_blocos(u8 x0, u8 y0, u8 w, u8 h, u8 dx, u8 dy)
{
    u8 i, sx = x0, sy = y0;
    for (i = 0; i < rem_n; i++)             // a origem e o destino de outra copia: vale o que aparece la
        if (rem[i].x == x0 && rem[i].y == y0 && rem[i].w == w && rem[i].h == h) { sx = rem[i].sx; sy = rem[i].sy; break; }
    for (i = 0; i < rem_n && !(rem[i].x == dx && rem[i].y == dy && rem[i].w == w && rem[i].h == h); i++);
    if (sx == dx && sy == dy) { if (i < rem_n) rem[i] = rem[--rem_n]; }     // voltou ao desenho de sempre
    else if (i < MAX_REM)
    {
        if (i == rem_n) rem_n++;
        rem[i].x = dx; rem[i].y = dy; rem[i].w = w; rem[i].h = h; rem[i].sx = sx; rem[i].sy = sy;
    }
    rem_ver++;
    if ((r = cena->rola)) retangulo(dx << 1, (dy << 1) - r->topo, w << 1, h << 1);
}

// Fila propria das pecas do cenario: a ordem de copia fica pronta aqui (uns 80 ciclos) e fecha_quadro a junta a fila do SGDK.
// Pelo DMA_queueDmaFast cada peca custava ~1.300 ciclos; numa linha nova da 120 eram 17 a 24 pecas, e o quadro passava do tempo [CERTO: medido, out/mede120.py]
u32 cen_pecas_de[PECAS_MAX];                 // origem no cartucho, com o tamanho em palavras nos 8 bits de cima
u16 cen_pecas_para[PECAS_MAX], n_cen_pecas;
static inline __attribute__((always_inline)) void poe_peca(u32 de, u16 para, u16 n)
{
    cen_pecas_de[n_cen_pecas] = de | (u32)n << 24; cen_pecas_para[n_cen_pecas++] = para;
}

static inline __attribute__((always_inline)) void carrega_peca(u16 t, u16 l, u8 ja)        // a peca t vai para o lugar l da memoria de video
{
    const u32 de = (u32)(cena->tiles + (t << 3));
    dono[l] = t;
    if (ja) { DMA_doDma(DMA_VRAM, (void *)de, l << 5, 16, 2); return; }
    if (n_cen_pecas >= PECAS_MAX - 1) { DMA_queueDma(DMA_VRAM, (void *)de, l << 5, 16, 2); return; }    // nao deve acontecer: a fila do SGDK ainda leva
    if ((de & 0x1FFFF) > 0x1FFE0)           // atravessa um bloco de 128 KB: duas copias, na ordem
    {
        const u16 a = (0x20000 - (de & 0x1FFFF)) >> 1;
        poe_peca(de, l << 5, a); poe_peca(de + (a << 1), (l << 5) + (a << 1), 16 - a);
    }
    else poe_peca(de, l << 5, 16);
}

static void celulas(const u16 *m, u16 *d, u16 n, u16 passo, u8 ja)       // n palavras do mapa (passo: de uma para a outra) viram palavras da tela
{                                           // e garante que cada peca esta na memoria de video (o laco mais quente da rolagem)
    const u8 *const lug = (const u8 *)r->lugar;
    const u8 *const don = (const u8 *)dono;
    passo <<= 1;
    while (n--)
    {
        const u16 w = *m, o = (w << 1) & 0xFFE, l = *(const u16 *)(lug + o);
        if (l < TILE_MEXE && *(const u16 *)(don + (l << 1)) != (o >> 1) && o) carrega_peca(o >> 1, l, ja);
        *d++ = (w & 0xF800) | l;
        m = (const u16 *)((const u8 *)m + passo);
    }
}

u16 rola_celula(u8 plano, u16 i) { const u16 m = cena->mapa[base() + (plano ? mulu(r->larg, r->alt) : 0) + i]; return (m & 0xF800) | r->lugar[m & 0x7FF]; }

static void coluna(s16 c, u8 ja)
{
    u16 p, i, l0 = lin < 0 ? 0 : lin;
    if (c < 0 || c >= r->larg) return;
    for (p = 0; p < 2; p++)
    {
        const u16 *m = cena->mapa + base() + (p ? mulu(r->larg, r->alt) : 0) + mulu(l0, r->larg) + c;
        u16 *d = ordem_c[p];
        u16 fim = l0 + VE_A; if (fim > r->alt) fim = r->alt;
        if (fim > l0)
        {
            const u16 a = 32 - (l0 & 31), n = fim - l0;       // a coluna da memoria de video da a volta de 32 em 32
            celulas(m, d + (l0 & 31), n < a ? n : a, r->larg, ja);
            if (n > a) celulas(m + mulu(a, r->larg), d, n - a, r->larg, ja);
            if (rem_n) remenda(p, c, l0, fim, d, 1, ja);
            if (bc) remenda_bau(p, c, l0, fim, d, 1, ja);
        }
        for (i = fim > l0 ? fim : l0; i < l0 + 32; i++) d[i & 31] = 0;
        DMA_transfer(ja ? DMA : copia ? DMA_QUEUE_COPY : DMA_QUEUE, DMA_VRAM, d, (p ? VDP_BG_B : VDP_BG_A) + ((c & 63) << 1), 32, 128);
    }
}

static void linha(s16 l, u8 ja)
{
    u16 p, i, c0 = col < 0 ? 0 : col, n;
    if (l < 0 || l >= r->alt) return;
    n = r->larg - c0; if (n > VE_L) n = VE_L;
    for (p = 0; p < 2; p++)
    {
        const u16 *m = cena->mapa + base() + (p ? mulu(r->larg, r->alt) : 0) + mulu(l, r->larg) + c0;
        u16 *d = ordem[p], c = c0 & 63, a = 64 - c;
        const u16 onde = (p ? VDP_BG_B : VDP_BG_A) + ((l & 31) << 7);
        celulas(m, d, n, 1, ja);
        if (rem_n) remenda_l(p, l, c0, n, d, ja);
        if (bc) remenda_bau_l(p, l, c0, n, d, ja);
        marca(22);
        if (a > n) a = n;
        DMA_transfer(ja ? DMA : DMA_QUEUE, DMA_VRAM, d, onde + (c << 1), a, 2);
        if (n > a) DMA_transfer(ja ? DMA : DMA_QUEUE, DMA_VRAM, d + a, onde, n - a, 2);
        marca(23);
    }
}

static u8 ve_m(u8 k)                        // os desenhos deste grupo podem aparecer na janela?
{
    const u8 *b = r->caixa[k];
    return b[0] <= col + VE_L && b[2] + 1 >= col && b[1] <= lin + VE_A && b[3] + 1 >= lin;
}

static void mexe(u8 k, u8 ja)               // manda o quadro atual dos desenhos que se mexem
{
    const u16 total = r->n_mexe[0] + r->n_mexe[1], n = r->n_mexe[k], de = k ? r->n_mexe[0] : 0;
    if (n) DMA_transfer(ja ? DMA : DMA_QUEUE, DMA_VRAM, (void *)(r->mexe + ((u32)(mulu(passo_m[k], total) + de) << 3)), (TILE_MEXE + de) << 5, n << 4, 2);
}

static void manda_rolagem(void)
{
    rolagem[0] = rolagem[1] = -cam_x; rolagem[2] = rolagem[3] = cam_y + 1 - (r->topo << 3);      // o SNES nao mostra a primeira linha
}

void rola_inicia(void)                      // depois que o roteiro preparou a cena
{
    const Objeto *o = &obj[lider == NADA ? cena->roteiro->hero1 : lider];
    const u8 tx = o->x >> 8, ty = o->y >> 8;
    u16 i;
    r = cena->rola;
    for (i = 0, bc = NULL; i < N_BAUS_CENAS; i++) if (baus_cenas[i].cena == cena->numero) bc = &baus_cenas[i];
    cam_x = (tx <= r->esq + 8 ? r->esq : tx > r->dir - 8 ? r->dir - 15 : tx - 8) << 4;
    cam_y = (ty <= r->cima + 8 ? r->cima : ty > r->fim - 6 ? r->fim - 13 : ty - 8) << 4;
    passo_x = passo_y = 0;
    camera_solta = FALSE; refaz_c = VE_L; e5_fase = 0; trava_jogador = FALSE;
    for (i = 0; i < 2; i++) { passo_m[i] = 0; falta_m[i] = r->tempos[i][0] + i; }
}

void rola_refaz(void)                       // a janela inteira, com a tela desligada
{
    s16 c;
    memset(dono, 0, sizeof(dono));
    col = cam_x >> 3; lin = ((cam_y + 1) >> 3) - (s16)r->topo;
    for (c = col; c < col + VE_L; c++) coluna(c, TRUE);
    mexe(0, TRUE); mexe(1, TRUE); deve_m[0] = deve_m[1] = 0;
    manda_rolagem();
    VDP_setHorizontalScroll(BG_A, rolagem[0]); VDP_setHorizontalScroll(BG_B, rolagem[1]);
    VDP_setVerticalScroll(BG_A, rolagem[2]); VDP_setVerticalScroll(BG_B, rolagem[3]);
}

void rola_estado(void) { refaz_c = 0; }     // o roteiro trocou o desenho do cenario (E4/E5): a janela inteira de novo, 4 colunas por quadro

static void retangulo(s16 c0, s16 l0, u8 w, u8 h)     // redesenha so estas celulas do mapa (as que estao na janela)
{
    static u16 buf[2][16];
    s16 c, l1 = l0 + h, lv0 = lin < 0 ? 0 : lin, lv1 = lin + VE_A;
    u8 p;
    if (l0 < lv0) l0 = lv0;
    if (l1 > lv1) l1 = lv1;
    if (l1 > r->alt) l1 = r->alt;
    if (l1 <= l0 || l1 - l0 > 16) return;
    for (c = c0; c < c0 + w; c++)
    {
        if (c < col || c >= col + VE_L || c < 0 || c >= r->larg) continue;
        for (p = 0; p < 2; p++)
        {
            const u16 *m = cena->mapa + base() + (p ? mulu(r->larg, r->alt) : 0) + mulu(l0, r->larg) + c;
            const u16 a = 32 - (l0 & 31), n = l1 - l0, onde = (p ? VDP_BG_B : VDP_BG_A) + ((c & 63) << 1);
            celulas(m, buf[p], n, r->larg, FALSE);
            if (rem_n) remenda(p, c, l0, l1, buf[p], 0, FALSE);
            if (bc) remenda_bau(p, c, l0, l1, buf[p], 0, FALSE);
            DMA_transfer(DMA_QUEUE_COPY, DMA_VRAM, buf[p], onde + ((l0 & 31) << 7), n < a ? n : a, 128);
            if (n > a) DMA_transfer(DMA_QUEUE_COPY, DMA_VRAM, buf[p] + a, onde, n - a, 128);
        }
    }
}

static s16 centro(u8 t, u8 de, u8 ate, u8 meia, u8 tela)        // a camera da entrada da cena num eixo (rola_inicia), em pontos
{
    return (t <= de + 8 ? de : t > ate - meia ? ate - tela : t - 8) << 4;
}

void rola_copia2(const u8 *a)               // E5 da copia na hora: a[0] = 0x40 + quadros ate a troca, origem, tamanho e destino em blocos
{
    rola_copia(a[1], a[5] << 1, a[3] << 1, a[6] << 1, a[4] << 1, a[0] & 15);
    if (e5_fase) e5_y0 = a[2]; else copia_blocos(a[1], a[2], a[3], a[4], a[5], a[6]);
}

void rola_copia(u8 n, u8 col, u8 larg, u8 lin, u8 alt, u8 troca)      // E5 com rolagem: o desenho so troca depois que a camera chega ao ponto da entrada
{
    const Objeto *o = &obj[lider == NADA ? cena->roteiro->hero1 : lider];
    if (!(r = cena->rola)) { mostra_estado(n); return; }
    e5_ax = centro(o->x >> 8, r->esq, r->dir, 8, 15); e5_ay = centro(o->y >> 8, r->cima, r->fim, 6, 13);
    e5_n = n; e5_col = col; e5_larg = larg; e5_lin = lin; e5_alt = alt; e5_troca = troca; e5_q = 0; e5_fase = 1;
}

static void passo_e5(s16 *dx, s16 *dy)      // um quadro do E5 (SNES: trava o jogador; o eixo em que a camera ja andava segue sem parar, o outro
{                                           // comeca no quadro seguinte; porta da 120 e prato da 123) [CERTO: out/desloca.py, out/desloca_p.py]
    e5_q++;
    if (e5_fase == 1)
    {
        if (e5_q == 1) trava_jogador = TRUE;
        if (e5_q >= 2 || ult_dy) *dy = e5_ay > cam_y ? 1 : e5_ay < cam_y ? -1 : 0;
        if (e5_q >= 2 || ult_dx) *dx = e5_ax > cam_x ? 1 : e5_ax < cam_x ? -1 : 0;
        if (!*dx && !*dy && e5_q >= 2) { e5_fase = 2; e5_q = 0; }
        return;
    }
    if (e5_q == e5_troca)                   // so o retangulo da copia: a janela inteira, 4 colunas por quadro, enchia a fila e atrasava 5 quadros
    {
        if (e5_y0 != 0xFF) { copia_blocos(e5_n, e5_y0, e5_larg >> 1, e5_alt >> 1, e5_col >> 1, e5_lin >> 1); e5_y0 = 0xFF; }
        else { estado = e5_n; retangulo(e5_col, (s16)e5_lin - r->topo, e5_larg, e5_alt); }
    }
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
    camera_solta = TRUE; alvo_x = tx; alvo_y = ty;
    return cam_x == tx << 4 && cam_y == ty << 4;
}

void camera_volta(void) { camera_solta = FALSE; }

void rola_quadro(void)                      // uma vez por quadro, depois de mover todo mundo
{
    s16 dx = 0, dy = 0, c, l;
    u8 k;
    if (!(r = cena->rola)) return;
    // depois do E7, o primeiro passo do jogador pelo controle devolve a camera a ele (SNES, 130: depois da luta do corredor ela segue o Hero1)
    if (camera_solta && (passo_x || passo_y) && lider != NADA && cam_x == alvo_x << 4 && cam_y == alvo_y << 4) camera_solta = FALSE;
    if (e5_fase) { passo_e5(&dx, &dy); passo_x = passo_y = 0; }
    else if (camera_solta)
    {
        const s16 ax = alvo_x << 4, ay = alvo_y << 4;
        dx = ax > cam_x ? 1 : ax < cam_x ? -1 : 0; dy = ay > cam_y ? 1 : ay < cam_y ? -1 : 0;
    }
    else if (lider != NADA && (passo_x || passo_y))          // so o que o jogador andou pelo controle: quando o roteiro leva o Hero1, a camera fica
    {
        const Objeto *o = &obj[lider];
        dx = eixo(passo_x >> 4, cam_x, ((o->x - passo_x) >> 4) - cam_x, 128, r->esq, r->dir, 16);
        dy = eixo(passo_y >> 4, cam_y, ((o->y - passo_y) >> 4) - cam_y, 136, r->cima, r->fim, 14);
    }
    passo_x = passo_y = 0; ult_dx = dx; ult_dy = dy;
    if (dx || dy)
    {
        u8 nc = 0, nl = 0;
        cam_x += dx; cam_y += dy;
        c = cam_x >> 3; l = ((cam_y + 1) >> 3) - (s16)r->topo;
        if (c != col) nc = c > col ? 2 : 1;
        if (l != lin) nl = l > lin ? 2 : 1;
        col = c; lin = l;
        if (nc) coluna(nc == 2 ? c + VE_L - 1 : c, FALSE);
        marca(21);
        if (nl) linha(nl == 2 ? l + VE_A - 1 : l, FALSE);
        manda_rolagem();
        DMA_queueDma(DMA_VRAM, rolagem, VDP_HSCROLL_TABLE, 2, 2);
        DMA_queueDma(DMA_VSRAM, rolagem + 2, 0, 2, 2);
    }
    copia = TRUE;                           // o buffer da coluna e um so: cada uma vai copiada para a fila
    for (k = 0; k < 4 && refaz_c < VE_L; k++) coluna(col + refaz_c++, FALSE);
    copia = FALSE;
    for (k = 0; k < 2; k++)
    {
        if (!r->n_mexe[k]) continue;
        if (!--falta_m[k]) { passo_m[k] = (passo_m[k] + 1) & 3; falta_m[k] = r->tempos[k][passo_m[k]]; deve_m[k] = 1; }
        if (deve_m[k] && ve_m(k)) { mexe(k, FALSE); deve_m[k] = 0; }           // o tempo corre igual; so a copia espera
    }
}

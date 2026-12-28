#include "m7_giro.h"
#include "m7_memoria.h"
#define ROLAGEM 0xD800                  // duas tabelas de rolagem horizontal, uma por tela (D800 e DC00); a do jogo, em D400, fica como estava
#define EVENTOS 176                     // trocas da rolagem vertical por tela, com as de sobra
#define TABELA 228                      // a tabela que a interrupcao le tem folga para uma tela inteira: se alguem segurar as interrupcoes, ela nunca passa do fim
static u16 PARTE, partes, bytes_, envia;     // imagem de ate 48 fileiras vai em 2 intervalos
//                     // bytes copiados em cada intervalo da TV (o ultimo leva o resto e os sprites)
typedef struct { u8 *dest; const u8 *tex[3]; const u16 *grupos; const s16 *w; const u8 *t; s32 cu, cv; u16 escala; s16 pu, pv; u16 n; u32 perto; u16 passo[3][2], vazio, tem7, du; s32 dv7; u16 vira; s16 pv7; s32 cv7; s16 pva; s32 cva; const u32 *escuro, *nevoa; u16 limite[3][2]; u32 anda[3]; u16 lim[2]; } Par;    // ordem usada em m7_giro_a.s
extern void giro_raio(u16 du, s32 dv, bool vira), giro_desenha(Par *p), giro_vint_s(void), giro_hint_c(void);
extern const s16 giro_seno[1280]; static const GiroForma *fo;
extern struct { u16 jmp; void (*addr)(void); } hintCaller;     // do SGDK (sys.c)
const u32 *giro_nevoa; const GiroLuz *giro_luz; const u32 *giro_ocultas; static u32 luz_extra[2][GIRO_LUZ_BLOCOS * 8]; static u16 luz_n[2], luz_foi, cena_n;      // sprites dos brancos: os blocos, quantos blocos tem cada imagem, quantos ja foram
typedef struct { const u8 *tela; const u16 *linhas; u32 *dest; VDPSprite *spr; u16 y, atr, blocos, sprites, faixa; u32 pilha; } Luz;      // ordem usada em m7_giro_a.s
extern u16 giro_luz_celas(Luz *l);      // devolve quantos sprites fez; l->blocos sai com quantos blocos sobraram
u16 giro_codigo[162]; s16 giro_r[280], giro_r7[280]; u16 giro_linhas[2][2 * TABELA], *giro_tab, *linhas2; const u16 *giro_onde;      // programa que desenha uma fileira; caminho de um raio; rolagem de cada linha (duas tabelas: a da tela, giro_tab, e a que se prepara; no intervalo so troca o ponteiro, porque copiar gastaria 5 linhas da TV)
u32 m7_tela[M7_TELA / 4], m7_privada[M7_PRIVADA / 4];
#define giro_tela ((u8 (*)[GIRO_TELA])m7_tela)
 static VDPSprite lista_[2][64]; static u16 lista_n[2];
static s16 w[GIRO_FILEIRAS]; static u16 hz, primeira, n_fil; static Par par; static u16 bl[2];
volatile u16 giro_na_tela; static volatile u16 fila, parte, qual, vaga, hz_fila;
#define hz_novo giro_na_tela
 static u16 faz; volatile u16 giro_segura; volatile s16 giro_sobe; volatile u16 giro_imagens, fim_vint, giro_gasto; void (*giro_no_intervalo)(void); u8 giro_metade, giro_quente; static u8 mapa_falta; static u16 mapa_b[64 * (GIRO_TELA / 1024)];static bool ligado; static u16 primeira2; static s16 rola, rola2; static volatile u16 copia_linhas;
void giro_inicio(void) { PARTE = 2816; partes = 3; bytes_ = GIRO_TELA; }
s16 giro_sen(u16 a) { return giro_seno[a & 1023]; }
s16 giro_cos(u16 a) { return giro_seno[(a & 1023) + 256]; }

static u16 modelo[2 * EVENTOS], n_ev, fil_;      // tabela da rolagem para horizonte 0: so a contagem ate a proxima troca e a rolagem
static void modela(void); static u8 ev_fil[EVENTOS], ev_lin[EVENTOS]; static const u8 *niveis;
void giro_niveis(const u8 *n) { while (copia_linhas); niveis = n; modela(); hz = 0xFFFF; }
static void modela(void)                // uma vez: em que linha cada fileira comeca (cada uma se repete por fo->alturas linhas)
{
    u16 y, f = 0, sobra = fo->alturas[0], n = 0; s16 v, antes = 0;
    for (y = 0; fo->alturas[f] != 255; y++) {
        v = GIRO_PLANO * 8 + f - y; if (v != antes || (niveis && y && niveis[y] != niveis[y - 1])) { ev_lin[n] = y; ev_fil[n] = f; modelo[n * 2 + 1] = antes = v; n++; }
        if (!--sobra) sobra = fo->alturas[++f];
    }
    fil_ = f; for (n_ev = n, y = 0; y < n; y++) modelo[y * 2] = 0x8A00 | (y + 2 < n ? ev_lin[y + 2] - ev_lin[y + 1] - 1 : 255);
}
static void prepara(u16 h)              // horizonte novo (sempre par): distancia de cada fileira e tabela da rolagem vertical
{
    u16 i, n, *p = linhas2; const u16 *q = modelo;
    n = n_ev; while (ev_lin[n - 1] + h >= 224) n--;
    n_fil = ev_fil[n - 1] + 1; if (!fo->livre) for (i = 0; i < n_fil; i++) w[i] = 4080 - (s16)(((u32)fo->inv[i] * (u16)(fo->pivo - h)) >> 8);
    if (h) { primeira2 = (h - 2) >> 1; rola2 = 0; *p++ = 0x8A00 | (ev_lin[1] - ev_lin[0] - 1); *p++ = 0; }        // a primeira interrupcao so arma a contagem; o intervalo vale a partir da segunda
    else { primeira2 = 0; rola2 = q[1]; q += 2; n--; }     // chao desde o alto da tela: a primeira troca vai no intervalo, e as duas seguintes sao de linha em linha (a primeira fileira tem 3 linhas ou mais)
    if (niveis) { const u8 *l = ev_lin; if (!h) { rola2 += niveis[0] << 1; l++; } for (i = 0; i < n; i++) { *p++ = *q++; *p++ = *q++ - h + (niveis[*l++ + h] << 1); } }
    else for (i = 0; i < n; i++) { *p++ = *q++; *p++ = *q++ - h; }
    p[-4] = p[-2] = 0x8AFF; while (p < linhas2 + 2 * TABELA) { *p = 0x8AFF; p[1] = p[-1]; p += 2; }
    bytes_ = ((n_fil + 7) >> 3) * 1024;
    hz = h;
}
static inline void copia_video(const void *de, u16 para, u16 bytes)      // da RAM para o video, sem as contas de DMA_doDma (1 linha da TV por chamada)
{
    vu16 *const c = (vu16 *)0xC00004; const u32 d = (u32)de >> 1; const u16 n = bytes >> 1; volatile u16 fim = 0x80 | para >> 14;
    *c = 0x9300 | (n & 0xFF); *c = 0x9400 | n >> 8; *c = 0x9500 | (d & 0xFF); *c = 0x9600 | (d >> 8 & 0xFF); *c = 0x9700 | (d >> 16 & 0x7F);
    *c = 0x4000 | (para & 0x3FFF); *c = fim;      // a ultima palavra sai da RAM, como o aparelho pede
}
static void manda_luz(u16 n)            // ate n blocos dos sprites de branco
{
    const u16 v = giro_luz->bloco[vaga]; u16 k;
    while (n && luz_foi < luz_n[qual]) {
        k = luz_n[qual] - luz_foi; if (k > n) k = n;
        copia_video(luz_extra[qual] + luz_foi * 8, (v + luz_foi) * 32, k * 32); luz_foi += k; n -= k;
    }
}
#define OITO 8192                       // bytes das 8 primeiras linhas de blocos; a nona, quando ha, pode morar em outro lugar do video
#define MEIA 4352                       // primeira imagem, com o anel na tela: tamanho de uma vaga das marcas dele (M7_VAGA blocos)
static void manda_tela(u16 de, u16 ate)
{
    u16 k; if (ate > envia) ate = envia; if (de >= ate) return; k = ate;
    if (giro_luz && ate > OITO) { { const u16 m = de > OITO ? de - OITO : 0; copia_video(giro_tela[qual] + OITO + m, giro_luz->ultima[vaga] * 32 + m, ate - OITO - m); } if (de >= OITO) return; k = OITO; }
    copia_video(giro_tela[qual] + de, bl[vaga] * 32 + de, k - de);
}
void giro_vint_fim(void);
void giro_vint(void)                    // no intervalo da TV (chamada por giro_vint_s)
{
    vu32 *ctrl = (vu32 *)0xC00004; vu16 *dados = (vu16 *)0xC00000; (void)ctrl; (void)dados;
    Z80_enableBusProtection();              // o som nao le a ROM enquanto se copia da RAM
    if (fila) { u16 metade_; const bool z80 = Z80_getAndRequestBus(FALSE); *(vu16 *)0xC00004 = 0x8F02;      // Z80 parado durante a copia, como DMA_doDma faz
        metade_ = giro_metade;
        if (giro_metade) {                      // primeira imagem, com o anel ainda na tela: a metade livre; os brancos; a metade que tem as marcas do anel, junto com os sprites novos; e por fim a troca
            const u16 outra = giro_luz ? 2 : 1;
            if (!parte || parte == outra) { if ((giro_metade == 1) == !parte) manda_tela(0, MEIA); else manda_tela(MEIA, GIRO_TELA); }
            else if (parte == 1) manda_luz(GIRO_LUZ_BLOCOS);
            if (parte == outra) { copia_video(lista_[qual], 0xD000, lista_n[qual] * 8); if (cena_n) { *(vu32 *)0xC00004 = 0x50020003 + ((u32)(cena_n * 8 - 8) << 16); *(vu16 *)0xC00000 = lista_[qual][cena_n - 1].size << 8; } }      // por um quadro, so os sprites da cena: os brancos entram com a imagem
            if (parte > outra) giro_metade = 0;
        }
        else { manda_tela(parte * PARTE, (parte + 1) * PARTE); if (giro_luz && (parte == partes - 1 || (parte + 1) * PARTE > envia)) manda_luz(parte == partes - 1 ? GIRO_LUZ_BLOCOS : ((parte + 1) * PARTE - envia) >> 5); }
        if (mapa_falta && (!metade_ || parte == 1)) { mapa_falta = 0; DMA_doDma(DMA_VRAM, mapa_b, VDP_BG_B + GIRO_PLANO * 128, ((fil_ + 7) >> 3) * 64, 2); }
        if (++parte >= (metade_ ? giro_luz ? 4 : 3 : partes) && (!giro_segura || giro_segura != (u16)(giro_imagens + 1))) {             // imagem completa: troca de tela, com os sprites dela
            if (ligado || metade_) copia_video(lista_[qual], 0xD000, lista_n[qual] * 8);
            *(vu16 *)0xC00004 = 0x8D00 | (ROLAGEM >> 10) + vaga; vaga ^= 1; giro_imagens++;
            if (copia_linhas) { u16 *const t_ = giro_tab; giro_tab = linhas2; linhas2 = t_; primeira = primeira2; rola = rola2; copia_linhas = 0; hz_novo = hz_fila; }
            if (!ligado) { ligado = TRUE; VDP_setHInterrupt(TRUE); }
            fila = 0;
        }
        if (!z80) Z80_releaseBus();
    }
     if (giro_luz) giro_vint_fim();          // intervalo cheio: a rolagem entra ja; se a cena passar umas linhas do fim, o chao nao sente (a primeira troca e so no horizonte)
    if (giro_no_intervalo) giro_no_intervalo();
    Z80_disableBusProtection();
}
void giro_vint_fim(void)
{
    vu32 *ctrl = (vu32 *)0xC00004; vu16 *dados = (vu16 *)0xC00000;
    *(vu16 *)0xC00004 = 0x8F02; *ctrl = 0x40000010; *dados = 56 - hz_novo + giro_sobe; *dados = rola;
    *(vu16 *)0xC00004 = 0x8A00 | primeira; fim_vint = *(vu16 *)0xC00008 >> 8;
}
void giro_liga(const u8 *const t[3], u16 b0, u16 b1, const GiroForma *forma, u16 horizonte)
{
    u16 i, x, y, l[64], *c = giro_codigo; fo = forma;
    if (!giro_quente) {
        for (i = 0; i < 16; i++) { for (x = 0; x < 4; x++) { *c++ = 0x14E9; *c++ = 0; } *c++ = 0x45EA; *c++ = 28; }    // move.b d(a1),(a2)+ x 4 / lea 28(a2),a2
        *c = 0x4E75;
        for (i = 0; i < 2; i++) {           // linhas impares 1 ponto para o lado: os pares de cores viram xadrez em vez de listras. No modo de sombra, de 2 em 2 linhas: meio par para o lado dentro de cada fileira de 4, que assim nao vira bloco nem listra em pe
            for (y = 0; y < 32; y++) l[y * 2] = 0, l[y * 2 + 1] = (i ? -256 : 0) - (giro_luz ? y >> 1 & 1 : y & 1);
            for (y = 0; y < 7; y++) DMA_doDma(DMA_VRAM, l, ROLAGEM + i * 1024 + y * 128, 64, 2);
        }
    }
    bl[0] = b0; bl[1] = b1; for (i = 0; i < 3; i++) { par.tex[i] = t[i]; { const u16 *q = (const u16 *)(t + 3) + i; par.passo[i][0] = q[3]; par.limite[i][0] = q[0]; par.limite[i][1] = q[6]; par.anda[i] = (u32)(q[0] + 1) << q[3]; } }      // limite: mascara da volta e a fileira abaixo da qual a metade que sobe comeca uma volta adiante
    for (c = mapa_b, y = 0; y < GIRO_TELA / 1024; y++) for (i = 0; i < 2; i++) { l[0] = y == 8 && giro_luz ? giro_luz->ultima[i] : bl[i] + y * 32; for (x = 0; x < 32; x++) *c++ = l[0]++; }
    mapa_falta = 1;                         // o mapa vai para o video antes de a primeira imagem aparecer
    fila = parte = vaga = faz = luz_foi = 0; niveis = 0; giro_ocultas = 0; giro_segura = 0; giro_sobe = 0; hz = 0xFFFF; modela(); giro_imagens = 0; ligado = FALSE; for (i = 0; i < 2 * TABELA; i++) giro_linhas[0][i] = i & 1 ? 0 : 0x8AFF; giro_tab = giro_linhas[0]; linhas2 = giro_linhas[1]; copia_linhas = 0; hz_novo = horizonte; primeira = 255; rola = 0;
    SYS_disableInts(); giro_onde = giro_tab; hintCaller.addr = giro_hint_c; SYS_setVIntCallback(giro_vint_s); SYS_enableInts();
}
void giro_forma(const GiroForma *f) { if (f != fo) { while (copia_linhas); fo = f; hz = 0xFFFF; modela(); } }
u16 giro_parte(void) { return fila && parte ? parte + (giro_metade ? 0 : 3 - partes) : 0; }
bool giro_pronta(void) { return fila && parte >= partes; }
void giro_espera(void) { while (fila); }
VDPSprite *giro_lista(u16 *n) { *n = lista_n[qual]; return lista_[qual]; }
u8 *giro_memoria(void) { return giro_tela[0]; }
void giro_desliga(void)
{
    VDP_setHInterrupt(FALSE); SYS_setVIntCallback(NULL); SYS_setHIntCallback(NULL); *(vu16 *)0xC00004 = 0x8AFF; *(vu16 *)0xC00004 = 0x8D00 | (0xD400 >> 10);
}
s16 giro_luz_ate; u8 giro_quatro; const GiroFaixa *giro_faixa; extern void giro_faixa_linhas(const s32 *x, const s32 *anda, u8 *b, u16 n, u16 cor, const u8 *alturas);
static void pinta_faixa(const GiroCamera *c, u16 h)
{   // cada lado do retangulo vira, na tela, uma reta x = a * q + b (q = linhas abaixo do horizonte + 24): basta andar pelas quatro retas
    const GiroFaixa *g = giro_faixa; s16 s = giro_sen(c->angulo), k = giro_cos(c->angulo), i, d; s32 a[4], x[4], e, t; const u16 alto = fo->alturas[0];
    s16 dx = ((g->x - c->x + 512) & 1023) - 512, dy = g->y - c->y; const s16 lado[4] = { dx, dx + g->largura, dy, dy + g->altura };
    for (i = 0; i < 4; i++) {
        d = i < 2 ? k : s; if (d < 64 && d > -64) d = d <= 0 ? -64 : 64;          // de pe: a reta fica quase vertical
        e = (((s32)lado[i] << 14) + (s32)c->altura * (i < 2 ? s : k)) / (s16)c->escala; e += e >> 8;
        e = i < 2 ? -s - e : k + e; t = (s32)(i < 2 ? s : -k) * (s16)(247 - h);
        a[i] = (e << 8) / d; x[i] = a[i] * 24 + (alto == 3 ? a[i] : a[i] >> 1) + (t << 8) / d + 0x8000 + 256;
    }
    {   // quem limita a esquerda e quem limita a direita, em cada par de lados
        u16 e0 = k > 0, e1 = s <= 0 ? 3 : 2, d0 = k <= 0, d1 = s > 0 ? 3 : 2;
        s32 r_[4] = { x[e0], x[e1], x[d0], x[d1] }, p[12] = { a[e0], a[e1], a[d0], a[d1] };      // p: quanto cada reta anda de uma fileira para a seguinte, quando as duas somam 4, 5 ou 6 linhas
        for (i = 0; i < 2; i++) { t = a[i] < 0 ? -a[i] : a[i]; t = (t >> 1) + (alto == 3 ? t >> 1 : t >> 2); r_[i == e0 ? 0 : 2] += i == e0 ? -t : t; }      // deitada e longe ela fica mais fina que uma fileira: engorda para nao falhar
        for (i = 0; i < 4; i++) { p[i] += p[i]; p[8 + i] = p[i] + (p[i] >> 1); p[4 + i] = p[i] + (p[i] >> 2); }
        giro_faixa_linhas(r_, p, giro_tela[faz], n_fil, g->cor, fo->alturas);
    }
}
static GiroForma torta; static u16 torta_g[44], torta_q; static const u16 *torta_de; static u8 torta_nova;
void giro_pivo(u16 q0)                  // a mesma divisao da tela com outra perspectiva: escala = c->escala * 255 / (linha + q0). Vale da proxima imagem em diante, ate giro_liga ou giro_forma
{
    const u8 *a = fo->alturas; const u16 *g; u16 *p = torta_g, n, y = 0, s, i;
    if (fo != &torta) { torta_de = fo->grupos; torta = *fo; fo = &torta; torta.grupos = torta_g; } else if (q0 == torta_q) return;
    torta_q = q0; torta.pivo = 223 + q0; torta_nova = 1;
    for (g = torta_de; (n = *g); g += 2) { for (s = 0, i = n; i; i--) { s += y + y + *a - 1; y += *a++; } n += n; *p++ = *g; *p++ = divu(522240UL * n, s + n * q0); }
    *p = 0;
}
static void entorta(u16 h)              // as distancias das fileiras com o q0 de giro_pivo (prepara() faz a mesma conta com a tabela da forma)
{
    const u32 k = (u32)(torta.pivo - h) * 8160; const u8 *a = torta.alturas; u16 i, d = torta_q + torta_q - 1; torta_nova = 0;
    for (i = 0; i < n_fil; i++) { const u16 e = *a++; w[i] = 4080 - divu(k, d + e); d += e + e; }
}
static void entrega(u16 h, u16 novo, const VDPSprite *lista, u16 n)     // imagem pronta: espera a anterior sair e poe na fila
{
    if (lista) memcpy(lista_[faz], lista, n * 8); lista_n[faz] = n;
    while (fila);
    if (novo) { copia_linhas = 1; hz_fila = h; } envia = bytes_; partes = 3; PARTE = 2816; if (!giro_luz && envia <= 6144) { partes = 2; PARTE = 3072; } if (giro_luz) { if (giro_quatro) partes = 4; PARTE = divu(envia + luz_n[faz] * 32 + n * 8 + 256, partes) + 31 & ~31; } qual = faz; parte = luz_foi = 0;      // chao, brancos e sprites em tres intervalos do mesmo tamanho
    __asm__ volatile ("" ::: "memory"); fila = 1; faz ^= 1;      // sem desligar as interrupcoes: a do intervalo so le tudo isto com fila = 1, e desligar perto do alto da tela atrasava a troca de linha (a imagem inteira andava 1 linha por um quadro)
}
static u16 poe_luz(u16 h, VDPSprite *s, u16 n)      // brancos: acrescenta a lista os sprites que os acendem; devolve quantos ficaram
{
    u16 i, j, f = (223 - h) >> 3; Luz l;
    l.tela = giro_tela[faz]; l.faixa = f; l.linhas = giro_luz->linhas + (f + 1) * 8; l.dest = luz_extra[faz];
    l.spr = s + n; l.y = 128 + h + (f + 1) * 8; l.atr = giro_luz->bloco[faz]; l.blocos = GIRO_LUZ_BLOCOS; l.sprites = 64 - n;
    j = giro_luz_celas(&l); luz_n[faz] = GIRO_LUZ_BLOCOS - l.blocos;
    if (giro_luz_ate) for (i = n; i < n + j; i++) if (s[i].x - 128 + ((s[i].size >> 2 & 3) + 1) * 8 > giro_luz_ate) s[i].x = 1;      // cortina: o branco do lado preto nao acende
    if (n) s[n - 1].link = j ? n : 0; cena_n = n;
    for (i = n; i < n + j; i++) s[i].link = i + 1;
    if (j) s[n + j - 1].link = 0;
    return n + j;
}
void giro_quadro(const GiroCamera *c, const VDPSprite *lista, u16 n)
{
    s16 s = giro_sen(c->angulo), k = giro_cos(c->angulo); s32 cx, cy; u16 h = c->horizonte & ~1, novo = h != hz;
    if (novo) { while (copia_linhas); prepara(h); }
    if (fo == &torta && (novo || torta_nova)) entorta(h);
    cx = (s32)(c->x & 1023) << 14; cy = (s32)c->y << 14;
    if (fo->livre) { const s16 *l = fo->livre; s16 *p = w, y0 = c->altura * 2; u16 i; for (i = n_fil; i; i--, l += 2) *p++ = ((s32)l[0] * (s16)(l[1] - y0)) >> 5; }
    else { cx -= (s32)c->altura * s; cy -= (s32)c->altura * k; }
    giro_raio((k < 0 ? -k : k) << 1, ((s32)s + (k >> 8)) << 9, k > 0);      // um passo para a direita anda (-cos, sen); em V, menos a espiral
    par.dest = giro_tela[faz]; par.grupos = fo->grupos; par.perto = fo->perto; par.w = w; par.escala = c->escala; par.pu = -((s32)s * (s16)c->escala >> 7); par.pv = ((s32)(-k + (s >> 8)) * (s16)c->escala) >> 7; par.cu = cx << 5; par.cv = (cy << 5) - (cx >> 3); par.n = n_fil;
    par.tem7 = 0; par.du = (k < 0 ? -k : k) << 1; par.dv7 = ((s32)s + (k >> 7)) << 9; par.vira = k > 0; par.pv7 = ((s32)(-k + (s >> 7)) * (s16)c->escala) >> 7; par.cv7 = (cy << 5) - (cx >> 2); par.pva = par.pv; par.cva = par.cv; par.escuro = giro_luz ? giro_luz->escuro : giro_ocultas;      // o mesmo para as reducoes de 128 pontos de largura
    par.nevoa = giro_nevoa;
 giro_desenha(&par); if (giro_faixa) pinta_faixa(c, h);
    if (giro_luz) { memcpy(lista_[faz], lista, n * 8); n = poe_luz(h, lista_[faz], n); lista = 0; }
 entrega(h, novo, lista, n);
}
bool giro_acha(const GiroCamera *c, s16 x, s16 y, s16 *tx, s16 *ty, u16 *esc)
{
    s16 s = giro_sen(c->angulo), k = giro_cos(c->angulo), dx = ((x - c->x + 256) & 511) - 256, dy = y - c->y; s32 a, m, d; u16 r;
    m = -(((s32)s * dx + (s32)k * dy) >> 10); a = ((s32)s * dy - (s32)k * dx) >> 10;
    m -= (s32)c->altura << 4;                     // profundidade, em 1/16 de ponto da textura
    d = ((s32)c->escala << 4) - m; if (d < 16) return FALSE;
    r = ((u32)c->escala * (u16)(fo->pivo - c->horizonte) << 6) / (u32)d;           // (linha + q0), em 1/4
    if (r < 100) return FALSE;
    *esc = divu((u32)c->escala * 1020, r); *ty = c->horizonte - (s16)(fo->pivo - 223) + (r >> 2); a <<= 4; a = a / (s16)*esc; if (a > 400 || a < -400) return FALSE; *tx = 128 + a; return TRUE;
}

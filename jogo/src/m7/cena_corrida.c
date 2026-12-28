// A corrida de moto inteira: entrada, corrida, chegada. Usa o motor do chao (m7) e as regras (regras.c).
#include "m7_memoria.h"
#include "corrida_som.h"
#include "bancada.h"
#include "m7.h"
#include "m7_giro.h"
#include "roteiro.h"
#include "faixa.h"
#include "regras.h"
#include "placar_id.h"
extern const M7Linha pista_tab[]; extern const M7Marcas marcas_tab[];
extern const u16 pista_cor[16], ceu_cor[16], ceu_mapa[], motos_cor_eu[16], motos_cor_ele[16], placar_tab[][2];
extern const u8 ceu_blocos[], ceu_blocos_fim[],  motos_larg[17], motos_alt[17], motos_tam[64], motos_tam_g[64], placar_blocos[]; extern const s16 motos_molde[17][17];
extern const u8 *const giro_pista_tab[3]; extern const u16 giro_pista_cor[16];
static const u8 horizontes[7] = { 56, 61, 66, 71, 76, 82, 87 };
#define B_CEU M7_BLOCOS                                           // memoria de video, em blocos
#define B_MARCA (B_CEU + 148)
#define B_MOTO (B_MARCA + 2 * M7_VAGA)                            // 2 motos x 2 vagas x 2 passos x 30
#define B_PLACAR (B_MOTO + 240)
extern const u32 giro_pista_escuro[], giro_pista_nevoa[]; extern const u16 giro_pista_linhas[];
static const GiroLuz luz = { giro_pista_escuro, giro_pista_linhas, { 0xF000 / 32, 288 }, { 0xF000 / 32 + 96, 256 } };        // sprites dos brancos e a nona linha de blocos de cada imagem: F000 nao e usado por mais ninguem; 256 a 359 ficam livres depois que o anel sai da tela
static const M7Cena pista = { pista_tab, horizontes, 7, marcas_tab, B_MARCA, TILE_ATTR(PAL1, TRUE, FALSE, FALSE) };
volatile u32 aqui[2];                                             // marca para o teste do BlastEm achar a RAM
Corrida corrida; volatile u16 prova, prova_bot;                   // testes: prova = roda so as regras, com botoes mandados de fora
volatile u16 quadros, atrasos, fim_anel, pior_anel, fim_quadro, fim_logica, t_a, t_b, horizonte, pede, pede_h; volatile s16 cam_x, pede_x;
#define sat M7_EM(m7_privada, 4352, VDPSprite)      // 64
static u16 nsat, nuvens, brilho, brilho_na_tela, carga, carga_na_tela;
typedef struct { u8 img, tam, img_nova, tam_nova; volatile u8 fase, vaga; u8 faixa, h; s16 y; u16 w, e; volatile u16 quando; } Desenho;       // img: desenho em motos_tab (o primeiro de cada pose)
#define FIXOS 19        // placar: 0 a 5 parado, 6 a 8 turbos, 9 e 10 motos pequenas, 11 a 14 quanto falta, 15 a 18 pontos
// contas direto no processador: as do SGDK sao chamadas de funcao
static inline u16 divide(u32 a, u16 b) { asm("divu.w %1,%0" : "+d" (a) : "d" (b) : "cc"); return a; }
static inline s16 divide_s(s32 a, s16 b) { asm("divs.w %1,%0" : "+d" (a) : "d" (b) : "cc"); return a; }
u16 le_controle(void)                                             // so o controle 1, de 3 botoes, com o Z80 livre: JOY_update gasta umas 5 linhas da TV
{
    vu8 *p = (vu8 *)0xA10003; u16 a, b; *p = 0x40; asm volatile("nop\n\tnop"); a = *p; *p = 0; asm volatile("nop\n\tnop\n\tnop"); b = *p; *p = 0x40;
    return ~(a & 0x3F | (b & 0x30) << 2) & 0xFF;
}
static Desenho des[2]; static u16 anima;

static const u16 *cor_chao; extern const u16 apaga_cor[];
static u16 vcont() { return *(vu16 *)0xC00008 >> 8; }
static void fila(u16 plano, u16 y, const u16 *m, u16 n)           // n fileiras de 32 blocos, repetidas nas duas metades do plano
{
    u16 x, l[64];
    while (n--) {
        for (x = 0; x < 32; x++) l[x] = l[x + 32] = m ? m[x] + B_CEU + TILE_ATTR(PAL1, FALSE, FALSE, FALSE) : B_CEU;
        DMA_doDma(DMA_VRAM, l, plano + y * 128, 64, 2); y++; if (m) m += 32;
    }
}
static bool mostra_nuvens(u16 h)                                  // abaixo do horizonte o plano B fica vazio, senao a pista perde a sombra
{
    u16 n = h >> 3;
    if (n > 12) n = 12;
    if (n > nuvens) { fila(VDP_BG_B, nuvens, &ceu_mapa[(3 + nuvens) * 32], 1); nuvens++; return TRUE; }
    else if (n < nuvens) { nuvens--; fila(VDP_BG_B, nuvens, 0, 1); return TRUE; }
    return FALSE;
}
static u16 cores_ram[64]; static volatile u8 cores_prontas;
static void prepara_cores(u16 b)                                          // paletas no brilho b (0 a 15), como o SNES faz ao escurecer
{
    const u16 *const p[4] = { cor_chao, ceu_cor, motos_cor_eu, motos_cor_ele }; u16 i, j, c, *l = cores_ram, k[8], t[8];
    // o canal mais forte manda no brilho; os outros guardam a diferenca, que some quando fica pequena: cinza escuro nao vira amarelo nem vermelho
    for (i = 0; i < 8; i++) { k[i] = (i * b * 2 + 15) / 30; t[i] = (i * b + 6) / 15; }
    i = 0; if (cor_chao == giro_pista_cor) { const u16 *q = apaga_cor + b * 32; for (i = 0; i < 32; i++) l[i] = q[i]; i = 2; }      // na largada e na volta da vitoria, chao e ceu ja vem prontos (ferramentas/apaga_cores.py)
    for (; i < 4; i++) for (j = 0; j < 16; j++) {
        u16 R, G, B, m, v; c = p[i][j]; R = c >> 1 & 7; G = c >> 5 & 7; B = c >> 9 & 7; m = R > G ? R : G; if (B > m) m = B;
        v = k[m]; R = t[m - R]; G = t[m - G]; B = t[m - B]; l[i * 16 + j] = (B < v ? v - B : 0) << 9 | (G < v ? v - G : 0) << 5 | (R < v ? v - R : 0) << 1;
    }
}
static void manda_cores() { DMA_doDma(DMA_CRAM, cores_ram, 0, 64, 2); cores_prontas = 0; }
static void cores(u16 b) { prepara_cores(b); manda_cores(); }

static u16 vcont();
// A vista de lado (a da corrida, em que nao sobra tempo no quadro) vem pronta. As outras, so do giro e da volta da vitoria, sao listas de blocos sem repeticao, juntas na memoria antes do intervalo da TV: duas metades de 30 blocos por moto
#define DE_LADO 96
extern const u8 motos_blocos[]; extern const u16 motos_tab[];     // desenhos de lado: onde comecam, em blocos; os outros: onde comeca a lista
extern const u16 motos_lista[];
static u8 *moto_ram(u16 q, u16 metade) { return M7_BONECOS + q * 1920 + metade * 960; }
static u16 moto_n(u16 tam) { return ((motos_larg[tam] + 7) >> 3) * motos_alt[tam]; }
static const u8 *moto_junta(u8 *b, u16 desenho, u16 tam) { if (desenho < DE_LADO) return motos_blocos + ((u32)motos_tab[desenho] << 5); m7_monta(b, motos_lista + motos_tab[desenho], motos_blocos + 8192, moto_n(tam)); return b; }
#define GRANDE 17                                                 // tamanhos 52 e 56, so do jogador na volta da vitoria: 35 blocos por passo; ocupam tambem o lugar do rival, que entao nao aparece
static u16 lugar(u16 q, u16 vaga, u16 passo, u16 tam) { return tam < GRANDE ? q * 120 + vaga * 60 + passo * 30 : vaga ? 120 + passo * 35 : passo ? 190 : 0; }
static volatile u8 des_pronta[2]; static const u8 *des_de[2][2];
static u16 moto_desenho(const Desenho *d, u16 vez, u16 passo) { const u16 t = d->tam_nova; return t >= GRANDE ? 166 + t - GRANDE + passo * 2 : d->img_nova + (t < 12 ? t + (passo ? (vez ? 12 : 36) : 0) : t - 12); }
static void prepara_motos()                                       // fora do intervalo: junta os dois passos do desenho novo de cada moto. O grande usa tambem o lugar do rival, que nao aparece
{
    u16 q; const Desenho *d = des;
    for (q = 0; q < 2; q++, d++) if (d->fase && !des_pronta[q]) {
        const u16 a = moto_desenho(d, q, 0), b = moto_desenho(d, q, 1), t = d->tam_nova;
        des_de[q][0] = moto_junta(moto_ram(q, 0), a, t); des_de[q][1] = a == b ? des_de[q][0] : moto_junta(t >= GRANDE ? moto_ram(1, 0) : moto_ram(q, 1), b, t);
        des_pronta[q] = 1;
    }
}
static void copia_moto(u16 ate)                                   // no intervalo da TV: no maximo um desenho de moto por quadro, ou o pedaco que acaba antes da linha ate (0 = sem limite)
{
    static u16 vez, feito; u16 i, n, q; Desenho *d; const u8 *b;
    for (i = 0; i < 2; i++) {
        if (!feito) vez ^= 1;
        d = &des[vez]; if (!d->fase || !des_pronta[vez]) { feito = 0; continue; }
        n = moto_n(d->tam_nova); b = des_de[vez][d->fase - 1];
        q = n - feito; if (ate) { s16 cabe = (ate - 2 - (s16)vcont()) * 5; if (cabe < 5) return; if (q > cabe) q = cabe; }      // 5 blocos por linha da TV; o que nao couber fica para o intervalo seguinte
        DMA_doDma(DMA_VRAM, (void *)(b + feito * 32), (B_MOTO + lugar(vez, d->vaga ^ 1, d->fase - 1, d->tam_nova) + feito) * 32, q * 16, 2);
        feito += q; if (feito < n) return; feito = 0;
        if (++d->fase == 3) { d->fase = 0; des_pronta[vez] = 0; d->vaga ^= 1; d->img = d->img_nova; d->tam = d->tam_nova; d->quando = giro_imagens; }
        return;
    }
}
// Largada: a camera segue sempre o mesmo roteiro, e no SNES cada moto troca de vista nos mesmos quadros. Quatro vistas de cada moto ficam no video ao mesmo tempo: as proximas chegam antes e a troca sai na imagem certa
typedef struct { u16 quando; u8 img, tam, lugar, depois; } Vista;     // quadro da camera em que aparece; desenho; tamanho; em qual dos 4 lugares; so pode ser copiada depois que esta vista estiver na tela
static const Vista vistas_largada[2][13] = {
    { { 0, 121, 14, 0, 0 }, { 76, 116, 14, 1, 0 }, { 84, 106, 13, 2, 0 }, { 104, 101, 13, 3, 0 }, { 114, 96, 14, 0, 1 }, { 124, 96, 15, 1, 2 }, { 134, 0, 10, 2, 4 }, { 255, 36, 10, 3, 4 }, { 255, 0, 0, 0, 0 } },
    { { 0, 156, 14, 0, 0 }, { 80, 151, 15, 1, 0 }, { 90, 141, 14, 2, 0 }, { 108, 136, 14, 3, 0 }, { 118, 131, 14, 0, 1 }, { 130, 72, 6, 2, 4 }, { 255, 84, 6, 3, 4 }, { 255, 0, 0, 0, 0 } } };
// A corrida da demonstracao: o mesmo, com os quadros contados do comando FF (medidos em out/n6/demo60.npz). As duas primeiras sao os dois passos da vista de lado; o desenho de 6 x 7 blocos ocupa dois lugares
static const Vista vistas_demo[2][13] = {
    { { 0, 0, 3, 0, 0 }, { 115, 36, 3, 1, 0 }, { 115, 96, 13, 2, 0 }, { 142, 101, 13, 3, 0 }, { 165, 106, 12, 0, 2 }, { 202, 111, 12, 1, 2 }, { 231, 116, 13, 2, 3 }, { 247, 116, 14, 3, 4 }, { 266, 121, 15, 0, 5 }, { 348, 121, 16, 3, 8 }, { 380, 163, 19, 2, 8 }, { 402, 163, 20, 0, 9 }, { 65535, 0, 0, 0, 0 } },
    { { 0, 72, 1, 0, 0 }, { 110, 84, 1, 1, 0 }, { 110, 131, 13, 2, 0 }, { 137, 136, 13, 3, 0 }, { 169, 141, 13, 0, 2 }, { 198, 146, 13, 1, 2 }, { 235, 151, 14, 2, 3 }, { 270, 156, 15, 0, 5 }, { 348, 156, 16, 3, 6 }, { 380, 163, 21, 2, 7 }, { 402, 163, 22, 0, 8 }, { 65535, 0, 0, 0, 0 } } };
static const Vista (*vistas)[13];
static volatile u8 vista_n[2], vista_ja[2]; static volatile u16 vista_foi[2]; static u8 largando;      // quantas ja estao no video; qual aparece; imagem em que ela entrou
static volatile u8 vista_pronta[2]; static const u8 *vista_de[2];                               // qual vista (+ 1) de cada moto ja esta junta na memoria
static void prepara_vistas()
{
    u16 q; for (q = 0; q < 2; q++) { const u16 k = vista_n[q]; const Vista *v = &vistas[q][k]; if (v->tam && vista_pronta[q] != k + 1) { vista_de[q] = moto_junta(moto_ram(q, 0), v->tam < 12 ? v->img + v->tam : v->img + v->tam - 12, v->tam); vista_pronta[q] = k + 1; } }
}
static bool copia_vista(u16 ate)                                  // no intervalo da TV, como copia_moto; devolve se ainda ha o que copiar
{
    static u8 q; static u16 feito; u16 i, n, k;
    for (i = 0; i < 2; i++) {
        if (!feito) q ^= 1;
        const Vista *v = &vistas[q][vista_n[q]]; if (!v->tam || vista_pronta[q] != vista_n[q] + 1 || vista_ja[q] < v->depois || (v->depois && (u16)(giro_imagens - vista_foi[q]) < 2)) { feito = 0; continue; }
        n = moto_n(v->tam); k = n - feito; if (ate) { s16 cabe = (ate - 2 - (s16)vcont()) * 5; if (cabe < 5) return TRUE; if (k > cabe) k = cabe; }
        DMA_doDma(DMA_VRAM, (void *)(vista_de[q] + feito * 32), (B_MOTO + q * 120 + v->lugar * 30 + feito) * 32, k * 16, 2);
        feito += k; if (feito < n) return TRUE; feito = 0; vista_n[q]++; return TRUE;
    }
    return FALSE;
}
static VDPSprite *vista_moto(VDPSprite *s, u16 q, const GiroCamera *c, s16 dif, u16 faixa, u16 t)      // t: quadro da camera em que esta imagem aparece. Sempre 4 sprites, para a troca do fim caber na mesma lista
{
    u16 k = vista_ja[q], e, i; s16 x, y; const Vista *v = vistas[q]; VDPSprite *f = s + 4;
    while (v[k + 1].quando <= t && vista_n[q] > k + 1 + (v[k + 1].tam < 12)) { k++; vista_ja[q] = k; vista_foi[q] = giro_imagens; }
    if (giro_acha(c, c->x + dif, 306 - (faixa * 31 >> 5), &x, &y, &e) && x >= -32 && x <= 288 && y <= 250)
        s += m7_molde(s, motos_molde[v[k].tam], x, y, TILE_ATTR(q ? PAL3 : PAL2, TRUE, FALSE, FALSE) + B_MOTO + q * 120 + v[k].lugar * 30 + (v[k].tam < 12 && anima % 12 >= 6 ? 30 : 0));
    for (i = f - s; i; i--, s++) { s->y = 0; s->size = 0; s->attribut = 0; s->x = 1; }
    return s;
}
static VDPSprite *poe(VDPSprite *s, s16 x, s16 y, u16 forma, u16 atr) { s->x = x + 128; s->y = y + 128; s->size = forma; s->attribut = atr; return s + 1; }
static VDPSprite *peca(VDPSprite *s, u16 p, s16 x, s16 y) { return poe(s, x, y, placar_tab[p][1] >> 8, placar_tab[p][0] + B_PLACAR); }
static void numero(VDPSprite *s, u16 v, u16 antes, s16 x, s16 y)     // ate 4 casas, da direita para a esquerda; as que sobram ficam fora da tela. So refaz as casas que mudaram
{
    u16 i, d;
    for (i = 0; i < 4 && v != antes; i++, x -= 7, s++) {
        antes = divide(antes, 10);
        if (i && !v) { s->y = 0; continue; }
        d = divide(v, 10); peca(s, P_D0 + v - d * 10, x, y); v = d;
    }
}
static VDPSprite *poe_moto(VDPSprite *s, u16 q, s16 x, s16 y)
{
    static const u16 onde[2][2] = { { TILE_ATTR(PAL2, TRUE, FALSE, FALSE) + B_MOTO, TILE_ATTR(PAL2, TRUE, FALSE, FALSE) + B_MOTO + 60 }, { TILE_ATTR(PAL3, TRUE, FALSE, FALSE) + B_MOTO + 120, TILE_ATTR(PAL3, TRUE, FALSE, FALSE) + B_MOTO + 180 } };
    static u16 vista_1; static bool dois; const Desenho *d = &des[q]; if (vista_1 != (u16)(anima + 1)) { vista_1 = anima + 1; dois = anima % 12 >= 6; }      // a conta da divisao, uma vez por quadro
    if (d->tam < GRANDE) return s + m7_molde(s, motos_molde[d->tam], x, y, onde[q][d->vaga] + (dois ? 30 : 0));
    return s + m7_molde(s, motos_molde[d->tam], x, y, TILE_ATTR(PAL2, TRUE, FALSE, FALSE) + B_MOTO + lugar(0, d->vaga, dois, d->tam));
}
static bool grandes; static u16 rival_perto;
static VDPSprite *moto_giro(VDPSprite *s, u16 q, const GiroCamera *c, s16 dif, u16 faixa)          // com a camera girando: 8 direcoes
{
    Desenho *d = &des[q]; u16 e, dir = ((c->angulo + 64 - 12) >> 7) & 7, img, tam;        // 12: no SNES a vista nova aparece uns 11 quadros depois do angulo, a 2 por quadro
    s16 x, y;
    if (dif > 255 || dif < -256) return s;                          // giro_acha da a volta a cada 512: mais longe que isso o rival reaparecia do outro lado
    if (!giro_acha(c, c->x + dif, 306 - (faixa * 31 >> 5), &x, &y, &e) || x < -32 || x > 288 || y > 250) return s;
    if (q && (des[0].tam >= GRANDE || des[0].tam_nova >= GRANDE)) return s;
    e = 8192 / e; if (e > 63) e = 63;
    if (q) rival_perto = quadros;
    if (dir) { img = 96 + (q * 7 + dir - 1) * 5; tam = motos_tam_g[e]; } else { img = q ? 72 : 0; tam = e >= 50 && !q && grandes && (u16)(quadros - rival_perto) > 60 ? e >= 54 ? GRANDE + 1 : GRANDE : motos_tam[e]; }
    if (!d->fase && (d->img != img || d->tam != tam) && (u16)(giro_imagens - d->quando) >= 2) { d->img_nova = img; d->tam_nova = tam; d->fase = 1; }
    return poe_moto(s, q, x, y);
}
static VDPSprite *moto(VDPSprite *s, u16 q, const Moto *m, s16 dif, u16 h, u16 img)      // onde pisa e de que tamanho fica: mesma conta do chao
{
    Desenho *d = &des[q]; u16 t, k; s16 x; u8 faixa = m->pista >> 8;
    if (d->faixa != faixa || d->h != h) {
        k = 306 - (faixa * 31 >> 5) - 184 + 2 * h; d->faixa = faixa; d->h = h;
        d->e = divide(255 * (u32)k, 247 - h); d->y = h - 24 + (u16)((40 + h) * (247 - h)) / k; d->w = 8192 / d->e;
    }
    t = motos_tam[d->w > 63 ? 63 : d->w];
    if (!d->fase && (d->img != img || d->tam != t)) { const u16 *p = motos_tab + img + t; d->img_nova = img; d->tam_nova = t; des_de[q][0] = motos_blocos + ((u32)p[0] << 5); des_de[q][1] = motos_blocos + ((u32)p[q ? 12 : 36] << 5); des_pronta[q] = 1; d->fase = 1; }      // sempre de lado: ja prontas no cartucho
    if (dif > 400 || dif < -400) return s;
    x = 128 + divide_s((s32)dif << 8, d->e); if (x < -32 || x > 288) return s;
    return poe_moto(s, q, x, d->y);
}
static void placar()                                              // cada quadro atualiza uma parte: os valores mudam devagar
{
    static u16 resta, pontos; Corrida *r = &corrida; const u16 menos = r->quadro >> 6; u16 v, i; const Moto *m = quadros & 1 ? &r->eu : &r->ele;
    if (r->fim) sat[9].y = sat[10].y = 0;
    else peca(&sat[quadros & 1 ? 9 : 10], quadros & 1 ? P_MINI_EU : P_MINI_ELE, 190 - ((u16)(m->dist_a << 5 | m->dist_b >> 11) * 0x97 >> 8), 192 + (m->pista >> 11));
    switch (quadros & 3) {
    case 0: if (!r->sem_turbo) for (i = 0; i < 3; i++) if (i < r->turbos) { peca(&sat[6 + i], i == r->turbos - 1 && !r->turbo ? P_TURBO_OK : P_TURBO, 234 - i * 8, 208); } else sat[6 + i].y = 0; break;
    case 1: case 3: v = r->fim || r->eu.dist_a >= 8 ? 0 : (u16)((0x80000 - ((u32)r->eu.dist_a << 16 | r->eu.dist_b)) >> 9); if (menos < 24) v = v + menos > 24 ? v + menos - 24 : 0;       // o SNES desconta 24, e a cada 64 quadros 1 a menos
        if (v > 1000) v = 1000;
        if (v != resta) { numero(&sat[11], v, resta, 44, 14); resta = v; } break;
    case 2: v = (s16)r->pontos < 0 ? 0 : r->pontos >> 1; if (v != pontos) { numero(&sat[15], v, pontos, 44, 24); pontos = v; } break;
    }
    if (nsat == 0) { resta = pontos = 0; numero(&sat[11], 0, 0xFFFF, 44, 14); numero(&sat[15], 0, 0xFFFF, 44, 24); }
}
// --- faixa branca da largada e da chegada: X = 1024 a 1031, linhas 176 a 327 do chao, como no SNES ---
#define B_FAIXA (B_PLACAR + PLACAR_BLOCOS)
static const GiroFaixa faixa_giro = { 1024, 8, 176, 152, 0xEE };
static u16 faixa_bloco[5][8];                                     // [largura 6 8 10 12 14][quanto anda em 8 linhas: 0 2 ... 14]
static u16 faixa_molda(u8 *b)                                     // desenha os pedacos na RAM; devolve quantos blocos
{
    u16 w, i, y, x, n = 0, larg, c;
    for (w = 0; w < 5; w++) for (i = 0; i < 8; i++) {
        larg = (w * 2 + 6 + i * 2 + 7) >> 3; faixa_bloco[w][i] = B_FAIXA + n | (larg - 1) << 12; memset(b + n * 32, 0, larg * 32);
        for (y = 0; y < 8; y++) for (x = 0; x < w * 2 + 6; x++) {
            u8 *p; c = x + (i * 2 * y + 4 >> 3); p = b + (n + (c >> 3)) * 32 + y * 4 + ((c & 7) >> 1);
            *p |= (x < 2 - (w < 2) || x >= w * 2 + 4 + (w < 2) ? FAIXA_BORDA : (x + y) & 1 ? FAIXA_MEIO & 15 : FAIXA_MEIO >> 4) << (c & 1 ? 0 : 4);
        }
        n += larg;
    }
    return n;
}
static VDPSprite *faixa(VDPSprite *s, s16 cam, u16 h)
{
    s16 k = 0x60 + h - 56, dx = ((cam - 1032 + 512) & 1023) - 512, passo_x, r, y, w, i; s32 x; u16 b, wq, vira;
    if (dx > 330 || dx < -330) return s;
    passo_x = divide_s((s32)dx << 8, k); passo_x += passo_x >> 8;                 // quanto anda por linha, em 1/256
    r = divide_s((s32)k * (223 - h) - (s32)24 * (176 - 224 + h), 176 - 224 + h + k);              // onde cai a linha 176 do chao; a 327 fica 13 pedacos acima
    y = divide_s((s32)k * (223 - h) - (s32)24 * (328 - 224 + h), 328 - 224 + h + k); i = divide_s((s32)passo_x * 8 >> 8, 1); if (i < 0) i = -i;
    i = (i + 1) >> 1; if (i > 7) i = 7;
    x = ((s32)127 << 8) + (s32)passo_x * (r + 16); w = divide_s(8 * 256, k); wq = w * (r + 20); w <<= 3; passo_x <<= 3; y += 4;
    const u16 at = TILE_ATTR(PAL0, TRUE, FALSE, passo_x < 0), *q; vira = passo_x < 0;
    for (r += 128 + h - 8, y += 128 + h - 8; r > y; r -= 8, x -= passo_x, wq -= w) {
        s16 l = wq >> 9, p = x >> 8; l -= 2; if (l < 1) l = 0; else if (l > 5) l = 4; else l--;         // metade da largura: 3 a 7
        q = &faixa_bloco[l][i]; b = *q;
        if (vira) p -= ((b >> 12) << 3) + 2 - l * 2;
        if (p < -31 || p > 255) continue;
        s->y = r; s->size = b >> 12 << 2; s->attribut = at + (b & 0xFFF); s->x = p + 128; s++;
    }
    return s;
}
volatile u16 n_antes_marcas;
static void sprites(s16 cam, u16 h)                               // lista para o proximo quadro: placar, motos (a de perto na frente), marcas do chao
{
    VDPSprite *s = sat + FIXOS; Corrida *r = &corrida; u16 n;
    n = vcont(); if (n < (r->linha ? 164 : 200) || n > 223) placar();       // quadro apertado (com a faixa da chegada na tela sobra ainda menos): o placar espera o proximo
    if (!r->esconde) {
        if (r->eu.pista >= r->ele.pista) { s = moto(s, 0, &r->eu, -r->dif, h, r->inclina * 12); s = moto(s, 1, &r->ele, r->dif, h, 72); }
        else { s = moto(s, 1, &r->ele, r->dif, h, 72); s = moto(s, 0, &r->eu, -r->dif, h, r->inclina * 12); }
    }
    if (r->linha) s = faixa(s, cam, h);
    n = s - sat; if (n > n_antes_marcas) n_antes_marcas = n;
    n += m7_marcas(s, 63 - n, cam, h);
    if (n != nsat) { if (nsat) sat[nsat - 1].link = nsat; sat[n - 1].link = 0; nsat = n; }
}
static void placar_fixo()
{
    VDPSprite *s = sat; u16 i;
    memset(sat, 0, 64 * sizeof(VDPSprite)); for (i = 0; i < 64; i++) sat[i].link = i + 1;
    s = peca(s, P_META, 8, 200); s = peca(s, P_LARGADA, 184, 200); s = peca(s, P_TEXTOS, 52, 16);
    if (!corrida.sem_turbo) { s = peca(s, P_BARRA, 218, 200); s = peca(s, P_PONTA, 234, 200); s = peca(s, P_CARGA_V, 222, 203); }
    nsat = 0;
}
static u16 botoes_snes(u16 j)                                     // direcional = faixa, B = turbo
{
    return (j & BUTTON_B ? R_TURBO : 0) | (j & BUTTON_UP ? R_CIMA : 0) | (j & BUTTON_DOWN ? R_BAIXO : 0);
}
static void monta_tela()
{
    u16 x, y, l[64];
    VDP_setEnable(FALSE); VDP_setScreenWidth256(); VDP_setScreenHeight224(); VDP_setPlaneSize(64, 32, FALSE);
    VDP_setBGAAddress(0xC000); VDP_setBGBAddress(0xE000); VDP_setSpriteListAddress(0xD000); VDP_setHScrollTableAddress(0xD400); VDP_setWindowAddress(0xF000);
    VDP_setScrollingMode(HSCROLL_LINE, VSCROLL_PLANE); VDP_setHilightShadow(TRUE); VDP_setBackgroundColor(0);
    DMA_doVRamFill(0, 0, 0, 1); DMA_waitCompletion(); VDP_setAutoInc(2);
    cores(0); brilho = brilho_na_tela = 0;
    DMA_doDma(DMA_VRAM, (void *)ceu_blocos, B_CEU * 32, (ceu_blocos_fim - ceu_blocos) / 2, 2);
    DMA_doDma(DMA_VRAM, (void *)placar_blocos, B_PLACAR * 32, PLACAR_BLOCOS * 16, 2);
    x = faixa_molda(giro_memoria()) * 16; DMA_doDma(DMA_VRAM, giro_memoria(), B_FAIXA * 32, x, 2);
    for (y = 0; y < 32; y++) { fila(VDP_BG_A, y, 0, 1); fila(VDP_BG_B, y, 0, 1); }
    fila(VDP_BG_A, 4, ceu_mapa, 3); fila(VDP_BG_B, 0, ceu_mapa + 96, 7); nuvens = 7;
    for (y = 0; y < 22; y++) { for (x = 0; x < 64; x++) l[x] = y * 32 + (x & 31); DMA_doDma(DMA_VRAM, l, VDP_BG_A + (y + 7) * 128, 64, 2); }
    { u16 k = 1; for (x = 2; x < 16; x++) if (pista_cor[x] < pista_cor[k]) k = x;                 // linha do horizonte: a cor mais escura
      k |= k << 4; k |= k << 8; for (x = 0; x < 32; x++) { *(vu32 *)0xC00004 = 0x40000000 | (u32)(x * 32) << 16; *(vu32 *)0xC00000 = (u32)k << 16 | k; } }
}
static void carga_do_turbo()                                      // barra vermelha: enche em 16 passos
{
    u16 i, n = placar_tab[P_CARGA_V][0] & 0x7FF; u32 cheio = *(const u32 *)&placar_blocos[n * 32], m;
    for (i = 0; i < 2; i++) {
        s16 k = carga - i * 8; m = k <= 0 ? 0 : k >= 8 ? cheio : cheio & ~(0xFFFFFFFFu >> (k * 4));
        *(vu32 *)0xC00004 = 0x40000000 | ((u32)(((B_PLACAR + n + i) * 32) & 0x3FFF) << 16) | ((B_PLACAR + n + i) * 32 >> 14);
        *(vu32 *)0xC00000 = m; *(vu32 *)0xC00000 = m;
    }
    carga_na_tela = carga;
}
// --- trechos em que a camera gira (largada e volta da vitoria) ---
static u8 troca_planos; static u16 *manda, para; static volatile u16 falta_mandar;
#define mapa_ram M7_EM(m7_privada, 1536, u16)       // 22 x 64
static void mapa_a(bool giro)                                     // plano A do horizonte para baixo: o anel ou, com giro, nada (e em prioridade baixa, para o chao ficar na sombra); vai para o video no intervalo
{
    u16 x, y, *l = mapa_ram;
    for (y = 0; y < 22; y++) {
        if (giro) for (x = 0; x < 64; x++) *l++ = B_CEU;
        else for (x = 0; x < 64; x++) *l++ = y == 21 && x > 31 ? B_CEU : y * 32 + (x & 31);
    }
}
static void manda_mapa() { DMA_doDma(DMA_VRAM, mapa_ram, VDP_BG_A + 7 * 128, 22 * 64, 2); }
// o ceu acompanha o giro, como no SNES: as montanhas andam 1 ponto por grau (1/1024 de volta) e as nuvens 1/4 disso, 60 vezes por segundo (as imagens do chao saem a cada 3 quadros)
static u16 ceu_fila[32], ceu_n, ceu_t; static u16 ceu_ant, ceu_h, ceu_imagem; static volatile u16 ceu_atraso;      // angulos ja calculados pela logica, um por quadro; quantos; em que quadro da TV comecou (a foto do SNES mostra a conta de 2 quadros antes: medido com juiz_ceu.py)
static void anda_ceu()
{
    vu32 *const d = (vu32 *)0xC00000; s16 i_ = (u16)vtimer - ceu_t - 2 - ceu_atraso; u16 i = i_ < 0 ? 0 : i_, a, n, h = giro_na_tela; u32 v; const u16 tela = giro_imagens & 1 ? 0 : 1;
    if (i >= ceu_n) i = ceu_n - 1;
    a = ceu_fila[i & 31]; if (a == ceu_ant && giro_imagens == ceu_imagem) return;
    ceu_ant = a; ceu_imagem = giro_imagens; n = h > ceu_h ? h : ceu_h; ceu_h = h;
    v = (u32)(a & 1023) << 16 | (((a >> 2 & 255) - (tela ? 256 : 0)) & 0xFFFF);
    *(vu16 *)0xC00004 = 0x8F02; *(vu32 *)0xC00004 = tela ? 0x5C000003 : 0x58000003;
    for (i = h >> 3; i; i--) { *d = v; *d = v; *d = v; *d = v; *d = v; *d = v; *d = v; *d = v; }
    for (i = h & 7; i; i--) *d = v;
    v = tela ? 0xFF00 : 0; for (i = n - h; i; i--) *d = v;                 // o horizonte subiu: estas linhas voltam a ser chao
}
static VDPSprite vista_fim[2][8]; static volatile u8 vista_troca; volatile u16 giro_passo; static u32 giro_t0;      // giro_t0: vtimer do passo 0
static void intervalo_giro()                                      // em todo intervalo da TV, enquanto o motor de giro desenha
{
    u16 n_;
    if (vista_troca && (u16)(vtimer - giro_t0) >= (vista_troca == 1 ? 132 : 136)) { DMA_doDma(DMA_VRAM, vista_fim[vista_troca - 1], 0xD000 + FIXOS * 8, 32, 2); vista_troca = vista_troca == 1 ? 2 : 0; }
    if (troca_planos == 1 && !giro_imagens) return;
    anda_ceu(); if (mostra_nuvens(horizonte) && !troca_planos) return;      // e mais nada neste intervalo: junto com as cores passava do fim dele. So quando o horizonte cruza um bloco; no fim do intervalo nunca sobrava vez e o ceu ficava preto atras das montanhas
    if (troca_planos == 1) { troca_planos = 0; manda_mapa(); manda_cores(); return; }
    if (falta_mandar) { u16 n = falta_mandar > 1536 ? 1536 : falta_mandar; DMA_doDma(DMA_VRAM, manda, para, n, 2); manda += n; para += n * 2; falta_mandar -= n; return; }
    if (cores_prontas) { if ((n_ = vcont()) < 252 && n_ >= 200) manda_cores(); return; }      // se nao couber, vai no proximo
    if ((n_ = vcont()) >= 248 || n_ < 200) return;                  // nao cabe mais nada neste intervalo: passar do fim dele entorta o chao inteiro
    if (carga != carga_na_tela) { if (n_ < 240) carga_do_turbo(); }
    else if (largando) copia_vista(249); else copia_moto(249);
}
static void rumo(u16 *r)                                          // tarefa 416D do SNES: escala a A0, horizonte a 56, altura a 90
{
    if (r[0] != 0xA0) r[0] += r[0] < 0xA0 ? 1 : -1;
    if (r[6] != 56) r[6] += r[6] < 56 ? 1 : -1;
    if (r[2] != 0x90) r[2] += r[2] < 0x90 ? 1 : -1;
}
#define FRENTE 6                                                  // a imagem do chao aparece uns 6 quadros depois da conta: o roteiro da camera anda esse tanto na frente do ceu, e os dois ficam no mesmo instante do SNES
static void camera(Roteiro *t, bool vitoria) { if (vitoria && !t->livre && !(t->n + 1 & 2)) rumo(t->r); roteiro_quadro(t); ceu_fila[ceu_n++ & 31] = t->r[5]; }
static void gira(bool vitoria)
{
    const u32 entrou = vtimer; static Roteiro t; Corrida *r = &corrida; GiroCamera c; VDPSprite *s; u16 passo = 0, finais = 0, n, i, frente = 0, ordem = 0, botao = 0; u32 v;
    if (!vitoria) giro_quente = 0; else { SYS_disableInts(); fila(VDP_BG_A, 4, ceu_mapa, 1); SYS_enableInts(); }      // devolve as montanhas da metade direita (ver entra_anel)
    vistas = vistas_largada; roteiro_inicia(&t, vitoria ? 0x41A6 : 0x3FAC, 0x60 + horizonte - 56, 0x50 + horizonte - 56, 0, horizonte);
    giro_metade = !vitoria || m7_vaga() ? 1 : 2;                 // o anel continua na tela, com as marcas, ate a primeira imagem estar pronta
    if (!vitoria) { numero(&sat[15], 0, 0xFFFF, 44, 24); n = FIXOS; for (i = 0; i < n; i++) sat[i].link = i + 1; sat[n - 1].link = 0; nsat = n; SYS_disableInts(); DMA_doDma(DMA_VRAM, sat, 0xD000, n * 4, 2); SYS_enableInts(); }
    mapa_a(TRUE); cor_chao = giro_pista_cor; prepara_cores(brilho_na_tela = brilho);
    ceu_n = ceu_atraso = 0; ceu_ant = 0xFFFF; ceu_h = horizonte; ceu_t = vtimer; ceu_fila[ceu_n++] = t.r[5];
    if (!vitoria) while (frente < FRENTE) { camera(&t, FALSE); frente++; }
    largando = !vitoria; if (!vitoria) { vista_n[0] = vista_n[1] = vista_ja[0] = vista_ja[1] = vista_pronta[0] = vista_pronta[1] = 0; SYS_disableInts(); while (vista_n[0] < 4 || vista_n[1] < 4) { prepara_vistas(); copia_vista(0); } SYS_enableInts(); }      // tela ainda preta: as quatro primeiras vistas de uma vez
    grandes = vitoria; rival_perto = quadros; des[0].quando = des[1].quando = giro_imagens - 2; troca_planos = 1; giro_no_intervalo = intervalo_giro; giro_luz = &luz; giro_nevoa = giro_pista_nevoa; giro_liga(giro_pista_tab, B_MARCA, 0, &giro_forma_pista72, horizonte); v = vitoria ? entrou - 4 : vtimer; ceu_t = v; giro_t0 = v; giro_quente = 1;
    while (TRUE) {
        n = vtimer - v; v += n; if (n > 8) n = 8; if (vitoria) { botao = le_controle(); prepara_motos(); } else prepara_vistas();
        while (n--) {                                             // a logica anda 60 vezes por segundo; a imagem, quantas der
            quadros++; anima++; passo++; if (!vitoria) corrida_som_passo(passo);
            if (vitoria) {
                regras_quadro(r, 0); if (botao & (BUTTON_A | BUTTON_START)) t.apaga = TRUE;
                if (!r->espera && !t.fim) { camera(&t, TRUE); if (frente < FRENTE) { camera(&t, TRUE); frente++; ceu_atraso = frente > 2 ? frente - 2 : 0; } }      // o chao ganha a frente aos poucos, sem salto; o ceu nao
                else ceu_fila[ceu_n++ & 31] = t.r[5];
                if (t.apaga && brilho && !(passo % 5)) brilho--;
            } else {
                if (!t.fim) camera(&t, FALSE); else ceu_fila[ceu_n++ & 31] = t.r[5];
                if (brilho < 15 && !(passo - 2 & 7) && passo > 8) brilho++;
            }
            if (passo < 8 || (passo & 15) < 4) placar();         // quase nada muda aqui: uma volta completa a cada 16 quadros
        }
        giro_passo = passo; if (vitoria && !brilho && !brilho_na_tela) break;
        if (!vitoria && t.fim && finais++) { giro_espera(); if (giro_imagens & 1) break; }     // termina na tela que nao usa o lugar do anel
        cam_x = r->cam + 127; horizonte = t.r[6];
        giro_faixa = r->linha ? &faixa_giro : 0;
        c.escala = t.r[0] & 0xFF; c.altura = t.r[2]; c.angulo = t.r[5]; c.horizonte = horizonte; c.x = cam_x; c.y = 248;
        s = sat + FIXOS; s16 y0, y1, x; u16 e; i = giro_acha(&c, c.x + r->dif, 306 - ((r->eu.pista >> 8) * 31 >> 5), &x, &y0, &e) && giro_acha(&c, c.x - r->dif, 306 - ((r->ele.pista >> 8) * 31 >> 5), &x, &y1, &e) && y1 > y0; ordem = i;
        if (!vitoria) for (n = 0; n < 2; n++) { u16 q = n ^ i; s = vista_moto(s, q, &c, q ? -r->dif : r->dif, (q ? r->ele.pista : r->eu.pista) >> 8, passo + FRENTE); }
        else for (n = 0; n < 2; n++) { u16 q = n ^ i; if (q ? r->fim < 2 : 1) s = moto_giro(s, q, &c, q ? -r->dif : r->dif_fim, (q ? r->ele.pista : r->eu.pista) >> 8); }
        n = s - sat; for (i = 0; i < n; i++) sat[i].link = i + 1;
        sat[n - 1].link = 0; nsat = n;
        if (brilho != brilho_na_tela && !cores_prontas && !troca_planos) { prepara_cores(brilho_na_tela = brilho); cores_prontas = 1; }
        giro_quadro(&c, sat, n);
    }
    if (vitoria) { giro_desliga(); giro_luz = 0; giro_nevoa = 0; corrida_musica(0); return; }
    // a camera parou, mas as motos ainda trocam de vista: a troca vai direto para a lista de sprites que esta na tela
    {
        u16 k; VDPSprite *l = giro_lista(&k) + FIXOS, *f = vista_fim[0]; for (n = 0; n < 2; n++, f += 8) {
            while (vista_n[0] < 8 || vista_n[1] < 7) { prepara_vistas(); if ((u16)(vtimer - giro_t0) > 200) break; }
            s = f; for (i = 0; i < 2; i++) { u16 q = i ^ ordem; s = vista_moto(s, q, &c, q ? -r->dif : r->dif, (q ? r->ele.pista : r->eu.pista) >> 8, n ? 134 : 130); }
            for (k = 0; k < 8; k++) f[k].link = l[k].link;
        }
        vista_troca = 1;
    }
    // volta para o anel sem piscar: monta a pista na RAM, manda aos poucos e troca tudo num intervalo so
    m7_liga(&pista, horizonte); 
    for (i = 0; i < 22; i += 16) {
        u8 *b = giro_memoria(); n = i + 16 > 22 ? 22 - i : 16; m7_na_ram(b, cam_x, i, n);
        if (!i) { u16 k = 1; for (u16 q = 2; q < 16; q++) if (pista_cor[q] < pista_cor[k]) k = q; for (u16 q = 0; q < 32; q++) *(u32 *)(b + q * 32) = k * 0x11111111u; }
        manda = (u16 *)b; para = i * 1024; falta_mandar = n * 512; while (falta_mandar);
    }
    mapa_a(FALSE); { u16 *b = (u16 *)giro_memoria(); for (i = 0; i < GIRO_TELA / 16; i++) b[i] = B_CEU; }
    for (i = 0; i < 64; i++) sat[i].link = i + 1;
    m7_abre_marcas();
    while (vista_troca) if ((u16)(vtimer - giro_t0) > 200) break;
    largando = vista_troca = 0; for (i = 0; i < 2; i++) { des[i].img = i ? 72 : 0; des[i].tam = i ? 6 : 10; des[i].vaga = 1; des[i].fase = 0; des_pronta[i] = 0; }
    nsat = 0; brilho = brilho_na_tela = 15; cor_chao = pista_cor; prepara_cores(15); troca_planos = 2;
}
static void livra_nuvens()                                        // no intervalo seguinte ao de entra_anel: o primeiro m7_quadro zera a rolagem do ceu
{
    u16 i; // as nuvens estao na sombra (prioridade baixa): nas linhas 0 a 31 o plano A olha para a sua metade direita, vazia nas fileiras 4 (montanhas, que com o horizonte em 55 sobem 1 linha) e 28 (fim do chao, que da a volta no plano e com o horizonte baixo aparece no topo)
    VDP_setAutoInc(2); *(vu32 *)0xC00004 = 0x54000003; for (i = 32; i; i--) *(vu32 *)0xC00000 = 256ul << 16;
    *(vu32 *)0xC00004 = 0x40000003 | (u32)(VDP_BG_A - 0xC000 + 4 * 128 + 64) << 16; for (i = 16; i; i--) *(vu32 *)0xC00000 = (u32)B_CEU << 16 | B_CEU;
}
static void entra_anel()                                          // no intervalo da TV
{
    giro_desliga(); giro_luz = 0; giro_nevoa = 0;
    manda_mapa(); DMA_doDma(DMA_VRAM, giro_memoria(), VDP_BG_B + GIRO_PLANO * 128, GIRO_TELA / 16, 2); manda_cores(); troca_planos = 0;
}
// --- FF 60: a corrida da demonstracao (abertura). A camera segue um roteiro so, as motos vao lado a lado e a tela abre e fecha com a cortina de borda rasgada ---
#define LINHAS_A 224
#define BEIRAS 9
#define beira(k) (M7_EM(m7_privada, 0, s16) + (k) % BEIRAS * LINHAS_A)      // uma tabela por quadro, feitas antes da hora: rolagem do plano A em cada linha = beira da cortina - 256 (o plano tem a metade direita preta, na frente de tudo). So as 3 primeiras cabem antes do mapa
#define T_PRETO B_PLACAR                            // 16 blocos pretos (o placar nao aparece aqui)
#define MONTES 24                                   // sprites que tapam as montanhas, que ja usam o plano A: 3 fileiras de 8
#define TAPAS 9                                     // e as motos, que passam na frente do plano A
#define DEMO_ABRE 68                                // quadros contados do comando FF no SNES
#define DEMO_FECHA 405
#define DEMO_FIM 432
#define FRENTE_D 8                                  // como FRENTE; aqui a pista corre, e cada imagem tem de valer para o meio do tempo em que fica na tela
u32 demo_desde;      // quando o jogo leu a FF 60 (0 = agora)
static u32 demo_t0; static volatile u16 beira_n; static volatile u8 cortina_mapa; static u16 sorte;
static void cortina_linhas(u16 linha, u16 n, const s16 *de) { DMA_doDma(DMA_VRAM, (void *)(de + linha), (giro_imagens & 1 ? 0xD800 : 0xDC00) + linha * 4, n, 4); }      // so a palavra do plano A, na tabela da tela que esta aparecendo
static void cortina_passo(const s16 *l, s16 *d, bool fecha)         // C3:01E4: trechos de 3 a 34 linhas, cada um anda 8 a 11 pontos (9 a 12 quando fecha)
{
    s16 x; u16 n = LINHAS_A, k, p;
    while (n) {
        sorte = sorte & 1 ? sorte >> 1 ^ 0xB400 : sorte >> 1; k = (sorte & 31) + 3; p = (sorte >> 8 & 3) + 8; if (k > n) k = n; n -= k;
        if (!fecha) while (k--) { x = *l++ + p; *d++ = x > 0 ? 0 : x; }
        else { p++; while (k--) { x = *l++ - p; *d++ = x < -256 ? -256 : x; } }
    }
}
static void cortina_prepara(u16 q)                                  // no laco: as tabelas dos proximos quadros
{
    const bool fecha = q > 200; const u16 zero = fecha ? DEMO_FECHA : DEMO_ABRE; u16 k = q < zero ? 0 : q - zero;
    if (fecha && q < DEMO_FECHA - 30) return;
    if (fecha && beira_n > 28) { memset(beira(0), 0, LINHAS_A * 2); beira_n = 0; }
    k += giro_imagens ? 7 : 2; if (k > 28) k = 28;
    while (beira_n < k) { const u16 n = beira_n; if (!fecha && n == 27) memset(beira(28), 0, LINHAS_A * 2); else cortina_passo(beira(n), beira(n + 1), fecha); beira_n = n + 1; }
    if (!fecha && q > DEMO_ABRE + 60) beira_n = 29;
}
static u16 poe_x(s16 x) { return x > 256 ? 384 : x + 128; }
static void fila_preta(bool sim)                                     // a metade direita (fora da tela com a rolagem em 0) das 4 fileiras do ceu. Escrita direta: com a lista e 4 copias o intervalo passava da linha 27 e o chao saia com faixas pretas
{
    const u32 p = (sim ? TILE_ATTR(PAL2, TRUE, FALSE, FALSE) + T_PRETO : B_CEU) * 0x10001UL; u16 i, j;
    *(vu16 *)0xC00004 = 0x8F02;
    for (i = 0; i < 4; i++) { *(vu32 *)0xC00004 = VDP_WRITE_VRAM_ADDR((u32)VDP_BG_A + i * 128 + 64); for (j = 0; j < 16; j++) *(vu32 *)0xC00000 = p; }
}
static bool tapada(u16 q) { return q < DEMO_ABRE + 48 || q > DEMO_FECHA - 20; }      // imagens com os sprites pretos na lista
static bool cortina_quadro(void)                                    // em todo intervalo da TV
{
    const u16 q = (u16)(vtimer - demo_t0); const bool fecha = q > 200; u16 k = fecha ? q < DEMO_FECHA ? 0 : q - DEMO_FECHA : q < DEMO_ABRE ? 0 : q - DEMO_ABRE, i, j; s16 x; const s16 *b;
    if (fecha ? q < DEMO_FECHA - 8 : q > DEMO_ABRE + 40) { if (!fecha && cortina_mapa) { cortina_mapa = 0; fila_preta(FALSE); return TRUE; } return FALSE; }
    if (k > beira_n) k = beira_n; b = beira(k);
    cortina_linhas(0, 32, b);
    if (!cortina_mapa) { if (q > DEMO_FECHA - 4) { cortina_mapa = 1; fila_preta(TRUE); } return TRUE; }      // a rolagem das duas telas ja esta em 0 quando o preto entra no mapa. Um quadro so para isso: junto com o resto passava da linha 27, a primeira troca do chao
    cortina_linhas(56, 168, b);
    *(vu16 *)0xC00004 = 0x8F08; *(vu32 *)0xC00004 = 0x50060003;
    for (i = 0; i < 3; i++) { x = b[36 + i * 8] + 256; for (j = 0; j < 8; j++, x += 32) *(vu16 *)0xC00000 = poe_x(x); }
    { const u16 y = fecha ? 112 : 136; for (i = 0; i < 3; i++) { x = b[y + 16 + i * 32 > 223 ? 223 : y + 16 + i * 32] + 256; for (j = 0; j < 3; j++, x += 32) *(vu16 *)0xC00000 = poe_x(x); } }
    *(vu16 *)0xC00004 = 0x8F02; return FALSE;
}
static void intervalo_demo()
{
    u16 n_;
    if (troca_planos == 1 && !giro_imagens) return;
    anda_ceu(); if (cortina_quadro()) return;
    if (troca_planos == 1) { troca_planos = 0; manda_mapa(); manda_cores(); return; }
    if (cores_prontas) { if ((n_ = vcont()) < 252 && n_ >= 200) manda_cores(); return; }
    if ((n_ = vcont()) < 250 && n_ >= 200) copia_vista(252);
    n_ = vcont(); if (n_ < 200) n_ += 262; fim_anel = n_; if (n_ > pior_anel) pior_anel = n_;
}
static s16 nominal(s16 q) { return q < 200 ? (q - DEMO_ABRE) * 9 + ((q - DEMO_ABRE) >> 1) : 256 - (q - DEMO_FECHA) * 10 - ((q - DEMO_FECHA) >> 1); }      // onde a beira anda em media
u16 cena_demonstra(void)                                          // 0 = foi ate o fim; senao, o quadro (contado de 25 antes de demo_desde) em que apertaram A, B ou START
{
    static Roteiro t; Corrida *r = &corrida; GiroCamera c; VDPSprite *s; u16 i, n, q, ordem, botao = 0, som = 0; s16 passo, corte; u32 v;
    demo_t0 = (demo_desde ? demo_desde : vtimer) - 25;                                        // o jogo chama a cena 25 quadros depois do instante em que o SNES le o comando (a fita comecava ai)
    cor_chao = pista_cor; monta_tela(); regras_inicia(r, FALSE); horizonte = 56; memset(des, 0, sizeof des); sorte = 0xACE1; beira_n = 0; cortina_mapa = 1; pior_anel = 0;
    { u32 b[128]; memset(b, 0x11, sizeof b); SYS_disableInts(); DMA_doDma(DMA_VRAM, b, T_PRETO * 32, 256, 2); fila_preta(TRUE); SYS_enableInts(); }
    for (i = 0; i < 22; i++) for (n = 0; n < 64; n++) mapa_ram[i * 64 + n] = n > 31 ? TILE_ATTR(PAL2, TRUE, FALSE, FALSE) + T_PRETO : B_CEU;
    for (i = 0; i < LINHAS_A; i++) beira(0)[i] = -256;
    roteiro_inicia(&t, 0x40C6, 255, 64, 0, 56);
    s = sat; for (i = 0; i < MONTES; i++) s = poe(s, 256, 32 + (i >> 3) * 8, SPRITE_SIZE(4, 1), TILE_ATTR(PAL2, TRUE, FALSE, FALSE) + T_PRETO);
    for (i = 0; i < TAPAS; i++) s = poe(s, 256, 136 + i / 3 * 32, SPRITE_SIZE(4, 4), TILE_ATTR(PAL2, TRUE, FALSE, FALSE) + T_PRETO);
    giro_metade = 1; cor_chao = giro_pista_cor; prepara_cores(brilho_na_tela = brilho = 15);
    vistas = vistas_demo; vista_n[0] = vista_n[1] = vista_ja[0] = vista_ja[1] = vista_pronta[0] = vista_pronta[1] = 0; largando = 1; troca_planos = 1; giro_luz = &luz; giro_nevoa = giro_pista_nevoa; giro_faixa = 0; giro_quente = 0;
    giro_liga(giro_pista_tab, B_MARCA, 0, &giro_forma_pista72, 56);
    SYS_disableInts(); for (i = 0; i < 2; i++) { DMA_doDma(DMA_VRAM, beira(0), 0xD800 + i * 1024, 32, 4); DMA_doDma(DMA_VRAM, beira(0), 0xD800 + i * 1024 + 224, 168, 4); }
    while (vista_n[0] < 4 || vista_n[1] < 4) { prepara_vistas(); copia_vista(0); }
    VDP_setAutoInc(2); SYS_enableInts();
    v = giro_t0 = vtimer; passo = (s16)(v - demo_t0) - 62; ceu_n = ceu_atraso = 0; ceu_ant = 0xFFFF; ceu_h = 56; ceu_t = v; ceu_fila[ceu_n++] = 0;
    for (corte = passo + 1; corte <= passo + FRENTE_D; corte++) { if (corte > 0) roteiro_quadro(&t); ceu_fila[ceu_n++ & 31] = t.r[5]; }
    c.horizonte = 56; c.y = 248; giro_no_intervalo = intervalo_demo; VDP_setEnable(TRUE);
    while (TRUE) {
        n = vtimer - v; v += n; if (n > 8) n = 8; i = le_controle(); prepara_vistas();
        while (n--) { quadros++; anima++; passo++; if (passo + FRENTE_D > 0) roteiro_quadro(&t); ceu_fila[ceu_n++ & 31] = t.r[5]; }
        q = passo + 62; if (som == 0 && q >= DEMO_ABRE - 2) { som = 1; corrida_efeito(186); } if (som == 1 && q >= DEMO_FECHA - 3) { som = 2; corrida_efeito(186); }
        if (!botao && q >= 105 && q < 415 && i & (BUTTON_A | BUTTON_B | BUTTON_START)) botao = q;
        if (q >= DEMO_FIM || (botao && q >= botao + 24)) break;
        bancada_sai_com(0); cortina_prepara(q);
        q += FRENTE_D;                                               // o quadro em que esta imagem aparece
        cam_x = 144 + 17 * (s16)(q - 62); c.escala = t.r[0] & 0xFF; c.altura = t.r[2]; c.angulo = t.r[5]; c.x = cam_x; giro_pivo(t.r[8]);
        corte = q < 110 ? nominal(q) - 6 : q > DEMO_FECHA - 6 ? nominal(q + 3) - 4 : 256; if (corte > 256) corte = 256; giro_luz_ate = corte == 256 ? 0 : corte < 1 ? 1 : corte;
        { s16 y0, y1, x; u16 e; ordem = giro_acha(&c, c.x, 306 - ((r->eu.pista >> 8) * 31 >> 5), &x, &y0, &e) && giro_acha(&c, c.x, 306 - ((r->ele.pista >> 8) * 31 >> 5), &x, &y1, &e) && y1 > y0; }
        s = sat; if (tapada(q)) { s += MONTES + TAPAS; for (i = 0; i < MONTES + TAPAS; i++) { sat[i].x = 384; if (i >= MONTES) { sat[i].y = 128 + (q > 200 ? 112 : 136) + (i - MONTES) / 3 * 32; sat[i].size = SPRITE_SIZE(4, 4); } else { sat[i].y = 160 + (i >> 3) * 8; sat[i].size = SPRITE_SIZE(4, 1); } sat[i].attribut = TILE_ATTR(PAL2, TRUE, FALSE, FALSE) + T_PRETO; } }
        for (n = 0; n < 2; n++) { u16 m = n ^ ordem; s16 x, y; u16 e; const u16 f = (m ? r->ele.pista : r->eu.pista) >> 8; if (giro_acha(&c, c.x, 306 - (f * 31 >> 5), &x, &y, &e) && x < corte + 40) s = vista_moto(s, m, &c, 0, f, q); }
        n = s - sat; if (!n) { s = poe(s, 256, 100, 0, 0); n = 1; } for (i = 0; i < n; i++) sat[i].link = i + 1;
        sat[n - 1].link = 0; nsat = n; giro_quatro = tapada(q); giro_quadro(&c, sat, n);
    }
    giro_espera(); VDP_setEnable(FALSE); giro_desliga(); giro_luz = 0; giro_nevoa = 0; giro_luz_ate = 0; giro_quatro = 0; giro_no_intervalo = 0; largando = 0;
    SYS_disableInts(); memset(cores_ram, 0, 128); manda_cores(); SYS_enableInts();
    return botao;
}
u16 cena_corrida(bool com_turbo)                                  // devolve 1 = o jogador ganhou, 2 = o rival
{
    Corrida *r = &corrida; u16 j, passo = 0; u32 t;
    cor_chao = pista_cor; aqui[0] = 0x4D374D37; aqui[1] = 0xC7E1A5B2;
    corrida_musica(44); monta_tela(); regras_inicia(r, com_turbo); placar_fixo(); horizonte = 56; cam_x = 0x374 + 127; memset(des, 0, sizeof des); des[0].img = des[1].img = 99; carga = 0; carga_na_tela = 99;
    VDP_setEnable(TRUE); gira(FALSE); t = vtimer; passo = t - giro_t0;      // o tempo de verdade desde o comeco do giro: a contagem e os bipes seguem sem pular
    quadros = atrasos = pior_anel = 0;
    sprites(cam_x, horizonte);
    while (TRUE) {
        while (vtimer == t);
        if (vtimer - t > 1) atrasos += vtimer - t - 1;
        t = vtimer; quadros++;
        SYS_disableInts(); Z80_enableBusProtection();              // o som nao le a ROM enquanto se copia da RAM: no aparelho isso pode estragar a RAM (notas do Kabuto)
        if (troca_planos) entra_anel(); else { m7_mostra_marcas(); if (quadros == 2) livra_nuvens(); }
                                                                  // o chao escreve direto no video: nada pode se meter no meio
        *(vu32 *)0xC00004 = 0x40000010; *(vu16 *)0xC00000 = M7_PLANO - horizonte; *(vu16 *)0xC00000 = 0;
        DMA_doDma(DMA_VRAM, sat, 0xD000, nsat * 4, 2); mostra_nuvens(horizonte);
        if (brilho != brilho_na_tela) cores(brilho_na_tela = brilho);
        if (carga != carga_na_tela) carga_do_turbo();
        if (!(quadros & 1)) copia_moto(0); else m7_copia();
        Z80_disableBusProtection();
        VDP_setAutoInc(2);
        m7_quadro(cam_x, horizonte);
        fim_anel = vcont(); if (fim_anel < 224 && fim_anel > pior_anel && quadros > 8) pior_anel = fim_anel;
        t_a = vcont(); j = le_controle();
        if (prova) { if (prova == 2) regras_quadro(r, prova_bot); else regras_inicia(r, prova == 1); prova = 0; passo = 128; }
        else if (pede) r->esconde = 1;                                 // testes: a corrida so anda a pedido
        else {
            passo++; anima++; if (passo < 203) { corrida_som_passo(passo); if (passo > 201) corrida_motor(r->eu.vel); }
            if (!r->fim) {
                if (passo > 202) {
                    u16 antes = r->turbos;
                    if (quadros & 1) { if (j & BUTTON_C && horizonte < 87) horizonte++; if (j & BUTTON_A && horizonte > 55) horizonte--; }
                    cam_x = r->cam + 127;
                    regras_quadro(r, botoes_snes(j));
                    if (r->som & 1) corrida_efeito(152);
                    corrida_motor(r->eu.vel);
                    if (r->turbos != antes) carga = 0; else if (r->turbo && r->turbos && !(r->turbo & 7) && carga < 16) carga++;
                    if (r->fim) { passo = 0; corrida_motor_para(); if (r->vence == 1) corrida_musica(27); else corrida_efeito(64); }
                    if (r->vence == 1) { SYS_enableInts(); gira(TRUE); return 1; }
                }
            } else {                                              // chegada: a camera segue e a tela escurece
                cam_x += 14; if (passo > 38) brilho = passo > 38 + 119 ? 0 : 15 - ((passo - 38) >> 3);
                if (passo > 170) { corrida_musica(0); SYS_enableInts(); return r->vence; }
            }
        }
        if (pede == 1) { cam_x = pede_x; horizonte = pede_h; }
        if (!pede && bancada_sai_com(j)) { corrida_motor_para(); corrida_musica(0); SYS_enableInts(); return r->vence; }       // so na bancada: START volta ao comeco (com A, B, C ou o direcional apertado, abre outra cena)
        t_b = vcont(); sprites(cam_x, horizonte); fim_logica = vcont(); m7_resto(); if (m7_falta) m7_adianta(); SYS_enableInts(); fim_quadro = vcont();
    }
}

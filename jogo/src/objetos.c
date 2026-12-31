// Objetos da cena: carga, movimento, colisao, animacao e desenho. As regras vem da ROM original (rotinas em C0).
#include "jogo.h"
#include "retoma.h"
#include "regras.h"
#include "batalha_dados.h"
#ifdef MEDE
void marca(u8 k);
#else
#define marca(k)
#endif

Objeto obj[MAX_OBJ];
__attribute__((used, externally_visible)) Objeto *const obj_em[MAX_OBJ] = {obj + 0, obj + 1, obj + 2, obj + 3, obj + 4, obj + 5, obj + 6, obj + 7, obj + 8, obj + 9, obj + 10, obj + 11, obj + 12, obj + 13, obj + 14, obj + 15, obj + 16, obj + 17, obj + 18, obj + 19, obj + 20, obj + 21, obj + 22, obj + 23, obj + 24, obj + 25, obj + 26, obj + 27, obj + 28, obj + 29, obj + 30, obj + 31, obj + 32, obj + 33, obj + 34, obj + 35, obj + 36, obj + 37, obj + 38, obj + 39, obj + 40, obj + 41, obj + 42, obj + 43, obj + 44, obj + 45, obj + 46, obj + 47, obj + 48, obj + 49, obj + 50, obj + 51, obj + 52, obj + 53, obj + 54, obj + 55, obj + 56, obj + 57, obj + 58, obj + 59, obj + 60, obj + 61, obj + 62, obj + 63};
u8 n_obj, lider, explora, encostado;
u8 grupo[3] = {0, NADA, NADA}, seguidor[2] = {NADA, NADA}, reserva[6] = {NADA, NADA, NADA, NADA, NADA, NADA};   // reserva: 7E2983..2988  // herois no grupo (PT1 a PT3) e os objetos de quem vem atras
u8 hist_ab, hist_ac, hist_ad, lider_andou;
s16 cam_x, cam_y;
u8 circulo, circulo_x, circulo_y, circulo_r, circulo_vai, circulo_muda;
static u8 nivel;
static u16 tile_livre;
#define MASC_N 12                           // capa recortada: tiles guardados; um tile ja feito com a mesma chave serve de novo
static u16 masc_tile;                           // capa recortada (masc_capa)
typedef struct { u16 w, q; s8 dx, dy; u8 dono, vez; } Masc;      // chave: celula (com espelho), quadro do dono, deslocamento; vez: quadro em que foi usado
static Masc *masc;                          // na memoria da fita, depois do recorte do circulo (a memoria de trabalho nao tem folga)
// Memoria de video dos objetos: depois das letras ate o mapa em branco (VAZIO), e as sobras: depois dos desenhos que se mexem da cena,
// depois da janela (D800) e depois da lista de sprites (F680). Antes so havia a primeira e a 130 e a 131 passavam dela: sujavam o
// mapa em branco (lixo na caixa da 198) e os desenhos que se mexem [CERTO]
static u16 sobra_de[3];
static const u16 sobra_ate[3] = {TILE_MEXE + 128, 0xE000 / 32, 0x10000 / 32};
static u16 tile_efeito = 0xFFFF, n_efeito;  // parte 12: vaga dos efeitos das tecnicas (batalha.c), uma por cena
static u16 zona_de[4];                      // onde comeca cada pedaco da memoria de video que os objetos usam; o fim: VAZIO e sobra_ate
u8 sem_lugar;                               // quantos desenhos de gente nao couberam na memoria de video desta cena (tem de ser sempre 0)
static void antes_limpa(void);
static u8 q_ant, ordem[MAX_OBJ], visto[MAX_OBJ];            // quem estava na ordem do desenho no quadro anterior

// Quando a memoria de video acaba (floresta 119: 64 objetos), quem esta fora da tela cede o lugar e copia o desenho de novo ao voltar. So ficam presos
// os que estao na tela, a capa recortada e os efeitos da luta. Antes o excesso ia parar no mapa em branco e aparecia na caixa de fala (print 11 autor).
u8 neve_aqui(void);
#define TETO_OBJ (neve_aqui() ? VAZIO / 32 - 16 : VAZIO / 32)        // os 16 ultimos lugares sao dos flocos (neve.c)
static u16 cede_lugar(u16 n)                // o comeco de n tiles seguidos, ou 0xFFFF
{
    u8 r, k, mexeu;
    for (r = 0; r < (sobra_de[0] > sobra_ate[0] ? 1 : 4); r++)      // as sobras podem ser dos cenarios das epocas (eras.c)
    {
        u16 s = zona_de[r];
        const u16 fim = r ? sobra_ate[r - 1] : TETO_OBJ;
        do
        {
            mexeu = FALSE;
            if (masc_tile && masc_tile < s + n && masc_tile + MASC_N > s) { s = masc_tile + MASC_N; mexeu = TRUE; }
            if (tile_efeito != 0xFFFF && tile_efeito < s + n && tile_efeito + n_efeito > s) { s = tile_efeito + n_efeito; mexeu = TRUE; }
            for (k = 0; k < n_obj; k++)
            {
                const Objeto *o = OBJP(k);
                if (visto[k] && o->pedacos && o->tile < s + n && o->tile + o->pedacos > s) { s = o->tile + o->pedacos; mexeu = TRUE; }
            }
        } while (mexeu && s + n <= fim);
        if (s + n > fim) continue;
        for (k = 0; k < n_obj; k++)
        {
            Objeto *o = OBJP(k);
            if (o->pedacos && o->tile < s + n && o->tile + o->pedacos > s) { o->pedacos = 0; o->carregado = 0xFFFF; }
        }
        tile_livre = TETO_OBJ;            // daqui em diante o que sobrou das zonas tambem sai por aqui
        if (sobra_de[0] <= sobra_ate[0]) for (k = 0; k < 3; k++) sobra_de[k] = sobra_ate[k];
        return s;
    }
    if (sem_lugar < 255) sem_lugar++;       // testes/caixa_limpa.py e o vigia (testar.py) conferem que nenhuma cena chega aqui
    return 0xFFFF;
}
__attribute__((section(".gcc_except_table.tela_c"), noinline)) bool objetos_toma_sobras(void)       // os cenarios das epocas (eras.c) ficam com os tres pedacos, se ninguem usa
{
    u8 k;
    for (k = 0; k < 3; k++) if (sobra_de[k] != zona_de[k + 1] || zona_de[1] != TILE_MEXE) return FALSE;
    for (k = 0; k < 3; k++) sobra_de[k] = sobra_ate[k] + 1;
    return TRUE;
}
u16 objetos_tile_efeito(u16 n)              // 0xFFFF = nao cabe nas vagas que sobram
{
    u8 k;
    if (tile_efeito != 0xFFFF) return tile_efeito;
    n_efeito = n;
    if (tile_livre + n <= TETO_OBJ) { tile_efeito = tile_livre; tile_livre += n; return tile_efeito; }
    for (k = 0; k < 3; k++) if (sobra_de[k] + n <= sobra_ate[k]) { tile_efeito = sobra_de[k]; sobra_de[k] += n; return tile_efeito; }
    return tile_efeito = cede_lugar(n);
}
u16 objetos_tile_golpe(u16 *n)               // o maior pedaco que houver para as pecas dos golpes (golpe.c): de 128 a 40 tiles
{
    static const u8 q[4] = {128, 96, 64, 40};
    const u8 antes = sem_lugar;
    u8 i;
    if (tile_efeito != 0xFFFF) { *n = n_efeito; return tile_efeito; }
    for (i = 0; i < 4; i++) { sem_lugar = i < 3 ? antes : sem_lugar; if (objetos_tile_efeito(*n = q[i]) != 0xFFFF) return tile_efeito; if (i < 3) sem_lugar = antes; }
    return 0xFFFF;
}
static u16 aloca_tiles(u16 n)               // 0xFFFF = as zonas acabaram (cede_lugar)
{
    u8 k;
    u16 t;
    if (tile_livre + n <= TETO_OBJ) { t = tile_livre; tile_livre += n; return t; }
    for (k = 0; k < 3; k++)
        if (sobra_de[k] + n <= sobra_ate[k]) { t = sobra_de[k]; sobra_de[k] += n; return t; }
    return 0xFFFF;
}

// As cores da gente: a ficha guarda o desenho do SNES uma vez so para o jogo inteiro, e a cena diz em que cor da paleta dela cai cada uma das 16 cores (16 bytes, 'troca').
// Na hora da copia o mapa vira uma tabela que troca dois pontos de uma vez (a segunda metade ja sai espelhada); as ultimas usadas ficam guardadas.
#define TABS 8
#define COB_MAX 32                          // celulas guardadas por objeto; mais que isso, refaz a conta a cada quadro (com 20, o Crono passava na porta da 120 e o quadro atrasava)
typedef struct { s16 px, py; u16 pq; s16 c0, c1, l0, l1, lm; u8 tipo, n; u16 cel[COB_MAX]; u16 w[COB_MAX]; } Cobre;   // cel: coluna + 128 * linha da celula no mapa
_Static_assert(sizeof(Cobre) * MAX_OBJ <= 10240, "cobertura invade as vagas de cor na memoria da fita");
#define COB_LUTA 30                         // na luta, do 30 em diante todos usam a mesma vaga, sem guardar: o resto e a memoria das regras (regras.c)
_Static_assert(sizeof(Cobre) * (COB_LUTA + 1) <= 5548 - REGRAS_PILHA && 5548 + REGRAS_MEM + 32 <= 10240, "a memoria das regras nao cabe depois das coberturas");
#define cob_de(k) (&cob[em_batalha && (k) > COB_LUTA ? COB_LUTA : (k)])
// Quem tem mais de COB_MAX celulas (a mascara de 96 da 325, o monte de 42 da 28) usa uma destas duas, na sobra depois das outras: sem guardar, a conta inteira ia de novo a cada
// quadro (113 linhas de TV na 325). Na luta esse pedaco e das regras
#define COB_GRANDE 0xFE                     // em Cobre.n: as celulas estao em grande_de()
#define GRANDE_MAX 104
typedef struct { u16 dono, n, cel[GRANDE_MAX], w[GRANDE_MAX]; } Grande;
_Static_assert(sizeof(Cobre) * MAX_OBJ + sizeof(Grande) * 2 <= 10240, "as coberturas grandes nao cabem na memoria da fita");
#define grande_de(k) ((Grande *)(cob + MAX_OBJ) + ((k) & 1))
static Cobre *cob;                          // fica na memoria da fita, que nas cenas nao se usa (a memoria de trabalho nao tem folga)
void *fita_memoria(void);
_Static_assert(sizeof(Cobre) * MAX_OBJ <= 10240, "cobre nao cabe na memoria da fita (o resto e do perfil)");
static u8 trocas[TABS][512] __attribute__((aligned(4)));                // o menu usa esta memoria (objetos_empresta)
static const u8 *tab_q[TABS]; static u8 tab_tem[TABS], tab_vez;          // de que mapa e cada uma, que metades ja foram feitas, e a proxima a sair
static u8 arma_m[3][16], arma_quem[3];      // os tres do grupo: o mapa com as cores da arma, e de que objeto e (numero + 1)
#define GIROS 8                             // vagas, como no original ($0520..$057F)
#include "menu_mapa.h"
#include "tabelas_rom.h"
#define GIRO_GUARDA (MENU_FITA + 4)          // 4 de folga: a primeira variavel do menu e escrita com 2 bytes e passava 1 da memoria dele; estragava a vaga 0 e o jogo travava ao fechar o menu (26/12/2026)
_Static_assert(GIRO_GUARDA + 26 * GIROS <= 18432, "menu: a memoria da fita encheu");
typedef struct { u8 obj, modo, prim, quantas, vel, conta; u8 cor[16], mapa[16]; const u8 *ult; } Giro;    // cor: por cor do SNES; mapa: por cor da ficha (o mesmo, menos nas ja pintadas); ult: o ultimo 88 8X aplicado (o mesmo de novo nao muda nada)    // antes (so se faz quando um quadro vai usa-la)    // cor: cor da cena em cada cor do desenho
static struct { u8 obj, modo, mask, prim, quantas, k, alvo, vel, conta, passo, par, nova:1, falta:1, ficou:1; u8 base[16]; } mat;
static Giro *giro;                          // na memoria da fita, depois do 'cob' (no modo PERFIL o perfil usa o mesmo lugar)
_Static_assert(10240 + sizeof(Giro) * GIROS <= 18432, "vagas de cor nao cabem na memoria da fita");
#define REC_VAGAS 3                         // objetos recortados ao mesmo tempo (o portal tem 2 e o heroi que entra)
#define REC_POR 32                          // tiles por objeto (o redemoinho tem 31)
#define REC_TELA 12                         // tiles refeitos por tela quando so as cores giram: refazer o redemoinho inteiro de uma vez atrasava o quadro (medido)
_Static_assert(10240 + sizeof(Giro) * GIROS <= RASC_INI, "vagas de cor invadem o recorte do circulo");
_Static_assert(REC_INI + 4 * MAX_OBJ + MAX_OBJ + 256 + 4 + REC_VAGAS * REC_POR * 32 + MAX_OBJ + 2 + 8 * MASC_N <= 18432, "recorte do circulo (e a capa recortada) nao cabe na memoria da fita");
static u32 *rec_chave;                      // o que foi recortado da ultima vez, por objeto (0 = copia normal)
static u8 *rec_feito;                       // ate que tile ja foi refeito depois do ultimo giro de cores (255 = todo)
static u8 *rec_meia, rec_r;                 // meia largura do circulo em cada distancia do centro, para o raio rec_r
static u8 *rec_dono;                        // de quem e cada vaga (numero + 1)
static u32 *rec_buf;
static u8 *rec_fase;
static bool portal_de;                     // um giro do redemoinho esta sendo pintado
static bool girou, fase_feita;              // girou: alguma cor girou neste quadro (cores_quadro)
static u8 rec_adia[MAX_OBJ];                // recorte que espera um quadro (a tabela de cores ja foi feita neste)
static u16 rec_usado;                       // tiles do recorte ja usados nesta tela
__attribute__((used, externally_visible)) u16 rec_max, rec_vezes;      // medida (testes)
__attribute__((used, externally_visible)) u16 fase_ok, desenha_linhas;
__attribute__((used, externally_visible)) u8 sem_recorte, sem_grupo;    // testes: 1 = sem o recorte
// Parte 11: a ficha do Crono ja vem nas cores da paleta 3 e sem espelho (converter.py, pal 0x20). A tabela dele e a igual,
// e monta_quadro copia o pedaco em 8 palavras longas (a troca byte a byte atrasava o quadro: parte 10, atraso28.txt)
static const u8 ident16[16] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15};
#define MAT_BIT 0x80000000UL                // em Giro.ult: as cores da vaga sao de um 88 4X/5X, nao as do desenho; o resto continua dizendo qual foi o ultimo 88 8X (o 68000 so usa 24 bits do endereco)
#define E_MAT(g) ((u32)(g)->ult & MAT_BIT)
#define POE_MAT(g) ((g)->ult = (const u8 *)((u32)(g)->ult | MAT_BIT))
#define PORTAL(o) (cena->elenco[(o)->elenco].portal)
#define PINTADA(l) ((l)->pal & 0x20)

// ------------------------------------------------------------------ colisao (regra do jogo original)
static const u8 rampa_desl[22] = {ROM_RAMPA_DESL};
static const u8 rampa_soma[22] = {ROM_RAMPA_SOMA};
static const u8 rampa_sinal[22] = {ROM_RAMPA_SINAL};

static const u8 *celula(s16 x, s16 y)       // x,y em 1/16 de pixel
{
    if (cena->rola)                         // com rolagem o chao vem no bloco do cenario (rola.c)
    {
        const u16 *a; const Rola *const r = cena->rola;
        if (areas_on && (a = area_bloco(x >> 8, y >> 8))) return META(r, a) + 1;
        else
        {
            static struct { const u8 *meta; u16 l; } ja[4]; static const Cena *ja_c;     // os mesmos blocos sao perguntados varias vezes seguidas: os dois lados do pe, a cada passo
            const u8 bx = *(const u8 *)&x, by = *(const u8 *)&y; const u16 l = (y & 0xFF00) | bx; u8 k = (bx & 1) | (by & 1) << 1;
            if (ja_c != cena) { ja_c = cena; ja[0].meta = ja[1].meta = ja[2].meta = ja[3].meta = NULL; }
            if (ja[k].l != l || !ja[k].meta) { ja[k].l = l; a = (const u16 *)((const u8 *)r->blocos + (u32)bloco_em(r, bx, by)); ja[k].meta = META(r, a) + 1; }
            return ja[k].meta;
        }
    }
    const u16 t = cena->colisao[mulu(y >> 8, cena->larg) + (x >> 8)];         // qual dos chaos de pisar da cena (3 bytes cada)
    return &cena->col_tab[t + t + t];
}

// Cada bloco de 16x16 pode ter dois lados (rampas, meias paredes). 1 = lado principal.
static u8 lado_principal(u8 forma, s16 x, s16 y)
{
    u8 fx = x, fy = y;
    if (forma == 0) return 1;
    if (forma == 1) return 0;
    if (forma < 24)
    {
        u8 i = forma - 2, d = rampa_desl[i], t = fx >> (d & 7), v;
        if (d & 0x80) t = ~t;
        v = rampa_soma[i] + t - (fy >> 2);
        return !((rampa_sinal[i] ^ v) & 0x80);
    }
    switch (forma)
    {
        case 24: return fx >= 128;
        case 25: return fy >= 128;
        case 26: return !(fx < 128 && fy >= 128);
        case 27: return !(fx >= 128 && fy >= 128);
        case 28: return !(fx >= 128 && fy < 128);
        case 29: return !(fx < 128 && fy < 128);
        default: return 1;
    }
}

// Um ponto de prova no chao (C0:9AA1 e 9AEC): 0 livre, 1 parede, 2 bau. O que o bloco diz fica em p_ para o passo que valer.
static s16 an_x, an_y;                      // o passo pedido ($1D2E e $1D30); a prova numa escada (forma 30) encurta o de cima para baixo
static s16 lx, ly;                          // onde o lider esta
static u8 p_meio, p_a, p_b, p_escada;       // a metade que vale do terceiro byte; o segundo e o terceiro; bloco de escada
static u8 prova_chao(s16 x, s16 y, bool ve_bau)
{
    const u8 *c;
    u8 bx = ((u16)x >> 8) & (cena->larg > 32 ? 63 : cena->larg - 1), by = ((u16)y >> 8) & (cena->alt > 32 ? 63 : cena->alt - 1), forma;
    if (ve_bau && bau_da_frente(bx, by)) return 2;
    p_a = p_b = p_meio = p_escada = 0;
    if (bx < cena->larg && by < cena->alt)
    {
        c = celula(bx << 8 | (u8)x, by << 8 | (u8)y);
        p_a = c[1]; p_b = p_meio = c[2]; forma = c[0] >> 2;
        if (forma == 30) { p_escada = 4; if (an_y) an_y = an_y < 0 ? -16 : 16; }
        else if (!lado_principal(forma, x, y)) p_meio >>= 3;
    }
    if (p_meio & 4) return nivel == 3;      // divisa entre andares
    { const u8 n = p_meio & 3; return n == 0 || (n != 3 && nivel != 3 && n != nivel); }
}
#define prova(x, y) prova_chao(x, y, TRUE)

void *objetos_memoria_golpe(void) { return rec_buf; }       // as vagas do recorte do circulo: nenhuma luta tem circulo
_Static_assert(REC_VAGAS * REC_POR * 32 >= GOLPE_MEM, "memoria do golpe");
void luta_mapa(void)                        // por onde se anda na luta (7E:7BFD): uma casa de 16 x 16 da tela por byte; as beiradas sao fechadas e o mapa diz o resto
{                                           // no bit 7 do segundo e do terceiro byte do bloco (CC:F0A0 em diante) [CERTO: conferido com a memoria do SNES nas cenas 130 e 131]
    MEMORIA; u8 l, k; const s16 x0 = cam_x & ~15, y0 = cam_y & ~15;
    for (l = 0; l < 16; l++) for (k = 0; k < 16; k++)
    {
        const s16 x = x0 + (k << 4), y = y0 + (l << 4); u8 v = 0xC0;
        if (l > 1 && l < 13 && k > 1 && k < 14)
        {
            v = 0;
            if (x >= 0 && y >= 0 && (x >> 4) < cena->larg && (y >> 4) < cena->alt) { const u8 *c = celula(x << 4, y << 4); v = (c[1] & 0x80) | (c[2] & 0x80) >> 1; }
        }
        SX(0x7BFD, (l << 4) + k) = v;
    }
}
bool bloco_fechado(u8 bx, u8 by) { return bx >= cena->larg || by >= cena->alt || (celula(bx << 8, by << 8)[2] & 0x80); }     // chao que ninguem pisa (bit 7 do 2o atributo do bloco)
bool golpe_parede(s16 x, s16 y) { MEMORIA; return (SX(0x7BFD, (u8)((y & 0xF0) | ((x >> 4) & 15))) & 0xC0) != 0; }     // ponto da tela
static void antes_luta(bool entra);
void objetos_luta(bool entra)               // a luta divide a memoria das coberturas com as regras
{
    u8 i;
    antes_luta(entra);
    grande_de(0)->dono = grande_de(1)->dono = NADA;
    if (entra) cob[COB_LUTA].n = 0xFF; else for (i = COB_LUTA; i < MAX_OBJ; i++) cob[i].n = 0xFF;
}
static void frente_jogador(Objeto *o)        // no comando do jogador vale sempre o bloco onde ele pisa, mesmo se o roteiro fixou outra coisa
{
    const u8 *c = celula(o->x, o->y);
    u8 p = c[2];
    if (!lado_principal(c[0] >> 2, o->x, o->y)) p >>= 3;
    if (p & 4) return;                      // divisa entre andares: fica como estava
    o->cima = (c[1] >> 6) & 1;
    o->baixo = (c[2] >> 6) & 1;
}

void frente_parado(Objeto *o)               // ao ser posto na cena, o original troca as duas metades
{
    const u8 *c;
    if (o->prio_fixa || o->x < 0 || o->y < 0 || (o->x >> 8) >= cena->larg || (o->y >> 8) >= cena->alt) return;
    c = celula(o->x, o->y);
    o->cima = (c[2] >> 6) & 1;
    o->baixo = (c[1] >> 6) & 1;
}

static void acerta_frente(Objeto *o, s16 x, s16 y)      // quem fica na frente: o personagem ou o cenario
{
    const u8 *c;
    if (o->prio_fixa || x < 0 || y < 0 || (x >> 8) >= cena->larg || (y >> 8) >= cena->alt) return;
    c = celula(x, y);
    o->cima = (c[1] >> 6) & 1;
    o->baixo = (c[2] >> 6) & 1;
}

void frente_aqui(Objeto *o) { if (o->prio_fixa || o->x < 0 || o->y < 0 || (o->x >> 8) >= cena->larg || (o->y >> 8) >= cena->alt) return; frente_jogador(o); }     // batalha: quem anda pelo vai() acerta a frente pelo bloco onde esta, como quem anda no mapa

// ------------------------------------------------------------------ o passo do lider: C0:881E, 8A6D a 9174, 9175, 9923 e 9B9A, linha por linha [CERTO: testes/juiz_anda.py]
#define LARGO 0x70                          // a caixa: 7 pontos para cada lado do pe e 7 para cima
static s8 emp_x, emp_y;                     // o empurrao do chao, que entra no passo do quadro seguinte ($1D2A e $1D2B)
void chao_empurra(u16 m, u8 v) { if (m == 0x1D2A) emp_x = v; else emp_y = v; }        // o roteiro escreve em 7E:1D2A e 1D2B
static s8 mao_x, mao_y;                     // o que o jogador pediu ($1D2C e $1D2D)
static s8 vai_x, vai_y;                     // o passo que valeu ($1D32 e $1D33)
static u8 chao_tipo;                        // 4 = escada, 8 = chao que empurra ($1D34)
static u16 parado_ha;                       // quadros sem andar ($0158)
u8 pisou, pisou_x, pisou_y;                 // o bloco onde o passo deste quadro cai: e ele que abre a saida

static bool toca(s16 px, s16 py)            // os objetos antes das paredes: a porta da 120 abre ao ser tocada, com a parede na frente [CERTO]
{                                           // do numero maior para o menor, so o primeiro tocado conta, e ele barra ou nao (C0:9923; as subtracoes sem SEC deixam a conta 1 menor) [CERTO]
    extern u16 toca_comum(const Objeto *o, u32 i, u32 px, u32 py, u32 seg);      // gente.s. Roda duas ou tres vezes por passo do Crono, em qualquer cena
    if (n_obj < 2) { encostado = NADA; return FALSE; }
    const u16 i = toca_comum(OBJP(n_obj - 1), n_obj - 1, (u16)(px + 1), (u16)py, seguidor[1]);
    if (!i) { encostado = NADA; return FALSE; }
    encostado = i;
    return OBJP(i)->solido & 1;
}

static void vale_o_passo(void)              // C0:9B9A
{
    const s16 x = lx + an_x, y = ly + an_y;
    Objeto *o = OBJP(lider);
    if (prova_chao(x, y, FALSE)) { an_x = an_y = 0; return; }
    pisou = TRUE; pisou_x = (u16)x >> 8; pisou_y = (u16)y >> 8;
    if (!(p_meio & 4)) { nivel = p_meio & 3; o->cima = (p_a >> 6) & 1; o->baixo = (p_b >> 6) & 1; }      // na divisa entre andares fica como estava
    porta_abre(pisou_x, pisou_y + (an_y < 0 ? -1 : 1));
    chao_tipo = p_escada; emp_x = emp_y = 0;
    if (p_a & 0x0C)
    {
        const s8 v = 4 << ((p_a & 0x0C) >> 2);
        chao_tipo |= 8;
        switch (p_a & 3) { case 0: emp_y = -v; break; case 1: emp_y = v; break; case 2: emp_x = -v; break; default: emp_x = v; }
    }
}

static void passo_de_lado(void)             // 8B5D a 8D0E
{
    s16 px = lx + an_x + (an_x > 0 ? LARGO : -LARGO);
    u8 r;
    if (toca(px, ly - 0x40)) { an_x = 0; return; }
    if ((r = prova(px, ly)))                // preso pelo pe: sobe um pouco, se a cabeca estiver livre
    {
        if (r == 2 || prova(px, ly - LARGO)) { an_x = 0; return; }
        an_y = -16;
        if (!prova(px, ly - 16)) { if (prova(px, ly - LARGO + an_y)) an_x = an_y = 0; else vale_o_passo(); return; }
        px -= an_x; an_x = 0;
        if (prova(px, ly - LARGO + an_y)) an_y = 0; else vale_o_passo();
        return;
    }
    if (!prova(px, ly - LARGO)) { vale_o_passo(); return; }
    an_y = 16;                              // preso pela cabeca: desce um pouco
    if (prova(px, ly + 16)) { an_x = an_y = 0; return; }
    if (!prova(px, ly - LARGO + an_y)) { vale_o_passo(); return; }
    px -= an_x; an_x = 0;
    if (prova(px, ly + an_y)) an_y = 0; else vale_o_passo();
}

static void passo_em_pe(void)               // para cima ou para baixo: 8D0F a 8F0B
{
    s16 py = ly + an_y - (an_y < 0 ? LARGO : 0);
    u8 r;
    if (toca(lx, py)) { an_y = 0; return; }
    if ((r = prova(lx - LARGO, py)))
    {
        if (r == 2 || prova(lx + LARGO, py)) { an_y = 0; return; }
        an_x = 16;
        if (!prova(lx + 16 - LARGO, py)) { if (prova(lx + LARGO + 16, py)) an_x = an_y = 0; else vale_o_passo(); return; }
        py -= an_y; an_y = 0;
        if (prova(lx + LARGO + 16, py)) an_x = 0; else vale_o_passo();
        return;
    }
    if (!(r = prova(lx + LARGO, py))) { vale_o_passo(); return; }
    if (r == 2) { an_y = 0; return; }
    an_x = -16;
    if (!prova(lx - 16 + LARGO + 1, py)) { if (prova(lx - LARGO - 16, py)) an_x = an_y = 0; else vale_o_passo(); return; }      // o + 1 e o resto da soma sem CLC do original
    py -= an_y; an_y = 0;
    if (prova(lx - LARGO - 16, py)) an_x = 0; else vale_o_passo();
}

static void passo_torto(void)               // na diagonal: 8F0C a 9174
{
    const bool dir = an_x > 0, desce = an_y > 0;
    const s16 pb = lx + an_x + (dir ? LARGO : -LARGO), po = lx + an_x - (dir ? LARGO : -LARGO) + (dir && desce), py = ly + an_y - (desce ? 0 : LARGO);
    const s16 pb3 = pb + !dir;              // os + 1 sao os restos das somas sem CLC do original
    u8 canto;
    if (toca(pb, py)) { an_x = an_y = 0; return; }
    canto = prova(pb, py);
    if (prova(po, py))
    {
        if (prova(pb, ly + an_y - (desce ? LARGO : 0))) an_x = an_y = 0; else { an_y = 0; passo_de_lado(); }
        return;
    }
    if (prova(pb3, ly + an_y - (desce ? LARGO : 0))) { an_x = 0; passo_em_pe(); return; }
    if (canto) an_x = an_y = 0; else vale_o_passo();
}

void passo_lider(void)                      // uma vez por quadro, antes dos roteiros
{
    encostado = NADA; pisou = FALSE; lider_andou = FALSE;
    parado_ha = (parado_ha + 1) & 0x83FF;
    vai_x = vai_y = mao_x = mao_y = 0;
    if (lider == NADA) return;
    an_x = emp_x; an_y = emp_y;
    if (explora && !(fala_estado && !fala_solta) && !trava_jogador && !acende)
    {
        const u16 h = botoes & (BUTTON_LEFT | BUTTON_RIGHT), v = botoes & (BUTTON_UP | BUTTON_DOWN);
        const s8 n = acao_ctl & AC_CORRE ? 32 : 16;
        ja_jogou = TRUE;
        if (h != (BUTTON_LEFT | BUTTON_RIGHT) && v != (BUTTON_UP | BUTTON_DOWN))
        {
            if (h) mao_x = h & BUTTON_LEFT ? -n : n;
            if (v) mao_y = v & BUTTON_UP ? -n : n;
            an_x += mao_x; an_y += mao_y;
        }
    }
    if (!an_x && !an_y) return;
    lx = OBJP(lider)->x; ly = OBJP(lider)->y;
    if (!an_y) passo_de_lado(); else if (!an_x) passo_em_pe(); else passo_torto();
    {   // C0:9175: o lider nao passa dos limites da camera da cena
        const u8 bx = (u16)lx >> 8, by = (u16)ly >> 8;
        if (an_x < 0 ? bx > cena->lim[0] : an_x > 0 && bx < cena->lim[2]) vai_x = an_x;
        if (an_y < 0 ? by > cena->lim[1] + 1 : an_y > 0 && by < cena->lim[3] + 1) vai_y = an_y;
    }
    lider_andou = vai_x || vai_y;
}

void pisa_entrada(Objeto *o)                // C0:9D6C: o lider acaba de nascer na entrada da cena
{
    nivel = 1; emp_x = emp_y = an_x = an_y = 0;
    prova_chao((o->x & 0xFF00) | 0x80, o->y | 0xFF, FALSE);
    nivel = (p_meio & 3) ?: 1; chao_tipo = p_escada;
    o->cima = (p_a >> 6) & 1; o->baixo = (p_b >> 6) & 1;
}

static void anima_jogador(Objeto *o, u8 n)  // com o jogador no comando, vale mesmo se o roteiro deixou outra pose
{
    if (o->modo >= A_VEZES) o->modo = A_LIVRE;
    else if (o->anim == n) return;
    o->anim = n; o->passo = o->tempo = 0;
}

static void sem_passo(Objeto *o)            // C0:A1E9: parado; de vez em quando, uma pose de quem espera
{
    if (!explora || (fala_estado && !fala_solta)) { const u8 n = fala_escolhe() && o->tipo == T_LIDER ? 0x19 : 0; if (o->anim != n) { o->anim = n; o->passo = o->tempo = 0; } return; }
    if (parado_ha >= 0x2FF)
    {
        if (parado_ha != 0x2FF && (parado_ha & 0x7F) != 0x7F) return;
        parado_ha |= 0x8000;
        if (sorteio[++sorteado] < 8) { anima_jogador(o, 0x21); return; }
    }
    anima_jogador(o, 0);
}

static void pose_de_andar(Objeto *o, s8 px, s8 py)      // C0:9F2C e a tabela 9FF1: o que foi pedido em cada eixo da o lado e a pose
{
    const u8 c = (((u8)(px >= 0 ? px : ~px + 0x21) >> 3) | (u8)(py >= 0 ? py : ~py + 0x21)) & 0x7E, h = c >> 1 & 7, v = c >> 4;
    u8 dh = h == 1 || h == 2 ? DIR : ESQ, dv = v < 3 ? BAIXO : CIMA;
    if (h > 4 || v > 4 || !(h | v)) { sem_passo(o); return; }
    if (h && v) { if (o->dir != dh && o->dir != dv) o->dir = dh; }
    else o->dir = h ? dh : dv;
    parado_ha = 0;
    if (h != 2 && h != 4 && v != 2 && v != 4) anima_jogador(o, 1);
    else anima_jogador(o, o->tipo == T_LIDER && !lider_andou && !chao_tipo ? 0x17 : 6);     // correndo contra a parede, o lider para com o corpo inclinado
}

static void pose_na_escada(Objeto *o, bool sobe)
{
    if (sobe) anima_jogador(o, 0x1B); else o->passo = o->tempo = 0;
}

static struct { s8 x, y, mx, my; u8 cima, baixo, chao; } hist[128];     // os passos do lider (7F:0C00): os outros repetem os mesmos
void hist_zera(void) { hist_ab = hist_ac = hist_ad = 0; hist[0].x = hist[0].y = hist[0].mx = hist[0].my = 0; hist[0].chao = 0; }

void hist_aqui(void) { hist_ac = hist_ad = hist_ab; hist[hist_ab].x = hist[hist_ab].y = hist[hist_ab].mx = hist[hist_ab].my = 0; hist[hist_ab].chao = 0; }      // os de tras recomecam de onde o lider esta (C0:345A)

void jogador_anda(Objeto *o)                // C0:9E29
{
    if (chao_tipo & 4) pose_na_escada(o, mao_y); else pose_de_andar(o, mao_x, mao_y);
    o->vx = vai_x; o->vy = vai_y; o->falta = 1;        // anda depois de todos os roteiros do quadro (C0:A810)
    if (!lider_andou) return;
    passo_x += vai_x; passo_y += vai_y;
    hist_ab = (hist_ab + 1) & 127;
    hist[hist_ab].x = vai_x; hist[hist_ab].y = vai_y; hist[hist_ab].mx = mao_x; hist[hist_ab].my = mao_y;
    hist[hist_ab].cima = o->cima; hist[hist_ab].baixo = o->baixo; hist[hist_ab].chao = chao_tipo;
}

// Quem vem atras vai ate onde o da frente estava 24 passos antes; com o lider parado, encosta ate 16 (C0:A275 e A2D8) [CERTO].
void segue(Objeto *o, u8 k)
{
    u8 *const meu = k ? &hist_ad : &hist_ac;
    const u8 ref = k ? hist_ac : hist_ab;
    u8 i;
    s16 dx, dy;
    o->vx = o->vy = 0; o->falta = 1;
    if (((ref - *meu) & 127) < (lider_andou ? 24 : 16))     // perto demais: espera (C0:9F54)
    {
        i = *meu;
        if (!hist[i].chao) { sem_passo(o); return; }
        if (hist[i].chao & 4) { if (!hist[i].my || !hist[i].y || hist[i].y == hist[i].my) o->passo = o->tempo = 0; return; }
        dx = hist[i].x; if (dx & 8) dx += dx < 0 ? -8 : 8;  // no chao que empurra, a pose e a do passo sem o empurrao
        dy = hist[i].y; if (dy & 8) dy += dy < 0 ? -8 : 8;
        pose_de_andar(o, hist[i].mx - dx, hist[i].my - dy);
        return;
    }
    *meu = i = (*meu + 1) & 127;
    o->vx = hist[i].x; o->vy = hist[i].y; o->cima = hist[i].cima; o->baixo = hist[i].baixo;
    if (hist[i].chao & 4) pose_na_escada(o, hist[i].my); else pose_de_andar(o, hist[i].mx, hist[i].my);
}

__attribute__((optimize("Os"), section(".gcc_except_table.tela_c"), noinline)) void reserva_poe(u8 q)                      // na frente da reserva; os outros andam so ate a primeira vaga vazia (C2:8CBE) [CERTO]
{
    u8 k, a;
    for (k = 0; k < 6; k++) { a = reserva[k]; reserva[k] = q; if (a == NADA) return; q = a; }
}
__attribute__((section(".gcc_except_table.tela_c"), noinline)) void sai_do_grupo(u8 n)                     // D4: o heroi da vaga n fica na cena como pessoa comum, os de tras sobem (C0:394E) [CERTO]
{
    const u8 ob = n ? seguidor[n - 1] : lider;
    u8 k;
    if (ob != NADA) OBJP(ob)->tipo = T_FIXO;
    reserva_poe(grupo[n]);
    for (k = n; k < 2; k++) grupo[k] = grupo[k + 1];
    grupo[2] = NADA;
    if (!n) { lider = seguidor[0]; seguidor[0] = seguidor[1]; hist_ab = hist_ac; hist_ac = hist_ad; }
    else if (n == 1) { seguidor[0] = seguidor[1]; hist_ac = hist_ad; }
    seguidor[1] = NADA;
    if (lider != NADA) OBJP(lider)->tipo = T_LIDER;
    if (seguidor[0] != NADA) OBJP(seguidor[0])->tipo = T_GRUPO1;
}

// ------------------------------------------------------------------ movimento pedido pelos roteiros
static inline s8 parte(u8 curso, u8 vel)    // velocidade num eixo
{
    const s8 v = seno[curso];
    if (curso & 0x80) return -(s8)(mulu(vel, (u8)-v) >> 8);
    return (s8)(mulu(vel, (u8)v) >> 8);
}

void rumo(Objeto *o, u8 curso)
{
    const u8 vel = o->vel; s8 vx = parte(curso + 64, vel), vy = parte(curso, vel);
    s16 x = o->x + vx, y = o->y + vy; const u8 *c = NULL;
    // o bloco para onde vai e lido uma vez so: serve para a parede e para quem fica na frente
    #define BLOCO_DE(p) (*(const u8 *)&(p))
    #define OLHA() (c = x >= 0 && y >= 0 && BLOCO_DE(x) < cena->larg && BLOCO_DE(y) < cena->alt ? celula(x, y) : NULL)
    OLHA();
    if (o->colide & 1 && c && (c[2] & 0x80))    // este respeita parede: escolhe outro lado ao acaso
    {
        const u8 antes = vx < 0;
        curso = sorteio[++sorteado];        // a mesma tabela e o mesmo contador do 7F
        vx = parte(curso + 64, vel); vy = parte(curso, vel);
        x = o->x + vx - (!vx && antes ? 256 : 0); y = o->y + vy;       // sem passo de lado, o original esquece o sinal da tentativa anterior e olha o bloco a esquerda
        if (celula(x, y)[2] & 0x80) vx = vy = 0;
        x = o->x + vx; y = o->y + vy; OLHA();
    }
    o->vx = vx; o->vy = vy;
    if (c && !o->prio_fixa) { o->cima = c[1] & 0x40 ? 1 : 0; o->baixo = c[2] & 0x40 ? 1 : 0; }     // quem fica na frente: o personagem ou o cenario
    #undef OLHA
}

u8 curso_bloco(const Objeto *o, u8 tx, u8 ty)        // angulo de 0 a 255 ate outro bloco de 16x16
{
    const u8 cx = BLOCO_DE(o->x), cy = BLOCO_DE(o->y); u8 a, b, base;
    u16 i;
    if (ty >= cy)
    {
        if (tx >= cx) { a = tx - cx; b = ty - cy; base = 0; }
        else { a = ty - cy; b = cx - tx; base = 64; }
    }
    else if (tx < cx) { a = cx - tx; b = cy - ty; base = 128; }
    else { a = cy - ty; b = tx - cx; base = 192; }
    if ((a | b) & 0x40) i = (u16)(b & 0x7C) << 3 | (a & 0x7F) >> 2;
    else if ((a | b) & 0x20) i = (u16)(b & 0x3E) << 4 | (a & 0x3F) >> 1;
    else i = (u16)(b & 0x1F) << 5 | (a & 0x1F);
    return base + angulos[i];
}

u8 desvia(Objeto *o)                        // alguem no caminho: da a volta. Conta do original (Evt_FindSolidObjInFront), com os restos de carry dela
{
    u16 i;
    if (!o->na_tela || !(o->colide & 2)) return FALSE;
    const Objeto *p = OBJP(n_obj - 1);
    for (i = n_obj - 1; i; i--, p--)
    {
        s16 frente, lado;
        if (!p->na_tela || p == o || p->tipo >= T_FORA || !(p->solido & 1)) continue;
        if (o->dir < ESQ) { frente = p->y - o->y; lado = p->x - o->x; } else { frente = p->x - o->x; lado = p->y - o->y; }
        if (p < o) frente--;
        if (o->dir == CIMA || o->dir == ESQ) { if (frente >= 0) continue; frente = ~frente; } else if (frente < 0) continue;
        if (frente >= 256) continue;
        lado--;
        if (lado < 0) lado = ~lado;
        if (lado < 256) return TRUE;
    }
    return FALSE;
}

// Prioridade 0 e 1 do SNES ficam atras das camadas 1 e 2, que nestas cenas cobrem a tela toda: so aparecem dentro da janela do FF 90 [SUPOSICAO: a janela vista como um circulo de raio r em volta de (x, y), na tela]
#define ESCONDIDO(o) ((o)->atras && (!circulo || abs(((o)->x >> 4) - cam_x - circulo_x) > circulo_r || abs(((o)->y >> 4) - 16 - cam_y - circulo_y) > circulo_r + 16))
#define PERTO(o) ((u16)((o)->x - (cam_x << 4) + 1024) < 6144 && (u16)((o)->y - (cam_y << 4) + 512) < 5376)

__attribute__((noinline, used, externally_visible)) void integra(Objeto *o)              // um quadro de movimento (gente.s chama)
{
    s16 p;
    if (o->pulo)                            // 7A: em linha reta de lado, em arco de cima para baixo (C0:AAC7) [CERTO]
    {
        o->pulo--;
        o->x += o->vx;
        o->pulo_vy += o->pulo_g;
        o->y += o->pulo_vy;
        return;
    }
    if (!o->falta) return;
    o->falta--;
    if (o->solta || o->tipo < T_FIXO)     // os do grupo nao param na divisa do bloco
    {
        if (!(o->solta & 0x80)) o->solta = 0;
        o->x += o->vx; o->y += o->vy;
        return;
    }
    p = o->x + o->vx;                       // chegou na divisa do bloco: para e espera o roteiro decidir
    if ((p ^ o->x) & 0xFF00) o->falta = 0; else o->x = p;
    p = o->y + o->vy;
    if ((p ^ o->y) & 0xFF00) o->falta = 0; else o->y = p;
}

// ------------------------------------------------------------------ animacao
void anima(Objeto *o, u8 n, u8 modo)
{
    if (modo == A_LIVRE && (o->modo || o->anim == n)) return;
    if (modo == A_VEZES || modo == A_POSE)
    {
        if (modo == A_VEZES) o->extra = n; else o->pose = n;
        if (!o->modo) o->anim = NADA;
    }
    else { o->anim = n; o->vezes = 0; }
    o->modo = modo; o->passo = o->tempo = 0;
}

void anima_parado(Objeto *o) { anima(o, 0, A_LIVRE); }

void anima_andar(Objeto *o)                 // parado, andando ou correndo, pela velocidade
{
    u8 v;
    if (o->modo == A_POSE && o->anim != NADA) { o->modo = A_FIXA; return; }
    if (o->modo == A_POSE) o->modo = A_LIVRE;
    if (o->modo) return;
    v = abs(o->vx) + abs(o->vy);
    anima(o, !v ? 0 : v >= 32 && o->tipo < T_GENTE ? 6 : 1, A_LIVRE);
}

// O que decide o quadro: anim (ou extra, ou a pose), passo, dir e modo. Tres deles sao vizinhos na memoria (anim, passo, tempo, modo): uma palavra longa so
#define CHAVE_ANIMA(o) (*(const u32 *)&(o)->anim)
_Static_assert(__builtin_offsetof(Objeto, modo) == __builtin_offsetof(Objeto, anim) + 3 && __builtin_offsetof(Objeto, tempo) == __builtin_offsetof(Objeto, anim) + 2 && !(__builtin_offsetof(Objeto, anim) & 1), "a chave da animacao le anim, passo, tempo e modo juntos");
__attribute__((noinline, used, externally_visible)) void passa_animacao(Objeto *o, const u32 acabou)
{
    const Ficha *f = o->ficha;
    u16 a, n, i;
    u8 d;
    if (acabou)
    {
        a = (o->modo >= A_VEZES ? o->extra : o->anim) * 4;
        o->passo++;
        n = a + o->passo;
        d = n < f->passos ? f->dur[n] : 0;
        if (d) o->tempo = d;
        else
        {
            o->tempo = a < f->passos ? f->dur[a] : 60;
            if (o->modo != A_VEZES) o->passo = 0;
            else if (o->vezes <= 1) o->passo--;             // acabou: segura o ultimo quadro
            else if (o->vezes == 2) { o->vezes = 1; o->passo--; }
            else { o->vezes -= 2; o->passo = 0; }
        }
    }
    if (o->modo < A_VEZES) { o->chave_q = (CHAVE_ANIMA(o) & 0xFFFF00FF); ((u8 *)&o->chave_q)[2] = o->dir; } else o->chave_q = 0xFFFFFFFF;    // vezes e pose sao raras: refazem sempre
    if (o->modo == A_POSE) { o->quadro = o->pose; return; }
    a = (o->modo == A_VEZES ? o->extra : o->anim) * 4;
    if (a >= f->passos) return;
    i = mulu(o->dir, f->passos);
    n = o->passo == NADA ? a : a + o->passo;
    d = n < f->passos ? f->seq[i + n] : NADA;
    if (d == NADA) { o->passo = NADA; d = f->seq[i + a]; }
    if (d != NADA) o->quadro = d;
}

static inline __attribute__((always_inline)) void avanca_animacao(Objeto *o)
{
    if (o->tempo && --o->tempo) { if (!((CHAVE_ANIMA(o) ^ o->chave_q) & 0xFFFF00FF) && o->dir == ((const u8 *)&o->chave_q)[2]) return; passa_animacao(o, FALSE); }
    else passa_animacao(o, TRUE);
}
static u8 perto_lista[MAX_OBJ], n_perto; static s16 perto_cx, perto_cy;       // os que tem desenho e estao perto da tela: desenha_objetos nao precisa olhar todos de novo
bool perto_vale;                            // so vale no quadro logo depois de move_objetos (main.c)
static u32 alto_tela[2];                     // bit por personagem: a ultima altura na tela antes de sair da janela tinha o bit 7 (Obj_ScreenY do SNES para no ultimo valor, C0:AB45)
void guarda_alturas(void)                    // na troca de cena: Obj_ScreenY de quem esta na janela fica para a cena seguinte, como no SNES
{
    u16 i;
    for (i = 0; i < MAX_OBJ; i++)
    {
        const Objeto *const o = OBJP(i); const u32 b = 1UL << (i & 31);
        if (o->tipo >= T_SEM_IMAGEM || !o->na_tela) continue;
        if (((u16)o->y >> 4) - cam_y & 0x80) alto_tela[i >> 5] |= b; else alto_tela[i >> 5] &= ~b;
    }
}
bool fala_de_cima(const Objeto *o)           // de que lado a caixa de quem fala abre: TRUE = em cima
{
    if (o->tipo < T_SEM_IMAGEM && (o->na_tela || em_batalha)) return (u8)(((u16)o->y >> 4) - cam_y) >> 7;
    return alto_tela[o->num >> 5] >> (o->num & 31) & 1;
}
static bool irmao_na_tela(const Objeto *o)  // outro com a mesma paleta ja na janela: a vaga de cor e dividida, sem recarregar (as cinco luzes da 79)
{
    const Objeto *p = obj; u16 i;
    if (cena->elenco[o->elenco].pal & 0x1C) for (i = n_obj; i--; p++) if (p != o && p->na_tela && p->ficha && !((cena->elenco[p->elenco].pal ^ cena->elenco[o->elenco].pal) & 0x1C)) return TRUE;
    return FALSE;
}
__attribute__((noinline, used, externally_visible)) void sai_da_janela(Objeto *o)
{ o->passo = o->tempo = 0; if (o->tipo < T_SEM_IMAGEM) { const u32 b = 1UL << (o->num & 31); if (((u16)o->y >> 4) - cam_y & 0x80) alto_tela[o->num >> 5] |= b; else alto_tela[o->num >> 5] &= ~b; } fala_sai(o->num); }        // saiu da janela: a animacao recomeca quando voltar, e a que o roteiro espera fica por uma volta (C0:A8CD) [CERTO]
__attribute__((noinline, used, externally_visible)) void entra_na_janela(Objeto *o)      // quem entra na janela ganha uma vaga de cor nova, com as cores do desenho (C0:7170, chamada por Obj_UpdateInView): o Crono da 429 clareia fora da tela e entra colorido
{ if (mat.obj == o->num + 1 && !o->atras) { if (mat.ficou) mat.ficou = FALSE; else if (!irmao_na_tela(o)) cor_volta(o); } }
void move_objetos(void)
{
    Objeto *o = obj;
    u16 i;
    // a camera so anda no rola_quadro(): os limites sao os mesmos para todos, uma conta por quadro
    const u16 cl = (u16)cam_x >> 3 & 255, ct = (u16)cam_y >> 3 & 255;       // 8 bits, como no SNES: se o E6 leva a camera acima do mapa, ninguem fica na janela (87)
    const u16 xa = cl > 4 ? cl - 4 : 0, xb = cl + 36 > 255 ? 255 : cl + 36, ya = ct > 2 ? ct - 2 : 0, yb = ct + 33 > 255 ? 255 : ct + 33;
    const u16 x0 = ((xa + 1) >> 1) << 8, xl = (((xb + 1) >> 1) << 8) - x0, y0 = ((ya + 1) >> 1) << 8, yl = (((yb + 1) >> 1) << 8) - y0;
    const u16 perto_x = (cam_x - 64) << 4, perto_y = (cam_y - 32) << 4;     // PERTO() em posicoes: sem deslocar cada um
    if (circulo_muda && !--circulo_muda) circulo = circulo_vai;      // FF 90 / 91: a janela abre ou fecha depois de crescer (roteiro.c)
    n_perto = 0; perto_cx = cam_x; perto_cy = cam_y;
    if (!em_batalha)                        // so os roteiros leem na_tela, e na luta eles esperam
    {
        // $0F00 (C0:A8CD): a celula de 16 (vezes 2) dentro da tela em celulas de 8, com 4 de folga dos lados, 2 em cima e 5 embaixo [CERTO: Hench 13 a 18 da 132]
        // Quem nao tem desenho tambem conta: o SNES poe $1A81 = 1 em todo objeto (C0:42A6), e os gatilhos da 119 e da 120 sao tocados.
        // Uma passada so para tudo: eram duas, e a Feira (29 a 60 pessoas, quase todas fora da tela) gastava aqui 30 das 262 linhas do quadro [CERTO: medido, 29/12/2026]
        // Em maquina desde 29/12/2026 (gente.s). Quem esta longe da janela so anda (fora dela a animacao para, ate a que o roteiro espera acabar: C0:A810); quem esta nela anda, muda de
        // desenho e entra na lista de quem esta perto da tela. Quem entra ou sai da janela passa por entra_na_janela() ou sai_da_janela(). So um pulo pode sair de perto num passo.
        extern u8 *move_comum(Objeto *o, u32 quantos, const u16 *janela, u8 *lista);
        const u16 janela[6] = {x0, xl, y0, yl, perto_x, perto_y};
        u8 *lista = perto_lista; u16 k = n_obj; Objeto *q = obj;
        if (pendente) { for (; k > 16; k -= 16, q += 16) { copia_se_der(8); lista = move_comum(q, 16, janela, lista); } copia_se_der(8); }      // de 16 em 16: a copia do quadro passado pode entrar no meio
        lista = move_comum(q, k, janela, lista); asm volatile("" : : : "memory");
        n_perto = lista - perto_lista;
        return;
    }
    extern bool luta_para(void); const bool para = luta_para();      // no SNES o golpe tem o laco dele (C1:40B0): so o roteiro do golpe troca o desenho de alguem, e quem nao participa fica parado [CERTO: cena 132, 3 golpes, 29/12/2026]
    for (i = n_obj; i--; o++)
    {
        if (o->tipo >= T_SEM_IMAGEM) continue;
        if (o->falta || o->pulo) integra(o);
        if ((u16)(o->x - perto_x) >= 384 << 4 || (u16)(o->y - perto_y) >= 336 << 4 || !o->ficha) continue;
        if (o->visivel) perto_lista[n_perto++] = o->num;
        if (!para) avanca_animacao(o); else if (((CHAVE_ANIMA(o) ^ o->chave_q) & 0xFFFF00FF) || o->dir != ((const u8 *)&o->chave_q)[2]) passa_animacao(o, FALSE);
    }
}

// ------------------------------------------------------------------ carga
#define MONTA_MAX 3                         // quadros novos por tela; o resto espera a proxima, como no original
#define MONTA_TAM 24
#define FILA_MAX 2400                       // palavras de copia por quadro contando o que o texto e o cenario ja puseram na fila: acima disso a copia entra na imagem e
                                            // a caixa de fala sai torta por um quadro (o intervalo leva 34 linhas de 80; sobra para a lista de sprites e a rolagem)
#define PRONTAS_MAX 640                     // palavras por tela dos quadros que ja vem prontos (a copia para o video para o processador)
// Linhas de TV desde o comeco do quadro (de 262), medidas em 313 lugares: 698 atrasos na ROM de antes, com a gente pintada cena por cena; 709 assim
#define PINTA_ATE 160                       // troca de cor que passaria daqui fica para o proximo quadro, ate ESPERA_Q vezes
#define ESPERA_Q 4                          // na cena cheia (leve_modo) ninguem espera: o desenho ja tem mais de um quadro da TV, e a linha onde o feixe esta nao diz nada
#define ANTES_FOLGA 170                     // pinta adiantado so se o quadro acabou antes disto
#define ANTES_ATE 215                       // e so o que termina antes disto
static u8 espera_q[8]; extern u8 leve_modo;
static u32 (*monta)[MONTA_TAM * 8];         // no pedaco livre do SGDK que so o Battle Mode e o mapa do mundo usam (eles o pedem de volta com objetos_solta)
u8 ha_atras;                                // algum objeto desta cena ja ficou atras de tudo (8E 0x, roteiro.c): sem nenhum, nem procura
void objetos_solta(void) { retoma_solta(); if (monta) MEM_free(monta); monta = NULL; }
u16 objeto_copia(u16 n, const Objeto *o, s16 x, s16 y);
void objetos_limpa(void)
{
    u16 i;
    memset(obj, 0, sizeof(obj)); circulo = circulo_muda = FALSE; ha_atras = FALSE;
    if (!monta) monta = MEM_alloc(sizeof(*monta) * MONTA_MAX);
    antes_limpa();
    cob = fita_memoria(); regras_base = (u8 *)fita_memoria() + 5548 + REGRAS_MEM - 1; regras_pilha = (u16 *)((u8 *)fita_memoria() + 5548 - REGRAS_PILHA);
    giro = (Giro *)((u8 *)fita_memoria() + 10240); memset(giro, 0, sizeof(Giro) * GIROS);
    mat.obj = 0;
    rec_chave = (u32 *)((u8 *)fita_memoria() + REC_INI); rec_feito = (u8 *)(rec_chave + MAX_OBJ); rec_meia = rec_feito + MAX_OBJ;
    rec_dono = rec_meia + 256; rec_buf = (u32 *)(rec_dono + 4); rec_r = 0;
    rec_fase = (u8 *)(rec_buf + REC_VAGAS * REC_POR * 8); memset(rec_fase, 0, MAX_OBJ); portal_de = FALSE;
    masc = (Masc *)(((u32)(rec_fase + MAX_OBJ) + 1) & ~1UL);
    memset(rec_chave, 0, 4 * MAX_OBJ + MAX_OBJ + 256 + 4);
    for (i = 0; i < MAX_OBJ; i++)
    {
        Objeto *o = OBJP(i);
        o->x = o->y = -256; o->dir = BAIXO; o->tipo = T_SEM_IMAGEM; o->vel = 16; o->atraso = 4; o->colide = 3; o->prioridade = 7; o->visivel = TRUE;
        o->quadro = 0; o->carregado = 0xFFFF; o->num = i; o->chave_q = 0xFFFFFFFF; cob[i].n = 0xFF; o->some = 0;
    }
    q_ant = 0; memset(visto, 0, sizeof(visto));
    tile_livre = TILE_OBJ; sem_lugar = 0; memset(tab_q, 0, sizeof(tab_q)); memset(arma_quem, 0, 3); encostado = NADA; nivel = 1; masc_tile = 0; tile_efeito = 0xFFFF;
    sobra_de[0] = TILE_MEXE; sobra_de[1] = 0xD800 / 32; sobra_de[2] = 0xF680 / 32;
    if (cena && cena->rola)                 // os desenhos que se mexem desta cena ficam no comeco de TILE_MEXE
        if (cena->n_tiles > sobra_de[0]) sobra_de[0] = cena->n_tiles;       // com rolagem, n_tiles e o fim deles (converter.py)
    zona_de[0] = TILE_OBJ; for (i = 0; i < 3; i++) zona_de[i + 1] = sobra_de[i];
}

static const u8 *tabela(const u8 *cores, u16 espelho)       // a tabela pronta de um mapa de 16 cores (umas 4 linhas de TV quando ainda nao existe)
{
    u16 i, k; u32 *t, b[4];
    for (i = 0; i < TABS && tab_q[i] != cores; i++) ;
    if (i == TABS) { i = tab_vez; tab_vez = (i + 1) & (TABS - 1); tab_q[i] = cores; tab_tem[i] = 0; }
    t = (u32 *)(trocas[i] + (espelho << 8));
    if (tab_tem[i] & 1 << espelho) return (const u8 *)t;
    tab_tem[i] |= 1 << espelho;
    for (k = 0; k < 4; k++) { b[k] = (u32)cores[k * 4] << 24 | (u32)cores[k * 4 + 1] << 16 | (u16)(cores[k * 4 + 2] << 8 | cores[k * 4 + 3]); if (espelho) b[k] <<= 4; }
    const u32 b0 = b[0], b1 = b[1], b2 = b[2], b3 = b[3];
    for (k = 0; k < 16; k++)
    {
        u32 c = espelho ? cores[k] : cores[k] << 4; c |= c << 8; c |= c << 16;
        *t++ = b0 | c; *t++ = b1 | c; *t++ = b2 | c; *t++ = b3 | c;
    }
    return (const u8 *)(t - 64);
}
static void tabela_solta(const u8 *cores) { u16 i; for (i = 0; i < TABS; i++) if (tab_q[i] == cores) tab_q[i] = NULL; }     // o mapa mudou
static const u8 *base_de(const Objeto *o)   // o mapa de cores de sempre do objeto: o da cena, com as cores da arma se ele e do grupo
{
    const Elenco *l = &cena->elenco[o->elenco];
    return o->tipo < T_FIXO && arma_quem[o->tipo] == o->num + 1 ? arma_m[o->tipo] : PINTADA(l) ? ident16 : l->cores;
}
extern void pinta_pecas(const u32 *tiles, const u16 *pecas, u32 n, u32 *para, const u8 *tab, const u8 *tab_e);       // coze.s
static const u32 *tiles_de(const Ficha *f)  // abre a janela 4 no banco da ficha (as prontas ja estao num banco da cena: 0)
{
    if (f->banco) { const u8 b = banco_fisico[f->banco]; if (SYS_getBank(4) != b) SYS_setBank(4, b); }
    return f->tiles;
}
static const u16 *lista_de(const Ficha *f, u16 q) { tiles_de(f); return f->dados + f->quadros[q]; }       // a lista de pedacos do quadro q, no mesmo banco dos desenhos

// O menu (menu_tela.c) usa a memoria da fita (coberturas, vagas de cor, recorte) e a das trocas de cor: guarda so o que nao se refaz, e na volta refaz o resto.
typedef struct { u8 obj, modo, prim, quantas, vel, conta, cor[16]; const u8 *ult; } GiroGuarda;
static void monta_tabela(const Objeto *o, Giro *g);
static GiroGuarda *giro_guarda;             // no fim da memoria da fita, que o menu nao usa
extern void *fita_memoria(void);
u8 *objetos_empresta(void)
{
    u16 i;
    objetos_solta();
    GiroGuarda tmp[GIROS];
    giro_guarda = giro ? (GiroGuarda *)((u8 *)fita_memoria() + GIRO_GUARDA) : NULL;
    if (giro_guarda) for (i = 0; i < GIROS; i++) { const Giro *g = &giro[i]; GiroGuarda *q = &tmp[i]; q->obj = g->obj; q->modo = g->modo; q->prim = g->prim; q->quantas = g->quantas; q->vel = g->vel; q->conta = g->conta; memcpy(q->cor, g->cor, 16); q->ult = g->ult; }
    if (fita_on) memset(tmp, 0, sizeof(tmp));       // a cena de antes ja nao manda na tela e a memoria dela e de outro: nao ha troca de cor para guardar (derrubava o jogo ao fechar o menu na 431 e na 433)
    if (giro_guarda) memcpy(giro_guarda, tmp, sizeof(tmp));
    return (u8 *)trocas;
}
void objetos_devolve(void)
{
    u16 i;
    monta = MEM_alloc(sizeof(*monta) * MONTA_MAX);
    if (!giro) return;                      // ainda nao houve cena
    GiroGuarda tmp[GIROS]; memcpy(tmp, giro_guarda, sizeof(tmp)); memset(fita_memoria(), 0, GIRO_GUARDA + sizeof(tmp));
    memset(tab_q, 0, sizeof(tab_q)); antes_limpa();
    memset(giro, 0, sizeof(Giro) * GIROS);
    for (i = 0; i < GIROS; i++) { Giro *g = &giro[i]; const GiroGuarda *q = &tmp[i]; g->obj = q->obj; g->modo = q->modo; g->prim = q->prim; g->quantas = q->quantas; g->vel = q->vel; g->conta = q->conta; memcpy(g->cor, q->cor, 16); g->ult = q->ult; if (g->obj) monta_tabela(OBJP(g->obj - 1), g); }
    memset(rec_chave, 0, 4 * MAX_OBJ + MAX_OBJ + 256 + 4); memset(rec_fase, 0, MAX_OBJ); portal_de = FALSE; rec_r = 0; masc_tile = 0;
    for (i = 0; i < MAX_OBJ; i++) { cob[i].n = 0xFF; OBJP(i)->carregado = 0xFFFF; }
}

void objeto_carrega(Objeto *o, u8 tipo, u8 e)
{
    const Elenco *l = &cena->elenco[e];
    o->tipo = tipo; o->solido = 1;          // 81, 82 e 83 nao mexem em 'visivel' ($1A81): so o heroi (57 a 6D, 80), o 90 e o 7C mostram; quem o roteiro escondeu continua escondido [CERTO, C0:42A6, 4CD5 a 4D05]
    o->chave_q = 0xFFFFFFFF;
    if (tipo < T_FIXO) arma_quem[tipo] = 0;
    o->ficha = l->ficha; o->pal = l->pal & 3; o->sobra = 0; o->elenco = e; o->troca = l->cores && !(l->pal & 0x80) ? base_de(o) : NULL;
    if (l->pal & 0x40 && (cena_atual == 2 || cena_atual == 271)) o->atras = FALSE;   // cobertor do quarto: mascara feita do cenario, nunca fica escondida
    cor_volta(o);
    if (l->ficha->pedacos > o->pedacos) { o->tile = aloca_tiles(l->ficha->pedacos); o->pedacos = o->tile != 0xFFFF ? l->ficha->pedacos : 0; }     // 0: ganha lugar ao entrar na tela
    o->carregado = 0xFFFF;
}

void objeto_poe(Objeto *o, s16 tx, s16 ty)
{
    o->x = tx * 256 + 128; o->y = ty * 256 + 255;
    frente_parado(o);
}

// ------------------------------------------------------------------ desenho

// ------------------------------------------------------------------ cores do proprio desenho (comando 88, C0:4892)
// O original muda a paleta do objeto. Aqui o quadro ja vem pintado com as cores da cena; o elenco traz qual cor da cena
// cada cor do desenho virou (pal | 0x80), e a troca e feita na copia do quadro para o video, por uma tabela de 512 bytes.

static const u8 *mapa_cores(const Objeto *o)
{
    const Elenco *l = &cena->elenco[o->elenco];
    return l->cores && (l->pal & 0x80) ? l->cores : NULL;
}

#define GRUPO(o) (cena->elenco[(o)->elenco].pal >> 2 & 7)     // desenhos com a mesma paleta no SNES: giram juntos (converter.py, grupo_de)

#define JUNTOS (!sem_grupo && !em_batalha)    // na luta cada inimigo fica vermelho sozinho ao morrer

static Giro *giro_de(const Objeto *o)
{
    u16 i;
    if (!giro) return NULL;
    for (i = 0; i < GIROS; i++) if (giro[i].obj == o->num + 1) return &giro[i];
    if (JUNTOS && GRUPO(o))             // sem vaga propria: a de quem tem a mesma paleta
        for (i = 0; i < GIROS; i++) if (giro[i].obj && GRUPO(OBJP(giro[i].obj - 1)) == GRUPO(o)) return &giro[i];
    return NULL;
}

static void monta_tabela(const Objeto *o, Giro *g)          // as cores giradas, na ordem dos pontos da ficha
{
    const Elenco *l = &cena->elenco[o->elenco]; const u8 *k = o->troca ? PINTADA(l) ? l->cores : ident16 : mapa_cores(o) ? mapa_cores(o) : ident16; u16 a;
    for (a = 0; a < 16; a++) g->mapa[a] = a;
    for (a = 1; a < 16; a++) if (k[a]) g->mapa[k[a]] = g->cor[a];       // cor do SNES sem uso (13-15): nao pisa no transparente
    tabela_solta(g->mapa);
}

#define SUJA(o) { if ((o)->carregado != 0xFFFF) (o)->carregado |= 0x8000; }      // so as cores mudaram: o desenho que esta na memoria de video continua na tela ate o novo chegar
#define NA_TELA(o) ((o)->carregado & 0x7FFF)
static u8 vulto;                            // 0 = nao; 16 | linha do preto << 2 | ... : a tabela que se monta agora e toda preta (mat_aplica)
static u8 linha_de(Objeto *o)               // a linha de cor com que ele vai para a tela: so muda quando o desenho recolorido ja chegou
{
    if (!(o->pal & 0x30)) return o->pal;
    if (!(o->carregado & 0x8000)) { if (o->pal & 16) o->pal |= 32; else o->pal &= 3; }
    return o->pal & 32 ? o->pal >> 2 & 3 : o->pal & 3;
}
static void refaz_tabela(Objeto *o, Giro *g)
{
    if (vulto) o->pal = (o->pal & 0x23) | vulto; else o->pal &= ~16;
    if (o->atras && PORTAL(o)) { o->carregado = 0xFFFF; return; }      // redemoinho do portal: portal_quadro monta a tabela quando comeca a pintar (e ela nao muda ate as duas metades ficarem prontas)
    monta_tabela(o, g);
    if (o->troca) { o->troca = g->mapa; SUJA(o); rec_chave[o->num] = 0; return; }
    if (o->atras && o->ficha)               // dentro do circulo do portal: refaz o recorte so de desenho pequeno (o Crono, 88 20 1e 08:
    {                                       // o pingente brilha). O redemoinho (31 tiles) fica parado: refaze-lo atrasava o quadro (medido)
        const u16 *d = lista_de(o->ficha, o->quadro);
        if ((*d & 255) <= 16) { rec_adia[o->num] = 2; return; }     // tabela agora, recorte no proximo quadro: juntos atrasavam o quadro (medido)
    }
    SUJA(o);                                // copia de novo o quadro, ja trocado
}

static void refaz_todos(Objeto *o, Giro *g) // ele e quem divide a paleta com ele (C0:721C: mesma fonte de cores, mesma vaga)
{
    const u8 m = JUNTOS ? GRUPO(o) : 0; Objeto *p = obj; u8 k;
    refaz_tabela(o, g);
    if (m) for (k = 0; k < n_obj; k++, p++) if (p != o && p->ficha && GRUPO(p) == m) refaz_tabela(p, g);
}

static void cores_do_desenho(const Objeto *o, u8 *cor)      // a cor da cena em cada cor do SNES, sem nenhum 88
{
    const u8 *k = mapa_cores(o); u8 i;
    if (!k && o->troca) k = cena->elenco[o->elenco].cores;
    if (em_batalha && o->tipo < T_FIXO && o->sobra) k = base_de(o);         // heroi fora da paleta dele (heroi_sai)
    if (k) memcpy(cor, k, 16); else for (i = 0; i < 16; i++) cor[i] = i;     // desenho ja na ordem da paleta (Crono, paleta 3): girar as cores do SNES e girar estes indices
}

static Giro *pega_giro(Objeto *o)
{
    Giro *g = giro_de(o);
    const Elenco *l = &cena->elenco[o->elenco];
    u16 i;
    if (g || !giro || (!mapa_cores(o) && !(o->troca && l->cores) && (o->pal & 3) != 3 && o->tipo != T_INIMIGO)) return g;     // paleta 3: a do Crono, na ordem do SNES; inimigo: fica rosa ao morrer (batalha.c)
    for (i = 0; i < GIROS; i++)
        if (!giro[i].obj)
        {
            g = &giro[i]; g->obj = o->num + 1; g->modo = 0; g->ult = NULL;
            cores_do_desenho(o, g->cor);
            monta_tabela(o, g);
            return g;
        }
    return NULL;                            // sem vaga: o original tambem deixa para la, sem aviso
}

void cor_gira(Objeto *o, u8 modo, u8 c, u8 v)  // 88 20/30: gira as cores prim..prim+quantas, um passo a cada v quadros
{
    Giro *g = pega_giro(o);
    if (!g) return;
    g->modo = modo; g->prim = c >> 4; g->quantas = c & 15; g->vel = v; g->conta = 0;
}

static u8 perto_ate(const Objeto *o, u16 c, u8 fim)     // cor do SNES (BGR555) -> a cor mais parecida da paleta do objeto, de 1 a fim - 1
{
    const u16 *p = &paleta[(o->pal & 3) << 4];
    const s16 r = (c & 31) >> 2, gr = (c >> 5 & 31) >> 2, b = (c >> 10 & 31) >> 2;
    u16 melhor = 0xFFFF;
    u8 k, i = 1;
    for (k = 1; k < fim; k++)
    {
        const s16 dr = (p[k] >> 1 & 7) - r, dg = (p[k] >> 5 & 7) - gr, db = (p[k] >> 9 & 7) - b;
        const u16 d = dr * dr + dg * dg + db * db;
        if (d < melhor) { melhor = d; i = k; }
    }
    return i;
}
static u8 mais_perto(const Objeto *o, u16 c) { return perto_ate(o, c, (o->pal & 3) == 3 ? 14 : 16); }     // 14 e 15 da paleta 3 sao luz e sombra: o vulto preto da 86 saia aceso

// A arma vem no desenho do heroi, nas cores 13 a 15, e a cor muda com a arma (tabelas da ROM, batalha.py). Acerta essas cores na tabela de troca
// do heroi h, ao entrar na cena e ao comecar a luta. A ficha do Crono ja vem pintada: nela a arma usa os numeros cores[13..15] (converter.py).
void arma_pinta(Objeto *o, u8 h)
{
    const Elenco *l = &cena->elenco[o->elenco];
    const u16 *rgb; const u8 *base;
    u8 *m, k;
    if (!l->cores || (l->pal & 0x80) || FICHA(h, F_EQUIPO + 2) >= 0x5B) return;
    rgb = b_arma_rgb[b_arma_cor[FICHA(h, F_EQUIPO + 2)]];
    if (o->tipo >= T_FIXO) return;
    base = base_de(o); m = arma_m[o->tipo]; memcpy(m, PINTADA(l) ? ident16 : l->cores, 16);
    for (k = 0; k < 3; k++) m[PINTADA(l) ? l->cores[13 + k] : 13 + k] = perto_ate(o, rgb[k], (o->pal & 3) == 3 ? 14 : 16);     // 14 e 15 da paleta 3 sao luz e sombra
    m[0] = 0; arma_quem[o->tipo] = o->num + 1; tabela_solta(m); antes_limpa(); if (o->troca == base) o->troca = m;
    o->carregado = 0xFFFF;
}

void cor_poe(Objeto *o, u8 de, const u8 *snes, u8 n)     // 88 8X: cores novas na hora, a partir da cor de
{
    u8 mudou = !giro_de(o);                 // vaga nova: monta a tabela da primeira vez
    Giro *g = pega_giro(o);
    if (!g || g->ult == snes) return;       // o mesmo comando de novo, sem nada no meio: as cores ja estao (cada procura custa ~4000 ciclos)
    // as quatro Naga-ettes da 129 usam a mesma vaga, cada uma com o seu roteiro, e pedem as mesmas cores a cada volta: compara o comando inteiro (o 8X, o tamanho e as cores), nao so o lugar dele
    if (g->ult && !E_MAT(g)) { const u8 *v = g->ult - 3, *c = snes - 3; u8 k = n * 2 + 3; while (k && *v == *c) v++, c++, k--; if (!k) { g->ult = snes; return; } }
    g->ult = snes;
    for (; n-- && de < 16; de++, snes += 2)
    {
        const u8 c = mais_perto(o, snes[0] | snes[1] << 8);
        if (g->cor[de] != c) { g->cor[de] = c; mudou = TRUE; }
    }
    if (mudou) refaz_todos(o, g);           // as freiras da 129 repetem as mesmas cores a cada volta: refazer a tabela toda vez atrasava 1 quadro em 4 (medido)
}

// 88 4X/5X: as cores do proprio desenho clareiam ou escurecem aos poucos (a mesma vaga do 2E, C0:4892; a Marle some branca na 122).
// Uma vaga so (a memoria das vagas de cor esta cheia): cada passo procura na paleta do objeto a cor mais perto da clareada

static void mat_aplica(Objeto *o, Giro *g)
{
    static u16 pedida[16];                  // a cor procurada da ultima vez: com 3 bits por canal ela so muda de vez em quando
    u8 i, mudou = FALSE;
    if (mat.modo == 4 && !mat.mask && mat.k >= 0xF8)            // todo branco (o alvo de um golpe): uma procura so
    {
        const u8 v = mais_perto(o, 0x7FFF);
        POE_MAT(g); mat.nova = FALSE;
        for (i = mat.prim; i < mat.prim + mat.quantas && i < 16; i++) g->cor[i] = v;
        refaz_todos(o, g);
        return;
    }
    POE_MAT(g);
    if (mat.modo == 5 && !mat.mask && mat.k < 8 && mat.prim < 2 && mat.quantas == 15 && !em_batalha)       // tudo preto: o preto de outra linha
        for (i = 1; i < 48; i++) if ((i & 15) && !paleta[i])
        {
            memset(g->cor + 1, i & 15, 15); memset(pedida, 0xFF, sizeof pedida); vulto = 16 | (i >> 4) << 2; refaz_todos(o, g); vulto = 0; mat.nova = mat.falta = FALSE;
            return;
        }
    for (i = mat.prim; i < mat.prim + mat.quantas && i < 16; i++)
    {
        const u16 c = cor_mat(paleta[((o->pal & 3) << 4) + mat.base[i]], mat.modo, mat.mask, mat.k);
        u8 v;
        if (mat.nova == FALSE && c == pedida[i]) continue;
        pedida[i] = c; if (i > mat.prim && c == pedida[i - 1]) v = g->cor[i - 1]; else v = mais_perto(o, (c & 0xE) << 1 | (c & 0xE0) << 2 | (c & 0xE00) << 3);
        if (g->cor[i] != v) { g->cor[i] = v; mudou = TRUE; }
    }
    if (mat.nova) refaz_todos(o, g); else mat.falta = mudou;    // depois do primeiro passo: cores num quadro, tabela e copia no seguinte (juntas passavam do tempo, medido)
    mat.nova = FALSE;
}

u8 cor_some(Objeto *o, u8 m, u8 c, u8 ka, u8 v)       // 88 m c ka v; FALSE = sem vaga de cor
{
    Giro *g = pega_giro(o);
    if (!g) return FALSE;
    const u8 mesma = mat.obj && giro_de(OBJP(mat.obj - 1)) == g;
    // o roteiro que troca dois niveis vizinhos quadro a quadro (79: 88 50 0f 97 e 79) so quer o meio deles: fica nele, sem repintar o desenho a cada quadro
    if (mesma && v == 1 && E_MAT(g) && mat.modo == m >> 4 && mat.par == (u8)(ka << 4 | ka >> 4) && abs((ka >> 4) - (ka & 15)) <= 2)
    {
        const u8 meio = (((ka >> 4) + (ka & 15)) * 0x11) >> 1; mat.par = ka;
        if (mat.k != meio || mat.vel) { mat.k = mat.alvo = meio; mat.vel = 0; mat.nova = TRUE; mat.falta = FALSE; mat_aplica(o, g); }
        return TRUE;
    }
    mat.par = ka;
    if (mat.obj && !mesma && mat.vel && mat.k != mat.alvo)       // a conta e uma so: quem estava no meio dela vai direto para o fim
    {
        Objeto *const a = OBJP(mat.obj - 1); Giro *const h = giro_de(a);
        if (h && E_MAT(h)) { mat.k = mat.alvo; mat.nova = TRUE; mat_aplica(a, h); }
    }
    mat.obj = o->num + 1; mat.modo = m >> 4; mat.mask = m & 7; mat.prim = c >> 4; mat.quantas = c & 15;
    mat.k = (ka >> 4) * 0x11; mat.alvo = (ka & 15) * 0x11; mat.vel = v; mat.conta = 1; mat.passo = 8; mat.nova = TRUE; mat.falta = FALSE;
    mat.ficou = !o->na_tela && !visto[o->num] && o->visivel && PERTO(o);        // na tela, mas ainda nao desenhado (cena comecando): a primeira entrada nao conta
    // no SNES a conta parte sempre das cores guardadas do desenho (FD:PalAnim_ApplyLevel). Partir das que um 88 4X/5X acabou de escurecer deixava
    // o desenho preto para sempre (as estatuas da 309: 88 50 0F 00 e depois 88 50 0F 0F)
    if (!E_MAT(g)) memcpy(mat.base, g->cor, 16);
    else if (!mesma)                        // outro objeto usou a conta no meio: as cores guardadas sao as do desenho e, por cima, as do ultimo 88 8X (as luzes brancas da 79)
    {
        const u8 *s = (const u8 *)((u32)g->ult & ~MAT_BIT); cores_do_desenho(o, mat.base);
        if (s) { u8 de = s[-3] & 15, q = ((s[-2] | s[-1] << 8) - 2) >> 1; for (; q-- && de < 16; de++, s += 2) mat.base[de] = mais_perto(o, s[0] | s[1] << 8); }
    }
    mat_aplica(o, g);
    return TRUE;
}

bool heroi_sai(Objeto *o, u8 h)             // FALSE: ja usa uma paleta da gente, ou e desenho pronto
{
    static const u8 quad[29] = {196, 169, 144, 121, 100, 81, 64, 49, 36, 25, 16, 9, 4, 1, 0, 1, 4, 9, 16, 25, 36, 49, 64, 81, 100, 121, 144, 169, 196}, *const qd = quad + 14;
    const Elenco *l = &cena->elenco[o->elenco]; const u8 p0 = l->pal & 3; u8 m[2][16], k, p, z, *a; u16 n[16], i; u32 e[2] = {0, 0}; const u8 *t;
    if (!o->ficha || o->tipo >= T_FIXO || o->sobra || p0 > 1 || !o->troca || !l->cores || l->pal & 0xA0) return FALSE;
    cor_volta(o); a = arma_m[o->tipo]; if (base_de(o) != a) memcpy(a, l->cores, 16);
    memset(n, 0, sizeof(n)); t = (const u8 *)tiles_de(o->ficha); for (i = 0; i < 512; i++) { const u8 v = t[2 * i]; n[v >> 4]++; n[v & 15]++; }       // quantos pontos cada cor tem, numa amostra do desenho: a pele e o cabelo pesam mais que o brilho da arma
    m[0][0] = m[1][0] = 0;
    for (k = 1; k < 16; k++)
    {
        const u16 c = k < 13 ? b_heroi_rgb[h][k - 1] : paleta[p0 << 4 | a[k]];      // as cores de verdade do SNES; as da arma, as que ela ja tinha
        const s16 r = k < 13 ? c >> 2 & 7 : c >> 1 & 7, g = k < 13 ? c >> 7 & 7 : c >> 5 & 7, b = k < 13 ? c >> 12 & 7 : c >> 9 & 7;
        for (p = 0; p < 2; p++)
        {
            const u16 *d = &paleta[(2 + p) << 4 | 1]; u16 men = 0xFFFF;
            for (z = 1; z < (p ? 14 : 16); z++, d++)
            {
                const s16 x = (*d >> 1 & 7) - r, y = (*d >> 5 & 7) - g, w = (*d >> 9 & 7) - b; const u16 v = 2 * (qd[x] + qd[y] + qd[w]) + qd[x - y] + qd[y - w];       // a distancia e o tom: um roxo escuro vale mais que um cinza do mesmo claro
                if (v < men) { men = v; m[p][k] = z; }
            }
            e[p] += mulu(men, n[k]);
        }
    }
    p = e[1] < e[0]; memcpy(a, m[p], 16); arma_quem[o->tipo] = o->num + 1; tabela_solta(a); antes_limpa(); o->troca = a; o->sobra = 4 | (2 + p); SUJA(o);
    return TRUE;
}
void heroi_volta(Objeto *o, u8 h)
{
    const u16 c = o->carregado; const Elenco *l = &cena->elenco[o->elenco]; const u8 p = o->pal;
    if (!o->sobra || o->tipo >= T_FIXO) return;
    cor_volta(o); arma_quem[o->tipo] = 0; o->troca = l->cores; o->pal = l->pal & 3; arma_pinta(o, h); antes_limpa();
    o->sobra = o->pal == p ? 0 : 8 | o->pal; o->pal = p; o->carregado = c; SUJA(o);
}
#define PAL_CHEGA(o) if ((o)->tipo < T_FIXO && (o)->sobra) { (o)->pal = (o)->sobra & 3; if ((o)->sobra & 8) (o)->sobra = 0; }
void mat_passo(void)                        // um passo do 88 4X/5X (tambem na batalha, que nao roda os roteiros)
{
    Objeto *o; Giro *g; s16 d;
    if (!mat.obj) return;
    if (mat.falta)
    {
        mat.falta = FALSE; o = OBJP(mat.obj - 1); g = giro_de(o);
        if (g) refaz_todos(o, g);
        if (mat.vel == 1) { d = (s16)mat.alvo - mat.k; if (d > mat.passo) mat.k += mat.passo; else if (d < -(s16)mat.passo) mat.k -= mat.passo; }      // o nivel nao para
        else if (mat.vel) mat.conta++;
        return;
    }
    if (!mat.vel || ++mat.conta < mat.vel) return;
    mat.conta = 0; d = (s16)mat.alvo - mat.k;
    if (d <= mat.passo && d >= -(s16)mat.passo) { mat.vel = 0; if (mat.passo == 8) return; mat.k = mat.alvo; }
    else mat.k += d > 0 ? mat.passo : -mat.passo;
    o = OBJP(mat.obj - 1); g = giro_de(o);
    if (g) mat_aplica(o, g);
}

// Inimigo que morre (CD:0043, [CERTO: lido no codigo e nas fotos]): o vermelho das cores 0 a 14 sobe ate o fim, 10 quadros depois os pontos se apagam:
// 32 passos de 2 casas, cada casa um ponto de cada desenho de 8 x 8, na ordem de 23 em 23 (CE:EFEA). Aqui apaga direto na memoria do video.
// No SNES o vermelho leva 16 quadros (de 16 em 16) e os pontos ja comecam a sair no meio; aqui vai de 24 em 24, para a troca de cor nao trazer pontos de volta.
void morre_cor(Objeto *o) { if (cor_some(o, 0x41, 0x0F, 0x0F, 1)) mat.passo = 24; }
void morre_ponto(Objeto *o, u8 passo)
{
    static const u16 masc[4] = {0x0FFF, 0xF0FF, 0xFF0F, 0xFFF0};
    vu32 *const pc = (vu32 *)0xC00004; vu16 *const pd = (vu16 *)0xC00000;
    u8 v, n;
    if (o->carregado == 0xFFFF) return;
    *(vu16 *)0xC00004 = 0x8F02;
    for (v = 1; v <= 2; v++)
    {
        const u8 f = (passo * 2 + v) * 0x17 & 63;
        const u16 m = masc[f & 3];
        u16 a = (o->tile << 5) + (f >> 3 << 2) + (f & 4 ? 2 : 0);
        for (n = *lista_de(o->ficha, NA_TELA(o)) & 255; n; n--, a += 32)
        {
            const u32 e = (u32)(a & 0x3FFF) << 16 | a >> 14;
            u16 x, sr;
            SEM_CORTE(sr); *pc = e; x = *pd & m; *pc = e | 0x40000000; *pd = x; COM_CORTE(sr);
        }
    }
}

void cor_volta(Objeto *o)                   // 88 00: solta a vaga e volta as cores do desenho
{
    if (mat.obj == o->num + 1) mat.obj = 0;
    Giro *g = giro ? giro_de(o) : NULL;
    if (!g) return;
    g->obj = 0;
    const u8 m = JUNTOS ? GRUPO(o) : 0; Objeto *p = obj; u8 k;
    for (k = 0; k < n_obj; k++, p++) if (p == o || (m && p->ficha && GRUPO(p) == m))
    {
        if (p->troca) { p->troca = base_de(p); rec_chave[p->num] = 0; }
        p->pal &= ~16; SUJA(p);
    }
}

void cores_quadro(void)                     // a cada quadro, como a rotina FD:E39C do original [SUPOSICAO: roda todo quadro]
{
    u16 i;
    girou = FALSE;
    mat_passo();
    for (i = 0; i < GIROS; i++)
    {
        Giro *g = &giro[i];
        u8 k, t, *c;
        if (!g->obj || !g->modo || ++g->conta < g->vel) continue;
        girou = TRUE;
        g->conta = 0; g->ult = NULL; c = &g->cor[g->prim];
        if (g->prim + g->quantas > 15) continue;
        if (g->modo == 0x20) { t = c[0]; for (k = 0; k < g->quantas; k++) c[k] = c[k + 1]; c[g->quantas] = t; }
        else { t = c[g->quantas]; for (k = g->quantas; k; k--) c[k] = c[k - 1]; c[0] = t; }
        refaz_todos(OBJP(g->obj - 1), g);
    }
}

// Parte 13: luz das janelas e do altar por cima da gente. No SNES o raio (camada 3) soma por cima de quem passa; aqui, com o meio do corpo
// num bloco com luz (mapa do converter, ferramentas/luz.py), a copia usa a tabela ja clareada do desenho. So troca entre a tabela de sempre e a clara:
// cores giradas pelo roteiro (88) e quadros prontos ficam como estao.
static const Cena *luz_vista;
static const LuzCena *luz_c;
static bool luz_ha(void)                    // esta cena tem sala clara e escura?
{
    if (luz_vista != cena) { u16 i; luz_vista = cena; luz_c = NULL; for (i = 0; i < N_LUZ_CENAS; i++) if ((luz_cenas[i].cena & 0x7FFF) == cena->numero) luz_c = &luz_cenas[i]; }
    return luz_c != NULL;
}
static void luz_ve(Objeto *o)
{
    const u8 *lt, *base;
    s16 bx, by;
    u8 a = 0;
    if (!o->troca || !(lt = luz_c->tab[o->elenco])) return;
    base = base_de(o);
    bx = o->x >> 8; by = ((o->y >> 4) - 16) >> 4;      // o meio do corpo: 16 pontos acima dos pes (pessoa de 32)
    if (bx >= 0 && by >= 0 && bx < cena->larg && by < cena->alt) { const u16 n = mulu(by, cena->larg) + bx; a = luz_c->mapa[n >> 3] >> (n & 7) & 1; }
    if (luz_c->cena >> 15 && o->cima && o->baixo) a = 0;      // a luz e a camada 1 ou 2: quem tem prioridade 3 fica na frente dela e nao clareia (Fim dos Tempos)
    { extern bool c3_ativa(void); if (em_batalha && c3_ativa()) a = 0; }      // a magia com camada 3 tira a luz e a sombra da cena de cima da gente
    if (a && o->troca == base) { o->troca = lt; if (lt[16]) o->pal = (o->pal & 0x23) | lt[16]; SUJA(o); rec_chave[o->num] = 0; }      // lt[16]: ali ele usa outra linha de cores (linha_de espera o desenho novo chegar)
    else if (!a && o->troca == lt) { o->troca = base; if (lt[16]) o->pal &= ~16; SUJA(o); rec_chave[o->num] = 0; }
}

static bool so_copia(const Objeto *o, u16 quadro) { return PINTADA(&cena->elenco[o->elenco]) && o->troca == base_de(o) && !(arma_crono[quadro >> 3] & 1 << (quadro & 7)); }      // ficha ja pintada e sem espelho (Crono); quadro com arma passa pela tabela

static void monta_quadro(Objeto *o, const u16 *d, u32 *para)       // junta os pedacos do quadro ja com as cores da cena
{
    u16 n = *d & 255, i, e = 0;
    const u32 *const tiles = tiles_de(o->ficha);
    d += 3 + (*d >> 8) * 2;
    if (so_copia(o, o->quadro))
    {
        u32 *z = para;
        while (n--)
        {
            if (e & 0xE000) e -= 0x1FFF; else e = *d++;             // trecho: o desenho seguinte (converter.py, trechos)
            const u16 t = e & 0x7FF;
            if (!t) { z[0] = z[1] = z[2] = z[3] = z[4] = z[5] = z[6] = z[7] = 0; }
            else { const u32 *a = &tiles[t * 8]; z[0] = a[0]; z[1] = a[1]; z[2] = a[2]; z[3] = a[3]; z[4] = a[4]; z[5] = a[5]; z[6] = a[6]; z[7] = a[7]; }
            z += 8;
        }
        return;
    }
    { const u16 *q = d; s16 k = n; for (; k > 0; k -= 1 + (i >> 13)) { i = *q++; e |= i; } }
    if (n) pinta_pecas(tiles, d, n, para, tabela(o->troca, 0), e & 0x800 ? tabela(o->troca, 1) : NULL);
}

// Trocar as cores de um desenho custa quase 2 linhas de TV por pedaco, e varios personagens mudam de desenho no mesmo quadro. No tempo que sobra dos outros quadros, o proximo
// desenho de cada um ja fica pintado aqui; e o que ja foi pintado serve de novo enquanto ninguem precisar da vaga.
#define ANTES 4
_Static_assert(ANTES_INI + ANTES * MONTA_TAM * 32 <= REC_INI, "os desenhos pintados antes nao cabem");
typedef struct { const Ficha *ficha; const u8 *troca; u16 quadro, uso; } Antes;     // uso: quadro em que serviu pela ultima vez; ficha NULL = vaga livre
static u8 antes_n = ANTES;                   // na luta sao 2: o lugar das outras duas e memoria dos golpes (golpe.c)
static Antes antes_t[ANTES]; static u16 antes_q; static bool antes_ok;
#define ANTES_BUF(k) ((u32 *)((u8 *)fita_memoria() + ANTES_INI) + (k) * (MONTA_TAM * 8))
#define DE_GIRO(t) ((u32)((const u8 *)(t) - (const u8 *)giro) < sizeof(Giro) * GIROS)      // cores que o roteiro muda na hora: nao da para adiantar
static void antes_limpa(void) { memset(antes_t, 0, sizeof(antes_t)); antes_ok = FALSE; }
static void antes_luta(bool entra) { antes_limpa(); antes_n = entra ? 2 : ANTES; }
_Static_assert(5548 + REGRAS_MEM - 1 + GOLPE_G1 + 1 == REC_INI && GOLPE_G1_TAM <= 2 * MONTA_TAM * 32, "a memoria dos golpes nao e a das duas ultimas vagas");
_Static_assert(REC_INI + 5 * MAX_OBJ + 256 + 4 + GOLPE_MEM >= 5548 + REGRAS_MEM + GOLPE_G2, "a outra parte passa do lugar do recorte");
static s16 antes_acha(const Objeto *o, u16 quadro)
{
    u16 k;
    for (k = 0; k < antes_n; k++) if (antes_t[k].quadro == quadro && antes_t[k].ficha == o->ficha && antes_t[k].troca == o->troca) return k;
    return -1;
}
static u16 quadro_que_vem(const Objeto *o)      // a mesma conta de avanca_animacao, sem mudar nada
{
    const Ficha *f = o->ficha; u16 a = (o->modo == A_VEZES ? o->extra : o->anim) * 4, i; u8 p = o->passo + 1, d;
    if (o->modo == A_POSE || a >= f->passos) return NADA;
    if (a + p >= f->passos || !f->dur[a + p]) { if (o->modo == A_VEZES && o->vezes <= 2) return NADA; p = 0; }
    i = mulu(o->dir, f->passos) + a; d = f->seq[i + p];
    return d == NADA ? f->seq[i] : d;
}
void pinta_antes(void)                      // no fim do quadro (tela.c)
{
    u16 volta;
    if (!antes_ok) return;                  // so nos quadros em que a cena foi desenhada: o menu e as fitas usam esta memoria
    antes_ok = FALSE;
    { const u16 v = GET_VCOUNTER; if ((v < 224 ? v + 38 : v - 224) > ANTES_FOLGA) return; }     // so quando sobra tempo: a procura tambem custa
    for (volta = 0; volta < 3; volta++)
    {
        Objeto *m = NULL; u16 i, qm = 0, k, v; u8 falta = 24; const u16 *d;
        for (i = 0; i < q_ant; i++)
        {
            Objeto *o = OBJP(ordem[i]); u16 q;
            if (!o->troca || o->tempo >= falta || (o->atras && circulo) || DE_GIRO(o->troca) || o->pedacos < o->ficha->pedacos) continue;
            q = quadro_que_vem(o);
            if (q == NADA || q == o->quadro || so_copia(o, q) || (*lista_de(o->ficha, q) & 255) > MONTA_TAM) continue;
            { const s16 a = antes_acha(o, q); if (a >= 0) { if (antes_t[a].uso != antes_q) antes_t[a].uso = antes_q - 1; continue; } }     // ja pintado: segura a vaga
            m = o; qm = q; falta = o->tempo;
        }
        if (!m) return;
        d = lista_de(m->ficha, qm);
        v = GET_VCOUNTER;
        if ((v < 224 ? v + 38 : v - 224) + (*d & 255) * 2 + 4 > ANTES_ATE) return;
        for (i = 0, k = NADA; i < antes_n; i++) if ((u16)(antes_q - antes_t[i].uso) > 1 || !antes_t[i].ficha) if (k == NADA || !antes_t[i].ficha || (antes_t[k].ficha && (u16)(antes_q - antes_t[i].uso) > (u16)(antes_q - antes_t[k].uso))) k = i;
        if (k == NADA) return;              // todas a caminho do video ou ja prometidas
        monta_quadro(m, d, ANTES_BUF(k));
        antes_t[k].ficha = m->ficha; antes_t[k].troca = m->troca; antes_t[k].quadro = qm; antes_t[k].uso = antes_q - 1;
    }
}

// Janela redonda do FF 90: quem esta atras do cenario (8E 00) so aparece dentro do circulo, ponto a ponto, como a janela do SNES
// (o redemoinho do portal e um quadrado de desenho; no SNES a janela o deixa redondo).
static u32 chave_recorte(const Objeto *o)
{
    const u32 c = ((u32)(u16)((o->x >> 4) - cam_x) << 16 | (u16)((o->y >> 4) - cam_y)) ^ ((u32)o->quadro << 7) ^ ((u32)circulo_x << 3) ^ ((u32)circulo_y << 11) ^ ((u32)circulo_r << 21);
    return c ? c : 1;
}

static u32 *rec_buf_de(const Objeto *o)     // vaga do objeto no recorte (REC_VAGAS de REC_POR tiles)
{
    u16 i;
    for (i = 0; i < REC_VAGAS; i++) if (rec_dono[i] == o->num + 1) return rec_buf + i * REC_POR * 8;
    for (i = 0; i < REC_VAGAS; i++)
    {
        const Objeto *d = rec_dono[i] ? OBJP(rec_dono[i] - 1) : NULL;
        // vaga livre: sem dono, ou o dono ja nao e recortado (sumiu ou saiu de tras do cenario). Antes a Marle, depois de sumir no portal,
        // segurava a vaga e o Crono nunca aparecia dentro do portal (medido: quadro nunca copiado)
        if (!d || !rec_chave[d->num] || !d->visivel || !d->atras)
        {
            if (d) rec_chave[d->num] = 0;
            rec_dono[i] = o->num + 1; return rec_buf + i * REC_POR * 8;
        }
    }
    return NULL;
}

// Copia os tiles de..de+quantos do quadro e apaga os pontos fora do circulo. Devolve ate onde foi (255 = acabou; 0 = sem vaga)
static u8 recorta(Objeto *o, u8 de, u8 quantos)
{
    const u16 *d = lista_de(o->ficha, o->quadro), *e;
    const u16 n = *d & 255, s = *d >> 8;
    const s16 X = (o->x >> 4) - cam_x - circulo_x, Y = (o->y >> 4) - cam_y - circulo_y, r = circulo_r;
    u32 *buf = rec_buf_de(o);
    u16 i, ti, ate = de + quantos > n ? n : de + quantos;
    u8 *p;
    if (!n) return 255;
    if (!buf || n > REC_POR) return 0;
    if (n > rec_max) rec_max = n;
    rec_vezes++;
    if (rec_r != r)
    {
        u16 m = r;
        for (i = 0; i <= r && i < 256; i++) { while (m && (u32)m * m + (u32)i * i > (u32)r * r) m--; rec_meia[i] = m; }
        rec_r = r;
    }
    if (o->troca)
    {
        Giro *g = giro_de(o);
        if (!de) monta_quadro(o, d, buf);
    }
    else
    {
        const u8 *a = (const u8 *)(o->ficha->tiles + ((u32)d[3 + s * 2] << 3)) + (de << 5);
        const Giro *g = giro_de(o);
        u16 k = (ate - de) << 5;
        p = (u8 *)(buf + de * 8);
        if (g) { const u8 *const t = tabela(g->mapa, 0); while (k--) *p++ = t[*a++]; }
        else memcpy(p, a, k);
    }
    p = (u8 *)(buf + de * 8);
    for (i = 0, ti = 0, e = d + 3; i < s && ti < ate; i++, e += 2)
    {
        const s16 px = X + (s8)(e[0] >> 8), py = Y + (s8)e[0];
        const u16 w = (e[1] >> 2 & 3) + 1, h = (e[1] & 3) + 1;
        u16 cx, ry, l;
        for (cx = 0; cx < w; cx++)
            for (ry = 0; ry < h; ry++, ti++)
            {
                if (ti < de || ti >= ate) continue;
                for (l = 0; l < 8; l++, p += 4)
                {
                    const s16 dy = py + ry * 8 + l, x0 = px + cx * 8;
                    s16 a0, a1;
                    if (dy < -r || dy > r) { *(u32 *)p = 0; continue; }
                    a0 = -rec_meia[abs(dy)] - x0; a1 = rec_meia[abs(dy)] - x0;     // colunas do tile dentro do circulo
                    if (a1 < 0 || a0 > 7) { *(u32 *)p = 0; continue; }
                    if (a0 <= 0 && a1 >= 7) continue;
                    if (a0 < 0) a0 = 0;
                    if (a1 > 7) a1 = 7;
                    *(u32 *)p &= (0xFFFFFFFFUL >> (a0 << 2)) & (0xFFFFFFFFUL << ((7 - a1) << 2));     // ponto da esquerda nos 4 bits de cima
                }
            }
    }
    poe_copia(buf + de * 8, (o->tile + de) * 32, (ate - de) * 16);
    rec_usado += ate - de;
    return ate >= n ? 255 : ate;
}

// O redemoinho do portal: dois desenhos de 30 tiles cujas cores giram a cada 2 a 6 quadros (88 20/30). Trocar as cores deles de uma vez nao cabe no quadro (medido):
// vai um desenho por quadro, e os dois so aparecem juntos. A cor 15 e o fundo escuro da janela redonda (ferramentas/portal.py), que o desenho da ROM nao usa.
// rec_fase: 0x80 = as cores giraram, 1 = falta pintar neste giro, 2 = pintada, espera a outra metade.
static void portal_mostra(void)             // as duas metades prontas: vao juntas para a memoria de video
{
    Objeto *p = obj; u8 k; const u16 *d;
    for (k = 0; k < n_obj; k++, p++) if (rec_fase[k] & 1 && p->visivel && p->ficha && p->atras && PORTAL(p)) return;
    for (k = 0, p = obj; k < n_obj; k++, p++) if (rec_fase[k] & 2)
    {
        rec_fase[k] &= 0x80;
        if (p->visivel && p->ficha) { d = lista_de(p->ficha, p->quadro); poe_copia(rec_buf_de(p), p->tile * 32, (*d & 255) * 16); }
    }
    portal_de = FALSE; fase_ok++;
}
static void portal_quadro(Objeto *o)
{
    const u16 *d = lista_de(o->ficha, o->quadro), *q = d + 3 + (*d >> 8) * 2;
    const u16 n = *d & 255; const u32 c = (u32)o->quadro << 1 | 1; const bool nova = rec_chave[o->num] != c;
    u8 *const f = &rec_fase[o->num]; Giro *g; u32 *buf; u16 i, e, qi; u8 k;
    if (nova || o->carregado & 0x8000) *f |= 0x80;
    o->carregado = o->quadro;
    if (!nova && portal_de && *f & 2)       // a outra metade nao foi desenhada por dois quadros (fora da tela): mostra so esta
    {
        if (!(*f & 4)) *f |= 4; else { for (k = 0; k < n_obj; k++) rec_fase[k] &= 0xFE; portal_mostra(); }
        return;
    }
    if (!nova && (fase_feita || !(portal_de ? *f & 1 : *f & 0x80))) return;
    if (!(g = pega_giro(o)) || !(buf = rec_buf_de(o)) || !n || n > REC_POR) return;
    if (!portal_de)                         // comeca um giro: a tabela de agora vale para as duas metades
    {
        monta_tabela(o, g); g->mapa[15] = mais_perto(o, 0); for (k = 13; k < 15; k++) if (!g->mapa[k]) g->mapa[k] = g->mapa[15]; tabela_solta(g->mapa); portal_de = TRUE;
        for (k = 0; k < n_obj; k++) if (PORTAL(OBJP(k)) && OBJP(k)->atras) rec_fase[k] = 1;
    }
    for (e = 0, qi = 0, i = 0; i < n; qi++) { e |= q[qi]; i += 1 + (q[qi] >> 13); }
    pinta_pecas(tiles_de(o->ficha), q, n, buf, tabela(g->mapa, 0), e & 0x800 ? tabela(g->mapa, 1) : NULL);
    *f = (*f & 0x80) | 2; fase_feita = TRUE; rec_chave[o->num] = c;
    if (nova) { poe_copia(buf, o->tile * 32, n * 16); *f &= 0x80; }         // desenho novo: as pecas dele ja aparecem neste quadro
    portal_mostra();
}

#define SPRITE(i, x, y, tam, atr) do { u16 *const _s = (u16 *)&vdpSpriteCache[i]; _s[0] = (y) + 0x80; _s[1] = (tam) << 8 | ((i) + 1); _s[2] = (atr); _s[3] = (x) + 0x80; } while (0)

extern bool gente_baixa, c3_baixa(s16 x, s16 y, bool inimigo);
// A prioridade dos tiles escolhe entre cor normal e sombra (o dobro de tons escuros). Por isso os personagens ficam
// sempre por cima, e o que deve passar na frente deles (mesa, corrimao) e redesenhado como sprite, com o mesmo tile.

static NO_INLINE u16 mostra_celulas(u16 n, const u16 *c, const u16 *w, u16 i, s16 ox, s16 oy)     // as celulas guardadas, recortadas na tela
{
    const u16 pri = gente_baixa ? 0x7FFF : 0xFFFF;
    u16 *s = (u16 *)&vdpSpriteCache[n];
    const s16 ax = 0x80 - ox, ay = 0x80 - 1 - oy;               // SPRITE() com o ponteiro andando: roda para toda gente, todo quadro
    for (; i--; c++, w++)
    {
        const u16 v = *c, sx = ((v & 127) << 3) + ax, sy = ((v >> 4) & 0xFF8) + ay;
        if ((u16)(sx - 0x80 + 7) >= 263 || (u16)(sy - 0x80 + 7) >= 219) continue;
        if (n >= 60) break;
        *s++ = sy; *s++ = SPRITE_SIZE(1, 1) << 8 | ++n; *s++ = *w & pri; *s++ = sx;
    }
    return n;
}

// Lista feita por cobre(): as celulas dos blocos inteiros (2 x 2) em volta da pessoa, com lm = COB_BLOCOS. So aparecem as que estao no quadro dela (c0 a c1, l0 a l1), que muda a cada passo;
// a lista so se refaz quando ela muda de bloco. Antes era a cada 8 pontos e a cada quadro do andar, e correndo na Feira isso levava 20 linhas de TV por imagem (29/12/2026)
#define COB_BLOCOS 0x7FFF
static NO_INLINE u16 mostra_dentro(u16 n, const Cobre *k, s16 ox, s16 oy)
{
    const u16 pri = gente_baixa ? 0x7FFF : 0xFFFF, *c = k->cel, *w = k->w, c0 = k->c0, dc = k->c1 - k->c0, l0 = k->l0 << 7, dl = (k->l1 - k->l0 + 1) << 7; u16 i = k->n;
    u16 *s = (u16 *)&vdpSpriteCache[n]; const s16 ax = 0x80 - ox, ay = 0x80 - 1 - oy;
    for (; i--; c++, w++)
    {
        const u16 v = *c, cc = v & 127; u16 sx, sy;
        if ((u16)(cc - c0) > dc || (u16)(v - l0) >= dl) continue;
        sx = (cc << 3) + ax; sy = ((v >> 4) & 0xFF8) + ay;
        if ((u16)(sx - 0x80 + 7) >= 263 || (u16)(sy - 0x80 + 7) >= 219) continue;
        if (n >= 60) break;
        *s++ = sy; *s++ = SPRITE_SIZE(1, 1) << 8 | ++n; *s++ = *w & pri; *s++ = sx;
    }
    return n;
}
static inline u16 mostra_cobre(u16 n, const Cobre *k, s16 ox, s16 oy) { return k->lm == COB_BLOCOS ? mostra_dentro(n, k, ox, oy) : mostra_celulas(n, k->cel, k->w, k->n, ox, oy); }
// Os blocos b0 a b1 da fileira y do mapa (y contado desde o alto da cena), uma vez so por fileira: metade A, metade B, quem cobre << 8 | chao
#define FILA_MAX 20                         // a tela tem 17; quem passa disso e cortado pelo mapa ou pela tela
static __attribute__((noinline)) void fila_blocos(const Rola *r, u16 y, u16 b, u16 b1, u8 rem, const u16 **d)
{
    const u16 *i = linha_mapa(r, y >> 1) + (b >> 2); const u8 *const bl = (const u8 *)r->blocos;
    s16 n = b1 - b + 1; u16 k = b & 3; if (n > FILA_MAX) n = FILA_MAX;
    const u16 **const z = d;
    while (n > 0)
    {
        const u16 *const q = fileira_de(r, *i++, y & 1);
        for (; k < 4 && n > 0; k++, n--) *d++ = (const u16 *)(bl + (u32)lugar_bloco(r, do_pedaco(r, q, k)));
        k = 0;
    }
    if (rem) { const u16 **p; for (p = z; p < d; p++, b++) { const u16 *x = area_bloco(b, y); if (x) *p = x; } }
}
// A celula (c, l) do mapa: em f, quem cobre gente (bit 0 camada A, bit 1 camada B); com rolagem, em bl o bloco e em qual a celula dele (0 a 3);
// sem rolagem, em cel a palavra da camada A (a da B esta 'fundo' adiante). E o laco mais quente de cobre()
#define COB_CELULA(f) do { \
    if (r) \
    { \
        bl = fila[(c >> 1) - b0]; cq = meio | (c & 1); \
        f = *META(r, bl) >> (cq + cq) & 3; \
    } \
    else { f = frente[j + c]; cel = mapa + j + c; } } while (0)
static u16 cob_palavra(const Rola *r, u16 h, u8 q)      // a palavra da celula q da metade h, ja com o lugar do desenho na memoria de video; 0 = vazia
{
    const u16 w = r->metades[(h >> 1 & 0x7FFC) + q];
    return w & 0x7FF ? (w & 0xF800) | LUGAR(r, w, h) : 0;
}

static __attribute__((noinline)) u16 cobre_geral(u16 n, const Objeto *o, s16 mx, s16 my, u16 canto, u16 fim)       // mx, my: posicao no mapa, em pontos
{
    const Rola *r = cena->rola;
    const s16 ox = r ? cam_x : 0, oy = r ? cam_y - (r->topo << 3) : 0, larg = r ? r->larg : 32, alt = r ? r->alt : 29;
    Cobre *k = cob_de(o->num);
    if (em_batalha && o->num >= COB_LUTA) k->n = 0xFF;
    const u8 tipo = o->cima | o->baixo << 1 | ((estado ^ areas_ver) & 15) << 2 | o->some << 6;     // areas_ver: uma copia do roteiro mudou o mapa
    if (!r) { mx -= cam_x; my -= cam_y; }   // sem rolagem o mapa e a propria tela, a partir da camera (o quarto comeca em 256, 16)
    if (o->x == k->px && o->y == k->py && NA_TELA(o) == k->pq && tipo == k->tipo && (k->n <= COB_MAX || (k->n == COB_GRANDE && grande_de(o->num)->dono == o->num))) goto mostra;     // parado: o mesmo de antes
    s16 c0 = (mx + (s8)(canto >> 8)) >> 3, c1 = (mx + (s8)(fim >> 8)) >> 3, c, l, l0, l1;
    const s16 lm = (my - (r ? r->topo << 3 : 0) - 16) >> 3;      // a celula que pega cabeca e pes segue a cabeca; o cenario aparece 1 linha acima
    if (o->cima && o->baixo) return n;
    if (c0 < 0) c0 = 0;
    if (c1 >= larg) c1 = larg - 1;
    my -= r ? r->topo << 3 : 0;
    l0 = (my + (s8)canto + 1) >> 3; l1 = (my + (s8)fim + 1) >> 3;
    if (l0 < 0) l0 = 0;
    if (l1 >= alt) l1 = alt - 1;
    if ((k->n > COB_MAX && !(k->n == COB_GRANDE && grande_de(o->num)->dono == o->num)) || k->c0 != c0 || k->c1 != c1 || k->l0 != l0 || k->l1 != l1 || k->lm != lm || k->tipo != tipo)
    {
        const u16 plano = r ? 0 : mulu(larg, alt);
        const u32 e = r ? 0 : mulu(estado, plano);
        const u8 *const frente = cena->frente + e;                  // so sem rolagem
        const u16 *const mapa = cena->mapa + (e << 1);
        const u16 *cel = 0, *bl = 0;
        const u16 *fila[FILA_MAX]; u16 ly = 0;
        const u16 fundo = plano;                    // da palavra da camada A para a da B
        const u8 rem = r && areas_on && area_perto(c0 >> 1, (l0 + r->topo) >> 1, c1 >> 1, (l1 + r->topo) >> 1), b0 = c0 >> 1, b1 = c1 >> 1;
        u8 meio = 0, cq = 0;
        k->c0 = c0; k->c1 = c1; k->l0 = l0; k->l1 = l1; k->lm = lm; k->tipo = tipo; k->n = 0;
        // as contas de linha uma vez so, antes do laco: dentro dele cada linha custava 4 multiplicacoes
        Grande *const g = !em_batalha && c1 >= c0 && l1 >= l0 && mulu(c1 - c0 + 1, l1 - l0 + 1) > COB_MAX ? grande_de(o->num) : NULL;
        u16 quantas = 0, *onde = g ? g->cel : k->cel, *qual = g ? g->w : k->w; const u16 cabem = g ? GRANDE_MAX : COB_MAX;
        if (g) g->dono = NADA;
        u16 j = 0, par = 0, impar = 0; u8 velha = TRUE;              // quais celulas das duas linhas do bloco cobrem gente
        if (!r) j = mulu(l0, larg); else ly = ((l0 + r->topo) >> 1) - 1;
        for (l = l0; l <= l1; l++, j += larg)
        {
            u16 bits = 0xFFFF;
            if (r)
            {
                if (!(l & 1) || l == l0) { velha = TRUE; ly++; }
                if (l <= lm ? o->cima : o->baixo) continue;
                if (velha)                  // fileira nova de blocos
                {
                    velha = FALSE; fila_blocos(r, ly, b0, b1, rem, fila);
                    if (!rem)
                    {
                        const u16 *const *p = fila; s16 b = b1 - b0; u16 s = 0;
                        for (par = impar = 0; b >= 0 && s < 16; b--, s += 2) { const u16 *const x = *p++; u8 q = *META(r, x); if (q) { q = (q | q >> 1) & 0x55; q |= q >> 1; par |= (u16)(q & 3) << s; impar |= (u16)(q >> 4 & 3) << s; } }
                    }
                }
            }
            const u8 tudo = o->some >> (l > lm) & 1;    // metade atras das camadas 1 e 2: todo o cenario cobre, nao so o da frente
            if (l <= lm ? o->cima : o->baixo) continue;
            if (r && !tudo && !rem)         // quais destas celulas tem algo que cobre gente (tabela do PC); perto de uma area mudada, todas
            {
                bits = (l & 1 ? impar : par) >> (c0 & 1);
                if (!bits) continue;
            }
            meio = (l & 1) << 1;
            for (c = c0; c <= c1; c++, bits >>= 1)
            {
                u8 f;
                if (!(bits & 1)) continue;
                COB_CELULA(f);
                if (tudo) f = 3;
                if (!f) continue;
                // tudo: a celula vazia (desenho 0) nao tem o que cobrir
                #define POE_COB(q) do { const u16 w = (q); if (tudo && !(w & 0x7FF)) break; \
                    if (quantas < cabem) { *onde++ = c | l << 7; *qual++ = w; } quantas++; } while (0)
                if (f & 1) POE_COB(r ? cob_palavra(r, METADE(r, bl, 0), cq) : cel[0]);
                if (f & 2) POE_COB(r ? cob_palavra(r, METADE(r, bl, 1), cq) : cel[fundo]);
            }
        }
        k->n = min(quantas, 0xFF);
        if (g && quantas <= COB_MAX) { memcpy(k->cel, g->cel, quantas << 1); memcpy(k->w, g->w, quantas << 1); }
        else if (g && quantas <= GRANDE_MAX) { g->dono = o->num; g->n = quantas; k->n = COB_GRANDE; }
        else if (quantas > COB_MAX)              // nao coube: desenha direto e refaz no proximo quadro
        {
            for (l = l0; l <= l1; l++)
            {
                const s16 sy = l * 8 - 1 - oy;
                u16 j;
                const u8 tudo = o->some >> (l > lm) & 1;
                if ((l <= lm ? o->cima : o->baixo) || sy <= -8 || sy >= 212) continue;
                j = mulu(l, larg);
                if (r) { const u16 y = (l + r->topo) >> 1; if (y != ly) fila_blocos(r, ly = y, b0, b1, rem, fila); meio = (l & 1) << 1; }
                for (c = c0; c <= c1; c++)
                {
                    const s16 sx = c * 8 - ox;
                    u8 p, f;
                    COB_CELULA(f);
                    if (tudo) f = 3;
                    if (!f || sx <= -8 || sx >= 256) continue;
                    for (p = 0; p < 2; p++)
                        if ((f >> p & 1) && n < 60)
                        {
                            const u16 w = r ? cob_palavra(r, METADE(r, bl, p), cq) : cel[p ? fundo : 0];
                            SPRITE(n, sx, sy, SPRITE_SIZE(1, 1), w); n++;
                        }
                }
            }
            return n;
        }
    }
    k->px = o->x; k->py = o->y; k->pq = NA_TELA(o);
mostra:
    if (k->n == COB_GRANDE) { const Grande *const g = grande_de(o->num); return mostra_celulas(n, g->cel, g->w, g->n, ox, oy); }
    return mostra_cobre(n, k, ox, oy);
}
// O caso comum (cena com rolagem, sem copia do roteiro por perto): so os blocos que cobrem a gente, que sao os do fim da tabela (Rola.cobre_de).
static __attribute__((noinline)) u16 cobre_junta(const Rola *r, Cobre *k, u16 c0, u16 c1, u16 l0, u16 l1)
{
    const u16 lim = r->cobre_de, b0 = c0 >> 1, quantos = (c1 >> 1) - b0 + 1; u16 y = (l0 + r->topo) >> 1, l = l0 & ~1, quantas = 0;
    const u16 *lin = r->indice + (y >> 1), col = b0 >> 2; u16 *onde = k->cel, *qual = k->w;
    for (; l <= l1; l += 2, y++)
    {
        const u16 *i = r->mapas + *lin + col, *q = fileira_de(r, *i++, y & 1);
        s16 n = quantos; u16 resta = b0 & 3;
        for (;;)
        {
            const u16 e = do_pedaco(r, q, resta);
            if (e >= lim)
            {
                const u16 *bl = (const u16 *)((const u8 *)r->blocos + (u32)lugar_bloco(r, e)); u8 f = *META(r, bl);
                if (l < l0) f &= 0xF0;
                if (l + 1 > l1) f &= 0x0F;
                if (f)
                {
                    const u16 c = (b0 + quantos - n) << 1; u8 cq;
                    if (c < c0) f &= 0xCC;
                    if (c + 1 > c1) f &= 0x33;
                    for (cq = 0; f; cq++, f >>= 2)
                    {
                        const u16 cel = (l | cq >> 1) << 7 | c | (cq & 1); u16 w;
                        if (f & 1 && (w = cob_palavra(r, METADE(r, bl, 0), cq))) { if (quantas < COB_MAX) { *onde++ = cel; *qual++ = w; } quantas++; }
                        if (f & 2 && (w = cob_palavra(r, METADE(r, bl, 1), cq))) { if (quantas < COB_MAX) { *onde++ = cel; *qual++ = w; } quantas++; }
                    }
                }
            }
            if (!--n) break;
            if (++resta == 4) { q = fileira_de(r, *i++, y & 1); resta = 0; }
        }
        if (y & 1) lin++;
    }
    return quantas;
}
static u16 cobre(u16 n, const Objeto *o, s16 mx, s16 my, u16 canto, u16 fim)
{
    const Rola *const r = cena->rola; s16 c0, c1, l0, l1, lm;
    if (o->cima && o->baixo) return n;
    if (!r || o->some || (em_batalha && o->num >= COB_LUTA) || cob_de(o->num)->n == COB_GRANDE) return cobre_geral(n, o, mx, my, canto, fim);
    Cobre *const k = cob_de(o->num); const u8 tipo = o->cima | o->baixo << 1 | ((estado ^ areas_ver) & 15) << 2;
    my -= r->topo << 3;
    c0 = (mx + (s8)(canto >> 8)) >> 3; c1 = (mx + (s8)(fim >> 8)) >> 3; if (c0 < 0) c0 = 0; if (c1 >= r->larg) c1 = r->larg - 1;
    l0 = (my + (s8)canto + 1) >> 3; l1 = (my + (s8)fim + 1) >> 3; if (l0 < 0) l0 = 0; if (l1 >= r->alt) l1 = r->alt - 1;
    lm = (my - 16) >> 3;
    if (!em_batalha)
    {                                       // o caso comum: a lista e dos blocos inteiros
        s16 a0 = l0, a1 = l1;
        if (o->cima && a0 <= lm) a0 = lm + 1;       // a metade de cima ou a de baixo fica na frente do cenario
        if (o->baixo && a1 > lm) a1 = lm;
        if (k->n <= COB_MAX && k->lm == COB_BLOCOS && k->tipo == tipo && !(((k->c0 ^ c0) | (k->c1 ^ c1) | (k->l0 ^ a0) | (k->l1 ^ a1)) & ~1)) { k->c0 = c0; k->c1 = c1; k->l0 = a0; k->l1 = a1; goto pronta; }
        if (a0 <= a1 && c0 <= c1 && !(k->n <= COB_MAX && k->lm == lm && k->c0 == c0 && k->c1 == c1 && k->l0 == l0 && k->l1 == l1 && k->tipo == tipo)
            && !(areas_on && area_perto(c0 >> 1, (a0 + r->topo) >> 1, c1 >> 1, (a1 + r->topo) >> 1)))
        {
            const u16 q = cobre_junta(r, k, c0 & ~1, c1 | 1, a0 & ~1, a1 | 1);
            if (q <= COB_MAX) { k->n = q; k->tipo = tipo; k->lm = COB_BLOCOS; k->c0 = c0; k->c1 = c1; k->l0 = a0; k->l1 = a1; goto pronta; }
            k->n = 0xFF;                    // nao couberam: so as do quadro dela, como antes
        }
    }
    if (k->n > COB_MAX || k->c0 != c0 || k->c1 != c1 || k->l0 != l0 || k->l1 != l1 || k->lm != lm || k->tipo != tipo)
    {
        const u16 topo = r->topo;
        if (areas_on && area_perto(c0 >> 1, (l0 + topo) >> 1, c1 >> 1, (l1 + topo) >> 1)) { k->n = 0xFF; return cobre_geral(n, o, mx, my + (topo << 3), canto, fim); }
        k->c0 = c0; k->c1 = c1; k->l0 = l0; k->l1 = l1; k->lm = lm; k->tipo = tipo; k->n = 0;
        if (o->cima && l0 <= lm) l0 = lm + 1;       // a metade de cima ou a de baixo fica na frente do cenario
        if (o->baixo && l1 > lm) l1 = lm;
        if (l0 <= l1 && c0 <= c1)
        {
            const u16 q = cobre_junta(r, k, c0, c1, l0, l1);
            if (q > COB_MAX) { k->n = 0xFF; return cobre_geral(n, o, mx, my + (topo << 3), canto, fim); }
            k->n = q;
        }
    }
pronta:
    k->px = o->x; k->py = o->y; k->pq = NA_TELA(o);
    return k->n ? mostra_cobre(n, k, cam_x, cam_y - (r->topo << 3)) : n;
}

static const u8 tiles_do_tam[16] = {1, 2, 3, 4, 2, 4, 6, 8, 3, 6, 9, 12, 4, 8, 12, 16};     // tiles de um sprite pelo tamanho

// Capa recortada (teste autor, 16/12/2026: o chafariz cortava a cabeca da moca da Feira com o Crono encostado nela).
// A capa sao celulas do cenario desenhadas como sprites logo antes de quem ela cobre, e por isso tapavam tambem quem vem
// depois na lista (mais acima na tela), ate onde o dono e transparente. No SNES so o ponto do dono perde para o cenario.
// Celula da capa que encosta em alguem que vem depois na lista: vira um tile novo so com os pontos em que o dono tem desenho.
static u8 masc_q;
volatile u8 masc_desliga;                             // teste: 1 = capa sem recorte (mede o custo)
static u8 masc_feitos;                      // tiles novos neste quadro (no maximo MASC_POR_QUADRO: o resto espera o proximo)
#define MASC_POR_QUADRO 3
#define MASC_LINHA 150                      // passou desta linha da TV no desenho: a capa fica inteira neste quadro
static u32 vram_linha(u16 tile, u8 y)       // 8 pontos de uma linha do tile, 4 bits cada
{
    vu32 *const ctrl = (vu32 *)VDP_CTRL_PORT;
    vu16 *const dado = (vu16 *)VDP_DATA_PORT;
    u32 v; u16 sr;
    SEM_CORTE(sr); *ctrl = VDP_READ_VRAM_ADDR((u32)tile * 32 + y * 4);
    v = (u32)*dado << 16; v |= *dado; COM_CORTE(sr);
    return v;
}
static const u8 dois_pontos[256] = {      // byte de 2 pontos -> 2 bits (1 = ponto com cor; bit 1 = o da esquerda)
#define L4(x) ((((x) >> 4) != 0) << 1 | (((x) & 15) != 0))
#define L16(h) L4(h), L4(h + 1), L4(h + 2), L4(h + 3), L4(h + 4), L4(h + 5), L4(h + 6), L4(h + 7), L4(h + 8), L4(h + 9), L4(h + 10), L4(h + 11), L4(h + 12), L4(h + 13), L4(h + 14), L4(h + 15)
    L16(0), L16(16), L16(32), L16(48), L16(64), L16(80), L16(96), L16(112), L16(128), L16(144), L16(160), L16(176), L16(192), L16(208), L16(224), L16(240)
#undef L16
#undef L4
};
static const u16 quatro_nibs[16] = {0, 0xF, 0xF0, 0xFF, 0xF00, 0xF0F, 0xFF0, 0xFFF, 0xF000, 0xF00F, 0xF0F0, 0xF0FF, 0xFF00, 0xFF0F, 0xFFF0, 0xFFFF};
static inline u8 opacos(u32 v)              // um bit por ponto com cor (bit 7 = o da esquerda)
{
    return dois_pontos[v >> 24] << 6 | dois_pontos[(u8)(v >> 16)] << 4 | dois_pontos[(u8)(v >> 8)] << 2 | dois_pontos[(u8)v];
}
static inline u32 nibs(u8 b) { return (u32)quatro_nibs[b >> 4] << 16 | quatro_nibs[b & 15]; }     // bit -> 4 bits por ponto
static u16 masc_faz(u16 w, const Objeto *o, const u16 *d, s16 sx, s16 sy, s16 x, s16 y)    // tile novo: a celula w so onde o dono tem ponto
{
    u8 m[8], k, best = 0xFF, velho = 0;
    u16 t;
    const s8 dx = sx - x, dy = sy - y;
    for (k = 0; k < MASC_N; k++)
    {
        Masc *c = &masc[k];
        if (c->w == w && c->q == NA_TELA(o) && c->dono == o->num && c->dx == dx && c->dy == dy && c->vez != 0xFF) { c->vez = masc_q; return masc_tile + k; }
        if ((u8)(masc_q - c->vez) > velho || c->vez == 0xFF) { velho = c->vez == 0xFF ? 0xFF : (u8)(masc_q - c->vez); best = k; }
    }
    if (best == 0xFF || velho < 2 || masc_feitos >= MASC_POR_QUADRO) return 0;      // quadro anterior atrasou: masc_feitos ja vem cheio      // todos em uso neste quadro ou no anterior (na tela): fica sem recorte
    masc_feitos++;
    memset(m, 0, 8);
    {
        const u16 *pc = d + 3;
        u16 s = *d >> 8, tt = o->tile;
        for (; s--; pc += 2)
        {
            const s16 px = x + (s8)(pc[0] >> 8), py = y + (s8)pc[0];
            const u16 h = (pc[1] & 3) + 1, wd = (pc[1] >> 2 & 3) + 1;
            s16 r, tc;
            if (px < sx + 8 && px + wd * 8 > sx && py < sy + 8 && py + h * 8 > sy)
                for (tc = (sx > px ? (sx - px) >> 3 : 0); tc < wd && px + tc * 8 < sx + 8; tc++)
                {
                    const s16 off = px + tc * 8 - sx;
                    for (r = 0; r < 8; r++)
                    {
                        const s16 qy = sy + r - py;
                        u8 b;
                        if (qy < 0 || qy >= h * 8) continue;
                        b = opacos(vram_linha(tt + tc * h + (qy >> 3), qy & 7));
                        m[r] |= off >= 0 ? b >> off : b << -off;
                    }
                }
            tt += tiles_do_tam[pc[1] & 15];
        }
    }
    t = masc_tile + best;
    {
        u32 lin[8];
        vu32 *const ctrl = (vu32 *)VDP_CTRL_PORT;
        vu16 *const dado = (vu16 *)VDP_DATA_PORT;
        for (k = 0; k < 8; k++)                     // a celula fica com o espelho dela: a mascara vai para o lado do tile guardado
        {
            u8 b = m[w & 0x1000 ? 7 - k : k];
            if (w & 0x800) { b = (b & 0xF0) >> 4 | (b & 0x0F) << 4; b = (b & 0xCC) >> 2 | (b & 0x33) << 2; b = (b & 0xAA) >> 1 | (b & 0x55) << 1; }
            lin[k] = vram_linha(w & 0x7FF, k) & nibs(b);
        }
        { u16 sr; SEM_CORTE(sr); *ctrl = VDP_WRITE_VRAM_ADDR((u32)t * 32); for (k = 0; k < 8; k++) { *dado = lin[k] >> 16; *dado = lin[k]; } COM_CORTE(sr); }
    }
    masc[best] = (Masc){w, NA_TELA(o), dx, dy, o->num, masc_q};
    return t;
}
static u8 tem_celula(const Cobre *k, u16 cel) { u8 j; if (k->n > COB_MAX || (k->lm == COB_BLOCOS && ((u16)((cel & 127) - k->c0) > (u16)(k->c1 - k->c0) || (u16)((cel >> 7) - k->l0) > (u16)(k->l1 - k->l0)))) return FALSE; for (j = 0; j < k->n; j++) if (k->cel[j] == cel) return TRUE; return FALSE; }
// Nenhum desenho de gente de ate 15 pedacos passa disto em volta dos pes (a montagem confere: ferramentas/cobertura.py, gente_pequena)
#define GENTE_PEQ 15
#define GENTE_LADO 27
#define GENTE_ALTO 68
#define GENTE_PE 9
static NO_INLINE void masc_capa(u16 c0, u16 c1, const Objeto *o, const u16 *d, s16 x, s16 y, u16 i, u16 q, const u8 *ordem, s16 ox, s16 oy)
{
    enum { PERTO = 20 };                    // encostados na mesma capa ao mesmo tempo. Com MAX_OBJ eram 576 bytes de pilha no ponto mais fundo do programa, e ela pisava no fim da memoria (329)
    u8 perto[PERTO], np = 0;
    s16 px0[PERTO], px1[PERTO], py0[PERTO], py1[PERTO];
    u16 c, j;
    if (c0 == c1 || masc_desliga == 1) return;
    { const u16 v = GET_VCOUNTER; if (v >= MASC_LINHA && v < 224) return; }      // o quadro ja vai tarde: sem recorte, para nao atrasar (o SNES nunca atrasa aqui)
    {                                       // so quem vem depois e encosta no dono (a capa fica no quadro do dono, 8 pontos de folga)
        const s16 x0 = x + (s8)(d[1] >> 8) - 8, x1 = x + (s8)(d[2] >> 8) + 8, y0 = y + (s8)d[1] - 8, y1 = y + (s8)d[2] + 8;
        for (j = i + 1; j < q; j++)
        {
            const Objeto *b = OBJP(ordem[j]);
            const u16 *e;
            s16 bx, by;
            if (b->carregado == 0xFFFF) continue;
            bx = (b->x >> 4) - cam_x; by = (b->y >> 4) - cam_y;
            if (b->pedacos <= GENTE_PEQ && (bx + GENTE_LADO < x0 || bx - GENTE_LADO > x1 || by + GENTE_PE < y0 || by - GENTE_ALTO > y1)) continue;      // longe: nem abre o banco do desenho dele
            e = lista_de(b->ficha, NA_TELA(b));
            if (bx + (s8)(e[2] >> 8) < x0 || bx + (s8)(e[1] >> 8) > x1 || by + (s8)e[2] < y0 || by + (s8)e[1] > y1) continue;
            px0[np] = bx + (s8)(e[1] >> 8) - 8; px1[np] = bx + (s8)(e[2] >> 8); py0[np] = by + (s8)e[1] - 8; py1[np] = by + (s8)e[2];
            perto[np++] = ordem[j]; if (np == PERTO) break;
        }
    }
    tiles_de(o->ficha);                     // as listas dos outros abriram o banco deles: a do dono (d) continua a ser lida, aqui e em poe_pecas
    if (!np || masc_desliga == 2) return;
    for (c = c0; c < c1; c++)
    {
        u16 *const sp = (u16 *)&vdpSpriteCache[c];
        const s16 sx = (s16)(sp[3] & 0x1FF) - 0x80, sy = (s16)(sp[0] & 0x3FF) - 0x80;
        u16 cel;
        u16 t;
        u8 acha = 0;
        cel = (u16)((sx + ox) >> 3) | (u16)((sy + 1 + oy) >> 3) << 7;
        for (j = 0; j < np && !acha; j++)           // alguem que vem depois na lista encosta nesta celula e nao fica atras dela tambem?
            if (sx > px0[j] && sx <= px1[j] && sy > py0[j] && sy <= py1[j] && !tem_celula(cob_de(perto[j]), cel)) acha = 1;    // (se a celula ja cobre o outro, o SNES tambem o esconde ali)
        if (!acha || masc_desliga == 3) continue;
        if (!masc_tile)
        {
            u16 m = aloca_tiles(MASC_N);
            if (m == 0xFFFF) m = cede_lugar(MASC_N);
            if (m == 0xFFFF) return;
            masc_tile = m; memset(masc, 0xFF, sizeof(Masc) * MASC_N);
        }
        if ((t = masc_faz(sp[2], o, d, sx, sy, x, y))) sp[2] = (sp[2] & 0xF800) | t;
    }
}

// As pecas de um desenho na lista do video. Fora de desenha_objetos e com ponteiros que andam: e o laco que roda para toda gente, todo quadro (medido: metade do tempo)
bool gente_baixa;                           // quem esta sendo desenhado fica atras do efeito de tela de um golpe, que esta no plano da frente (camada3.c)
extern u16 pecas_poe(u32 s, u32 x, u32 y, u32 atr, u32 n, u16 *para, const u16 *d);     // gente.s
static inline u16 poe_pecas(u16 n, const u16 *d, u16 s, s16 x, s16 y, u16 atr)
{
    if (gente_baixa) atr &= 0x7FFF;
    if (n + s > 63) s = n < 63 ? 63 - n : 0;
    n = pecas_poe(s, (u16)(x + 0x80), (u16)(y + 0x80), atr, n, (u16 *)&vdpSpriteCache[n], d);
    asm volatile("" : : : "memory");
    return n;
}

// Quem esta escondido (8E 0x) mas vem antes na lista de sprites apaga os de tras, e ali se ve o cenario: o cobertor das camas, a boca dos pocos da 311 [CERTO: SNES].
// O cenario por baixo da mascara vai por cima deles, uma vez por quadro; a conta das celulas fica guardada no lugar da propria mascara, que ninguem mais usa.
typedef struct { s16 x, y; u16 z; u8 num, i; } Tapa;
static Tapa *mascs; static u8 n_mascs;                  // a lista mora na pilha do desenha_objetos: na memoria fixa nao ha 8 bytes livres
#define QUINA(w, v) ((u16)((s8)((w) >> 8) + (v)) << 8 | (u8)((s8)(w) + (v)))
static u16 lista_z(const Objeto *b) { return (b->lista & 8 ? 0xC000 : b->lista & 4 ? 0x4000 : 0x8000) | (((((u16)b->y >> 4) - cam_y) & 0xFC) << 4); }
static NO_INLINE u16 tapa_mascara(u16 n, const Objeto *o)
{
    Tapa *q = mascs; u8 i; const s16 ox = o->x - (28 << 4), oy = o->y - (40 << 4);
    for (i = n_mascs; i; i--, q++) if ((u16)(q->x - ox) <= 56 << 4 && (u16)(q->y - oy) <= 80 << 4 && q->i != NADA)
    {
        const u16 zo = lista_z(o), *d; const Objeto *m; Objeto g;
        if (q->z < zo || (q->z == zo && q->num < o->num)) continue;
        m = OBJP(q->i); q->i = NADA;
        d = lista_de(m->ficha, m->quadro); g = *m; g.some = 3; g.cima = g.baixo = 0;
        n = cobre_geral(n, &g, m->x >> 4, m->y >> 4, QUINA(d[1], 4), QUINA(d[2], -4));       // a celula conta se o meio dela esta dentro da mascara
    }
    return n;
}
static inline bool tem_mascara(const Objeto *o)
{
    const Tapa *q = mascs; u8 i;
    for (i = n_mascs; i; i--, q++) if ((u16)(q->x - o->x + (28 << 4)) <= 56 << 4 && (u16)(q->y - o->y + (40 << 4)) <= 80 << 4 && q->i != NADA) return TRUE;
    return FALSE;
}
static void acha_mascaras(Tapa *onde)
{
    u8 i; n_mascs = 0; mascs = onde;
    if (!ha_atras || em_batalha || circulo || circulo_vai) return;
    for (i = 0; i < n_obj && n_mascs < 8; i++) { const Objeto *const o = OBJP(i); if (o->atras && o->visivel && o->tipo < T_SEM_IMAGEM && o->ficha && PERTO(o)) { Tapa *const q = &mascs[n_mascs++]; q->x = o->x; q->y = o->y; q->z = lista_z(o); q->num = o->num; q->i = i; } }
}

// A gente desta tela, ja em ordem, na lista do video. Fora de desenha_objetos: la faltavam registradores, e cada pessoa parada custava mais de 2 linhas de TV por quadro
static NO_INLINE u16 cobre_refaz(u16 n, const Objeto *o, const u16 *d) { return cobre(n, o, o->x >> 4, o->y >> 4, d[1], d[2]); }
typedef struct { const Objeto *const *lo, *const *fim; VDPSprite *sprites; const Cobre *cob; u16 cx, cy, n; u8 tipo, banco; } Gente;
extern void gente_comum(Gente *g);          // gente.s
#define LUGAR_E(t, c, n) _Static_assert(__builtin_offsetof(t, c) == n, "gente.s tem este numero")
LUGAR_E(Objeto, x, 0); LUGAR_E(Objeto, y, 2); LUGAR_E(Objeto, num, 14); LUGAR_E(Objeto, cima, 39); LUGAR_E(Objeto, baixo, 40); LUGAR_E(Objeto, ficha, 60); LUGAR_E(Objeto, pal, 68); LUGAR_E(Objeto, tile, 72); LUGAR_E(Objeto, carregado, 76); LUGAR_E(Objeto, some, 85);
LUGAR_E(Cobre, px, 0); LUGAR_E(Cobre, py, 2); LUGAR_E(Cobre, pq, 4); LUGAR_E(Cobre, tipo, 16); LUGAR_E(Cobre, n, 17); _Static_assert(sizeof(Cobre) == 146, "gente.s tem este numero");
LUGAR_E(Ficha, quadros, 4); LUGAR_E(Ficha, dados, 8); LUGAR_E(Ficha, banco, 24);
LUGAR_E(Gente, lo, 0); LUGAR_E(Gente, fim, 4); LUGAR_E(Gente, sprites, 8); LUGAR_E(Gente, cob, 12); LUGAR_E(Gente, cx, 16); LUGAR_E(Gente, cy, 18); LUGAR_E(Gente, n, 20); LUGAR_E(Gente, tipo, 22); LUGAR_E(Gente, banco, 23);
static NO_INLINE u16 poe_gente(u16 n, const Objeto *const *lo, const u16 q)
{
    static const u16 atr_linha[4] = {0x8000, 0xA000, 0xC000, 0xE000};
    const Objeto *const *const de = lo, *const *const fim = lo + q;
    const s16 ox = cena->rola ? cam_x : 0, oy = cena->rola ? cam_y - (cena->rola->topo << 3) : 0;
    const u16 cx = cam_x + abalo_x, cy = cam_y + abalo_y; const u8 desenho = ((estado ^ areas_ver) & 15) << 2; const bool luta = em_batalha;
    const Cobre *const cb = cob;
    Tapa mascs_[8]; acha_mascaras(mascs_);
    const bool raro = luta || n_mascs || circulo;
    marca(6); gente_baixa = FALSE;
    Gente g; u8 aberto = NADA;
    g.fim = fim; g.sprites = vdpSpriteCache; g.cob = cb; g.cx = cx; g.cy = cy; g.tipo = desenho; g.banco = NADA;
    for (; lo < fim; lo++)
    {
        if (pendente) copia_se_der(10);
        if (!raro)                          // quem esta parado e sem nada por cima (quase todos) vai em maquina; aqui, um de cada vez, o resto
        {
            g.lo = lo; g.n = n; g.banco = aberto != NADA && SYS_getBank(4) == banco_fisico[aberto] ? aberto : NADA;
            gente_comum(&g); asm volatile("" : : : "memory");
            lo = g.lo; n = g.n; if (lo >= fim || n > 62) return n;
            if ((*lo)->ficha->banco) aberto = (*lo)->ficha->banco;
        }
        const Objeto *const o = *lo; const Ficha *f; const Cobre *k; const u16 *d; u16 x, y, qd, n_capa; u8 t;
        x = ((s16)o->x >> 4) - cx; if ((u16)(x + 64) > 384) continue;
        y = ((s16)o->y >> 4) - cy; if ((u16)(y + 16) > 316 || (qd = o->carregado) == 0xFFFF) continue;
        n_capa = n; k = &cb[o->num];
        if (raro)
        {
            if (luta) { gente_baixa = c3_baixa(x, y, o->tipo == T_INIMIGO); k = cob_de(o->num); }
            if (n_mascs && tem_mascara(o)) n_capa = n = tapa_mascara(n, o);      // antes: ela abre o banco do desenho da mascara
        }
        f = o->ficha; qd &= 0x7FFF;
        d = lista_de(f, qd);
        marca(8);
        t = desenho; if (o->cima) t |= 1; if (o->baixo) t |= 2; if (o->some) t |= o->some << 6;
        // parado: mostra o que ja tinha (a chamada custa mais que a conta)
        if (raro && o->atras && circulo) ;  // dentro do circulo do portal o SNES esconde o cenario (janela): nada do cenario por cima
        else if (*(const u32 *)&o->x == *(const u32 *)&k->px && qd == k->pq && t == k->tipo && k->n <= COB_MAX && !(luta && o->num >= COB_LUTA)) { if (k->n) n = mostra_cobre(n, k, ox, oy); }
        else n = cobre_refaz(n, o, d);
        marca(9);
        if (n != n_capa) masc_capa(n_capa, n, o, d, x, y, lo - de, q, ordem, ox, oy);
        if (n > 62) return n;
        n = poe_pecas(n, d + 3, *(const u8 *)d, x, y, atr_linha[linha_de((Objeto *)o) & 3] | o->tile);
        if (n > 62) return n;
    }
    return n;
}

typedef struct { const u8 *perto; u8 *visto, *ordem; const Objeto **lo; u32 *chave; const u32 *rec; u16 n_perto, q, cam16; u8 lider, seg; } Arruma;      // gente.s
LUGAR_E(Arruma, perto, 0); LUGAR_E(Arruma, visto, 4); LUGAR_E(Arruma, ordem, 8); LUGAR_E(Arruma, lo, 12); LUGAR_E(Arruma, chave, 16); LUGAR_E(Arruma, rec, 20); LUGAR_E(Arruma, n_perto, 24); LUGAR_E(Arruma, q, 26); LUGAR_E(Arruma, cam16, 28); LUGAR_E(Arruma, lider, 30); LUGAR_E(Arruma, seg, 31);
LUGAR_E(Objeto, tipo, 6); LUGAR_E(Objeto, visivel, 7); LUGAR_E(Objeto, dir, 8); LUGAR_E(Objeto, chave_q, 10); LUGAR_E(Objeto, falta, 16); LUGAR_E(Objeto, atraso, 18); LUGAR_E(Objeto, conta, 19); LUGAR_E(Objeto, dorme, 20); LUGAR_E(Objeto, anim, 28); LUGAR_E(Objeto, tempo, 30); LUGAR_E(Objeto, vezes, 33);
LUGAR_E(Objeto, pedacos, 69); LUGAR_E(Objeto, quadro, 74); LUGAR_E(Objeto, atras, 78); LUGAR_E(Objeto, lista, 79); LUGAR_E(Objeto, pulo, 80); LUGAR_E(Objeto, na_tela, 84); LUGAR_E(Ficha, pedacos, 22); _Static_assert(sizeof(Objeto) == 88 && T_SEM_IMAGEM == 7 && T_FORA == 0x80, "gente.s tem estes numeros");
// Numa funcao a parte: as chaves (260 bytes) saem da pilha antes de poe_gente, que e de onde ela desce mais
static NO_INLINE bool arruma_em_maquina(const Objeto **lo)
{
    extern u16 arruma_comum(Arruma *a); u32 chaves[MAX_OBJ + 1]; Arruma a; bool muda;
    a.perto = perto_lista; a.visto = visto; a.ordem = ordem; a.lo = lo; a.chave = chaves; a.rec = rec_chave; a.n_perto = n_perto; a.q = q_ant; a.cam16 = (u16)cam_y << 4; a.lider = lider; a.seg = seguidor[0];
    muda = arruma_comum(&a); asm volatile("" : : : "memory"); q_ant = a.q; perto_vale = FALSE; return muda;
}
u16 desenha_objetos(u16 n)
{
    const Objeto *lo[MAX_OBJ];              // os desta tela, ja em ordem
    static u8 vez;
    u16 i, j, k, q = 0, feitos = 0, palavras = 0;
    const u16 antes = (DMA_getQueueTransferSize() >> 1) + cen_palavras; u16 fila = antes;
    const Objeto *o = obj;
    bool muda = FALSE;                      // alguem com desenho novo para copiar?
    if (!em_batalha && perto_vale && !ha_atras && (u16)(cam_x - perto_cx + 16) <= 32 && (u16)(cam_y - perto_cy + 16) <= 32)
    {                                       // o caso comum, em maquina (gente.s): a mesma conta do C mais abaixo
        muda = arruma_em_maquina(lo); q = q_ant;
        goto pronta;
    }
    // na luta (as regras dividem o quadro com o desenho) a ordem se refaz um quadro sim, um nao; no outro so saem os que sumiram
    if (em_batalha && q_ant && vtimer & 1)
    {
        for (j = 0; j < q_ant; j++)
        {
            const Objeto *b = OBJP(k = ordem[j]);
            if (k < n_obj && b->tipo < T_SEM_IMAGEM && b->visivel && b->ficha) ordem[q++] = k; else visto[k] = 0;
        }
        q_ant = q;
    }
    else
    {                                       // de baixo para cima, em faixas de 4 pontos (o resto da regra vem mais abaixo).
        u8 novos[MAX_OBJ], nn = 0;          // Parte da ordem do quadro anterior (quase sempre ja certa): a arrumacao fica barata
        union { u32 l; u16 w[2]; } chave[MAX_OBJ];
        static const u16 no_alto[4] = {0, 0x4000, 0x8000, 0xC000};      // << 14, sem 14 deslocamentos por objeto
        if (perto_vale && (u16)(cam_x - perto_cx + 16) <= 32 && (u16)(cam_y - perto_cy + 16) <= 32)
        {
            const u8 *p = perto_lista;
            for (i = n_perto; i--; )
            {
                k = *p++;
                if (ha_atras && OBJP(k)->atras && ESCONDIDO(OBJP(k))) continue;
                if (!visto[k]) novos[nn++] = k;
                visto[k] = 2;
            }
        }
        else for (i = 0; i < n_obj; i++, o++)
            if (o->tipo < T_SEM_IMAGEM && o->visivel && o->ficha && PERTO(o) && !ESCONDIDO(o)) { if (!visto[i]) novos[nn++] = i; visto[i] = 2; }
            else visto[i] = 0;
        for (j = 0; j < q_ant; j++) { u8 *const v = &visto[k = ordem[j]]; if (*v == 2) { *v = 1; ordem[q++] = k; } else *v = 0; }
        perto_vale = FALSE;
        for (j = 0; j < nn; j++) if (visto[k = novos[j]] == 2)
        {
            visto[k] = 1; ordem[q++] = k;
        }
        const u16 cam16 = (u16)cam_y << 4;
        u8 posto[MAX_OBJ];                  // na luta, a ordem de entrada na lista: inimigos pela vaga, depois os tres do grupo
        if (em_batalha) { memset(posto, 0, sizeof(posto)); for (i = 3; i < 14; i++) { const u8 v = i < 11 ? i : i - 11; k = quem_luta[v].obj; if (k < MAX_OBJ) posto[k] = i; } }
        for (i = 0; i < q; i++)             // chave unica: lista, faixa de 4 pontos na tela, ordem de entrada e numero (C0:A9CD;
        {
            // quem esta atras do cenario (8E 00, so aparece no circulo do portal) fica atras dos outros desenhos: o brilho do pingente
            // (objetos 15-20 da cena 8) passa na frente da Marle e do Crono, como no SNES (teste autor, 15/12/2026)
            // 8E bits 2-3 (C0:B334): o SNES monta tres listas de sprites, a do 8 na frente, a comum e a do 4 atras; o brilho do pingente
            // (objeto 15, 8E 3B) fica na frente da Marle (8E 33) mesmo estando mais acima [CERTO, OAM do SNES no quadro 1900 de out/snes_tp]
            const u8 m = ordem[i]; const Objeto *b = OBJP(m);
            union { u32 l; u16 w[2]; } c; c.w[0] = (*(const u16 *)&b->atras ? no_alto[b->atras ? 0 : b->lista & 8 ? 3 : b->lista & 4 ? 1 : 2] : 0x8000) | (((u16)b->y - cam16) & 0xFC0) | (em_batalha ? posto[m] : m == lider ? 2 : m == seguidor[0]); c.w[1] = m;
            for (j = i; j && chave[j - 1].l < c.l; j--) { chave[j].l = chave[j - 1].l; ordem[j] = ordem[j - 1]; }
            chave[j].l = c.l; ordem[j] = m;
        }
        q_ant = q;
    }
    for (i = 0; i < q; i++) { const Objeto *const b = lo[i] = OBJP(ordem[i]); if (b->carregado != b->quadro || b->pedacos < b->ficha->pedacos || rec_chave[b->num]) muda = TRUE; }
pronta:
    if (pendente) copia_se_der(8);
    rec_usado = 0; fase_feita = FALSE; masc_q++; antes_q++; antes_ok = TRUE;
    { static u16 atr0; masc_feitos = atrasos != atr0 ? MASC_POR_QUADRO : 0; atr0 = atrasos; }     // o quadro anterior atrasou: so os recortes ja feitos
    if (++vez >= q) vez = 0;
    const bool luz = luz_ha(), direto = !luz && !circulo;
    // Quem o jogador leva (o lider e os dois que o seguem) troca de pose primeiro; os outros, em rodizio, no que sobra. Antes entravam todos no mesmo rodizio, e no meio de muita gente a perna do
    // Crono esperava ate 37 imagens pela vez, com o corpo andando: parecia que ele deslizava [CERTO: medido na cena 5, 29/12/2026]
    u8 grupo[3], n_grupo = 0;
    if (muda && !em_batalha && !circulo) for (i = 0; i < q && n_grupo < 3; i++) { const u8 m = ordem[i]; if (m == lider) { grupo[n_grupo++] = grupo[0]; grupo[0] = i; } else if (m == seguidor[0] || m == seguidor[1]) grupo[n_grupo++] = i; }
    if (muda || !direto) for (i = 0, k = n_grupo ? grupo[0] : vez; i < q + n_grupo; i++, k = i < n_grupo ? grupo[i] : i == n_grupo ? vez : k + 1 < q ? k + 1 : 0)
    {
        Objeto *o = (Objeto *)lo[k];
        const u16 *d;
        if (o->carregado == o->quadro && direto && !rec_chave[o->num] && o->pedacos >= o->ficha->pedacos) continue;      // o caso comum: o desenho certo ja esta la
        if (o->pedacos < o->ficha->pedacos)     // sem lugar na memoria de video: toma o de quem esta fora da tela
        {
            const u16 t = cede_lugar(o->ficha->pedacos);
            o->carregado = 0xFFFF; rec_chave[o->num] = 0;
            if (t == 0xFFFF) { o->pedacos = 0; continue; }
            o->tile = t; o->pedacos = o->ficha->pedacos;
        }
        if (luz) luz_ve(o);
        if (o->atras && circulo && PORTAL(o)) { portal_quadro(o); continue; }
        if (o->atras && circulo && !sem_recorte)
        {
            const u32 c = chave_recorte(o);
            u8 *f = &rec_feito[o->num];
            if (rec_adia[o->num] && !--rec_adia[o->num]) rec_chave[o->num] = 0;
            if (c != rec_chave[o->num])     // mudou o lugar, o quadro ou o circulo: tudo de uma vez
            {
                if ((*f = recorta(o, 0, 255))) { rec_chave[o->num] = c; o->carregado = o->quadro; }
            }
            else if (o->carregado != o->quadro) o->carregado = o->quadro;
            // 0xFFFF: so as cores giraram (88). Refazer o recorte a cada giro atrasa o quadro nesta cena (medido, mesmo 12 tiles por tela):
            // o redemoinho fica com as cores paradas, como ja estava antes do recorte (o quadro dele tem 31 tiles e nao passava pela troca de cores)
            continue;
        }
        if (rec_chave[o->num]) { rec_chave[o->num] = 0; o->carregado = 0xFFFF; }      // tinha ido recortado: copia de novo inteiro
        if (o->carregado == o->quadro) continue;
        if (feitos == MONTA_MAX || (feitos && TARDE(150))) break;
        if (pendente) copia_se_der(16);
        d = lista_de(o->ficha, o->quadro);
        const u8 blocos = (*d & 255) > 2 * MONTA_TAM ? 3 : (*d & 255) > MONTA_TAM ? 2 : 1;       // desenho grande (chefes) ocupa mais de um lugar seguido
        if (feitos + blocos > MONTA_MAX) break;
        fila += (*d & 255) << 4;
        if (fila > FILA_MAX && (feitos || palavras || antes > 1000)) break;     // fica para o quadro seguinte
        if (o->troca)                       // a troca de cor custa quase 2 linhas de TV por desenho: o que nao cabe neste quadro fica para o proximo, ate 4 vezes
        {
            const s16 a = antes_acha(o, o->quadro);
            const u16 v = GET_VCOUNTER, g = (v < 224 ? v + 38 : v - 224) + (*d & 255) * 2;
            if (a >= 0)                     // ja pintado num quadro folgado
            {
                if (*d & 255) poe_copia(ANTES_BUF(a), o->tile * 32, (*d & 255) << 4);
                antes_t[a].uso = antes_q; o->carregado = o->quadro; espera_q[o->num & 7] = 0; PAL_CHEGA(o)
                continue;
            }
            const Giro *const br = em_batalha ? giro_de(o) : NULL;       // o branco do alvo dura 3 quadros no SNES: espera um so
            if (g > PINTA_ATE && i >= n_grupo && !leve_modo && espera_q[o->num & 7] < (br && E_MAT(br) ? 1 : ESPERA_Q)) { espera_q[o->num & 7]++; if (feitos || palavras) break; continue; }
            espera_q[o->num & 7] = 0;
        }
        if (!o->troca)                      // quadro que ja vem pronto do cartucho
        {
            const u16 n = (*d & 255) << 4;
            const Giro *g = (*d & 255) <= MONTA_TAM * MONTA_MAX ? giro_de(o) : NULL;
            if (g && n)          // com as cores trocadas pelo roteiro: passa pela tabela
            {
                const u8 *a = (const u8 *)(o->ficha->tiles + ((u32)d[3 + (*d >> 8) * 2] << 3));
                u8 *p = (u8 *)monta[feitos]; const u8 *const t = tabela(g->mapa, 0);
                u16 k = n << 1;
                while (k--) *p++ = t[*a++];
                poe_copia(monta[feitos], o->tile * 32, n);
                feitos += blocos; o->carregado = o->quadro;
                continue;
            }
            if (palavras && palavras + n > PRONTAS_MAX) break;        // um maior que o limite vai sozinho: antes nunca ia, e o Gato e os chefes grandes ficavam invisiveis
            if (n) poe_copia((void *)(o->ficha->tiles + ((u32)d[3 + (*d >> 8) * 2] << 3)), o->tile * 32, n);
            palavras += n; o->carregado = o->quadro;
            continue;
        }
        if (*d & 255)
        {
            u32 *para = monta[feitos];
            if ((*d & 255) > MONTA_TAM * MONTA_MAX)     // chefes gigantes (figuras 119 e 145, 80 e 90 desenhos): nao cabem na montagem e estragavam a memoria; vao no lugar dos quadros pintados antes
            {
                u16 k;
                for (k = 0; k < ANTES && antes_t[k].uso != antes_q; k++);
                if (k < ANTES) break;                   // um deles ainda vai para o video neste quadro
                for (k = 0; k < ANTES; k++) { antes_t[k].ficha = o->ficha; antes_t[k].quadro = 0xFFFF; antes_t[k].uso = antes_q; }
                para = ANTES_BUF(0);
            }
            monta_quadro(o, d, para);
            poe_copia(para, o->tile * 32, (*d & 255) * 16);
            feitos += blocos;
        }
        o->carregado = o->quadro; PAL_CHEGA(o)
    }
    if (pendente) copia_se_der(16);
    return poe_gente(n, lo, q);
}
u16 objeto_copia(u16 n, const Objeto *o, s16 x, s16 y)      // o desenho de agora do objeto noutro ponto da tela (o rastro dos golpes)
{
    const u16 *d;
    if (!o->ficha || o->carregado == 0xFFFF || x < -64 || x > 320 || y < -16 || y > 300) return n;
    gente_baixa = FALSE; d = lista_de(o->ficha, NA_TELA(o)); return poe_pecas(n, d + 3, *d >> 8, x, y, TILE_ATTR_FULL(linha_de(o), 1, 0, 0, o->tile));
}

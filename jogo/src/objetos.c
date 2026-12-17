// Objetos da cena: carga, movimento, colisao, animacao e desenho. As regras vem da ROM original (rotinas em C0).
#include "jogo.h"
#ifdef MEDE
void marca(u8 k);
#else
#define marca(k)
#endif

Objeto obj[MAX_OBJ];
u8 n_obj, lider, explora, encostado;
u8 grupo[3] = {0, NADA, NADA}, seguidor[2] = {NADA, NADA}, reserva[6] = {NADA, NADA, NADA, NADA, NADA, NADA};   // reserva: 7E2983..2988  // herois no grupo (PT1 a PT3) e os objetos de quem vem atras
u8 hist_ab, hist_ac, hist_ad, lider_andou;
static s16 hist_x[128], hist_y[128];
static u8 hist_dir[128], hist_an[128];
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
// mapa em branco (lixo na caixa da 198) e os desenhos que se mexem (out/md_vazio.py) [CERTO]
static u16 sobra_de[3];
static const u16 sobra_ate[3] = {TILE_MEXE + 128, 0xE000 / 32, 0x10000 / 32};
static u16 tile_efeito = 0xFFFF;            // parte 12: vaga dos efeitos das tecnicas (batalha.c), uma por cena
u16 objetos_tile_efeito(u16 n)              // 0xFFFF = nao cabe nas vagas que sobram
{
    u8 k;
    if (tile_efeito != 0xFFFF) return tile_efeito;
    if (tile_livre + n <= VAZIO / 32) { tile_efeito = tile_livre; tile_livre += n; return tile_efeito; }
    for (k = 0; k < 3; k++) if (sobra_de[k] + n <= sobra_ate[k]) { tile_efeito = sobra_de[k]; sobra_de[k] += n; return tile_efeito; }
    return 0xFFFF;
}
static u16 aloca_tiles(u16 n)
{
    u8 k;
    u16 t;
    if (tile_livre + n <= VAZIO / 32) { t = tile_livre; tile_livre += n; return t; }
    for (k = 0; k < 3; k++)
        if (sobra_de[k] + n <= sobra_ate[k]) { t = sobra_de[k]; sobra_de[k] += n; return t; }
    t = tile_livre; tile_livre += n; return t;      // nao cabe: como antes [SUPOSICAO: nenhuma cena ate o Chefe1 chega aqui]
}

// Cada conjunto de cores em uso vira uma tabela que troca dois pontos de uma vez (a segunda metade ja sai espelhada).
#define MAX_TROCAS 8                        // quarto e casa usam 5; as cenas novas ja vem prontas do cartucho
#define COB_MAX 32                          // celulas guardadas por objeto; mais que isso, refaz a conta a cada quadro (com 20, o Hero1 passava na porta da 120 e o quadro atrasava)
typedef struct { s16 px, py; u16 pq; s16 c0, c1, l0, l1, lm; u8 tipo, n; u16 cel[COB_MAX]; u16 w[COB_MAX]; } Cobre;   // cel: coluna + 128 * linha da celula no mapa
_Static_assert(sizeof(Cobre) * MAX_OBJ <= 10240, "cobertura invade as vagas de cor na memoria da fita");
static u8 q_ant, visto[MAX_OBJ];           // quem estava na ordem do desenho no quadro anterior
static Cobre *cob;                          // fica na memoria da fita, que nas cenas nao se usa (a memoria de trabalho nao tem folga)
void *fita_memoria(void);
_Static_assert(sizeof(Cobre) * MAX_OBJ <= 10240, "cobre nao cabe na memoria da fita (o resto e do perfil)");
static u8 trocas[MAX_TROCAS][512];
#define GIROS 8                             // vagas, como no original ($0520..$057F)
typedef struct { u8 obj, modo, prim, quantas, vel, conta, sujo; u8 cor[16]; u8 tab[512]; const u8 *ult; } Giro;    // ult: o ultimo 88 8X aplicado (o mesmo de novo nao muda nada)    // sujo: a tabela ainda nao reflete as cores (so se faz quando um quadro vai usa-la)    // cor: cor da cena em cada cor do desenho
static struct { u8 obj, modo, mask, prim, quantas, k, alvo, vel, conta; u8 base[16]; } mat;
static Giro *giro;                          // na memoria da fita, depois do 'cob' (no modo PERFIL o perfil usa o mesmo lugar)
_Static_assert(10240 + sizeof(Giro) * GIROS <= 18432, "vagas de cor nao cabem na memoria da fita");
#define REC_INI 14592                       // recorte do circulo do FF 90 (desenha_objetos), na memoria da fita, depois das vagas de cor
#define REC_VAGAS 3                         // objetos recortados ao mesmo tempo (o portal tem 2 e o heroi que entra)
#define REC_POR 32                          // tiles por objeto (o redemoinho tem 31)
#define REC_TELA 12                         // tiles refeitos por tela quando so as cores giram: refazer o redemoinho inteiro de uma vez atrasava o quadro (medido)
_Static_assert(10240 + sizeof(Giro) * GIROS <= REC_INI, "vagas de cor invadem o recorte do circulo");
_Static_assert(REC_INI + 4 * MAX_OBJ + MAX_OBJ + 256 + 4 + REC_VAGAS * REC_POR * 32 + MAX_OBJ + 2 + 8 * MASC_N <= 18432, "recorte do circulo (e a capa recortada) nao cabe na memoria da fita");
static u32 *rec_chave;                      // o que foi recortado da ultima vez, por objeto (0 = copia normal)
static u8 *rec_feito;                       // ate que tile ja foi refeito depois do ultimo giro de cores (255 = todo)
static u8 *rec_meia, rec_r;                 // meia largura do circulo em cada distancia do centro, para o raio rec_r
static u8 *rec_dono;                        // de quem e cada vaga (numero + 1)
static u32 *rec_buf;
static u8 *rec_fase;
static bool girou, fase_feita;              // girou: alguma cor girou neste quadro (cores_quadro)
static u8 rec_adia[MAX_OBJ];                // recorte que espera um quadro (a tabela de cores ja foi feita neste)
static u16 rec_usado;                       // tiles do recorte ja usados nesta tela
__attribute__((used, externally_visible)) u16 rec_max, rec_vezes;      // medida (testes)
__attribute__((used, externally_visible)) u16 fase_ok, fase_falha, fase_adiada, fase_linhas, desenha_linhas;
__attribute__((used, externally_visible)) u8 sem_recorte, sem_grupo, sem_fases, rec_grava, rec_n[REC_VAGAS], rec_gi[REC_VAGAS];    // rec_grava: testes, refaz o recorte a cada giro (fases_portal.py)               // testes: 1 = sem o recorte
static const u8 *troca_de[MAX_TROCAS];
static u8 n_trocas;
// Parte 11: a ficha do Hero1 ja vem nas cores da paleta 3 e sem espelho (converter.py, pal 0x20). A tabela dele e a igual,
// e monta_quadro copia o pedaco em 8 palavras longas (a troca byte a byte atrasava o quadro: parte 10, atraso28.txt)
static const u8 ident16[16] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15};
static const u8 *tab_igual;
#define PINTADA(l) ((l)->pal & 0x20)

// ------------------------------------------------------------------ colisao (regra do jogo original)
#include "rampa_dados.h"   // gerado pelo converter.py, lido da ROM do usuario

static const u8 *celula(s16 x, s16 y)       // x,y em 1/16 de pixel
{
    u32 c;
    if (rem_n) { u8 bx = x >> 8, by = y >> 8; rem_bloco(&bx, &by); c = mulu(by, cena->larg) + bx; }
    else c = mulu(y >> 8, cena->larg) + (x >> 8);
    if (cena->col_est) c += mulu(estado, mulu(cena->alt, cena->larg));     // cenario com porta que abre: um chao de pisar por estado
    return &cena->colisao[c + c + c];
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

static u8 parede(s16 x, s16 y)
{
    const u8 *c;
    u8 p;
    if (x < 0 || y < 0 || (x >> 8) >= cena->larg || (y >> 8) >= cena->alt) return TRUE;
    c = celula(x, y);
    p = c[2];
    if (!lado_principal(c[0] >> 2, x, y)) p >>= 3;
    if (p & 4) return nivel == 3;
    p &= 3;
    return p == 0 || (p != 3 && nivel != 3 && p != nivel);
}

static void acerta_nivel(const Objeto *o)        // em que andar o jogador esta
{
    const u8 *c = celula(o->x, o->y);
    u8 p = c[2];
    if (!lado_principal(c[0] >> 2, o->x, o->y)) p >>= 3;
    if (!(p & 4) && (p & 3)) nivel = p & 3;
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

#define RAIO 112                            // 7 pixels para cada lado e para cima

static void desliza(s16 x, s16 y, s16 *vx, s16 *vy)
{
    s16 b, perto, longe;
    if (*vx)
    {
        b = x + *vx + (*vx > 0 ? RAIO : -RAIO);
        perto = y; longe = y - RAIO;
        if (parede(b, perto))
        {
            if (parede(b, longe)) { *vx = 0; return; }
            *vy = -16;
            if (parede(b, perto - 16)) { b -= *vx; *vx = 0; if (parede(b, longe - 16)) *vy = 0; return; }
            if (parede(b, longe - 16)) *vx = *vy = 0;
            return;
        }
        if (!parede(b, longe)) return;
        *vy = 16;
        if (parede(b, perto + 16)) { *vx = *vy = 0; return; }
        if (!parede(b, longe + 16)) return;
        b -= *vx; *vx = 0;
        if (parede(b, perto + 16)) *vy = 0;
        return;
    }
    if (!*vy) return;
    b = y + *vy - (*vy < 0 ? RAIO : 0);
    perto = x - RAIO; longe = x + RAIO;
    if (parede(perto, b))
    {
        if (parede(longe, b)) { *vy = 0; return; }
        *vx = 16;
        if (parede(perto + 16, b)) { b -= *vy; *vy = 0; if (parede(longe + 16, b)) *vx = 0; return; }
        if (parede(longe + 16, b)) *vx = *vy = 0;
        return;
    }
    if (!parede(longe, b)) return;
    *vx = -16;
    if (parede(longe - 16, b)) { b -= *vy; *vy = 0; if (parede(perto - 16, b)) *vx = 0; return; }
    if (parede(perto - 16, b)) *vx = *vy = 0;
}

static void anda(Objeto *a, s16 vx, s16 vy) // um passo do jogador, com colisao
{
    s16 x = a->x, y = a->y, px = x, py;
    u16 i;
    marca(16);
    if (vx) px = x + vx + (vx > 0 ? 0x70 : -0x70);    // ponto de prova a frente do pe, com o passo pedido (C0:8AC0 a 90BF) [CERTO]
    py = vx && !vy ? y - 0x40 : y + vy - (vy < 0 ? 0x70 : 0);
    // os objetos antes das paredes, com o passo pedido (C0:8AD8: 9923 antes de 8A9E): a porta da 120 abre ao ser tocada, com a parede na frente [CERTO]
    for (i = 0; i < n_obj; i++)
    {
        const Objeto *o = &obj[i];
        s16 dx, dy, ex, ey;
        if (o == a || o->tipo >= T_FORA || o->tipo < T_FIXO || !o->na_tela) continue;     // o grupo nao conta, nem quem esta longe da tela ($0F00 em C0:9923) [CERTO]
        dx = o->x - x; dy = o->y - y;
        if ((u16)(dx + 512) >= 1024 || (u16)(dy + 512) >= 1024) continue;     // longe: nem confere (o ponto de prova fica ate 7+2 pixels a frente)
        ex = o->x - px; ey = o->y - py;     // a menos de 14 pixels do ponto de prova (C0:9923); antes contava do pe, e o gatilho da 119 em (7,25) nao pegava
        if (abs(ex) > 224 || abs(ey) > 224) continue;      // a 14 pontos exatos ja toca (porta da 120: o SNES toca no quadro 180, com o pe 14,0 pontos antes) [CERTO]
        if (!(o->solido & 1)) { if (encostado == NADA) encostado = i; continue; }  // quem nao barra tambem e tocado, e o passo segue [CERTO]
        if (abs(dx - vx) + abs(dy - vy) < abs(dx) + abs(dy)) { encostado = i; return; }
    }
    if (vx && vy)
    {
        s16 bx = x + vx + (vx > 0 ? RAIO : -RAIO), ox = x + vx - (vx > 0 ? RAIO : -RAIO);
        s16 by = y + vy - (vy < 0 ? RAIO : 0), oy = y + vy - (vy > 0 ? RAIO : 0);
        u8 canto = parede(bx, by), pv = parede(ox, by), ph = parede(bx, oy);
        if (pv && ph) return;
        if (pv) { vy = 0; desliza(x, y, &vx, &vy); }
        else if (ph) { vx = 0; desliza(x, y, &vx, &vy); }
        else if (canto) return;
    }
    else desliza(x, y, &vx, &vy);
    marca(17);
    if (!vx && !vy) return;
    marca(18);
    a->x += vx; a->y += vy;
    passo_x += vx; passo_y += vy;
}

static void anima_jogador(Objeto *o, u8 n)  // com o jogador no comando, vale mesmo se o roteiro deixou outra pose
{
    if (o->modo >= A_VEZES) o->modo = A_LIVRE;
    else if (o->anim == n) return;
    o->anim = n; o->passo = o->tempo = 0;
}

void jogador_anda(Objeto *o)
{
    s16 vx = 0, vy = 0;
    u8 n;
    encostado = NADA;                       // sem o comando, ninguem e empurrado: antes o ultimo toque ficava e o 04 da rainha (122) nunca pegava o obj 20
    if (!explora || (fala_estado && !fala_solta) || clareando() || trava_jogador || acende) { if (!o->modo) anima(o, 0, A_LIVRE); return; }
    ja_jogou = TRUE;
    if (botoes & BUTTON_LEFT) vx = -16; else if (botoes & BUTTON_RIGHT) vx = 16;
    if (botoes & BUTTON_UP) vy = -16; else if (botoes & BUTTON_DOWN) vy = 16;
    frente_jogador(o);
    if (!vx && !vy) { anima_jogador(o, 0); return; }
    if (!(vx && o->dir == (vx > 0 ? DIR : ESQ)) && !(vy && o->dir == (vy > 0 ? BAIXO : CIMA)))
        o->dir = vx ? (vx > 0 ? DIR : ESQ) : (vy > 0 ? BAIXO : CIMA);
    n = (botoes & BUTTON_B) ? 2 : 1;
    anima_jogador(o, n == 2 ? 6 : 1);
    {
        const u8 an = n == 2 ? 6 : 1;
        const s16 x0 = o->x, y0 = o->y;
        while (n--) { anda(o, vx, vy); marca(19); acerta_nivel(o); marca(20); }
        if (o->x == x0 && o->y == y0) return;  // barrado: nada a repetir [SUPOSICAO: o $1D32/$1D33 do original e o passo dado]
        hist_ab = (hist_ab + 1) & 127;      // o grupo repete o caminho (no original: C0:9E29, 128 passos em 7F:0C00)
        hist_x[hist_ab] = o->x; hist_y[hist_ab] = o->y; hist_dir[hist_ab] = o->dir; hist_an[hist_ab] = an;
        lider_andou = TRUE;
    }
}

// Quem vem atras vai ate onde o da frente estava 24 passos antes; com o lider parado, encosta ate 16 (C0:A275 e A2D8) [CERTO].
// Longe do ponto (acabou de entrar no grupo), anda ate ele 2 pixels por quadro [SUPOSICAO]. Esperando, fica parado.
u8 junta;                                   // depois da batalha o grupo anda ate o lider: 22 quadros parado, depois 1 ponto por quadro em cada eixo,
                                            // e fica debaixo dele (SNES, salao da 130: out/sn_junta.py) [CERTO]
void segue(Objeto *o, u8 k)
{
    u8 *const meu = k ? &hist_ad : &hist_ac;
    const u8 ref = k ? hist_ac : hist_ab;
    u8 i;
    s16 dx, dy;
    if (junta && lider != NADA)
    {
        const Objeto *l = &obj[lider];
        if (k == 0 || seguidor[0] == NADA) junta++;
        if (junta < 24) { anima_jogador(o, 0); return; }
        dx = l->x - o->x; dy = l->y - o->y;
        if (dx || dy)
        {
            o->x += dx > 16 ? 16 : dx < -16 ? -16 : dx; o->y += dy > 16 ? 16 : dy < -16 ? -16 : dy;
            o->dir = abs(dx) >= abs(dy) ? (dx > 0 ? DIR : ESQ) : (dy > 0 ? BAIXO : CIMA);
            anima_jogador(o, 1); frente_jogador(o);
        }
        else anima_jogador(o, 0);
        if (junta > 200 || ((seguidor[0] == NADA || (obj[seguidor[0]].x == l->x && obj[seguidor[0]].y == l->y)) &&
                            (seguidor[1] == NADA || (obj[seguidor[1]].x == l->x && obj[seguidor[1]].y == l->y))))
        {                                   // todos debaixo do lider: o caminho recomeca dele
            for (i = 0; i < 128; i++) { hist_x[i] = l->x; hist_y[i] = l->y; hist_dir[i] = l->dir; hist_an[i] = 0; }
            hist_ac = hist_ad = hist_ab; junta = 0;
        }
        return;
    }
    if (((ref - *meu) & 127) < (lider_andou ? 24 : 16)) { if (!lider_andou) anima_jogador(o, 0); return; }
    i = (*meu + 1) & 127;
    dx = hist_x[i] - o->x; dy = hist_y[i] - o->y;
    if (abs(dx) <= 32 && abs(dy) <= 32) { o->x = hist_x[i]; o->y = hist_y[i]; *meu = i; }
    else { o->x += dx > 32 ? 32 : dx < -32 ? -32 : dx; o->y += dy > 32 ? 32 : dy < -32 ? -32 : dy; }
    o->dir = hist_dir[i];
    anima_jogador(o, hist_an[i]);
    frente_jogador(o);
}

void sai_do_grupo(u8 n)                     // D4: o heroi da vaga n fica na cena como pessoa comum, os de tras sobem (C0:394E) [CERTO]
{
    const u8 ob = n ? seguidor[n - 1] : lider;
    u8 k;
    if (ob != NADA) obj[ob].tipo = T_FIXO;
    for (k = 5; k; k--) reserva[k] = reserva[k - 1];     // vai para o comeco da reserva (C2:8CA2)
    reserva[0] = grupo[n];
    for (k = n; k < 2; k++) grupo[k] = grupo[k + 1];
    grupo[2] = NADA;
    if (!n) { lider = seguidor[0]; seguidor[0] = seguidor[1]; hist_ab = hist_ac; hist_ac = hist_ad; }
    else if (n == 1) { seguidor[0] = seguidor[1]; hist_ac = hist_ad; }
    seguidor[1] = NADA;
    if (lider != NADA) obj[lider].tipo = T_LIDER;
    if (seguidor[0] != NADA) obj[seguidor[0]].tipo = T_GRUPO1;
}

// ------------------------------------------------------------------ movimento pedido pelos roteiros
static s8 parte(u8 curso, u8 vel)           // velocidade num eixo
{
    s8 v = seno[curso];
    return curso & 0x80 ? -(s8)(mulu(vel, (u8)-v) >> 8) : (s8)(mulu(vel, (u8)v) >> 8);
}

void rumo(Objeto *o, u8 curso)
{
    o->vx = parte(curso + 64, o->vel); o->vy = parte(curso, o->vel);
    if (o->colide & 1)                      // este respeita parede: escolhe outro lado ao acaso
    {
        s16 x = o->x + o->vx, y = o->y + o->vy;
        if (x >= 0 && y >= 0 && (x >> 8) < cena->larg && (y >> 8) < cena->alt && (celula(x, y)[2] & 0x80))
        {
            curso = random();
            o->vx = parte(curso + 64, o->vel); o->vy = parte(curso, o->vel);
            x = o->x + o->vx; y = o->y + o->vy;
            if (celula(x, y)[2] & 0x80) o->vx = o->vy = 0;
        }
    }
    acerta_frente(o, o->x + o->vx, o->y + o->vy);
}

u8 curso_para(const Objeto *o, s16 x, s16 y)        // angulo de 0 a 255 ate outro bloco de 16x16
{
    u8 tx = x >> 8, ty = y >> 8, cx = o->x >> 8, cy = o->y >> 8, a, b, base;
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

u8 desvia(Objeto *o)                        // alguem no caminho: da a volta
{
    u16 i;
    if (!o->visivel || !(o->colide & 2)) return FALSE;
    const Objeto *p = &obj[n_obj - 1];
    for (i = n_obj - 1; i; i--, p--)
    {
        s16 dx, dy, t;
        if (p == o || p->tipo >= T_FORA || !p->visivel || !(p->solido & 1)) continue;
        dx = p->x - o->x; dy = p->y - o->y;
        if ((u16)(dx + 255) > 510 || (u16)(dy + 255) > 510) continue;     // longe em qualquer direcao: nem gira
        switch (o->dir)
        {
            case CIMA:  dy = -dy; break;
            case BAIXO: break;
            case ESQ:   t = dx; dx = dy; dy = -t; break;
            default:    t = dx; dx = dy; dy = t; break;
        }
        if (dy >= 0 && dy < 256 && abs(dx) < 256) return TRUE;
    }
    return FALSE;
}

// Prioridade 0 e 1 do SNES ficam atras das camadas 1 e 2, que nestas cenas cobrem a tela toda: so aparecem dentro da janela do FF 90 [SUPOSICAO: a janela vista como um circulo de raio r em volta de (x, y), na tela]
#define ESCONDIDO(o) ((o)->atras && (!circulo || abs(((o)->x >> 4) - cam_x - circulo_x) > circulo_r || abs(((o)->y >> 4) - 16 - cam_y - circulo_y) > circulo_r + 16))
#define PERTO(o) ((u16)(((o)->x >> 4) - cam_x + 64) < 384 && (u16)(((o)->y >> 4) - cam_y + 32) < 336)

static void integra(Objeto *o)              // um quadro de movimento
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

static void avanca_animacao(Objeto *o)
{
    const Ficha *f = o->ficha;
    u16 a, n, i;
    u8 d;
    if (!f) return;
    if (!o->tempo || !--o->tempo)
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
    {
        const u32 k = (u32)o->modo << 26 | (u32)(o->dir & 3) << 24 | (u32)(o->modo == A_VEZES ? o->extra : o->anim) << 16 | o->passo << 8 | o->pose;
        if (k == o->chave_q) return;        // nada mudou: o mesmo quadro
        o->chave_q = k;
    }
    if (o->modo == A_POSE) { o->quadro = o->pose; return; }
    a = (o->modo == A_VEZES ? o->extra : o->anim) * 4;
    if (a >= f->passos) return;
    i = mulu(o->dir, f->passos);
    n = o->passo == NADA ? a : a + o->passo;
    d = n < f->passos ? f->seq[i + n] : NADA;
    if (d == NADA) { o->passo = NADA; d = f->seq[i + a]; }
    if (d != NADA) o->quadro = d;
}

void move_objetos(void)
{
    Objeto *o = obj;
    u16 i;
    if (circulo_muda && !--circulo_muda) circulo = circulo_vai;      // FF 90 / 91: a janela abre ou fecha depois de crescer (roteiro.c)
    for (i = 0; i < n_obj; i++, o++)
    {
        if (o->tipo >= T_FORA || !o->visivel) o->na_tela = FALSE;    // quem nao tem desenho tambem conta: o SNES poe $1A81 = 1 em todo objeto (C0:42A6), e os gatilhos da 119 e da 120 sao tocados
        else
        {   // $0F00 (C0:A8CD): a celula de 16 (vezes 2) dentro da tela em celulas de 8, com 4 de folga dos lados, 2 em cima e 5 embaixo [CERTO: Inimigo3 13 a 18 da 132, out/t1d0b.py]
            const u8 cx = ((u16)o->x >> 7) & 0xFE, cy = ((u16)o->y >> 7) & 0xFE;
            const u16 l = (u16)cam_x >> 3, t = (u16)cam_y >> 3;
            o->na_tela = cx >= (l > 4 ? l - 4 : 0) && cx < (l + 36 > 255 ? 255 : l + 36) && cy >= (t > 2 ? t - 2 : 0) && cy < (t + 33 > 255 ? 255 : t + 33);
        }
        if (o->tipo >= T_SEM_IMAGEM) continue;
        integra(o);
        if (o->modo == A_VEZES || PERTO(o)) avanca_animacao(o);     // longe da tela, so a que o roteiro espera acabar
    }
}

// ------------------------------------------------------------------ carga
void objetos_limpa(void)
{
    u16 i;
    memset(obj, 0, sizeof(obj)); circulo = circulo_muda = FALSE;
    cob = fita_memoria();
    giro = (Giro *)((u8 *)fita_memoria() + 10240); memset(giro, 0, sizeof(Giro) * GIROS);
    mat.obj = 0;
    rec_chave = (u32 *)((u8 *)fita_memoria() + REC_INI); rec_feito = (u8 *)(rec_chave + MAX_OBJ); rec_meia = rec_feito + MAX_OBJ;
    rec_dono = rec_meia + 256; rec_buf = (u32 *)(rec_dono + 4); rec_r = 0;
    rec_fase = (u8 *)(rec_buf + REC_VAGAS * REC_POR * 8); memset(rec_fase, 0, MAX_OBJ);
    masc = (Masc *)(((u32)(rec_fase + MAX_OBJ) + 1) & ~1UL);
    memset(rec_chave, 0, 4 * MAX_OBJ + MAX_OBJ + 256 + 4);
    for (i = 0; i < MAX_OBJ; i++)
    {
        Objeto *o = &obj[i];
        o->x = o->y = -256; o->dir = BAIXO; o->tipo = T_SEM_IMAGEM; o->vel = 16; o->atraso = 4; o->colide = 3; o->prioridade = 7; o->visivel = TRUE;
        o->quadro = 0; o->carregado = 0xFFFF; o->num = i; o->chave_q = 0xFFFFFFFF; cob[i].n = 0xFF; o->some = 0;
    }
    q_ant = 0; memset(visto, 0, sizeof(visto));
    tile_livre = TILE_OBJ; n_trocas = 0; tab_igual = NULL; encostado = NADA; nivel = 1; masc_tile = 0; tile_efeito = 0xFFFF;
    sobra_de[0] = TILE_MEXE; sobra_de[1] = 0xD800 / 32; sobra_de[2] = 0xF680 / 32;
    if (cena && cena->rola)                 // os desenhos que se mexem desta cena ficam no comeco de TILE_MEXE
        for (i = 0; i < cena->n_tiles; i++) if (cena->rola->lugar[i] >= sobra_de[0] && cena->rola->lugar[i] < TILE_MEXE + 128) sobra_de[0] = cena->rola->lugar[i] + 1;
}

static const u8 *tabela_de(const u8 *cores)
{
    u16 i, a, b;
    u8 *t;
    for (i = 0; i < n_trocas; i++) if (troca_de[i] == cores) return trocas[i];
    if (n_trocas == MAX_TROCAS) return trocas[0];
    t = trocas[n_trocas]; troca_de[n_trocas++] = cores;
    if (cores == ident16) tab_igual = t;
    for (a = 0; a < 16; a++)
        for (b = 0; b < 16; b++)
        {
            u8 v = cores[a] << 4 | cores[b];
            t[a << 4 | b] = v;
            t[256 + (b << 4 | a)] = v;
        }
    return t;
}

void objeto_carrega(Objeto *o, u8 tipo, u8 e)
{
    const Elenco *l = &cena->elenco[e];
    o->tipo = tipo; o->visivel = !o->oculto; o->solido = 1;      // escondido (91) antes de carregar continua escondido: o buraco do portal na 113 (objeto 11: 91, 8B, 82 97) nao aparece no SNES [CERTO, out/snes_bt]
    o->chave_q = 0xFFFFFFFF;
    o->ficha = l->ficha; o->troca = l->cores && !(l->pal & 0x80) ? tabela_de(PINTADA(l) ? ident16 : l->cores) : NULL; o->pal = l->pal & 3; o->elenco = e;
    if (l->pal & 0x40) o->atras = FALSE;   // cobertor do quarto: mascara feita do cenario, nunca fica escondida
    cor_volta(o);
    if (l->ficha->pedacos > o->pedacos) { o->tile = aloca_tiles(l->ficha->pedacos); o->pedacos = l->ficha->pedacos; }
    o->carregado = 0xFFFF;
}

void objeto_poe(Objeto *o, s16 tx, s16 ty)
{
    o->x = tx * 256 + 128; o->y = ty * 256 + 255;
    frente_parado(o);
}

// ------------------------------------------------------------------ desenho
#define MONTA_MAX 3                         // quadros novos por tela; o resto espera a proxima, como no original
#define MONTA_TAM 24
#define PRONTAS_MAX 640                     // palavras por tela dos quadros que ja vem prontos (a copia para o video para o processador)
static u32 monta[MONTA_MAX][MONTA_TAM * 8];

// ------------------------------------------------------------------ cores do proprio desenho (comando 88, C0:4892)
// O original muda a paleta do objeto. Aqui o quadro ja vem pintado com as cores da cena; o elenco traz qual cor da cena
// cada cor do desenho virou (pal | 0x80), e a troca e feita na copia do quadro para o video, por uma tabela de 512 bytes.

static const u8 *mapa_cores(const Objeto *o)
{
    const Elenco *l = &cena->elenco[o->elenco];
    return l->cores && (l->pal & 0x80) ? l->cores : NULL;
}

#define GRUPO(o) (cena->elenco[(o)->elenco].pal >> 2 & 7)     // desenhos com a mesma paleta no SNES: giram juntos (converter.py, grupo_de)

static Giro *giro_de(const Objeto *o)
{
    u16 i;
    if (!giro) return NULL;
    for (i = 0; i < GIROS; i++) if (giro[i].obj == o->num + 1) return &giro[i];
    if (!sem_grupo && GRUPO(o))             // sem vaga propria: a de quem tem a mesma paleta
        for (i = 0; i < GIROS; i++) if (giro[i].obj && GRUPO(&obj[giro[i].obj - 1]) == GRUPO(o)) return &giro[i];
    return NULL;
}

static void monta_tabela(const Objeto *o, Giro *g)
{
    const u8 *m = mapa_cores(o);
    u8 nm[16], a, b;
    g->sujo = FALSE;
    if (o->troca) return;                   // desenho com tabela de troca: troca_girada
    for (a = 0; a < 16; a++) nm[a] = a;
    if (m) for (a = 1; a < 16; a++) nm[m[a]] = g->cor[a];
    else for (a = 1; a < 16; a++) nm[a] = g->cor[a];       // desenho na ordem da paleta
    nm[0] = 0;                              // o transparente nao gira (cor do desenho sem uso apontava para 0 e pintava o fundo do Hero1)
    for (a = 0; a < 16; a++) for (b = 0; b < 16; b++) g->tab[a << 4 | b] = nm[a] << 4 | nm[b];
}

static const Giro *giro_pronto(const Objeto *o) { Giro *g = giro_de(o); if (g && g->sujo) monta_tabela(o, g); return g; }

// A tabela so e montada quando um quadro vai passar por ela: o redemoinho do portal (31 tiles) nunca passa, e montar a cada giro
// (8 mil ciclos por objeto) atrasava o quadro na cena do Maquina1, que ja esta no limite (medido)
static void troca_girada(Objeto *o, Giro *g);
static void refaz_tabela(Objeto *o, Giro *g)
{
    if (o->atras && cena->elenco[o->elenco].fases && !rec_grava)      // redemoinho do portal: a fase vem pronta (fase_pronta), nada a montar
    {
        g->sujo = TRUE; o->carregado = 0xFFFF; return;
    }
    if (!mapa_cores(o) && o->troca) { troca_girada(o, g); return; }        // desenho com tabela de troca: tabela girada
    if (o->atras && o->ficha)               // dentro do circulo do portal: refaz o recorte so de desenho pequeno (o Hero1, 88 20 1e 08:
    {                                       // o pingente brilha). O redemoinho (31 tiles) fica parado: refaze-lo atrasava o quadro (medido)
        const u16 *d = o->ficha->dados + o->ficha->quadros[o->quadro];
        if ((*d & 255) <= 16) { monta_tabela(o, g); rec_adia[o->num] = 2; return; }     // tabela agora, recorte no proximo quadro: juntos atrasavam o quadro (medido)
    }
    g->sujo = TRUE;
    o->carregado = 0xFFFF;                  // copia de novo o quadro, ja trocado
}

static Giro *pega_giro(Objeto *o)
{
    Giro *g = giro_de(o);
    const Elenco *l = &cena->elenco[o->elenco];
    u16 i;
    if (g || !giro || (!mapa_cores(o) && !(o->troca && l->cores) && o->pal != 3 && o->tipo != T_INIMIGO)) return g;     // paleta 3: a do Hero1, na ordem do SNES; inimigo: fica rosa ao morrer (batalha.c)
    for (i = 0; i < GIROS; i++)
        if (!giro[i].obj)
        {
            g = &giro[i]; g->obj = o->num + 1; g->modo = 0; g->sujo = TRUE; g->ult = NULL;
            if (mapa_cores(o)) memcpy(g->cor, mapa_cores(o), 16);
            else if (o->troca && l->cores) memcpy(g->cor, l->cores, 16);
            else for (i = 0; i < 16; i++) g->cor[i] = i;     // desenho ja na ordem da paleta (Hero1, paleta 3): girar as cores do SNES e girar estes indices
            return g;
        }
    return NULL;                            // sem vaga: o original tambem deixa para la, sem aviso
}

// Heroi (Hero1 no Maquina1, 88 20 1e 08: o pingente brilha): o desenho passa pela tabela de troca (cor do SNES -> cor da cena).
// Girar as cores do SNES e so montar outra tabela com as cores giradas; o quadro e o recorte se refazem (C0:4892, paleta 5 no SNES).
static void troca_girada(Objeto *o, Giro *g)
{
    u16 a, b;
    const u8 *k = PINTADA(&cena->elenco[o->elenco]) ? cena->elenco[o->elenco].cores : ident16;    // ficha ja pintada: o ponto guarda k[cor do SNES]
    for (a = 0; a < 16; a++)
        for (b = 0; b < 16; b++)
        {
            const u8 v = g->cor[a] << 4 | g->cor[b];
            if ((a && !k[a]) || (b && !k[b])) continue;     // cor do SNES sem uso (13-15): nao pisa no transparente
            g->tab[k[a] << 4 | k[b]] = v; g->tab[256 + (k[b] << 4 | k[a])] = v;
        }
    g->sujo = FALSE;
    o->troca = g->tab; o->carregado = 0xFFFF; rec_chave[o->num] = 0;
}

void cor_gira(Objeto *o, u8 modo, u8 c, u8 v)  // 88 20/30: gira as cores prim..prim+quantas, um passo a cada v quadros
{
    Giro *g = pega_giro(o);
    if (!g) return;
    g->modo = modo; g->prim = c >> 4; g->quantas = c & 15; g->vel = v; g->conta = 0;
}

static u8 mais_perto(const Objeto *o, u16 c)     // cor do SNES (BGR555) -> a cor mais parecida da paleta do objeto
{
    const u16 *p = &paleta[o->pal << 4];
    const s16 r = (c & 31) >> 2, gr = (c >> 5 & 31) >> 2, b = (c >> 10 & 31) >> 2;
    u16 melhor = 0xFFFF;
    u8 k, i = 1;
    for (k = 1; k < 16; k++)
    {
        const s16 dr = (p[k] >> 1 & 7) - r, dg = (p[k] >> 5 & 7) - gr, db = (p[k] >> 9 & 7) - b;
        const u16 d = dr * dr + dg * dg + db * db;
        if (d < melhor) { melhor = d; i = k; }
    }
    return i;
}

void cor_poe(Objeto *o, u8 de, const u8 *snes, u8 n)     // 88 8X: cores novas na hora, a partir da cor de
{
    u8 mudou = !giro_de(o);                 // vaga nova: monta a tabela da primeira vez
    Giro *g = pega_giro(o);
    if (!g || g->ult == snes) return;       // o mesmo comando de novo, sem nada no meio: as cores ja estao (cada procura custa ~4000 ciclos)
    g->ult = snes;
    for (; n-- && de < 16; de++, snes += 2)
    {
        const u8 c = mais_perto(o, snes[0] | snes[1] << 8);
        if (g->cor[de] != c) { g->cor[de] = c; mudou = TRUE; }
    }
    if (mudou) refaz_tabela(o, g);          // as freiras da 129 repetem as mesmas cores a cada volta: refazer a tabela toda vez atrasava 1 quadro em 4 (medido)
}

// 88 4X/5X: as cores do proprio desenho clareiam ou escurecem aos poucos (a mesma vaga do 2E, C0:4892; a Hero2 some branca na 122).
// Uma vaga so (a memoria das vagas de cor esta cheia): cada passo procura na paleta do objeto a cor mais perto da clareada

static void mat_aplica(Objeto *o, Giro *g)
{
    u8 i;
    g->ult = NULL;
    for (i = mat.prim; i < mat.prim + mat.quantas && i < 16; i++)
    {
        const u16 c = cor_mat(paleta[(o->pal << 4) + mat.base[i]], mat.modo, mat.mask, mat.k);
        g->cor[i] = mais_perto(o, (((c >> 1) & 7) * 31 / 7) | (((c >> 5) & 7) * 31 / 7) << 5 | (((c >> 9) & 7) * 31 / 7) << 10);
    }
    refaz_tabela(o, g);
}

u8 cor_some(Objeto *o, u8 m, u8 c, u8 ka, u8 v)       // 88 m c ka v; FALSE = sem vaga de cor
{
    Giro *g = pega_giro(o);
    if (!g) return FALSE;
    mat.obj = o->num + 1; mat.modo = m >> 4; mat.mask = m & 7; mat.prim = c >> 4; mat.quantas = c & 15;
    mat.k = (ka >> 4) * 0x11; mat.alvo = (ka & 15) * 0x11; mat.vel = v; mat.conta = 1;
    memcpy(mat.base, g->cor, 16);
    mat_aplica(o, g);
    return TRUE;
}

void mat_passo(void)                        // um passo do 88 4X/5X (tambem na batalha, que nao roda os roteiros)
{
    Objeto *o; Giro *g; s16 d;
    if (!mat.obj || !mat.vel || ++mat.conta < mat.vel) return;
    mat.conta = 0; d = (s16)mat.alvo - mat.k;
    if (d <= 8 && d >= -8) { mat.vel = 0; return; }
    mat.k += d > 0 ? 8 : -8;
    o = &obj[mat.obj - 1]; g = giro_de(o);
    if (g) mat_aplica(o, g);
}

void cor_volta(Objeto *o)                   // 88 00: solta a vaga e volta as cores do desenho
{
    if (mat.obj == o->num + 1) mat.obj = 0;
    Giro *g = giro ? giro_de(o) : NULL;
    if (!g) return;
    g->obj = 0;
    if (!mapa_cores(o) && o->troca) { const Elenco *l = &cena->elenco[o->elenco]; o->troca = tabela_de(PINTADA(l) ? ident16 : l->cores); rec_chave[o->num] = 0; }
    o->carregado = 0xFFFF;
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
        refaz_tabela(&obj[g->obj - 1], g);
        if (!sem_grupo && GRUPO(&obj[g->obj - 1]))      // os da mesma paleta tambem mudam de cor
        {
            Objeto *o = obj;
            for (k = 0; k < n_obj; k++, o++) if (o != &obj[g->obj - 1] && o->ficha && GRUPO(o) == GRUPO(&obj[g->obj - 1])) refaz_tabela(o, g);
        }
    }
}

// Parte 13: luz das janelas e do altar por cima da gente. No SNES o raio (camada 3) soma por cima de quem passa; aqui, com o meio do corpo
// num bloco com luz (mapa do converter, ferramentas/luz.py), a copia usa a tabela ja clareada do desenho. So troca entre a tabela de sempre e a clara:
// cores giradas pelo roteiro (88) e quadros prontos ficam como estao.
static const Cena *luz_vista;
static const LuzCena *luz_c;
static void luz_ve(Objeto *o)
{
    const u8 *lt, *base;
    const Elenco *l;
    s16 bx, by;
    u8 a = 0;
    if (luz_vista != cena) { u16 i; luz_vista = cena; luz_c = NULL; for (i = 0; i < N_LUZ_CENAS; i++) if (luz_cenas[i].cena == cena->numero) luz_c = &luz_cenas[i]; }
    if (!luz_c || !o->troca || !(lt = luz_c->tab[o->elenco])) return;
    l = &cena->elenco[o->elenco];
    base = tabela_de(PINTADA(l) ? ident16 : l->cores);
    bx = o->x >> 8; by = ((o->y >> 4) - 12) >> 4;      // o meio do corpo, 12 pontos acima dos pes [SUPOSICAO]
    if (bx >= 0 && by >= 0 && bx < cena->larg && by < cena->alt) a = luz_c->mapa[mulu(by, cena->larg) + bx];
    if (a && o->troca == base) { o->troca = lt; o->carregado = 0xFFFF; rec_chave[o->num] = 0; }
    else if (!a && o->troca == lt) { o->troca = base; o->carregado = 0xFFFF; rec_chave[o->num] = 0; }
}

static void monta_quadro(Objeto *o, const u16 *d, u32 *para)       // junta os pedacos do quadro ja com as cores da cena
{
    u16 n = *d & 255, s = *d >> 8;
    const u32 *tiles = o->ficha->tiles;
    u8 *p = (u8 *)para;
    d += 3 + s * 2;
    if (o->troca == tab_igual)              // ficha ja pintada e sem espelho (Hero1): so copia
    {
        u32 *z = para;
        while (n--)
        {
            const u16 t = *d++ & 0x7FF;
            if (!t) { z[0] = z[1] = z[2] = z[3] = z[4] = z[5] = z[6] = z[7] = 0; }
            else { const u32 *a = &tiles[t * 8]; z[0] = a[0]; z[1] = a[1]; z[2] = a[2]; z[3] = a[3]; z[4] = a[4]; z[5] = a[5]; z[6] = a[6]; z[7] = a[7]; }
            z += 8;
        }
        return;
    }
    while (n--)
    {
        u16 t = *d++, i;
        const u8 *a = (const u8 *)&tiles[(t & 0x7FF) * 8], *m = o->troca;
        if (!(t & 0x7FF)) { u32 *z = (u32 *)p; z[0] = z[1] = z[2] = z[3] = z[4] = z[5] = z[6] = z[7] = 0; p += 32; }
        else if (!(t & 0x1800))
            for (i = 0; i < 8; i++, p += 4, a += 4) { p[0] = m[a[0]]; p[1] = m[a[1]]; p[2] = m[a[2]]; p[3] = m[a[3]]; }
        else
        {
            s16 desce = 4;
            if (t & 0x1000) { a += 28; desce = -4; }
            if (t & 0x800) { m += 256; for (i = 0; i < 8; i++, p += 4, a += desce) { p[0] = m[a[3]]; p[1] = m[a[2]]; p[2] = m[a[1]]; p[3] = m[a[0]]; } }
            else for (i = 0; i < 8; i++, p += 4, a += desce) { p[0] = m[a[0]]; p[1] = m[a[1]]; p[2] = m[a[2]]; p[3] = m[a[3]]; }
        }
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
        const Objeto *d = rec_dono[i] ? &obj[rec_dono[i] - 1] : NULL;
        // vaga livre: sem dono, ou o dono ja nao e recortado (sumiu ou saiu de tras do cenario). Antes a Hero2, depois de sumir no portal,
        // segurava a vaga e o Hero1 nunca aparecia dentro do portal (medido: quadro nunca copiado)
        if (!d || !rec_chave[d->num] || !d->visivel || !d->atras)
        {
            if (d) rec_chave[d->num] = 0;
            rec_dono[i] = o->num + 1; return rec_buf + i * REC_POR * 8;
        }
    }
    return NULL;
}

static bool no_desenho(const Objeto *b, s16 sx, s16 sy)     // o ponto da tela cai num pedaco do quadro de b? (so ao gravar as fases)
{
    const u16 *d = b->ficha->dados + b->ficha->quadros[b->quadro], *e = d + 3;
    const s16 bx = (b->x >> 4) - cam_x, by = (b->y >> 4) - cam_y;
    u16 i;
    for (i = 0; i < (*d >> 8); i++, e += 2)
    {
        const s16 px = bx + (s8)(e[0] >> 8), py = by + (s8)e[0];
        if (sx >= px && sx < px + (((e[1] >> 2 & 3) + 1) << 3) && sy >= py && sy < py + (((e[1] & 3) + 1) << 3)) return TRUE;
    }
    return FALSE;
}

// Copia os tiles de..de+quantos do quadro e apaga os pontos fora do circulo. Devolve ate onde foi (255 = acabou; 0 = sem vaga)
static u8 recorta(Objeto *o, u8 de, u8 quantos)
{
    const u16 *d = o->ficha->dados + o->ficha->quadros[o->quadro], *e;
    const u16 n = *d & 255, s = *d >> 8;
    const s16 X = (o->x >> 4) - cam_x - circulo_x, Y = (o->y >> 4) - cam_y - circulo_y, r = circulo_r;
    u32 *buf = rec_buf_de(o);
    u16 i, ti, ate = de + quantos > n ? n : de + quantos;
    u8 *p, enche = 0;
    const Objeto *tras = NULL;
    if (!n) return 255;
    if (!buf || n > REC_POR) return 0;
    if (n > rec_max) rec_max = n;
    rec_n[(buf - rec_buf) / (REC_POR * 8)] = n;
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
        if (g && g->sujo && cena->elenco[o->elenco].fases) { troca_girada(o, g); g->sujo = FALSE; }   // as cores giraram sem montar a tabela (refaz_tabela)
        rec_gi[(buf - rec_buf) / (REC_POR * 8)] = g ? g - giro + 1 : 0;
        if (!de) monta_quadro(o, d, buf);
    }
    else
    {
        const u8 *a = (const u8 *)(o->ficha->tiles + ((u32)d[3 + s * 2] << 3)) + (de << 5);
        const Giro *g = giro_pronto(o);
        u16 k = (ate - de) << 5;
        p = (u8 *)(buf + de * 8);
        rec_gi[(buf - rec_buf) / (REC_POR * 8)] = g ? g - giro + 1 : 0;
        if (g) while (k--) *p++ = g->tab[*a++];
        else memcpy(p, a, k);
    }
    p = (u8 *)(buf + de * 8);
    // So ao gravar as fases (rec_grava): no SNES a janela redonda esconde o cenario e o fundo e escuro; aqui o cenario aparecia nos
    // buracos do redemoinho (manchas bege). O de tras do par ganha o fundo escuro nos pontos vazios dentro do circulo
    if (rec_grava && GRUPO(o))              // o da frente enche so onde o de tras nao tem desenho
    {
        u16 j;
        for (j = 0; j < n_obj; j++)
            if (j != o->num && obj[j].ficha && obj[j].atras && GRUPO(&obj[j]) == GRUPO(o))
            {
                enche = mais_perto(o, 0);
                if (j < o->num) tras = &obj[j]; else { tras = NULL; break; }
            }
    }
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
                    if (enche)
                    {
                        s16 x;
                        for (x = a0 < 0 ? 0 : a0; x <= (a1 > 7 ? 7 : a1); x++)
                        {
                            const u16 sh = (7 - x) << 2;
                            if (!((*(u32 *)p >> sh) & 15) && !(tras && no_desenho(tras, circulo_x + px + cx * 8 + x, circulo_y + dy)))
                                *(u32 *)p |= (u32)enche << sh;
                        }
                    }
                    if (a0 <= 0 && a1 >= 7) continue;
                    if (a0 < 0) a0 = 0;
                    if (a1 > 7) a1 = 7;
                    *(u32 *)p &= (0xFFFFFFFFUL >> (a0 << 2)) & (0xFFFFFFFFUL << ((7 - a1) << 2));     // ponto da esquerda nos 4 bits de cima
                }
            }
    }
    DMA_queueDma(DMA_VRAM, buf + de * 8, (o->tile + de) * 32, (ate - de) * 16, 2);
    rec_usado += ate - de;
    return ate >= n ? 255 : ate;
}

// As cores do redemoinho do portal giram a cada 4 quadros (88 20 1e 04) e refazer o recorte dele (31 tiles, 2 objetos) nao cabe no
// quadro (medido). Como o circulo e o lugar sao fixos, as 15 fases ja vem recortadas do cartucho (gravadas do proprio jogo por
// ferramentas/fases_portal.py): so se manda a certa. Formato: n; por fase: chave, quadro<<16|tiles, cor[16] (4 u32), tiles.
static bool fase_pronta(const Objeto *o, u32 c)
{
    const u32 *z = cena->elenco[o->elenco].fases, *e;
    const Giro *g = giro_de(o);
    const u16 n = *z++;
    u16 i, j, ini;
    if (!g) return TRUE;
    rec_fase[o->num] &= 0x7F;
    // as cores giram em ordem e as fases foram gravadas em ordem: comeca pela seguinte a ultima (quase sempre a certa)
    ini = rec_fase[o->num] + 1 < n ? rec_fase[o->num] + 1 : 0;
    for (e = z, i = 0; i < ini; i++) e += 6 + (e[1] & 0xFFFF) * 8;
    for (j = 0, i = ini; j < n; j++)
    {
        const u16 t = e[1] & 0xFFFF;
        if (e[0] == c && (e[1] >> 16) == o->quadro)
        {
            const u8 *a = (const u8 *)(e + 2);
            u16 k = 0;
            while (k < 16 && a[k] == g->cor[k]) k++;
            if (k == 16)
            {
                if (sem_fases != 2 || g->obj == o->num + 1) DMA_queueDma(DMA_VRAM, (void *)(e + 6), o->tile * 32, t * 16, 2);
                rec_fase[o->num] = i; fase_ok++;
                return TRUE;
            }
        }
        if (++i < n) e += 6 + t * 8; else { i = 0; e = z; }
    }
    fase_falha++;
    return TRUE;
}

#define SPRITE(i, x, y, tam, atr) do { u16 *const _s = (u16 *)&vdpSpriteCache[i]; _s[0] = (y) + 0x80; _s[1] = (tam) << 8 | ((i) + 1); _s[2] = (atr); _s[3] = (x) + 0x80; } while (0)

// A prioridade dos tiles escolhe entre cor normal e sombra (o dobro de tons escuros). Por isso os personagens ficam
// sempre por cima, e o que deve passar na frente deles (mesa, corrimao) e redesenhado como sprite, com o mesmo tile.

static inline u16 mostra_cobre(u16 n, const Cobre *k, s16 ox, s16 oy)     // as celulas guardadas, recortadas na tela
{
    const u16 *c = k->cel;
    const u16 *w = k->w;
    u16 i;
    for (i = k->n; i--; c++, w++)
    {
        const s16 sx = (s16)((*c & 127) << 3) - ox, sy = (s16)((*c >> 7) << 3) - 1 - oy;
        if ((u16)(sx + 7) >= 263 || (u16)(sy + 7) >= 219) continue;
        if (n >= 60) break;
        SPRITE(n, sx, sy, SPRITE_SIZE(1, 1), *w); n++;
    }
    return n;
}

static __attribute__((noinline)) u16 cobre(u16 n, const Objeto *o, s16 mx, s16 my, u16 canto, u16 fim)       // mx, my: posicao no mapa, em pontos
{
    const Rola *r = cena->rola;
    const s16 ox = r ? cam_x : 0, oy = r ? cam_y - (r->topo << 3) : 0, larg = r ? r->larg : 32, alt = r ? r->alt : 29;
    Cobre *k = &cob[o->num];
    const u8 tipo = o->cima | o->baixo << 1 | ((estado ^ rem_ver) & 15) << 2 | o->some << 6;     // rem_ver: copia na hora mudou o mapa
    if (!r) { mx -= cam_x; my -= cam_y; }   // sem rolagem o mapa e a propria tela, a partir da camera (o quarto comeca em 256, 16)
    if (o->x == k->px && o->y == k->py && o->carregado == k->pq && tipo == k->tipo && k->n <= COB_MAX) goto mostra;     // parado: o mesmo de antes
    s16 c0 = (mx + (s8)(canto >> 8)) >> 3, c1 = (mx + (s8)(fim >> 8)) >> 3, c, l, l0, l1;
    const s16 lm = (my - (r ? r->topo << 3 : 0) - 16) >> 3;      // a celula que pega cabeca e pes segue a cabeca; o cenario aparece 1 linha acima
    if (o->cima && o->baixo) return n;
    if (c0 < 0) c0 = 0;
    if (c1 >= larg) c1 = larg - 1;
    my -= r ? r->topo << 3 : 0;
    l0 = (my + (s8)canto + 1) >> 3; l1 = (my + (s8)fim + 1) >> 3;
    if (l0 < 0) l0 = 0;
    if (l1 >= alt) l1 = alt - 1;
    if (k->n > COB_MAX || k->c0 != c0 || k->c1 != c1 || k->l0 != l0 || k->l1 != l1 || k->lm != lm || k->tipo != tipo)
    {
        const u16 plano = mulu(larg, alt);
        const u32 e = mulu(estado, plano);
        const u8 *frente = cena->frente + e;
        const u16 *mapa = cena->mapa + (e << 1);
        k->c0 = c0; k->c1 = c1; k->l0 = l0; k->l1 = l1; k->lm = lm; k->tipo = tipo; k->n = 0;
        for (l = l0; l <= l1; l++)
        {
            u16 bits = 0xFFFF, j;
            const u8 tudo = o->some >> (l > lm) & 1;    // metade atras das camadas 1 e 2: todo o cenario cobre, nao so o da frente
            if (l <= lm ? o->cima : o->baixo) continue;
            j = mulu(l, larg);
            if (r && !tudo && !rem_n)       // quais destas celulas tem algo que cobre gente (tabela do PC); com copias na hora, todas
            {
                const u8 *b = r->bits + mulu((u16)estado * r->alt + l, r->larg_b) + (c0 >> 3);
                bits = (b[0] | b[1] << 8) >> (c0 & 7);
                if (!(bits & ((2 << (c1 - c0)) - 1))) continue;
            }
            for (c = c0; c <= c1; c++, bits >>= 1)
            {
                u8 f, p;
                const u16 jc = rem_n && r ? rem_cel(c, l) : j + c;
                if (!(bits & 1) || !(f = tudo ? 3 : frente[jc])) continue;
                for (p = 0; p < 2; p++)
                    if (f >> p & 1)
                    {
                        u16 w = mapa[(p ? plano : 0) + jc];
                        if (tudo && !(w & 0x7FF)) continue;     // celula vazia: nada a cobrir
                        if (r) w = (w & 0xF800) | r->lugar[w & 0x7FF];
                        if (k->n < COB_MAX) { k->cel[k->n] = c | l << 7; k->w[k->n] = w; }
                        k->n++;
                    }
            }
        }
        if (k->n > COB_MAX)                 // nao coube: desenha direto e refaz no proximo quadro
        {
            for (l = l0; l <= l1; l++)
            {
                const s16 sy = l * 8 - 1 - oy;
                u16 j;
                const u8 tudo = o->some >> (l > lm) & 1;
                if ((l <= lm ? o->cima : o->baixo) || sy <= -8 || sy >= 212) continue;
                j = mulu(l, larg);
                for (c = c0; c <= c1; c++)
                {
                    const u16 jc = rem_n && r ? rem_cel(c, l) : j + c;
                    const u8 f = tudo ? 3 : frente[jc];
                    const s16 sx = c * 8 - ox;
                    u8 p;
                    if (!f || sx <= -8 || sx >= 256) continue;
                    for (p = 0; p < 2; p++)
                        if ((f >> p & 1) && n < 60)
                        {
                            u16 w = mapa[(p ? plano : 0) + jc];
                            if (r) w = (w & 0xF800) | r->lugar[w & 0x7FF];
                            SPRITE(n, sx, sy, SPRITE_SIZE(1, 1), w); n++;
                        }
                }
            }
            return n;
        }
    }
    k->px = o->x; k->py = o->y; k->pq = o->carregado;
mostra:
    return mostra_cobre(n, k, ox, oy);
}

static const u8 tiles_do_tam[16] = {1, 2, 3, 4, 2, 4, 6, 8, 3, 6, 9, 12, 4, 8, 12, 16};     // tiles de um sprite pelo tamanho

// Capa recortada (teste do autor, 16/12/2026: o chafariz cortava a cabeca da moca da Feira com o Hero1 encostado nela).
// A capa sao celulas do cenario desenhadas como sprites logo antes de quem ela cobre, e por isso tapavam tambem quem vem
// depois na lista (mais acima na tela), ate onde o dono e transparente. No SNES so o ponto do dono perde para o cenario.
// Celula da capa que encosta em alguem que vem depois na lista: vira um tile novo so com os pontos em que o dono tem desenho.
static u8 masc_q;
volatile u8 masc_desliga;                             // teste: 1 = capa sem recorte (mede o custo: out/atraso_de.py)
static u8 masc_feitos;                      // tiles novos neste quadro (no maximo MASC_POR_QUADRO: o resto espera o proximo)
#define MASC_POR_QUADRO 3
#define MASC_LINHA 150                      // passou desta linha da TV no desenho: a capa fica inteira neste quadro
static u32 vram_linha(u16 tile, u8 y)       // 8 pontos de uma linha do tile, 4 bits cada
{
    vu32 *const ctrl = (vu32 *)VDP_CTRL_PORT;
    vu16 *const dado = (vu16 *)VDP_DATA_PORT;
    u32 v;
    *ctrl = VDP_READ_VRAM_ADDR((u32)tile * 32 + y * 4);
    v = (u32)*dado << 16;
    return v | *dado;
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
    u16 j, t;
    const s8 dx = sx - x, dy = sy - y;
    for (k = 0; k < MASC_N; k++)
    {
        Masc *c = &masc[k];
        if (c->w == w && c->q == o->carregado && c->dono == o->num && c->dx == dx && c->dy == dy && c->vez != 0xFF) { c->vez = masc_q; return masc_tile + k; }
        if ((u8)(masc_q - c->vez) > velho || c->vez == 0xFF) { velho = c->vez == 0xFF ? 0xFF : (u8)(masc_q - c->vez); best = k; }
    }
    if (best == 0xFF || velho < 2 || masc_feitos >= MASC_POR_QUADRO) return 0;      // quadro anterior atrasou: masc_feitos ja vem cheio      // todos em uso neste quadro ou no anterior (na tela): fica sem recorte
    masc_feitos++;
    memset(m, 0, 8);
    SYS_disableInts();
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
        *ctrl = VDP_WRITE_VRAM_ADDR((u32)t * 32);
        for (k = 0; k < 8; k++) { *dado = lin[k] >> 16; *dado = lin[k]; }
    }
    SYS_enableInts();
    masc[best] = (Masc){w, o->carregado, dx, dy, o->num, masc_q};
    return t;
}
static u8 tem_celula(const Cobre *k, u16 cel) { u8 j; if (k->n > COB_MAX) return FALSE; for (j = 0; j < k->n; j++) if (k->cel[j] == cel) return TRUE; return FALSE; }
static void masc_capa(u16 c0, u16 c1, const Objeto *o, const u16 *d, s16 x, s16 y, u16 i, u16 q, const u8 *ordem, s16 ox, s16 oy)
{
    u8 perto[MAX_OBJ], np = 0;
    s16 px0[MAX_OBJ], px1[MAX_OBJ], py0[MAX_OBJ], py1[MAX_OBJ];
    u16 c, j;
    if (c0 == c1 || masc_desliga == 1) return;
    { const u16 v = GET_VCOUNTER; if (v >= MASC_LINHA && v < 224) return; }      // o quadro ja vai tarde: sem recorte, para nao atrasar (o SNES nunca atrasa aqui)
    {                                       // so quem vem depois e encosta no dono (a capa fica no quadro do dono, 8 pontos de folga)
        const s16 x0 = x + (s8)(d[1] >> 8) - 8, x1 = x + (s8)(d[2] >> 8) + 8, y0 = y + (s8)d[1] - 8, y1 = y + (s8)d[2] + 8;
        for (j = i + 1; j < q; j++)
        {
            const Objeto *b = &obj[ordem[j]];
            const u16 *e;
            s16 bx, by;
            if (b->carregado == 0xFFFF) continue;
            e = b->ficha->dados + b->ficha->quadros[b->carregado];
            bx = (b->x >> 4) - cam_x; by = (b->y >> 4) - cam_y;
            if (bx + (s8)(e[2] >> 8) < x0 || bx + (s8)(e[1] >> 8) > x1 || by + (s8)e[2] < y0 || by + (s8)e[1] > y1) continue;
            px0[np] = bx + (s8)(e[1] >> 8) - 8; px1[np] = bx + (s8)(e[2] >> 8); py0[np] = by + (s8)e[1] - 8; py1[np] = by + (s8)e[2];
            perto[np++] = ordem[j];
        }
    }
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
            if (sx > px0[j] && sx <= px1[j] && sy > py0[j] && sy <= py1[j] && !tem_celula(&cob[perto[j]], cel)) acha = 1;    // (se a celula ja cobre o outro, o SNES tambem o esconde ali)
        if (!acha || masc_desliga == 3) continue;
        if (!masc_tile) { masc_tile = aloca_tiles(MASC_N); memset(masc, 0xFF, sizeof(Masc) * MASC_N); }
        if ((t = masc_faz(sp[2], o, d, sx, sy, x, y))) sp[2] = (sp[2] & 0xF800) | t;
    }
}

u16 desenha_objetos(u16 n)
{
    static u8 ordem[MAX_OBJ], vez;
    u16 i, j, k, q = 0, feitos = 0, palavras = 0;
    const Objeto *o = obj;
    {                                       // de baixo para cima; em empate, o de numero maior na frente.
        u8 novos[MAX_OBJ], nn = 0;          // Parte da ordem do quadro anterior (quase sempre ja certa): a arrumacao fica barata
        u32 chave[MAX_OBJ];
        for (i = 0; i < n_obj; i++, o++)
            if (o->tipo < T_SEM_IMAGEM && o->visivel && o->ficha && PERTO(o) && !ESCONDIDO(o)) { if (!visto[i]) novos[nn++] = i; visto[i] = 2; }
            else visto[i] = 0;
        for (j = 0; j < q_ant; j++) if (visto[k = ordem[j]] == 2) { visto[k] = 1; ordem[q++] = k; }
        for (j = 0; j < nn; j++) if (visto[k = novos[j]] == 2) { visto[k] = 1; ordem[q++] = k; }
        for (i = 0; i < q; i++)             // chave unica: altura e numero
        {
            // quem esta atras do cenario (8E 00, so aparece no circulo do portal) fica atras dos outros desenhos: o brilho do pingente
            // (objetos 15-20 da cena 8) passa na frente da Hero2 e do Hero1, como no SNES (teste do autor, 15/12/2026)
            // 8E bits 2-3 (C0:B334): o SNES monta tres listas de sprites, a do 8 na frente, a comum e a do 4 atras; o brilho do pingente
            // (objeto 15, 8E 3B) fica na frente da Hero2 (8E 33) mesmo estando mais acima [CERTO, OAM do SNES no quadro 1900 de out/snes_tp]
            const Objeto *b = &obj[ordem[i]];
            const u32 c = (u32)(b->atras ? 0 : b->lista & 8 ? 3 : b->lista & 4 ? 1 : 2) << 30 | (u32)(u16)(b->y + 0x8000) << 8 | (u8)~ordem[i];     // mesma altura: o de numero menor na frente (129: o Hero1 na frente da Hero3 na entrada, como no SNES) [CERTO: foto]
            const u8 m = ordem[i];
            for (j = i; j && chave[j - 1] < c; j--) { chave[j] = chave[j - 1]; ordem[j] = ordem[j - 1]; }
            chave[j] = c; ordem[j] = m;
        }
        q_ant = q;
    }
    rec_usado = 0; fase_feita = FALSE; masc_q++;
    { static u16 atr0; masc_feitos = atrasos != atr0 ? MASC_POR_QUADRO : 0; atr0 = atrasos; }     // o quadro anterior atrasou: so os recortes ja feitos
    if (++vez >= q) vez = 0;
    for (i = 0, k = vez; i < q; i++, k = k + 1 < q ? k + 1 : 0)
    {
        Objeto *o = &obj[ordem[k]];
        const u16 *d;
        luz_ve(o);
        if (o->atras && circulo && !sem_recorte)
        {
            const u32 c = chave_recorte(o);
            u8 *f = &rec_feito[o->num];
            if (rec_adia[o->num] && !--rec_adia[o->num]) rec_chave[o->num] = 0;
            if (c != rec_chave[o->num])     // mudou o lugar, o quadro ou o circulo: tudo de uma vez
            {
                if ((*f = recorta(o, 0, 255))) { rec_chave[o->num] = c; o->carregado = o->quadro; }
            }
            else if (o->carregado == 0xFFFF && rec_grava) { recorta(o, 0, 255); o->carregado = o->quadro; }     // testes: grava as fases
            else if (o->carregado == 0xFFFF && sem_fases != 1 && cena->elenco[o->elenco].fases) { rec_fase[o->num] |= 0x80; o->carregado = o->quadro; }
            else if ((rec_fase[o->num] & 0x80) && !girou && !fase_feita) { fase_feita = TRUE; fase_pronta(o, c); }
            // as fases vao nos quadros seguintes ao giro, uma por quadro: o quadro do giro ja e o mais cheio da cena (medido, 4 linhas de folga)
            else if (o->carregado != o->quadro) o->carregado = o->quadro;
            // 0xFFFF: so as cores giraram (88). Refazer o recorte a cada giro atrasa o quadro nesta cena (medido, mesmo 12 tiles por tela):
            // o redemoinho fica com as cores paradas, como ja estava antes do recorte (o quadro dele tem 31 tiles e nao passava pela troca de cores)
            continue;
        }
        if (rec_chave[o->num]) { rec_chave[o->num] = 0; o->carregado = 0xFFFF; }      // tinha ido recortado: copia de novo inteiro
        if (o->carregado == o->quadro) continue;
        if (feitos == MONTA_MAX) break;
        d = o->ficha->dados + o->ficha->quadros[o->quadro];
        if (!o->troca)                      // quadro que ja vem pronto do cartucho
        {
            const u16 n = (*d & 255) << 4;
            const Giro *g = (*d & 255) <= MONTA_TAM ? giro_pronto(o) : NULL;
            if (g && n)          // com as cores trocadas pelo roteiro: passa pela tabela
            {
                const u8 *a = (const u8 *)(o->ficha->tiles + ((u32)d[3 + (*d >> 8) * 2] << 3));
                u8 *p = (u8 *)monta[feitos];
                u16 k = n << 1;
                while (k--) *p++ = g->tab[*a++];
                DMA_queueDma(DMA_VRAM, monta[feitos], o->tile * 32, n, 2);
                feitos++; o->carregado = o->quadro;
                continue;
            }
            if (palavras + n > PRONTAS_MAX) break;
            if (n) DMA_queueDma(DMA_VRAM, (void *)(o->ficha->tiles + ((u32)d[3 + (*d >> 8) * 2] << 3)), o->tile * 32, n, 2);
            palavras += n; o->carregado = o->quadro;
            continue;
        }
        if (*d & 255)
        {
            monta_quadro(o, d, monta[feitos]);
            DMA_queueDma(DMA_VRAM, monta[feitos], o->tile * 32, (*d & 255) * 16, 2);
            feitos++;
        }
        o->carregado = o->quadro;
    }
    marca(6);
    const s16 ox = cena->rola ? cam_x : 0, oy = cena->rola ? cam_y - (cena->rola->topo << 3) : 0;
    for (i = 0; i < q; i++)
    {
        const Objeto *o = &obj[ordem[i]];
        const u16 *d;
        s16 x = (o->x >> 4) - cam_x, y = (o->y >> 4) - cam_y;
        u16 s, t = o->tile;
        if (o->carregado == 0xFFFF || x < -64 || x > 320 || y < -16 || y > 300) continue;
        d = o->ficha->dados + o->ficha->quadros[o->carregado];
        s = *d >> 8;
        marca(8);
        const u16 n_capa = n;
        {
            const Cobre *k = &cob[o->num];      // parado: mostra o que ja tinha (a chamada custa mais que a conta)
            if (o->atras && circulo) ;          // dentro do circulo do portal o SNES esconde o cenario (janela): nada do cenario por cima
            else if (o->x != k->px || o->y != k->py || o->carregado != k->pq || k->tipo != (o->cima | o->baixo << 1 | estado << 2 | o->some << 6) || k->n > COB_MAX)
                n = cobre(n, o, o->x >> 4, o->y >> 4, d[1], d[2]);
            else if (k->n) n = mostra_cobre(n, k, ox, oy);
        }
        marca(9);
        masc_capa(n_capa, n, o, d, x, y, i, q, ordem, ox, oy);
        for (d += 3; s--; d += 2, n++)
        {
            if (n > 62) return n;
            SPRITE(n, x + (s8)(d[0] >> 8), y + (s8)d[0], d[1], TILE_ATTR_FULL(o->pal, 1, 0, 0, t));
            t += tiles_do_tam[d[1] & 15];
        }
    }
    return n;
}

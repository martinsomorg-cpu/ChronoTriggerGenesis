// Batalha, como no SNES: no proprio cenario, sem tela separada. Quadro de cima (inimigos, heroi, HP, MP e barra de tempo),
// menu Att./Tech/Item, mao no alvo, caixa de baixo (nome do alvo e premios). Gabarito: out/snes_bt/ (cena 113, quadros 2252 a 4023).
// O quadro e montado ponto a ponto na memoria das letras da caixa (fala_memoria) e vai para as letras da caixa na VRAM.
#pragma GCC optimize("Os")                // a parte fixa do cartucho esta no limite
#include "jogo.h"
#include "batalha_dados.h"
#include "efeitos_tec.h"

#define MAX_INI 6
#define MAX_HER 3
#define ATB_VOLTA(v) (150 - 6 * (v))           // contador do SNES depois de agir (7E:AFAB + k) [CERTO: Hero1 72, Hero3 114, inimigos de velocidade 9: 96]
#define ATB_COMECO(v) (ATB_VOLTA(v) > 72 ? ATB_VOLTA(v) - 71 : 1)     // no comeco da luta [CERTO: Hero1 1, Hero3 43, inimigos 25]
                                            // os outros: 80 * 13 / velocidade [SUPOSICAO]
#define T_JANELA 78                         // da D8 (musica 69 em 2252) ate as janelas comecarem a abrir (2330) [CERTO]
#define LINHA_TXT 19                        // linha de cima das letras no quadro de cima
#define LIVRE (TILE_TEXTO + 192)            // tiles da caixa de baixo (linhas 23 e 24 da tela)
#define T_NUM TILE_CAIXA                    // algarismos do dano (10) e a mao no campo (4), nas cores do Hero1
#define DY (embaixo ? 152 : 0)              // quadro embaixo (D8 com o bit 1): y 160 a 207 no SNES, em vez de 8 a 55 [CERTO: foto da 129]
enum {B_NADA, B_ABRE, B_LUTA, B_VENCEU, B_FECHA, B_PERDEU};
enum {M_NADA, M_MENU, M_ALVO, M_TEC, M_ITEM, M_HER};

typedef struct { u8 obj, ini, vaga, morto, morre, rosa, dir, estado; s16 hp, cx, cy; u16 espera; } Lutador;     // estado (parte 11): 1 dorme (Hypno Wave), 2 provocado (Provoke); acorda ao levar dano     // dir: para onde olhava quando a luta comecou
typedef struct { u8 obj, id, barra, fila; s16 hx, hy; u16 atb; u8 hdir, lento, vel, _v; } Lado;     // vel: a velocidade de agora, guardada no comeco da luta (a conta e cara para cada quadro)     // fila: ja escolheu e espera a vez
static Lutador ini[MAX_INI];
static Lado her[MAX_HER];
static u8 n_ini, n_her, embaixo, msg_vis, aberto, certeiro;
u8 em_batalha;
static u8 fase, acabou, musica_antes, menu, item, alvo, ativo, msg, sujo;
static u16 t;
static s16 f_hp[7], f_mp[7];
static u8 her_nv[7], her_mais[7][5], subiu;                 // subida de nivel: nivel e o que cada atributo ganhou (forca, pontaria, defesa magica, velocidade, vigor)
static u32 her_xp[7]; static u16 her_hpm[7], her_mpm[7];              // XP de cada heroi e os maximos de HP e MP
static inline u16 hpm(u8 k) { return her_hpm[k]; }
static inline u16 mpm(u8 k) { return her_mpm[k]; }                // HP e MP de cada heroi entre as lutas (os maximos vem da ficha da ROM)
static u32 xp, tp;
u16 her_tpf[7]; u8 her_tec[7];              // parte 9: TP que falta para a proxima tecnica (ficha +0x2D do SNES) e quantas o heroi ja sabe
static u8 aprendeu;                         // quem aprendeu tecnica nesta luta (a mensagem depois do nivel)
static struct { u8 quem, alvo, passo, golpe, tipo, arg; u16 t, q; } acao;     // q: quadros desde o comeco da acao (sons das tecnicas no tempo do SNES)    // tipo: 0 ataque, 1 tecnica (arg = qual), 2 item (arg = vaga)      // quem: 0 = nada, 1..3 = heroi k+1, 4+i = inimigo i
static struct { u8 quem, alvo, tipo, arg; } fila[8] __attribute__((aligned(4))); /* copiada de 4 em 4 bytes: endereco impar trava o 68000 */ static u8 n_fila;
static u8 lista[8], n_lista, sel, sub, topo;     // parte 13: topo = primeira linha que aparece (o quadro mostra 3); 0xFE na lista = titulo das duplas
#define TITULO_DUPLA 0xFE
     // tecnicas ou vagas do inventario no menu; sel = a escolhida; sub = 1 tecnica, 2 item     // acoes escolhidas esperando a vez, na ordem
static struct { s16 x, y; u16 v; u8 t; } nums[3];        // dano subindo em cima de quem levou (3: o golpe em todos)
static u8 num_k;
#define NUM nums[num_k]
static u8 pisca_obj = NADA, pisca_t;
static u16 dano_pre;                       // o atingido fica branco por um instante (a faisca do golpe; SNES 750 na 129)
static u32 *buf;

void restaura(u8 o)                         // F9 = HP, FA = MP, F8 = os dois (C0:3E6E), em todos os herois
{
    u8 k;
    for (k = 0; k < 7; k++) { if (o & 1) f_hp[k] = hpm(k); if (o & 2) f_mp[k] = mpm(k); }
}
static u8 insc_id[MAX_OBJ], insc_vaga[MAX_OBJ];     // 83 de cada objeto: qual inimigo (NADA = nenhum) e a vaga; a floresta (119) tem 24
void batalha_limpa(void) { n_ini = 0; acabou = 0; memset(insc_id, NADA, sizeof(insc_id)); }
u8 equipo[7][4], tab_mais[7][7];
u8 cura_heroi(u8 k, u8 o, u16 q, u8 rev)    // item fora da batalha [SUPOSICAO: sem reviver, quem caiu nao recebe cura, como no SNES]
{
    u8 m = 0;
    if (rev) { if (f_hp[k] > 0) return 0; f_hp[k] = min(hpm(k), q ? q : hpm(k)); return 1; }
    if (f_hp[k] <= 0) return 0;
    if ((o & 0x80) && f_hp[k] < hpm(k)) { f_hp[k] = q ? min(hpm(k), f_hp[k] + q) : hpm(k); m = 1; }
    if ((o & 0x40) && f_mp[k] < mpm(k)) { f_mp[k] = q ? min(mpm(k), f_mp[k] + q) : mpm(k); m = 1; }
    return m;
}
u8 arma_de(u8 k) { return equipo[k][2] < 0x5B ? b_arma[equipo[k][2]] : 0; }
void atributos_de(u8 k, u8 *a)              // [CERTO: medido no SNES para poder, pontaria, arma e acessorio; ver batalha.py]
{
    static const u8 bit[7] = {0x80, 0x20, 0x40, 0x04, 0x10, 0x08, 0x02};
    const u8 n = her_nv[k] - b_herois[k].nivel, ac = equipo[k][3] - 0x95, *e = equipo[k];
    u8 i, w;
    for (i = 0; i < 7; i++) a[i] = min(99, (n ? b_base7[k][i] + (u16)(her_nv[k] - 1) * b_cresce7[k][i] / 100 : b_ficha7[k][i]) + tab_mais[k][i]);   // parte 9: a conta da subida do SNES (batalha.py)
    if (ac < 0xBC - 0x95 && b_acess[ac])
        for (i = 0; i < 7; i++) if (b_bonus[b_acess[ac]][0] & bit[i]) a[i] = min(99, a[i] + b_bonus[b_acess[ac]][1]);
    w = arma_de(k);
    a[A_ATAQUE] = k == 1 || k == 2 ? (a[A_PONTARIA] + w) * 2 / 3 : (4 * a[A_FORCA] + w * 5 / 3) / 3;   // Hero2 e Hero3 atiram
    a[A_DEFESA] = min(255, a[A_VIGOR] + (e[0] < 0x95 ? b_armadura[e[0]] : 0) + (e[1] < 0x95 ? b_armadura[e[1]] : 0));
}
void batalha_novo_jogo(void) { u8 k; memcpy(equipo, b_equipo, sizeof(equipo)); memset(tab_mais, 0, sizeof(tab_mais)); for (k = 0; k < 7; k++) { f_hp[k] = b_herois[k].hp; f_mp[k] = b_herois[k].mp; her_hpm[k] = b_herois[k].hpm; her_mpm[k] = b_herois[k].mpm; her_nv[k] = b_herois[k].nivel; her_xp[k] = b_xp_ficha[k]; memset(her_mais[k], 0, 5); her_tpf[k] = b_tp_ini[k]; her_tec[k] = 0; } xp = tp = 0; em_batalha = 0; batalha_limpa(); }

void batalha_inscreve(u8 o, u8 id, u8 vaga)
{
    u8 i, k = NADA - 1;                     // NADA - 1: inimigo que ainda nao fazemos (fica de fora, como antes)
    for (i = 0; i < N_INIMIGOS; i++) if (b_inimigos[i].id == id) k = i;
    insc_id[o] = k; insc_vaga[o] = vaga;
}

static void escala(void)                    // quem luta: os inimigos que estao a vista, na tela, pela ordem das vagas [SUPOSICAO: as vagas se repetem entre os bandos da 119]
{
    u8 i, v;
    n_ini = 0;
    for (v = 0; v < 16 && n_ini < MAX_INI; v++)
        for (i = 0; i < n_obj && n_ini < MAX_INI; i++)
        {
            const Objeto *o = &obj[i];
            const s16 sx = (o->x >> 4) - cam_x, sy = (o->y >> 4) - cam_y;
            if (insc_id[i] == NADA || insc_vaga[i] != v || !o->visivel || o->tipo == T_FORA || sx < -16 || sx > 272 || sy < 0 || sy > 256) continue;
            ini[n_ini].obj = i; ini[n_ini].ini = insc_id[i] == NADA - 1 ? NADA : insc_id[i]; ini[n_ini].vaga = v; n_ini++;
        }
    n_her = 0;                              // os herois: o lider e quem vem atras, na ordem do grupo
    for (i = 0; i < MAX_HER; i++)
    {
        const u8 ob = i ? seguidor[i - 1] : lider;
        if (ob == NADA || grupo[i] == NADA || grupo[i] > 6) continue;
        her[n_her].obj = ob; her[n_her].id = grupo[i]; n_her++;
    }
}

// ------------------------------------------------------------------ desenho do quadro
// Linhas de tiles: 1 a 6 (quadro de cima) e 23, 24 (caixa de baixo), uma marca por linha (bit 0 = linha 1 ... bit 6 = 23, bit 7 = 24).
// O 68000 nao da conta de refazer tudo num quadro (a cena 113 ja usa um terco dele): 'pede' marca a linha, cada quadro refaz uma
// a partir do estado (refaz) e a seguinte vai para a VRAM (envia, 1 KB por quadro).
static u16 pend; static u8 lin;             // pend: bits 0-5 = metade esquerda das linhas 1-6, 6 e 7 = linhas 23 e 24, 8-13 = metade direita; lin: linha sendo refeita
static const u8 *baixo_txt, *baixo_fig; static u32 baixo_val; static u8 baixo_w;
static u8 lut_v[16], lut_m[16], lut_corpo = 0xFF;
static u8 bit_linha(u8 r) { return r <= 6 ? 1 << (r - 1) : r == 23 ? 0x40 : 0x80; }
static u32 *tile_de(u8 r, u8 c) { return buf + (((r <= 6 ? (r - 1) << 5 : 192 + ((r - 23) << 5)) + c) << 3); }
static void pede(u16 bits) { pend |= bits; }

static void janela(u8 r, const u8 *linhas, u8 c0, u8 c1)     // fundo e borda da caixa de dialogo na linha r, colunas c0 a c1
{
    const u16 *m = &mapa_caixa[linhas[r <= 6 ? r - 1 : r - 23] * 32];
    u32 *d = tile_de(r, c0);
    u8 c;
    for (c = c0; c <= c1; c++)
    {
        const u32 *f = &tiles_caixa[(m[c == c0 ? 0 : c == c1 ? 31 : ((c - c0 - 1) & 3) + 1] & 0x7FF) << 3];
        d[0] = f[0]; d[1] = f[1]; d[2] = f[2]; d[3] = f[3]; d[4] = f[4]; d[5] = f[5]; d[6] = f[6]; d[7] = f[7]; d += 8;
    }
}

static void letra(s16 x, s16 y, u8 c, u8 corpo)        // letra 8x8 do SNES em x multiplo de 8: 3 = corpo, 1 = sombra, 2 = cinza
{
    const u8 *g = &b_glifos[(c - 0xA0) << 4];
    u8 r;
    if (c < 0xA0) return;
    if (corpo != lut_corpo)                 // 2 pontos por byte: tabela das 16 combinacoes, para a cor do corpo
    {
        const u8 cor[4] = {0, 6, 8, corpo};
        for (r = 0; r < 16; r++) { lut_v[r] = cor[r >> 2] << 4 | cor[r & 3]; lut_m[r] = (r >> 2 ? 0xF0 : 0) | (r & 3 ? 0x0F : 0); }
        lut_corpo = corpo;
    }
    {
        const s16 de = max(y, lin << 3), ate = min(y + 8, (lin << 3) + 8);
        u8 *b;
        if (de >= ate) return;
        g += (de - y) << 1;
        b = (u8 *)(tile_de(lin, x >> 3) + (de & 7));
        for (r = ate - de; r; r--, g += 2, b += 4)
    {
        if (!(g[0] | g[1])) continue;
        b[0] = (b[0] & ~lut_m[g[0] >> 4]) | lut_v[g[0] >> 4];
        b[1] = (b[1] & ~lut_m[g[0] & 15]) | lut_v[g[0] & 15];
        b[2] = (b[2] & ~lut_m[g[1] >> 4]) | lut_v[g[1] >> 4];
        b[3] = (b[3] & ~lut_m[g[1] & 15]) | lut_v[g[1] & 15];
    }
    }
}

static s16 escreve(s16 x, s16 y, const u8 *s, u8 corpo, u32 valor)    // 0xFE = o numero; 0xFF = proxima linha
{
    const s16 x0 = x;
    for (; *s; s++)
    {
        if (*s == 0xFF) { x = x0; y += 12; continue; }
        if ((u16)(lin * 8 + 7 - y) > 14) { if (*s != 0xFE) x += 8; continue; }     // linha de texto fora da linha de tiles
        if (*s == 0xFE)
        {
            u8 d[10], n = 0;
            do { d[n++] = valor % 10; valor /= 10; } while (valor);
            while (n) { letra(x, y, 0xD4 + d[--n], corpo); x += 8; }
            continue;
        }
        letra(x, y, *s, corpo); x += 8;
    }
    return x;
}

static void numero_dir(s16 x, s16 y, u16 v)             // alinhado a direita: o ultimo algarismo acaba em x
{
    do { x -= 8; letra(x, y, 0xD4 + v % 10, 2); v /= 10; } while (v);
}

// Rotulos HP (x 152) e MP (x 183), 6 linhas a partir de y 12, ja em grupos de 8 pontos (b_rot, de batalha.py)
static u32 nib(u32 x) { return ((x | x >> 1 | x >> 2 | x >> 3) & 0x11111111UL) * 15; }    // 15 em cada ponto que nao e 0
static void rotulo(u8 k, s16 x)
{
    u8 j, g;
    for (j = 0; j < 6; j++)
    {
        const u8 y = 12 + j;
        u32 *d;
        if ((y >> 3) != lin) continue;
        d = tile_de(lin, x >> 3) + (y & 7);
        for (g = 0; g < 3; g++, d += 8) *d = (*d & ~nib(b_rot[k][j][g])) | b_rot[k][j][g];
    }
}

// Barra de tempo: 41x9 pontos em x 204, y 18 (colunas de tiles 25 a 30, linhas 2 e 3), montada 8 pontos de cada vez.
// Onde a vazia tem ponto, a cheia tambem tem (batalha.py): encher por cima nunca deixa resto. Tabelas na ROM, nao na RAM:
// a memoria do Mega Drive esta no limite (sem folga o SGDK fica sem a fila de copias para o video e o jogo para no Battle Mode) [CERTO]
static u32 faixa(s16 lo, s16 hi)            // pontos lo..hi-1 de um grupo de 8 (0 a 8)
{
    if (lo < 0) lo = 0;
    if (hi > 8) hi = 8;
    if (hi <= lo) return 0;
    return (0xFFFFFFFFUL >> (lo << 2)) & (hi >= 8 ? 0xFFFFFFFFUL : ~(0xFFFFFFFFUL >> (hi << 2)));
}
static void barra_desenha(u8 k)            // barra do heroi k: linhas de pontos 18 + 12k a 26 + 12k do buffer, onde estiver
{
    u8 j, g;
    const u8 barra = her[k].barra;
    for (j = 0; j < 9; j++)
    {
        const u8 y = 18 + 12 * k + j;
        u32 *d;
        if (lin && (y >> 3) != lin) continue;
        d = tile_de(y >> 3, 25) + (y & 7);
        for (g = 0; g < 6; g++, d += 8)
        {
            const u32 c = barra >= 32 ? 0xFFFFFFFFUL : faixa(8 - g * 8, 8 + barra - g * 8);  // ponto i da barra = ponto i + 4 do grupo; cheia de 4 a 4 + barra
            const u32 m = (nib(b_g_cheia[j][g]) & c) | (nib(b_g_vazia[j][g]) & ~c);
            *d = (*d & ~m) | (b_g_cheia[j][g] & c & m) | (b_g_vazia[j][g] & ~c & m);
        }
    }
    sujo |= (lin ? bit_linha(lin) : 0) | bit_linha((18 + 12 * k) >> 3) | bit_linha((26 + 12 * k) >> 3);
}

static void figura(s16 x0, s16 y0, const u8 *px, u8 w, u8 h)     // faixa tirada da foto do SNES (cores da caixa; 0 = deixa o fundo)
{
    u8 i, j;
    for (j = 0; j < h; j++)
    {
        const s16 y = y0 + j;
        u32 *d;
        if ((y >> 3) != lin) continue;
        d = tile_de(lin, 0) + (y & 7);
        for (i = 0; i < w; i++)
        {
            const u8 c = px[j * w + i];
            const s16 x = x0 + i;
            u32 *q;
            u8 sh;
            if (!c) continue;
            q = d + ((x >> 3) << 3); sh = (7 - (x & 7)) << 2;
            *q = (*q & ~(15UL << sh)) | ((u32)c << sh);
        }
    }
}

static void refaz(u8 r, u8 lado)            // meia linha de tiles (0 = colunas 0 a 11, 1 = 12 a 31) ou uma linha da caixa de baixo, a partir do estado
{
    lin = r;
    if (r >= 23)
    {
        janela(r, b_baixo_linhas, 0, 31);
        if (baixo_fig) figura(8, 190, baixo_fig, baixo_w, MSG_ALT);
        else if (baixo_txt) escreve(8, 190, baixo_txt, 2, baixo_val);
    }
    else if (menu >= M_TEC && (menu != M_ALVO))
    {
        u8 i;
        if (sub == 1)                       // Tech: nome a esquerda, MP de cada heroi e o custo a direita (foto 129_tec145)
        {
            janela(r, b_hud_linhas, 0, 21); janela(r, b_hud_linhas, 22, 31);
            for (i = topo; i < n_lista && i < topo + 3; i++)     // parte 13: o titulo <Double Technique> antes das duplas, tirado da foto do SNES (out/snes_bt/tec_dupla.png)
                if (lista[i] == TITULO_DUPLA) figura(22, LINHA_TXT + 12 * (i - topo), b_msgs[3], b_msgs_w[3], 9);
                else escreve(48, LINHA_TXT + 12 * (i - topo), b_tecs[lista[i]].nome, 2, 0);
            if (r <= 2) rotulo(1, 191);
            for (i = 0; i < n_her; i++)
            {
                const s16 y = LINHA_TXT + 12 * i;
                numero_dir(208, y, f_mp[her[i].id]); letra(216, y, 0xEB, 2);
                if (i == ativo && n_lista) numero_dir(240, y, b_tecs[lista[sel]].mp);
            }
        }
        else                                // Item: nome, quantidade e o titulo (foto da 129)
        {
            static const u8 titulo[] = {0xA8, 0xCD, 0xBE, 0xC6, 0};
            janela(r, b_hud_linhas, 0, 31);
            for (i = 0; i < n_lista; i++)
            {
                const s16 y = LINHA_TXT + 12 * i;
                u8 nm[12], j;
                const u8 *f = nomes_itens[item_num[lista[i]]];
                for (j = 0; j < 11 && f[j] != 0xFF; j++) nm[j] = f[j] + 0xA0;   // as letras das falas seguem a ordem do SNES (+ 0xA0 = a da batalha)
                nm[j] = 0;
                escreve(16, y, nm, 2, 0); letra(80, y, 0xE3, 2); numero_dir(104, y, item_qtd[lista[i]]);
            }
            escreve(176, LINHA_TXT, titulo, 2, 0);
        }
    }
    else if (!lado)
    {
        u8 i, j;
        janela(r, b_hud_linhas, 0, 11);
        for (i = j = 0; i < n_ini; i++)     // um nome por tipo de inimigo vivo
        {
            u8 k;
            if (ini[i].ini == NADA || ini[i].morto) continue;
            for (k = 0; k < i && (ini[k].ini != ini[i].ini || ini[k].morto); k++);
            if (k < i) continue;
            escreve(8, LINHA_TXT + 12 * j++, b_inimigos[ini[i].ini].nome, 2, 0);
        }
        if (menu)
        {
            janela(r, b_hud_linhas, 0, 6);
            escreve(16, LINHA_TXT, b_txt_menu, 2, 0);
        }
    }
    else
    {
        u8 i, k, nome[6];
        janela(r, b_hud_linhas, 12, 31);
        if (r <= 2) { rotulo(0, 152); rotulo(1, 183); }
        for (k = 0; k < n_her; k++)         // um heroi a cada 12 pontos (SNES: 49:6 e 75:14 na 129)
        {
            const s16 y = LINHA_TXT + 12 * k;
            const u8 id = her[k].id;
            if (r < (18 + 12 * k) >> 3 || r > (27 + 12 * k) >> 3) continue;
            barra_desenha(k);
            for (i = 0; i < 5 && nome_heroi[id][i] != 0xFF; i++) nome[i] = nome_heroi[id][i] + 0xA0;   // as letras das falas seguem a ordem do SNES (ORD, converter.py)
            nome[i] = 0;
            escreve(104, y, nome, her[k].barra >= 32 && acao.quem != k + 1 && !her[k].fila && f_hp[id] > 0 ? 2 : 8, 0);
            numero_dir(176, y, f_hp[id]); letra(176, y, 0xE3, 2); numero_dir(200, y, f_mp[id]);
        }
    }
    sujo |= bit_linha(r);
    lin = 0;
}

static void monta_quadro(void) { pede(0x3F3F); }        // quadro de cima inteiro
static void esquerda(void) { pede(0x003F); }            // nomes dos inimigos e menu
static void desenha_heroi(u8 k)             // nome, HP, MP e barra do heroi k (metade direita das linhas dele)
{
    u8 r;
    for (r = (18 + 12 * k) >> 3; r <= (27 + 12 * k) >> 3; r++) pede(0x100 << (r - 1));
}

static void muda_barra(u8 k, u8 b)
{
    const u8 antes = her[k].barra;
    her[k].barra = b;
    if (b > antes && b < 32) barra_desenha(k);
    else desenha_heroi(k);                  // cheia (o nome acende) ou zerada
}

static u32 xp_ate(u8 nv) { u32 s = 0; u8 L; for (L = 2; L <= nv; L++) s += b_xp_nivel[L]; return s; }   // XP somado para chegar ao nivel (Hero1 1 -> 2: 20)
void ficha_de(u8 k, Status *f)              // para o menu do jogo
{
    f->hp = f_hp[k]; f->mp = f_mp[k]; f->hpm = her_hpm[k]; f->mpm = her_mpm[k]; f->nv = her_nv[k]; f->xp = her_xp[k];
    memcpy(f->mais, her_mais[k], 5);
}
u32 xp_falta(u8 k) { const u32 a = xp_ate(her_nv[k] + 1); return a > her_xp[k] ? a - her_xp[k] : 0; }
static u8 sobe(const u8 *p, u8 nv) { u8 i; for (i = 0; i < 6; i += 2) if (nv <= p[i]) return p[i + 1]; return p[7]; }    // pares (ate o nivel, quanto sobe) [SUPOSICAO: o nivel novo conta]

static void da_xp(u32 x)                    // cada heroi vivo do grupo ganha todo o XP; quem cai nao ganha [CERTO]; o HP atual nao sobe [CERTO]
{
    u8 k, i;
    subiu = 0;
    for (k = 0; k < n_her; k++)
    {
        const u8 id = her[k].id;
        if (f_hp[id] <= 0) continue;
        her_xp[id] += x;
        while (her_nv[id] < 99 && her_xp[id] >= xp_ate(her_nv[id] + 1))
        {
            her_nv[id]++;
            her_hpm[id] = min(999, her_hpm[id] + sobe(b_hp_sobe[id], her_nv[id]));
            her_mpm[id] = min(99, her_mpm[id] + sobe(b_mp_sobe[id], her_nv[id]));
            subiu |= 1 << k;
        }
        for (i = 0; i < 5; i++) her_mais[id][i] = (u16)(her_nv[id] - b_herois[id].nivel) * b_cresce[id][i] / 100;
    }
}

static void caixa_baixo(const u8 *s, u32 v)
{
    baixo_txt = s; baixo_val = v; baixo_fig = NULL;
    pede(0xC0);
    msg_vis = TRUE;
}

static void mostra_fig(u8 k) { baixo_fig = b_msgs[k]; baixo_w = b_msgs_w[k]; baixo_txt = NULL; pede(0xC0); msg_vis = TRUE; }

static u8 tb[32];
static void caixa_alvo(u8 k)                // nome do alvo; com o HP dele depois do primeiro dano ("Inimigo1  42/60" na 129) [SUPOSICAO: a regra]
{
    const Lutador *l = &ini[k];
    const Inimigo *e = &b_inimigos[l->ini];
    u8 n = 0, i;
    for (i = 0; i < 11 && e->nome[i]; i++) tb[n++] = e->nome[i];
    if (l->hp < e->hp)
    {
        u8 d[5], m = 0;
        u16 v = l->hp;
        tb[n++] = 0xEF; tb[n++] = 0xEF;
        do { d[m++] = v % 10; v /= 10; } while (v);
        while (m) tb[n++] = 0xD4 + d[--m];
        tb[n++] = 0xE0; v = e->hp;
        do { d[m++] = v % 10; v /= 10; } while (v);
        while (m) tb[n++] = 0xD4 + d[--m];
    }
    tb[n] = 0;
    caixa_baixo(tb, 0);
}

static void faixas(u8 k)                    // linhas da tela com as janelas: quadro (aberto k de 10) e caixa da mensagem; a de cima vai em caixa_on
{
    const u8 c = embaixo ? 184 : 32;
    const u16 lo = c - k * 24 / 10, hi = c + k * 24 / 10;
    caixa2_on = 0;
    if (!k) { caixa_on = 0; return; }
    if (!msg_vis || k < 10) { caixa_on = lo; caixa_off = hi; }
    else if (embaixo) { caixa_on = 8; caixa_off = 32; caixa2_on = lo; caixa2_off = hi; }
    else { caixa_on = lo; caixa_off = hi; caixa2_on = 184; caixa2_off = 208; }
}

static void envia(void)                     // refaz 1 linha e manda 1 linha (1 KB) por quadro: o processador para durante a copia
{
    u8 r;
    for (r = 0; r < 14; r++)
        if (pend & (1 << r)) { pend &= ~(1 << r); refaz(r < 6 ? r + 1 : r < 8 ? r + 17 : r - 7, r >= 8); break; }
    for (r = 0; r < 8; r++)
        if (sujo & (1 << r))
        {
            DMA_queueDma(DMA_VRAM, tile_de(r < 6 ? r + 1 : r + 17, 0), (r < 6 ? TILE_TEXTO + (r << 5) : LIVRE + ((r - 6) << 5)) * 32, 32 * 16, 2);
            sujo &= ~(1 << r);
            break;
        }
}

static u8 perto(u16 c)                      // cor do Hero1 mais parecida
{
    u8 k, m = 1;
    u16 melhor = 999;
    for (k = 1; k < 16; k++)
    {
        const u16 p = paleta[48 + k];
        const u16 d = abs((s16)(p & 15) - (c & 15)) + abs((s16)(p >> 4 & 15) - (c >> 4 & 15)) + abs((s16)(p >> 8 & 15) - (c >> 8 & 15));
        if (d < melhor) { melhor = d; m = k; }
    }
    return m;
}

static void tiles_campo(void)               // algarismos do dano e mao do alvo nas cores do Hero1 (fora das faixas a paleta 3 e a dele)
{
    static u32 t[14 * 8];
    u8 cor[16], i, r, k;
    const u8 claro = perto(0xEEE), escuro = perto(0x222), cinza = perto(0xAAA);
    for (i = 0; i < 10; i++)
        for (r = 0; r < 8; r++)
        {
            const u16 v = b_glifos[((0xD4 - 0xA0 + i) << 4) + 2 * r] << 8 | b_glifos[((0xD4 - 0xA0 + i) << 4) + 2 * r + 1];
            u32 w = 0;
            for (k = 0; k < 8; k++) { const u8 c = v >> (14 - 2 * k) & 3; w = w << 4 | (c == 3 ? claro : c == 1 ? escuro : c ? cinza : 0); }
            t[i * 8 + r] = w;
        }
    for (i = 0; i < 16; i++) cor[i] = i ? perto(pal_caixa[i]) : 0;
    for (i = 0; i < 32; i++)
    {
        u32 w = 0, v = tiles_mao[i];
        for (k = 0; k < 8; k++, v <<= 4) w = w << 4 | cor[v >> 28];
        t[80 + i] = w;
    }
    DMA_queueDma(DMA_VRAM, t, T_NUM * 32, 14 * 16, 2);
}

static void poe_janelas(void)               // camada da caixa: quadro de cima nas linhas 1 a 6, caixa de baixo nas 23 a 25
{
    u8 r, c;
    const u8 q = embaixo ? 19 : 0, m = embaixo ? 1 : 23;   // quadro nas linhas 1 a 6 (ou 20 a 25) e mensagem nas 23 a 25 (ou 1 a 3)
    for (r = 1; r <= 6; r++)
        for (c = 0; c < 32; c++) VDP_setTileMapXY(WINDOW, TILE_ATTR_FULL(PAL3, 1, 0, 0, TILE_TEXTO + ((r - 1) << 5) + c), c, r + q);
    for (c = 0; c < 32; c++)
    {
        VDP_setTileMapXY(WINDOW, TILE_ATTR_FULL(PAL3, 1, 0, 0, LIVRE + c), c, m);
        VDP_setTileMapXY(WINDOW, TILE_ATTR_FULL(PAL3, 1, 0, 0, LIVRE + 32 + c), c, m + 1);
        VDP_setTileMapXY(WINDOW, mapa_caixa[9 * 32 + c] + TILE_CAIXA, c, m + 2);
    }
}

// ------------------------------------------------------------------ movimento
static void vira(Objeto *o, s16 x, s16 y)
{
    const s16 dx = x - o->x, dy = y - o->y;
    o->dir = abs(dx) >= abs(dy) ? (dx < 0 ? ESQ : DIR) : (dy < 0 ? CIMA : BAIXO);
}

static u8 vai(Objeto *o, s16 x, s16 y, s16 v)          // v em 1/16 de ponto por quadro; TRUE quando chegou
{
    const s16 dx = x - o->x, dy = y - o->y, m = max(abs(dx), abs(dy));
    if (m <= v) { o->x = x; o->y = y; frente_aqui(o); return TRUE; }
    o->x += (s32)dx * v / m; o->y += (s32)dy * v / m;
    frente_aqui(o);         // antes ficava a frente de onde a luta comecou: o Hero1 na ponta da ponte saia cortado pela grade (teste do autor, foto 2) [SUPOSICAO: o SNES acerta como no mapa]
    return FALSE;
}

static void uma_vez(Objeto *o, u8 n) { anima(o, n, A_VEZES); o->vezes = 2; }
static void fixa(Objeto *o, u8 n) { o->modo = A_LIVRE; anima(o, n, A_FIXA); }

static void mostra_dano(const Objeto *o, u16 v)
{
    s16 y = (o->y >> 4) - cam_y - 28;
    NUM.x = (o->x >> 4) - cam_x; NUM.y = embaixo ? max(36, min(y, 140)) : max(64, y); NUM.v = v; NUM.t = 1;   // fora do quadro e da mensagem
}

static void pisca(const Objeto *o)          // o atingido fica branco 4 quadros (as 15 cores clareiam ate o branco) [SUPOSICAO: quantos quadros]
{
    if (pisca_obj != NADA) cor_volta(&obj[pisca_obj]);
    pisca_obj = cor_some((Objeto *)o, 0x40, 0x1F, 0xFF, 0) ? o->num : NADA; pisca_t = 4;
}

static u8 vivo(u8 k) { return ini[k].ini != NADA && !ini[k].morto && !ini[k].morre; }
static u8 heroi_vivo(u8 k) { return f_hp[her[k].id] > 0; }
static u8 vel_de(u8 k) { u8 a[9]; atributos_de(k, a); return a[A_VELOCIDADE]; }
static u16 atb_cheio(const Lado *hd) { return ATB_VOLTA(hd->vel) << hd->lento; }
static u8 atb_acc, ini_agiu, ini_folga = 255;

static u8 proximo_vivo(u8 k, s8 passo)
{
    u8 i;
    for (i = 0; i < n_ini; i++) { k = (k + n_ini + passo) % n_ini; if (vivo(k)) return k; }
    return NADA;
}

// ------------------------------------------------------------------ dano (SNES C1:D2DE a DCED; ver ferramentas/batalha.py) [CERTO]
static u16 sorteia(u16 n) { return random() % (n + 1); }
static u16 dano(u32 bruto, u16 defesa, u16 extra)
{
    const u32 d = (bruto * (256 - min(defesa, 255)) >> 8) + extra;
    return d ? d : 1;
}
static u16 dano_heroi(u8 k, const Lutador *l)          // ataque basico do heroi k no inimigo l
{
    const Heroi_dados *h = &b_herois[her[k].id];
    u8 a[9];
    u16 fo, po, w;
    atributos_de(her[k].id, a); fo = a[A_FORCA]; po = a[A_PONTARIA]; w = arma_de(her[k].id);
    const u32 b = h->tipo == 2 ? (u32)(po * 8 + w * 8) * h->p / 18 : (u32)(fo * 12 + w * 5) * h->p / 18;
    u16 d = dano(b, b_inimigos[l->ini].df, sorteia(h->tipo == 2 ? po / 3 : fo / 3));
    certeiro = !(random() % 10);            // golpe certeiro: o dobro (9 -> 18 na 129) [CERTO]; a chance [SUPOSICAO: 1 em 10]
    if (certeiro) d *= 2;
    return d;
}
static u16 dano_inimigo(const Lutador *l, const Golpe *g, u8 k)
{
    const Inimigo *e = &b_inimigos[l->ini];
    u8 a[9];
    atributos_de(her[k].id, a);
    return dano((u32)e->atk * 2 * g->p / 18, g->defesa == 0x3C ? a[A_DEFESA_MAGICA] * 5 / 2 : a[A_DEFESA], sorteia(e->atk / 5 + 1));
}

// ------------------------------------------------------------------ acoes
static u8 lado_de(u8 id) { u8 k; for (k = 0; k < n_her; k++) if (her[k].id == id) return k; return NADA; }
static u8 dupla_pronta(const Tecnica *t)    // parte 11: dupla so com o par no grupo, vivo, pronto e sabendo a tecnica dele [SUPOSICAO: pronto]
{
    u8 k;
    if (t->par == 255) return 1;
    k = lado_de(t->par);
    return k != NADA && heroi_vivo(k) && her_tec[t->par] > t->tp2 && her[k].atb >= atb_cheio(&her[k]) && !her[k].fila && f_mp[t->par] >= t->mp2;
}
static void dupla_paga(const Tecnica *t)    // o par paga o MP dele e perde a vez
{
    const u8 k = t->par == 255 ? NADA : lado_de(t->par);
    if (k == NADA) return;
    f_mp[t->par] -= t->mp2; her[k].atb = 0; desenha_heroi(k);
}

// Parte 12: efeitos visuais das tecnicas, gravados do SNES (ferramentas/efeitos_tec.py, dados no banco EF_BANCO, vaga 3 do processador).
// O quadro do efeito segue o acao.q (o mesmo relogio dos sons, contado do A); a posicao e relativa aos pes do alvo no comeco da acao.
static const EfTec *ef_tec;
static u8 ef_fig, ef_ok;
static u16 ef_tile, ef_passo;
static s16 ef_ax, ef_ay;
static const s16 *ef_cam; static u16 ef_golpe, ef_c0, ef_nc; static u8 ef_bateu;     // golpe e caminho de quem usa, do SNES (valem mesmo depois do efeito sumir)
static void ef_comeca(void)
{
    const Objeto *o;
    ef_tec = NULL; ef_golpe = ef_nc = 0; ef_bateu = 0;
    if (!ef_ok || (acao.tipo != 1 && acao.tipo != 3) || acao.arg >= 10 || !ef_tecs[acao.arg]) return;
    o = acao.tipo == 3 ? &obj[her[acao.alvo].obj] : &obj[ini[acao.alvo].obj];
    ef_tec = ef_tecs[acao.arg]; ef_passo = 0; ef_fig = 255;
    ef_ax = (o->x >> 4) - cam_x; ef_ay = (o->y >> 4) - cam_y;
    if (acao.tipo == 1) { ef_golpe = ef_tec->golpe; ef_c0 = ef_tec->c0; ef_nc = ef_tec->n_c; ef_cam = ef_tec->cam; }
}

static void heroi_age(void)                 // ataque basico: golpe (corre ate o alvo, bate e volta, 2430 a 2535 na 113) ou tiro (de onde esta)
{
    const u8 k = acao.quem - 1;
    Lado *hd = &her[k];
    Objeto *h = &obj[hd->obj], *e = &obj[ini[acao.alvo].obj];
    const u8 tiro = b_herois[hd->id].tipo == 2;
    const s16 lado = e->x < h->x ? 18 * 16 : -18 * 16;
    if (!acao.q) ef_comeca();
    else if (ef_tec && acao.q > ef_tec->fim) ef_tec = NULL;
    acao.t++;
    if (acao.tipo == 1 || acao.tipo == 3)       // tecnica: os sons no tempo medido no SNES, contados do comeco (parte 11, out/sn_tec29.py)
    {
        const Tecnica *tc = &b_tecs[acao.arg];
        if (acao.q == tc->atraso) efeito(tc->som);
        if (tc->som2 && acao.q == tc->atraso2) efeito(tc->som2);
    }
    acao.q++;
    if (acao.tipo == 2 || acao.tipo == 3)   // item (tabela da ROM: Item1 50, Mid 200...; Revive levanta quem caiu) ou tecnica de cura no heroi escolhido
    {
        Lado *a = &her[acao.alvo];
        const u8 id = a->id;
        static u8 id_item;
        if (acao.t == 1)
        {
            if (acao.tipo == 2) { id_item = item_num[acao.arg]; perde_item(id_item); }
            else { f_mp[hd->id] -= b_tecs[acao.arg].mp; desenha_heroi(k); dupla_paga(&b_tecs[acao.arg]); }
        }
        if (acao.t == 30)
        {
            s16 c = 0;
            if (acao.tipo == 3) { u8 at[9]; atributos_de(hd->id, at); if (heroi_vivo(acao.alvo)) c = (u16)b_tecs[acao.arg].p * (at[A_MAGIA] + 10) / 4; }   // [SUPOSICAO: a conta da cura]
            else
            {
                const u8 *u = b_uso + 4 * (id_item - 0xBD);
                if (u[0] == 0x80 && heroi_vivo(acao.alvo)) c = u[3] ? u[2] * u[3] : 9999;
                else if (u[0] == 0x04 && !heroi_vivo(acao.alvo) && id_item == 0xC7) { f_hp[id] = 1; c = 99; }   // Revive [SUPOSICAO: volta com pouco HP]
                if (u[0] == 0x80 && (u[1] & 0x40) && !(u[1] & 0x80)) { f_mp[id] = min(f_mp[id] + (u[3] ? u[2] * u[3] : 999), her_mpm[id]); c = 0; desenha_heroi(acao.alvo); }   // Item2: o MP
            }
            if (c) { f_hp[id] = min(f_hp[id] + c, hpm(id)); mostra_dano(&obj[a->obj], min(c, hpm(id))); desenha_heroi(acao.alvo); }
        }
        if (acao.t >= 60 && (acao.tipo != 3 || acao.q > b_tecs[acao.arg].atraso2) && !ef_tec) acao.quem = 0;     // parte 12: e o efeito acabar      // cura: espera o segundo som (Tec3: 82)
        return;
    }
    switch (acao.passo)
    {
        case 0:
            if (acao.tipo == 1) { f_mp[hd->id] -= b_tecs[acao.arg].mp; desenha_heroi(k); dupla_paga(&b_tecs[acao.arg]); }        // o MP sai no comeco (460 na 129) [CERTO]
            else efeito(b_herois[hd->id].som);
            if (tiro) { vira(h, e->x, e->y); uma_vez(h, 63); acao.passo = 2; acao.t = 0; }
            else { fixa(h, ef_nc ? 3 : 6); vira(h, e->x + lado, e->y); acao.passo = 1; }
            break;
        case 1:
            if (ef_nc) { if (acao.q > ef_c0) { uma_vez(h, 63); acao.passo = 2; acao.t = 0; } break; }     // com caminho do SNES: espera no lugar e segue o caminho
            if (vai(h, e->x + lado, e->y, 28)) { vira(h, e->x, e->y); uma_vez(h, 63); acao.passo = 2; acao.t = 0; } break;
        case 2:
            if (ef_nc && acao.q > ef_c0 && acao.q <= ef_c0 + ef_nc)
            {
                const u16 i = acao.q - 1 - ef_c0;
                h->x = (ef_ax + cam_x + ef_cam[2 * i]) << 4; h->y = (ef_ay + cam_y + ef_cam[2 * i + 1]) << 4;
            }
            if (acao.t == 1 && !acao.tipo) { dano_pre = dano_heroi(k, &ini[acao.alvo]); if (certeiro) efeito(64); }
            // (o som da tecnica sai no comeco de heroi_age, no tempo do SNES)       // Tec1: o 145 [CERTO: som]; [SUPOSICAO: no SNES sai 60 quadros depois do comeco]    // som 64: golpe certeiro, ~42 quadros depois do 79 (117 -> 159 na 129) [SUPOSICAO forte]
            if (ef_golpe ? (!ef_bateu && acao.q > ef_golpe && (ef_bateu = 1)) : acao.t == (tiro ? 35 : 15))     // parte 12: tecnica com golpe medido no SNES; tiro: o clarao no alvo 35 quadros depois do som (715 -> 750 na 129) [CERTO]
            {
                Lutador *l = &ini[acao.alvo];
                if (acao.tipo == 1)             // tecnica: todos os vivos a ate 'raio' pontos do alvo [SUPOSICAO: o raio]
                {
                    const Tecnica *tc = &b_tecs[acao.arg];
                    u8 i, a[9];
                    atributos_de(hd->id, a);
                    if (tc->alvo == 5)              // Aura Whirl: cura o grupo todo, com a conta da Aura [SUPOSICAO]
                    {
                        u8 m[9];
                        atributos_de(tc->par, m);
                        for (i = 0; i < n_her; i++)
                            if (heroi_vivo(i)) { const u8 id = her[i].id; const u16 c = (u16)tc->p * (m[A_MAGIA] + 10) / 4; f_hp[id] = min(f_hp[id] + c, hpm(id)); mostra_dano(&obj[her[i].obj], c); desenha_heroi(i); }
                    }
                    else for (i = 0; i < n_ini; i++)
                    {
                        Objeto *o2 = &obj[ini[i].obj];
                        u16 d;
                        if (!vivo(i) || (tc->raio != 255 && (abs(o2->x - e->x) > tc->raio * 16 || abs(o2->y - e->y) > tc->raio * 16))) continue;
                        if (tc->alvo >= 3) { ini[i].estado = tc->alvo - 2; if (i == acao.alvo) pisca(o2); continue; }    // Hypno Wave (3: todos dormem), Provoke (4) [SUPOSICAO: sempre pega]
                        d = dano((u32)(a[A_FORCA] * 12 + arma_de(hd->id) * 5) * tc->p / 18, b_inimigos[ini[i].ini].df, sorteia(a[A_FORCA] / 3));
                        ini[i].hp -= d; ini[i].estado = 0; uma_vez(o2, 3);
                        if (i == acao.alvo) { mostra_dano(o2, d); pisca(o2); }
                        if (ini[i].hp <= 0) { ini[i].hp = 0; ini[i].morre = 1; }
                    }
                }
                else
                {
                    const u16 d = dano_pre;
                    l->hp -= d; l->estado = 0; mostra_dano(e, d); uma_vez(e, 3); pisca(e);
                    if (l->hp <= 0) { l->hp = 0; l->morre = 1; }
                }
            }
            if (ef_golpe ? (ef_bateu && acao.q > max(ef_golpe + 15, ef_c0 + ef_nc)) : acao.t == (tiro ? 50 : 30)) { fixa(h, 3); acao.passo = tiro ? 4 : 3; acao.t = 0; }
            break;
        case 3: if (vai(h, hd->hx, hd->hy, 40)) { h->dir = hd->hdir; acao.passo = 4; acao.t = 0; } break;
        case 4: if (acao.t > 20 && !ef_tec) { acao.quem = 0; msg_vis = FALSE; vira(h, h->x, h->y - 16); h->dir = hd->hdir; } break;
    }
}

static void inimigo_age(void)               // golpe (vai ate o heroi, bate e volta; 2780 a 2875 na 113) ou de longe (a "Slow spell" da Inimigo1)
{
    Lutador *l = &ini[acao.quem - 4];
    const Golpe *g = &b_inimigos[l->ini].g[acao.golpe];
    Lado *hd = &her[acao.alvo];
    Objeto *e = &obj[l->obj], *h = &obj[hd->obj];
    const s16 lado = l->cx < hd->hx ? -18 * 16 : 18 * 16;
    const u8 m = g->msg ? 134 : 0;
    acao.t++;
    switch (acao.passo)
    {
        case 0:
            fixa(e, 1); acao.passo = g->jeito ? 2 : 1; acao.t = 0;
            if (g->msg) mostra_fig(g->msg); else if (!g->a_som) efeito(g->som);
            break;
        case 1: vira(e, hd->hx + lado, hd->hy); if (vai(e, hd->hx + lado, hd->hy, 24)) { vira(e, h->x, h->y); uma_vez(e, 7); acao.passo = 2; acao.t = 0; } break;
        case 2:
        {
            const u16 t_dano = !g->jeito ? 20 : g->a_dano ? g->a_dano : m + 130;     // de longe: o dano 130 quadros depois do 88 [SUPOSICAO: a memoria do SNES muda 130 depois, em 620]
            if (g->msg && acao.t == 134) efeito(g->som);                       // mensagem 325, som 69 em 459, 88 e a mensagem some em 490 (129) [CERTO]
            if (g->a_som && acao.t == g->a_som) efeito(g->som);
            if (g->jeito && acao.t == (g->a_som2 ? g->a_som2 : m + 31)) { if (g->som2) efeito(g->som2); msg_vis = FALSE; }
            if (acao.t == t_dano)
            {
                u8 k;
                for (k = 0; k < n_her; k++)        // jeito 2: todos os herois em pe (o P 8 do Chefe1) [CERTO: out/golpe_a198_s_bt1.txt, 3230]
                {
                    const u8 id = her[k].id;
                    u16 d;
                    if (g->jeito == 2 ? !heroi_vivo(k) : k != acao.alvo) continue;
                    d = dano_inimigo(l, g, k);
                    f_hp[id] = f_hp[id] > d ? f_hp[id] - d : 0;
                    num_k = g->jeito == 2 ? k : 0; mostra_dano(&obj[her[k].obj], d); num_k = 0; uma_vez(&obj[her[k].obj], 14); pisca(&obj[her[k].obj]);
                    if (g->msg == 1) her[k].lento = 1;     // Slow spell: o contador do heroi volta ao dobro (Hero3 228 na 129) [CERTO]
                    desenha_heroi(k);
                }
            }
            if (acao.t == t_dano + (g->jeito ? 20 : 14)) { fixa(e, g->jeito ? 0 : 1); acao.passo = g->jeito ? 4 : 3; }
            break;
        }
        case 3: vira(e, l->cx, l->cy); if (vai(e, l->cx, l->cy, 24)) acao.passo = 4; break;
        case 4:
            fixa(e, 0); e->dir = l->dir;     // de volta ao lugar, olha para onde olhava no comeco (SNES: as Inimigo1 da 129 sempre de frente, out/bt129_s) [CERTO na 129; SUPOSICAO nas outras]
            if (heroi_vivo(acao.alvo)) fixa(h, 3);
            acao.quem = 0; msg_vis = FALSE; l->espera = ATB_VOLTA(b_inimigos[l->ini].vel); ini_folga = 0;
            break;
    }
}

u8 batalha_vez(u16 bits)
{
    u8 i, k;
    if (acabou) { acabou = 0; explora = TRUE; return TRUE; }     // no SNES o jogador volta a andar depois da luta, mesmo sem E3 01 no roteiro (112: emboscadas) [CERTO, out/rota112_s]
    if (em_batalha) return FALSE;
    escala();
    for (i = k = 0; i < n_ini; i++)
    {
        Lutador *l = &ini[i];
        const Objeto *o = &obj[l->obj];
        l->morto = l->ini == NADA || !o->visivel; l->morre = 0;
        if (l->morto) continue;
        l->hp = b_inimigos[l->ini].hp; l->cx = o->x; l->cy = o->y; l->dir = o->dir;
        l->espera = ATB_COMECO(b_inimigos[l->ini].vel); l->estado = 0; k++;     // SNES: 150 - 6 * velocidade - 71 (25 na 119 e na 129) [CERTO]
    }
    if (!k || !n_her) return TRUE;                          // ninguem para lutar
    ini_folga = 255; atb_acc = 0;
    ef_tec = NULL; ef_ok = (cena->bancos[1] == 0 || cena->bancos[1] == EF_BANCO) && (ef_tile = objetos_tile_efeito(EF_TILES)) != 0xFFFF;   // parte 12
    if (ef_ok) SYS_setBank(3, EF_BANCO);    // a vaga 1 da cena (13 % 4) fica com os efeitos durante a luta [CERTO: nenhuma cena com luta usa outro banco nela]
    em_batalha = TRUE; fase = B_ABRE; t = 0; menu = M_NADA; acao.quem = 0; n_fila = 0; memset(nums, 0, sizeof(nums)); num_k = 0; msg = 0; ativo = NADA; aberto = 0;
    embaixo = (bits & 2) != 0; msg_vis = FALSE;
    // D8 92 80 (129): com os premios no fim, como as outras (32 XP, 4 TP e 320G na foto do SNES, out/bt129c_s 630 a 730) [CERTO]
    for (i = 0; i < n_her; i++)
    {
        Lado *hd = &her[i];
        const Objeto *h = &obj[hd->obj];
        hd->hx = h->x; hd->hy = h->y; hd->hdir = h->dir; hd->barra = 0; hd->fila = 0; hd->lento = 0; hd->vel = vel_de(hd->id); hd->atb = atb_cheio(hd) - ATB_COMECO(hd->vel);     // Hero1 1, Hero3 43 [CERTO]
    }
    fala_limpa();                                           // as letras da caixa viram o quadro da batalha
    pend = sujo = 0; baixo_txt = NULL; lut_corpo = 0xFF;
    musica_antes = bits & 0x4000 ? 0xFF : musica_tocando();     // D8 xx 40 (Chefe1, 198): a musica fica a que o roteiro pos antes (EA 29) e ele mesmo troca depois [CERTO: roteiro; SUPOSICAO: o bit]
    if (!(bits & 0x4000)) toca_musica(69);
    buf = fala_memoria();
    return FALSE;
}

static void fecha(void)
{
    u8 i;
    caixa_on = caixa2_on = 0; pend = sujo = 0;
    desenha_caixas();
    fala_limpa();
    if (pisca_obj != NADA) { cor_volta(&obj[pisca_obj]); pisca_obj = NADA; }
    for (i = 0; i < n_ini; i++) if (ini[i].morto && ini[i].ini != NADA) obj[ini[i].obj].visivel = FALSE;
    for (i = 0; i < n_her; i++) { Objeto *h = &obj[her[i].obj]; h->modo = A_LIVRE; anima_parado(h); }
}

static void abre_menu(u8 k) { ativo = k; menu = M_MENU; item = 0; esquerda(); efeito(66); desenha_heroi(k); }

void batalha_quadro(void)
{
    u8 i;
    t++;
    mat_passo();
    for (num_k = 0; num_k < 3; num_k++) if (NUM.t && ++NUM.t > 48) NUM.t = 0;
    num_k = 0;
    if (pisca_obj != NADA && !--pisca_t) { cor_volta(&obj[pisca_obj]); pisca_obj = NADA; }
    for (i = 0; i < n_ini; i++)                             // quem morreu pisca e some (o SNES deixa rosa e apaga)
    {
        Lutador *l = &ini[i];
        if (!l->morre || (acao.quem && acao.quem <= MAX_HER)) continue;
        if (l->morre == 1) { efeito(149); if (pisca_obj != NADA) { cor_volta(&obj[pisca_obj]); pisca_obj = NADA; } l->rosa = cor_some(&obj[l->obj], 0x42, 0x1F, 0x0F, 1); }    // fica rosa (vermelho e azul clareiam) e some [SUPOSICAO: o tom]; sem vaga de cor, pisca
        ++l->morre;
        if (!l->rosa || l->morre > 18) obj[l->obj].visivel = (l->morre & 2) != 0;      // no SNES some aos poucos (2600 a 2620): aqui pisca
        if (l->morre > 34) { l->morre = 0; l->morto = 1; obj[l->obj].visivel = FALSE; if (l->rosa) cor_volta(&obj[l->obj]); l->rosa = 0; esquerda(); }
    }
    switch (fase)
    {
        case B_ABRE:
            if (t == T_JANELA - 4) efeito(8);           // sons da batalha: a fila do SNES (out/snes_bt.json): 8 abre, 66 menu, 79 golpe, 149 morre, 71 diabinho (16, do ouro, e mudo no original)
            if (t == T_JANELA - 10) { monta_quadro(); caixa_baixo((const u8 *)"", 0); msg_vis = FALSE; tiles_campo(); }    // as linhas, 1 por quadro
            if (t == T_JANELA) poe_janelas();
            if (t > T_JANELA) aberto = min(10, t - T_JANELA);      // abre do meio para fora em 10 quadros (2330 a 2340)
            if (t >= T_JANELA + 10) { fase = B_LUTA; t = 0; for (i = 0; i < n_her; i++) fixa(&obj[her[i].obj], 3); }     // postura de luta (2350)
            break;
        case B_LUTA:
            {
                u8 vivos = 0, herois = 0;
                const u8 parado = menu >= M_ALVO;   // o tempo para enquanto se escolhe tecnica, item ou alvo (modo Wait)
                u8 tique = 0;                       // SNES: os contadores param enquanto alguem age e descem 1 a cada ~2,1 quadros [CERTO: 7E:AFAB]
                if (!parado && !acao.quem && (atb_acc += 10) >= 21) { atb_acc -= 21; tique = 1; }
                if (!acao.quem && ini_folga < 255) ini_folga++;     // quadros desde o fim do ultimo golpe de inimigo
                for (i = 0; i < n_ini; i++)         // o tempo dos inimigos corre tambem durante as acoes; quem fica pronto entra na fila
                {
                    if (!vivo(i)) { if (ini[i].morre) vivos++; continue; }
                    vivos++;
                    if (tique && ini[i].espera && ini[i].espera < 0xFF00) ini[i].espera--;
                    if (!ini[i].espera && n_fila < 8) { fila[n_fila].quem = 4 + i; n_fila++; ini[i].espera = 0xFF00 | ini_agiu; }     // na fila: lembra quantos inimigos ja tinham agido
                }
                for (i = 0; i < n_her; i++)         // barras dos herois
                {
                    Lado *hd = &her[i];
                    const u16 cheio = atb_cheio(hd);
                    u8 b;
                    if (!heroi_vivo(i)) { if (hd->barra) muda_barra(i, 0); continue; }
                    herois++;
                    if (!hd->fila && tique && hd->atb < cheio) hd->atb++;
                    b = hd->atb >= cheio ? 32 : hd->atb * 32 / cheio;
                    if (b != hd->barra) muda_barra(i, b);
                    if (hd->atb >= cheio && !hd->fila && acao.quem != i + 1 && ativo == NADA) abre_menu(i);
                }
                if (ativo != NADA && !heroi_vivo(ativo)) { ativo = NADA; menu = M_NADA; msg_vis = FALSE; esquerda(); }
                if (acao.quem && acao.quem <= MAX_HER) heroi_age();
                else if (acao.quem) inimigo_age();
                else if (!vivos) { fase = B_VENCEU; t = 0; menu = M_NADA; ativo = NADA; msg_vis = FALSE; esquerda(); break; }
                else if (!herois) { fase = B_PERDEU; t = 0; break; }
                else if (n_fila)                    // a proxima acao da fila
                {
                    const u8 q = fila[0].quem, a = fila[0].alvo, tp_ = fila[0].tipo, ag = fila[0].arg;
                    for (i = 1; i < n_fila; i++) ((vu32 *)fila)[i - 1] = ((u32 *)fila)[i];     // vu32: sem isto o gcc troca o laco por memmove, que o SGDK nao tem
                    n_fila--;
                    acao.passo = 0; acao.t = 0; acao.q = 0;
                    if (q <= MAX_HER)
                    {
                        Lado *hd = &her[q - 1];
                        hd->fila = 0; hd->atb = 0;
                        if (heroi_vivo(q - 1))
                        {
                            acao.quem = q; acao.tipo = tp_; acao.arg = ag;
                            acao.alvo = tp_ == 2 ? a : vivo(a) ? a : proximo_vivo(a, 1);
                            if (acao.alvo == NADA || (tp_ == 1 && f_mp[hd->id] < b_tecs[ag].mp)) acao.quem = 0;
                            desenha_heroi(q - 1);
                        }
                    }
                    else if (vivo(q - 4))
                    {
                        Lutador *l = &ini[q - 4];
                        const Inimigo *e = &b_inimigos[l->ini];
                        u8 k = random() % n_her, n;
                        for (n = 0; n < n_her && !heroi_vivo(k); n++) k = (k + 1) % n_her;
                        // SNES: o inimigo pronto as vezes so recomeca o contador, sem agir (129: 9 golpes e 7 vezes nada; 119 tambem) [CERTO: 7E:AFAB;
                        // fora esses casos, 3 vezes em 13; SUPOSICAO: sorteio de 1 em 4 no lugar da IA de cada inimigo]
                        // e quem ficou pronto enquanto outro inimigo agia, ou logo depois, perde a vez (129: 4 prontos em 316, so 1 age; em 2460 tres
                        // logo depois do golpe de outro) [CERTO: os casos; SUPOSICAO: a regra]
                        // Medido de novo (out/sn_pula2.py, 129): 23 prontos e 12 golpes; os 3 prontos ate 16 quadros depois do fim do golpe de outro
                        // pulam (3 de 3), dos 4 prontos juntos so 1 age, e sozinhos pulam 4 de 13 [CERTO: contagem]: o sorteio passa a 1 em 3
                        if (l->estado) l->espera = ATB_VOLTA(e->vel);     // dormindo ou provocado: perde a vez ate levar dano [SUPOSICAO: o Provoke do SNES confunde; aqui so para]
                        else if ((u8)l->espera != ini_agiu || ini_folga < 16 || !(random() % 3)) l->espera = ATB_VOLTA(e->vel);
                        else { acao.quem = q; acao.alvo = k; ini_agiu++; }
                        acao.golpe = e->g[2].p ? random() % (e->g[3].p ? 4 : 3) : e->g[1].p && !(random() % 3) ? 1 : 0;    // a Inimigo1: "Slow spell" 6 vezes em 18 no SNES [SUPOSICAO: sorteio de 1 em 3]
                    }
                }
            }
            if (menu == M_MENU)
            {
                if (botoes_novos & BUTTON_DOWN) item = item == 2 ? 0 : item + 1;
                else if (botoes_novos & BUTTON_UP) item = item ? item - 1 : 2;
                else if ((botoes_novos & BUTTON_A) && item == 0 && (alvo = proximo_vivo(n_ini - 1, 1)) != NADA)
                { menu = M_ALVO; sub = 0; caixa_alvo(alvo); }
                else if ((botoes_novos & BUTTON_A) && item)
                {
                    u16 k;
                    n_lista = 0; sel = 0; topo = 0;
                    if (item == 1)          // as duplas depois das simples (ordem da tabela), com o titulo entre elas, como no SNES [CERTO: foto]
                    {
                        u8 t = 0;
                        for (k = 0; k < N_TECS && n_lista < 7; k++) if (b_tecs[k].heroi == her[ativo].id && her_tec[her[ativo].id] > b_tecs[k].tp && dupla_pronta(&b_tecs[k]))
                        {
                            if (b_tecs[k].par != 255 && !t) { t = 1; lista[n_lista++] = TITULO_DUPLA; }
                            lista[n_lista++] = k;
                        }
                        if (n_lista && lista[0] == TITULO_DUPLA) sel = 1;
                    }
                    else for (k = 0; k < 256 && n_lista < 3; k++) if (item_num[k] >= 0xBD && item_num[k] < 0xD5 && item_qtd[k] && b_uso[4 * (item_num[k] - 0xBD)]) lista[n_lista++] = k;   // parte 9: os itens de uso (tabela da ROM, 0x0C05D0), na ordem do inventario; 3 por vez [diferenca: o SNES rola a lista]
                    if (n_lista) { sub = item; menu = item == 1 ? M_TEC : M_ITEM; monta_quadro(); if (item == 1) mostra_fig(b_tecs[lista[0]].msg); }
                }
            }
            else if (menu == M_TEC || menu == M_ITEM)
            {
                const u8 antes = sel;
                if ((botoes_novos & BUTTON_DOWN) && sel + 1 < n_lista) { sel++; if (menu == M_TEC && lista[sel] == TITULO_DUPLA) sel = sel + 1 < n_lista ? sel + 1 : sel - 1; }   // o titulo nao se escolhe
                else if ((botoes_novos & BUTTON_UP) && sel) { sel--; if (menu == M_TEC && lista[sel] == TITULO_DUPLA) sel = sel ? sel - 1 : 1; }
                if (menu == M_TEC) { if (sel < topo) topo = sel; if (sel >= topo + 3) topo = sel - 2; }
                if (sel != antes) monta_quadro();
                if (botoes_novos & BUTTON_B) { menu = M_MENU; msg_vis = FALSE; monta_quadro(); }
                else if ((botoes_novos & BUTTON_A) && menu == M_TEC && f_mp[her[ativo].id] >= b_tecs[lista[sel]].mp && b_tecs[lista[sel]].alvo == 2) { menu = M_HER; alvo = ativo; msg_vis = FALSE; }   // cura: escolhe o heroi
                else if ((botoes_novos & BUTTON_A) && menu == M_TEC && f_mp[her[ativo].id] >= b_tecs[lista[sel]].mp && (alvo = proximo_vivo(n_ini - 1, 1)) != NADA)
                { menu = M_ALVO; caixa_alvo(alvo); monta_quadro(); }
                else if ((botoes_novos & BUTTON_A) && menu == M_ITEM) { menu = M_HER; alvo = ativo; msg_vis = FALSE; }
            }
            else if (menu == M_HER)
            {
                if (botoes_novos & (BUTTON_RIGHT | BUTTON_DOWN | BUTTON_LEFT | BUTTON_UP)) alvo = (alvo + ((botoes_novos & (BUTTON_RIGHT | BUTTON_DOWN)) ? 1 : n_her - 1)) % n_her;
                if (botoes_novos & BUTTON_B) menu = sub == 1 ? M_TEC : M_ITEM;
                else if ((botoes_novos & BUTTON_A) && n_fila < 8)
                {
                    fila[n_fila].quem = ativo + 1; fila[n_fila].alvo = alvo; fila[n_fila].tipo = sub == 1 ? 3 : 2; fila[n_fila].arg = lista[sel]; n_fila++;   // 3: tecnica de cura
                    her[ativo].fila = 1; desenha_heroi(ativo);
                    menu = M_NADA; ativo = NADA; sub = 0; monta_quadro();
                }
            }
            else if (menu == M_ALVO)
            {
                u8 novo = alvo;
                if (botoes_novos & (BUTTON_RIGHT | BUTTON_DOWN)) novo = proximo_vivo(alvo, 1);
                else if (botoes_novos & (BUTTON_LEFT | BUTTON_UP)) novo = proximo_vivo(alvo, -1);
                if (novo != NADA && novo != alvo) { alvo = novo; caixa_alvo(alvo); }
                if (!vivo(alvo) || (botoes_novos & BUTTON_B)) { menu = sub == 1 ? M_TEC : M_MENU; msg_vis = FALSE; if (sub == 1) mostra_fig(b_tecs[lista[sel]].msg); monta_quadro(); }
                else if ((botoes_novos & BUTTON_A) && n_fila < 8)
                {
                    fila[n_fila].quem = ativo + 1; fila[n_fila].alvo = alvo; fila[n_fila].tipo = sub; fila[n_fila].arg = sub ? lista[sel] : 0; n_fila++;
                    her[ativo].fila = 1; desenha_heroi(ativo);
                    menu = M_NADA; ativo = NADA; msg_vis = FALSE; sub = 0; monta_quadro();
                }
            }
            break;
        case B_VENCEU:                                       // premios na caixa da mensagem, um por vez (3800, 3860, 3920)
            if (t == 120 || (msg && t > 60 && (botoes_novos & BUTTON_A)))
            {
                u32 x = 0, p = 0, g = 0;
                for (i = 0; i < n_ini; i++) if (ini[i].ini != NADA && ini[i].morto) { x += b_inimigos[ini[i].ini].xp; p += b_inimigos[ini[i].ini].tp; g += b_inimigos[ini[i].ini].ouro; }
                if (msg == 0) { caixa_baixo(b_txt_xp, x); xp += x; da_xp(x); }
                else if (msg == 1)
                {
                    u8 k2;
                    caixa_baixo(b_txt_tp, p); tp += p; aprendeu = 0;
                    for (k2 = 0; k2 < n_her; k2++)  // parte 9: cada heroi em pe ganha os TP; ao chegar a 0 aprende a proxima (a de magia, com 0 na tabela, espera) [SUPOSICAO: o que sobra se perde]
                    {
                        const u8 id = her[k2].id;
                        if (f_hp[id] <= 0 || her_tec[id] >= 8 || !b_tp_tab[id][her_tec[id]]) continue;
                        if (her_tpf[id] > p) her_tpf[id] -= p;
                        else { her_tec[id]++; aprendeu |= 1 << k2; her_tpf[id] = her_tec[id] < 8 ? b_tp_tab[id][her_tec[id]] : 0; }
                    }
                }
                else if (msg == 2) { caixa_baixo(b_txt_g, g); ouro += g; }
                else if (subiu)                     // "Hero1's level up!", um heroi por vez, depois do ouro
                {
                    u8 k = 0, n = 0, j;
                    while (!(subiu & 1 << k)) k++;
                    subiu &= ~(1 << k);
                    for (j = 0; j < 5 && nome_heroi[her[k].id][j] != 0xFF; j++) tb[n++] = nome_heroi[her[k].id][j] + 0xA0;
                    while (n && tb[n - 1] == ESPACO + 0xA0) n--;
                    for (j = 0; b_txt_nivel[j]; j++) tb[n++] = b_txt_nivel[j];
                    tb[n] = 0;
                    caixa_baixo(tb, 0);
                }
                else if (aprendeu)                  // "Hero1 learned Tec1!" [SUPOSICAO: o texto e o lugar, depois do nivel]
                {
                    u8 k = 0, n = 0, j, q;
                    while (!(aprendeu & 1 << k)) k++;
                    aprendeu &= ~(1 << k);
                    for (j = 0; j < 5 && nome_heroi[her[k].id][j] != 0xFF; j++) tb[n++] = nome_heroi[her[k].id][j] + 0xA0;
                    while (n && tb[n - 1] == ESPACO + 0xA0) n--;
                    for (j = 0; b_txt_aprende[j]; j++) tb[n++] = b_txt_aprende[j];
                    for (q = 0; q < N_TECS; q++) if (b_tecs[q].heroi == her[k].id && b_tecs[q].tp == her_tec[her[k].id] - 1) break;
                    if (q < N_TECS) for (j = 0; j < 11 && b_tecs[q].nome[j]; j++) tb[n++] = b_tecs[q].nome[j];
                    tb[n++] = 0xDE; tb[n] = 0;   // "!"
                    caixa_baixo(tb, 0);
                }
                else { msg_vis = FALSE; fase = B_FECHA; t = 0; }
                msg++; t = 0;
            }
            break;
        case B_FECHA:                                       // fecha do mesmo jeito que abriu; a musica do lugar volta (fila do SNES: 11 18 C8)
            if (t <= 10) aberto = 10 - min(10, t);         // depois de fechada a faixa fica em 0 (antes ficava 32..32 e a janela seguia na tela)
            if (t == 10)
            {
                fecha();
                if (musica_antes != 0xFF) { toca_musica(musica_antes); volume_musica(0, 200); }
            }
            if (t == 10 + 59)               // no SNES o roteiro so segue 64 quadros depois da musica do lugar (3959 -> 4023; o nosso leva mais 5 para rodar o roteiro)
            {
                em_batalha = FALSE;
                acabou = TRUE; { extern u8 junta; junta = 1; }
            }
            break;
        case B_PERDEU:
            if (t > 120) { fecha(); em_batalha = FALSE; recomecar = TRUE; }
            break;
    }
    if (fase != B_FECHA || t < 10) faixas(aberto);
    envia();
}

u16 batalha_sprites(u16 n)
{
    if (!em_batalha || fase == B_ABRE) return n;
    if (menu == M_MENU)
        { VDP_setSpriteFull(n, -6, LINHA_TXT - 5 + item * 12 + DY, SPRITE_SIZE(2, 2), TILE_ATTR_FULL(PAL3, 1, 0, 0, TILE_MAO), n + 1); n++; }
    else if (menu == M_TEC || menu == M_ITEM)
        { VDP_setSpriteFull(n, menu == M_TEC ? 26 : -6, LINHA_TXT - 5 + (sel - (menu == M_TEC ? topo : 0)) * 12 + DY, SPRITE_SIZE(2, 2), TILE_ATTR_FULL(PAL3, 1, 0, 0, TILE_MAO), n + 1); n++; }
    else if (menu == M_HER)
    {
        const Objeto *e = &obj[her[alvo].obj];
        VDP_setSpriteFull(n, (e->x >> 4) - cam_x - 22, (e->y >> 4) - cam_y - 26, SPRITE_SIZE(2, 2), TILE_ATTR_FULL(PAL3, 1, 0, 0, T_NUM + 10), n + 1); n++;
    }
    else if (menu == M_ALVO)
    {
        const Objeto *e = &obj[ini[alvo].obj];
        VDP_setSpriteFull(n, (e->x >> 4) - cam_x - 22, (e->y >> 4) - cam_y - 26, SPRITE_SIZE(2, 2), TILE_ATTR_FULL(PAL3, 1, 0, 0, T_NUM + 10), n + 1); n++;
    }
    if (ef_tec && acao.quem)               // parte 12: o efeito da tecnica, na frente de todos
    {
        const u16 q = acao.q;
        const EfPasso *p;
        while (ef_passo + 1 < ef_tec->n_passos && ef_tec->passos[ef_passo + 1].q <= q) ef_passo++;
        p = &ef_tec->passos[ef_passo];
        if (p->q <= q && p->fig != 255)
        {
            const EfFig *f = &ef_tec->figs[p->fig];
            const EfSpr *sp = f->spr;
            u8 i;
            if (ef_fig != p->fig) { ef_fig = p->fig; DMA_queueDma(DMA_VRAM, (void *)f->tiles, ef_tile * 32, f->n_tiles * 16, 2); }
            for (i = 0; i < f->n_spr; i++, sp++)
            { VDP_setSpriteFull(n, ef_ax + p->x + sp->x, ef_ay + p->y + sp->y, sp->tam, TILE_ATTR_FULL(PAL3, 1, 0, 0, ef_tile + sp->t), n + 1); n++; }
        }
    }
    for (num_k = 0; num_k < 3; num_k++)
        if (NUM.t)
        {
            const s16 y = NUM.y - (NUM.t < 8 ? NUM.t : NUM.t < 14 ? 14 - NUM.t + 2 : 2);
            u16 v = NUM.v;
            s16 x = NUM.x + (v >= 100 ? 8 : v >= 10 ? 4 : 0) - 4;
            do { VDP_setSpriteFull(n, x, y, SPRITE_SIZE(1, 1), TILE_ATTR_FULL(PAL3, 1, 0, 0, T_NUM + v % 10), n + 1); n++; x -= 8; v /= 10; } while (v);
        }
    num_k = 0;
    return n;
}

// Batalha, como no SNES: no proprio cenario, sem tela separada. Quem decide tudo (tempo, inimigos, dano, premios) sao as regras tiradas da ROM
// (regras.c); aqui ficam o quadro, o menu, a mao, os numeros e as poses, e o atendimento do que as regras pedem.
// O quadro e montado ponto a ponto na memoria das letras da caixa (fala_memoria) e vai para as letras da caixa na VRAM.
// Quase tudo mora no banco das regras (LUTA); o que le a cena (golpe.c, objetos.c) roda na parte fixa, com o banco dela a vista.
#pragma GCC optimize("Os")
#include "jogo.h"
#include "regras.h"
#include "batalha_dados.h"
#include "golpe.h"
#ifdef MEDE
void marca(u8 k);
#else
#define marca(k)
#endif
#include "golpe_dados.h"
#include "efeito_tela.h"
#include "janelas_dados.h"

#define T_CARGA (golpe_efeito ? 51 : 23)       // quadros de relogio entre montar o golpe e o primeiro comando: no original ele carrega os desenhos nesse tempo (medido nas 111 tecnicas: 47 a 56 com efeito de tela, 22 a 27 sem)
#define T_JANELA 78                         // da D8 (musica 69 em 2252) ate as janelas comecarem a abrir (2330) [CERTO]
#define LINHA_TXT 19                        // linha de cima das letras no quadro de cima
#define LIVRE (TILE_TEXTO + 192)            // tiles da caixa de baixo (linhas 23 e 24 da tela)
#define T_NUM TILE_CAIXA                    // 0 a 9 algarismos brancos, 10 a 13 a mao, 14 canto, 15 sombra, 16 a 27 algarismos verdes e a palavra do erro, 28 e 29 ela em branco (os 52 a 55 sao da borda da caixa)
#define DY (embaixo ? 152 : 0)              // quadro embaixo (D8 com o bit 1): y 160 a 207 no SNES, em vez de 8 a 55 [CERTO: foto da 129]
enum {B_ABRE, B_LUTA, B_FECHA, B_PERDEU, B_FINAL};
extern const u8 *const r_rcc, *const r_rcf, *const r_rspr, *const r_rtipo, *const r_rsobe, r_msg[], r_info[], r_aviso[]; extern const u16 r_msg_i[], r_info_i[], r_aviso_i[];
u8 em_batalha;
static u8 fase, acabou, musica_antes, embaixo, msg_vis, aberto, sujo;
static u16 t;
static u32 *buf;
extern u8 config[];
#define fundo (&fundos[config[1] & 7])       // as janelas no estilo escolhido no Config. Sem variavel: a memoria fixa esta no fim (juiz: _bend)
static u8 insc_id[MAX_OBJ], insc_vaga[MAX_OBJ];     // 83 de cada objeto: qual inimigo e a vaga (bit 7: nao sai do lugar); NADA = nenhum
static u8 insc[MAX_OBJ / 8];
u8 luta_pede[3];                            // o que o roteiro deixou para a luta: 7E:29AC, 29AE (0xFF = nada) e 2A21
// 7E:2D00, 12 bytes emprestados da memoria das regras, que comecam em zero: itens usados numa luta que se pode perder: na derrota voltam (no SNES a mochila so muda na vitoria e na fuga, C1:B4E9)
__attribute__((optimize("Os"), noinline)) void gasta(u8 id, bool volta)
{
    MEMORIA; u8 i;
    for (i = 0; i < 12; i += 2) if (SX(0x2D00, i) == id && SX(0x2D01, i)) { SX(0x2D01, i) += volta ? -1 : 1; return; }
    if (!volta) for (i = 0; i < 12; i += 2) if (!SX(0x2D01, i)) { SX(0x2D00, i) = id; SX(0x2D01, i) = 1; return; }
}
static u8 fora_v;                           // inimigos escondidos (9FF7) ou desfeitos: voltam a aparecer quando as regras os chamam
static u8 espera_v[MAX_OBJ / 8];            // escondidos com o 7E: na luta ficam de reserva ate o companheiro trocar de forma (C0:0557)
__attribute__((optimize("Os"), noinline)) void batalha_espera(u8 o, bool sim) { if (sim) espera_v[o >> 3] |= 1 << (o & 7); else espera_v[o >> 3] &= ~(1 << (o & 7)); }
void batalha_limpa(void) { memset(espera_v, 0, sizeof(espera_v)); acabou = 0; luta_pede[0] = luta_pede[2] = 0; luta_pede[1] = 0xFF; if (regras_estado != R_PARADA) { regras_estado = R_PARADA; TSK_userSet(NULL); em_batalha = FALSE; } memset(insc, 0, sizeof(insc)); }
void batalha_inscreve(u8 o, u8 id, u8 vaga) { insc[o >> 3] |= 1 << (o & 7); insc_id[o] = id; insc_vaga[o] = vaga; }

static bool escala(void)                    // quem luta (C0:0617): do ultimo objeto ao primeiro, os inimigos perto da tela, dentro de 14 x 12 casas; cada um na sua vaga
{
    u8 i, n = 0, tem = 0;
    fora_v = 0; memset(quem_luta, 0, sizeof(quem_luta)); for (i = 0; i < 11; i++) quem_luta[i].obj = NADA;
    for (i = n_obj; --i && n < 12; )
    {
        const Objeto *o = &obj[i]; Quem *q; u8 v;
        const s16 cx = (o->x >> 8) - (cam_x >> 4), cy = (o->y >> 8) - (cam_y >> 4);
        const bool oculto = !o->visivel && espera_v[i >> 3] & 1 << (i & 7);
        if (!(insc[i >> 3] & 1 << (i & 7)) || (!o->na_tela && !oculto) || o->tipo == T_FORA || cx < 1 || cx > 14 || cy < 1 || cy > 13) continue;
        n++; v = insc_vaga[i] & 0x7F;
        if (v < 3 || v > 10) continue;
        q = &quem_luta[v]; q->obj = i; q->id = insc_id[i]; q->parado = insc_vaga[i] >> 7; q->oculto = oculto; if (oculto) fora_v |= 1 << (v - 3); else tem = 1;
    }
    for (i = n = 0; i < 3; i++)             // os herois: o lider e quem vem atras, na ordem do grupo
    {
        const u8 ob = i ? seguidor[i - 1] : lider;
        if (ob == NADA || grupo[i] > 6) continue;
        quem_luta[i].obj = ob; quem_luta[i].id = grupo[i]; n = 1;
    }
    return tem && n;
}
#define EXISTE(q) (quem_luta[q].obj != NADA)
#define OBJ(q) OBJP(quem_luta[q].obj)

// ------------------------------------------------------------------ desenho do quadro
// Linhas de tiles: 1 a 6 (quadro de cima) e 23, 24 (caixa de baixo), uma marca por linha (bit 0 = linha 1 ... bit 6 = 23, bit 7 = 24).
// O 68000 nao da conta de refazer tudo num quadro (a cena 113 ja usa um terco dele): 'pede' marca a linha, cada quadro refaz uma
// a partir do estado (refaz) e a seguinte vai para a VRAM (envia, 1 KB por quadro).
static u32 pend; static u8 lin;             // pend: bits 0-5 = parte 0 das linhas 1-6, 6 e 7 = linhas 23 e 24, 8-13 = parte 1, 16-21 = parte 2; lin: linha sendo refeita
static const u32 lut_cor[16] LUTAD = {0, 0x11111111, 0x22222222, 0x33333333, 0x44444444, 0x55555555, 0x66666666, 0x77777777, 0x88888888, 0x99999999, 0xAAAAAAAA, 0xBBBBBBBB, 0xCCCCCCCC, 0xDDDDDDDD, 0xEEEEEEEE, 0xFFFFFFFF};
#define bit_linha(r) ((r) <= 6 ? 1 << ((r) - 1) : (r) == 23 ? 0x40 : 0x80)
#define tile_de(r, c) (buf + (u16)((((r) <= 6 ? ((u16)(r) << 5) - 32 : ((u16)(r) << 5) - 544) + (c)) << 3))
static LUTA void pede(u32 bits) { pend |= bits; }

static LUTA __attribute__((optimize("O2"))) void janela_(u8 r, u8 c0, u8 c1, u8 ini, u8 fim)     // fundo e borda da janela na linha r, colunas c0 a c1 (batalha.py, janelas): so as colunas ini a fim
{
    const u32 *const m = fundo->jan + mulu(r <= 6 ? r - 1 : r - 23 + 6, 48), *f = m; u32 *d = tile_de(r, ini); s16 n = fim - ini, k = 0;
    if (ini > c0) { k = (ini - c0 - 1) & 3; f = m + 8 + (k << 3); k = 3 - k; }
    for (;;)
    {
        asm volatile("movem.l (%0)+,%%d0-%%d3\n\tmovem.l %%d0-%%d3,(%1)\n\tmovem.l (%0)+,%%d0-%%d3\n\tmovem.l %%d0-%%d3,16(%1)" : "+a"(f) : "a"(d) : "d0", "d1", "d2", "d3", "memory");
        if (!n--) return;
        d += 8;
        if (!n && fim == c1) f = m + 40; else { if (!k) { f = m + 8; k = 4; } k--; }
    }
}

#define FORA(y) (((y) >> 3) > lin || ((y) + 7) >> 3 < lin)          // a letra nesta altura nao toca a linha que esta sendo refeita
#define janela(r, c0, c1) janela_(r, c0, c1, c0, c1)
static LUTA __attribute__((optimize("O2"))) void escreve(s16 x, s16 y, const u8 *s, u8 corpo, u8 n)      // letras 8x8 do SNES em x multiplo de 8: ja prontas na ROM (batalha.py), so falta a cor do corpo
{
    s16 de, alto; u32 *t; const u32 cor = lut_cor[corpo];
    if (FORA(y)) return;
    de = (lin << 3) - y; if (de < 0) { alto = 8 + de; t = tile_de(lin, x >> 3) - de; de = 0; } else { alto = 8 - de; t = tile_de(lin, x >> 3); }
    de *= 3;
    for (; n; n--, t += 8)
    {
        const u8 c = *s++; u16 k; const u32 *g; u32 *d = t; s16 r = alto;
        if (!c) return;
        if (c >= 0xA0) { if (c == 0xEF) continue; k = c - 0xA0; }
        else if (c >= 0x7E) { if (c > 0x7F) continue; k = c - 0x7E + 114; }                   // 7E e 7F: a seta de rolar, para cima e para baixo
        else if (c >= 0x73) { if (c > 0x7C) continue; k = c - 0x73 + 116; }                   // os algarismos de HP, MP e quantidade: mais estreitos que os das falas (D4 a DD)
        else if (c >= 0x5B) { if (c > 0x5C) continue; k = c - 0x5B + 96; }
        else { if (c < 0x20 || c > 0x2F) continue; k = c - 0x20 + 98; }
        for (g = &b_glifos[(k << 4) + (k << 3)] + de; r; r--) { const u32 m = *g++, f = *g++; *d = (*d & ~m) | f | (*g++ & cor); d++; }
    }
}
static LUTA void letra(s16 x, s16 y, u8 c, u8 corpo) { escreve(x, y, &c, corpo, 1); }

static LUTA void numero_dir(s16 x, s16 y, u16 v, u8 cor)     // alinhado a direita: o ultimo algarismo acaba em x
{
    u8 d[4], i = 4;
    if (FORA(y)) return;
    do { d[--i] = 0x73 + v % 10; v /= 10; } while (v && i);
    escreve(x - ((4 - i) << 3), y, d + i, cor, 4 - i);
}

// Rotulos HP (x 152) e MP (x 183), 6 linhas a partir de y 12, ja em grupos de 8 pontos (janelas.py)
static LUTA u32 nib(u32 x) { return ((x | x >> 1 | x >> 2 | x >> 3) & 0x11111111UL) * 15; }    // 15 em cada ponto que nao e 0
static LUTA void rotulo(u8 k, s16 x)
{
    u8 j, g;
    for (j = 0; j < 6; j++)
    {
        const u8 y = 12 + j;
        u32 *d;
        if ((y >> 3) != lin) continue;
        d = tile_de(lin, x >> 3) + (y & 7);
        { const u32 *const q = fundo->rot[k][j]; for (g = 0; g < 3; g++, d += 8) *d = (*d & ~nib(q[g])) | q[g]; }
    }
}

// Barra de tempo: 41x9 pontos em x 204, y 18 (colunas de tiles 25 a 30, linhas 2 e 3), montada 8 pontos de cada vez.
// Onde a vazia tem ponto, a cheia tambem tem (batalha.py): encher por cima nunca deixa resto. Tabelas na ROM, nao na RAM:
// a memoria do Mega Drive esta no limite (sem folga o SGDK fica sem a fila de copias para o video e o jogo para no Battle Mode) [CERTO]
static LUTA u32 faixa(s16 lo, s16 hi)            // pontos lo..hi-1 de um grupo de 8 (0 a 8)
{
    if (lo < 0) lo = 0;
    if (hi > 8) hi = 8;
    if (hi <= lo) return 0;
    return (0xFFFFFFFFUL >> (lo << 2)) & (hi >= 8 ? 0xFFFFFFFFUL : ~(0xFFFFFFFFUL >> (hi << 2)));
}
static const u8 b_tipo[4] LUTAD = {0, 2, 1, 1};    // CC:FBC5: o tipo da barra (Config, 2992)
static u8 barra_v[3];                       // quanto da barra esta cheio (0 a 32); 33 = o tempo chegou: so ai ela fica branca (C1:06F0)
static LUTA __attribute__((optimize("O2"))) void barra_faixa(u32 *d, u8 k, u8 j, s16 n, u8 g0, u8 g1)       // n linhas de pontos da barra, de j em diante, dentro de uma linha de tiles
{
    const s16 barra = barra_v[k]; u8 g; const u32 *a = &(barra > 32 ? fundo->cheia : fundo->meia)[j][g0], *b = &fundo->vazia[j][g0], *ta = &barra_tapa[0][j][g0], *tb = &barra_tapa[1][j][g0];
    for (g = g0; g <= g1; g++, a++, b++, ta++, tb++, d += 8)       // ponto i da barra = ponto i + 4 do grupo; cheia de 4 a 4 + barra
    {
        const u32 c = barra >= 32 ? 0xFFFFFFFFUL : faixa(8 - g * 8, 8 + barra - g * 8); u32 *e = d; s16 q = n;
        if (!c || c == 0xFFFFFFFFUL) { const u32 *p = c ? a : b, *m = c ? ta : tb; for (; q; q--, p += 6, m += 6, e++) *e = (*e & ~*m) | *p; }
        else { const u32 *p = a, *v = b, *m = ta, *w = tb, z = ~c; for (; q; q--, p += 6, v += 6, m += 6, w += 6, e++) *e = (*e & ~((*m & c) | (*w & z))) | (*p & c) | (*v & z); }
    }
}
static LUTA void barra_desenha(u8 k, u8 g0, u8 g1)            // barra do heroi k: linhas de pontos 18 + 12k a 26 + 12k do buffer, na linha de tiles que esta sendo refeita (ou nas duas)
{
    const u8 y0 = 18 + 12 * k, r0 = y0 >> 3, r1 = (y0 + 8) >> 3; u8 r;
    for (r = r0; r <= r1; r++)
    {
        const u8 y = r == r0 ? y0 : r << 3, fim = r == r1 ? y0 + 9 : (r + 1) << 3;
        if (lin && r != lin) continue;
        barra_faixa(tile_de(r, 25 + g0) + (y & 7), k, y - y0, fim - y, g0, g1); sujo |= bit_linha(r);
    }
}

// letras das falas (largura variavel) na caixa de baixo
static bool pode_perder;                    // D8, segundo byte, bit 5: a historia segue mesmo com todos caidos (C0:0283)
static u8 baixo[56], baixo_n; static u16 baixo_q; static s16 baixo_x; static u32 baixo_t;       // o texto, quantas letras ja aparecem, onde vai a proxima e quando a primeira saiu
static LUTA s16 solto(s16 x, s16 y0, const u8 *s, u8 n)
{
    for (; n && *s; n--, s++)
    {
        const u8 c = *s - 0xA0; const u32 *g; u32 *d; u8 r, k;
        if (c >= 84) { x += 4; continue; }                 // FF dentro dos nomes: um vao de 4 pontos (CE:60E6)
        g = &letras[(u16)c * 48]; k = (x & 7) << 2; d = tile_de(lin, x >> 3);
        for (r = 0; r < 12; r++, g += 4)
        {
            const u8 y = y0 + r; u32 a, b, *p;
            if (y >> 3 != lin) continue;
            p = d + (y & 7);
            #define PINTA(i, m, m2) a = (m); b = (m2); p[i] = (p[i] & ~(a | b)) | (a & 0x22222222) | (b & 0x66666666)
            PINTA(0, g[0] >> k, g[2] >> k);
            PINTA(8, (k ? g[0] << (32 - k) : 0) | g[1] >> k, (k ? g[2] << (32 - k) : 0) | g[3] >> k);
            if (k) { PINTA(16, g[1] << (32 - k), g[3] << (32 - k)); }
        }
        x += letra_larg[c];
    }
    return x;
}

// As letras da caixa de baixo vao da linha 190 a 201, como no SNES [CERTO: medido em 29/12/2026]: as pernas (g, j, p, q, y) entram 2 linhas na 25, que nao tem
// copia na memoria do 68000. Cada coluna dela tem o seu tile, no lugar das pecas da caixa das falas, e so essas 2 linhas sao escritas, direto no video.
#define T_PERNA (T_NUM + 56)
static LUTA const u32 *perna_fundo(u8 c) { return fundo->jan + 8 * 48 + (!c ? 0 : c == 31 ? 40 : 8 + (((c - 1) & 3) << 3)); }
static LUTA void perna_grava(u8 c, const u32 *v, u8 n)
{
    u16 sr; SEM_CORTE(sr); *(vu16 *)0xC00004 = 0x8F02; *(vu32 *)0xC00004 = VDP_WRITE_VRAM_ADDR((u32)(T_PERNA + c) * 32);
    for (; n; n--) *(vu32 *)0xC00000 = *v++;
    COM_CORTE(sr);
}
static LUTA void perna(s16 x, u8 l)
{
    const u32 *g; u8 i, r, n = x >> 3; const u8 k = (x & 7) << 2;
    l -= 0xA0; if (l >= 84) return;
    g = &letras[(u16)l * 48 + 40]; if (!(g[0] | g[1] | g[2] | g[3] | g[4] | g[5] | g[6] | g[7])) return;
    for (i = 0; i < 3 && n < 32; i++, n++)
    {
        u32 a[2], b[2];
        for (r = 0; r < 2; r++)
        {
            const u32 *q = g + 4 * r;
            a[r] = !i ? q[0] >> k : i == 1 ? (k ? q[0] << (32 - k) : 0) | q[1] >> k : k ? q[1] << (32 - k) : 0;
            b[r] = !i ? q[2] >> k : i == 1 ? (k ? q[2] << (32 - k) : 0) | q[3] >> k : k ? q[3] << (32 - k) : 0;
        }
        if (!(a[0] | a[1] | b[0] | b[1])) continue;
        u32 v[2]; u16 sr;                   // o que ja ha na coluna (o fim da letra anterior) se le do proprio video: guardar pedia memoria fixa
        SEM_CORTE(sr); *(vu16 *)0xC00004 = 0x8F02; *(vu32 *)0xC00004 = VDP_READ_VRAM_ADDR((u32)(T_PERNA + n) * 32); v[0] = *(vu32 *)0xC00000; v[1] = *(vu32 *)0xC00000; COM_CORTE(sr);
        for (r = 0; r < 2; r++) v[r] = (v[r] & ~(a[r] | b[r])) | (a[r] & 0x22222222) | (b[r] & 0x66666666);
        perna_grava(n, v, 2);
    }
}
static LUTA void pernas(void)               // o texto mudou: tira as antigas e poe as das letras que ja aparecem
{
    s16 x = 8; u8 c; u16 i;
    for (c = 0; c < 32; c++) perna_grava(c, perna_fundo(c), 2);
    for (i = 0; i < baixo_q && baixo[i]; i++) { const u8 l = baixo[i] - 0xA0; perna(x, baixo[i]); x += l >= 84 ? 4 : letra_larg[l]; }
}

// ------------------------------------------------------------------ o quadro a partir da memoria das regras
enum {V_NADA, V_MENU, V_TEC, V_ITEM};
static u8 tela_v, tec_lin[3], tec_topo[3], it_lin, it_topo, it_reg;
#define ATIVO S(0x95D5)
#define SUB S(0x95DB)
#define ALVO S(0x9609)
// A memoria do cursor (menu Config; 2991, bit 6 = Battle, bit 7 = Skill/Item): fica por heroi, de uma luta para outra e no save (CC:E8D2, C1:1638, CF:FC78)
extern u8 cursor_luta[30], resto_arq[7];
#define FICA_LINHA (config[1] & 0x40)
#define FICA_LISTA (config[1] & 0x80)
static LUTA u8 *cursor_de(u8 p) { return cursor_luta + 4 * quem_luta[p].id; }
static LUTA void volta_lista(u8 p)          // a lista de tecnicas abre onde ficou; sem a opcao, no topo
{
    const u8 *const q = cursor_de(p); const bool s = FICA_LISTA && q[1] < 18 && q[2] < 3;
    tec_topo[p] = s ? q[1] : 0; tec_lin[p] = s ? q[2] : 0;
}
static LUTA void guarda_itens(void) { if (FICA_LISTA) { cursor_luta[28] = it_topo; cursor_luta[29] = it_lin; } else it_topo = it_lin = 0; }
static LUTA u8 linha_tec(void) { MEMORIA; return tec_lin[ATIVO] + tec_topo[ATIVO]; }
static u16 hp_v[3], mp_v[3]; static u8 acesa[3], fraco[3], janelas_v, dupla_v, combo;     // nome aceso, numeros apagados; as janelas de comando abertas e quais dizem Comb (um bit por heroi); quem tem dupla ou tripla
static LUTA void comandos(u8 r, u8 lado)    // C1:0785 e C1:081E: uma janela de comando para cada heroi pronto, lado a lado, com a borda em comum
{
    static const u8 nomes[4][4] = {{0xA0, 0xCD, 0xCD, 0xE8}, {0xB3, 0xBE, 0xBC, 0xC1}, {0xA8, 0xCD, 0xBE, 0xC6}, {0xA2, 0xC8, 0xC6, 0xBB}};       // Att. Tech Item Comb
    u8 k, i;
    if (tela_v != V_MENU) return;
    for (k = 3; k--; )                      // da direita para a esquerda: a borda da janela anterior fica por cima
    {
        const u8 c = 6 * k; u32 guarda[8], *d = tile_de(r, 12);
        if (!(janelas_v & 1 << k) || (lado ? k == 0 : k == 2)) continue;
        if (lado == 0) { memcpy(guarda, d, 32); janela(r, c, c + 6); if (k) memcpy(d, guarda, 32); }
        else if (k == 2) janela(r, 12, 18);
        else { memcpy(guarda, tile_de(r, 11), 32); janela(r, 11, 12); memcpy(tile_de(r, 11), guarda, 32); continue; }      // so a borda direita da janela do meio
        for (i = 0; i < 3; i++) escreve(16 + 48 * k, LINHA_TXT + 12 * i, nomes[i == 1 && dupla_v & 1 << k ? 3 : i], 2, 4);
    }
}
// Uma linha de tiles do quadro de cima, em tres partes (colunas 0 a 11, 12 a 21 e 22 a 31), para cada pedaco caber na sobra de um quadro (ate umas 50 linhas de TV);
// na lista de tecnicas a parte 1 leva a esquerda inteira, na de itens leva tudo. Ou uma linha da caixa de baixo.
static LUTA void refaz(u8 r, u8 parte)
{
    MEMORIA; u8 i;
    lin = r;
    if (r >= 23) { janela(r, 0, 31); baixo_x = solto(8, 190, baixo, baixo_q); }
    else if (tela_v == V_TEC)               // Tech: nome a esquerda, MP de cada heroi e o custo a direita (foto 129_tec145)
    {
        const u8 p = ATIVO;
        if (parte == 1)
        {
            janela(r, 0, 21);
            for (i = 0; i < 3 && tec_topo[p] + i < 20; i++) if (!FORA(LINHA_TXT + 12 * i))
            {
                const u8 k = tec_topo[p] + i, c = tec_cod[k], cor = tec_pode(k, p) ? 2 : 8;
                if (c == 0xFC || c == 0xFD) escreve(24, LINHA_TXT + 12 * i, r_rcf + 0xFB4B - 0xF500 + (c == 0xFD ? 18 : 0), cor, 18);
                else if (c < 0xF0) escreve(48, LINHA_TXT + 12 * i, r_rcc + 0x0B5E + 11 * (242 + c), cor, 11);
            }
        }
        else
        {
            const u8 l = linha_tec();
            janela(r, 22, 31);
            if (r <= 2) rotulo(1, 191);
            for (i = 0; i < 3; i++) if (EXISTE(i) && !FORA(LINHA_TXT + 12 * i))
            {
                const s16 y = LINHA_TXT + 12 * i; const u8 e = 7 * tec_ent[l] + (i ? i + 1 : 0), c = SX(0x1A83, e);
                numero_dir(208, y, mp_v[i], 2); letra(216, y, 0xEB, 2);
                if (tec_cod[l] < 0xF0 && !(c & 0x80)) numero_dir(240, y, c, 2);
            }
        }
    }
    else if (tela_v == V_ITEM)              // Item: nome, quantidade e o titulo (foto da 129)
    {
        static const u8 titulo[] = {0xA8, 0xCD, 0xBE, 0xC6, 0};
        janela(r, 0, 31);
        for (i = 0; i < 3; i++)
        {
            const s16 y = LINHA_TXT + 12 * i; const u16 v = itens_vaga[i]; u8 nm[12], j; const u8 *f;
            if (FORA(y) || v > 255 || !item_num[v] || !item_qtd[v]) continue;      // C1:09B0: vaga vazia ou item que acabou = linha em branco
            f = nomes_itens[item_num[v]];
            for (j = 0; j < 10 && f[j] != 0xFF; j++) nm[j] = f[j] + 0xA0;   // as letras das falas seguem a ordem do SNES (+ 0xA0 = a da batalha)
            nm[j] = 0;
            escreve(24, y, nm, 2, 10); letra(112, y, 0x2D, 2); numero_dir(136, y, item_qtd[v], 2); escreve(176, y, titulo, 2, 4);
        }
        if (it_topo) letra(240, LINHA_TXT, 0x7E, 2);
        if (it_topo < 0xFA) letra(240, LINHA_TXT + 24, 0x7F, 2);
    }
    else if (!parte)
    {
        u8 j, k;
        janela(r, 0, 11);
        for (i = 3, j = 0; i < 11 && j < 3; i++)     // um nome por tipo de inimigo vivo
        {
            if (!SX(0x96F5, i) || quem_luta[i].oculto) continue;      // o escondido nao da nome (e o de quem trocou de forma fica, como no SNES)
            for (k = 3; k < i && (quem_luta[k].id != quem_luta[i].id || !SX(0x96F5, k)); k++);
            if (k == i) escreve(8, LINHA_TXT + 12 * j++, r_rcc + 0x6500 + 11 * quem_luta[i].id, 2, 11);
        }
        comandos(r, 0);
    }
    else
    {
        u8 k, nome[6];
        const u8 tipo = b_tipo[S(0x2992) & 3]; const s16 hx = tipo == 1 ? 128 : tipo ? 176 : 184, mx = tipo == 1 ? 152 : tipo ? 200 : 248;      // C1:02AD, 0425, 0492: 0 = sem barra, com a vida maxima; 1 = numeros antes do nome; 2 = o comum
        janela_(r, 12, 31, parte == 1 ? 12 : 22, parte == 1 ? 21 : 31);
        if (r <= 2) { if (parte == 1) rotulo(0, hx - 24); if ((parte == 1) == (tipo == 1)) rotulo(1, mx - 17); }
        for (k = 0; k < 3; k++)             // um heroi a cada 12 pontos (SNES: 49:6 e 75:14 na 129)
        {
            const s16 y = LINHA_TXT + 12 * k; const u8 id = quem_luta[k].id;
            if (!EXISTE(k) || r < (18 + 12 * k) >> 3 || r > (27 + 12 * k) >> 3) continue;
            if (parte == 2 && tipo) barra_desenha(k, 0, 5);
            if (FORA(y)) continue;
            if (parte == 1 || tipo == 1)
            {
                for (i = 0; i < 5 && nome_heroi[id][i] != 0xFF && !demonstra; i++) nome[i] = nome_heroi[id][i] + 0xA0;
                nome[i] = 0;
                escreve(tipo == 1 ? 160 : 104, y, nome, acesa[k] ? 2 : 8, 5);
            }
            i = fraco[k] ? 8 : 2;
            if (parte == 1 || !tipo) numero_dir(hx, y, hp_v[k], i);
            if ((parte == 1) == (tipo == 1)) { letra(hx, y, tipo ? 0x2D : 0xE0, i); if (!tipo) numero_dir(216, y, S16X(0x5E32, 0x80 * k), i); numero_dir(mx, y, mp_v[k], i); }
        }
        if (parte == 1) comandos(r, 1);
    }
    sujo |= bit_linha(r);
    lin = 0;
}
#define monta_quadro() pede(0x3F3F3F)         // quadro de cima inteiro
static LUTA void desenha_heroi(u8 k) { u8 r; for (r = (18 + 12 * k) >> 3; r <= (27 + 12 * k) >> 3; r++) pede(0x10100UL << (r - 1)); }

static LUTA void olha_quadro(void)          // compara com o que esta desenhado e pede so o que mudou
{
    static u32 antes; static u8 poder_v;
    MEMORIA; const u8 a = ATIVO, v = a & 0x80 ? V_NADA : SUB == 1 ? V_TEC : SUB == 2 ? V_ITEM : V_MENU, n = S(0xA6DE), volta = S(0xA86B); u8 k, ini = 0, jan = 0, dup = 0, mago = NADA, mostra = NADA; u32 h;
    if (v == V_MENU)
    {
        if (volta) mostra = S(0xA62D);      // escolhendo o alvo de uma tecnica ou item: sem janelas, aceso o nome de quem recebe (C1:0561)
        else
        {
            mostra = a;
            for (k = 0; k < 3; k++) if (EXISTE(k) && quem_luta[k].id == 6) mago = k;
            for (k = 0; k < 3; k++) if (!(SX(0xA6D9, k) & 0x80))
            {
                jan |= 1 << k;
                if (n > 1 && combo & 1 << k && (mago == NADA || n == 3 || (k != mago && SX(0xA6D9, mago) & 0x80))) dup |= 1 << k;
            }
        }
    }
    for (k = 0; k < 3; k++) if (EXISTE(k))
    {
        const u16 hp = S16X(0x5E30, 0x80 * k), mp = S16X(0x5E34, 0x80 * k), cur = SX(0x99DD, k), max = SX(0x9F22, k);
        const u8 b = !max ? 0 : !cur ? 33 : 32 - min(32, (u16)(cur << 8) / max >> 3), ac = k == mostra, fr = !hp || (hp <= S16X(0x5E32, 0x80 * k) >> 3 && vtimer / 12 & 1);      // C1:05A7: com 1/8 da vida ou menos os numeros piscam a cada 12 quadros
        if (hp != hp_v[k] || mp != mp_v[k] || ac != acesa[k] || fr != fraco[k] || b < barra_v[k]) { hp_v[k] = hp; mp_v[k] = mp; acesa[k] = ac; fraco[k] = fr; barra_v[k] = b; if (v < V_TEC) desenha_heroi(k); else monta_quadro(); }
        else if (b != barra_v[k] && (t >> 1 & 3) == k) { const u8 de = barra_v[k]; barra_v[k] = b; if (v < V_TEC && b_tipo[S(0x2992) & 3]) barra_desenha(k, b > 32 ? 1 : (8 + de) >> 3, b >= 32 ? 5 : (8 + b) >> 3); }      // so o pedaco que mudou, um heroi por quadro
    }
    for (k = 3; k < 11; k++) ini = ini << 1 | (SX(0x96F5, k) != 0);
    h = (u32)v << 24;
    if (v < V_TEC) h |= ini | jan << 8 | dup << 12;
    else if (v == V_TEC)
    {
        if (!(t & 6)) for (poder_v = k = 0; k < 3; k++) poder_v = poder_v << 1 | tec_pode(tec_topo[a] + k, a);
        h |= (u32)a << 20 | (u32)poder_v << 16 | tec_lin[a] << 8 | tec_topo[a];
    }
    else { if (h != antes >> 24 << 24 || it_topo != (antes >> 16 & 255)) itens_lista(it_topo); h |= (u32)it_topo << 16; for (k = 0; k < 3; k++) if (itens_vaga[k] < 256) h += item_qtd[itens_vaga[k]]; }
    if (h == antes) return;
    if (v >= V_TEC || antes >> 24 >= V_TEC || jan != janelas_v || dup != dupla_v) monta_quadro(); else pede(0x003F);
    antes = h; tela_v = v; janelas_v = jan; dupla_v = dup;
}

// ------------------------------------------------------------------ textos da caixa de baixo
static LUTA u8 poe_nome(u8 n, const u8 *s, u8 max, u8 fim) { while (max-- && *s && *s != fim && n < 54) baixo[n++] = *s++; return n; }      // inimigo: as 11 letras, com os vaos do fim; tecnica: ate o primeiro vao (EF)
static LUTA u8 poe_heroi(u8 n, u8 id) { u8 j; for (j = 0; j < 5 && nome_heroi[id][j] != 0xFF && n < 54; j++) baixo[n++] = nome_heroi[id][j] + 0xA0; while (n && baixo[n - 1] == 0xEF) n--; return n; }
static LUTA void texto(const u8 *s, const u8 *arg, bool aos_poucos)      // troca os codigos do original: 0F e 0E numeros, 11 heroi, 12 tecnica ou inimigo, 1F item, 13 a 19 os nomes
{
    u8 n = 0;
    for (; *s && n < 54; s++)
    {
        const u8 c = *s;
        if (c == 0x0F || c == 0x0E)
        {
            u32 v = arg[0] | arg[1] << 8; u8 d[10], m = 0;
            if (c == 0x0F) v |= (u32)arg[2] << 16;
            arg += c == 0x0F ? 3 : 2;
            do { d[m++] = v % 10; v /= 10; } while (v);
            while (m) baixo[n++] = 0xD4 + d[--m];
        }
        else if (c == 0x11) n = poe_heroi(n, *arg++ & 7);
        else if (c == 0x12) { s++; n = poe_nome(n, r_rcc + 0x6500 + 11 * *arg++, 11, 0); }
        else if (c == 0x10) { const u8 *f = r_rcc + 0x0B5E + 11 * (242 + *arg++), e = *f == 0x2F; n = poe_nome(n, f + e, 11 - e, 0xEF); }
        else if (c == 0x1F) { const u8 *f = nomes_itens[*arg++]; u8 j; for (j = 0; j < 11 && f[j] != 0xFF && n < 54; j++) baixo[n++] = f[j] + 0xA0; while (n && baixo[n - 1] == 0xEF) n--; }
        else if (c >= 0x13 && c <= 0x19) n = poe_heroi(n, c - 0x13);
        else if (c >= 0x1B && c <= 0x1D) { if (EXISTE(c - 0x1B)) n = poe_heroi(n, quem_luta[c - 0x1B].id); }
        else if (c >= 0xA0) baixo[n++] = c;
    }
    baixo[n] = 0; baixo_n = n; baixo_q = aos_poucos ? 0 : n; baixo_t = 0;
    pede(0xC0); msg_vis = TRUE;
}
static LUTA u16 tempo_msg(void) { MEMORIA; const u8 k = S(0x2991) >> 3 & 7; return k == 7 ? 255 : (k + 1) * 32; }     // CD:019D
static u8 info_v, aviso_v, aviso_n; static u16 aviso_t, info_fim;      // info_fim: ate quando fica o texto que o menu ja largou
// 7E:... o que a caixa mostra; a fala do inimigo que esta na tela e quanto falta
static LUTA void info(u8 chave, const u8 *s, const u8 *arg)  // dica da tecnica ou do alvo: so quando muda; a fala de um inimigo tem preferencia
{
    if (aviso_v || chave == info_v) return;
    if (!s && msg_vis && info_v != 0xFF && (baixo_q < baixo_n || (s16)(info_fim - vtimer) > 0)) return;       // CD:04DF: o texto fica o tempo da opcao de mensagens, contado da ultima letra, mesmo com o golpe ja correndo
    info_v = chave;
    if (!s) { msg_vis = FALSE; return; }
    texto(s, arg, TRUE);
}
static LUTA void olha_info(void)
{
    MEMORIA; const u8 a = ATIVO;
    if (!(a & 0x80) && SUB == 1 && tec_cod[linha_tec()] < 0xF0 && S(0x2990) & 0x80) { const u8 c = tec_cod[linha_tec()]; info(c, r_info + r_info_i[c], NULL); return; }
    if (!(a & 0x80) && !SUB && ALVO && S(0xA62D) >= 3 && S(0xA62D) < 11)
    {
        const u8 q = S(0xA62D), id = quem_luta[q].id; u8 g[5]; const u16 k = 0x80 * q;
        if (r_rtipo[0x80 + id]) { info(0xFF, NULL, NULL); return; }
        g[0] = id; g[1] = SX(0x5E30, k); g[2] = SX(0x5E31, k); g[3] = SX(0x5E32, k); g[4] = SX(0x5E33, k);
        info(0x80 + q, r_msg + r_msg_i[SX(0x9F29, q) ? 11 : 12], g); return;
    }
    if (info_v != 117) info(0xFF, NULL, NULL);
}

static LUTA void faixas(u8 k)                    // linhas da tela com as janelas: quadro (aberto k de 10) e caixa da mensagem; a de cima vai em caixa_on
{
    const u8 c = embaixo ? 184 : 32;
    const u16 lo = c - k * 24 / 10, hi = c + k * 24 / 10;
    caixa2_on = 0;
    if (!k) { caixa_on = 0; return; }
    if (!msg_vis || k < 10) { caixa_on = lo; caixa_off = hi; }
    else if (embaixo) { caixa_on = 8; caixa_off = 32; caixa2_on = lo; caixa2_off = hi; }
    else { caixa_on = lo; caixa_off = hi; caixa2_on = 184; caixa2_off = 208; }
}

static LUTA void refaz_uma(void)                 // desenha uma linha da janela na memoria (ate umas 50 linhas de TV)
{
    u8 r;
    if (tela_v == V_TEC) pend &= ~0x3FUL; else if (tela_v == V_ITEM) pend &= ~0x3F003FUL;
    for (r = 0; r < 22; r++)
        if (pend & (1UL << r)) { pend &= ~(1UL << r); refaz(r < 6 ? r + 1 : r < 8 ? r + 17 : (r & 7) + 1, r >> 3); break; }
}
static u8 espera_linha;
static LUTA void solta_letras(void)              // a dica sai aos poucos, como no SNES (4 pontos por quadro): so as letras novas, e so as casas delas vao para o video
{
    s16 x0, x; u8 k = 0, c, n;
    if (!msg_vis || baixo_q >= baixo_n || (pend | sujo) & 0xC0) return;
    if (!baixo_t) baixo_t = vtimer;
    x0 = x = baixo_x;
    while (k < 3 && baixo_q < baixo_n && x < 12 + (s16)min(vtimer - baixo_t, 80) * 4)
    {
        perna(x, baixo[baixo_q]); lin = 23; solto(x, 190, baixo + baixo_q, 1); lin = 24; x = solto(x, 190, baixo + baixo_q, 1); lin = 0; baixo_q++; k++; info_fim = vtimer + tempo_msg();
    }
    if (!k) return;
    baixo_x = x; c = x0 >> 3; n = min(32, ((x + 12) >> 3) + 1) - c;
    DMA_queueDma(DMA_VRAM, tile_de(23, c), (LIVRE + c) * 32, n * 16, 2); DMA_queueDma(DMA_VRAM, tile_de(24, c), (LIVRE + 32 + c) * 32, n * 16, 2);
}
static u8 segura, na_tela;                       // na_tela: qual quadro o jogador esta vendo (a mao do menu so aparece junto com o dela)
static LUTA void envia(void)                     // manda as linhas prontas (1 KB cada), quantas couberem no intervalo da TV
{
    u8 r, n = 0, m; s16 cabe;
    if (pend && ++espera_linha > 6) { espera_linha = 0; refaz_uma(); }       // ha 6 quadros sem folga: refaz assim mesmo
    solta_letras();
    m = sujo; if (pend & 0x3F3F3F && ++segura < 24) m &= 0xC0; else segura = 0;      // o quadro de cima so vai para a tela inteiro
    cabe = m ? 3000 - (s16)DMA_getQueueTransferSize() : 0;      // os herois e os inimigos ainda vao pedir a parte deles neste quadro: passar do intervalo entorta a imagem
    for (r = 0; r < 8 && (!n || cabe >= 1024); r++)
        if (m & (1 << r))
        {
            DMA_queueDma(DMA_VRAM, tile_de(r < 6 ? r + 1 : r + 17, 0), (r < 6 ? TILE_TEXTO + (r << 5) : LIVRE + ((r - 6) << 5)) * 32, 32 * 16, 2);
            sujo &= ~(1 << r); n++; cabe -= 1024; if (r == 7) pernas();
        }
    if (!(pend & 0x3F3F3F) && !(sujo & 0x3F)) na_tela = tela_v;
}

static LUTA u8 perto(u16 c)                      // cor do Crono mais parecida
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

static LUTA u8 perto_na(u8 pal, u16 c)          // cor mais parecida numa paleta qualquer
{
    u8 k, m = 1;
    u16 melhor = 999;
    for (k = 1; k < (pal == 3 ? 14 : 16); k++)
    {
        const u16 p = paleta[(pal << 4) + k];
        const u16 d = abs((s16)(p & 15) - (c & 15)) + abs((s16)(p >> 4 & 15) - (c >> 4 & 15)) + abs((s16)(p >> 8 & 15) - (c >> 8 & 15));
        if (d < melhor) { melhor = d; m = k; }
    }
    return m;
}

// Algarismos do dano (branco) ou da cura (verde), com o desenho da ROM. SNES: branco 31,31,31 / 15,15,10 / 7,5,3; verde 16,31,18 / 5,13,13 / 7,5,3 [CERTO].
// O Mega Drive so tem as 4 paletas da cena: a cura usa a que tiver o verde mais parecido (o verde tem de passar do vermelho e do azul).
static u8 verde_pal;
static LUTA void algarismos(u32 *d, const u8 *c, u8 de, u8 ate)
{
    u8 i, r, k;
    for (i = de; i < ate; i++) for (r = 0; r < 8; r++)
    {
        const u8 a = b_algarismos[(i << 4) + 2 * r], b = b_algarismos[(i << 4) + 2 * r + 1]; u32 w = 0;
        for (k = 8; k--; ) w = w << 4 | c[(a >> k & 1) | (b >> k & 1) << 1];
        *d++ = w;
    }
}
static LUTA void tiles_num(void)
{
    u32 *const d = (u32 *)objetos_memoria_golpe() + 64;       // na abertura ainda nao ha golpe: usa a memoria dele, depois das pecas de tiles_campo
    u8 c[4], i, v = 0; u16 melhor = 999;
    c[0] = 0; c[1] = perto(0xEEE); c[2] = c[3] = perto(0x222);                 // a sombra do SNES e cinza; o mais perto dela na paleta do Crono e verde, e dano verde parece cura: fica o escuro
   
    algarismos(d, c, 0, 10); algarismos(d + 22 * 8, c, 10, 12);
    for (i = 1; i < 64; i++)
    {
        const s16 p = paleta[i], b = p >> 8 & 15, g = p >> 4 & 15, m = p & 15;
        const u16 e = abs(m - 8) + abs(g - 14) + abs(b - 8) + (g >= max(m, b) + 4 ? 0 : 40);
        if (!(i & 15) || i >= 62) continue;                 // 0 de cada paleta e transparente; 62 e 63 sao os comandos de luz e sombra
        if (e < melhor) { melhor = e; v = i; }
    }
    verde_pal = v >> 4; c[1] = v & 15; c[2] = perto_na(verde_pal, 0x662); c[3] = perto_na(verde_pal, 0x222);
    algarismos(d + 10 * 8, c, 0, 12);
    DMA_queueDma(DMA_VRAM, d, T_NUM * 32, 10 * 16, 2);
    DMA_queueDma(DMA_VRAM, d + 10 * 8, (T_NUM + 16) * 32, 14 * 16, 2);
}

// A mao do alvo e os quatro cantos de quem escolhe (um canto so, espelhado), com o desenho da ROM. A cor E vai do preto ao branco e volta em 62 quadros
// (CF, tabela D1:5980); a paleta do Mega Drive e a do Crono, entao o desenho e refeito com o cinza mais parecido, so quando ele muda.
static u8 mao_v;
static LUTA u8 mao_cor(void) { const u8 p = vtimer % 62, n = p < 32 ? p : 62 - p; return perto(((n * 15) >> 6) * 0x222); }
static LUTA void mao_pinta(u32 *d, u8 e)
{
    const u8 branco = perto(0xEEE), escuro = perto(0x222); u8 i;
    mao_v = e;
    for (i = 0; i < 40; i++) *d++ = (b_mao_alvo[i][0] & e * 0x11111111UL) | (b_mao_alvo[i][1] & branco * 0x11111111UL) | (b_mao_alvo[i][2] & escuro * 0x11111111UL);
}
static LUTA void mao_brilha(void)
{
    MEMORIA; u8 e; u32 *m;
    if (vtimer & 1 || ATIVO & 0x80 || (e = mao_cor()) == mao_v || !(m = (u32 *)fx_bloco())) return;
    mao_pinta(m, e); DMA_queueDma(DMA_VRAM, m, (T_NUM + 10) * 32, 5 * 16, 2);
}
static LUTA void tiles_campo(void)               // a mao do alvo e os cantos de quem escolhe, nas cores do Crono (fora das faixas a paleta 3 e a dele)
{
    // a sombra de quem esta no ar (metade da esquerda), do tamanho da do SNES [CERTO: foto 2530 da 113], na mesma cor (cinza escuro)
    static const u32 sombra[8] = {0, 0x0000FFFF, 0x00FFFFFF, 0x0FFFFFFF, 0x0FFFFFFF, 0x00FFFFFF, 0x0000FFFF, 0};
    u32 *const t = objetos_memoria_golpe();  // na abertura ainda nao ha golpe: usa a memoria dele
    const u32 esc = perto(0x222) * 0x11111111UL; u8 i;
    mao_pinta(t, mao_cor());
    for (i = 0; i < 8; i++) t[40 + i] = sombra[i] & esc;
    memcpy(t + 48, b_mao_menu, 128);                                // a mao do menu, no lugar da mao das falas (desenha_caixas a poe de volta no fim da luta)
    DMA_queueDma(DMA_VRAM, t, (T_NUM + 10) * 32, 6 * 16, 2);
    DMA_queueDma(DMA_VRAM, t + 48, TILE_MAO * 32, 4 * 16, 2);
}

// Endereco e dado sem interrupcao no meio: se um corte da tela caia bem entre os dois, a celula se perdia e ficava um quadradinho escuro na janela [CERTO: achado e repetido em 28/12/2026]
static LUTA void poe_cel(u16 v, u8 c, u8 l) { u16 sr; SEM_CORTE(sr); VDP_setTileMapXY(WINDOW, v, c, l); COM_CORTE(sr); }
static LUTA void poe_janelas(void)               // camada da caixa: quadro de cima nas linhas 1 a 6, caixa de baixo nas 23 a 25
{
    u8 r, c;
    const u8 q = embaixo ? 19 : 0, m = embaixo ? 1 : 23;   // quadro nas linhas 1 a 6 (ou 20 a 25) e mensagem nas 23 a 25 (ou 1 a 3)
    for (r = 1; r <= 6; r++)
        for (c = 0; c < 32; c++) poe_cel(TILE_ATTR_FULL(PAL3, 1, 0, 0, TILE_TEXTO + ((r - 1) << 5) + c), c, r + q);
    for (c = 0; c < 32; c++)
    {
        poe_cel(TILE_ATTR_FULL(PAL3, 1, 0, 0, LIVRE + c), c, m);
        poe_cel(TILE_ATTR_FULL(PAL3, 1, 0, 0, LIVRE + 32 + c), c, m + 1);
        perna_grava(c, perna_fundo(c), 8); poe_cel(TILE_ATTR_FULL(PAL3, 1, 0, 0, T_PERNA + c), c, m + 2);
    }
}

// ------------------------------------------------------------------ poses
// Parado, o heroi olha para o inimigo vivo mais proximo (C1:2F31: alvo 5 da tabela C1:0051, angulo pela C0:F300 em passos de 8 pontos, direcao pela C0:F700)
static LUTA u8 olha_perto(u8 p)
{
    MEMORIA; const s16 x = SX(0x1D0C, p), y = SX(0x1D23, p); u32 menor = 0xFFFFFFFF; s16 mx = 0, my = 0; u16 ax, ay; u8 i;
    for (i = 3; i < 11; i++) if (SX(0x96F5, i))
    {
        const s16 dx = SX(0x1D0C, i) - x, dy = SX(0x1D23, i) - y; const u32 d = (u32)((s32)dx * dx) + (u32)((s32)dy * dy);
        if (d < menor) { menor = d; mx = dx; my = dy; }
    }
    if (menor == 0xFFFFFFFF) return OBJ(p)->dir;
    ax = abs(mx) >> 3; ay = abs(my) >> 3;
    if (ax > ay || (ax == ay && ax && (mx < 0) == (my >= 0))) return mx < 0 ? ESQ : DIR;      // na diagonal exata a tabela da ROM da baixo-direita = baixo, cima-esquerda = cima, as outras duas de lado
    return my < 0 ? CIMA : BAIXO;
}
static LUTA void uma_vez(Objeto *o, u8 n) { anima(o, n, A_VEZES); o->vezes = 2; }
static LUTA void fixa(Objeto *o, u8 n) { o->modo = A_LIVRE; anima(o, n, A_FIXA); }
static bool pose_acabou(const Objeto *o) { return o->modo != A_VEZES || o->vezes <= 1; }
static u8 acao;                             // 0 nada, 1 o golpe roda, 2 acabou (faltam os numeros)
#define golpe_anda() (acao == 1)
bool luta_para(void) { return acao != 0; }     // do golpe montado ate os numeros sumirem o relogio das animacoes para para todos (objetos.c, move_objetos)
static u8 pose_v[3], pose_presa;            // a pose de estado de cada heroi; pose_presa: abertura, vitoria e derrota mandam nas poses
static u16 lr;                              // quadros com L e R apertados (99CF)
static LUTA u8 pose_estado(u8 p)            // tabela CC:F77F: 4 bytes por estado (byte, bits, cor, pose)
{
    MEMORIA; const u16 k = 0x80 * p; const u8 *q = r_rcf + 0xF77F - 0xF500; u8 i = 0;
    for (; !(q[0] & 0x80); q += 4, i++)
    {
        if (!(SX(0x5E4A, k + q[0]) & q[1])) continue;
        if (q[3] == 0xFF) { if (S(0xA0A7)) continue; return 3; }
        return q[3];
    }
    return SX(0x5E2F, k) & 1 ? 0x12 : 3;
}
static LUTA void poses(void)
{
    MEMORIA; u8 p, e;
    for (p = 0; p < 3; p++) SX(0xA0A8, p) = EXISTE(p) && SX(0x5E4A, 0x80 * p) & 0x80;       // caido: a mira pula (C1:2F97 e 2045)
    if (!pose_presa && !golpe_anda())
    {
        p = t & 3;
        if (p < 3 && EXISTE(p))
        {
            Objeto *o = OBJ(p); u8 n = pose_estado(p);
            if (n == 3) { o->dir = SX(0x96DB, p) = olha_perto(p); if (lr) n = 0x2B; }
            if (pose_v[p] != n) { pose_v[p] = n; fixa(o, n); }
        }
    }
    if (golpe_anda()) return;
    for (e = 0; e < 8; e++) if (EXISTE(3 + e) && SX(0x96F5, 3 + e))
    {
        const u8 n = SX(0x5E0D, e); Objeto *o = OBJ(3 + e); u8 k;
        if (SX(0x9FF7, 3 + e)) { if (o->visivel) { o->visivel = FALSE; fora_v |= 1 << e; } } else if (fora_v >> e & 1) { fora_v &= ~(1 << e); o->visivel = TRUE; }       // trocou de forma, ou o Guardian refez o Bit
        o->dir = SX(0x96DE, e) & 3;
        if (SX(0x974A, e) == n) continue;
        SX(0x974A, e) = n; k = r_rcf[0xFB91 - 0xF500 + n];
        if (k == 1) SX(0x9829, e) = 0;
        fixa(o, !k ? 3 : k == 1 ? 1 : 6);
    }
}

// ------------------------------------------------------------------ numeros do dano e da cura (CF:E780): sobem e descem pela tabela D1:5E10 e somem depois de 56 passos
static struct { u16 v; u8 x, y, tipo; } nums[11];
static u8 num_t; static s8 num_alto; static bool num_houve;
static LUTA void num_comeca(u8 conjunto)
{
    MEMORIA; u8 i; const u8 c = 0x2C * conjunto;
    for (i = 0; i < 11; i++)
    {
        const u8 k = c + 4 * i;
        nums[i].tipo = SX(0x96F5, i) ? SX(0xAD9E, k) & 0x7F : 0;
        if (!nums[i].tipo) continue;
        nums[i].v = SX(0xAD9C, k) | SX(0xAD9D, k) << 8; nums[i].x = (OBJ(i)->x >> 4) - cam_x; nums[i].y = (OBJ(i)->y >> 4) - cam_y;
    }
    num_t = 1; num_alto = 0; num_houve = TRUE;
}
static LUTA void num_passo(void) { if (!num_t) return; { const u8 d = r_rsobe[num_t - 1]; if (d == 0x80) { num_t = 0; return; } num_alto += (s8)d; num_t++; } }
void golpe_numeros(u8 conjunto) { const u8 a = banco5(1); num_comeca(conjunto); banco5(a); }
bool golpe_numeros_acabou(void) { return !num_t; }
void herois_saem(bool sai)                  // o golpe vai mexer nas cores do cenario: os herois que usam as paletas dele mudam para as da gente (objetos.c)
{
    extern bool heroi_sai(Objeto *o, u8 h); extern void heroi_volta(Objeto *o, u8 h); u8 i;
    for (i = 0; i < 3; i++) if (EXISTE(i)) { if (sai) heroi_sai(OBJ(i), quem_luta[i].id); else heroi_volta(OBJ(i), quem_luta[i].id); }
}
void golpe_clareia(u8 q, u8 cores, bool liga)
{
    if (!liga) { cor_volta(OBJ(q)); return; }
    // cores: os canais fracos do brilho do golpe (golpe_dados.py). O 4 recebe os que clareiam e o 5 os que ficam: nos dois, os fortes (0 = todos)
    cor_volta(OBJ(q)); cor_some(OBJ(q), (cores & 8 ? 0x50 : 0x40) | (cores & 7 ? (cores & 7) ^ 7 : 0), 0x1F, cores & 8 ? 0 : 0xFF, 0);
}

// ------------------------------------------------------------------ o menu (C1:1130 a 1800): as mesmas decisoes do original, na mesma memoria
static u8 novo, novo_dir, repete;           // apertados desde a ultima vez que o menu correu (o original so olha a cada dois quadros)
enum {P_CONFIRMA = 0x80, P_CONFIRMA2 = 0x40, P_DESCE = 0x20, P_SOBE = 0x10, P_VOLTA = 8};
static LUTA void le_menu(void)              // direcional: repete depois de 15 quadros parado
{
    const u16 b = botoes_novos; const u16 d = botoes & (BUTTON_UP | BUTTON_DOWN | BUTTON_LEFT | BUTTON_RIGHT);
    if (acao_nova & AC_OK) novo |= P_CONFIRMA;      // as acoes escolhidas no Config, como no SNES (7E:00F8)
    if (acao_nova & AC_MENU) novo |= P_CONFIRMA2;
    if (acao_nova & AC_VOLTA) novo |= P_VOLTA;
    if (acao_nova & AC_DIREITA) novo |= P_DESCE;
    if (acao_nova & AC_ESQUERDA) novo |= P_SOBE;
    novo_dir |= b & (BUTTON_UP | BUTTON_DOWN | BUTTON_LEFT | BUTTON_RIGHT);
    if (!d || b & d) repete = 15; else if (repete) repete--; else if (!(t & 3)) novo_dir |= d;
}
static LUTA void alvos(void) { MEMORIA; S(0x960F) = ATIVO; CHAMA(regras_alvos); }      // C1:1F79: quem pode ser escolhido e quem esta escolhido
static LUTA void parceiro(u8 p)             // o par da dupla perde a vez
{
    MEMORIA;
    if (!(SX(0xA6D9, p) & 0x80)) S(0xA6DE)--;
    SX(0xA6D9, p) = 0xFF; SX(0x93EE, 7 * p) &= 0x7F;
}
static LUTA void manda_acao(void)           // C1:161A
{
    MEMORIA; const u8 p = ATIVO, c = 7 * p; u8 tipo, par = 0xFF, qual = 0, i;
    if (S(0xA86B)) { SUB = S(0xA86B) - 1; S(0xA86B) = 0; }
    ALVO--;
    if (!SUB) tipo = 0x80;
    else if (SUB == 1)
    {
        const u8 l = linha_tec(), e = 7 * tec_ent[l];
        par = SX(0x1A84, e); qual = tec_cod[l]; tipo = 0x20;
        if (FICA_LISTA) { u8 *const q = cursor_de(p); q[1] = tec_topo[p]; q[2] = tec_lin[p]; q[3] = qual; }
        if (par != 0xFF) { parceiro(par & 15); if (par >> 4 != 15) parceiro(par >> 4); }
    }
    else { gasta(item_num[it_reg], FALSE); item_qtd[it_reg]--; tipo = 0x40; qual = item_num[it_reg]; guarda_itens(); }
    if (FICA_LINHA) cursor_de(p)[0] = SX(0x95DC, p); else for (i = 0; i < 3; i++) SX(0x95DC, i) = 0;     // sem a memoria do cursor, todos voltam para a primeira linha
    S(0x960E) = S(0x9614) = 0;
    SX(0x99D4, S(0x99D8)) = p;
    SX(0x93EE, c) = (SX(0x93EE, c) & 0x7F) | 0x40; SX(0x93EF, c) = tipo; SX(0x93F0, c) = SUB; SX(0x93F1, c) = S(0xA62D); SX(0x93F3, c) = par; SX(0x93F4, c) = qual;
    S(0x99D8)++; SUB = 0; S(0xA6DF) = 0xFF; S(0xA6DE)--; SX(0xA6D9, p) = 0xFF;
    for (i = 0; i < 3 && SX(0xA6D9, i) & 0x80; i++);
    S(0xA6DD) = ATIVO = i < 3 ? SX(0xA6D9, i) : 0xFF;
    S(0xA862) = S(0x99E0) = 0;
}
static LUTA void escolhe_alvo(void)         // C1:1540
{
    MEMORIA; u8 k;
    // nas tecnicas de area (Cyclone, Slash...) quem troca o alvo e a propria regra (C1:2174 a 2309), pelo direcional em 7E:00EF, na ordem do SNES
    S(0xEF) = (novo_dir & BUTTON_UP ? 8 : 0) | (novo_dir & BUTTON_DOWN ? 4 : 0) | (novo_dir & BUTTON_LEFT ? 2 : 0) | (novo_dir & BUTTON_RIGHT ? 1 : 0);
    alvos(); S(0xEF) = 0;
    if (S(0x9613) & 0x80 || novo & P_VOLTA)
    {
        if (!(S(0x9613) & 0x80)) efeito(0);
        S(0x9614) = S(0x960E) = 0; ALVO--;
        if (S(0xA86B)) { SUB = S(0xA86B) - 1; S(0xA86B) = 0; }
        return;
    }
    if (novo & (P_CONFIRMA | P_CONFIRMA2)) { efeito(0); manda_acao(); return; }
    if (S(0x960C) & 0x80 || !novo_dir) return;
    efeito(0); k = S(0x9614);
    if (novo_dir & (BUTTON_RIGHT | BUTTON_DOWN)) do k = k >= 10 ? 0 : k + 1; while (SX(0x99C0, k) & 0x80);
    else do k = k ? k - 1 : 10; while (SX(0x99C0, k) & 0x80);
    S(0x9614) = k; S(0xA62D) = SX(0x99C0, k);
}
static LUTA void mira(void) { MEMORIA; alvos(); if (S(0x9613) & 0x80) S(0x9614) = 0; else ALVO++; }
static LUTA void menu_tec(void)
{
    MEMORIA; const u8 p = ATIVO; s16 l = linha_tec();
    if (novo & P_CONFIRMA) { efeito(0); if (tec_pode(l, p)) { S(0x960D) = SX(0x1A81, 7 * tec_ent[l]); mira(); } return; }
    if (novo & P_VOLTA) { efeito(0); SUB = 0; volta_lista(p); return; }
    if (novo_dir & (BUTTON_UP | BUTTON_LEFT)) { efeito(0); do l--; while (l >= 0 && tec_cod[l] >= 0xF0); if (l < 0) return; }
    else if (novo_dir) { efeito(0); do l++; while (l < tec_n && tec_cod[l] >= 0xF0); if (l >= tec_n) return; }
    if (l < tec_topo[p]) tec_topo[p] = l;
    if (l > tec_topo[p] + 2) tec_topo[p] = l - 2;
    tec_lin[p] = l - tec_topo[p];
}
static LUTA void menu_item(void)
{
    MEMORIA;
    if (novo & P_CONFIRMA)
    {
        const u16 k = itens_vaga[it_lin];
        efeito(0);
        if (k < 256 && item_num[k] && item_qtd[k]) { it_reg = k; S(0x9F35) = item_num[it_reg]; S(0x960D) = item_modo(item_num[it_reg]); mira(); }
    }
    else if (novo & P_VOLTA) { efeito(0); SUB = 0; }
    else if (novo_dir & (BUTTON_UP | BUTTON_LEFT)) { efeito(0); if (it_lin) it_lin--; else if (it_topo) it_topo--; }
    else if (novo_dir) { efeito(0); if (it_lin < 2) it_lin++; else if (it_topo < 0xFA) it_topo++; }
    else if (novo & P_DESCE) { efeito(0); it_topo = min(0xFA, it_topo + 3); }
    else if (novo & P_SOBE) { efeito(0); it_topo = it_topo > 3 ? it_topo - 3 : 0; }
}
static LUTA void menu(void)
{
    MEMORIA; u8 p = S(0x95D6), k;
    for (k = 0; k < 3; k++) if (SX(0xA0B5, k)) { SX(0xA0B5, k) = 0; ganha_item(SX(0xA0B8, 8 * k)); }      // o item de luta que o Charm tirou (FD:B6CB, CF:FAE2)
    if (!(p & 0x80))                        // C1:1B4A: o proximo da fila de prontos entra no menu
    {
        volta_lista(p); SX(0x95DC, p) = FICA_LINHA && cursor_de(p)[0] < 3 ? cursor_de(p)[0] : 0;      // C1:1B38
        SX(0xA6D9, p) = p; S(0xA6DF) = 0xFF;
        S(0x95D6) = S(0x95D7); S(0x95D7) = S(0x95D8); S(0x95D9) = S(0x95D8);       // assim mesmo no original: a terceira casa nao se limpa
        S(0x95DA)--; S(0xA6DE)++;
        if (S(0xA6DD) & 0x80) S(0xA6DD) = p;
    }
    k = S(0xA6DD); ATIVO = k & 0x80 ? 0xFF : SX(0xA6D9, k); p = ATIVO;
    if (!(p & 0x80))
    {
        if (ALVO) escolhe_alvo();
        else if (SUB) { S(0x99E0) = S(0x99E1); if (SUB == 1) menu_tec(); else menu_item(); }
        else
        {
            S(0x99E0) = 0;
            if (novo_dir & (BUTTON_LEFT | BUTTON_RIGHT))           // troca de heroi: a linha escolhida vai junto
            {
                if (S(0xA6DE) != 1) efeito(0);
                do { if (novo_dir & BUTTON_LEFT) k = k ? k - 1 : 2; else k = k >= 2 ? 0 : k + 1; } while (SX(0xA6D9, k) & 0x80);
                S(0xA6DD) = k; if (!FICA_LINHA) SX(0x95DC, k) = SX(0x95DC, p); else SX(0x95DC, p) = cursor_de(p)[0] < 3 ? cursor_de(p)[0] : 0;      // C1:1202
            }
            else if (novo_dir & BUTTON_UP) { efeito(0); SX(0x95DC, p) = SX(0x95DC, p) ? SX(0x95DC, p) - 1 : 2; }
            else if (novo_dir & BUTTON_DOWN) { efeito(0); SX(0x95DC, p) = SX(0x95DC, p) >= 2 ? 0 : SX(0x95DC, p) + 1; }
            else if (novo & P_CONFIRMA)
            {
                efeito(0);
                if (!SX(0x95DC, p)) { S(0x960D) = 7; alvos(); ALVO++; }
                else if (SX(0x95DC, p) == 1) { if (!(S(0xA0A7) & 1)) { tec_lista(p); SUB = 1; if (FICA_LISTA && tec_cod[linha_tec()] != cursor_de(p)[3]) tec_lin[p] = tec_topo[p] = 0; if (tec_cod[linha_tec()] >= 0xF0) tec_lin[p] = tec_cod[1] < 0xF0 && tec_cod[0] >= 0xF0, tec_topo[p] = 0; } }
                else if (!S(0xA0A7)) { itens_lista(it_topo); SUB = 2; }
            }
        }
    }
    novo = novo_dir = 0;
}

// ------------------------------------------------------------------ o que as regras pedem
static u8 passo, perdeu; static u16 ts; static u32 prazo, golpe_ini;
static LUTA void solta(void) { regras_estado = R_CORRE; passo = 0; ts = 0; }
static LUTA void golpe_monta(void)          // servico 4: o golpe que as regras decidiram (AE91 em diante)
{
    static const u8 outros2[3][2] = {{1, 2}, {2, 0}, {0, 1}};       // CC:FBC8
    MEMORIA; Golpe_pede p; const u8 autor = S(0xAE91), tipo = S(0xAE92), qual = S(0xAE93); u16 m; u8 i, n = 0;
    memset(&p, 0, sizeof(p));
    p.autor = autor; p.ajuda1 = p.ajuda2 = p.alvo = NADA; p.critico = S(0xAE9B) >> 7; p.errou = S(0xAE94) >> 6 & 1;
    if (autor < 3)
    {
        const u8 id = quem_luta[autor].id;
        p.tipo = tipo == 1 ? G_ATAQUE : tipo == 2 ? G_TECNICA : G_ITEM;
        p.n = tipo == 1 ? id : tipo == 2 ? qual : qual >= 0xBC ? qual - 0xBC : qual;
        p.arma = FICHA(id, F_EQUIPO + 2);
        p.ajuda1 = S(0xAE97); p.ajuda2 = S(0xAE98);
        if (p.ajuda1 & 0x80) p.ajuda1 = outros2[autor][0];
        if (p.ajuda2 & 0x80) p.ajuda2 = outros2[autor][1];
        if (p.ajuda1 == p.ajuda2) p.ajuda2 = 3 - autor - p.ajuda1;
    }
    else { p.tipo = tipo == 1 ? G_BASICO : G_MAGIA; p.n = tipo == 1 ? quem_luta[autor].id + (qual ? 256 : 0) : qual; p.ajuda1 = S(0xAE97); p.ajuda2 = S(0xAE98); }
    if (p.ajuda1 > 10 || !SX(0x96F5, p.ajuda1)) p.ajuda1 = NADA;
    if (p.ajuda2 > 10 || !SX(0x96F5, p.ajuda2)) p.ajuda2 = NADA;
    for (m = S(0xAE95) | S(0xAE96) << 8, i = 0; i < 11; i++, m <<= 1) if (m & 0x8000) { p.alvo = i; break; }
    for (m = S(0xAE99) | S(0xAE9A) << 8, i = 0; i < 11; i++, m <<= 1) if (m & 0x8000 && SX(0x96F5, i)) p.outros[n++] = i;
    p.outros[n] = NADA;
    for (i = 0; i < 11; i++)
    {
        const u8 v = SX(0x96F5, i) && EXISTE(i);
        golpe_lutador(i, v ? quem_luta[i].obj : NADA, i < 3 ? NADA : quem_luta[i].id);
    }
    num_t = 0; num_houve = FALSE; golpe_ini = vtimer; acao = 1;
    golpe_comeca(&p);
}
static LUTA void golpe_fecha(void)          // cada um fica onde o golpe o deixou
{
    MEMORIA; u8 i;
    for (i = 0; i < 11; i++) if (EXISTE(i) && SX(0x96F5, i))
    {
        const Objeto *o = OBJ(i); const u8 x = (o->x >> 4) - cam_x, y = (o->y >> 4) - cam_y;
        SX(0x1D0C, i) = x; SX(0x1D23, i) = y; SX(0x96DB, i) = o->dir;
        if (i > 2) { const u8 e = i - 3; SX(0x98AF, e) = x; SX(0x98B7, e) = y; SX(0x974A, e) = 0xFF; }
    }
    memset(pose_v, 0xFF, 3); CHAMA(regras_caixas); acao = 0;
}
static u8 morre_q, morre_t;                 // quem esta sumindo e ha quantos quadros
static LUTA void pose_todos(u8 n, bool caidos)
{
    MEMORIA; u8 p;
    pose_presa = 1;
    for (p = 0; p < 3; p++) if (EXISTE(p) && (caidos || !(SX(0x5E4A, 0x80 * p) & 0x80))) { uma_vez(OBJ(p), n); pose_v[p] = 0xFF; }
}
// tempo_msg: la em cima, com os textos
static LUTA void atende(void)
{
    MEMORIA; u8 i;
    ts++;
    switch (regras_pedido)
    {
        case S_CENA: prazo = vtimer * 10; solta(); break;
        case S_ESPERA:                      // dois quadros: no primeiro o aviso de fuga e os passos; no segundo o menu e os passos. As regras levam uns 2 centesimos de quadro a mais no original: a volta dura 2,1 [CERTO: 7E:AFAB]
            if (!passo)
            {
                if (lr && S(0x2989) & 0x80) { lr = 0; if (!S(0x99D1)) { S(0x99D1) = 1; info_v = 0xFF; info(117, r_info + r_info_i[117], NULL); } }
                passo = 1;
            }
            if (vtimer * 10 < prazo) break;
            menu();
            { u8 q = 0; for (i = 0; i < 11; i++) if (SX(0x96F5, i)) q++; prazo = max(prazo, vtimer * 10 - 20) + (q > 3 ? 25 : 21); } solta();      // SNES: 2,05 quadros por volta com ate 3 na luta, 2,50 com mais
            break;
        case S_ACAO:
            if (!passo) { golpe_monta(); passo = 1; break; }
            if (t & 1) menu();
            if (acao != 2) break;
            if (!num_houve) { num_comeca(0); break; }
            if (!num_t) { golpe_fecha(); prazo = vtimer * 10; solta(); }
            break;
        case S_TIRA:                        // servico 6: do ultimo ao primeiro, um de cada vez
            if (morre_t) break;
            for (i = 10; i > 2; i--) if (SX(0xAEB0, i))                 // AEB3: um byte por inimigo
            {
                if (!passo && EXISTE(i) && !SX(0x9FF7, i) && !quem_luta[i].parado) { passo = 1; morre_q = i; morre_t = 1; efeito(149 | 256); return; }
                if (EXISTE(i) && SX(0x9FF7, i)) OBJ(i)->visivel = FALSE;
                passo = 0; SX(0xAEB0, i) = 0; SX(0x98A7, i - 3) = 0; SX(0x96F5, i) = 0;
            }
            prazo = vtimer * 10; solta();
            break;
        case S_VENCEU: case S_PERDEU:
            if (ts == 1)
            {
                for (i = 0; i < 8; i++) SX(0x98A7, i) = 0;
                for (i = 0; i < 5; i++) SX(0x95D5, i) = 0xFF;
                for (i = 0; i < 3; i++) SX(0xA6D9, i) = 0xFF;
                S(0xA6DD) = 0xFF; S(0xA6DE) = SUB = ALVO = S(0x99E0) = 0;
                perdeu = regras_pedido == S_PERDEU;
                if (!perdeu && S(0x2989) & 1) ts = 64;
            }
            if (ts == 4) pose_todos(perdeu ? 8 : 10, perdeu);
            if (ts > 67) solta();
            break;
        case S_TEXTO:                       // o item ganho (FD:AD75) e o do Charm (C1:BC2A) vem em 7F:0200, os outros nomes em 7E:0200; os sons sao os de dentro da luta (D1:EE99). CD:01B3: aparece inteira, espera 16 quadros e mais o tempo da configuracao (ou o botao), some e espera outros 16
        {
            const u8 k = regras_arg;
            if (ts == 1 && !passo) { u8 g[4]; for (i = 0; i < 4; i++) g[i] = SX(0x200, i); if (k == 3) g[0] = S(0x10200); info_v = 0xFF; aviso_v = 0; if (k >= 4 && k <= 7) efeito((k == 4 ? 0x89 : 0x88) | 256); texto(r_msg + r_msg_i[k], g, FALSE); aviso_v = 1; aviso_t = 0; passo = 0; }
            if (!passo && ts > 16 && (ts > 16 + (k == 8 ? 60 : tempo_msg()) || (k != 8 && acao_ctl & AC_OK))) { passo = 1; ts = 0; msg_vis = FALSE; aviso_v = 0; }
            if (passo && ts > 16) { prazo = vtimer * 10; solta(); }
            break;
        }
        case S_AVISO:                       // CD:0293: a fala do inimigo fecha sozinha; a mesma de novo, enquanto aparece, nao conta
            if (ts == 1)
            {
                if (aviso_v && aviso_n == regras_arg) { solta(); break; }
                aviso_n = regras_arg; aviso_v = 1; aviso_t = 9 + tempo_msg(); texto(r_aviso + r_aviso_i[regras_arg], NULL, FALSE);
            }
            if (ts > 9) solta();
            break;
        default: solta(); break;
    }
}

static LUTA void luta_quadro(void)
{
    MEMORIA; u8 i;
    if (fase == B_ABRE)
    {
        if (t == T_JANELA - 14) { tiles_campo(); }
        if (t == T_JANELA - 12) { olha_quadro(); tiles_num(); }
        if (t == T_JANELA - 10) { monta_quadro(); baixo[0] = baixo_n = baixo_q = 0; pede(0xC0); }      // as linhas, 1 por quadro
        if (t == T_JANELA) poe_janelas();
        if (t > T_JANELA) aberto = min(10, t - T_JANELA);           // abre do meio para fora em 10 quadros (2330 a 2340)
        if (t == T_JANELA + 10) { for (i = 0; i < 3; i++) if (EXISTE(i)) OBJ(i)->dir = SX(0x96DB, i) = olha_perto(i); pose_todos(12, FALSE); }      // saca a arma [CERTO: medido no SNES]
        if (t >= T_JANELA + 10 && regras_estado == R_PEDE) { combo = combos(); fase = B_LUTA; t = 0; }
    }
    if (fase == B_LUTA)
    {
        if (pose_presa && t == 64 && regras_pedido < S_VENCEU) { pose_presa = 0; memset(pose_v, 0xFF, 3); }
        le_menu();
        if (!acao)                          // CF:E700: L e R apertados por 120 quadros: foge
        {
            if ((acao_ctl & (AC_DIREITA | AC_ESQUERDA)) == (AC_DIREITA | AC_ESQUERDA) || (botoes & BUTTON_C && botoes & BUTTON_B)) { if (++lr >= 120 && !(S(0x2989) & 0x80)) S(0x99CD) = 1; }      // no controle de 3 botoes: Start e C
            else { lr = 0; S(0x99D1) = 0; }
        }
        if (!acao) { regras_limpa(regras_passo_); if (luta_partes) regras_limpa(regras_partes_); }     // CF:F978: o passo dos inimigos, todo quadro
        if (regras_estado == R_PEDE) atende();
        if (regras_estado == R_FIM) { regras_guarda(); mem[0x1EC] = perdeu; regras_estado = R_PARADA; TSK_userSet(NULL); fase = perdeu && !pode_perder ? B_PERDEU : B_FECHA; t = 0; msg_vis = FALSE; }
        if (aviso_t && !--aviso_t) { aviso_v = 0; aviso_n = 0xFF; msg_vis = FALSE; info_v = 0xFF; }
        if (t & 1) olha_info(); else olha_quadro(); if (acao != 1) { fx_livre(); mao_brilha(); }
    }
    { static u16 atr0; u8 f = min((u16)(atrasos - atr0), 3); atr0 = atrasos; do num_passo(); while (f--); }     // o numero pula o mesmo tempo que no SNES, mesmo com quadro atrasado
   
    if (fase == B_LUTA) poses();
    if (fase >= B_FECHA && t <= 10) aberto = 10 - min(10, t);
    if (fase < B_FECHA || t < 10) faixas(aberto);
    envia();
}

// ------------------------------------------------------------------ parte fixa: o que le a cena
void luta_sobra(void)                       // depois de tudo do quadro pronto: no tempo que sobra, uma linha da janela
{
    u8 a;
    if (!em_batalha || fase >= B_FECHA || TARDE(170) || GET_VCOUNTER >= 224 || !pend) return;
    a = banco5(1); espera_linha = 0; do refaz_uma(); while (pend && !TARDE(170) && GET_VCOUNTER < 224); banco5(a);
}
u8 luta_pressa(void) { return fase == B_LUTA && !acao && !morre_t && regras_estado == R_CORRE && vtimer * 10 + 10 >= prazo; }      // a volta das regras nao vai acabar na hora
u8 luta_adianta(void)
{
    u8 a;
    if (TARDE(150) || !em_batalha || fase != B_LUTA || acao || regras_estado != R_PEDE || regras_pedido != S_ESPERA || vtimer * 10 < prazo) return FALSE;
    a = banco5(1); atende(); banco5(a); return regras_estado == R_CORRE;
}
__attribute__((section(".gcc_except_table.tela_c"), noinline)) u8 batalha_vez(u16 bits)
{
    u8 i, a;
    if (acabou) { acabou = 0; if (!(bits & 0x8000)) { grupo_reune(); hist_fica(); } return TRUE; }     // no SNES o jogador volta a andar depois da luta, mesmo sem E3 01 no roteiro (112: emboscadas) [CERTO, out/rota112_s]
    if (em_batalha) return FALSE;
    if (!escala()) { if (!(bits & 0x8000)) { grupo_reune(); hist_fica(); } return TRUE; }       // ninguem para lutar: o jogador volta a mandar, como depois de uma luta (C0:024C)
    rola_alinha();
    SYS_setBank(3, banco_fisico[GD_BANCO]); golpe_prepara();              // os roteiros, os desenhos e os sons das lutas moram nele: a vaga 1 da cena fica com ele durante a luta
    objetos_luta(TRUE); explora = FALSE;                   // C0:3A8B
    em_batalha = TRUE; fase = B_ABRE; t = 0; acao = passo = perdeu = 0; num_t = 0; aberto = 0; morre_t = 0; lr = 0; novo = novo_dir = 0; aviso_v = 0; aviso_t = 0; info_v = 0xFF; pose_presa = 1; tela_v = V_NADA;
    memset(pose_v, 0xFF, 3); memset(hp_v, 0xFF, 6); memset(barra_v, 0, 3); memset(tec_lin, 0, 3); memset(tec_topo, 0, 3); it_topo = FICA_LISTA && cursor_luta[28] < 0xFB ? cursor_luta[28] : 0; it_lin = FICA_LISTA && cursor_luta[29] < 3 ? cursor_luta[29] : 0;
    resto_arq[0] = bits;          // C0:3A95: vai no save
    embaixo = (bits & 2) != 0; pode_perder = (bits & 0x2000) != 0; msg_vis = FALSE;
    a = banco5(1); regras_prepara(bits); banco5(a); luta_mapa(); regras_comeca();
    for (i = 0; i < 3; i++) if (EXISTE(i)) arma_pinta(OBJ(i), quem_luta[i].id);              // pode ter trocado de arma no menu
    fala_limpa();                                           // as letras da caixa viram o quadro da batalha
    pend = sujo = 0;
    musica_antes = bits & 0x4000 ? 0xFF : musica_tocando();     // D8 xx 40 (Yakra, 198): a musica fica a que o roteiro pos antes (EA 29) e ele mesmo troca depois [CERTO: roteiro; SUPOSICAO: o bit]
    if (!(bits & 0x4000)) { guarda_musica(); toca_musica(cena_atual == 291 ? 0x36 : 69); }      // 291: o roteiro dela poe 36 em 7E:01FA, a musica das lutas do lugar
    buf = fala_memoria();
    return FALSE;
}

static void fecha(void)
{
    u8 i; MEMORIA;
    caixa_on = caixa2_on = 0; pend = sujo = 0;
    desenha_caixas();
    fala_limpa();
    for (i = 3; i < 11; i++) if (EXISTE(i) && !SX(0x96F5, i) && !quem_luta[i].parado) { OBJ(i)->visivel = FALSE; OBJ(i)->dorme = TRUE; }       // e o roteiro dele para (C0:07EC); so o 0C acorda
    if (perdeu && pode_perder) for (i = 0; i < 12; i += 2) while (SX(0x2D01, i)) { SX(0x2D01, i)--; ganha_item(SX(0x2D00, i)); }
    for (i = 0; i < 3; i++) if (EXISTE(i)) { Objeto *h = OBJ(i); h->modo = A_LIVRE; if (!perdeu) anima_parado(h); }      // luta que se pode perder: ficam caidos (C0:0715)
    objetos_luta(FALSE);
}

static void lugares(void)                   // os inimigos andam pelas regras: a posicao da tela vai para o objeto
{
    u8 i; MEMORIA;
    for (i = 3; i < 11; i++) if (EXISTE(i) && SX(0x96F5, i))
    {
        Objeto *o = OBJ(i); const s16 x = (SX(0x1D0C, i) + cam_x) << 4, y = (SX(0x1D23, i) + cam_y) << 4;
        if (o->x != x || o->y != y) { o->x = x; o->y = y; frente_aqui(o); }
    }
}

u8 som_para(void); void som_segue(u8 toca, u16 parado);
static void pausa(void)                     // CD:3E44: Start para a luta inteira e a musica, com metade da luz, ate o proximo Start
{
    const u8 b = brilho; const u32 v0 = vtimer; u32 d; u8 toca;
    clareia(b >> 1, 0); toca = som_para();
    do quadro(); while (!(botoes_novos & BUTTON_START));
    d = vtimer - v0;
    clareia(b, 0); som_segue(toca, d); botoes_novos = 0;
    prazo += d * 10; golpe_ini += d; info_fim += d; if (baixo_t) baixo_t += d;      // o tempo parado nao conta
}
// As duas lutas com o Lavos acabam na tela, antes de o roteiro voltar (CD:03EE): 2A21 com o bit 0 (479) e vitoria: CD:0DB1; derrota nela ou com o bit 4 (475): CD:0D93
#define T_SOM (11 + 36)                     // a musica some
#define T_FIM (T_SOM + 131)
static __attribute__((section(".gcc_except_table.tela_c"), noinline)) void final_quadro(void)
{
    extern void tunel_pede(u8 f); extern bool tunel_escuro(void);
    if (t == 11) { caixa_on = caixa2_on = 0; pend = sujo = 0; desenha_caixas(); fala_limpa(); volume_musica(16, 0); }
    if (t == T_SOM) { if (perdeu) t = T_FIM; else tunel_pede(8); }
    if (t == T_SOM + 8 && !tunel_escuro()) t--;             // o tunel ainda vinha de uma cor clara
    if (t == T_FIM) { volume_musica(0, 255); toca_musica(0x3A); golpe_final(perdeu ? 0x87 : 0x84); }
    if (t > T_FIM) { t = T_FIM + 1; if (!golpe_final(0xFF)) { luta_pede[2] &= 0x80; fase = B_FECHA; t = 9; } }
}
void batalha_quadro(void)
{
    u8 a;
    if (fase == B_LUTA && botoes_novos & BUTTON_START && !clareando()) { MEMORIA; if (!(S(0x2989) & 0x20)) pausa(); }
    t++;
    mat_passo(); regras_sons();
    if (morre_t)                            // quem morreu fica vermelho e se desfaz em pontos (CF:FE20)
    {
        Objeto *o = OBJ(morre_q);
        if (morre_t == 1) morre_cor(o); else if (morre_t > 10) morre_ponto(o, morre_t - 11);
        if (++morre_t > 43) { morre_t = 0; o->visivel = FALSE; fora_v |= 1 << (morre_q - 3); cor_volta(o); }
    }
    c3_passo();
    if (acao == 1) { if (vtimer - golpe_ini < T_CARGA) golpe_adianta(); else if (!golpe_quadro()) { golpe_acaba(); acao = 2; } }
    else if (!acao && fase == B_LUTA) lugares();
    if (fase == B_ABRE && t == T_JANELA - 4) efeito(8);
    a = banco5(1); luta_quadro(); banco5(a);
    if (fase == B_FECHA && t == 10 && luta_pede[2] & (perdeu ? 0x11 : 1)) { fase = B_FINAL; t = 11; }
    if (fase == B_FINAL) final_quadro();
    if (fase == B_FECHA && t == 10)
    {
        fecha();
        if (luta_pede[1] != 0xFF && (musica_antes != 0xFF || luta_pede[2] & 0x80)) musica_antes = luta_pede[1];
        luta_pede[2] = 0;
        if (musica_antes != 0xFF) { toca_musica(musica_antes); volume_musica(0, 200); volume_efeitos(0, 255); }
    }
    if (fase == B_FECHA && t == 10 + 59)    // no SNES o roteiro so segue 64 quadros depois da musica do lugar (3959 -> 4023; o nosso leva mais 5 para rodar o roteiro)
    {
        em_batalha = FALSE;
        acabou = TRUE;
    }
    if (fase == B_PERDEU)                       // C0:0283 e C0:1BE6: as janelas fecham, a musica 26, a cena fica parada ate um botao, escurece um grau por quadro e o jogo volta ao comeco
    {
        static u8 saiu;
        if (t == 10) { saiu = FALSE; caixa_on = caixa2_on = 0; pend = sujo = 0; desenha_caixas(); fala_limpa(); toca_musica(0x26); }
        if (t > 11 && !saiu && botoes_novos) { saiu = TRUE; clareia(0, 1); }
        if (t > 11 && saiu && !clareando()) SYS_hardReset();
        if (t > 60000) t = 100;
    }
}

static u8 na_frente(s16 y, u8 h)            // 0 quando o pedaco encosta numa faixa de janela: tem de passar por tras dela
{
    return !((caixa_on && y < (s16)caixa_off && y + h > (s16)caixa_on) || (caixa2_on && y < (s16)caixa2_off && y + h > (s16)caixa2_on));
}

// Peca de 16x16 de um golpe. A que encosta na janela: ali a paleta 3 e a da janela e ela sairia preta (print 6). O que esta fora vai na frente de tudo,
// a fileira de 8 que cruza a borda vai por tras da janela e o resto nao e desenhado. (Toda por tras ficaria cinza: sem prioridade, a sombra a escurece.)
u16 golpe_peca32(u16 n, s16 x, s16 y, u16 attr)          // um bloco de 32x32 do circulo de luz; onde encosta na janela vai com prioridade baixa: a janela cobre
{
    if (x <= -32 || x >= 256 || y <= -32 || y >= 224 || n > 75) return n;
    VDP_setSpriteFull(n, x, y, SPRITE_SIZE(4, 4), attr | (na_frente(y, 32) ? 0x8000 : 0), n + 1);
    return n + 1;
}
u16 golpe_peca(u16 n, s16 x, s16 y, u16 attr)
{
    u8 c, r;
    if (x <= -16 || x >= 256 || y <= -16 || y >= 224) return n;
    if (na_frente(y, 16)) { VDP_setSpriteFull(n, x, y, SPRITE_SIZE(2, 2), attr, n + 1); return n + 1; }
    for (r = 0; r < 2; r++)
    {
        const s16 yy = y + r * 8;
        const u8 f = na_frente(yy, 8);
        if (!f && ((yy >= (s16)caixa_on && yy + 8 <= (s16)caixa_off) || (caixa2_on && yy >= (s16)caixa2_on && yy + 8 <= (s16)caixa2_off))) continue;
        for (c = 0; c < 2 && n < 76; c++)
        {
            const u16 t = ((attr & TILE_ATTR_HFLIP_MASK ? 1 - c : c) << 1) + (attr & TILE_ATTR_VFLIP_MASK ? 1 - r : r);
            VDP_setSpriteFull(n, x + c * 8, yy, SPRITE_SIZE(1, 1), f ? attr + t : (attr + t) & ~TILE_ATTR_PRIORITY_MASK, n + 1); n++;
        }
    }
    return n;
}

u16 golpe_sombra(u16 n, s16 x, s16 y)
{
    u8 i;
    y -= 4;
    if (na_frente(y, 8)) for (i = 0; i < 2; i++, n++) VDP_setSpriteFull(n, x - 8 + 8 * i, y, SPRITE_SIZE(1, 1), TILE_ATTR_FULL(PAL3, 1, 0, i, T_NUM + 15), n + 1);
    return n;
}

static LUTA u16 sprites_(u16 n)
{
    MEMORIA; u8 i; const u8 a = ATIVO;
    if (fase != B_LUTA) return n;
    if (!(a & 0x80) && !ALVO)
    {
        const s16 x = SX(0x1D0C, a), y = SX(0x1D23, a);     // os cantos somem quando a mao vai para o alvo, como no SNES [CERTO: foto]
        for (i = 0; i < 4; i++, n++)
        {
            const s16 yy = i & 2 ? y - 4 : y - 36;
            VDP_setSpriteFull(n, i & 1 ? x + 4 : x - 12, yy, SPRITE_SIZE(1, 1), TILE_ATTR_FULL(PAL3, na_frente(yy, 8), i >> 1, i & 1, T_NUM + 14), n + 1);
        }
        i = SUB == 1 ? tec_lin[a] : SUB == 2 ? it_lin : SX(0x95DC, a);
        if (na_tela == (SUB == 1 ? V_TEC : SUB == 2 ? V_ITEM : V_MENU)) VDP_setSpriteFull(n, SUB ? 8 : 48 * a, LINHA_TXT - 8 + i * 12 + DY, SPRITE_SIZE(2, 2), TILE_ATTR_FULL(PAL3, 1, 0, 0, TILE_MAO), n + 1), n++;
    }
    else if (!(a & 0x80))
        for (i = 0; i < 11; i++)
        {
            const u8 q = SX(0xA62D, i); s16 x, y;
            if (q > 10) break;
            x = SX(0x1D0C, q) - 16; y = SX(0x1D23, q);
            if (q > 2) { const u8 *d = r_rspr + 10 * quem_luta[q].id; x += (s8)d[5]; y += (s8)d[6]; } else y -= 16;
            VDP_setSpriteFull(n, x, y, SPRITE_SIZE(2, 2), TILE_ATTR_FULL(PAL3, 1, 0, 0, T_NUM + 10), n + 1); n++;
        }
    return n;
}
static LUTA u16 sprites_num(u16 n)
{
    u8 i, k;
    if (num_t) for (i = 0; i < 11; i++) if (nums[i].tipo)   // CF:E7D7: quatro algarismos centrados (CC:F5C4), sem os zeros da frente
    {
        const u8 cura = nums[i].tipo < 3, *dx; u16 v = min(nums[i].v, 9999); s16 y = nums[i].y + (nums[i].tipo == 2 || nums[i].tipo == 4 ? 1 - min(num_t, 34) : num_alto);      // os de MP sobem 1 ponto por quadro (D1:5E49); os de HP pulam
        u8 zeros = v > 999 ? 0 : v > 99 ? 1 : v > 9 ? 2 : 3;
        y = embaixo ? min(y, 150) : max(y, 58);             // fora do quadro
        if (nums[i].tipo == 5) { for (k = 0; k < 2; k++, n++) VDP_setSpriteFull(n, nums[i].x - 8 + 8 * k, y, SPRITE_SIZE(1, 1), TILE_ATTR_FULL(PAL3, 1, 0, 0, T_NUM + 28 + k), n + 1); continue; }
        dx = r_rcf + 0xF5C4 - 0xF500 + 4 * zeros;
        for (k = 4; k-- > zeros; n++, v /= 10) VDP_setSpriteFull(n, nums[i].x + (s8)dx[k], y, SPRITE_SIZE(1, 1), TILE_ATTR_FULL(cura ? verde_pal : PAL3, 1, 0, 0, T_NUM + (cura ? 16 : 0) + v % 10), n + 1);
    }
    return n;
}
u16 batalha_sprites(u16 n)
{
    u8 a;
    if (!em_batalha) return n;
    a = banco5(1); n = sprites_(n); banco5(a);
    if (acao == 1) n = golpe_sprites(n, FALSE);
    a = banco5(1); n = sprites_num(n); banco5(a);
    return n;
}

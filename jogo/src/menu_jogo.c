// Menu do jogo (X no campo, como o X do SNES): barra de icones por cima, status, equipamento, itens, tecnicas, configuracao e troca.
// O desenho sai do SNES por ferramentas/menu_jogo.py (res/menu_jogo.bin, nos bancos da fita): fundo no plano B; letras no plano A,
// com o mapa inteiro da camada 1 (32 x 64) e a rolagem por coluna que o SNES faz trocando o modo 1 pelo 2 no meio da tela (HDMA);
// aqui a rolagem de cada par de colunas muda nas mesmas linhas, na interrupcao de linha.
#pragma GCC optimize("Os")                  // a parte fixa do cartucho esta no limite; o menu nao corre contra o tempo
#include "jogo.h"
#include "cartucho.h"
#include "menu_dados.h"
#include "batalha_dados.h"

extern HINTERRUPT_CALLBACK corte_linha(void);

static const u8 *D;                         // o arquivo do menu nos bancos da fita
#define P16(o) ((const u16 *)(D + (o)))
#define NOMES(n) (D + MJ_O_NOMES + 11 * (n))
#define FICHA(k) (D + MJ_O_FICHAS + 0x50 * (k))
static u16 *pa;                             // plano A montado na memoria (a da caixa de fala, livre com a caixa fechada)
static const u8 *linha_md;                  // [par de colunas][linha do SNES] -> linha do plano A (menu_jogo.py, remapeia); 255 = nao aparece
static const u16 *rol;                      // trocas de rolagem: linha e 16 valores (um por par de colunas)
static u16 rol_n;
static vu16 rol_i, rol_prox;
static u16 n_spr;
static u8 tela, sel[6], heroi_arte;
u32 jogo_inicio;                            // vtimer quando a historia comecou: o relogio do menu (TIME)

static const u16 *rol_novo;
static u16 rol_n_novo;

__attribute__((used, externally_visible)) volatile u16 mj_log[32];
__attribute__((used, externally_visible)) volatile u8 mj_teste;     // DEPURACAO: n = a troca n-1 na tela inteira                             // DEPURACAO: linha em que cada troca entrou
static u8 mj_pula;                          // parte 12: a primeira interrupcao do quadro pulou linhas (mj_quadro)
static HINTERRUPT_CALLBACK mj_linha(void)
{
    const u16 *v;
    u16 p, y = GET_VCOUNTER;
    if (mj_pula) { mj_pula = 0; *(vu16 *)0xC00004 = 0x8A00; }     // a partir da proxima volta: toda linha
    if (y >= 223) return;                   // a da linha 224 vem depois do comeco do apagamento: ja seria a do quadro seguinte
    if (++y < rol_prox) return;
    do                                      // as trocas desta linha (e as que passaram, se a interrupcao ligou atrasada)
    {
        u16 m = rol[rol_i * 18 + 1], n;
        v = rol + rol_i * 18 + 2;
        for (p = 0; !(m & 1); p++, m >>= 1) ;   // do primeiro ao ultimo par que muda, de uma vez (sem mudar o endereco a cada um: sai mais depressa)
        for (n = 0; m; n++, m >>= 1) ;
        *(vu16 *)0xC00004 = 0x8F04;             // de 4 em 4: so as palavras do plano A
        *(vu32 *)0xC00004 = 0x40000010 | (u32)(4 * p) << 16;
        for (v += p; n--; ) *(vu16 *)0xC00000 = *v++;
        *(vu16 *)0xC00004 = 0x8F02;
        rol_i++;
        rol_prox = rol_i < rol_n ? rol[rol_i * 18] : 0xFFFF;
    } while (rol_prox <= y);
    if (rol_prox == 0xFFFF) VDP_setHInterrupt(0);     // parte 12: acabaram as trocas deste quadro
}

static void mj_quadro(void)                 // comeco do apagamento vertical: a rolagem da linha 0
{
    const u16 *v;
    u16 p;
    VDP_setHInterrupt(0);                   // volta depois das copias do apagamento (mostra): a troca de rolagem nao pode cair no meio delas
    rol = rol_novo; rol_n = rol_n_novo;     // a tela nova entra junto com as copias dela
    v = rol + 2;
    *(vu16 *)0xC00004 = rol[0] & 0x8000 ? 0x8B00 : 0x8B04;   // parte 9: tela com a mesma rolagem em todas as colunas = plano inteiro (1 escrita por troca)
    // parte 12: a interrupcao de linha custava ~1/3 do processador em toda linha. Agora a primeira vem em R e a segunda em 2R+1 (o contador so
    // pega o valor novo na volta seguinte), uns 3 linhas antes da primeira troca; dai em diante em toda linha, e depois da ultima troca desliga
    p = rol_n > 1 && rol[18] > 8 ? (rol[18] - 4) >> 1 : 0; mj_pula = p != 0;
    *(vu16 *)0xC00004 = 0x8A00 | p;
    *(vu32 *)0xC00004 = 0x40000010;
    for (p = 0; p < 16; p++) *(vu32 *)0xC00000 = (u32)*v++ << 16;
    rol_i = 1;
    rol_prox = rol_n > 1 ? rol[18] : 0xFFFF;
}

// ------------------------------------------------------------------ letras
static u8 pa_min, pa_max;                   // parte 12: linhas do plano A escritas por este monta (a loja manda so elas)
static void escreve(u16 l, u16 c, const u8 *s, u16 n, u8 estilo)   // codigos do SNES (A0 = 'A'); 0 = celula vazia
{
    const u16 *f = P16(MJ_O_FONTE) + estilo * 112;
    for (; n--; s++, c++)
    {
        const u8 k = *s, r = linha_md[(c >> 1) * 64 + l];
        if (r != 255) { pa[r * 32 + c] = k >= 0xA0 ? f[k - 0x90] : k >= 0x20 && k < 0x30 ? f[k - 0x20] : 0; if (r < pa_min) pa_min = r; if (r > pa_max) pa_max = r; }
    }
}

static u16 div10(u32 *v)                    // parte 12: *v /= 10 com o divu.w do 68000 (a divisao de 32 bits do gcc custava ~1.000 ciclos por digito); devolve o resto
{
    u32 a = *v >> 16, b;
    if (a) { __asm__("divu.w %2,%0" : "=d"(a) : "0"(a), "d"((u16)10)); b = (a & 0xFFFF0000) | (*v & 0xFFFF); a = (a & 0xFFFF) << 16; }   // metade alta: quociente e o resto vai na frente da baixa
    else b = *v;
    __asm__("divu.w %2,%0" : "=d"(b) : "0"(b), "d"((u16)10));
    *v = a | (b & 0xFFFF);
    return b >> 16;
}

static void numero(u16 l, u16 c, u32 v, u16 n, u8 estilo)       // alinhado a direita, terminando na coluna c
{
    u8 s[10];
    s16 i = n;
    memset(s, 0xFF, sizeof(s));
    do { s[--i] = 0xD4 + div10(&v); } while (v && i);
    escreve(l, c + 1 - n, s, n, estilo);
}

static void nome(u16 l, u16 c, u8 h, u8 estilo)
{
    u8 s[5], i;
    for (i = 0; i < 5; i++) s[i] = nome_heroi[h][i] == 0xFF ? 0xFF : nome_heroi[h][i] + 0xA0;
    escreve(l, c, s, 5, estilo);
}

static u8 n_grupo(void) { u8 n = 0; while (n < 3 && grupo[n] != NADA) n++; return n; }

// ------------------------------------------------------------------ parte 8: equipamento, itens e remendos do plano B
static u8 tc_em, tc_sel;                    // parte 9: tecnicas: 0 escolhendo o heroi ("Single Tech"), 1 na lista; a tecnica escolhida
static u8 it_aba, it_tab, it_mover = 255;   // parte 11: abas da tela de itens (B na lista: Use/Move e Organize, como o SNES) e a vaga escolhida para trocar
static u8 eq_slot, eq_lista, eq_em, eq_topo, eq_n, eq_cand[24], it_topo, it_modo, it_alvo, lst_n;
static u8 *lst_ja;                          // letras da lista que ja estao na VRAM (fim da memoria da fala; 1 = nenhuma)
static const u32 zero32[8];
#define LISTA_T(i) ((i) < 6 ? MJ_T_LISTA2 + 10 * (i) : (i) == 6 ? MJ_T_LISTA3 : MJ_T_LISTA)   // 6 linhas em 0xD800, 1 em 0xF700 e 1 embaixo (menu_jogo.py)
#define EQ_CABE 8                           // linhas da lista [SUPOSICAO forte: a caixa grande do SNES vai de y 76 a 172, 8 de 12]
static u8 bon_em[3] = {NADA, NADA, NADA};     // parte 12: o heroi cujo boneco esta na vaga k de 0xD800 (16 tiles cada; a lista do equipamento usa o mesmo lugar)
static void lista_letras(u8 i, const u8 *s) // a linha i da lista do equipamento: 10 letras nos tiles MJ_T_LISTA + 10 i, para 3 objetos (4 + 4 + 2)
{
    bon_em[0] = bon_em[1] = bon_em[2] = NADA;
    const u16 *f = P16(MJ_O_FONTE);
    u8 j;
    for (j = 0; j < 10; j++)
    {
        const u8 k = s ? s[j] : 0, q = 10 * i + j;
        const u16 t = k >= 0xA0 ? f[k - 0x90] & 0x7FF : k >= 0x20 && k < 0x30 ? f[k - 0x20] & 0x7FF : 0;
        if (lst_ja[q] == k) continue;
        lst_ja[q] = k;
        DMA_queueDma(DMA_VRAM, t ? (void *)(D + MJ_O_T_LETRA + (u32)(t - MJ_T_LETRA) * 32) : (void *)zero32, (LISTA_T(i) + j) * 32, 16, 2);
    }
}
static const u8 SLOT_EQ[4] = {2, 0, 1, 3}, CAT_INI[4] = {0x01, 0x7C, 0x5B, 0x95}, CAT_FIM[4] = {0x5B, 0x95, 0x7C, 0xBC};   // Weapon, Helmet, Armor, Accessory
static u16 *rb, rb_n;                       // palavras dos remendos (memoria da fala, depois do plano A)
static u32 rem_pede[3]; static u16 rem_base[3];
static u32 o32(u32 sec, u16 i) { const u16 *v = P16(sec) + 2 * i; return (u32)v[0] << 16 | v[1]; }
static void pede_remendo(u8 k, u32 o, u16 base) { rem_pede[k] = o; rem_base[k] = base; }
static void remenda(u32 o, u16 base)        // um retangulo do plano B (menu_jogo.py, remendo): os tiles vao para base
{
    const u16 *r = P16(o);
    u16 l, c, *w;
    const u16 l0 = r[0], c0 = r[1], h = r[2], wd = r[3], n = r[4];
    r += 5;
    if (n) DMA_queueDma(DMA_VRAM, (void *)(r + h * wd), base * 32, n * 16, 2);
    for (l = 0; l < h; l++)
    {
        w = rb + rb_n; rb_n += wd;
        for (c = 0; c < wd; c++) w[c] = r[l * wd + c] ? r[l * wd + c] + base - 1 : 0;
        DMA_queueDma(DMA_VRAM, w, VDP_getBGBAddress() + ((l0 + l) * 32 + c0) * 2, wd, 2);
    }
}
static u8 cat_de(u8 id) { return id < 0x5B ? 0 : id < 0x7C ? 2 : id < 0x95 ? 1 : id < 0xBC ? 3 : 4; }
static u8 vaga_n(u16 n) { u16 i; for (i = 0; i < 256; i++) if (item_num[i] && item_qtd[i] && !n--) return i; return 255; }
static u8 usa(u8 id, u8 k, u8 faz)          // item de uso no heroi k; faz = 0 so diz se daria (tabela da ROM, 0x0C05D0) [SUPOSICAO: Speed Tab +1 de velocidade, sem dado]
{
    const u8 *u = id >= 0xBD && id < 0xD5 ? D + MJ_O_USO + 4 * (id - 0xBD) : 0;
    Status f;
    if (!u) return 0;
    if (u[0] == 0x80)
    {
        if (faz) return cura_heroi(k, u[1], u[2] * u[3], 0);
        ficha_de(k, &f);
        return f.hp > 0 && (((u[1] & 0x80) && f.hp < f.hpm) || ((u[1] & 0x40) && f.mp < f.mpm));
    }
    if (u[0] == 0x02 || id == 0xCF)
    {
        if (faz) { const u8 a = id == 0xCF ? A_VELOCIDADE : u[1] - 0x0B; if (a < 7) tab_mais[k][a] = min(99, tab_mais[k][a] + (id == 0xCF ? 1 : u[2])); }
        return 1;
    }
    return 0;                               // Heal, Revive, Shelter e os de batalha: nao fora dela [SUPOSICAO para o Revive]
}
static void organiza(void)                  // Organize do SNES: primeiro os itens de uso (0xBD em diante), depois o resto, cada parte pelo numero [CERTO: i_lista, out/sn_org29.py]
{
    u16 i, j, n = 0;
    for (i = 0; i < 256; i++) if (item_num[i] && item_qtd[i]) { item_num[n] = item_num[i]; item_qtd[n] = item_qtd[i]; n++; }
    for (i = n; i < 256; i++) item_num[i] = item_qtd[i] = 0;
    for (i = 1; i < n; i++)                 // insercao: chave (id < 0xBD, id)
    {
        const u8 a = item_num[i], q = item_qtd[i];
        const u16 ka = (a < 0xBD) << 8 | a;
        for (j = i; j && (((item_num[j - 1] < 0xBD) << 8 | item_num[j - 1]) > ka); j--) { item_num[j] = item_num[j - 1]; item_qtd[j] = item_qtd[j - 1]; }
        item_num[j] = a; item_qtd[j] = q;
    }
}
static u8 pode_agora(u8 id) { u8 k; for (k = 0; k < n_grupo(); k++) if (usa(id, grupo[k], 0)) return 1; return 0; }
static void txt(u16 l, u16 c, const char *a, u8 n, u8 estilo)   // ASCII maiusculo -> codigos do SNES
{
    u8 s[12], i;
    u8 fim = 0;
    for (i = 0; i < n; i++) { if (!a[i]) fim = 1; s[i] = !fim && a[i] >= 'A' && a[i] <= 'Z' ? 0xA0 + a[i] - 'A' : 0; }   // parte 9: para no fim do texto (lia o tipo seguinte: "WEAPON HE")
    escreve(l, c, s, n, estilo);
}
static u8 candidatos(u8 h, u8 slot)         // vagas do inventario com o que o heroi h pode por em slot (0x80 >> h na tabela "quem")
{
    u16 i; u8 n = 0;
    for (i = 0; i < 256 && n < sizeof(eq_cand); i++)
        if (item_num[i] && item_qtd[i] && item_num[i] >= CAT_INI[slot] && item_num[i] < CAT_FIM[slot] && (D[MJ_O_QUEM + item_num[i]] & (0x80 >> h))) eq_cand[n++] = i;
    return n;
}

static void atributos(u8 h, const Status *f, u8 *a) { (void)f; atributos_de(h, a); }   // a conta e a mesma da batalha (batalha.c)

static void quadro_em(u16 r, u16 c, u8 passo, u8 h, u8 estilo, u8 linhas)   // nome, nivel, HP, MP (e ataque e defesa): linhas de passo em passo
{
    Status f;
    u8 a[9];
    ficha_de(h, &f); atributos(h, &f, a);
    nome(r, c, h, estilo);
    numero(r, c + 9, f.nv, 2, estilo);
    numero(r + passo, c + 5, max(f.hp, 0), 3, estilo); numero(r + passo, c + 9, f.hpm, 3, estilo);
    numero(r + 2 * passo, c + 5, max(f.mp, 0), 3, estilo); numero(r + 2 * passo, c + 9, f.mpm, 3, estilo);
    if (linhas > 3) { numero(r + 3 * passo, c + 4, a[A_ATAQUE], 2, estilo); numero(r + 3 * passo, c + 9, a[A_DEFESA], 2, estilo); }
}
static void quadro_heroi(u8 slot, u8 h, u8 estilo) { quadro_em(3 + 6 * slot, 3, 1, h, estilo, 4); }   // caixa da esquerda do status

static void painel(u8 h)                    // o lado direito do status e do equipamento
{
    Status f;
    u8 a[9];
    const u8 *b = equipo[h];
    ficha_de(h, &f); atributos(h, &f, a);
    nome(6, 22, h, 0);
    numero(8, 28, f.nv, 2, 0);
    escreve(10, 17, NOMES(b[2]), 11, 0); escreve(12, 17, NOMES(b[0]), 11, 0);
    escreve(14, 17, NOMES(b[1]), 11, 0); escreve(16, 17, NOMES(b[3]), 11, 0);
    numero(18, 20, a[A_FORCA], 2, 0); numero(18, 28, a[A_VELOCIDADE], 2, 0);
    numero(20, 20, a[A_PONTARIA], 2, 0); numero(20, 28, a[A_EVASAO], 2, 0);
    numero(22, 20, a[A_MAGIA], 2, 0); numero(22, 28, a[A_VIGOR], 2, 0);
    numero(24, 28, a[A_DEFESA_MAGICA], 2, 0);
    numero(25, 28, f.xp, 7, 0);
    numero(26, 28, xp_falta(h), 5, 0);
}

static void relogio(void)
{
    const u32 s = (vtimer - jogo_inicio) / 60, m = s / 60;
    numero(22, 9, min(m / 60, 99), 2, 0); numero(22, 12, m % 60, 2, 0);
    if (m / 60 < 10) { u8 z = 0xD4; escreve(22, 8, &z, 1, 0); }
    if (m % 60 < 10) { u8 z = 0xD4; escreve(22, 11, &z, 1, 0); }
    numero(24, 11, ouro, 8, 0);
}

// ------------------------------------------------------------------ telas
enum { I_STATUS, I_ITEM, I_TEC, I_CONF, I_TROCA, I_SAVE };
static const u8 tela_do_icone[6] = {MJ_ST_C, MJ_IT, MJ_TEC_C, MJ_CONF, MJ_TROCA, MJ_ST_C};

static void arte(u8 h)                      // retrato e placa: paleta 3 e os 48 tiles
{
    const u16 *a;
    if (!mj_o_arte[h] || h == heroi_arte) return;
    heroi_arte = h;
    a = P16(mj_o_arte[h]);
    memcpy(&paleta[48], a, 32); aplica_brilho();
    DMA_queueDma(DMA_VRAM, (void *)(a + 16), MJ_T_ARTE * 32, MJ_N_ARTE * 16, 2);
}

// ------------------------------------------------------------------ loja (C8 80+n no roteiro; parte 11, medida no SNES na loja 8C: out/sn_loja29.py)
static u8 lj = 0xFF, lj_n, lj_venda, lj_sel, lj_topo;      // lj: a loja aberta (0xFF = menu); lj_venda: Sell; lj_sel/lj_topo: a lista
#define LJ_CABE 8                           // 8 linhas na lista (5 a 19 da camada 1, de 12 em 12 pontos)
static u16 preco_de(u8 id) { return P16(MJ_O_PRECO)[id]; }
static u8 lj_item(u8 i) { if (lj_venda) { const u8 v = vaga_n(i); return v == 255 ? 0 : item_num[v]; } return i < lj_n ? D[MJ_O_LOJAS + 16 * lj + i] : 0; }
static u8 lj_quantos(void) { u8 n = 0; if (!lj_venda) return lj_n; while (vaga_n(n) != 255) n++; return n; }
static u8 tem_item(u8 id) { u16 i; for (i = 0; i < 256; i++) if (item_num[i] == id) return item_qtd[i]; return 0; }
static u8 cat_de(u8 id);
static u8 usado_por(u8 id)                  // "Equipped": quantos do grupo estao com ele [SUPOSICAO: so o grupo]
{
    u8 k, n = 0;
    static const u8 SLOT[4] = {2, 0, 1, 3};
    if (cat_de(id) > 3) return 0;
    for (k = 0; k < 3 && grupo[k] != NADA; k++) if (equipo[grupo[k]][SLOT[cat_de(id)]] == id) n++;
    return n;
}
static void lj_numeros(u8 id)               // ouro, "Owned" e "Equipped" (linhas 9, 14 e 17 da camada 1)
{
    static const u8 G = 0xA6, vazio[6];
    numero(9, 9, ouro, 5, 0); escreve(9, 10, &G, 1, 0);
    if (id) { numero(14, 10, tem_item(id), 2, 0); numero(17, 10, usado_por(id), 2, 0); }
    else { escreve(14, 5, vazio, 6, 0); escreve(17, 5, vazio, 6, 0); }
}

static u8 lj_cinza(void)                    // parte 12: quais itens da lista estao sem ouro (bit por linha)
{
    u8 l, m = 0;
    if (lj_venda) return 0;
    for (l = 0; l < LJ_CABE && lj_topo + l < lj_n; l++) if (preco_de(lj_item(lj_topo + l)) > ouro) m |= 1 << l;
    return m;
}

static void lj_parcial(void)                // parte 12: a mao andou ou comprou sem mudar a lista: so o ouro, o "Owned" e o "Equipped"
{
    const u8 n = lj_quantos();
    pa_min = 255; pa_max = 0;
    lj_numeros(n ? lj_item(lj_sel) : 0);
    if (pa_min <= pa_max) DMA_queueDma(DMA_VRAM, pa + pa_min * 32, VDP_getBGAAddress() + pa_min * 64, (pa_max - pa_min + 1) * 32, 2);
}

static void monta(u8 t)                     // a tela t com os dados de agora
{
    u8 k, n = n_grupo();
    if (t == MJ_ST_C && n < 3) t = MJ_ST2;
    const u8 loja = (t == MJ_LOJA || t == MJ_LOJA0) && (tela == MJ_LOJA || tela == MJ_LOJA0), mesma = loja && t == tela;
    // parte 12: entre as duas telas da loja so mudam as linhas 5 a 50 do plano A e 6 a 17 do B [CERTO: comparacao de res/menu_jogo.bin]; inteiras, 5,8 KB passavam do intervalo     // parte 12: a loja na mesma tela so troca letras (5,8 KB por tecla atrasavam 1 quadro)
    tela = t;
    if (!mesma) memcpy(pa, P16(mj_o_l[t]), 64 * 32 * 2);     // na mesma tela da loja cada campo se reescreve inteiro (vazio antes): a copia de 4 KB custava ~60 linhas
    pa_min = 255; pa_max = 0;
    memset(rem_pede, 0, sizeof(rem_pede)); rb_n = 0;
    linha_md = D + mj_o_m[t];
    rol_n_novo = P16(mj_o_r[t])[0]; rol_novo = P16(mj_o_r[t]) + 1;
    switch (t)
    {
        case MJ_LOJA0: lj_numeros(0); break;
        case MJ_LOJA:
        {
            static const u8 BUY[4] = {0xA1, 0xCE, 0xD2, 0xFF}, SELL[4] = {0xB2, 0xBE, 0xC5, 0xC5}, vazio[16];     // 0 = celula vazia (0xFF e um desenho na fonte)
            const u8 n = lj_quantos();
            u8 l;
            escreve(6, 5, lj_venda ? SELL : BUY, 4, 0);
            for (l = 0; l < LJ_CABE; l++)
            {
                const u16 r = 5 + 2 * l;
                const u8 id = lj_topo + l < n ? lj_item(lj_topo + l) : 0;
                escreve(r, 14, vazio, 16, 0);
                if (!id) continue;
                escreve(r, 14, NOMES(id), 11, !lj_venda && preco_de(id) > ouro ? 2 : 0);   // sem ouro: em cinza [SUPOSICAO]
                numero(r, 29, lj_venda ? preco_de(id) / 2 : preco_de(id), 5, 0);           // venda pela metade [SUPOSICAO]
            }
            lj_numeros(n ? lj_item(lj_sel) : 0);
            break;
        }
        case MJ_ST_C: case MJ_ST2:
            for (k = 0; k < 3; k++)
                if (k < n) quadro_heroi(k, grupo[k], k == sel[0] ? 0 : 1);
                else { static const u8 nada[10]; u8 l; for (l = 0; l < 4; l++) escreve(3 + 6 * k + l, 3, nada, 10, 0); }   // vaga sem ninguem: so a caixa [SUPOSICAO]
            painel(grupo[sel[0]]); arte(grupo[sel[0]]); relogio();
            break;
        case MJ_EQ_C:
        {
            static const u8 vazio[11];
            const u8 h = grupo[sel[0]], e = SLOT_EQ[eq_slot];   // parte 9: a lista em objetos, de 12 em 12 pontos como a camada 3 do SNES (y 108, ou 76 na caixa grande)
            u8 i;
            quadro_heroi(0, h, 0); painel(h); arte(h);
            eq_n = candidatos(h, eq_slot);
            if (eq_em)                      // a caixa grande da lista; ataque e defesa com o item da mao, em azul se mudam (q_lista2 do SNES)
            {
                u8 a[9], b2[9], velho = equipo[h][e];
                pede_remendo(1, o32(MJ_O_REM_Q, 1), MJ_T_REM_Q);
                atributos_de(h, a); equipo[h][e] = item_num[eq_cand[eq_lista]]; atributos_de(h, b2); equipo[h][e] = velho;
                numero(6, 7, b2[A_ATAQUE], 2, b2[A_ATAQUE] != a[A_ATAQUE] ? 3 : 0); numero(6, 12, b2[A_DEFESA], 2, b2[A_DEFESA] != a[A_DEFESA] ? 3 : 0);
            }
            escreve(10, 3, eq_em ? vazio : D + MJ_O_ROTULOS + 11 * eq_slot, 11, 0);   // parte 9: na caixa grande o rotulo some (q_lista2 do SNES)
            for (i = 0; i < EQ_CABE; i++) lista_letras(i, eq_topo + i < eq_n ? NOMES(item_num[eq_cand[eq_topo + i]]) + 1 : 0);   // sem o icone, como a lista do SNES
            lst_n = min(EQ_CABE, eq_n - eq_topo);
            break;
        }
        case MJ_IT:                         // tipo como o SNES escreve; em amarelo o que da para usar agora (i_d10 do SNES); 10 por vez, rolando
        {
            static const char *const TIPO[5] = {"WEAPON", "HELMET", "ARMOR", "ACCESSORY", "ITEM"};
            static const u8 vazio[25];
            u8 l, v, k;
            for (l = 0; l < 10; l++)
            {
                const u16 r = 5 + 2 * l;
                const u8 corta = it_modo && r > 5 ? 11 : 25;     // com o quadro dos herois aberto, so o nome a esquerda dele
                escreve(r, 5, vazio, corta, 0);
                if ((v = vaga_n(it_topo + l)) == 255) continue;
                {
                    const u8 id = item_num[v], c = cat_de(id), s = 0x2D;
                    escreve(r, 5, NOMES(id), 11, c == 4 && pode_agora(id) ? 4 : 0);
                    if (corta > 11) { escreve(r, 16, &s, 1, 0); numero(r, 18, item_qtd[v], 2, 0); txt(r, 20, TIPO[c], 9, 0); }
                }
            }
            v = vaga_n(it_topo + sel[1]);
            if (v != 255 && item_num[v] >= 0x95 && item_num[v] < 0xD5) pede_remendo(0, o32(MJ_O_REM_I, item_num[v] - 0x95), MJ_T_REM_D);
            if (it_modo)                    // quadro dos herois (i_aa do SNES): nome e nivel, HP e MP; linhas impares, como a lista [SUPOSICAO: sem a 4a linha nem os bonecos]
            {
                pede_remendo(1, o32(MJ_O_REM_Q, 0), MJ_T_REM_Q);
                for (k = 0; k < n_grupo(); k++)
                {
                    for (l = 0; l < 3; l++) escreve(7 + 6 * k + 2 * l, 17, D + MJ_O_QUADRO_TXT + 11 * l, 11, 0);
                    quadro_em(7 + 6 * k, 17, 2, grupo[k], 0, 3);
                }
            }
            break;
        }
        case MJ_TEC_C:                      // parte 9: as aprendidas em branco e a proxima em cinza (tec_c do SNES) [SUPOSICAO: so a proxima aparece]; MP Used da escolhida
        {
            static const u8 vazio[11];
            const u8 h = grupo[sel[2]], sabe = her_tec[h], mostra = min(8, sabe + (sabe < 8 && b_tp_tab[h][sabe] ? 1 : 0));
            u8 t;
            quadro_em(3, 5, 1, h, 0, 3);
            for (t = 0; t < 8; t++) escreve(8 + 2 * t, 18, t < mostra ? NOMES(243 + 8 * h + t) : vazio, 11, t < sabe ? 0 : 2);
            if (tc_em && tc_sel < mostra) { numero(6, 14, b_tec_mp[1 + 8 * h + tc_sel], 2, 0); if (o32(MJ_O_REM_T, 8 * h + tc_sel)) pede_remendo(0, o32(MJ_O_REM_T, 8 * h + tc_sel), MJ_T_REM_D); }
            else { escreve(6, 13, vazio, 2, 0); pede_remendo(0, o32(MJ_O_REM_Q, 2), MJ_T_REM_D); }   // "Single Tech", escolhendo o heroi
            break;
        }
    }
    if (loja)
    {
        if (!mesma) { if (pa_min > 5) pa_min = 5; if (pa_max < 50) pa_max = 50; DMA_queueDma(DMA_VRAM, (void *)(P16(mj_o_f[t]) + 6 * 32), VDP_getBGBAddress() + 6 * 64, 12 * 32, 2); }
        if (pa_min <= pa_max) DMA_queueDma(DMA_VRAM, pa + pa_min * 32, VDP_getBGAAddress() + pa_min * 64, (pa_max - pa_min + 1) * 32, 2);
    }
    else
    {
        DMA_queueDma(DMA_VRAM, pa, VDP_getBGAAddress(), 64 * 32, 2);
        DMA_queueDma(DMA_VRAM, (void *)P16(mj_o_f[t]), VDP_getBGBAddress(), 28 * 32, 2);
    }
    for (k = 0; k < 3; k++) if (rem_pede[k]) remenda(rem_pede[k], rem_base[k]);     // depois do fundo inteiro
}

static u16 sprites(u8 s, s16 dx, s16 dy, u8 pal)
{
    const u16 *v = P16(mj_o_s[s]);
    u16 n = *v++;
    for (; n--; v += 4)
    {
        VDP_setSpriteFull(n_spr, v[0] + dx, v[1] + dy, v[2], TILE_ATTR_FULL(pal, 1, 0, 0, v[3]), n_spr + 1);
        n_spr++;
    }
    return n_spr;
}

static const u32 mj_o_bon[7] = {MJ_O_BON0, MJ_O_BON1, MJ_O_BON2, MJ_O_BON3, MJ_O_BON4, MJ_O_BON5, MJ_O_BON6};
static void boneco(u8 k, u8 h, s16 x0, s16 y0)  // parte 12: o heroi h parado (foto do SNES, tec_m/tec), vaga k, paleta 3; a vaga k = 24 + 48 k no SNES
{
    const u16 *v, base = 0xD800 / 32 + 16 * k;
    u16 n, nt;
    if (h >= 7) return;
    v = P16(mj_o_bon[h]); n = v[0]; nt = v[1];
    if (!n) return;
    if (heroi_arte != 0xFE) { heroi_arte = 0xFE; memcpy(&paleta[48], P16(MJ_O_BON_PAL), 32); aplica_brilho(); }   // a paleta 3 dos bonecos (o retrato volta pelo arte())
    if (bon_em[k] != h) { bon_em[k] = h; DMA_queueDma(DMA_VRAM, (void *)(v + 2 + 4 * n), base * 32, nt * 16, 2); }
    v = P16(mj_o_bon[h]) + 2;
    for (u16 i = 0; i < n; i++, v += 4) { VDP_setSpriteFull(n_spr, x0 + (s16)v[0], y0 + 48 * k + (s16)v[1], v[2], TILE_ATTR_FULL(PAL3, 1, 0, 0, base + v[3]), n_spr + 1); n_spr++; }
}

static void mostra(u8 barra, u8 icone)      // sprites do quadro: mao da tela e, com a barra aberta, a caixa e os icones
{
    n_spr = 0;
    if (barra) { sprites(icone == I_SAVE ? MJS_SAVE : MJS_POP + icone, 0, 0, PAL0); sprites(MJS_CAIXA, 0, 0, PAL1); }
    else switch (tela)
    {
        case MJ_ST_C: case MJ_ST2: sprites(MJS_ST_C, 0, 48 * sel[0], PAL0); break;
        case MJ_IT:
            if (it_aba) sprites(MJS_IT, it_tab ? 112 : 16, -56, PAL0);       // abas: (40,31) e (136,31) no SNES, com a mao da lista em (24,87)
            else if (it_modo) sprites(MJS_IT, 96, 12 * (1 + 3 * it_alvo), PAL0);
            else { if (it_mover != 255 && it_mover >= vaga_n(it_topo) && (quadros_jogo & 8)) sprites(MJS_IT, -8, 12 * (it_mover - vaga_n(it_topo)), PAL0); sprites(MJS_IT, 0, 12 * sel[1], PAL0); }   // [SUPOSICAO: a escolhida pisca]
            break;
        case MJ_TEC_C: if (tc_em) sprites(MJS_TEC_C, 0, 16 * tc_sel, PAL0); else sprites(MJS_ST_C, 0, 0, PAL0); boneco(0, grupo[sel[2]], 12, 24); break;   // parte 12: o boneco do escolhido (tec_c do SNES)
        case MJ_EQ_C:
        {
            const s16 y0 = eq_em ? 76 : 108;    // medido nas fotos q_eq e q_lista2 do SNES (topo das letras)
            u8 i;
            if (eq_em) sprites(MJS_EQ_C, -14 * 8, y0 - 80 + 12 * (eq_lista - eq_topo), PAL0); else sprites(MJS_EQ_C, 0, 16 * eq_slot, PAL0);
            for (i = 0; i < lst_n; i++)
            {
                const u16 t = LISTA_T(i);
                VDP_setSpriteFull(n_spr, 24, y0 + 12 * i, SPRITE_SIZE(4, 1), TILE_ATTR_FULL(PAL0, 1, 0, 0, t), n_spr + 1); n_spr++;
                VDP_setSpriteFull(n_spr, 56, y0 + 12 * i, SPRITE_SIZE(4, 1), TILE_ATTR_FULL(PAL0, 1, 0, 0, t + 4), n_spr + 1); n_spr++;
                VDP_setSpriteFull(n_spr, 88, y0 + 12 * i, SPRITE_SIZE(2, 1), TILE_ATTR_FULL(PAL0, 1, 0, 0, t + 8), n_spr + 1); n_spr++;
            }
            break;
        }
        case MJ_CONF: sprites(MJS_CONF, 0, 0, PAL0); break;
        case MJ_LOJA0: sprites(MJS_LOJA0, lj_venda ? 36 : 0, 0, PAL0); break;    // mao no Buy ou no Sell [SUPOSICAO: 36 pontos, da foto 8c_a]
        case MJ_LOJA: sprites(MJS_LOJA, 0, 12 * (lj_sel - lj_topo), PAL0); break;
        case MJ_TROCA: { u8 k; sprites(MJS_TROCA, 0, 0, PAL0); for (k = 0; k < n_grupo(); k++) boneco(k, grupo[k], 152, 24); break; }   // parte 12: os bonecos (troca do SNES)
    }
    fecha_sprites(n_spr);
    VDP_setHInterrupt(rol_n > 1);          // parte 12: tela sem troca de rolagem nao precisa da interrupcao
}

static void passa(void) { som_quadro(); }

static u8 quantos_itens(void) { u16 i; u8 n = 0; for (i = 0; i < 256; i++) if (item_num[i] && item_qtd[i]) n++; return n; }

static void passo_campo(void) { som_quadro(); quadro(); }
void menu_jogo(void) { menu_jogo_com(NULL, NULL); }
void loja_jogo(u8 n) { lj = n < 24 ? n : 0; menu_jogo_com(NULL, NULL); lj = 0xFF; }     // C8 80+n
void menu_jogo_com(void (*passo)(void), void (*volta)(void))   // tempos medidos no SNES: o campo some em 15 quadros, 3 no preto, o menu aparece em 6
{                                           // parte 9: passo e volta = o quadro e a volta de quem chamou (o mapa do mundo); NULL = o campo
    u16 i;
    u8 icone = I_STATUS, barra = 1;
    if (!passo) passo = passo_campo;
    clareia(0, 1);
    while (clareando()) passo();
    for (i = 0; i < 3; i++) passo();
    liga_cortes(FALSE);
    D = abre_bloco(ROM_MENU_JOGO);
    pa = (u16 *)fala_memoria();
    memset(sel, 0, sizeof(sel)); heroi_arte = NADA; bon_em[0] = bon_em[1] = bon_em[2] = NADA; eq_slot = eq_em = it_topo = it_modo = tc_em = 0;
    rb = pa + 64 * 32;
    lst_ja = (u8 *)pa + 8192; memset(lst_ja, 1, 80); lst_n = 0;   // depois dos remendos (a memoria da fala tem 8.320 bytes)
    VDP_setEnable(FALSE);
    VDP_setPlaneSize(32, 64, FALSE);        // os mesmos 4 KB por plano; so muda o desenho (32 x 64, como a camada 1 do SNES)
    VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_COLUMN);
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0);
    if (lj != 0xFF) { VDP_loadTileData((const u32 *)(D + MJ_O_T_FUNDO_LOJA), MJ_T_FUNDO, MJ_N_FUNDO_LOJA, DMA); barra = 0; lj_venda = lj_sel = lj_topo = 0; lj_n = 0; while (lj_n < 16 && D[MJ_O_LOJAS + 16 * lj + lj_n]) lj_n++; }
    else VDP_loadTileData((const u32 *)(D + MJ_O_T_FUNDO), MJ_T_FUNDO, MJ_N_FUNDO, DMA);
    VDP_loadTileData((const u32 *)(D + MJ_O_T_LETRA), MJ_T_LETRA, MJ_N_LETRA, DMA);
    VDP_loadTileData((const u32 *)(D + MJ_O_T_SPR), MJ_T_SPR, MJ_N_SPR, DMA);
    memcpy(paleta, P16(MJ_O_PAL), 96);
    tela = 0xFF;                            // parte 12: a primeira tela vai inteira
    monta(lj != 0xFF ? MJ_LOJA0 : tela_do_icone[icone]);
    rol_n = rol_n_novo; rol = rol_novo;
    SYS_setHIntCallback(mj_linha);
    SYS_setVIntCallback(mj_quadro);
    VDP_setHIntCounter(0);
    VDP_setEnable(TRUE);
    for (i = 1; i <= 6; i++) { clareia(barra ? (i == 6 ? 10 : i * 10 / 6) : i * 15 / 6, 0); passa(); mostra(barra, icone); }   // com a barra aberta o SNES poe o brilho em 10
    while (TRUE)
    {
        const u16 b = botoes_novos;
        u8 muda = 0;
        if (lj != 0xFF)                     // loja: Buy/Sell e a lista; B volta e sai [SUPOSICAO: A compra ou vende 1 por vez; o SNES nao mostrou a quantidade]
        {
            const u8 n = lj_quantos();
            if (tela == MJ_LOJA0)
            {
                if (b & (BUTTON_LEFT | BUTTON_RIGHT)) { lj_venda ^= 1; efeito(0); muda = MJ_LOJA0 + 1; }
                else if (b & BUTTON_A) { lj_sel = lj_topo = 0; efeito(0); muda = MJ_LOJA + 1; }
                else if (b & BUTTON_B) break;
            }
            else if (b & BUTTON_B) { efeito(0); muda = MJ_LOJA0 + 1; }
            else if (n && (b & (BUTTON_UP | BUTTON_DOWN)))
            {
                const u8 topo = lj_topo;
                lj_sel = (lj_sel + (b & BUTTON_UP ? n - 1 : 1)) % n;
                if (lj_sel < lj_topo) lj_topo = lj_sel; else if (lj_sel >= lj_topo + LJ_CABE) lj_topo = lj_sel - (LJ_CABE - 1);
                efeito(0); if (topo == lj_topo) lj_parcial(); else muda = MJ_LOJA + 1;
            }
            else if (n && (b & BUTTON_A))
            {
                const u8 id = lj_item(lj_sel);
                const u16 p = preco_de(id);
                if (!lj_venda && p && ouro >= p && tem_item(id) < 99) { const u8 c = lj_cinza(); ouro -= p; ganha_item(id); efeito(0); if (c == lj_cinza()) { lj_parcial(); muda = 255; } }
                else if (lj_venda) { perde_item(id); ouro += p / 2; if (ouro > 9999999UL) ouro = 9999999; efeito(0); if (lj_sel && lj_sel >= lj_quantos()) lj_sel--; if (lj_topo && lj_topo + LJ_CABE > lj_quantos()) lj_topo--; }
                if (!muda) muda = MJ_LOJA + 1; else muda = 0;     // 255: ja foi so a parte que muda
            }
            if (muda) monta(muda - 1);
        }
        else if (barra)
        {
            if (b & (BUTTON_LEFT | BUTTON_RIGHT))
            {
                icone = (icone + (b & BUTTON_LEFT ? 5 : 1)) % 6; efeito(0);
                monta(tela_do_icone[icone]);
            }
            else if (b & BUTTON_A)
            {
                efeito(0);
                if (icone != I_SAVE) { barra = 0; clareia(15, 0); }
            }
            else if (b & (BUTTON_B | BUTTON_X)) break;
        }
        else
        {
            if (b & BUTTON_B)
            {
                efeito(0);
                if (tela == MJ_EQ_C && eq_em) { eq_em = 0; muda = tela + 1; }
                else if (tela == MJ_IT && it_modo) { it_modo = 0; muda = tela + 1; }
                else if (tela == MJ_IT && !it_aba) { it_aba = 1; it_tab = 0; it_mover = 255; }   // parte 11: B na lista vai para as abas (SNES: mao em 40,31)
                else if (tela == MJ_TEC_C && tc_em) { tc_em = 0; muda = tela + 1; }
                else if (tela == MJ_EQ_C) muda = MJ_ST_C + 1;
                else { barra = 1; it_aba = 0; clareia(10, 0); }
            }
            else if (b & BUTTON_X) break;
            else switch (tela)
            {
                case MJ_ST_C: case MJ_ST2:
                    if (b & (BUTTON_UP | BUTTON_DOWN)) { const u8 n = n_grupo(); sel[0] = (sel[0] + (b & BUTTON_UP ? n - 1 : 1)) % n; efeito(0); muda = tela + 1; }
                    else if (b & BUTTON_A) { efeito(0); eq_slot = eq_em = eq_topo = 0; muda = MJ_EQ_C + 1; }
                    break;
                case MJ_EQ_C:
                    if (!eq_em && (b & (BUTTON_UP | BUTTON_DOWN))) { eq_slot = (eq_slot + (b & BUTTON_UP ? 3 : 1)) & 3; eq_topo = 0; efeito(0); muda = tela + 1; }
                    else if (!eq_em && (b & BUTTON_A) && eq_n) { eq_em = 1; eq_lista = eq_topo = 0; efeito(0); muda = tela + 1; }
                    else if (eq_em && (b & (BUTTON_UP | BUTTON_DOWN)))
                    {
                        eq_lista = (eq_lista + (b & BUTTON_UP ? eq_n - 1 : 1)) % eq_n;
                        if (eq_lista < eq_topo) eq_topo = eq_lista; else if (eq_lista >= eq_topo + EQ_CABE) eq_topo = eq_lista - (EQ_CABE - 1);
                        efeito(0); muda = tela + 1;
                    }
                    else if (eq_em && (b & BUTTON_A))     // o velho vai para a primeira vaga livre antes de o novo sair dela (como o SNES: q_pos e q_elmo_pos)
                    {
                        const u8 h = grupo[sel[0]], e = SLOT_EQ[eq_slot], novo = item_num[eq_cand[eq_lista]];
                        ganha_item(equipo[h][e]); perde_item(novo); equipo[h][e] = novo;
                        eq_em = 0; efeito(0); muda = tela + 1;
                    }
                    break;
                case MJ_IT:
                {
                    const u8 n = quantos_itens(), v = vaga_n(it_topo + sel[1]);
                    if (it_aba)                     // Use/Move | Organize
                    {
                        if (b & (BUTTON_LEFT | BUTTON_RIGHT)) { it_tab ^= 1; efeito(0); }
                        else if (b & BUTTON_A) { efeito(0); if (it_tab) { organiza(); it_topo = sel[1] = 0; } it_aba = 0; muda = tela + 1; }   // [SUPOSICAO: depois do Organize a mao volta a lista]
                    }
                    else if (it_modo)
                    {
                        if (b & (BUTTON_UP | BUTTON_DOWN)) { const u8 g = n_grupo(); it_alvo = (it_alvo + (b & BUTTON_UP ? g - 1 : 1)) % g; efeito(0); muda = tela + 1; }
                        else if ((b & BUTTON_A) && v != 255)
                        {
                            const u8 id = item_num[v];
                            if (usa(id, grupo[it_alvo], 1)) { perde_item(id); efeito(0); if (!item_num[v]) { it_modo = 0; if (it_topo + sel[1] >= quantos_itens() && sel[1]) sel[1]--; } muda = tela + 1; }
                        }
                    }
                    else if (n && (b & (BUTTON_UP | BUTTON_DOWN)))
                    {
                        u16 p = it_topo + sel[1];
                        p = (p + (b & BUTTON_UP ? n - 1 : 1)) % n;
                        if (p < it_topo) it_topo = p; else if (p >= it_topo + 10) it_topo = p - 9;
                        sel[1] = p - it_topo; efeito(0); muda = tela + 1;
                    }
                    else if ((b & BUTTON_A) && v != 255 && cat_de(item_num[v]) == 4 && pode_agora(item_num[v])) { it_modo = 1; it_alvo = 0; efeito(0); muda = tela + 1; }
                    else if ((b & BUTTON_A) && v != 255)     // Move: A num item e A em outro troca os dois de lugar [CERTO: d6 c6 -> c6 d6 no SNES]
                    {
                        efeito(0);
                        if (it_mover == 255) it_mover = v;
                        else { const u8 a = item_num[v], q = item_qtd[v]; item_num[v] = item_num[it_mover]; item_qtd[v] = item_qtd[it_mover]; item_num[it_mover] = a; item_qtd[it_mover] = q; it_mover = 255; muda = tela + 1; }
                    }
                    break;
                }
                case MJ_TEC_C:
                {
                    const u8 h = grupo[sel[2]];
                    if (!tc_em && (b & (BUTTON_UP | BUTTON_DOWN))) { const u8 n = n_grupo(); sel[2] = (sel[2] + (b & BUTTON_UP ? n - 1 : 1)) % n; efeito(0); muda = tela + 1; }
                    else if (!tc_em && (b & BUTTON_A) && her_tec[h]) { tc_em = 1; tc_sel = 0; efeito(0); muda = tela + 1; }
                    else if (tc_em && (b & (BUTTON_UP | BUTTON_DOWN))) { tc_sel = (tc_sel + (b & BUTTON_UP ? her_tec[h] - 1 : 1)) % her_tec[h]; efeito(0); muda = tela + 1; }
                    break;
                }
            }
            if (muda) monta(muda - 1);
        }
        passa(); mostra(barra, icone);
    }
    efeito(0);
    for (i = 5; i < 6; i--) { clareia(i * (barra ? 10 : 15) / 6, 0); passa(); mostra(barra, icone); }   // [SUPOSICAO: a saida como a entrada, ao contrario]
    VDP_setHInterrupt(0);
    VDP_setEnable(FALSE);
    cortes_volta();
    VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_PLANE);
    VDP_setPlaneSize(64, 32, FALSE);
    if (volta)                              // o mapa do mundo poe o dele de volta (os cortes ficam desligados, como estavam)
    {
        volta(); clareia(0, 0);
        VDP_setEnable(TRUE);
        for (i = 0; i < 3; i++) passo();
        clareia(15, 1);
        while (clareando()) passo();
        quadros_jogo = 0;
        return;
    }
    quadros_jogo = 0;                       // parte 11: o tempo do menu (e da loja, aberta de dentro do roteiro) nao conta como quadro atrasado
    abre_cena(cena->bancos);
    carrega_cenario(); clareia(0, 0);
    VDP_setEnable(TRUE);
    liga_cortes(TRUE);
    for (i = 0; i < n_obj; i++) obj[i].carregado = 0xFFFF;
    for (i = 0; i < 3; i++) { som_quadro(); quadro(); }
    clareia(15, 1);
    while (clareando()) { som_quadro(); quadro(); }
    quadros_jogo = 0;
}

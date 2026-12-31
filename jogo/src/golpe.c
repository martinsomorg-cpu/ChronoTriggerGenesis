// Os golpes do jogo. O motor (trilhas, contas, caminhos, movimentos, quadros dos sprites do efeito) e o do original, traduzido da ROM junto com as regras
// (ferramentas/golpe_motor.py); ele escreve na memoria do SNES, e daqui sai so o que o Mega Drive mostra: pecas, cores, lutadores, tremor e efeito de tela.
#pragma GCC optimize("Os")
#include "golpe.h"
#include "efeito_tela.h"
#include "regras.h"
#ifdef MEDE
void marca(u8 k);
#else
#define marca(k)
#endif
#include "golpe_dados.h"

#define PECAS 32                            // vagas de 16x16 na memoria de video (4 tiles cada)
#define V(k) SX(0x5D80, k)                  // as variaveis do golpe
static u8 obj_[G_LUT], corpo_id[G_LUT], num_ligado, acabando, tem_80, brilha_q;
static bool golpe_um; static u8 n_gente, ve_a, ve_f;                // quem participa (G->gente) e que sprites aparecem atras e na frente, um bit por objeto
static u8 pac[2]; static u16 montagem, aceso, rastro_q; static const u8 *pals;
static u8 n_tiles0; bool golpe_efeito;       // o golpe tem efeito de tela: no SNES demora mais para carregar
static u16 no_golpe;                        // quem participa do golpe, um bit por lutador
static u8 velhas;                           // ha peca com as cores antigas
u8 pal_min; static u8 pal_em_uso, fase_cor, vaga_vez; static u32 cor_nova, cor_deve; static u16 tile0; static u8 n_vagas, fila_i, fila_n; static const u8 *fila_p;
// O grosso da memoria do golpe mora no lugar do recorte do circulo (objetos.c), que nenhuma luta usa: a memoria do console esta no limite.
// No fim dele e nas duas ultimas vagas dos desenhos pintados antes fica a memoria do SNES que so os golpes usam (G1 e G2, ferramentas/golpe_motor.py)
typedef struct {
    u32 tiles[4][4 * 8]; u16 cor[32];
    u8 vaga_de[2][192], vaga_dono[PECAS][2], vaga_uso[PECAS], vaga_pal[PECAS], lut[4][32], arg80[3][5], gente[16], na_sobra; u16 erro_cor[4][8]; FxTela tela; u32 lugar[G_LUT]; u8 sobra_v[4], agora, gira;
} Memoria;
_Static_assert(sizeof(Memoria) + GOLPE_G2_TAM <= GOLPE_MEM, "a memoria do golpe nao cabe no lugar do recorte");
static Memoria *G;
#define tiles (G->tiles)
#define cor (G->cor)
#define vaga_de (G->vaga_de)
#define vaga_dono (G->vaga_dono)
#define VELHA 0x80                                       // na paleta da peca: as cores dela mudaram
#define lut (G->lut)
#define vaga_pal (G->vaga_pal)
#define erro_cor (G->erro_cor)
u16 golpe_falta[8];
void golpe_som(u8 n) { efeito(n | 256); }

#define W(p) ((p)[0] | (p)[1] << 8)
static const u8 *cd(u16 a) { return gd_cd + (a - GD_CD0); }

// ------------------------------------------------------------------ cores e pecas
static void muda_cor(u8 n)                               // uma linha da lista de paletas do golpe (comando 60), antes de o golpe comecar
{
    const u8 *p = pals + 2 * n; const u8 de = ((p[1] & 7) << 2) + 1, q = p[1] & 0x80 ? 7 : 3;
    const u16 *c = q == 7 ? gd_cor7 + 7 * p[0] : gd_cor3 + 3 * p[0];
    u8 k;
    for (k = 0; k < q && de + k < 32; k++) if (cor[de + k] != (c[k] | 1)) { cor[de + k] = c[k] | 1; cor_nova |= 1UL << (de + k); }        // bit 0: cor em uso
}
static u8 cor_perto(u8 p, u16 v, u16 *erro)              // a cor mais parecida com v na paleta p da cena
{
    static const u8 q[15] = {49, 36, 25, 16, 9, 4, 1, 0, 1, 4, 9, 16, 25, 36, 49};
    const u16 *w = &paleta[(p << 4) + 1]; const u8 r_ = 7 - (v >> 1 & 7), g_ = 7 - (v >> 5 & 7), b_ = 7 - (v >> 9 & 7); u16 m = 0xFFFF; u8 k, z = 1;
    for (k = 1; k < (p == 3 ? 14 : 16); k++)
    {
        const u16 x = *w++, d = q[r_ + (x >> 1 & 7)] + q[g_ + (x >> 5 & 7)] + q[b_ + (x >> 9 & 7)];
        if (d < m) { m = d; z = k; if (!d) break; }
    }
    if (erro) *erro += m;
    return z;
}
static void acerta_grupo(u8 p, u8 g)                     // as 4 cores do grupo g (0 a 7) na paleta p da cena, com o erro delas
{
    u16 e = 0; u8 c; const u8 fim = g * 4 + 4;
    for (c = g * 4; c < fim; c++) lut[p][c] = cor[c] & 1 ? cor_perto(p, cor[c], &e) : 0;
    erro_cor[p][g] = e; cor_deve &= ~(1UL << (p * 8 + g));
}
static void acerta_cores(void)                           // cada cor do golpe em cada paleta da cena, com o erro por grupo de 4: 16 cores numa paleta por chamada (0 a 7), enquanto o golpe carrega
{
    const u8 p = fase_cor & 3, g = fase_cor & 4; u8 c;
    for (c = 0; c < 4; c++) acerta_grupo(p, g + c);
    if (++fase_cor == 8) { cor_nova = 0; velhas = TRUE; for (c = 0; c < n_vagas; c++) if (vaga_dono[c][0] != NADA) vaga_pal[c] |= VELHA; }
}
// Que grupos de 4 cores o bloco i do pacote pk usa (um bit por grupo). Sem o terceiro plano, o grupo da ROM; com ele, 0 usa 0 e 1; 1 usa 2 e 3; 2 usa so 1; 3 usa so 3 (CD:1525)
static u8 grupos_de(u8 pk, u8 i)
{
    static const u8 tres[4] = {3, 12, 2, 8};
    const u8 q = gd_grupos[2 * pk + (i >> 3 & 1)] >> (i & 6) & 3;
    return gd_arruma[(gd_pacote[pk] << 5) + i] & 0x2000 ? tres[q] : 1 << q;
}
static void troca_cores(void)                            // no meio do golpe: so as cores que mudaram, nas paletas que as pecas usam
{
    u8 k, p, g;
    for (g = 0; g < 8; g++) if (cor_nova >> (4 * g) & 15)
    {
        u8 mudou = 0;
        for (p = 0; p < 4; p++)
        {
            cor_deve |= 1UL << (p * 8 + g);                 // a paleta que nenhuma peca usa fica para quando uma peca for escolher (faz_peca)
            if (pal_em_uso & (1 << p)) { const u32 a = *(u32 *)(lut[p] + 4 * g); acerta_grupo(p, g); if (a != *(u32 *)(lut[p] + 4 * g)) mudou = 1; }
        }
        if (!mudou) cor_nova &= ~(15UL << (4 * g));
    }
    if (!cor_nova) return;
    for (k = 0; k < n_vagas; k++) if (vaga_dono[k][0] != NADA)      // refaz so as pecas que usam um grupo que mudou
    {
        const u8 b = vaga_dono[k][0], pk = b < 128 ? pac[0] + (b >> 5) : pac[1] + ((b - 128) >> 5), i = b & 31;
        g = vaga_dono[k][1] << 2;
        { const u8 gs = grupos_de(pk, i); for (p = 0; p < 4; p++) if (gs >> p & 1 && cor_nova >> (4 * (g + p)) & 0xF) vaga_pal[k] |= VELHA; }
    }
    cor_nova = 0; velhas = TRUE;
}
static void faz_peca(u8 v, u8 onde)                      // os 4 tiles da peca, de 2 bits para 4, nas cores da cena
{
    static const u8 canto[4] = {0, 16, 1, 17};
    const u8 b0 = vaga_dono[v][0], g = vaga_dono[v][1] << 4;
    u32 *d = tiles[onde];
    u8 k, y, p, usa = 0; u16 menor = 0xFFFF; const u8 *l_;
    // cada peca fica na paleta que menos erra nas cores que ela usa
    for (k = 0; k < 4; k++) { const u8 b = b0 + canto[k], i = b & 31, pk = b < 128 ? pac[0] + (b >> 5) : pac[1] + ((b - 128) >> 5); usa |= grupos_de(pk, i); }
    for (p = pal_min; p < 4; p++) { const u16 *e = erro_cor[p] + (g >> 2); u16 m = 0; for (k = 0; k < 4; k++) if (usa & (1 << k)) { const u8 q = (g >> 2) + k; if (cor_deve >> (p * 8 + q) & 1) acerta_grupo(p, q); m += e[k]; } if (m < menor) { menor = m; vaga_pal[v] = p; } }
    pal_em_uso |= 1 << vaga_pal[v]; l_ = lut[vaga_pal[v]] + g;
    for (k = 0; k < 4; k++)
    {
        const u8 b = b0 + canto[k], i = b & 31, pk = b < 128 ? pac[0] + (b >> 5) : pac[1] + ((b - 128) >> 5);
        const u16 a = gd_arruma[(gd_pacote[pk] << 5) + i];
        const u8 *s = gd_blocos + ((a & 0x1FFF) << 3); const u8 gs = grupos_de(pk, i), *c = l_ + (gs & 1 ? 0 : gs & 2 ? 4 : gs & 4 ? 8 : 12);
        const u32 c1 = c[1] * 0x11111111UL, c2 = c[2] * 0x11111111UL, c3 = c[3] * 0x11111111UL;
        const u32 *const esp = a & 0x4000 ? gd_espalha_v : gd_espalha;        // um byte de 1 bit por ponto -> 0xF em cada ponto (e espelhado)
        if (a & 0x2000)                                     // tres planos
        {
            const bool dois = gs & 5; const u32 c4 = c[4] * 0x11111111UL, c5 = c[5] * 0x11111111UL, c6 = c[6] * 0x11111111UL, c7 = c[7] * 0x11111111UL, c0 = c[0] * 0x11111111UL;
            for (y = 0; y < 8; y++)
            {
                const u8 l = a & 0x8000 ? 7 - y : y; const u32 m = esp[s[2 * l]], n = esp[s[2 * l + 1]], q = esp[s[16 + l]];
                *d++ = dois ? (((m & ~n & c1) | (n & ~m & c2) | (m & n & c3)) & ~q) | (((m & ~n & c5) | (n & ~m & c6) | (m & n & c7) | (~(m | n) & c4)) & q) : (m & ~n & c1) | (n & ~m & c2) | (m & n & c3) | (~(m | n) & q & c0);
            }
            continue;
        }
        for (y = 0; y < 8; y++)
        {
            const u8 l = a & 0x8000 ? 14 - 2 * y : 2 * y; const u32 m = esp[s[l]], n = esp[s[l + 1]];
            *d++ = (m & ~n & c1) | (n & ~m & c2) | (m & n & c3);
        }
    }
    if (G->na_sobra) G->sobra_v[onde] = v + 1; else DMA_queueDma(DMA_VRAM, tiles[onde], (tile0 + v * 4) * 32, 4 * 16, 2);
}
void herois_saem(bool sai);
void golpe_cenario_muda(void)                             // o golpe vai clarear ou escurecer o cenario: as pecas saem das duas paletas dele, para nao mudar junto
{
    u8 k;
    herois_saem(TRUE); if (pal_min) return;
    pal_min = 2;
    for (k = 0; k < n_vagas; k++) if (vaga_dono[k][0] != NADA && (vaga_pal[k] & 127) < 2) { vaga_pal[k] |= VELHA; velhas = TRUE; }
}
static u8 feitas;                                        // pecas feitas neste quadro
static u8 vaga(u8 b, u8 g)                               // onde esta a peca na memoria de video; NADA = ainda nao deu
{
    u8 v = b < 192 ? vaga_de[g][b] : 0;
    if (v) { if (!G->na_sobra) G->vaga_uso[v - 1] = G->agora; return v - 1; }
    if (b >= 192 || feitas >= 4 || !n_vagas || fase_cor < 8) return NADA;
    if (vaga_vez < n_vagas) v = vaga_vez++;
    else
    {
        u8 k, m = 0; v = NADA;
        for (k = 0; k < n_vagas; k++) { const u8 i = !G->vaga_uso[k] ? 8 : (u8)(G->agora - G->vaga_uso[k]); if (i > 1 && i >= m) { m = i; v = k; } }      // nunca usada vale 8 quadros: a ultima da lista e a que mais demora a ser pedida
        if (v == NADA) return NADA;                         // todas na tela agora
    }
    G->vaga_uso[v] = golpe_um || G->na_sobra ? 0 : G->agora;
    if (vaga_dono[v][0] != NADA) vaga_de[vaga_dono[v][1]][vaga_dono[v][0]] = 0;
    vaga_dono[v][0] = b; vaga_dono[v][1] = g; vaga_de[g][b] = v + 1;
    faz_peca(v, feitas++);
    return v;
}
void fx_livre(void) { feitas = 0; }                     // quadro novo sem golpe nenhum
u8 *fx_bloco(void) { if (feitas) return NULL; feitas = 4; return (u8 *)tiles; }        // a memoria das pecas, quando este quadro nao fez nenhuma
void golpe_cor(u16 c, u8 *pal, u8 *k)                    // a cor da cena mais parecida, em qualquer paleta
{
    u16 m = 0xFFFF; u8 p;
    for (p = pal_min; p < 4; p++) { u16 e = 0; const u8 z = cor_perto(p, c, &e); if (e < m) { m = e; *pal = p; *k = z; } }
}
u8 golpe_cor_em(u8 p, u16 c) { return cor_perto(p, c, NULL); }
static u8 velha_que(void)                                // a proxima peca a refazer: as da tela primeiro, em rodizio
{
    u8 n, k = G->gira, s = NADA;
    for (n = n_vagas; n; n--)
    {
        if (++k >= n_vagas) k = 0;
        if (!(vaga_pal[k] & VELHA)) continue;
        if (G->vaga_uso[k] && (u8)(G->agora - G->vaga_uso[k]) < 2) { s = k; break; }
        if (s == NADA) s = k;
    }
    if (s == NADA) velhas = FALSE; else G->gira = s;
    return s;
}
static void adianta(void)                                // antes de aparecer: as pecas da lista do golpe; depois, as que trocaram de cor
{
    u8 k;
    while (feitas < 4 && fila_i < fila_n && !TARDE(55)) { vaga(fila_p[2 * fila_i], fila_p[2 * fila_i + 1]); fila_i++; }
    if (!velhas) return;
    while (feitas < 4 && (!TARDE(70) || (!feitas && vtimer & 1)) && (k = velha_que()) != NADA) faz_peca(k, feitas++);      // quadro cheio: ainda assim uma peca a cada dois quadros
}

void golpe_sobra(void)                                  // no tempo que sobra do quadro (regras_corre), antes da copia: as mesmas 4 pecas por quadro no maximo
{
    u8 k; u16 v;
    if (!num_ligado || !G || fase_cor < 8) return;
    G->na_sobra = 1;
    while (feitas < 4 && fila_i < fila_n) { v = GET_VCOUNTER; if (v >= 195 && v < 226) break; vaga(fila_p[2 * fila_i], fila_p[2 * fila_i + 1]); fila_i++; }
    if (velhas)
    {
        while (feitas < 4) { v = GET_VCOUNTER; if ((v >= 195 && v < 226) || (k = velha_que()) == NADA) break; faz_peca(k, feitas++); }
    }
    G->na_sobra = 0;
}
u16 golpe_sobra_manda(DMAOpInfo *q)                      // a fila de copias do quadro ja estava contada: estas entram depois dela (tela.c)
{
    u16 n = 0; u8 k;
    if (!num_ligado || !G) return 0;
    for (k = 0; k < 4; k++) if (G->sobra_v[k])
    {
        const u32 de = (u32)tiles[k]; const u16 para = (tile0 + (G->sobra_v[k] - 1) * 4) * 32;
        q->regLenL = 0x9340; q->regLenH = 0x9400; q->regAddrMStep = 0x96008F02 | ((de << 7) & 0xFF0000); q->regAddrHAddrL = 0x97009500 | ((de >> 1) & 0x7F00FF); q->regCtrlWrite = VDP_DMA_VRAM_ADDR((u32)para);
        q++; n++; G->sobra_v[k] = 0;
    }
    return n;
}
void golpe_adianta(void) { feitas = 0; golpe_um = TRUE; if (fase_cor < 8) acerta_cores(); else adianta(); }

// Os sprites do efeito, da memoria do SNES (CF:EEEB): A3DF diz a frente (bit 7) ou atras (bit 6) de que lutador, 11 bytes por objeto
u16 golpe_sprites(u16 n, bool atras)
{
    MEMORIA; u8 i, k; u8 ve = atras ? ve_a : ve_f;
    if (!num_ligado) return n;
    if (atras) for (k = 0; k < n_gente; k++) if (i = G->gente[k], SX(0xA5D8, i) && !SX(0x9FF7, i)) n = golpe_sombra(n, SX(0x1D0C, i), SX(0x1D23, i));
    for (i = 0; ve; i++, ve >>= 1) if (ve & 1)
    {
        u16 a, z; s16 x, y; const GPeca *p; u8 q;
        x = S16X(0xA240, 2 * i) + S16X(0xA260, 2 * i); y = S16X(0xA250, 2 * i) + S16X(0xA270, 2 * i); q = SX(0xA2C0, i) & 63;
        if (q & 32) { a = 0; z = 1; p = gd_solto + (q & 15); }
        else { const u16 m = (montagem << 5) + q; a = gd_quadros[m]; z = gd_quadros[m + 1]; p = gd_pecas + a; }
        for (; a < z && n < 76; a++, p++)
        {
            const u8 g = p->at >> 1 & 1, v = vaga(p->bloco, g);
            if (v == NADA) continue;
            n = golpe_peca(n, x + p->x, y + p->y, TILE_ATTR_FULL(vaga_pal[v] & 3, 1, p->at >> 7, p->at >> 6 & 1, tile0 + v * 4));
        }
    }
    if (atras && rastro_q)                                  // as copias que ficam para tras do lutador (CF:E92C), nos quatro ultimos lugares guardados
        for (i = 0; i < G_LUT; i++) if (rastro_q & (1 << i))
            for (k = 0; k < 88; k += 22) if (n < 60) n = objeto_copia(n, OBJP(obj_[i]), SX(0xAB93, k + i) | (s8)SX(0xAC64, k + i) << 8, SX(0xAB9E, k + i) | (s8)SX(0xAC6F, k + i) << 8);
    n = atras ? fx_sprites(n) : fx_olhos(n);
    return n;
}
u16 golpe_bloco(u16 n, u8 bloco, s16 x, s16 y, bool vira)     // um bloco de 16x16 do golpe, fora das montagens
{
    MEMORIA; const u8 v = n < 76 ? vaga(bloco, 0) : NADA;
    return v == NADA ? n : golpe_peca(n, x, y, TILE_ATTR_FULL(vaga_pal[v] & 3, 1, 0, vira, tile0 + v * 4));
}

// ------------------------------------------------------------------ comando 80: tremor do cenario (4), parar (5) e clarao ou escuro (0 a 3) (D1:F67A)
static struct { u8 liga, cada, conta, passo, passo_n, alt, alvo, sorte; } tre[2];
static u8 clareou, branco_q[11];
static void tela80(const u8 *p)
{
    static const u8 bits8[8] = {1, 2, 3, 4, 8, 16, 32, 64}, de[4] = {0, 0xFF, 0, 0xFF}, ate[4] = {0xFF, 0, 0, 0xFF}, vel[8] = {2, 2, 3, 4, 1, 1, 2, 3};
    const u8 q = p[1] >> 4; u8 i, a, b;
    if (q > 5) return;
    if (q >= 4)
    {
        memset(tre, 0, sizeof(tre));
        if (q == 4) for (i = 0; i < 2; i++)
        {
            const u8 u = p[2 + 2 * i], w = p[3 + 2 * i];
            tre[i].liga = u & 3; tre[i].cada = bits8[u >> 2 & 7]; tre[i].passo = 1 << (u >> 5); tre[i].alvo = w & 15; tre[i].alt = w >> 4;
        }
        return;
    }
    a = de[q]; b = ate[q]; golpe_cenario_muda();
    if (p[2] & 0x80) { if (p[2] & 0x40) { a = a ? a : 0x88; b = b ? b : 0x88; } else { a = a ? 0x88 : 0; b = b ? 0x88 : 0; } }
    if (p[2] & 0x40) { i = a; a = b; b = i; }
    i = p[2] >> 3 & 7; mat_degrau = i == 0 || i == 4 ? 16 : 8; clareou = 1;
    G->tela.solta = 0;
    cor_tela((p[2] & 0x40 ? 0x50 : 0x40) | (p[2] & 7), 0, 0x80, (a & 0xF0) | (b & 15), vel[i]);
}
void golpe_lugar(u8 q, u8 *x, u8 *y) { MEMORIA; *x = SX(0x1D0C, q); *y = SX(0x1D23, q); }
bool golpe_grupo_na_2(void) { u8 i; for (i = 0; i < 3; i++) if (obj_[i] != NADA && (OBJP(obj_[i])->pal & 3) == PAL2) return TRUE; return FALSE; }
void golpe_some_inimigos(u8 n)                           // 80 1B: quem fugiu deixa os inimigos para tras
{
    MEMORIA; u8 i;
    for (i = 3; i < 11; i++) { SX(0x9FF7, i) += n; if (obj_[i] != NADA) OBJP(obj_[i])->visivel = FALSE; }
}
void golpe_treme(const u8 *p)                            // C0 do efeito de tela: altura, alvo e ritmo de cada eixo
{
    u8 i;
    memset(tre, 0, sizeof(tre));
    if (p) for (i = 0; i < 2; i++) { tre[i].cada = 1; tre[i].alt = p[3 * i]; tre[i].alvo = p[3 * i + 1]; tre[i].passo = p[3 * i + 2]; tre[i].liga = p[3 * i] || p[3 * i + 1]; }
}
static u8 treme_um(u8 i)                                 // sorteio x altura / 256; a altura anda de 1 em 1 ate o alvo (CD:0B51)
{
    if (!tre[i].liga) return 0;
    if (++tre[i].conta >= tre[i].cada) { tre[i].conta = 0; tre[i].sorte = random(); }
    if (++tre[i].passo_n >= tre[i].passo) { tre[i].passo_n = 0; if (tre[i].alt > tre[i].alvo) { if (!--tre[i].alt) tre[i].liga = 0; } else if (tre[i].alt < tre[i].alvo) tre[i].alt++; }
    return (u16)tre[i].sorte * tre[i].alt >> 8;
}

// ------------------------------------------------------------------ o golpe
void g_nada(void) {}
void g_comando80(void) { MEMORIA; u8 i; if (tem_80 > 2) tem_80 = 2; for (i = 0; i < 5; i++) G->arg80[tem_80][i] = SX(0x53, i); tem_80++; }      // varias trilhas podem pedir no mesmo quadro (X Strike: tremor e clarao)
//      // os bytes do comando, que o C1:621B copia: a tela so muda depois, com o banco do jogo a vista

bool golpe_prepara(void)
{
    u16 n;
    G = objetos_memoria_golpe(); memset(obj_, NADA, sizeof(obj_)); memset(golpe_falta, 0, sizeof(golpe_falta)); num_ligado = 0;
    memset(regras_base - (GOLPE_G2_TAM - 1) + GOLPE_G2, 0, GOLPE_G2_TAM);
    tile0 = objetos_tile_golpe(&n); n_tiles0 = n; n_vagas = tile0 == 0xFFFF ? 0 : n / 4;
    return n_vagas && G;
}
void golpe_lutador(u8 q, u8 o, u8 id) { obj_[q] = o; corpo_id[q] = id; }

void golpe_comeca(const Golpe_pede *g)
{
    static const u16 *const rot[5] = {gd_rot_a, gd_rot_t, gd_rot_e, gd_rot_g, gd_rot_i};
    static const u8 larg[5] = {15, 7, 6, 7, 7};
    static const u8 *const cab[5] = {gd_cab_a + 21, gd_cab_t, gd_cab_e, gd_cab_g, gd_cab_i};
    const u8 *h = cab[g->tipo] + (u16)larg[g->tipo] * (g->tipo == G_ATAQUE ? g->arma : g->n), *s; u8 i, r, jeito = 0; u16 a, l;
    MEMORIA;
    memset(cor, 0, sizeof(cor)); memset(vaga_de, 0, sizeof(vaga_de)); memset(vaga_dono, NADA, sizeof(vaga_dono)); memset(G->vaga_uso, 0, 2 * PECAS); memset(G->sobra_v, 0, 6); vaga_vez = 0;
    pal_em_uso = pal_min = 0; acabando = tem_80 = 0; aceso = rastro_q = 0; num_ligado = 1;
    for (i = 0; i < 36; i++) S16X(0x2300, 2 * i) = 0x8000;      // cor que o golpe nunca pos
    for (i = 0; i < G_LUT; i++) if (obj_[i] != NADA) { const Objeto *o = OBJP(obj_[i]); SX(0x1D0C, i) = (o->x >> 4) - cam_x; SX(0x1D23, i) = (o->y >> 4) - cam_y; SX(0x96DB, i) = o->dir; }
    // C1:4058: limpa, ve quem participa, le o cabecalho e as trilhas
    S(0xA0FD) = 1; regras_chama(golpe_r_zera_); S(0xA0B3) = S(0xAE94) & 0x40; S(0xA0B4) = 0; regras_chama(golpe_r_zera2_); S(0xA013) = 1;
    for (i = 3; i < G_LUT; i++) SX(0xF040, 2 * (i - 3)) = corpo_id[i];     // 7E:9853, a especie de cada inimigo: e por ela que o carregador acha o golpe comum
    regras_chama(golpe_r_quem_); regras_chama(golpe_r_carrega_); regras_chama(golpe_r_lista_); S(0xA00F) = 0;
    for (no_golpe = n_gente = ve_a = ve_f = 0, i = 0; i < 4 + G_LUT; i++) { const u8 q = SX(0xA014, i); if (q >= G_LUT) { if (i > 3) break; } else if (obj_[q] != NADA && !(no_golpe & 1 << q)) { no_golpe |= 1 << q; G->gente[n_gente++] = q; G->lugar[q] = 0xFFFFFFFF; } }
    if (g->tipo == G_ATAQUE)
    {
        jeito = g->critico ? 2 : S(0x9930) != 0;             // C1:49FF: com caminho ate o alvo, a segunda fileira (anda de casa em casa); sem, a primeira (pula)
        h += 5 * jeito; r = gd_cab_a[7 * jeito + g->n]; montagem = gd_mont_a[h[2]]; a = gd_pal_a[h[3]];
    }
    else { r = *h++; montagem = gd_mont[h[2]]; a = g->tipo == G_TECNICA ? gd_pal_t[h[3]] : g->tipo == G_ITEM ? gd_pal_i[h[3]] : gd_pal_e[h[3]]; }
    pac[0] = h[0]; pac[1] = h[1]; pals = cd(a);
    i = g->tipo == G_ATAQUE ? 0 : g->n;
    l = g->tipo == G_ATAQUE ? gd_usa_a[3 * g->arma + jeito] : g->tipo == G_TECNICA ? gd_usa_t[i] : g->tipo == G_BASICO ? gd_usa_e[g->n] : g->tipo == G_MAGIA ? gd_usa_g[i] : gd_usa_i[i];
    if (l & 0x8000) { l &= 0x7FFF; pal_min = 2; herois_saem(TRUE); }         // vai mexer nas cores do cenario: as pecas ja nascem nas paletas da gente
    if (tile0 != 0xFFFF) n_vagas = n_tiles0 / 4;
    i = g->tipo == G_ATAQUE || g->tipo == G_BASICO ? 0xFF : cab[g->tipo][(u16)7 * g->n + 6];
    if (S(0xAE94) && S(0xAE93) != 0x37) i = 0xFF;           // C1:4841: golpe que errou nao tem efeito de tela
    golpe_efeito = i != 0xFF;
    fx_comeca(&G->tela, &V(0), i); { const Objeto *o = g->alvo < G_LUT && obj_[g->alvo] != NADA ? OBJP(obj_[g->alvo]) : NULL; c3_comeca(&G->tela, i, o ? (o->x >> 4) - cam_x : 128, o ? (o->y >> 4) - cam_y : 128); }
    if (i == FX_FUGA) { n_vagas -= 4; fx_tiles(tile0 + n_vagas * 4); }      // as 16 pecas de uma cor so do mosaico
    if (n_tiles0 >= 128 && !G->tela.formas.lista && fx_usa_luz(i)) { n_vagas -= FX_TILES / 4; fx_tiles(tile0 + n_vagas * 4); }     // o circulo de luz toma metade do lugar das pecas
    fila_p = gd_usa + 2 * gd_usa_ini[l]; fila_i = 0; fila_n = min(gd_usa_ini[l + 1] - gd_usa_ini[l], n_vagas);
    fase_cor = 0;
    if (rot[g->tipo][r] == 0xFFFF) { S(0x9876) = 1; return; }
    // as cores da abertura ja valem para preparar os desenhos: o 60 costuma ser o primeiro comando das trilhas
    for (i = 0; i < 16; i++) if (SX(0x5DAC, i))
    {
        const u8 k = 4 * i; const u16 e = SX(0x5DBD, k) | SX(0x5DBE, k) << 8;
        for (s = SX(0x5DBF, k) == 0xCD ? cd(e) : gd_ce + e; s[0] == 0x60; s += 2) muda_cor(s[1]);
    }
}

static void escreve(u8 q)                                  // da memoria do SNES para o objeto da cena
{
    MEMORIA; Objeto *o = OBJP(obj_[q]); union { u8 b[4]; u32 l; } p;
    p.b[0] = SX(0x1D0C, q); p.b[1] = SX(0x1D23, q); p.b[2] = SX(0xA4A4, q); p.b[3] = SX(0xA4AF, q);
    if (p.l != G->lugar[q])
    {
        const s16 x = (p.b[0] + (s8)p.b[2] + cam_x) << 4, y = (p.b[1] + cam_y) << 4;
        G->lugar[q] = p.l;
        if (o->x != x || o->y != y + ((s8)p.b[3] << 4)) { o->x = x; o->y = y; frente_aqui(o); o->y = y + ((s8)p.b[3] << 4); }
    }
    o->dir = SX(0x96DB, q) & 3; o->visivel = !SX(0x9FF7, q);
    o->tempo = SX(0xA124, q) ? SX(0xA12F, q) + 2 : 255;      // quem passa os quadros e poses_(): o numero so diz ao resto do jogo quanto falta
}
// C1:423A: os quadros da animacao dos lutadores, no maximo um desenho novo a cada dois quadros, um lutador de cada vez
static void poses_(void)
{
    MEMORIA; u8 q, k;
    for (k = 0; k < n_gente; k++) { q = G->gente[k]; if (SX(0xA12F, q)) SX(0xA12F, q)--; }
    if (S(0xA012)) return;
    for (k = 0, q = S(0xA21F); k < G_LUT; k++, q = q == G_LUT - 1 ? 0 : q + 1) if (SX(0xA124, q) && !SX(0xA12F, q)) break;
    if (k == G_LUT) return;
    S(0xA21F) = q == G_LUT - 1 ? 0 : q + 1; SX(0xA214, q) = SX(0x96DB, q);
    if (obj_[q] == NADA) { SX(0xA124, q) = 0; return; }
    {
        Objeto *o = OBJP(obj_[q]); const Ficha *f = o->ficha; const u16 a = SX(0xA1FE, 2 * q) | SX(0xA1FF, 2 * q) << 8; u8 p = SX(0xA13A, q) + 1, d;
        if (SX(0xA150, q)) { p = SX(0xA150, q) - 1; SX(0xA124, q) = 0; }        // comando 26: um quadro so
        d = f && a + p < f->passos ? f->dur[a + p] : 0;
        if (!d)
        {
            if (SX(0xA124, q) != 2) { SX(0xA124, q) = 0; SX(0xA13A, q) = p; return; }
            p = 0; d = f && a < f->passos ? f->dur[a] : 0; if (!d) d = 60;
        }
        SX(0xA13A, q) = p; SX(0xA12F, q) = d; S(0xA012) = 2;
        o->modo = A_VEZES; o->extra = a >> 2; o->vezes = 1; o->passo = p;
    }
}
static void cores_novas(void)                              // 7E:2300, as 32 cores do efeito
{
    MEMORIA; u8 k;
    if (!S(0xF04B)) return;
    S(0xF04B) = 0;
    for (k = 1; k < 32; k++)
    {
        const u16 c = SX(0x2300, 2 * k) | SX(0x2301, 2 * k) << 8; u16 v;
        if (c & 0x8000) continue;
        v = (c >> 1 & 0xE) | (c >> 2 & 0xE0) | (c >> 3 & 0xE00) | 1;      // bit 0: cor em uso
        if (cor[k] != v) { cor[k] = v; cor_nova |= 1UL << k; }
    }
}
static void brilhos(void)                                  // comandos 69 a 6C: o lutador na paleta 8, a do clarao
{
    MEMORIA; u8 q, k; const u8 b = divu(S16(0xF04C), 24) & 127; const bool outra = b != brilha_q;
    brilha_q = b;
    for (k = 0; k < n_gente; k++)
    {
        q = G->gente[k];
        const bool on = SX(0x993C, q) == 8, era = aceso >> q & 1;
        if (on == era && !(on && outra)) continue;
        if (on) branco_q[q] = 8; else if (branco_q[q] && OBJP(obj_[q])->carregado & 0x8000) { branco_q[q]--; continue; }
        golpe_clareia(q, gd_brilho[b], on); aceso ^= (u16)(on != era) << q;
    }
}

static bool passo_do_golpe(void)                           // um quadro do original: so contas, nada de desenho
{
    MEMORIA; u8 i;
    if (!acabando)
    {
        // o laco do C1:40B0
        static void (*const laco[])(void) = {golpe_r_objetos_, golpe_r_cores_, golpe_r_contas_, golpe_r_trilhas_, NULL};       // as contas levam junto o mapa e as caixas
        poses_(); regras_varias(laco);
        marca(15);
        for (i = 0; i < tem_80; i++) tela80(G->arg80[i] - 1);
        tem_80 = 0;
        if (S(0x9876)) { acabando = 1; golpe_som(255); }          // C1:40D3: acabou o roteiro, o efeito que ainda toca e cortado
    }
    else if (!G->tela.tem || !V(0x1B) || ++acabando > 180) return FALSE;       // C1:40E1: espera o efeito de tela acabar
    // o que o original faz na interrupcao da TV (CF:E58A)
    if (S(0xA012) == 1) S(0xA012) = 0;
    { static void (*const anda[])(void) = {golpe_r_move_, golpe_r_caminho_, golpe_r_segue_, golpe_r_rastro_, NULL}; regras_varias(anda); }
    if (S(0xA012) == 2) S(0xA012) = 1;
    if (S(0xAC5A) && golpe_numeros_acabou()) S(0xAC5A) = 0;
    for (i = 0; i < n_gente; i++) { const u8 q = G->gente[i]; if (SX(0xA192, q) && !--SX(0xAB88, q)) { SX(0xAB88, q) = SX(0xAB7D, q); rastro_q |= 1 << q; } }
    cores_novas();
    fx_quadro();
    treme_x = treme_um(0); treme_y = treme_um(1);
    return TRUE;
}
// O golpe dura o que dura no SNES: se o quadro passado atrasou, as contas que faltaram sao feitas agora, antes do desenho
bool golpe_quadro(void)
{
    MEMORIA; u8 i, falta; static u16 atr0;
    static u8 deve;         // o que nao couber agora fica para os proximos quadros
    deve = golpe_um ? 0 : min(deve + (u16)(atrasos - atr0), 24); atr0 = atrasos; golpe_um = FALSE; falta = min(deve, 6); deve -= falta;
    feitas = 0; if (!++G->agora) G->agora = 1; while (fase_cor < 8) acerta_cores();
    rastro_q = 0;
    do { formas_pula = falta > (G->tela.formas.grupo ? 0 : 3); if (!passo_do_golpe()) return FALSE; } while (falta--);
    ve_a = ve_f = 0;
    if (!S(0xA3D1)) for (i = 0; i < G_EF; i++) if (SX(0xA1D8, i) && SX(0xA1B0, i))      // com os numeros na tela o original esconde os objetos (CF:EDB8)
    {
        const u8 b = SX(0xAB4F, i), f = b < G_LUT ? SX(0xA3DF, i * 11 + b) : 0;
        if (f & 0x80) ve_f |= 1 << i; else if (f & 0x40) ve_a |= 1 << i;
    }
    marca(16);
    brilhos();
    for (i = 0; i < n_gente; i++) escreve(G->gente[i]);
    marca(17);
    if (cor_nova) troca_cores();
    marca(18);
    adianta();
    marca(19);
    return TRUE;
}

__attribute__((section(".gcc_except_table.tela_c"))) bool golpe_final(u8 n)
{
    MEMORIA;
    if (n != 0xFF) { n_gente = tem_80 = ve_a = ve_f = 0; aceso = rastro_q = 0; memset(tre, 0, sizeof(tre)); V(0x1B) = 1; fx_comeca(&G->tela, &V(0), n); c3_comeca(&G->tela, 0xFF, 128, 128); return TRUE; }
    fx_quadro(); treme_x = treme_um(0); treme_y = treme_um(1);
    if (G->tela.tem) return TRUE;
    c3_acaba(); treme_x = treme_y = 0; return FALSE;       // as cores ficam como o efeito as deixou: tudo branco ate a cena trocar
}
void golpe_acaba(void)
{
    MEMORIA; u8 i;
    num_ligado = 0; c3_acaba(); treme_x = treme_y = 0; memset(tre, 0, sizeof(tre)); S(0xA013) = S(0xA0FD) = 0; S(0xA012) = 0;
    if (G->tela.tinge) pinta_tela(0, 0);
    herois_saem(FALSE);
    if (clareou || G->tela.tingiu) { clareou = 0; mat_degrau = 8; cor_tela(0x40, 0, 0x80, 0, 0); }
    for (u8 k = 0; k < n_gente; k++)
    {
        i = G->gente[k];
        if (aceso & (1 << i)) { golpe_clareia(i, 0, FALSE); SX(0x993C, i) = SX(0xF010, i); }
        SX(0x9FF7, i) &= 0x80; SX(0xA4A4, i) = SX(0xA4AF, i) = 0; escreve(i);
    }
}

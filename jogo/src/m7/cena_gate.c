// FF 9B: o portal que leva o grupo depois da luta com o Magus (cena 172; programa 5 do modulo C3 do SNES, 7E:7092). Tabelas em ferramentas/gate9b.py.
// No SNES a camada 1 e a propria sala com as casas de 8 x 8 trocadas de lugar por um giro, com mosaico, somada pela metade a sala parada; a camada 3 e o portal, dentro de um circulo; os tres andam em volta do Magus.
// Aqui: plano B = a sala; plano A = as casas trocadas e o portal. A sombra do Mega faz a metade. Enquanto o giro esta parado (so o mosaico anda), a tela inteira ja vem pronta da ROM.
#include "m7_memoria.h"
#include "bancada.h"
extern void corrida_musica(u16 n);
#include "gate9b.h"
typedef struct { s16 a, b; u8 mosaico, raio, xy[6], lados, volta; } Quadro9b;      // volta: bit 0 = giro parado; bits 1 e 2 = a volta das cores do portal
typedef struct { const u8 *d; u32 n; } Blocos9b;
typedef struct { u16 desenho; s8 xy[8]; } Corpo9b;
extern const Quadro9b gate_quadro[]; extern const u16 gate_peca[4][1024], gate_pecas_n, gate_cor[7][16], gate_portal[2][3]; extern const u32 gate_fundo[16][16][2]; extern const u16 gate_onda[]; extern const u32 gate_recorte[257][2]; extern const u8 gate_pecas[], gate_pessoas_b[]; extern const u16 gate_pessoas[][16];
extern const Blocos9b gate_blocos[8]; extern const Corpo9b gate_corpo[]; extern const u8 gate_pose[7][4][4][2];
extern const u16 gate_tela0[]; extern const u8 gate_tela[], gate_meia[]; extern const u16 gate_tela_de[8], gate_meia_de[]; extern void gate_recorta(u32 *d, const u8 *meia, const u32 (*v)[2]); extern void gate_linhas(u32 *dest, const u16 *onda, const u32 *desenho, u16 pares); extern void gate_beira(u32 *dest, const u32 *recorte, const u32 *fundo, const u16 *de, u16 n);
extern void gate_gira(u16 *dest, const u16 *pecas, u16 *est, u16 linhas, const u8 *cobre);
#define LADO0 1
#define B_FUNDO 921
#define B_BORDA (B_FUNDO + 56)
#define BORDAS 112
#define B_GENTE (B_BORDA + BORDAS)
static u16 *mapa_a, *mapa_n;                   // [896] o que esta na tela e o proximo, em construcao
#define recorte M7_EM(m7_tela, 13312, u32)     // [BORDAS][8] o que cada casa da beira mostra
#define mapa_f M7_EM(m7_tela, 3584, u16)       // [896]
#define fundo M7_EM(m7_tela, 5376, u32)        // [56][8]
#define borda M7_EM(m7_tela, 7168, u32)        // [BORDAS][8]
#define corte M7_EM(m7_tela, 10752, u32)       // [64][8]
#define figuras M7_EM(m7_tela, 12800, VDPSprite)       // 16
// apertados ou sem os blocos repetidos no cartucho; abertos aqui quando precisa
#define tela_ram M7_EM(m7_privada, 0, u16)     // [896]
#define meia_ram(i) (M7_BONECOS + (i) * 112)       // [44]
#define gente_ram(i) M7_EM(m7_privada, 2048 + (i) * 512, u8)       // [2] o desenho que sobe neste quadro e o do proximo
#define casas M7_EM(m7_tela, 12928, u16)       // [BORDAS] de onde, em fundo, vem cada casa da beira
typedef struct { u8 quem, quadro, mostra, tempo, lado, passo, corta, nada; } Pessoa;
volatile u16 gate_t, gate_pior;                // quadro da cena, e a linha mais tardia em que a tela voltou a acender: 0 = nenhuma copia invadiu a imagem (para os testes)
static u16 cor[64], c2[64], est[6], n_bordas, raio, linhas_prontas; static const u8 *meia;             // meia largura do circulo em cada linha a partir do centro
static Pessoa gente[4]; static u16 terceira, proximo; static const u8 *sobe; static u16 sobe_para;      // sobe: o desenho que vai para o video neste quadro
static const u8 variante[8] = { 0, 1, 2, 2, 2, 3, 3, 3 };
static const u32 dir_[9] = { 0, 0xF0000000, 0xFF000000, 0xFFF00000, 0xFFFF0000, 0xFFFFF000, 0xFFFFFF00, 0xFFFFFFF0, 0xFFFFFFFF };       // os n primeiros pontos
static Rolo tela_rolo; static u16 tela_tem, meia_tem[44], adiante;       // o que esta aberto, + 1
static void tela_abre(u16 n) { if (tela_tem != n + 1) { tela_tem = n + 1; tela_rolo.de = gate_tela + gate_tela_de[n]; tela_rolo.para = (u8 *)tela_ram; tela_rolo.fim = (u8 *)tela_ram + 1792; } }
static const u8 *meia_de(u16 r)                // 44 lugares: os 31 raios do fechamento (de 3 em 3, um por quadro) cabem todos, cada um no seu
{
    const u16 k = r % 44; u8 *b = meia_ram(k);
    if (meia_tem[k] != r + 1) { Rolo o = { gate_meia + gate_meia_de[r], b, b + 112 }; rolo_anda(&o, 112); meia_tem[k] = r + 1; }
    return b;
}
static void meia_adianta(u16 t)                // quadro folgado: abre a proxima que falta
{
    u16 r; if (adiante <= t) adiante = t + 1;
    for (; adiante < t + 60 && adiante < GATE_T; adiante++) { r = gate_quadro[adiante].raio; if (r && meia_tem[r % 44] != r + 1) { meia_de(r); return; } }
}
static u16 gente_tem[2], gente_ult;
static const u8 *desenho_pronto(u16 d, bool vai)
{
    u16 k = gente_ult; if (gente_tem[k] != d + 1) { k ^= 1; if (gente_tem[k] != d + 1) { m7_monta(gente_ram(k), gate_pessoas[d], gate_pessoas_b, 16); gente_tem[k] = d + 1; } }
    if (vai) gente_ult = k;
    return gente_ram(k);
}
static void portal_mapa(u16 r, bool novo)      // por cima das casas giradas: dentro do circulo o portal; na beira, casas recortadas
{
    u16 i, j, n = 0; meia = meia_de(r);
    for (j = 0; j < 14 && j * 8 < r; j++) {
        u16 *a = mapa_n + ((14 + j) << 5) + 16, *b = a - ((j * 2 + 1) << 5), *c = a, *d = b; const u16 fa = B_FUNDO + (14 + j) * 2, fb = B_FUNDO + (13 - j) * 2, cheias = meia[j * 8 + 7] >> 3, fim = (meia[j * 8] + 7) >> 3;
        for (i = 0; i < cheias; i++) { const u16 p = i & 1; *a++ = fa + p; *b++ = fb + p; *--c = fa + (p ^ 1); *--d = fb + (p ^ 1); }
        for (; i < fim && i < 16 && n <= BORDAS - 4; i++) {
            const u16 p = i & 1; *a++ = B_BORDA + n; *--c = B_BORDA + n + 1; *b++ = B_BORDA + n + 2; *--d = B_BORDA + n + 3;
            if (novo) {
                u16 *k = casas + n; k[0] = (fa - B_FUNDO + p) << 5; k[1] = (fa - B_FUNDO + (p ^ 1)) << 5; k[2] = (fb - B_FUNDO + p) << 5; k[3] = (fb - B_FUNDO + (p ^ 1)) << 5;
                gate_recorta(recorte + (n << 3), meia + (j << 3), gate_recorte + 128 - (i << 3));
            }
            n += 4;
        }
    }
    n_bordas = n;
}
static u8 cobre[28];                           // por linha de casas, quantas de cada lado do meio o portal cobre inteiras: o giro as pula
static void portal_cobre(u16 r) { u16 j; const u8 *w = r ? meia_de(r) : NULL; for (j = 0; j < 14; j++) cobre[13 - j] = cobre[14 + j] = r ? w[j * 8 + 7] >> 3 : 0; }
static u16 beira_de, beira_n;                  // que casas da beira foram refeitas neste quadro
static void portal_desenha(u16 t, u16 r, u16 beira)       // as linhas do portal andam: cada uma mostra a onda da linha de baixo no quadro anterior. A beira: 0 = metade por quadro, 1 = toda, 2 = nada
{
    const u16 y = (112 - r) >> 4, f = (111 + r) >> 4; gate_linhas(fundo + (y << 5), gate_onda + t + (y << 4), &gate_fundo[0][0][0], (f > 13 ? 13 : f) - y + 1);
    if (beira == 2) beira_n = 0; else if (beira) { beira_de = 0; beira_n = n_bordas; } else if (beira_de) { beira_de = 0; beira_n = n_bordas >> 1; } else { beira_de = n_bordas >> 1; beira_n = n_bordas - beira_de; }
    if (beira_n) gate_beira(borda + (beira_de << 3), recorte + (beira_de << 3), fundo, casas + beira_de, beira_n); else beira_n = 0;
}
static u16 desenho_de(const Pessoa *p) { const Corpo9b *c = gate_corpo + p->mostra; return c->desenho + (p->quem == 4 ? terceira : 0); }
static void pose(Pessoa *p, u16 lado)          // C3Mod_CharAnimStep: ao virar, a lista antiga corre ate o fim um quadro por vez
{
    const u8 (*l)[2];
    if (p->tempo != 0xFF && lado == p->lado && --p->tempo) return;
    l = gate_pose[p->quem][p->lado];
    if (p->tempo == 0xFF || p->passo == 4 || l[p->passo][0] == 0xFF) { p->lado = lado; p->passo = 0; l = gate_pose[p->quem][lado]; }
    p->quadro = l[p->passo][0]; p->tempo = l[p->passo][1]; p->passo++;
}
static void corta_pessoas(const Quadro9b *q, u16 r)       // no fim o circulo tambem corta as pessoas: os 64 blocos delas, recortados na memoria para subir no quadro seguinte
{
    const u8 *w = meia_de(r > 3 ? r - 3 : 0); u32 *c = corte; u16 i, k, b, l;
    for (i = 0; i < 4; i++) {
        Pessoa *p = gente + i; const s8 *o; const u16 *n; const s16 x = i == 3 ? 120 : q->xy[i * 2], y = i == 3 ? 111 : q->xy[i * 2 + 1];
        const u8 m = p->mostra; p->corta = p->mostra = p->quadro; o = gate_corpo[p->corta].xy; n = gate_pessoas[desenho_de(p)]; p->mostra = m;
        for (k = 0; k < 4; k++, o += 2) for (b = 0; b < 4; b++, c += 8) {
            const u32 *const d = (const u32 *)(gate_pessoas_b + *n++);
            const s16 bx = x + o[0] + (b >> 1) * 8 - 128, y0 = y + o[1] + (b & 1) * 8 - 112, y1 = y0 + 7; const u16 longe = y1 > -1 - y0 ? y1 : -1 - y0, perto = y0 > 0 ? y0 : y1 < 0 ? -1 - y1 : 0;
            const s16 wl = longe < 112 ? w[longe] : 0, wp = perto < 112 ? w[perto] : 0;
            if (!wp || bx >= wp || bx + 8 <= -wp) { c[0] = c[1] = c[2] = c[3] = c[4] = c[5] = c[6] = c[7] = 0; continue; }
            if (wl && bx >= -wl && bx + 8 <= wl) { c[0] = d[0]; c[1] = d[1]; c[2] = d[2]; c[3] = d[3]; c[4] = d[4]; c[5] = d[5]; c[6] = d[6]; c[7] = d[7]; continue; }
            for (l = 0; l < 8; l++) { const s16 yy = y0 + l, v = yy < -112 || yy > 111 ? 0 : w[yy < 0 ? -1 - yy : yy], e = -v - bx, f = v - bx; c[l] = e >= 8 || f <= 0 || !v ? 0 : d[l] & (f >= 8 ? 0xFFFFFFFF : dir_[f]) & ~(e <= 0 ? 0 : dir_[e]); }
        }
    }
}
static void pessoas(const Quadro9b *q, bool corta, bool chegou, bool cheio)      // cheio: neste quadro nao cabe subir mais um desenho
{
    u16 i, k; VDPSprite *s = figuras;
    sobe = NULL;
    if (chegou) for (i = 0; i < 4; i++) gente[i].mostra = gente[i].corta;
    if (!corta && !cheio) for (k = 0; k < 4; k++) { Pessoa *p = gente + proximo; i = proximo; proximo = (proximo + 1) & 3; if (p->quadro != p->mostra) { p->mostra = p->quadro; sobe = desenho_pronto(desenho_de(p), TRUE); sobe_para = B_GENTE + i * 16; break; } }      // um desenho por quadro, como no SNES
    for (i = 0; i < 4; i++) {
        Pessoa *p = gente + i; const s8 *o = gate_corpo[p->mostra].xy; const s16 x = i == 3 ? 120 : q->xy[i * 2], y = i == 3 ? 111 : q->xy[i * 2 + 1];
        for (k = 0; k < 4; k++, o += 2, s++) { s->x = 128 + x + o[0]; s->y = 128 + y + o[1]; s->size = SPRITE_SIZE(2, 2); s->link = i * 4 + k + 1; s->attribut = TILE_ATTR_FULL(i == 3 || p->quem == 0 ? PAL2 : PAL3, 1, 0, 0, B_GENTE + i * 16 + k * 4); }
        pose(p, i == 3 ? 0 : q->lados >> (i * 2) & 3);
    }
    s[-1].link = 0; if (corta && !raio) { figuras->y = 0; figuras->link = 0; }      // o circulo fechou: ninguem mais aparece
}
static void pessoa_adianta(void)               // quadro folgado: ja junta o desenho que sobe no proximo (a mesma escolha de pessoas)
{
    u16 k, i = proximo; for (k = 0; k < 4; k++, i = (i + 1) & 3) { Pessoa *p = gente + i; if (p->quadro != p->mostra) { const u8 m = p->mostra; p->mostra = p->quadro; desenho_pronto(desenho_de(p), FALSE); p->mostra = m; return; } }
}
static void tela(u16 n, u16 lado) { const u16 *m = gate_tela0; u16 i; if (n) { tela_abre(n); rolo_anda(&tela_rolo, 1792); m = tela_ram; } for (i = 0; i < 896; i++) { const u16 v = *m++; mapa_f[i] = v ? v + lado - 1 : 0; } }
static void gira_comeca(const Quadro9b *q)
{
    const s16 a = q->a, b = q->b; u16 y; est[1] = -((u16)(-256 + a + 1 + b) << 5); y = (u16)(-256 - b + a + 1); est[0] = -(y << 4) + ((y >> 12) & 1); est[2] = a; est[3] = b * 2; est[4] = -b; est[5] = a * 2;
}
#define MANDA(de, para, bytes) DMA_doDma(DMA_VRAM, (void *)(de), para, (bytes) >> 1, 2)
void cena_gate(void)
{
    static const u8 padrao[3] = { 0, 4, 2 }; const u8 *grupo = gate_grupo ? gate_grupo : padrao;
    u16 t = 0, i, mos = 0, lado = 0, tem = 0, feito = 0, vem = 0xFF, etapa = 0, sombra = 0, luz = 15; bool cortadas = FALSE, corte_vai = FALSE, pronto = FALSE, pecas = FALSE, mapa_vai = FALSE, tela_vai = FALSE, cor_vai = FALSE;
    static const u8 indice[6] = { 0, 0, 1, 2, 0, 3 };
    mapa_a = M7_EM(m7_tela, 0, u16); mapa_n = mapa_a + 896; bancada_tela(); VDP_setEnable(FALSE); VDP_setPlaneSize(32, 32, FALSE); VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_PLANE);
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0); VDP_setVerticalScroll(BG_A, 0); VDP_setVerticalScroll(BG_B, 0);
    for (terceira = 1, i = 0; i < 3; i++) { gente[i].quem = grupo[i] < 6 ? grupo[i] : i == 0 ? 0 : i == 1 ? 4 : 2; if (gente[i].quem != 0 && gente[i].quem != 4) terceira = indice[gente[i].quem]; }
    gente[3].quem = 6; for (i = 0; i < 4; i++) { gente[i].tempo = 0xFF; pose(gente + i, i == 3 ? 0 : gate_quadro[0].lados >> (i * 2) & 3); gente[i].mostra = gente[i].quadro; MANDA(desenho_pronto(desenho_de(gente + i), TRUE), (B_GENTE + i * 16) * 32, 512); }
    memcpy(cor, gate_cor, 96); memcpy(cor + 48, gate_cor[3 + terceira], 32); memcpy(cor + 1, gate_portal[0], 6);
    MANDA(gate_blocos[0].d, LADO0 * 32, gate_blocos[0].n * 32); tela(0, LADO0); MANDA(mapa_f, 0xE000, 1792); memset(mapa_a, 0, 1792); MANDA(mapa_a, 0xC000, 1792);
    pessoas(gate_quadro, FALSE, FALSE, FALSE); MANDA(figuras, 0xD000, 128); DMA_doDma(DMA_CRAM, cor, 0, 64, 2); if (sobe) { MANDA(sobe, sobe_para * 32, 512); sobe = NULL; }
    VDP_setEnable(TRUE); gate_t = 0; gate_pior = 0; raio = 0; n_bordas = 0; linhas_prontas = 0; portal_cobre(0);
    while (!bancada_sai()) {
        const Quadro9b *q = gate_quadro + t; const bool anda = t >= GATE_ANDA - 8 && t <= GATE_PARA + 3; bool corta = t >= GATE_CORTA; const u16 sombra_q = pecas && !(q->volta & 1);
        // ---- a conta do quadro
        u16 beira = 0;
        if (!anda) {                           // so o mosaico: a proxima tela sobe para o lado escondido enquanto esta aparece
            if (pecas) { pecas = FALSE; memset(mapa_a, 0, 1792); mapa_vai = TRUE; tem = 0; lado = 0; vem = 0xFF; }
            if (vem == 0xFF) { u16 k; for (k = t; k < t + 24 && k < GATE_T; k++) if (gate_quadro[k].mosaico != tem) { vem = gate_quadro[k].mosaico; feito = 0; break; } if (vem != 0xFF && t < GATE_ANDA && k >= GATE_ANDA - 8) vem = 0xFF; }
            if (vem != 0xFF && vem) { tela_abre(vem); rolo_anda(&tela_rolo, 512); }
            if (vem != 0xFF && feito >= gate_blocos[vem].n && q->mosaico == vem) { lado ^= 1; tela(vem, lado ? GATE_LADO1 : LADO0); tela_vai = TRUE; tem = vem; vem = 0xFF; }
        } else if (!pecas) {                   // passa as pecas: a sala limpa no lado 0 e as casas soltas no lado 1
            if (etapa == 0) { feito = 0; if (lado == 0 && tem == 0) { etapa = 2; vem = 0xFF; } else { etapa = 1; vem = 0; } }
        }
        if (pecas) {
            bool girou = FALSE, troca = FALSE;
            if (pronto) { u16 *m = mapa_a; mapa_a = mapa_n; mapa_n = m; mapa_vai = TRUE; pronto = FALSE; beira = 1; }
            if (linhas_prontas == 0) { gira_comeca(q); mos = variante[q->mosaico]; }
            if (corta && raio) {               // o circulo fecha 3 pontos por quadro: ele vem primeiro, e as casas giradas chegam poucas linhas por vez
                u16 n = raio >= 60 ? 2 : 5; if (n > 27 - linhas_prontas) n = 27 - linhas_prontas; gate_gira(mapa_f + (linhas_prontas << 5), gate_peca[mos], est, n, cobre + linhas_prontas); linhas_prontas += n; if (linhas_prontas == 27) linhas_prontas = 0;
                if (beira != 1) { memcpy(mapa_n, mapa_f, 1728); if (q->volta & 1) memset(mapa_n, 0, 1728); raio = q->raio; if (raio) portal_mapa(raio, TRUE); else { n_bordas = 0; linhas_prontas = 0; } pronto = TRUE; beira = 2; }
                girou = TRUE;
            } else if (linhas_prontas < 27) { const u16 n = linhas_prontas ? 27 - linhas_prontas : beira == 1 && raio >= 60 ? 10 : 14; gate_gira(mapa_n + (linhas_prontas << 5), gate_peca[mos], est, n, cobre + linhas_prontas); linhas_prontas += n; girou = TRUE; }
            if (linhas_prontas == 27 && !(corta && raio) && (!girou || raio < 20 || q->raio == raio)) {      // com o circulo grande, o raio novo espera um quadro sem giro: as duas contas nao cabem juntas
                const u16 r = raio; memset(mapa_n + 864, 0, 64); if ((q->volta & 1)) memset(mapa_n, 0, 1728); raio = q->raio; if (t + 12 >= GATE_CORTA && !corta) memcpy(mapa_f, mapa_n, 1728); if (raio) portal_mapa(raio, raio != r); else n_bordas = 0; if (raio != r || t + 16 >= GATE_CORTA) portal_cobre(corta || t + 16 >= GATE_CORTA ? 0 : raio);
                linhas_prontas = 0; if (raio >= 20) { pronto = TRUE; if (raio != r) beira = 2; } else troca = TRUE;       // com o circulo grande, o mapa e a beira so sobem no quadro seguinte: a conta e a copia nao cabem juntas
            }
            if (troca) { u16 *m = mapa_a; mapa_a = mapa_n; mapa_n = m; mapa_vai = TRUE; beira = 1; }
            if (raio) portal_desenha(t, raio, beira);
        }
        pessoas(q, corta, cortadas, mapa_vai && raio >= 60); if (cortadas) { cortadas = FALSE; corte_vai = TRUE; } else if (corta && raio && beira == 1) { corta_pessoas(q, raio); cortadas = TRUE; }
        if (t >= GATE_T - 30) { luz = (GATE_T - t) >> 1; cor_vai |= !(t & 1); }
        if (sombra_q != sombra) cor_vai = TRUE;
        if (!t || (q->volta ^ q[-1].volta) >> 1) cor_vai = TRUE;
        if (cor_vai) { const u16 *p = gate_portal[sombra_q], v = q->volta >> 1; for (i = 0; i < 3; i++) cor[1 + i] = p[(i + v) % 3];
            if (luz < 15) { u16 f[8]; for (i = 0; i < 8; i++) f[i] = divu(mulu(i, luz), 15) << 1; for (i = 0; i < 64; i++) { const u16 v = cor[i]; c2[i] = f[v >> 9 & 7] << 8 | f[v >> 5 & 7] << 4 | f[v >> 1 & 7]; } } else memcpy(c2, cor, 128);
            }
        if (pecas && !(*(vu16 *)0xC00004 & 8) && (*(vu16 *)0xC00008 >> 8) < 150) { if (!corta) pessoa_adianta(); meia_adianta(t); }
        // ---- o intervalo da TV; as linhas de baixo sao pretas no SNES (211 visiveis) e ja servem para copiar
        SYS_disableInts(); while (*(vu16 *)0xC00004 & 8 || (*(vu16 *)0xC00008 >> 8) >= 0xE8); while ((*(vu16 *)0xC00008 >> 8) < GATE_LINHAS && !(*(vu16 *)0xC00004 & 8)); VDP_setEnable(FALSE);
        if (cor_vai) DMA_doDma(DMA_CRAM, c2, 0, 64, 2);
        if (sombra_q != sombra) { sombra = sombra_q; VDP_setHilightShadow(sombra); }
        MANDA(figuras, 0xD000, 128);
        if (corte_vai) { corte_vai = FALSE; if (raio) MANDA(corte, B_GENTE * 32, 2048); } else if (sobe) MANDA(sobe, sobe_para * 32, 512);
        if (mapa_vai) MANDA(mapa_a, 0xC000, 1792);
        if (tela_vai) MANDA(mapa_f, 0xE000, 1792);
        else if (pecas && raio) { const u16 y0 = (112 - raio) >> 3, y1 = (111 + raio) >> 3; MANDA(fundo + (y0 << 4), (B_FUNDO + y0 * 2) * 32, (y1 - y0 + 1) << 6); if (beira_n) MANDA(borda + (beira_de << 3), (B_BORDA + beira_de) * 32, beira_n << 5); }
        else if (vem != 0xFF && !mapa_vai && feito < gate_blocos[vem].n) { u16 n = gate_blocos[vem].n - feito; const u16 para = (lado ? LADO0 : GATE_LADO1) + feito; if (n > 168) n = 168; MANDA(gate_blocos[vem].d + feito * 32, para * 32, n * 32); feito += n; }
        else if (etapa == 2 && !pecas && anda) { u16 n = gate_pecas_n - feito; if (n > 168) n = 168; MANDA(gate_pecas + feito * 32, (GATE_LADO1 + feito) * 32, n * 32); feito += n; }
        mapa_vai = tela_vai = cor_vai = FALSE;
        VDP_setEnable(TRUE); { const u16 l = *(vu16 *)0xC00004 & 8 ? 0 : *(vu16 *)0xC00008 >> 8; if (l > gate_pior && l < 200 && t > 2) gate_pior = l; } SYS_enableInts(); JOY_update();
        // ---- a passagem da tela pronta para as pecas, um passo por quadro
        if (anda && !pecas) {
            if (etapa == 1 && feito >= gate_blocos[0].n) { if (lado == 0) { lado = 1; tela(0, GATE_LADO1); tela_vai = TRUE; tem = 0; vem = 0; feito = 0; } else { lado = 0; tela(0, LADO0); tela_vai = TRUE; tem = 0; vem = 0xFF; feito = 0; etapa = 2; } }
            else if (etapa == 2 && feito >= gate_pecas_n) { pecas = TRUE; linhas_prontas = 0; }
        }
        gate_t = ++t; if (t == GATE_MUSICA) corrida_musica(58);
        if (t >= GATE_T) break;
    }
    VDP_setEnable(FALSE); VDP_setHilightShadow(FALSE); VDP_setPlaneSize(64, 32, FALSE);
}

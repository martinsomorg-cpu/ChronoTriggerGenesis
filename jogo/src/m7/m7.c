#include "m7_memoria.h"
#include "m7.h"
#define ROLAGEM 0xD400
typedef struct { const u8 *dados; u16 pontos, desloca, n, giro, alto, baixo; } Estado;       // ordem usada em m7_anel.s
#define est M7_EM(m7_privada, 0, Estado)              // 1.536 bytes
static const M7Cena *cena;
static u16 parada, prox, fundo, cam, linha0, pares;                       // linha0: ate onde a rolagem da tela esta zerada (ceu)
volatile u16 m7_pendentes;
extern void m7_anel(Estado *e, u16 c, u16 soltas, u16 pares, u16 rolagem);

static void arma(u16 i)                 // passa a linha i para a parada atual e pede que ela seja refeita
{
    const M7Linha *l = &cena->tabela[parada * M7_ENTRADAS + i]; Estado *e = &est[i];
    if (!l->pontos) return;
    e->dados = l->dados; e->pontos = l->pontos; e->desloca = l->desloca; e->n = 0xFFFF;
}
extern void m7_inteira(Estado *e, u16 c, u16 par, u16 rolagem);
static u16 folga;                    // trocas de baixo por quadro: menos quando a passada anterior acabou tarde
static u16 ha; static s16 rumo;            // para onde a camera esta inclinando
static u16 vaga, mostrada, lidos, sem_marcas;       // marcas: vaga em uso, parada mostrada, blocos ja copiados da nova
// As marcas de cada parada vem apertadas no cartucho e abrem todas no comeco da corrida, na memoria das imagens do giro (livre com o anel na tela) e na dos bonecos: com a camera inclinando nao ha tempo para isso.
// A primeira a abrir fica no fim, que nao encosta no pedaco de giro_memoria usado ate o anel entrar; a ultima nao cabe e vem aberta
#define PARADAS 7
static const u16 abre_em[PARADAS] = { 14848, 0, 3840, 8096, 11584, 0xFFFF, 0 };
bool m7_falta; static Rolo rolo; static u16 abrindo; static const u8 *aberta[PARADAS];      // abrindo: parada + 1
static void abre(u16 p, u16 bytes)
{
    const M7Marcas *m = &cena->marcas[p]; u8 *b = abre_em[p] == 0xFFFF ? M7_BONECOS : (u8 *)m7_tela + abre_em[p];
    if (aberta[p]) return;
    if (p == PARADAS - 1) { aberta[p] = m->blocos; return; }
    if (abrindo != p + 1) { abrindo = p + 1; rolo.de = m->blocos; rolo.para = b; rolo.fim = b + m->nblocos * 32; }
    rolo_anda(&rolo, bytes); if (rolo.para >= rolo.fim) { aberta[p] = b; abrindo = 0; }
}
static void copia(u16 p, u16 v, u16 de, u16 n) { DMA_doDma(DMA_VRAM, (void *)(aberta[p] + de * 32), (cena->bloco + v * M7_VAGA + de) * 32, n * 16, 2); }
void m7_liga(const M7Cena *c, u16 horizonte)
{
    u16 i, a; cena = c; parada = 0;
    while (parada + 1 < c->paradas && horizonte > c->horizonte[parada]) parada++;
    for (i = 0; i < M7_ENTRADAS; i++) {
        a = i < M7_SOLTAS ? i + 1 : 24 + 2 * (i - M7_SOLTAS); a = (a >> 3) * 1024 + (a & 7) * 4;
        est[i].alto = 0x4000 | (a & 0x3FFF); est[i].baixo = a >> 14; est[i].giro = 0;
        arma(i);
    }
    vaga = 0; mostrada = parada; lidos = 0; sem_marcas = 1; abrindo = 0; memset(aberta, 0, sizeof aberta); m7_falta = cena->marcas != NULL;
    folga = 4; m7_pendentes = 0; linha0 = 0; ha = horizonte; rumo = 0; pares = 73; prox = fundo = 0;
}
#ifndef PRIMEIRO
#define PRIMEIRO 20
#endif
#define TROCA 26                        // entradas refeitas por quadro enquanto a camera inclina
#define FIM_TELA 205                    // depois disto nao da tempo de refazer uma linha antes do proximo quadro
static u16 feixe() { return *(vu16 *)0xC00008 >> 8; }
static u16 linha_de(u16 i) { return i < M7_SOLTAS ? i + 1 : 25 + 2 * (i - M7_SOLTAS); }       // a de baixo, nos pares
static u16 rol(u16 y) { return 0x4000 | ((ROLAGEM + y * 4) & 0x3FFF); }
static void troca(u16 i)                // refaz a entrada i com os dados da parada nova, na mesma posicao de camera
{
    u16 r = linha_de(i), so = i < M7_SOLTAS;
    arma(i); m7_inteira(&est[i], cam, !so, rol(linha0 + r - !so));
}
void m7_abre_marcas(void) { if (cena->marcas) abre(parada, 0xFFFF); }
void m7_mostra_marcas()
{
    if (sem_marcas && cena->marcas) { m7_abre_marcas(); copia(parada, vaga, 0, cena->marcas[parada].nblocos); mostrada = parada; sem_marcas = 0; }
}
u16 m7_vaga() { return vaga; }
void m7_na_ram(u8 *b, s16 x, u16 f, u16 nf)
{
    static const u32 masc[8] = { 0, 0xF0000000, 0xFF000000, 0xFFF00000, 0xFFFF0000, 0xFFFFF000, 0xFFFFFF00, 0xFFFFFFF0 };
    u16 i, k, a, n, d; const u32 *q; u32 *p, v; cam = (u16)(-x & 511) << 7;
    for (i = 0; i < M7_ENTRADAS; i++) {
        a = i < M7_SOLTAS ? i + 1 : 24 + 2 * (i - M7_SOLTAS); if ((a >> 3) - f >= nf || a >> 3 < f) continue;
        n = ((u32)cam * est[i].pontos >> 16) + est[i].desloca; if (n >= est[i].pontos) n -= est[i].pontos;
        d = n & 7; est[i].n = n; n -= d; est[i].giro = -n; q = (const u32 *)est[i].dados; p = (u32 *)(b + ((a >> 3) - f) * 1024 + (a & 7) * 4);
        { u16 pt = est[i].pontos >> 3, m = n >> 3, f_ = m + 32, so = i >= M7_SOLTAS; while (f_ >= pt) f_ -= pt;       // a linha tem uma volta so (e um pouco mais)
        for (k = 0; k < 32; k++, p += 8) {
            v = q[m << so]; if (!k) v ^= (v ^ q[f_ << so]) & masc[d]; p[0] = v;
            if (so) { v = q[m * 2 + 1]; if (!k) v ^= (v ^ q[f_ * 2 + 1]) & masc[d]; p[1] = v; }
            if (++m == pt) m = 0;
        } }
    }
}
void m7_copia()
{
    static u16 alvo; u16 n;
    if (!cena->marcas || mostrada == parada) { lidos = 0; return; }
    if (alvo != parada) { alvo = parada; lidos = 0; }
    n = cena->marcas[alvo].nblocos - lidos; if (n > 26) n = 26;
    if (n) { if (!aberta[alvo]) return; copia(alvo, vaga ^ 1, lidos, n); lidos += n; }
    else if (!m7_pendentes) { mostrada = alvo; vaga ^= 1; lidos = 0; }
}
void m7_adianta(void)
{
    u16 p; if (sem_marcas || feixe() >= 200) return;
    for (p = abrindo ? abrindo - 1 : 0; p < PARADAS; p++) if (!aberta[p]) { abre(p, 384); return; }
    m7_falta = FALSE;
}
extern VDPSprite *m7_poe_marcas(VDPSprite *s, const M7Marca *m, u16 n, const M7Linha *t, u16 c, u16 atributo, s16 dh, u16 y, VDPSprite *fim);
u16 m7_marcas(VDPSprite *s, u16 max, s16 x, u16 h)
{
    const M7Marcas *m = &cena->marcas[mostrada];
    if (!cena->marcas || sem_marcas) return 0;
    return m7_poe_marcas(s, m->lista, m->n, &cena->tabela[mostrada * M7_ENTRADAS], (u16)(-x & 511) << 7, cena->atributo + cena->bloco + vaga * M7_VAGA, (s16)h - cena->horizonte[mostrada], 128 + h, s + max) - s;
}
void m7_quadro(s16 x, u16 h)
{
    u16 n = (201 - h) >> 1, i;
    if (n > 73) n = 73;
    if (h > linha0) {                   // o ceu desceu: as linhas que eram pista voltam a rolagem zero
        *(vu32 *)0xC00004 = 0x40000003 | (u32)((ROLAGEM + linha0 * 4 + 4) & 0x3FFF) << 16;
        for (i = h - linha0; i; i--) *(vu32 *)0xC00000 = 0;
    }
    linha0 = h; cam = (u16)(-x & 511) << 7;
    while (pares < n) troca(M7_SOLTAS + pares++);              // par que volta a aparecer embaixo: inteiro
    pares = n; if (fundo > M7_SOLTAS + n) fundo = M7_SOLTAS + n;
    for (i = folga; i && prox < fundo; i--) troca(--fundo);         // as de baixo, que o feixe demora a alcancar, ja sao refeitas nesta passada
    i = n > PRIMEIRO ? PRIMEIRO : 0;                           // as linhas de baixo pesam mais: vao no intervalo da TV, em que o video aceita dez vezes mais dados
    if (i) m7_anel(est + M7_SOLTAS + n - i, cam, 0, i, rol(h + 24 + 2 * (n - i)));
    m7_anel(est, cam, M7_SOLTAS, n - i, rol(h + 1));
    m7_pendentes = prox < fundo; i = feixe(); folga = i < 130 || i > 223 ? 4 : i < 150 ? 2 : i < 170 ? 1 : 0;
}
void m7_resto()                         // depois da logica do jogo: usa a sobra do quadro para trocar as linhas de cima, atras do feixe
{
    u16 p = parada, h = linha0, i, y;
    if (h != ha) { rumo = h > ha ? 6 : -6; ha = h; } else if (rumo > 0) rumo--; else if (rumo < 0) rumo++;
    if (prox >= fundo) {
        h += rumo > 0 ? 4 : rumo < 0 ? -4 : 0;                  // camera em movimento: prepara a parada em que ela estara quando a troca acabar
        while (p + 1 < cena->paradas && h > ((cena->horizonte[p] + cena->horizonte[p + 1]) >> 1)) p++;
        while (p && h < ((cena->horizonte[p - 1] + cena->horizonte[p]) >> 1)) p--;
        if (p == parada) return;
        h = linha0; parada = p; prox = 0; fundo = M7_SOLTAS + pares; m7_pendentes = 1;
    }
    for (i = TROCA; i && prox < fundo; i--) {
        y = h + linha_de(prox); if (y >= FIM_TELA) break;
        while ((p = feixe()) <= y);
        if (p >= FIM_TELA + 4) break;
        troca(prox++);
    }
}
s16 m7_acha(u16 i, s16 x)
{
    const Estado *e = &est[i <= M7_SOLTAS ? i - 1 : M7_SOLTAS + ((i - 24) >> 1)]; s16 k = ((u16)((u16)(-x & 511) << 7) * (u32)e->pontos) >> 16;
    k += e->desloca; k -= e->n; while (k < 0) k += e->pontos; while (k >= (s16)e->pontos) k -= e->pontos;
    return k;
}

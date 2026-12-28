// As formas de luz dos golpes (circulos, feixes, triangulos). No SNES cada linha da tela tem o comeco e o fim de duas janelas, e a cor so soma ali dentro.
// Aqui ficam as contas dos comandos do roteiro (CD:1937 a 3189) e a conta de cada fileira de 8 linhas; quem poe na tela e camada3.c.
#pragma GCC optimize("O2")
#include "jogo.h"
#include "golpe_dados.h"
#include "efeito_tela.h"
#include "formas.h"
#include "tabelas_rom.h"

#define V_(k) v[-(k)]                         // a memoria do SNES esta de tras para a frente (regras.py)
static const u8 modelos[7][9] = {{0, 0xB7, 0, 0x40, 0x25, 0x25, 0xC0, 0x25, 0x25}, {0, 0xE3, 0, 0x19, 0x0E, 0x0F, 0xE7, 0x0E, 0x0F}, {0, 0xDC, 0, 0x20, 0x12, 0x13, 0xE0, 0x12, 0x13}, {0, 0, 0, 0xF8, 0x73, 0, 8, 0x73, 0},
    {0, 0, 0, 0xF8, 0x73, 0, 8, 0x73, 0}, {0, 0, 0, 0xFC, 0x7E, 0, 4, 0x7E, 0}, {0, 0, 0, 0xFC, 0x7E, 0, 4, 0x7E, 0}};       // D1: os triangulos prontos, 3 pontos com sinal
static s8 sen(u8 a, s8 r) { return (s8)(muls((s16)sinFix32((u16)a << 2), r) >> FIX32_FRAC_BITS); }      // r x seno; 256 = a volta toda
#define COS(a, r) sen((u8)((a) + 64), r)

static void gira(const FxObj *o, s8 x, s8 y, s8 z, u8 *px, u8 *py)      // CD:3C8F: pelos eixos y, x e z
{
    static u8 de[3]; static s16 s[3], c[3]; u8 i;           // os tres pontos do triangulo usam os mesmos angulos
    for (i = 0; i < 3; i++) if (de[i] != o->ang[i] || !(s[i] | c[i])) { de[i] = o->ang[i]; s[i] = sinFix32((u16)de[i] << 2); c[i] = sinFix32((u16)(u8)(de[i] + 64) << 2); }
#define VEZ(a, r) ((s8)(muls(a, r) >> FIX32_FRAC_BITS))
    s8 x1 = VEZ(c[1], x) + VEZ(s[1], z), z1 = VEZ(c[1], z) - VEZ(s[1], x), y2 = VEZ(c[0], y) - VEZ(s[0], z1);
    *px = o->x + (s8)(VEZ(c[2], x1) - VEZ(s[2], y2)); *py = o->y + (s8)(VEZ(c[2], y2) + VEZ(s[2], x1));
}
bool formas_pula;                           // quadro atrasado que ninguem vai ver: so os angulos andam
static void poe(FxFormas *f, u8 vaga, u8 tipo, const u8 *p, u8 n)
{
    FxForma *r = &f->lista[(f->qual << 1) | (vaga & 1)]; u8 i;
    r->tipo = tipo; for (i = 0; i < 8; i++) r->p[i] = i < n ? p[i] : 0;
    f->apaga &= ~(1 << ((f->qual << 1) | (vaga & 1))); f->limpou = FALSE;
}
static void triangulo(FxFormas *f, u8 k, bool escala)
{
    const FxObj *o = &f->obj[k & 1]; u8 p[6], i;
    for (i = 0; i < 6; i++) { const u8 c = i & 1 ? o->y : o->x; p[i] = escala ? c + (((s16)o->tri[i] - c) * o->escala >> 8) : o->tri[i]; }
    poe(f, k, FORMA_POLI3, p, 6);
}
static void modelo(FxFormas *f, u8 k, u8 m, u8 fundo)
{
    FxObj *o = &f->obj[k & 1]; const u8 *q = modelos[m > 6 ? 6 : m]; u8 i;
    if (formas_pula) return;
    for (i = 0; i < 3; i++, q += 3) gira(o, q[0], q[1], q[2] + fundo, &o->tri[2 * i], &o->tri[2 * i + 1]);
    triangulo(f, k, TRUE);
}
static u8 cabe(s16 x) { return x < 0 ? 0 : x > 255 ? 255 : x; }
static void feixe(FxFormas *f, u8 k, const u8 *a, const u8 *b, const u8 *d, s8 w, bool ponta)       // meia largura w, atravessado na direcao de d[0,1] a d[2,3]
{
    const s16 dx = d[2] - d[0], dy = d[3] - d[1]; const u16 n = getApproximatedDistance(dx, dy); s16 ox = w, oy = 0; u8 p[8];
    if (n) { ox = divs(muls(-dy, w), n); oy = divs(muls(dx, w), n); }
    p[0] = cabe(b[0] + ox); p[1] = cabe(b[1] + oy); p[2] = cabe(b[0] - ox); p[3] = cabe(b[1] - oy);
    if (ponta) { p[4] = a[0]; p[5] = a[1]; poe(f, 0, FORMA_POLI3, p, 6); return; }
    p[4] = cabe(a[0] - ox); p[5] = cabe(a[1] - oy); p[6] = cabe(a[0] + ox); p[7] = cabe(a[1] + oy);
    poe(f, k, FORMA_POLI4, p, 8);
}
// A5 e A6 guardam e devolvem os dois objetos (42 bytes cada, ate 7 vezes). Aqui so cabe o que cada efeito usa (grupo, posto por fx_comeca):
// 0: ate 3 vezes os dois; 3 ou 4: as vezes 0 a 2 sao do objeto 0 e as outras, a partir da de numero grupo, do objeto 1; 5: 4 vezes os dois, so raio, achatado e fase
static void guarda(FxFormas *f, u8 n, bool poe_)
{
    u8 *g = f->guarda[0], *o = (u8 *)f->obj, t = 2 * FX_OBJ_FICA, i;
    f->qual = f->grupo ? 0 : min(n, FX_GUARDA - 1);       // com grupo so a ultima vez aparece, como em cada quadro do SNES (juntas, a tela cairia para 6 quadros por segundo)
    if (f->grupo == 5) { if (n > 3) return; g += n << 4; for (i = 0; i < 2; i++, g += 8, o = (u8 *)&f->obj[1]) { if (poe_) memcpy(g, o + 4, 8); else memcpy(o + 4, g, 8); } return; }
    if (f->grupo) { const u8 k = n >= f->grupo; const u8 m = k ? n - f->grupo : n; if (m > 2) return; o = (u8 *)&f->obj[k]; g += (m + (k ? 3 : 0)) * FX_OBJ_FICA; t = FX_OBJ_FICA; }
    else if (n < FX_GUARDA) g += n * 2 * FX_OBJ_FICA; else return;
    if (poe_) memcpy(g, o, t); else memcpy(o, g, t);
}
void forma_centro(FxObj *o) { o->x = divu(o->tri[0] + o->tri[2] + o->tri[4], 3); o->y = divu(o->tri[1] + o->tri[3] + o->tri[5], 3); o->escala = 255; }      // CD:21C0: onde as medianas do triangulo se cruzam
// 97 (CD:30BE): duas retas pelo meio da tela, cada uma com o seu angulo; a luz fica entre elas, dos dois lados. A tabela (CE:F28E) diz onde a reta sai da tela
static const u8 borda[128][2] = {ROM_BORDA};
static void caixa(FxFormas *f, u8 k, u8 x0, u8 y0, u8 x1, u8 y1) { const u8 p[8] = {x0, y0, x1, y0, x1, y1, x0, y1}; poe(f, k, FORMA_POLI4, p, 8); }
static void leque(FxFormas *f, u8 a, u8 b)
{
    u8 p[8], i; const u8 *q = borda[a & 127], *r = borda[b & 127]; p[0] = 128; p[1] = 112;
    p[2] = a & 128 ? 255 - q[0] : q[0]; p[3] = a & 128 ? 223 - q[1] : q[1]; p[6] = b & 128 ? 255 - r[0] : r[0]; p[7] = b & 128 ? 223 - r[1] : r[1];
#define LADO(x) (!(x) || (x) == 255)
    p[4] = p[6]; p[5] = p[7]; if (LADO(p[2]) && !LADO(p[6])) p[4] = p[2]; else if (LADO(p[6]) && !LADO(p[2])) p[5] = p[3];       // com o canto da tela, quando ele fica entre as duas
    poe(f, 0, FORMA_POLI4, p, 8); for (i = 0; i < 8; i += 2) { p[i] = i ? 255 - p[i] : 128; p[i + 1] = i ? 223 - p[i + 1] : 112; } poe(f, 1, FORMA_POLI4, p, 8);
}
// Um comando do roteiro. v = as variaveis do golpe (os pontos de 3D a 40 estao em 32); val = os valores dos comandos 8A e 89
bool forma_comando(FxFormas *f, u8 op, const u8 *p, const u8 *v, const u8 *val, const u8 *tipo)
{
    if (!f->lista || op < 0x88 || op == 0xC1 || (op >= 0x8D && op < 0xA1 && op != 0x97)) return FALSE;      // os comandos de todo passo nao mexem nas formas
    const u8 k = p[0] & 1, *const pv = &V_(32); u8 pt[12]; FxObj *o = &f->obj[k]; u8 i;
    for (i = 0; i < 12; i++) pt[i] = pv[-i];
    switch (op)
    {
        case 0x88: if (p[0] & 3) { if ((p[0] & 3) == 3) poe(f, 0, FORMA_CHEIA, p, 0); else f->apaga |= 1 << ((f->qual << 1) | ((p[0] & 3) - 1)); } else { f->apaga |= 3 << (f->qual << 1); f->limpou = TRUE; } break;
        case 0xB2: f->apaga &= ~(1 << ((f->qual << 1) | k)); f->limpou = FALSE; break;       // a janela k continua a do quadro passado
        case 0x8B: { const u8 q[4] = {tipo[k], val[2 + k], val[4 + k], val[k]}; if (val[k] & 127) poe(f, k, FORMA_CURVA, q, 4); else f->lista[(f->qual << 1) | k].tipo = 0; } break;
        case 0xA2: o->x = p[1]; o->y = p[2]; for (i = 0; i < 3; i++) o->raio[i] = p[3]; o->fase[0] = 0xC0; o->fase[1] = 0x15; o->fase[2] = 0x6A; o->achata[0] = o->achata[1] = 64; break;
        case 0xA3:
            o->x += p[1]; o->y += p[2]; o->achata[0] += p[4]; o->achata[1] += p[5];
            for (i = 0; i < 3; i++) { o->raio[i] += p[3]; o->fase[i] += p[6]; o->tri[2 * i] = o->x + sen(o->fase[i], abs(sen(o->achata[0], 127)) * o->raio[i] >> 8); o->tri[2 * i + 1] = o->y + COS(o->fase[i], abs(sen(o->achata[1], 127)) * o->raio[i] >> 8); }
            break;
        case 0xA4: for (i = 0; i < 3; i++) { o->fase[i] = p[1 + i]; o->raio[i] = p[4 + i]; } break;
        case 0xA7: for (i = 0; i < 3; i++) o->ang[i] = p[1 + i]; o->fundo = 0; o->escala = 255; break;
        case 0xA8:
            o->x += p[1]; o->y += p[2]; o->fundo += p[3]; o->escala += p[8];
            for (i = 0; i < 3; i++) { o->raio[i] += p[4]; o->ang[i] += p[5 + i]; }
            for (i = 0; i < 3; i++) gira(o, sen(o->fase[i], o->raio[i] >> 1), COS(o->fase[i], o->raio[i] >> 1), o->fundo, &o->tri[2 * i], &o->tri[2 * i + 1]);
            break;
        case 0x97: { FxObj *t = &f->obj[p[2] >> 1 & 1]; if (p[2] & 0x80) t->escala = p[0]; else { t->escala += p[1]; if (p[2] & 2) leque(f, f->obj[0].escala, t->escala); } } break;
        case 0xAD: forma_centro(o); break;
        case 0xE9: f->obj[0].escala += p[0]; break;      // D1:FB68: as beiradas da caixa
        case 0xE8: f->obj[0].fundo += p[0]; if (f->obj[0].escala < 128) caixa(f, 0, f->obj[0].escala, 0x6A - f->obj[0].fundo, 255 - f->obj[0].escala, 0x6A + f->obj[0].fundo); break;      // D1:FB72: a caixa que abre
        case 0xB5: case 0xB6: { const u8 w = val[k], x = val[2 + k], y = val[4 + k]; if (w) caixa(f, k, cabe((s16)x - w), cabe((s16)y - w), cabe((s16)x + w), cabe((s16)y + w)); } break;      // CD:1F53: um quadrado que cresce
        case 0xEE: if (!p[0]) { caixa(f, 0, cabe((s16)pt[0] - o->raio[0]), 0, cabe((s16)pt[0] + o->raio[0]), 0xD4); if (f->obj[0].raio[0] < 8) f->obj[0].raio[0]++; }      // D1:EDCD: a cruz: a coluna e depois a fileira
            else { caixa(f, 1, 0, cabe((s16)pt[1] - f->obj[0].raio[1]), 255, min(pt[1] + f->obj[0].raio[1], 0xD4)); if (f->obj[0].raio[1] < 9) f->obj[0].raio[1]++; } break;
        case 0xA1: triangulo(f, k, FALSE); break;
        case 0xAE: triangulo(f, k, TRUE); break;
        case 0xB1: o->escala += p[1]; break;
        case 0xBA: o->ang[1]++; o->ang[0] += 2; o->ang[2]++; modelo(f, k, p[0] & 15, 0); break;
        case 0xBB: modelo(f, k, p[0] & 15, o->fundo); break;
        case 0xBE: modelo(f, k, 2, o->fundo); break;
        case 0xBC: for (i = 0; i < 3; i++) o->ang[i] += p[1 + i]; o->fundo += p[4]; break;
        case 0xC2: for (i = 0; i < 3; i++) { const u8 n = o->raio[i] + p[2 + i]; if (n < p[1]) o->raio[i] = n; } break;
        case 0xC6: for (i = 0; i < 3; i++) { o->fase[i] += p[1 + i]; o->ang[i] = sen(o->fase[i], 32) + p[4 + i]; } break;
        case 0xAC: feixe(f, k, pt + 4 * p[1], pt + 4 * p[1] + 2, pt + 4, V_(0x0E), FALSE); break;
        case 0xD9: feixe(f, k, pt + 4 * p[1], pt + 4 * p[1] + 2, pt + 4 * p[1], V_(0x0E), FALSE); break;
        case 0xDA: feixe(f, 0, pt + 4 * p[1], pt + 4 * p[1] + 2, pt + 4, V_(0x0E), TRUE); break;
        case 0xAF: for (i = 0; i < 3; i++) golpe_lugar(i, &o->tri[2 * i], &o->tri[2 * i + 1]); break;       // o triangulo dos tres herois
        case 0xDD: case 0xE3: for (i = 0; i < 6; i++) o->tri[i] = pt[i]; break;
        case 0xF4: { const u8 s = 0xB0 + sen(vtimer, 40); const u8 q[8] = {s, 0, s + 32, 0, pt[0] + 16, pt[1], pt[0] - 16, pt[1]}; poe(f, k, FORMA_POLI4, q, 8); } break;
        case 0xB8: poe(f, k, FORMA_PENDE, o->tri, 4); break;      // do alto da tela ate a linha 0-1
        case 0xA5: guarda(f, p[0] & 7, TRUE); f->qual = 0; break;
        case 0xA6: guarda(f, p[0] & 7, FALSE); break;
        default: return FALSE;
    }
    return TRUE;
}
void forma_fim_passo(FxFormas *f) { u8 i; if (!f->lista) return; if (f->limpou) f->apaga = 0xFF; for (i = 0; i < FX_FORMAS; i++) if (f->apaga >> i & 1) f->lista[i].tipo = 0; f->limpou = FALSE; f->apaga = f->qual = 0; }

// ------------------------------------------------------------------ uma fileira (8 linhas): celulas vazias, cheias e as da borda, em bits
static u8 raiz(u16 v) { u16 r = 0, b = 1 << 14; while (b > v) b >>= 2; while (b) { if (v >= r + b) { v -= r + b; r = (r >> 1) + b; } else r >>= 1; b >>= 2; } return r; }
static bool linha(FxConta *c, s16 y, s16 *l, s16 *r)
{
    if (c->tipo == FORMA_CHEIA) { *l = 0; *r = 255; return TRUE; }
    if (c->tipo == FORMA_CURVA)
    {
        s16 d = y - c->y, w;
        if (c->n == 3 || c->n == 5) d >>= 1;
        else if (c->n == 2 && d < 0) d = 0;            // pendurado: uma coluna do alto da tela ate o meio
        else if ((c->n == 1 || c->n == 2) && d > 0) d <<= 1;
        if (d < 0) d = -d;
        if (d >= c->r) return FALSE;
        if (d != c->d)                      // a largura muda pouco de uma linha para outra: acerta a de antes em vez de tirar a raiz
        {
            const s16 v = c->rr - mulu(d, d);
            if (c->d < 0 || d - c->d > 2 || c->d - d > 2) { c->w = raiz(v); c->ww = mulu(c->w, c->w); }
            else { while (c->ww > v) { c->ww -= 2 * c->w - 1; c->w--; } while (c->ww + 2 * c->w + 1 <= v) { c->ww += 2 * c->w + 1; c->w++; } }
            c->d = d;
        }
        w = c->w; if (c->n >= 4) w <<= 1;
        if (!w) return FALSE;
        *l = c->x - w; *r = c->x + w; return TRUE;
    }
    if (c->tipo == FORMA_PENDE && y < c->y) y = c->y;
    {
        u8 i, tem = 0; s16 a = 999, b = -999;
        for (i = 0; i < c->n; i++)
        {
            if (y < c->alto[i] || y >= c->baixo[i]) continue;
            const s16 x = c->px[i] + (s16)(muls(c->incl[i], y - c->alto[i]) >> 7);
            if (x < a) a = x;
            if (x > b) b = x;
            tem = 1;
        }
        *l = a; *r = b; return tem;
    }
}
u8 formas_arruma(const FxForma *f, FxConta *c)       // so as que existem, com o que nao muda de linha para linha
{
    u8 q = 0, k, i;
    for (k = 0; k < FX_FORMAS; k++, f++) if (f->tipo)
    {
        u8 px[4], py[4];
        c->tipo = f->tipo; c->n = f->tipo == FORMA_POLI4 ? 4 : 3; q++;
        if (f->tipo == FORMA_CURVA) { c->n = f->p[0]; c->x = f->p[1]; c->y = f->p[2]; c->r = f->p[3] & 127; c->rr = mulu(c->r, c->r); c->d = -9; }
        else if (f->tipo != FORMA_CHEIA)
        {
            for (i = 0; i < c->n; i++) { px[i] = f->p[2 * i]; py[i] = f->p[2 * i + 1]; }
            if (f->tipo == FORMA_PENDE) { const u8 z = py[0] < py[1]; px[2] = px[z]; py[2] = c->y = py[!z]; }       // o canto reto, na altura do ponto mais alto; dali ao alto da tela, uma coluna
            for (i = 0; i < c->n; i++)
            {
                const u8 j = i + 1 < c->n ? i + 1 : 0, s = py[i] <= py[j] ? i : j, z = s == i ? j : i;
                c->px[i] = px[s]; c->alto[i] = py[s]; c->baixo[i] = py[z]; c->incl[i] = py[z] > py[s] ? divs((s32)(px[z] - px[s]) << 7, py[z] - py[s]) : 0;
            }
        }
        c++;
    }
    return q;
}
// Uma fileira inteira entre os mesmos lados do poligono: cada linha e a de cima mais a inclinacao, sem multiplicar de novo. FALSE: um lado comeca ou acaba no meio dela
static bool lados(FxConta *c, u8 g, s16 *x0, s16 *x1)
{
    const s16 y = g << 3; s32 ac[4]; s16 inc[4], px[4]; u8 i, k, n = 0;
    for (i = 0; i < c->n; i++)
    {
        if (c->baixo[i] <= y || c->alto[i] > y + 7) continue;
        if (c->alto[i] > y || c->baixo[i] <= y + 7) return FALSE;
        px[n] = c->px[i]; inc[n] = c->incl[i]; ac[n++] = muls(c->incl[i], y - c->alto[i]);
    }
    for (k = 0; k < 8; k++)
    {
        s16 a = 999, b = -999;
        for (i = 0; i < n; i++) { const s16 x = px[i] + (s16)(ac[i] >> 7); ac[i] += inc[i]; if (x < a) a = x; if (x > b) b = x; }
        x0[k] = a; x1[k] = b;
    }
    return TRUE;
}
static u8 *pega(FxFileira *o, u8 c) { u8 *m = o->m + (c << 3); if (!o->toca[c]) { o->toca[c] = 1; ((u32 *)m)[0] = ((u32 *)m)[1] = 0; } return m; }
bool formas_fileira(FxConta *c, u8 n, bool xor, u8 g, FxFileira *o)      // a fileira g da tela
{
    static const u8 ini[8] = {0xFF, 0x7F, 0x3F, 0x1F, 15, 7, 3, 1}, fim[8] = {0x80, 0xC0, 0xE0, 0xF0, 0xF8, 0xFC, 0xFE, 0xFF};
    bool tem = FALSE; u8 k; u32 *z = (u32 *)o->cheia;
    for (k = 0; k < 16; k++) *z++ = 0;      // cheia[32] e toca[32]
    o->c0 = 32; o->c1 = 0;
    for (; n; n--, c++)
    {
        u8 l[8], r[8], vale = 0, la = 255, lb = 0, ra = 255, rb = 0, i, a; s16 x0, x1, y = g << 3, vx0[8], vx1[8]; const bool reta = (c->tipo == FORMA_POLI3 || c->tipo == FORMA_POLI4) && lados(c, g, vx0, vx1);
        for (i = 0; i < 8; i++, y++)
        {
            l[i] = 255; r[i] = 0;
            if (reta) { x0 = vx0[i]; x1 = vx1[i]; } else if (!linha(c, y, &x0, &x1)) continue;
            if (x1 < 0 || x0 > 255) continue;
            if (x0 < 0) x0 = 0;
            if (x1 > 255) x1 = 255;
            if (x0 > x1) continue;
            l[i] = x0; r[i] = x1; vale++;
            if (x0 < la) la = x0;
            if (x0 > lb) lb = x0;
            if (x1 < ra) ra = x1;
            if (x1 > rb) rb = x1;
        }
        if (!vale) continue;
        tem = TRUE; la >>= 3; lb >>= 3; ra >>= 3; rb >>= 3;
        if (la < o->c0) o->c0 = la;
        if (rb >= o->c1) o->c1 = rb + 1;
        if (vale == 8 && lb < ra)
        {
            u8 *m; const u8 *const lim = o->m + ((lb + 1) << 3), *const lir = o->m + (ra << 3);        // linha a linha: so da beira para dentro
            for (a = la; a <= lb; a++) pega(o, a);
            for (a = ra; a <= rb; a++) pega(o, a);
            if (xor) for (i = 0; i < 8; i++)
            {
                m = o->m + (l[i] & 0xF8) + i; *m ^= ini[l[i] & 7]; for (m += 8; m < lim; m += 8) *m = ~*m;
                m = o->m + (r[i] & 0xF8) + i; *m ^= fim[r[i] & 7]; for (m -= 8; m >= lir; m -= 8) *m = ~*m;
            }
            else for (i = 0; i < 8; i++)
            {
                m = o->m + (l[i] & 0xF8) + i; *m |= ini[l[i] & 7]; for (m += 8; m < lim; m += 8) *m = 0xFF;
                m = o->m + (r[i] & 0xF8) + i; *m |= fim[r[i] & 7]; for (m -= 8; m >= lir; m -= 8) *m = 0xFF;
            }
            for (a = lb + 1; a < ra; a++) if (xor) o->cheia[a] ^= 1; else o->cheia[a] = 1;
        }
        else                                // estreita: linha a linha, so nas celulas que ela toca
        {
            u8 *m = o->m;
            for (a = la; a <= rb; a++) pega(o, a);
            for (i = 0; i < 8; i++, m++)
            {
                const u8 e = l[i] & 0xF8, d = r[i] & 0xF8; u8 b = ini[l[i] & 7]; u8 *w = m + e;
                if (l[i] > r[i]) continue;
                for (a = e; a != d; a += 8, w += 8, b = 0xFF) if (xor) *w ^= b; else *w |= b;
                b &= fim[r[i] & 7]; if (xor) *w ^= b; else *w |= b;
            }
        }
    }
    return tem;
}

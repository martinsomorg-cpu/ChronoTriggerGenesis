// tamanho:
#pragma GCC optimize ("Os", "no-tree-loop-distribute-patterns")
// A musica volta do ponto em que parou, como no original (Spc_SaveSong e Spc_RestoreSong: a ordem 14, da luta e da musica curta, guarda a que tocava; pedir a mesma de novo continua dali, com o
// volume subindo). O motor XGM2 so sabe comecar do zero: aqui o 68000 le a partitura inteira ate aquele quadro, sem tocar, e poe no Z80 o que o motor teria na memoria (fita ja aberta, posicao, estado
// do chip). Nada fica guardado alem do numero da musica e do quadro. Formato da partitura: SGDK bin/xgm2.txt; pedacos e fichas de timbre: ferramentas/som_banco.py (empacota2).
#include <genesis.h>
#include "motor_som.h"
#include "motor_mono.h"
#include "retoma.h"

#define Z80RAM ((vu8 *)0xA00000)
#define VARS 0x110
#define ANDA 96
typedef struct { const u8 *z; const u8 *p; u8 *w; u16 espera, casa; u32 fita[(256 + ANDA + 40) / 4]; } Fita;      // a fita aberta em linha reta: pelo menos os ultimos 256 bytes (as distancias chegam ate eles; um bloco tem ate 255); quando enche, anda ANDA para tras (um pedaco abre no maximo 38)
typedef struct { u8 inst[6][32], tecla[8]; u16 freq[8], freq3[4]; u8 lfo, dac; } Chip;            // inst: 30, 40, 50, 60, 70, 80 e 90 (4 de cada), B0 e B4. tecla e freq: canal 0 a 2 e 4 a 6

static void bloco(Fita *f, const u8 *timbres)      // um bloco da partitura (ate 255 bytes abertos): LLLMMMMM, soltos, distancia; 02 = ficha de timbre; 00 = fim
{
    const u8 *z = f->z; u8 *w = f->w; u8 h; u16 l;
    f->p = w;
    while ((h = *z++))
    {
        if (w > (u8 *)f->fita + 256 + ANDA)
        {
            u32 *d = f->fita; const u32 *q = d + ANDA / 4;
            for (l = (256 + 40) / 4; l; l--) *d++ = *q++;
            w -= ANDA; f->p -= ANDA; f->casa += ANDA;
        }
        if (h == 2)
        {
            const u8 lo = *z++, hi = *z++; const u8 *t = timbres + ((u32)(lo & 31) << 15) + (((hi & 0x7F) << 8) | (lo & 0xE0));
            for (l = 30; l; l--) *w++ = *t++;
            continue;
        }
        for (l = h >> 5; l; l--) *w++ = *z++;
        l = h & 31;
        if (l > 1) { const u8 d = *z++; const u8 *q = w - (d ? 256 - d : 256); do *w++ = *q++; while (--l); }
    }
    f->z = z; f->w = w;
}

static const u8 CANAL[8] = {0, 1, 2, 0, 3, 4, 5, 0};
#define N4(c) c * 32 + 4
static const u8 TL[32] = {N4(0), N4(1), N4(2), 0, N4(0) + 1, N4(1) + 1, N4(2) + 1, 0, N4(0) + 2, N4(1) + 2, N4(2) + 2, 0, N4(0) + 3, N4(1) + 3, N4(2) + 3, 0,
    N4(3), N4(4), N4(5), 0, N4(3) + 1, N4(4) + 1, N4(5) + 1, 0, N4(3) + 2, N4(4) + 2, N4(5) + 2, 0, N4(3) + 3, N4(4) + 3, N4(5) + 3, 0};       // canal e operador -> casa em inst

static void le_fm(Fita *f, Chip *c, u16 n, const u8 *timbres)
{
    const u8 *p = f->p; u8 *const inst = c->inst[0]; u16 espera = f->espera;
    while (n)
    {
        bool segue = TRUE;
        if (espera) { if (espera >= n) { espera -= n; break; } n -= espera; }
        espera = 0;
        if (p == f->w) { bloco(f, timbres); p = f->p; }
        while (segue)
        {
            const u16 b = *p++, x = b & 15; u16 y; u8 *d; u16 *q;
            switch (b >> 4)
            {
                case 13: segue = FALSE; // fall through
                case 12: y = *p++; d = inst + TL[y & 1 ? x + 16 : x]; if (y & 2) *d -= (y >> 2) + 1; else *d += (y >> 2) + 1; break;
                case 0: espera = x == 15 ? 15 + *p++ : x; segue = FALSE; break;
                case 1: p++; break;
                case 2: d = c->inst[CANAL[x]]; for (y = 30; y; y--) *d++ = *p++; break;
                case 8: segue = FALSE; // fall through
                case 3: y = *p++; if (x & 8) q = &c->freq3[x & 3]; else { q = &c->freq[x]; if (y & 0x80) c->tecla[x] = 15; else if (y & 0x40) c->tecla[x] = 0; } *q = y << 8 | *p++; break;
                case 4: c->tecla[x & 7] = x & 8 ? 15 : 0; break;
                case 5: c->tecla[x & 7] = x & 8 ? 0 : 15; break;
                case 6: case 7: d = &c->inst[(x & 3) + (b & 0x10 ? 3 : 0)][29]; *d = (*d & 0x3F) | (x & 12) << 4; break;
                case 9: y = *p++; inst[TL[y & 1 ? x + 16 : x]] = y >> 1; break;
                case 11: segue = FALSE; // fall through
                case 10: q = x & 8 ? &c->freq3[x & 3] : &c->freq[x]; y = *p++; if (y & 1) *q -= (y >> 1) + 1; else *q += (y >> 1) + 1; break;
                case 14:
                    for (y = (x & 7) + 1; y; y--)
                    {
                        const u8 reg = *p++, v = *p++; d = c->inst[(reg & 3) + (x & 8 ? 3 : 0)];
                        if (reg < 0xA0) d[((reg >> 4) - 3) * 4 + (reg >> 2 & 3)] = v; else if (reg >= 0xB0) d[reg >= 0xB4 ? 29 : 28] = v;
                    }
                    break;
                default:
                    if (!x) segue = FALSE;
                    else if (x == 8) { y = *p++; c->tecla[y & 7] = y >> 4; }
                    else if (x == 9) c->lfo = *p++;
                    else if (x == 12) c->dac = 0x80;
                    else if (x == 13) c->dac = 0;
                    else if (x == 15) { p += 3; segue = FALSE; }      // o fim: quem chama nao passa dele
            }
        }
        n--;
    }
    f->p = p; f->espera = espera;
    if (p == f->w) bloco(f, timbres);          // o motor abre o bloco seguinte logo depois de acabar um
}

static void le_psg(Fita *f, u16 *tom, u8 *vol, u16 n, const u8 *timbres)
{
    const u8 *p = f->p; u16 espera = f->espera;
    while (n)
    {
        bool segue = TRUE;
        if (espera) { if (espera >= n) { espera -= n; break; } n -= espera; }
        espera = 0;
        if (p == f->w) { bloco(f, timbres); p = f->p; }
        while (segue)
        {
            const u8 b = *p++, x = b & 15, a = b >> 4; u8 y;
            if (!a) { if (x == 14) espera = 14 + *p++; else if (x == 15) p += 3; else espera = x; segue = FALSE; }
            else if (a == 1) { y = *p++; tom[y >> 5 & 3] = (tom[y >> 5 & 3] & 0x3F0) | (y & 15); if (x & 1) segue = FALSE; }
            else if (a < 4) { y = *p++; tom[x >> 2] = (x & 3) << 8 | y; if (a == 3) segue = FALSE; }
            else if (a < 8) { if (x & 4) tom[a - 4] -= (x & 3) + 1; else tom[a - 4] += (x & 3) + 1; if (x & 8) segue = FALSE; }
            else if (a < 12) vol[a - 8] = x;
            else { if (x & 4) vol[a - 12] -= (x & 3) + 1; else vol[a - 12] += (x & 3) + 1; if (x & 8) segue = FALSE; }
        }
        n--;
    }
    f->p = p; f->espera = espera;
    if (p == f->w) bloco(f, timbres);          // o motor abre o bloco seguinte logo depois de acabar um
}

static void espera_motor(void) { while (TRUE) { Z80_requestBus(TRUE); if (!(Z80RAM[VARS + 0x50] & 7)) return; Z80_releaseBus(); waitSubTick(1); } }

u32 retoma_quadro(void)
{
    u32 q; espera_motor(); q = Z80RAM[VARS + 0x55] | Z80RAM[VARS + 0x56] << 8 | (u32)Z80RAM[VARS + 0x57] << 16; Z80_releaseBus(); return q;
}

typedef struct { u32 z; u16 espera; u8 r, w, anel[256]; } Fim;      // onde uma fita ficou
typedef struct { Fita f; Fim psg; Chip c; u16 tom[4]; u8 vol[4]; u16 n, falta; u8 passo; } Conta;      // passo 0: fita das ondas quadradas; 1: a do chip; 2: pronta. Posicoes contadas do comeco da partitura
static Conta *conta;                      // memoria emprestada so entre a musica parar e voltar
static u32 fita_fm(const u8 *p) { return 0x100 + ((u32)(p[2] | p[3] << 8) << 8); }
static u32 fita_psg(const u8 *p) { return fita_fm(p) + ((u32)(p[4] | p[5] << 8) << 8); }
static void fita_inicia(Fita *f, u32 z) { f->z = (const u8 *)z; f->espera = 0; f->casa = 0; f->p = f->w = (u8 *)f->fita + 256; }
static u8 casa_w(const Fita *f) { return f->w - (u8 *)f->fita + f->casa; }       // casa no anel do motor = casa na fita aberta, sem os 256
static void poe_fita(u32 z, u16 espera, u8 r, u8 w, const u8 *ultimos, u32 inicio, u16 var, u16 anel)
{
    vu8 *p = Z80RAM + var; u16 i;
    p[0] = inicio >> 8; p[1] = inicio >> 16; p[2] = z; p[3] = z >> 8; p[4] = z >> 16; p[6] = r; p[7] = w; p[8] = espera; p[9] = espera >> 8;
    p = Z80RAM + anel; for (i = 0; i < 256; i++) p[(u8)(w + i)] = ultimos[i];
}

static void conta_inicia(Conta *k, u16 n)
{
    memset(k, 0, sizeof *k); k->n = k->falta = n; k->vol[0] = k->vol[1] = k->vol[2] = k->vol[3] = 15; k->passo = 3;
}
static void conta_anda(Conta *k, const u8 *partitura, const u8 *timbres, u16 n)       // ate n quadros de uma das fitas
{
    if (k->passo == 3) { fita_inicia(&k->f, fita_psg(partitura)); k->passo = 0; }
    if (n > k->falta) n = k->falta;
    k->f.z += (u32)partitura;
    if (k->passo) le_fm(&k->f, &k->c, n, timbres); else le_psg(&k->f, k->tom, k->vol, n, timbres);
    k->f.z -= (u32)partitura; k->falta -= n;
    if (k->falta) return;
    if (!k->passo)
    {
        Fim *e = &k->psg; e->z = (u32)k->f.z; e->espera = k->f.espera; e->w = casa_w(&k->f); e->r = e->w - (u8)(k->f.w - k->f.p); memcpy(e->anel, k->f.w - 256, 256);
        fita_inicia(&k->f, fita_fm(partitura)); k->falta = k->n; k->passo = 1;
    }
    else k->passo = 2;
}
void retoma_solta(void) { if (conta) MEM_free(conta); conta = NULL; }
bool retoma_comeca(u16 n)                 // FALSE = sem memoria: a conta sai inteira na hora de voltar
{
    if (conta) { if (conta->n == n) return TRUE; retoma_solta(); }
    if (MEM_getLargestFreeBlock() < sizeof(Conta) + 16) return FALSE;
    conta = MEM_alloc(sizeof(Conta)); if (!conta) return FALSE;
    conta_inicia(conta, n); return TRUE;
}
bool retoma_falta(void) { return conta && conta->passo != 2; }
void retoma_anda(const u8 *partitura, const u8 *timbres, u16 n) { conta_anda(conta, partitura, timbres, n); }

static void NO_INLINE poe(Conta *k, const u8 *partitura, const u8 *timbres);
static void NO_INLINE poe_da_pilha(const u8 *partitura, u16 n, const u8 *timbres) { Conta k; conta_inicia(&k, n); poe(&k, partitura, timbres); }
// A musica ja esta carregada (tabela de sons no Z80) e parada. partitura = o arquivo dela; n = quantos quadros ja tocaram
void retoma_poe(const u8 *partitura, u16 n, const u8 *timbres)
{
    if (conta && conta->n == n) poe(conta, partitura, timbres); else poe_da_pilha(partitura, n, timbres);
    retoma_solta();
}
static void NO_INLINE poe(Conta *k_, const u8 *partitura, const u8 *timbres)
{
    static const u8 solta[8] = {8, 8, 8, 8, 12, 14, 14, 15};      // operadores que soam em cada algoritmo, na ordem dos registros (S1 S3 S2 S4)
    const u32 fm = (u32)partitura + fita_fm(partitura), psg = (u32)partitura + fita_psg(partitura); const u16 n = k_->n; u16 i, k;
    #define c k_->c
    #define tom k_->tom
    #define vol k_->vol
    while (k_->passo != 2) conta_anda(k_, partitura, timbres, 0xFFFF);
    espera_motor(); Z80RAM[VARS + 0x59] = c.dac;
    poe_fita((u32)k_->f.z + (u32)partitura, k_->f.espera, casa_w(&k_->f) - (u8)(k_->f.w - k_->f.p), casa_w(&k_->f), k_->f.w - 256, fm, VARS + 0x5C, 0x1A00);
    poe_fita(k_->psg.z + (u32)partitura, k_->psg.espera, k_->psg.r, k_->psg.w, k_->psg.anel, psg, VARS + 0x66, 0x1B00);
    {
        vu8 *v = Z80RAM + VARS;
        v[0x52] = 255; v[0x53] = v[0x54] = 0; v[0x55] = n; v[0x56] = n >> 8; v[0x57] = 0; v[0x58] = 0;
        for (i = 0; i < 4; i++) { v[0x70 + 2 * i] = tom[i]; v[0x71 + 2 * i] = tom[i] >> 8; v[0x78 + i] = vol[i]; v[8 + 2 * i] = c.freq3[i]; v[9 + 2 * i] = c.freq3[i] >> 8; }
        for (i = 0; i < 6; i++)
        {
            const u16 ch = i % 3; const u8 *t = c.inst[i], alg = t[28] & 7, som = solta[alg]; vu8 *e = v + (i > 2 ? 0x80 : 0);
            e[2 * ch] = c.freq[i > 2 ? i + 1 : i]; e[2 * ch + 1] = c.freq[i > 2 ? i + 1 : i] >> 8; e[0x10 + ch] = alg; e[0x14 + ch] = t[29];
            YM2612_writeReg(0, 0x28, ch + (i > 2 ? 4 : 0));
            for (k = 0; k < 28; k++) YM2612_writeReg(i / 3, 0x30 + 4 * k + ch, k >= 4 && k < 8 && som >> (k & 3) & 1 ? 0x7F : t[k]);
            for (k = 0; k < 4; k++) { e[0x18 + 4 * k + ch] = t[4 + k]; e[0x28 + 4 * k + ch] = t[20 + k]; }
            YM2612_writeReg(i / 3, 0xB0 + ch, t[28]); YM2612_writeReg(i / 3, 0xB4 + ch, t[29] | Z80RAM[MOTOR_MONO1]);
            YM2612_writeReg(i / 3, 0xA4 + ch, c.freq[i > 2 ? i + 1 : i] >> 8 & 0x3F); YM2612_writeReg(i / 3, 0xA0 + ch, c.freq[i > 2 ? i + 1 : i]);
        }
        for (i = 0; i < 3; i++) { YM2612_writeReg(0, 0xAC + i, c.freq3[i] >> 8 & 0x3F); YM2612_writeReg(0, 0xA8 + i, c.freq3[i]); }
        YM2612_writeReg(0, 0x22, c.lfo);
        for (i = 0; i < 6; i++) if (c.tecla[i > 2 ? i + 1 : i]) YM2612_writeReg(0, 0x28, c.tecla[i > 2 ? i + 1 : i] << 4 | (i % 3 + (i > 2 ? 4 : 0)));
        YM2612_write(0, 0x2A);
        for (i = 0; i < 4; i++) { if (i < 3) PSG_setTone(i, tom[i]); else PSG_write(0xE0 | (tom[3] & 7)); PSG_setEnvelope(i, vol[i] > 8 ? 15 : vol[i] + 6); }      // ate a partitura mexer nele de novo, fica no meio da subida
    }
    Z80RAM[0x102] |= 0x10;                    // tocando (a ordem de continuar do XGM2 saiu do motor para abrir espaco)
    Z80_releaseBus();
}

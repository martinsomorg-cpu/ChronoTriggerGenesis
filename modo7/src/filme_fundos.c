// Partes dos filmes sem o motor de giro: lua com nuvens, campo de estrelas, Terra com creditos. Todas a 60 quadros por segundo.
#include "bancada.h"
#include "filme.h"
#include "m7_estrelas.h"
typedef struct { const u8 *tex; const Trecho *esc, *desce, *ha, *hb; u16 muda; s16 x[2], y[2], ha0, hb0; } ParteLua;
typedef struct { const u16 *mapa; const Trecho *rola; u16 creditos, fim; } ParteTerra;
typedef struct { u16 t; s8 z, x, y, nada; } Vento;
extern void filme_fileira(const u8 *tex, const u16 *cols, u8 *dest, u16 n); extern const u8 casco_estrela[64];
#define LADO 11                          // a lua cabe em 11 x 11 blocos
static void sobe_mapa(u16 bloco, u16 cx, u16 cy, bool some)
{
    u16 m[LADO], x, y; for (y = 0; y < LADO; y++) { for (x = 0; x < LADO; x++) m[x] = some ? 0 : bloco + y * LADO + x; { vu32 *ctrl = (vu32 *)0xC00004; vu16 *d = (vu16 *)0xC00000; *ctrl = VDP_WRITE_VRAM_ADDR((u32)(0xE000 + ((cy + y) & 31) * 128 + cx * 2)); for (x = 0; x < LADO; x++) *d = m[x]; } }
}
static void lua(const void *p, u16 ini, u16 ate)
{
    const ParteLua *z = p; const Trecho *e = z->esc, *d = z->desce, *ha = z->ha, *hb = z->hb; u8 *b = giro_memoria(); s16 (*rol)[2] = (void *)(b + 8192); u16 *cols = (void *)(b + 9216); u16 linha = 0, fase = 0, tela = 0, pronta = 0, i, y; s16 esc = 0, feita = -1, cx = 0, cy = 0, v = 0, y0 = 0, cheias = 28; bool vivo = TRUE;
    VDP_setHilightShadow(FALSE); memset(rol, 0, 896); DMA_doVRamFill(0xE000, 0x1000, 0, 1); DMA_waitCompletion(); DMA_doVRamFill(0xC000, 0x1000, 0, 1); DMA_waitCompletion(); VDP_setAutoInc(2);
    while (vivo && !bancada_sai()) {
        u16 t = filme_relogio() - ini, k = t >= z->muda; s16 qe = filme_valor(&e, t), desce = filme_valor(&d, t), a = 0, bb = 0, corte;
        if (k) { a = z->ha0 + filme_valor(&ha, t); bb = z->hb0 + filme_valor(&hb, t); }
        if (!linha && !pronta && (qe != feita || k != fase)) {   // desenha a lua num tamanho novo: 22 fileiras por quadro
            esc = qe; fase = k; feita = qe; cx = ((z->x[k] - 44 + 4) >> 3); cy = (z->y[k] - 1 - 44 + 4) >> 3; linha = 1; v = z->y[k] - 1 - cy * 8; { s16 u0 = z->x[k] - cx * 8; for (i = 0; i < 88; i++) { s16 u = 40 + (s16)(((s32)((s16)i - u0) * esc) >> 8); cols[i] = u >= 0 && u < 80 ? u : 80; } }
        }
        if (linha) {
            for (i = 0; i < 22 && linha <= 88; i++, linha++) { y = linha - 1; y0 = 40 + (s16)(((s32)((s16)y - v) * esc) >> 8); if (y0 >= 0 && y0 < 80) filme_fileira(z->tex + y0 * 88, cols, b + (y >> 3) * (LADO * 32) + ((y & 7) << 2), LADO); else for (y0 = 0; y0 < LADO; y0++) *(u32 *)(b + (y >> 3) * (LADO * 32) + ((y & 7) << 2) + y0 * 32) = 0; }
            if (linha > 88) { linha = 0; pronta = 1; }
        }
        corte = 156 + desce; if (corte > 224) corte = 224; for (y = 0; y < 224; y++) { rol[y][0] = -a; rol[y][1] = (s16)y < corte ? 0 : -bb; }
        vivo = filme_quadro(ate); VDP_setVerticalScroll(BG_A, -1 - desce); VDP_setVerticalScroll(BG_B, -1 - desce); filme_intervalo(pronta ? 0 : 30);
        const u16 vc = *(vu8 *)0xC00008;       // a troca do mapa da lua precisa de umas 16 linhas: no clarear, com muitas cores no mesmo intervalo, espera o seguinte (saia so um risco da lua por um quadro)
        if (pronta == 1 || (pronta && vc >= 0xE0 && vc < 0xEE)) { u16 n = LADO * LADO * 8; DMA_doDma(DMA_VRAM, b + (pronta - 1) * n * 2, (1 + tela * 121) * 32 + (pronta - 1) * n * 2, n, 2); if (++pronta == 3) { static u16 ax, ay; pronta = 0; if (ax != (u16)cx || ay != (u16)cy) sobe_mapa(0, ax, ay, TRUE); ax = cx; ay = cy; sobe_mapa(1 + tela * 121, cx, cy, FALSE); tela ^= 1; } }
        else DMA_doDma(DMA_VRAM, rol, 0xD400, 448, 2);
        if (cheias && (cheias - 1) * 8 - 1 + desce >= 224) {         // a fileira que acabou de sair por baixo voltaria por cima: apaga, uma vez so
            vu32 *ctrl = (vu32 *)0xC00004; cheias--; *ctrl = VDP_WRITE_VRAM_ADDR((u32)(0xC000 + cheias * 128)); for (y = 0; y < 32; y++) *(vu32 *)0xC00000 = 0; *ctrl = VDP_WRITE_VRAM_ADDR((u32)(0xE000 + cheias * 128)); for (y = 0; y < 32; y++) *(vu32 *)0xC00000 = 0;
        }
        filme_solta();
    }
}
static void estrelas_(const void *p, u16 ini, u16 ate)
{
    const Vento *q = p; s16 vz = 0, vx = 0, vy = 0; u16 y, x, k = 0; bool vivo = TRUE; u16 *b = (void *)giro_memoria();
    memset(b, 0, 896); DMA_doDma(DMA_VRAM, b, 0xD400, 448, 2); VDP_setVerticalScroll(BG_A, 0); VDP_setVerticalScroll(BG_B, 0); DMA_doVRamFill(0xC000, 0x1000, 0, 1); DMA_waitCompletion(); VDP_setAutoInc(2); estrelas_liga(64, casco_estrela);
    for (y = 0; y < 28; y++) { for (x = 0; x < 32; x++) b[x] = 64 + y * 32 + x; DMA_doDma(DMA_VRAM, b, 0xE000 + y * 128, 32, 2); }
    while (vivo && !bancada_sai()) {
        u16 t = filme_relogio() - ini; while (q->t <= t) { vz = q->z; vx = q->x; vy = q->y; q++; }
        k ^= 64; estrelas_anda(k, k + 64, vz * 2, vx * 2, vy * 2); vivo = filme_quadro(ate); filme_intervalo(30); filme_solta();
    }
}
static const struct { u8 linha, claro; } degrau[] = { { 8, 3 }, { 12, 5 }, { 16, 8 }, { 200, 6 }, { 204, 4 }, { 208, 2 }, { 213, 0 } };      // as letras acendem no alto e apagam embaixo
#define COR3 (0xC0000000 | ((u32)(48 + 13) * 2 << 16))
#define LE3 (0x00000020 | ((u32)(48 + 13) * 2 << 16))
void terra_letras(u16 k, u16 fim, const u16 *c)      // tres cores das letras (13 a 15 da paleta 3), trocadas no meio da tela
{
    vu32 *ctrl = (vu32 *)0xC00004; vu16 *d = (vu16 *)0xC00000; u16 i;
    for (; k < fim; k++) {
        u16 f = degrau[k].claro, n[3]; for (i = 0; i < 3; i++) n[i] = f == 8 ? c[i] : ((c[i] >> 9 & 7) * f >> 3) << 9 | ((c[i] >> 5 & 7) * f >> 3) << 5 | ((c[i] >> 1 & 7) * f >> 3) << 1;
        while ((*(vu16 *)0xC00008 >> 8) < degrau[k].linha);
        SYS_disableInts(); *ctrl = COR3; for (i = 0; i < 3; i++) *d = n[i]; SYS_enableInts();
    }
}
static void terra(const void *p, u16 ini, u16 ate)
{
    const ParteTerra *z = p; const Trecho *r = z->rola; u16 y; bool vivo = TRUE; u16 *b = (void *)giro_memoria(); const bool corte = filme_corte; filme_corte = FALSE;
    VDP_setAutoInc(2); memset(b, 0, 896); if (!corte) { SYS_disableInts(); while (*(vu16 *)0xC00004 & 8); while (!(*(vu16 *)0xC00004 & 8)); filme_intervalo(0); }      // vindo do giro a tela ja esta apagada desde a linha 188: primeiro o mapa, e as cores no intervalo (pela linha: com a tela apagada o bit do intervalo fica sempre ligado)
    { const u32 *m = (const u32 *)z->mapa; vu32 *const v = (vu32 *)0xC00000; for (y = 0; y < 28; y++) { u16 x; v[1] = VDP_WRITE_VRAM_ADDR((u32)(0xE000 + y * 128)); for (x = 4; x; x--) { *v = *m++; *v = *m++; *v = *m++; *v = *m++; } } }      // na mao: 28 DMA pequenos gastavam mais em preparo do que em copia
    DMA_doDma(DMA_VRAM, b, 0xD400, 448, 2); VDP_setVerticalScroll(BG_B, 0);
    if (corte) { while (*(vu8 *)0xC00008 < 225); SYS_disableInts(); filme_intervalo(0); VDP_setEnable(TRUE); }
    SYS_enableInts();
    while (vivo && !bancada_sai()) {
        static u16 c[3]; u16 t = filme_relogio() - ini, i; vu32 *ctrl = (vu32 *)0xC00004; vu16 *d = (vu16 *)0xC00000; s16 v = filme_valor(&r, t); bool cred = t >= z->creditos && t < z->fim;
        vivo = filme_quadro(ate); VDP_setVerticalScroll(BG_A, v);
        if (t <= z->creditos) c[0] = c[1] = c[2] = 0; else if (cred) { *ctrl = COR3; for (i = 0; i < 3; i++) *d = c[i]; }       // devolve as cores antes das trocas do roteiro de cores
        filme_intervalo(40); if (cred) { *ctrl = LE3; for (i = 0; i < 3; i++) c[i] = *d; *ctrl = COR3; for (i = 0; i < 3; i++) *d = 0; }
        filme_solta();
        if (cred) terra_letras(0, sizeof degrau / 2, c);
    }
}
extern FilmeParte quadro, omen, fim2d;          // src/filme_telas.c
FilmeParte *const filme_parte[] = { 0, lua, estrelas_, terra, quadro, omen, fim2d };

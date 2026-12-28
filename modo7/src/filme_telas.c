// Telas especiais fora do modo 7, como partes de filme a 60 quadros por segundo: imagem parada (FF 07 e FF 61), Black Omen (FF 23), estrelas com creditos e The End (FF 2D). Dados de ferramentas/filme_telas.py.
#include "bancada.h"
#include "filme.h"
#include "m7_estrelas.h"
#define CTRL (*(vu32 *)0xC00004)
#define CMD (*(vu16 *)0xC00004)
#define DADOS (*(vu16 *)0xC00000)
#define LINHA (*(vu16 *)0xC00008 >> 8)
extern const u8 casco_estrela[64];
typedef struct { u16 espera, mapa[28 * 32]; } ParteQuadro;
void quadro(const void *p, u16 ini, u16 ate)
{
    const ParteQuadro *z = p; u16 y; bool vivo = TRUE; for (y = 0; y < 28; y++) DMA_doDma(DMA_VRAM, (void *)(z->mapa + y * 32), 0xE000 + y * 128, 32, 2);
    VDP_setVerticalScroll(BG_B, 0); VDP_setVerticalScroll(BG_A, 0); VDP_setHilightShadow(z->espera);         // FF 07: a metade escura da Terra usa o modo sombra
    while (vivo && !bancada_sai()) { vivo = filme_quadro(ate); filme_intervalo(200); filme_solta(); }
    if (z->espera && !vivo) {                                    // FF 07: fica na tela ate um botao; apaga em 120 quadros e quem chamou reinicia o jogo, como no SNES
        while (JOY_readJoypad(JOY_1)) SYS_doVBlankProcess();
        while (!JOY_readJoypad(JOY_1)) SYS_doVBlankProcess();
        PAL_fadeOut(0, 63, 120, FALSE);
    }
    VDP_setHilightShadow(FALSE);
}
// ---- Black Omen. O SNES (modo 2) mostra em cada coluna de 8 pontos outra coluna do palacio e empurra linhas alternadas: o plano A faz igual, coluna a coluna e linha a linha
typedef struct { u16 t, s, g; } Onda;                            // de t em diante: tamanho da onda; g = onde a tabela estava
typedef struct { const u16 *mapas, *fundo; s16 desce; u16 par; const Onda *onda; const u16 *conj, *nuvens; u16 clareia, junta; } ParteOmen;
void omen(const void *p, u16 ini, u16 ate)
{
    const ParteOmen *z = p; const Onda *o = z->onda; const u16 *cj = z->conj, *na[32]; u16 i, linhas_de[2] = { 99, 99 }, *b = (void *)giro_memoria(); bool vivo = TRUE;
    VDP_setPlaneSize(32, 64, FALSE); DMA_doVRamFill(0xC000, 0x1000, 0, 1); DMA_waitCompletion(); VDP_setAutoInc(2); memset(b, 0, 896); DMA_doDma(DMA_VRAM, b, 0xD400, 448, 2); DMA_doDma(DMA_VRAM, b, 0xD800, 448, 2);
    for (i = 0; i < 47; i++) DMA_doDma(DMA_VRAM, (void *)(z->fundo + i * 32), 0xE000 + i * 64, 32, 2);
    for (i = 0; i < 32; i++) na[i] = 0;
    CMD = 0x8024;                                                // as 8 colunas da esquerda ficam pretas, como a janela do SNES
    while (vivo && !bancada_sai()) {
        const u16 t = filme_relogio() - ini, k = (t + z->par) & 1; const u16 *m; s16 s; u16 g, *w = b + 448;               // w: os envios das colunas que mudam, prontos antes do intervalo (pela rotina do SGDK 31 colunas passavam da linha 70)
        while (o[1].t <= t) o++;
        while (cj[2] <= t) cj += 2;
        s = o->s; g = (o->g + s * (t - o->t + 1)) >> 3; m = z->mapas + cj[1] * (32 * 18);
        for (i = 1; i < 32; i++) {                               // a coluna que cada coluna mostra: a tabela sobe de -7s a 8s e desce de volta
            const u16 j = (i - 1 + g) & 31; const s16 v = j < 16 ? (s16)(j - 7) * s : (s16)(23 - j) * s; const u16 *q = m + (((i + (v >> 3)) & 31) * 18);
            if (q != na[i]) { u32 f = (u32)q; na[i] = q; if ((f & 0x1FFFF) > 0x20000 - 36) { memcpy(b + 448 + 160, q, 36); f = (u32)(b + 448 + 160); } f >>= 1; *w++ = 0x9500 | (f & 255); *w++ = 0x9600 | (f >> 8 & 255); *w++ = 0x9700 | (f >> 16 & 127); *w++ = 0x4000 | (10 * 64 + i * 2); *w++ = 0x83; }
        }
        if (linhas_de[k] != s) for (i = 0; i < 224; i++) { b[i * 2] = ((i ^ k) & 1) ? 0 : -s; b[i * 2 + 1] = 0; }
        vivo = filme_quadro(ate);
        CMD = 0x8D00 | (k ? 0xD800 >> 10 : 0xD400 >> 10); CTRL = 0x40000010; DADOS = 0; DADOS = 1;
        if (linhas_de[k] != s) { linhas_de[k] = s; DMA_doDma(DMA_VRAM, b, k ? 0xD800 : 0xD400, 448, 2); }
        { const u16 *q = b + 448; CMD = 0x8F40; CMD = 0x9400; while (q < w) { CMD = 0x9300 | 18; CMD = *q++; CMD = *q++; CMD = *q++; CMD = *q++; CMD = *q++; } CMD = 0x8F02; }
        if (t > z->clareia && t <= z->junta + 1) { const u16 *c = z->nuvens; CMD = 0x8F02; CTRL = 0xC0020000; for (i = 0; i < 15; i++) DADOS = *c++; }
        filme_intervalo(200); filme_solta();
        { const u16 v = ((z->desce - (s16)t) >> 2) + 41; while (LINHA < 60 || LINHA > 223); SYS_disableInts(); while (LINHA < 69); while (!(CMD & 4)); CTRL = 0x40020010; DADOS = v; SYS_enableInts();         // dali para baixo o fundo sao as nuvens
          if (t >= z->clareia && t < z->junta) {                 // o clarao da linha 120 em diante: 3 cores por linha, no intervalo dela
            const u16 *c = z->nuvens + 15 + (t - z->clareia) * 15; while (LINHA < 108); SYS_disableInts(); while (LINHA < 114); CTRL = 0xC0020000;
            for (i = 0; i < 5; i++) { while (CMD & 4); while (!(CMD & 4)); DADOS = *c++; DADOS = *c++; DADOS = *c++; } SYS_enableInts();
          } }
    }
    CMD = 0x8004; CMD = 0x8D00 | (0xD400 >> 10); VDP_setPlaneSize(64, 32, FALSE);
}
// ---- estrelas, creditos corridos e The End
typedef struct { u16 t; s8 z, x, y, nada; } Vento;
typedef struct { const Vento *vento; const Trecho *rola; u16 creditos, fim; } ParteFim;
extern void terra_letras(u16 de, u16 ate, const u16 *c);
#define COR3 (0xC0000000 | ((u32)(48 + 13) * 2 << 16))
#define LE3 (0x00000020 | ((u32)(48 + 13) * 2 << 16))
static s16 sorte_vento(u16 *espera) { *espera = (random() & 0x3FF) + 1; return (s16)(random() & 7) - 4; }      // a regra do SNES: de -4 a 3, por 1 a 1024 quadros
void fim2d(const void *p, u16 ini, u16 ate)
{
    const ParteFim *z = p; const Vento *q = z->vento; const Trecho *r = z->rola; s16 v[3] = { 0, 0, 0 }; s16 sobe = 0; u16 y, x, k = 0, solto[3], c[3] = { 0, 0, 0 }, *b = (void *)giro_memoria(); bool livre = FALSE;
    memset(b, 0, 896); DMA_doDma(DMA_VRAM, b, 0xD400, 448, 2); VDP_setVerticalScroll(BG_B, 0); estrelas_liga(64, casco_estrela);
    for (y = 0; y < 28; y++) { for (x = 0; x < 32; x++) b[x] = 64 + y * 32 + x; DMA_doDma(DMA_VRAM, b, 0xE000 + y * 128, 32, 2); }
    while (!bancada_sai()) {
        const u16 t = filme_relogio() - ini; const bool cred = t >= z->creditos && t < z->fim;
        if (!livre) { while (q->t <= t) { v[0] = q->z; v[1] = q->x; v[2] = q->y; q++; } if (!filme_quadro(ate)) { if (!filme_segura) { SYS_enableInts(); return; } livre = TRUE; for (x = 0; x < 3; x++) sorte_vento(solto + x); } }
        else { for (x = 0; x < 3; x++) if (!--solto[x]) v[x] = sorte_vento(solto + x); if (!v[0] && !v[1] && !v[2]) v[0] = 1; SYS_disableInts(); while (CMD & 8); while (!(CMD & 8)); }      // depois da gravacao o vento segue a regra, ate desligar
        if (!livre) sobe = filme_valor(&r, t); VDP_setVerticalScroll(BG_A, sobe);
        if (!livre) { if (t > z->creditos && (cred || c[0])) { CTRL = COR3; for (x = 0; x < 3; x++) DADOS = c[x]; if (!cred) c[0] = 0; } filme_intervalo(200); if (cred) { CTRL = LE3; for (x = 0; x < 3; x++) c[x] = DADOS; CTRL = COR3; for (x = 0; x < 3; x++) DADOS = 0; } }
        filme_solta(); if (cred) terra_letras(0, 3, c);
        k ^= 64; estrelas_anda(k, k + 64, v[0] * 2, v[1] * 2, v[2] * 2);
        if (cred) terra_letras(3, 7, c);
    }
}

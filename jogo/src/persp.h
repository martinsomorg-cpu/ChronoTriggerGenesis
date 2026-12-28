#ifndef PERSP_H
#define PERSP_H
typedef struct {s16 rola[2][116]; u16 vista[6], c, s, t, pa, pb; s16 x, y; u8 sinal, k, na_tela, pronta, linha, vez, meia, era_meia, andando;} Persp;
#define PERSP_PARTE (28 * 64)
void persp_abre(void *memoria), persp_passo(u8 *a, u8 *b), persp_mostra(void), persp_fecha(void);
#endif

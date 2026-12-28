#ifndef FORMAS_H
#define FORMAS_H
enum {FORMA_NADA, FORMA_CURVA, FORMA_POLI3, FORMA_POLI4, FORMA_PENDE, FORMA_CHEIA};
#define FORMA_ARCO 0xFFFF
#define FX_GUARDA 3
#define FX_FORMAS (2 * FX_GUARDA)
typedef struct { u8 tipo, p[8]; } FxForma;
#define FX_OBJ_FICA 15                      // o que os comandos A5 e A6 guardam e devolvem
typedef struct { u8 x, y, fundo, escala, raio[3], achata[2], fase[3], ang[3], tri[6]; } FxObj;
typedef struct { FxObj obj[2]; u8 guarda[FX_GUARDA][2 * FX_OBJ_FICA]; FxForma *lista; u8 qual, apaga, limpou, grupo; } FxFormas;
bool forma_comando(FxFormas *f, u8 op, const u8 *p, const u8 *v, const u8 *val, const u8 *tipo); void forma_fim_passo(FxFormas *f);
typedef struct { u8 tipo, n; s16 x, y, r, rr, d, w, ww; u8 px[4], alto[4], baixo[4]; s16 incl[4]; } FxConta;
typedef struct { u8 cheia[32], toca[32], m[256], c0, c1; } FxFileira;      // celula: cheia; ou, se tocada, os 8 bytes de m (somados ou trocados com cheia)
u8 formas_arruma(const FxForma *f, FxConta *c); bool formas_fileira(FxConta *c, u8 n, bool xor, u8 g, FxFileira *o);
extern bool formas_pula;
void forma_centro(FxObj *o);
void golpe_lugar(u8 q, u8 *x, u8 *y);       // golpe.c
#endif

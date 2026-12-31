#ifndef ERAS_H
#define ERAS_H
#include <genesis.h>
typedef struct { const u8 *p; u16 buf; s16 falta; } EraLe;                   // era_a.s conta com esta ordem
typedef struct { EraLe le; u8 qual, fase, k, luz, alvo, mostra, atras, fora; } Era;      // mora com os desenhos que se mexem do cenario, que a cena da luta final nao tem (rola.c)
Era *era_memoria(void);
void era_pede(u8 a), era_luz(bool acende), era_passo(void), era_cores(void), era_fileira(u8 l, u16 *a, u16 *b);
bool era_ocupada(void);
#endif

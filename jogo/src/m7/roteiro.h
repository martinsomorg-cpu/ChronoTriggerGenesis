// Roteiros de camera do SNES (0A20), lidos tal como estao na ROM.
#ifndef ROTEIRO_H
#define ROTEIRO_H
#include <genesis.h>
typedef struct { const u8 *p; u16 r[16]; u16 volta[2]; bool livre, fim, apaga; u16 n; } Roteiro;     // r: 0 escala, 2 altura, 5 angulo, 6 horizonte; livre = a tarefa que corre ao lado acabou
void roteiro_inicia(Roteiro *t, u16 endereco, u16 escala, u16 altura, u16 angulo, u16 horizonte);
void roteiro_quadro(Roteiro *t);
#endif

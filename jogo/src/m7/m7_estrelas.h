// Campo de estrelas em tres dimensoes, com as regras do SNES (programa das cenas FF24 e FF2A): cada estrela tem x, y (com sinal) e distancia z; na tela, 128 + x * 128 / (z + 128).
// Desenha direto na memoria de video, ponto a ponto, num plano que e um quadro inteiro de 32 x 28 blocos: nao gasta sprites nem o intervalo da TV.
#ifndef M7_ESTRELAS_H
#define M7_ESTRELAS_H
#include <genesis.h>
#define ESTRELAS_BLOCOS 896
#include "m7_memoria.h"
typedef struct { s8 x, y; u8 z, tx, ty, nada[3]; } Estrela;          // tx, ty: onde ela foi desenhada (ty 255 = fora da tela)
#define estrelas M7_EM(m7_privada, 0, Estrela)                              // 128
void estrelas_liga(u16 bloco, const u8 *formas);                   // bloco: multiplo de 32. formas: 16 distancias x 4 cores (2 x 2 pontos)
void estrelas_anda(u16 de, u16 ate, s16 vz, s16 vx, s16 vy);         // move e desenha as estrelas de .. ate-1. Nao pode ser interrompida por quem mexe no video
void estrelas_apaga(u16 de, u16 ate);
#endif

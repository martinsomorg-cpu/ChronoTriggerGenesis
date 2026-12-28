// Iris redonda no meio da tela (abre e fecha cenas): so sprites pretos de 32 x 32, no maximo 64, 8 por linha; a borda e desenhada na hora num quarto da tela e virada nos outros tres.
#ifndef M7_IRIS_H
#define M7_IRIS_H
#include <genesis.h>
#define IRIS_BLOCOS 144                                 // blocos de video que ela usa (16 cheios e ate 8 pedacos de borda)
#define IRIS_QUADROS 30
extern const u8 iris_raio[IRIS_QUADROS];                 // raio do circulo em cada quadro, medido no SNES (o mesmo nas quatro cenas)
#include "m7_memoria.h"
#define iris_sprites M7_EM(m7_tela, 10240, VDPSprite)                       // 64
extern u16 iris_n, iris_bytes;
void iris_liga(u16 bloco, u16 atributo);                 // manda os blocos cheios (cor 15 da paleta do atributo); depois, por quadro:
void iris_conta(u16 r, bool dentro);                     // calcula a borda: preto fora do circulo de raio r, ou dentro
void iris_envia(u16 vram_sprites);                       // no intervalo da TV: no maximo 4,5 KB
#endif

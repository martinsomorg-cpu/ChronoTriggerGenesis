// Som da corrida: a hora de cada coisa e o motor das motos. Musica e efeitos gravados sao pedidos a quem usa o modulo (no jogo, som.c; na bancada, som_bancada.c).
#ifndef CORRIDA_SOM_H
#define CORRIDA_SOM_H
#include <genesis.h>
extern void corrida_musica(u16 n);       // 44 na corrida, 27 na volta da vitoria, 0 = silencio
extern void corrida_efeito(u16 n);       // numeros do SNES: 150 e 151 (sinais da largada), 152 (batida), 64 (chegada perdida)
void corrida_som_passo(u16 passo);       // uma vez por quadro, do comeco do giro ate a largada
void corrida_motor_liga(void);           // zumbido das motos no canal FM 3, que a musica 44 deixa livre
void corrida_motor_para(void);
void corrida_motor(u16 vel);             // uma vez por quadro: vel = velocidade do jogador (eu.vel)
#endif

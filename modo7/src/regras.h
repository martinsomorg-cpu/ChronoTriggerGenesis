// Regras da corrida (o que o programa do SNES faz a cada quadro), sem desenho nem video. regras.c nasce da ROM: ferramentas/corrida_regras.py
#ifndef REGRAS_H
#define REGRAS_H
#include <genesis.h>
typedef struct {
    u16 vel, acel, teto, dist_b, dist_a;            // velocidade, aceleracao, velocidade maxima, distancia (baixa e alta: 32 bits)
    u16 pista, sobe, desce;                         // posicao na largura da pista (0 a 0x7000) e forca para cada lado
} Moto;
typedef struct {
    Moto eu, ele;                                   // jogador e rival
    u16 eu_antes, eu_atras, ele_antes, ele_atras;   // tetos de velocidade: normal e de quem esta atras
    u16 pontos, turbos, turbo, solta;               // pontos (o placar mostra a metade), turbos que sobram, tempo do turbo, botao ja apertado
    u16 pensa, toque, toque_antes, dif, dif_fim, fim, quadro, inclina;   // decisao do rival, colisao, vantagem na tela, 1 = chegou, quadros, corpo da moto (0, 1, 2)
    u16 meio_b, meio_a, cam, linha, sem_turbo, esconde; // meio das duas motos, camera (0 a 1023), linha da largada (1 = desenhada), versao da corrida
    u16 some, espera;                               // depois da chegada: rival fora da tela, quadros ate a camera comecar
    u16 vence, premio, som;                         // 1 = jogador, 2 = rival; marcas de premio; sons pedidos neste quadro (bit 0 batida)
} Corrida;
#define R_TURBO 0x8000
#define R_CIMA 0x0800
#define R_BAIXO 0x0400
void regras_inicia(Corrida *r, bool com_turbo);
void regras_quadro(Corrida *r, u16 botoes);         // botoes no formato do SNES (R_*)
void regras_premio(u16 vence, u16 metade, u8 *volta);     // o que a corrida devolve ao jogo (7E:0380 a 0383); metade = pontos do placar
#endif

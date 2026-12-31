// Interpretador dos golpes: roda os roteiros que o jogo original guarda na ROM para cada ataque, tecnica e item (ferramentas/golpe_dados.py).
#ifndef GOLPE_H
#define GOLPE_H
#include "jogo.h"
#define G_LUT 11                            // lutadores, nas vagas do original: 0 a 2 os herois, 3 a 10 os inimigos
#define G_EF 8                              // sprites de efeito ao mesmo tempo
enum {G_ATAQUE, G_TECNICA, G_BASICO, G_MAGIA, G_ITEM};       // tabelas do original: ataque de heroi, tecnica de heroi, ataque basico e tecnica de inimigo, item
typedef struct { u8 tipo, critico /* 0 = o caminho ate o alvo decide entre correr e pular; 1 = certeiro */, errou, arma; u16 n; u8 autor, ajuda1, ajuda2, alvo, outros[G_LUT + 1]; } Golpe_pede;     // NADA = nenhum; outros acaba em NADA
extern bool golpe_efeito;
bool golpe_prepara(void);                   // no comeco da luta: lugar na memoria de video
void golpe_lutador(u8 q, u8 o, u8 id);      // q = numero na luta; o = objeto; id = inimigo na ROM (NADA = heroi)
void golpe_comeca(const Golpe_pede *p);
void golpe_adianta(void);                   // enquanto o golpe carrega: prepara os desenhos
bool golpe_quadro(void);                    // um quadro; FALSE quando o golpe acabou
void golpe_acaba(void);
bool golpe_final(u8 n);                     // o efeito de tela do fim da ultima luta, sem golpe (CD:0D62); 0xFF = mais um quadro, FALSE quando acabou
u16 golpe_sprites(u16 n, bool atras); u16 objeto_copia(u16 n, const Objeto *o, s16 x, s16 y);
// o que o golpe pede a luta (batalha.c)
void golpe_numeros(u8 conjunto); bool golpe_numeros_acabou(void); void golpe_clareia(u8 q, u8 cores, bool liga); u16 golpe_sombra(u16 n, s16 x, s16 y); u16 golpe_peca(u16 n, s16 x, s16 y, u16 attr);
extern u16 golpe_falta[8];                  // comandos do roteiro que ainda nao sabemos fazer (o vigia mostra; COVERAGE.md lista)
#endif

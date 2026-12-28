// Nenhuma variavel destas cenas ocupa memoria fixa do jogo (ferramentas/m7_ld.py): valem de m7_abre a m7_fecha, comecam em 0, e valor inicial diferente de 0 tem de ser posto pela cena.
// RAM das cenas de Mode 7. So uma cena roda por vez, entao todas usam as mesmas duas areas; fora das cenas as duas sao livres para o jogo.
// m7_tela: as duas imagens do giro (corrida, filmes, relogio). O tunel e o casco, que nao usam o giro, guardam ali as tabelas deles.
// m7_privada: o que cada cena guarda ao lado do giro: anel + mapa + sprites da corrida, ou estrelas, ou ponteiro do relogio.
#ifndef M7_MEMORIA_H
#define M7_MEMORIA_H
#include <genesis.h>
#define M7_TELA 18432
#define M7_PRIVADA 4864
extern u32 m7_tela[M7_TELA / 4], m7_privada[M7_PRIVADA / 4];
#define M7_EM(area, desvio, tipo) ((tipo *)((u8 *)(area) + (desvio)))
// Os bonecos do jogo ficam parados enquanto a cena corre, e a cena de jogo seguinte comeca do zero: do oitavo em diante a memoria deles e nossa (4.928 bytes). Os 8 primeiros nao: main.c ainda olha onde quem lidera parou
extern u8 obj[]; 
#define M7_BONECOS (obj + 8 * 88)
typedef struct { const u8 *de; u8 *para, *fim; } Rolo; extern void rolo_anda(Rolo *r, u16 n);      // rolo_a.s: abre mais n bytes do que rolo.py apertou
extern void m7_monta(u8 *para, const u16 *lista, const u8 *blocos, u16 n);      // junta n blocos: a lista diz onde cada um comeca
bool m7_abre(void); void m7_fecha(void);
#endif

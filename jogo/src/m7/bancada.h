#ifndef BANCADA_H
#define BANCADA_H
#include <genesis.h>
extern u16 joy_; extern const VDPSprite bancada_vazia[1];
void bancada_tela(void);                // video no estado de que as cenas partem (o mesmo da corrida)
bool bancada_sai_com(u16 j); bool bancada_sai(void);                 // TRUE quando apertam START (quem chama JOY_update e a cena, no intervalo da TV: ele segura as interrupcoes de linha)
u16 cena_relogio(u16 agora, u16 abertas);        // epocas 0 a 6: 65 milhoes, 12000 a.C., 600, 1000, 1999, 2300, Fim do Tempo
void cena_tunel(u16 qual); void cena_gate(void); extern const u8 *gate_grupo; void cena_objeto(void);
void cena_filme(const void *filme); extern u16 filme_para; extern bool filme_segura; extern void (*filme_toca)(u16 efeito); extern const u16 *filme_efeitos, filme_efeitos_26[]; extern const u8 filme_26[], filme_2A[], filme_2B[], filme_07[], filme_2D[], filme_23[], filme_161[], filme_261[], filme_361[], filme_461[], filme_561[], filme_2E[];     // convertidas por ferramentas/filme_md.py
u16 cena_demonstra(void);
u16 cena_corrida(bool com_turbo);
#define M7_RELOGIO 0xE0                  // nao e comando FF: Y durante o voo da Epoch
u16 m7_cena(u16 n, u16 era, u16 abertas);
#endif

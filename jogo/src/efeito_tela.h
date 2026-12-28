#ifndef EFEITO_TELA_H
#define EFEITO_TELA_H
// Efeitos de tela dos golpes (src/efeito_tela.c)
typedef struct { const u8 *pc, *laco, *retorno; s16 x, y, sx, sy; u8 anda, ritmo, conta, voltas, base, queda; } FxCanal;
#include "formas.h"
typedef struct { u32 pos; u16 vel, passo; s16 de; u8 desce; } FxPulo;     // o pulo do sapo; fica no lugar dos triangulos guardados, que o efeito 41 nao tem
typedef struct { FxCanal canal[2]; u32 presa; FxFormas formas; u8 arco, olho, jan3, janc, log3, logc, pag_cheia, n, cor_ini[2], clareia, solta, giros[3], raio_c4, quadro, onda_quem, onda_amp, onda_ang; u16 cores[4]; u8 val[8], cor[2], forma[2], tem, pagina, giro, tingiu, a_vista, luz, soma, onde, feito_r, feito_t, vez, cor_luz, pal_luz, tinge, camadas, nivel, nivel_fim, nivel_passo, nivel_cada, nivel_conta; u16 tile; } FxTela;
extern u16 fx_falta;
void fx_comeca(FxTela *m, u8 *vars, u8 n); void fx_quadro(void);
#define FX_TILES 64                         // um quarto do circulo, em 4 blocos de 32x32
u8 fx_usa_luz(u8 n); void fx_tiles(u16 tile); u16 fx_sprites(u16 n), fx_olhos(u16 n), golpe_bloco(u16 n, u8 bloco, s16 x, s16 y, bool vira); u8 *fx_bloco(void); void fx_livre(void);     // fx_bloco (golpe.c): 512 bytes para montar um bloco, ou NULL se ja foram usados neste quadro
// camada3.c: o desenho da camada 3 do SNES (cristal, aneis, raios), no plano da frente
u16 fx_nivel_cor(u16 w); bool fx_chapada(u8 camadas, u8 onde, u8 soma), fx_abre_chapada(u8 n), fx_gira(u8 n);
u16 fx_cor_forma(FxTela *f, bool *xor); u8 fx_dupla(const FxTela *m);
#define FORMA_DUPLA 0x2000                   // ha forma mesmo com a luz apagada (o preto dela)
#define FX_GIRA giros[0]                     // a roda das cores da camada 3 (8E tipos 2 e 3; o tipo fica nos bits 4 e 5 de log3): nenhum efeito com ela usa C4, E7, EB ou F3
#define FX_GIRA_CADA giros[1]
#define FX_GIRA_CONTA raio_c4
#define FX_SOMA giros[0]                     // a conta dos comandos E7 e EB: nenhum efeito com eles da as voltas do C4
#define FX_FUNDO(f) (*(u16 *)(f)->formas.guarda)       // a cor do comando EA: nenhum efeito com ele guarda objetos. log3 bit 2: 94 abre o furo; bit 3: ha cor
#define FORMA_FURO 0x1000                     // a forma abre um furo no cenario: mostra a cor de tras, sem somar
bool c3_sapo(s16 *x, s16 *y); void c3_comeca(FxTela *f, u8 n, s16 x, s16 y); void c3_passo(void); void c3_acaba(void);
void golpe_cor(u16 c, u8 *pal, u8 *k); u16 golpe_peca32(u16 n, s16 x, s16 y, u16 attr);
#define FX_FUGA 0x86                       // o unico efeito com mosaico
void fx_mosaico(FxTela *f); bool golpe_grupo_na_2(void); void golpe_some_inimigos(u8 n); void golpe_cenario_muda(void); void golpe_treme(const u8 *p); void golpe_som(u8 n);
#endif

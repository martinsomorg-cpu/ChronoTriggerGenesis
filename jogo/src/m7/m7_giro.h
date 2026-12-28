// Motor de Mode 7 com giro: desenha o chao por programa, em qualquer angulo e escala, 128 pontos (dobrados) x 64 fileiras, 20 imagens por segundo.
// Outra cena = outra textura (ferramentas/giro_tex.py) e outro roteiro de camera. Enquanto ele esta ligado, o plano B, a rolagem e as interrupcoes de linha sao dele.
#ifndef M7_GIRO_H
#define M7_GIRO_H
#include <genesis.h>
#define GIRO_FILEIRAS 72                // no maximo; as formas dos filmes tem 64
#define GIRO_TELA 9216                  // bytes de uma imagem (288 blocos)
#define GIRO_PLANO 13                   // linha de blocos do plano B em que o chao comeca
typedef struct { u16 escala; s16 altura; u16 angulo, horizonte; s16 x, y; } GiroCamera;    // escala ate 255; como no SNES: 0A00, 0A04, 0A0A (1024 = uma volta), 0A0C e o ponto do chao que ela olha
typedef struct { s16 x, largura, y, altura; u8 cor; } GiroFaixa;                          // retangulo pintado por cima do chao (x se repete a cada 1024); cor = um par de cores, como na textura
typedef struct { const u16 *grupos, *inv; const u8 *alturas; u16 pivo, linhas; u32 perto; const s16 *livre; } GiroForma;   // como as 64 fileiras cobrem a tela (ferramentas/giro_tex.py, forma()): escala de cada grupo, distancia de cada fileira, linhas que cada uma ocupa, 223 + q0 (escala = K * 255 / (linha abaixo do horizonte + q0)), linhas da tela ate o fim do chao, ate que escala (x 2048) usar a reducao 1/2 (0x100000 = 512; menos, ou 0, quando a textura nao se repete a cada 512); livre: 0, ou a escala e a linha (x 2) de cada fileira, para formas quaisquer: a "altura" da camera passa a ser a linha da tela que mostra o ponto (x, y)
extern const u32 *giro_nevoa;           // 0, ou as texturas ja escurecidas das fileiras junto do horizonte: 3 por grupo de fileiras (as tres reducoes), depois das pretas, ate um 0; dai em diante vale a textura de giro_liga
extern const GiroForma giro_forma_pista, giro_forma_pista72;      // 168 linhas: 24 fileiras de 2 e 40 de 3; e 72 fileiras, 9 faixas de 2-2-2-2 linhas e 12 de 3-3-2 (toda faixa de 8 linhas tem fileiras inteiras)
// Chao no modo de sombra (a cena liga VDP_setHilightShadow e deixa o plano A em prioridade baixa): o dobro de tons escuros, sem quadriculado. O branco e o indice 14 da textura: em volta de cada
// mancha branca o motor poe sprites que copiam o proprio chao; pela regra do video, sprite so mostra o indice 14 com brilho cheio, e o resto sai igual ao chao de baixo. escuro: mascara de bits de cada fileira junto do horizonte (nevoa), ate 0xFFFFFFFF.
#define GIRO_LUZ_BLOCOS 72               // blocos de sprite por imagem
typedef struct { const u32 *escuro; const u16 *linhas; u16 bloco[2], ultima[2]; } GiroLuz;      // linhas: de cada faixa de 8 linhas da tela, onde esta a fileira de cada linha; bloco: lugar dos sprites de cada imagem. ultima: lugar da nona linha de blocos de cada imagem. So com giro_forma_pista72. Feito por ferramentas/giro_sombra.py
extern const u32 *giro_ocultas;         // 64 valores, um por fileira: 1 = o plano A tapa ela inteira (o motor nao desenha), 2 = desenha; 0 = todas
extern const GiroLuz *giro_luz;         // 0 = chao em cores normais
extern u8 giro_quatro;                  // 1 = com giro_luz, cada imagem vai em quatro intervalos, e sobra tempo para a cena em cada um
extern s16 giro_luz_ate;                // 0, ou a coluna da tela dali para a direita em que os brancos nao acendem
extern const GiroFaixa *giro_faixa;     // 0 = nenhum; com qualquer forma que nao seja livre
void giro_liga(const u8 *const textura[3], u16 bloco0, u16 bloco1, const GiroForma *forma, u16 horizonte);   // horizonte = o que esta na tela agora (o plano A fica nele ate a primeira imagem); blocos de video das duas telas; escreve o mapa do plano B
extern u8 giro_metade;                  // antes da primeira imagem: 1 ou 2 = manda ela em so dois intervalos (e troca a tela no terceiro, junto com o que giro_no_intervalo fizer), comecando pela primeira ou pela segunda metade dos blocos (a outra pode estar na tela ate a troca)
extern u8 giro_quente;                  // 1 = o motor ja foi ligado antes e ninguem mexeu na memoria dele nem em D800-DFFF: giro_liga nao refaz o que ficou pronto
void giro_forma(const GiroForma *forma);  // troca a divisao da tela a partir da proxima imagem
void giro_pivo(u16 q0);                 // muda so o q0 da perspectiva (o registrador 8 dos roteiros de camera; as formas tem 24)
extern volatile u16 giro_segura;          // 0, ou o numero (contagem de giro_imagens) da imagem que vai para o video mas so troca de lugar com a da tela quando a cena puser 0 aqui: corte de camera no quadro certo
extern volatile s16 giro_sobe;             // quantas linhas subir o plano A (painel que treme, por exemplo)
void giro_niveis(const u8 *n);          // por linha da tela, qual copia do mapa do plano B usar: 0 = a do motor; 44 e 88 = as copias que a cena escreve 11 e 22 linhas de blocos abaixo (o plano da a volta em 32; as 3 linhas entre uma e outra ficam vazias), com outra paleta (nevoa, penumbra). So com horizonte 0; chamar de novo quando a tabela mudar; 0 = desliga
void giro_desliga(void);
void giro_quadro(const GiroCamera *c, const VDPSprite *lista, u16 n);  // desenha uma imagem e poe na fila junto com os sprites dela; espera se a anterior ainda nao foi
bool giro_acha(const GiroCamera *c, s16 x, s16 y, s16 *tx, s16 *ty, u16 *s);    // onde o ponto (x, y) do chao cai na tela e a escala ali (256 = 1 para 1)
VDPSprite *giro_lista(u16 *n);          // a lista de sprites da imagem que esta na tela (a camera ja parada)
bool giro_pronta(void);                 // a imagem da fila ja esta inteira no video (so acontece com giro_segura)
u16 giro_parte(void);                   // em giro_no_intervalo: 0 = troca de imagem ou nada a copiar, 1 e 2 = a copia do meio (sobra tempo)
void giro_espera(void);                 // ate a ultima imagem estar na tela
u8 *giro_memoria(void);                 // as duas telas da RAM (GIRO_TELA * 2 bytes): livres depois de giro_espera
extern volatile u16 giro_na_tela;       // horizonte da imagem que esta na tela
extern volatile u16 giro_imagens;       // imagens ja mostradas
extern void (*giro_no_intervalo)(void);  // chamada em todo intervalo da TV, depois das copias do motor
s16 giro_sen(u16 a); s16 giro_cos(u16 a);       // 16384 = 1
#endif

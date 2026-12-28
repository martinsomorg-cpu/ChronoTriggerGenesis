// Motor de Mode 7 do ChronoTriggerGenesis: "anel por linha".
// Cada linha da tela e uma faixa circular de 256 pontos na memoria de video, com rolagem propria. A linha da textura ja vem esticada da ROM
// (ferramentas/pista.py); a cada quadro so entram os pontos novos. Serve para toda cena em que o chao nao gira: outra cena = outra tabela.
#ifndef M7_H
#define M7_H
#include <genesis.h>
#define M7_MAX 168                      // linhas do chao
#define M7_SOLTAS 23                    // as primeiras, junto do horizonte, uma a uma; as outras em pares que dividem a posicao
#define M7_ENTRADAS 96                  // 23 soltas + 73 pares, por parada
#define M7_BLOCOS (22 * 32)             // blocos que o anel ocupa, a partir do bloco 0
#define M7_PLANO 56                     // linha do plano A em que o chao comeca (bloco 7)
typedef struct { const u8 *dados; u16 pontos, desloca; } M7Linha;     // uma linha pronta: onde esta, de quantos pontos e uma volta e o acerto da posicao
typedef struct { u16 pos; u8 entrada, alto, forma, bloco[3]; s16 anda; } M7Marca;      // sprite preso ao chao: posicao (em pontos da linha pronta), linha, tamanho, desenho para cada terco da tela, quanto a linha muda (1/16) por linha de horizonte
typedef struct { const M7Marca *lista; const u8 *blocos; u16 n, nblocos; } M7Marcas;
typedef struct {
    const M7Linha *tabela;              // [parada][linha]
    const u8 *horizonte;                // horizonte de cada parada, em ordem crescente
    u16 paradas;
    const M7Marcas *marcas;             // uma por parada, ou 0
    u16 bloco, atributo;                // onde ficam os desenhos das marcas (duas vagas de M7_VAGA blocos) e a paleta
} M7Cena;
extern volatile u16 m7_pendentes;                // linhas que ainda estao na escala da parada anterior
void m7_liga(const M7Cena *cena, u16 horizonte);        // tela ja em 256 pontos, plano 64 x 32; rolagem por linha
void m7_resto(void);                    // no fim do quadro, depois da logica: troca as linhas quando a camera inclina
void m7_quadro(s16 x, u16 horizonte);   // x: ponto da textura no meio da tela. Chamar logo depois das copias do intervalo da TV
s16 m7_acha(u16 linha, s16 x);          // coluna da tela onde esta o ponto x da textura, naquela linha do chao (ate 1 volta)
#define M7_VAGA 136
void m7_abre_marcas(void);              // abre de uma vez as da parada de agora: antes de m7_mostra_marcas
extern bool m7_falta; void m7_adianta(void);                  // na sobra do quadro: abre mais um pouco das outras paradas, ate todas estarem abertas
u16 m7_molde(VDPSprite *s, const s16 *molde, s16 x, s16 y, u16 atributo);     // poe um desenho de varios sprites (molde: quantos; dy, forma << 8, blocos, dx de cada um)
u16 m7_marcas(VDPSprite *s, u16 max, s16 x, u16 horizonte);     // sprites das marcas para o proximo quadro (camera ja andada); devolve quantos. Falta so o "link"
void m7_mostra_marcas(void);              // no intervalo da TV, uma vez depois de m7_liga: traz os desenhos das marcas
u16 m7_vaga(void);                       // qual das duas vagas de desenhos de marcas esta na tela (0 ou 1)
void m7_na_ram(u8 *b, s16 x, u16 fileira, u16 n);        // monta na RAM n fileiras de blocos do anel (1024 bytes cada), para trocar de motor sem piscar
void m7_copia(void);                    // no intervalo da TV: traz um pedaco dos desenhos da parada nova
#endif

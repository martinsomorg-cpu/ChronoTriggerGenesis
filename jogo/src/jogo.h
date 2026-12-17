// PT16: o que as partes do jogo dividem entre si.
#ifndef JOGO_H
#define JOGO_H
#include <genesis.h>
#include "dados.h"

enum {CIMA, BAIXO, ESQ, DIR};
enum {T_LIDER, T_GRUPO1, T_GRUPO2, T_FIXO, T_GENTE, T_INIMIGO, T_SEM_IMAGEM = 7, T_FORA = 0x80};   // mesmos tipos do original
enum {A_LIVRE, A_FIXA, A_VEZES, A_POSE};         // quem manda na animacao: o movimento, o roteiro, n vezes, quadro parado

#define MAX_OBJ 64
#define PECAS_MAX 96                        // pecas do cenario na fila de um quadro (rola.c)
#define NADA    0xFF

// Um objeto do roteiro: personagem, inimigo ou ponto da cena. Os campos seguem os do original.
typedef struct {
    s16 x, y;                               // pes, em 1/16 de pixel
    s8 vx, vy;
    u8 tipo, visivel, dir;
    u32 chave_q;                            // o que decidiu o quadro da ultima vez (so refaz a conta se mudar)
    u8 num;                                 // o proprio numero (conta de ponteiro vira divisao lenta no 68000)
    u8 vel, falta, solta;                   // velocidade; quadros que faltam andar; 1o passo pode sair do bloco
    u8 atraso, conta, dorme;                // o roteiro anda a cada 'atraso' quadros
    u8 prioridade, trava, ocupado, chamou, falando, resultado;
    u8 espera;
    u8 anim, passo, tempo, modo, extra, vezes, pose;
    u8 solido, colide, destino;
    u8 prio_fixa, cima, baixo;              // na frente do cenario? (metade de cima e de baixo)
    u16 pc, pilha[8];
    const Ficha *ficha;
    const u8 *troca;                        // cores do desenho -> cores da paleta da cena
    u8 pal, pedacos, elenco;                // elenco: de onde veio o desenho (o mapa de cores serve ao comando 88)
    u16 tile, quadro, carregado;
    u8 atras;                               // 8E com prioridade 0 ou 1 nas duas metades: atras de todo o cenario (so aparece no circulo do FF 90)
    u8 oculto;                              // 91 antes do 82: carregar nao mostra
    u8 lista;                               // 8E bits 2-3 ($0F80): em que lista de sprites vai (C0:B334): 8 na frente de todos, 4 atras dos comuns
    u8 pulo, pulo_g;                        // 7A: quadros que faltam do pulo e o quanto a queda acelera
    s16 pulo_vy;                            // velocidade de cima para baixo no pulo, em 1/16 de pixel
    u8 na_tela;                             // $0F00 do SNES: perto da tela (C0:A8CD); o 27 e o toque (C0:9923) olham isto, nao o 'visivel'
    u8 some;                                // 8E: metade com prioridade 0 ou 1 do SNES, atras das camadas 1 e 2 (bit 0 a de cima, 1 a de baixo): nao aparece
} Objeto;

extern Objeto obj[MAX_OBJ];
extern u8 circulo, circulo_x, circulo_y, circulo_r, circulo_vai, circulo_muda;     // FF 90: janela redonda que mostra o que esta atras do cenario
extern u8 n_obj, lider, explora;            // explora = o jogador pode andar
extern u8 grupo[3], reserva[6], seguidor[2], hist_ab, hist_ac, hist_ad, lider_andou;
void segue(Objeto *o, u8 k);
void sai_do_grupo(u8 n);
void cor_gira(Objeto *o, u8 modo, u8 c, u8 v);
void cor_poe(Objeto *o, u8 de, const u8 *snes, u8 n);
void cor_volta(Objeto *o);
void mat_passo(void);
u8 cor_some(Objeto *o, u8 m, u8 c, u8 ka, u8 v);    // 88 4X/5X
u16 cor_mat(u16 c, u8 modo, u8 mask, u8 k);
void cor_tela(u8 m, u8 de, u8 n, u8 ka, u8 v);         // 2E 4X/5X (tela.c)
void cores_quadro(void);
extern u8 item_num[256], item_qtd[256];
extern u8 encostado;                        // objeto em que o jogador esbarrou
extern u8 mem[1028];                        // memoria dos roteiros: 0 a 1FF da historia toda, 200 a 3FF da cena, 400 a 403 = numero que aparece nas falas
extern const Cena *cena;
extern u8 rem_n, rem_ver;                  // copias de blocos feitas na hora (rola.c)
u8 rem_bloco(u8 *bx, u8 *by);
u16 rem_cel(s16 c, s16 l);
void copia_blocos(u8 x0, u8 y0, u8 w, u8 h, u8 dx, u8 dy);
void rola_copia2(const u8 *a);
extern u8 estado;                           // desenho do cenario em uso (cortina aberta ou fechada)
extern s16 cam_x, cam_y;
extern u16 botoes, botoes_novos, botoes_desde;
extern vu32 quadros_jogo;
void poe_arco(const u16 (*tabela)[3], u16 vermelho);
extern vu16 fim_copia;
extern vu16 atrasos, pior_linha;            // medicao do jogo: quadros atrasados e linhas de TV gastas no pior quadro

// bancos.c
void bancos_inicia(void);
void abre_cena(const u8 *bancos);
const u8 *abre_fita(u32 onde);
const u8 *abre_bloco(u32 onde);           // ate 2 bancos nas vagas 2 e 3 (bancos.c)
const u8 *abre_musica(u32 onde);

// tela.c
extern vu16 caixa_on, caixa_off, caixa2_on, caixa2_off;
void desenha_caixas(void);
extern u16 paleta[64];
extern u8 brilho, copia_cedo;
extern const u16 *pal_corte;                // cores da paleta 3 dentro da caixa
void tira_caixa(void);
void tela_inicia(void);
void liga_cortes(u8 liga);
void clareia(u8 alvo, u8 ritmo);            // ritmo 0 = na hora
u8 clareando(void);
void pinta_tela(u8 cor, u8 ritmo);          // F1 (tela.c)
u8 pintando(void);
void mostra_estado(u8 e);
void rola_estado(void);
void rola_copia(u8 n, u8 col, u8 larg, u8 lin, u8 alt, u8 troca);   // E5 nas cenas com rolagem: o retangulo de celulas que a copia muda
extern u8 trava_jogador;
void aplica_brilho(void);
void atualiza_brilho(void);
void quadro(void);
void fecha_quadro(void);
void fecha_sprites(u16 n);
u16 mascara_caixa(u16 n);
void carrega_cenario(void);

// objetos.c
void objetos_limpa(void);
void fita_reserva(void);
void objeto_carrega(Objeto *o, u8 tipo, u8 elenco);
void objeto_poe(Objeto *o, s16 tx, s16 ty);
void frente_parado(Objeto *o);
void frente_aqui(Objeto *o);
void anima(Objeto *o, u8 n, u8 modo);
void anima_parado(Objeto *o);
void anima_andar(Objeto *o);
void rumo(Objeto *o, u8 curso);             // velocidade a partir de um angulo (0 a 255)
u8 curso_para(const Objeto *o, s16 x, s16 y);
u8 desvia(Objeto *o);
void jogador_anda(Objeto *o);
void move_objetos(void);
u16 desenha_objetos(u16 n);

// rola.c: cenario maior que a tela
extern s16 passo_x, passo_y;                // quanto o jogador andou neste quadro
void rola_inicia(void);
void rola_refaz(void);
void rola_quadro(void);
u16 rola_celula(u8 plano, u16 i);
u8 camera_vai(u8 tx, u8 ty);
void camera_volta(void);

// roteiro.c
void roteiros_inicia(void);
void roteiros_roda(void);
void conversa(void);
u8 bau_da_frente(u8 bx, u8 by);              // baus (rola.c): o da cena neste bloco (1..n) ou 0
const u16 *bau_dados(u8 k);
void bau_desenha(u8 k);
void encosta(void);

// fala.c
#define LINHAS_TEXTO 4
extern u8 fala_estado, fala_solta;      // fala_solta (parte 11): caixa aberta pelo laco de um objeto que nao e heroi; o jogador anda (203 no SNES) [CERTO na 203]
extern u8 escolhida;                        // linha escolhida na ultima pergunta
void fala(u16 n, const Objeto *quem, u8 onde, u8 linhas);       // onde: 0 = escolhe sozinho, 1 = em cima, 2 = embaixo; linhas: primeira << 2 | ultima que se pode escolher, 0 = so fala
typedef struct {const u8 *t, *volta; u16 x;} Solta;
u8 escreve_solta(Solta *s, u32 *d, u16 larg, u8 clara, u8 escura, u8 quantas);
void fala_limpa(void);
void atualiza_fala(void);
u16 desenha_texto(u16 n);
u32 *fala_memoria(void);                    // as letras da caixa (8 KB): a batalha usa para montar o quadro dela

// som.c
void som_inicia(void);
void toca_musica(u8 n);                     // numero da musica no original; 0 = para
void troca_musica(u8 n);                    // abaixa a que esta tocando e entra com a outra, como no original
bool trocando(void);
void volume_musica(u8 tempo, u8 v);         // sobe ou desce aos poucos, como no original
void som_quadro(void);
void laco_para(void);
u8 musica_tocando(void);
void perde_item(u8 i);
void restaura(u8 o);                        // F8/F9/FA (batalha.c)
void toca_vinheta(u8 n);                    // EC 14 n (som.c)
bool vinheta_tocando(void);
void efeito(u16 n);                         // numero do efeito no original
void tela_de_sons(void);                     // para ouvir tudo; nao volta

// fita.c
#include "fita_dados.h"
#include "cartucho.h"
enum {FITA_FIM, FITA_MENU, FITA_TITULO};
extern u8 tunel;                            // a troca de cena pedida passa pelo tunel do tempo (FF 80/81)
u8 fita_toca(u32 onde, u8 demo, s16 pula);      // demo: aceita botoes; pula: quadros pretos do comeco que nao precisam esperar
extern u32 fita_aperto;                     // instante em que o jogador apertou o botao
extern u16 acende;
extern u8 ja_jogou;
extern u16 cena_anterior;                          // main.c: escuro com os roteiros rodando, antes de clarear
extern u16 fita_ate;                        // fita_toca para neste quadro da fita (0: ate o fim)
extern u8 fita_pula;                        // quadros pretos a pular na volta ao titulo

// menu.c
#define ESPACO 79                           // codigo da letra "espaco"
extern u8 modo_espera, nome_heroi[7][6];
void menus(u32 acende);
void nomes_inicia(void);
void nomeia(u8 heroi, u32 acende);

// mundo.c
#define MUNDO 0x1F0                         // a cena do mapa de 1000 d.C.; 0x1F1 = 600 d.C.
#define E_MUNDO(c) ((c) == MUNDO || (c) == MUNDO + 1)
const Entrada *mundo(u8 qual, u8 x, u8 y, u8 dir);     // qual: 0 = 1000 d.C., 1 = 600 d.C.   // anda no mapa ate entrar num lugar

// main.c
u8 existe_cena(u16 n);
void muda_cena(u16 qual, u8 dir, u8 desvio, u8 x, u8 y);
void da_nome(u8 heroi);                     // para a cena, abre a tela do nome e volta
extern u32 ouro;
extern u8 recomecar;                        // perdeu: volta ao comeco da historia
// batalha.c
extern u8 em_batalha;
void batalha_limpa(void);                   // cena nova: ninguem inscrito
void batalha_inscreve(u8 o, u8 id, u8 vaga);    // 83: o objeto o e o inimigo id na vaga
u8 batalha_vez(u16 bits);                     // D8: TRUE quando a batalha acabou
void batalha_quadro(void);
u16 batalha_sprites(u16 n);
u16 objetos_tile_efeito(u16 n);             // parte 12: tiles para os efeitos das tecnicas (objetos.c)
void batalha_novo_jogo(void);
typedef struct { s16 hp, mp; u16 hpm, mpm; u32 xp; u8 nv, mais[5]; } Status;    // o que a batalha guarda de cada heroi (mais: forca, pontaria, defesa magica, velocidade, vigor)
void ficha_de(u8 k, Status *f);
u32 xp_falta(u8 k);                         // NEXT do status
enum { A_FORCA, A_VIGOR, A_VELOCIDADE, A_MAGIA, A_PONTARIA, A_EVASAO, A_DEFESA_MAGICA, A_ATAQUE, A_DEFESA };   // a ordem do SNES (7E2600 + 0x36)
void atributos_de(u8 k, u8 *a);             // os 9 de agora: ficha + niveis + acessorio; ataque e defesa com o equipamento (batalha.c)
u8 arma_de(u8 k);                           // ataque da arma que o heroi k usa
extern u8 equipo[7][4];
extern u16 her_tpf[7]; extern u8 her_tec[7];   // parte 9: TP que falta e quantas tecnicas cada heroi sabe (batalha.c)
extern u8 tab_mais[7][7];                   // o que os Tabs deram a cada atributo (batalha.c)
void ganha_item(u8 i);                      // roteiro.c
void perde_item(u8 i);
u8 cura_heroi(u8 k, u8 o_que, u16 quanto, u8 reviver);   // 0x80 HP, 0x40 MP; quanto 0 = tudo; devolve 1 se mudou algo (batalha.c)                     // elmo, armadura, arma e acessorio de cada heroi (a ordem da ficha do SNES, +0x27)
void menu_jogo_com(void (*passo)(void), void (*volta)(void));   // parte 9: o mesmo menu no mapa do mundo
void menu_jogo(void);
void loja_jogo(u8 n);                       // parte 11: loja (C8 80+n no roteiro)                       // botao X no campo (menu_jogo.c)
extern u32 jogo_inicio;
void cortes_volta(void);                    // as interrupcoes da tela de volta, depois de uma tela que pos as suas (tela.c)

#define TILE_CAIXA    TILE_LIVRE
#define TILE_TEXTO    (TILE_CAIXA + N_TILES_CAIXA)
#define TILE_MAO      (TILE_TEXTO + LINHAS_TEXTO * 64)
#define TILE_OBJ      (TILE_MAO + 4)
#define VAZIO         0xA000                // mapa em branco que substitui o fundo atras da caixa
extern u32 cen_pecas_de[PECAS_MAX];
extern u16 cen_pecas_para[PECAS_MAX], n_cen_pecas;
#endif

// CTMD: o que as partes do jogo dividem entre si.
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
    u8 lista;                               // 8E bits 2-3 ($0F80): em que lista de sprites vai (C0:B334): 8 na frente de todos, 4 atras dos comuns
    u8 pulo, pulo_g;                        // 7A: quadros que faltam do pulo e o quanto a queda acelera
    s16 pulo_vy;                            // velocidade de cima para baixo no pulo, em 1/16 de pixel
    u8 na_tela;                             // $0F00 do SNES: perto da tela (C0:A8CD); o 27 e o toque (C0:9923) olham isto, nao o 'visivel'
    u8 some;                                // 8E: metade com prioridade 0 ou 1 do SNES, atras das camadas 1 e 2 (bit 0 a de cima, 1 a de baixo): nao aparece
    u8 sobra;                               // sem uso: o menu usa esta lista como memoria e conta com o tamanho dela (menu_tela.c)
} Objeto;

extern Objeto obj[MAX_OBJ];
extern bool perto_vale;
extern Objeto *const obj_em[MAX_OBJ];         // &obj[k] sem a conta de k x 88, que custava uns 70 ciclos em cada volta dos lacos de todo quadro
#define OBJP(k) (obj_em[k])

extern struct Entrada_cena { s16 x, y; u8 dir; } entrada;    // por onde o grupo entrou na cena (Loc_EntryX/Y do SNES)
extern u8 circulo, circulo_x, circulo_y, circulo_r, circulo_vai, circulo_muda;     // FF 90: janela redonda que mostra o que esta atras do cenario
extern u8 n_obj, lider, explora;            // explora = o jogador pode andar
extern u8 grupo[3], reserva[6], seguidor[2], hist_ab, hist_ac, hist_ad, lider_andou;
void segue(Objeto *o, u8 k);
void sai_do_grupo(u8 n);
void cor_gira(Objeto *o, u8 modo, u8 c, u8 v);
void cor_poe(Objeto *o, u8 de, const u8 *snes, u8 n);
void cor_volta(Objeto *o); void morre_cor(Objeto *o); void morre_ponto(Objeto *o, u8 passo);
void arma_pinta(Objeto *o, u8 h);
void mat_passo(void);
u8 cor_some(Objeto *o, u8 m, u8 c, u8 ka, u8 v);    // 88 4X/5X
u16 cor_mat(u16 c, u8 modo, u8 mask, u8 k);
void cor_tela(u8 m, u8 de, u8 n, u8 ka, u8 v);         // 2E 4X/5X (tela.c)
void cor_limpa(void); void cor_parte(u8 m, u32 quais, u8 gente, u8 ka, u8 v, u16 resto);
void cores_quadro(void);
extern u8 item_num[256], item_qtd[256];
extern u8 encostado;                        // objeto em que o jogador esbarrou
extern u8 mem[1082];                        // memoria dos roteiros: 0 a 1FF da historia toda, 200 a 3FF da cena, 400 a 403 = numero que aparece nas falas
extern const Cena *cena;
#define MAX_AREAS 150
extern u8 area_e[MAX_AREAS], areas_on, areas_ver;      // copias de pedacos do mapa pedidas pelo roteiro (rola.c)
const u16 *area_bloco(u8 bx, u8 by);
u8 area_perto(s16 x0, s16 y0, s16 x1, s16 y1);
void areas_limpa(void);
void copia_mapa(u8 k);
extern u8 estado;                           // desenho do cenario em uso (cortina aberta ou fechada)
extern s16 cam_x, cam_y;
extern u8 sorteado;
extern u8 treme_x, treme_y, mat_degrau;
extern u8 campo_treme, abalo_x, abalo_y, desliza_t, sem_menu, sem_pausa;     // F4, E6 e os avisos do roteiro para o menu e a pausa (rola.c)
// 'mapas' diz o pedaco de 4 x 2 blocos de cada lugar da cena; 'pecas' tem os numeros dos 8 blocos dele. Os quatro de uma fileira cabem em 3 palavras: 12 bits de cada uma sao
// um bloco, e as pontas de 4 bits juntas dao o quarto. So os grupos com mais de 4.096 blocos (muitas = 2) levam uma palavra por bloco.
#define QUARTO(q) (((q)[0] & 0xF000) >> 4 | (((const u8 *)(q))[2] & 0xF0) | ((const u8 *)(q))[4] >> 4)
static inline const u16 *fileira_de(const Rola *r, u16 e, u16 baixo)       // a fileira de cima ou a de baixo do pedaco e
{
    if (r->muitas > 1) return r->pecas + ((u32)e << 3) + (baixo ? 4 : 0);
    e = (e + e + e) << 2; return (const u16 *)((const u8 *)r->pecas + (s16)(baixo ? e + 6 : e));
}
static inline u16 do_pedaco(const Rola *r, const u16 *q, u16 k) { return r->muitas > 1 ? q[k] : k == 3 ? QUARTO(q) : q[k] & 0xFFF; }
static inline u16 lugar_bloco(const Rola *r, u16 n) { return r->muitas ? (n + n + n) << 1 : n << 2; }      // onde o bloco n comeca: 4 bytes cada; 6 nos grupos grandes, 'muitas'
static inline const u16 *linha_mapa(const Rola *q, u16 l) { return q->mapas + q->indice[l]; }     // os pedacos da fileira l: 'indice' diz onde ela comeca na lista comum do grupo
static inline u16 bloco_em(const Rola *q, u8 bx, u8 by)     // o bloco (x, y) do mapa, ja como lugar em 'blocos'
{
    const u16 e = linha_mapa(q, by >> 1)[bx >> 2];
    return lugar_bloco(q, do_pedaco(q, fileira_de(q, e, by & 1), bx & 3));
}
// Do bloco b: a metade da camada p (numero x 8 | pagina), e quem cobre a gente + os 3 bytes do chao (converter.py, em_blocos)
#define METADE(r, b, p) ((r)->muitas ? (b)[p] : ((b)[p] & 0xFFF0) >> 1)
#define META(r, b) ((r)->metas + (u16)((r)->muitas ? (b)[2] << 2 : ((b)[0] & 15) << 6 | ((b)[1] & 15) << 2))
// O lugar na memoria de video do desenho da palavra w, da metade h (os 3 bits de baixo dizem a pagina)
#define LUGAR(r, w, h) ((r)->muitas ? ((const u16 *const *)(r)->lugar)[(h) & 7][(w) & 0x7FF] : (r)->lugar[(w) & 0x7FF])
extern const u8 banco_fisico[];             // bancos.c
extern s8 desliza_x, desliza_y; void rola_desliza(s8 x, s8 y, u8 camadas, u8 quadros);
void equipa(u8 h, u8 id);
extern vu8 menu_aberto;
// o que os botoes fazem, pela escolha da Configuracao (C2:8529, na ordem dos bits do original): a cena, o mapa e os roteiros perguntam por aqui; Start, a luta e os jogos da Feira olham o botao em si
enum {AC_TROCA = 1, AC_CORRE = 2, AC_MAPA = 4, AC_VOLTA = 8, AC_DIREITA = 0x10, AC_ESQUERDA = 0x20, AC_MENU = 0x40, AC_OK = 0x80};
extern u8 acao_ctl, acao_nova;                 // segurando agora; apertado neste quadro
void troca_grupo_com(void (*passo)(void), void (*volta)(void));
extern u16 botoes, botoes_novos, botoes_desde;
extern vu32 quadros_jogo;
extern u8 cedo_luta; void poe_arco(const u16 (*tabela)[3], u16 vermelho); void poe_arco_luta(const u16 (*tabela)[3], u16 vermelho);
extern vu16 fim_copia;
extern vu16 carga_ultima, atrasos, pior_linha;            // medicao do jogo: quadros atrasados e linhas de TV gastas no pior quadro

// bancos.c
void bancos_inicia(void); u8 oficina(void);
void jogo_recomeca(void);
#define SYS_hardReset() jogo_recomeca()
// memoria da fita nas cenas: 0 coberturas e regras da luta, 10240 vagas de cor (objetos.c), RASC_INI rolagem (rola.c), REC_INI recorte do circulo
#define RASC_INI 10752
#define ANTES_INI 11520                     // desenhos pintados antes da hora (objetos.c)
#define REC_INI 14592
void abre_cena(const u8 *bancos);
const u8 *abre_fita(u32 onde);
const u8 *abre_bloco(u32 onde);           // ate 2 bancos nas vagas 2 e 3 (bancos.c)
const u8 *abre_musica(u32 onde);
const u8 *abre_som(u32 onde);

// tela.c
extern vu16 caixa_on, caixa_off, caixa2_on, caixa2_off;
void desenha_caixas(void); void caixa_mapa(u16 *d);
extern u8 config[]; extern const u16 pal_janela[];
#define ENTROU config[31]                  // 7E:29AF: quem ja entrou no grupo (bit 7 = Crono). Fica marcado mesmo quando sai: na luta, os de fora ganham 75% da experiencia (C1:F9EB)
#define pal_cx (pal_janela + ((config[1] & 7) << 9))      // as cores da caixa no estilo escolhido no Config: em cada brilho da tela e no clarao forte (janelas.py)
#define pal_caixa_b pal_cx
#define pal_caixa_c (pal_cx + 256)
extern u16 paleta[64];
extern u8 facho_on; u8 tinta_agora(void); void facho_limpa(void); void facho_refaz(void); u8 facho_prende(void); void facho_pontos(const u8 *a); void facho_circulo(u8 x, u8 y, u8 r); void facho_encolhe(void); void facho_eclipse(bool cheio); void facho_empurra(s8 x, s8 y, u8 quadros); void solta_salta(s16 y); void facho_apaga(void); void facho_quadro(void); u16 facho_sprites(u16 n);      // facho.c: a cor do F1 so dentro de uma forma
void cor_solta(u8 vaga); void cor_viva(u8 vaga, u16 c); void rola_cor(u8 k, u8 estado); void rola_cores(void);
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
void rola_alinha(void); void rola_copia(u8 n, u8 col, u8 larg, u8 lin, u8 alt, u8 troca);   // E5 nas cenas com rolagem: o retangulo de celulas que a copia muda
extern u8 trava_jogador;
void aplica_brilho(void);
void atualiza_brilho(void);
void quadro(void);
void fecha_quadro(void);
void menu_toque(void);
void fecha_sprites(u16 n); u8 luta_pressa(void);
u16 mascara_caixa(u16 n);
void carrega_cenario(void);

// objetos.c
void objetos_limpa(void);
void fita_reserva(void);
void objeto_carrega(Objeto *o, u8 tipo, u8 elenco);
void objeto_poe(Objeto *o, s16 tx, s16 ty);
bool bloco_fechado(u8 bx, u8 by);
void frente_parado(Objeto *o);
void frente_aqui(Objeto *o);
u16 objetos_tile_golpe(u16 *n); void *objetos_memoria_golpe(void);
#define GOLPE_MEM 3072
// O feixe da TV ja passou da linha l? O que pode esperar (pecas do proximo efeito, linhas da janela, desenho novo de quem nao esta agindo) fica para o quadro
// seguinte em vez de atrasar este: com 7 lutadores a cena estourava por pouco (medido)
#define SEM_CORTE(s) asm volatile("move.w %%sr,%0\n ori.w #0x0700,%%sr" : "=d" (s) : : "cc")
#define COM_CORTE(s) asm volatile("move.w %0,%%sr" : : "d" (s) : "cc")
#define TARDE(l) ({ const u16 v_ = GET_VCOUNTER; v_ >= (l) && v_ < 224; })
 bool golpe_parede(s16 x, s16 y);
void anima(Objeto *o, u8 n, u8 modo);
void pinta_antes(void);
void anima_parado(Objeto *o);
void anima_andar(Objeto *o);
void rumo(Objeto *o, u8 curso);             // velocidade a partir de um angulo (0 a 255)
u8 curso_bloco(const Objeto *o, u8 tx, u8 ty);
#define curso_para(o, x, y) curso_bloco(o, (u16)(x) >> 8, (u16)(y) >> 8)

u8 desvia(Objeto *o);
void jogador_anda(Objeto *o);
void passo_lider(void);
bool fala_escolhe(void);                    // a mao esta na tela, esperando a escolha
void pisa_entrada(Objeto *o);
void hist_zera(void);
extern u8 pisou, pisou_x, pisou_y;           // o bloco onde caiu o passo do lider neste quadro
void move_objetos(void);
u16 desenha_objetos(u16 n);

// rola.c: cenario maior que a tela
extern s16 passo_x, passo_y;                // quanto o jogador andou neste quadro
void rola_limites(void);
void rola_poe(u16 m, u8 v);
void rola_inicia(void);
void chao_empurra(u16 m, u8 v);
void rola_refaz(void);
void rola_quadro(void);
void rola_adianta(void);
u8 camera_vai(u8 tx, u8 ty); void grupo_reune(void); void hist_aqui(void); void gasta(u8 id, bool volta); void batalha_espera(u8 o, bool sim); void reserva_poe(u8 q); extern u8 hist_ab, hist_ac, hist_ad;
#define hist_fica() (hist_ac = hist_ad = hist_ab)
void camera_volta(void);

// roteiro.c
void roteiros_inicia(void);
void roteiros_roda(void);
void conversa(void);
void porta_abre(u8 bx, u8 by);                // porta automatica no bloco para onde o passo olha
u8 bau_da_frente(u8 bx, u8 by);              // baus (rola.c): o da cena neste bloco (1..n) ou 0
const u16 *bau_dados(u8 k);
void bau_desenha(u8 k);
void encosta(void);

// fala.c
#define LINHAS_TEXTO 4
void efeito_quadro(void);
void fala_refaz(void);
extern u8 fala_estado, fala_solta;      // fala_solta (parte 11): caixa aberta pelo laco de um objeto que nao e heroi; o jogador anda (203 no SNES) [CERTO na 203]
extern u8 escolhida;                        // linha escolhida na ultima pergunta
void fala_sai(u8 num); bool fala_de_cima(const Objeto *o); void guarda_alturas(void);
void fala(u16 n, const Objeto *quem, u8 onde, u8 linhas);       // onde: 0 = escolhe sozinho, 1 = em cima, 2 = embaixo; linhas: primeira << 2 | ultima que se pode escolher, 0 = so fala
typedef struct {const u8 *t, *volta; u16 x;} Solta;
u8 escreve_solta(Solta *s, u32 *d, u16 larg, u8 clara, u8 escura, u8 quantas);
void fala_limpa(void);
void atualiza_fala(void);
u16 desenha_texto(u16 n);
u32 *fala_memoria(void);                    // as letras da caixa (8 KB): a batalha usa para montar o quadro dela

// som.c
void som_inicia(void);
void toca_musica(u8 n);
void toca_musica_roteiro(u8 n);             // a ordem EA: entra no volume que estiver valendo
void volume_da_cena(void);
void troca_musica(u8 n);                    // abaixa a que esta tocando e entra com a outra, como no original
bool trocando(void);
bool volume_andando(void);
void volume_musica(u8 tempo, u8 v);         // sobe ou desce aos poucos, como no original
void som_mono(u8 liga);                      // ordem F3
// creditos.c: o texto dos finais por cima da cena
extern u8 creditos_on; extern const u8 cred_cores[];
void creditos_comeca(u8 b);
void creditos_fim(void);
void creditos_limpa(u8 metade);
void creditos_lugar(u8 x, u8 y);
void creditos_linha(u8 col, u8 lin);
void creditos_escreve(void);
void creditos_cor(u8 v);
void creditos_desliza(s8 x, s8 y, u8 camadas, u8 quadros);
void creditos_quadro(void);
u16 creditos_sprites(u16 n);
// cortina.c: a cena abre ou fecha com borda rasgada (FF 92 a 95)
extern u8 cortina_on; extern const u8 *cortina_tab;
bool cortina(u8 modo);
void cortina_fim(void); bool cortina_vem(void); extern u8 fita_on, demonstra; void clareia_tarde(u8 n);
void cortina_quadro(void);
void cortina_sprites(u16 n);
void som_quadro(void);
void chip_anda(void);                      // as linhas do som que sai no chip, pelo relogio da tela (som.c)
void som_sobra(void);                      // adianta a conta da musica guardada no tempo que sobra do quadro (som.c)
void toca_musica_b(u8 n);                   // EC 11 n: pelo segundo cabecalho
void ramo_musica(u8 v);                     // EC 88 v: o ramo que a musica segue
void guarda_musica(void);                   // antes da musica da luta: a da cena volta de onde parou
u8 musica_tocando(void);
void perde_item(u8 i);
void restaura(u8 o);                        // F8/F9/FA (batalha.c)
void toca_vinheta(u8 n);                    // EC 14 n (som.c)
void volume_efeitos(u8 tempo, u8 v);        // EC 82 e 83
void andamento_musica(u8 passos, s8 v);     // EC 85 e 86
bool vinheta_tocando(void);
void efeito(u16 n);                         // numero do efeito no original
void tela_de_sons(void);                     // para ouvir tudo; nao volta

// fita.c
#include "fita_dados.h"
#include "cartucho.h"
enum {FITA_FIM, FITA_MENU, FITA_TITULO};
extern u8 tunel;                            // a troca de cena pedida passa por uma cena de Mode 7: o numero do FF mais 1
u16 m7_passa(u16 n);                       // m7_jogo.c
u8 fita_toca(u32 onde, u8 demo, s16 pula);      // demo: aceita botoes; pula: quadros pretos do comeco que nao precisam esperar
extern u32 fita_aperto;                     // instante em que o jogador apertou o botao
extern u16 acende;
extern u8 ja_jogou;
extern u8 lugar_ant[8];                             // SNES $0107 a $010E: x, y e lado de quem saiu; a cena, x, y e lado de como se entrou
extern u8 mundo_lado(void);
extern u16 cena_anterior;                          // main.c: escuro com os roteiros rodando, antes de clarear
extern u16 fita_ate;                        // fita_toca para neste quadro da fita (0: ate o fim)
extern u8 fita_pula;                        // quadros pretos a pular na volta ao titulo

// menu.c
#define ESPACO 79                           // codigo da letra "espaco"
extern u8 modo_espera, nome_heroi[8][6];
void jogo_novo(void);
void nomes_inicia(void);
void da_nome(u8 heroi);

// mundo.c
#define MUNDO 0x1F0                         // a cena do mapa de 1000 d.C.; 0x1F1 = 600 d.C.
#define E_MUNDO(c) ((c) >= MUNDO && (c) < MUNDO + 8)
const Entrada *mundo(u8 qual, u8 x, u8 y, u8 dir);     // qual: 0 = 1000 d.C., 1 = 600 d.C.   // anda no mapa ate entrar num lugar

// main.c
u8 existe_cena(u16 n);
void corta_cena(bool escuro);
void muda_cena(u16 qual, u8 dir, u8 desvio, u8 x, u8 y);
void troca_grupo(void), menu_salva(void);   // C8 00 e C8 40
void da_nome(u8 heroi);                     // para a cena, abre a tela do nome e volta
extern u32 ouro;
extern u8 recomecar;                        // perdeu: volta ao comeco da historia
// batalha.c
extern u8 em_batalha;
extern u8 luta_pede[3];
void batalha_limpa(void);                   // cena nova: ninguem inscrito
void batalha_inscreve(u8 o, u8 id, u8 vaga);    // 83: o objeto o e o inimigo id na vaga
u8 batalha_vez(u16 bits);                     // D8: TRUE quando a batalha acabou
void batalha_quadro(void);
u16 batalha_sprites(u16 n);
u16 objetos_tile_efeito(u16 n);             // parte 12: tiles para os efeitos das tecnicas (objetos.c)
void batalha_novo_jogo(void);
void objetos_luta(bool entra); void objetos_solta(void);
typedef struct { s16 hp, mp; u16 hpm, mpm; u32 xp; u8 nv, mais[5]; } Status;    // o que a batalha guarda de cada heroi (mais: forca, pontaria, defesa magica, velocidade, vigor)
void ficha_de(u8 k, Status *f);
u32 xp_falta(u8 k);                         // NEXT do status
enum { A_FORCA, A_VIGOR, A_VELOCIDADE, A_MAGIA, A_PONTARIA, A_EVASAO, A_DEFESA_MAGICA, A_ATAQUE, A_DEFESA };   // a ordem do SNES (7E2600 + 0x36)
void atributos_de(u8 k, u8 *a);             // os 9 de agora: ficha + niveis + acessorio; ataque e defesa com o equipamento (batalha.c)
void ganha_item(u8 i);                      // roteiro.c
void perde_item(u8 i);
u8 cura_heroi(u8 k, u8 o_que, u16 quanto, u8 reviver);   // 0x80 HP, 0x40 MP; quanto 0 = tudo; devolve 1 se mudou algo (batalha.c)                     // elmo, armadura, arma e acessorio de cada heroi (a ordem da ficha do SNES, +0x27)
void menu_jogo_com(void (*passo)(void), void (*volta)(void));   // parte 9: o mesmo menu no mapa do mundo
void menu_jogo(void); u8 jogo_salvo(void), menu_carrega(void);        // ha arquivo salvo?; a tela dos arquivos (TRUE = continua em destino)
extern s16 mundo_x, mundo_y; extern vu16 cena_atual;
extern struct Destino {u16 cena; u8 dir, desvio, x, y;} destino;
void loja_jogo(u8 n);                       // parte 11: loja (C8 80+n no roteiro)                       // botao X no campo (menu_tela.c)
extern u32 jogo_inicio;
extern vu8 pendente, sinal_manda; extern u8 perdidos_q, pode_adiantar, leve_modo; void copia_ja(void), sinal_liga(void), copia_se_der(u16 linhas), quadro_leve(void), rola_adianta(void); u16 linhas_agora(void); extern u16 pronto_em; u16 *rola_temp(u16 n);      // tela.c: a copia deste quadro espera o intervalo enquanto o seguinte ja anda
extern vu8 espera_copia;                    // tela.c
void cortes_volta(void);                    // as interrupcoes da tela de volta, depois de uma tela que pos as suas (tela.c)

#define TILE_CAIXA    TILE_LIVRE
#define TILE_TEXTO    (TILE_CAIXA + N_TILES_CAIXA)
#define TILE_MAO      (TILE_TEXTO + LINHAS_TEXTO * 64)
#define TILE_OBJ      (TILE_MAO + 4)
#define VAZIO         0xA000                // mapa em branco que substitui o fundo atras da caixa
extern u32 cen_pecas_de[PECAS_MAX];
extern u16 cen_pecas_para[PECAS_MAX], n_cen_pecas, cen_palavras;
typedef struct { const u16 *de; u16 para, n; } Coluna;         // coluna nova do cenario na fila: a copia salta 128 bytes por palavra
extern u8 n_cen_col; Coluna *rola_colunas(void);
void poe_copia(const void *de, u16 para, u16 n);       // memoria de video, de 2 em 2 bytes: a fila rapida (DMA_queueDma leva uns 1.300 ciclos por copia, esta uns 300)
extern s16 rola_par[2][4]; extern u8 rola_vez, mapa_rola;   // a rolagem que vai na fila (rola.c)
#endif

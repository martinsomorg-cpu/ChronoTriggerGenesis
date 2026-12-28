// O motor do mapa-mundi traduzido da ROM (mundo_rom.s) e o que e escrito a mao (mundo.c) conversam por aqui
#ifndef MUNDO_MOTOR_H
#define MUNDO_MOTOR_H
// tabelas dos mapas em pedacos de 16 bytes sem repetir (mundo_jogo.py, paginas): na frente, onde comeca cada pedaco
#define PAG8(t, i)  (((const u8 *)(t))[((const u16 *)(t))[(u16)(i) >> 4] + ((i) & 15)])
#define PAG16(t, i) (*(const u16 *)((const u8 *)(t) + ((const u16 *)(t))[(u16)(i) >> 3] + (((i) & 7) << 1)))
#ifndef MR_CODIGO
#define MR_CODIGO
#define MR_DADOS
#endif
#define MR_MEMORIA 0x1E04                       // a memoria do SNES de 0000 a 1E03, de tras para a frente
#define MR_LISTA_A 0x500                        // as listas de entradas e gatilhos moram num pedaco que o mapa nao usa
#define MR_LISTA_C (MR_LISTA_A + 562)
#define MR_LISTA_B (MR_LISTA_C + 128)
#define MR_LISTA_D (MR_LISTA_B + 64)
extern u8 *mr_base, mem[], mr_grupo[], mr_config1e, mr_nome_pecas, mr_fora;
typedef struct {u8 tipo, r; s16 x, y; u16 h;} MrJanela;           // o recorte que o SNES faz por linha: 1 circulo, 2 oval (metade da altura), 3 capsula (h linhas entre as duas pontas), 4 cupula (embaixo, metade)
extern MrJanela mr_jan[2]; void mr_circulo(u8 r); extern struct MrEfeitos {u8 cortina, ruido, ruido_em, grade; u16 grade_em; u8 onda, onda_a; s16 onda_v; u16 onda_f;} mr_ef;
extern u16 mr_a916;
extern const u8 *mr_roteiro, *mr_roteiro_ram, *mr_roteiro_c2;      // ja descontado o endereco
extern struct MrTroca {u16 A, X, Y; u8 AL, AH, C, Z; u32 pc;} mr;
u8 mr_le(u32 a); u16 mr_le2(u32 a); void mr_poe_em(u32 a, u8 v); void mr_porta(u16 p, u8 v); void mr_erro(u32 a);
void mr_chao(void), mr_zona(void), mr_poe(void), mr_redesenha(void), mr_som(void), mr_abre(void), mr_janela(void), mr_poe_celula(void), mr_copia_bloco(void), mr_desenha_bloco(void),
     mr_nome_abre(void), mr_nome_passo(void), mr_nome_desenha(void), mr_nome_apaga(void), mr_abre_pacote(void), mr_efeito(void), mr_anima(void), mr_tarefa_cores(void), mr_nasce_(void), mr_vai_(void), mr_tarefa_(void); bool mr_rapido(void); extern bool mr_so_regras;
void mr_quadro_(void), mr_limpa_(void), mr_semeia_(void);      // com a5 = mr_base: chamar por mr_chama
void mr_chama(void (*f)(void));
#endif

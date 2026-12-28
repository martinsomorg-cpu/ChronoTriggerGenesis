// Regras da luta traduzidas da ROM (ferramentas/regras.py) e o que elas pedem ao motor (src/regras.c).
#ifndef REGRAS_H
#define REGRAS_H
#define REGRAS_MEM 4640                      // a memoria das regras durante a luta: um pedaco da memoria da fita (objetos.c). De tras para a frente; depois dela, 32 bytes com os registradores
#define REGRAS_PILHA 1022                    // e a pilha das regras, que correm no tempo que sobra de cada quadro
#define REGRAS_FICA 610                      // fichas e tecnicas dos 7 herois, no formato do SNES (7E:2600)
extern u16 *regras_pilha; extern u8 *regras_base, regras_fica[REGRAS_FICA]; extern vu32 regras_ruim;
#ifndef REGRAS_ROM
#define M regras_base
#endif
#define REG_(k) (*(u16 *)(M + 1 + 2 * (k)))
#define gA REG_(0)
#define gAL REG_(1)
#define gAH REG_(2)
#define gX REG_(3)
#define gY REG_(4)
#define gZ REG_(5)
#define gN REG_(6)
#define gC REG_(7)
#define gV REG_(8)
#define REGRAS_LISTA(F) F(regras_luta) F(regras_posicao) F(regras_area) F(regras_pronto) F(regras_tira) F(regras_alvos) F(regras_move) F(regras_passo) F(regras_partes) F(regras_caixas) F(regras_tec1) F(regras_tec2) F(regras_tec3) \
    F(golpe_r_zera) F(golpe_r_zera2) F(golpe_r_quem) F(golpe_r_carrega) F(golpe_r_lista) F(golpe_r_objetos) F(golpe_r_cores) F(golpe_r_contas) F(golpe_r_trilhas) F(golpe_r_move) F(golpe_r_caminho) F(golpe_r_segue) F(golpe_r_rastro)
#define DECLARA_(n) void n##_(void);
REGRAS_LISTA(DECLARA_)                       // as traduzidas: so por regras_chama, que prepara o registrador da memoria
void servico(void); void fim_luta(void); void mensagem(void); void aviso(void); void le_controle(void); void som(void);
void luta_demo(void); void itens_nada(void); void itens_devolve(void); void item_devolve(void); void item_ganha(void); void g_nada(void); void g_comando80(void);

#ifndef REGRAS_ROM
#include "regras_mapa.h"
#define LUTA __attribute__((section(".banco11c"), noinline))      // no banco das regras: so com ele a vista (regras_abre)
#define LUTAD __attribute__((section(".banco11")))
extern u8 *regras_fora(u16 a) __attribute__((error("endereco do SNES sem lugar na memoria das regras")));
// S(0x5E30) e o byte 7E:5E30 do SNES. Quem usa comeca com MEMORIA;
typedef u16 __attribute__((may_alias)) mem16;
#define MEMORIA u8 *const RB_ = regras_base; (void)RB_
#define REGRAS_BASE RB_
#define P(a) ((u8 *)ONDE(a) - (a))
#define S(a) (*P(a))
#define SX(a, i) (*(P(a) - (i)))
#define S16(a) (*(mem16 *)(P(a) - 1))           // a par
#define S16X(a, i) (*(mem16 *)(P(a) - (i) - 1))   // a + i par
// ficha do heroi k, byte o (7E:2600 + 0x50 * k + o)
#define FICHA(k, o) regras_fica[REGRAS_FICA - 1 - (o) - 0x50 * (k)]
static inline u16 ficha16(u8 k, u8 o) { const u8 *p = &FICHA(k, o); return p[-1] << 8 | p[0]; }
static inline void ficha_poe16(u8 k, u8 o, u16 v) { u8 *p = &FICHA(k, o); p[0] = v; p[-1] = v >> 8; }
enum {F_HP = 3, F_HPM = 5, F_MP = 7, F_MPM = 9, F_ATRIB = 0x0B, F_NIVEL = 0x12, F_XP = 0x13, F_EQUIPO = 0x27, F_XP_FALTA = 0x2B, F_TP_FALTA = 0x2D, F_CONTA = 0x36, F_ATAQUE = 0x3D, F_DEFESA, F_HPT};
#define SABE(k) regras_fica[REGRAS_FICA - 1 - 0x230 - (k)]         // 7E:2830: quantas tecnicas o heroi sabe

enum {R_PARADA, R_CORRE, R_PEDE, R_FIM};
enum {S_CENA, S_ESPERA = 3, S_ACAO, S_TIRA = 6, S_VENCEU = 8, S_PERDEU, S_TEXTO, S_AVISO};       // o que as regras pedem ao motor; os outros servicos sao delas mesmas
typedef struct { u8 obj, id, parado, oculto; } Quem;      // obj NADA: ninguem; parado: tipo 6 do mapa, que nao sai do lugar; oculto: o que some sem se desfazer
extern Quem quem_luta[11];
extern vu8 regras_estado; extern u8 regras_pedido, regras_arg, luta_partes;
u8 banco5(u8 regras); u8 luta_adianta(void); void luta_sobra(void); void regras_chama(void (*f)(void)); void regras_varias(void (*const *f)(void)); void regras_limpa(void (*f)(void)); void regras_protege(void (*f)(void)); void regras_corre(void); void regras_comeca(void); void regras_sons(void);
void regras_prepara(u16 bits); void regras_guarda(void);          // LUTA: so com o banco das regras
void luta_mapa(void);                       // objetos.c: por onde se anda, casa a casa (7E:7BFD)
extern u8 tec_cod[20], tec_ent[20], tec_n; extern u16 itens_vaga[3];
void tec_lista(u8 p); bool tec_pode(u8 linha, u8 p); void itens_lista(u8 topo); u8 combos(void); u8 item_modo(u8 id);      // LUTA
#define CHAMA(f) regras_protege(f##_)
void ficha_refaz(u8 k);
#endif
#endif

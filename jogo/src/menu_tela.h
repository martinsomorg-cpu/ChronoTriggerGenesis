// O menu traduzido da ROM (menu_rom.s, feito por ferramentas/menu_regras.py) e o motor dele (menu_tela.c).
#ifndef MENU_TELA_H
#define MENU_TELA_H
extern u8 *menu_base, regras_fica[], mem[], menu_lixo[]; extern u32 menu_texto[];
#define lixo menu_lixo
#define MG_(k) (*(u16 *)(menu_base + 1 + 2 * (k)))
#ifndef MENU_NATIVO                          // dentro do traduzido a base fica no registrador a5
#undef MG_
#define MG_(k) (*(u16 *)(M + 1 + 2 * (k)))
#endif
#define gA MG_(0)
#define gAL MG_(1)
#define gAH MG_(2)
#define gX MG_(3)
#define gY MG_(4)
#define gZ MG_(5)
#define gN MG_(6)
#define gC MG_(7)
#define gV MG_(8)
typedef struct { u16 onde; void (*f)(void); } MenuTarefa;
extern void (*const menu_etapas[256])(void); extern const MenuTarefa menu_tarefas[];
u8 *menu_longe(u16 a); u8 *menu_prova(u16 a, u16 i); u8 menu_le(u32 a); u16 menu_le2(u32 a); void menu_copia(u32 de, u32 para, u16 n); void menu_copia_tras(u16 de, u16 para, u16 n);
u8 menu_sram_le(u16 a); void menu_sram_poe(u16 a, u8 v); void menu_poe(u32 a, u8 v); void menu_porta(u16 o, u8 v); void menu_erro(u32 p);
void mt_espera(void); void mt_espera_n(void); void mt_acaba(void); void mt_sai(void); void mt_recomeca(void); void mt_limpa(void); void mt_letras(void); void mt_zera(void); void mt_copia_ff(void); void mt_video(void);
void mt_cores(void); void mt_letra(void); void mt_controle(void); void mt_bonecos(void); void mt_boneco(void); void mt_bonecos_volta(void); void mt_bonecos_some(void); void mt_decimal(void); void mt_som(void); void mt_abre(void);
void mt_copia_pronta(void); void mt_troca_some(void); void mt_janela(void); void mt_numeros(void); void mt_confere(void); void mt_soma(void); void mt_algarismos(void);
void mt_inicia_(void); void mt_janela_cores_(void); void mt_apaga_(void); void mt_mata_(void); void mt_troca_estado_(void); void mt_refaz_(void); void mt_limpa_itens_(void); void mt_golpes_menu_(void);
#endif

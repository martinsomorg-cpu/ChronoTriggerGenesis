#ifndef MUNDO_H
#define MUNDO_H
typedef struct {s16 x, y; u16 tile; u8 atr; u32 quadro;} MrDesenho;
#define MR_RESTO (512 + 64 * sizeof(MrDesenho) + 256)
extern MrDesenho *mr_fila; extern u8 mr_qual; typedef struct {u8 meio[128], prox[66]; u16 feito;} MrSobra; extern MrSobra *mr_sobra;      // mora logo depois da memoria do SNES
#define mr_prox (mr_sobra->prox)
#define mr_meio (mr_sobra->meio)      /* meia largura do circulo a cada distancia do centro, pela mesma conta do SNES */
extern u16 mr_n; extern u32 mr_ruim[2]; extern u8 mr_n_ruim;
void mr_abre_mapa(u8 n); void mr_entra(u8 n, u8 cx, u8 cy, u8 lado); void mr_sai(void); void mr_memoria(void *m, u8 *resto); void mr_cores_grupo(void); void mr_roteiro_d(u8 k); void mr_cores(void); void mr_quadro(void); u8 mr_celula(u8 camada, u16 i);
// o que o motor pede ao desenho
void mundo_celula(u8 x, u8 y); void mundo_redesenha(void); void mundo_efeito(u32 pc); void mundo_pacote(u32 pc); void mundo_nome(u8 n); bool mundo_letra(u8 *largura);
void mundo_som(u8 c, u8 a, u8 b, u8 d); void mundo_video(u32 de, u16 para, u16 n); u8 mundo_cores(u16 a);
#endif

// Formato dos filmes de ferramentas/filme_md.py e as pecas que as partes usam.
#ifndef FILME_H
#define FILME_H
#include <genesis.h>
#include "m7_giro.h"
typedef struct { u16 t; s16 v; s32 passo; } Trecho;                                            // de t em diante: v + passo (16.16) por quadro
typedef struct { const u16 *figura, *corridas; u16 t, bloco, n, nada; } Uso;                    // figura carregada no quadro t; corridas: pares (primeiro bloco no banco, quantos)
typedef struct { const void *dados; u16 tipo, ate, ini, nada; } Parte;                          // tipo 0 = giro; os outros em filme_parte
typedef struct { const Parte *partes; const Uso *usos; const u8 *lista; const u16 *cores, *ordem, *escritas; u16 n, n_usos; } Filme;
typedef struct { const u8 *const *tex; const u16 *cor; const GiroForma *const *formas; const u16 *eventos, *sobre; const Trecho *caminho[5]; u16 n, sombra; } CenaGiro;
typedef void FilmeParte(const void *dados, u16 ini, u16 ate); extern FilmeParte *const filme_parte[];
u16 filme_relogio(void); s16 filme_valor(const Trecho **p, u16 t); void filme_intervalo(u16 espaco); extern u16 filme_cores_ate; extern bool filme_corte; u16 filme_sprites(u16 t, VDPSprite *l); bool filme_quadro(u16 ate); void filme_solta(void);
#endif

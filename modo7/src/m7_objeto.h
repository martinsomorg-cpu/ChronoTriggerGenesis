// Terceira parte do motor de Mode 7: um objeto solto, de ate 48 x 48 pontos, que gira e muda de tamanho a 60 quadros por segundo, na resolucao cheia.
#ifndef M7_OBJETO_H
#define M7_OBJETO_H
#include <genesis.h>
#define M7O_OUTRA (16384 - 37 * 128)     // distancia entre as duas tabelas da textura: o mesmo desenho em cada metade do byte; as fileiras vazias entre elas servem as duas
#define M7O_BYTES 1152                  // 36 blocos: 4 sprites de 24 x 24
// tex: 128 x 128 pontos com o centro do objeto em (64, 64), duas copias seguidas: a cor na metade alta do byte e na baixa (ferramentas/objeto.py).
// a b c d: a matriz do SNES (256 = 1 para 1): ponto da textura = (a * x + b * y, c * x + d * y), contado do centro
void m7_objeto(u8 *blocos, const u8 *tex, s16 a, s16 b, s16 c, s16 d);
u16 m7_objeto_sprites(VDPSprite *s, s16 x, s16 y, u16 atributo);     // os 4 sprites com o centro em (x, y); falta so o "link"
#endif

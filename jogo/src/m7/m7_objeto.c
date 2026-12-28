#include "m7_objeto.h"
extern void m7_objeto_linhas(const u16 *codigo, u8 *dest, const u8 *tex, s32 u, s32 v, s16 b, s16 d, u16 n);
#define ABS(v) ((v) < 0 ? -(v) : (v))
void m7_objeto(u8 *out, const u8 *tex, s16 a, s16 b, s16 c, s16 d)
{
    static u16 codigo[24 * 5 + 6 * 2 + 1]; u16 *p = codigo, i, n; u16 alcance = max(ABS(a) + ABS(b), ABS(c) + ABS(d)); s16 u, v, meio;
    memset(out, 0, M7O_BYTES);
    meio = alcance <= 2 * 336 ? 24 : alcance <= 1000 ? 16 : 8; n = meio * 2;               // longe, o objeto so ocupa o miolo; o alcance nunca sai da textura
    if (alcance > 2000) {               // muito longe (menos de 8 pontos): ponto a ponto, com limite
        u16 j; for (j = 4; j < 12; j++) for (i = 4; i < 12; i++) {
            s16 x = (((s32)a * (s16)(i - 8) + (s32)b * (s16)(j - 7)) >> 8) + 64, y = (((s32)c * (s16)(i - 8) + (s32)d * (s16)(j - 7)) >> 8) + 64; u8 *q;
            if (x < 0 || y < 0 || x > 127 || y > 127) continue;
            q = out + (((i + 16) >> 3) * 3 + ((j + 16) >> 3) % 3 + (j >= 8 ? 18 : 0)) * 32 + ((j & 7) << 2) + ((i & 7) >> 1); *q |= tex[(y << 7) + x + (i & 1 ? M7O_OUTRA : 0)];
        }
        return;
    }
    // o caminho de uma fileira e o mesmo em todas: vira um programa, e cada fileira so muda o ponto de partida
    { s32 fu = -(s32)a * meio + 128, fv = -(s32)c * meio + 128;
      for (i = 0; i < n; i += 2) {
        u = fu >> 8; v = fv >> 8; fu += a; fv += c; *p++ = 0x1028; *p++ = (v << 7) + u;                       // move.b o(a0),d0
        u = fu >> 8; v = fv >> 8; fu += a; fv += c; *p++ = 0x8028; *p++ = M7O_OUTRA + (v << 7) + u; *p++ = 0x14C0;     // or.b o(a0),d0 / move.b d0,(a2)+
        if ((i & 7) == 6) { *p++ = 0x45EA; *p++ = 92; }                                            // lea 92(a2),a2: bloco do lado
      }
      *p = 0x4E75; }
    i = (24 - meio) >> 3;               // primeiro bloco usado, nas duas direcoes
    m7_objeto_linhas(codigo, out + (i * 3 + i) * 32, tex + 64 * 128 + 64, -(s32)b * (meio - 1), -(s32)d * (meio - 1), b, d, n | ((3 - i) * 8 << 8));
}
u16 m7_objeto_sprites(VDPSprite *s, s16 x, s16 y, u16 atributo)
{
    u16 i; for (i = 0; i < 4; i++, s++) { s->x = x + 128 - 24 + (i & 1) * 24; s->y = y + 128 - 24 + (i >> 1) * 24; s->size = SPRITE_SIZE(3, 3); s->attribut = atributo + i * 9; }
    return 4;
}

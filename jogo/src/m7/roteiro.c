#include "roteiro.h"
extern const u8 roteiros[];
#define BASE 0x3FAC                     // endereco do primeiro byte de dados/roteiros.bin no programa do SNES
#define W(q) ((q)[1] | (q)[2] << 8)
void roteiro_inicia(Roteiro *t, u16 a, u16 escala, u16 altura, u16 angulo, u16 horizonte)
{
    memset(t, 0, sizeof *t); t->p = roteiros + a - BASE; t->r[0] = escala; t->r[2] = altura; t->r[5] = angulo; t->r[6] = horizonte;
}
void roteiro_quadro(Roteiro *t)
{
    const u8 *p = t->p; u16 o, w;
    while (!t->fim) {
        o = *p; w = W(p);
        if (o < 0x10) { t->r[o] = w; p += 3; }
        else if (o < 0x20) { t->r[o & 15] += w; p += 3; }
        else if (o == 0x90 || o == 0x91) {      // repete w vezes, uma por quadro
            u16 *v = &t->volta[o & 1];
            if (!*v) { *v = w; p = roteiros + W(p + 2) - BASE; }
            else if (--*v) p = roteiros + W(p + 2) - BASE; else p += 5;
            break;
        }
        else if (o == 0x80) {                    // repete w vezes, sem esperar
            u16 *v = &t->volta[0];
            if (!*v) { *v = w; p = roteiros + W(p + 2) - BASE; }
            else if (--*v) p = roteiros + W(p + 2) - BASE; else p += 5;
        }
        else if (o == 0xFC) { p++; break; }
        else if (o == 0xF1) p += 4;              // cortina (a cena cuida dela)
        else if (o == 0xF6) p += 5;              // efeito de som (idem)
        else if (o == 0xFA) { t->apaga |= w == 0x3495; p += 3; }
        else if (o == 0xF9) { t->livre = TRUE; p += 3; }
        else t->fim = TRUE;
    }
    t->p = p; t->n++;
}

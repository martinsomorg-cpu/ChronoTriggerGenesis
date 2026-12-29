// What the turning engine asks of the program that uses it: a place in RAM for the two pictures.
// In the game this memory is borrowed from other parts; here it is simply ours.
#ifndef M7_MEMORIA_H
#define M7_MEMORIA_H
#include <genesis.h>
#define M7_TELA 18432                   // two pictures of 9,216 bytes
#define M7_PRIVADA 4                    // used only by the scenes of the game
extern u32 m7_tela[M7_TELA / 4], m7_privada[M7_PRIVADA / 4];
#endif

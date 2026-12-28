#include "genesis.h"

__attribute__((externally_visible))
const ROMHeader rom_header = {
#if (ENABLE_BANK_SWITCH != 0)
    "SEGA SSF        ",
#elif (MODULE_MEGAWIFI != 0)
    "SEGA MEGAWIFI   ",
#else
    "SEGA SSF        ",         // cartucho com troca de bancos (o dos cartuchos regravaveis); ver src/bancos.c
#endif
    "(C)CTMD 2026.DEC",
    "CHRONO TRIGGER                                  ",
    "CHRONO TRIGGER                                  ",
    "GM CTMD0001-01",
    0x000,
    "J6              ",         // controles de 3 e de 6 botoes
    0x00000000,
#if (ENABLE_BANK_SWITCH != 0)
    0x003FFFFF,
#else
    0x003FFFFF,
#endif
    0xE0FF0000,
    0xE0FFFFFF,
    "RA",
    0xF820,
    0x00200000,
    0x0020FFFF,
    "            ",
    "UNOFFICIAL FAN PORT, NOT FOR SALE       ",
    "JUE             "
};

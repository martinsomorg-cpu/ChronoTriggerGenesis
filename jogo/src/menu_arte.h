// Os desenhos do menu (menu_arte.c, gerado por ferramentas/menu_regras.py; banco 13, vaga 3).
#ifndef MENU_ARTE_H
#define MENU_ARTE_H
typedef struct { struct { s8 x, y; u16 t[4]; } p[4]; } MaQuadro;     // t: os 4 desenhos de 8x8, em metades da distancia ao comeco de menu_dados; 0xFFFF = desenho vazio; o primeiro 0xFFFE = nao ha peca
extern const u8 menu_dados[];               // as tabelas da ROM que o menu le (menu_rom.s, banco 12), com os desenhos dos bonecos e parte das tabelas daqui nos trechos que eram codigo do SNES
extern const u32 ma_tiles[1024 * 8], ma_b[], ma_letra[11 * 8], ma_bit[256], ma_obj[], ma_dig[];
extern const u16 ma_pal[256], ma_jan_pal[8][16], ma_jan2_pal[2][8][16], ma_cores[8][12], ma_jan_de[8][2][16][2], ma_onda_de[48][8];
extern const u8 ma_jan[], ma_onda[], ma_jan2[2][8][2][9][2][8], ma_jan7[8][2][256], ma_onde[8][256], ma_passos[8][80][2];
#define ma_estilo ((const u8 *)(ma_tiles + 8 * 0x300))
extern const MaQuadro ma_quadro[];
extern const u8 ma_itens[242 + 484 + 242 + 242 + 0x94];
#endif

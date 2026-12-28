// Porta de entrada das cenas de Mode 7: comando FF do roteiro -> cena. Este arquivo e tudo o que o jogo precisa chamar (ficha em MODULO.md).
#include "bancada.h"
const u8 *gate_grupo;                          // FF 9B: quem esta no grupo, na ordem (NULL = Crono, Frog e Lucca)
const VDPSprite bancada_vazia[1] = { { 0, 0, 0, 0 } };
void bancada_tela(void)
{
    VDP_setEnable(FALSE); VDP_setScreenWidth256(); VDP_setScreenHeight224(); VDP_setPlaneSize(64, 32, FALSE);
    VDP_setBGAAddress(0xC000); VDP_setBGBAddress(0xE000); VDP_setSpriteListAddress(0xD000); VDP_setHScrollTableAddress(0xD400); VDP_setWindowAddress(0xF000);
    VDP_setScrollingMode(HSCROLL_LINE, VSCROLL_PLANE); VDP_setHilightShadow(FALSE); VDP_setBackgroundColor(0);
    DMA_doVRamFill(0, 0, 0, 1); DMA_waitCompletion(); VDP_setAutoInc(2); VDP_setEnable(TRUE);
}
u16 m7_cena(u16 n, u16 era, u16 abertas)       // devolve: corrida 1 = ganhou, 2 = perdeu; relogio 0 a 6 ou 0xFFFF (desistiu); as outras 0; 0xFFFE = nao e daqui (02, 60, 63: a fita da abertura; outros: nao sao cenas)
{
    u16 r = 0;
    switch (n) {
        case 0x00: r = cena_corrida(TRUE); break;                // mapas 223 e 225
        case 0x07: cena_filme(filme_07); break;                  // "the future refused to change": volta depois de um botao; quem chamou reinicia o jogo
        case 0x23: cena_filme(filme_23); break;                  // a Black Omen (cena 107); a FF 63 e da fita da abertura
        case 0x2D: filme_segura = TRUE; cena_filme(filme_2D); filme_segura = FALSE; break;       // The End: nao volta sozinha
        case 0x61: { static const void *const p[] = { filme_161, filme_261, filme_361, filme_461, filme_561 }; cena_filme(p[era >= 1 && era <= 5 ? era - 1 : 0]); break; }        // era = pagina de nomes, 1 a 5
        case 0x09: r = cena_corrida(FALSE); break;               // a mesma sem turbo
        case 0x60: r = cena_demonstra(); break;                  // a corrida da demonstracao
        case 0x24: cena_objeto(); break;
        case 0x26: filme_efeitos = filme_efeitos_26; cena_filme(filme_26); filme_efeitos = 0; break;
        case 0x2A: filme_segura = TRUE; cena_filme(filme_2A); filme_segura = FALSE; break;       // The End: nao volta sozinha
        case 0x2B: cena_filme(filme_2B); break;
        case 0x2E: filme_segura = TRUE; cena_filme(filme_2E); filme_segura = FALSE; break;       // The End
        case 0x2F: filme_para = 11560 - 7621; cena_filme(filme_2E); filme_para = 0xFFFF; break;  // a 2E ate antes de os creditos rolarem
        case 0x80: case 0x81: case 0x82: case 0x83: cena_tunel(n & 3); break;
        case 0x9B: cena_gate(); break;                           // o portal depois da luta com o Magus (cena 172)
        default: return 0xFFFE;
    }
    VDP_setEnable(FALSE); return r;
}
#include "regras.h"
extern Corrida corrida;
u16 m7_pontos(void) { return corrida.pontos >> 1; }       // antes do m7_fecha

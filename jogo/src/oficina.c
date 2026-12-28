// tamanho:
#pragma GCC optimize ("Os", "no-tree-loop-distribute-patterns")
// O que ajuda a achar defeito: a linha da tela de erro e a oficina (segurar C ao ligar escolhe a cena onde o jogo comeca).
#include "jogo.h"
#include "versao.h"

static const char HEXA[17] = "0123456789ABCDEF";

static char *junta(char *t, const char *p) { while (*p) *t++ = *p++; *t = 0; return t; }
static char *hexa(char *t, u32 v, u8 n) { while (n--) *t++ = HEXA[v >> (n << 2) & 15]; *t = 0; return t; }
static char *decimal(char *t, u16 v) { char d[6]; u8 k = 0; do { d[k++] = '0' + v % 10; v /= 10; } while (v); while (k) *t++ = d[--k]; *t = 0; return t; }

// A tela de erro e a do MD Debugger (vem no SGDK): endereco, quem chamou, registradores e pilha. boot/sega.s poe por cima dela esta linha, com o que falta para achar o defeito. O jogo ja morreu: a memoria dele serve de rascunho
__attribute__((used, externally_visible)) void erro_linha(void)
{
    char *const t = (char *)0xE0FF0000, *q; const u16 c = cena_atual, p = mem[0]; const u8 b = em_batalha;
    q = junta(t, "CTMD " VERSAO " "); q = hexa(q, *(vu16 *)0x18E, 4); q = junta(q, b ? " BATTLE " : " SCENE "); q = decimal(q, c); q = junta(q, " STORY "); hexa(q, p, 2);
}

u8 oficina(void)                             // o jogo comeca em destino; devolve o ponto da historia
{
    static const char *const NOME[4] = {"SCENE  ", "X      ", "Y      ", "STORY  "}; static const u16 FIM[4] = {504, 128, 128, 256};
    u16 v[4] = {1, 0, 0, 0}, antes = 0xFFFF, b, j; u8 k, l = 0, conta = 0; char t[40], *q;
    VDP_drawText("CTMD " VERSAO "  CHOOSE A SCENE", 2, 2); VDP_drawText("UP DOWN: LINE   LEFT RIGHT: 1", 2, 4); VDP_drawText("A: +16   B: -16   START: GO", 2, 5); VDP_drawText("X AND Y 0: THE FIRST DOOR", 2, 6);
    while (TRUE)
    {
        j = JOY_readJoypad(JOY_1); b = j & ~antes; if (j != antes) conta = 0; else if (++conta > 24) { conta = 20; b = j & (BUTTON_LEFT | BUTTON_RIGHT); } antes = j;
        if (b & BUTTON_DOWN) l = (l + 1) & 3;
        if (b & BUTTON_UP) l = (l - 1) & 3;
        if (b & BUTTON_RIGHT) v[l]++;
        if (b & BUTTON_LEFT) v[l] += FIM[l] - 1;
        if (b & BUTTON_A) v[l] += 16;
        if (b & BUTTON_B) v[l] += FIM[l] - 16;
        v[l] %= FIM[l];
        for (k = 0; k < 4; k++) { t[0] = l == k ? '>' : ' '; q = junta(t + 1, NOME[k]); q = decimal(q, v[k]); junta(q, (k == 0 && !E_MUNDO(v[0]) && !existe_cena(v[0])) ? "  NOT IN THIS ROM" : "                 "); VDP_drawText(t, 2, 9 + k); }
        if (b & BUTTON_START && (E_MUNDO(v[0]) || existe_cena(v[0]))) break;
        SYS_doVBlankProcess();
    }
    destino.cena = v[0]; destino.dir = 1; destino.desvio = 0; destino.x = v[1]; destino.y = v[2];
    return v[3];
}

// tamanho:
#pragma GCC optimize ("O2", "no-tree-loop-distribute-patterns")
// O menu do jogo (X), as lojas, a troca do grupo, o nome e os arquivos salvos: o codigo do original traduzido da ROM (menu_rom.s, menu_regras.py)
// e, aqui, o que ele usa do aparelho: as tarefas (C2:81B7), o que o SNES faz no intervalo da TV (C2:840E), o controle, o som, a memoria do cartucho e a imagem.
// A imagem: o plano B tem as janelas (camada 2 do SNES, com o degrade por linha ja somado); o plano A tem as letras (camadas 1 e 3 juntas, com a
// rolagem por linha resolvida), um desenho por celula, refeito so quando muda; a gente e a mao sao sprites.
#include "jogo.h"
#include "retoma.h"
#define MENU_NATIVO
#include "regras.h"
#undef M
#undef S
#undef gA
#undef gAL
#undef gAH
#undef gX
#undef gY
#undef gZ
#undef gN
#undef gC
#undef gV
#include "menu_tela.h"
#include "menu_mapa.h"
#include "menu_arte.h"
#include "tabelas_rom.h"

#define VOLTA __attribute__((used, externally_visible))
#ifdef MEDE_MENU
#define NI __attribute__((noinline))       // na medida, cada parte aparece com o nome dela
#else
#define NI
#endif
#ifdef MEDE_MENU                            // a medida do menu: um anel de 44 amostras do lugar do programa (endereco / 32), logo depois da folha de texto. Nao gasta memoria fixa
#define ANEL_ ((u16 *)((u8 *)menu_texto + MENU_TEXTO))
void perfil_hint(void);
asm(".equ ANEL, menu_texto+8184\n.globl perfil_hint\nperfil_hint:\n movem.l %d0/%a0,-(%sp)\n move.l 10(%sp),%d0\n lsr.l #5,%d0\n lea ANEL,%a0\n adda.w (%a0),%a0\n move.w %d0,(%a0)\n lea ANEL,%a0\n addq.w #2,(%a0)\n cmpi.w #90,(%a0)\n bcs 1f\n move.w #2,(%a0)\n1: movem.l (%sp)+,%d0/%a0\n rte");
_Static_assert(MENU_TEXTO == 8184, "perfil_hint conta com este tamanho");
#endif
#define NF 5                                // tarefas com pilha propria ao mesmo tempo
#define PILHA_1 1064                        // bytes de pilha da tarefa principal e das outras (medido: 640 e 210)
#define PILHA 484
#define PILHA_DE(i) ((i) ? PILHA : PILHA_1)
#define N_JAN 536                           // desenhos do plano B
#define N_LETRA 704                         // desenhos do plano A
#define N_ONDA 96                            // a onda atras da troca de grupo da historia: os ultimos 96 das letras
#define T_ONDA (T_LETRA + N_LETRA - N_ONDA)
#define T_LETRA 1                           // 896 celulas do plano A
#define T_JAN (T_LETRA + N_LETRA)
#define T_OBJ (T_JAN + N_JAN)               // os 64 da mao e dos icones, os 10 algarismos
#define T_GENTE (T_OBJ + 74)                // 9 vagas de 16; depois delas, a outra copia dos desenhos de T_OBJ
typedef struct { u32 sp; u16 g[9], db; u32 pilha[]; } Fio;
typedef struct { u8 *p; u8 modo, reg, cont, faz, ligado, ja, junto, v[4]; } Canal;
typedef struct { u8 de, n, linha, y, vira; s8 desl; u8 a, b, c0, c1, f0, f1; const u16 *mapa; } Trecho;   // linhas seguidas da celula que saem da mesma linha do mapa; a e b: o que a janela esconde (a > b = nada); f0 a f1: o mesmo, quando sao colunas inteiras
typedef struct {
    u8 usos[N_JAN], de_luz[N_JAN], etiqueta[256];              // usos: a ultima volta em que cada desenho do plano B serviu; de_luz: com que claridade foi feito (posicao em luzes, mais 1; 0 = a pedra, que nao muda)
    u32 luzes[64]; u8 n_luzes;
    u32 luz[28]; u16 linha[28], pagina[256];        // pagina: onde mora o byte xx00 de cada pagina inteira da memoria do SNES (0 = procura na tabela)
    u8 pals[28];                                // as paletas em cada linha de celulas
    u16 w[32], onde[32];                        // a linha de janelas em andamento
vu16 pad, pad_t; u8 cego, calmo, agitado, sobra; u32 suja_t[4]; u8 larg_t[2], fila_t[2]; u32 letra_t[2]; u8 coluna_t, tudo_t, onde_t, pecas_t; } Tela;      // o texto da escolha do modo de luta (texto_anda): os desenhos que mudaram; quantas colunas de cada linha aparecem; em que linha do mapa ela esta (+ 1); os desenhos em que mt_letra escreveu desde a ultima copia, a coluna dela, e se a copia tem de ser conferida inteira
typedef struct { u16 bg3[16][32]; u8 luz[224]; } Fora;   // bg3: a parte de baixo do mapa da camada 3 (linhas 48 a 63), que o jogo carrega de lugares diferentes
_Static_assert(T_GENTE + 144 + 74 <= 0xC000 / 32, "menu: memoria de video");
_Static_assert(sizeof(Fio) * NF + PILHA_1 + PILHA * (NF - 1) + sizeof(Tela) <= sizeof(Objeto) * MAX_OBJ && sizeof(Objeto) * MAX_OBJ <= 6144, "menu: nao cabe na memoria das pessoas");
_Static_assert(sizeof(Fora) <= 1280, "menu: nao cabe na memoria emprestada de rola.c");
extern void *rola_empresta(void);
#define ONDA (M8(0x67) == 7)                 // a troca de grupo aberta pela historia

VOLTA u8 *menu_base, menu_db; VOLTA u8 menu_lixo[4]; VOLTA u32 menu_ruim[2]; VOLTA u8 menu_ruim_n; VOLTA u16 menu_pilha_max;
VOLTA vu16 menu_celulas, menu_feitas, menu_linhas; VOLTA vu8 menu_t[12];                       // linha da TV em que cada parte do quadro acabou
static Tela *T; static Fora *F;
static u16 *nome_a, *nome_b; static u8 (*troca1)[256], (*troca3)[64];      // nome_a: os mapas dos planos como estao na tela; as trocas de cor
// Memoria de copias do SGDK, que o menu nao usa. Um desenho do plano A vale para todas as celulas iguais, e fica guardado enquanto o lugar nao faz falta.
#define COPIAS 40                           // o que o menu pode pedir por quadro a fila de copias (tela.c tem 320 lugares): o resto dela e emprestado
#define FILA 50
typedef struct {
    u32 chave[N_LETRA]; u8 usos[N_LETRA], pals[N_LETRA]; u16 jan[N_JAN];        // pals: as paletas do desenho (PAL_BIT)
    u16 cor[4][16], cor_de[4][16]; u16 resumo[192]; u32 cor_soma[20]; u16 de3[48];                            // as 4 linhas de cores, quem usa cada cor, o resumo de cada linha dos mapas (64 de cada camada) e o de cada paleta do SNES
} Guardados;
static const u8 pal_bit[8] = {1, 2, 4, 8, 16, 32, 8, 128};                      // camada 1: um bit por paleta (3 e 6 juntas); a camada 3 inteira e o 64
typedef struct { u32 tiles[FILA][8], ordem[FILA][2], chave[32]; u16 mapa_b[896], pontas[8][32]; u8 tem[32]; } Pronto;
static Guardados *G; static Pronto *Q; static u32 linhas_a, linhas_b;
_Static_assert(sizeof(Objeto) * MAX_OBJ <= __builtin_offsetof(Guardados, de3) && !(MENU_FITA & 1) && !(MENU_TEXTO & 1) && !(sizeof(Fora) & 1) && !(sizeof(Tela) & 1) && !(sizeof(Pronto) & 1), "menu: as pessoas da cena esperam no comeco de G"); _Static_assert(sizeof(Guardados) <= 6144, "menu: nao cabe na memoria das copias"); _Static_assert(sizeof(Pronto) <= (320 - COPIAS) * 16, "menu: nao cabe na fila das copias");
static Fio *fio[NF], *fio_de[8]; static u8 fio_dono[NF], atual, fim, recomeca;
static struct { u8 dmap, bbad, banco; u16 a; } canal[8];
static struct { u8 comum_, opt_n_, n_evento_; } juntos;      // soltas, cada uma gastava dois bytes da memoria fixa
#define comum juntos.comum_
#define opt_n juntos.opt_n_
#define n_evento juntos.n_evento_
static u8 usa_b, sujo_b, sujo_cor, versao, viu, viu_ja, viu_l[28];          // viu: retratos (paletas 3 e 6) na tela; viu_l: em cada linha de celulas
static u16 dina_n, dina2;
extern u16 *dmaDataBuffer; extern DMAOpInfo *dmaQueues;
static u32 suja1[2], suja3[2], suja2, suja_b[2], tem_dina; static u8 suja_tudo, suja_dina, sujo_luz, na_passada, lin, col, linha_b;
static u32 soma_ant;
static u8 seta_pal; static u8 linha_obj[8];                     // em que linha de cores (2 ou 3) esta cada paleta dos bonecos
static u8 mapa_obj[8][16]; static u16 n_spr, base3[4]; static u32 soma_deg; static u8 versao_cor, versoes[4];
static u32 sp_volta;

#define FIM_(a) (MENU_ONDE(a) - (a))           // o byte 'a' da memoria do SNES (o seguinte mora uma posicao antes)
#define M8(a) (*FIM_(a))
#define M16(a) (*(u16 *)(FIM_(a) - 1))     // endereco par
extern u8 *objetos_empresta(void); extern void objetos_devolve(void); extern void *fita_memoria(void);

u8 *menu_longe(u16 a); void mt_poe_letra(void); void mt_retangulo(void);
// ------------------------------------------------------------------ memoria
void zera_tudo(void *p, u32 n);             // n par, p par
asm(".globl zera_tudo\nzera_tudo:\n move.l 4(%sp),%a0\n move.l 8(%sp),%d0\n adda.l %d0,%a0\n movem.l %d2-%d7/%a2-%a6,-(%sp)\n moveq #0,%d1\n moveq #0,%d2\n moveq #0,%d3\n moveq #0,%d4\n moveq #0,%d5\n moveq #0,%d6\n moveq #0,%d7\n move.l %d1,%a1\n move.l %d1,%a2\n move.l %d1,%a3\n move.l %d1,%a4\n move.l %d1,%a5\n move.l %d1,%a6\n"
    " divu #104,%d0\n jra 2f\n1: movem.l %d1-%d7/%a1-%a6,-(%a0)\n movem.l %d1-%d7/%a1-%a6,-(%a0)\n2: dbra %d0,1b\n swap %d0\n lsr.w #1,%d0\n jra 4f\n3: move.w %d1,-(%a0)\n4: dbra %d0,3b\n movem.l (%sp)+,%d2-%d7/%a2-%a6\n rts\n");
static const struct { u16 ini, fim, pos; u8 reg; } regiao[] = MENU_REGIOES;
static const struct { u32 ini, fim; const u8 *p; } rom_de[] = MENU_ROM;
#ifdef PERFIL
static u32 ruim_de; VOLTA u32 menu_ruim_de[2];       // a ROM de medir precisa de 6 bytes
#else
static u32 ruim_de; VOLTA u32 menu_ruim_de[2];
#endif
VOLTA void menu_erro(u32 p) { u8 i; for (i = 0; i < menu_ruim_n; i++) if (menu_ruim[i] == p) return; if (menu_ruim_n < 2) { menu_ruim_de[menu_ruim_n] = ruim_de; menu_ruim[menu_ruim_n++] = p; } }
__attribute__((used, externally_visible)) u16 *pagina;
static u8 *acha(u16 a, u16 *resta)          // o lugar do byte (o seguinte mora uma posicao antes) e quantos cabem dali em diante
{
    static u8 antes, antes2; u16 i = antes, k;
    for (k = 0; k < sizeof(regiao) / sizeof(*regiao) + 2; k++, i = k == 1 ? antes2 : k - 2) if (a >= regiao[i].ini && a <= regiao[i].fim)
    {
        if (i != antes) { antes2 = antes; antes = i; }
        u8 *const b = regiao[i].reg == 0 ? menu_base : regiao[i].reg == 1 ? (u8 *)menu_texto + MENU_TEXTO - 1 : regras_fica + 610 - 1;
        *resta = regiao[i].fim + 1 - a;
        return b - regiao[i].pos - (a - regiao[i].ini);
    }
    *resta = 0; return NULL;
}
static u8 *direto(u16 a, u16 n)             // o lugar de n bytes seguidos, pela tabela de paginas; NULL = nao da para garantir
{
    const u16 z = a + n - 1, g = pagina[a >> 8], q = pagina[z >> 8]; const u16 p = g - (u8)a;
    return g && q && z >= a && (u16)(p - (u16)(q - (u8)z)) == n - 1 ? (u8 *)(0xFFFF0000UL | p) : NULL;
}
static const u8 *na_rom(u32 a)
{
    static u8 ult; u16 i = ult, k;
    for (k = 0; k <= sizeof(rom_de) / sizeof(*rom_de); k++, i = k - 1) if (a >= rom_de[i].ini && a < rom_de[i].fim) { ult = i; return rom_de[i].p + (a - rom_de[i].ini); }
    return NULL;
}
VOLTA __attribute__((noinline, used)) u8 *longe_ruim(u16 a, u32 de)
{
    u16 r; u8 *p; if ((a >= 0x1600 && a < 0x1800) || (a >= 0x2882 && a < 0x2900)) { *(u32 *)menu_lixo = 0; return menu_lixo + 1; }
    p = acha(a, &r); ruim_de = de; if (p) return p;
    if ((a < 0x1600 || a >= 0x1800) && (a < 0x2882 || a >= 0x2900)) menu_erro(0x7E0000UL | a);       // 1640: a lista de tecnicas da luta, que aqui a luta monta sozinha
    memset(menu_lixo, 0, 4); return menu_lixo + 1;
}
// menu_longe: onde mora o byte a da memoria do SNES (a tabela "pagina" da o fim de cada pagina de 256; 0 = pagina que nao existe inteira)
asm(".globl menu_longe\nmenu_longe:\n moveq #0,%d0\n moveq #0,%d1\n move.b 6(%sp),%d1\n add.w %d1,%d1\n move.l pagina,%a0\n move.w (%a0,%d1.w),%d1\n beq.s 1f\n move.b 7(%sp),%d0\n sub.w %d0,%d1\n"
    " moveq #-1,%d0\n move.w %d1,%d0\n rts\n1: move.l (%sp),-(%sp)\n moveq #0,%d0\n move.w 10(%sp),%d0\n move.l %d0,-(%sp)\n jsr longe_ruim\n addq.l #8,%sp\n rts\n");
VOLTA __attribute__((noinline)) u8 *menu_prova(u16 a, u16 i)
{
#ifdef ESPIA
    if ((u16)(a + i) == ESPIA) { static u8 k; ruim_de = (u32)__builtin_return_address(0); menu_erro(0xDD000000UL | (u32)++k << 16 | a); }
#endif
    return menu_longe(a + i);
}
VOLTA __attribute__((noinline)) u8 le_devagar(u32 a)
{
    ruim_de = (u32)__builtin_return_address(0);
    const u8 b = a >> 16;
    if (b == 0x7E || (!b && (u16)a < 0x2000)) return *menu_longe(a);
    if (b == 0x7F) return mem[a & 0x1FF];
    if (b == 0x30) return menu_sram_le(a);
    { const u8 *p = na_rom(a); if (p) return *p; }
    menu_erro(a); return 0;
}
VOLTA u16 le2_devagar(u32 a) { return menu_le(a) | menu_le((a & 0xFF0000) | (u16)(a + 1)) << 8; }
// menu_le e menu_le2: as tabelas de FF:B000, C2:8000 e CC:0000 e a memoria saem daqui mesmo; o resto vai para a procura
_Static_assert(sizeof(rom_FFB000) == 0x4E00 && sizeof(rom_C28000) == 0x7E10 && sizeof(rom_CC0000) == 0x4400, "menu: menu_le conta com estes tamanhos");
#define ACHA_ROM(fim, falta) " moveq #0,%d1\n move.w 6(%sp),%d1\n move.b 5(%sp),%d0\n cmp.b #0xFF,%d0\n jne 1f\n sub.w #0xB000,%d1\n cmp.w #0x4E00-" fim ",%d1\n jcc " falta "\n lea rom_FFB000,%a0\n adda.l %d1,%a0\n jra 5f\n" \
    "1: cmp.b #0xC2,%d0\n jne 2f\n sub.w #0x8000,%d1\n cmp.w #0x7E10-" fim ",%d1\n jcc " falta "\n lea rom_C28000,%a0\n adda.l %d1,%a0\n jra 5f\n" \
    "2: cmp.b #0xCC,%d0\n jne " falta "\n cmp.w #0x4400-" fim ",%d1\n jcc " falta "\n lea rom_CC0000,%a0\n adda.l %d1,%a0\n5:\n"
asm(".globl menu_le\nmenu_le:\n cmp.b #0x7E,5(%sp)\n jeq 7f\n" ACHA_ROM("0", "le_devagar") " move.b (%a0),%d0\n rts\n"
    "7: moveq #0,%d0\n moveq #0,%d1\n move.b 6(%sp),%d1\n add.w %d1,%d1\n move.l pagina,%a0\n move.w (%a0,%d1.w),%d1\n jeq le_devagar\n move.b 7(%sp),%d0\n sub.w %d0,%d1\n moveq #-1,%d0\n move.w %d1,%d0\n move.l %d0,%a0\n move.b (%a0),%d0\n rts\n"
    ".globl menu_le2\nmenu_le2:\n" ACHA_ROM("1", "le2_devagar") " move.b 1(%a0),%d0\n lsl.w #8,%d0\n move.b (%a0),%d0\n rts\n");
VOLTA void menu_poe(u32 a, u8 v) { const u8 b = a >> 16; if (!b && (u16)a >= 0x2000) menu_porta(a, v); else if (b == 0x7E || !b) *menu_longe(a) = v; else if (b == 0x7F) mem[a & 0x1FF] = v; else if (b == 0x30) menu_sram_poe(a, v); else menu_erro(a); }
void sram_le_bloco(u16 pos, u8 *para, u16 n);
static void copia_vira(u8 *d, const u8 *o, u16 n)      // o bloco entra de tras para a frente: d e o lugar do primeiro byte
{
    u16 k; d++;
    asm volatile("move.w %2,%3\n lsr.w #4,%3\n jra 2f\n1:\n .rept 16\n move.b (%1)+,-(%0)\n .endr\n2: dbra %3,1b\n and.w #15,%2\n jra 4f\n3: move.b (%1)+,-(%0)\n4: dbra %2,3b" : "+a"(d), "+a"(o), "+d"(n), "=&d"(k) : : "cc", "memory");
}
// menu_copia: ate 32 bytes, da memoria para a memoria, sem virar a pagina de 256: aqui mesmo, byte a byte como o MVN; o resto em copia_devagar
asm(".globl menu_copia\nmenu_copia:\n cmp.b #0x7E,5(%sp)\n jne copia_devagar\n cmp.b #0x7E,9(%sp)\n jne copia_devagar\n move.w 14(%sp),%d0\n cmp.w #32,%d0\n jhi copia_devagar\n moveq #0,%d1\n move.b 11(%sp),%d1\n add.w %d1,%d0\n cmp.w #256,%d0\n jhi copia_devagar\n"
    " move.l pagina,%a0\n moveq #0,%d0\n move.b 10(%sp),%d0\n add.w %d0,%d0\n move.w (%a0,%d0.w),%d0\n jeq copia_devagar\n sub.w %d1,%d0\n moveq #-1,%d1\n move.w %d0,%d1\n move.l %d1,%a1\n"
    " move.w 14(%sp),%d0\n moveq #0,%d1\n move.b 7(%sp),%d1\n add.w %d1,%d0\n cmp.w #256,%d0\n jhi copia_devagar\n moveq #0,%d0\n move.b 6(%sp),%d0\n add.w %d0,%d0\n move.w (%a0,%d0.w),%d0\n jeq copia_devagar\n sub.w %d1,%d0\n moveq #-1,%d1\n move.w %d0,%d1\n move.l %d1,%a0\n"
    " addq.l #1,%a0\n addq.l #1,%a1\n moveq #32,%d0\n sub.w 14(%sp),%d0\n add.w %d0,%d0\n jmp 1f(%pc,%d0.w)\n1: .rept 32\n move.b -(%a0),-(%a1)\n .endr\n rts\n");
VOLTA __attribute__((noinline)) void copia_devagar(u32 de, u32 para, u16 n)
{
    const u32 quem_ = (u32)__builtin_return_address(0);
#ifdef MEDE_COPIA
    { u32 *const c_ = (u32 *)((u8 *)menu_texto + MENU_TEXTO); if (*c_ < 60) { c_[1 + 2 * *c_] = de << 16 | (u16)para; c_[2 + 2 * *c_] = (u32)n << 16 | (u16)(quem_ >> 1); } ++*c_; }
#endif
    const u8 bd = de >> 16, bp = para >> 16; u16 r, s, k;
    if (!bp && n < 17 && (u16)para < 0xF0 && bd >= 0xC0) { const u8 *o = na_rom(de); if (o) { u8 *d = &M8((u16)para); while (n--) *d-- = *o++; return; } }      // os pares de numeros das janelas, da ROM para a pagina zero
    if (bp == 0x7E || (!bp && (u16)para < 0x2000))
    {
        u8 *d = direto(para, n); r = n; if (!d) d = acha(para, &r);
        if (d && r >= n)
        {
            if (bd == 0x7E || !bd) { const u8 *o = direto(de, n); s = n; if (!o) o = acha(de, &s); if (o && s >= n)
            {
                const u16 a = de, b = para;
                if (b == a + 2 && !(n & 1) && !((u32)d & 1) == !((u32)o & 1) && ((u32)d & 1)) { u16 v = *(u16 *)(o - 1), *w = (u16 *)(d + 1); u32 *q = (u32 *)w; const u32 vv = (u32)v << 16 | v; for (k = n >> 5; k; k--) { *--q = vv; *--q = vv; *--q = vv; *--q = vv; *--q = vv; *--q = vv; *--q = vv; *--q = vv; } w = (u16 *)q; for (k = n >> 1 & 15; k; k--) *--w = v; return; }       // o original enche assim: copia por cima de si mesmo
                if (b == a + 2 && !(n & 1) && n > 2 && !((u32)d & 1)) { const u8 v0 = *o, v1 = o[-1]; const u16 v = v0 << 8 | v1; u16 *w = (u16 *)d; *d = v0; for (k = (n >> 1) - 1; k; k--) *--w = v; d[1 - (s32)n] = v1; return; }        // o mesmo, no outro lado da palavra
                if (b == a + 1) { memset(d - n + 1, *o, n); return; }
                if (b >= a + n || a >= b + n) { memcpy(d - n + 1, o - n + 1, n); return; }
                if (!(((u32)d ^ (u32)o) & 1) && (b < a || b - a >= 4)) { u32 *w; const u32 *q; k = n; if (!((u32)d & 1)) { *d-- = *o--; k--; } w = (u32 *)(d + 1); q = (const u32 *)(o + 1); { u16 l = k >> 2; while (l--) *--w = *--q; } d = (u8 *)w - 1; o = (const u8 *)q - 1; k &= 3; while (k--) *d-- = *o--; return; }      // uma linha repetida nas de baixo, ou a lista que sobe
                k = n; while (k--) *d-- = *o--; return;
            } }
            else if (bd == 0x7F) { const u8 *o = mem + (de & 0x1FF); copia_vira(d, o, n); return; }
            else if (bd == 0x30 && (u16)de >= 0x6000 && (u16)de + (u32)n <= 0x8000) { sram_le_bloco((u16)de - 0x6000, d, n); return; }
            else { const u8 *o = na_rom(de); if (o) { copia_vira(d, o, n); return; } }
        }
    }
    if (bp == 0x7E && ((u16)para < 0x1600 || (u16)para > 0x1800) && !(bd == 0x30 || bp == 0x30)) { ruim_de = quem_; menu_erro(de); menu_erro(para); menu_erro(0xC0000000UL | n); }
    while (n--) { menu_poe(para, menu_le(de)); de = (de & 0xFF0000) | (u16)(de + 1); para = (para & 0xFF0000) | (u16)(para + 1); }
}
VOLTA void menu_copia_tras(u16 de, u16 para, u16 n) { while (n--) *menu_longe(para--) = *menu_longe(de--); }

// ------------------------------------------------------------------ memoria do cartucho (3 arquivos)
// Ha dois jeitos de cartucho grande: no comum, A130F1 liga a memoria em 200000; no "SEGA SSF" estendido (Mega EverDrive), ela e o banco 31 e A130F1 troca
// o banco 0, onde esta o programa. Por isso a troca roda da RAM, sem interrupcao, e os dois jeitos sao experimentados uma vez, num lugar que o jogo nao usa.
u16 sram_byte(u16 jeito, u16 pos, s16 v, u16 banco4);       // v < 0: so le
asm(".section .data\n.align 2\n.globl sram_byte\nsram_byte:\n move.l 8(%sp),%d1\n and.l #0xFFFF,%d1\n add.l %d1,%d1\n move.l 12(%sp),%d0\n move.w %sr,-(%sp)\n move.w #0x2700,%sr\n lea 0xA130F1,%a1\n"
    " tst.w 8(%sp)\n jne 2f\n"
    " move.l #0x200001,%a0\n add.l %d1,%a0\n move.b #1,(%a1)\n tst.w %d0\n jmi 1f\n move.b %d0,(%a0)\n1: moveq #0,%d0\n move.b (%a0),%d0\n move.b #0,(%a1)\n move.w (%sp)+,%sr\n rts\n"
    "2: move.l #0x240001,%a0\n add.l %d1,%a0\n move.w #0xA000,-1(%a1)\n move.b #31,8(%a1)\n tst.w %d0\n jmi 3f\n move.b %d0,(%a0)\n3: moveq #0,%d0\n move.b (%a0),%d0\n move.b 21(%sp),8(%a1)\n move.w #0x8000,-1(%a1)\n move.w (%sp)+,%sr\n rts\n .text\n");
void sram_bloco(u16 jeito, u16 pos, u8 *para, u16 n, u16 banco4);       // n bytes seguidos, gravados de tras para a frente (para[0], para[-1]...), que e como a memoria do SNES mora aqui
asm(".section .data\n.align 2\n.globl sram_bloco\nsram_bloco:\n move.l %a2,-(%sp)\n moveq #0,%d1\n move.w 14(%sp),%d1\n add.l %d1,%d1\n move.l 16(%sp),%a2\n addq.l #1,%a2\n move.w 22(%sp),%d0\n subq.w #1,%d0\n lea 0xA130F1,%a1\n move.w %sr,-(%sp)\n move.w #0x2700,%sr\n"
    " tst.w 12(%sp)\n jne 2f\n move.l #0x200001,%a0\n add.l %d1,%a0\n move.b #1,(%a1)\n1: move.b (%a0),-(%a2)\n addq.l #2,%a0\n dbra %d0,1b\n move.b #0,(%a1)\n jra 4f\n"
    "2: move.l #0x240001,%a0\n add.l %d1,%a0\n move.w #0xA000,-1(%a1)\n move.b #31,8(%a1)\n3: move.b (%a0),-(%a2)\n addq.l #2,%a0\n dbra %d0,3b\n move.b 29(%sp),8(%a1)\n move.w #0x8000,-1(%a1)\n4: move.w (%sp)+,%sr\n move.l (%sp)+,%a2\n rts\n .text\n");
u8 sram_jeito;                       // 0 = ainda nao se sabe; 1 = comum; 2 = estendido; 3 = o cartucho nao tem memoria
#define SRAM_INI 0x6000
#define SRAM_PROVA 0x2100                   // depois dos 8 KB do jogo
static u16 sram(u16 pos, s16 v)
{
    u8 j;
    if (!sram_jeito)
    {
        for (j = 0; j < 2; j++)
        {
            const u16 b = SYS_getBank(4), ant = sram_byte(j, SRAM_PROVA, -1, b); u8 bom;
            sram_byte(j, SRAM_PROVA, 0x5A, b); bom = sram_byte(j, SRAM_PROVA, -1, b) == 0x5A;
            sram_byte(j, SRAM_PROVA, 0xA5, b); bom &= sram_byte(j, SRAM_PROVA, -1, b) == 0xA5;
            if (bom) { sram_byte(j, SRAM_PROVA, ant, b); break; }
        }
        sram_jeito = j + 1;
    }
    return sram_jeito == 3 ? 0 : sram_byte(sram_jeito - 1, pos, v, SYS_getBank(4));
}
void sram_le_bloco(u16 pos, u8 *para, u16 n)       // de 32 em 32, para nao segurar as interrupcoes
{
    sram(0, -1);
    while (n) { const u16 k = n > 32 ? 32 : n; if (sram_jeito == 3) memset(para - k + 1, 0, k); else sram_bloco(sram_jeito - 1, pos, para, k, SYS_getBank(4)); pos += k; para -= k; n -= k; }
}
void jogo_terminado(void) { sram(0x7FE2 - SRAM_INI, 0xFF); }      // FF 9F (C2:8D63): daqui em diante a tela de carregar oferece o New Game +
VOLTA u8 menu_sram_le(u16 a) { if (a < SRAM_INI || a >= 0x8000) { menu_erro(0x300000UL | a); return 0; } return sram(a - SRAM_INI, -1); }
VOLTA void menu_sram_poe(u16 a, u8 v) { if (a < SRAM_INI || a >= 0x8000) { menu_erro(0x300000UL | a); return; } sram(a - SRAM_INI, v); }
static u16 soma_de(u16 b)                   // FF:FBE7: soma de 16 bits com o vai-um de volta
{
    u16 i, a = 0; u32 s; u8 c = 0, t[32] __attribute__((aligned(2))); const u16 *p;       // t[31 - n] = byte n: ja sai com os bytes trocados
    for (i = 0xA00; i; ) { i -= 32; sram_le_bloco(b - SRAM_INI + i, t + 31, 32); for (p = (u16 *)t; p < (u16 *)(t + 32); ) { s = (u32)a + *p++ + c; a = s; c = s >> 16; } }
    return a;
}
static u16 soma_arquivo(void) { return soma_de(M16(0x7A) >> 8 | M8(0x7C) << 8); }
u8 jogo_salvo(void)                         // C2:8D6A, ao ligar: ha algum arquivo bom?
{
    u8 k;
    for (k = 0; k < 3; k++) if ((menu_sram_le(0x7FF8 + 2 * k) | menu_sram_le(0x7FF9 + 2 * k) << 8) == 0xE41B && soma_de(0x6000 + 0xA00 * k) == (menu_sram_le(0x7FF0 + 2 * k) | menu_sram_le(0x7FF1 + 2 * k) << 8)) return TRUE;
    return FALSE;
}
VOLTA void mt_soma(void) { gA = soma_arquivo(); gAL = gA & 255; gAH = gA >> 8; }
VOLTA void mt_confere(void)                 // FF:F9C4: 0000 = arquivo bom, 8080 = sem a marca, 4040 = soma errada
{
    const u8 k = M8(0x79) & 3; const u16 b = 0x6000 + 0xA00 * k; u16 r = 0x8080;
    M8(0x7B) = b; M8(0x7C) = b >> 8;
    if ((menu_sram_le(0x7FF8 + 2 * k) | menu_sram_le(0x7FF9 + 2 * k) << 8) == 0xE41B) r = soma_arquivo() == (menu_sram_le(0x7FF0 + 2 * k) | menu_sram_le(0x7FF1 + 2 * k) << 8) ? 0 : 0x4040;
    M8(0) = r; M8(1) = r >> 8;
}

// ------------------------------------------------------------------ as tarefas: 8 vagas em 00B0 (estado, espera, entrada), uma pilha para cada uma que roda
void menu_troca(u32 *guarda, u32 nova); void menu_chama(void (*f)(void));
asm(".globl menu_troca\nmenu_troca:\n move.l 4(%sp),%a0\n move.l 8(%sp),%d0\n movem.l %d2-%d7/%a2-%a6,-(%sp)\n move.l %sp,(%a0)\n move.l %d0,%sp\n movem.l (%sp)+,%d2-%d7/%a2-%a6\n rts\n"
    ".globl menu_chama\nmenu_chama:\n move.l 4(%sp),%a0\n move.l %a5,-(%sp)\n move.l menu_base,%a5\n jsr (%a0)\n move.l (%sp)+,%a5\n rts\n");
#define VAGA(k, o) (*(menu_base - 0xB0 - 8 * (k) - (o)))
static void ao_dono(void) { Fio *f = fio_de[atual]; u16 i; for (i = 0; i < 9; i++) f->g[i] = MG_(i); f->db = menu_db; menu_troca(&f->sp, sp_volta); }
static void espera_n(u8 n) { VAGA(atual, 0) = 2; VAGA(atual, 1) = n; ao_dono(); }
VOLTA void mt_espera(void) { espera_n(1); }
VOLTA void mt_espera_n(void) { espera_n(gAL); }
VOLTA void mt_acaba(void) { VAGA(atual, 0) = 0; ao_dono(); while (TRUE); }
static void fecha_menu(void) { gAL = 0xFF; menu_chama(mt_mata_); menu_chama(mt_troca_estado_); menu_chama(mt_apaga_); fim = TRUE; mt_acaba(); }
VOLTA void mt_sai(void) { fecha_menu(); }
VOLTA void mt_recomeca(void) { recomeca = TRUE; fecha_menu(); }
#define E_GENTE 0xF657                      // a tarefa que move e desenha os bonecos: feita aqui (bonecos_quadro)
static u8 n_volta, paradas;                          // voltas seguidas em que a tela so esperou um botao: a pagina ja esta toda escrita
static void arranca(void)
{
    const u16 e = VAGA(atual, 3) << 8 | VAGA(atual, 2); u16 i;
    if (atual == 1) while (TRUE)            // a principal: a etapa (0068) da tela (0067)
    {
        void (*const f)(void) = menu_etapas[(M8(0x67) & 0x0F) << 4 | (M8(0x68) & 0x0F)];
        static u8 quieta; static u16 tecla_ja;     // conta em voltas das tarefas, nao em quadros de TV: uma volta pode levar varios
const u8 tela_ = M8(0x67); const u16 onde = M16(0x68) << 4 | tela_;
        // As etapas que esperam um botao redesenham tudo a cada volta, com a mesma conta (medido em todas: nada muda na memoria): sem botao, uma vez basta.
        const u8 parada = ((tela_ >= 1 && tela_ <= 6) || tela_ == 0x0B || tela_ == 0x0E) && !(M16(0xF0) | M16(0xF2) | M16(0xF4));
        if (parada && tecla_ja == onde && (u8)(n_volta - quieta) < 2) { quieta = n_volta; if (paradas < 9) paradas++; espera_n(1); continue; }
        paradas = 0;
        if (f) f == mt_sai ? mt_sai() : menu_chama(f); else menu_erro(0xEE0000UL | M16(0x68));
        tecla_ja = parada && (M16(0x68) << 4 | M8(0x67)) == onde ? onde : 0; quieta = n_volta;
        espera_n(1);
    }
    for (i = 0; menu_tarefas[i].f; i++) if (menu_tarefas[i].onde == e) { menu_chama(menu_tarefas[i].f); mt_acaba(); }
    menu_erro(0xEF0000UL | e); mt_acaba();
}
static void larga(u8 k) { u8 i; for (i = 0; i < NF; i++) if (fio_dono[i] == k + 1) fio_dono[i] = 0; fio_de[k] = NULL; }
static u16 mostra_gente;                    // quem aparece neste quadro
static NI void bonecos_quadro(void);
static void tarefas(void)
{
    u8 k, i, gente = FALSE; n_volta++;
    for (k = 0; k < 8; k++) if (VAGA(k, 0) && (VAGA(k, 3) << 8 | VAGA(k, 2)) == E_GENTE) gente = TRUE;
    if (!gente) mostra_gente = 0;           // a tarefa dos bonecos parou: eles saem da tela
    for (k = 0; k < 8; k++)
    {
        const u8 e = VAGA(k, 0); Fio *f;
        if (!e) { if (fio_de[k]) larga(k); continue; }
        if (--VAGA(k, 1)) continue;
        atual = k; M8(0x6E) = 8 * k; VAGA(k, 0) = 3;
        if ((VAGA(k, 3) << 8 | VAGA(k, 2)) == E_GENTE) { bonecos_quadro(); if (VAGA(k, 0) == 3) { VAGA(k, 0) = 2; VAGA(k, 1) = 1; } continue; }
        if (e == 1 || !fio_de[k])              // comeca; ou volta de uma pausa (o cursor da lista): a vaga foi solta, e recomecar da no mesmo (sao voltas de um passo so)
        {
            if (!fio_de[k]) { for (i = k != 1; i < NF && fio_dono[i]; i++); if (i == NF) { menu_erro(0xED0000UL | k); VAGA(k, 0) = 1; VAGA(k, 1) = 1; continue; } fio_dono[i] = k + 1; fio_de[k] = fio[i]; }
            f = fio_de[k]; { u32 *const topo = f->pilha + PILHA_DE(k != 1) / 4; f->sp = (u32)(topo - 12); memset((void *)f->sp, 0, 44); topo[-1] = (u32)arranca; } f->db = 0x7E; memset(f->g, 0, 18);
            if (e == 1) VAGA(k, 6) = 0;
        }
        M8(0x68) = VAGA(k, 6);
        f = fio_de[k]; menu_db = f->db; for (i = 0; i < 9; i++) MG_(i) = f->g[i];
        menu_troca(&sp_volta, f->sp); menu_t[4 + k] = GET_VCOUNTER;
        VAGA(k, 6) = M8(0x68);
    }
}

#define JUNTA(a) ((u16)(M8((a) + 1) << 8 | M8(a)))
// ------------------------------------------------------------------ cortes: o que no original fala com o aparelho
static void zera(u16 a, u16 n) { u16 i; for (i = 0; i < sizeof(regiao) / sizeof(*regiao); i++) if (regiao[i].reg != 2) { const u16 x = regiao[i].ini > a ? regiao[i].ini : a, y = regiao[i].fim < a + n - 1 ? regiao[i].fim : a + n - 1; if (x <= y) { u16 r; u8 *p = acha(x, &r); memset(p - (y - x), 0, y - x + 1); } } }
static u8 zerado;                           // entra() acabou de zerar tudo e nada escreveu daqui para cima
VOLTA void mt_limpa(void) { if (!zerado) { zera(0xC00, 0x1200); zera(0x2E00, 0xD200); } zerado = 0; zera(0, 0x100); }
VOLTA void mt_zera(void) { zera(gX, gY); }
VOLTA void mt_copia_ff(void) { menu_copia(0xFF0000UL | gA, 0x7E0000UL | gX, gY); }
VOLTA void mt_desloca(void)                 // C2:D306: um nome (dois desenhos lado a lado, de 16 linhas) anda 2 pontos para a direita
{
    u8 *p = direto(JUNTA(0xDC5), 0x120), k, i; gY = 0; if (!p) { menu_erro(0xE90000UL | JUNTA(0xDC5)); return; }
    for (k = 2; k--; p -= 240) for (i = 16; i--; p--) { const u16 v = (u16)(p[0] << 8 | p[-16]) >> 2; p[0] = v >> 8; p[-16] = v; }
}
VOLTA void mt_numeros(void) {}              // os numeros de dois algarismos num desenho so: prontos em ma_b
VOLTA void mt_algarismos(void) {}           // os da cura: prontos em ma_dig
VOLTA void mt_abre(void) {}                 // C3:0002: so a troca da historia chama, para abrir a onda do fundo, que aqui ja vem pronta (ma_onda)
VOLTA void mt_copia_pronta(void)            // 7E:9690: a copia que o original monta na memoria (54 para de 6B)
{
    const u32 de = (u32)M8(0x9692) << 16 | gX, para = (u32)M8(0x9691) << 16 | gY; const u16 n = gA + 1;
    menu_copia(de, para, n); gX += n; gY += n; gA = 0xFFFF; gAL = gAH = 255;
}
// 24 linhas de uma letra, empurradas para a direita (anda = 0 a 7): o que cai em cada uma das tres casas. a0, a1 e a2 andam para tras; a segunda parte da folha fica 240 bytes adiante. Linha vazia sai mais cedo
void letra_anda(const u8 *f, const u8 *g, u8 *a0, u8 *a1, u8 *a2, u16 anda, u16 dir);
#define LETRA_(corpo, vazia) " moveq #7,%d3\n moveq #1,%d5\n1:\n" corpo " dbra %d3,1b\n4: lea -240(%a2),%a2\n lea -240(%a3),%a3\n lea -240(%a4),%a4\n moveq #15,%d3\n dbra %d5,1b\n jra 9f\n3:\n" vazia " dbra %d3,1b\n jra 4b\n"
#define LETRA_A(meia) " move.b (%a1)+,%d1\n" meia " move.b (%a0)+,-(%a2)\n move.b %d1,-(%a3)\n"
#define LETRA_B(meia, resto) " move.b (%a1)+,%d1\n" meia " moveq #0,%d0\n move.b (%a0)+,-(%sp)\n move.w (%sp)+,%d0\n move.b %d1,%d0\n tst.w %d0\n jeq 3f\n lsl.l %d2,%d0\n" resto " move.w %d0,-(%sp)\n move.b (%sp)+,-(%a3)\n swap %d0\n or.b %d0,-(%a2)\n"
#define MEIA_ " lsl.b #4,%d1\n"
#define ALTA_ " and.b #0xF0,%d1\n"
#define CASA2_ " move.b %d0,-(%a4)\n"
asm(".globl letra_anda\nletra_anda:\n movem.l %d2-%d5/%a2-%a4,-(%sp)\n movem.l 32(%sp),%a0-%a4\n move.w 54(%sp),%d2\n move.w 58(%sp),%d4\n neg.w %d2\n addq.w #8,%d2\n cmp.w #8,%d2\n jeq 5f\n cmp.w #4,%d2\n jcs 7f\n tst.w %d4\n jne 6f\n"
    LETRA_(LETRA_B(ALTA_, ""), " subq.l #1,%a2\n clr.b -(%a3)\n") "6:\n" LETRA_(LETRA_B(MEIA_, ""), " subq.l #1,%a2\n clr.b -(%a3)\n")
    "5: tst.w %d4\n jne 6f\n" LETRA_(LETRA_A(ALTA_), "") "6:\n" LETRA_(LETRA_A(MEIA_), "")
    "7: tst.w %d4\n jne 6f\n" LETRA_(LETRA_B(ALTA_, CASA2_), " subq.l #1,%a2\n clr.b -(%a3)\n clr.b -(%a4)\n") "6:\n" LETRA_(LETRA_B(MEIA_, CASA2_), " subq.l #1,%a2\n clr.b -(%a3)\n clr.b -(%a4)\n")
    "9: movem.l (%sp)+,%d2-%d5/%a2-%a4\n rts\n");
static inline const u8 *da_fonte(u8 b, u16 a) { return b == 0xFF && (u16)(a - 0x2C00) <= sizeof(rom_FF2C00) - 24 ? rom_FF2C00 + (u16)(a - 0x2C00) : na_rom((u32)b << 16 | a); }
VOLTA void mt_letra(void)                   // C2:5E36: uma letra de texto (24 linhas de 8 + 4 pontos) na folha de 2 cores por ponto
{
    const u16 sai = JUNTA(0x273); const u8 *f = da_fonte(M8(0x278), JUNTA(0x276)), *g = da_fonte(M8(0x27B), JUNTA(0x279));
    const u8 dir = M8(0x262) & 1, anda = M8(0x26A) & 7; u16 c = JUNTA(0x26E) >> 1; u8 i;
    if (!f || !g || M8(0x275) != 0x7E) { menu_erro(0xEB0000 | sai); return; }
    {   // o caso comum: a folha inteira num pedaco so da memoria
        const u16 fim_ = 0x100 + 0xF0 + 24 + ((c + 3) << 4); u8 *q = direto(sai, fim_);
        if (q)
        {
            const u16 p0 = (c << 4) + (c >= 16 ? 256 : 0), p1 = ((c + 1) << 4) + (c + 1 >= 16 ? 256 : 0), p2 = ((c + 2) << 4) + (c + 2 >= 16 ? 256 : 0); u8 *a0 = q - p0 + 1, *a1 = q - p1 + 1, *a2 = q - p2 + 1;
            letra_anda(f, g, a0, a1, a2, anda, dir);
            if (c < T->coluna_t) T->tudo_t = 1;
            T->coluna_t = c;
            for (i = 0; i < 3; i++) { const u16 d = ((u16)(sai - 0x5E00) >> 4) + c + i + (c + i >= 16 ? 16 : 0); if (d < 48) { T->letra_t[d >> 5] |= 1UL << (d & 31); T->letra_t[d + 16 >> 5] |= 1UL << (d + 16 & 31); } else T->tudo_t = 1; }
        }
        else for (i = 0; i < 24; i++)
    {
        const u16 o = sai + i + (i >= 8 ? 0xF0 : 0); u8 b = g[i]; u32 v;
        #define CASA(k) menu_longe(o + ((c + (k)) << 4) + (c + (k) >= 16 ? 256 : 0))
        b = dir ? b << 4 : b & 0xF0; v = (u32)((u16)(f[i] << 8 | b)) << 8 >> anda;      // tres casas: b16-23, 8-15, 0-7
        if (anda) *CASA(0) |= v >> 16; else *CASA(0) = v >> 16;
        *CASA(1) = v >> 8;
        if (anda > 4) *CASA(2) = v;
        #undef CASA
    } }
    M8(0x260) = 24; M8(0x261) = 0; M8(0x268) = 0;
    { const u16 z = sai + 24 + 0xF0; M8(0x273) = z; M8(0x274) = z >> 8; }
}
VOLTA void mt_decimal(void)                 // C2:F13F: numero em Y ($92 bytes) -> algarismos em 8A a 8D
{
    static const u32 dez[8] = {10000000, 1000000, 100000, 10000, 1000, 100, 10, 1};
    const u8 n = M8(0x92); u32 v = 0; u8 i, d[8];
    for (i = n; i--; ) v = v << 8 | menu_le((u32)menu_db << 16 | (u16)(gY + i));
    if (v > 99999999UL) v = 99999999UL;
    if (v < 10000) { u16 w = v; d[0] = d[1] = d[2] = d[3] = 0; d[4] = w / 1000; w %= 1000; d[5] = w / 100; w %= 100; d[6] = w / 10; d[7] = w % 10; }
    else for (i = 0; i < 8; i++) { d[i] = 0; while (v >= dez[i]) { v -= dez[i]; d[i]++; } }
    M8(0x8A) = d[6] << 4 | d[7]; M8(0x8B) = d[4] << 4 | d[5]; M8(0x8C) = d[2] << 4 | d[3]; M8(0x8D) = d[0] << 4 | d[1]; M8(0x8E) = 0;
    gY += n; gX = 32 * n; M8(0x92) = 0;
}
// As rotinas mais chamadas para escrever nas paginas: iguais as do original, mas o endereco e achado uma vez so.
static void cor_linha(u16 onde, u16 a)      // C2:ECC2: 'a' = quantas celulas (0 = 256) e a cor (byte de cima), que entra por cima dos bits 0 a 3 de cada uma
{
    u16 n = a & 255 ? a & 255 : 256; const u8 c = a >> 8; u8 *p = direto(onde, 2 * n);
    if (p) { p--; do { *p = (*p & 15) | c; p -= 2; } while (--n); }
    else for (onde++; n--; onde += 2) { p = menu_longe(onde); *p = (*p & 15) | c; }
}
VOLTA void mt_cor_linha(void) { cor_linha(JUNTA(0x61), gA); gY = 0; }
VOLTA void mt_cor_linhas(void) { u16 n = gX, a = JUNTA(0x61); do { cor_linha(a, gA); a += 64; } while (--n); M8(0x61) = a; M8(0x62) = a >> 8; gX = gY = 0; }
VOLTA void mt_cor_duas(void) { u16 a = JUNTA(0x61) + 1; u8 n = gA; const u8 c = gA >> 8; u8 *p = direto(a, 2 * n), *q = direto(a + 64, 2 * n); if (n && p && q) { gX = a + 2 * n - 1; gY = 0; gA = gA << 8 | c; do { *p = c; *q = c; p -= 2; q -= 2; } while (--n); return; } do { *menu_longe(a) = c; *menu_longe(a + 64) = c; a += 2; } while (--n); gX = a - 1; gY = 0; gA = gA << 8 | c; }      // C2:ECAC
// Molduras, miolo e copia de retangulo (C2:EE23, EE58, EE7F e EF2B): palavras seguidas no mapa, que aqui moram de tras para a frente
#define PAR_(a, v) do { const u16 v_ = (v); M8(a) = v_; M8((a) + 1) = v_ >> 8; } while (0)      // endereco impar
static NI void poe_par(u16 a, const u16 *v, u16 n)      // n palavras a partir de a, repetindo v[0..3]
{
    u8 *const p = n ? direto(a, n << 1) : NULL;
    if (p && (u32)p & 1)
    {
        u32 *q = (u32 *)(p + 1); const u32 um = (u32)v[1] << 16 | v[0], dois = (u32)v[3] << 16 | v[2]; u16 k, *w;
        for (k = n >> 2; k; k--) { *--q = um; *--q = dois; }
        w = (u16 *)q; n &= 3; if (n) *--w = v[0]; if (n > 1) *--w = v[1]; if (n > 2) *--w = v[2];
        return;
    }
    { u8 i = 0; for (; n--; a += 2, i = (i + 1) & 3) { *menu_longe(a) = v[i]; *menu_longe(a + 1) = v[i] >> 8; } }
}
static inline void poe_uma(u16 a, u16 v) { u8 *p = menu_longe(a); if (!(a & 1) && pagina[a >> 8]) *(u16 *)(p - 1) = v; else { *p = v; *menu_longe(a + 1) = v >> 8; } }
VOLTA void mt_borda(void)                   // C2:EE23: canto, borda repetida de 2 em 2 e canto
{
    const u16 a = JUNTA(0x65), v = M16(8), c = M16(0x8A), m = c > 2 && c < 0x4000 ? c : 2, w[4] = {v + 1, v + 2, v + 1, v + 2};
    poe_uma(a, v); poe_par(a + 2, w, m); gY = a + 2 + 2 * m; poe_uma(gY, v | 3); M16(8) = (v | 3) + 1; PAR_(0x65, a + 0x40);
}
VOLTA void mt_lados(void)                   // C2:EE58: as duas bordas em pe
{
    u16 n = M16(0x8C), y = JUNTA(0x65), v = M16(8); const u16 d = M16(6);
    for (; n--; y += 0x40) { poe_uma(y, v); poe_uma(y + d, ++v); v ^= 3; }
    PAR_(0x65, y); M16(8) = (v | 3) + 1;
}
VOLTA void mt_retangulo(void)               // C2:EF2B: 8C linhas de 8A + 1 bytes, de 63 para 65
{
    const u16 n = M16(0x8A) + 1; u16 x = JUNTA(0x63), y = JUNTA(0x65), r = M16(0x8C);
    do
    {
        u8 *d = NULL; const u8 *o; if (n && !(n & 1) && (u16)(x - y) >= n && (u16)(y - x) >= n && (o = direto(x, n)) && (d = direto(y, n)) && (u32)o & (u32)d & 1) { const u32 *q = (const u32 *)(o + 1); u32 *w = (u32 *)(d + 1); u16 k = n >> 2; while (k--) *--w = *--q; if (n & 2) *((u16 *)w - 1) = *((const u16 *)q - 1); }
        else menu_copia(0x7E0000UL | x, 0x7E0000UL | y, n);
        x += 0x40; y += 0x40;
    } while (--r);
    PAR_(0x63, x); PAR_(0x65, y); M16(0x8C) = 0; gA = x; gX = x - 0x40 + n; gY = y - 0x40 + n;
}
VOLTA void mt_miolo(void)                   // C2:EE7F: o miolo, um desenho de 4 por 4; as 4 primeiras linhas aqui, o resto e copia delas
{
    static const u8 tab[16] = {ROM_MIOLO};
    const u16 n = M16(0x8A), cor = JUNTA(0xD47); const u8 lo = cor; u16 y = JUNTA(0x63) + 0x42, r = M16(0x8C); u8 k = 0, j;
    M16(8) = cor; if (lo > 0xEC || !n) menu_erro(0xEA0000UL | cor);
    do
    {
        u16 v[4]; for (j = 0; j < 4; j++) v[j] = (cor & 0xFF00) | (u8)(tab[k + j] + lo);
        poe_par(y, v, n); gY = y + 2 * n; M16(6) = !k && n > 4 ? n - 4 : 0; y += 0x40; k = (k + 4) & 12; r--;
    } while (r && k);
    PAR_(0x65, y); M16(0xA) = k; M16(0x8C) = r; gA = k;
    if (!r) return;
    M16(0x8A) = 2 * n - 1; PAR_(0x63, JUNTA(0x63) + 0x42); mt_retangulo();
}
VOLTA void mt_poe_letras(void)              // C2:EF8F: as letras ate um comando, o fim do texto ou o fim da conta ($87)
{
    u16 x = gX, y = gY; const u8 c = M8(0x7E), vazia = !(M8(0x88) & 0x80); u8 n = M8(0x87), a = gAL, *p = NULL; const u32 b = (u32)menu_db << 16;
    for (;;)
    {
        if (vazia && a == 0xFF) { u8 *q = menu_longe(x - 64); *q = 0xFF; if ((u8)x != 255) q[-1] = c; else *menu_longe(x - 63) = c; }
        if (!p || (u8)x < 2 || !pagina[x >> 8]) p = menu_longe(x);
        *p = a; if ((u8)x != 255) p[-1] = c; else *menu_longe(x + 1) = c;
        x += 2; p -= 2;
        if (n == 1 || (a = menu_le(b | y)) < 0x10) break;
        n--; y++;
    }
    M8(0x87) = n; gX = x; gY = y;
}
VOLTA void mt_poe_vazias(void)              // C2:F056: o resto da conta em celulas vazias
{
    u8 n = M8(0x87); do mt_poe_letra(); while (--n);
    M8(0x87) = 1;
}
VOLTA void mt_poe_letra(void)               // C2:EF97: uma letra (e, por cima, a celula vazia, se $88 deixa) com a cor de $7E
{
    const u16 x = gX; const u8 c = M8(0x7E), a = gAL; u8 *p;
    if (!(M8(0x88) & 0x80) && a == 0xFF) { p = menu_longe(x - 64); *p = 0xFF; if ((u8)x != 255) p[-1] = c; else *menu_longe(x - 63) = c; }
    p = menu_longe(x); *p = a; if ((u8)x != 255) p[-1] = c; else *menu_longe(x + 1) = c;
    gX = x + 2;
}
VOLTA void mt_poe_numero(void)              // C2:F1DA: os algarismos de 8A em $90; os zeros da frente somem se $8F pede
{
    u16 y = JUNTA(0x90); const u8 c = M8(0x7E), n = M8(0x8E); s8 x = n >> 1; u8 k = n & 1, f = M8(0x8F), d;
    for (;; k = !k)
    {
        d = M8(0x8A + x); if (k) d >>= 4; else { if (!x && !(f & 8)) f = 0; d &= 15; }
        if (d || !(f & 0x80)) { f = 0; d += 0xD4; } else d = 0xFF;
        *menu_longe(y) = d; *menu_longe(y + 1) = c; y += 2;
        if (!k && --x < 0) break;
    }
    M8(0x8F) = f; gAH = 0; gX = 0xFFFF; gY = y; menu_db = 0x7E;
}
VOLTA void mt_som(void)                      // C7:0004: 18 e 19 = efeito, 14 = musica (a tela de troca aberta pela historia), 81 = volume da musica aos poucos. F3 = mono ou estereo (Config, e ao carregar)
{
    const u8 c = M8(0x1E00), a = M8(0x1E01);
    if ((c == 0x18 || c == 0x19) && a != 0xFF) efeito(a);
    else if (c == 0x14 || c == 0x11) toca_musica(a);        // 11 = a que tocava antes
    else if (c == 0x81) volume_musica(a, M8(0x1E02));
    else if (c == 0xF3) som_mono(a);
}
VOLTA void menu_porta(u16 o, u8 v)
{
    if (o >= 0x4300 && o < 0x4380) { const u8 k = o >> 4 & 7; switch (o & 15) { case 0: canal[k].dmap = v; break; case 1: canal[k].bbad = v; break; case 2: canal[k].a = (canal[k].a & 0xFF00) | v; break; case 3: canal[k].a = (canal[k].a & 255) | v << 8; break; case 4: canal[k].banco = v; } }
}
static void suja_linhas(u32 *s, u16 de, u16 n) { while (n--) { s[de >> 5 & 1] |= 1UL << (de & 31); de++; } }
#ifdef MEDE_FILA
__attribute__((used, externally_visible)) vu16 mede_v[24]; __attribute__((used, externally_visible)) vu8 mede_n;
#endif
static void poe_frase(u8 liga);
static const u16 em[4] = {0x4500, 0x4700, 0x4B00, 0x3C00};       // onde fica a copia das duas linhas do texto (mt_video): pedacos de mapa que estas telas nao usam
static NI u32 copia_vendo(u32 *d, const u32 *o)     // 32 desenhos de 16 bytes (de tras para a frente; NULL = apagados): copia so os que mudaram e diz quais
{
    u32 m = 0; u8 i;
    if (o) for (i = 32; i--; d += 4, o += 4) { m += m; if (d[0] != o[0] || d[1] != o[1] || d[2] != o[2] || d[3] != o[3]) { m++; d[0] = o[0]; d[1] = o[1]; d[2] = o[2]; d[3] = o[3]; } }
    else for (i = 32; i--; d += 4) { m += m; if (d[0] | d[1] | d[2] | d[3]) { m++; d[0] = d[1] = d[2] = d[3] = 0; } }
    return m;
}
// A mesma copia depois de uma letra: so os desenhos em que mt_letra escreveu. Sem letra nova, em outra linha ou de volta ao comeco dela, confere tudo
static u32 copia_letras(u16 de, u32 *d, const u32 *o, u8 onde)
{
    u32 a; const u16 f = (u16)(de - 0x5E00) >> 9;
    if (T->tudo_t || !(T->letra_t[0] | T->letra_t[1]) || onde != T->onde_t || de & 0x1FF || !o) return copia_vendo(d, o);
    if (f > 1) return 0;
    for (a = T->letra_t[f]; a; a += a, d += 4, o += 4) if ((s32)a < 0) { d[0] = o[0]; d[1] = o[1]; d[2] = o[2]; d[3] = o[3]; }
    return T->letra_t[f];
}
static u8 divisao(void);
static NI void largura_t(u8 l, const u16 *q)      // a linha l do mapa foi copiada (a celula c em q[-c]): quantas colunas do texto ela mostra. O SNES poe as celulas no mapa junto com as letras; o que sobra na memoria adiante nao aparece
{
    u8 j, n = 0;
    if ((q[-5] & 0x300) == 0x100) { j = q[-5] >> 6 & 1; if (q[-5] & 0x10) return; for (n = 1; n < 24 && (q[-4 - n] & 0x300) == 0x100; n++); T->fila_t[j] = l + 1; }      // so a linha de cima das letras
    else for (j = 0; T->fila_t[j] != l + 1; ) if (++j > 1) return;
    for (l = T->larg_t[j]; l != n; ) { const u8 c = l < n ? l++ : --l; T->suja_t[2 * j + (c >> 4)] |= 0x10001UL << (c & 15); }
    T->larg_t[j] = n;
}
VOLTA void mt_video(void)                   // C2:8663: a fila de copias para o video; aqui so se marca o que mudou
{
    u16 n = M8(0xD11), i;
    M8(0xD11) = 0;
    for (i = 0; i + 8 <= n; i += 8)         // [o original manda do fim para o comeco; a ordem so importaria em copias por cima uma da outra]
    {
        const u8 *const r = FIM_(0xC00) - i; const u16 para = r[0] | r[-1] << 8, de = r[-2] | r[-3] << 8, t = r[-5] | r[-6] << 8;
#ifdef MEDE_FILA
        mede_v[mede_n * 3 % 24] = para; mede_v[mede_n * 3 % 24 + 1] = de; mede_v[mede_n * 3 % 24 + 2] = t; mede_n = (mede_n + 1) & 7;
#endif
        if (para >= 0x5800 && para < 0x6000) { suja_linhas(suja1, (para - 0x5800) >> 5, (t + 63) >> 6); if (de != 0x2E00 + 2 * (para - 0x5800)) menu_erro(0xE10000UL | para); }
        else if (para >= 0x6000 && para < 0x6800) { u16 l = (para - 0x6000) >> 5, k = (t + 63) >> 6; suja_linhas(suja_b, l, k); sujo_b = TRUE; }
        else if (para >= 0x6800 && para < 0x7000)
        {
            u16 l = (para - 0x6800) >> 5, k = (t + 63) >> 6; suja_linhas(suja3, l, k); if (divisao() == 2) { u8 i; for (i = 0; i < k && l + i < 48; i++) largura_t(l + i, (const u16 *)(menu_longe(de + 64 * i) - 1)); }
            while (k--) { if (l < 48) G->de3[l] = (u16)(u32)(menu_longe(de + 64 * (l - ((para - 0x6800) >> 5))) - 1); else if (l < 64) { const u16 *o = (u16 *)(menu_longe(de + 64 * (l - ((para - 0x6800) >> 5))) - 1); u16 *d = F->bg3[l - 48] + 31, x; for (x = 0; x < 32; x++) *d-- = *o--; } l++; }
        }
        else if (para == 0x7000 && ONDA) ;             // o desenho da onda: aqui ja vem pronto (ma_onda)
        else if (para == 0x7000 && r[-4] == 0x7E) { u8 k; for (k = 0; k < 2; k++) memcpy(T->etiqueta + 128 - 128 * k, menu_longe(de + 256 * k + 127), 128); suja_dina |= 1; }      // os algarismos dos arquivos
        else if (para >= 0x7800 && para < 0x7C00 && r[-4] == 0x7E && M8(0x67) == 0x0D)       // as duas linhas do texto passam pelo mesmo lugar da memoria (5E00): aqui fica uma copia, como na memoria de video do SNES
        {
            const u16 a = 2 * (para & 0x3FF); u8 k;
            if (divisao() == 2) for (k = a >> 9; k < 4 && 0x200 * k < a + t; k++) { const u16 o = de + 0x200 * k - a; base3[k] = em[k] - 0x200 * k; T->suja_t[k] |= copia_letras(o, (u32 *)(FIM_(em[k]) - 511), o < 0x6300 ? (const u32 *)(menu_longe(o) - 511) : NULL, a >> 9); }
            if (divisao() == 2) { T->letra_t[0] = T->letra_t[1] = 0; T->tudo_t = 0; T->onde_t = a >> 9; } else for (k = a >> 9; k < 4 && 0x200 * k < a + t; k++) { base3[k] = em[k] - 0x200 * k; versoes[k]++; { const u16 o = de + 0x200 * k - a; if (o < 0x6300) memcpy(FIM_(em[k] + 0x1FF), menu_longe(o + 0x1FF), 512); else memset(FIM_(em[k] + 0x1FF), 0, 512); } suja_dina |= 1; }
        }
        else if (para == 0x1800 && r[-4] == 0x7E) { dina2 = de; suja_dina |= 2; }      // o nome Battle Mode
        else if (para >= 0x7800 && para < 0x7C00 && r[-4] == 0x7E) { const u16 a = para & 0x3FF, z = a + (t >> 1) - 1; u8 k; for (k = a >> 8; k <= (z > 0x3FF ? 3 : z >> 8); k++) base3[k] = de - 2 * a, versoes[k]++; suja_dina |= 1; }       // de 32 em 32 desenhos: os nomes dos arquivos e a era vem de lugares diferentes
        else if (para >= 0x1000 && para < 0x2000 && r[-4] == 0x7E) { usa_b = de >= 0xB000; dina_n = de == 0x5E00 ? t >> 5 : 0; suja_dina |= 2; }
        else if (para == 0x7108 && de == 0x5E00 && r[-4] == 0x7E) poe_frase(TRUE);       // "Start using which data?" (New Game +): escrita por cima da fonte
        else if (para == 0x3DC0) sujo_b = sujo_luz = TRUE;
    }
}
VOLTA void mt_cores(void) { if (M8(0xD15)) { M8(0xD15) = 0; sujo_cor = TRUE; } }
VOLTA void mt_itens(void)                   // C2:9875: as tabelas dos itens (prontas em ma_itens) e o que depende da partida
{
    const u8 *p = ma_itens; const u8 ba = menu_le(0x7F00BAUL); u16 i, v; u8 *q; const u16 de = M8(0x51) | M8(0x52) << 8, lugar = M8(0x100) | M8(0x101) << 8;
    menu_chama(mt_limpa_itens_);
    M16(0xD7C) = ba & 1 ? 0xFFFF : 0; M16(0xD7E) = (ba & 3) == 1 ? 0xFFFF : 0; M16(0xD32) = lugar < 0x1F0 ? 0xFFFF : 0; M16(0xD34) = lugar < 0x1F0 && !(menu_le(0x7F01CFUL) & 0x80) ? 0xFFFF : 0; M16(0xD36) = 0xFFFF;
    memcpy(FIM_(0x77F1), p, 242); p += 242; memcpy(FIM_(0x78E3 + 0x100), p, 484); p += 484; memcpy(FIM_(0x7AF1), p, 242); p += 242; memcpy(FIM_(0x7BF1), p, 242); p += 242; memcpy(FIM_(0x7C93), p, 0x94);
    for (v = 0x0B5E, i = de, q = FIM_(0x7D00) - i; i < 484; i += 2, v += 11) { *q-- = v; *q-- = v >> 8; }
    if (M16(0xD34)) M8(0x77C8) &= ~2;
    menu_chama(mt_golpes_menu_); menu_chama(mt_refaz_);
    M8(0x9D96) = M8(0x2C53); M8(0x9D97) = M8(0x2C54); M8(0x9D98) = M8(0x2C55);
}
VOLTA void mt_janela(void) { M8(0xD15)++; menu_chama(mt_janela_cores_); sujo_b = sujo_luz = TRUE; }
VOLTA void mt_letras(void)
{
    u16 i; u8 *p = FIM_(0x9480);
    for (i = 0; i < 256; i++) { *p-- = ma_pal[i]; *p-- = ma_pal[i] >> 8; }
    M8(0xD47) = 0x10; M8(0xD48) = 0; M8(0xD8C) = M8(0x2991) & 7; usa_b = 0; dina_n = dina2 = 0; mt_janela();
}

// ------------------------------------------------------------------ o controle, na ordem do SNES (B Y Select Start cima baixo esquerda direita | A X L R)
// O controle nas voltas que nao esperam a TV (a pagina nova escondida): fecha_quadro nao roda nelas, e sem ler um botao ficaria apertado para sempre.
// Lido no intervalo da TV, como menu_toque, que cuida das outras voltas; as combinacoes com Start do controle de 3 botoes ficam para a leitura normal.
void menu_toque(void);
static void menu_controle(void)
{
    extern u16 seis_botoes(void); extern u8 tres; u16 v;
    if (!T->cego) { menu_toque(); return; }
    Z80_enableBusProtection();
    v = seis_botoes(); Z80_disableBusProtection();
    if (tres) v = v & BUTTON_START ? 0 : v & BUTTON_C ? (v & ~BUTTON_C) | BUTTON_X : v;
    T->pad = v; T->pad_t |= v;
}
static void controle_ja(void)               // o que foi apertado desde a volta passada, mais o que ainda esta
{
    if (!T->cego) { T->pad = T->pad_t = botoes; T->cego = TRUE; botoes_novos = 0; return; }
    const u16 v = T->pad_t; T->pad_t = T->pad; botoes_novos = v & ~botoes; botoes = v;
}
static void le_botoes_snes(void)
{
    const u16 b = botoes; u8 h = 0, d = 0, r; u16 ant = M8(0xF2) | M8(0xF3) << 8, agora_, novo;
    if (b & BUTTON_A) h |= 0x80;
    if (b & BUTTON_X) h |= 0x40;
    if (b & BUTTON_Z) h |= 0x20;
    if (b & BUTTON_C) h |= 0x10;
    if (b & BUTTON_B) h |= 0x08;
    if (b & BUTTON_Y) h |= 0x04;
    if (b & BUTTON_MODE) h |= 0x02;
    if (b & BUTTON_START) h |= 0x01;
    if (b & BUTTON_UP) d |= 8;
    if (b & BUTTON_DOWN) d |= 4;
    if (b & BUTTON_LEFT) d |= 2;
    if (b & BUTTON_RIGHT) d |= 1;
    agora_ = h | d << 8; novo = (agora_ ^ ant) & agora_;
    M8(0xFE) = ant; M8(0xFF) = ant >> 8; M8(0xF2) = h; M8(0xF3) = d; M8(0xF0) = novo; M8(0xF1) = novo >> 8; M8(0xF4) = novo; M8(0xF5) = novo >> 8;
    r = M8(0xFD);
    if (!(agora_ & ant)) r = M8(0xFC);
    else if (!--r) { M8(0xF4) |= agora_ & ant; M8(0xF5) |= (agora_ & ant) >> 8; r = M8(0xFC); }
    M8(0xFD) = r;
}
static void relogio(void)
{
    static const u8 lim[6] = {60, 60, 10, 6, 10, 10}; u8 i;
    if (M8(0x407)) return;
    for (i = 0; i < 6; i++) { u8 *p = FIM_(0x400) - i; if (++*p < lim[i]) return; *p = 0; }
    M8(0x406) = 1;
}
VOLTA void mt_controle(void)
{
    static const u8 bit[8] = {5, 3, 4, 1, 6, 7, 2, 0}; u8 x, k;
    le_botoes_snes();
    for (x = 0; x < 6; x += 2)
    {
        const u8 p = *(menu_base - 0xF0 - x); u8 v = 0;
        for (k = 0; k < 8; k++) { const u8 m = *(FIM_(0x2993) - bit[k]); v = v >> 1 | ((p & m) == m ? 0x80 : 0); }
        *(menu_base - 0xF6 - x) = v; *(menu_base - 0xF7 - x) = *(menu_base - 0xF1 - x);
    }
    relogio();
}
static void controle_do_quadro(void)        // C2: NmiPad
{
    static const u8 demora[2] = {5, 0x20}; u8 e; const u8 m = M8(0x2994) | 1;
    if (M8(0xD18)) M8(0xFC) = M8(0xFD) = 1;
    le_botoes_snes(); relogio();
    e = M8(0xD19);
    if (M8(0xF2) & 0xFE || M8(0xF3)) { if (M8(0xF4) || M8(0xF5)) e = 0; } else e = 1;
    M8(0xD19) = e; M8(0xFC) = demora[e & 1]; M8(0xD18) = 0;
    if ((M8(0xF2) & m) == m) M8(0xD83) = m;
}

// ------------------------------------------------------------------ os bonecos (C2:F3CA a F8FF): paginas de 40h bytes em 1800
#define PG(k, o) (*(FIM_(0x1800) - 0x40 * (k) - (o)))
static u8 arte_de(u8 k) { return PG(k, 1) ? 7 : PG(k, 0); }
static u8 gente_ja[9];
static NI void tiles_peca(const u32 *d, const u8 *t, u16 n)       // desenhos para o video, trocando cada par de pontos pela tabela
{
    u32 v; u8 *o; u16 k;
    asm volatile("moveq #0,%3\n subq.w #1,%2\n1: lea %5,%4\n .rept 4\n move.b (%0)+,%3\n move.b (%1,%3.w),(%4)+\n .endr\n move.l %5,0xC00000\n dbra %2,1b" : "+a"(d), "+a"(t), "+d"(n), "=&d"(k), "=&a"(o), "=m"(v) : : "cc", "memory");
}
static void tabela_pares(u8 *t, const u8 *m)
{
    u32 *q = (u32 *)t, v[4]; u8 a; memcpy(v, m, 16);
    for (a = 0; a < 16; a++) { const u8 b = m[a] << 4; const u16 c = b << 8 | b; const u32 d = (u32)c << 16 | c; *q++ = v[0] | d; *q++ = v[1] | d; *q++ = v[2] | d; *q++ = v[3] | d; }
}
static u8 fila_n; static void poe_fila(u16 tile); static u32 *vaga_de(u8 k);
static void sobe_quadro(u8 k, u8 ja)        // ja = direto para o video (tela apagada ou pagina nova); senao vai pela fila, no mesmo intervalo da TV em que os sprites mudam de lugar (direto, o boneco aparecia um quadro com a cabeca solta)
{
    const u8 a = arte_de(k), q = a < 8 ? ma_onde[a][PG(k, 3)] : 255; u8 t[256], i, z;
    gente_ja[k] = PG(k, 3); if (q == 255) { menu_erro(0xEB0000UL | PG(k, 0) << 8 | PG(k, 3)); return; }
    tabela_pares(t, mapa_obj[PG(k, 0x1A) >> 1 & 7]);
    for (i = 0; i < 4; i++) if (ma_quadro[q].p[i].t[0] != 0xFFFE)
    {
        const u16 onde = T_GENTE + 16 * k + 4 * i; if (ja) *(vu32 *)0xC00004 = VDP_WRITE_VRAM_ADDR((u32)onde * 32);
        for (z = 0; z < 4; z++)
        {
            const u16 r = ma_quadro[q].p[i].t[z]; const u8 *f = r == 0xFFFF ? (const u8 *)ma_tiles : menu_dados + ((u32)r << 1); u8 *o, n = 32;       // o desenho 0 de ma_tiles e vazio
            if (ja) { tiles_peca((const u32 *)f, t, 8); continue; }
            o = (u8 *)vaga_de(fila_n); while (n--) *o++ = t[*f++]; poe_fila(onde + z);
        }
    }
}
static u8 na_fila_gente;                    // dos desenhos na fila, quantos sao de bonecos (eles andam sempre: nao contam como pagina por acabar)
static NI void sobe_gente(u8 ja) { u8 i, n = 0; na_fila_gente = 0; for (i = 0; i < 9; i++) if ((mostra_gente >> i & 1) && gente_ja[i] != PG(i, 3)) { if (!ja && (n > 1 || fila_n > FILA - 16)) return; { const u8 f = fila_n; sobe_quadro(i, ja); na_fila_gente += fila_n - f; } n++; } }
static u8 falta_gente(void) { u8 i; for (i = 0; i < 9; i++) if ((mostra_gente >> i & 1) && gente_ja[i] != PG(i, 3)) return TRUE; return FALSE; }      // alguem espera a vez de ir para o video
static void passo_boneco(u8 k)              // SprAnimate / SprAnimEnd
{
    const u8 a = arte_de(k), an = PG(k, 0x11); const u8 (*p)[2]; u8 f, t;
    if (PG(k, 0x12) != an) { PG(k, 0x12) = an; PG(k, 0x16) = 0; }
    if (a > 7 || (an & 0x7F) > 0x13) { menu_erro(0xEA0000UL | a << 8 | an); return; }
    p = ma_passos[a] + 4 * (an & 0x7F); f = PG(k, 0x16);
    while (!(t = p[f][1]))
    {
        if (an & 0x80) { f = PG(k, 0x21); if (!p[f][1]) break; }
        else if (!f) { PG(k, 0x16) = 0xFF; return; }
        else f = 0;
    }
    PG(k, 0x16) = f;
    if (p[f][0] != PG(k, 3)) { PG(k, 3) = p[f][0]; M8(0xD73)++; }
    PG(k, 0x13) = t - 1;
}
static void carrega_boneco(u8 k)            // SprLoad
{
    const u8 a = arte_de(k); u8 i, *c;
    PG(k, 0x18) = 0; PG(k, 0x12) = PG(k, 3) = 0xFF; M8(0xD15)++; gente_ja[k] = 0xFF; PG(k, 2) = 1;
    if (a > 7) { menu_erro(0xE90000UL | a); return; }
    c = FIM_(0x9480) - 0x102 - 32 * (PG(k, 0x1A) >> 1 & 7);
    for (i = 0; i < 12; i++) { *c-- = ma_cores[a][i]; *c-- = ma_cores[a][i] >> 8; }
}
VOLTA void mt_bonecos(void)                 // InitSprites
{
    static const u16 at[8] = {0x2280, 0x2488, 0x26A0, 0x28A8, 0x2AC0, 0x2CC8, 0x2EE0, 0x20E8}; u8 k;
    for (k = 0; k < 7; k++) { PG(k, 0) = k; PG(k, 0x19) = at[k]; PG(k, 0x1A) = at[k] >> 8; PG(k, 0x11) = 0; PG(k, 0x17) = 1; carrega_boneco(k); passo_boneco(k); }
    PG(7, 0x19) = at[7]; PG(7, 0x1A) = at[7] >> 8; for (k = 7; k < 9; k++) { PG(k, 0) = 0xFF; PG(k, 0x11) = 0; PG(k, 0x17) = 1; }
    M8(0xD2C) = 7; M8(0xD2D) = 0;
}
VOLTA void mt_boneco(void) { carrega_boneco(7); }
VOLTA void mt_bonecos_volta(void) { u8 k; for (k = 0; k < 7; k++) { PG(k, 0) = k; PG(k, 0x11) = 0; PG(k, 0x18) = 0x40; } }
VOLTA void mt_bonecos_some(void) { u8 k; for (k = 0; k < 8; k++) { PG(k, 0) = 0xFF; PG(k, 0x11) = 0; PG(k, 0x18) = 0; } }
VOLTA void mt_troca_some(void) { u8 k; for (k = 0; k < 7; k++) { PG(k, 0) = 0xFF; PG(k, 0x11) = 0; PG(k, 0x18) = 0; } }
static NI void bonecos_quadro(void)            // SprThread
{
    u8 k;
    M8(0xD73) = 0; mostra_gente = 0;
    for (k = 0; k < 9; k++)
    {
        const u8 f = PG(k, 0x18), an = PG(k, 0x11);
        if (PG(k, 0) & 0x80 || f & 0x80) continue;
        if (an != PG(k, 0x12) || (an && (s8)--PG(k, 0x13) < 0)) if (M8(0xD73) < M8(0xD75)) { PG(k, 0x16)++; passo_boneco(k); }
        if (!f) mostra_gente |= 1 << k;
    }
}

// ------------------------------------------------------------------ as cores: 4 linhas de 15 montadas com o que a tela tem (a do SNES tem 16 de 15)
static const u8 oito[32] = {0,0,0,1,1,1,1,2,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,5,6,6,6,6,7,7,7};
static u16 cor_md(u8 i) { const u16 c = *(u16 *)(FIM_(0x9480) - 1 - 2 * i); return oito[c >> 10 & 31] << 9 | oito[c >> 5 & 31] << 5 | oito[c & 31] << 1; }
static u8 com_meia; static u32 meia_l;      // telas dos arquivos: as linhas de celulas que o original escurece pela metade
static u32 sem_l; static u8 sem_c0, sem_c1;    // a pergunta por cima dos arquivos: nestas linhas e colunas nao ha conta de cor (a janela 2 da tela, 2128 e 2129; canal 5)
static u8 linha_bg[8] = {0, 0, 0, 3, 0, 0, 2, 0};      // em que linha de cores fica cada paleta da camada 1
static u8 aperta;                           // duas ou mais paletas de 15 cores na mesma linha: cores quase iguais viram uma so
static inline u16 qual_cor(const u16 *l, u16 c)         // em que lugar (1 a 15) esta c; 0 = nao esta
{
    u16 r; const u16 *p = l + 1;
    asm volatile("moveq #0,%0\n .rept 15\n cmp.w (%1)+,%2\n jeq 1f\n .endr\n jra 2f\n1: move.l %1,%0\n sub.l %3,%0\n lsr.w #1,%0\n subq.w #1,%0\n2:" : "=&d"(r), "+a"(p) : "d"(c), "a"(l) : "cc", "memory");
    return r;
}
static const u8 vezes3[15] = {147, 108, 75, 48, 27, 12, 3, 0, 3, 12, 27, 48, 75, 108, 147}, vezes5[15] = {245, 180, 125, 80, 45, 20, 5, 0, 5, 20, 45, 80, 125, 180, 245}, vezes2[15] = {98, 72, 50, 32, 18, 8, 2, 0, 2, 8, 18, 32, 50, 72, 98};
static u8 poe_cor(u8 ln, u16 c, u16 b)     // a cor c na linha ln, para a paleta b: a que ja existe, um lugar sem dono ou a mais parecida
{
    u16 *const l = G->cor[ln], *const de = G->cor_de[ln], e = 0xFFFF; u8 i, m = 1;
    i = qual_cor(l, c); if (i) { de[i] |= b; return i; }
    if (!aperta) { i = qual_cor(de, 0); if (i && (i < 14 || !com_meia || ln != 3)) { l[i] = c; de[i] = b; return i; } }      // com lugar livre, nem procura a parecida
    {
        const u8 *const pr = vezes3 + 7 - (c >> 1 & 7), *const pg = vezes5 + 7 - (c >> 5 & 7), *const pb = vezes2 + 7 - (c >> 9 & 7);
        for (i = 1; i < 16; i++) if (de[i])
        {
            const u16 x = l[i], d = pr[(u8)x >> 1 & 7] + pg[(u8)x >> 5] + pb[x >> 9 & 7];
            if (d < e) { e = d; m = i; }
        }
    }
    if (!aperta || e > 5) for (i = 1; i < (com_meia && ln == 3 ? 14 : 16); i++) if (!de[i]) { l[i] = c; de[i] = b; return i; }
    de[m] |= b;
    return m;
}
static u8 esquece;                          // as paletas (pal_bit) que mudaram: os desenhos guardados com elas nao valem mais
static u8 difere(const u8 *a, const u8 *b) { u8 i = 16; while (i--) if (*a++ != *b++) return TRUE; return FALSE; }
static u8 divisao(void) { return com_meia ? 1 : M8(0x67) != 0x0D ? 0 : M8(0x299F) ? 3 : 2; }      // quem usa as linhas de cores: 1 = arquivos; 2 = modo de luta, 3 = nome (nestas duas as janelas ficam com as linhas 1 e 3)
static u8 div_ja;
// a pagina inteira mudou (outra aba do menu): a antiga fica na tela, com as cores e os bonecos dela, ate a nova estar pronta; ai troca tudo de uma vez, como no SNES
static u8 no_escuro, breu;                  // breu: abrindo, e a tela ainda esta toda preta (o video fica desligado): nada espera a TV
static u8 segura_n, segura, segura_t, seta_falta, linha_mao, seta_l[16];
static u16 t_obj = T_OBJ;                   // qual das duas copias esta na tela
#define OUTRA (t_obj == T_OBJ ? T_GENTE + 144 : T_OBJ)
static void sobe_seta(u16 v)                 // a mao, os icones e as setas com as cores de agora
{
    u8 t[256];
    tabela_pares(t, mapa_obj[0]); *(vu32 *)0xC00004 = VDP_WRITE_VRAM_ADDR((u32)v * 32); tiles_peca(ma_obj, t, 64 * 8); tiles_peca(ma_dig, t, 10 * 8);
    tabela_pares(t, seta_l); *(vu32 *)0xC00004 = VDP_WRITE_VRAM_ADDR((u32)(v + 36) * 32); tiles_peca(ma_obj + 36 * 8, t, 4 * 8);
}
static void poe_paleta(void)
{
    memcpy(paleta, G->cor[0], 32); memcpy(paleta + 16, ma_jan_pal[M8(0xD8C) & 7], 32); memcpy(paleta + 32, G->cor[2], 32); memcpy(paleta + 48, G->cor[3], 32); if (div_ja > 1) { memcpy(paleta + 16, ma_jan2_pal[0][M8(0xD8C) & 7], 32); memcpy(paleta + 48, ma_jan2_pal[1][M8(0xD8C) & 7], 32); } paleta[0] = 0;
    if (!breu) aplica_brilho();             // no preto nao muda nada: clareia() faz a conta quando a luz vier
}
static NI void aproxima(u16 x, const u16 *c, u16 *d, u8 n)       // d: de cada cor pedida ate a mais parecida das que ja tem lugar
{
    const u8 *const pr = vezes3 + 7 - (x >> 1 & 7), *const pg = vezes5 + 7 - (x >> 5 & 7), *const pb = vezes2 + 7 - (x >> 9 & 7);
    for (; n--; c++, d++) { const u16 y = *c, z = pr[(u8)y >> 1 & 7] + pg[(u8)y >> 5] + pb[y >> 9 & 7]; if (z < *d) *d = z; }
}
static u8 ausente(u8 terceira, u8 pal); static u8 reparte_cores(void); static void prende(void);       // as paletas que a pagina nao usa nao guardam cores
static NI void refaz_cores(void)
{
    const u8 div = divisao();
    if (div == 2) memset(T->suja_t, 255, sizeof(T->suja_t));      // o texto em sprites leva as cores no desenho
    if (div != div_ja) { VDP_setHilightShadow(div != 0); linha_bg[1] = linha_bg[7] = div == 1 ? 2 : 0; linha_bg[4] = linha_bg[5] = div ? 2 : 0; suja_tudo = 1; memset(G->cor_soma, 0, sizeof(G->cor_soma)); memset(G->cor_de, 0, sizeof(G->cor_de)); esquece = 255; }      // nos arquivos nao ha retratos: as carinhas usam a linha deles
    // {tipo: 0 = camada 1, 1 = camada 3, 2 = gente; paleta; ultimo indice}, por ordem de importancia
    static const u8 ord[][4] = {{0, 0, 0, 7}, {0, 1, 0, 3}, {0, 0, 2, 7}, {0, 1, 6, 3}, {0, 0, 7, 3}, {0, 0, 4, 7}, {0, 1, 4, 3}, {0, 2, 0, 15}, {0, 0, 5, 15}, {0, 1, 2, 3}, {0, 0, 1, 7},
                                {2, 2, 1, 15}, {2, 0, 6, 15}, {2, 2, 3, 15}, {2, 2, 5, 15}, {3, 0, 3, 15}, {3, 2, 2, 15}, {3, 2, 4, 15}, {3, 2, 6, 15}, {3, 2, 7, 15}};
    static u8 usa_ja; u8 i, k, m[16], usa = 0; u16 a, b;
    for (k = 0; k < 9; k++) if (mostra_gente >> k & 1) usa |= 1 << (PG(k, 0x1A) >> 1 & 7);
    if (viu != viu_ja || usa != usa_ja || div != div_ja)      // mudou quem aparece: as duas linhas das paletas de 15 cores sao divididas de novo
        { for (i = 4; i < sizeof(ord) / 4; i++) if (i > 10 || (div && !ord[i][1] && linha_bg[ord[i][2]])) G->cor_soma[i] = 0; G->cor_soma[7] = 0; for (k = 1; k < 16; k++) { G->cor_de[2][k] = G->cor_de[3][k] = 0; G->cor_de[0][k] &= ~(1 << 7); }
          u8 n2 = viu >> 6 & 1, n3 = viu >> 3 & 1; for (k = 1; k < 8; k++) if (usa >> k & 1) { linha_obj[k] = n3 < n2 || (n3 == n2 && !(k & 1)) ? 3 : 2; if (linha_obj[k] == 3) n3++; else n2++; } linha_obj[0] = div > 1 ? 0 : !n3 ? 3 : !n2 ? 2 : 0; }          // os icones da barra e a mao ficam numa linha que sobrar

    viu_ja = viu; usa_ja = usa; div_ja = div;
    if (reparte_cores()) { for (i = 0; i < 11; i++) G->cor_soma[i] = 0; for (k = 1; k < 16; k++) G->cor_de[0][k] = 0; }      // as cores que ficam acham o mesmo lugar (poe_cor procura primeiro)
    u32 somas[sizeof(ord) / 4]; u8 muda = FALSE, outro_rosto = FALSE;
    for (i = 0; i < sizeof(ord) / 4; i++)
    {
        const u8 *o = ord[i], ln = o[1] == 2 ? linha_obj[o[2]] : o[1] ? o[0] : linha_bg[o[2]], base = o[1] == 0 ? o[2] << 4 : o[1] == 1 ? o[2] << 2 : 0x80 | o[2] << 4; u32 h = 1;
        const u8 ate = (div == 1 || div == 2) && i == 5 ? 15 : o[3];       // paleta 4: nos arquivos, as carinhas usam as 15
        if (!(!div && o[1] < 2 && ausente(o[1], o[2])) && !(ONDA && (o[1] == 1 || (0x514 >> i & 1))) && !(com_meia && i == 2) && !(div > 1 && (i == 2 || i == 4 || i == 10)) && !(div == 2 && i == 8) && !(div == 3 && i == 5) && !((o[1] == 2 && o[2] && !(usa >> o[2] & 1)) || (o[1] == 0 && (o[2] == 3 || o[2] == 6) && !(viu >> o[2] & 1))))
            { const u16 *p = (u16 *)(FIM_(0x9480) - 1 - 2 * base); for (k = ate + 1; k--; ) h = (h << 5) + h + *p--; if (i == 7) h += *(u32 *)(FIM_(0x9480) - 1 - 2 * 0xFF) + seta_pal; h |= 1; }
        else h = 0;
        somas[i] = h; if (!div && i < 11 && !ln && h != G->cor_soma[i]) muda = TRUE;
    }
    if (muda)                               // a linha das letras: os lugares que sobram depois das letras vao para as cores que mais fazem falta aos icones, e nao para as primeiras que chegam
    {
        u16 c[56], quem[56], d[56]; u8 dobro[56], n = 0, q; const u8 *o;
        for (k = 1; k < 16; k++) G->cor_de[0][k] &= ~0x7FF;
        for (i = 0; i < 11; i++) G->cor_soma[i] = 0;
        for (i = 0; i < 4; i++) if (somas[i]) { o = ord[i]; for (k = 1; k <= o[3]; k++) poe_cor(0, cor_md((o[1] ? o[2] << 2 : o[2] << 4) | k), 1 << i); }
        for (; i < 11; i++) if (somas[i]) { o = ord[i]; if ((o[1] == 2 ? linha_obj[0] : o[1] ? 0 : linha_bg[o[2]]) == 0) for (k = 1; k <= o[3] && n < 56; k++) { const u16 x = cor_md((o[1] == 0 ? o[2] << 4 : o[1] == 1 ? o[2] << 2 : 0x80) | k); const u8 dois = i == 8 ? (k == 1 ? 3 : 1) : i == 7 && k > 2 && k < 8;       // a cor 1 dos icones e o fundo deles, a maior area
                q = qual_cor(G->cor[0], x); if (q && G->cor_de[0][q]) continue; for (q = 0; q < n && c[q] != x; q++); if (q < n) { dobro[q] |= dois; continue; } c[n] = x; quem[n] = 1 << i; dobro[n] = dois; d[n++] = 0xFFFF; } }      // contam em dobro os icones grandes da pagina e os cinzas da barra (sao cinco icones)
        for (q = 0, k = 1; ; )
        {
            u16 maior = 0; u8 qual = 0;
            for (; k < 16; k++) if (G->cor_de[0][k]) aproxima(G->cor[0][k], c, d, n);      // so da primeira vez: as cores das letras
            for (i = 0; i < n; i++) { const u16 v = d[i] << dobro[i]; if (v > maior) { maior = v; qual = i; } }
            if (!maior) break;
            q = qual_cor(G->cor[0], c[qual]); if (!q || G->cor_de[0][q]) { q = qual_cor(G->cor_de[0], 0); if (!q) break; }
            G->cor[0][q] = c[qual]; G->cor_de[0][q] = quem[qual]; aproxima(c[qual], c, d, n);
        }
    }
    for (i = 0; i < sizeof(ord) / 4; i++)
    {
        const u8 *o = ord[i], ln = o[1] == 2 ? linha_obj[o[2]] : o[1] ? o[0] : linha_bg[o[2]], base = o[1] == 0 ? o[2] << 4 : o[1] == 1 ? o[2] << 2 : 0x80 | o[2] << 4; const u32 h = somas[i]; const u16 eu = 1 << (i < 12 ? i : i - 11);
        const u8 ate = (div == 1 || div == 2) && i == 5 ? 15 : o[3];
        if (h == G->cor_soma[i]) continue;
        if ((i == 12 || i == 15) && h && G->cor_soma[i]) outro_rosto = TRUE;      // o retrato que esta na tela trocou de cores: vem outro heroi
        G->cor_soma[i] = h; if (!muda || i > 10 || ln) for (k = 1; k < 16; k++) G->cor_de[ln][k] &= ~eu;      // na linha das letras os lugares ja foram dados, ali em cima
        if (!h) continue;
        aperta = FALSE; if (ln >= 2) { u8 q = viu >> (ln == 2 ? 6 : 3) & 1; for (k = 1; k < 8; k++) if (usa >> k & 1 && linha_obj[k] == ln) q++; aperta = q > 1 || (div == 1 && ln == 2); }
        memset(m, 0, 16); for (k = 1; k <= ate; k++) m[k] = poe_cor(ln, cor_md(base | k), eu);
        if (o[1] == 2)
        {
            if (!o[2])                       // a seta da barra e das listas (desenhos 22 a 33) usa as tres ultimas cores da paleta 7
            {
                static u32 seta_ja; u8 *const s_ = seta_l; memset(s_, 0, 16); for (k = 13; k < 16; k++) s_[k] = seta_pal ? poe_cor(ln, cor_md(0xF0 | k), eu) : m[k];
                const u32 seta = (u32)s_[13] << 16 | s_[14] << 8 | s_[15]; if (seta != seta_ja || difere(m, mapa_obj[0])) { seta_ja = seta; memcpy(mapa_obj[0], m, 16); for (k = 0; k < 9; k++) if (!(PG(k, 0x1A) >> 1 & 7)) gente_ja[k] = 0xFF; if (segura || no_escuro) seta_falta = TRUE; else sobe_seta(t_obj); }
                continue;
            }
            if (!difere(m, mapa_obj[o[2]])) continue;
            memcpy(mapa_obj[o[2]], m, 16);
            for (k = 0; k < 9; k++) if ((PG(k, 0x1A) >> 1 & 7) == o[2]) gente_ja[k] = 0xFF;
        }
        else if (o[1] == 0) { u8 *t = troca1[o[2]]; if (t[255] != (m[15] << 4 | m[15]) || difere(m, t)) { tabela_pares(t, m); esquece |= pal_bit[o[2]]; } }
        else { u8 *t = troca3[o[2] >> 1]; u8 dif = 0; for (a = 0; a < 4; a++) for (b = 0; b < 4; b++) { const u8 v = m[a] << 4 | m[b]; if (t[a << 4 | b] != v) { t[a << 4 | b] = v; dif = 1; } } if (dif) esquece |= 64; }
    }
    if (outro_rosto && !segura && !no_escuro) { prende(); if (segura) segura_n = 4; }      // as cores e o desenho do retrato entram juntos, como no SNES; antes o rosto velho ficava 18 quadros com as cores do novo
    if (!segura) poe_paleta();
}

// ------------------------------------------------------------------ as tabelas por linha (HDMA)
static const u8 por_modo[8] = {1, 2, 2, 4, 4, 4, 2, 4};
static void abre_canal(Canal *c, u8 k) { u16 r; c->ligado = (M8(0xD13) >> k & 1) && canal[k].banco == 0x7E && (c->p = acha(canal[k].a, &r)); c->modo = canal[k].dmap; c->reg = canal[k].bbad; c->cont = 0; c->faz = c->ja = FALSE; }
static struct { u8 linha, canal, v[4]; } evento[40];        // o que as tabelas mudam nas proximas 8 linhas (escrever de novo o mesmo valor nao conta)
static NI u8 anda8(Canal *c, u8 qual)          // anda 8 linhas de uma tabela; volta com um bit por linha que mudou
{
    const u8 *p = c->p; u8 cont = c->cont, faz = c->faz, i, r = 0; const u8 n = por_modo[c->modo & 7];
    for (i = 0; i < 8; i++)
    {
        if (!(cont & 0x7F)) { cont = *p--; if (!cont) { c->ligado = FALSE; break; } faz = TRUE; if (c->junto) c->ja = FALSE; }
        if (!faz) { u8 k = cont; if (k > 8 - i) k = 8 - i; cont -= k; i += k - 1; continue; }
        {
            u8 *v = c->v, dif;
            if (n == 1) { dif = v[0] != p[0]; v[0] = p[0]; } else if (n == 2) { dif = v[0] != p[0] || v[1] != p[-1]; v[0] = p[0]; v[1] = p[-1]; } else { dif = TRUE; v[0] = p[0]; v[1] = p[-1]; v[2] = p[-2]; v[3] = p[-3]; }
            p -= n;
            if ((dif || !c->ja) && n_evento < 40) { c->ja = TRUE; r |= 1 << i; evento[n_evento].linha = i; evento[n_evento].canal = qual; memcpy(evento[n_evento++].v, v, 4); }
        }
        cont--; faz = cont >> 7; if (!(cont & 0x7F)) faz = FALSE;
    }
    c->p = p; c->cont = cont; c->faz = faz; return r;
}
static struct { Canal c[8]; u16 h1, v1, v3; u8 tm, modo, wh[4], n; } R;
static struct { Trecho t1[12], t3[8]; u8 n1, n3; u16 assina; } D;
// As linhas ja descritas ficam guardadas: enquanto as tabelas de rolagem forem as mesmas, uma volta nova nao le tabela nenhuma.
typedef struct { u16 assina; u8 n1, n3; u16 onde; u32 m1[2], m3[2]; } Descrita;     // m1 e m3: que linhas dos mapas ela usa
typedef struct {                                // o que letras_acha (assembly) le e escreve; os deslocamentos estao la
    u16 *nome; const u32 *chave; const u8 *tem; Guardados *g; const u16 *pontas; u16 resta, lim, nn, cel;      // 0 4 8 12 16 | 20 22 24 26
    u8 pals, visto, um, guarda, solto, mudou, refaz, q; u16 pal; u8 folga[2];                                    // 28 29 30 31 32 33 34 35 | 36 38
    u8 lc[32], lp[32]; u16 lt[32]; u8 paleta[8][4];                                                              // 40 72 104 168
} Lote;
typedef struct {                                // o de jan_anda
    const u32 *w; u32 *onde, *velha; u16 *jan; u8 *usos; const u8 *const *tab; u32 *tile, *ordem; u16 resta, cabe; u8 luz, vez, mudou, ja;         // 0 4 8 12 16 20 24 28 | 32 34 | 36 37 38
    const u8 *estilo, *estilos, *tiles;                                                                           // 40 44 48 52
} Janelas;
typedef struct { Lote lote; Janelas jan; u32 soma, onde, soma_d[4]; u8 usa_d[28]; u16 usados, cabem; u8 cheio, reta, cor1[64], cor3[64], tem_1, tem_3, reparte, frase, presas, ja_guardada, confere_em, conferindo, descrita, guardado, ver3, refaz_spr; u16 custo, aperto; Descrita l[28]; u32 pedaco[][3]; } Linhas;      // cor1 e cor3: as paletas usadas em cada linha dos mapas (0 = linha vazia)
static Linhas *L; static u32 opt_de[2];       // opt_de: que linhas do mapa 3 disseram a rolagem das colunas (modo 2)
static const u16 *linha1(u8 l) { return (u16 *)(FIM_(0x2E00) - 1) - 32 * l; }          // onde comeca cada linha dos mapas
static u8 jan_de[28];                       // de que linha do mapa das janelas sai cada linha de celulas da tela (nas telas dos arquivos a rolagem delas muda no meio)
static const u16 *linha2(u8 l) { return (u16 *)(FIM_(0x3E00) - 1) - 32 * l; }
static const u16 *linha3(u8 l) { return l >= 48 ? &F->bg3[l - 48][31] : G->de3[l] ? (const u16 *)(0xFFFF0000UL | G->de3[l]) : (u16 *)(FIM_(0x4E00) - 1) - 32 * l; }
static NI void abre_linhas(void)
{
    u8 k;
    for (R.n = 0, k = 1; k < 8; k++) if (!(canal[k].dmap & 0x40)) { abre_canal(&R.c[R.n], k); if (R.c[R.n].ligado) R.n++; }      // so os ligados
    { u8 j; for (k = 0; k < R.n; k++) for (R.c[k].junto = FALSE, j = 0; j < R.n; j++) if (j != k && R.c[j].reg == R.c[k].reg) R.c[k].junto = TRUE; }
    R.h1 = M16(0xD04); R.v1 = M16(0xD06); R.v3 = M16(0xD0E); R.tm = M8(0x9689); R.modo = 9; for (k = 0; k < 4; k++) R.wh[k] = *(FIM_(0x9683) - k);
}
static u8 reparte(Trecho *t, u8 n, u8 de, u8 ate, u16 y, u8 desl, u8 a, u8 b, u8 vira, u8 c0, u8 c1)          // as linhas de..ate da celula, seguidas no mapa a partir de y
{
    while (de < ate && n < (c0 || c1 < 31 ? 12 : 8))
    {
        const u8 f = y & 7; u8 k = 8 - f; Trecho *u = t + n++;
        if (k > ate - de) k = ate - de;
        u->de = de; u->n = k; u->y = f; u->linha = y >> 3 & 63; u->desl = desl; if (a < b && !(a & 7) && !(~b & 7) && !desl) { u->a = 1; u->b = 0; u->f0 = a >> 3; u->f1 = b >> 3; } else { u->a = a; u->b = b; u->f0 = 32; u->f1 = 0; } u->vira = vira; u->c0 = c0; u->c1 = c1; de += k; y += k;
    }
    return n;
}
static struct { u16 v; u8 c0, c1; } opt[6]; static u8 opt_linha;       // modo 2: grupos de colunas vizinhas com a mesma rolagem (FFFF = a da camada)
static void le_colunas(u8 l)
{
    const u16 *p = linha3(l); u8 c; u16 v = 0xFFFF;
    opt_linha = l; opt_de[l >> 5] |= 1UL << (l & 31); opt_n = 1; opt[0].v = 0xFFFF; opt[0].c0 = 0;
    for (c = 1; c < 32; c++)
    {
        const u16 e = *p--, n = e & 0x2000 ? e & 0x3FF : 0xFFFF;
        if (n != v) { v = n; opt[opt_n - 1].c1 = c - 1; if (opt_n < 6) opt_n++; opt[opt_n - 1].v = n; opt[opt_n - 1].c0 = c; }
    }
    opt[opt_n - 1].c1 = 31;
}
                                            // L->ja_guardada: desce_linha ja deixou a descricao guardada
static inline u32 resume3(u32 h, const u32 *o) { h = (h << 5 | h >> 27) + *o++; h = (h << 5 | h >> 27) + *o++; return (h << 5 | h >> 27) + *o; }
static NI u8 desce_linha(void)              // nada mudou desde a linha de cima: os mesmos pedacos, uma linha de mapa abaixo, escritos aqui e no lugar guardado de uma vez
{
    const Descrita *const d = &L->l[lin - 1]; Descrita *const e = &L->l[lin]; const u8 n = d->n1 + d->n3; const u32 *q = L->pedaco[d->onde]; u32 *g = L->pedaco[L->usados], h = 0; u8 i; Trecho *t;
    if (L->usados + n > L->cabem) return FALSE;
    D.n1 = e->n1 = d->n1; D.n3 = e->n3 = d->n3; e->onde = L->usados; L->usados += n;
    e->m1[0] = d->m1[0] << 1 | d->m1[1] >> 31; e->m1[1] = d->m1[1] << 1 | d->m1[0] >> 31; e->m3[0] = d->m3[0] << 1 | d->m3[1] >> 31; e->m3[1] = d->m3[1] << 1 | d->m3[0] >> 31;
    q += 3 * D.n1; g += 3 * D.n1;           // de tras para a frente, como em descreve_linha
    #define DESCE_(linha_) { u32 *o = (u32 *)t; const u8 l = (((const Trecho *)(q - 3))->linha + 1) & 63; q -= 3; g -= 3; o[0] = q[0]; o[1] = q[1]; g[2] = o[2] = q[2]; t->linha = l; g[0] = o[0]; g[1] = o[1]; t->mapa = linha_(l); h = resume3(h, o); }
    for (i = D.n1, t = D.t1 + i; i--; ) { t--; DESCE_(linha1) }
    h = h << 7 | h >> 25; q += 3 * n; g += 3 * n;
    for (i = D.n3, t = D.t3 + i; i--; ) { t--; DESCE_(linha3) }
    e->assina = D.assina = (u16)(h >> 16) * 31U + (u16)h; if (lin == 27) L->cheio = 2;
    L->ja_guardada = 1; return TRUE;
}
static NI void descreve_linha(void)            // as proximas 8 linhas da tela
{
    const u8 w12 = M8(0x9680), w34 = M8(0x9681), tmw = M8(0x968B); u8 i, k, muda = 0; u16 s = 0;
    D.n1 = D.n3 = 0; n_evento = 0;
    for (k = 0; k < R.n; k++) if (R.c[k].ligado)
    {
        Canal *c = &R.c[k];
        if (!c->faz && (c->cont & 0x7F) > 8) c->cont -= 8; else muda |= anda8(c, k);
    }
    if (lin && L->cheio && L->reta && !muda)          // nada mudou desde a linha de cima, que era inteira: a mesma descricao, 8 pontos adiante
    {
        if (desce_linha()) return;
        { const Descrita *const d = &L->l[lin - 1]; const u32 *q = L->pedaco[d->onde]; Trecho *t; D.n1 = d->n1; D.n3 = d->n3;
        for (i = D.n1, t = D.t1; i--; t++) { u32 *o = (u32 *)t; *o++ = *q++; *o++ = *q++; *o++ = *q++; t->linha = (t->linha + 1) & 63; }
        for (i = D.n3, t = D.t3; i--; t++) { u32 *o = (u32 *)t; *o++ = *q++; *o++ = *q++; *o++ = *q++; t->linha = (t->linha + 1) & 63; } }
    }
    else { L->reta = !(muda & 0xFE); for (i = 0; i < 8; )
    {
        const u16 y = 8 * lin + i + 1; u8 a1 = 1, b1 = 0, a3 = 1, b3 = 0, ate = i + 1;
        if (muda >> i & 1) for (k = 0; k < n_evento; k++) if (evento[k].linha == i) { const Canal *c = &R.c[evento[k].canal]; const u8 *v = evento[k].v; switch (c->reg)
        {
            case 0x0D: R.h1 = v[0] | v[1] << 8; if ((c->modo & 7) == 3) R.v1 = v[2] | v[3] << 8; break;
            case 0x0E: R.v1 = v[0] | v[1] << 8; break;
            case 0x12: R.v3 = v[0] | v[1] << 8; break;
            case 0x05: R.modo = v[0]; break;
            case 0x2C: R.tm = v[0]; break;
            case 0x26: memcpy(R.wh, v, por_modo[c->modo & 7]); break;
            case 0x28: memcpy(R.wh + 2, v, 2); break;
            case 0x29: R.wh[3] = v[0]; break;
            case 0x10: case 0x31: case 0x18: break;    // rola_janelas;   // o degrade (le_degrade); e a tabela de colunas trocada no meio da tela, so durante a entrada da lista de equipamento [FALTA]
            default: menu_erro(0xE80000UL | c->reg);
        } }
        while (ate < 8 && !(muda >> ate & 1)) ate++;
        if (tmw & 1) { if (w12 & 2) { a1 = R.wh[0]; b1 = R.wh[1]; } else if (w12 & 8) { a1 = R.wh[2]; b1 = R.wh[3]; } }
        if (tmw & 4) { if (w34 & 2) { a3 = R.wh[0]; b3 = R.wh[1]; } else if (w34 & 8) { a3 = R.wh[2]; b3 = R.wh[3]; } }
        if ((R.modo & 7) == 2)              // modo 2: a camada 3 nao aparece; ela diz a rolagem vertical de cada coluna da camada 1
        {
            const u8 l3 = (R.v3 >> 3) + 1 & 63; u8 g;
            if (l3 != opt_linha) le_colunas(l3);
            if (R.tm & 1) for (g = 0; g < opt_n; g++) D.n1 = reparte(D.t1, D.n1, i, ate, y + (opt[g].v == 0xFFFF ? R.v1 : opt[g].v), R.h1, a1, b1, 0, opt[g].c0, opt[g].c1);
        }
        else
        {
            if (R.tm & 1) D.n1 = reparte(D.t1, D.n1, i, ate, y + R.v1, R.h1, a1, b1, 0, 0, 31);
            if (R.tm & 4 && !ONDA) D.n3 = reparte(D.t3, D.n3, i, ate, y + R.v3, 0, a3, b3, R.modo & 8, 0, 31);
        }
        i = ate;
    } }
    { u32 h = 0; for (i = D.n1; i--; ) { Trecho *t = &D.t1[i]; t->mapa = linha1(t->linha); h = resume3(h, (const u32 *)t); } h = h << 7 | h >> 25;
      for (i = D.n3; i--; ) { Trecho *t = &D.t3[i]; t->mapa = linha3(t->linha); h = resume3(h, (const u32 *)t); } s = (u16)(h >> 16) * 31U + (u16)h; }
    D.assina = s;
}
static u32 ve1[2], ve3[2], ve2;            // o que esta passada tem de olhar
static NI u32 soma_linhas(void)               // resumo de tudo de que a descricao das linhas depende
{
    u32 h = (u32)R.h1 << 16 | R.v1; u8 k; u16 y, n;
    #define SOMA_(v) (h = (h << 5 | h >> 27) + (v))
    SOMA_(R.v3); SOMA_((u32)R.tm << 24 | (u32)R.modo << 16 | M8(0x9680) << 8 | M8(0x9681)); SOMA_(*(u32 *)R.wh); SOMA_(M8(0x968B) << 1 | (ONDA ? 1 : 0));
    for (k = 0; k < R.n; k++)
    {
        const u8 *p = R.c[k].p; const u8 m = por_modo[R.c[k].modo & 7]; SOMA_((u16)R.c[k].reg << 8 | R.c[k].modo); if (R.c[k].reg == 5) SOMA_(L->ver3);
        for (y = 0; y < 224; ) { const u8 c = *p--; SOMA_(c); if (!c) break; n = c & 0x80 ? m * (c & 0x7F) : m; y += c & 0x7F; while (n--) SOMA_(*p--); }
    }
    return h;
}
static u32 onde_tabelas(void) { u32 h = 0; u8 k; for (k = 0; k < R.n; k++) h = (h << 3 | h >> 29) + (u32)R.c[k].p; return h; }      // logo depois de abre_linhas
static u8 outras_tabelas(void) { return soma_linhas() != L->soma || onde_tabelas() != L->onde; }        // o jogo troca de tabela (sao duas de cada) e reescreve a que ficou de lado: mesmo conteudo em outro lugar tambem conta
static NI void guarda_linha(void)
{
    Descrita *d = &L->l[lin]; const u8 n = D.n1 + D.n3; u8 i; u32 *q = L->pedaco[L->usados];
    if (L->ja_guardada) { L->ja_guardada = 0; return; }
    if (!lin) L->usados = 0, L->cheio = 1, q = L->pedaco[0];
    if (L->usados + n > L->cabem) { L->cheio = 0; return; }
    d->assina = D.assina; d->n1 = D.n1; d->n3 = D.n3; d->onde = L->usados; L->usados += n; d->m1[0] = d->m1[1] = d->m3[0] = d->m3[1] = 0;
    for (i = 0; i < D.n1; i++) { const u32 *o = (const u32 *)&D.t1[i]; const u8 l = D.t1[i].linha; d->m1[l >> 5] |= 1UL << (l & 31); *q++ = *o++; *q++ = *o++; *q++ = *o++; }
    for (i = 0; i < D.n3; i++) { const u32 *o = (const u32 *)&D.t3[i]; const u8 l = D.t3[i].linha; d->m3[l >> 5] |= 1UL << (l & 31); *q++ = *o++; *q++ = *o++; *q++ = *o++; }
    if (lin == 27 && L->cheio) L->cheio = 2;
}
static NI void abre_guardada(void)
{
    const Descrita *d = &L->l[lin]; const u32 *q = L->pedaco[d->onde]; u8 i; Trecho *t;
    D.assina = d->assina; D.n1 = d->n1; D.n3 = d->n3;
    for (i = D.n1, t = D.t1; i--; t++) { u32 *o = (u32 *)t; *o++ = *q++; *o++ = *q++; *o++ = *q++; t->mapa = linha1(t->linha); }
    for (i = D.n3, t = D.t3; i--; t++) { u32 *o = (u32 *)t; *o++ = *q++; *o++ = *q++; *o++ = *q++; t->mapa = linha3(t->linha); }
}
static inline u8 limpa_guardada(void)         // o mesmo que linha_limpa, sem abrir a linha
{
    const Descrita *d = &L->l[lin];
    return T->linha[lin] == (u16)(d->assina | 1) && !(ve2 >> lin & 1) && !(d->m1[0] & ve1[0]) && !(d->m1[1] & ve1[1]) && !(d->m3[0] & ve3[0]) && !(d->m3[1] & ve3[1]);
}
static NI u8 linha_limpa(void)                 // nada do que esta linha de celulas usa mudou
{
    u8 i; const u16 a = D.assina | 1;
    if (T->linha[lin] != a) { T->linha[lin] = a; return FALSE; }
    if (ve2 >> lin & 1) return FALSE;
    for (i = 0; i < D.n1; i++) if (ve1[D.t1[i].linha >> 5] >> (D.t1[i].linha & 31) & 1) return FALSE;
    for (i = 0; i < D.n3; i++) if (ve3[D.t3[i].linha >> 5] >> (D.t3[i].linha & 31) & 1) return FALSE;
    return TRUE;
}
static u32 soma_tabela(const u32 *p, u16 n);
static NI u32 so_dina(void)                    // o jogo copia de novo, a cada letra escrita, todos os desenhos feitos na hora: so as linhas que usam um pedaco (32 desenhos) que mudou de verdade
{
    u8 k, m = suja_dina & 2 ? 16 : 0, i; u32 q = 0;
    if (suja_dina & 1) for (k = 0; k < 4; k++) { u16 r; const u8 *p = acha(base3[k] + 512 * k, &r); const u32 h = p && r >= 512 ? soma_tabela((const u32 *)(p - 511), 16) + base3[k] : versao | 1UL << 31; if (h != L->soma_d[k]) { L->soma_d[k] = h; m |= 1 << k; } }
    for (i = 28; i--; ) { q <<= 1; if (L->usa_d[i] & m) q |= 1; }
    return q & tem_dina;
}
static u8 vazio(const u16 *p) { u8 i; for (i = 32; i--; ) { const u16 v = *p-- & 0x3FF; if (v && v != 0xFF && !(com_meia && v == 0x100)) return FALSE; } return TRUE; }

// ------------------------------------------------------------------ o plano A: uma celula
static u32 espelha(u32 v) { v = v << 16 | v >> 16; v = (v & 0x00FF00FF) << 8 | (v >> 8 & 0x00FF00FF); return (v & 0x0F0F0F0F) << 4 | (v >> 4 & 0x0F0F0F0F); }
static inline u32 troca_(u32 v, const u8 *t) { const u16 a = v >> 16, b = v; return (u32)(u16)(t[a >> 8] << 8 | t[(u8)a]) << 16 | (u16)(t[b >> 8] << 8 | t[(u8)b]); }
static u32 plano2(const u8 *p) { return ma_bit[p[0]] | ma_bit[p[-1]] << 1; }              // duas fileiras de bits da memoria do SNES (de tras para a frente)
static const u32 *letra(u16 t) { return t == 0x2F ? ma_letra : (u16)(t - 0xD4) < 10 ? ma_letra + 8 * (t - 0xD3) : ma_tiles + 8 * t; }      // as letras de 2 bits da camada 3
static u32 tmp3[8]; VOLTA u32 tmp1[8]; static u16 tem3, tem1;           // o ultimo desenho da memoria ja aberto (tem3 e tem1: qual)
#define FRASE(t) (L->frase && (t) >= 0x21 && (t) < 0x81)       // na escolha do arquivo do New Game +, estes desenhos sao a frase escrita em 5E00, e nao a fonte
static void poe_frase(u8 liga) { L->frase = liga; memset(G->chave, 0, sizeof(G->chave)); suja_tudo = TRUE; }       // os desenhos guardados com estes numeros nao valem mais
static const u32 *fonte3(u16 t)             // o desenho t da camada 3, 8 linhas de 8 pontos (0 a 3)
{
    const u8 *p; u16 r; u8 y;
    if (FRASE(t)) { p = acha(0x5E00 + 16 * (t - 0x21), &r); if (!p) return ma_tiles + 8 * 0xFF; }
    else if (t < 0x100) { if (t >= 24 || t & 8) return letra(t); p = T->etiqueta + 255 - 16 * ((t & 7) | (t >> 1 & 8)); }
    else if (t >= 0x180 || !(p = acha(base3[t >> 5 & 3] + 16 * (t & 0x7F), &r))) return ma_tiles + 8 * 0xFF;
    if (tem3 != t) { tem3 = t; for (y = 0; y < 8; y++, p -= 2) tmp3[y] = plano2(p); }
    return tmp3;
}
static const u32 *crua(const u8 *q)         // um desenho das janelas (numeros de 0 a 48) de volta aos pontos do SNES, em tmp1: so a tela de nome e as camadas de letras pedem
{
    static const u8 par[49] = {0x99, 0x9A, 0x9B, 0x9C, 0x9D, 0x9E, 0x9F, 0xA9, 0xAA, 0xAB, 0xAC, 0xAD, 0xAE, 0xAF, 0xB9, 0xBA, 0xBB, 0xBC, 0xBD, 0xBE, 0xBF, 0xC9, 0xCA, 0xCB, 0xCC, 0xCD, 0xCE, 0xCF, 0xD9, 0xDA, 0xDB, 0xDC, 0xDD, 0xDE, 0xDF, 0xE9, 0xEA, 0xEB, 0xEC, 0xED, 0xEE, 0xEF, 0xF9, 0xFA, 0xFB, 0xFC, 0xFD, 0xFE, 0xFF};
    u8 *o = (u8 *)tmp1, n = 32; tem1 = 0xFFFF; while (n--) *o++ = par[*q++]; return tmp1;
}
static const u32 *fonte1(u16 t)
{
    if (dina2 ? t >= 0x180 && t < 0x1B0 : t >= 0x100 && t - 0x100 < dina_n)
    {
        u16 r; u8 y; const u8 *p = dina2 ? acha(dina2 + 32 * (t - 0x180), &r) : acha(0x5E00 + 32 * (t - 0x100), &r);
        if (p) { if (tem1 != t) { tem1 = t; for (y = 0; y < 8; y++, p -= 2) tmp1[y] = plano2(p) | plano2(p - 16) << 2; } return tmp1; }
        return ma_tiles + 8 * 0xFF;         // depois do fim do texto nao ha nada
    }
    if ((u16)(t - 0x300) < 0xA0) return crua(ma_estilo + 32 * (t - 0x300));
    return t < 0x100 || t >= 0x188 || !usa_b ? ma_tiles + 8 * t : ma_b + 8 * (t - 0x100);
}
static u32 faixa(s16 a, s16 b)              // os pontos a a b (0 a 7) cheios
{
    u32 m;
    if (b < 0 || a > 7) return 0;
    if (a < 0) a = 0;
    if (b > 7) b = 7;
    m = 0xFFFFFFFFUL >> (4 * a); if (b < 7) m &= ~(0xFFFFFFFFUL >> (4 * (b + 1)));
    return m;
}
#define MISTURA(h, v) ((h) << 5 | (h) >> 11) ^ (v)
// n linhas de 8 pontos: cada par de pontos passa pela tabela de cores. 'sobre' poe por cima do que ja esta la (cor 0 = deixa ver).
static inline void letra_poe(const u8 *q, u8 *s, const u8 *tr, u16 n)
{
    u16 v = 0;
    asm volatile("moveq #0,%3\n subq.w #1,%4\n1:\n .rept 4\n move.b (%0)+,%3\n move.b (%2,%3.w),(%1)+\n .endr\n dbra %4,1b" : "+a"(q), "+a"(s), "+a"(tr), "+d"(v), "+d"(n) : : "cc", "memory");
}
static inline void letra_sobre(const u8 *q, u8 *s, const u8 *tr, const u8 *tampa, u16 n)
{
    u16 v = 0;
    asm volatile("moveq #0,%4\n subq.w #1,%5\n1:\n tst.l (%0)\n jeq 3f\n .rept 4\n move.b (%0)+,%4\n jeq 2f\n move.b (%1),%%d1\n and.b (%3,%4.w),%%d1\n or.b (%2,%4.w),%%d1\n move.b %%d1,(%1)\n2:\n addq.l #1,%1\n .endr\n dbra %5,1b\n jra 4f\n3:\n addq.l #4,%0\n addq.l #4,%1\n dbra %5,1b\n4:" : "+a"(q), "+a"(s), "+a"(tr), "+a"(tampa), "+d"(v), "+d"(n) : : "cc", "memory", "d1");
}
// Com a imagem na tela o video so aceita 8 palavras por linha: um desenho custava 2 linhas. Os prontos ficam aqui e sobem no intervalo da TV.
static u8 fila_pronta;
static u32 *vaga_de(u8 k) { return Q->tiles[k]; }
static u8 direto_;                          // com a pagina antiga na tela, ou tudo preto, os desenhos vao direto para o lugar deles: nao gastam a fila de 50 por quadro nem esperam o intervalo da TV
static inline void tile_ja(const u32 *d, u32 ordem) { vu32 *const v = (vu32 *)0xC00000; v[1] = ordem; *v = *d++; *v = *d++; *v = *d++; *v = *d++; *v = *d++; *v = *d++; *v = *d++; *v = *d; }
static void poe_fila(u16 tile) { const u16 a = tile * 32; if (direto_) { tile_ja(Q->tiles[fila_n], VDP_WRITE_VRAM_ADDR((u32)a)); return; } Q->ordem[fila_n++][1] = VDP_DMA_VRAM_ADDR((u32)a); }        // a vaga fila_n ja tem o desenho: vai para 'tile'
static void fila_ja(void) { u16 i; for (i = 0; i < fila_n; i++) tile_ja(Q->tiles[i], Q->ordem[i][1] & ~0x80UL); fila_n = 0; }      // o que ja estava na fila sai antes
void menu_manda(void)                       // tela.c chama no intervalo da TV, antes das outras copias (os mapas so mudam depois de o desenho estar la)
{
    u16 n = fila_n; const u32 *p = Q->ordem[0]; vu32 *const c = (vu32 *)0xC00004;
    if (!n || !fila_pronta) return;
    fila_pronta = FALSE; fila_n = 0; SYS_disableInts();
    *c = 0x8F029310; *c = 0x94009700 | ((u32)Q->tiles >> 17 & 0x7F);
    n--; asm volatile("1:\n move.w #0x9310,(%1)\n move.l (%0)+,(%1)\n move.w (%0)+,(%1)\n move.w (%0)+,(%1)\n dbra %2,1b" : "+a"(p) : "a"(c), "d"(n) : "cc", "memory");
    SYS_enableInts();
}
static u8 soltos, linha_2;
static void solta_soltos(void) { u32 *q = (u32 *)G->usos; u16 n; u8 i; soltos = FALSE; for (n = N_LETRA / 4; n--; q++) if (*q) { u8 *u = (u8 *)q; for (i = 4; i--; u++) if (*u == 254) *u = 0; } }
_Static_assert(!(N_LETRA & 3) && !(__builtin_offsetof(__typeof__(*G), usos) & 1), "menu: usos");
static u32 ve_b;                            // linhas de janelas por refazer
static u32 refaz_b;                         // telas com janelas na sombra: linhas em que apareceu ou sumiu letra
static NI void fecha_grupo(void)               // as linhas dos mapas que mudaram
{
    u8 b, l, n; const u32 espera = segura || (!com_meia && divisao() > 1 && (na_passada || refaz_b | ve_b)) ? 0xFFFFFFFFUL : 0;      // a letra e a janela atras dela trocam juntas (senao pisca claro), e o texto novo entra de uma vez
    if (!com_meia && divisao() > 1) for (l = 0; l < 28; l++) if (linhas_a >> l & 1) { u16 *q = nome_a + 32 * l; for (n = 32; n--; q++) if (*q) *q |= 0x8000; }      // letras e retratos tiram a celula da sombra; quem tapa quem ja foi resolvido em 'celula'
    if (com_meia) for (b = 0; b < 2; b++) { const u32 m = b ? linhas_b : linhas_a; for (l = 0; l < 28; l++) if (m >> l & 1)      // meia luz = a sombra do Mega: so escurece onde nenhum plano tem prioridade (quem tapa quem ja foi resolvido em 'celula')
    {
        u16 *q = (b ? nome_b : nome_a) + 32 * l; const u8 escura = meia_l >> l & 1;
        if (escura)
        {
            const u8 c0 = M8(0x9683) >> 3, c1 = M8(0x9684) >> 3, sem = sem_l >> l & 1;       // a conta de cor so vale dentro da janela 1, e fora da pergunta
            for (n = 0; n < 32; n++, q++) if (!b && (n < c0 || n > c1 || (sem && n >= sem_c0 && n <= sem_c1))) *q |= 0x8000; else *q &= 0x7FFF;
        }
        else if (!b) for (n = 32; n--; q++) *q |= 0x8000;
    } }
    if (no_escuro && breu) { for (b = 0; b < 2; b++) for (l = 0; l < 28; l++) if ((b ? linhas_b : linhas_a) >> l & 1) { const u32 *q = (const u32 *)((b ? nome_b : nome_a) + 32 * l); const u16 a = (b ? VDP_getBGBAddress() : VDP_getBGAAddress()) + 64 * l; *(vu32 *)0xC00004 = VDP_WRITE_VRAM_ADDR((u32)a); for (n = 16; n--; ) *(vu32 *)0xC00000 = *q++; } if (soltos) solta_soltos(); linhas_a = linhas_b = 0; return; }
    for (b = 0; b < 2; b++) { u32 m = (b ? linhas_b : linhas_a) & ~espera; for (l = 0; m; ) { while (!(m & 1)) { m >>= 1; l++; } for (n = 0; m & 1; n++) m >>= 1;
        DMA_queueDmaFast(DMA_VRAM, (b ? nome_b : nome_a) + 32 * l, (b ? VDP_getBGBAddress() : VDP_getBGAAddress()) + 64 * l, 32 * n, 2); l += n; } }
    if (soltos && !(linhas_a & espera)) solta_soltos();
    linhas_a &= espera; linhas_b &= espera; fila_pronta = TRUE;
}
static u8 cheia_fila(void) { return fila_n >= FILA; }
static NI void poe_nome(u16 pos, u16 v)
{
    const u16 a = nome_a[pos]; u8 *u;
    if (a == v) return;
    if (a & 0x7FF) { u = &G->usos[(a & 0x7FF) - T_LETRA]; if (*u < 254 && !--*u && (linha_2 || segura)) { *u = 254; soltos = TRUE; } }     // 254 = sem dono, mas o mapa que esta na tela ainda o usa
    if (v & 0x7FF) { u = &G->usos[(v & 0x7FF) - T_LETRA]; if (*u == 254) *u = 1; else if (*u == 253) *u = 255; else if (*u != 255) ++*u; }
    if (!a != !v) refaz_b |= 1UL << (pos >> 5);
    nome_a[pos] = v; linhas_a |= 1UL << (pos >> 5);
}
static u8 sem_tempo(void); static u8 falta_tempo(u8 n); static u8 folga, folga_som;
static inline u16 casa_(u32 k) { u16 z = (u16)(k >> 16), y = z >> 4; z += (u16)k + y; z ^= z >> 7; return (z & 511) + (z >> 9); }      // a mesma conta esta em letras_acha
VOLTA u8 vaga_nova; VOLTA __attribute__((noinline)) u16 acha_vaga(u32 k)     // o lugar do desenho k; vaga_nova = ainda nao esta la
{
    u16 z = (u16)(k >> 16), i, n, livre; const u32 *p; const u8 *u; static u16 busca;
    (void)z; i = casa_(k); p = G->chave + i;
    vaga_nova = FALSE;
    for (n = 6; n--; ) if (*p++ == k) return p - G->chave - 1;
    u = G->usos + i; for (livre = i, n = 6; n && *u++; n--) livre++;
    if (!n) { if (soltos) { for (n = 0, u = G->usos; n < N_LETRA && *u; n++) u++; if (n == N_LETRA) solta_soltos(); }
        for (livre = busca, n = N_LETRA; n && G->usos[livre]; n--) if (++livre == N_LETRA) livre = 0; busca = livre; if (!n) menu_erro(0xE60000UL); }
    G->chave[livre] = k; vaga_nova = TRUE; return livre;
}
static const u8 tampa[0x34] = {0xFF,0xF0,0xF0,0xF0,0,0,0,0,0,0,0,0,0,0,0,0,0x0F,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0x0F,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0x0F,0,0,0};
static const u32 *virada(const u32 *r, u16 m) { static u32 v[8]; u8 i; for (i = 0; i < 8; i++) { const u32 x = r[m & 0x8000 ? 7 - i : i]; v[i] = m & 0x4000 ? espelha(x) : x; } return v; }
static void marca_retrato(u16 pos) { const u8 l = nome_a[pos] >> 13 & 3; if (l > 1) viu_l[lin] |= l == 2 ? 0x40 : 8; }
static NI void celula(u16 c)
{
    const u16 w2 = linha2(jan_de[lin])[-(s16)c], tapa = (w2 & 0x3FF) != 0; u16 h = MISTURA(D.assina, w2 & 0x2000 && tapa ? 1 : tapa ? 2 : 3), m1[12], m1b[12], m3[8], pos = 32 * lin + c, ja; u32 ch; u8 i, k, cheia = 0, pal = 0, alta = 0; u32 *o;
    for (i = 0; i < D.n1; i++)
    {
        const Trecho *t = &D.t1[i]; const u16 x = 8 * c + t->desl; u16 m = t->mapa[-(s16)(x >> 3 & 31)];
        if (c < t->c0 || c > t->c1 || (c >= t->f0 && c <= t->f1)) { m1[i] = m1b[i] = 0; continue; }
        if ((m & 0x3FF) == 0xFF || (tapa && w2 & 0x2000 && !(m & 0x2000))) m = 0;      // FF = o desenho vazio
        if (t->a <= t->b && 8 * c >= t->a && 8 * c + 7 <= t->b) m = 0;
        m1[i] = m; h = MISTURA(h, m); if ((m & 0x3FF) >= 0x100 && (m & 0x3FF) < 0x200) h = MISTURA(h, versao);
        if (x & 7) { m = t->mapa[-(s16)((x >> 3) + 1 & 31)]; if ((m & 0x3FF) == 0xFF || (tapa && w2 & 0x2000 && !(m & 0x2000))) m = 0; m1b[i] = m; h = MISTURA(h, m1b[i]); } else m1b[i] = 0;
        if ((m1[i] & 0x3FF) || (m1b[i] & 0x3FF)) cheia = 1;
    }
    for (i = 0; i < D.n3; i++)
    {
        const Trecho *t = &D.t3[i]; u16 m = t->mapa[-(s16)c];
        if ((c >= t->f0 && c <= t->f1) || (m & 0x3FF) == 0xFF || (com_meia && (m & 0x3FF) == 0x100) || (tapa && !(t->vira && m & 0x2000))) m = 0;
        if (t->a <= t->b && 8 * c >= t->a && 8 * c + 7 <= t->b) m = 0;
        m3[i] = m; h = MISTURA(h, m); if ((m & 0x3FF) >= 0x100) h = MISTURA(h, versao);
        if (m & 0x3FF) cheia = 1;
    }
    if (!cheia) { poe_nome(pos, 0); return; }
    ch = ((u32)h << 10 | pos) ^ 0xA5000000UL; T->pals[lin] = 255; ja = nome_a[pos] & 0x7FF; if (ja && G->chave[ja - T_LETRA] == ch) { marca_retrato(pos); return; }
    menu_feitas++;
    {
        cheia = 0; o = vaga_de(fila_n); for (i = 0; i < 8; i++) o[i] = 0;
        for (i = 0; i < D.n1; i++) { const u8 p = m1[i] >> 10 & 7; if ((m1[i] & 0x3FF) && linha_bg[p]) { viu_l[lin] |= linha_bg[p] == 2 ? 0x40 : 8; pal = p; } }
        for (i = 0; i < D.n1; i++) for (k = 0; k < 2; k++)
        {
            const Trecho *t = &D.t1[i]; const u16 m = k ? m1b[i] : m1[i], n = m & 0x3FF; const u8 p = m >> 10 & 7, d = 4 * (8 * c + t->desl & 7); const u32 *r; u8 j, y = t->y; const u8 *tr = troca1[p]; u32 fica = 0xFFFFFFFFUL;
            if (!n || (pal && p != pal)) continue;
            if (t->a <= t->b) { fica = ~faixa((s16)t->a - 8 * (s16)c, (s16)t->b - 8 * (s16)c); if (!fica) continue; }
            if (m & 0x2000) alta = 1;
            r = fonte1(n);
            if (!d && fica == 0xFFFFFFFFUL && !(m & 0xC000))      // o caso comum: a celula inteira, sem virar
            {
                cheia = 1; letra_poe((u8 *)(r + y), (u8 *)(o + t->de), tr, t->n);
                continue;
            }
            for (j = t->de; j < t->de + t->n; j++, y++)
            {
                u32 v = r[m & 0x8000 ? 7 - y : y];
                if (!v) continue;
                if (m & 0x4000) v = espelha(v);
                if (d) v = k ? v >> (32 - d) : v << d;
                v &= fica; if (v) { o[j] |= troca_(v, tr); cheia = 1; }
            }
        }
        if (!pal) { u8 so3 = 0; for (i = 0; i < D.n3; i++)
        {
            const Trecho *t = &D.t3[i]; const u16 m = m3[i], n = m & 0x3FF; u8 j, y = t->y; const u8 *tr = troca3[m >> 11 & 3]; u32 fica = 0xFFFFFFFFUL; const u32 *r;
            if (!n) continue;
            if (t->a <= t->b) { fica = ~faixa((s16)t->a - 8 * (s16)c, (s16)t->b - 8 * (s16)c); if (!fica) continue; }
            alta = 1; r = fonte3(n);
            if (fica == 0xFFFFFFFFUL && !(m & 0xC000))
            {
                if (!cheia) letra_poe((u8 *)(r + y), (u8 *)(o + t->de), tr, t->n); else letra_sobre((u8 *)(r + y), (u8 *)(o + t->de), tr, tampa, t->n);
                so3 = 1;
                continue;
            }
            for (j = t->de; j < t->de + t->n; j++, y++)
            {
                u32 v = r[m & 0x8000 ? 7 - y : y], q;
                if (!v) continue;
                if (m & 0x4000) v = espelha(v);
                v &= fica; if (!v) continue;
                so3 = 1; q = (v | v >> 1) & 0x11111111UL; q |= q << 1; q |= q << 2; o[j] = (o[j] & ~q) | troca_(v, tr);
            }
        } cheia |= so3; }
    }
    if (!cheia) { poe_nome(pos, 0); return; }
    { const u16 v = acha_vaga(ch), n = T_LETRA + v; G->pals[v] = 255; if (vaga_nova) poe_fila(n); poe_nome(pos, TILE_ATTR_FULL(linha_bg[pal], alta, 0, 0, n)); }
}

// A linha comum (sem rolagem de lado e sem corte): primeiro o resumo das 32 celulas, depois se desenha so as que mudaram.
// Chave de uma celula com um desenho so: camada, de, n, y e versao em cima; o nome do SNES embaixo (exata). Com mais de um, misturadas.
static u8 n_ponta; static const Trecho *ponta_de[8]; static s8 ponta_anda[8];      // ponta_anda: quanto o desenho anda de lado, em bits (> 0 = para a esquerda; < 0 = a metade que vem da celula seguinte)
// n celulas seguidas; m anda para tras. volta: bit 0 = tem alguma coisa, bit 1 = tem desenho que muda. (C equivalente: v = *--m; t = v & 3FF; vazio se t = 0 ou FF ou se
// a janela tapa (w & tapa) e v nao passa na frente (v & salva); x = (t < 100h ? sal : dina) : v; chave = chave * 33 + (chave >> 16) + x se ja ha outra camada, senao x)
typedef struct { u16 tapa, salva, sal, dina, nada, n1; u8 bit, folga; } Resume;      // nada: outro desenho vazio (100 da camada 3, nas telas dos arquivos)
u8 resume_trecho(const u16 *m, const u16 *w, u32 *h, u8 *tem, u16 *para, u16 n, Resume *r);
// a maioria das celulas e vazia e repete a anterior (d3): estas saem em 34 ciclos
asm(".globl resume_trecho\nresume_trecho:\n movem.l %d2-%d7/%a2-%a6,-(%sp)\n movem.l 48(%sp),%a0-%a4\n move.w 70(%sp),%d6\n subq.w #1,%d6\n move.l 72(%sp),%a5\n move.w %d6,10(%a5)\n moveq #0,%d5\n moveq #0,%d7\n move.w 4(%a5),%d7\n swap %d7\n moveq #0,%d3\n"
    "1: move.w -(%a0),%d0\n cmp.w %d3,%d0\n jeq 9f\n move.w %d0,%d1\n and.w #0x3FF,%d1\n jeq 8f\n cmp.w #0xFF,%d1\n jeq 8f\n cmp.w 8(%a5),%d1\n jeq 8f\n"
    " move.w 10(%a5),%d2\n sub.w %d6,%d2\n add.w %d2,%d2\n move.w (%a1,%d2.w),%d4\n and.w (%a5),%d4\n jeq 2f\n move.w %d0,%d4\n and.w 2(%a5),%d4\n jeq 9f\n"
    "2: move.w %d0,(%a4,%d2.w)\n moveq #1,%d4\n cmp.w #0x100,%d1\n jcs 3f\n moveq #3,%d4\n move.w 6(%a5),%d1\n swap %d1\n jra 4f\n3: move.l %d7,%d1\n4: or.w %d4,%d5\n move.w %d0,%d1\n move.w %d2,%d4\n lsr.w #1,%d4\n add.w %d2,%d2\n"
    " tst.b (%a3,%d4.w)\n jeq 5f\n move.l (%a2,%d2.w),%d0\n add.l %d0,%d1\n move.l %d0,%a6\n lsl.l #5,%d0\n add.l %d0,%d1\n move.l %a6,%d0\n clr.w %d0\n swap %d0\n add.l %d0,%d1\n5: move.l %d1,(%a2,%d2.w)\n move.b 12(%a5),%d0\n or.b %d0,(%a3,%d4.w)\n dbra %d6,1b\n jra 10f\n"
    "8: move.w %d0,%d3\n9: dbra %d6,1b\n10: moveq #0,%d0\n move.b %d5,%d0\n movem.l (%sp)+,%d2-%d7/%a2-%a6\n rts\n");
// zera chave (32 longas) e tem (32 bytes) e poe em w as 32 celulas da camada das janelas (m anda para tras): 0 = vazia, senao a palavra com o bit 15
void abre_resumo(const u16 *m, u16 *w, u32 *chave, u8 *tem);
asm(".globl abre_resumo\nabre_resumo:\n movem.l 4(%sp),%a0-%a1\n movem.l %d2-%d7/%a2,-(%sp)\n moveq #0,%d0\n moveq #0,%d1\n moveq #0,%d2\n moveq #0,%d3\n moveq #0,%d4\n moveq #0,%d5\n moveq #0,%d6\n moveq #0,%d7\n move.l 40(%sp),%a2\n movem.l %d0-%d7,(%a2)\n movem.l %d0-%d7,32(%a2)\n movem.l %d0-%d7,64(%a2)\n movem.l %d0-%d7,96(%a2)\n move.l 44(%sp),%a2\n movem.l %d0-%d7,(%a2)\n"
    " move.w #0x3FF,%d3\n move.w #0x8000,%d4\n moveq #15,%d2\n1:\n .rept 2\n move.w -(%a0),%d0\n move.w %d0,%d1\n and.w %d3,%d1\n jeq 2f\n or.w %d4,%d0\n move.w %d0,%d1\n2: move.w %d1,(%a1)+\n .endr\n dbra %d2,1b\n movem.l (%sp)+,%d2-%d7/%a2\n rts\n");
// Desenhos escritos na hora (a descricao, que o original escreve letra a letra): a chave leva o proprio desenho. Assim so a letra nova e refeita, e nao a folha inteira.
static NI void mistura_dina(u32 *h, const u8 *tem, const u16 *m, u8 bit, u8 tres)
{
    u8 i, usa = 0; const u8 *folha[4];
    if (tres) for (i = 0; i < 4; i++) { u16 r; const u8 *p = acha(base3[i] + 512 * i, &r); folha[i] = p && r >= 512 ? p : NULL; }
    for (i = 32; i--; h++, m++) if (*tem++ & bit)
    {
        const u16 t = *m & 0x3FF; const u8 *p = NULL; u32 k = 0; u8 n = 1; u16 r;
        if (t < 0x100) continue;
        usa |= tres ? t < 0x180 ? 1 << (t >> 5 & 3) : 0 : 16;
        if (tres) { if (t < 0x180) { p = folha[t >> 5 & 3]; if (p) p -= 16 * (t & 31); else p = acha(base3[t >> 5 & 3] + 16 * (t & 0x7F), &r); } }
        else if (dina2 ? t >= 0x180 && t < 0x1B0 : t - 0x100 < dina_n) { p = dina2 ? acha(dina2 + 32 * (t - 0x180), &r) : acha(0x5E00 + 32 * (t - 0x100), &r); n = 2; }
        else k = usa_b ? 0x5A5A : 0;
        if (p) for (; n--; p -= 16) { const u32 *q = (const u32 *)(p - 15); u32 a = *q++; k += a; k = k << 3 | k >> 29; a = *q++; k += a; k = k << 3 | k >> 29; a = *q++; k += a; k = k << 3 | k >> 29; k += *q; k = k << 3 | k >> 29; }
        k = (k << 16 | k >> 16) + k; *h += k;
    }
    L->usa_d[lin] |= usa;
}
static NI u8 resume_camada(const Trecho *e, u8 tres, u8 metade)       // TRUE = tem alguma coisa
{
    const u16 sal = (tres ? 0x8000 : 0) | e->de << 11 | (e->n - 1) << 8 | e->y << 5; u8 ver = com_meia ? versao : 0; if (tres && com_meia) { const u16 *q = e->mapa; u8 i; for (i = 32; i--; q--) if (*q & 0xFF && *q & 0x100) { ver = versoes[*q >> 5 & 3]; break; } }      // nos arquivos cada nome tem a sua versao: trocar a era nao refaz os outros
    const u16 lado = e->desl & 7 ? 0x4000 | (e->desl & 7) | metade << 3 : 0;
    Resume r = {tres ? 0x8000 : 0x2000, !tres || e->vira ? 0x2000 : 0, sal | lado, (sal | (ver & 31)) ^ lado, tres && com_meia ? 0x100 : 0, 0, 1 << n_ponta, 0};
    const u8 bit = 1 << n_ponta; u8 p, z = 0, de = e->c0, ate; const u8 k0 = (e->desl >> 3) + metade & 31;
    if (e->f0 > e->f1 && (u8)((de + k0 & 31) + e->c1 - de) < 32) z = resume_trecho(e->mapa - (de + k0 & 31) + 1, T->w + de, Q->chave + de, Q->tem + de, Q->pontas[n_ponta] + de, e->c1 - de + 1, &r);      // um pedaco so
    else for (p = 0; p < 2; p++)                 // antes e depois do buraco da janela
    {
        if (p) { if (e->f0 > e->f1) break; de = e->f1 + 1 > e->c0 ? e->f1 + 1 : e->c0; ate = e->c1; } else ate = e->f0 <= e->c1 ? e->f0 - 1 : e->c1;
        if ((s8)ate < (s8)de) continue;
        while (de <= ate)                   // o mapa da a volta na coluna 32
        {
            const u8 x = de + k0 & 31; u8 n = ate - de + 1; if (n > 32 - x) n = 32 - x;
            z |= resume_trecho(e->mapa - x + 1, T->w + de, Q->chave + de, Q->tem + de, Q->pontas[n_ponta] + de, n, &r); de += n;
        }
    }
    if (z & 2) { tem_dina |= 1UL << lin; if (!com_meia) mistura_dina(Q->chave, Q->tem, Q->pontas[n_ponta], bit, tres); }
    return z & 1;
}
static u8 jan_x;                            // a celula em que a linha de janelas parou (mais abaixo)
static NI u8 resume_linha(void)                // FALSE = tem rolagem de lado ou corte: celula por celula
{
    u8 i, n; Trecho *e;
    jan_x = 0xFF;                           // o rascunho T->w e o mesmo das janelas: a linha delas que parou no meio recomeca
    abre_resumo(linha2(jan_de[lin]) + 1, T->w, Q->chave, Q->tem); n_ponta = 0; tem_dina &= ~(1UL << lin); T->pals[lin] = 0; L->usa_d[lin] = 0;
    for (i = 0; i < D.n1 + D.n3; i++)
    {
        const u8 tres = i >= D.n1; e = tres ? &D.t3[i - D.n1] : &D.t1[i]; if (!(tres ? L->cor3 : L->cor1)[e->linha]) continue;      // linha vazia
        if (!(e->desl & 7) && e->a <= e->b)         // corte que nao cai na borda das celulas (as telas de Status e Equip cortam o ponto 0): se as celulas das pontas estao vazias, vale como celulas inteiras
        {
            const u8 a = e->a >> 3, b = e->b >> 3; const s8 k0 = e->desl >> 3; const u16 va = e->mapa[-(s16)(a + k0 & 31)] & 0x3FF, vb = e->mapa[-(s16)(b + k0 & 31)] & 0x3FF;
            if ((!(e->a & 7) || !va || va == 0xFF) && (!(~e->b & 7) || !vb || vb == 0xFF)) { e->f0 = a; e->f1 = b; e->a = 1; e->b = 0; }
        }
        if (e->a <= e->b) { if (vazio(e->mapa)) continue; tem_dina |= 1UL << lin; L->usa_d[lin] = 0xFF; return FALSE; }
        if (n_ponta == 8) { if (vazio(e->mapa)) continue; tem_dina |= 1UL << lin; L->usa_d[lin] = 0xFF; return FALSE; }
        n = resume_camada(e, tres, 0); if (n) { ponta_anda[n_ponta] = 4 * (e->desl & 7); ponta_de[n_ponta++] = e; }
        if (!(e->desl & 7)) continue;
        if (n_ponta == 8) { tem_dina |= 1UL << lin; L->usa_d[lin] = 0xFF; return FALSE; }
        n = resume_camada(e, tres, 1); if (n) { ponta_anda[n_ponta] = 4 * (e->desl & 7) - 32; ponta_de[n_ponta++] = e; }
    }
    return TRUE;
}
// o mesmo que letra_poe para um desenho em cima de nada: linha vazia (0) fica como esta
static inline void letra_nova(const u8 *q, u8 *s, const u8 *tr, u16 n)
{
    u16 v = 0;
    asm volatile("moveq #0,%3\n subq.w #1,%4\n1:\n tst.l (%0)\n jeq 2f\n .rept 4\n move.b (%0)+,%3\n move.b (%2,%3.w),(%1)+\n .endr\n dbra %4,1b\n jra 3f\n2: addq.l #4,%0\n addq.l #4,%1\n dbra %4,1b\n3:" : "+a"(q), "+a"(s), "+a"(tr), "+d"(v), "+d"(n) : : "cc", "memory");
}
// o mesmo, direto no video: 8 linhas; as duas palavras de cada uma saem com a conta entre elas
static inline void letra_video(const u8 *q, const u8 *tr, u32 ordem)
{
    u16 v, n, w; u32 z;
    asm volatile("move.l %6,4(%7)\n moveq #0,%2\n moveq #0,%5\n moveq #7,%3\n1:\n tst.l (%0)\n jeq 2f\n .rept 2\n move.b (%0)+,%2\n move.b (%1,%2.w),-(%%sp)\n move.b (%0)+,%2\n move.w (%%sp)+,%4\n move.b (%1,%2.w),%4\n move.w %4,(%7)\n .endr\n dbra %3,1b\n jra 3f\n2: addq.l #4,%0\n move.l %5,(%7)\n dbra %3,1b\n3:"
        : "+a"(q), "+a"(tr), "=&d"(v), "=&d"(n), "=&d"(w), "=&d"(z) : "d"(ordem), "a"(0xC00000) : "cc", "memory");
}
extern u32 t_quadro;
void letras_acha(Lote *l);
_Static_assert(sizeof(Guardados) - 6112 == 0 && __builtin_offsetof(Lote, paleta) == 168 && __builtin_offsetof(Guardados, usos) == 2816 && __builtin_offsetof(Guardados, pals) == 3520, "menu: letras_acha conta com estes lugares");
asm(".globl letras_acha\nletras_acha:\n movem.l %d2-%d7/%a2-%a6,-(%sp)\n move.l 48(%sp),%a6\n move.l (%a6),%a2\n move.l 4(%a6),%a0\n move.l 8(%a6),%a1\n move.l 12(%a6),%a3\n move.b 28(%a6),%d6\n move.w 20(%a6),%d7\n jra 6f\n"
    "1: move.l (%a0)+,%d4\n move.w (%a2)+,%d0\n move.b (%a1)+,%d5\n jeq 50f\n move.w %d0,%d1\n and.w #0x7FF,%d1\n jeq 20f\n subq.w #1,%d1\n move.w %d1,%d2\n add.w %d2,%d2\n add.w %d2,%d2\n cmp.l (%a3,%d2.w),%d4\n jne 20f\n"
    " add.w #3520,%d1\n or.b (%a3,%d1.w),%d6\n btst #14,%d0\n jne 3f\n2: dbra %d7,1b\n jra 99f\n3: btst #13,%d0\n jeq 4f\n or.b #8,29(%a6)\n dbra %d7,1b\n jra 99f\n4: or.b #0x40,29(%a6)\n dbra %d7,1b\n jra 99f\n"
    "50: tst.w %d0\n jne 51f\n dbra %d7,6f\n jra 99f\n51: moveq #0,%d2\n jra 70f\n"
    "6: moveq #3,%d0\n and.w %d7,%d0\n subq.w #3,%d0\n jne 1b\n7: tst.l (%a1)\n jne 1b\n tst.l (%a2)\n jne 1b\n tst.l 4(%a2)\n jne 1b\n addq.l #4,%a1\n addq.l #8,%a2\n lea 16(%a0),%a0\n subq.w #4,%d7\n jcc 7b\n jra 99f\n"
    // a celula mudou: d3 = paletas usadas, d2 = a palavra do mapa
    "20: move.w 24(%a6),%d1\n cmp.w 22(%a6),%d1\n jcc 99f\n addq.w #1,26(%a6)\n moveq #0,%d2\n moveq #0,%d3\n clr.w 36(%a6)\n clr.b 35(%a6)\n move.b 30(%a6),%d1\n move.b %d1,%d0\n not.b %d0\n and.b %d5,%d0\n jeq 21f\n move.w #0x8000,%d2\n moveq #64,%d3\n"
    "21: and.b %d1,%d5\n jeq 30f\n move.l 16(%a6),%a4\n suba.w %d7,%a4\n suba.w %d7,%a4\n lea 168(%a6),%a5\n"
    "22: lsr.b #1,%d5\n jcc 24f\n move.w (%a4),%d0\n btst #13,%d0\n jeq 23f\n move.w #0x8000,%d2\n23: lsr.w #8,%d0\n and.w #0x1C,%d0\n move.l (%a5,%d0.w),%d1\n or.b %d1,%d3\n lsr.l #8,%d1\n tst.b %d1\n jeq 24f\n or.b %d1,29(%a6)\n lsr.w #8,%d1\n move.b %d1,35(%a6)\n swap %d1\n lsl.w #8,%d1\n move.w %d1,36(%a6)\n"
    "24: lea 64(%a4),%a4\n tst.b %d5\n jne 22b\n"
    // procura o desenho
    "30: move.l %d4,%d0\n swap %d0\n move.w %d0,%d1\n lsr.w #4,%d1\n add.w %d4,%d0\n add.w %d1,%d0\n move.w %d0,%d1\n lsr.w #7,%d1\n eor.w %d1,%d0\n move.w %d0,%d1\n and.w #0x1FF,%d0\n lsr.w #8,%d1\n lsr.w #1,%d1\n add.w %d1,%d0\n"
    " move.w %d0,%d1\n add.w %d1,%d1\n add.w %d1,%d1\n lea (%a3,%d1.w),%a4\n .rept 6\n cmp.l (%a4)+,%d4\n jeq 40f\n .endr\n"
    " lea 2816(%a3),%a4\n adda.w %d0,%a4\n .rept 6\n tst.b (%a4)+\n jeq 33f\n .endr\n"
    " movem.l %a0-%a1,-(%sp)\n move.l %d4,-(%sp)\n jsr acha_vaga\n addq.l #4,%sp\n movem.l (%sp)+,%a0-%a1\n and.l #0xFFFF,%d0\n tst.b vaga_nova\n jne 34f\n jra 41f\n"
    "33: move.l %a4,%d0\n sub.l %a3,%d0\n sub.w #2817,%d0\n34: move.w %d0,%d1\n add.w %d1,%d1\n add.w %d1,%d1\n move.l %d4,(%a3,%d1.w)\n"
    " move.w 24(%a6),%d1\n moveq #31,%d5\n sub.w %d7,%d5\n move.b %d5,40(%a6,%d1.w)\n move.b 35(%a6),72(%a6,%d1.w)\n add.w %d1,%d1\n move.w %d0,%d5\n addq.w #1,%d5\n move.w %d5,104(%a6,%d1.w)\n addq.w #1,24(%a6)\n jra 41f\n"
    "40: move.l %a4,%d0\n sub.l %a3,%d0\n lsr.w #2,%d0\n subq.w #1,%d0\n"
    "41: move.w %d0,%d1\n add.w #3520,%d1\n move.b %d3,(%a3,%d1.w)\n or.b %d3,%d6\n addq.w #1,%d0\n or.w %d0,%d2\n or.w 36(%a6),%d2\n"
    // poe_nome
    "70: move.w -2(%a2),%d0\n cmp.w %d0,%d2\n jeq 2b\n st 33(%a6)\n move.w %d0,%d1\n and.w #0x7FF,%d1\n jeq 72f\n add.w #2815,%d1\n lea (%a3,%d1.w),%a4\n cmp.b #254,(%a4)\n jcc 72f\n subq.b #1,(%a4)\n jne 72f\n tst.b 31(%a6)\n jeq 72f\n move.b #254,(%a4)\n st 32(%a6)\n"
    "72: move.w %d2,%d1\n and.w #0x7FF,%d1\n jeq 74f\n add.w #2815,%d1\n lea (%a3,%d1.w),%a4\n move.b (%a4),%d1\n cmp.b #253,%d1\n jcc 73f\n addq.b #1,(%a4)\n jra 74f\n73: jeq 75f\n cmp.b #254,%d1\n jne 74f\n move.b #1,(%a4)\n jra 74f\n75: st (%a4)\n"
    "74: tst.w %d0\n seq %d0\n tst.w %d2\n seq %d1\n cmp.b %d0,%d1\n jeq 76f\n st 34(%a6)\n76: move.w %d2,-2(%a2)\n jra 2b\n"
    "99: move.b %d6,28(%a6)\n move.w %d7,20(%a6)\n movem.l (%sp)+,%d2-%d7/%a2-%a6\n rts\n");
// O resto da linha, aos lotes: primeiro o que mudou (e o lugar de cada desenho novo), depois os desenhos, camada por camada. TRUE = linha pronta
static NI u8 linha_letras(u8 ja)            // ja = a conta da linha foi refeita agora: desenha sem olhar o tempo, senao a proxima volta faria a conta de novo, e assim para sempre
{
    Lote *const w_ = &L->lote; u8 *const lc = w_->lc, *const lp = w_->lp; u16 *const lt = w_->lt;     // no L: a memoria fixa esta no limite (a fila de copias do SGDK deixa de caber)
    const u32 *const tiles_ = Q->tiles[fila_n]; const u8 *const tem = Q->tem; u8 nn, lim = fila_n < FILA ? FILA - fila_n : 0, um = 0, i, j; u16 v0;
    v0 = GET_VCOUNTER; if (!no_escuro && !ja && (u8)(vtimer - t_quadro) >= folga) { if ((u8)(vtimer - t_quadro) != folga) return FALSE; if (v0 < 225) { u16 k; if (v0 > 191) return FALSE; k = ((u16)(200 - v0) << 4) / L->custo; if (!k) k = v0 < 174; if (k < lim) lim = k; } }
    for (i = 0; i < n_ponta; i++) if (ponta_de[i] < D.t3) um |= 1 << i;
    w_->nome = nome_a + 32 * lin + col; w_->chave = Q->chave + col; w_->tem = tem + col; w_->g = G; w_->pontas = Q->pontas[0] + 31; w_->resta = 31 - col; w_->lim = lim; w_->nn = w_->cel = 0;
    w_->pals = T->pals[lin]; w_->visto = viu_l[lin]; w_->um = um; w_->guarda = linha_2 || segura; w_->solto = w_->mudou = w_->refaz = 0;
    letras_acha(w_);
    nn = w_->nn; T->pals[lin] = w_->pals; viu_l[lin] = w_->visto; col = 31 - w_->resta; menu_celulas += w_->cel; if (w_->solto) soltos = TRUE; if (w_->mudou) linhas_a |= 1UL << lin, L->conferindo = 0; if (w_->refaz) refaz_b |= 1UL << lin;
    if (nn && direto_)                      // sem fila: as de uma camada so vao da letra do cartucho para o video; as outras seguem abaixo
    {
        u8 k = 0; menu_feitas += nn;
        for (j = 0; j < nn; j++)
        {
            const u8 x = lc[j], b = tem[x];
            if (b && !(b & (b - 1)))
            {
                for (i = 0; !(b >> i & 1); i++); { const Trecho *const w = ponta_de[i];
                if (w->n == 8 && !ponta_anda[i])
                {
                    const u16 m = Q->pontas[i][x], t = m & 0x3FF; const u32 *r; const u8 *tb; const u16 a = lt[j] * 32;
                    if (!(um & b)) { tb = troca3[m >> 11 & 3]; r = t < 0x100 && t >= 24 && !L->frase ? letra(t) : fonte3(t); }
                    else { tb = troca1[m >> 10 & 7]; r = t < 0x100 ? ma_tiles + 8 * t : fonte1(t); }
                    if (m & 0xC000) r = virada(r, m);
                    letra_video((const u8 *)r, tb, VDP_WRITE_VRAM_ADDR((u32)a)); continue;
                } }
            }
            lc[k] = x; lp[k] = lp[j]; lt[k++] = lt[j];
        }
        menu_feitas -= k; nn = k;
    }
    if (nn)
    {
        { u32 *z = (u32 *)tiles_; for (j = nn; j--; ) { *z++ = 0; *z++ = 0; *z++ = 0; *z++ = 0; *z++ = 0; *z++ = 0; *z++ = 0; *z++ = 0; } }
        menu_feitas += nn;
        for (i = 0; i < n_ponta; i++)
        {
            const Trecho *const w = ponta_de[i]; const u16 *const pp = Q->pontas[i]; const u8 bit = 1 << i, tres = !(um & bit), n = w->n; const u16 y = w->y; const s8 d = ponta_anda[i]; u8 *o = (u8 *)tiles_ + 4 * w->de;
            for (j = 0; j < nn; j++, o += 32)
            {
                const u8 x = lc[j]; u16 m, t; const u32 *r; const u8 *tb;
                if (!(tem[x] & bit)) continue;
                m = pp[x]; t = m & 0x3FF;
                if (tres) { if (lp[j]) continue; tb = troca3[m >> 11 & 3]; r = t < 0x100 && t >= 24 && !L->frase ? letra(t) : fonte3(t); }
                else { const u8 q = m >> 10 & 7; if (lp[j] && q != lp[j]) continue; tb = troca1[q]; r = t < 0x100 ? ma_tiles + 8 * t : fonte1(t); }
                if (m & 0xC000) r = virada(r, m);
                r += y;
                if (d) { u8 k; u32 *z = (u32 *)o; for (k = n; k--; z++) { u32 v = *r++; if (!v) continue; v = d > 0 ? v << d : v >> -d; if (v) *z |= troca_(v, tb); } continue; }
                if (tres && tem[x] & um) letra_sobre((u8 *)r, o, tb, tampa, n); else letra_nova((u8 *)r, o, tb, n);
            }
        }
        if (direto_) { const u32 *d = tiles_; for (j = 0; j < nn; j++, d += 8) { const u16 a = lt[j] * 32; tile_ja(d, VDP_WRITE_VRAM_ADDR((u32)a)); } } else for (j = 0; j < nn; j++) poe_fila(lt[j]);
        { const u16 v = GET_VCOUNTER; if (v > v0 && v < 225) { u16 k = (((v - v0) << 4) + nn - 1) / nn; if (k > 640) k = 640; if (k < 24) k = 24; L->custo = k > L->custo ? k : (L->custo * 7 + k + 7) >> 3; } }      // quanto custa um desenho, em 1/16 de linha de TV: medido aqui mesmo
    }
    return col >= 32;
}

// ------------------------------------------------------------------ o plano B: uma linha de celulas das janelas
static u8 dois_degrades(void) { return (M8(0xD13) & 2) && canal[1].bbad == 0x31; }
static u8 pergunta(void) { return (M8(0xD13) & 0x20) && canal[5].bbad == 0x29; }
static u32 acha_pergunta(void)
{
    u32 l = 0, m; u16 r, y = 0; u8 k; const u8 *p = pergunta() ? acha(canal[5].a, &r) : NULL; const u8 a = M8(0x9685);
    if (p) for (; *p && y < 224; p -= 2) { const u8 n = *p & 0x7F; if (p[-1] > a) { sem_c0 = a >> 3; sem_c1 = p[-1] >> 3; for (k = y >> 3; k < (y + n) >> 3 && k < 28; k++) l |= 1UL << k; } y += n; }
    m = l ^ sem_l; sem_l = l; return m;
}
static u8 escurece(void) { return (M8(0xD13) & 0x40) && canal[6].bbad == 0x31 && canal[6].dmap & 0x40; }
static u8 canal_das_janelas(void) { u8 k; for (k = 1; k < 8; k++) if ((M8(0xD13) >> k & 1) && canal[k].bbad == 0x10) return k; return 0; }
static u32 rola_janelas(void)               // a rolagem vertical da camada das janelas; volta com as linhas que mudaram
{
    const u8 c = canal_das_janelas(), *p = NULL; u16 v = M16(0xD0A), r; s16 falta = 0; u8 l; u32 muda = 0;
    if (c) p = acha(canal[c].a, &r);
    for (l = 0; l < 28; l++)
    {
        while (p && falta <= 0) { if (!*p) { p = NULL; break; } falta += *p & 0x7F; v = p[-1] | p[-2] << 8; p -= 3; }
        falta -= 8;
        { const u16 y = 8 * l + 1 + v; const u8 n = y >> 3 & 63; if (jan_de[l] != n) { jan_de[l] = n; muda |= 1UL << l; T->linha[l] = 0; } }
    }
    return muda;
}
static u32 resumo_luz(u8 l) { const u32 *p = (const u32 *)(F->luz + 8 * l); return p[0] << 4 | p[1]; }          // 0 a 15 em cada byte: 8 linhas em 32 bits, exato
static NI u32 le_degrade(void)                // {linhas, soma ou tira, quanto} -> 0 a 15 (8 = nada). Canal 0 (9E19 ou 9F19) e, em algumas telas, o 1: em cada linha vale quem escreveu por ultimo. Volta com as linhas de celulas que mudaram
{
    const u8 *p[3], *o = NULL; u8 falta[3] = {0, 0, 0}, k, y, n, conta = 0, q = 0, um = 0, v; u16 r; const u32 perg = acha_pergunta(); u32 muda = rola_janelas() | perg, meia = 0; linhas_a |= perg; static u8 estilo_ja; const u8 estilo = M8(0xD8C) & 7;
    p[0] = M8(0xD13) & 1 ? M8(0xA01E) ? FIM_(0x9F19) : FIM_(0x9E19) : NULL; p[1] = p[0] && dois_degrades() ? acha(canal[1].a, &r) : NULL; p[2] = p[0] && escurece() ? acha(canal[6].a, &r) : NULL;
    for (y = 0; y < 224; y += n)
    {
        for (k = 0; k < 3; k++) if (p[k])
        {
            if (falta[k]) { if (k == 2 && um) conta = *o--; continue; }
            if (!*p[k]) { p[k] = NULL; um &= k != 2; continue; }
            if (k == 2) um = *p[2] & 0x80;
            falta[k] = *p[k]-- & 0x7F;
            if (k < 2) { conta = *p[k]--; q = *p[k]-- & 31; }
            else { const u16 a = p[2][0] | p[2][-1] << 8; p[2] -= 2; o = acha(a, &r); if (!o) { p[2] = NULL; um = 0; } else conta = *o--; }         // canal 6: so a conta (2131), por endereco: 47 e C7 = pela metade
        }
        v = !(conta & 0x3F) ? 8 : conta & 0x80 ? (q > 7 ? 15 : 8 + q) : (q > 8 ? 0 : 8 - q);
        n = um ? 1 : 224 - y; for (k = 0; k < 3; k++) if (p[k] && falta[k] < n) n = falta[k];
        for (k = 0; k < 3; k++) if (p[k]) falta[k] -= n;
        memset(F->luz + y, v, n); if (conta & 0x40) meia |= 1UL << (y >> 3);
    }
    { const u8 liga = escurece(); if (liga != com_meia) { com_meia = liga; meia_l = meia; VDP_setHilightShadow(liga || divisao() > 1); linhas_a = linhas_b = 0x0FFFFFFF; sujo_cor = TRUE; } else if (liga && meia != meia_l) { const u32 d = meia ^ meia_l; meia_l = meia; linhas_a |= d; linhas_b |= d; } }
    if (estilo != estilo_ja) { estilo_ja = estilo; T->n_luzes = 0; memset(G->jan, 0, sizeof(G->jan)); return 0xFFFFFFFFUL; }
    for (y = 0; y < 28; y++) if (resumo_luz(y) != T->luz[y]) muda |= 1UL << y;
    return muda;
}
u32 t_quadro;                               // vtimer no comeco do quadro do menu (tela.c)
static u8 jan_x = 0xFF;                     // a celula em que a linha parou (FF = comeca outra)
static u8 luz_id; static const u8 *jan_tabs[3][8];
static NI void acha_luz(u32 h)                 // h: a claridade das 8 linhas (exata, 4 bits cada) -> luz_id
{
    u8 i; const u32 *p = T->luzes;
    for (i = 0; i < T->n_luzes; i++) if (*p++ == h) { luz_id = i + 1; return; }
    if (T->n_luzes == 64) { T->n_luzes = 0; memset(G->jan, 0, sizeof(G->jan)); }       // nunca visto; os guardados deixam de valer
    T->luzes[T->n_luzes++] = h; luz_id = T->n_luzes;
}
static u32 jan2_h; static u8 jan2_ok; static u16 linha_jan = 0x2000;              // a linha de cores desta linha de janelas
VOLTA __attribute__((noinline)) void jan_vira(const u8 *q, u8 cod)      // o desenho espelhado, em tmp1: nenhuma tela do menu usa (medido nos 41 caminhos), por isso nao ha copia pronta no cartucho
{
    u8 *s = (u8 *)tmp1, y, x; tem1 = 0xFFFF;
    for (y = 8; y--; q += 4) for (x = 4; x--; ) { const u8 v = q[x]; *s++ = cod ? v % 7 * 7 + v / 7 : v << 4 | v >> 4; }
}
static u8 vez;        // vez: os desenhos marcados com ela (T->usos) estao na tela ou entraram nesta volta; os outros podem dar lugar
// marca v em cada desenho de janela que esta na tela, menos nos que ja tem 255. Aos pares: o que repete o par de 4 celulas antes ja foi marcado
static void marca_janelas(u8 v)
{
    const u32 *q = (const u32 *)nome_b; u8 *u_ = T->usos - T_JAN; u16 n = 447; u32 ant = ~*q;
    asm volatile("1: move.l (%0)+,%%d0\n cmp.l %3,%%d0\n jeq 4f\n move.l %%d0,%3\n and.l #0x07FF07FF,%%d0\n cmp.w %5,%%d0\n jcs 2f\n cmp.b #255,(%1,%%d0.w)\n jeq 2f\n move.b %4,(%1,%%d0.w)\n2: swap %%d0\n cmp.w %5,%%d0\n jcs 4f\n cmp.b #255,(%1,%%d0.w)\n jeq 4f\n move.b %4,(%1,%%d0.w)\n4: dbra %2,1b" : "+a"(q), "+a"(u_), "+d"(n), "+d"(ant) : "d"(v), "i"(T_JAN) : "d0", "cc", "memory");
}
                                            // L->presas: 1 = tudo que esta na tela acabou de ser marcado com 255: a varredura seguinte nao acharia nada
static void prende_janelas(void) { marca_janelas(255); L->presas = 1; }      // 255 = estao na pagina antiga, que segue na tela
static void solta_janelas(void) { L->presas = 0; u8 *p = T->usos; u16 n = N_JAN; for (; n--; p++) if (*p == 255) *p = vez; }
static void varre_janelas(void)
{
    if (++vez == 255) { u8 *p = T->usos; { u16 k = N_JAN; for (; k--; p++) if (*p != 255) *p = 0; } vez = 1; }
    if (!L->presas) marca_janelas(vez);
    L->presas = 0;
}
static const u8 *jan2_luz;
static void __attribute__((noinline)) abre_tabelas(void)      // as tabelas da linha de janelas, na tela de nome: abertas aqui (5540 a 5D3F: 2 KB que esta tela nao usa, e as trocas livres), so quando ha desenho novo: prontas, tomariam 147 KB do cartucho
{
    u8 i, a, b; const u8 e = linha_jan == 0x6000, estilo = M8(0xD8C) & 7; jan2_ok = TRUE;
    for (i = 0; i < 12; i++)                // 0 a 7: na sombra, uma por linha; 8 a 11: normais (moldura e celulas com letra), duas linhas sim, duas nao
    {
        static const u8 livre[4] = {1, 2, 6, 7}; const u8 l_ = i < 8 ? jan2_luz[i] : jan2_luz[((i - 8) >> 1) * 4 + 2]; const u8 v = e ? (l_ < 7 ? 0 : l_ - 7) : l_ > 8 ? 8 : l_, *const q = ma_jan2[e][estilo][i > 7][v][i & 1]; u8 *t = i < 8 ? FIM_(0x5D3F) + 256 * i : troca1[livre[i - 8]];
        if (i < 8) jan_tabs[0][i] = t; else jan_tabs[1][2 * (i - 8) - (i & 1)] = jan_tabs[1][2 * (i - 8) - (i & 1) + 2] = t;
        u32 w[4], *d = (u32 *)t; memcpy(w, q, 8); for (b = 0; b < 2; b++) w[b + 2] = w[b] &= 0x0F0F0F0FUL;
        for (a = 0; a < 16; a++) { const u8 k = q[a & 7] & 0xF0; const u16 k2 = k << 8 | k; const u32 k4 = (u32)k2 << 16 | k2; *d++ = w[0] | k4; *d++ = w[1] | k4; *d++ = w[2] | k4; *d++ = w[3] | k4; }
    }
}
static u16 __attribute__((noinline)) janela(u16 m)      // a palavra do plano B para a do SNES; 0xFFFF = acabou o tempo ou a fila
{
    static u16 busca; const u16 mm = m & 0xDFFF, t = m & 0x3FF, frente = (m & 0x2000) << 2; const u8 p = m >> 10 & 7, id = linha_2 ? luz_id | (frente ? 0x80 : 0) : p == 7 ? 0 : luz_id; u16 i, n, livre; const u16 *g; const u8 *u;
    if (!t) return 0;
    i = (t ^ mm >> 7 ^ ((u16)id << 4)) + id & 511; g = G->jan + i; u = T->de_luz + i;       // o mesmo desenho com a mesma claridade serve em qualquer lugar da tela, e fica guardado enquanto o lugar nao faz falta
    for (n = 4; n--; u++) if (*g++ == mm && *u == id) { i = u - T->de_luz; if (T->usos[i] != 255) T->usos[i] = vez; return (T_JAN + i) | linha_jan | frente; }
    if (sem_tempo() || cheia_fila()) return 0xFFFF;
    u = T->usos + i; for (livre = i, n = 4; n && (*u == vez || *u == 255); n--, u++) livre++;
    if (!n)
    {
        for (livre = busca, n = N_JAN; n && (T->usos[livre] == vez || T->usos[livre] == 255); n--) if (++livre == N_JAN) livre = 0;
        if (!n) { solta_janelas(); varre_janelas(); for (n = N_JAN; n && T->usos[livre] == vez; n--) if (++livre == N_JAN) livre = 0; if (!n) menu_erro(0xE70000UL | lin); }
        busca = livre;
    }
    if (linha_2 && !jan2_ok) abre_tabelas();
    i = livre; G->jan[i] = mm; T->de_luz[i] = id; T->usos[i] = vez;
    {
        const u8 estilo = M8(0xD8C) & 7, dela = t >= 0x3DC && t < 0x3F0, jan_ = dela || (t >= 0x300 && t < 0x3A0), cod = !linha_2 && jan_; const u8 *q = jan_ ? ma_estilo + 32 * (dela ? 20 * estilo + t - 0x3DC : t - 0x300) : (const u8 *)(ma_tiles + 8 * t);        // 300 a 39F: as janelas dos 8 estilos
        s32 anda = 0; u8 *s = (u8 *)vaga_de(fila_n); u16 vv = 0, k = 7; const u8 *tt = NULL, *const *tb = jan_tabs[linha_2 ? frente != 0 : cod ? p == 4 : 2]; if (m & 0x4000) { jan_vira(q, jan_); q = (const u8 *)tmp1; } if (jan_ && !cod) q = (const u8 *)crua(q);
        if (m & 0x8000) { q += 28; anda = -8; }
        asm volatile("1:\n move.l (%2)+,%3\n .rept 4\n move.b (%0)+,%4\n move.b (%3,%4.w),(%1)+\n .endr\n adda.l %6,%0\n dbra %5,1b" : "+a"(q), "+a"(s), "+a"(tb), "+a"(tt), "+d"(vv), "+d"(k) : "d"(anda) : "cc", "memory");
    }
    poe_fila(T_JAN + i); return (T_JAN + i) | linha_jan | frente;
}
VOLTA __attribute__((noinline)) u16 jan_livre(void)      // nenhum dos 4 lugares da conta esta livre: o primeiro que nao esta na tela
{
    static u16 onde; u16 n;
    for (n = N_JAN; n && (T->usos[onde] == vez || T->usos[onde] == 255); n--) if (++onde == N_JAN) onde = 0;
    if (!n) { solta_janelas(); varre_janelas(); L->jan.vez = vez; for (n = N_JAN; n && T->usos[onde] == vez; n--) if (++onde == N_JAN) onde = 0; if (!n) menu_erro(0xE70000UL | lin); }
    return onde;
}
// O caso comum de 'janelas' em assembly: pares de celulas; as que repetem o par de 4 celulas antes saem de graca. Para quando acaba 'cabe' (desenhos que ainda cabem no quadro).
void jan_anda(Janelas *j);
_Static_assert(N_JAN == 536 && T_JAN == 705 && __builtin_offsetof(Tela, de_luz) - __builtin_offsetof(Tela, usos) == 536 && __builtin_offsetof(Janelas, estilo) == 40, "menu: jan_anda conta com estes lugares");
// A linha repete poucas celulas: as ja achadas nesta chamada ficam na pilha (96 pares celula do SNES, celula nossa; o lugar sao os bits 0 a 4 e 6)
asm(".globl jan_anda\njan_anda:\n movem.l %d2-%d7/%a2-%a6,-(%sp)\n moveq #0,%d0\n move.l %d0,%d1\n move.l %d0,%d2\n move.l %d0,%d3\n move.l %d0,%d4\n move.l %d0,%d5\n move.l %d0,%d6\n move.l %d0,%d7\n move.l %d0,%a0\n move.l %d0,%a1\n move.l %d0,%a2\n move.l %d0,%a3\n .rept 8\n movem.l %d0-%d7/%a0-%a3,-(%sp)\n .endr\n"
    " move.l 48+384(%sp),%a6\n movem.l (%a6),%a0-%a4\n move.w 32(%a6),%d7\n"
    "1: move.l (%a0)+,%d0\n cmp.l -12(%a0),%d0\n jne 2f\n cmp.w #13,%d7\n jhi 2f\n move.l -8(%a1),%d6\n jra 3f\n"
    "2: swap %d0\n bsr 10f\n move.w %d1,%d6\n swap %d6\n move.l %d0,%d1\n swap %d0\n cmp.w %d0,%d1\n jne 5f\n move.l %d6,%d1\n swap %d1\n move.w %d1,%d6\n jra 3f\n5: bsr 10f\n move.w %d1,%d6\n"
    "3: move.l %d6,(%a1)+\n cmp.l (%a2)+,%d6\n jeq 4f\n move.l %d6,-4(%a2)\n st 38(%a6)\n4: dbra %d7,1b\n"
    "9: move.w %d7,32(%a6)\n lea 384(%sp),%sp\n movem.l (%sp)+,%d2-%d7/%a2-%a6\n rts\n"
    // uma celula: d0 = a palavra do SNES -> d1 = a nossa
    "10: move.w %d0,%d1\n and.w #0x5F,%d1\n add.w %d1,%d1\n add.w %d1,%d1\n cmp.w 4(%sp,%d1.w),%d0\n jne 19f\n move.w 6(%sp,%d1.w),%d1\n rts\n19: move.w %d0,%d1\n and.w #0x3FF,%d1\n jne 11f\n rts\n11: move.w %d0,%d2\n and.w #0xDFFF,%d2\n moveq #0,%d3\n move.b 36(%a6),%d3\n move.w %d0,%d4\n and.w #0x1C00,%d4\n cmp.w #0x1C00,%d4\n jne 12f\n moveq #0,%d3\n"
    "12: move.w %d2,%d4\n lsr.w #8,%d4\n eor.w %d1,%d4\n move.w %d3,%d1\n lsl.w #4,%d1\n add.w %d3,%d1\n add.w %d1,%d4\n and.w #511,%d4\n lea (%a4,%d4.w),%a5\n add.w %d4,%d4\n"
    " .rept 4\n cmp.w (%a3,%d4.w),%d2\n jne 13f\n cmp.b 536(%a5),%d3\n jeq 20f\n13: addq.l #1,%a5\n addq.w #2,%d4\n .endr\n"
    " tst.w 34(%a6)\n jne 14f\n addq.l #4,%sp\n jra 9b\n14: subq.l #4,%a5\n subq.w #8,%d4\n"
    " .rept 4\n move.b (%a5),%d1\n cmp.b 37(%a6),%d1\n jeq 15f\n addq.b #1,%d1\n jne 17f\n15: addq.l #1,%a5\n addq.w #2,%d4\n .endr\n"
    " movem.l %d0/%a0-%a1,-(%sp)\n jsr jan_livre\n move.w %d0,%d4\n movem.l (%sp)+,%d0/%a0-%a1\n lea (%a4,%d4.w),%a5\n add.w %d4,%d4\n"
    "17: move.w %d2,(%a3,%d4.w)\n move.b %d3,536(%a5)\n move.b 37(%a6),(%a5)\n movem.l %d0/%a0-%a3,-(%sp)\n"
    " move.l 20(%a6),%a2\n moveq #0,%d1\n move.w %d0,%d1\n and.w #0x3FF,%d1\n move.l 40(%a6),%a0\n cmp.w #0x3DC,%d1\n jcs 30f\n sub.w #0x3DC,%d1\n cmp.w #20,%d1\n jcs 29f\n add.w #0x3DC,%d1\n jra 28f\n"
    "30: cmp.w #0x3A0,%d1\n jcc 28f\n cmp.w #0x300,%d1\n jcs 28f\n sub.w #0x300,%d1\n move.l 44(%a6),%a0\n29: moveq #1,%d3\n move.w %d0,%d2\n and.w #0x1C00,%d2\n cmp.w #0x1000,%d2\n jne 31f\n lea 32(%a2),%a2\n jra 31f\n"
    "28: moveq #0,%d3\n move.l 48(%a6),%a0\n lea 64(%a2),%a2\n31: lsl.l #5,%d1\n adda.l %d1,%a0\n btst #14,%d0\n jeq 27f\n move.l %d0,-(%sp)\n move.l %d3,-(%sp)\n move.l %a0,-(%sp)\n jsr jan_vira\n addq.l #8,%sp\n move.l (%sp)+,%d0\n lea tmp1,%a0\n27: suba.l %a5,%a5\n tst.w %d0\n jpl 32f\n lea 28(%a0),%a0\n subq.l #8,%a5\n32: tst.b 39(%a6)\n jne 60f\n move.l 24(%a6),%a1\n moveq #0,%d1\n moveq #7,%d2\n"
    "33: move.l (%a2)+,%a3\n .rept 4\n move.b (%a0)+,%d1\n move.b (%a3,%d1.w),(%a1)+\n .endr\n adda.l %a5,%a0\n dbra %d2,33b\n move.l %a1,24(%a6)\n"
    " moveq #0,%d1\n move.w %d4,%d1\n lsl.w #4,%d1\n add.w #22560,%d1\n move.w %d1,%d2\n and.w #0x3FFF,%d1\n or.w #0x4000,%d1\n swap %d1\n rol.w #2,%d2\n and.w #3,%d2\n or.w #0x80,%d2\n move.w %d2,%d1\n move.l 28(%a6),%a0\n move.l %d1,4(%a0)\n addq.l #8,28(%a6)\n subq.w #1,34(%a6)\n"
    "61: movem.l (%sp)+,%d0/%a0-%a3\n jra 21f\n"
    // com a pagina antiga ainda na tela (ou tudo preto), o desenho vai direto para o lugar dele: nao gasta a fila de 50 por quadro. O calculo de cada fileira da tempo ao video de engolir as duas palavras
    "60: moveq #0,%d1\n move.w %d4,%d1\n lsl.w #4,%d1\n add.w #22560,%d1\n move.w %d1,%d2\n and.w #0x3FFF,%d1\n or.w #0x4000,%d1\n swap %d1\n rol.w #2,%d2\n and.w #3,%d2\n move.w %d2,%d1\n move.l %d1,0xC00004\n lea 0xC00000,%a1\n moveq #0,%d1\n moveq #7,%d2\n"
    "63: move.l (%a2)+,%a3\n .rept 2\n move.b (%a0)+,%d1\n move.b (%a3,%d1.w),-(%sp)\n move.b (%a0)+,%d1\n move.w (%sp)+,%d3\n move.b (%a3,%d1.w),%d3\n move.w %d3,(%a1)\n .endr\n adda.l %a5,%a0\n dbra %d2,63b\n subq.w #1,34(%a6)\n jra 61b\n"
    "20: cmp.b #255,(%a5)\n jeq 21f\n move.b 37(%a6),(%a5)\n21: move.w %d4,%d1\n lsr.w #1,%d1\n add.w #0x2000+705,%d1\n btst #13,%d0\n jeq 22f\n or.w #0x8000,%d1\n22: move.w %d0,%d4\n and.w #0x5F,%d4\n add.w %d4,%d4\n add.w %d4,%d4\n move.w %d0,4(%sp,%d4.w)\n move.w %d1,6(%sp,%d4.w)\n rts\n");
static NI u8 janelas(u8 l)                     // TRUE = linha pronta; FALSE = acabou o tempo do quadro no meio dela. De duas em duas celulas: o desenho das janelas se repete de 4 em 4
{
    u32 *w = (u32 *)T->w, *onde = (u32 *)T->onde, *velha = (u32 *)(nome_b + 32 * l); u8 x, i, mudou = FALSE;
    if (falta_tempo(8)) return FALSE;
    if (jan_x == 0xFF)
    {
        const u32 *mapa = (const u32 *)(linha2(jan_de[l]) + 1); u32 *q = w; const u8 estilo = M8(0xD8C) & 7, *luz = F->luz + 8 * l; const u32 h = resumo_luz(l);
        for (x = 16; x--; ) { const u32 a = *--mapa; *q++ = a << 16 | a >> 16; }
        if (h != T->luz[l] || !luz_id || T->luzes[luz_id - 1] != h) { T->luz[l] = h; acha_luz(h); }
        linha_2 = divisao() > 1; if (!linha_2) { const u8 **o = jan_tabs[0]; const u16 (*const t)[2] = ma_jan_de[estilo][0]; const u8 *const t2 = ma_jan7[estilo][0]; u8 lado = 0; for (i = 8; i--; lado ^= 1) { const u16 *const q = &t[*luz++][lado]; o[8] = ma_jan + q[16 * 2]; o[16] = t2 + ((u16)lado << 8); *o++ = ma_jan + q[0]; } luz -= 8; }      // as da metade da luz vem logo depois das 16 inteiras
        linha_jan = 0x2000; if (linha_2)
        {
            u8 som = 0; for (i = 0; i < 8; i++) som += luz[i];
            if (som > 63) linha_jan = 0x6000;
            if (jan2_h != h) jan2_ok = FALSE;
            jan2_h = h; jan2_luz = luz;
            { u16 *m = T->w; const u16 *a = nome_a + 32 * l; for (i = 32; i--; m++) { const u16 v = *m & 0xDFFF, d = v & 0x3FF; *m = !d ? 0 : *a++ || d < 0x3E8 ? v | 0x2000 : v; if (!d) a++; } }
        }
        jan_x = 0;
    }
    x = jan_x; w += x; onde += x; velha += x; const u8 sem = sem_l >> l & 1 ? sem_c0 >> 1 : 99;
    if (!linha_2 && sem == 99 && !ONDA)
    {
        Janelas *const j = &L->jan; const u8 estilo = M8(0xD8C) & 7, ja = direto_; u16 cabe = ja ? 99 : fila_n < FILA ? FILA - fila_n : 0, v; j->ja = ja;
        if (!no_escuro && (u8)(vtimer - t_quadro) >= folga) { if ((u8)(vtimer - t_quadro) != folga) return FALSE; v = GET_VCOUNTER; if (v < 225) { v = v < 216 ? (u16)(216 - v) >> 2 : 0; if (v < cabe) cabe = v; } }      // um desenho: menos de 4 linhas de TV
        j->w = w; j->onde = onde; j->velha = velha; j->jan = G->jan; j->usos = T->usos; j->tab = jan_tabs[0]; j->tile = vaga_de(fila_n); j->ordem = Q->ordem[fila_n]; j->resta = 15 - x; j->cabe = cabe; j->luz = luz_id; j->vez = vez; j->mudou = 0;
        j->estilo = ma_estilo + 640 * estilo; j->estilos = ma_estilo; j->tiles = (const u8 *)ma_tiles;
        jan_anda(j); if (!ja) fila_n += cabe - j->cabe; if (j->mudou) linhas_b |= 1UL << l;
        if (j->resta != 0xFFFF) { jan_x = 15 - j->resta; return FALSE; }
        jan_x = 0xFF; menu_linhas++; return TRUE;
    }
    for (; x < 16; x++, w++, onde++, velha++)
    {
        const u32 a = *w; u32 v;
        if (x == sem) { const u8 estilo = M8(0xD8C) & 7; acha_luz(0x88888888UL); for (i = 0; i < 8; i++) { jan_tabs[0][i] = ma_jan + ma_jan_de[estilo][0][8][i & 1]; jan_tabs[1][i] = ma_jan + ma_jan_de[estilo][1][8][i & 1]; } }
        if (x > 1 && w[-2] == a && (x < sem || x > sem + 1)) v = onde[-2];
        else
        {
            const u16 e = janela(a >> 16); u16 d; if (e == 0xFFFF) break;
            d = (u16)a == (u16)(a >> 16) ? e : janela(a); if (d == 0xFFFF) break;
            v = (u32)e << 16 | d;
        }
        *onde = v; if (ONDA) { const u16 n = T_ONDA + (l % 6 << 4) + (2 * x & 15); if (!(v >> 16)) v |= (u32)(n | 0x2000) << 16; if (!(u16)v) v |= (n + 1) | 0x2000; }
        if (*velha != v) { *velha = v; mudou = TRUE; }
    }
    if (mudou) linhas_b |= 1UL << l;
    if (x < 16) { jan_x = x; return FALSE; }
    jan_x = 0xFF; menu_linhas++;
    return TRUE;
}

// ------------------------------------------------------------------ a imagem, aos pedacos: o que sobra de cada quadro vai para o que falta redesenhar
// Com a pagina antiga ainda na tela (segura), o desenho da nova nao precisa parar a cada quadro: ele atravessa ate 'folga' quadros sem voltar ao laco, e so o som segue o ritmo da TV.
static NI u8 falta_tempo(u8 n)      // cabem mais n linhas de TV antes do intervalo e de quem fecha o quadro? passar do ponto custa um quadro inteiro
{
    const u16 v = GET_VCOUNTER; const u8 foi = vtimer - t_quadro; if (no_escuro) { if (foi != folga_som) { folga_som = foi; som_quadro(); } return FALSE; }
    if (foi < folga) { if (foi != folga_som) { folga_som = foi; som_quadro(); } return FALSE; }
    return foi != folga || (v < 225 && v + n > 219);
}
static u8 sem_tempo(void) { return falta_tempo(12); }
VOLTA vu16 menu_passadas, menu_atrasos;
static u32 soma_tabela(const u32 *p, u16 n)    // n grupos de 32 bytes
{
    u32 a = 0, b = 0;
    if (n--) asm volatile("1:\n .rept 8\n add.l (%0)+,%1\n add.l %1,%2\n .endr\n dbra %3,1b" : "+a"(p), "+d"(a), "+d"(b), "+d"(n) : : "cc", "memory");
    return b;
}
static NI u8 cores_da_linha(const u16 *p)     // as paletas das celulas com desenho
{
    u32 r = 0; u16 n = 15; const u32 ant = ~*(const u32 *)p;      // para cada par diferente do anterior, e em cada celula que nao seja vazia (0 ou FF): r |= 1 << paleta
    asm volatile("move.l %3,%%d0\n1: move.l (%1)+,%%d1\n cmp.l %%d0,%%d1\n jeq 4f\n move.l %%d1,%%d0\n and.w #0x3FF,%%d1\n jeq 2f\n cmp.w #0xFF,%%d1\n jeq 2f\n move.w %%d0,%%d1\n lsr.w #8,%%d1\n lsr.w #2,%%d1\n bset %%d1,%0\n2: swap %%d1\n and.w #0x3FF,%%d1\n jeq 4f\n cmp.w #0xFF,%%d1\n jeq 4f\n move.l %%d0,%%d1\n swap %%d1\n lsr.w #8,%%d1\n lsr.w #2,%%d1\n bset %%d1,%0\n4: dbra %2,1b" : "+d"(r), "+a"(p), "+d"(n) : "g"(ant) : "cc", "memory", "d0", "d1");
    r |= r >> 16; r |= r >> 8;      // os bits 13 a 15 da celula cairam por cima: cada paleta aparece de 8 em 8
    return r;
}
static u8 do_texto(const u16 *p) { u8 n = 32; while (n--) if ((*p++ & 0x300) == 0x100) return TRUE; return FALSE; }      // linha do mapa com o texto escrito na hora: na escolha do modo de luta ele sai em sprites
static NI void so_mudadas(u32 *s, u16 *r, const u16 *(*linha)(u8), u8 *cor)      // tira da lista as linhas copiadas de novo com o mesmo conteudo
{
    u8 k, l; u32 m;
    for (k = 0; k < 2; k++) for (l = 0, m = s[k]; m; l++, m >>= 1) if (m & 1)
    {
        const u32 *const p = (const u32 *)(linha(32 * k + l) - 31), a = soma_tabela(p, 2); const u16 h = ((u16)(a >> 16) * 31U + (u16)a) | 1;
        if (r[32 * k + l] == h) s[k] &= ~(1UL << l); else { r[32 * k + l] = h; if (cor) { const u8 c = cor == L->cor3 && divisao() == 2 && do_texto((const u16 *)p) ? 0 : cores_da_linha((const u16 *)p); if (!c && !cor[32 * k + l]) s[k] &= ~(1UL << l); cor[32 * k + l] = c; } }
    }
}
static u8 muitas(u32 a); static void prende(void);
static u8 __attribute__((noinline)) preve_retratos(void)      // que linhas de cores os retratos da pagina nova vao usar (o que 'viu' diria no fim): evita desenhar tudo duas vezes
{
    const u16 v = M16(0xD06) >> 3; u8 l, q, m = 0, r = 0;
    for (l = 0; l < 28; l++) m |= L->cor1[v + l & 63];
    for (q = 0; q < 8; q++) if (m >> q & 1 && linha_bg[q] > 1) r |= linha_bg[q] == 2 ? 0x40 : 8;
    return r;
}
#define PALETA_1 0xB2                       // da camada 1, as paletas que so guardam cores quando aparecem na pagina: 1, 4, 5 e 7. A 0 e a 2 (letras) e as 3 e 6 (retratos) seguem como antes
#define PALETA_3 0x3C                       // da camada 3: 2 a 5
static NI void presentes(u8 pagina)         // as paletas que a pagina usa: com as outras de fora, os icones de 15 cores ficam com os lugares delas
{
    const u32 *q = (const u32 *)L->cor1; u32 a = 0, b = 0; u8 i, m, n;
    for (i = 16; i--; ) a |= *q++;
    for (i = 16; i--; ) b |= *q++;
    a |= a >> 16; a |= a >> 8; b |= b >> 16; b |= b >> 8; m = (u8)a & PALETA_1; n = (u8)b & PALETA_3;
    if (!pagina) { m |= L->tem_1; n |= L->tem_3; }
    if (m != L->tem_1 || n != L->tem_3) { L->tem_1 = m; L->tem_3 = n; L->reparte = TRUE; sujo_cor = TRUE; }
}
static u8 ausente(u8 terceira, u8 pal) { return terceira ? (PALETA_3 & 3 << pal) && !(L->tem_3 & 3 << pal) : (PALETA_1 & ~L->tem_1) >> pal & 1; }
static u8 reparte_cores(void) { const u8 r = L->reparte; L->reparte = 0; return r; }
_Static_assert(!(__builtin_offsetof(Linhas, cor1) & 1) && __builtin_offsetof(Linhas, cor3) == __builtin_offsetof(Linhas, cor1) + 64, "menu: presentes");
static void junta_sujas(void)               // ve1 e ve3 juntam o que mudou ate a volta comecar
{
    const u8 varias = !div_ja && muitas(suja1[0] | suja1[1]), mexeu = (suja1[0] | suja1[1] | suja3[0] | suja3[1]) != 0;
    if (suja1[0] | suja1[1]) { so_mudadas(suja1, G->resumo, linha1, L->cor1); ve1[0] |= suja1[0]; ve1[1] |= suja1[1]; suja1[0] = suja1[1] = 0; }
    if (suja3[0] | suja3[1]) { so_mudadas(suja3, G->resumo + 64, linha3, L->cor3); ve3[0] |= suja3[0]; ve3[1] |= suja3[1]; if ((suja3[0] & opt_de[0]) | (suja3[1] & opt_de[1])) L->ver3++; suja3[0] = suja3[1] = 0; }
    if (varias) { viu = preve_retratos(); if (viu != viu_ja) sujo_cor = TRUE; }
    if (mexeu && !div_ja) presentes(varias);
}
static u8 sem_letras(void) { const u32 *q = (const u32 *)(nome_a + 32 * lin); u8 i; for (i = 8; i--; q += 2) if (q[0] | q[1]) return FALSE; return TRUE; }      // a linha da tela ja esta sem letra
                                            // L->descrita: a linha 'lin' ja foi descrita, mas o tempo acabou antes de desenhar
static void passada(void)                   // as letras, os retratos e os icones: uma volta pelas linhas que mudaram
{
    u8 ja = FALSE;
    if (L->confere_em && na_passada && col < 32 && comum && tem_dina >> lin & 1) { viu_l[lin] = 0; comum = resume_linha(); col = 0; ja = TRUE; }       // a linha ficou pela metade e tem texto escrito na hora, que as tarefas podem ter trocado: as chaves tem de ser do texto que vai ser desenhado agora
    while (TRUE)
    {
        if (!na_passada)
        {
            junta_sujas();
            if (sujo_cor) { sujo_cor = FALSE; refaz_cores(); if (esquece) { suja2 |= 1; return; } }
            if (!(ve1[0] | ve1[1] | ve3[0] | ve3[1] | suja2) && !suja_tudo) return;
            ve2 = suja2; if (suja_tudo == TRUE) memset(T->linha, 0, sizeof(T->linha));
            suja2 = 0; suja_tudo = FALSE;
            if (muitas(ve1[0] | ve1[1])) prende(); abre_linhas(); opt_linha = 255; { const u32 h = soma_linhas(); { u8 q; for (q = 0; q < 8; q++) { u8 *t = L->lote.paleta[q]; const u8 l = linha_bg[q]; t[0] = l << 5; t[1] = q; t[2] = l ? l == 2 ? 0x40 : 8 : 0; t[3] = pal_bit[q]; } } L->guardado = L->cheio == 2 && h == L->soma; if (!L->guardado) L->cheio = 0, L->soma = h, L->onde = onde_tabelas(), opt_de[0] = opt_de[1] = 0; } lin = 0; col = 32; na_passada = TRUE; L->descrita = 0;
        }
        else if (col >= 32) { lin++; if (suja2) { const u32 f = suja2 & 0xFFFFFFFFUL << lin; ve2 |= f; suja2 ^= f; } }      // as janelas que mudaram no meio da volta: as linhas que faltam ja saem certas
        if (lin >= 28) { na_passada = FALSE; L->conferindo = 0; menu_passadas++; ve1[0] = ve1[1] = ve3[0] = ve3[1] = 0; if (!L->guardado) { abre_linhas(); if (outras_tabelas()) L->cheio = 0; }      // as tabelas mudaram no meio da volta: a descricao nao serve
           viu = 0; { u8 i; for (i = 0; i < 28; i++) viu |= viu_l[i]; } if (viu != viu_ja) sujo_cor = TRUE; continue; }
        if (col >= 32) { if (!L->descrita) { if (L->guardado) { if (limpa_guardada()) continue; if (sem_tempo()) { lin--; return; } abre_guardada(); } else { if (falta_tempo(20)) { lin--; return; } descreve_linha(); guarda_linha(); } } { const u8 pede = 8 * (D.n1 + D.n3) + 8; if (falta_tempo(pede > 90 ? 90 : pede)) { L->descrita = 1; lin--; return; } } L->descrita = 0; if (linha_limpa()) { if (sem_tempo()) return; continue; } viu_l[lin] = 0; comum = resume_linha(); if (comum && !n_ponta && sem_letras()) continue; col = 0; if (sem_tempo()) return; }
        if (comum) { if (!linha_letras(ja)) return; ja = FALSE; } else while (col < 32) { celula(col++); if (cheia_fila() || sem_tempo()) return; }
    }
}
static void solta_pagina(void) { segura = 0; if (seta_falta) { sobe_seta(OUTRA); t_obj = OUTRA; seta_falta = FALSE; } poe_paleta(); solta_janelas(); L->refaz_spr = TRUE; }
static __attribute__((noinline)) u8 muitas(u32 a) { u8 n = 0; for (; a; a &= a - 1) n++; return n > 13; }
// T->calmo e T->agitado: voltas seguidas em que as tarefas gastaram pouco (a pagina parou de ser escrita) ou muito
static void prende(void) { if (!segura && brilho && !com_meia && !div_ja && !divisao()) { segura = 1; L->conferindo = 0; segura_t = segura_n = 0; linha_mao = linha_obj[0]; prende_janelas(); } }
static u8 falta_desenho(void) { return (na_passada && !L->conferindo) || suja_tudo || (suja1[0] | suja1[1] | suja3[0] | suja3[1] | suja2 | ve_b | refaz_b) || (T->suja_t[0] | T->suja_t[1] | T->suja_t[2] | T->suja_t[3]) || sujo_b || sujo_cor || linha_b < 28; }
VOLTA u8 menu_refaz;                         // so para o juiz: 1 = esquece tudo que esta guardado e desenha a pagina de novo; o resultado tem de ser o mesmo
// O texto da escolha do modo de luta, em sprites por cima da sombra (acesos). No plano A, cada letra nova mudava tambem a janela atras dela, e o texto so aparecia pronto, uns 45 quadros depois; o SNES o escreve letra a letra em 26.
#define TEXTO_Y 134
#define T_TEXTO T_ONDA                      // os ultimos 96 lugares das letras: 2 linhas de 24 x 2 desenhos, na ordem dos sprites de 4 x 2
static NI void texto_anda(void)
{
    u8 k; const u8 *const tb = troca3[2];
    for (k = 0; k < 4; k++)
    {
        const u8 largo = T->larg_t[k >> 1], c0 = k & 1 ? 16 : 0; u32 a = T->suja_t[k], b = 1; u8 i;
        for (i = 0; a; i++, b += b) if (a & b)
        {
            const u8 c = (i & 15) + c0; const u32 *p = (const u32 *)(FIM_(em[k] + 16 * i) - 15); u32 *o;
            if (c < 24)
            {
                if (cheia_fila() || falta_tempo(6)) { T->suja_t[k] = a; return; }
                o = Q->tiles[fila_n];
                if (c < largo && (p[0] | p[1] | p[2] | p[3])) { const u8 *q = (const u8 *)p + 15; u8 y; for (y = 8; y--; q -= 2) *o++ = *(const u16 *)(q - 1) ? troca_(plano2(q), tb) : 0; }
                else { *o++ = 0; *o++ = 0; *o++ = 0; *o++ = 0; *o++ = 0; *o++ = 0; *o++ = 0; *o = 0; }
                poe_fila(T_TEXTO + (k >> 1) * 48 + 2 * c + (i >> 4));
            }
            a ^= b;
        }
        T->suja_t[k] = 0;
    }
}
static NI void desenha(void)
{
    if (divisao() == 2) { if (!sujo_cor) texto_anda(); } else T->suja_t[0] = T->suja_t[1] = T->suja_t[2] = T->suja_t[3] = 0;
    if (menu_refaz && !na_passada) { menu_refaz = 0; L->cheio = 0; suja_tudo = TRUE; memset(G->chave, 0, sizeof(G->chave)); }
    static u32 ve_ja; const u8 dois = divisao() > 1; static u16 mostra_ja;
    direto_ = segura || no_escuro; if (direto_ && fila_n) fila_ja();
    tem1 = tem3 = 0xFFFF;                   // a memoria pode ter mudado
    if (segura && T->calmo < 2 && T->agitado < 4 && jan_x == 0xFF && !na_passada) return;      // a pagina escondida ainda esta sendo escrita: desenhar agora seria desenhar de novo depois
    if (mostra_gente != mostra_ja) { mostra_ja = mostra_gente; sujo_cor = TRUE; }
    if (direto_ && !na_passada && muitas(suja1[0] | suja1[1])) { if (sujo_cor && div_ja == 255 && !divisao()) { sujo_cor = FALSE; div_ja = 0; junta_sujas(); div_ja = 255; sujo_cor = TRUE; } else junta_sujas(); }      // pagina inteira: ja sabendo que retratos ela tem, as cores se fazem uma vez so
    if (L->confere_em && !segura && !falta_desenho() && !--L->confere_em) { L->conferindo = 1; L->cheio = 0; suja2 = 0x0FFFFFFF; suja_dina |= 1; }
    if (L->frase && M8(0x67) != 0x0E) poe_frase(FALSE);
    if (sujo_cor && !na_passada) { sujo_cor = FALSE; refaz_cores(); }
    if (esquece) { const u8 q = esquece, *p = G->pals; u32 *c = G->chave; u16 i; const u32 qq = q * 0x01010101UL; const u32 *p4 = (const u32 *)p; esquece = 0; _Static_assert(!(N_LETRA & 3), "menu: N_LETRA de 4 em 4"); for (i = N_LETRA / 4; i--; p4++, c += 4) if (*p4 & qq) { p = (const u8 *)p4; if (p[0] & q) c[0] = 0; if (p[1] & q) c[1] = 0; if (p[2] & q) c[2] = 0; if (p[3] & q) c[3] = 0; } for (i = 0; i < 28; i++) if (T->pals[i] & q || q == 255) suja2 |= 1UL << i; }
    if (suja_dina) { if (!(++versao & (com_meia ? 31 : 255))) memset(G->chave, 0, sizeof(G->chave)); if (com_meia) suja2 |= tem_dina; else suja2 |= so_dina(); suja_dina = FALSE; }
    if (sujo_b && jan_x == 0xFF) { if (falta_tempo(30)) return; sujo_b = FALSE; if (linha_b >= 28) ve_b = 0; so_mudadas(suja_b, G->resumo + 128, linha2, NULL); if (sujo_luz) { sujo_luz = FALSE; ve_b |= le_degrade(); } if (suja_b[0] | suja_b[1]) { u8 i; for (i = 0; i < 28; i++) if (suja_b[jan_de[i] >> 5] >> (jan_de[i] & 31) & 1) ve_b |= 1UL << i; suja_b[0] = suja_b[1] = 0; } linha_b = 0; if (muitas(ve_b)) prende(); if (ve_b) varre_janelas(); }
    if (refaz_b && jan_x == 0xFF) { if (dois) { if (linha_b >= 28) ve_b = 0; ve_b |= refaz_b; linha_b = 0; } refaz_b = 0; }
    if (dois) { if (jan_x == 0xFF) { suja2 |= ve_b & ~ve_ja; ve_ja = ve_b; } passada(); if (na_passada || suja_tudo || (suja1[0] | suja1[1] | suja3[0] | suja3[1] | suja2)) return; }       // aqui as letras vem antes: a janela precisa saber onde elas estao
    if (na_passada && segura && suja_tudo == 1 && segura_t < 60) { na_passada = FALSE; ve1[0] = ve1[1] = ve3[0] = ve3[1] = 0; }      // a pagina mudou de novo no comeco da volta: recomeca ja, em vez de acabar e fazer outra
    for (; linha_b < 28; linha_b++) if (ve_b >> linha_b & 1) { if (cheia_fila() || !janelas(linha_b)) return; ve_b &= ~(1UL << linha_b); if (dois) ve_ja = ve_b; else suja2 |= 1UL << linha_b; }
    if (!dois) passada();
}

static u8 n_antes; static void sprites_texto(void);
static void sprites(void)
{
    static u32 soma_spr; static u8 n_mao; VDPSprite antes[36]; const u8 n_gente = segura && n_spr > n_mao ? n_spr - n_mao : 0; u32 h = soma_tabela((const u32 *)(FIM_(0x700) - 255), 8) + soma_tabela((const u32 *)(FIM_(0x700) - 512 - 15), 0) + *(u32 *)(FIM_(0x700) - 512 - 3) + *(u32 *)(FIM_(0x700) - 512 - 7) + *(u32 *)(FIM_(0x700) - 512 - 11) + *(u32 *)(FIM_(0x700) - 512 - 15); u16 k, i;
    if (M8(0x67) == 0x0D) h += M8(0x880) + ((u32)M8(0x881) << 8) + ((u32)M8(0x885) << 16) + ((u32)divisao() << 24);
    h ^= mostra_gente + ((u32)linha_obj[0] << 16); if (n_spr && (segura || !mostra_gente) && !L->refaz_spr && h == soma_spr) { if (divisao() == 2 && T->pecas_t != ((T->larg_t[0] + 3 >> 2) << 4 | (T->larg_t[1] + 3 >> 2))) sprites_texto(); return; }
    L->refaz_spr = FALSE;
    soma_spr = h; if (n_gente) memcpy(antes, vdpSpriteCache + n_mao, sizeof(VDPSprite) * n_gente); n_spr = 0;
    const u8 *vai = FIM_(0x700) - 1 + 4;
    for (k = 0; k < 98 && n_spr < 60; k++)  // o menu so usa as 64 primeiras e, na tela de nome, a 96 e a 97 (as setas)
    {
        if (k == 64) { if (M8(0x67) != 0x0D) break; k = 96; vai -= 128; }
        vai -= 4; if ((u8)(*vai - 224) < 16) continue;
        const u8 *p = vai + 1, a = p[-3], alto = *(FIM_(0x700) - 512 - (k >> 2)) >> (2 * (k & 3)); s16 x = p[0], y = p[-1]; const u16 t = p[-2] | (a & 1) << 8; u16 m;
        if (y >= 240) y -= 256;
        if (alto & 1) x -= 256;
        if (t == 0x22 && (a >> 1 & 7) != seta_pal) { seta_pal = a >> 1 & 7; sujo_cor = TRUE; }
        if (t < 0x40) m = t_obj + (alto & 2 ? 4 * ((t >> 1 & 7) + (t >> 5 << 3)) : 4 * ((t >> 1 & 7) + (t >> 5 << 3)) + 2 * (t & 1) + (t >> 4 & 1));
        else if (t >= 0x174 && t < 0x17E) m = t_obj + 64 + t - 0x174;
        else { menu_erro(0xE50000UL | t); continue; }
        VDP_setSpriteFull(n_spr, x, y, alto & 2 ? SPRITE_SIZE(2, 2) : SPRITE_SIZE(1, 1), TILE_ATTR_FULL(segura ? linha_mao : linha_obj[0], 1, a >> 7, a >> 6 & 1, m), n_spr + 1); n_spr++;
    }
    n_mao = n_spr; if (segura) { for (k = 0; k < n_gente; k++) { vdpSpriteCache[n_spr] = antes[k]; vdpSpriteCache[n_spr].link = n_spr + 1; n_spr++; } return; }
    for (k = 0; k < 9; k++) if (mostra_gente >> k & 1)
    {
        const u8 q = arte_de(k) < 8 ? ma_onde[arte_de(k)][gente_ja[k]] : 255; const s16 x = (s16)((PG(k, 0xF) | PG(k, 0x10) << 8) + (M8(0xD2E) | M8(0xD2F) << 8)), y = PG(k, 0xE) + M8(0xD30); const u8 pl = PG(k, 0x1A) >> 1 & 7;
        if (q == 255) continue;
        for (i = 0; i < 4; i++) if (ma_quadro[q].p[i].t[0] != 0xFFFE)
        {
            s16 yy = (u8)(y + ma_quadro[q].p[i].y); if (yy >= 240) yy -= 256;
            VDP_setSpriteFull(n_spr, x + ma_quadro[q].p[i].x, yy, SPRITE_SIZE(2, 2), TILE_ATTR_FULL(linha_obj[pl], (PG(k, 0x1A) >> 4 & 3) == 3, 0, 0, T_GENTE + 16 * k + 4 * i), n_spr + 1); n_spr++;
        }
    }
    n_antes = n_spr; sprites_texto();
}
static void sprites_texto(void)             // as duas linhas da escolha do modo de luta: so as pecas que ja tem letra
{
    u8 k;
    if (divisao() == 2) for (n_spr = n_antes, T->pecas_t = (T->larg_t[0] + 3 >> 2) << 4 | (T->larg_t[1] + 3 >> 2), k = 0; k < 12; k++) { if (4 * (k % 6) >= T->larg_t[k > 5]) continue; VDP_setSpriteFull(n_spr, 32 + 32 * (k % 6), k < 6 ? TEXTO_Y : TEXTO_Y + 16, SPRITE_SIZE(4, 2), TILE_ATTR_FULL(PAL0, 1, 0, 0, T_TEXTO + 8 * k), n_spr + 1); n_spr++; }
}
static u8 onda_parte;
static void onda_anda(void)                 // FF:F716 e a tabela por linha: cada linha da tela anda para o lado pela onda, que se repete de 16 em 16; o desenho todo se repete de 48 em 48 linhas. Metade por quadro
{
    static u16 h[16], v, cor_ja; static u32 cor; u8 l, i;
    if (na_passada || fila_n || no_escuro || falta_gente()) return;      // a onda enche a fila em todo quadro: sem dar a vez, na troca de grupo da historia so apareciam dois bonecos, parados [CERTO: cenas 493 e 429, 29/12/2026]
    if (!onda_parte) { const u16 *w = (u16 *)(FIM_(0x9240) - 1); for (i = 0; i < 16; i++) h[i] = *w--; v = (0x3000 + M16(0xD0E) + 1) % 48; }
    if (cor_ja != M8(0xD8C) + 1) { const u16 *p = ma_jan_pal[M8(0xD8C) & 7]; u8 k = 0; cor_ja = M8(0xD8C) + 1; for (i = 1; i < 16; i++) if (p[i] == 0x200 || (p[i] == 0x400 && !k)) k = i; cor = k * 0x11111111UL; }
    for (l = onda_parte; l < onda_parte + 24; l++)
    {
        const u16 x = h[(l - 0) & 15]; const u8 *const p = ma_onda + ma_onda_de[(l + v) % 48][x & 7]; u16 j = x >> 3 & 15; u32 *d = vaga_de((l - onda_parte) >> 3 << 4) + (l & 7); const u32 c = cor;
        for (i = 16; i--; d += 8) { *d = ma_bit[p[j]] & c; j = (j + 1) & 15; }
    }
    for (i = 0; i < 48; i++) poe_fila(T_ONDA + (onda_parte ? 48 : 0) + i);
    onda_parte ^= 24;
}
static u8 limpos;                // no_escuro: o jogo ja quer clarear, mas falta desenho: a tela segue preta e as tarefas esperam (o SNES so clareia com tudo pronto)
static NI void intervalo(void)                 // C2:840E: o que o SNES faz no intervalo da TV, se as tarefas do quadro acabaram
{
    static u8 luz_ja; static u32 meia[2]; u32 s; const u32 *p; u16 i; u8 k;
    M8(0xD00)++;
    mt_video();
    if (M8(0xD13) & 0x80)
    {
        M8(0xD13) &= 0x7F; menu_copia(0x7E0000UL | M16(0x9694), 0x7E0000UL | M16(0x9696), M16(0x9698));
    }
    mt_cores();
    controle_do_quadro();
    if (breu && !no_escuro && !(M8(0xD10) & 15)) { luz_ja = 0; if (M8(0xD76)) M8(0xD76)--; return; }
    if (!no_escuro && ((M8(0xD10) & 15) != luz_ja || !M8(0xD10))) { luz_ja = M8(0xD10) & 15; clareia(luz_ja, 0); }
    if (M8(0xD76)) M8(0xD76)--;
    // mudou alguma tabela por linha, a rolagem ou as janelas de corte?
    if (ONDA) { meia[0] = meia[1] = 0; onda_anda(); }
    else if (M8(0xD13) & 0xFE) { meia[vtimer & 1] = soma_tabela((const u32 *)FIM_(0x93FF) + (vtimer & 1 ? 112 : 0), 14); if (breu) meia[~vtimer & 1] = soma_tabela((const u32 *)FIM_(0x93FF) + (vtimer & 1 ? 0 : 112), 14); }      // metade das tabelas por quadro
    s = meia[0] + meia[1];
    for (i = 0; i < 16; i += 2) s = (s << 1 | s >> 31) + *(u16 *)(FIM_(0x9680) - 1 - i);
    for (i = 0; i < (ONDA ? 8 : 12); i += 2) s = (s << 1 | s >> 31) + *(u16 *)(FIM_(0xD04) - 1 - i);
    for (k = 1; k < 8; k++) if (M8(0xD13) >> k & 1) s = (s << 3 | s >> 29) + canal[k].a + ((u32)canal[k].bbad << 16) + canal[k].dmap;
    if (s != soma_ant) { soma_ant = s; if (!suja_tudo) suja_tudo = 2; }        // 2 = so as linhas de celulas em que a rolagem ou o corte mudou
    if (vtimer & 3 && !no_escuro && !segura) return;      // com a pagina escondida, em toda volta: descobrir tarde e desenhar as janelas duas vezes
    s = M8(0xA01E) + (M8(0xD13) & 1) + dois_degrades() * 4; p = (const u32 *)(M8(0xA01E) ? FIM_(0xA019) : FIM_(0x9F19)); s += soma_tabela(p, 8);
    if (pergunta()) { u16 r; const u8 *q = acha(canal[5].a, &r); if (q) for (i = 10; i--; ) s = (s << 1 | s >> 31) + *q--; s++; }
    if (escurece()) { u16 r; const u8 *q = acha(canal[6].a, &r); if (q) for (i = 16; i--; ) s = (s << 1 | s >> 31) + *q--; }
    { const u8 c = canal_das_janelas(); u16 r; const u8 *q = c ? acha(canal[c].a, &r) : NULL; if (q) for (i = 12; i--; ) s = (s << 1 | s >> 31) + *q--; s += (u32)M16(0xD0A) << 16 | c; }
    if (s != soma_deg) { soma_deg = s; sujo_b = sujo_luz = TRUE; }
}

// ------------------------------------------------------------------ abrir e fechar
#ifdef MEDE_ABRE
VOLTA vu8 marco_[24]; static u8 marco_n;
#define MARCO { u8 v_; asm volatile("move.w %%sr,-(%%sp)\n move.w (%%sp)+,%%d0" : : : "d0"); v_ = vtimer; marco_[marco_n++ % 24] = v_; }
#else
#define MARCO
#endif
static u8 config_ja; u8 config[32] = {0x84, 0xA0, 1, 0x80, 0x08, 0x40, 0x08, 0x02, 0x04, 0x10, 0x20};      // 2990 em diante; 3 a 10: os botoes (tela.c olha a toda hora, e vale antes do primeiro menu)
static u16 semente;
#define VOO_(i) mem[0x406 + ((i) < 2 ? (i) : (i) + 0x10)]            // 027E, 027F e 0290 a 02A2: onde estao a Epoch e os pterodatilos, e o estado do voo (o mapa os guarda em mem, mundo_motor.c). Vao no arquivo, e o menu olha: voando nao se salva (C2:CEDC)
u8 voo_perdido;                           // o arquivo aberto e da 1.0 a 1.0.8, que nao guardava a Epoch: o mapa a poe no chao de novo (mundo_motor.c, voo_conserta)
static __attribute__((noinline)) void conserta_arquivo(void)
{
    const u8 h = mem[0], f = mem[0x1F0]; u8 i, k;
    voo_perdido = FALSE;
    if (!(VOO_(6) & 0x80))                  // num arquivo inteiro o bit 7 de 0294 esta sempre ligado: a cena 23 o liga quando o jogo comeca [CERTO: roteiro]
    {
        VOO_(6) = mem[0xBA] & 0x80 ? 0xA0 : 0x80; VOO_(0) = 0;       // 7F:00BA bit 7: ela ja voltou da Blackbird, com asas (roteiro 275)
        voo_perdido = h >= 0xAE;            // AE: o roteiro 163, em 2300, entrega a Epoch
        if (mem[0xAB] & 0x80) { voo_perdido = FALSE; VOO_(17) = 0xD9; VOO_(18) = 1; }       // 7F:00AB bit 7: ela espera no Fim dos Tempos
    }
    // Quem caiu da reserva (o D3 e o D4 empurravam as seis vagas) volta para ela. So da D3 em diante, quando a cena 406 junta todos; fora fica quem a historia tirou: o Crono ate voltar a vida (7F:0057, roteiro 67), o Robo na floresta (7F:01F0), o Magus que nao entrou (7F:01E0)
    if (h >= 0xD3) for (i = 0; i < 7; i++)
    {
        if (!(ENTROU << i & 0x80) || (!i && !(mem[0x57] & 0x40)) || (i == 3 && f & 0x70 && !(f & 0x80)) || (i == 6 && !(mem[0x1E0] & 0x40))) continue;
        for (k = 0; k < 9 && (k < 3 ? grupo[k] : reserva[k - 3]) != i; k++);
        if (k == 9) for (k = 0; k < 6; k++) if (reserva[k] == NADA) { reserva[k] = i; break; }
    }
}
u8 cursor_luta[30];                       // 2C7C a 2C99, que tambem vai no save: a memoria do cursor da luta (batalha.c). Por heroi: linha, topo e lugar na lista, tecnica; no fim, topo e lugar dos itens
static u8 cursor_arq[10];     // 0411 a 041A: a linha em que cada tela do menu ficou, e em 0414 o ultimo arquivo (C2:D09A abre a tela de gravar nele)
static u8 botoes_arq[8] = {0x80, 0x08, 0x40, 0x08, 0x02, 0x04, 0x10, 0x20}; static u8 grupo_arq[9] = {128, 128, 128, 128, 128, 128, 128, 128, 128}; u8 resto_arq[7];       // 2989 a 298F e o mapa de botoes do original (0408): o jogo nao usa, mas o arquivo tem de continuar valendo no SNES
static u8 *const lugar_(void) { return FIM_(0x100); }
static u8 jan2_ok; static void entra(u8 pedido, u16 x, u8 px, u8 py, u8 lado, u8 guardadas)         // C2:800E: 1 = menu, 2 = loja, 3 = nome, 5 = troca do grupo, 6 = salvar
{
    static const u8 tela_de[7] = {0x0E, 0x00, 0x0C, 0x0D, 0x0F, 0x07, 0x0B}; u16 i, k; u32 t;
    menu_base = (u8 *)fita_memoria() + MENU_FITA - 1;
    zera_tudo(fita_memoria(), MENU_FITA); zera_tudo(menu_texto, MENU_TEXTO);
    memset(fio_de, 0, sizeof(fio_de)); memset(fio_dono, 0, sizeof(fio_dono)); memset(canal, 0, sizeof(canal)); memset(mapa_obj, 0, sizeof(mapa_obj)); mapa_obj[0][0] = 255; memset(linha_obj, 2, sizeof(linha_obj)); memset(gente_ja, 0xFF, sizeof(gente_ja));
    zera_tudo(nome_a, 1792 + 2304); if (guardadas) zera_tudo(G->de3, sizeof(G->de3)); else zera_tudo(G, sizeof(Guardados)); zera_tudo(Q, sizeof(Pronto)); for (i = 0; i < FILA; i++) { const u32 de = (u32)Q->tiles[i] >> 1; Q->ordem[i][0] = 0x95009600 | (de & 255) << 16 | (de >> 8 & 255); } suja_b[0] = suja_b[1] = suja2 = tem_dina = 0; linhas_a = linhas_b = com_meia ? 0x0FFFFFFF : 0; suja_dina = esquece = segura = seta_falta = 0; sujo_luz = TRUE; jan_x = 0xFF; linha_b = 28; suja1[0] = suja1[1] = suja3[0] = suja3[1] = 0; suja_tudo = TRUE; sujo_b = sujo_cor = TRUE; na_passada = FALSE; viu = viu_ja = 0; versao = 0; soma_ant = soma_deg = 0; mostra_gente = 0; jan_x = 0xFF; n_spr = 0; fim = recomeca = FALSE; menu_ruim_n = 0;
    jan2_ok = FALSE; div_ja = 255; onda_parte = 0; if ((pedido == 5 || pedido == 3) && !guardadas) memset(G->usos + N_LETRA - N_ONDA, 1, N_ONDA); F = rola_empresta(); zera_tudo(F, sizeof(Fora)); zera_tudo(T, sizeof(Tela)); 
    MARCO pagina = T->pagina;
    { u8 *const tem = (u8 *)troca1;          // emprestado: quantas regioes tocam cada pagina
      for (i = 0; i < sizeof(regiao) / sizeof(*regiao); i++)
      {
        const u16 f = regiao[i].fim >> 8, v = (u16)(u32)((regiao[i].reg == 0 ? menu_base : regiao[i].reg == 1 ? (u8 *)menu_texto + MENU_TEXTO - 1 : regras_fica + 610 - 1) - regiao[i].pos + regiao[i].ini);
        for (k = regiao[i].ini >> 8; k <= f; k++)
        {
#ifdef PROVA_MENU
            if (regiao[i].ini > k << 8 || regiao[i].fim < (k << 8) + 255) tem[k] = 1;        // na prova, so as paginas inteiras: o resto passa pela conferencia
#endif
            pagina[k] = tem[k]++ ? 0 : v - (k << 8);
        }
      }
      memset(tem, 0, 256); }
    MARCO
    // o que e do jogo entra na memoria do SNES
    if (!config_ja) { config_ja = TRUE; for (i = 0; i < 12; i++) config[i] = menu_le(0xC2FCA6UL + i); if (modo_espera) config[0] = 0x84; else config[0] = 0xC4; }
    copia_vira(FIM_(0x2400), item_num, 256); copia_vira(FIM_(0x2500), item_qtd, 256);
    if (pedido && (!E_MUNDO(cena_atual) || mem[0x1ED]) && musica_tocando()) config[0x1E] = musica_tocando();      // 29AE: a musica do lugar, que a tela de troca devolve ao sair
    for (i = 0; i < 32; i++) *(FIM_(0x2990) - i) = config[i];
    for (i = 0; i < 7; i++) *(FIM_(0x2989) - i) = resto_arq[i];
    for (i = 0; i < 9; i++) *(FIM_(0x2980) - i) = grupo_arq[i];          // 81: da equipe, mas longe agora
    for (i = 0; i < 3; i++) if (grupo[i] != NADA) *(FIM_(0x2980) - i) = grupo[i];
    for (i = 0; i < 6; i++) if (reserva[i] != NADA) *(FIM_(0x2983) - i) = reserva[i];
    M8(0x2C53) = ouro; M8(0x2C54) = ouro >> 8; M8(0x2C55) = ouro >> 16; M8(0x29AD) = semente;
    if (E_MUNDO(cena_atual)) M8(0x2AE) = musica_tocando();                // no mapa a musica que a tela de troca devolve vem daqui (C2:CB96)
    for (k = 0; k < 8; k++) for (i = 0; i < 6; i++) { const u8 c = i < 5 ? nome_heroi[k][i] : 255; { u8 j; for (j = i; j < 5 && nome_heroi[k][j] == 255; j++); *(FIM_(0x2C23) - 6 * k - i) = j >= 5 ? 0 : c == 255 ? 0xEF : c + 0xA0; } }
    t = (vtimer - jogo_inicio); { const u32 s_ = t / 60; const u16 m = s_ / 60, h = m / 60; u8 *r = FIM_(0x400); r[0] = t % 60; r[-1] = s_ % 60; r[-2] = m % 60 % 10; r[-3] = m % 60 / 10; r[-4] = h % 10; r[-5] = h / 10 % 10; }
    for (i = 0; i < 8; i++) *(FIM_(0x408) - i) = botoes_arq[i];
    for (i = 0; i < 10; i++) *(FIM_(0x411) - i) = cursor_arq[i];
    for (i = 0; i < 30; i++) *(FIM_(0x2C7C) - i) = cursor_luta[i];
    for (i = 0; i < 2; i++) *(FIM_(0x27E) - i) = VOO_(i);
    for (i = 2; i < 21; i++) *(FIM_(0x28E) - i) = VOO_(i);
    if (voo_perdido) M8(0x294) &= 0x7F;     // ainda sem lugar: o arquivo continua marcado para o conserto
    for (i = 0; i < 32; i++) *(FIM_(0x2860) - i) = menu_le(0xCC0260UL + i);
    if (pedido)                             // 0100: a cena, x, y, lado; 0105: a cena de antes; 010A: a mesma, como entrou (C0, Field_SaveState)
    {
        u8 *const l = lugar_();
        l[0] = cena_atual; l[-1] = cena_atual >> 8; l[-2] = px; l[-3] = py; l[-4] = lado; l[-5] = cena_anterior; l[-6] = cena_anterior >> 8; for (i = 0; i < 8; i++) l[-7 - (s16)i] = lugar_ant[i];
    }
    else M16(0x100) = 0xFFFF;
    M8(0xA00) = pedido; M8(0xA01) = x; M8(0xA02) = x >> 8;
    menu_db = 0x7E;
    zerado = 1; MARCO menu_chama(mt_inicia_); MARCO
    M8(0x71) = x; M8(0x407) = 0; M8(0x67) = tela_de[pedido]; M8(0xFC) = M8(0xFD) = 1;
    // C2:8190: as duas tarefas que sempre existem
    if (pedido == 1) { sram(0, -1); if (sram_jeito == 3) M8(0xD34) |= 0x40; }        // cartucho sem memoria: recusa salvar, com o som do original, em vez de fingir que salvou
    VAGA(1, 0) = 1; VAGA(1, 1) = 1; M8(0x58) = 0x20; M8(0x59) = 0x30;
    VAGA(3, 0) = 1; VAGA(3, 1) = 1; VAGA(3, 2) = 0x1B; VAGA(3, 3) = 0xE9;
}
static void sai(void)                       // e volta para o jogo
{
    u16 i, k;
    for (i = 0; i < 7; i++) resto_arq[i] = *(FIM_(0x2989) - i);
    for (i = 0; i < 8; i++) botoes_arq[i] = *(FIM_(0x408) - i);
    for (i = 0; i < 10; i++) cursor_arq[i] = *(FIM_(0x411) - i);
    for (i = 0; i < 30; i++) cursor_luta[i] = *(FIM_(0x2C7C) - i);
    if (recomeca) { memset(mem + 0x406, 0, 0x33); for (i = 0; i < 2; i++) VOO_(i) = *(FIM_(0x27E) - i); for (i = 2; i < 21; i++) VOO_(i) = *(FIM_(0x28E) - i); }
    { const u8 *const l = lugar_(), *const r = FIM_(0x400); if (l[-1] < 2) { destino.cena = l[0] | l[-1] << 8; destino.x = l[-2]; destino.y = l[-3]; destino.dir = l[-4] & 3; destino.desvio = l[-4] >> 2 & 3; cena_anterior = l[-5] | l[-6] << 8; for (i = 0; i < 8; i++) lugar_ant[i] = l[-7 - (s16)i]; }
      if (recomeca && !E_MUNDO(destino.cena)) resto_arq[0] = 0;          // C0:0C5E: quem carrega numa cena comeca sem as marcas da ultima luta; no mapa elas ficam
      if (recomeca) jogo_inicio = vtimer - (((u32)(r[-5] * 10 + r[-4]) * 60 + r[-3] * 10 + r[-2]) * 60 + r[-1]) * 60 - r[0]; }
    for (i = 0; i < 256; i++) { item_num[i] = *(FIM_(0x2400) - i); item_qtd[i] = *(FIM_(0x2500) - i); }
    for (i = 0; i < 32; i++) config[i] = *(FIM_(0x2990) - i);
    modo_espera = !(config[0] & 0x40);
    for (i = 0; i < 9; i++) grupo_arq[i] = *(FIM_(0x2980) - i) | 0x80;
    k = !(ENTROU & 0x80);                                               // arquivo salvo ate a 1.0.7: sem a marca de quem ja entrou; vale quem esta na lista
    for (i = 0; i < 9; i++) { if (grupo_arq[i] == 0xFF) grupo_arq[i] = 0x80; if (k) ENTROU |= 0x80 >> (grupo_arq[i] & 7); }
    for (i = 0; i < 3; i++) { const u8 g = *(FIM_(0x2980) - i); grupo[i] = g & 0x80 ? NADA : g; }
    for (i = 0; i < 6; i++) { const u8 g = *(FIM_(0x2983) - i); reserva[i] = g & 0x80 ? NADA : g; }
    ouro = M8(0x2C53) | (u32)M8(0x2C54) << 8 | (u32)M8(0x2C55) << 16; semente = M8(0x29AD);
    for (k = 0; k < 8; k++) for (i = 0; i < 5; i++) { const u8 c = *(FIM_(0x2C23) - 6 * k - i); nome_heroi[k][i] = c < 0xA0 ? 255 : c == 0xEF ? 79 : c - 0xA0; }
    if (recomeca) conserta_arquivo();
}
VOLTA vu8 menu_aberto; VOLTA u16 menu_livre;
u32 jogo_inicio;                            // vtimer quando a historia comecou: o relogio do menu (TIME)
static void passo_campo(void) { som_quadro(); quadro(); }
// As pessoas da cena (obj) ficam guardadas na memoria de video enquanto o menu usa o lugar delas: entre os mapas dos planos sobram C800 a DFFF.
#define GUARDA 0xC800
static void guarda_um(u16 *p, u16 n, u16 onde, u8 volta)
{
    *(vu32 *)0xC00004 = volta ? VDP_READ_VRAM_ADDR((u32)onde) : VDP_WRITE_VRAM_ADDR((u32)onde);
    if (volta) while (n--) *p++ = *(vu16 *)0xC00000; else while (n--) *(vu16 *)0xC00000 = *p++;
}
static void guarda_pessoas(void *p, u8 volta) { VDP_setAutoInc(2); guarda_um(p, sizeof(Objeto) * MAX_OBJ / 2, GUARDA, volta); }
static void nada_(void); extern void roteiros_refaz_grupo(void);
static u8 difere_grupo(const u8 *g) { return g[0] != grupo[0] || g[1] != grupo[1] || g[2] != grupo[2]; }
static void tira_cena(void) { liga_cortes(FALSE); SYS_setVIntCallback(NULL); SYS_setHIntCallback(NULL); VDP_setHInterrupt(0); VDP_setEnable(FALSE); }
static void limpa_video(void)
{
    VDP_setHilightShadow(FALSE); VDP_setPlaneSize(32, 32, FALSE); VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_PLANE);
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0); VDP_setVerticalScroll(BG_A, 0); VDP_setVerticalScroll(BG_B, 0);
    VDP_clearPlane(WINDOW, TRUE); VDP_setWindowOff(); VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE); VDP_fillTileData(0, 0, 1, TRUE);
}
// O escurecer sem a cena: as cores que estao na tela, um degrau por quadro de TV. Mora nas 40 vagas de copia do SGDK, paradas nessa hora
typedef struct { u16 cor[64]; VoidCallback *antes; u8 nivel; } Escurece;
#define ESC ((volatile Escurece *)dmaQueues)
extern VoidCallback *vintCB;
static void escurece_vint(void)
{
    static const u8 grau[15][8] = {{0,0,0,0,0,0,0,0}, {0,0,0,0,0,0,0,0}, {0,0,0,0,0,0,1,1}, {0,0,0,0,1,1,1,1}, {0,0,0,1,1,1,1,1}, {0,0,1,1,1,1,2,2}, {0,0,1,1,1,2,2,2}, {0,0,1,1,2,2,2,3},      // os degraus de tela.c
        {0,1,1,1,2,2,3,4}, {0,1,1,2,2,3,3,4}, {0,1,1,2,2,3,4,5}, {0,1,1,2,3,3,4,5}, {0,1,2,2,3,4,5,6}, {0,1,2,3,3,4,5,6}, {0,1,2,3,4,5,6,7}};
    volatile Escurece *const e = ESC; e->antes(); if (!e->nivel) return;
    const u8 *const t = grau[--e->nivel]; const u16 *c = (const u16 *)e->cor; u8 i; *(vu32 *)0xC00004 = 0xC0000000;
    for (i = 64; i--; ) { const u16 v = *c++; *(vu16 *)0xC00000 = t[v >> 9 & 7] << 9 | t[v >> 5 & 7] << 5 | t[v >> 1 & 7] << 1; }
}
static void escurece_so(void)
{
    u8 i; volatile Escurece *const e = ESC; _Static_assert(sizeof(Escurece) <= COPIAS * 16, "menu: o escurecer nao cabe");
    SYS_disableInts(); *(vu32 *)0xC00004 = 0x00000020; for (i = 0; i < 64; i++) e->cor[i] = *(vu16 *)0xC00000 & 0xEEE; e->antes = vintCB; e->nivel = 15; SYS_enableInts();
    SYS_setVIntCallback(escurece_vint);
}
static void menu_abre(u8 pedido, u16 x, void (*passo)(void), void (*volta)(void))
{
    u16 i; u8 *m; 
    if (!passo) passo = passo_campo;
    u8 era_grupo[3]; memcpy(era_grupo, grupo, 3);
    // Na cena, como no SNES, tudo para no quadro do botao [CERTO: a memoria dele deixa de mudar]: ela escurece sozinha, pela interrupcao da TV, enquanto o menu ja se prepara
    const u8 junto = passo == passo_campo && brilho == 15 && !clareando() && !caixa_on && !caixa2_on && !cortina_tab && !creditos_on && !facho_on && !em_batalha;
    u8 px = destino.x, py = destino.y, lado = 0;       // antes de a memoria das pessoas virar a do menu: e o lugar que o arquivo salvo guarda
    if (!junto) { MARCO clareia(0, 1); while (clareando()) passo(); for (i = 0; i < 3; i++) passo(); tira_cena(); }
    else som_quadro(), fecha_quadro();       // o que a cena pediu para copiar ainda vai
    if (E_MUNDO(cena_atual)) { px = mundo_x >> 3; py = mundo_y >> 3; lado = mundo_lado(); } else if (lider != NADA) { px = obj[lider].x >> 8; py = obj[lider].y >> 8; lado = obj[lider].dir; }
    MARCO m = objetos_empresta(); nome_a = (u16 *)m; troca1 = (u8 (*)[256])(m + 1792); troca3 = (u8 (*)[64])(m + 1792 + 2048);
    if (junto) escurece_so();
    SYS_setBank(2, banco_fisico[12]); SYS_setBank(3, banco_fisico[13]);
    if (!junto) { limpa_video(); MARCO guarda_pessoas(obj, FALSE); DMA_clearQueue(); }
    MARCO G = (Guardados *)dmaDataBuffer; Q = (Pronto *)(dmaQueues + COPIAS); nome_b = Q->mapa_b; fila_n = fila_pronta = 0;
    if (junto) memcpy(G, obj, sizeof(Objeto) * MAX_OBJ);
    T = (Tela *)obj; { u8 *o = (u8 *)(T + 1); for (i = 0; i < NF; i++) { fio[i] = (Fio *)o; o += sizeof(Fio) + PILHA_DE(i); } memset(T + 1, 0xA5, o - (u8 *)(T + 1)); }
#ifdef MEDE_MENU
        { ANEL_[0] = 2; { if (junto) liga_cortes(FALSE); SYS_setHIntCallback((VoidCallback *)perfil_hint); VDP_setHInterrupt(1); *(vu16 *)0xC00004 = 0x8A00 | 5; } }
#endif
    no_escuro = 0; breu = 1; menu_aberto = TRUE; botoes = botoes_novos = 0; if (junto) brilho = 0; entra(pedido, x, px, py, lado, junto);
    if (junto)
    {
        while (ESC->nivel) if (!(M8(0xD10) & 15)) { intervalo(); tarefas(); }      // as primeiras voltas das tarefas ja cabem aqui
        tira_cena(); limpa_video(); guarda_pessoas(G, FALSE); DMA_clearQueue(); zera_tudo(G, __builtin_offsetof(Guardados, de3)); if (pedido == 5 || pedido == 3) memset(G->usos + N_LETRA - N_ONDA, 1, N_ONDA);
    }
    { u16 n; retoma_solta(); n = MEM_getLargestFreeBlock(); n = n > 3264 ? 3200 : n > 64 ? n - 64 : 0; L = MEM_alloc(n); if (!L || n < sizeof(Linhas) + 12 * 28) menu_erro(0xE20000UL | n); zera_tudo(L, n & ~1); L->cabem = (n - sizeof(Linhas)) / 12; L->custo = 80; ve1[0] = ve1[1] = ve3[0] = ve3[1] = 0; }
    SYS_setVIntCallback(menu_controle); MARCO clareia(0, 0);
    u8 voltas = 0; limpos = 0;
    while (!fim)
    {
#ifdef MEDE_MENU
        { if (!ANEL_[0]) ANEL_[0] = 2; SYS_setHIntCallback((VoidCallback *)perfil_hint); VDP_setHInterrupt(1); *(vu16 *)0xC00004 = 0x8A00 | (5 + (vtimer & 3)); }
#endif
        no_escuro = !brilho && (M8(0xD10) & 15) && limpos < (breu ? 1 : 2) && ++voltas < 200; if (!no_escuro) voltas = 0;
        if (breu && !brilho && (no_escuro || !(M8(0xD10) & 15))) { if (vtimer != t_quadro) { t_quadro = vtimer; som_quadro(); } }      // tela preta: nada a esperar
        else if (segura && segura_t > 1) { if (vtimer != t_quadro) { t_quadro = vtimer; som_quadro(); } controle_ja(); }      // a pagina nova ainda nao aparece: nada a esperar
        else { if (breu && M8(0xD10) & 15) clareia(M8(0xD10) & 15, 0); { const u16 b = botoes; fecha_sprites(n_spr); if (T->cego) { botoes = b; controle_ja(); T->cego = FALSE; } } t_quadro = vtimer; som_quadro(); if (breu) { breu = 0; M8(0xF2) = M8(0xF3) = 0xFF; VDP_setEnable(TRUE); } }
        menu_t[0] = GET_VCOUNTER; intervalo(); menu_t[1] = GET_VCOUNTER;
        // Botao novo com a tela ainda sendo desenhada: um valor pode mudar e voltar ao que era no meio do desenho, que leu o do meio, e os resumos, iguais aos de antes, nao veem. Quando acalmar, a pagina inteira e conferida uma vez (o que esta certo nao se redesenha).
        if (botoes_novos) { if (falta_desenho() || (u16)((u16)vtimer - L->aperto) < 40) L->confere_em = 8; L->aperto = vtimer; }
        { static u8 um; um = !um; if (!no_escuro && !(segura && (M8(0x67) ? T->agitado > 3 : segura_t > 14) && um && !botoes_novos)) { const u32 q = vtimer; const u16 v = GET_VCOUNTER; u16 foi; tarefas(); foi = GET_VCOUNTER - v; if (GET_VCOUNTER < v) foi += 262; if (vtimer - q > 1 || foi > 85) { T->calmo = 0; if (T->agitado < 99) T->agitado++; } else { T->agitado = 0; if (T->calmo < 9) T->calmo++; } } }      menu_t[2] = GET_VCOUNTER;      // com a pagina nova por desenhar, as tarefas (paradas a espera de botao) rodam um quadro sim, um nao
        { static u16 onde_ja; const u16 o = M8(0x67) << 8 | (M8(0x67) ? 0 : M8(0x54)); if (o != onde_ja) { const u8 aba = !(o >> 8) && !(onde_ja >> 8); onde_ja = o; prende(); segura_t = 0; segura_n = aba ? 14 : 8; } }      // trocou de aba ou de pagina: as tarefas ainda levam estes quadros para escrever tudo
        if (breu && !no_escuro) continue;       // a primeira pagina ainda esta sendo escrita
        if (!segura && !(no_escuro && falta_desenho())) sobe_gente(no_escuro || !brilho);
        if (vtimer != t_quadro) menu_atrasos++;
        sprites();
        menu_t[3] = GET_VCOUNTER; folga = segura && (M8(0x67) ? segura_t >= segura_n && paradas > 1 : segura_t >= segura_n || T->calmo > 1) ? 5 : 0; folga_som = 0; desenha(); if (segura) segura_t += (u8)(vtimer - t_quadro); if (segura && ((++segura_t > segura_n && !falta_desenho()) || segura_t > 150 || divisao() || com_meia) && (GET_VCOUNTER < 120 || GET_VCOUNTER > 224 || segura_t > 150)) { solta_pagina(); sobe_gente(TRUE); sprites(); } if (seta_falta && !segura && !falta_desenho()) { seta_falta = FALSE; sobe_seta(t_obj); } fecha_grupo(); menu_t[11] = GET_VCOUNTER;
        if (falta_desenho() || fila_n > na_fila_gente) limpos = 0; else if (limpos < 9) limpos++;
    }
    SYS_setVIntCallback(NULL); menu_livre = MEM_getLargestFreeBlock(); { u16 k; for (i = 0; i < NF; i++) { const u8 *p = (u8 *)fio[i]->pilha; for (k = 0; k < PILHA_DE(i) && p[k] == 0xA5; k++); if (!i && PILHA_1 - k > menu_pilha_max) menu_pilha_max = PILHA_1 - k; } }
    MEM_free(L); fila_n = fila_pronta = 0; clareia(0, 0); VDP_setSpriteFull(0, -64, -64, 0, 0, 0); fecha_sprites(0);
    { extern u8 fita_on __attribute__((weak)); if (volta && &fita_on) fita_on = TRUE; }              // no mapa do mundo a cena de antes nao manda mais na tela: o banco dela ja nao esta a vista, e um desenho pendente dela derrubava o jogo aqui (244 -> 498). A cena seguinte desliga (main.c)
    menu_aberto = FALSE;                    // so depois do ultimo quadro: com ele falso, a rolagem do cenario ja mexe na memoria dela, que ate aqui esta com o menu (travava ao fechar)
    VDP_setHInterrupt(0); VDP_setEnable(FALSE);
    sai(); guarda_pessoas(obj, TRUE);
    objetos_devolve();
    cortes_volta(); VDP_setHilightShadow(TRUE);
    VDP_setPlaneSize(64, 32, FALSE);
    if (volta)                              // o mapa do mundo poe o dele de volta (os cortes ficam desligados, como estavam)
    {
        volta(); clareia(0, 0);
        if (volta == nada_) { quadros_jogo = 0; return; }              // arquivos e jogo novo: quem chamou poe a tela seguinte
        VDP_setEnable(TRUE);
        for (i = 0; i < 3; i++) passo();
        clareia(15, 1);
        while (clareando()) passo();
        quadros_jogo = 0;
        return;
    }
    quadros_jogo = 0;                       // o tempo do menu nao conta como quadro atrasado
    abre_cena(cena->bancos);
    if (difere_grupo(era_grupo)) roteiros_refaz_grupo();
    carrega_cenario(); clareia(0, 0);
    VDP_setEnable(TRUE);
    liga_cortes(TRUE);
    for (i = 0; i < 3; i++) { som_quadro(); quadro(); }
    clareia(15, 1);
    while (clareando()) { som_quadro(); quadro(); }
    quadros_jogo = 0;
}
static void nada_(void) { fecha_quadro(); }
u8 menu_carrega(void)                       // a tela dos arquivos, ao ligar: TRUE = um arquivo foi aberto (destino diz onde o jogo continua); FALSE = jogo novo
{
    memset(mem, 0, 512); memset(mem + 0x406, 0, 0x33); mem[0x61] = 2; memset(item_num, 0, 256); memset(item_qtd, 0, 256); memset(grupo, NADA, 3); memset(reserva, NADA, 6); ouro = 0; config_ja = FALSE; memset(cursor_arq, 0, 10); destino.cena = 0xFFFF; recomeca = FALSE;
    menu_abre(0, 0, nada_, nada_); recomeca = FALSE;
    return destino.cena != 0xFFFF;
}
void menu_jogo_com(void (*passo)(void), void (*volta)(void)) { menu_abre(1, 0, passo, volta); }     // passo e volta = o quadro e a volta de quem chamou (o mapa do mundo); NULL = o campo
void menu_jogo(void) { menu_abre(1, 0, NULL, NULL); }
void troca_grupo_com(void (*passo)(void), void (*volta)(void)) { menu_abre(5, 0, passo, volta); }        // o botao da troca, no mapa do mundo
void troca_grupo(void) { menu_abre(5, 0, NULL, NULL); }                                           // C8 00
void menu_salva(void) { menu_abre(6, 0, NULL, NULL); }                                            // C8 40
void da_nome(u8 heroi) { menu_abre(3, heroi, NULL, NULL); }                                          // C8 C0+heroi
void jogo_novo(void)                        // o modo de luta e o nome do Crono: a mesma tela, na primeira vez (o byte 299F da configuracao diz se ja houve uma)
{
    memset(config, 0, sizeof(config)); config_ja = FALSE; modo_espera = 1; memset(grupo_arq, 0x80, 9); memset(resto_arq, 0, 7);
    menu_abre(3, 0, nada_, nada_); objetos_solta();
}
void loja_jogo(u8 n) { menu_abre(2, n, NULL, NULL); }                                             // C8 80+n

static u8 cat_de(u8 id) { return id < 0x5B ? 0 : id < 0x7C ? 2 : id < 0x95 ? 1 : id < 0xBC ? 3 : 4; }           // arma, elmo, armadura, acessorio, outros (C2:8881)
void equipa(u8 h, u8 id)                    // D5: o roteiro troca o equipamento (C2:8D8F). 0 tira tudo; a Ayla (5) fica com o punho dela
{
    static const u8 SLOT[4] = {2, 0, 1, 3}, nada[4] = {0x5A, 0x7B, 0, 0x94};      // pela ordem da ficha: elmo, armadura, arma e acessorio
    u8 e, velho;
    if (!id) { for (e = 0; e < 4; e++) if (e != 2 || h != 5) FICHA(h, F_EQUIPO + e) = nada[e]; ficha_refaz(h); ficha_poe16(h, F_HP, ficha16(h, F_HPT)); return; }
    if (cat_de(id) > 3) return;
    e = SLOT[cat_de(id)]; velho = FICHA(h, F_EQUIPO + e);
    ganha_item(velho); FICHA(h, F_EQUIPO + e) = id; perde_item(id); ficha_refaz(h); ficha_poe16(h, F_HP, ficha16(h, F_HPT));
}

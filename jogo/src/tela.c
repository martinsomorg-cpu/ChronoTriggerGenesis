// Imagem: cortes no meio da tela, cores, brilho, cenario e o relogio do jogo.
#include "jogo.h"
static u8 cor_deve;                          // alguem pediu cores novas neste quadro (aplica_brilho)
__attribute__((used, externally_visible)) vu8 conta_pal;       // boot/sega.s: console de 50 Hz: conta de 5 a 1; 0 = 60 Hz (main.c, ao ligar)
#include "regras.h"
#include "golpe.h"
#include "janelas_dados.h"

vu16 atrasos, pior_linha, carga_ultima;                   // medicao: se um quadro atrasar, o jogo so engasga e conta
vu32 quadros_jogo;
__attribute__((used, externally_visible)) vu8 conta_pal;       // boot/sega.s: console de 50 Hz: conta de 5 a 1; 0 = 60 Hz (main.c, ao ligar)
u8 cena_na_sombra;                          // o cenario da luta esta quase todo na sombra do video (golpe.c conta)
bool sombra_ligada(void);
static u8 luz_video, luz_cheia;                       // clarao forte: a sombra do video sai, senao o que esta nela fica cinza em vez de branco
u16 cor_mat(u16 c, u8 modo, u8 mask, u8 k);
u16 paleta[64];                             // cores da cena
static u16 pal_tela[64];                    // as mesmas, com o brilho do momento
u8 brilho, estado;
u8 cedo_luta;                               // golpe com camada 3 na tela (camada3.c): a copia pode comecar na faixa preta de baixo
u8 copia_cedo;                              // usado pela fita, que copia muita coisa por quadro
static u8 alvo, ritmo, conta_brilho, cores_novas;
u16 botoes, botoes_novos, botoes_desde;

// ------------------------------------------------------------------ cortes da tela
// Como no original: a imagem acaba na linha 211 e a caixa de dialogo aparece em qualquer linha, com paleta propria.
// Interrupcoes por quadro: linhas 2 e 5 (so preparam), comeco da caixa, fim da caixa, fim da imagem.
#define FIM_IMAGEM 211
#define cor_de_caixa(p) ((u32)(p) - (u32)pal_janela < 8 * 512 * 2)     // aponta para as cores da caixa, em qualquer estilo?
const u16 *pal_corte = pal_janela + 240;      // as cores da caixa, no brilho da tela
vu16 caixa_on, caixa_off;            // linhas pedidas pelo jogo (0 = sem caixa)
vu16 caixa2_on, caixa2_off;          // segunda faixa, mais abaixo (a batalha usa: quadro de cima e caixa de baixo ao mesmo tempo)
static u16 corte_on, corte_off, corte2_on, corte2_off;
static vu8 corte_fase, cortes_ligados;
static const u8 *cortina_agora;             // cortina.c: a largura da parte preta, de 4 em 4 linhas
#define F_CORTINA 20
static u16 fundo_reg;                       // endereco do mapa do fundo, como o registrador do video quer

static void cores_direto(const u16 *c)      // 16 cores na paleta 3, o mais rapido possivel
{
    vu32 *d = (vu32 *)0xC00000;
    const u32 *p = (const u32 *)c;
    *(vu32 *)0xC00004 = 0xC0600000;
    *d = *p++; *d = *p++; *d = *p++; *d = *p++; *d = *p++; *d = *p++; *d = *p++; *d = *p;
}
#define TELA(liga)   *(vu16 *)0xC00004 = (liga) ? 0x8174 : 0x8134
#define FUNDO_PRETO  *(vu16 *)0xC00004 = 0x8720      // abaixo da imagem o SNES e sempre preto: a cor 0 da paleta 2, que nunca e outra coisa (a cor de fundo da cena, a 0, pode ser: ceu da 493)
#define JANELA(liga) *(vu16 *)0xC00004 = (liga) ? 0x9280 : 0x9200
#define CONTA(n)     *(vu16 *)0xC00004 = 0x8A00 | (u8)(n)      // so 8 bits: um numero negativo viraria meia ordem de endereco, e a copia seguinte, sem tamanho, apagaria a memoria de video
#ifdef PERFIL                               // medicao de desenvolvimento: a cada 4 linhas de TV anota onde o programa esta (make com -DPERFIL)
__attribute__((used, externally_visible)) u16 *perfil;   // usa a memoria da fita, livre fora dela
vu16 perfil_on;
void *fita_memoria(void);                           // contagem por pedaco de 64 bytes do programa
#ifdef MEDE_MENU
#define PERFIL_PASSO "5"          // na medida do menu: os bancos de codigo dele passam de 1 MB
#else
#define PERFIL_PASSO "4"
#endif
void perfil_hint(void);
// anel de 44 amostras (endereco / 16) no fim da memoria dos golpes: so na luta; quem mede le a cada quadro
__asm__(".globl perfil_hint\nperfil_hint:\n movem.l %d0/%a0,-(%sp)\n move.l 10(%sp),%d0\n lsr.l #" PERFIL_PASSO ",%d0\n move.l perfil,%a0\n adda.w (%a0),%a0\n move.w %d0,(%a0)\n move.l perfil,%a0\n addq.w #2,(%a0)\n cmpi.w #90,(%a0)\n bcs 1f\n move.w #2,(%a0)\n1: movem.l (%sp)+,%d0/%a0\n rte");
#endif

// Troca as 16 cores da paleta 3 entre a linha atual e a outra, so nos intervalos entre linhas.
// Fora deles o Mega Drive de verdade (e o BlastEm) pinta pontinhos coloridos na tela a cada cor escrita.
#ifndef FIM_DA_LINHA
#define FIM_DA_LINHA 0x88      // contador horizontal em que comeca a troca (medido no BlastEm)
#endif
static void NO_INLINE troca_cores(const u16 *cores, u32 janela, u16 tela)     // janela: dois registradores (janela e mapa do fundo)
{
    asm volatile(
        "lea 0xC00004,%%a1\n lea 0xC00000,%%a0\n lea 0xC00009,%%a2\n"
        "move.w #0x8134,%%d0\n move.l #0xC0600000,%%d1\n movem.l (%0)+,%%d2-%%d5\n moveq #%c3,%%d6\n"
        "1: cmp.b (%%a2),%%d6\n bls.s 1b\n"
        "2: cmp.b (%%a2),%%d6\n bhi.s 2b\n"
        "move.w %%d0,(%%a1)\n move.l %%d1,(%%a1)\n"
        "move.l %%d2,(%%a0)\n move.l %%d3,(%%a0)\n move.l %%d4,(%%a0)\n move.l %%d5,(%%a0)\n"
        "move.l %1,(%%a1)\n move.l #0xC0700000,(%%a1)\n movem.l (%0),%%d2-%%d5\n"
        "3: cmp.b (%%a2),%%d6\n bls.s 3b\n"
        "4: cmp.b (%%a2),%%d6\n bhi.s 4b\n"
        "move.l %%d2,(%%a0)\n move.l %%d3,(%%a0)\n move.l %%d4,(%%a0)\n move.l %%d5,(%%a0)\n"
        "move.w %2,(%%a1)\n"
        : "+a"(cores) : "r"(janela), "r"(tela), "i"(FIM_DA_LINHA - 256) : "d0", "d1", "d2", "d3", "d4", "d5", "d6", "a0", "a1", "a2", "cc", "memory");
}

static void apaga_no_fim_da_linha(void)
{
    vu8 *h = (vu8 *)0xC00009;
    while (*h >= FIM_DA_LINHA);
    while (*h < FIM_DA_LINHA);
    TELA(FALSE); FUNDO_PRETO;
}

// Arco-iris do sapo gigante: abaixo do quadro de batalha, as cores 1 a 3 da paleta 3 mudam a cada PASSO_ARCO linhas, no fim da linha.
static const u16 (*arco_novo)[3], (*arco)[3], *arco_agora;
static u16 arco_vermelho;
static u8 arco_fase, arco_falta, arco_vez, arco_dois;

void poe_arco(const u16 (*tabela)[3], u16 vermelho) { arco_novo = tabela; arco_vermelho = vermelho; if (tabela) arco_dois = 0; }
void poe_arco_luta(const u16 (*tabela)[3], u16 vermelho) { arco_novo = tabela; arco_vermelho = vermelho; if (tabela) arco_dois = 1; }     // na luta: so as cores 62 (a clara) e 63 (a do meio), as duas em toda troca

// So cabem duas cores por linha sem deixar pontinho na borda (medido no BlastEm): as tres se revezam, duas a cada vez.
static void NO_INLINE troca_arco(void)
{
    static const u32 onde[4] = {0xC0620000, 0xC0640000, 0xC0660000, 0xC0620000};
    u32 a, b;
    u16 c, d;
    if (arco_dois) { a = 0xC07C0000; b = 0xC07E0000; c = arco_agora[1]; d = arco_agora[0]; }
    else if (arco_vez == 0) { a = onde[0]; b = onde[1]; c = arco_agora[0]; d = arco_agora[1]; arco_vez = 1; }
    else if (arco_vez == 1) { a = onde[2]; b = onde[3]; c = arco_agora[2]; d = arco_agora[0]; arco_vez = 2; }
    else { a = onde[1]; b = onde[2]; c = arco_agora[1]; d = arco_agora[2]; arco_vez = 0; }
    asm volatile(
        "lea 0xC00004,%%a1\n lea 0xC00000,%%a0\n moveq #%c4,%%d6\n move.l %0,(%%a1)\n"
        "1: cmp.b 5(%%a1),%%d6\n bls.s 1b\n"
        "2: cmp.b 5(%%a1),%%d6\n bhi.s 2b\n"
        "nop\n nop\n move.w %1,(%%a0)\n move.l %2,(%%a1)\n move.w %3,(%%a0)\n"
        : : "d"(a), "d"(c), "d"(b), "d"(d), "i"(FIM_DA_LINHA - 256) : "d6", "a0", "a1", "cc", "memory");
}

static void passa_arco(void)
{
    arco_agora += PASSO_ARCO * 3; arco_fase += PASSO_ARCO;
    if (arco_fase >= 96) { arco_fase -= 96; arco_agora -= 96 * 3; }
}

// O chip so aceita a conta seguinte com uma interrupcao de antecedencia: antes da caixa ha duas so para isso, a um e a dois tercos do caminho. Elas eram nas linhas 1 e 3, e um
// atraso de 1 linha ali (o som espera o Z80 com as interrupcoes presas; uma copia que passou do intervalo) punha a caixa no alto e o resto preto por 1 quadro. Com a caixa embaixo sao 42 linhas de folga.
#define TERCO(on) ((u16)((on) - 5) * 86 >> 8)
// Num clarao forte a sombra do video sai e a caixa troca de tabela; o video so muda quando o quadro e copiado. Numa cena lenta a tabela chegava antes e a caixa piscava clara e escura (473)
static const u16 *pal_vai;
static void cores_da_caixa(void)
{
    const u16 *p = pal_corte;
    if (cor_de_caixa(p)) p = pal_cx + ((p - pal_janela) & 255) + (luz_video ? 256 : 0);
    pal_vai = p;
}
// O corte do fim da imagem chega 2 linhas antes e espera a hora certa. Em cima da hora, um atraso de 1 linha (o som com as interrupcoes presas) deixava aparecer uma linha do cenario na faixa preta
// por 1 quadro: 21 vezes em 1.050 quadros da luta da 125 [CERTO: medido em 29/12/2026, relato da comunidade]. Sem janela ja era assim (prepara_corte)
#define ATE_FIM(de) ((de) < FIM_IMAGEM - 2 ? FIM_IMAGEM - 2 - (de) : 0)
#define ESPERA_FIM() { while (*(vu8 *)0xC00008 < FIM_IMAGEM - 2); apaga_no_fim_da_linha(); }
HINTERRUPT_CALLBACK corte_linha(void)
{
    asm volatile("ori.w #0x0700,%sr");          // o fim do quadro espera esta acabar: se ele a interrompe, o SGDK nao tira a vez da tarefa das regras e a cena perde um quadro inteiro (medido)
    if (corte_fase == 4 && arco && arco_falta)      // primeiro o caso que se repete muito
    {
        if (!--arco_falta) CONTA(255); else if (arco_falta == 1) CONTA(PASSO_ARCO - 3);      // o ultimo pedaco tambem chega 2 linhas antes (ESPERA_FIM)
        troca_arco();
        passa_arco();
        return;
    }
    if (corte_fase >= F_CORTINA)            // nas linhas 3, 7, 11... ate a 207; a imagem acaba no mesmo lugar de sempre
    {
        *(vu16 *)0xC00004 = 0x9100 | cortina_agora[corte_fase - F_CORTINA + 1];
        if (++corte_fase == F_CORTINA + 52) { corte_fase = 9; while (*(vu8 *)0xC00008 < FIM_IMAGEM - 2); apaga_no_fim_da_linha(); CONTA(255); }
        return;
    }
    if ((corte_fase && !corte_on) || (corte_fase >= 5 && !corte2_on)) { CONTA(255); return; }      // sem janela nao ha corte: uma interrupcao a mais, em quadro atrasado, nao faz nada
    switch (corte_fase++)
    {
        case 0:
            if (corte_on) CONTA(corte_on - 5 - 2 * TERCO(corte_on));
            else { while (*(vu8 *)0xC00008 < FIM_IMAGEM - 2); apaga_no_fim_da_linha(); CONTA(255); }
            break;
        case 1:
            {                               // a copia de uma carga pesada entrou na imagem e segurou as primeiras interrupcoes: o atraso sai do tamanho da caixa, e o fim dela e o da imagem ficam no lugar.
                const u8 b = corte_off - corte_on - 1, l = *(vu8 *)0xC00008; const s16 d = l - 2 * TERCO(corte_on) - 1;       // Sem isto a corrente toda ia d linhas para baixo e a faixa preta mostrava o cenario por 1 quadro
                CONTA(l < 200 && d > 2 ? (d < b ? b - d : 0) : b);                                                          // [CERTO: medido em 29/12/2026, magia da luta da 125: 24 e 40 linhas]
            }
            cores_da_caixa();
            break;
        case 2:
            troca_cores(pal_vai, 0x92808400 | VAZIO >> 13, 0x8174);
            if (corte2_on) { CONTA(corte2_on - corte_off - 1); corte_fase = 5; break; }    // segunda faixa: fases 5 a 8 (a 3 fica como era: o tempo dela acerta o arco)
            CONTA(arco ? PASSO_ARCO - 1 : corte_off < FIM_IMAGEM ? ATE_FIM(corte_off) : 255);
            break;
        case 3:
            if (arco && arco_dois) { pal_tela[62] = arco_agora[1]; pal_tela[63] = arco_agora[0]; }
            else if (arco) { pal_tela[49] = arco_agora[0]; pal_tela[50] = arco_agora[1]; pal_tela[51] = arco_agora[2]; }
            troca_cores(&pal_tela[48], 0x92008400 | fundo_reg, corte_off < FIM_IMAGEM ? 0x8174 : 0x8134); if (corte_off >= FIM_IMAGEM) FUNDO_PRETO;
            if (arco) { if (arco_falta == 1) CONTA(PASSO_ARCO - 3); passa_arco(); } else CONTA(255);
            break;
        case 4:
            ESPERA_FIM();
            break;
        case 5:                             // fecha a primeira faixa e conta ate a segunda
            troca_cores(&pal_tela[48], 0x92008400 | fundo_reg, 0x8174);
            CONTA(corte2_off - corte2_on - 1);
            break;
        case 6:
            troca_cores(pal_vai, 0x92808400 | VAZIO >> 13, 0x8174);
            CONTA(corte2_off < FIM_IMAGEM ? ATE_FIM(corte2_off) : 255);
            break;
        case 7:
            troca_cores(&pal_tela[48], 0x92008400 | fundo_reg, corte2_off < FIM_IMAGEM ? 0x8174 : 0x8134); if (corte2_off >= FIM_IMAGEM) FUNDO_PRETO;
            CONTA(255);
            break;
        case 8:
            ESPERA_FIM();
            break;
    }
}

static vu8 fechando;
static u8 posta_on, posta_off, posta2_on, posta2_off;      // a caixa que combina com os sprites que estao na tela
static void prepara_corte(void)             // dentro do apagamento: ate a linha 0, cada linha recarrega o contador
{
    // A caixa muda junto com os sprites (a mascara que esconde a gente atras dela e as letras): numa cena lenta o jogo mudava a caixa no meio do quadro e as cabecas apareciam por cima dela por 1 ou 2 quadros
    if (fechando || !caixa_on) { posta_on = caixa_on; posta_off = caixa_off; posta2_on = caixa2_on; posta2_off = caixa2_off; }
    corte_on = posta_on; corte_off = posta_off; corte_fase = 0;
    arco = corte_on && corte_off < FIM_IMAGEM ? arco_novo : 0;
    corte2_on = corte_on && !arco && posta2_on > corte_off + 2 ? posta2_on : 0; corte2_off = posta2_off;
    if (arco)
    {
        arco_fase = (u16)(corte_off + PASSO_ARCO / 2 + 96 - arco_vermelho) % 96;
        arco_agora = arco[arco_fase]; arco_vez = 0;
        arco_falta = (FIM_IMAGEM + 1 - corte_off) / PASSO_ARCO - 1;
    }
    CONTA(corte_on ? TERCO(corte_on) : FIM_IMAGEM - 3);         // sem caixa, uma linha antes: um atraso de 1 linha (o som com as interrupcoes presas) mostrava 1 linha a mais do cenario na faixa preta de baixo, por 1 quadro
}

vu8 sinal_manda; static void copia_no_sinal(void);       // a imagem que espera vai no proprio sinal da TV (mais abaixo, junto de copia_ja)
static void corte_quadro(void)              // no comeco de cada apagamento vertical
{
#ifdef PERFIL
    if (!cortes_ligados && perfil_on) { extern void *objetos_memoria_golpe(void); perfil = (u16 *)objetos_memoria_golpe() + 1488; if (perfil_on == 1) { perfil_on = 2; perfil[0] = 2; } SYS_setHIntCallback((VoidCallback *)perfil_hint); VDP_setHInterrupt(1); *(vu16 *)0xC00004 = 0x8A00 | (5 + (vtimer & 3)); }            // cena sem cortes tambem se mede
#endif
    if (!cortes_ligados && sinal_manda) copia_no_sinal();
    menu_toque();                           // quadro atrasado: o toque dado nele tambem conta (o SNES le o controle em todo quadro). Sem isto, numa cena a meia velocidade um toque de 1 quadro podia cair sempre no quadro pulado (Lucca na 129)
    if (!cortes_ligados) return;
    JANELA(FALSE);
    *(vu16 *)0xC00004 = 0x8400 | fundo_reg; *(vu16 *)0xC00004 = 0x8700; *(vu16 *)0xC00004 = luz_video ? 0x8C00 : 0x8C08;
    cortina_agora = cortina_tab; *(vu16 *)0xC00004 = 0x9100 | (cortina_agora ? *cortina_agora : 0);
    if (cortina_agora) { corte_on = corte2_on = 0; corte_fase = F_CORTINA; CONTA(3); TELA(TRUE); if (sinal_manda) copia_no_sinal(); return; }
    if (corte_on && corte_fase < 4) cores_direto(&pal_tela[48]);     // so se algum corte se perdeu
    prepara_corte();
    TELA(TRUE);
    if (sinal_manda) copia_no_sinal();
#ifdef PERFIL
    if (perfil_on) { extern u32 menu_texto[]; perfil = (u16 *)menu_texto; if (perfil_on == 1) { perfil_on = 2; perfil[0] = 2; } SYS_setHIntCallback((VoidCallback *)perfil_hint); VDP_setHInterrupt(1); *(vu16 *)0xC00004 = 0x8A00 | (5 + (vtimer & 3)); }
#endif
}

void cortes_volta(void) { SYS_setHIntCallback(corte_linha); SYS_setVIntCallback(corte_quadro); }

void liga_cortes(u8 liga)
{
    cortes_ligados = liga;
    corte_fase = 9;
    VDP_setAutoInc(2);                      // a troca de cores no meio da tela conta com isso
    VDP_setHInterrupt(liga);
    if (!liga && fundo_reg) { JANELA(FALSE); *(vu16 *)0xC00004 = 0x8400 | fundo_reg; }      // desligado com o feixe no meio da caixa de fala, o fundo e a janela ficavam nos enderecos dela: o mapa-mundi saia embaralhado
}

// ------------------------------------------------------------------ brilho (0 a 15, como no SNES)
static const u8 degraus[16][8] = {          // o nivel do Mega Drive mais perto de cor x brilho / 15 (os degraus dele nao sao iguais)
    {0,0,0,0,0,0,0,0},
    {0,0,0,0,0,0,0,0},
    {0,0,0,0,0,0,1,1},
    {0,0,0,0,1,1,1,1},
    {0,0,0,1,1,1,1,1},
    {0,0,1,1,1,1,2,2},
    {0,0,1,1,1,2,2,2},
    {0,0,1,1,2,2,2,3},
    {0,1,1,1,2,2,3,4},
    {0,1,1,2,2,3,3,4},
    {0,1,1,2,2,3,4,5},
    {0,1,1,2,3,3,4,5},
    {0,1,2,2,3,4,5,6},
    {0,1,2,3,3,4,5,6},
    {0,1,2,3,4,5,6,7},
    {0,1,2,3,4,5,6,7},};

// Luz que treme com a tela ja abaixo do cheio (as tochas do rei na 206: 13, 10, 13): no SNES muda 15%. O tom escuro do Mega perderia um degrau inteiro (40%) e o piso piscava: ele fica; o claro treme como la.
static u8 luz_base;
static void luz_escolhe(void) { if (brilho >= luz_base || luz_base == 15 || luz_base - brilho > 3 || brilho < 9 || ritmo < 3) luz_base = brilho; }
static const u8 *luz_le(u8 *t) { u8 i; if (luz_base == brilho) return degraus[brilho]; for (i = 0; i < 8; i++) t[i] = degraus[i < 4 ? luz_base : brilho][i]; return t; }

// F1: cor somada (ou tirada) a tela toda, como o COLDATA do SNES: bits 7-5 = azul, verde, vermelho; 4-0 = quanto (C0:3D07, passo em C0:1F5A) [CERTO]
static u8 tinta_firme, tinta_vale;      // tinta_vale: a mesma, no brilho da tela (no SNES o brilho vale para a cor ja somada: tela apagada nao tem clarao)
static u8 tinta, tinta_alvo, tinta_ritmo, tinta_conta, tinta_tira, tinta_fundo;      // tinta_tira: 1 = tira; 2 = dobra a cor do cenario; 4 = so o cenario (golpe cuja conta de cores nao pega os bonecos). tinta_fundo: a cor 0 tambem leva a tinta (no SNES o preto dela e desenho, nao o fundo vazio)
#define DOBRA (tinta_tira & 2)

// 2E 4X/5X: as cores do cenario (ou dos personagens) clareiam (4) ou escurecem (5) aos poucos, cada canal fora da mascara (bits: 1 vermelho,
// 2 verde, 4 azul). SNES (C0:4A4E, vaga em $0520): cor * k / 256 (5) ou cor + (31 - cor) * k / 256 (4); k anda 8 a cada 'vel' quadros
// do comeco ao alvo e para quando falta 8 ou menos; a ultima cor fica [CERTO: medido na 122, a Marle sumindo, out/cor2e.npz]
u8 treme_x, treme_y;                        // tremor do cenario (golpe.c)
u8 mat_degrau = 8;                          // quanto k anda por vez (os golpes tambem usam 16)
// Cada comando ocupa um registro, como no SNES: varios andam ao mesmo tempo, cada um nas cores dele, e cada cor segue o ultimo que a pegou.
#define MATS 7
static struct { u8 modo, mask, k, alvo, vel, conta; u16 resto; } mat[MATS];      // resto: onde, em cena->rola->tintas, esta o que sobra de cada cor (0 = nada)
static u8 mat_de[34], mat_usa;              // registro + 1 de cada cor do cenario e, no fim, os da paleta 2 (gente da cena: 0 a 4 do SNES) e da 3 (grupo: 5 a 7); 0 = nenhum; bit r de mat_usa: alguma cor do cenario segue o registro r

// A mascara, como no SNES (FD:PalAnim_Apply*Level): no 4 (clareia) diz quais canais clareiam, no 5 (escurece) quais ficam como estao;
// 0 = todos mudam, 7 vale 6. As contas saem de tabela: a divisao de 32 bits atrasava o quadro a cada passo (medido)
static const u8 de3[8] = {0, 4, 8, 13, 17, 22, 26, 31};     // v * 31 / 7
static const u8 a3[32] = {0,0,0,1,1,1,1,2,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,5,6,6,6,6,7,7,7};      // (v * 7 + 15) / 31
static u8 mat_tab[8], mat_tm = 0xFF, mat_tk;    // o canal de 0 a 7 depois da conta, vezes 2
static __attribute__((noinline)) bool mat_conta_tab(u8 modo, u8 k)    // TRUE = a tabela mudou
{
    u8 j, mudou = modo != mat_tm;
    if (!mudou && k == mat_tk) return FALSE;
    mat_tm = modo; mat_tk = k;
    for (j = 0; j < 8; j++)
    {
        const u16 v = de3[j]; const u8 n = a3[modo == 5 ? (u16)(v * k) >> 8 : v + ((u16)((31 - v) * k) >> 8)] << 1;
        if (n != mat_tab[j]) { mat_tab[j] = n; mudou = TRUE; }
    }
    return mudou;
}
static u8 mat_fica(u8 modo, u8 mask)        // que canais nao mudam
{
    if (mask == 7) mask = 6;
    return modo != 5 && mask ? mask ^ 7 : mask;
}
u16 cor_mat(u16 c, u8 modo, u8 mask, u8 k)  // uma cor do Mega Drive (3 bits por canal)
{
    mat_conta_tab(modo, k); mask = mat_fica(modo, mask);
    if (!(mask & 1)) c = (c & 0xFFF0) | mat_tab[c >> 1 & 7];
    if (!(mask & 2)) c = (c & 0xFF0F) | mat_tab[c >> 5 & 7] << 4;
    if (!(mask & 4)) c = (c & 0xF0FF) | mat_tab[c >> 9 & 7] << 8;
    return c;
}

static void mat_conta_usa(void) { u8 i; mat_usa = 0; for (i = 0; i < 32; i++) mat_usa |= 1 << mat_de[i]; }
void cor_parte(u8 m, u32 quais, u8 gente, u8 ka, u8 v, u16 resto)      // quais: bit i = cor i do cenario; gente: 1 = a da cena, 2 = o grupo
{
    u8 i, r;
    if (m >> 4 == 4 && !resto) for (i = 0; i < 32; i++)      // clarear uma cor so (o entalhe que pulsa, 347 e 456 a 459) nao tira do escuro a mistura: no SNES sao cores separadas
    {
        r = mat_de[i];
        if (r && mat[r - 1].modo == 5 && mat[r - 1].resto && (mat[r - 1].k < 0xF0 || mat[r - 1].vel)) quais &= ~(1UL << i);
    }
    if (!quais && !gente) return;
    for (i = 0; i < 32; i++) if (quais >> i & 1) mat_de[i] = 0;
    for (i = 0; i < 2; i++) if (gente >> i & 1) mat_de[32 + i] = 0;
    mat_conta_usa();
    for (r = 1; r < MATS && (mat_usa >> r & 1 || mat_de[32] == r || mat_de[33] == r); r++);
    mat[r - 1].modo = m >> 4; mat[r - 1].mask = m & 7; mat[r - 1].k = (ka >> 4) * 0x11; mat[r - 1].alvo = (ka & 15) * 0x11; mat[r - 1].vel = v; mat[r - 1].conta = 1; mat[r - 1].resto = resto;
    if (m >> 4 == 4 && !ka) { mat[r - 1].vel = 0; r = 0; }      // clarear 0 de 0 a 0: volta ao que era
    for (i = 0; i < 32; i++) if (quais >> i & 1) mat_de[i] = r;
    for (i = 0; i < 2; i++) if (gente >> i & 1) mat_de[32 + i] = r;
    mat_conta_usa(); aplica_brilho();
}
void cor_tela(u8 m, u8 de, u8 n, u8 ka, u8 v) { const u16 fim = de + n; cor_parte(m, de < 0x80 ? 0xFFFFFFFF : 0, (de <= 0x80 && fim > 0x8E) | (de <= 0xD0 && fim > 0xDE) << 1, ka, v, 0); }       // 2E m de n ka v

void cor_limpa(void) { memset(mat_de, 0, sizeof(mat_de)); memset(mat, 0, sizeof(mat)); mat_usa = 1; pinta_tela(0, 0); tinta_tira = tinta_fundo = 0; }     // na troca de cena, antes dos roteiros: o que eles pedem ao abrir (2E 5x na 172 e na 347) vale desde a primeira imagem. A cor somada a tela tambem volta a zero (C0:0BA0): a luz acesa numa cena passava para a seguinte

// A magia com a camada 3 tira a nevoa da cena, e ela volta quando a magia acaba (no SNES a camada 3 e uma so). As 64 cores sem ela: seca_cN, do converter.py
static const u16 *crono_base(void) { u16 i; for (i = 0; i < N_TINGIDAS; i++) if (tingidas[i].cena == cena->numero) return tingidas[i].pal; return pal_crono; }
static u8 seca;                             // 0 = com nevoa; 1 a 24 = saindo; 24 = fora; 25 a 48 = voltando
static const u16 *tab_seca(void) { const u8 *q = cena && cena->rola ? cena->rola->claro : NULL; return q && *q != 255 && *q & 0x80 ? (const u16 *)q : NULL; }
static u8 seca_grau(u8 v, u16 modo) { v = (v > 24 ? 48 - v : v) / 6; return modo & 0x4000 ? (v > 1 ? 4 : 0) : v; }
static bool sem_sombra(void) { const u16 *q; return seca && (q = tab_seca()) && *q & 0x4000 && seca_grau(seca, *q) == 4; }
static u16 seca_cor(u16 a, u16 b, u8 g)     // de a para b, g quartos
{
    u16 r = 0; u8 k;
    if (g == 4) return b & 0xEEE;
    if (!g) return a;
    for (k = 1; k < 12; k += 4) { const s8 x = a >> k & 7, y = b >> k & 7; r |= (x + (((y - x) * g + 2) >> 2)) << k; }
    return r;
}
static void atualiza_seca(void)
{
    extern bool c3_ativa(void); const u16 *q, *velha, *cr; u8 i, a, d; const bool luta = em_batalha && c3_ativa();
    if (!seca && !luta) return;
    if (!(q = tab_seca())) { seca = 0; return; }
    a = seca_grau(seca, *q);
    if (luta) { if (seca > 24) seca = 48 - seca; if (seca < 24) seca++; } else if (++seca > 47) seca = 0;
    d = seca_grau(seca, *q); if (a == d) return;
    cr = crono_base();
    for (i = 0; i < 62; i++)                // so troca a cor que ainda e a que ela deixou: as que o roteiro ou o golpe mudaram ficam
    {
        if ((i && !(i & 15)) || q[i] & 1) continue;
        velha = i < 32 ? &cena->pal[i] : i < 48 ? &cena->pal_gente[i & 15] : NULL; u16 v = velha ? *velha : cr[i & 15];
        if (paleta[i] == seca_cor(v, q[i], a)) paleta[i] = seca_cor(v, q[i], d);
    }
    aplica_brilho();
}
static bool clarao(void)                    // um 2E 4x forte no cenario, e a cena tem a tabela dele (converter.py)
{
    u8 r;
    if (em_batalha || menu_aberto || !cena || !cena->rola || !cena->rola->claro || tab_seca()) return FALSE;
    for (r = 0; r < MATS; r++) if (mat_usa >> (r + 1) & 1 && mat[r].modo == 4 && mat[r].k >= 24) return TRUE;
    return FALSE;
}
static void atualiza_mat(void)
{
    extern vu16 atrasos; static u8 antes; s16 d; u8 r, n = (u8)atrasos - antes; bool mudou = FALSE;
    antes += n; if (!em_batalha || n > 7) n = 0;            // na luta o clarao anda pelo relogio: os quadros que atrasaram contam
    for (n++; n; n--) for (r = 0; r < MATS; r++)
    {
        if (!mat[r].vel || ++mat[r].conta < mat[r].vel) continue;
        mat[r].conta = 0; d = (s16)mat[r].alvo - mat[r].k;
        if (d <= mat_degrau && d >= -(s16)mat_degrau) { mat[r].vel = 0; if (!d) continue; }     // o ultimo passo cai no alvo (FD:E5A4)
        mat_conta_tab(mat[r].modo, mat[r].k);       // a tabela do passo de antes (cena 79)
        mat[r].k = mat[r].vel ? mat[r].k + (d > 0 ? mat_degrau : -mat_degrau) : mat[r].alvo;
        if (mat_conta_tab(mat[r].modo, mat[r].k) || (cena_na_sombra && em_batalha) || luz_cheia || clarao()) mudou = TRUE;       // com 8 tons por canal muito passo nao muda nada
    }
    if (mudou) aplica_brilho();
}

// Tudo que mexe na paleta inteira (88 da tela, brilho e tinta) vira uma tabela de 8 tons por canal; as 64 cores so passam por ela.
// Antes cada cor refazia as contas: ~100 linhas de TV por passo, e a luta atrasava a cada clarao de golpe (medido)
static __attribute__((noinline)) void tons(u16 t[3][8], u8 r, u8 tinge)      // r: registro da conta (mat_de), 0 = nenhuma
{
    u8 luz_t[8]; const u8 *b = luz_le(luz_t); const u8 q = DOBRA ? 0 : tinta_vale, fica = r ? mat_fica(mat[r - 1].modo, mat[r - 1].mask) : 0; u8 k, i;
    if (r) mat_conta_tab(mat[r - 1].modo, mat[r - 1].k);
    for (k = 0; k < 3; k++)
        for (i = 0; i < 8; i++)
        {
            u8 v = r && !(fica >> k & 1) ? mat_tab[i] >> 1 : i;
            if (DOBRA && tinge && tinta && cena->rola && cena->rola->dobro) v = v > 3 ? 7 : v << 1;
            v = b[v];
            if (tinge && q && tinta & (0x20 << k))              // vermelho, verde, azul: o SNES soma em 5 bits (0 a 31), aqui 0 a 7
            {
                static const u8 tom[8] = {0, 6, 11, 14, 18, 21, 25, 31}; const s16 w = tom[v] + (tinta_tira & 1 ? 1 - q : q);      // o que cada degrau do Mega mostra, em 31 avos; vale o mais perto (cortar a sobra tirava um degrau inteiro ate da luz mais fraca)
                for (v = 0; v < 7 && w * 2 > tom[v] + tom[v + 1]; v++);
            }
            t[k][i] = v << (1 + 4 * k);
        }
}
void cor_solta(u8 vaga) { if (vaga < 32 && mat_de[vaga] && !mat[mat_de[vaga] - 1].vel) { mat_de[vaga] = 0; mat_conta_usa(); } }     // a copia da ROM vai direto para o video e desfaz o 2E ja terminado (FD:E437)
void cor_viva(u8 vaga, u16 c)               // uma cor do cenario mudou sozinha; 0xFF: acabou a lista
{
    const u8 limpa = brilho == 15 && mat_usa < 2 && (!tinta || facho_on == 1) && !menu_aberto;
    if (vaga == 0xFF) { if (!limpa) aplica_brilho(); else cores_novas = TRUE; return; }
    paleta[vaga] = c;
    if (limpa) pal_tela[vaga] = c;
}
extern u16 luz_sprites(u16 n);
static void cor_do_facho(void)
{
    extern u8 facho_no_disco(void); const u8 q = tinta & 31;
    if (facho_on && facho_no_disco()) { const u16 v = tinta_tira & 1 ? 0 : q >> 2, c = paleta[0]; paleta[31] = min(7, (c >> 1 & 7) + (tinta & 0x20 ? v : 0)) << 1 | min(7, (c >> 5 & 7) + (tinta & 0x40 ? v : 0)) << 5 | min(7, (c >> 9 & 7) + (tinta & 0x80 ? v : 0)) << 9; return; }
    if (facho_on) paleta[31] = facho_on == 2 ? 0x200 : facho_on == 3 || tinta_tira & 1 ? 0 : (tinta & 0x20 ? 0x00E : 0) | (tinta & 0x40 ? 0x0E0 : 0) | (tinta & 0x80 ? 0xE00 : 0); }
static void tons_sombra(u16 t[3][8], u8 modo, u8 mask, u8 forca)        // como tons(), para cor que o video mostra pela metade (sombra): a luz que se soma entra em dobro (o preto liso das beiradas nao esta na sombra: fica com a simples)
{
    u8 luz_t[8]; const u8 *b = luz_le(luz_t); static const u8 meia[8] = {0, 7, 12, 17, 21, 25, 29, 32}; const u8 q = tinta >= 0x20 ? tinta_vale : 0, fica = modo ? mat_fica(modo, mask) : 7; u8 k, i;
    if (modo) mat_conta_tab(modo, forca);
    for (k = 0; k < 3; k++) for (i = 0; i < 8; i++)
    {
        s16 v = b[i], w;
        if (!(fica >> k & 1)) { if (modo == 4) { w = de3[v]; w += (u16)mulu(62 - w, forca) >> 8 & ~1; v = w > 31 ? 7 : a3[w]; }       // a conta do original (corta, nao arredonda) sobre a metade que aparece
            else v = b[mat_tab[i] >> 1]; }
        if (q && tinta & (0x20 << k)) { w = meia[v] + (tinta_tira & 1 ? -2 * q : 2 * q); for (v = 0; v < 7 && w * 2 > meia[v] + meia[v + 1]; v++); }        // o degrau mais perto do que a sombra do video mostra: cortar a sobra fazia a tocha piscar (206)
        t[k][i] = v << (1 + 4 * k);
    }
}
// uma cor que virou preta em todos os canais e no SNES ainda aparece fica com o primeiro degrau do canal mais forte (nos tres, um tapete vermelho sairia marrom)
static u16 cor_meia(u16 t[3][8], u16 d)
{
    const u8 l = d, c[3] = {l >> 1 & 7, l >> 5, d >> 9 & 7}; const u16 r = t[0][c[0]] | t[1][c[1]] | t[2][c[2]]; u16 f = 0; u8 k, m = 0;
    if (r & 0xEEE || !r) return r & 0xEEE;
    for (k = 0; k < 3; k++) if (r >> (4 * k) & 1 && c[k] >= m) { if (c[k] > m) { m = c[k]; f = 0; } f |= 2 << (4 * k); }
    return f;
}
#define DO_FUNDO (mat_de[1])                 // o clarao do cenario: o da cor 1 (0 = nenhum)
#define FUNDO    mat[mat_de[1] - 1]
u8 c3_terceira(void); bool c3_pagina(void), c3_limpa(void), c3_preto(void);
// O cenario que estava na sombra, com a sombra desligada: cada tom vale a metade, e a luz se soma por cima. Com um desenho da camada 3 na tela a sombra deixaria quadrados claros na beira dele
static __attribute__((noinline, noclone)) void tons_meia(u16 t[3][8], u8 modo, u8 mask, u8 forca)      // modo 9: a cor ja passou pela luz da tela e pelo 2E dela
{
    static const u8 igual[8] = {0, 1, 2, 3, 4, 5, 6, 7};
    u8 luz_t[8]; const u8 *b = modo == 9 ? igual : luz_le(luz_t); const u8 q = tinta >= 0x20 ? tinta_vale : 0, fica = modo && modo != 9 ? mat_fica(modo, mask) : 7; u8 k, i;
    for (k = 0; k < 3; k++) for (i = 0; i < 8; i++)
    {
        static const u8 meio[8] = {0, 3, 5, 7, 9, 11, 13, 15}, tom[8] = {0, 6, 11, 14, 18, 21, 25, 31}; s16 w = meio[b[i]]; u8 v = 0, luz = 0;      // na conta do video, em 31 avos
        if (!(fica >> k & 1) && modo == 4) { luz = forca >> 3; w += (u16)mulu(31 - w, forca) >> 8; }
        else if (!(fica >> k & 1) && modo == 5) w = (u16)mulu(w, forca) >> 8;
        if (q && tinta & (0x20 << k)) { luz = q; w += q; }
        w += mulu(meio[b[i]], min(luz, 16)) >> 5;      // com luz por cima, um pouco mais de contraste: os degraus do Mega apagariam o desenho
        while (v < 7 && w * 2 > tom[v] + tom[v + 1]) v++;
        t[k][i] = (v ? v << 1 : w > 1) << (4 * k);          // bit 0: fraco demais para um degrau, mas ainda aparece
        continue;
        t[k][i] = v << (1 + 4 * k);
    }
}
static u16 com_sobra(u16 t[3][8], u16 d, u16 e, const u8 *tab)      // a cor vai de 'e' (a sobra, no escuro) ate 'd' (cheia)
{
    u16 r = 0; u8 k, s;
    for (k = 0, s = 1; k < 3; k++, s += 4) { const u8 a = d >> s & 7, b = e >> s & 7, v = b > a ? tab[b] - (t[k][b - a] >> s) : tab[b] + (t[k][a - b] >> s); r |= (v > 7 ? 7 : v) << s; }
    return r;
}
// Chamar depois de mudar 'paleta', a luz ou a tinta. So anota: a conta leva 45 linhas de TV e e feita uma vez por quadro (cores_ja), antes de desenhar. Cada luz que piscava refazia
// tudo, e com 6 delas no mesmo passo (268) iam 300 linhas, mais que um quadro inteiro
void aplica_brilho(void) { cor_deve = TRUE; }
// A terceira camada do SNES cobre a tela de baixo inteira (a agua da 423 e da 473): a cor do F1 nunca aparece. O que se soma ao cenario e a propria agua, que ja esta somada em si mesma: so o que nao e azul clareia
static __attribute__((noinline, optimize("Os"), section(".gcc_except_table.tela_c"))) void clarao_coberto(u16 *const cor_)
{
    u8 i;
    for (i = 1; i < 32; i++)
    {
        u16 c = cor_[i]; const u8 r = c >> 1 & 7, b = c >> 9 & 7;
        if (!(i & 15) || b > r + 1) continue;
        if (r < 7) c += 0x002;
        if ((c >> 5 & 7) < 7) c += 0x020;
        cor_[i] = c + (b < 6 ? 0x400 : b < 7 ? 0x200 : 0);
    }
}
#define CLARAO_CEDO 12
// Fora da luta, o clarao forte tira a sombra do video, e o cenario inteiro dobrava de brilho junto com a cor do clarao (333: a janela saia rosa). Cada cor vale a metade, como na sombra, e a luz soma por cima
static __attribute__((noinline, optimize("Os"), section(".gcc_except_table.tela_c"))) void clarao_meio(u16 *const cor_)
{
    u16 t[3][8], u[3][8]; u8 p, i;
    tons_meia(u, 9, 0, 0);
    for (p = 0; p < MATS + 1; p++) if (mat_usa >> p & 1)
    {
        tons(t, p, FALSE);
        for (i = 1; i < 32; i++) if (i & 15 && mat_de[i] == p) { const u16 d = paleta[i]; const u8 l = d; cor_[i] = cor_meia(u, t[0][l >> 1 & 7] | t[1][l >> 5] | t[2][d >> 9 & 7]); }
    }
}
static __attribute__((noinline)) u8 cores_conta(u16 *const cor_)       // devolve luz_cheia: quem chama troca as duas coisas juntas
{
    u8 luz_nova = luz_cheia;
    luz_escolhe();
    { const u8 q = tinta & 31; if (!q || em_batalha || (q > tinta_firme ? q - tinta_firme : tinta_firme - q) > 2) tinta_firme = q; }      // luz que treme (tochas): menos que meio degrau do Mega nao mexe; antes virava um pisca de 75% onde o SNES treme 18%
    tinta_vale = brilho == 15 ? tinta_firme : mulu(tinta_firme * 17, brilho) >> 8;
    const bool tinge = facho_on != 1 && facho_on != 4;        // com o facho ligado a tinta so vale dentro dele, tambem enquanto ele espera a tela acender (90: a cena entrava toda verde)
    u8 luz_t[8]; const u8 *tab = luz_le(luz_t);
    const bool da_caixa = cor_de_caixa(pal_corte);
    if (da_caixa) pal_corte = pal_caixa_b + (brilho << 4);
    u16 t[3][8]; const u16 *a = paleta; u16 *b = cor_; u8 i, p;
    if (menu_aberto) { for (i = 0; i < 64; i++) { const u16 c = *a++; *b++ = tab[(c >> 1) & 7] << 1 | tab[(c >> 5) & 7] << 5 | tab[(c >> 9) & 7] << 9; } return luz_nova; }     // o menu nao leva a tinta da cena
    cor_do_facho();
    bool junto = !(mat_usa & (mat_usa - 1));             // o cenario inteiro segue um registro so
    for (p = 1; p < MATS + 1; p++) if (mat_usa >> p & 1 && mat[p - 1].resto) junto = FALSE;
    if (!junto) for (p = 0; p < MATS + 1; p++) if (mat_usa >> p & 1)
    {
        tons(t, p, tinge); const u16 *const sobra = p && mat[p - 1].resto ? (const u16 *)(cena->rola->tintas + mat[p - 1].resto) : NULL;
        for (i = 0; i < 32; i++) if (mat_de[i] == p) { if (sobra && sobra[i]) { cor_[i] = com_sobra(t, paleta[i], sobra[i], tab); continue; } const u16 d = paleta[i]; const u8 l = d; cor_[i] = t[0][l >> 1 & 7] | t[1][l >> 5] | t[2][d >> 9 & 7]; }
    }
    for (p = 0; p < 4; p++)
    {
        extern u8 facho_cena_disco(void); const u16 c = !p && facho_cena_disco() ? 0 : *a; a++;      // nas cenas de disco a cor de fundo so aparece nele (a 254 tem o fundo rosa, que vazava na borda da caixa). O fundo (cor 0) fica fora do 88 e da tinta, como no original (0BE0 = 17: camadas 1, 2, 3 e sprites)
        if (!junto && p < 2) { *b = tab[(c >> 1) & 7] << 1 | tab[(c >> 5) & 7] << 5 | tab[(c >> 9) & 7] << 9; a += 15; b += 16; continue; }
        if (p == 0) tons(t, mat_de[1], tinge);
        else if (p > 1 && ((p == 2 && (!junto || tinta_tira & 4)) || mat_de[30 + p] != mat_de[p == 2 ? 1 : 32] || (tinta && !em_batalha))) tons(t, mat_de[30 + p], tinge && !(tinta_tira & 4) && (em_batalha || (p == 3 && !DOBRA)));
        *b++ = !p && tinta && tinta_fundo && tinge ? t[0][c >> 1 & 7] | t[1][c >> 5 & 7] | t[2][c >> 9 & 7] : tab[(c >> 1) & 7] << 1 | tab[(c >> 5) & 7] << 5 | tab[(c >> 9) & 7] << 9;
        for (i = 15; i--;) { const u16 d = *a++; const u8 l = d; *b++ = t[0][l >> 1 & 7] | t[1][l >> 5] | t[2][d >> 9 & 7]; }
    }
    static const u8 basta_[2][8] = {{12, 22, 22, 16, 22, 16, 16, 12}, {17, 22, 22, 17, 22, 17, 17, 17}};       // de uma cor so (o azul do Antipode), tirar a sombra clareava mais do que a luz
    const u8 *const basta = basta_[cena_na_sombra != 0];     // com a luz em dobro a sombra aguenta ate a metade; dali para cima so sem ela
    luz_nova = (DO_FUNDO && FUNDO.modo == 4 && FUNDO.k >= basta[FUNDO.mask] << 3) || (!facho_on && !(tinta_tira & 3) && (tinta & 31) >= (cena_na_sombra & 4 && !em_batalha && !facho_on ? CLARAO_CEDO : basta[tinta >> 5]));     // fora da luta a sombra sai cedo (clarao_meio guarda o escuro do cenario): na sombra nada passa da metade, e um clarao branco deixava a cena toda cinza (20, 70)
    const bool sem_ = sem_sombra(); if (sem_) luz_nova = TRUE;      // as cores de seca_cN sao as que se veem, sem a sombra do video
    if (cena_na_sombra && !sem_ && em_batalha && !facho_on && !(tinta_tira & 1) && (((cena_na_sombra & 3) == 1 && c3_limpa()) || (((DO_FUNDO && FUNDO.modo == 4 && FUNDO.k >= 0x40) || (tinta >= 0x20 && (tinta & 31) >= 8)) && c3_pagina())))
    {
        luz_nova = TRUE; if (DO_FUNDO) tons_meia(t, FUNDO.modo, FUNDO.mask, FUNDO.k); else tons_meia(t, 0, 0, 0);
        for (i = 1; i < 32; i++) if (i & 15) cor_[i] = cor_meia(t, paleta[i]);
    }
    if (cena_na_sombra && !sem_ && !em_batalha && !facho_on && !(tinta_tira & 3) && luz_nova && tinta >= 0x20 && tinta & 31) clarao_meio(cor_);
    if (cena_na_sombra && !facho_on && !luz_nova && !DOBRA && ((em_batalha && DO_FUNDO && FUNDO.modo == 4) || (tinta >= 0x20 && (tinta & 31))))
    {
        if (DO_FUNDO) tons_sombra(t, FUNDO.modo, FUNDO.mask, FUNDO.k); else tons_sombra(t, 0, 0, 0);
        for (i = 1; i < 32; i++) if (i & 15 && paleta[i]) { const u16 d = paleta[i]; const u8 l = d; cor_[i] = t[0][l >> 1 & 7] | t[1][l >> 5] | t[2][d >> 9 & 7]; }
    }
    if (DOBRA && tinta && brilho > 7 && cena->rola && !cena->rola->dobro) clarao_coberto(cor_);
    if (DOBRA && tinta && cena->rola && cena->rola->dobro)
    {
        const u8 *q = cena->rola->dobro; u8 k;
        luz_nova = TRUE;                   // na sombra do video nada passa da metade
        for (i = 0; i < 32; i++, q += 3) if (i & 15 && q[0] != 255)
        {
            const u8 m = mat_de[i], fica = m ? mat_fica(mat[m - 1].modo, mat[m - 1].mask) : 7; u16 r = 0;
            for (k = 0; k < 3; k++)
            {
                u16 v = q[k];
                if (!(fica >> k & 1)) v = mat[m - 1].modo == 5 ? mulu(v, mat[m - 1].k) >> 8 : v + (mulu(62 - v, mat[m - 1].k) >> 8);
                r |= tab[a3[min(v, 31)]] << (1 + 4 * k);
            }
            cor_[i] = r;
        }
    }
    if (!DOBRA && !facho_on && clarao())
    {
        const u8 *q = cena->rola->claro; u8 k, forte;
        luz_nova = TRUE;                   // na sombra do video nada passa da metade
        for (forte = MATS; forte; forte--) { for (k = 0, i = 1; i < 32; i++) k += mat_de[i] == forte; if (k > 15) break; }       // a luz que pega a maioria das cores do cenario
        for (i = 0; i < 32; i++, q += 6) if (i != 16 && q[0] != 255 && (i || (!paleta[0] && q[3] > 8)))       // o preto do SNES e desenho e clareia tambem, mesmo quando aqui ele e a cor do fundo (107, 242: ficavam buracos pretos no clarao)
        {
            const u8 m = mat_de[i] || paleta[i] ? mat_de[i] : forte, fica = m ? mat_fica(mat[m - 1].modo, mat[m - 1].mask) : 7; u16 r = 0;
            for (k = 0; k < 3; k++)
            {
                u16 v = q[k];
                if (!(fica >> k & 1)) v = mat[m - 1].modo == 5 ? mulu(v, mat[m - 1].k) >> 8 : v + (mulu(q[k + 3], mat[m - 1].k) >> 7);
                if (tinta & (0x20 << k) && !(tinta_tira & 5)) v += (tinta & 31) << 1;
                r |= tab[a3[min(v >> 1, 31)]] << (1 + 4 * k);
            }
            cor_[i] = r;
        }
    }
    for (i = 62; i < 64; i++) { const u16 c = paleta[i]; if (luz_nova && !c && !c3_preto()) cor_[i] = DO_FUNDO && FUNDO.modo == 4 ? cor_mat(0x666, 4, FUNDO.mask, FUNDO.k) : t[0][3] | t[1][3] | t[2][3]; else cor_[i] = tab[(c >> 1) & 7] << 1 | tab[(c >> 5) & 7] << 5 | tab[(c >> 9) & 7] << 9; }        // as da luz dos golpes nao levam a tinta da cena
    if (da_caixa && luz_nova) pal_corte = pal_caixa_c + (brilho << 4);        // sem a sombra do video o fundo da caixa vai com a cor pela metade
    if ((i = c3_terceira())) { const u16 c = paleta[i]; cor_[i] = tab[(c >> 1) & 7] << 1 | tab[(c >> 5) & 7] << 5 | tab[(c >> 9) & 7] << 9; }
    if (creditos_on) { const u8 *q; for (q = cred_cores; *q; q++) { const u16 d = paleta[48 + *q]; cor_[48 + *q] = tab[(d >> 1) & 7] << 1 | tab[(d >> 5) & 7] << 5 | tab[(d >> 9) & 7] << 9; } }       // o texto dos finais fica fora da luz da cena
    if (facho_on == 1) { const u16 c = paleta[31]; cor_[31] = tab[(c >> 1) & 7] << 1 | tab[(c >> 5) & 7] << 5 | tab[(c >> 9) & 7] << 9; }      // a cor do facho e do disco nao segue o 88 do cenario
    return luz_nova;
}
static void cores_ja(void)
{
    if (!cor_deve) return;
    cor_deve = FALSE;
    if (sinal_manda)                        // a imagem que espera pode ir no meio da conta: ela leva as cores dela, nunca metade destas
    {
        u16 novas[64], sr; memcpy(novas, pal_tela, sizeof(novas)); const u8 luz = cores_conta(novas);
        SEM_CORTE(sr); memcpy(pal_tela, novas, sizeof(novas)); luz_cheia = luz; cores_novas = TRUE; COM_CORTE(sr);
        return;
    }
    luz_cheia = cores_conta(pal_tela); cores_novas = TRUE;
}
bool sombra_ligada(void) { return !luz_cheia; }     // camada3.c: no clarao forte a sombra do video sai
u32 estado_da_cena(void) { return DO_FUNDO ? (u32)FUNDO.modo << 16 | FUNDO.mask << 8 | FUNDO.k : 0; }
u16 cor_da_cena(u16 c) { return DO_FUNDO ? cor_mat(c, FUNDO.modo, FUNDO.mask, FUNDO.k) : c; }      // o clarao e o escuro do cenario mexem junto nas cores da camada 3
void cor_livre(u8 k, u16 c)                 // 62 e 63: nos bonecos sao os comandos de luz e sombra, no cenario ninguem usa. Os golpes poem ali a cor exata da luz (camada3.c)
{
    u8 luz_t[8]; const u8 *tab = luz_le(luz_t);
    if (paleta[k] == c) return;
    paleta[k] = c; pal_tela[k] = tab[(c >> 1) & 7] << 1 | tab[(c >> 5) & 7] << 5 | tab[(c >> 9) & 7] << 9; cores_novas = TRUE;
}

void pinta_tela(u8 cor, u8 ritmo)           // F1 cor ritmo; cor 0 = desliga. ritmo: bit 7 = tirar; 0 = na hora
{
    if (!cor) { tinta = tinta_alvo = tinta_ritmo = 0; aplica_brilho(); return; }
    if (!em_batalha && !tinta) { extern void conta_sombra(void); cena_na_sombra = FALSE; if (cena->rola) conta_sombra(); }
    tinta_tira = ritmo >> 7 | (ritmo & 0x40 ? (em_batalha ? 4 : 2) : 0); tinta_fundo = ritmo & 0x20; ritmo &= 0x1F;
    tinta_alvo = cor;
    if (!ritmo) { tinta = cor; aplica_brilho(); return; }
    tinta = (cor & 0xE0) | (tinta & 31);
    tinta_ritmo = tinta_conta = ritmo;
    aplica_brilho();
}

u8 pintando(void) { return tinta != tinta_alvo; }
u8 tinta_agora(void) { return tinta; }

static void atualiza_tinta(void)            // um passo a cada ritmo+1 quadros
{
    if (tinta == tinta_alvo) return;
    if (tinta_conta) { tinta_conta--; return; }
    tinta_conta = tinta_ritmo;
    tinta += tinta < tinta_alvo ? 1 : -1;
    if (!DOBRA) aplica_brilho();
}

void clareia(u8 para, u8 passo)
{
    alvo = para; ritmo = conta_brilho = passo;
    if (passo) return;
    brilho = para; aplica_brilho(); cores_ja();
    // preto na hora: vai direto a memoria de cor. A copia do fim do quadro pode so vir depois de a tela ser desligada, montada e religada, e a cena nova
    // aparecia 1 ou 2 quadros com o resto das cores da velha (medido em 77 cenas: acontecia em 59)
    if (!para) { SYS_disableInts(); PAL_setColors(0, palette_black, 64, CPU); SYS_enableInts(); }
}

void clareia_tarde(u8 n) { conta_brilho = n; }       // a luz so comeca daqui a n passos
u8 clareando(void) { return brilho != alvo; }

void atualiza_brilho(void)
{
    if (brilho == alvo || --conta_brilho) return;
    conta_brilho = ritmo;
    brilho += alvo > brilho ? 1 : -1;
    aplica_brilho();
}

// ------------------------------------------------------------------ cenario
void mostra_estado(u8 e)
{
    const u16 *m;
    if (e == estado) return;
    estado = e;
    m = cena->mapa + e * 1856;
    VDP_setTileMapDataRect(BG_A, m + 64, 0, 2, 32, 22, 32, DMA_QUEUE);
    VDP_setTileMapDataRect(BG_B, m + 928 + 64, 0, 2, 32, 22, 32, DMA_QUEUE);
}

void carrega_cenario(void)                  // com a tela desligada
{
    const u16 *m = cena->mapa + estado * 1856;
    if (cena->rola) { rola_refaz(); goto resto; }
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0);
    VDP_loadTileData(cena->tiles, 16, cena->n_tiles, DMA);
    VDP_setTileMapDataRect(BG_A, m, 0, 0, 32, 29, 32, DMA);
    VDP_setTileMapDataRect(BG_B, m + 928, 0, 0, 32, 29, 32, DMA);
    VDP_setVerticalScroll(BG_A, 1);         // o SNES nao mostra a primeira linha
    VDP_setVerticalScroll(BG_B, 1);
resto:
    memcpy(paleta, cena->pal, 64);
    memcpy(&paleta[32], cena->pal_gente, 32);
    memcpy(&paleta[48], pal_crono, 32);
    memcpy(&paleta[48], crono_base(), 32); seca = 0;      // nevoa na frente das pessoas
    if (cena->rola) rola_cores();
    DMA_doVRamFill(VAZIO, 0x1000, 0, 1); VDP_waitDMACompletion(); VDP_setAutoInc(2);      // o mapa em branco atras da caixa: o menu e a tela dos arquivos usam esse lugar, e a sujeira aparecia dentro da caixa
    desenha_caixas();
}

// A caixa de fala no estilo escolhido no Config (janelas.py): os desenhos ficam no banco das regras da luta, aberto so enquanto sao copiados
static void caixa_estilo(void)
{
    if (cor_de_caixa(pal_corte)) pal_corte = pal_cx + ((pal_corte - pal_janela) & 511);
}
void caixa_mapa(u16 *d)                     // o mapa das duas posicoes: 10 linhas em cima, 11 embaixo (a do meio nao e usada)
{
    extern u8 config[]; const u8 b = banco5(TRUE); const u16 *m = caixas[config[1] & 7].mapa; u8 y, x;
    for (y = 0; y < 22; y++, m += 6) for (x = 0; x < 32; x++) *d++ = m[COLUNA_CAIXA(x)] + TILE_CAIXA;
    banco5(b);
}
void desenha_caixas(void)                   // a batalha usa a camada da caixa e as letras dela; depois poe de volta
{
    extern u8 config[]; const Caixa *const c = &caixas[config[1] & 7]; u8 b; u16 *d;
    caixa_estilo();
    if (VDP_getEnable())                    // tela ligada: pela fila; copiar na hora parava o processador e a imagem ficava 1 quadro preta (fim de toda luta)
    {
        d = DMA_allocateTemp(22 * 32);
        if (em_batalha)                     // so a luta troca os desenhos. Eles passam pela memoria das letras, livre com a caixa fechada: quando a copia acontece o banco ja e outro
        {
            u32 *const t = fala_memoria(); b = banco5(TRUE);
            memcpy(t, c->tiles, N_TILES_CAIXA * 32); memcpy(t + N_TILES_CAIXA * 8, caixa_mao, 128); banco5(b);
            DMA_queueDma(DMA_VRAM, t, TILE_CAIXA * 32, N_TILES_CAIXA * 16, 2); DMA_queueDma(DMA_VRAM, t + N_TILES_CAIXA * 8, TILE_MAO * 32, 4 * 16, 2);
        }
        if (d) { caixa_mapa(d); DMA_queueDma(DMA_VRAM, d, VDP_WINDOW + (1 << 6), 320, 2); DMA_queueDma(DMA_VRAM, d + 352, VDP_WINDOW + (16 << 6), 352, 2); return; }
    }
    else
    {
        b = banco5(TRUE); VDP_loadTileData(c->tiles, TILE_CAIXA, N_TILES_CAIXA, DMA); VDP_loadTileData(caixa_mao, TILE_MAO, 4, DMA); VDP_waitDMACompletion(); banco5(b);
    }
    {
        u16 x, y; b = banco5(TRUE);
        for (y = 0; y < 22; y++)            // a caixa fica desenhada nas duas posicoes; os cortes de tela mostram uma delas
        {
            if (y != 10) for (x = 0; x < 32; x++) VDP_setTileMapXY(WINDOW, c->mapa[y * 6 + COLUNA_CAIXA(x)] + TILE_CAIXA, x, y < 10 ? 1 + y : 5 + y);
        }
        banco5(b);
    }
}

void tira_caixa(void)                       // limpa a camada da caixa (a fita usa para o quadro de batalha)
{
    VDP_clearPlane(WINDOW, TRUE);
}

static u16 mascara(u16 n, s16 y, s16 h)
{
    while (h > 0)
    {
        u16 a = h > 32 ? 4 : (h + 7) >> 3;
        VDP_setSpriteFull(n, -127, y, SPRITE_SIZE(1, a), TILE_ATTR_FULL(0, 0, 0, 0, 0), n + 1); n++;
        VDP_setSpriteFull(n, -128, y, SPRITE_SIZE(1, a), TILE_ATTR_FULL(0, 0, 0, 0, 0), n + 1); n++;
        y += 32; h -= 32;
    }
    return n;
}

u16 mascara_caixa(u16 n)             // sprite em x = 0 apaga os outros naquelas linhas: e assim que a caixa fica na frente
{
    if (!caixa_on) return n;
    n = mascara(n, caixa_on, caixa_off - caixa_on);
    return caixa2_on ? mascara(n, caixa2_on, caixa2_off - caixa2_on) : n;
}

// ------------------------------------------------------------------ um quadro
#define PARTE 80                            // palavras que cabem numa linha de TV sem imagem, com folga (tela de 256 pontos)
#define CABE (34 * PARTE)                   // o que cabe no intervalo da TV, ja sem as linhas gastas pela interrupcao

vu16 fim_copia, ini_copia;                             // linha de TV em que a ultima copia acabou
vu16 fila_agora;                            // medicao: fila de copias deste quadro, em palavras
static DMAOpInfo *proxima_copia;
static u16 faltam_copias;

static inline __attribute__((always_inline)) void manda(const DMAOpInfo *d)
{
    vu32 *c = (vu32 *)0xC00004;
    vu16 *cw = (vu16 *)0xC00004;
    cw[0] = d->regLenL; cw[0] = d->regLenH;
    c[0] = d->regAddrMStep;
    c[0] = d->regAddrHAddrL;
    cw[0] = d->regCtrlWrite >> 16; cw[0] = d->regCtrlWrite;
}

static inline __attribute__((always_inline)) u16 tamanho(const DMAOpInfo *d) { return (d->regLenL & 0xFF) | d->regLenH << 8; }

// Adianta copias na faixa preta, da linha 211 a 222. Nenhuma pode atravessar a linha 224: no instante em que o intervalo da TV comeca, o Genesis Plus GX
// perde o resto da copia. A que nao cabe e partida em duas. Aqui o Z80 precisa parar (o motor de som so evita o cartucho no intervalo da TV), e som
// parado falha: por isso so nos quadros em que a fila nao cabe no intervalo, e so pelo tempo que falta.
__attribute__((used, externally_visible)) u16 vezes_cedo;    // testes: quantas vezes a copia comecou antes do intervalo
static void copia_cedo_o_que_sobra(void)
{
    vu32 *c = (vu32 *)0xC00004;
    vu16 *cw = (vu16 *)0xC00004;
    for (; faltam_copias; faltam_copias--, proxima_copia++)
    {
        DMAOpInfo *d = proxima_copia;
        const u16 v = GET_VCOUNTER;
        u16 tam = tamanho(d), cabe = v < 222 ? (222 - v) * PARTE : 0;
        if (!cabe) return;
        if (tam >= cabe)
        {
            const u32 alvo = d->regCtrlWrite;
            if ((alvo & 0xC0000000) == 0x40000000 && !(alvo & 0x70))      // so as da memoria de video se partem
            {
                const u16 passo = d->regAddrMStep & 0xFF;
                u32 de = (d->regAddrHAddrL & 0x7F00FF) | (d->regAddrMStep >> 8 & 0xFF00);
                u16 para = (alvo >> 16 & 0x3FFF) | alvo << 14;
                c[0] = 0x93009400 | (u32)(cabe & 0xFF) << 16 | cabe >> 8;
                c[0] = d->regAddrMStep;
                c[0] = d->regAddrHAddrL;
                cw[0] = alvo >> 16; cw[0] = alvo;
                tam -= cabe; de += cabe; para += cabe * passo;
                d->regLenL = 0x9300 | (tam & 0xFF); d->regLenH = 0x9400 | tam >> 8;
                d->regAddrMStep = 0x96008F00 | (de & 0xFF00) << 8 | passo;
                d->regAddrHAddrL = 0x97009500 | (de & 0x7F0000) | (de & 0xFF);
                d->regCtrlWrite = VDP_DMA_VRAM_ADDR((u32)para);
            }
            return;
        }
        manda(d);
    }
}

__attribute__((used, externally_visible)) u16 passou;       // testes: quantas vezes o trabalho extra da luta passou do intervalo da TV
// Os 6 botoes lidos dentro da protecao do barramento: o motor de som nao usa o cartucho nessa hora, e nao e preciso parar o Z80. O SGDK para
// (JOY_update, no fim do SYS_doVBlankProcessEx), e cada parada comia de 31 a 40 pontos de som por segundo
u8 tres;                                    // o controle ligado e o de 3 botoes
static u16 pad_v, pad_l; u16 linhas_agora(void);
// O controle de 6 botoes conta as leituras, e so volta ao comeco da conta depois de 1,5 ms sem nenhuma. Duas no mesmo intervalo da TV (menu_toque e o fim do quadro) faziam ele responder como o de 3, e ali o C
// abre o menu: segurar o C na Feira abria (visto no Genesis Plus GX, em todas as versoes ate a 1.0.8). Ate 32 linhas depois vale a leitura que ja foi feita
u16 seis_botoes(void)
{
    vu8 *const p = (vu8 *)0xA10003; u8 a, b, c, d; u16 v;
    #define PULA asm volatile("nop\n\tnop\n\tnop\n\tnop")
    const u16 l = linhas_agora(); if ((u16)(l - pad_l) < 32) return pad_v;
    pad_l = l;
    SYS_disableInts();
    *p = 0x40; PULA; a = *p; *p = 0; PULA; b = *p; *p = 0x40; PULA; *p = 0; PULA; *p = 0x40; PULA; *p = 0; PULA; c = *p; *p = 0x40; PULA; d = *p; *p = 0; PULA; *p = 0x40;
    SYS_enableInts();
    tres = (c & 0x0F) != 0;
    v = (a & 0x3F) | ((b & 0x30) << 2); v |= (c & 0x0F) ? 0x0F00 : (u16)(d & 0x0F) << 8;      // c com algum bit: controle de 3 botoes
    return pad_v = v ^ 0x0FFF;
}

void jogo_recomeca(void) { extern void sem_licenca_pula(void); while (seis_botoes()); sem_licenca_pula(); (SYS_hardReset)(); }       // todo recomeco (jogo.h) espera soltar: ligar com B ou C apertado abre a tela de sons ou a oficina (achado do robo: perder a luta correndo)
// Controle de 3 botoes: C abre o menu (X do SNES), e Start, segurado, da os que faltam: Start + A = Y (troca de personagem), Start + B = Select (mapa), Start + C = L e R juntos
// (fugir da luta), Start + esquerda ou direita = L ou R. O Start sozinho vale quando solta.
static u16 de_tres(u16 v)
{
    static u8 com_start; u16 r;
    if (!(v & BUTTON_START))
    {
        r = (v & ~BUTTON_C) | (v & BUTTON_C ? BUTTON_X : 0);
        if (com_start == 1) r |= BUTTON_START;
        com_start = 0; return r;
    }
    if (!com_start) com_start = 1;
    if (!(v & ~BUTTON_START)) return 0;
    com_start = 2; r = 0;
    if (v & BUTTON_A) r |= v & (BUTTON_C | BUTTON_LEFT | BUTTON_RIGHT) ? BUTTON_A : BUTTON_Y;       // junto com L ou R o A continua A: a senha do domo de Arris e L + R + A (roteiro 162)
    if (v & BUTTON_B) r |= BUTTON_MODE;
    if (v & BUTTON_C) r |= BUTTON_Z | BUTTON_C;
    if (v & BUTTON_LEFT) r |= BUTTON_Z;
    if (v & BUTTON_RIGHT) r |= BUTTON_C;
    return r;
}

// Em qualquer tela (corte_quadro) e no menu, um quadro pode demorar mais que um quadro de TV (o texto de um arquivo, uma lista nova): o toque dado nessa hora fica guardado aqui e vale no quadro seguinte.
static vu16 toque;
void menu_toque(void) { if (fechando) return; Z80_enableBusProtection(); toque |= seis_botoes(); Z80_disableBusProtection(); }
vu8 espera_copia;                           // o quadro acabou e so falta o apagamento: as copias entram nele (menu_tela.c)
extern u32 t_quadro;                        // o menu: o intervalo ja comecou enquanto ele desenhava? entao nao espera o proximo
u8 acao_ctl, acao_nova;
static u8 acoes(u16 b)                      // C2:8529: cada acao vale se todos os botoes escolhidos para ela estao apertados
{
    extern u8 config[]; static const u16 md[8] = {BUTTON_START, BUTTON_MODE, BUTTON_Y, BUTTON_B, BUTTON_C, BUTTON_Z, BUTTON_X, BUTTON_A}; static const u8 qual[8] = {5, 3, 4, 1, 6, 7, 2, 0}; u8 h = 0, r = 0, i;
    if (!(b & ~(BUTTON_UP | BUTTON_DOWN | BUTTON_LEFT | BUTTON_RIGHT))) return 0;
    for (i = 0; i < 8; i++) if (b & md[i]) h |= 1 << i;
    for (i = 0; i < 8; i++) { const u8 m = config[3 + qual[i]]; if ((h & m) == m) r |= 1 << i; }
    return r;
}
extern u32 t_copia;
// O quadro acabou com o intervalo da TV ja comecado: se as copias ainda cabem no que resta dele, vao agora. Antes se esperava o intervalo seguinte, e passar do tempo por uma linha
// custava um quadro inteiro. O que passou sai do tempo do quadro seguinte: so se perde um quadro quando a media passa do que a TV da (a luta e o menu ja faziam assim).
// O contador de linhas do Mega Drive vai de 224 a 234 e volta a 229 ate 255: 254 - v e sempre menos do que resta de verdade.
// No mapa-mundi (mapa_rola) tambem: ele se apresenta como fita, e ate a 1.0.7 um quadro atrasado por uma linha se perdia inteiro. La a imagem vai ate a linha 224, sem faixa preta: fica a folga
// do preparo (o motor de som termina antes a leitura do cartucho, ate 14 linhas; sem ela, 3 copias em 2.240 entravam na imagem [CERTO: medido]).
static bool ainda_da(u16 fila)
{
    const u16 v = GET_VCOUNTER, fim = fita_on ? 240 : 254;
    return (!fita_on || mapa_rola) && vtimer != t_copia && v >= 224 && v < fim - 2 && fila + ((faltam_copias + 8) << 4) <= mulu(fim - v, PARTE);
}
u32 t_copia;                                // o quadro de TV da ultima copia: se vtimer ja e outro, este quadro do jogo passou da hora
// Manda tudo o que esta na fila para o video, no intervalo da TV. Com 'le', le o controle tambem.
static u16 manda_quadro(const bool le)
{
    u16 v, i;
    ini_copia = GET_VCOUNTER;
    // Avisado, o motor de som segue tocando do que ja tem guardado e nao usa o cartucho: nao e preciso parar o Z80 (o SGDK para)
    Z80_enableBusProtection();
    if (mapa_rola)                          // mapa-mundi: ja dentro do intervalo da TV, direto (pela fila eram ~800 ciclos, e o voo perdia mais quadros [CERTO: medido em 8 comecos])
    {
        const u32 *const q = (const u32 *)rola_par[0];
        SYS_disableInts(); *(vu16 *)0xC00004 = 0x8F02;
        if (mapa_rola > 1) { *(vu32 *)0xC00004 = VDP_WRITE_VRAM_ADDR((u32)VDP_HSCROLL_TABLE); *(vu32 *)0xC00000 = q[0]; }
        *(vu32 *)0xC00004 = VDP_WRITE_VSRAM_ADDR((u32)0); *(vu32 *)0xC00000 = q[1];
        SYS_enableInts(); mapa_rola = 0;
    }
    // Um quadro atrasado copia com a imagem na tela: um corte de linha no meio de uma ordem deixava o tamanho em zero (= 128 KB) e a copia apagava a memoria de video inteira.
    if (menu_aberto) { extern void menu_manda(void); menu_manda(); }
    {
        // Em maquina: em C, preparar cada copia levava quase uma linha de TV, e um golpe pede ate 50 por quadro (medido). A ultima palavra sai da memoria, como o aparelho pede.
        const DMAOpInfo *d = proxima_copia; u16 n = faltam_copias;
        if (n) asm volatile(
            "lea 0xC00004,%%a1\n move.w %%sr,%%d4\n move.w %%d4,%%d5\n ori.w #0x0700,%%d5\n subq.w #1,%1\n"
            "1: movem.l (%0)+,%%d0-%%d3\n move.l %%d0,%%d6\n andi.l #0x00FF00FF,%%d6\n beq.s 2f\n"
            "move.w %%d5,%%sr\n move.l %%d0,(%%a1)\n move.l %%d1,(%%a1)\n move.l %%d2,(%%a1)\n swap %%d3\n move.w %%d3,(%%a1)\n move.w -2(%0),(%%a1)\n move.w %%d4,%%sr\n"
            "2: dbra %1,1b\n"
            : "+a" (d), "+d" (n) : : "d0", "d1", "d2", "d3", "d4", "d5", "d6", "a1", "cc", "memory");
        proxima_copia = (DMAOpInfo *)d; faltam_copias = 0;
    }
    v = fim_copia = GET_VCOUNTER;
    if (cortes_ligados && !cortina_agora && caixa_on && (posta_on != caixa_on || posta_off != caixa_off || posta2_on != caixa2_on || posta2_off != caixa2_off))      // o apagamento comecou antes de o quadro acabar
    {
        SYS_disableInts();
        v = GET_VCOUNTER;
        if (v >= 224 && v < 250 && !corte_fase) prepara_corte();
        else { posta_on = caixa_on; posta_off = caixa_off; posta2_on = caixa2_on; posta2_off = caixa2_off; }      // a copia entrou na imagem: vale no quadro seguinte
        SYS_enableInts();
    }
    if (cores_novas && (u16)(v - 200) >= 33) 
    {
        SYS_disableInts();
        const u32 de = (u32)pal_tela >> 1;
        *(vu32 *)0xC00004 = cortes_ligados && corte_on && v < corte_off + 3 ? 0x93309400 : 0x93409400;      // atrasou ate a caixa: a ultima paleta e dela agora, e o corte do fim da caixa a devolve
        *(vu32 *)0xC00004 = 0x96008F02 | (de & 0xFF00) << 8;
        *(vu32 *)0xC00004 = 0x97009500 | (de & 0x7F0000) | (de & 0xFF);
        static vu32 ordem = 0xC0000080;     // a ultima metade tem de sair da memoria, senao alguns aparelhos erram a copia
        *(vu16 *)0xC00004 = ordem >> 16; *(vu16 *)0xC00004 = ordem;
        SYS_enableInts(); cores_novas = FALSE; if (luz_video != luz_cheia) { luz_video = luz_cheia; *(vu16 *)0xC00004 = luz_video ? 0x8C00 : 0x8C08; }
    }
    const u16 lidos = le ? seis_botoes() : 0;
    Z80_disableBusProtection();
    if (le) DMA_clearQueue();
    *(vu16 *)0xC00004 = 0x8F02;
    if (cores_novas)                        // antes da linha 232, cada cor trocada deixa um pontinho na faixa preta ou na borda (so o BlastEm e o aparelho mostram)
    {
        while ((u16)(GET_VCOUNTER - 200) < 33);
        const u32 *p = (const u32 *)pal_tela;
        *(vu32 *)0xC00004 = 0xC0000000;
        for (i = 0; i < 32; i++) *(vu32 *)0xC00000 = *p++;
        cores_novas = FALSE; if (luz_video != luz_cheia) { luz_video = luz_cheia; *(vu16 *)0xC00004 = luz_video ? 0x8C00 : 0x8C08; }
    }
    efeito_quadro();                        // o que o SYS_doVBlankProcessEx chamava
    if (quadros_jogo > 2 && vtimer - t_copia > 1) { const u16 n = vtimer - t_copia - 1; atrasos += n; perdidos_q = min(perdidos_q + n, 200); }
    t_copia = vtimer;
    return lidos;
}

// O quadro ficou pronto antes de a imagem da TV acabar: em vez de esperar parado, o jogo ja faz as contas do quadro seguinte (o passo do lider, os roteiros e o andar de todos, main.c), e a copia vai
// assim que o intervalo comeca. O tempo que sobra num quadro leve passa para o pesado que vem depois: so se perde uma imagem quando a media passa do que a TV da (29/12/2026).
// Nada que mexa no video ou na fila pode rodar com a copia pendente: rola_quadro() e os comandos do roteiro que fazem isso chamam copia_ja() antes.
extern u8 saindo;
vu8 pendente; u8 perdidos_q, pode_adiantar, leve_modo;    // pode_adiantar: so no quadro do passeio (main.c)
static vu32 pend_t; static u16 pend_fila, *pend_fim, *pend_ini;
#define PEND_LUGAR 160                      // a fila pendente mora na segunda metade da fila do SGDK (320 lugares); a do quadro seguinte ja enche a primeira
u16 *rola_temp(u16 n)                       // memoria do SGDK para a rolagem: nunca por cima do que a copia pendente ainda vai ler
{
    u16 *const p = DMA_allocateTemp(n);
    if (pendente && (!p || (p < pend_fim && p + n > pend_ini))) copia_ja();
    return p;
}
u16 pronto_em;                             // quando o ultimo desenho ficou pronto, em linhas de TV
u16 linhas_agora(void) { const u16 v = GET_VCOUNTER; return mulu(vtimer, 262) + (v < 224 ? v + 38 : v - 224); }
extern u16 comecou;                         // main.c: quando o passo comecou. A espera pelo intervalo com a imagem pronta nao e peso do passo: aqui o comeco anda junto com ela
// Enquanto quadro() desenha, a imagem leve de antes esta pronta e so espera o intervalo. Perguntar "ja comecou?" no meio das contas nao bastava: uma conta comprida (o facho de luz, as cores, um boneco
// grande) passava do intervalo sem perguntar, e a imagem perdia a vez. Ali quem manda e o proprio sinal da TV (corte_quadro), no instante certo: nada em quadro() escreve no video nem mexe no que ela le.
// O mesmo no andar de todos (move_objetos) e na rolagem do mapa (rola_quadro)
static void copia_no_sinal(void)
{
    if (!sinal_manda || !pendente || vtimer == pend_t) return;
    const u16 antes = leve_modo ? 0 : linhas_agora();
    pendente = FALSE; fechando = TRUE; manda_quadro(FALSE); fechando = FALSE;
    if (!leve_modo) comecou += linhas_agora() - antes;
}
void copia_ja(void)
{
    if (!pendente) return;
    sinal_manda = FALSE; if (!pendente) return;             // o sinal chegou agora mesmo e ja mandou
    const u16 antes = leve_modo ? 0 : linhas_agora();      // com imagem leve a conta nao serve para nada, e ali cada linha faz falta
    if (vtimer == pend_t) { som_sobra(); while (vtimer == pend_t); }        // chegou agora: copia, mesmo que passe um pouco do intervalo
    else if (!ainda_da(pend_fila) && (u16)(GET_VCOUNTER - 224) > 4) { som_sobra(); VDP_waitVInt(); }
    pendente = FALSE; fechando = TRUE; manda_quadro(FALSE); fechando = FALSE;
    if (!leve_modo) comecou += linhas_agora() - antes;
}
void copia_se_der(u16 linhas)               // antes de um trabalho que leva estas linhas: se o intervalo comeca no meio dele, copia primeiro
{
    if (sinal_manda) return;
    const u16 v = GET_VCOUNTER;
    if (pend_fila < 800 && linhas <= 16) linhas = 1;         // copia pequena: cabe ate no meio do intervalo
    if (vtimer == pend_t && (v >= 224 ? v - 224 : v + 38) + linhas < 262) return;
    if (vtimer != pend_t && !ainda_da(pend_fila) && (u16)(v - 224) > 4) { pend_t = vtimer; return; }      // perdeu este intervalo: o jogo segue ate o proximo, sem esperar parado
    copia_ja();
}
void sinal_liga(void)                       // com copia pendente: daqui em diante o sinal da TV a manda. Se ele ja passou, num trecho em que estava desligado, a copia vai agora, ou no proximo
{
    if (em_batalha) return;
    sinal_manda = TRUE;
    if (pendente && vtimer != pend_t) { sinal_manda = FALSE; copia_se_der(1); sinal_manda = pendente; }
}
void fecha_quadro(void)                     // espera o intervalo da TV, manda tudo para o video e le o controle
{
    #define ultimo t_copia
    if (!em_batalha) pronto_em = linhas_agora() + 30;       // e o que vem ate o fim desta funcao
    copia_ja();
    u16 v, carga, i, fila = 0;
    u32 q;
    cores_ja();
    if (cena->rola) rola_adianta();
    if (!leve_modo) pinta_antes();          // na cena pesada a procura do que pintar antes custa mais do que ganha
    chip_anda();             // quadro do jogo que leva dois da tela: o som do chip nao espera por ele
    fechando = TRUE;
    faltam_copias = DMA_getQueueSize();
    DMAOpInfo *fila_ = dmaQueues; const u16 quantas = faltam_copias + n_cen_pecas + n_cen_col;
    if (regras_estado != R_PARADA) pode_adiantar = FALSE;       // na luta o golpe ainda poe copias no fim da fila (golpe_sobra_manda): ela fica onde o SGDK a fez
    if (pode_adiantar && quantas <= 320 - PEND_LUGAR && faltam_copias <= PEND_LUGAR) { fila_ += PEND_LUGAR; for (i = 0; i < faltam_copias; i++) fila_[i] = dmaQueues[i]; } else pode_adiantar = FALSE;
    proxima_copia = fila_;
    if (n_cen_pecas)                        // as pecas do cenario (rola.c) vao depois das do SGDK, na mesma fila: cabe, a fila tem 320 lugares
    {
        DMAOpInfo *q = &fila_[faltam_copias];
        if (faltam_copias + n_cen_pecas > 320) n_cen_pecas = 320 - faltam_copias;
        for (i = 0; i < n_cen_pecas; i++, q++)
        {
            const u32 de = cen_pecas_de[i] & 0xFFFFFF; const u16 para = cen_pecas_para[i];
            q->regLenL = 0x9300 | cen_pecas_de[i] >> 24; q->regLenH = 0x9400;
            q->regAddrMStep = 0x96008F02 | ((de << 7) & 0xFF0000);
            q->regAddrHAddrL = 0x97009500 | ((de >> 1) & 0x7F00FF);
            q->regCtrlWrite = VDP_DMA_VRAM_ADDR((u32)para);
        }
        faltam_copias += n_cen_pecas; n_cen_pecas = 0;
    }
    if (n_cen_col)                          // e as colunas novas
    {
        DMAOpInfo *q = &fila_[faltam_copias]; const Coluna *c = rola_colunas();
        for (i = n_cen_col; i && faltam_copias < 320; i--, c++, q++, faltam_copias++)
        {
            const u32 de = (u32)c->de & 0xFFFFFF; const u16 para = c->para;
            q->regLenL = 0x9300 | c->n; q->regLenH = 0x9400;
            q->regAddrMStep = 0x96008F80 | ((de << 7) & 0xFF0000);
            q->regAddrHAddrL = 0x97009500 | ((de >> 1) & 0x7F00FF);
            q->regCtrlWrite = VDP_DMA_VRAM_ADDR((u32)para);
        }
        n_cen_col = 0;
    }
    cen_palavras = 0;
    for (i = 0; i < faltam_copias; i++) { fila += tamanho(&fila_[i]); }
    fila_agora = fila;
    if (cedo_luta) fila += faltam_copias * 24;               // golpe com camada 3: dezenas de copias pequenas, e so preparar cada uma leva 0,3 linha
    v = GET_VCOUNTER;
    carga = vtimer != ultimo ? 262 : v < 224 ? v + 38 : 0;           // linhas de TV usadas, de 262 (0 = acabou antes de a imagem comecar)
    if (carga > pior_linha && quadros_jogo > 2) pior_linha = carga;
    carga_ultima = carga;
    u16 lidos;
    if (pode_adiantar && !em_batalha && !saindo && !recomecar && !acende && !fala_estado && !cedo_luta && !copia_cedo && regras_estado == R_PARADA && quadros_jogo > 3 && (vtimer == ultimo ? v < 216 || v >= 224 : !ainda_da(fila)))       // atrasou e ja nao cabe neste intervalo: vai no proximo, sem esperar parado
    {
        static u16 *era;                    // onde comecou a memoria do SGDK deste quadro
        pend_t = vtimer; pend_fila = fila; pendente = TRUE;
        pend_fim = DMA_allocateTemp(0); DMA_clearQueue(); { u16 *const ini = DMA_allocateTemp(0); pend_ini = era && era < pend_fim ? era : ini; era = ini; if (pend_fim - ini <= 1536) { DMA_allocateTemp(pend_fim - ini); era = pend_fim; } }
        Z80_enableBusProtection(); lidos = seis_botoes(); Z80_disableBusProtection();
    }
    else
    {
    const u16 cabe = copia_cedo ? CABE : 29 * PARTE;         // na luta, sem as 5 a 7 linhas que o comeco do intervalo gasta: com 34 a copia comecava so 2 linhas antes e ainda invadia a imagem (medido)
    bool cedo = (copia_cedo || cedo_luta) && cortes_ligados && fila > cabe; const bool luta = !cedo && regras_estado != R_PARADA;
    if (luta)                               // as pecas que o golpe poe por ultimo entram na conta ANTES de escolher quando copiar. Fora dela, a copia de uma magia pesada invadia a imagem e, por um
    {                                       // quadro, a janela sumia e a faixa preta de baixo mostrava o cenario (luta da 125: 3 vezes em 2.500 quadros) [CERTO: medido em 29/12/2026, relato da comunidade]
        extern u16 golpe_sobra_manda(DMAOpInfo *q); u16 mais;
        espera_copia = TRUE; regras_corre(); mais = golpe_sobra_manda(&fila_[faltam_copias]); faltam_copias += mais; fila += mais * (cedo_luta ? 88 : 64);
        // linhas que a copia leva: o tamanho, 0,3 por copia e de 9 a 14 de preparo (o motor de som termina antes a leitura do cartucho) [CERTO: medido em 169 quadros da 125]
        const u16 leva = divu(cedo_luta ? fila : fila + faltam_copias * 24, PARTE); v = GET_VCOUNTER;
        cedo = cortes_ligados && !cortina_agora && leva + (v > 235 && v < 253 && vtimer - t_copia > 3 ? 14 : 0) > (v >= 224 ? 253 - v : 17);      // ja dentro do intervalo, esperar custa um quadro: a folga e menor. No fim dele, com 3 quadros ou
        espera_copia = !cedo;               // mais de atraso, mais um nao se nota, e a copia ali leva ate 14 linhas alem da conta
        if (cedo && !cedo_luta) fila += faltam_copias * 24;
    }
    if (cedo)
    {                                       // a imagem acaba na linha 211: da para comecar a copiar antes
        const u16 linhas = (fila > cabe ? (fila - cabe) / PARTE : 0) + 2, de = linhas > 8 ? 214 : 222 - linhas;
        while (GET_VCOUNTER >= 224);        // terminou tudo ainda no intervalo anterior: espera a imagem comecar
        while (GET_VCOUNTER < de - 12);
        // Avisa o motor de som 12 linhas antes (ele termina a leitura do cartucho que estiver fazendo, ~0,75 ms) e segue tocando do que
        // guardou. Antes o Z80 era parado aqui: o som gravado ficava mudo um pedaco de cada quadro, e o mar e as gaivotas do voo arranhavam.
        Z80_enableBusProtection(); vezes_cedo++;
        while (corte_fase < 5 && GET_VCOUNTER < 214);
        while (GET_VCOUNTER < de);
        q = vtimer;
        SYS_disableInts();
        copia_cedo_o_que_sobra();
        SYS_enableInts();
        while (vtimer == q);
    }
    else { espera_copia = TRUE; if (luta) { v = GET_VCOUNTER; if (v < 224 || (v > 236 && fila > (254 - v) * PARTE)) { q = vtimer; passou++; while (vtimer == q); } } else if (!(menu_aberto && vtimer != t_quadro && (u16)(GET_VCOUNTER - 223) < 24) && !ainda_da(fila)) { som_sobra(); VDP_waitVInt(); } espera_copia = FALSE; }      // o trabalho extra da luta passou do intervalo: copiar com a imagem na tela para o 68000 e perde os cortes de linha (a caixa some e o cenario entorta por um quadro)    // nao usar SYS_doVBlankProcess: com a tela apagada na linha 211 ele acorda antes da hora
    lidos = manda_quadro(TRUE);
    }
    quadros_jogo++;
    v = lidos | toque; toque = 0; fechando = FALSE;
    // L + R + Select + Start reinicia o jogo, como no SNES; no controle de 3 botoes, A + B + C + Start
    if ((v & (BUTTON_START | BUTTON_MODE | BUTTON_Z | BUTTON_C)) == (BUTTON_START | BUTTON_MODE | BUTTON_Z | BUTTON_C) || (tres && (v & (BUTTON_START | BUTTON_A | BUTTON_B | BUTTON_C)) == (BUTTON_START | BUTTON_A | BUTTON_B | BUTTON_C)))
    SYS_hardReset();
    if (em_batalha && demonstra && v & ~botoes & (BUTTON_START | BUTTON_A | BUTTON_B)) { clareia(0, 0); while (seis_botoes()); SYS_hardReset(); }
    if (tres) v = de_tres(v);
    botoes_novos = v & ~botoes;
    acao_nova = acoes(botoes_novos); acao_ctl = acoes(v);
    botoes_desde |= botoes_novos;           // como o $51 do original: so os comandos 3F a 44 apagam
    botoes = v;
}

vu16 n_sprites;                             // medicao
void fecha_sprites(u16 n)                   // n sprites prontos, ligados um no outro
{
    n_sprites = n; cortina_sprites(n);
    if (n) VDP_setSpriteLink(n - 1, 0);
    else { VDP_setSpriteFull(0, -64, -64, 0, 0, 0); n = 1; }
    poe_copia(vdpSpriteCache, VDP_SPRITE_TABLE, n << 2);
    fecha_quadro();
}

#ifdef MEDE
void marca(u8 k);
#else
#define marca(k)
#endif
void tela_passo(void) { extern void facho_passo(void); copia_ja(); atualiza_brilho(); atualiza_tinta(); atualiza_mat(); atualiza_seca(); facho_passo(); cortina_quadro(); creditos_quadro(); quadros_jogo++; }       // passo do jogo que nao e desenhado (main.c): as luzes andam assim mesmo

u16 neve_sprites(u16 n);
static s16 leve_cx, leve_cy, leve_x[3], leve_y[3]; static u8 leve_ini, leve_fim, leve_vai;       // onde tudo estava na ultima imagem inteira; leve_vai: a imagem leve ainda espera o intervalo
void quadro(void)
{
    u16 n; static u8 pulou; u8 k;
    if (em_batalha && !pulou && luta_pressa()) { pulou = TRUE; atualiza_brilho(); atualiza_tinta(); atualiza_mat(); fecha_quadro(); return; }
    pulou = FALSE;
    if (!leve_vai) copia_ja();
    atualiza_brilho();
    atualiza_tinta();
    atualiza_mat();
    atualiza_seca();
    if (pendente) sinal_liga();
    cores_ja();
    facho_quadro(); creditos_quadro(); cortina_quadro(); n = facho_sprites(creditos_sprites(mascara_caixa(desenha_texto(batalha_sprites(0)))));
    marca(4);
    { extern u16 desenha_linhas; const u16 v0 = GET_VCOUNTER; leve_ini = n; n = desenha_objetos(n); leve_fim = n; { extern u16 facho_atras(u16 n); n = facho_atras(n); } if (em_batalha) n = golpe_sprites(n, TRUE); n = luz_sprites(neve_sprites(n)); desenha_linhas = (GET_VCOUNTER - v0) & 255; }
    marca(5);
    if (!em_batalha) for (leve_cx = cam_x, leve_cy = cam_y, k = 0; k < 3; k++) { const u8 q = k ? seguidor[k - 1] : lider; if (q != NADA) { leve_x[k] = OBJP(q)->x >> 4; leve_y[k] = OBJP(q)->y >> 4; } }
    sinal_manda = FALSE; fecha_sprites(n); leve_vai = FALSE;
}

// Cena pesada (a Feira cheia, com o Crono correndo): desenhar todo mundo de novo nao cabe em cada quadro da TV. Entao, num quadro sim e num nao, a imagem e a anterior levada para o lugar
// certo: o cenario rola, as pessoas vao junto com ele, e quem o jogador leva (o lider e os dois que o seguem) anda o que andou de verdade. O olho ve o movimento a 60 por segundo; so a troca
// de pose fica para o quadro seguinte. A lista de sprites vai de uma memoria a parte, porque o desenho do quadro seguinte ja comeca enquanto esta espera o intervalo (29/12/2026)
void quadro_leve(void)
{
    copia_ja();
    u16 n = n_sprites ? n_sprites : 1; u16 *const b = rola_temp(n << 2);
    if (b)
    {
        const u16 *s = (const u16 *)vdpSpriteCache; u16 *d = b, i, de[3], n_[3]; s16 dx[3], dy[3]; const s16 cx = leve_cx - cam_x, cy = leve_cy - cam_y; u8 k, q = 0;
        for (k = 0; k < 3; k++)
        {
            const u8 z = k ? seguidor[k - 1] : lider; const Objeto *o; if (z == NADA) continue;
            o = OBJP(z); de[q] = o->tile; n_[q] = o->pedacos; dx[q] = cx + (o->x >> 4) - leve_x[k]; dy[q] = cy + (o->y >> 4) - leve_y[k];
            if ((u16)(dx[q] - cx + 12) > 24 || (u16)(dy[q] - cy + 12) > 24) continue;      // nao foi um passo: trocou o lider, ou alguem foi posto em outro lugar
            q++;
        }
        for (i = 0; i < n; i++)
        {
            u16 y = *s++, l = *s++, a = *s++, x = *s++;
            if (i >= leve_ini && i < leve_fim)
            {
                const u16 t = a & 0x7FF; s16 mx = cx, my = cy;
                for (k = 0; k < q; k++) if ((u16)(t - de[k]) < n_[k]) { mx = dx[k]; my = dy[k]; break; }
                y += my; x += mx;
            }
            *d++ = y; *d++ = l; *d++ = a; *d++ = x;
        }
        asm volatile("" : : "a" (b) : "memory");
        poe_copia(b, VDP_SPRITE_TABLE, n << 2);
    }
    fecha_quadro(); quadros_jogo--;        // o passo ja foi contado em tela_passo()
    leve_vai = pendente;
}

void tela_inicia(void)
{
    VDP_setScreenWidth256();                // a mesma largura de tela do SNES
    VDP_setPlaneSize(64, 32, TRUE);
    VDP_setWindowOff();
    VDP_setHilightShadow(TRUE);
    fundo_reg = VDP_getBGBAddress() >> 13;
    DMA_doVRamFill(VAZIO, 0x1000, 0, 1);
    VDP_waitDMACompletion();
    VDP_setAutoInc(2);
    SYS_setHIntCallback(corte_linha);
    SYS_setVIntCallback(corte_quadro);
    PAL_setColors(0, palette_black, 64, CPU);
}

// tamanho:
#pragma GCC optimize ("Os", "no-tree-loop-distribute-patterns")
// As cenas de Mode 7 dentro do jogo: o comando FF n do roteiro (n < 0x90, C0:3FAF; e 9B) escurece, toca a cena e abre a cena que o DD marcou (ou a mesma, sem DD).
// O modulo esta em src/m7 (veio de modo7/); aqui fica so o que ele pede ao jogo: memoria, bancos, som e a volta da tela.
#include "jogo.h"
#include "menu_mapa.h"
extern u32 menu_texto[];
extern u8 corrida_volta[4]; extern u16 musica_anda(void);
extern u16 m7_cena(u16 n, u16 era, u16 abertas); extern bool m7_abre(void); extern void m7_fecha(void); extern u16 m7_pontos(void);
extern u16 filme_pula; extern void (*filme_toca)(u16);
extern void fita_solta(void);
// bancos (ferramentas/m7_dados.py): corrida, tunel e objeto em BANCO(70) e BANCO(71); filmes em BANCO(76), BANCO(77) e BANCO(78); FF 9B em BANCO(72)
static const u8 vagas_corrida[4] = {0, 0, 70, 71}, vagas_filme[4] = {76, 77, 78, 0}, vagas_gate[4] = {72, 0, 0, 0};
extern const u8 *gate_grupo;
__attribute__((used, externally_visible)) vu16 m7_vezes, m7_livre, m7_erro;     // para os testes: cenas tocadas, memoria livre depois, 1 = faltou memoria

void corrida_musica(u16 n) { toca_musica(n); }
static vu16 pedido;                         // efeito que a cena pediu dentro da interrupcao da TV: toca na volta seguinte do laco. Tocar la dentro atrasava as trocas de linha e o quadro saia torto
void corrida_efeito(u16 n) { pedido = n + 1; }
extern void efeito_quadro(void);
static void som_volta(void) { const u16 p = pedido; if (p) { pedido = 0; efeito(p - 1); } som_quadro(); efeito_quadro(); }       // uma vez por quadro
// o modulo pergunta a cada volta se alguem quer sair: aqui ninguem sai, mas e a hora do som do jogo (uma vez por quadro)
bool bancada_sai_com(u16 j) { static u16 ult; const u16 t = vtimer; (void)j; if (t != ult) { ult = t; som_volta(); } return FALSE; }
bool bancada_sai(void) { return bancada_sai_com(0); }

// No lugar das rotinas da SGDK (o makefile troca os nomes): as dela trazem 1 KB de memoria fixa
bool m7_espera(void)
{
    while (GET_VCOUNTER >= 224); while (GET_VCOUNTER < 224);      // pela linha: com a tela apagada o aviso de intervalo fica sempre ligado
    DMA_flushQueue(); JOY_update(); som_volta(); return TRUE;
}
void m7_some(u16 de, u16 ate, u16 quadros, bool solto)       // as cores vao a preto por igual
{
    u16 era[64], c[64], i, k; (void)solto; PAL_getColors(0, era, 64);
    for (k = quadros; k--;)
    {
        for (i = de; i <= ate; i++) { const u16 v = era[i]; c[i] = divu(mulu(v >> 9 & 7, k) + (quadros >> 1), quadros) << 9 | divu(mulu(v >> 5 & 7, k) + (quadros >> 1), quadros) << 5 | divu(mulu(v >> 1 & 7, k) + (quadros >> 1), quadros) << 1; }
        m7_espera(); for (i = de; i <= ate; i++) PAL_setColor(i, c[i]);
    }
}

extern void regras_premio(u16 vence, u16 metade, u8 *volta);      // 7E0380 a 0383: quem ganhou, o premio e os pontos (da ROM: ferramentas/corrida_regras.py)

// A fila e a memoria das copias, no comeco do monte e sem buraco: devolve as duas antes de pedir. Antes cada uma era trocada por vez, a nova entrava atras da outra, e a chamada ia repetida para
// a memoria assentar. No tunel sobrava assim mesmo um buraco de 514 bytes, e ele cabia por 2: umas variaveis a mais no jogo, m7_abre recusava e a viagem pulava o tunel [CERTO: 82 e 107, 29/12/2026]
void memoria_dma(u16 fila, u16 dados)
{

    if (dmaQueues) MEM_free(dmaQueues);
    if (dmaDataBuffer) MEM_free(dmaDataBuffer);
    dmaQueues = NULL; dmaDataBuffer = NULL; MEM_pack();
    DMA_setMaxQueueSize(fila); DMA_setBufferSize(dados); MEM_pack();
}

extern u32 demo_desde;
u16 m7_passa(u16 n)                        // com a tela ja preta. Na volta a tela esta apagada e quem chama abre a cena seguinte
{
    u16 r = 0; const u16 musica = musica_anda(); const u32 chamou = vtimer;
    liga_cortes(FALSE); DMA_flushQueue(); DMA_waitCompletion();
    SYS_setHIntCallback(NULL); SYS_setVIntCallback(NULL);
    objetos_solta(); fita_solta();
    memoria_dma(32, 2048);
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0); VDP_setVerticalScroll(BG_A, 0); VDP_setVerticalScroll(BG_B, 0);      // o jogo mostra as cenas uma linha acima
    abre_cena(n == 0x9B ? vagas_gate : n == 0 || n == 9 || n == 0x24 || n == 0x60 || n >= 0x80 ? vagas_corrida : vagas_filme);
    if (m7_abre())
    {
        pedido = 0;
        filme_toca = corrida_efeito; demo_desde = chamou;
        if (n == 0x2A) filme_pula = musica > 1000 ? musica - 1000 : 0; else if (n == 0x2B) filme_pula = musica > 700 ? musica - 700 : 0;
        gate_grupo = grupo;                  // FF 9B mostra o grupo do jogador, na ordem dele
        r = m7_cena(n, corrida_volta[2] + 1, 0);
        VDP_setHInterrupt(FALSE); SYS_setHIntCallback(NULL); SYS_setVIntCallback(NULL);       // antes de devolver a memoria: as interrupcoes da cena escrevem nela
        if (n == 0x61) corrida_volta[2]++;       // a proxima pagina de nomes (7E:0382)
        if (n == 0 || n == 9) regras_premio(r, m7_pontos(), corrida_volta);
        m7_fecha();
    }
    else m7_erro++;
    m7_vezes++;
    if (n == 7 || r == 0xFFFE) SYS_hardReset();          // a derrota para Lavos (e as telas que so a demonstracao usa) voltam ao comeco de tudo, como no SNES
    VDP_setEnable(FALSE);
    memoria_dma(320, 6144);
    fita_reserva(); MEM_pack(); m7_livre = MEM_getLargestFreeBlock();
    memset(menu_texto, 0, MENU_TEXTO); memset(paleta, 0, 128);
    VDP_setHInterrupt(FALSE); VDP_setHIntCounter(0); VDP_setBackgroundColor(0);
    VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_PLANE);
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0); VDP_setVerticalScroll(BG_A, 0); VDP_setVerticalScroll(BG_B, 0);
    DMA_doVRamFill(0, 0, 0, 1); VDP_waitDMACompletion();                 // o desenho 0 e o vazio do jogo, e os 16 primeiros sao as cores lisas do SGDK: a cena passou por cima
    { u16 i; for (i = 1; i < 16; i++) VDP_fillTileData(i | i << 4, i, 1, TRUE); }
    if (cena) abre_cena(cena->bancos);                   // as tabelas da cena velha, que os quadros ate a cena nova ainda leem, moram no banco dela
    VDP_setAutoInc(2); tela_inicia(); fecha_sprites(0); VDP_setEnable(TRUE); return r;
}

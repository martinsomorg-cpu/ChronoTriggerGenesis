// GPKT: laco principal e troca de cenas.
#include "jogo.h"

u32 ouro;
__attribute__((used, externally_visible)) volatile u8 loja_teste;      // DEPURACAO: n + 1 = abre a loja n no campo
vu16 tam_obj;                               // para o robo de teste
const Cena *cena;
vu16 cena_atual;                            // para o robo
#define SONO 271                            // cena toda preta
static u8 saindo;
u16 cena_anterior;           // SNES $0105: a cena de onde o grupo veio (comando 49)
u8 ja_jogou;                 // o jogador ja teve o controle: dai em diante a troca de cena tem o preto do SNES (a abertura fica como foi aprovada)
u8 recomecar;                // saindo: a tela escurece enquanto o Hero1 ainda anda
static struct {u16 cena; u8 dir, desvio, x, y;} destino;

static const Cena *acha_cena(u16 n)
{
    u16 i;
    for (i = 0; i < N_CENAS; i++) if (cenas[i].numero == n) return &cenas[i];
    return NULL;
}

u8 existe_cena(u16 n) { return acha_cena(n) != NULL; }

// Quadros de preto do SNES depois de a cena mudar (0x100), ate a luz comecar; o controle volta quando a luz acaba (12 quadros depois)
// [CERTO: out/trocas.txt, TROCA=1 do out/anda.py]. Cenas nao medidas: 44, a media [SUPOSICAO]. O nosso ainda leva 2 quadros a mais ate o
// primeiro ponto aceso: sai da conta. 122 -> 468 tem 31 a mais (a musica troca da 7 para a 12); 198: o roteiro pede a musica 22 no escuro
static u16 preto_snes(u16 de)
{
    static const u16 medido[][3] = {{122, 468, 66}, {0, 468, 35}, {0, 120, 45}, {0, 131, 48}, {0, 132, 47}, {0, 198, 80}};
    u16 i;
    for (i = 0; i < sizeof(medido) / 6; i++) if (medido[i][1] == cena_atual && (!medido[i][0] || medido[i][0] == de)) return medido[i][2] - 2;
    return 44 - 2;
}

static void entra(u8 luz)                   // luz 0 = fica no escuro
{
    Objeto *c;
    u8 i;
    const u16 de = cena_atual;
    cena_anterior = de;
    liga_cortes(FALSE);
    cena_atual = destino.cena;
    if (E_MUNDO(cena_atual))
    {
        const Entrada *e = mundo(cena_atual - MUNDO, destino.x, destino.y, destino.dir);
        cena_atual = destino.cena = e->cena; destino.dir = e->dir; destino.desvio = e->desvio; destino.x = e->px; destino.y = e->py;
    }
    DMA_flushQueue();
    cena = acha_cena(cena_atual);
    const u32 t0 = vtimer;
    laco_para();                            // o efeito em laco esta no banco da cena que sai
    abre_cena(cena->bancos);
    cam_x = cena->cam_x; cam_y = cena->cam_y;
    objetos_limpa();
    batalha_limpa();
    if (cena_atual == 5 || cena_atual == 439)       // praca da Feira: a gente passeia cada um por si
    {                                       // Os roteiros de todos rodam de 4 em 4 quadros, e juntos no mesmo quadro passam do tempo
        u16 i;                              // do Mega Drive (o jogo engasgava 1 quadro em 5 ao andar). Cada um comeca 0 a 3 quadros
        for (i = 4; i < MAX_OBJ; i++) obj[i].conta = (i & 3) + 1;     // depois, e o peso se divide; o grupo (1 a 3) e a cena (0) nao mudam
    }
    fala_limpa();
    estado = 0; rem_n = 0;
    clareia(0, 0);
    if (lider == NADA) lider = 1;
    c = &obj[cena->roteiro->hero1];
    c->x = destino.x * 256 + (destino.desvio & 1 ? 0 : 128);
    c->y = destino.y * 256 + (destino.desvio & 2 ? 127 : 255);
    c->dir = destino.dir;
    clareia(luz, 1);
    quadros_jogo = 0;
    if (cena->musica != 255) toca_musica(cena->musica);    // a musica do cabecalho da cena, na tela preta, antes dos roteiros (medido no SNES ao entrar na Feira) [CERTO]
    roteiros_inicia();
    if (cena->rola) rola_inicia();
    VDP_setEnable(FALSE);
    carrega_cenario();
    VDP_setEnable(TRUE);
    if (cena_atual == SONO) for (i = 0; i < 37; i++) { som_quadro(); quadro(); }    // o sono dura o mesmo que no original (medido)
    for (i = 0; i < 4; i++) { move_objetos(); }
    if (luz && ja_jogou)                    // o autor, 16/12/2026: preto e volta do controle iguais ao SNES nas trocas do jogo
    {
        const u32 ate = t0 + preto_snes(de);
        clareia(0, 0);
        while ((s32)(vtimer - ate) < 0) { som_quadro(); fecha_quadro(); }
        clareia(luz, 1);
    }
    liga_cortes(TRUE);
    quadros_jogo = 0;                       // a troca de cena (tela preta) nao entra na medicao
}

void muda_cena(u16 qual, u8 dir, u8 desvio, u8 x, u8 y)
{
    if (saindo || recomecar) return;
    if (!E_MUNDO(qual) && !acha_cena(qual))                   // ainda nao feita: avisa e recomeca
    {
        explora = FALSE;
        fala(FALA_FIM, NULL, 2, 0);
        recomecar = TRUE;
        return;
    }
    destino.cena = qual; destino.dir = dir; destino.desvio = desvio; destino.x = x; destino.y = y;
    saindo = 16;
    clareia(0, 1);
}

void da_nome(u8 heroi)                      // tempos medidos no original: some em 15 quadros, 26 no preto; na volta, 38
{
    u16 i;
    u32 t;
    clareia(0, 1);
    while (brilho) { som_quadro(); quadro(); }
    t = vtimer;
    liga_cortes(FALSE);
    VDP_setVerticalScroll(BG_A, 0); VDP_setVerticalScroll(BG_B, 0); VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0);
    nomeia(heroi, t + 25);
    t = vtimer;
    VDP_setEnable(FALSE);
    carrega_cenario(); clareia(0, 0);
    VDP_setEnable(TRUE);
    liga_cortes(TRUE);
    for (i = 0; i < n_obj; i++) obj[i].carregado = 0xFFFF;
    quadros_jogo = 0;
    while (vtimer - t < 36) { som_quadro(); quadro(); }
    clareia(15, 1);
    while (clareando()) { som_quadro(); quadro(); }
    quadros_jogo = 0;
}

static void saidas(void)
{
    const Objeto *c = &obj[lider];
    const Saida *s = cena->saidas;
    u8 i, x = c->x >> 8, y = c->y >> 8;
    if (saindo || recomecar || !explora || fala_estado || lider == NADA) return;
    for (i = 0; i < cena->n_saidas; i++, s++)
        if (x >= s->x && x < s->x + s->larg && y >= s->y && y < s->y + s->alt)
        {
            muda_cena(s->cena, s->dir, s->desvio, s->px, s->py);
            return;
        }
}

static void espera_no_escuro(u32 ate)
{
    do { som_quadro(); atualiza_fala(); quadro(); } while (fala_estado || (s32)(vtimer - ate) < 0);
}

// Depois do voo: so o sino e a mae chamando, com a tela preta; o quarto aparece quando a conversa acaba. Tempos do original.
static void comeca_historia(void)
{
    memset(mem, 0, sizeof(mem));
    ouro = 400;                             // como no original (medido)
    jogo_inicio = vtimer;
    mem[0x54] = 0x80; mem[0x1CE] = 1; mem[0x1DF] = 0x80;
    memset(grupo, NADA, 3); grupo[0] = 0; memset(reserva, NADA, 6);    // so o Hero1 e sem itens, como no SNES (fim_nome.sta) [CERTO]
    memset(item_num, 0, 256); memset(item_qtd, 0, 256);
    batalha_novo_jogo();     // o que a cena 0 (roteiro 23) grava no novo jogo: 65 07 54, 4B 7F01CD 0100, 4A 7F01DF 80 [CERTO]
    recomecar = 0; saindo = 0; ja_jogou = FALSE;
    const u32 t = vtimer;
    toca_musica(18);
    destino.cena = 2; destino.dir = CIMA; destino.desvio = 0; destino.x = 26; destino.y = 8;
    entra(0);
    volume_musica(0, 51);                   // no original a primeira batida do sino ainda soa baixa, de longe; a segunda, cheia
    espera_no_escuro(t + 165);
    volume_musica(0, 255);
    espera_no_escuro(t + 255);
    fala(FALA_ACORDA, NULL, 1, 0);
    espera_no_escuro(0);
    espera_no_escuro(vtimer + 32);
    toca_musica(0);
    espera_no_escuro(vtimer + 219);
    clareia(15, 1);
    quadros_jogo = 0; atrasos = pior_linha = 0;
}

u16 acende;                                 // quadros no escuro com os roteiros rodando antes de clarear (chegada pelo portal)

static void sai_da_cena(void)
{
    if (acende && !--acende) clareia(15, 1);
    Objeto *c = &obj[lider];
    if (!saindo) return;
    if (saindo > 8)                         // ainda da uns passos enquanto escurece
    {
        c->x += c->dir == ESQ ? -16 : c->dir == DIR ? 16 : 0;
        c->y += c->dir == CIMA ? -16 : c->dir == BAIXO ? 16 : 0;
    }
    if (!--saindo)
    {
        // a primeira viagem (Maquina1 da Feira, cena 8) tem o tunel inteiro; pelo portal, o SNES mostra so 164 quadros dele (o tunel da fita comeca no 12856) [CERTO: out/t113_s, 2872 a 3036]
        if (tunel) { tunel = FALSE; fita_ate = cena_atual == 8 ? 0 : 12856 + 164; fita_toca(ROM_FITA_TUNEL, FALSE, 12718);
                     // depois, 140 quadros pretos ate a cena (out/t113_s, 3037 a 3177)
                     if (fita_ate) { const u32 ate = vtimer + 59 + 66; while ((s32)(vtimer - ate) < 0) { som_quadro(); fecha_quadro(); } fita_ate = 0; entra(0); acende = 1; return; }     // os roteiros da chegada comecam junto com a luz: no SNES o 1o D9 vem 67 quadros depois de clarear (o AD 10 = 64) [CERTO: out/pt_s_all.txt]
                   }      // tunel do tempo, gravado do original (cenas_fita.py, TUNEL: a fita conta os quadros do original, e o tunel comeca no 12720)
        entra(15);
    }
}

// Titulo e demonstracao em roda ate o jogador apertar um botao; depois as escolhas e o voo sobre o mapa. Tempos contados do botao.
static void abertura(void)
{
    s16 pula = 0;
    u8 fim;
    toca_musica(0);
    while ((fim = fita_toca(ROM_FITA_DEMO, TRUE, pula)) != FITA_MENU)
        pula = fim == FITA_TITULO ? fita_pula : 0;
    menus(fita_aperto + 139);
    fita_toca(ROM_FITA_VOO, FALSE, 7);
}

#ifdef MEDE                                  // medicao de desenvolvimento: linhas de TV gastas em cada parte do quadro (make EXTRA_FLAGS=-DMEDE)
vu32 fases[24];
vu16 inicio_linha;
static u32 marca_antes;
void marca(u8 k) { const u16 v = GET_VCOUNTER; const u32 t = vtimer * 262 + (v >= 224 ? v - 224 : v + 38); if (t > marca_antes && t - marca_antes < 2000) fases[k] += t - marca_antes; marca_antes = t; }
#else
#define marca(k)
#endif

int main(bool reinicio)
{
    tam_obj = sizeof(Objeto);
    MEM_pack();
    fita_reserva();
    DMA_setMaxQueueSize(320);               // de uma vez, no comeco: a fita precisa de 320, e trocar depois picava a memoria (a fita ficava sem os 18 KB dela)
    DMA_setBufferSize(6144);                // em bytes: 3.072 palavras; o maior uso e de 2.816 (cenario parado, BG_A e BG_B no mesmo quadro). O padrao gastava 2 KB a mais
    MEM_pack();
    bancos_inicia();
    nomes_inicia();
    if (!reinicio) SYS_disableInts();
    SYS_enableInts();
    JOY_update();
    if (JOY_readJoypad(JOY_1) & BUTTON_B) { som_inicia(); tela_de_sons(); }
    tela_inicia();
    som_inicia();
    abertura();
    comeca_historia();
    while (TRUE)
    {
        marca(7);
#ifdef MEDE
        { const u16 v = GET_VCOUNTER; inicio_linha = v >= 224 ? v - 224 : v + 38; }
#endif
        if (em_batalha) batalha_quadro();
        else if (!saindo)
        {
            saidas();
            marca(11);
            if ((botoes_novos & BUTTON_A) && !acende) conversa();
            else if ((botoes_novos & BUTTON_X) && !acende && explora && !fala_estado && !clareando() && lider != NADA && !trava_jogador) menu_jogo();
            else if (loja_teste && explora && !fala_estado && !clareando()) { const u8 n = loja_teste - 1; loja_teste = 0; loja_jogo(n); }   // DEPURACAO (parte 11): out/loja_md29.py abre a loja n
            roteiros_roda();
        }
        marca(0);
        atualiza_fala();
        if (recomecar && !fala_estado) comeca_historia();
        sai_da_cena();
        marca(1);
        move_objetos();
        marca(2);
        rola_quadro();
        marca(3);
        som_quadro();
        marca(4);
        quadro();
    }
}

// tamanho:
#pragma GCC optimize ("Os", "no-tree-loop-distribute-patterns")
// CTMD: laco principal e troca de cenas.
#include "jogo.h"

u32 ouro;
__attribute__((used, externally_visible)) volatile u8 loja_teste;      // DEPURACAO: n + 1 = abre a loja n no campo
vu16 tam_obj;                               // para o robo de teste
static const Cena cena_nenhuma;                // antes da primeira cena (logotipo, titulo) a cena e uma vazia: com ponteiro zero, quem olhava cena->rola lia os vetores do comeco da ROM como se fossem um mapa
const Cena *cena = &cena_nenhuma; u8 fita_on;                  // uma fita tocou depois desta cena: ela nao manda mais na tela
vu16 cena_atual;                            // para o robo
#define SONO 271                            // cena toda preta
u8 saindo; static u8 chega_escuro;
u8 lugar_ant[8];
u16 cena_anterior;           // SNES $0105: a cena de onde o grupo veio (comando 49)
u8 ja_jogou;                 // o jogador ja teve o controle: dai em diante a troca de cena tem o preto do SNES (a abertura fica como foi aprovada)
u8 recomecar;                // saindo: a tela escurece enquanto o Crono ainda anda
struct Destino destino;

static const Cena *acha_cena(u16 n)
{
    u16 i;
    for (i = 0; i < N_CENAS; i++) if (cenas[i].numero == n) return &cenas[i];
    return NULL;
}

u8 existe_cena(u16 n) { return acha_cena(n) != NULL; }

// Quadros de preto do SNES depois de a cena mudar (0x100) ate os roteiros comecarem: a carga de cada cena, mais a da musica quando ela troca [CERTO:, 499 cenas]
#include "preto.h"
static u16 preto_snes(u8 musica_antes)
{
    const u8 m = musica_tocando(); u16 q = cena_atual < 512 ? preto_cena[cena_atual] : 35;
    if (m != musica_antes && m < sizeof(preto_musica)) q += preto_musica[m];
    return q;
}

struct Entrada_cena entrada;
static u8 veio_do_arquivo;                  // o lugar de volta ja veio do arquivo
static void entra(u8 luz)                   // luz 0 = fica no escuro
{
    u8 i;
    const u16 de = cena_atual; const u8 musica_antes = musica_tocando();
    if (!veio_do_arquivo && !E_MUNDO(de)) { cena_anterior = de; if (lider != NADA) { lugar_ant[0] = OBJP(lider)->x >> 8; lugar_ant[1] = OBJP(lider)->y >> 8; lugar_ant[2] = OBJP(lider)->dir ^ 1; } }
    guarda_alturas();
    const u8 do_arquivo = veio_do_arquivo; if (do_arquivo) { extern u8 mr_config1e; volume_musica(0, 255); mr_config1e = config[0x1E]; }      // o titulo deixa a musica em zero
    veio_do_arquivo = FALSE; n_cen_pecas = n_cen_col = 0;            // pecas do cenario velho ainda na fila (passo a mais, sem desenho): cairiam por cima da cena nova
    liga_cortes(FALSE);
    cena_atual = destino.cena; cor_limpa();      // ja no escuro: o branco do fim da ultima luta nao passa para a cena 503, que abre pelo caminho dos mapas
    while (E_MUNDO(cena_atual))             // de um mapa a Epoch vai direto para outro
    {
        const u16 mundo_visto = cena_atual; const Entrada *e = mundo(cena_atual - MUNDO, destino.x, destino.y, destino.dir);
        cena_atual = destino.cena = e->cena; destino.dir = e->dir; destino.desvio = e->desvio; destino.x = e->px; destino.y = e->py;
        cena_anterior = mundo_visto; lugar_ant[0] = mundo_x >> 3; lugar_ant[1] = mundo_y >> 3; lugar_ant[2] = mundo_lado() ^ 1;      // C2:24A0: do mapa tambem se guarda o lugar de volta
    }
    lugar_ant[3] = cena_atual; lugar_ant[4] = cena_atual >> 8; lugar_ant[5] = destino.x; lugar_ant[6] = destino.y; lugar_ant[7] = destino.dir | destino.desvio << 2;
    DMA_flushQueue();
    cena = acha_cena(cena_atual); fita_on = FALSE;
    const u32 t0 = vtimer;
    abre_cena(cena->bancos);
    cam_x = cena->cam_x; cam_y = cena->cam_y;
    objetos_limpa();
    batalha_limpa();
    if (cena_atual == 5 || cena_atual == 439)       // praca da Feira: a gente passeia cada um por si
    {                                       // Os roteiros de todos rodam de 4 em 4 quadros, e juntos no mesmo quadro passam do tempo
        u16 i;                              // do Mega Drive (o jogo engasgava 1 quadro em 5 ao andar). Cada um comeca 0 a 3 quadros
        for (i = 4; i < MAX_OBJ; i++) OBJP(i)->conta = (i & 3) + 1;     // depois, e o peso se divide; o grupo (1 a 3) e a cena (0) nao mudam
    }
    fala_limpa();
    estado = 0; areas_limpa(); cor_limpa();
    clareia(0, 0);
    entrada.x = destino.x * 256 + (destino.desvio & 1 ? 0 : 128);       // quem lidera nasce aqui (roteiro.c, 57)
    entrada.y = destino.y * 256 + (destino.desvio & 2 ? 127 : 255);
    entrada.dir = destino.dir;
    clareia(luz, 1);
    quadros_jogo = 0;
    if (mem[0x1ED] && do_arquivo) { volume_musica(0, 255); if (config[0x1E]) toca_musica(config[0x1E]); }      // carregou um jogo salvo com a musica presa pelo roteiro (cela da prisao, 29): toca a que ficou guardada em 7E:29AE
    if (!mem[0x1ED]) { volume_da_cena(); if (cena->musica != 255) toca_musica(cena->musica); }     // 1ED: na demonstracao a cena nao troca a musica (C0:1B53)
       // a musica do cabecalho da cena, na tela preta, antes dos roteiros (medido no SNES ao entrar na Feira) [CERTO]
    rola_limites();
    roteiros_inicia(); clareia(luz, 1);     // F0 na preparacao (205 e 206) nao vale: a luz da entrada vem depois dela [CERTO: SNES, 7E:0119 e 011B]
    if (cena->rola) rola_inicia();
    VDP_setEnable(FALSE);
    carrega_cenario();
    { extern u8 tinta_agora(void); extern void conta_sombra(void); if (cena->rola && tinta_agora()) conta_sombra(); }     // o roteiro pos cor na tela antes do cenario
    VDP_setEnable(TRUE);
    for (i = 0; i < 4; i++) { move_objetos(); }
    if (luz && (ja_jogou || mem[0x1ED]))                    // autor, 16/12/2026: preto e volta do controle iguais ao SNES nas trocas do jogo
    {
        const u32 ate = t0 + preto_snes(musica_antes);
        clareia(0, 0);
        while ((s32)(vtimer - ate) < 0) { som_quadro(); fecha_quadro(); }
        clareia(luz, 1);
    }
    if (cortina_vem()) clareia_tarde(8);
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
    saindo = brilho + 1;                    // escurece 1 degrau por quadro: ja no escuro, nao ha o que esperar (433, na demonstracao)
    clareia(0, 1);
}

static void saidas(void)
{
    const Saida *s = cena->saidas;
    u8 i, x = pisou_x, y = pisou_y;
    if (saindo || recomecar || lider == NADA || !pisou) return;       // so um passo do jogador tira da cena (C0:9C5C): nascer em cima da saida, nao [CERTO]
    for (i = 0; i < cena->n_saidas; i++, s++)
        if (x >= s->x && x < s->x + s->larg && y >= s->y && y < s->y + s->alt)
        {
            muda_cena(s->cena, s->dir, s->desvio, s->px, s->py);
            return;
        }
}

void chega_preta(bool sim) { chega_escuro = sim; }
void corta_cena(bool escuro)                // DF e E1: troca ja neste quadro
{
    if (!saindo) return;
    saindo = 1; chega_escuro = escuro;
}

// Depois do voo: so o sino e a mae chamando, com a tela preta; o quarto aparece quando a conversa acaba. Tempos do original.
static u16 oficina_ponto;                    // 0x100 | ponto da historia, quando a cena de comeco foi escolhida em oficina.c
static void comeca_historia(void)
{
    const u8 mais = mem[0x1CF] & 0x10, golpes = mem[0x1E0];      // New Game +: C3:FBB9 grava 10 em 7F:01CF e C3:FB43 traz 7F:01E0; itens e fichas ja vieram do menu
    memset(mem, 0, sizeof(mem));
    ouro = 400;                             // como no original (medido)
    jogo_inicio = vtimer;
    mem[0x54] = 0x80; mem[0x1CE] = 1; mem[0x1DF] = 0x80;
    memset(grupo, NADA, 3); grupo[0] = 0; memset(reserva, NADA, 6); ENTROU = 0x80;    // so o Crono e sem itens, como no SNES (fim_nome.sta) [CERTO]
    if (mais) { mem[0x1CF] = 0x10; mem[0x1E0] = golpes; }
    else { memset(item_num, 0, 256); memset(item_qtd, 0, 256); batalha_novo_jogo(); }     // o que a cena 0 (roteiro 23) grava no novo jogo: 65 07 54, 4B 7F01CD 0100, 4A 7F01DF 80 [CERTO]
    recomecar = 0; saindo = 0; ja_jogou = FALSE;
    if (oficina_ponto)                      // oficina.c: segurar C ao ligar escolhe a cena. Sem lugar escolhido, a primeira saida dela
    {
        const Cena *c = E_MUNDO(destino.cena) ? NULL : acha_cena(destino.cena);
        if (c && !(destino.x | destino.y)) { abre_cena(c->bancos); if (c->n_saidas) { destino.x = c->saidas->x; destino.y = c->saidas->y; } else { destino.x = c->larg >> 1; destino.y = c->alt >> 1; } }
        mem[0] = oficina_ponto; oficina_ponto = 0; ja_jogou = TRUE; entra(15); quadros_jogo = 0; atrasos = pior_linha = 0; return;
    }
    ja_jogou = TRUE; destino.cena = SONO; destino.dir = destino.desvio = 0; destino.x = destino.y = 8;       // do voo o SNES vai para a 271 (8, 8): o sino, as falas e a ida para o quarto sao do roteiro dela [CERTO: 7E:0100, 27/12]
    entra(15);
    quadros_jogo = 0; atrasos = pior_linha = 0;
}

static void titulo(void);
static u8 fita_trecho(u16 n)                // FF 60 e FF 63, so na demonstracao: a corrida (motor) e o palacio (gravado). TRUE = apertaram um botao: volta ao titulo
{
    if (n == 0x60)                          // a corrida roda no motor de Mode 7 (cena_demonstra): 420 quadros ao todo
    {
        const u32 t = vtimer; const u16 q = m7_passa(n);
        while (vtimer - t < (q ? q - 25 + 40 : 420)) { som_quadro(); fecha_quadro(); }
        if (!q) return FALSE;
        volume_musica(0, 0); toca_musica(0); efeito(255);
    }
    else if (fita_toca(ROM_FITA_PALACIO, 4, 0) != FITA_TITULO) return FALSE;
    mem[0x62] = 0; destino.cena = 433; destino.x = destino.y = 0; destino.dir = destino.desvio = 0; return TRUE;
}
u16 acende;                                 // quadros no escuro com os roteiros rodando antes de clarear (chegada pelo portal)

static void sai_da_cena(void)
{
    if (acende && !--acende) clareia(15, 1);
    if (!saindo) return;                    // enquanto escurece, tudo continua: o jogador manda, os roteiros rodam (C0:1514) [CERTO: testes/anda_todas.py]
    if (!--saindo)
    {
        // a primeira viagem (FF 80, Telepod da Feira) entra na cena como as outras; pelo portal (FF 81 a 83), 140 quadros pretos ate a cena (out/t113_s, 3037 a 3177), e os roteiros da chegada comecam junto com a luz
        if (tunel)
        {
            const u8 n = tunel - 1; tunel = 0;
            if (n == 0x9B) { const u32 ate = vtimer + 60; while ((s32)(vtimer - ate) < 0) { som_quadro(); fecha_quadro(); } }      // o portal depois do Magus nao escurece antes: a sala fica 72 quadros parada na tela, contando a carga
            if (n == 2) { titulo(); return; }       // o titulo com o pendulo (cena 433)
            if (n == 0x60 || n == 0x63) fita_trecho(n); else
            m7_passa(n);
            if (n > 0x80 && n < 0x90) { const u32 ate = vtimer + 59 + 66; while ((s32)(vtimer - ate) < 0) { som_quadro(); fecha_quadro(); } entra(0); acende = 1; return; }
        }
        { const u8 luz = chega_escuro ? 0 : 15; chega_escuro = FALSE; entra(luz); }
    }
}

// O titulo com o pendulo (FF 02 da cena 433). Um botao leva aos arquivos ou ao jogo novo; sem ele vem a demonstracao, que o roteiro da 433 comanda cena por cena e que volta para ca no fim.
static void continua_jogo(void);
static void titulo(void)
{
    static u16 voltou = 51;                 // da segunda vez em diante, os quadros pretos do comeco ja passaram na troca de cena
    toca_musica(0);
    if (fita_toca(ROM_FITA_DEMO, 1, voltou) != FITA_MENU)
    {
        voltou = 126; memset(mem, 0, 512); mem[0x62] = 1;                            // a demonstracao: o roteiro da 433 segue do passo 1
        destino.cena = 433; destino.x = destino.y = 0; destino.dir = destino.desvio = 0; ja_jogou = FALSE; saindo = 0; entra(15); return;
    }
    if (jogo_salvo())                       // com arquivo, o original mostra a tela deles antes de tudo (C2:8D6A e 800E)
    {
        clareia(0, 0);
        if (menu_carrega()) { continua_jogo(); return; }
        jogo_novo();
    }
    else jogo_novo();
    fita_toca(ROM_FITA_VOO, FALSE, 7);
    comeca_historia();
}

static void continua_jogo(void)              // o arquivo aberto: a cena (ou o mapa do mundo) onde foi salvo
{
    recomecar = 0; saindo = 0; ja_jogou = TRUE;
    if (!E_MUNDO(destino.cena) && !acha_cena(destino.cena)) { destino.cena = MUNDO; destino.x = 0x30; destino.y = 0x1A; destino.dir = destino.desvio = 0; }     // arquivo do SNES, de um lugar que esta ROM ainda nao tem
    veio_do_arquivo = TRUE; entra(15);
    quadros_jogo = 0; atrasos = pior_linha = 0;
}

#ifdef MEDE                                  // medicao de desenvolvimento: linhas de TV gastas em cada parte do quadro (make EXTRA_FLAGS=-DMEDE)
void *objetos_memoria_golpe(void);
__attribute__((used, externally_visible)) vu16 fases[24];      // linhas de TV somadas por trecho do quadro
vu16 inicio_linha;
static u32 marca_antes;
void marca(u8 k) { const u16 v = GET_VCOUNTER; const u32 t = vtimer * 262 + (v >= 224 ? v - 224 : v + 38); if (t > marca_antes && t - marca_antes < 2000 && k < 24) fases[k] += t - marca_antes; marca_antes = t; }
#else
#define marca(k)
#endif

static bool segurado(u16 b)                 // apertado por 0,3 segundo ao ligar: quem perde a luta e aperta B varias vezes nao cai na tela de sons (achado do robo, cena 290)
{
    u8 i;
    for (i = 0; i < 18; i++) { if (!(JOY_readJoypad(JOY_1) & b)) return FALSE; waitMs(17); JOY_update(); }
    return TRUE;
}
#ifndef APERTADO
#define APERTADO 215
#endif
u16 comecou;                                // quando o passo comecou, sem contar a espera pelo intervalo da TV (copia_ja, em tela.c)
static u16 custo;                           // linhas de TV do ultimo passo com o desenho inteiro (262 = um quadro)
static bool passo_a_mais(u16 c)             // um passo do jogo sem desenho; FALSE: a cena mudou ou vai mudar
{
    botoes_novos = acao_nova = 0;
    saidas(); if (pendente) sinal_liga(); passo_lider(); sinal_manda = FALSE; roteiros_roda(); atualiza_fala(); sai_da_cena();
    if (em_batalha || saindo || recomecar || cena_atual != c) return FALSE;
    if (pendente) sinal_liga(); move_objetos(); sinal_manda = FALSE; rola_quadro(); return TRUE;
}

#include "sem_licenca.h"
int main(bool reinicio)
{
    extern void tela_passo(void), memoria_dma(u16 fila, u16 dados); extern vu8 conta_pal;
    conta_pal = IS_PAL_SYSTEM ? 5 : 0;
    tam_obj = sizeof(Objeto);
    // De uma vez, no comeco: a fita precisa de 320 pedidos na fila, e trocar depois picava a memoria (a fita ficava sem os 18 KB dela). 6.144 bytes: 3.072 palavras; o maior uso e de 2.816
    // (cenario parado, BG_A e BG_B no mesmo quadro). So depois a fita: a memoria fica igual a de depois do Mode 7, sem buraco. Com a fita antes, a fila so cabia se sobrassem exatos 5.122 bytes
    // no fim, e 4 bytes a mais de variaveis deixavam a tela preta [CERTO: medido em 28/12/2026]
    memoria_dma(320, 6144);
    fita_reserva(); MEM_pack();
    bancos_inicia();
    nomes_inicia();
#ifdef PROVA
    { extern void prova_nativas_(void), regras_chama(void (*f)(void)); extern u8 *regras_base; regras_base = (u8 *)fita_memoria() + 5548 + 4639; regras_chama(prova_nativas_); }
#endif
    JOY_update();
    if (segurado(BUTTON_B)) { som_inicia(); tela_de_sons(); }
    if (segurado(BUTTON_C)) { oficina_ponto = 0x100 | oficina(); }
    if (!oficina_ponto) sem_licenca();
    tela_inicia();
    som_inicia();
#ifdef PROVA_SRAM                            // testes: que jeito de memoria o cartucho tem (o numero fica nela)
    { extern u8 sram_jeito; extern void menu_sram_poe(u16, u8); jogo_salvo(); menu_sram_poe(0x6000, 0x40 + sram_jeito); menu_sram_poe(0x6001, 0x77); }
#endif
    if (oficina_ponto) comeca_historia(); else titulo();      // oficina.c: segurar C ao ligar escolhe a cena
    while (TRUE)
    {
        marca(7); comecou = linhas_agora();
#ifdef MEDE
        { const u16 v = GET_VCOUNTER; inicio_linha = v >= 224 ? v - 224 : v + 38; }
#endif
        if (em_batalha) batalha_quadro();
        else
        {
            saidas();
            if (pendente) sinal_liga(); passo_lider(); sinal_manda = FALSE;
            marca(11);
            if (acao_nova || (botoes_novos & BUTTON_START) || loja_teste) copia_ja();
            if ((acao_nova & AC_OK) && !acende) conversa();
            else if ((botoes_novos & BUTTON_START) && !saindo && explora && !sem_pausa && !acende && !clareando())      // Start para o jogo, com metade da luz, ate o proximo Start (C0:18ED)
            {
                const u8 b = brilho;
                clareia(b >> 1, 0);
                const u32 v0 = vtimer;
                do { som_quadro(); quadro(); } while (!(botoes_novos & BUTTON_START));
                clareia(b, 0); botoes_novos = 0; jogo_inicio += vtimer - v0;      // o relogio do jogo tambem para (7E:0407)
            }
            else if ((acao_nova & AC_TROCA) && mem[0] >= 0x49 && !saindo && !sem_menu && !acende && explora && !fala_estado && !clareando() && lider != NADA && !trava_jogador) troca_grupo();      // C0:1985: so depois do Fim dos Tempos
            else if ((acao_nova & AC_MENU) && !saindo && !sem_menu && !acende && explora && (!fala_estado || fala_solta) && !clareando() && lider != NADA && !trava_jogador) { menu_jogo(); fala_refaz(); }
            else if (loja_teste && explora && !fala_estado && !clareando()) { const u8 n = loja_teste - 1; loja_teste = 0; loja_jogo(n); }   // DEPURACAO (parte 11): quem testa escreve n + 1 em loja_teste
            roteiros_roda();
        }
        marca(0);
        if (fala_estado || saindo || recomecar || acende) copia_ja();
        atualiza_fala();
        if (recomecar && !fala_estado) comeca_historia();
        sai_da_cena();
        marca(1);
        if (pendente) sinal_liga();
        move_objetos();
        sinal_manda = FALSE;
        marca(2);
        rola_quadro();
        marca(3);
        som_quadro();
        marca(4);
        if (em_batalha) { leve_modo = perdidos_q = 0; perto_vale = TRUE; quadro(); perto_vale = FALSE; continue; }         // na luta nada disto vale: as regras usam o tempo que sobra (regras.c)
        // Cena cheia (12 pessoas ou mais, fachos): o desenho nao cabe num quadro de TV e o jogo inteiro ficava ate 50% mais lento que no SNES (89, 167, 324). O que atrasou se recupera com um passo do
        // jogo sem desenho: a cena anda na velocidade do SNES e so a imagem pula um quadro. O passo a mais vai logo antes do desenho seguinte: cada imagem mostra todos onde deviam estar naquela hora.
        // Antes a conta juntava 3 passos e pagava de uma vez, e o Crono parecia deslizar: 2 pontos numa imagem, 8 na outra [CERTO: medido na imagem, cena 5, 29/12/2026]
        // Se mesmo assim nao cabe, entre dois desenhos inteiros vao uma ou duas imagens leves (leve_modo; tela.c, quadro_leve), cada uma com o seu passo do jogo
        static u8 devo, calmo, aperto; u8 k, passos = 0; const u16 c = cena_atual, bn = botoes_novos; u16 bl = 0, t; u8 al = 0; bool parou = FALSE; const u8 an = acao_nova;       // o aperto fica para o passo de verdade
        if (em_batalha || saindo || recomecar || quadros_jogo < 4 || perdidos_q > 7) devo = leve_modo = 0;
        else
        {
            k = custo <= 235 ? 0 : custo <= 390 ? 1 : 2;    // quantas leves este desenho pede: com duas, ele tem quase dois quadros da TV para ficar pronto
            if (perdidos_q) { if (k < 1) k = 1; if (leve_modo < k) leve_modo = k; calmo = 0; }
            else if (k >= leve_modo) calmo = 0;
            else if (++calmo >= 20) { leve_modo--; calmo = 0; }
            devo = min(devo + perdidos_q, 8);
        }
        perdidos_q = 0;
        const u8 leves = leve_modo && !fala_estado && !acende && !clareando() && !campo_treme && !menu_aberto && !fita_on ? leve_modo : 0;
        t = linhas_agora();
        // Sem a imagem leve (com uma fala na tela, por exemplo), pagar um passo por vez faria perder um quadro a cada passo pago, sem nunca acabar: ali juntam-se tres, ou espera-se um desenho barato
        for (k = !leves && devo < 3 && custo > 120 ? 0 : min(devo, 3); k && n_cen_pecas < 48; k--)            // muitas pecas novas de uma vez nao cabem na fila de copias: o resto da divida fica para depois
        {
            devo--; if (!passo_a_mais(c)) { devo = 0; parou = TRUE; break; }
            passos++;
        }
        for (k = parou ? 0 : leves; k; k--)
        {
            if (pendente) rola_adianta();   // a imagem de antes ainda espera o intervalo: o tempo serve para as fileiras em volta da janela
            for (passos++; passos; passos--) tela_passo();
            pode_adiantar = TRUE; quadro_leve(); pode_adiantar = FALSE; bl |= botoes_novos; al |= acao_nova;
            som_quadro(); t = linhas_agora();
            if (!passo_a_mais(c)) { parou = TRUE; break; }
        }
        botoes_novos = bn; acao_nova = an;
        if (cena_atual != c || recomecar || (parou && em_batalha)) continue;
        for (; passos; passos--) tela_passo();
        // So a cena pesada comeca o passo seguinte antes de a imagem ir para a tela: na leve nao ha o que ganhar, e o jogo leria o controle mais cedo a toa
        if (leve_modo || devo) aperto = 120; else if (aperto) aperto--;
        perto_vale = TRUE; pode_adiantar = aperto; quadro(); perto_vale = pode_adiantar = FALSE;
        custo = pronto_em - t;
        if ((u16)(pronto_em - comecou) > APERTADO) aperto = 120;        // o passo inteiro, com a historia e o movimento, sem a espera pelo intervalo (copia_ja): com ela todo passo parecia pesado, o modo nunca mais desligava, e o que se aperta aparecia 1 quadro depois (29/12/2026)
        botoes_novos |= bl; acao_nova |= al;
    }
}

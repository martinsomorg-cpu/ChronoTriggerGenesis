// Musica e efeitos: motor XGM2 do SGDK refeito (motor_som/): 3 canais gravados com volume, relogio exato, timbres em tabela propria e efeito gravado em degraus no canal 3. Roda no Z80 e nao pesa no jogo.
// As 82 musicas e os efeitos saem da ROM ja convertidos e sao arrumados no cartucho por ferramentas/som_banco.py.
#include "jogo.h"
#include "lista_som.h"
#include "motor_som.h"
#include "motor_mono.h"
#include "retoma.h"
#include "som.h"

static s16 la_agora = 255 << 7, la_quer = 255 << 7, la_passo;      // o volume que o SNES teria: o nosso (abaixo) tambem desce sozinho quando a musica para
static s16 agora, quer, passo;              // volume * 128: atual, pedido e quanto muda por quadro
void efeito_quadro(void);
static void ef_quadro(void);
static u8 espera_dados;                // musica pedida que ainda nao comecou
static u32 espera_ate;
static u8 proxima, troca;                     // troca de musica em andamento: qual entra e ha quantos quadros
static bool cauda;                          // mandaram parar: as notas ainda soam, sumindo
static u16 conta_base, conta_idade, conta_vez;
vu8 tocando;                                // musica atual; 0 = silencio
static u16 vinheta_falta;                   // quadros ate a musica que nao repete acabar, desde a ordem (comando EE)
#define SILENCIO_FIM 150                    // o arquivo dela tem 2,5 s de silencio depois da ultima nota
static u8 guardada; static struct { u8 guardada_b_ : 1, arranjo_b_ : 1, volta_dela_ : 2, ramo_ : 4; } so_;
#define guardada_b so_.guardada_b_
#define volta_dela so_.volta_dela_
#define arranjo_b so_.arranjo_b_
#define ramo so_.ramo_
      // a musica que a ordem 14 guardou (e se era o segundo arranjo); a pedida agora e ela; segundo arranjo (ordem 11); ramo pedido (ordem 88)
static u8 som_antes, som_n;                  // quadro da tela do ultimo passo do som, e passos que faltam nesta chamada
static u16 guardada_q;                      // em que quadro ela parou

// O Z80 comeca a contar o tempo dele quando o motor e carregado. Se o boot demora mais (tabelas maiores), o motor entra em outro ponto do quadro e
// todo som sai com outra fase: o som do quarto mudava contra a ROM anterior a cada parte (parte 7, 16/12/2026). Agora ele entra sempre na mesma linha
// da TV, no fim do vblank em que o boot chega aqui (0xEC na parte 7; se um dia o boot passar dela, entra um quadro depois, sempre na mesma linha).
__attribute__((used, externally_visible)) const volatile u8 som_linha_motor = 0xFF;
void som_inicia(void)
{
    while ((u8)GET_VCOUNTER != som_linha_motor) ;
    XGM2_loadDriver(TRUE);
    JOY_setSupport(PORT_1, JOY_SUPPORT_6BTN); JOY_setSupport(PORT_2, JOY_SUPPORT_OFF);    // 6 botoes: X, Y, Z e MODE fazem as vezes de X, Y, L e R do SNES
    volume_musica(0, 255); volume_musica(0, 255); // o motor leva uns quadros para aceitar a primeira ordem: espera aqui, antes da historia
    tocando = 0;
    SYS_setVBlankCallback(efeito_quadro);
}

static void cala_gravado(void);
static void cala_chip(void)                 // solta todas as notas e faz cada uma morrer na hora: senao o resto delas volta a soar quando o volume sobe
{
    u8 c, r;
    Z80_requestBus(TRUE);
    for (c = 0; c < 6; c++)
    {
        for (r = 0x80; r < 0x90; r += 4) YM2612_writeReg(c / 3, r + c % 3, 0xFF);
        YM2612_writeReg(0, 0x28, c + c / 3);
    }
    YM2612_write(0, 0x2A);                  // o motor deixa o chip apontado para o som gravado
    Z80_releaseBus();
}

// Troca com a musica tocando, para qualquer cena. Curva medida no original (comando 81 0C): desce por igual ate 30 %, o resto some com o eco, e a nova entra 60 quadros depois, do zero.
static u8 faixa(u8 n, u8 b)                 // o arranjo dentro do cartucho: 83 = a 47 pelo segundo cabecalho; 84 = o final da 24; 85 = a 13 com a parte a mais
{
    if (!b || N_FAIXAS < 85) return n;
    return n == 47 ? 83 : n == 24 ? 84 : n == 13 ? 85 : n;
}

void troca_musica(u8 n)
{
    proxima = n; troca = 1; quer = agora;
}

bool trocando(void) { return troca != 0; }

u8 musica_tocando(void) { return tocando; }
u16 musica_anda(void) { return tocando && !espera_dados ? vtimer - espera_ate : 0; }      // ha quantos quadros a musica comecou

static void ef_solta(void);
void toca_musica(u8 n)                      // a mesma musica continua de uma cena para a outra
{
    // quadros de silencio antes de a musica comecar: no original, o tempo de mandar os instrumentos para o chip de som (medido; as outras levam uns 14)
    static const u8 demora[][2] = {{48, 40}, {17, 8}, {18, 4}, {6, 46}};
    u16 j;
    if (n == 255) return;                   // numero que nao existe: o SNES deixa a que esta tocando (C7:01A5). As cenas da demonstracao pedem (EA FF em 28, 102 a 107, 134 e 135) [CERTO]
    if (n > 100) n -= 100;                  // 124: a 24 com o final, na lista antiga
    if (n == tocando && !troca) return;
    troca = 0;
    if (n && n <= N_MUSICAS)
    {                                       // como no original, musica nova entra no volume cheio: uma descida que ainda corria nao passa para ela
        if (agora != 255 << 7 || quer != agora) volume_musica(0, 255);
        ef_solta();                         // musica nova cala o efeito que estiver soando (ordens 10, 11 e 14); a mesma musica e a ordem 0, nao [CERTO: medido no SNES com o efeito 136, 28/12/2026]
        if (tocando || cauda) { XGM2_stop(); cala_gravado(); }      // parar a musica nao para o som gravado dela: o vento seguia por dentro da seguinte
        cauda = FALSE; tocando = n; conta_idade = 0; vinheta_falta = musicas[n - 1].curta > SILENCIO_FIM ? musicas[n - 1].curta - SILENCIO_FIM : 0; arranjo_b = ramo = 0; volta_dela = n == guardada;
        espera_dados = n; espera_ate = vtimer + 14;
        for (j = 0; j < sizeof(demora) / 2; j++) if (demora[j][0] == n) espera_ate = vtimer + demora[j][1];
        return;
    }
    if (tocando && !espera_dados) cauda = TRUE;      // como no original, parar nao corta: o que esta soando some em pouco mais de um segundo
    espera_dados = 0; tocando = 0; vinheta_falta = 0;
}


static u16 quadro_agora(void)               // em que quadro da partitura a musica esta (a que repete, dentro da volta)
{
    const Musica *m = &musicas[faixa(tocando, arranjo_b) - 1]; u32 q = retoma_quadro();
    if (q >= m->fim) { if (m->volta >= m->fim) return 0; q = m->volta + (q - m->volta) % (u16)(m->fim - m->volta); }
    return q;
}

void guarda_musica(void)                    // antes da musica da luta e da musica curta (ordem 14, Spc_SaveSong). Quem pedir a mesma de novo continua de onde ela parou
{
    if (!tocando || espera_dados || troca) return;
    guardada_q = musicas[tocando - 1].sons == 1 ? 0 : quadro_agora();      // vento, chuva e mar: um som so, que o motor repete sozinho; esses recomecam
    guardada = guardada_q ? tocando : 0; guardada_b = arranjo_b;
}

void toca_musica_b(u8 n)                    // ordem 11: pelo segundo cabecalho da musica. So na 47 ele e outro arranjo (medido no programa de som:
{
    if (n == tocando && !troca) return;
    toca_musica(n); arranjo_b = n == 47;
}

// ordem 88 (Spc_SeqBranch): com o ramo ligado, a 24 e a 13 saem da volta num ponto certo da partitura. O ponto: em quadros, medido no programa de som
#define RAMO_24 2587
#define RAMO_13 4747
static u16 ramo_antes;
void ramo_musica(u8 v) { ramo = v & 15; ramo_antes = espera_dados ? 0 : 0xFFFF; }

void toca_vinheta(u8 n)                     // a cena devolve a musica dela depois, com EA
{
    if (n == tocando && !troca) return;
    guarda_musica(); troca = 0;
    toca_musica(0); cauda = FALSE; XGM2_stop(); cala_gravado();
    toca_musica(n);
}

bool vinheta_tocando(void) { return vinheta_falta != 0; }

// Volume da musica nos sons gravados. O motor soma cada canal por uma tabela de 256 bytes (1600, 1700 e 1800 no Z80), escolhida pelo volume do som num mapa de 4 casas
// (1D00, 1D20, 1D40 e 1D60: 0, 3, 6 e 9 dB; 0 = sem tabela). Para a musica sumir, o mapa aponta para tabelas mais baixas; a que ninguem usa e refeita, 32 bytes por quadro.
static u8 and_posto = 60;                   // andamento que o motor tem
static u8 pcm_pag[3] = {1, 2, 3}, pcm_geral, pcm_quer, pcm_livre, pcm_nova;       // pag: quantos passos de 3 dB cada tabela baixa
static u8 pcm_falta;                        // pedacos de 32 bytes que faltam da tabela nova
#define Z80RAM ((vu8 *)0xA00000)
static u16 ef_cru; static bool ef_solto, macio;      // solto: o volume da musica nao o baixa (o volume dos efeitos ja esta no caminho dele); macio: a casa 3 do mapa ficou so para os efeitos
static u8 ef_corta;                // quadros que faltam do efeito de som inteiro (0 = nenhum); quanto o volume dos efeitos corta (passos de 6 dB; 8 = mudo)
static void poe_sons(const Musica *m, const u8 *base);
static __attribute__((optimize("Os"), section(".gcc_except_table.tela_c"), noinline)) void casa_livre(void)     // os sons mais baixos da musica (volume 3) passam para o 2 enquanto a casa 3 for de um efeito: 3 dB a mais, com a musica ja sumindo. A tabela volta quando a musica sobe ou troca
{
    vu8 *q = Z80RAM + 0x1C03; u8 i;
    if (macio) return;
    macio = TRUE; Z80_requestBus(TRUE); for (i = 63; i; i--, q += 4) if ((*q & 0x60) == 0x60) *q &= 0xDF; Z80_releaseBus();
}
static __attribute__((optimize("Os"), section(".gcc_except_table.tela_c"), noinline)) void pcm_mapa(void)
{
    u8 l, k, v[4];
    if (ef_cru && pcm_geral) casa_livre();
    for (l = 0; l < 4; l++)                 // o volume l baixa pcm_geral + l passos: serve a tabela mais perto
    {
        const u8 q = l == 3 && ef_cru ? (ef_solto ? 0 : 2 * ef_corta) : pcm_geral + l; u8 melhor = 0, d = 255;
        for (k = 0; k < 3; k++) { const u8 e = abs((s16)pcm_pag[k] - q); if (e < d) { d = e; melhor = k; } }
        v[l] = q && (l < 3 || !ef_cru || ef_corta == 8 || d <= 2) ? 0x16 + melhor : 0;
    }
    Z80_requestBus(TRUE); for (l = 0; l < 4; l++) Z80RAM[0x1D00 + 32 * l] = v[l];
    if (ef_cru && (ef_solto ? pcm_geral && (Z80RAM[0x1F2] & 0x7F) >= 0x38 : (Z80RAM[0x1F2] & 0xF8) == 0x38)) Z80RAM[0x1F5] |= 0x60;         // o efeito de som inteiro que ja toca nao some junto com a musica: passa para a casa 3, que fica sendo dele
    Z80_releaseBus();
}
static void pcm_quadro(void)
{
    u16 i; u8 k, q, b;
    if (pcm_falta)
    {
        const u16 a = 256 - 32 * pcm_falta; const s8 *t = queda_db[pcm_nova] + a; vu8 *z = Z80RAM + 0x1600 + ((u16)pcm_livre << 8) + a;
        Z80_requestBus(TRUE); for (i = 0; i < 32; i++) *z++ = *t++; Z80_releaseBus();
        if (!--pcm_falta) pcm_pag[pcm_livre] = pcm_nova;
        return;
    }
    if (macio && !pcm_geral && !pcm_quer && !ef_cru && tocando) { const Musica *m = &musicas[tocando - 1]; poe_sons(m, abre_musica(peca_musica[m->peca])); macio = FALSE; }
    if (pcm_geral != pcm_quer) { pcm_geral += pcm_geral < pcm_quer ? 1 : -1; pcm_mapa(); }
    b = pcm_geral ? pcm_geral : 1;          // deixa prontos os passos b, b + 1 e b + 2
    for (q = b; q < b + 3 && q < 12; q++)
    {
        for (k = 0; k < 3 && pcm_pag[k] != q; k++);
        if (k < 3) continue;
        for (k = 0; k < 3; k++) if (pcm_pag[k] < b || pcm_pag[k] > b + 2) { pcm_livre = k; pcm_nova = q; pcm_pag[k] = 100; pcm_falta = 8; return; }
    }
}
static __attribute__((optimize("Os"), section(".gcc_except_table.tela_c"), noinline)) void poe_sons(const Musica *m, const u8 *base)            // XGM2_play com a tabela de sons do nosso motor: ate 63 sons de 4 bytes (endereco / 256, tamanho / 64 com o volume nos bits 13 e 14 e a volta no 15), em 1C00
{
    const u16 *t = (const u16 *)base + 2 * m->tabela;
    const u16 peca = (u32)base >> 8, comum = (u32)som_comum >> 8; u16 i; u8 ids[63 * 4], *q = ids;
    for (i = 0; i < m->sons; i++, t += 2, q += 4)
    {
        const u16 e = t[0] & 0x8000 ? comum + (t[0] & 0x7FFF) : peca + t[0];     // bit 15: som da parte fixa, que varias musicas usam
        q[0] = e; q[1] = e >> 8; q[2] = t[1]; q[3] = t[1] >> 8;
    }
    if (i) Z80_upload(0x1C00, ids, i * 4);
    Z80_requestBus(TRUE); Z80RAM[MOTOR_TIMBRES] = (u32)som_timbres >> 15; Z80_releaseBus();
}
static void carrega_musica(u8 n, u16 quadro)
{
    const Musica *m = &musicas[n - 1]; const u8 *base = abre_musica(peca_musica[m->peca]), *p = base + ((u32)m->partitura << 8);
    XGM2_load(p);                                     // a tabela de sons do arquivo vai vazia
    and_posto = 0;                                    // e o andamento volta ao normal; o ajuste da ordem 85/86 vale tambem para a musica nova, como no original
    poe_sons(m, base); macio = FALSE; pcm_mapa();
    if (quadro) retoma_poe(p, quadro, som_timbres); else XGM2_playTrack(0);
}

__attribute__((noinline, optimize("Os"), section(".gcc_except_table.tela_c"))) void som_mono(u8 liga)                 // ordem F3 (Config, e ao carregar um jogo): 1 = as vozes do chip, que ficam a esquerda, no meio ou a direita, passam todas para os dois lados. As ondas, os pratos e os sons gravados ja sao dos dois
{
    vu8 *t = Z80RAM + MOTOR_LADOS; u8 k, p; const u8 v = liga ? 0xC0 : 0;
    Z80_requestBus(TRUE); p = Z80RAM[MOTOR_MONO1];
    if (p != v)
    {
        Z80RAM[MOTOR_MONO1] = Z80RAM[MOTOR_MONO2] = v;
        for (p = 0; p < 2; p++, t += 32) for (k = 0; k < 6; k += 2)      // cada ordem ocupa 9 bytes: direita, esquerda e os dois
        {
            const u16 e = t[24 + k] | t[25 + k] << 8, d = liga ? e : e - 54, q = liga ? e : e - 27;
            t[8 + k] = d; t[9 + k] = d >> 8; t[16 + k] = q; t[17 + k] = q >> 8;
        }
        p = 1 ^ v;
    }
    Z80_releaseBus();
    if (p != v && !guardada && !vinheta_falta) { guarda_musica(); if (guardada) { espera_dados = tocando; espera_ate = vtimer; volta_dela = 2; } }       // a voz que ja soa muda de lado na hora: a musica segue do ponto em que esta (som_passo)
}

static u8 passos_db(u8 v) { return v > 214 ? 0 : v > 151 ? 1 : v > 107 ? 2 : v > 76 ? 3 : v > 54 ? 4 : v > 38 ? 5 : v > 27 ? 6 : v > 12 ? 7 : 11; }      // passos de 3 decibeis (20 log v / 255)
static void aplica(u8 v)
{
    // o volume do original e linear; o do motor, nao: a porcentagem dele que da cada volume (de 4 em 4), no chip (6 vozes) e nas ondas e pratos. Abaixo de 12 decibeis desce mais depressa, porque o chiado do proprio chip segura o som
    static const u8 exato_fm[65] = {0, 12, 16, 20, 22, 24, 26, 28, 29, 31, 33, 34, 35, 37, 38, 41, 42, 43, 43, 44, 46, 46, 47, 47, 49, 49, 51, 51, 53, 53, 53, 55, 55, 55, 58, 58, 58, 61, 61, 61, 64, 64, 64, 64, 69, 69, 69, 69, 74, 74, 74, 74, 81, 81, 81, 81, 91, 91, 91, 91, 91, 91, 100, 100, 100};
    static const u8 exato_psg[65] = {0, 1, 1, 1, 1, 1, 6, 8, 11, 15, 18, 18, 22, 22, 27, 32, 32, 32, 38, 38, 38, 38, 38, 45, 45, 45, 45, 45, 45, 54, 54, 54, 54, 54, 54, 54, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 85, 85, 85, 85, 85, 85, 85, 85, 85, 85, 85, 100, 100, 100, 100, 100, 100, 100, 100};
    // as tabelas foram medidas com os instrumentos antigos; os de agora desciam de 1 a 3 decibeis menos no meio do caminho (medido)
    const u8 w = v - (u16)(((u32)v * (255 - v) * 7) >> 12);
    XGM2_setFMVolume(exato_fm[(w + 3) >> 2]); XGM2_setPSGVolume(exato_psg[(w + 3) >> 2]);
    pcm_quer = passos_db(v);
}

static u32 desce_ate;                       // quando a descida (ou subida) pedida acaba
bool volume_andando(void) { return desce_ate && (s32)(vtimer - desce_ate) < 0; }      // a porta 1 do motor deles: o comando ED espera
void volume_musica(u8 tempo, u8 v)          // vai ate v (0 a 255); 2,2 quadros por degrau, medido no programa de som em todas as musicas
{
    la_quer = v << 7; la_passo = tempo ? (abs(la_quer - la_agora) / (tempo * 11 / 5 + 1)) + 1 : 0; if (!tempo) la_agora = la_quer;
    quer = v << 7;
    desce_ate = tempo && quer != agora ? vtimer + tempo * 11 / 5 : 0;
    passo = tempo ? (abs(quer - agora) / (tempo * 11 / 5 + 1)) + 1 : 0;
    if (!tempo) { agora = quer; aplica(v); }
}


// A ordem EA dos roteiros nao mexe no volume: a musica nova entra no que estiver valendo, e se ele vem subindo ela entra subindo. O jogo usa isso o tempo todo: baixa, toca a proxima em silencio e sobe
// (EB 60 00, ED, EA 09, EB 80 FF). Ate a 1.0.4 toda musica entrava de uma vez no volume cheio [CERTO: medido no programa de som do SNES com a 18, 29/12/2026]
void toca_musica_roteiro(u8 n)
{
    const s16 a = la_agora, q = la_quer, p = la_passo; const u32 d = desce_ate; const u8 antes = tocando;
    toca_musica(n);
    if (!n || (n == antes && !espera_dados)) return;
    la_agora = agora = a; la_quer = quer = q; la_passo = passo = p; desce_ate = d;
    if (a != 255 << 7) aplica(a >> 7);
}

// Ao entrar numa cena o SNES devolve o volume cheio, tenha ela musica propria ou nao (C0:1B5F) [CERTO]. O que ja vinha sumindo porque a musica parou segue sumindo
void volume_da_cena(void)
{
    la_agora = la_quer = 255 << 7;
    if (tocando && !cauda && !troca && (agora != 255 << 7 || quer != agora)) volume_musica(0, 255);
}

// Volume dos efeitos gravados: a tabela de degraus do motor dividida por 1, 2 ou 4, ou zerada (quadro_volume, la embaixo)
static u8 ef_corta2;
static u8 corta_ef(u8 v) { return v >= 0xC0 ? 0 : v >= 0x60 ? 1 : v >= 0x18 ? 2 : 8; }
static s16 ef_vol = 255 << 7, ef_vquer = 255 << 7, ef_vpasso;
void volume_efeitos(u8 tempo, u8 v)         // EC 82 e 83: os dois grupos de efeitos do original sao um canal so aqui. Descida que chega a 0 cala o que tocava, como la (Spc_StopSfxA)
{
    ef_vquer = v << 7;
    ef_vpasso = tempo ? (abs(ef_vquer - ef_vol) / (tempo * 5 / 2 + 1)) + 1 : 0;
    if (!tempo) { ef_vol = ef_vquer; ef_corta2 = corta_ef(v); }
}

static s16 and_agora, and_quer; static u16 and_passos; static u8 and_conta;
void andamento_musica(u8 passos, s8 v)      // EC 85 e 86: mais depressa (0 a 127: ate o dobro) ou mais devagar (negativo), aos poucos; um passo a cada 8 voltas do motor deles (2,5 quadros)
{
    and_quer = v; and_passos = passos;
    if (!passos) and_agora = v << 7;
}

static void mistura_quadro(void)            // volume dos efeitos e andamento da musica, um pouco por quadro
{
    if (ef_vol != ef_vquer)
    {
        if (ef_vol < ef_vquer) { ef_vol += ef_vpasso; if (ef_vol > ef_vquer || ef_vol < 0) ef_vol = ef_vquer; }
        else { ef_vol -= ef_vpasso; if (ef_vol < ef_vquer) ef_vol = ef_vquer; }
        if (!ef_vol) efeito(255);
        ef_corta2 = corta_ef(ef_vol >> 7);
    }
    if (and_passos && ++and_conta >= 5)     // 5 quadros = 2 passos
    {
        and_conta = 0;
        if (and_passos <= 2) { and_agora = and_quer << 7; and_passos = 0; }
        else { and_agora += ((and_quer << 7) - and_agora) / (s16)(and_passos >> 1); and_passos -= 2; }
    }
    {
        const s16 a = and_agora >> 7; const u8 q = a >= 0 ? 60 + (a * 60 >> 7) : (u8)a * 60 >> 8;
        if (q != and_posto) { and_posto = q; XGM2_setMusicTempo(q); }
    }
}

static void ramo_quadro(void)
{
    const u16 ponto = tocando == 24 ? RAMO_24 : RAMO_13; u16 q;
    if (tocando == 13 && espera_dados) { arranjo_b = 1; return; }      // ainda nao comecou: a 85 e igual a 13 ate o ramo
    if (espera_dados) return;
    q = quadro_agora();
    if (q >= ponto && ramo_antes < ponto) { arranjo_b = 1; carrega_musica(faixa(tocando, 1), tocando == 13 ? q : 0); }
    ramo_antes = q;
}

static void som_passo(void)
{
    static s16 dado; static u16 quando;     // ultimo volume mandado para o motor, e quando
    if (la_agora < la_quer) { la_agora += la_passo; if (la_agora > la_quer || la_agora < 0) la_agora = la_quer; }
    else if (la_agora > la_quer) { la_agora -= la_passo; if (la_agora < la_quer) la_agora = la_quer; }
    mistura_quadro();
    ef_quadro();                          // fora da interrupcao: o motor nao aceita duas ordens ao mesmo tempo
    if (vinheta_falta) vinheta_falta--;
    if (ramo && !arranjo_b && !troca && (tocando == 24 || tocando == 13) && N_FAIXAS >= 85) ramo_quadro();
    if (espera_dados && (s32)(vtimer - espera_ate) >= (volta_dela && retoma_falta() ? 30 : 0))       // a conta que ainda falta anda nas sobras por mais meio segundo
    {
        const u8 volta = volta_dela;
        if (volta == 1) { agora = 16 << 7; aplica(16); passo = (quer - agora) / 40 + 1; }
        if (volta) { arranjo_b = guardada_b; guardada = volta_dela = 0; }      // volta do volume 10 ao cheio em 16 passos (Spc_RestoreSong)
        carrega_musica(faixa(espera_dados, arranjo_b), volta ? guardada_q : 0); espera_dados = 0; conta_idade = 0;
    }
    if (troca)
    {
        troca++;
        if (troca < 60)
        {
            agora -= agora > 77 << 7 ? (255 << 7) / 31 : (agora >> 4) + 1;
            if (agora < 0) agora = 0;
            if (troca % 3 == 0) aplica(agora >> 7);        // mudar o volume toma 3 ms do motor: em todo quadro ele se atrasava e o som gravado estourava
        }
        else if (troca == 60) { aplica(0); XGM2_stop(); cala_gravado(); }       // parar a musica nao para o som gravado dela
        else if (troca == 62) cala_chip();
        else if (troca == 63)
        {
            const u8 n = proxima;
            troca = 0; tocando = 0; cauda = FALSE;
            toca_musica(n); espera_ate = vtimer;
        }
        if (troca || !espera_dados) return;
    }
    if (cauda)
    {
        agora -= (agora >> 4) + 1; quer = agora;
        if (agora < 2 << 7) { agora = quer = 0; cauda = FALSE; aplica(0); XGM2_stop(); cala_gravado(); }
        else if ((agora >> 10) != (dado >> 10) && (u16)(vtimer - quando) >= 3) { aplica(agora >> 7); dado = agora; quando = vtimer; }
        return;
    }
    if (agora == quer) return;
    if (agora < quer) { agora += passo; if (agora > quer || agora < 0) agora = quer; }
    else { agora -= passo; if (agora < quer) agora = quer; }
    if (agora == quer || ((agora >> 10) != (dado >> 10) && (u16)(vtimer - quando) >= 3)) { aplica(agora >> 7); dado = agora; quando = vtimer; }       // no maximo de 3 em 3 quadros (ver acima)
}
void som_quadro(void)                        // um passo por quadro da tela que passou: volume, andamento e espera dos efeitos nao podem ir mais devagar porque o jogo atrasou (carregar cena conta ate 4)
{
    som_n = min((u8)(vtimer - som_antes), 4);
    som_antes = vtimer; pcm_quadro();
    do som_passo(); while (som_n && --som_n && troca < 59);      // no fim da troca de musica cada passo precisa do seu quadro: o motor tem de parar antes de comecar a outra
}

// Efeito sonoro, pelo numero do original. Toca por cima da musica; um novo corta o anterior. O som gravado vai no canal 3, que ele toma da musica enquanto soa; os apitos, o agudo e o
// chiado vao nos canais de onda quadrada e de ruido do chip, quadro a quadro.
// Misturar um efeito gravado com a musica, ou copiar muito desenho, ocupa o Z80 a ponto de ele perder quadros, e o motor nao os recupera: a musica ia
// ficando para tras.
// Aqui a conta do motor (quadros tocados + a tocar) e comparada com a do jogo, e o que faltou volta para a fila dele.
#define MOTOR_VARS 0x110
#define MOTOR_ACESSO (MOTOR_VARS + 0x50)
#define MOTOR_FILA (MOTOR_VARS + 0x54)
#define MOTOR_TOCADOS (MOTOR_VARS + 0x55)

static void acerta_musica(void)
{
    if (and_posto != 60) { conta_idade = 0; return; }           // com outro andamento a conta do motor nao e a do jogo
    u16 tocou;
    u8 fila;
    s16 falta;
    if (!tocando || espera_dados) return;
    if (conta_idade < 20) conta_idade++;
    if (conta_idade == 20) { if (++conta_vez & 3) return; }
    else if (conta_idade != 12) return;
    Z80_requestBus(TRUE);
    if (Z80_read(MOTOR_ACESSO)) { Z80_releaseBus(); if (conta_idade == 12) conta_idade--; return; }
    tocou = Z80_read(MOTOR_TOCADOS); tocou |= Z80_read(MOTOR_TOCADOS + 1) << 8; fila = Z80_read(MOTOR_FILA);
    falta = (u16) vtimer - (u16) (tocou + fila) - conta_base;
    if (conta_idade == 12) { conta_base += falta; }
    else if (falta > 0 && falta < 60 && fila < 2) Z80_write(MOTOR_FILA, fila + 1);
    Z80_releaseBus();
}

#define PSG(v) (*(vu8 *) 0xC00011 = (v))
static const u8 *chip; static u16 chip_faltam, chip_linha[4], chip_antes[4] = {0xF000, 0xF000, 0xF000, 0xFF}; static u8 chip_espera, chip_segura; static vu8 chip_vivo;       // as linhas vem espremidas: so o que muda (som_banco.py)

// O chip de som do SNES tem relogio proprio: o som anda com a tela, mesmo quando o jogo leva dois ou tres quadros para fechar um. Aqui as linhas andam pelo contador da
// tela, e a chamada se repete antes da espera do quadro; contando os quadros do jogo, na luta (30 por segundo) todo som do chip saia em camera lenta.
static u8 chip_quando;                       // so o byte de baixo: cada byte de memoria conta (sobram uns 90 na hora mais cheia)
void chip_anda(void)
{
    static const u16 mudo[4] = {0xF000, 0xF000, 0xF000, 0xFF}; const u16 *l = mudo; u16 i, n = min((u8)(vtimer - chip_quando), 60); bool preso;
    if (!n) return;
    chip_quando = vtimer;
    if (!chip_vivo) return;
    while (n && chip_espera) { chip_espera--; n--; }
    if (!n) return;
    for (; n; n--)
    {
        if (!chip_faltam) { chip_vivo = FALSE; l = mudo; break; }
        if (chip_segura) chip_segura--;
        else
        {
            const u8 b = *chip++; chip_segura = b >> 4;
            for (i = 0; i < 3; i++) if (b >> i & 1) { chip_linha[i] = chip[0] << 8 | chip[1]; chip += 2; }
            if (b & 8) chip_linha[3] = *chip++;
        }
        chip_faltam--; l = chip_linha;
    }
    preso = Z80_getAndRequestBus(TRUE);     // para o motor da musica nao escrever no meio
    for (i = 0; i < 3; i++)
    {
        const u16 v = l[i], c = 0x80 | i << 5;
        if (v == chip_antes[i] && (v == 0xF000 || !chip_faltam)) continue;     // enquanto o efeito usa a onda quadrada ele a reescreve todo quadro: a musica pode ter mexido
        if (v < 0xF000 || (i == 2 && v & 0x3FF)) { PSG(c | (v & 15)); PSG(v >> 4 & 63); }
        PSG(c | 0x10 | v >> 12); chip_antes[i] = v;
    }
    if (l[3] != chip_antes[3])
    {
        if (l[3] < 0xFF && chip_antes[3] >= 0xFF) { if (!(l[2] & 0x3FF)) { PSG(0xC0); PSG(0); } PSG(0xE7); }
        PSG(l[3]); chip_antes[3] = l[3];
    }
    if (!preso) Z80_releaseBus();
}

// Efeito gravado: canal 3 do motor, pedido direto nas casas dele (1DFC: endereco / 256 com o bit 15 = efeito, tamanho em 64 amostras; 10B: 14 = som de meio tamanho, em degraus, e bit 7 = emenda no que
// estiver pedido quando acabar). Um efeito novo toma o lugar do que toca. Os dados ficam na vaga 7: com o canal soando, trocar a vaga faria o Z80 ler outro som, entao primeiro ele e calado.
void efeito_quadro(void) { acerta_musica(); chip_anda(); }
static const Efeito *ef_vem, *ef_toca;      // esperando o canal calar; e o que toca
static u8 ef_vaga = 0xFF, ef_adia, ef_emenda;      // banco que esta na vaga 7; quadros ate o que espera entrar; quadros ate apontar o pedido para a parte que repete
static const u8 *ef_dado;
__attribute__((used, externally_visible)) u16 ef_ultimo, ef_vezes, ef_mudos;    // testes: ultimo efeito pedido, quantos, e quantos que o cartucho nao tem

static void pega(void)                      // o motor le os argumentos e zera o comando em dois tempos: nao mexer no meio
{
    while (TRUE)
    {
        Z80_requestBus(TRUE);
        if (!(Z80RAM[MOTOR_ACESSO] & 3)) return;
        Z80_releaseBus(); waitSubTick(1);
    }
}
#define EF_DELE(alto) (((alto) & 0x7F) >= 0x38)      // endereco na vaga 7: e som de efeito, inteiro (bit 7 = 0) ou de meio tamanho (bit 7 = 1)
#define EF_ESPERA(e) ((e)->meia >> 1 & 63)
static void ef_pede(u32 onde, u16 tam, u8 modo, u8 marca) { vu8 *a = Z80RAM + 0x1DFC; const u16 d = onde >> 8; a[0] = d; a[1] = marca | d >> 8; a[2] = tam; a[3] = tam >> 8; Z80RAM[0x10B] = modo; Z80RAM[0x100] |= 4; }
static void NO_INLINE cala_gravado(void)     // para os sons gravados da musica nos tres canais; o 3 so se nao estiver com um efeito. Ate a 1.0.4 o 3 ficava de fora, e um vento em volta nele seguia por baixo da musica seguinte
{
    vu8 *a = Z80RAM + 0x1DFC;
    XGM2_stopPCM(SOUND_PCM_CH1); XGM2_stopPCM(SOUND_PCM_CH2);
    pega();
    if (!(Z80RAM[0x100] & 4) && Z80RAM[0x102] & 4 && !EF_DELE(Z80RAM[0x1F2])) { a[0] = a[1] = 0; Z80RAM[0x10B] = 0x1F; Z80RAM[0x100] |= 4; }
    Z80_releaseBus();
}
static bool ef_cala(void)                   // so se o canal estiver com um efeito: o som da musica nao e com ele. TRUE = calou
{
    vu8 *a = Z80RAM + 0x1DFC; bool r = FALSE;
    pega();
    if ((Z80RAM[0x102] & 4 && EF_DELE(Z80RAM[0x1F2])) || (Z80RAM[0x100] & 4 && EF_DELE(a[1]))) { a[0] = a[1] = 0; Z80RAM[0x10B] = 0x1F; Z80RAM[0x100] |= 4; r = TRUE; }
    Z80_releaseBus(); ef_emenda = 0; ef_toca = NULL; if (ef_cru) ef_cru = 1;
    return r;
}
static void ef_solta(void) { chip_vivo = FALSE; chip_faltam = chip_espera = 0; chip_vivo = TRUE; ef_vem = NULL; ef_cala(); }
static void ef_som(const Efeito *e)
{
    u8 modo = 0;
    som_n = 0;                              // o que comeca agora so conta os quadros daqui em diante
    ef_dado = abre_som(peca_efeito[e->peca]) + ((u32)e->onde << 8);
    ef_solto = !(e->meia & 0x80);           // no SNES a musica e os efeitos tem volumes separados (ordens 81, 82 e 83): com a musica em zero o efeito toca inteiro
    ef_cru = e->volta ? 0xFFFF : ((u32)e->comeco * 3 / 10 << (e->meia & 1)) + 3;
    if (pcm_geral || (!ef_solto && ef_corta)) { modo = 0x60; pcm_mapa(); }
    pega(); ef_pede((u32)ef_dado, e->comeco, modo | 0x10 | (e->meia & 1 ? 14 : 15) | (e->volta ? 0x80 : 0), e->meia & 0x80 ? 0 : 0x80); Z80_releaseBus(); ef_emenda = e->volta ? 2 : 0; ef_toca = e;
}
static void ef_liga(const Efeito *e)
{
    const u32 p = peca_efeito[e->peca];
    som_n = 0; ef_vaga = p >> 19;
    if (e->comeco && EF_ESPERA(e)) { ef_cala(); ef_vem = e; ef_adia = 0x81 + EF_ESPERA(e); }      // o silencio do comeco nao vai gravado: espera os quadros dele (mais 1: ef_quadro ainda passa neste quadro)
    else if (e->comeco) ef_som(e);
    if (e->quadros) { chip = abre_som(p) + e->chip; chip_linha[0] = chip_linha[1] = chip_linha[2] = 0xF000; chip_linha[3] = 0xFF; chip_segura = 0; chip_espera = 1; chip_quando = vtimer; __asm__ volatile("" ::: "memory"); chip_faltam = e->quadros; chip_vivo = TRUE; }
}
extern const u8 drv_xgm2[];
static void quadro_volume(void)             // a tabela troca de uma vez, com o Z80 parado: em pedacos a soma dos degraus deixa de fechar e o som estoura
{
    u8 t[256]; u16 i; const s8 *o = (const s8 *)drv_xgm2 + 0x1500; const bool sobe = ef_corta2 < ef_corta; vu8 *p = Z80RAM + 0x1500;
    if (ef_corta2 == ef_corta || ef_emenda) return;
    ef_corta = ef_corta2;
    for (i = 0; i < 256; i++) t[i] = ef_corta == 8 ? 0 : o[i] >> ef_corta;
    pega(); for (i = 0; i < 256; i++) p[i] = t[i];
    if (sobe && ef_toca && ef_toca->volta && Z80RAM[0x102] & 4 && Z80RAM[0x1F2] & 0x80) { Z80RAM[0x10B] = 0x10 | (ef_toca->meia & 1 ? 14 : 15) | 0x80; Z80RAM[0x100] |= 4; }       // a parte que repete recomeca: o motor zera a soma
    Z80_releaseBus();
}
static void ef_quadro(void)                 // fora da interrupcao: o motor nao aceita duas ordens ao mesmo tempo
{
    if (ef_cru && ef_cru != 0xFFFF && !--ef_cru) pcm_mapa();        // a casa 3 volta para a musica
    if (ef_vem && !(--ef_adia & 0x7F)) { const Efeito *e = ef_vem; ef_vem = NULL; if (ef_adia) ef_som(e); else { ef_liga(e); if (ef_vem) ef_adia--; } return; }       // bit 7: so falta o som gravado
    if (ef_emenda && !--ef_emenda)
    {
        const Efeito *e = ef_toca; const u32 d = (u32)ef_dado + (((u32)e->comeco * (e->meia & 1 ? 16 : 32) + 255) & ~255UL);
        pega();
        if (Z80RAM[0x100] & 4) ef_emenda = 1;           // o motor ainda nao leu o pedido do comeco
        else { vu8 *a = Z80RAM + 0x1DFC; a[0] = d >> 8; a[1] = 0x80 | d >> 16; a[2] = e->volta; a[3] = e->volta >> 8; }
        Z80_releaseBus();
    }
    quadro_volume();
}

void efeito(u16 n)                          // numero do original; + 256 = com os instrumentos da luta, para os que mudam (os outros tocam o de sempre)
{
    const Efeito *e; bool soava;
    chip_vivo = FALSE; chip_faltam = chip_espera = 0; chip_vivo = TRUE;       // o chip cala no proximo quadro
    ef_vem = NULL; ef_ultimo = n; ef_vezes++; som_n = 0; som_antes = vtimer;       // a espera ate trocar de banco e em quadros da tela depois deste pedido: contar os de antes trocava com o Z80 ainda lendo, e saia chiado
    if ((n & 255) == 255) { ef_cala(); return; }
    if (efeito_ind[n & 511] == 0xFFFF) n &= 255;
    if (efeito_ind[n & 511] == 0xFFFF) { ef_cala(); ef_mudos++; return; }      // pedido que o cartucho nao tem: os testes acusam (testar.py, vigia)
    e = &efeitos[efeito_ind[n & 511]];
    if (!e->comeco || peca_efeito[e->peca] >> 19 != ef_vaga) soava = ef_cala(); else soava = FALSE;
    if (soava && peca_efeito[e->peca] >> 19 != ef_vaga) { ef_vem = e; ef_adia = 2; }
    else ef_liga(e);
}

void som_sobra(void)                         // no tempo que sobra do quadro: adianta a conta da musica guardada (retoma.c), para a volta dela nao parar o jogo
{
    const Musica *m; const u8 *p; u16 v; static u16 sem_para;
    if (!guardada || troca || sem_para == guardada_q) return;
    if (chip_faltam || chip_espera || ef_vem || ef_emenda) return;
    pega(); v = (Z80RAM[0x102] & 4 && EF_DELE(Z80RAM[0x1F2])) || Z80RAM[0x100] & 4; Z80_releaseBus();
    if (v) return;                            // ha efeito tocando: a vaga 7 e dele
    if (!retoma_comeca(guardada_q)) { sem_para = guardada_q; return; }
    if (!retoma_falta()) return;
    m = &musicas[faixa(guardada, guardada_b) - 1]; p = abre_som(peca_musica[m->peca]) + ((u32)m->partitura << 8);
    do { retoma_anda(p, som_timbres, 2); v = GET_VCOUNTER; } while ((v < 190 || v > 226) && retoma_falta());
    if (ef_vaga != 0xFF) abre_som((u32)ef_vaga << 19);
}

static void linha_som(char *t, char marca, const char *nome, u16 v)       // "> MUSICA 12   "
{
    char d[6];
    u8 k = 0;
    *t++ = marca; *t++ = ' ';
    while (*nome) *t++ = *nome++;
    do { d[k++] = '0' + v % 10; v /= 10; } while (v);
    while (k) *t++ = d[--k];
    *t++ = ' '; *t++ = ' '; *t++ = ' '; *t = 0;
}

// Tela de sons: segurar B ao ligar. Esquerda e direita escolhem, cima e baixo trocam musica por efeito, A toca, B para.
void tela_de_sons(void)
{
    u16 i[2] = {1, 0}, lado = 0, antes = 0, b, j;      // o numero do original: musica 1 a 82; efeito 0 a 255, e + 256 = com os instrumentos da luta
    char t[40];
    VDP_drawText("SONS DO CTMD", 2, 2);
    VDP_drawText("ESQUERDA E DIREITA  ESCOLHEM", 2, 4);
    VDP_drawText("CIMA E BAIXO  MUSICA OU EFEITO", 2, 5);
    VDP_drawText("A TOCA   B PARA", 2, 6);
    while (TRUE)
    {
        j = JOY_readJoypad(JOY_1); b = j & ~antes; antes = j;
        if (b & (BUTTON_UP | BUTTON_DOWN)) lado ^= 1;
        if (b & (BUTTON_RIGHT | BUTTON_LEFT))
        {
            const s16 d = b & BUTTON_RIGHT ? 1 : -1;
            if (!lado) i[0] = (i[0] + N_MUSICAS - 1 + d) % N_MUSICAS + 1;
            else do i[1] = (i[1] + d) & 511; while (efeito_ind[i[1]] == 0xFFFF);
        }
        linha_som(t, lado ? ' ' : '>', "MUSICA ", i[0]); VDP_drawText(t, 2, 9);       // sem sprintf: a parte fixa do cartucho nao tem os 4 KB dele
        linha_som(t, lado ? '>' : ' ', "EFEITO ", i[1]); VDP_drawText(t, 2, 11);
        if ((b & BUTTON_A) && lado) efeito(i[1]);
        if ((b & BUTTON_A) && !lado) { toca_musica(0); SYS_doVBlankProcess(); toca_musica(i[0]); }
        if (b & BUTTON_B) { toca_musica(0); efeito(255); }
        som_quadro();
        SYS_doVBlankProcess();
    }
}

// A pausa da luta (CD:3E44). O motor do Z80 nao tem a ordem de retomar (saiu para dar lugar ao som de meio tamanho): o 68000 segura a musica e os sons gravados no ponto
// em que estao, com as notas presas e sem volume, e devolve tudo na volta. Quem chama guarda o que estava tocando.
u8 som_para(void)
{
    u8 toca, i;
    pega(); toca = Z80RAM[0x102] & 0x17; Z80RAM[0x102] &= ~0x17; Z80_releaseBus();
    quadro();                               // o motor acaba o quadro que estava fazendo
    pega();
    for (i = 0; i < 32; i++) if ((i & 3) != 3) YM2612_writeReg(i >> 4, 0x40 + (i & 15), 0x7F);
    YM2612_write(0, 0x2A); PSG(0x9F); PSG(0xBF); PSG(0xDF); PSG(0xFF);
    Z80_releaseBus();
    return toca;
}
void som_segue(u8 toca, u16 parado)
{
    u8 i; u16 v;
    pega();
    for (i = 0; i < 32; i++) if ((i & 3) != 3) { const vu8 *f = Z80RAM + MOTOR_VARS + (i >> 4 << 7) + 0x18 + (i & 15); v = f[0] + f[0x20]; YM2612_writeReg(i >> 4, 0x40 + (i & 15), min(v, 0x7F)); }
    YM2612_write(0, 0x2A);
    for (i = 0; i < 4; i++) { v = Z80RAM[MOTOR_VARS + 0x78 + i] + Z80RAM[MOTOR_VARS + 0x5B]; PSG(0x90 | i << 5 | min(v, 15)); }
    Z80RAM[MOTOR_FILA] = 0; conta_base += parado;        // o tempo parado nao entra na conta do andamento
    Z80RAM[0x102] |= toca; Z80_releaseBus();
}

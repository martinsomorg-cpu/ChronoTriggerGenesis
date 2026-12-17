// Musica e efeitos: motor XGM2 do SGDK, que roda no Z80 e nao pesa no jogo. As musicas saem de ferramentas/musica.py e os efeitos, de efeitos.py.
#include "jogo.h"
#include "lista_musicas.h"
#include "lista_efeitos.h"
#include "motor_som.h"

static const struct {u8 numero; u32 onde; u16 curta;} musicas[] = {LISTA_MUSICAS};     // curta: a que nao repete, quadros ate acabar
static const struct {u16 numero; u16 blocos; const u8 *dados; u16 quadros; const u16 (*chip)[4];} efeitos[] = {LISTA_EFEITOS};
#define N_MUSICAS (sizeof(musicas) / sizeof(*musicas))
#define N_EFEITOS (sizeof(efeitos) / sizeof(*efeitos))
static s16 agora, quer, passo;              // volume * 128: atual, pedido e quanto muda por quadro
static u8 nivel_pcm;
static void efeito_quadro(void);
static void laco_quadro(void);
static const u16 (*chip)[4];
static u16 chip_faltam, chip_espera, chip_antes[4];
static u32 espera_dados;               // musica pedida que ainda nao comecou
static u32 espera_ate;
static u8 proxima, troca;                     // troca de musica em andamento: qual entra e ha quantos quadros
static bool cauda;                          // mandaram parar: as notas ainda soam, sumindo
static u16 conta_base, conta_idade, conta_vez;
vu8 tocando;                                // musica atual; 0 = silencio
static u8 vinheta;                          // EC 14 n: a musica curta que esta tocando por cima (item ganho, bau selado)
static u16 vinheta_falta;                   // quadros que ainda faltam dela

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
    for (u16 i = 0; i < 3; i++) chip_antes[i] = 0xF000;
    chip_antes[3] = 0xFF;
    SYS_setVBlankCallback(efeito_quadro);
}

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
void troca_musica(u8 n)
{
    proxima = n; troca = 1; quer = agora;
}

bool trocando(void) { return troca != 0; }

u8 musica_tocando(void) { return tocando; }

void toca_musica(u8 n)                      // a mesma musica continua de uma cena para a outra
{
    // quadros de silencio antes de a musica comecar: no original, o tempo de mandar os instrumentos para o chip de som (medido; as outras levam uns 14)
    static const u8 demora[][2] = {{48, 40}, {124, 35}, {17, 8}, {18, 4}, {6, 46}};
    u16 i, j;
    if (n == tocando && !troca) return;
    troca = 0;
    for (i = 0; i < N_MUSICAS; i++)
        if (musicas[i].numero == n) 
        {                                   // como no original, musica nova entra no volume cheio: uma descida que ainda corria nao passa para ela
            if (agora != 255 << 7 || quer != agora) volume_musica(0, 255);
            if (tocando || cauda) XGM2_stop();
            cauda = FALSE; tocando = n; conta_idade = 0;
            espera_dados = musicas[i].onde; espera_ate = vtimer + 14;
            for (j = 0; j < sizeof(demora) / 2; j++) if (demora[j][0] == n) espera_ate = vtimer + demora[j][1];
            return;
        }
    if (tocando && !espera_dados) cauda = TRUE;      // como no original, parar nao corta: o que esta soando some em pouco mais de um segundo
    espera_dados = 0; tocando = 0;
}


void toca_vinheta(u8 n)                     // o roteiro devolve a musica da cena depois, com EA [SUPOSICAO: a do SNES volta do comeco]
{
    troca = 0;
    toca_musica(0); cauda = FALSE; XGM2_stop();
    toca_musica(n); vinheta = tocando ? n : 0;
}

bool vinheta_tocando(void)
{
    if (!vinheta) return FALSE;
    if (tocando != vinheta || (!espera_dados && !vinheta_falta)) vinheta = 0;
    return vinheta != 0;
}

static void aplica(u8 v)
{
    // o volume do original e linear; o do motor, nao
    static const u8 linear[33] = {0, 23, 28, 31, 34, 36, 38, 39, 42, 43, 46, 47, 49, 51, 51, 53, 55, 58, 58, 61, 64, 64, 69, 69, 74, 74, 81, 81, 81, 91, 91, 99, 100};
    // volume dos sons gravados, posto por nos no motor: passos de 1; 0,75; 0,5; 0,375 ... 0,125; mudo
    static const u8 limite[7] = {224, 159, 112, 80, 56, 40, 20};
    // na troca de uma musica para outra a descida vai ate quase sumir: volume do chip (6 vozes) e das ondas e pratos, de 4 em 4. Abaixo de 12 decibeis desce mais depressa, porque o chiado do proprio chip segura o som
    static const u8 exato_fm[65] = {0, 12, 16, 20, 22, 24, 26, 28, 29, 31, 33, 34, 35, 37, 38, 41, 42, 43, 43, 44, 46, 46, 47, 47, 49, 49, 51, 51, 53, 53, 53, 55, 55, 55, 58, 58, 58, 61, 61, 61, 64, 64, 64, 64, 69, 69, 69, 69, 74, 74, 74, 74, 81, 81, 81, 81, 91, 91, 91, 91, 91, 91, 100, 100, 100};
    static const u8 exato_psg[65] = {0, 1, 1, 1, 1, 1, 6, 8, 11, 15, 18, 18, 22, 22, 27, 32, 32, 32, 38, 38, 38, 38, 38, 45, 45, 45, 45, 45, 45, 54, 54, 54, 54, 54, 54, 54, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 85, 85, 85, 85, 85, 85, 85, 85, 85, 85, 85, 100, 100, 100, 100, 100, 100, 100, 100};
    const u8 p = troca ? exato_fm[(v + 3) >> 2] : linear[(v + 7) >> 3];
    u8 n = 0, i, b[10];
    XGM2_setFMVolume(p); XGM2_setPSGVolume(troca ? exato_psg[(v + 3) >> 2] : p);
    while (n < 7 && v < limite[n]) n++;
    if (n == nivel_pcm) return;
    nivel_pcm = n;
    for (i = 0; i < 6; i += 2) { b[i] = i < n - (n == 7) ? 0xCB : 0; b[i + 1] = b[i] ? 0x2F : 0; }
    b[6] = 0x47; b[7] = 0xCB; b[8] = 0x2F; b[9] = n == 7 ? 0xAF : n & 1 ? 0x80 : 0x78;
    Z80_requestBus(TRUE);
    for (i = 0; i < 10 && n; i++) { Z80_write(MOTOR_CONTA_1 + i, b[i]); Z80_write(MOTOR_CONTA_2 + i, b[i]); }
    Z80_write(MOTOR_VOLUME, n);
    Z80_releaseBus();
}

void volume_musica(u8 tempo, u8 v)          // vai ate v (0 a 255); tempo 128 = 5,3 s, medido no quarto
{
    quer = v << 7;
    passo = tempo ? (abs(quer - agora) / (tempo * 5 / 2 + 1)) + 1 : 0;
    if (!tempo) { agora = quer; aplica(v); }
}

void som_quadro(void)
{
    static s16 dado; static u32 quando;     // ultimo volume mandado para o motor, e quando
    laco_quadro();                          // fora da interrupcao: o motor nao aceita duas ordens ao mesmo tempo
    if (vinheta_falta) vinheta_falta--;
    if (espera_dados && (s32)(vtimer - espera_ate) >= 0)
    {
        const u8 *d = abre_musica(espera_dados);
        XGM2_play(d); espera_dados = 0; conta_idade = 0;
        if (vinheta && vinheta == tocando)  // musica curta: o arquivo fica dando voltas no silencio do fim (musica.py)
        {
            u16 i;
            for (i = 0; i < N_MUSICAS; i++) if (musicas[i].numero == vinheta) vinheta_falta = musicas[i].curta;
        }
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
        else if (troca == 60) { aplica(0); XGM2_stop(); XGM2_stopPCM(SOUND_PCM_CH1); XGM2_stopPCM(SOUND_PCM_CH2); }       // parar a musica nao para o som gravado dela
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
        if (agora < 2 << 7) { agora = quer = 0; cauda = FALSE; aplica(0); XGM2_stop(); }
        else if ((agora >> 10) != (dado >> 10) && vtimer - quando >= 3) { aplica(agora >> 7); dado = agora; quando = vtimer; }
        return;
    }
    if (agora == quer) return;
    if (agora < quer) { agora += passo; if (agora > quer || agora < 0) agora = quer; }
    else { agora -= passo; if (agora < quer) agora = quer; }
    if (agora == quer || ((agora >> 10) != (dado >> 10) && vtimer - quando >= 3)) { aplica(agora >> 7); dado = agora; quando = vtimer; }       // no maximo de 3 em 3 quadros (ver acima)
}

// Efeito sonoro, pelo numero do original. Toca por cima da musica; um novo corta o anterior. O som gravado vai no canal que sobra; os apitos puros e o
// agudo acima do que a gravacao alcanca vao nos canais de onda quadrada e de ruido, que as musicas deixam livres (a 6 e a 17 usam o ruido e, com ele, o canal 2).
// Misturar um efeito gravado com a musica, ou copiar muito desenho, ocupa o Z80 a ponto de ele perder quadros, e o motor nao os recupera: a musica ia
// ficando para tras.
// Aqui a conta do motor (quadros tocados + a tocar) e comparada com a do jogo, e o que faltou volta para a fila dele.
#define MOTOR_VARS 0x110
#define MOTOR_ACESSO (MOTOR_VARS + 0x50)
#define MOTOR_FILA (MOTOR_VARS + 0x54)
#define MOTOR_TOCADOS (MOTOR_VARS + 0x55)

static void acerta_musica(void)
{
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

static void efeito_quadro(void)
{
    static const u16 mudo[4] = {0xF000, 0xF000, 0xF000, 0xFF};
    const bool divide = tocando == 6 || tocando == 17;
    const u16 *l = mudo;
    u16 i;
    bool preso;
    acerta_musica();
    if (!chip) return;
    if (chip_espera) { chip_espera--; return; }
    if (chip_faltam) { chip_faltam--; l = *chip++; } else chip = NULL;
    preso = divide ? Z80_getAndRequestBus(TRUE) : TRUE;      // para o motor da musica nao escrever no meio
    for (i = 0; i < (divide ? 2 : 3); i++)
    {
        const u16 v = l[i], c = 0x80 | i << 5;
        if (v == chip_antes[i]) continue;
        if ((v ^ chip_antes[i]) & 0x3FF && v < 0xF000) { PSG(c | (v & 15)); PSG(v >> 4 & 63); }
        PSG(c | 0x10 | v >> 12);
        chip_antes[i] = v;
    }
    if (!divide && l[3] != chip_antes[3])
    {
        if (l[3] < 0xFF && chip_antes[3] >= 0xFF) { PSG(0xC0); PSG(0); PSG(0xE7); }
        PSG(l[3]); chip_antes[3] = l[3];
    }
    if (!preso) Z80_releaseBus();
}

// Efeito em laco (o SNES repete a amostra ate outro efeito tomar o lugar): fica no banco da cena (converter.py), toca o comeco e depois repete o laco
static const Laco *laco_vem;                // comeco tocando; o laco entra quando 'laco_falta' chegar a 0
static u16 laco_falta;
static bool laco_soa;
__attribute__((used, externally_visible)) u8 sem_laco;     // testes: 1 = como antes, sem os efeitos em laco

static void laco_quadro(void)
{
    if (!laco_vem || --laco_falta) return;
    XGM2_playPCMEx(laco_vem->dados + ((u16)laco_vem->comeco << 8), (u32)laco_vem->laco << 8, SOUND_PCM_CH3, 15, FALSE, TRUE);
    laco_vem = NULL;
}

static bool ef_banco;                       // o som gravado tocando esta no banco da cena (efs_cena)
__attribute__((used, externally_visible)) u16 ef_ultimo, ef_vezes, ef_mudos;    // testes: ultimo efeito pedido, quantos, e quantos com som gravado que nao foi achado

void laco_para(void)                        // antes de trocar os bancos da cena: o Z80 leria o que nao e mais o som
{
    if (laco_soa || ef_banco) XGM2_stopPCM(SOUND_PCM_CH3);
    laco_vem = NULL; laco_soa = ef_banco = FALSE;
}

void efeito(u16 n)                          // da fita: numero do original + 256 = gravado com os instrumentos daquela cena
{
    u16 i;
    laco_vem = NULL; laco_soa = ef_banco = FALSE;      // efeito novo toma o lugar do laco (mesmo canal)
    ef_ultimo = n; ef_vezes++;
    if (n == 255)                           // cala o efeito
    {
        XGM2_stopPCM(SOUND_PCM_CH3);
        chip_faltam = chip_espera = 0; if (!chip) chip = efeitos[0].chip;
        return;
    }
    for (i = 0; !sem_laco && lacos[i].cena != 0xFFFF; i++)
        if (lacos[i].numero == n && cena && lacos[i].cena == cena->numero)
        {
            const Laco *l = &lacos[i];
            chip_faltam = chip_espera = 0; if (!chip) chip = efeitos[0].chip;     // cala a onda quadrada de antes
            XGM2_playPCMEx(l->dados, (u32)l->comeco << 8, SOUND_PCM_CH3, 15, FALSE, FALSE);
            laco_vem = l; laco_soa = TRUE;
            laco_falta = ((u32)l->comeco * 256 * 240 / 53267) + 1;      // quadros do comeco (motor a 53267/4 Hz); o laco entra 1 quadro antes do fim, sem buraco
            if (laco_falta > 1) laco_falta--;
            return;
        }
    for (i = 0; i < N_EFEITOS; i++)
        if (efeitos[i].numero == n)
        {
            const u8 *d = efeitos[i].dados;
            if (!d && efeitos[i].blocos && cena)            // som no banco da cena
            {
                const EfCena *e;
                for (e = efs_cena; e->cena != 0xFFFF; e++) if (e->numero == n && e->cena == cena->numero) { d = e->dados; ef_banco = TRUE; break; }
            }
            if (!d && efeitos[i].blocos) ef_mudos++;
            if (d) XGM2_playPCMEx(d, (u32) efeitos[i].blocos << 8, SOUND_PCM_CH3, 15, FALSE, FALSE);
            else XGM2_stopPCM(SOUND_PCM_CH3);
            chip = efeitos[i].chip; chip_faltam = efeitos[i].quadros;
            chip_espera = d ? 1 : 0;                       // o som gravado sai um quadro depois da ordem
            return;
        }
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
    u16 i[2] = {0, 0}, lado = 0, antes = 0, b, j;
    const u16 n[2] = {N_MUSICAS, N_EFEITOS};
    char t[40];
    VDP_drawText("SONS DO GPKT", 2, 2);
    VDP_drawText("ESQUERDA E DIREITA  ESCOLHEM", 2, 4);
    VDP_drawText("CIMA E BAIXO  MUSICA OU EFEITO", 2, 5);
    VDP_drawText("A TOCA   B PARA A MUSICA", 2, 6);
    while (TRUE)
    {
        j = JOY_readJoypad(JOY_1); b = j & ~antes; antes = j;
        if (b & (BUTTON_UP | BUTTON_DOWN)) lado ^= 1;
        if (b & BUTTON_RIGHT) i[lado] = (i[lado] + 1) % n[lado];
        if (b & BUTTON_LEFT) i[lado] = i[lado] ? i[lado] - 1 : n[lado] - 1;
        linha_som(t, lado ? ' ' : '>', "MUSICA ", musicas[i[0]].numero); VDP_drawText(t, 2, 9);       // sem sprintf: a parte fixa do cartucho nao tem os 4 KB dele
        linha_som(t, lado ? '>' : ' ', "EFEITO ", efeitos[i[1]].numero); VDP_drawText(t, 2, 11);
        if ((b & BUTTON_A) && lado) efeito(efeitos[i[1]].numero);
        if ((b & BUTTON_A) && !lado) { toca_musica(0); SYS_doVBlankProcess(); toca_musica(musicas[i[0]].numero); }
        if (b & BUTTON_B) toca_musica(0);
        som_quadro();
        SYS_doVBlankProcess();
    }
}

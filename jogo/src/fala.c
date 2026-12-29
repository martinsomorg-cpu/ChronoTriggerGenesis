// tamanho:
#pragma GCC optimize ("O2", "no-tree-loop-distribute-patterns")
// Caixa de dialogo e letras.
#include "jogo.h"

#define texto menu_texto                    // o menu usa esta memoria com a caixa fechada (menu_tela.c)
__attribute__((used, externally_visible)) u32 texto[(LINHAS_TEXTO * 32 + 2) * 16];    // letras, coluna por coluna
static u8 texto_larg[LINHAS_TEXTO];         // sprites usados em cada linha de texto
static u8 caixa_no_alto, fala_so, fala_linha_nova, caixa_onde, caixa_quem;
static u16 fala_pausa;
static const u8 *nome_p;

// Abre do meio para fora em 10 quadros, escreve 1 letra por quadro e fecha do mesmo jeito, como no original.
enum {FALA_NADA, FALA_ABRE, FALA_LIMPA, FALA_ESCREVE, FALA_ESPERA, FALA_FECHA};
static const u8 *fala_p; static u8 fala_bit, fala_vem;       // onde a leitura esta, o bit, e o codigo que vem (ja decifrado)
u8 fala_estado, fala_solta;
static u8 fala_linha, fala_conta, fala_demora;
static s16 fala_x;
#define CAIXA_Y      (caixa_no_alto ? 8 : 131)

static void limpa_texto(u16 l)              // apaga uma linha de texto, so na memoria: na tela cada pedaco vai limpo quando a primeira letra entra nele (escreve_letra).
{
    if (l >= LINHAS_TEXTO) return;
    memset(&texto[l * 512], 0, 2048);
    texto_larg[l] = 0;                      // mandar a linha inteira custava 1.024 palavras; numa cena lenta iam 3 linhas num quadro so, a copia passava do intervalo da TV e a caixa sumia por 1 quadro na virada da pagina (36 textos em 11 cenas)
}

static void abertura_caixa(u16 k)           // k = 0 (fechada) a 10 (inteira)
{
    caixa_off = CAIXA_Y + 40 + k * 4;
    caixa_on = k ? CAIXA_Y + 40 - k * 4 : 0;
}

u8 escolhida;
static u8 linhas_escolha, mostra_mao;
bool fala_escolhe(void) { return mostra_mao; }
static const u8 *numero_texto(u8 bytes);

// O codigo que vem depois de fala_vem: a letra anterior escolhe a tabela (letras.py). Tabela: maior tamanho, quantos codigos de 1, 2, 3... bits, e os codigos em ordem
static void decifra(void)
{
    const u8 *q = fala_tab + fala_onde[fala_vem]; u8 m = *q++; const u8 *s = q + m; u16 n = 0, p = 0;
    for (; m; m--)
    {
        const u8 c = *q++;
        n <<= 1; if (*fala_p & fala_bit) n |= 1;
        if (!(fala_bit >>= 1)) { fala_bit = 0x80; fala_p++; }
        if ((u16)(n - p) < c) break;
        s += c; p = (p + c) << 1;
    }
    fala_vem = s[(u16)(n - p)];
}
static u8 pega(void) { const u8 c = fala_vem; if (c != 0xFF) decifra(); return c; }      // no fim da fala fica parado no FF

void fala_sai(u8 num)                       // quem fala saiu da janela da tela: a caixa dele fecha (so a que escolheu o lado sozinha)
{
    if (caixa_quem != num || caixa_onde || fala_estado == FALA_NADA || fala_estado == FALA_FECHA) return;
    if (fala_estado == FALA_ABRE && !fala_conta) { fala_estado = FALA_NADA; return; }
    fala_conta = fala_estado == FALA_ABRE ? 10 - fala_conta : 0; fala_estado = FALA_FECHA; mostra_mao = FALSE;
}
void fala(u16 n, const Objeto *quem, u8 onde, u8 linhas)
{
    linhas_escolha = linhas; escolhida = linhas >> 2 & 3; mostra_mao = FALSE;
    { const u16 *const f = n & 0x8000 ? falas_gerais : cena->falas; fala_p = (const u8 *)f + f[n & 0x7FFF]; fala_bit = 0x80; fala_vem = 0xFF; decifra(); nome_p = NULL; }
    cortina_fim(); fala_estado = FALA_ABRE; fala_conta = 0; fala_solta = 0; fala_pausa = 0; fala_so = fala_linha_nova = FALSE;
    fala_demora = 5;                        // o original leva 5 quadros antes de abrir
    caixa_onde = onde; caixa_quem = quem ? quem->num : NADA;      // o lado se decide na hora de abrir (C0, estado 5)
}

u32 *fala_memoria(void) { return texto; }

void fala_limpa(void) { creditos_fim(); cortina_fim(); fala_estado = FALA_NADA; fala_solta = 0; caixa_on = 0; memset(texto_larg, 0, sizeof(texto_larg)); }

static void escreve_letra(u8 c)
{
    const u32 *g = &letras[mulu(c, 48)];
    u16 l = 10 + fala_linha * 16, col = fala_x >> 3, s = (fala_x & 7) << 2, r;
    u16 p = (fala_linha * 32 + col) * 16;
    u32 *d = &texto[p + 2];
    for (r = 0; r < 12; r++, l++, g += 4, d++)
    {
        u32 cl = cor_letra[l], cs = cor_sombra[l], a, b;
        a = g[0] >> s; b = g[2] >> s;
        d[0] = (d[0] & ~(a | b)) | (a & cl) | (b & cs);
        if (s) { a = (g[0] << (32 - s)) | (g[1] >> s); b = (g[2] << (32 - s)) | (g[3] >> s); }
        else { a = g[1]; b = g[3]; }
        d[16] = (d[16] & ~(a | b)) | (a & cl) | (b & cs);
        if (s > 16)
        {
            a = g[1] << (32 - s); b = g[3] << (32 - s);
            d[32] = (d[32] & ~(a | b)) | (a & cl) | (b & cs);
        }
    }
    fala_x += letra_larg[c];
    {
        const u16 tem = texto_larg[fala_linha], vai = min(8, (fala_x >> 5) + 1), linha = fala_linha * 512; u16 de = p, ate = p + 48;
        if (vai > tem)                      // aparece mais um pedaco de 32 pontos (um sprite): ele vai inteiro, senao mostraria o texto da pagina anterior
        {
            if (linha + tem * 64 < de) de = linha + tem * 64;
            if (linha + vai * 64 > ate) ate = linha + vai * 64;
            texto_larg[fala_linha] = vai;
        }
        DMA_queueDma(DMA_VRAM, &texto[de], TILE_TEXTO * 32 + de * 4, (ate - de) * 2, 2);
    }
}

static const u8 *numero_texto(u8 bytes)     // o numero guardado pelo roteiro (1 a 3 bytes), sem zeros a esquerda
{
    static u8 t[9];
    u32 v = mem[0x400];
    u8 k = 8;
    if (bytes > 1) v |= mem[0x401] << 8;
    if (bytes > 2) v |= (u32)mem[0x402] << 16;
    t[8] = 0xFF;
    do { t[--k] = ALGARISMO_0 + v % 10; v /= 10; } while (v && k);
    return &t[k];
}

static const u8 *nome_de(u8 c)              // E0 a E7: heroi ou a nave; E8 a EA: quem esta na vaga do grupo (vazia: o primeiro nome, como no original)
{
    if (c >= 0xE8) { c = grupo[c - 0xE8]; return nome_heroi[c < 7 ? c : 0]; }
    return nome_heroi[c - 0xE0];
}

u8 escreve_solta(Solta *s, u32 *d, u16 larg, u8 clara, u8 escura, u8 quantas)     // um nome sem caixa, umas letras por quadro: d = larg x 2 tiles, coluna por coluna, ja limpo
{
    const u32 cl = clara * 0x11111111, cs = escura * 0x11111111;
    u16 r;
    while (quantas)                         // devolve FALSE quando acaba; s->x fica com a largura
    {
        u8 c = *s->t++;
        if (c == 0xFF) { if (!s->volta) { s->t--; return FALSE; } s->t = s->volta; s->volta = NULL; continue; }
        if (c >= 0xE0 && c < 0xF0) { s->volta = s->t; s->t = nome_de(c); continue; }
        if (c >= 0xF0 || s->x + letra_larg[c] > larg << 3) continue;          // cabe pela largura da letra, como no SNES: 'Guardia Forest' tem 85 pontos
        const u32 *g = &letras[mulu(c, 48)];
        const u16 k = (s->x & 7) << 2;
        const u16 cabe = larg - (s->x >> 3);                                 // colunas de 8 pontos daqui ao fim
        u32 *p = d + (s->x >> 3) * 16 + 2;
        for (r = 0; r < 12; r++, g += 4, p++)
        {
            p[0] |= ((g[0] >> k) & cl) | ((g[2] >> k) & cs);
            if (cabe > 1) p[16] |= (((k ? g[0] << (32 - k) : 0) | g[1] >> k) & cl) | (((k ? g[2] << (32 - k) : 0) | g[3] >> k) & cs);
            if (k && cabe > 2) p[32] |= ((g[1] << (32 - k)) & cl) | ((g[3] << (32 - k)) & cs);
        }
        s->x += letra_larg[c];
        quantas--;
    }
    return TRUE;
}

static u8 proxima(void)                     // proxima letra, trocando os nomes dos personagens
{
    u8 c;
    if (nome_p)
    {
        if (*nome_p != 0xFF) return *nome_p++;
        nome_p = NULL;
    }
    c = pega();
    if (c == 0xF8) { nome_p = numero_texto(pega()); return proxima(); }
    if (c == 0xF7) { nome_p = nomes_itens[mem[0x200]]; return proxima(); }     // <ITM>: o item que o roteiro guardou em 7F0200
    if (c < sizeof(letra_larg) || c >= 0xF0) return c;
    nome_p = c < 0xE0 ? dicio + dicio_onde[c - sizeof(letra_larg)] : nome_de(c);     // um trecho do dicionario do original (converter.py, encurta), ou um nome
    return proxima();                       // o nome pode estar vazio
}

void atualiza_fala(void)
{
    u8 c;
    if ((acao_nova & AC_TROCA) && fala_estado != FALA_NADA && fala_estado != FALA_ABRE && fala_estado != FALA_FECHA) { caixa_no_alto ^= 1; abertura_caixa(10); }      // C0:1985: com a caixa aberta, o botao da troca muda ela de lugar
    switch (fala_estado)
    {
        case FALA_ABRE:
            if (fala_demora) { fala_demora--; break; }
            if (!fala_conta) caixa_no_alto = caixa_onde ? caixa_onde == 1 : caixa_quem != NADA && fala_de_cima(OBJP(caixa_quem));
            limpa_texto(fala_conta);
            if (fala_conta) abertura_caixa(fala_conta);
            fala_linha = 0; fala_x = 8;
            if (++fala_conta <= 10) break;
            fala_estado = FALA_ESCREVE;     // a primeira letra sai junto com a caixa inteira
            // fall through
        case FALA_ESCREVE:
            if (fala_pausa) { fala_pausa--; break; }
            c = proxima();
            if (c == 0xFB) { fala_x += 12; c = proxima(); }
            // C0:2126: na quarta linha a quebra vira pagina nova, sozinha; F6 espera o botao antes da linha
            if (c == 0xFC && fala_linha < LINHAS_TEXTO - 1) { fala_linha++; fala_x = 8; }
            else if (c == 0xF9) fala_pausa = pega() * 15 + 1;
            else if (c == 0xFA || c == 0xFC) { fala_so = TRUE; fala_estado = FALA_ESPERA; }
            else if (c == 0xF6) { fala_linha_nova = TRUE; fala_estado = FALA_ESPERA; }
            else if (c >= 0xFD) fala_estado = FALA_ESPERA;
            else escreve_letra(c);
            break;
        case FALA_LIMPA:                    // pagina seguinte
            if (!fala_conta) memset(texto_larg, 0, sizeof(texto_larg));
            limpa_texto(fala_conta);
            fala_linha = 0; fala_x = 8;
            if (++fala_conta > 3) fala_estado = FALA_ESCREVE;
            break;
        case FALA_ESPERA:
            if (linhas_escolha && fala_vem == 0xFF)
            {
                const u8 de = linhas_escolha >> 2 & 3, ate = linhas_escolha & 3;
                mostra_mao = TRUE;
                if (botoes_novos & BUTTON_DOWN) escolhida = escolhida == ate ? de : escolhida + 1;
                else if (botoes_novos & BUTTON_UP) escolhida = escolhida == de ? ate : escolhida - 1;
                if (acao_nova & AC_OK) { fala_estado = FALA_FECHA; fala_conta = 0; mostra_mao = FALSE; }
                break;
            }
            if (fala_so || (acao_nova & AC_OK))      // so o de confirmar: correr (B) nao fecha, e Start para o jogo [CERTO, os 12 botoes testados no SNES]
            {
                fala_so = FALSE;
                if (fala_linha_nova)
                {
                    fala_linha_nova = FALSE;
                    if (fala_linha < LINHAS_TEXTO - 1) { fala_linha++; fala_x = 8; fala_estado = FALA_ESCREVE; break; }
                }
                fala_estado = fala_vem == 0xFF ? FALA_FECHA : FALA_LIMPA;
                fala_conta = 0;
            }
            break;
        case FALA_FECHA:
            abertura_caixa(9 - fala_conta);
            if (++fala_conta > 9) { fala_estado = FALA_NADA; botoes_novos = botoes_desde = 0; }     // o aperto que fechou a fala nao conta para os jogos [SUPOSICAO]
            break;
    }
}

u16 desenha_texto(u16 n)
{
    u16 l, x, y = (caixa_no_alto ? 8 : 131) + 8;
    if (!caixa_on) return n;
    if (mostra_mao) { VDP_setSpriteFull(n, 16, y + 2 + escolhida * 16, SPRITE_SIZE(2, 2), TILE_ATTR_FULL(PAL3, 1, 0, 0, TILE_MAO), n + 1); n++; }
    for (l = 0; l < LINHAS_TEXTO; l++, y += 16)
        if (y >= caixa_on && y + 16 <= caixa_off)
            for (x = 0; x < texto_larg[l]; x++, n++)
                VDP_setSpriteFull(n, x * 32, y, SPRITE_SIZE(4, 2), TILE_ATTR_FULL(PAL3, 1, 0, 0, TILE_TEXTO + l * 64 + x * 8), n + 1);
    return n;
}

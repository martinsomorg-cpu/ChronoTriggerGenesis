// Os cenarios das cinco epocas que o Lavos chama na ultima luta (479): o golpe "Time warp" e os claroes do fim. No SNES sao a camada 3, com 48 cores, somada ao tunel.
// Aqui o tunel passa para o plano de tras e a epoca entra no da frente, na paleta 1, que esta cena nao usa. O Mega nao soma dois cenarios: cada cor da epoca ja leva junto
// a cor media do tunel naquele momento. Os desenhos vem apertados (ferramentas/eras.py) e se abrem de 8 em 8 blocos (era_a.s), nas sobras da memoria de video dos objetos.
#include "jogo.h"
#include "golpe_dados.h"
#include "cartucho.h"
#include "eras.h"
#define FRIO __attribute__((section(".gcc_except_table.tela_c"), optimize("Os"), noinline))
typedef struct { u16 cor[15], n, linha[28], bits; u8 fila[256]; } EraRom;      // como eras.py escreve
enum {E_PARADA, E_LIMPA, E_DESENHOS, E_MOSTRA};
#ifndef ROM_ERAS_0                          // sem as pecas (golpe_dados.py so as faz com ERAS=1: ainda passam do cartucho) o tunel fica como esta
void era_pede(u8 a) { (void)a; }
void era_luz(bool acende) { (void)acende; }
void era_passo(void) {}
void era_cores(void) {}
void era_fileira(u8 l, u16 *a, u16 *b) { (void)l; (void)a; (void)b; }
bool era_ocupada(void) { return FALSE; }
#else
extern void era_blocos(EraLe *l, u32 *para, u16 n, const u8 *tab, const u8 *fila);
extern u16 tunel_medio(void); extern bool c3_fileira(u8 l), objetos_toma_sobras(void);
#define ERA Era *const e = era_memoria()
static const EraRom *abre(const Era *e)             // na vaga 4; quem chama devolve o banco que estava la
{
    static const u32 onde[5] = {ROM_ERAS_0, ROM_ERAS_1, ROM_ERAS_2, ROM_ERAS_3, ROM_ERAS_4};
    const u32 o = onde[e->qual - 1];
    SYS_setBank(4, o >> 19); return (const EraRom *)(0x200000 | (o & 0x7FFFF));
}
static u16 bloco_de(u8 n) { return n < 128 ? TILE_MEXE + n : n < 192 ? 0xD800 / 32 - 128 + n : 0xF680 / 32 - 192 + n; }      // onde o desenho n mora: os tres pedacos que sobram
FRIO void era_pede(u8 a)                    // F2: 0 a 4, ou 5 = nenhuma
{
    ERA;
    if (e->fora || (!e->atras && !objetos_toma_sobras())) { e->fora = 1; return; }       // sem lugar na memoria de video o tunel fica como esta
    e->qual = a < 5 ? a + 1 : 0; e->luz = e->alvo = 0;
    if (e->mostra || !e->atras) { e->mostra = 0; e->fase = E_LIMPA; e->k = 0; }
    else if (e->fase != E_LIMPA) { e->fase = e->qual ? E_DESENHOS : E_PARADA; e->k = 0; }
}
bool era_ocupada(void) { ERA; return e->fase == E_LIMPA || e->fase == E_DESENHOS; }
void era_luz(bool acende) { ERA; e->alvo = acende ? 32 : 0; }
FRIO void era_fileira(u8 l, u16 *a, u16 *b)       // a fileira l da janela: o tunel vai para tras e a epoca, se ha, fica na frente
{
    ERA; const EraRom *r; const u8 *m; u8 x, v; u16 ant;
    if (!e->atras) return;
    memcpy(b, a, 64 + 2); memset(a, 0, 64 + 2);
    if (!e->mostra || l >= 28) return;
    ant = SYS_getBank(4); r = abre(e); m = (const u8 *)r + r->linha[l]; v = *m++;
    for (x = 0; x < 32; )
    {
        const u8 c = *m++; u8 n = (c & (c & 0x80 ? 15 : 63)) + 1, t;
        if (!(c & 0xC0)) { x += n; continue; }
        if (c & 0x80) { const u16 at = 0xA000 | (u16)(c & 0x30) << 7; for (t = *m++; n; n--) { a[x++] = at | bloco_de(t); t += c & 0x40 ? -1 : 1; } }
        else for (; n; n--) a[x++] = 0xA000 | bloco_de(++v);
    }
    SYS_setBank(4, ant);
}
FRIO void era_cores(void)                   // a epoca, na luz do momento, somada a cor media do tunel
{
    ERA; const u16 t = tunel_medio(); u8 i;
    if (!e->mostra) return;
    const u16 ant = SYS_getBank(4); const EraRom *const r = abre(e);
    for (i = 0; i < 15; i++)
    {
        const u16 c = r->cor[i]; u16 s, d = 0; u8 k;
        for (k = 0; k < 15; k += 5) { s = (mulu(c >> k & 31, e->luz) >> 5) + (t >> k & 31); if (s > 31) s = 31; d |= (s >> 1 & 14) << (k == 0 ? 0 : k == 5 ? 4 : 8); }
        cor_viva(17 + i, d);
    }
    SYS_setBank(4, ant); cor_viva(0xFF, 0);
}
FRIO void era_passo(void)                   // um por quadro (tunel_passo, rola.c)
{
    ERA; u8 i; u16 ant;
    if (e->luz != e->alvo)
    {
        e->luz += e->alvo > e->luz ? 1 : -1; era_cores();
        if (!e->alvo && e->luz == 2 && e->mostra) { e->mostra = e->qual = 0; e->fase = E_LIMPA; e->k = 0; }       // no SNES ela some somada a zero; aqui ficaria a silhueta
    }
    switch (e->fase)
    {
    case E_LIMPA: e->atras = 1;             /* fall through */
    case E_MOSTRA:
        if (e->fase == E_MOSTRA && e->luz < 3) return;
        for (i = 0; i < 7 && e->k < 28; i++, e->k++) if (!c3_fileira(e->k)) return;
        if (e->k < 28) return;
        e->k = 0; e->fase = e->fase == E_LIMPA && e->qual ? E_DESENHOS : E_PARADA;
        return;
    case E_DESENHOS:
    {
        const EraRom *r; u32 *t = (u32 *)DMA_allocateTemp(8 * 16); if (!t) return;
        ant = SYS_getBank(4); r = abre(e);
        if (!e->k) { e->le.p = (const u8 *)r + r->bits + 2; e->le.buf = *(const u16 *)((const u8 *)r + r->bits); e->le.falta = 8; }
        i = min(8, r->n - e->k); era_blocos(&e->le, t, i, gd_era_tab, r->fila); DMA_queueDma(DMA_VRAM, t, bloco_de(e->k) * 32, i * 16, 2); e->k += i;
        if (e->k >= r->n) { e->mostra = 1; e->fase = E_MOSTRA; e->k = 0; era_cores(); }
        SYS_setBank(4, ant);
        return;
    }
    }
}
#endif

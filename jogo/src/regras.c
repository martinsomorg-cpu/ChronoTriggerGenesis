// Ponte entre as regras da luta traduzidas da ROM (regras_rom.s, feito por ferramentas/regras.py) e o motor do jogo.
// As regras correm como no original, num laco so, dentro de uma tarefa que usa o tempo que sobra de cada quadro. Quando precisam de imagem,
// tempo ou menu elas pedem (S_...), e a luta (batalha.c) atende. Aqui moram tambem a ficha dos herois, a preparacao da luta e as listas do menu.
#pragma GCC optimize("Os")
#include "jogo.h"
#include "regras.h"
#define BANCO_REGRAS 11                     // ferramentas/regras.py; vaga 5, que na luta alterna com o banco da cena
#define PONTE __attribute__((used, externally_visible))
PONTE u8 *regras_base, regras_fica[REGRAS_FICA] __attribute__((aligned(2)));
PONTE vu32 regras_ruim;                     // diferente de 0: as regras passaram por um caminho que nao foi traduzido (o vigia mostra)
vu8 regras_estado; u8 regras_pedido, regras_arg;
PONTE u16 *regras_pilha;
static u8 banco_agora;
extern const u8 *const r_rcc, *const r_rff, *const r_rspr, *const r_rtipo, *const r_rcf;
#define CC(a) (r_rcc[(u16)((a) - 0xCC0000)])       // a tabela CC:xxxx da ROM

// ------------------------------------------------------------------ parte fixa: a troca do banco e a tarefa
u8 banco5(u8 regras) { const u8 a = banco_agora; banco_agora = regras; *(vu8 *)0xA130FB = regras ? banco_fisico[BANCO_REGRAS] : SYS_getBank(5); return a; }    // devolve o que estava, para quem chama repor
__attribute__((used, externally_visible)) u16 passa[3];
#define longa (*(u8 *)&passa[2])          // quadros seguidos com a mesma conta
void regras_corre(void)                     // no lugar da espera pelo fim do quadro (a do SGDK acordaria a tarefa com outro banco a vista)
{
    const u32 q = vtimer; 
    luta_sobra(); if (vtimer != q) { passa[0]++; return; }
    do { if (regras_estado == R_CORRE) { *(vu8 *)0xA130FB = banco_fisico[BANCO_REGRAS]; TSK_userYield(); *(vu8 *)0xA130FB = banco_agora ? banco_fisico[BANCO_REGRAS] : SYS_getBank(5); }
        if (vtimer != q)
        {   // conta comprida (a de quem acabou de escolher o golpe levava 13 quadros, contra 3 no SNES): do quinto quadro em diante ela ganha um quadro inteiro para cada imagem
            if (longa < 4) longa++; else if (vtimer == q + 1) continue;
            if (GET_VCOUNTER < 224 || GET_VCOUNTER > 240) passa[1]++;
            return;
        }
    } while ((longa > 3 && regras_estado == R_CORRE) || (luta_adianta() && vtimer == q));                          // acabou a volta e a proxima ja esta na hora: segue no tempo que sobra deste quadro
    if (vtimer != q) return;
    { extern void golpe_sobra(void); golpe_sobra(); }                 // as pecas do golpe que faltam ou mudaram de cor
    som_sobra();                                                      // a conta da musica da cena, para a volta dela nao parar o jogo
    while (vtimer == q);
}
static __attribute__((noinline)) void direto(void (*f)(void))      // as rotinas traduzidas guardam em a5 o lugar da memoria do SNES
{
    register void (*g)(void) asm("a0") = f; register u8 *b asm("a1") = regras_base;
    asm volatile("move.l %%a5,-(%%sp)\n\tmove.l %1,%%a5\n\tjsr (%0)\n\tmove.l (%%sp)+,%%a5" : "+a"(g), "+a"(b) : : "d0", "d1", "cc", "memory");
}
void regras_varias(void (*const *f)(void)) { const u8 a = banco5(1); while (*f) direto(*f++); banco5(a); }       // uma lista delas, com uma troca de banco so
void regras_chama(void (*f)(void)) { const u8 a = banco5(1); direto(f); banco5(a); }
typedef u32 __attribute__((may_alias)) mem32;
void regras_limpa(void (*f)(void))          // para as que no original correm na interrupcao, com outra pagina de rascunho: podem cair no meio de uma conta das regras, e devolvem o rascunho e os registradores
{
    u32 g[9]; u8 a; mem32 *const p = (mem32 *)(regras_base - 7), *const q = (mem32 *)(regras_base - 0xCB), *const r = (mem32 *)(regras_base + 1);
    g[0] = p[0]; g[1] = p[1]; g[2] = q[0]; g[3] = q[1]; g[4] = r[0]; g[5] = r[1]; g[6] = r[2]; g[7] = r[3]; g[8] = *(mem16 *)&r[4];
    a = banco5(1); direto(f); banco5(a);
    p[0] = g[0]; p[1] = g[1]; q[0] = g[2]; q[1] = g[3]; r[0] = g[4]; r[1] = g[5]; r[2] = g[6]; r[3] = g[7]; *(mem16 *)&r[4] = g[8];
}
LUTA void regras_protege(void (*f)(void))   // para as que o menu chama com as regras paradas no meio de um golpe: no original usam outra pagina de rascunho, aqui o rascunho (00 a EF) volta como estava
{
    u32 g[60]; u16 i; mem32 *const p = (mem32 *)(regras_base - 0xEF);
    for (i = 0; i < 60; i++) g[i] = p[i];
    direto(f);
    for (i = 0; i < 60; i++) p[i] = g[i];
}
static LUTA void tarefa(void) { direto(regras_luta_); regras_estado = R_FIM; for (;;) TSK_superPost(TRUE); }
void regras_comeca(void)
{
    u16 i;
    extern u16 task_sr;
    for (i = 0; i < REGRAS_PILHA / 2; i++) regras_pilha[i] = 0x5A5A;      // para medir quanto dela se usa
    regras_ruim = 0; regras_estado = R_CORRE; task_sr = 0;
    TSK_userSet(tarefa);
    { register u32 x asm("a0") = (u32)(regras_pilha + REGRAS_PILHA / 2); asm volatile("move.l %0,%%usp" : : "a"(x)); }
}

// ------------------------------------------------------------------ o que as regras chamam (correm na tarefa: nada daqui mexe no video nem no som)
static LUTA void pede(u8 n, u8 a) { longa = 0; regras_arg = a; regras_pedido = n; regras_estado = R_PEDE; do TSK_superPost(TRUE); while (regras_estado == R_PEDE); }
void luta_monta(void);                      // servico 0 (abaixo)
PONTE LUTA void servico(void)
{
    u16 g[9]; u8 i; const u8 n = gAL;
    for (i = 0; i < 9; i++) g[i] = REG_(i);
    switch (n)
    {
        case 0: luta_monta(); pede(S_CENA, 0); break;
        case 1: direto(regras_pronto_); break;
        case 2: direto(regras_tira_); break;
        case 3:                             // CC:F6F0: dois quadros; em cada um os inimigos escolhem o rumo e as caixas de cada um se refazem
            direto(regras_move_); direto(regras_caixas_); pede(S_ESPERA, 0); direto(regras_move_); direto(regras_caixas_); break;
        case 5: direto(regras_posicao_); break;
        case 7: direto(regras_area_); break;
        default: pede(n, 0); break;
    }
    for (i = 0; i < 9; i++) REG_(i) = g[i];
}
PONTE LUTA void fim_luta(void) {}
PONTE LUTA void mensagem(void) { pede(S_TEXTO, gAL); }
PONTE LUTA void aviso(void) { pede(S_AVISO, gAL); }
PONTE LUTA void le_controle(void)           // C2:8002: 0401 = B Y Sel St U D L R, 0400 = A X L R
{
    MEMORIA; const u16 b = botoes; u8 a = 0, c = 0;
    if (b & BUTTON_A) a |= 0x80;
    if (b & BUTTON_X) a |= 0x40;
    if (b & BUTTON_Z) a |= 0x20;
    if (b & BUTTON_C) a |= 0x10;
    if (b & BUTTON_B) c |= 0x80;
    if (b & BUTTON_Y) c |= 0x40;
    if (b & BUTTON_START) c |= 0x10;
    if (b & BUTTON_UP) c |= 8;
    if (b & BUTTON_DOWN) c |= 4;
    if (b & BUTTON_LEFT) c |= 2;
    if (b & BUTTON_RIGHT) c |= 1;
    S(0x400) = a; S(0x401) = c;
    { extern u32 jogo_inicio; S(0x401) = (vtimer - jogo_inicio) / 60 % 60; }      // a tela de controle nao chega ate as regras: quem le 7E:0401 e o Wonder Shot (C1:EE27), e la moram os segundos do relogio do jogo
}
static vu8 som_f[8]; static vu8 som_e, som_s;       // sons pedidos pelas regras, tocados no quadro seguinte
PONTE LUTA void som(void) { MEMORIA; const u8 c = S(0x1E00); if (c == 0x18 || c == 0x19) { som_f[som_e & 7] = S(0x1E01); som_e++; } }
void regras_sons(void) { while (som_s != som_e) efeito(som_f[som_s++ & 7] | 256); }
PONTE LUTA void itens_nada(void) {}
static LUTA void devolve(u8 k)              // C1:B6D1: item escolhido e nao usado volta para a mochila
{
    MEMORIA; const u8 c = 7 * k; u16 i;
    if (!(SX(0x93EF, c) & 0x40)) return;
    SX(0x93EF, c) &= ~0x40;
    for (i = 0; i < 256; i++) if (item_num[i] == SX(0x93F4, c)) { item_qtd[i]++; gasta(item_num[i], TRUE); return; }
}
PONTE LUTA void item_devolve(void) { MEMORIA; devolve(S(0x14)); }
PONTE LUTA void itens_devolve(void) { u16 i; devolve(0); devolve(1); devolve(2); for (i = 0; i < 256; i++) if (!item_qtd[i]) item_num[i] = 0; }
PONTE LUTA void item_ganha(void) { ganha_item(gY); }

// ------------------------------------------------------------------ a preparacao da luta
Quem quem_luta[11];                         // 0 a 2 os herois, 3 a 10 os inimigos (a vaga do 83)
static u8 sorte_i;                          // 29AD: onde a luta passada parou na tabela de sorteios
extern u8 modo_espera, config[];
LUTA void regras_prepara(u16 bits)          // o que o mapa entrega para a luta (C0:0617 em diante), antes de as regras comecarem
{
    MEMORIA; u8 i; const u32 o = ouro;
    memset(regras_base - (REGRAS_MEM - 1), 0, REGRAS_MEM + 32); memset(regras_base + GOLPE_G1 - (GOLPE_G1_TAM - 1), 0, GOLPE_G1_TAM);
    S(0x101E0) = mem[0x1E0];                // quem ja recebeu a magia do Spekkio: sem isto ninguem aprende as tecnicas de magia (C1:F45F)
    for (i = 0; i < 9; i++) SX(0x2980, i) = 0x80;
    for (i = 0; i < 3; i++) if (quem_luta[i].obj != NADA) SX(0x2980, i) = quem_luta[i].id;
    S(0x2989) = bits; S(0x2990) = modo_espera ? config[0] & 0xBF : config[0] | 0x40; S(0x2991) = config[1]; S(0x2992) = config[2];      // o que o jogador escolheu no Config: velocidade da luta, das mensagens, barra; o bit 6 e o modo Active
    S(0x29AD) = sorte_i; S(0x29AC) = luta_pede[0]; S(0x29AF) = ENTROU;
    for (i = 0; i < 8; i++)
    {
        const Quem *q = &quem_luta[3 + i]; const u8 k = 12 * i;
        SX(0x29C5, k) = SX(0x29C4, k) = 0xFF;
        if (q->obj == NADA) continue;
        SX(0x29C4, k) = q->id; SX(0x29C5, k) = 0; SX(0x29C6, k) = (q->parado ? 0x40 : 0) | (q->oculto ? 0x80 : 0);
    }
    S(0x2C53) = o; S(0x2C54) = o >> 8; S(0x2C55) = o >> 16; S(0x2880) = 0;
    if (mem[0xBA] & 1)                      // presos na Blackbird (CF:FB65): quem esta sem as armas nao luta, e sem a mochila ninguem usa item
    {
        for (i = 0; i < 3; i++) if (quem_luta[i].obj != NADA) SX(0xA09B, i) = mem[0xB4 + (quem_luta[i].id & 7)];
        S(0xA0A7) = (mem[0xBA] & 2) ^ 2;
    }
    som_e = som_s = 0;
}

u8 luta_partes;                             // AA63: ha inimigo preso em outro (as partes acompanham o dono)
LUTA void luta_monta(void)                  // servico 0 (CC:F000 em diante): quem esta onde, tamanho e passo de cada um, memoria do menu
{
    MEMORIA; u8 i; u16 k;
    for (i = 0; i < 5; i++) SX(0x95D5, i) = SX(0xA6D9, i) = 0xFF;
    S(0xA6DF) = 0xFF;
    for (i = 0; i < 8; i++) { SX(0x974A, i) = SX(0x9752, i) = 0xFF; SX(0x9897, i) = SX(0x989F, i) = 0x20; }
    for (i = 0; i < 4; i++) SX(0x99D4, i) = 0xFF;
    S(0x9919) = S(0x93F3) = S(0x93FA) = S(0x9401) = 0xFF; S(0x99D9) = 3; S(0x9F34) = 1; S(0xA5CC) = 0xC0;
    S(0x99E1) = (S(0x2990) & 0x40) ^ 0x40; luta_partes = 0;
    for (i = 0; i < 11; i++)
    {
        const Quem *q = &quem_luta[i]; const Objeto *o = &obj[q->obj]; const u8 e = i - 3, *d; u8 vel, pausa;
        if (q->obj == NADA) continue;
        SX(0x96F5, i) = 1; SX(0x96DB, i) = o->dir; SX(0x1D0C, i) = (o->x >> 4) - cam_x; SX(0x1D23, i) = (o->y >> 4) - cam_y;
        SX(0x9713, i) = 0xF0;
        if (i < 3) { SX(0x971E, i) = SX(0x9729, i) = 8; SX(0x98BF, i) = 2; SX(0x973F, i) = 1; continue; }
        d = r_rspr + 10 * q->id; vel = d[9] & 7; pausa = d[9] >> 4;
        SX(0x9708, i) = d[5]; SX(0x9713, i) = d[6]; SX(0x971E, i) = d[7]; SX(0x9729, i) = d[8]; SX(0x98BF, i) = vel; SX(0x973F, i) = SX(0x9819, e) = pausa;
        SX(0x989F, e) = r_rcf[0xF544 - 0xF500 + (pausa >> 1) * 4 + (vel >> 1)]; SX(0x9897, e) = SX(0x989F, e) + e;
        if (d[4] & 0x80) SX(0xA5CD, i) = 0x80;
        if (d[4] & 8) { luta_partes++; S(0xA002) = e; }
        if (q->id == 0xD8 || q->id == 0x94 || q->id == 0xAD) SX(0x1D23, i)++;       // CC:EC17
        SX(0x9FF7, i) = q->oculto ? 0x80 : 0;
        for (k = 0; k < 0x80 && !(r_rtipo[k] == 0xFF && r_rtipo[k + 1] == 0xFF); k += 4) if (r_rtipo[k] == q->id && !r_rtipo[k + 1] && r_rtipo[k + 2] == 3) S(0xA0A7) |= 1;
    }
    if (luta_partes) for (i = 0; i < 8; i++) if (SX(0x96F8, i)) { const u8 e = S(0xA002); SX(0xAA64, i) = SX(0x1D0F, i) - SX(0x1D0F, e); SX(0xAA6C, i) = SX(0x1D26, i) - SX(0x1D26, e); }
    direto(regras_caixas_);
}

// ------------------------------------------------------------------ as listas do menu: tecnicas e itens
u8 tec_cod[20], tec_ent[20], tec_n;         // cada linha: a tecnica (FC = titulo das duplas, FD = das triplas, FF = nada) e onde esta a ficha dela
u16 itens_vaga[3];
LUTA void tec_lista(u8 p)                   // CC:1000 em diante
{
    MEMORIA; u8 g[240], i; u16 k;
    for (k = 0; k < 240; k++) g[k] = SX(0, k);
    for (k = 0; k < 140; k++) SX(0x1A80, k) = 0xFF;
    S(6) = p; direto(regras_tec1_); S(6) = p; direto(regras_tec2_); S(6) = p; direto(regras_tec3_);
    for (k = 0; k < 240; k++) SX(0, k) = g[k];
    memset(tec_cod, 0xFF, sizeof(tec_cod)); tec_n = 0;
    for (i = 0; i < 19; i++)
    {
        const u8 c = SX(0x1A80, 7 * i);
        if (i == 8 || i == 9 || c == 0xFF) continue;
        if (i >= 10 && i < 16 && (!tec_n || tec_ent[tec_n - 1] < 8)) { tec_cod[tec_n] = 0xFC; tec_ent[tec_n++] = 8; }
        if (i == 18) { tec_cod[tec_n] = 0xFD; tec_ent[tec_n++] = 16; }
        if (tec_n < 20) { tec_cod[tec_n] = c; tec_ent[tec_n++] = i; }
    }
}
LUTA bool tec_pode(u8 linha, u8 p)          // a linha acende: MP de todos, os parceiros prontos (C1:0CC8 em diante)
{
    MEMORIA; const u8 c = tec_cod[linha], e = 7 * tec_ent[linha]; u8 i, a;
    if (c == 0xFC) return S(0xA6DE) >= 2;
    if (c == 0xFD) return S(0xA6DE) >= 3;
    if (c >= 0xF0 || SX(0xA0D1, p)) return FALSE;
    if (c == 0x74 && FICHA(4, F_EQUIPO + 2) != 0x42) return FALSE;      // Grand Dream pede a Masamune com o Frog (C1:0EE1)
    a = SX(0x1A83, e); if (!(a & 0x80) && S16(0x5E34) < a) return FALSE;
    a = SX(0x1A85, e); if (!(a & 0x80) && S16(0x5EB4) < a) return FALSE;
    a = SX(0x1A86, e); if (!(a & 0x80) && S16(0x5F34) < a) return FALSE;
    a = SX(0x1A84, e);
    for (i = 0; i < 2; i++, a >>= 4) if ((a & 15) < 3 && (SX(0xA6D9, a & 15) & 0x80 || SX(0xA0D1, a & 15))) return FALSE;
    return TRUE;
}
LUTA void itens_lista(u8 topo)              // as 3 linhas a vista, na ordem da mochila (C1:CDFF): so os que se usam na luta; vaga vazia da mochila = linha em branco. 256 = depois do fim
{
    u16 i; s16 k = -topo;
    itens_vaga[0] = itens_vaga[1] = itens_vaga[2] = 256;
    for (i = 0; i < 256 && k < 3; i++)
    {
        const u8 id = item_num[i];
        if (id && (id < 0xBC || id >= 0xF2 || !(CC(0xCC0ABC + 3 * (id - 0xBC)) & 0x80))) continue;
        if (k >= 0) itens_vaga[k] = i;
        k++;
    }
}
LUTA u8 combos(void)                        // CC:0995: um bit para cada heroi com dupla na linha 10 ou tripla na 18
{
    MEMORIA; u8 k, r = 0;
    for (k = 0; k < 3; k++) if (quem_luta[k].obj != NADA) { tec_lista(k); if (!(SX(0x1A80, 70) & SX(0x1A80, 126) & 0x80)) r |= 1 << k; }
    return r;
}
LUTA u8 item_modo(u8 id) { return CC(0xCC1BB5 + id - 0xBC); }

// ------------------------------------------------------------------ a ficha dos herois
static LUTA u8 poder(u8 i) { return i < 0x5A ? CC(0xCC0262 + 5 * i) : i < 0x7B ? CC(0xCC047E + 3 * (i - 0x5A)) : i < 0x94 ? CC(0xCC04E1 + 3 * (i - 0x7B)) : CC(0xCC052C + 4 * (i - 0x94)); }
static LUTA u8 bonus(u8 i)
{
    if (i < 0x5A) return CC(0xCC06A8 + 6 * i);
    if (i < 0x7B) return CC(0xCC08C4 + 6 * (i - 0x5A));
    if (i < 0x94) return CC(0xCC098A + 6 * (i - 0x7B));
    return CC(0xCC052D + 4 * (i - 0x94)) & 0x40 ? CC(0xCC052E + 4 * (i - 0x94)) : 0;
}
static LUTA void refaz_ficha(u8 k)          // C2: a conta do original, provada nas fichas dos 16 saves
{
    static const u8 qual[4] = {3, 0, 1, 2};
    u8 mais[7], i, j, t; u16 m = ficha16(k, F_HPM), w; const u8 ac = FICHA(k, F_EQUIPO + 3), p = poder(FICHA(k, F_EQUIPO + 2));
    memset(mais, 0, 7);
    if (ac == 0xA1) m += m >> 1; else if (ac == 0xA0) m += m >> 2;
    m = min(m, 999); ficha_poe16(k, F_HPT, m);
    for (i = 0; i < 4; i++)
    {
        const u8 b = bonus(FICHA(k, F_EQUIPO + qual[i])); 
        if (b) for (j = 0; j < 7; j++) if (CC(0xCC29D7 + 2 * b) << j & 0x80) mais[r_rff[j]] += CC(0xCC29D8 + 2 * b);
    }
    for (j = 0; j < 7; j++) { const u8 q = r_rff[j], v = FICHA(k, F_ATRIB + q) + mais[q]; FICHA(k, F_CONTA + q) = min(v, r_rff[7 + j]); }
    t = FICHA(k, 0) & 7; i = FICHA(k, F_CONTA);
    if (t == 1 || t == 2) w = 2 * (FICHA(k, F_CONTA + 4) + p) / 3;
    else if (t == 5) { const u16 a = 0xCC2D69 - 0xCC0000 + 2 * FICHA(k, F_NIVEL); w = (16 * i + (r_rcc[a] | r_rcc[a + 1] << 8)) / 9; }
    else w = (5 * p + 12 * i) / 9;
    if (ac == 0xA8) FICHA(k, F_CONTA + 5) <<= 1;
    FICHA(k, F_ATAQUE) = min(w, 255);
    w = FICHA(k, F_CONTA + 1) + poder(FICHA(k, F_EQUIPO)) + poder(FICHA(k, F_EQUIPO + 1)); FICHA(k, F_DEFESA) = min(w, 255);
}
void ficha_refaz(u8 k) { const u8 a = banco5(1); refaz_ficha(k); banco5(a); }
static LUTA void novo(void) { u16 i; for (i = 0; i < 0x260; i++) regras_fica[REGRAS_FICA - 1 - i] = r_rcc[i]; regras_fica[0] = regras_fica[1] = 0; }
u8 demonstra;                               // a luta e a da demonstracao
PONTE LUTA void luta_demo(void)             // FD:B2DE a B33E
{
    extern const u8 *const r_rfd; MEMORIA; u16 x, y; u8 i, k;
    demonstra = (S(0x2989) & 0x20) != 0; if (!demonstra) return;
    novo(); x = 0xB99C - 0xA800 + 2 * S(0x29AC); x = (r_rfd[x] | r_rfd[x + 1] << 8) - 0xA800;
    for (y = 0, i = 7; i--; y += 0x50, x += 8) { SX(0x260B, y) = SX(0x260E, y) = 0x23; SX(0x260C, y) = 0x80; for (k = 0; k < 8; k++) SX(0x2603, y + k) = r_rfd[x + k]; }
}
void batalha_novo_jogo(void) { const u8 a = banco5(1); u8 k; novo(); for (k = 0; k < 7; k++) refaz_ficha(k); banco5(a); sorte_i = 0; }     // C2: a ficha de um jogo novo e a CC:0000 inteira
void ficha_de(u8 k, Status *f)              // para o menu do jogo
{
    f->hp = ficha16(k, F_HP); f->mp = ficha16(k, F_MP); f->hpm = ficha16(k, F_HPT); f->mpm = ficha16(k, F_MPM); f->nv = FICHA(k, F_NIVEL);
    f->xp = ficha16(k, F_XP) | (u32)FICHA(k, F_XP + 2) << 16;
}
u32 xp_falta(u8 k) { return ficha16(k, F_XP_FALTA); }
void atributos_de(u8 k, u8 *a) { u8 i; for (i = 0; i < 7; i++) a[i] = FICHA(k, F_CONTA + i); a[A_ATAQUE] = FICHA(k, F_ATAQUE); a[A_DEFESA] = FICHA(k, F_DEFESA); }
void restaura(u8 o)                         // F9 = HP, FA = MP, F8 = os dois (C0:3E6E), em todos os herois
{
    u8 k;
    for (k = 0; k < 7; k++) { if (o & 1) ficha_poe16(k, F_HP, ficha16(k, F_HPT)); if (o & 2) ficha_poe16(k, F_MP, ficha16(k, F_MPM)); }
}
u8 cura_heroi(u8 k, u8 o, u16 q, u8 rev)    // item fora da batalha [SUPOSICAO: sem reviver, quem caiu nao recebe cura, como no SNES]
{
    const u16 h = ficha16(k, F_HP), hm = ficha16(k, F_HPT), m = ficha16(k, F_MP), mm = ficha16(k, F_MPM); u8 r = 0;
    if (rev) { if (h) return 0; ficha_poe16(k, F_HP, q ? min(hm, q) : hm); return 1; }
    if (!h) return 0;
    if ((o & 0x80) && h < hm) { ficha_poe16(k, F_HP, q ? min(hm, h + q) : hm); r = 1; }
    if ((o & 0x40) && m < mm) { ficha_poe16(k, F_MP, q ? min(mm, m + q) : mm); r = 1; }
    return r;
}
LUTA void regras_guarda(void)               // a luta acabou: ouro, sorte_i e as fichas de quem subiu de nivel
{
    MEMORIA; u8 i;
    ouro = S(0x2C53) | (u32)S(0x2C54) << 8 | (u32)S(0x2C55) << 16; sorte_i = S(0x29AD);
    for (i = 0; i < 7; i++) if (ENTROU << i & 0x80 || i == quem_luta[0].id || i == quem_luta[1].id || i == quem_luta[2].id) refaz_ficha(i);
    for (i = 0; i < 7; i++) if (!ficha16(i, F_HP)) ficha_poe16(i, F_HP, 1);       // CF:FBE5: quem caiu volta com 1 de vida
}

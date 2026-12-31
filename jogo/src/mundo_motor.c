// O chao do motor traduzido (mundo_rom.s): memoria, mapas, listas e o que o roteiro pede ao resto. O desenho fica em mundo.c
#include <genesis.h>
#include "mundo_motor.h"
#include "mundo.h"
#define MUNDO_TABELAS
#include "mundo_dados.h"

static u16 *memoria;
u8 *mr_base, mr_grupo[3], mr_config1e = 0xFF, mr_nome_pecas, mr_fora; u16 mr_a916; u32 mr_ruim[2]; u8 mr_n_ruim;
const u8 *mr_roteiro, *mr_roteiro_ram, *mr_roteiro_c2;
struct MrTroca mr;
const MundoMapa *mr_mapa; u8 mr_qual; static u8 (*viva)[2]; MrDesenho *mr_fila; MrSobra *mr_sobra;
void mr_memoria(void *m, u8 *resto)               // m: MR_MEMORIA + 4 bytes e mais um MrSobra; resto: 512 + 64 desenhos. Quem chama empresta (no jogo, a memoria do menu e a da fita)
{
    memoria = m; mr_sobra = (MrSobra *)((u8 *)m + MR_MEMORIA + 4); mr_sobra->feito = 0; viva = (u8 (*)[2])resto; mr_fila = (MrDesenho *)(resto + 512);
}
#define B_(a) (mr_base[-(s16)(a)])
typedef u32 __attribute__((may_alias)) lon_; typedef u16 __attribute__((may_alias)) pal_;
#define PAL_(T, k) (*(pal_ *)((T) - (k) - 1))       // campo de 16 numa posicao par
#define LON_(T, k) (*(lon_ *)((T) - (k) - 1))       // k: a parte alta; a baixa mora em k - 2
#define W_(a) (*(u16 __attribute__((may_alias)) *)(mr_base - (s16)(a) - 1))

void mr_chama(void (*f)(void));                // o traduzido guarda a base da memoria em a5
__asm__(".text\n.globl mr_chama\nmr_chama:\n move.l 4(%sp),%a0\n move.l %a5,-(%sp)\n move.l mr_base,%a5\n jsr (%a0)\n move.l (%sp)+,%a5\n rts\n");

#ifdef SO_REGRAS
vu32 mr_ruim_de[4] __attribute__((used));      // so a bancada: quem chamou
#define DE_QUEM mr_ruim_de[mr_n_ruim] = (u32)__builtin_return_address(0);
#else
#define DE_QUEM
#endif
void mr_erro(u32 a) { u16 i; for (i = 0; i < mr_n_ruim; i++) if (mr_ruim[i] == a) return; if (mr_n_ruim < 2) { DE_QUEM mr_ruim[mr_n_ruim++] = a; } }

static u8 *lista(u16 a) { return &B_(a < 0x8180 ? a - 0x7E00 + MR_LISTA_A : a < 0x8300 ? a - 0x8180 + MR_LISTA_C : a < 0x8480 ? a - 0x8300 + MR_LISTA_B : a - 0x8480 + MR_LISTA_D); }
#define nome_anima (c2_roteiros + 0x57C2 - 0x2E00)     // a animacao do nome do lugar: o SNES copia estes 4 bytes para 7E:8600
static u8 pal_pacote, borda(u16 d), cor_montada(u16 i);
u8 mr_le(u32 a)
{
    const u16 d = a;
    switch ((u8)(a >> 16))
    {
        case 0xC3: if (d >= 0xE000) return c3_animas[d - 0xE000]; break;
        case 0xC2: if (d >= 0x2E00 && d < 0x7600) return c2_roteiros[d - 0x2E00]; break;
        case 0x7F: if (d < 0x200) return mem[d]; if (d >= 0x400 && d < 0x2800) return mr_roteiro_ram[d];
            if (d >= 0x8C00 && d < 0x8CA0 && pal_pacote) return pal_pacote == 2 && d < 0x8C80 ? cores_pac2[d - 0x8C00] : cores_pac1[d - 0x8C00]; if (d >= 0x8C00 && d < 0x8E00) return cor_montada(d - 0x8C00); break;       // cores das cenas de historia (o SNES abre em 7F:8C00)
        case 0xC6: if (d >= 0xF5E0 && d < 0xF640) return cores_c6[d - 0xF5E0]; break;
        case 0x00: if (d < MR_MEMORIA) return B_(d); break;
        case 0x7E: if (d < MR_MEMORIA) return B_(d); if (d >= 0x7E00 && d < 0x8500) return *lista(d); if (d >= 0x8600 && d < 0x8604) return nome_anima[d - 0x8600]; if (d >= 0xC000 && d < 0xCA00) return mundo_cores(d); if (d >= 0x9176 && d < 0x94F6) return borda(d); break;
    }
    mr_erro(a); return 0;
}
u16 mr_le2(u32 a) { return mr_le(a) | mr_le(a + 1) << 8; }
void mr_poe_em(u32 a, u8 v)
{
    const u16 d = a; const u8 b = a >> 16;
    if ((b == 0 || b == 0x7E) && d < MR_MEMORIA) B_(d) = v; else if (b == 0x7E && d >= 0x7E00 && d < 0x8500) *lista(d) = v; else mr_erro(a | 0x80000000);
}
void mr_porta(u16 p, u8 v)                      // a janela de escrita da memoria do SNES (2180): o roteiro carrega cores por ela
{
    static u32 a;
    if (p == 0x2181) a = (a & 0xFFFF00) | v; else if (p == 0x2182) a = (a & 0xFF00FF) | v << 8; else if (p == 0x2183) a = (a & 0xFFFF) | (u32)v << 16; else if (p == 0x2180) mr_poe_em(a++, v); else mr_erro(0xF0000000 | p);
}

// ------------------------------------------------------------------ o mapa: a ROM, e por cima as celulas que o roteiro pode trocar
static inline void dev(u16 a) { mr.A = a; mr.AL = a; mr.AH = a >> 8; mr.Z = a; mr.C = 0; }      // Z guarda o valor: 0 = zero
u8 mr_celula(u8 camada, u16 i) { const u8 v = mr_mapa->onde ? PAG8(mr_mapa->onde, i) : 0; return v ? viva[v - 1][camada] : PAG8(mr_mapa->camadas, camada ? i + 6144 : i); }
static void poe(u8 camada, u8 x, u8 y, u8 v)
{
    const u16 i = (u16)(y * 96) + x; u8 k;
    if (!mr_mapa->onde || !(k = PAG8(mr_mapa->onde, i))) { mr_erro(0xD0000000 | i); return; }
    viva[k - 1][camada] = v; mundo_celula(x, y);
}
#define ARG(k) (mr_roteiro[(u16)(W_(0x58) + (k))])
void mr_poe_celula(void) { poe(ARG(1) - 1, ARG(2), ARG(3), ARG(4)); dev(5); }
void mr_copia_bloco(void)
{
    u8 i, j;
    for (i = 0; i < ARG(8); i++) for (j = 0; j < ARG(7); j++) poe(ARG(4) - 1, ARG(5) + j, ARG(6) + i, mr_celula(ARG(1) - 1, (u16)((ARG(3) + i) * 96) + ARG(2) + j));
    dev(9);
}
void mr_desenha_bloco(void) { mr_erro(0xC21BE0); dev(5); }
static void rolagem(u8 a) { const u16 x = B_(0xE4 + a) << 8 | B_(0xE3 + a), y = B_(0xE8 + a) << 8 | B_(0xE7 + a); W_(0x20 + a) = x << 3; W_(0x26 + a) = y << 3; }
void mr_redesenha(void) { rolagem(((B_(0) & 3) - 1) << 1); mundo_redesenha(); dev(0); }
void mr_chao(void)                              // C2:62AE: que chao tem no pedaco de 8
{
    const u8 c = B_(0), l = B_(1); const u16 k = mr_celula(1, (u16)((l >> 1) * 96) + (c >> 1)) * 2 + (l & 1); const u8 v = mr_mapa->chao[k];
    B_(0) = c >> 1; B_(1) = l >> 1; B_(2) = 0; B_(3) = l & 1; B_(4) = 0; mr.Y = k; mr.AL = c & 1 ? v & 15 : v >> 4; mr.AH = k >> 8; mr.A = mr.AH << 8 | mr.AL; mr.Z = mr.AL; mr.C = 0;
}
void mr_zona(void) { const u8 c = B_(0), v = B_(1) > 63 ? 0x80 : PAG8(mr_mapa->zonas, (u16)(B_(1) * 48) + (c >> 1)); B_(0) = c >> 1; mr.AL = c & 1 ? v & 15 : v >> 4; mr.AH = 0;  /* y < 16: o SNES le a linha 255, sempre 80 em todos os mapas */ mr.Z = mr.AL; mr.C = 0; }

// ------------------------------------------------------------------ desenhos pedidos: a mesma fila ordenada do SNES (C2:0B53): os da frente, depois de baixo para cima
bool mr_so_regras;      // o passo que repoe um quadro atrasado: anda tudo, sem desenhar
u16 mr_n; static u16 fim_; static u8 rabo[17];      // rabo: o ultimo desenho de cada faixa de altura (16 = os da frente), para nao percorrer a fila inteira
#define FAIXA_(y) ((y) > 1023 ? 15 : (y) >> 6)
#define CABECA_ 64
#define MANTEM_COR 0xF1
#define MANTEM_VEZ 0x4F
#define ANIMAS 0xE000
typedef struct {u32 q; s8 x0, x1, y0, y1;} Caixa;
static const Caixa *caixa(u32 q)                // ate onde vao os pedacos de um desenho (guarda as contas feitas)
{
    Caixa *const c = (Caixa *)(mr_fila + 64) + ((q ^ q >> 5) & 31); const u8 *p; u8 n;
    if (c->q == q) return c;
    c->q = q; c->x0 = c->y0 = 127; c->x1 = c->y1 = -128;
    if ((q >> 16) == 0x7E) { c->x0 = -96; c->x1 = 127; c->y0 = -96; c->y1 = 0; return c; }
    p = (q >> 16) == 0xC3 ? c3_animas - 0xE000 + (u16)q : c2_roteiros - 0x2E00 + (u16)q;
    for (n = *p++; n; n--, p += 4) { const s8 x = p[0], y = p[1]; if (x < c->x0) c->x0 = x; if (x > c->x1) c->x1 = x; if (y < c->y0) c->y0 = y; if (y > c->y1) c->y1 = y; }
    return c;
}
static void NO_INLINE poe_de_fato(u8 *T, u32 q);
static inline __attribute__((always_inline)) void poe_quadro(u8 *T, u32 q)      // T: a tarefa. O que esta longe da tela sai aqui mesmo (nenhum desenho passa de 128 do centro)
{
    if (mr_so_regras) return;
    if (T[-0x0F] & 0x80)
    {
        const u8 *const m = mr_base; const u16 x = PAL_(T, 0x14) - PAL_(m, 0x22), y = PAL_(T, 0x18) - PAL_(m, 0x28);
        if ((x + 170 > 562 && (u16)(x + 170 + 0x600) > 562 && (u16)(x + 170 - 0x600) > 562) || ((y + 170) & 1023) > 530) return;
    }
    poe_de_fato(T, q);
}
static void NO_INLINE poe_de_fato(u8 *T, u32 q)
{
    MrDesenho *d; u8 a, p; u16 n = mr_n;
    if (n >= 64) return;
    if (T[-0x0F] & 0x80)                        // fora da tela (com 8 de folga para a rolagem deste quadro): nem entra na fila
    {
        const Caixa *c; s16 g, x = PAL_(T, 0x14) - W_(0x22), y = PAL_(T, 0x18) - W_(0x28);
        if (x < -0x300) x += 0x600; else if (x >= 0x300) x -= 0x600;
        if (y < -0x200) y += 0x400; else if (y >= 0x200) y -= 0x400;
        c = caixa(q); g = T[-0x11] & 0x40 ? 40 : 24;
        if (x + c->x1 <= -g || x + c->x0 >= 264 || y + c->y1 <= -g || y + c->y0 >= 232) return;
    }
    d = &mr_fila[n]; d->x = PAL_(T, 0x14); d->y = PAL_(T, 0x18); d->quadro = q; d->tile = PAL_(T, 0x10); d->atr = T[-0x0F];
    if (d->atr & 1) { p = rabo[16]; a = mr_prox[p]; rabo[16] = n; }
    else if (d->tile & 0x8000) { p = fim_; a = CABECA_; }
    else
    {
        const u16 y = d->y; u8 k = FAIXA_(y); const u8 k0 = k;
        p = rabo[k]; if (p == CABECA_ || y > (u16)mr_fila[p].y) { while (++k < 16 && rabo[k] == CABECA_); p = rabo[k]; }
        a = mr_prox[p];
        while (a != CABECA_ && y <= (u16)mr_fila[a].y) { p = a; a = mr_prox[a]; }
        if (rabo[k0] == CABECA_ || y <= (u16)mr_fila[rabo[k0]].y) rabo[k0] = n;
    }
    mr_prox[n] = a; mr_prox[p] = n; if (a == CABECA_) fim_ = n;
    mr_n = n + 1;
}
void mr_poe(void) { poe_quadro(mr_base - W_(0x4E), (u32)B_(0x57) << 16 | (u16)(B_(0x56) << 8 | B_(0x55))); mr.A = 0; mr.Z = 0; mr.C = 0; }

// C2:0E1D: os 8 comandos da animacao de uma tarefa (a mao: e o que mais roda)
static inline __attribute__((always_inline)) void anima(u8 *T)
{
    const u8 banco = T[-0x0D]; const u16 de = T[-0x0C] << 8 | T[-0x0B]; const u8 *b, *p; u16 at;
    b = banco == 0xC3 ? c3_animas - 0xE000 : banco == 0xC2 ? c2_roteiros - 0x2E00 : nome_anima - 0x8600; p = b + de;
    while (TRUE)
        switch (*p)
        {
            case 0: T[-(s16)p[1]] = 0; p += 2; break;
            case 1: T[-(s16)p[1]]++; p += 2; break;
            case 2: T[-(s16)p[1]]--; p += 2; break;
            case 3: { const s16 d = p[1] & 128 ? (s16)p[1] - 256 : p[1]; if (!d) goto fim; p += d; break; }
            case 4:
                if (!(T[-0x0F] & 0x40)) { if (!T[-0x0E]) T[-0x0E] = p[3]; else if (!--T[-0x0E]) { p += 4; break; } }
                poe_quadro(T, (u32)banco << 16 | p[2] << 8 | p[1]); goto fim;
            case 5: if (!T[-0x0E]) { T[-0x0E] = p[1]; goto fim; } if (--T[-0x0E]) goto fim; p += 2; break;
            case 6: mundo_video((u32)p[1] << 16 | p[3] << 8 | p[2], p[5] << 8 | p[4], p[7] << 8 | p[6]); p += 8; break;
            case 7: goto fim;
            default: mr_erro(0xA0000000 | (u32)(p - b)); goto fim;
        }
fim:
    at = p - b; T[-0x0B] = at; T[-0x0C] = at >> 8;
}
void mr_anima(void) { const u16 t = W_(0x4E); anima(mr_base - t); mr.X = t; mr.C = 0; mr.Z = 1; }

#ifdef MR_MEDE
vu32 mq[4]; vu16 mqo[83];
#define CONTA mqo[*p]++;
#else
#define CONTA
#endif
static inline __attribute__((always_inline)) bool rapido(void)                            // C2:0F63 a mao, para os comandos que mais rodam; os outros voltam FALSE e seguem no interpretador traduzido
{
    u8 *const base_ = mr_base; u8 *const mr_base = base_;      // o endereco fica num registrador
    u8 *const T = mr_base - W_(0x4E); const u8 *const b = T[-9] == 0x7F ? mr_roteiro_ram : mr_roteiro_c2; const u8 *p = b + (u16)(T[-8] << 8 | T[-7]); u16 e; u8 v;
#define TB_(k) T[-(s16)p[k]]
#define END_ (e = p[2] << 8 | p[1])
#define RAM_ if (END_ >= MR_MEMORIA) goto devagar
#define DESVIA(k) { const s8 d = p[k]; if (!d) goto fim; p += d; goto prox; }
#define SE(cond, k) { if (cond) DESVIA(k) p += (k) + 1; goto prox; }
    while (TRUE)
    {
        CONTA
        switch (*p)
        {
            case 0x0A: TB_(1) = 0; p += 2; break;
            case 0x0B: TB_(1)++; p += 2; break;
            case 0x0C: TB_(1)--; p += 2; break;
            case 0x0D: TB_(1) = p[2]; p += 3; break;
            case 0x0E: TB_(1) |= p[2]; p += 3; break;
            case 0x0F: TB_(1) &= ~p[2]; p += 3; break;
            case 0x10: RAM_; B_(e) = 0; p += 3; break;
            case 0x11: RAM_; B_(e)++; p += 3; break;
            case 0x12: RAM_; B_(e)--; p += 3; break;
            case 0x13: RAM_; B_(e) = p[3]; p += 4; break;
            case 0x14: RAM_; B_(e) |= p[3]; p += 4; break;
            case 0x15: RAM_; B_(e) &= ~p[3]; p += 4; break;
            case 0x18: TB_(1) = TB_(2); p += 3; break;
            case 0x1A: p = b + (u16)(END_ + 1); break;
            case 0x1B: v = --TB_(1); SE(v, 2)
            case 0x1C: SE(!TB_(1), 2)
            case 0x1D: SE(TB_(1), 2)
            case 0x1E: SE(TB_(1) != p[2], 3)
            case 0x1F: SE(TB_(1) == p[2], 3)
            case 0x20: SE(TB_(1) & p[2], 3)
            case 0x21: SE(!(TB_(1) & p[2]), 3)
            case 0x22: RAM_; SE(!B_(e), 3)
            case 0x23: RAM_; SE(B_(e), 3)
            case 0x24: RAM_; SE(B_(e) != p[3], 4)
            case 0x25: RAM_; SE(B_(e) == p[3], 4)
            case 0x26: RAM_; SE(B_(e) & p[3], 4)
            case 0x27: RAM_; SE(!(B_(e) & p[3]), 4)
            case 0x4C: RAM_; SE(B_(e) < p[3], 4)
            case 0x4D: RAM_; SE(B_(e) >= p[3], 4)
            case 0x46: TB_(1) += p[2]; p += 3; break;
            case 0x47: TB_(1) -= p[2]; p += 3; break;
            case 0x34: case 0x4E:
                e = p - b; W_(0x58) = e; B_(0x5A) = T[-9]; mr_roteiro = b; B_(0x5B) = p[1]; B_(0x5C) = p[2]; B_(0x5D) = p[3];
                mr.pc = *p == 0x34 ? 0xC20000 | (u32)(p[2] << 8 | p[1]) : (u32)p[3] << 16 | (u16)(p[2] << 8 | p[1]);
                v = *p == 0x34 ? 3 : 4; mr_chama(mr_vai_); p += v; break;
            case 0x01: T[-0x0F] = (T[-0x0F] & MANTEM_COR) | p[1]; p += 2; break;
            case 0x02: T[-0x0F] = (T[-0x0F] & MANTEM_VEZ) | p[1]; p += 2; break;
            case 0x2C: PAL_(T, 0x14) = p[2] << 8 | p[1]; PAL_(T, 0x12) = 0; PAL_(T, 0x18) = p[4] << 8 | p[3]; PAL_(T, 0x16) = 0; p += 5; break;
            case 0x2E: PAL_(T, 0x1A) = p[2] << 8 | p[1]; PAL_(T, 0x1C) = p[4] << 8 | p[3]; p += 5; break;
            case 0x2F: PAL_(T, 0x1E) = p[2] << 8 | p[1]; PAL_(T, 0x20) = p[4] << 8 | p[3]; p += 5; break;
            case 0x30: { const u8 *q = c3_animas + ANIMAS - 0xE000 + p[1] * 2; T[-0x0B] = q[0]; T[-0x0C] = q[1]; T[-0x0D] = 0xC3; T[-0x0E] = 0; p += 2; break; }
            case 0x36: e = p - b + 3; T[-5] = e; T[-6] = e >> 8; p = b + END_; break;
            case 0x37: p = b + (u16)(T[-6] << 8 | T[-5]); break;
            case 0x38: case 0x39: case 0x31:
                if (!T[-0x0A]) T[-0x0A] = p[1]; else if (!--T[-0x0A]) { p += 2; break; }
                if (*p == 0x31)
                {
                    s16 x; LON_(T, 0x14) += LON_(T, 0x1C); LON_(T, 0x18) += LON_(T, 0x20);
                    x = PAL_(T, 0x14); if (x < 0) x += 0x600; else if (x >= 0x600) x -= 0x600;
                    PAL_(T, 0x14) = x; PAL_(T, 0x18) &= 0x3FF;
                }
                if (*p != 0x38) anima(T);
                goto fim;
            default: devagar: e = p - b; T[-7] = e; T[-8] = e >> 8; return FALSE;
        }
prox:   PAL_(T, 0x32) = 0;
    }
fim:
    e = p - b; T[-7] = e; T[-8] = e >> 8; return TRUE;
}
bool mr_rapido(void) { return rapido(); }
void mr_tarefa_cores(void)                      // C2:1DD4: 16 cores do pacote para a paleta
{
    const u16 t = W_(0x4E); u8 *T = mr_base - t; mr.X = t;
    if (T[-2]) { B_(0xB20 + T[-0x32])--; mr.C = 1; return; }
    if (T[-0x34]) { mr.X = 0x1E38; mr_chama(mr_nasce_); mr.C = 1; return; }
    T[-2]++; B_(0xB20 + (T[-0x33] << 8 | T[-0x32]))++;
    {
        const u16 de = T[-0x36] << 8 | T[-0x35]; u16 i, a = 0x920 + (T[-0x32] << 5);
        if (T[-0x37] == 0x7E && de >= 0xC000 && de - 0xC000 + 32 <= mr_mapa->n_ciclo) { const u8 *q = mr_mapa->ciclo + (de - 0xC000); u16 *w = &W_(a); for (i = 16; i; i--, q += 2) *w-- = q[1] << 8 | q[0]; }
        else for (i = 0; i < 32; i += 2, a += 2) W_(a) = mr_le2(((u32)T[-0x37] << 16 | (u16)(de + i)));
    }
    B_(0x4C) |= 2; mr.C = 0;
}
void mr_janela(void) { }
#define P2_(a) ((u16)(B_((a) + 1) << 8 | B_(a)))
void mr_circulo(u8 r)
{
    s16 x = r, y = 0, d = 2 - 2 * (s16)r;
    if (mr_sobra->feito == r + 1) return;
    if (r > 127) { x = 127; d = 2 - 254; }
    mr_sobra->feito = r + 1; u8 *const m = mr_meio; do { m[x & 127] = y; m[y & 127] = x; if (d < 0) d += 4 * y + 6; else { d += 4 * (y - x) + 10; x--; } y++; } while (x >= y);
}
static u8 raio2[2];                                                      // o SNES tem duas tabelas e escreve uma por vez
static u8 borda(u16 d)                                                   // o SNES le a tabela do recorte 2 para por os destrocos na beira da cupula
{
    const s16 lin = ((d - 0x9176) % 0x1C0) >> 1; const MrJanela *const J = &mr_jan[1]; const u8 r = raio2[d - 0x9176 >= 0x1C0]; s16 k = lin - J->y, v; if (k < 0) k = -1 - k; else k = 2 * k + 1;      // embaixo a cupula e achatada: linha sim, linha nao
    if (!J->tipo || !r || k > r) return d & 1 ? 0 : 1;
    mr_circulo(r); v = d & 1 ? J->x + mr_meio[k & 127] : J->x - mr_meio[k & 127]; return v < 0 ? 0 : v > 255 ? 255 : v;
}
#define P2P_(a, v) { const u16 a_ = (a), v_ = (v); B_(a_) = v_; B_(a_ + 1) = v_ >> 8; }
MrJanela mr_jan[2]; struct MrEfeitos mr_ef;
// Os efeitos que o SNES faz por linha (HDMA). Aqui so o estado, igual ao do original (o robo confere); quem desenha e mundo.c
void mr_efeito(void)
{
    const u16 pc = mr.pc, T = P2_(0x4E); u8 j = 0; MrJanela *const J = mr_jan;
#define SOMA_(d, v) P2P_(T + (d), P2_(T + (d)) + (v))
    mr.C = 0;
    switch (pc)
    {
        case 0xE000: case 0xE318: case 0xE448: B_(0x4A) |= 2; J[0].tipo = 0; return;
        case 0xE340: case 0xE470: case 0x7957: B_(0x4A) |= 4; J[1].tipo = 0; return;
        case 0x78E3: B_(0x4A) |= 2; B_(T + 0x24) = 0; B_(T + 0x25) = 0;      // e cai no passo
        case 0x7911: B_(T + 0x24)++; goto redondo;
        case 0x7981: B_(T + 0x24)++; j = 1; raio2[B_(T + 0x24) & 1] = B_(T + 0x22); J[1].tipo = 4; goto lugar; redondo: J[0].tipo = 1; goto lugar;
        case 0xE391: j = 1; case 0xE368: SOMA_(0x24, 1); J[j].tipo = 2; goto lugar;
        case 0xE4BE: j = 1; case 0xE498: SOMA_(0x26, 1); J[j].tipo = 3; J[j].h = P2_(T + 0x24);
        lugar: J[j].x = (s16)P2_(T + 0x14); J[j].y = (s16)P2_(T + 0x18); J[j].r = B_(T + 0x22); if (pc != 0x7981 && pc != 0x7911) { J[j].x &= 255; J[j].y &= 255; } return;
        case 0xE241: B_(0x4A) |= 4; mr_ef.cortina = 0; case 0xE27E: mr_ef.cortina++; return;
        case 0xE072: B_(0x4A) |= 2; mr_ef.grade = 1; mr_ef.grade_em = 0; return;
        case 0xE568: mr_ef.grade_em += 8; return;
        case 0xE90F:                        // o mapa em perspectiva: a vista de partida, e cai no passo (a conta de cada linha e de persp.c)
            B_(0x4A) |= 0x3C; P2P_(T + 0x22, 0) P2P_(T + 0x24, 0x80) P2P_(T + 0x26, 0xA0) P2P_(T + 0x28, 0x60) P2P_(T + 0x2A, 0x40) P2P_(T + 0x2C, 0x70) P2P_(T + 0x2E, 0) P2P_(T + 0x30, 0x70) P2P_(T + 0x1A, 0)
        case 0xE9F5: mr_ef.grade = 9; mr_ef.grade_em = T; return;
        case 0xE170: B_(0x4A) |= 4; mr_ef.grade = 2; mr_ef.grade_em = 112; return;
        case 0xE1FF: mr_ef.grade_em = P2_(T + 0x22); return;
        case 0x7A56: B_(0x4A) |= 6; mr_ef.ruido = 1; mr_ef.ruido_em = 0; return;
        case 0x7AAF: mr_ef.ruido_em += 32; if (mr_ef.ruido_em >= 224) mr_ef.ruido_em = 0; return;
        case 0x7ADA: mr_ef.ruido = 1; mr_ef.ruido_em = 0; return;
        case 0x7AEB: mr_ef.ruido = 0; return;
        case 0xE595: B_(0x4A) |= 8; B_(T + 0x22) = B_(T + 0x23) = 0; mr_ef.onda = 3; return;
        case 0xE5C5: SOMA_(0x24, 1); mr_ef.onda_f = P2_(T + 0x22); SOMA_(0x22, 8); return;
        case 0x7C56: B_(0x4A) |= 2; B_(T + 0x26) = 0; mr_ef.onda = 1; return;
        case 0x7C97: B_(0x4A) |= 4; B_(T + 0x26) = 0; mr_ef.onda = 2; return;
        case 0x7CD8: case 0x7D5E: B_(T + 0x26)++; SOMA_(0x24, 16); mr_ef.onda_f = P2_(T + 0x24); mr_ef.onda_a = B_(T + 0x22); return;
    }
    mundo_efeito(mr.pc);
}
void mr_abre_pacote(void) { const u16 d = mr.pc; if (d == 0xE04D) pal_pacote = 1; else if (d == 0xE66F) pal_pacote = 2; else mundo_pacote(mr.pc); mr.C = 0; }
void mr_abre(void) { }
void mr_nome_abre(void) { B_(0x215) = 0; B_(0x234) = 0; mundo_nome(B_(0x20C)); }
void mr_nome_passo(void) { u8 l = B_(0x234); const bool m = mundo_letra(&l); B_(0x234) = l; B_(0x215) = m ? 0x10 : 0; mr.C = 0; }      // uma letra por quadro, como no original
void mr_nome_desenha(void) { }
void mr_nome_apaga(void) { mundo_nome(0); mr.C = 0; }
void mr_som(void) { mundo_som(B_(0x1E00), B_(0x1E01), B_(0x1E02), B_(0x1E03)); }

void mr_abre_mapa(u8 n)
{
    u16 i; const u8 *l;
    mr_base = (u8 *)memoria + MR_MEMORIA + 1; memset(memoria, 0, MR_MEMORIA + 4); mr_mapa = &mapas[n]; mr_n_ruim = 0; mr_a916 = 0xA925;
    mr_roteiro_ram = mr_roteiro = mr_mapa->roteiro - 0x400; mr_roteiro_c2 = c2_roteiros - 0x2E00;
    for (i = 0; i < mr_mapa->n_vagas; i++) { const u16 k = mr_mapa->lugar[i]; viva[i][0] = PAG8(mr_mapa->camadas, k); viva[i][1] = PAG8(mr_mapa->camadas, k + 6144); }
    l = mr_mapa->listas; const u16 A = mr_mapa->n_lista[0] * 7, Bn = mr_mapa->n_lista[1] * 3, C = mr_mapa->n_lista[2] * 3, D = mr_mapa->n_lista[3] * 2;
    for (i = 0; i < A; i++) B_(MR_LISTA_A + i) = *l++;
    for (i = 0; i < Bn; i++) B_(MR_LISTA_B + i) = *l++;
    for (i = 0; i < C; i++) B_(MR_LISTA_C + i) = *l++;
    for (i = 0; i < D; i++) B_(MR_LISTA_D + i) = *l++;
}
// C2:0000 a C2:03xx: a entrada no mapa. cx, cy: chegada em pedacos de 8; lado: para onde olha
static u8 cor_montada(u16 i)                    // C2:LoadPalettes: 16 linhas de 16 cores; o SNES deixa a montagem em 7F:8C00, e os roteiros voltam a ler dela
{
    static const u16 cinza[4] = {0, 0x14A5, 0x294A, 0x6B5A}; const u8 l = i >> 5, d = i & 31;
    if (l == 15) return cores_c6[0x40 + d];
    if (l >= 12 && d < 16) { const u8 g = mr_grupo[l - 12]; return g < 8 ? cores_grupo[((u16)g << 5) + d] : 0; }
    if (l == 8 && d < 8) return cinza[d >> 1] >> (d & 1 ? 8 : 0);
    if (mem[0] >= 0xD4 && mr_qual < 3 && l == (mr_qual != 1 ? 9 : B_(0x1BA8) & 0x80 ? 10 : 11)) return cores_nave[d];      // com a nave voadora: mais uma linha de cores
    return i < mr_mapa->n_cores ? ((const u8 *)mr_mapa->cores)[i ^ 1] : 0;
}
void mr_cores_grupo(void)
{
    u16 i; for (i = 0x180; i < 0x1E0; i++) if (!(i & 16)) B_(0x920 + i) = cor_montada(i);
}
void mr_cores(void) { u16 i; for (i = 0; i < 512; i++) B_(0x920 + i) = cor_montada(i); }
#define P_(a, v) { const u16 v_ = v; B_(a) = v_; B_((a) + 1) = v_ >> 8; }      // endereco impar
#define NAVE_ (0x406 - 0x27E)
// Arquivos da 1.0 a 1.0.8 nao guardavam a Epoch nem os pterodatilos: quem carregava ficava sem eles, e na pre-historia nem saia da ilha do Lavos. Na primeira vez no mapa eles voltam para perto do grupo.
// Sem asas a Epoch fica no lugar em que os roteiros a deixam: 270,258 na chegada a cada epoca e 448,15C ao lado da ultima vila (12000 a.C.). Em 2300 nada: ali a garagem do domo sempre tem uma (roteiro 163)
static __attribute__((noinline)) void voo_conserta(u8 n, u8 cx, u8 cy)
{
    extern u8 voo_perdido; const u8 h = mem[0]; const bool asas = mem[0xBA] & 0x80;
    if (B_(0x2A0)) voo_perdido = FALSE;     // um roteiro ja disse onde ela esta
    if (voo_perdido && n != 5 && n != 7 && (asas || (n != 2 && (n != 6 || h >= 0xCD))))
    {
        voo_perdido = FALSE;
        P_(0x290, asas ? cx * 8 : n == 6 ? 0x448 : 0x270); P_(0x292, asas ? cy * 8 : n == 6 ? 0x15C : 0x258); P_(0x29F, 0x1F0 + n);
    }
    if (n == 3 && h >= 0x93 && !(B_(0x29E) & 0x80) && (cx | cy))       // 93: o ninho (roteiro 382) entrega os pterodatilos. 0,0 = os voos da historia
    {
        P_(0x29A, asas ? 0x3B8 : cx * 8); P_(0x29C, asas ? 0x300 : cy * 8); B_(0x29E) = 0x80;
    }
}
void mr_entra(u8 n, u8 cx, u8 cy, u8 lado)
{
    u16 i;
    mr_qual = n; mr_abre_mapa(n);
    B_(0x1C) = 0x80; B_(0x1E) = 9; B_(0x41) = 0x17; B_(0x42) = 0x13;
    W_(0x100) = 0x1F0 + n; B_(0x102) = cx; B_(0x103) = cy; B_(0x104) = lado;
    for (i = 0; i < 16; i++) B_(0x1BA7 + i) = mem[0x1F0 + i];
    B_(0x1BA6) = mem[0];
    for (i = 0x27E; i < 0x2B1; i++) if (i < 0x280 || i > 0x286) B_(i) = mem[NAVE_ + i];      // onde estao a Epoch e o Dactyl, e o estado do voo
    voo_conserta(n, cx, cy);
    B_(0x294) &= ~4;
    P_(0x283, cx * 8); P_(0x285, cy * 8);
    i = cx < 16 ? cx + 176 : cx - 16; P_(0xE3, i); P_(0xE5, i); i = cy < 14 ? cy + 114 : cy - 14; P_(0xE7, i); P_(0xE9, i);
    W_(0x1B32) = W_(0x1B34) = W_(0x1B36) = 0xFFFF; B_(0x2AE) = mr_config1e;
    B_(0x1B38) = mr_mapa->n_lista[0]; B_(0x1B39) = mr_mapa->n_lista[1]; B_(0x1B3A) = mr_mapa->n_lista[2];
    rolagem(0); rolagem(2); mr_cores();
    mr.X = 0x400; mr.AL = 0x7F; mr_chama(mr_semeia_);
    B_(0x4C) = 3;
}
void mr_roteiro_d(u8 k)                         // C2:2402, a entrada sem cena: roda o roteiro da lista D e volta ao mapa
{
    const u16 a = B_(MR_LISTA_D + k * 2) | B_(MR_LISTA_D + k * 2 + 1) << 8; u16 i;
    P_(0x1B45, a); mr.X = a; mr.AL = 0x7F; mr_chama(mr_semeia_);
    for (i = 0; i < 6; i++) B_(0x1B3B + i) = 0;
    B_(0x1B43) = 0; B_(0x280) = 1; B_(0x27C) = 1;
}
#define SAI_ for (i = 0x27E; i < 0x2B1; i++) if (i < 0x280 || i > 0x286) mem[NAVE_ + i] = B_(i)
void mr_sai(void) { u16 i; SAI_; for (i = 0; i < 16; i++) mem[0x1F0 + i] = B_(0x1BA7 + i); }
#ifdef MR_MEDE
#define MEDIR_A const u32 t0 = getSubTick();
#define MEDIR_B mq[0] += getSubTick() - t0; mq[1]++;
#else
#define MEDIR_A
#define MEDIR_B
#endif
void mr_quadro(void)                            // o que o SNES faz na interrupcao: relogio, fila de video, tarefas, desenhos
{
    u8 k; u8 *p = mr_base - 0x60;
    B_(0x4B)++; B_(0x4C) = 0;
    if (!B_(0x5E) && B_(0x5F)) { for (k = 0; k != B_(0x5F); k += 8) { const u8 *e = p - k; mundo_video((u32)e[-2] << 16 | e[-1] << 8 | e[0], e[-4] << 8 | e[-3], e[-6] << 8 | e[-5]); } B_(0x5F) = 0; }
    B_(0x4D) = 0; mr_n = 0; mr_prox[CABECA_] = CABECA_; fim_ = CABECA_; memset(rabo, CABECA_, sizeof(rabo));
    {                                           // C2:051D: as 64 tarefas
        u16 x; pal_ *t = (pal_ *)(mr_base - 0xB30 - 1);
        for (x = 0xB30; x < 0x1B30; x += 64, t -= 32)
        {
            const u16 h = *t;
            if (!h) continue;
            W_(0x50) = h; W_(0x4E) = x; mr.X = x;
            if (h == 0x0F63) { bool r_; { MEDIR_A r_ = rapido(); MEDIR_B } if (r_) { { u8 *const F = (u8 *)t + 1 - 3; if (!++F[0]) F[-1]++; }; continue; } mr.pc = 0xC20F63; }
            else { mr.AL = h; mr.AH = h >> 8; mr.pc = 0xC20000 | h; }
            mr_chama(mr_tarefa_); if (mr.C) *t = 0; else { u8 *const F = (u8 *)t + 1 - 3; if (!++F[0]) F[-1]++; };
        }
        W_(0x4E) = 0x1AF0;
    }
    if (B_(0x1BEC)) { mr_som(); B_(0x1BEC) = 0; }      // C2:23EF
}

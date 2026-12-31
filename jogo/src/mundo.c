// Mapa-mundi: o desenho. As regras (andar, seguidores, entradas, roteiro de cada mapa) sao as do original, traduzidas (mundo_rom.s) e conversadas em mundo_motor.c;
// aqui o que elas pedem vira imagem do Mega Drive: terreno em blocos de 16, luz normal ou sombra, 3 linhas de cores que seguem as do SNES, e os desenhos numa memoria de pecas.
// Tem laco proprio: so volta quando o jogador entra num lugar.
#include "jogo.h"
#define MUNDO_IMAGENS
#include "mundo_dados.h"
#include "persp.h"
#define offsetof(t, c) __builtin_offsetof(t, c)
#include "mundo_motor.h"
#include "mundo.h"
#include "menu_mapa.h"

#define T_TERRA 16                          // na memoria de video
#define PECAS   126                         // desenhos de 16 x 16 na memoria de video: 46 em todo mapa e mais os que couberem depois do terreno
#define COBRES  20                          // celulas que passam na frente de alguem
#define LEVA    20                          // desenhos novos por quadro
#define MAPAO_BYTES 15600                   // mapao.c confere
#define NOME_T  12                          // largura de um nome, em tiles
#define CLASSES 11                          // as 8 linhas de cores de sprite do SNES e os 3 do grupo
#define B_(a)   (mr_base[-(s16)(a)])
#define W_(a)   (*(u16 __attribute__((may_alias)) *)(mr_base - (s16)(a) - 1))      // so endereco par
#define P2_(a)  ((u16)(B_((a) + 1) << 8 | B_(a)))
extern void *fita_memoria(void);
#define LUZ_    (B_(0x1C) & 0x80 ? 0 : (B_(0x1C) | B_(0x1D)) & 15)
s16 mundo_x, mundo_y;                       // pes do jogador, em pontos; globais para o robo de teste

typedef struct
{
    u16 vt[512];                            // que desenho do cartucho esta em cada lugar da memoria de sprites do SNES
    struct Peca9 {u32 chave; u16 uso, lugar;} p[PECAS]; u8 prox[PECAS], cab[64], perto[512];      // perto: onde cada desenho estava da ultima vez
    u16 linha_at[CLASSES];
    u16 cobre[COBRES], cobre_uso[COBRES]; u8 perto_c[64];
    u8 troca[CLASSES][256], linha[CLASSES]; // cores: um byte (dois pontos) do SNES -> do Mega
    u32 letreiro[NOME_T * 2 * 8];
    u32 leva[LEVA * 32];
    u16 col[2][2][32], lin[2][2][64], refaz[4 * 2 * 64];
    const u16 *fonte[45]; u16 vi[45], vi_obj[128];                // cores do SNES da ultima conta
    u32 conta_de[128]; u16 conta_deu[128];
    s16 rolagem[512];                       // a rolagem por linha; em 600 d.C., os desenhos da nevoa que vao neste quadro
    struct {u32 q; u8 k, l, m[16];} conta_cl[16]; u8 conta_vez;       // contas de cor de sprite ja feitas: uma paleta que cicla volta sempre as mesmas
    u8 buf_pacote, malha, mal, nev_vez, vista[512]; u16 onda;
    u16 nev_cod[7]; u8 p3_vaga_[16];
#ifdef CONTAS
    vu16 ct[8], ct_a[8];
#endif
    u16 rec[28][32]; u8 meio[2][128];       // o recorte da cena (circulo, cupula, raio): as celulas do plano A e a meia largura por linha
} Tela9;
typedef struct {u16 ids[256]; u8 resto[MR_RESTO]; Tela9 t;} Mapa9;      // na memoria da fita (18 KB); a do motor vai na do menu
_Static_assert(offsetof(Tela9, vi) - offsetof(Tela9, col) >= PERSP_PARTE && sizeof(((Tela9 *)0)->rec) >= PERSP_PARTE && offsetof(Tela9, conta_cl) - offsetof(Tela9, conta_de) >= sizeof(Persp), "perspectiva: nao cabe");
_Static_assert(sizeof(Mapa9) <= MENU_FITA, "mapa: nao cabe na memoria da fita"); _Static_assert(MR_MEMORIA + 4 <= MENU_TEXTO, "mapa: nao cabe na memoria do menu");
extern u32 menu_texto[];
static Tela9 *V; static const MundoImg *I;
_Static_assert(sizeof(Mapa9) - sizeof(Tela9) + MAPAO_BYTES <= MENU_FITA, "mapa do Select: nao cabe na memoria da tela");
#define T_NOME  1968                        // F600 a FFFF: o nome e 14 desenhos; D000 a DFFF: mais 32
static u16 t_mais; static u8 n_pecas, leva_max = LEVA;
#define T_PECA(v) ((v) < 32 ? 1664 + ((v) << 2) : (v) < 46 ? 1992 - 128 + ((v) << 2) : t_mais + ((v) << 2))
static u16 T_COBRE, T_C3, T_REALCE, agora_, n_leva, n_spr; static u8 c_cab[4], c_fim[4], falta_refazer, veu, nivel;
static s16 jan_x[2], jan_y[2];              // bloco do canto da janela desenhada em cada plano
#define NEVOA (mr_qual == 1)                 // 600 d.C.: a nevoa mora no plano A, presa as celulas do mapa, com a cor de cada chao
#define DOIS  (I->passo == 12 || (NEVOA && c3_posta && !rec_on))
static bool c3_posta; static u8 rec_on;
static u16 sujas;                           // linhas de blocos em que o roteiro trocou alguma celula
static u16 *id_viva;                        // bloco das celulas que o roteiro trocou (0xFFFF = o do mapa)
static Solta solta; static u8 obra; static u16 obra_larg;
extern const MundoMapa *mr_mapa;
u16 mundo_faltou;                           // medida: desenhos que nao couberam

// ------------------------------------------------------------------ cores
static const u8 NIVEL9[15] = {0, 27, 49, 71, 87, 103, 119, 130, 146, 157, 174, 190, 206, 228, 255};
static u16 mais_perto(const s16 *x, u8 sombra)       // a mesma conta de cores8.py: entre os dois degraus vizinhos de cada canal, o que menos erra em luz e em matiz
{
    s16 e[3][2]; u8 ab[3], i, k; u16 melhor = 0; u32 menor = 0xFFFFFFFF; const u8 pulo = sombra ? 1 : 2;
    for (i = 0; i < 3; i++) { for (k = 0; k < 6 && NIVEL9[(k + 1) * pulo] <= x[i]; k++); ab[i] = k; e[i][0] = NIVEL9[k * pulo] - x[i]; e[i][1] = NIVEL9[(k + 1) * pulo] - x[i]; }
    for (k = 0; k < 8; k++)
    {
        const s16 r = e[0][k & 1], g = e[1][k >> 1 & 1], b = e[2][k >> 2], rg = r - g, bg = b - g;
        const u32 E = (u32)muls(r, r) + 2 * (u32)muls(g, g) + (u32)muls(b, b) + 6 * ((u32)muls(rg, rg) + (u32)muls(bg, bg));
        if (E < menor) { menor = E; melhor = (ab[0] + (k & 1)) << 1 | (ab[1] + (k >> 1 & 1)) << 5 | (ab[2] + (k >> 2)) << 9; }
    }
    return melhor;
}
u16 mundo_contas;                          // quantas cores foram calculadas (o robo de teste confere)
static u16 cor_md(u16 c, u8 sombra)
{
    s16 x[3]; u8 i; for (i = 0; i < 3; i++, c >>= 5) x[i] = ((c & 31) << 3) + ((c & 31) >> 2);
    return mais_perto(x, sombra);
}
static u16 cor_anda(u8 i, u16 c)           // a cor i da paleta quando a do SNES virou c: sai do acerto fino e anda na mesma proporcao (preto da preto, branco da branco)
{
    const u32 q = (u32)i << 16 | c; const u8 h = (c ^ c >> 5 ^ c >> 10 ^ i << 2 ^ i >> 3) & 127; const Cor9 *const C = &I->cores[i]; const u8 sombra = C->modo & 1;
    if (V->conta_de[h] == q) return V->conta_deu[h]; if (V->conta_de[h ^ 64] == q) return V->conta_deu[h ^ 64]; if (V->conta_de[h ^ 32] == q) return V->conta_deu[h ^ 32]; if (V->conta_de[h ^ 96] == q) return V->conta_deu[h ^ 96];
    if (V->conta_de[h] != q)
    {
        s16 x[3]; u8 k; u16 a = mr_mapa->cores[C->cor], m = C->md >> 1; const s16 teto = sombra ? 119 : 255;
        if (C->modo & 2) for (k = 0; k < 3; k++) { const u16 v = c >> (k * 5) & 31; x[k] = (v << 3) + (v >> 2); }      // a que o SNES anima: direto da cor dele, como o conversor contou
        else for (k = 0; k < 3; k++, a >>= 5, m >>= 4) { const s16 v0 = a & 31, v = c >> (k * 5) & 31, l = NIVEL9[(m & 7) << (sombra ? 0 : 1)]; x[k] = v == v0 ? l : v < v0 ? divu(mulu(l, v), v0) : l + (s16)divu(mulu(teto - l, v - v0), 31 - v0); if (x[k] > teto) x[k] = teto; }
        { u8 v = h ^ 96; if (V->conta_de[v] != 0xFFFFFFFF) { if (V->conta_de[h ^ 32] == 0xFFFFFFFF) v = h ^ 32; else if (V->conta_de[h ^ 64] == 0xFFFFFFFF) v = h ^ 64; else v = h ^ ((mundo_contas % 3 + 1) << 5); } if (V->conta_de[h] != 0xFFFFFFFF) { V->conta_de[v] = V->conta_de[h]; V->conta_deu[v] = V->conta_deu[h]; } } V->conta_de[h] = q; V->conta_deu[h] = 0xFFFF;
        if (C->modo & 2) { const u16 *t = (const u16 *)&I->cores[45]; for (; *t != 0xFFFF; t += 3) if (*t == i && t[1] == c) { V->conta_deu[h] = t[2]; break; } }      // agua que gira: os tons foram escolhidos juntos, para a media nao pular a cada passo (mapas/agua.py)
        if (V->conta_deu[h] == 0xFFFF) V->conta_deu[h] = mais_perto(x, sombra);
        mundo_contas++;
    }
    return V->conta_deu[h];
}
// A conta de cor que o SNES faz na tela toda (somar ou tirar uma cor fixa): aqui a paleta inteira ja sai com ela
static u32 soma_fixa(void)                  // 0 = nenhuma; senao o que decide a conta
{
    const u8 m = B_(0x46), w = B_(0x45);
    if (mr_ef.grade == 1 && B_(0x4A) & 2)     // C6:E072: no SNES o escuro sobe em degraus de 8 linhas; aqui a tela clareia inteira, no passo da linha 150
    {
        const s16 z = mr_ef.grade_em + 150 - 224; u16 v = z < 0 ? 31 : z >= 240 ? 0 : 30 - (z >> 3); v = (v + 1) & 0x3E; if (v > 31) v = 31;
        return v ? (u32)m << 16 | v << 10 | v << 5 | v : 0;
    }
    if (w & 2 || !(m & 0x33)) return 0;
    if (w & 0x30 && !((w & 0x30) == 0x10 && (B_(0x3A) & 0xF0) == 0x20 && !(B_(0x4A) & 2) && (u8)(B_(0x3C) - B_(0x3B)) >= 250)) return 0;
    { const u32 f = (u32)(B_(0x48) & 31) << 10 | (B_(0x49) & 31) << 5 | (B_(0x47) & 31); return f ? (u32)m << 16 | f : 0; }
}
static u32 fixa;
static u16 misto(u16 c, u32 q)
{
    s16 r = c & 31, g = c >> 5 & 31, b = c >> 10 & 31; const s16 fr = q >> 10 & 31, fg = q >> 5 & 31, fb = q & 31;
    if (q & 0x800000) { r -= fr; g -= fg; b -= fb; if (r < 0) r = 0; if (g < 0) g = 0; if (b < 0) b = 0; } else { r += fr; g += fg; b += fb; }
    if (q & 0x400000) { r >>= 1; g >>= 1; b >>= 1; }
    if (r > 31) r = 31; if (g > 31) g = 31; if (b > 31) b = 31;
    return b << 10 | g << 5 | r;
}
static const u8 DEGRAU[2][32] = {{0,0,0,0,1,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,5,5,5,5,6,6,6,6,7,7,7,7}, {0,0,1,1,1,2,2,2,3,3,4,4,5,5,6,6,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7}};      // o degrau do Mega mais perto de cada valor do SNES: na luz normal e na sombra
#ifdef CONTAS
#define conta_ V->ct
#define conta_a V->ct_a
vu16 *volatile conta_p;
#define CONTA_(i) conta_a[i]++;
#else
#define CONTA_(i)
#endif
static bool sem_sombra;                     // clarao forte: a sombra do Mega desliga, senao o branco dela para no cinza
static void cores_fixa(void)                // o terreno inteiro com a cor fixa somada ou tirada: cada cor anda, de degrau em degrau, a partir do acerto fino dela
{
    u8 T[3][32], k, i; const u16 *const *f = V->fonte;
    for (k = 0; k < 3; k++)
    {
        const s16 x = k == 0 ? fixa >> 10 & 31 : k == 1 ? fixa >> 5 & 31 : fixa & 31; s16 c;
        for (c = 0; c < 32; c++) { s16 v = fixa & 0x800000 ? c - x : c + x; if (v < 0) v = 0; if (fixa & 0x400000) v >>= 1; T[k][c] = v > 31 ? 31 : v; }
    }
    for (i = 0; i < 45; i++, f++)
    {
        const Cor9 *const c = &I->cores[i]; u16 s = **f, o = mr_mapa->cores[c->cor], m = c->md >> 1, n = 0; const u8 sb = c->modo & 1; const u8 *const D0 = DEGRAU[sb], *const D = DEGRAU[sb && !sem_sombra];
        V->vi[i] = 0xFFFF;
        for (k = 0; k < 3; k++, s >>= 5, o >>= 5, m >>= 4)
        {
            const u8 v = T[k][s & 31], d = D[v]; const u8 d0 = D0[o & 31]; s16 q = (m & 7) - d0; if (sb && sem_sombra) q = d; else if (d + 1 < d0) { q = v + q + q; q = D[q < 0 ? 0 : q > 31 ? 31 : q]; } else q += d;      /* longe da luz normal o acerto fino vira granulado: so decide para que lado arredondar */ if (v >= 31 || d == 7) q = 7; else if (!v || !d) q = 0;
            n |= (q < 0 ? 0 : q > 7 ? 7 : q) << (1 + (k << 2));
        }
        paleta[1 + i + (i >= 15) + (i >= 30)] = n;
    }
}
static u16 cor62;
static bool cor_fundo(void)      // 600 d.C.: a nevoa do mar fundo mora na cor 14 da linha 3, que nenhum sprite mostra. Escurece e clareia junto com a da beira, a cor 14 da linha 0
{
    u16 a = I->cores[13].md >> 1, b = paleta[14] >> 1, c = NEVOA_FUNDO >> 1, n = 0; u8 k; u16 *const p = rec_on ? &cor62 : &paleta[62]; if (!NEVOA) return FALSE;
    for (k = 1; k < 13; k += 4, a >>= 4, b >>= 4, c >>= 4) { const u16 x = a & 7, y = b & 7, z = c & 7; n |= (y == x ? z : y < x ? divu(z * y + (x >> 1), x) : z + divu((7 - z) * (y - x), 7 - x)) << k; }
    if (n == *p) return FALSE; *p = n; return TRUE;
}
static bool cores_terreno(bool tudo)
{
    u16 i, *v = V->vi; const u16 **f = V->fonte; bool mudou = FALSE;
    if (!tudo && fixa & 0x30000) { cores_fixa(); cor_fundo(); return TRUE; }
    if (!tudo)
    {
        u8 n = 0; for (i = 45; i; i--) if ((**f++ & 0x7FFF) != *v++) n++;
        if (!n) return FALSE;
        f = V->fonte; v = V->vi; if (n < 20 && !sem_sombra) goto poucas;      // clarear a tela troca quase todas as 45 de uma vez; a agua troca uma duzia
    }
    if (!tudo)      // o roteiro clareia a paleta inteira ate o branco (portal de 1000 e do futuro)
    {
        u16 luz = 0, outras = 0; bool ss;
        for (i = 0; i < 45; i++) { const u16 s = *V->fonte[i] & 0x7FFF; luz += (s & 31) + (s >> 5 & 31) + (s >> 10); if (s != (mr_mapa->cores[I->cores[i].cor] & 0x7FFF)) outras++; }
        ss = outras >= 25 && luz >= 45 * 60;
        if (ss != sem_sombra) { sem_sombra = ss; VDP_setHilightShadow(!ss); for (i = 0; i < 45; i++) V->vi[i] = 0xFFFF; }
    }
poucas:
    if (tudo) for (i = 0; i < 45; i++) V->fonte[i] = &W_(0x920 + (I->cores[i].cor << 1));
    for (i = 0; i < 45; i++, v++)
    {
        u16 s = **f++ & 0x7FFF; 
        if (s == *v && !tudo) continue;
        const Cor9 *const c = &I->cores[i]; u16 *const p = paleta + 1 + i + (i >= 15) + (i >= 30);
        *v = s; const u16 n = s == (mr_mapa->cores[c->cor] & 0x7FFF) ? c->md : sem_sombra && c->modo & 1 ? cor_md(s, 0) : cor_anda(i, s);
        if (n != *p) { *p = n; mudou = TRUE; if (!(c->modo & 2)) { u8 j; for (j = 0; j < 16; j++) V->conta_cl[j].q = 0; } }
    }
    return cor_fundo() || mudou;
}
static void tira_peca(u8 v)
{
    const u32 c = V->p[v].chave; const u16 ca = c >> 16, cb = (c >> 4) & 0xFFF; u8 *pp; for (pp = &V->cab[(ca ^ cb >> 3 ^ (c & 15) << 2) & 63]; *pp != v; pp = &V->prox[*pp]); *pp = V->prox[v]; V->p[v].chave = 0xFFFFFFFF;
}
#define p3_era (*(u32 __attribute__((may_alias)) *)V->nev_cod)      // so o mapa 6 usa; a nevoa e so do mapa 1: dividem o lugar (4 bytes de memoria fixa a menos)
static u8 p3_quer;       // mapa 6 (Lavos e a explosao no fim do tempo): sem herois na tela, a linha 3 inteira fica com as cores deles. p3_quer: a linha de cores do SNES + 1
static u8 p3_feita;
#define p3_vaga (V->p3_vaga_)
static bool persp_on;         // a cena do mapa em perspectiva: a tela e de persp.c, os desenhos continuam daqui
static u16 classe_velha;      // classes de cor que mudaram e ninguem desenhou ainda
// Contas de cor que ja vem feitas no cartucho: valem so com o terreno nas cores em que foram medidas; fora disso a conta e feita aqui
static u32 NO_INLINE cores_soma(void)        // a assinatura das cores do terreno que a conta usa nas linhas 0 a 2 (as que o SNES anima ficam de fora)
{
    u32 q = 7; u8 i; const Cor9 *c = I->cores; const u16 *p = &paleta[1];
    for (i = 45; i; i--, c++, p++) { if (!(c->modo & 2)) q = (q << 5 | q >> 27) + *p; if (i == 31 || i == 16) p++; }
    return q;
}
// De cada um dos 32 tons do SNES a cada um dos 8 do Mega: 3 x o quadrado da distancia, e a distancia
#define T9_(c, k) (NIVEL9_C(k) - ((c) * 8 + ((c) >> 2)))
#define NIVEL9_C(k) ((k) == 0 ? 0 : (k) == 1 ? 49 : (k) == 2 ? 87 : (k) == 3 ? 119 : (k) == 4 ? 146 : (k) == 5 ? 174 : (k) == 6 ? 206 : 255)
#define Q9_(c, k) 3 * T9_(c, k) * T9_(c, k)
#define L9_(c) {{Q9_(c, 0), Q9_(c, 1), Q9_(c, 2), Q9_(c, 3), Q9_(c, 4), Q9_(c, 5), Q9_(c, 6), Q9_(c, 7)}, {T9_(c, 0), T9_(c, 1), T9_(c, 2), T9_(c, 3), T9_(c, 4), T9_(c, 5), T9_(c, 6), T9_(c, 7)}}
#define L9_4(c) L9_(c), L9_(c + 1), L9_(c + 2), L9_(c + 3)
typedef struct {u32 q[8]; s16 d[8];} Tom9;
static const Tom9 tom9[32] = {L9_4(0), L9_4(4), L9_4(8), L9_4(12), L9_4(16), L9_4(20), L9_4(24), L9_4(28)};
// A cor mais perto entre 13: o erro de classe() aberto, 3 r2 + 3 b2 + 6 g2 - 4 g (r + b), que nunca e menor que 3 g2: quase toda cor sai so com essa conta
u32 perto9(const Tom9 *r, const Tom9 *g, const Tom9 *b, const u16 *p, u8 *qual);
__asm__(".text\n.globl perto9\nperto9:\n movem.l %d2-%d7/%a2-%a4,-(%sp)\n movem.l 40(%sp),%a0-%a3\n exg %a0,%a2\n exg %a0,%a3\n moveq #-1,%d5\n moveq #28,%d6\n moveq #12,%d7\n"
        "1: move.w (%a0)+,%d0\n move.w %d0,%d1\n lsr.w #3,%d1\n and.w %d6,%d1\n move.l (%a1,%d1.w),%d2\n cmp.l %d5,%d2\n bcs.s 3f\n2: dbra %d7,1b\n"
        " move.l 56(%sp),%a0\n moveq #13,%d0\n sub.w %a4,%d0\n move.b %d0,(%a0)\n move.l %d5,%d0\n movem.l (%sp)+,%d2-%d7/%a2-%a4\n rts\n"
        "3: moveq #14,%d3\n and.w %d0,%d3\n lsr.w #7,%d0\n and.w %d6,%d0\n lsr.w #1,%d0\n lsr.w #1,%d1\n move.w 32(%a2,%d3.w),%d4\n add.w 32(%a3,%d0.w),%d4\n muls.w 32(%a1,%d1.w),%d4\n add.l %d4,%d4\n add.l %d4,%d4\n"
        " add.l %d2,%d2\n add.w %d3,%d3\n add.w %d0,%d0\n add.l (%a2,%d3.w),%d2\n add.l (%a3,%d0.w),%d2\n sub.l %d4,%d2\n cmp.l %d5,%d2\n bcc.s 2b\n move.l %d2,%d5\n move.w %d7,%a4\n bra.s 2b\n");
static u32 NO_INLINE linha_grupo(const u16 *w, const u8 *peso, u8 *m, u32 teto)      // o erro da linha 3, que muda com o grupo; passou de 'teto', nao interessa mais
{
    u32 soma = 0, me = 0; u8 i; m[0] = 0;
    for (i = 1; i < 16 && soma < teto; i++, w--)      // a memoria do motor cresce para baixo
    {
        const u16 c = w[0]; if (i > 1 && c == w[1]) m[i] = m[i - 1]; else me = perto9(&tom9[c & 31], &tom9[c >> 5 & 31], &tom9[c >> 10 & 31], &paleta[49], &m[i]);
        soma += (me >> 4) * (peso[i] ? peso[i] : 1);
    }
    return soma;
}
static bool NO_INLINE pronta(u8 k, u32 q, const u16 *w, const u8 *peso, u8 *m)
{
    const u8 g = k < 8 ? k : 8 + mr_grupo[k - 8]; const u16 *e = I->prontas; u16 n; u8 i; if (!e || persp_on || fixa || p3_feita) return FALSE;
    for (n = e[2], e += 3; n; n--, e += 9) if (*(const u32 __attribute__((may_alias)) *)e == q && *(const u8 *)(e + 4) == g) break;
    if (!n || *(const u32 __attribute__((may_alias)) *)I->prontas != cores_soma()) return FALSE;
    { const u32 teto = *(const u32 __attribute__((may_alias)) *)(e + 2); if (linha_grupo(w, peso, m, teto) < teto) { V->linha[k] = 3; return TRUE; } }
    V->linha[k] = ((const u8 *)e)[9]; { const u8 *d = (const u8 *)(e + 5); for (i = 8; i; i--) { *m++ = *d >> 4; *m++ = *d++ & 15; } }
    return TRUE;
}
static void NO_INLINE classe(u8 k)                    // em que linha do Mega cada linha de sprite do SNES fica melhor, e que cor cada cor vira
{
    const u16 a0 = 0xA20 + ((k < 8 ? k : k - 4) << 5); const u8 *peso; u8 l, i, j, n[16], m[16]; u32 menor = 0xFFFFFFFF, q_ = 1; const u8 l0 = V->linha[k]; u8 *const tr = V->troca[k];
    classe_velha &= ~(1 << k); CONTA_(0)
    if (k < 8) peso = I->pesos + (k << 4); else { if (mr_grupo[k - 8] > 6) return; peso = peso_heroi + (mr_grupo[k - 8] << 4); }
    for (i = 1; i < 16; i++) q_ = (q_ << 5 | q_ >> 27) ^ W_(a0 + (i << 1));
    if (!q_) q_ = 1;
    if (p3_feita != k + 1) for (i = 0; i < 16; i++) if (V->conta_cl[i].q == q_ && V->conta_cl[i].k == k) { V->linha[k] = V->conta_cl[i].l; memcpy(m, V->conta_cl[i].m, 16); goto feita; }
    if (pronta(k, q_, &W_(a0 + 2), peso, m)) goto guarda;
    CONTA_(1) memset(m, 0, 16); V->linha[k] = 3;
    if (p3_feita == k + 1) { memcpy(m, p3_vaga, 16); m[0] = 0; goto feita; }
    for (l = persp_on ? 2 : fixa ? 3 : 0; l < (persp_on ? 3 : 4); l++)      // com a tela inteira mudando de cor, so a linha 3 fica parada
    {
        u32 soma = 0, me = 0; memset(n, 0, 16);
        for (i = 1; i < 16; i++)
        {
            const u16 c = W_(a0 + (i << 1)); const s16 R = (c & 31) * 8 + (c >> 2 & 7), G = (c >> 5 & 31) * 8 + (c >> 7 & 7), Bl = (c >> 10 & 31) * 8 + (c >> 12 & 7);
            if (i > 1 && c == W_(a0 + (i << 1) - 2)) { n[i] = n[i - 1]; soma += (me >> 4) * (peso[i] ? peso[i] : 1); continue; }      // nos clarões a linha toda tem a mesma cor
            me = 0xFFFFFFFF;
            for (j = 1; j < (l == 3 ? 14 : 16); j++)
            {
                if (persp_on ? j > 12 : l < 3 && I->cores[l * 15 + j - 1].modo & 2) continue;
                const u16 q = paleta[(l << 4) + j]; const s16 r = NIVEL9[q & 14] - R, g = NIVEL9[q >> 4 & 14] - G, b = NIVEL9[q >> 8 & 14] - Bl, rg = r - g, bg = b - g;
                const u32 E = (u32)muls(r, r) + 2 * (u32)muls(g, g) + (u32)muls(b, b) + 2 * ((u32)muls(rg, rg) + (u32)muls(bg, bg));
                if (E < me) { me = E; n[i] = j; }
            }
            soma += (me >> 4) * (peso[i] ? peso[i] : 1);      // cor que so aparece nas cenas de historia tambem tem de virar alguma coisa
        }
        if (soma < menor) { menor = soma; memcpy(m, n, 16); V->linha[k] = l; }
    }
guarda:
    i = V->conta_vez = (V->conta_vez + 1) & 15; V->conta_cl[i].q = q_; V->conta_cl[i].k = k; V->conta_cl[i].l = V->linha[k]; memcpy(V->conta_cl[i].m, m, 16);
feita:
    V->linha_at[k] = 0x8000 | V->linha[k] << 13;
    for (i = 1; i < 16; i++) if ((tr[i] & 15) != m[i]) break;
    if (i == 16) return;                    // as mesmas trocas: os desenhos prontos continuam valendo
    { u8 *d = tr; for (i = 0; i < 16; i++) for (j = 0; j < 16; j++) *d++ = m[i] << 4 | m[j]; }
    { u8 v; for (v = 0; v < n_pecas; v++) if (V->p[v].chave != 0xFFFFFFFF && (V->p[v].chave & 15) == k) tira_peca(v); }
    (void)l0;
}
static void esquece_pecas(void) { u16 i; for (i = 0; i < n_pecas; i++) V->p[i].lugar = T_PECA(i); memset(V->cab, 0xFF, 64); for (i = 0; i < n_pecas; i++) { V->p[i].chave = 0xFFFFFFFF; V->prox[i] = 0xFF; V->p[i].uso = 0; } for (i = 0; i < COBRES; i++) { V->cobre[i] = 0xFFFF; V->cobre_uso[i] = 0; } }
typedef struct {MrSobra m; struct {u8 *v; u16 era;} ta[COBRES]; u16 n_ta, suja_a; s16 vis_x, vis_y; u32 era[5]; s16 x[8], y[8]; u8 ass[28];} Sobra9;      // o fim da memoria do menu, que o motor nao usa
_Static_assert(MR_MEMORIA + 4 + sizeof(Sobra9) <= MENU_TEXTO, "mapa: a sobra nao cabe na memoria do menu");
#define SOBRA ((Sobra9 *)mr_sobra)
#define suja_a (SOBRA->suja_a)
#define vis_x (SOBRA->vis_x)
#define vis_y (SOBRA->vis_y)
static u8 cores_falta; static bool cores_pede;
static void cores_sprites(bool tudo)        // o roteiro mexeu nas cores de um desenho: anota; quem desenhar com elas refaz a conta
{
    u16 k, i;
    for (k = tudo ? 0 : cores_falta - 2; k < (tudo ? 8 : cores_falta); k++)      // duas linhas por quadro
    {
        u32 *v = (u32 *)(V->vi_obj + (k << 4)); const u32 __attribute__((may_alias)) *q = (const u32 *)&W_(0xA20 + (k << 5) + 30); bool m = tudo;      // de duas em duas cores, na ordem da memoria do motor
        for (i = 0; i < 8; i++) if (v[i] != q[i]) { v[i] = q[i]; m = TRUE; }
        if (m) { classe_velha |= 1 << k; if (k >= 4 && k < 7) classe_velha |= 1 << (k + 4); }
    }
    cores_falta = tudo ? 0 : cores_falta - 2;
}

// ------------------------------------------------------------------ terreno
static inline u16 bloco(u16 x, u16 y)       // o desenho do bloco (x < 96, y < 64)
{
    const u16 i = (u16)(y * 96) + x; u8 k;
    if (mr_mapa->onde && (k = PAG8(mr_mapa->onde, i)) && id_viva[k - 1] != 0xFFFF) return id_viva[k - 1];
    return PAG16(I->onde, i);
}
static inline u16 volta96(s16 x) { return x < 0 ? x + 96 : x >= 96 ? x - 96 : x; }
void mundo_celula(u8 x, u8 y)               // o roteiro trocou a celula: acha o bloco do novo par de desenhos
{
    const u16 i = (u16)(y * 96) + x, q = mr_celula(0, i) << 8 | mr_celula(1, i); s16 a = 0, b = I->n_pares - 1;
    while (a <= b) { const s16 m = (a + b) >> 1; const u16 v = I->pares[m]; if (v == q) { u16 *const d = &id_viva[PAG8(mr_mapa->onde, i) - 1]; if (*d != I->pares[I->n_pares + m]) { *d = I->pares[I->n_pares + m]; sujas |= 1 << (y & 15); V->vista[(y & 15) << 5 | (x & 31)] = 0xFF; } return; } if (v < q) a = m + 1; else b = m - 1; }
    mr_erro(0xE0000000 | q);
}
static inline u16 nevoa_em(u16 b, u8 z, u16 c)      // a celula do plano A em cima do quarto z do bloco b, na coluna e linha c = linha << 4 | coluna
{
    const u8 k = I->c3_mapa[b] >> (z << 2) & 15; if (k == 7) return T_TERRA;
    return V->nev_cod[k] + c + (I->blocos[(b << 3) + z] & 0x8000);
}
static void poe_coluna(u8 p, s16 bx)        // p: 0 = plano B, 1 = plano A (o mapa do ceu tem dois)
{
    u16 i; s16 y = jan_y[p]; const u16 x = volta96(bx); u16 *a = V->col[p][0], *b = V->col[p][1];
    if (p && NEVOA) { const u16 c = x << 1 & 15; for (i = 0; i < 16; i++, y++) { const u16 q = bloco(x, y & 63); const u8 l = (y & 15) << 1; const u16 d = (l & 7) << 4 | c; a[l] = nevoa_em(q, 0, d); b[l] = nevoa_em(q, 1, d + 1); a[l + 1] = nevoa_em(q, 2, d + 16); b[l + 1] = nevoa_em(q, 3, d + 17); } } else
    for (i = 0; i < 16; i++, y++) { const u16 *w = I->blocos + mulu(bloco(x, y & 63), I->passo) + (p << 2); const u16 l = (y & 15) << 1; a[l] = w[0] + T_TERRA; b[l] = w[1] + T_TERRA; a[l + 1] = w[2] + T_TERRA; b[l + 1] = w[3] + T_TERRA; }
    const u16 onde = (p ? VDP_BG_A : VDP_BG_B) + ((x & 31) << 2); DMA_queueDma(DMA_VRAM, a, onde, 32, 128); DMA_queueDma(DMA_VRAM, b, onde + 2, 32, 128);
}
static void monta_linha(u8 p, s16 by, u16 *d_)
{
    u16 id[32], *q = id, i; s16 x = jan_x[p]; u8 n = 32; by &= 63; if (x < 0) x += 96; i = (u16)(by * 96) + x;
    do                                      // os 32 blocos da linha, em corridas de ate 8 dentro da mesma pagina das tabelas
    {
        u8 k = 8 - (i & 7); const u16 *w = &PAG16(I->onde, i); const u8 *o = mr_mapa->onde ? &PAG8(mr_mapa->onde, i) : NULL; if (k > n) k = n;
        n -= k; i += k; x += k; if (x == 96) { x = 0; i -= 96; }
        if (!o) do *q++ = *w++; while (--k);
        else do { const u8 z = *o++; const u16 v = *w++; *q++ = z && id_viva[z - 1] != 0xFFFF ? id_viva[z - 1] : v; } while (--k);
    } while (n);
    x = (jan_x[p] & 31) << 1; q = id; n = 32;
    if (p && NEVOA)
    {
        const u16 l = (by & 3) << 5, *const cod = V->nev_cod, *const cm = I->c3_mapa, *const bl = I->blocos;
        do
        {
            const u16 b = *q++, *w = bl + (b << 3); u16 c = cm[b], *e = d_ + x; const u16 d = l | (x & 15); u8 k;
            #define NEV_(pos, soma) k = c & 15; e[pos] = k == 7 ? T_TERRA : cod[k] + d + soma + (*w & 0x8000); w++; c >>= 4;
            NEV_(0, 0) NEV_(1, 1) NEV_(64, 16) NEV_(65, 17) x = (x + 2) & 63;
        } while (--n);
        return;
    }
    {
        const u16 passo = I->passo, *const bl = I->blocos + (p << 2), t = T_TERRA;
        do { const u16 *w = bl + mulu(*q++, passo); u16 *e = d_ + x; *e++ = *w++ + t; *e = *w++ + t; e += 63; *e++ = *w++ + t; *e = *w + t; x = (x + 2) & 63; } while (--n);
    }
}
static void poe_linha(u8 p, s16 by) { u16 *d = V->lin[p][0]; monta_linha(p, by, d); DMA_queueDma(DMA_VRAM, d, (p ? VDP_BG_A : VDP_BG_B) + ((by & 15) << 8), 128, 2); }
#define VX_(p) (I->passo == 12 && !(p) ? W_(0x20) : W_(0x22))
#define VY_(p) (I->passo == 12 && !(p) ? W_(0x26) : W_(0x28))
static void janela(bool tudo)
{
    u8 p, i; bool dy_andou = FALSE;
    for (p = 0; p < (DOIS ? 2 : 1); p++)
    {
        const u16 era = jan_x[0] ^ jan_y[0] << 8;
        const s16 vx = VX_(p) >> 4, vy = ((VY_(p) + 1) & 1023) >> 4; s16 dx, dy;
        if (tudo) { jan_x[p] = volta96(vx - 7); jan_y[p] = vy & 63; for (i = 0; i < 16; i++) { u16 d[128]; monta_linha(p, jan_y[p] + i, d); DMA_doDma(DMA_VRAM, d, (p ? VDP_BG_A : VDP_BG_B) + (((jan_y[p] + i) & 15) << 8), 128, 2); } continue; }
        dx = volta96(vx - jan_x[p]); dy = (vy - jan_y[p]) & 63;         // quanto a tela entrou na janela: 0 a 15 e 0 a 1 servem
        if (dx > 48) { if (dx < 92) { falta_refazer = DOIS ? 8 : 4; jan_x[p] = volta96(vx - 7); } else { while (dx++ < 96) { jan_x[p] = volta96(jan_x[p] - 1); poe_coluna(p, jan_x[p]); break; } } }
        else if (dx > 15) { if (dx > 19) { falta_refazer = DOIS ? 8 : 4; jan_x[p] = volta96(vx - 7); } else { jan_x[p] = volta96(jan_x[p] + 1); poe_coluna(p, jan_x[p] + 31); } }
        if (dy > 1) dy_andou = TRUE;
        if (dy > 32) { if (dy < 61) { falta_refazer = DOIS ? 8 : 4; jan_y[p] = vy; } else { jan_y[p] = (jan_y[p] - 1) & 63; poe_linha(p, jan_y[p]); } }
        else if (dy > 1) { if (dy > 4) { falta_refazer = DOIS ? 8 : 4; jan_y[p] = vy; } else { jan_y[p] = (jan_y[p] + 1) & 63; poe_linha(p, jan_y[p] + 15); } }
        if (NEVOA && era != (u16)(jan_x[0] ^ jan_y[0] << 8)) { if (falta_refazer == 8) { jan_x[1] = jan_x[0]; jan_y[1] = jan_y[0]; } break; }      // a nevoa da coluna nova vai no quadro seguinte
    }
    if (tudo) { sujas = suja_a = 0; return; }       // acabou de desenhar tudo, com as celulas trocadas: na volta do menu, a primeira linha suja e a do quadro seguinte usavam o mesmo rascunho, e uma faixa de 12000 a.C. saia errada [CERTO: medido em 30/12/2026]
    if (sujas && !dy_andou && I->passo != 12)
    {
        const u16 b = sujas & -sujas; for (i = 0; !(b >> i & 1); i++); sujas ^= b; i = (jan_y[0] + ((i - jan_y[0]) & 15)) & 63; poe_linha(0, i); if (DOIS) suja_a |= b;
    }
    else if (suja_a && !dy_andou) { const u16 b = suja_a & -suja_a; for (i = 0; !(b >> i & 1); i++); suja_a ^= b; if (DOIS) poe_linha(1, (jan_y[1] + ((i - jan_y[1]) & 15)) & 63); }      // a nevoa da linha trocada, no quadro seguinte: as duas juntas passavam do tempo
    if (falta_refazer && !DMA_getQueueSize())
    {
        u8 q = --falta_refazer; u8 pl = 0; if (DOIS) { pl = q & 1; q >>= 1; }
        for (i = 0; i < 4; i++) monta_linha(pl, ((jan_y[pl] & ~15) + (jan_y[pl] & 15 ? ((q * 4 + i) < (jan_y[pl] & 15) ? 16 : 0) : 0)) + q * 4 + i, V->refaz + i * 128);
        DMA_queueDma(DMA_VRAM, V->refaz, (pl ? VDP_BG_A : VDP_BG_B) + (q << 10), 512, 2);
    }
}
void mundo_redesenha(void) { if (I->passo == 12) falta_refazer = 8; }      // as celulas trocadas ja foram anotadas em 'sujas'

// ------------------------------------------------------------------ desenhos
#define CADEIA(c, x_, y_, tam, at) { VDPSprite *s_ = &vdpSpriteCache[n_spr]; s_->y = (y_) + 128; s_->size = tam; s_->attribut = at; s_->x = (x_) + 128; if (c_cab[c] == 0xFF) c_cab[c] = n_spr; else vdpSpriteCache[c_fim[c]].link = n_spr; c_fim[c] = n_spr++; }
static u8 peca(u16 t, u8 k)                 // onde esta o desenho t (e os vizinhos) nas cores da classe k; 0xFF = nao coube
{ CONTA_(2)
    const u16 a = V->vt[t], b = V->vt[(t + 17) & 511]; const u32 q = (u32)a << 16 | b << 4 | k; const u8 h = (a ^ b >> 3 ^ k << 2) & 63; u8 i, v = 0xFF, *pp; u16 velho = 1, j;
    for (i = V->cab[h]; i != 0xFF; i = V->prox[i]) if (V->p[i].chave == q) { V->p[i].uso = agora_; return i; }
    CONTA_(3) if (n_leva >= leva_max) { CONTA_(4) mundo_faltou++; return 0xFF; }
    { static u8 vez; for (i = 0; i < n_pecas; i++) { if (++vez >= n_pecas) vez = 0; if ((u16)(agora_ - V->p[vez].uso) > velho) { v = vez; break; } } }      // em roda: a proxima que ninguem usa ha 2 quadros
    if (v == 0xFF) { CONTA_(5) mundo_faltou++; return 0xFF; }
    if (V->p[v].chave != 0xFFFFFFFF) { const u32 c = V->p[v].chave; const u16 ca = c >> 16, cb = (c >> 4) & 0xFFF; for (pp = &V->cab[(ca ^ cb >> 3 ^ (c & 15) << 2) & 63]; *pp != v; pp = &V->prox[*pp]); *pp = V->prox[v]; }
    V->p[v].chave = q; V->p[v].uso = agora_; V->prox[v] = V->cab[h]; V->cab[h] = v;
    {
        static const u16 viz[4] = {0, 16, 1, 17}; const u8 *tr = V->troca[k]; u32 *d0 = V->leva + (n_leva++ << 5); u8 *d = (u8 *)d0;
        for (i = 0; i < 4; i++) { const u8 *s = obj_tiles + ((u32)V->vt[(t + viz[i]) & 511] << 5); u16 lix, c = 7; asm volatile("moveq #0,%0\n1: .rept 4\n move.b (%1)+,%0\n move.b (%4,%0.w),(%2)+\n .endr\n dbra %3,1b" : "=&d"(lix), "+a"(s), "+a"(d), "+d"(c) : "a"(tr) : "cc", "memory"); }
        DMA_queueDma(DMA_VRAM, d0, T_PECA(v) << 5, 64, 2);
    }
    return v;
}
#define tapada (SOBRA->ta)
#define n_ta (SOBRA->n_ta)
#define tr_x (SOBRA->x)
#define tr_y (SOBRA->y)
#define rec_ass (SOBRA->ass)
static u8 n_ja;
static u8 NO_INLINE cobre_novo(u16 t)       // em que vaga esta a celula t do terreno que passa na frente de alguem; se nao esta, entra (0xFF = nao coube)
{
    u8 i, v = 0xFF; u16 velho = 1;
    for (i = 0; i < COBRES; i++) if (V->cobre[i] == t) { V->perto_c[t & 63] = i; return i; }
    for (i = 0; i < COBRES; i++) { const u16 d = agora_ - V->cobre_uso[i]; if (d > velho) { velho = d; v = i; } }
    if (v == 0xFF) return v;
    V->cobre[v] = t; DMA_queueDma(DMA_VRAM, (void *)(I->cobre + (t << 3)), (T_COBRE + v) << 5, 16, 2); V->perto_c[t & 63] = v; return v;
}
// vista: quais das 4 celulas de cada bloco da tela tem algo na frente (bit 7: ainda nao foi visto). Uma conta por bloco, enquanto ele estiver na tela: vista_anda() solta as filas que entram.
// A celula ja tapada neste quadro sai de la e volta no quadro seguinte (tapada_volta).
static void NO_INLINE tapa_bloco(u8 *v, u8 m, s16 bx, s16 by)
{
    const u16 *c = I->blocos + mulu(bloco(volta96(bx), by & 63), I->passo) + I->passo - 4; u8 q = *v, i, j = n_ja, n = n_spr;
    if (q & 0x80) { q = 0; if (c[0] & 0x7FF) q |= 1; if (c[1] & 0x7FF) q |= 2; if (c[2] & 0x7FF) q |= 4; if (c[3] & 0x7FF) q |= 8; *v = q; }
    m &= q; if (!m || j >= COBRES || n >= 61) return;
    { const u16 k = n_ta++; tapada[k].v = v; tapada[k].era = q; } *v = q & ~m;
    {
        Tela9 *const T = V; const s16 X = (bx << 4) - (s16)W_(0x22) + 128, Y = (by << 4) - (s16)W_(0x28) - 1 + 128; VDPSprite *s = &vdpSpriteCache[n];
        for (i = 0; m; i++, m >>= 1, c++) if (m & 1 && j < COBRES && n < 61)
        {
            const u16 t = *c & 0x7FF; u8 z = T->perto_c[t & 63]; if (z >= COBRES || T->cobre[z] != t) { z = cobre_novo(t); if (z == 0xFF) continue; }
            T->cobre_uso[z] = agora_; j++;
            s->y = Y + ((i & 2) << 2); s->size = SPRITE_SIZE(1, 1); s->attribut = (*c & 0xF800) | (T_COBRE + z); s->x = X + ((i & 1) << 3); s++;
            if (c_cab[1] == 0xFF) c_cab[1] = n; else vdpSpriteCache[c_fim[1]].link = n; c_fim[1] = n++;
        }
        n_ja = j; n_spr = n;
    }
}
static void tapada_volta(void) { while (n_ta) { const u16 k = --n_ta; if (!(*tapada[k].v & 0x80)) *tapada[k].v = tapada[k].era; } }
static void vista_anda(void)
{
    const s16 x = (s16)W_(0x22) >> 4, y = (W_(0x28) + 1) >> 4 & 63; const s16 dx = x - vis_x, dy = (s16)(((y - vis_y + 32) & 63) - 32); u8 i, k; u8 *const v = V->vista;
    if (!dx && !dy) return;
    vis_x = x; vis_y = y;
    if (dx > 8 || dx < -8 || dy > 8 || dy < -8) { memset(v, 0x80, 512); return; }
    for (i = dx < 0 ? -dx : dx; i; i--) { u8 *q = v + ((dx > 0 ? x + 18 - i : x - 2 + i) & 31); for (k = 16; k; k--, q += 32) *q = 0x80; }
    for (i = dy < 0 ? -dy : dy; i; i--) memset(v + (((dy > 0 ? y + 15 - i : y - 1 + i) & 15) << 5), 0x80, 32);
}
static void NO_INLINE cobre_lote(const VDPSprite *s, u8 quantos)      // as celulas do terreno que passam na frente de cada desenho de 16 x 16 da lista
{ CONTA_(7)
    static const u8 lado[16][4] = {{15, 0, 15, 0}, {15, 5, 15, 3}, {15, 5, 15, 3}, {15, 5, 15, 3}, {15, 5, 15, 3}, {15, 5, 15, 3}, {15, 5, 15, 3}, {15, 5, 15, 3}, {10, 5, 12, 3}, {10, 15, 12, 15}, {10, 15, 12, 15}, {10, 15, 12, 15}, {10, 15, 12, 15}, {10, 15, 12, 15}, {10, 15, 12, 15}, {10, 15, 12, 15}};      // que celulas dos dois blocos vizinhos um desenho de 16 pega: esquerda, direita, cima, baixo
    if (persp_on) return;
    const s16 rx = W_(0x22) - 128, ry = W_(0x28) + 1 - 128, topo = vis_y; u8 *const vista = V->vista;
    do
    {
        const s16 x = s->x + rx, y = s->y + ry, bx = x >> 4; s16 b = y >> 4; const u8 *const mx = lado[x & 15], *my = lado[y & 15] + 2; const u16 xa = bx & 31, xb = (bx + 1) & 31; u8 vez = 2;
        do
        {
            const u8 l = *my++; if (l && ((b - topo) & 63) < 15)
            {
                u8 *const vl = vista + ((b & 15) << 5); u8 m = l & mx[0];
                if (vl[xa] & (m | 0x80)) tapa_bloco(vl + xa, m, bx, b);
                m = l & mx[1]; if (m && vl[xb] & (m | 0x80)) tapa_bloco(vl + xb, m, bx + 1, b);
            }
            b++;
        } while (--vez);
        s++;
    } while (--quantos);
}
static void cobre(s16 x, s16 y) { VDPSprite s; s.x = x + 128; s.y = y + 128; cobre_lote(&s, 1); }
static bool cores_vao; static u8 rec_on;                           // o que ocupa o plano A no lugar das nuvens: 1 recorte, 2 malha, 3 mundo_cortina
static s16 chao_x, chao_y = -999;
//           // em que cor da linha 3 cada cor deles mora: decidido uma vez, para o brilho que pulsa so trocar a paleta
static void linha3_deles(void)
{
    const u16 a = 0xA20 + ((p3_quer - 1) << 5); u32 q = 1; u8 i, j;
    for (i = 1; i < 16; i++) q = (q << 5 | q >> 27) ^ W_(a + (i << 1));
    if (q == p3_era) return;
    p3_era = q;
    if (p3_feita != p3_quer)
    {
        u8 dono[16], n, v; for (i = 1; i < 16; i++) dono[i] = i;
        for (v = 0; v < 2; v++)              // 15 cores em 13 lugares: juntam-se os dois pares mais parecidos
        {
            u16 menor = 0xFFFF; u8 x = 1, y = 1;
            for (i = 1; i < 16; i++) if (dono[i] == i) for (j = i + 1; j < 16; j++) if (dono[j] == j)
            { const u16 c = W_(a + (i << 1)), d = W_(a + (j << 1)); const s16 r = (c & 31) - (d & 31), g = (c >> 5 & 31) - (d >> 5 & 31), b = (c >> 10 & 31) - (d >> 10 & 31); const u16 e = muls(r, r) + 2 * muls(g, g) + muls(b, b); if (e < menor) { menor = e; x = i; y = j; } }
            for (i = 1; i < 16; i++) if (dono[i] == y) dono[i] = x;
        }
        for (n = 0, i = 1; i < 16; i++) if (dono[i] == i) p3_vaga[i] = ++n;
        for (i = 1; i < 16; i++) p3_vaga[i] = p3_vaga[dono[i]];
        p3_feita = p3_quer; for (j = 0; j < 16; j++) V->conta_cl[j].q = 0;
        classe_velha = 0x7FF;
    }
    for (i = 15; i; i--) paleta[48 + p3_vaga[i]] = cor_md(W_(a + (i << 1)) & 0x7FFF, 0);
    cores_vao = TRUE;
}
static u16 mascara = 0xFFFF;                  // desta linha para baixo nenhum sprite aparece
static u16 base_, at_; static u8 atr_; static bool gr_, atras_; static u8 n_tr;      // atras_: alguem do chao ja foi desenhado na frente deste (no SNES a ordem da fila manda entre sprites)
static void NO_INLINE parte(const u8 *q, s16 px, s16 py)      // um pedaco de um desenho, em (px, py) da tela
{
    const u16 w = (u16)((q[3] << 8 | q[2]) + base_) | at_, t = w & 0x1FF; u8 r = w >> 9 & 7, j; const u8 frente = (w >> 12 & 3) == 3 && !atras_;
        if (r >= 4 && r < 7 && t >= 256 && t < 384) r += 4;
        for (j = 0; j < (gr_ ? 4 : 1); j++)
        {
            const u8 ja = w & 0x4000 ? j ^ 1 : j, jb = w & 0x8000 ? ja ^ 2 : ja; const s16 X = px + ((j & 1) << 4), Y = py + ((j & 2) << 3); u8 v;
            if (n_spr >= 62) { mundo_faltou++; return; }
            if (X <= -16 || X >= 256 || Y <= -16 || Y >= 224) continue;
            if (classe_velha >> r & 1) classe(r);
            v = peca((t + ((gr_ ? jb & 1 : 0) << 1) + ((gr_ ? jb & 2 : 0) << 4)) & 511, r); if (v == 0xFF) continue;
            if (!frente && atr_ & 0x80) cobre(X, Y);
            CADEIA(frente ? 0 : 2, X, Y, SPRITE_SIZE(2, 2), (w >> 3 & 0x1800) | 0x8000 | V->linha[r] << 13 | T_PECA(v))
        }
}
// O caso comum do desenho de um personagem, em 68000: pedaco de 16 x 16 que ja esta no video, nada na frente. Para no primeiro que nao for assim.
typedef struct {const u8 *q; VDPSprite *s; const u16 *vt; const u8 *perto; struct Peca9 *p; const u16 *lin; s16 x, y; u16 base, at, pri, n, livre, elo, agora, np, velha;} Corre9;
static const u16 mistura[16] = {0, 33, 80, 113, 130, 163, 210, 243, 260, 293, 340, 373, 390, 423, 470, 503};      // em que lugar de 'perto' procurar cada desenho, por classe de cor: dois desenhos do mesmo personagem nao podem disputar o mesmo lugar
void corre_pecas(Corre9 *c);
__asm__(".globl corre_pecas\ncorre_pecas:\n movem.l %d2-%d7/%a2-%a6,-(%sp)\n move.l 48(%sp),%a6\n movem.l (%a6),%a0-%a5\n movem.w 24(%a6),%d2-%d5\n"
"1: move.b (%a0),%d0\n ext.w %d0\n add.w %d2,%d0\n move.w %d0,%d7\n sub.w #113,%d7\n cmp.w #270,%d7\n bhi 7f\n"
" move.b 1(%a0),%d6\n ext.w %d6\n add.w %d3,%d6\n move.w %d6,%d7\n sub.w #113,%d7\n cmp.w #238,%d7\n bhi 7f\n"
" tst.w 36(%a6)\n beq 9f\n move.w %d6,(%a1)\n move.w %d0,6(%a1)\n"
" move.b 3(%a0),%d6\n lsl.w #8,%d6\n move.b 2(%a0),%d6\n add.w %d4,%d6\n or.w %d5,%d6\n"
" move.w %d6,%d0\n and.w #0x3000,%d0\n cmp.w 32(%a6),%d0\n bne 9f\n"
" move.w %d6,%d0\n lsr.w #8,%d0\n lsr.w #1,%d0\n and.w #7,%d0\n move.w %d6,%d7\n and.w #0x0980,%d7\n cmp.w #0x0900,%d7\n bne 2f\n cmp.w #7,%d0\n beq 2f\n addq.w #4,%d0\n"
"2: move.w 44(%a6),%d7\n btst %d0,%d7\n bne 9f\n move.w %d6,%d7\n and.w #511,%d7\n add.w %d7,%d7\n move.w (%a2,%d7.w),%d1\n swap %d1\n add.w #34,%d7\n and.w #1023,%d7\n move.w (%a2,%d7.w),%d1\n lsl.w #4,%d1\n or.w %d0,%d1\n"
" add.w %d0,%d0\n move.w 8f(%pc,%d0.w),%d0\n move.w %d6,%d7\n eor.w %d0,%d7\n and.w #511,%d7\n move.b (%a3,%d7.w),%d7\n and.w #255,%d7\n cmp.w 42(%a6),%d7\n bcc 9f\n"
" lsl.w #3,%d7\n cmp.l (%a4,%d7.w),%d1\n bne 9f\n lea (%a4,%d7.w),%a4\n move.w 40(%a6),4(%a4)\n"
" lsr.w #3,%d6\n and.w #0x1800,%d6\n or.w 6(%a4),%d6\n move.l 16(%a6),%a4\n rol.w #5,%d0\n and.w #30,%d0\n or.w (%a5,%d0.w),%d6\n"
" addq.l #2,%a1\n move.w 38(%a6),(%a1)+\n addq.w #1,38(%a6)\n move.w %d6,(%a1)+\n addq.l #2,%a1\n subq.w #1,36(%a6)\n"
"7: addq.l #4,%a0\n subq.w #1,34(%a6)\n bne 1b\n"
"9: movem.l %a0-%a1,(%a6)\n movem.l (%sp)+,%d2-%d7/%a2-%a6\n rts\n"
"8: .word 0,4129,8272,12401,16514,20643,24786,28915,33028,37157,41300,45429,49542,53671,57814,61943");
static void desenha_um(const MrDesenho *d)
{
    const u8 *q; u8 n; s16 x = d->x, y = d->y; const u16 at = (u16)(d->atr << 8) & 0x3E00, base = d->tile & 0x3FFF; const bool grande = (d->tile & 0x4000) != 0;
    if (d->atr & 0x80)
    {
        x -= W_(0x22); if (x < -0x300) x += 0x600; else if (x >= 0x300) x -= 0x600;
        y -= W_(0x28); if (y < -0x200) y += 0x400; else if (y >= 0x200) y -= 0x400;
    }
    if (x < -96 || x > 352 || y < -96 || y > 320) return;
    if ((d->quadro >> 16) == 0x7E)          // o nome do lugar
    {
        u16 w = obra ? obra_larg : B_(0x234); u8 i;
        for (i = 0; i < 3 && w; i++, x += 32, w = w > 32 ? w - 32 : 0) if (x > -32 && x < 256) CADEIA(0, x, y - 46, SPRITE_SIZE(4, 2), TILE_ATTR_FULL(PAL3, 1, 0, 0, T_NOME + (i << 3)))
        return;
    }
    if (rec_on == 3 && x < (s16)V->meio[0][y < 0 ? 0 : y > 223 ? 223 : y]) return;                 // quem o preto ja cobriu some
    base_ = base; at_ = at; atr_ = d->atr; gr_ = grande; atras_ = FALSE;
    if ((at >> 12 & 3) != 3) { if (n_tr < 8) { tr_x[n_tr] = x; tr_y[n_tr++] = y; } }
    else { u8 i; for (i = 0; i < n_tr; i++) if ((u16)(tr_x[i] - x + 32) < 64 && (u16)(tr_y[i] - y + 48) < 96) { atras_ = TRUE; break; } }
    if (V->buf_pacote == 14 && d->quadro == 0xC3FE49) { mascara = y - 80 < 0 ? 0 : y - 80; return; }      // o SNES esconde o corpo com desenhos atras do fundo; aqui, com a mascara de sprites
    if (mr_qual == 6 && (d->quadro == 0xC3EF89 || d->quadro == 0xC3F269)) p3_quer = (at >> 9 & 7) + 1;
    if (d->quadro == 0xC3F29B) { chao_x = x; chao_y = y; return; }      // a explosao: o SNES poe um desenho atras do fundo que tapa a brasa que ja caiu no chao; aqui a brasa que entrou nele nao e desenhada
    if (chao_y != -999 && (u16)(y - 8 - chao_y) < 32 && (u16)(x + 40 - chao_x) < 80 && (d->quadro >> 16) == 0xC3) { const u8 *const z = c3_animas - 0xE000 + (u16)d->quadro; if (*z == 1) return; }
    q = (d->quadro >> 16) == 0xC3 ? c3_animas - 0xE000 + (u16)d->quadro : c2_roteiros - 0x2E00 + (u16)d->quadro;
    if (atras_ && *q > 5 && n_tr < 8) { tr_x[n_tr] = x; tr_y[n_tr++] = y - 16; }      // quem vem depois de um grande que ficou atras fica atras dele tambem (12000 a.C.: a sombra do monte tem a origem ate 51 linhas acima da dele)
    {
        const s16 folga = grande ? -32 : -16;
        if (!grande)
        {
            Tela9 *const T = V; const u16 *const vt = T->vt; const bool tampa = (d->atr & 0x80) != 0; const u16 agora = agora_; VDPSprite *s_ = &vdpSpriteCache[n_spr];
            Corre9 C; bool pronto = FALSE; const bool corta = chao_y != -999 && d->quadro == 0xC3F269; const s16 corta_y = chao_y - 8;
            for (n = *q++; n; n--, q += 4)
            {
                s16 px, py; u16 w, tt, a, b, k, r; u8 v, c;
                if (n >= 3 && n_spr < 62 && !corta)
                {
                    const u16 pri = ((q[3] << 8) + base | at) & 0x3000; const u8 frente = pri == 0x3000 && !atras_;
                    {
                        const u8 de = n_spr, c = frente ? 0 : 2; u8 ate;
                        if (!pronto) { pronto = TRUE; C.vt = vt; C.perto = T->perto; C.p = T->p; C.lin = T->linha_at; C.x = x + 128; C.y = y + 128; C.base = base; C.at = at; C.agora = agora; C.np = n_pecas; }
                        C.velha = classe_velha; C.q = q; C.s = &vdpSpriteCache[de]; C.pri = pri; C.n = n; C.livre = 62 - de; C.elo = SPRITE_SIZE(2, 2) << 8 | (de + 1);
                        corre_pecas(&C); ate = (u8)C.elo - 1;
                        if (ate != de) { if (c_cab[c] == 0xFF) c_cab[c] = de; else vdpSpriteCache[c_fim[c]].link = de; c_fim[c] = ate - 1; n_spr = ate; if (tampa && pri != 0x3000) cobre_lote(&vdpSpriteCache[de], ate - de); s_ = &vdpSpriteCache[n_spr]; }
                        q = C.q; n = C.n; if (!n) break;
                    }
                }
                px = (s8)q[0]; py = (s8)q[1];
                px += x; if ((u16)(px + 15) >= 271) continue;
                py += y; if ((u16)(py + 15) >= 239) continue;
                if (n_spr >= 62) { mundo_faltou++; return; }
                w = q[3] << 8 | q[2]; w = (u16)(w + base) | at; tt = w & 0x1FF; r = w >> 9 & 7; if (r >= 4 && r < 7 && tt >= 256 && tt < 384) r += 4;
                if (classe_velha && classe_velha >> r & 1) classe(r);
                a = vt[tt]; b = vt[(tt + 17) & 511]; k = tt ^ mistura[r]; v = T->perto[k];
                if (v < n_pecas && T->p[v].chave == ((u32)a << 16 | (u16)(b << 4 | r))) T->p[v].uso = agora;
                else { v = peca(tt, r); if (v == 0xFF) continue; T->perto[k] = v; }
                c = 0; if ((w & 0x3000) != 0x3000 || atras_) { c = 2; if (tampa && (w & 0x3000) != 0x3000) { cobre(px, py); if (n_spr >= 62) { mundo_faltou++; return; } s_ = &vdpSpriteCache[n_spr]; } }
                if (corta && py + 16 > corta_y)          // so a metade de cima aparece
                {
                    if (py + 8 > corta_y || w & 0x8000 || n_spr > 60) continue;
                    s_->y = py + 128; s_->size = SPRITE_SIZE(1, 1); s_->attribut = ((w >> 3 & 0x1800) | T->linha_at[r] | T->p[v].lugar) + (w & 0x4000 ? 2 : 0); s_->x = px + 128; s_->link = n_spr + 1; s_++;
                    if (c_cab[c] == 0xFF) c_cab[c] = n_spr; else vdpSpriteCache[c_fim[c]].link = n_spr; c_fim[c] = n_spr++;
                    s_->y = py + 128; s_->size = SPRITE_SIZE(1, 1); s_->attribut = ((w >> 3 & 0x1800) | T->linha_at[r] | T->p[v].lugar) + (w & 0x4000 ? 0 : 2); s_->x = px + 136; s_++;
                    vdpSpriteCache[c_fim[c]].link = n_spr; c_fim[c] = n_spr++; continue;
                }
                s_->y = py + 128; s_->size = SPRITE_SIZE(2, 2); s_->attribut = (w >> 3 & 0x1800) | T->linha_at[r] | T->p[v].lugar; s_->x = px + 128; s_++;
                { const u8 e = n_spr; if (c_cab[c] == 0xFF) c_cab[c] = e; else vdpSpriteCache[c_fim[c]].link = e; c_fim[c] = e; n_spr = e + 1; }
            }
            return;
        }
        for (n = *q++; n; n--, q += 4) { const s16 px = x + (s8)q[0], py = y + (s8)q[1]; if (px > folga && px < 256 && py > folga && py < 224) parte(q, px, py); }
    }
}
static void nuvens(void)                    // o pedaco de cada nuvem que clareia a terra (e devolve a luz a nuvem desenhada sobre o mar)
{
    const Nuvem9 *v = I->nuvem; const u16 h = W_(0x24) - 31, k = W_(0x2A) + 1 - 31; u16 i = I->n_nuvem; const u8 de = n_spr; VDPSprite *s_ = &vdpSpriteCache[de]; u8 livre = 62 - de;
    if (n_spr >= 62 || brilho < 9) return;      // na tela escura o realce do Mega vira cinza: as nuvens saem antes
    do                                      // x e y ja com 31 de folga: quem passa do lado de fora sai na primeira conta
    {
        const u16 x = (v->x - h) & 511; u16 y;
        if (x < 287 && (y = (v->y - k) & 255) < 255)
        {
            s_->y = y + 128 - 31; s_->size = SPRITE_SIZE(v->larg, v->alt); s_->link = ++n_spr; s_->attribut = TILE_ATTR_FULL(PAL3, 1, 0, 0, T_REALCE + v->tile); s_->x = x + 128 - 31; s_++;
            if (!--livre) break;
        }
        v++;
    } while (--i);
    if (n_spr != de) { c_cab[3] = de; c_fim[3] = n_spr - 1; }
}
// ------------------------------------------------------------------ recorte
#define T_REC   1744                        // os desenhos 20 a 31 emprestam o lugar: 1 cheio e 47 de beira
static u8 rec_vivo[2], rec_xor, rec_ops;     // rec_ops: nos ultimos passos das regras, um bit por passo, se o SNES mostrou so o anel
#define ANOTA_OP rec_ops = rec_ops << 1 | ((B_(0x4A) & 6) == 6 && (B_(0x40) & 12) == 8);
 static u16 rec_cor, cor62, cor63; static u32 rec_linhas; static s16 rec_x; static bool rec_mudou;
static const u32 DIR_[9] = {0, 0xF, 0xFF, 0xFFF, 0xFFFF, 0xFFFFF, 0xFFFFFF, 0xFFFFFFF, 0xFFFFFFFF};
static u8 largura_na(const MrJanela *J, const u8 *meio, s16 d)      // meia largura do recorte na linha d a contar do centro; 0 = nada
{
    const u8 r = J->r; s16 k;
    if (J->tipo == 3) { if (d >= 0 && d < (s16)J->h) return r ? r : 1; if (!r) return 0; k = d < 0 ? -1 - d : d - J->h; }
    else if (d < 0) { k = -1 - d; if (J->tipo == 2) k += k + 1; }
    else { k = d; if (J->tipo != 1) k += k + 1; }
    if (k > r || k > 127) return 0;
    return meio[k] ? meio[k] : 1;
}
static void limpa_a(void) { VDP_fillTileMap(VDP_BG_A, T_TERRA, 0, 64 * 32); }
// C2:7652: a nevoa de 600 anda com a camera, desce 1 ponto a cada 4 quadros e cada linha ondula. Aqui os desenhos dela e que andam: 128 x 64 pontos, uma fila de celulas por quadro.
// Duas copias: cheia (grama, mar) e em riscos de uma linha (onde ha desenho miudo para nao tapar)
static void nevoa_fila(u8 f, u32 *d)
{
    const u16 kk = (V->onda + ((mr_a916 - 0xA925) << 3)) >> 2, vx = W_(0x24) - W_(0x22), vy = W_(0x28); u16 l;
    f <<= 3;
    for (l = f; l < f + 8; l++, d++)
    {
        const u16 s = vx + nevoa_onda[(kk + ((l - vy) << 2)) & 255]; const u8 *o = nevoa_fio + ((s & 7) << 10) + (((l - vy + W_(0x2A)) & 63) << 4), *q = o + (s >> 3 & 15); u16 n = 15 - (s >> 3 & 15), c = 2; u32 *e = d;
        // 16 celulas de lado, em duas partes porque o fio da a volta; a copia em riscos so tem as linhas impares (as pares ficam em zero desde poe_c3)
        #define FIO_(b) asm volatile("1: moveq #0,%%d0\n move.b (%0)+,%%d0\n add.w %%d0,%%d0\n add.w %%d0,%%d0\n move.l (%3,%%d0.w),%%d1\n move.l %%d1,(%1)\n" b " lea 32(%1),%1\n dbra %2,1b" : "+a"(q), "+a"(e), "+d"(n) : "a"(nevoa_8) : "d0", "d1", "cc", "memory");
        do { if (l & 1) FIO_(" move.l %%d1,512(%1)\n") else FIO_("") n = 14 - (15 - (s >> 3 & 15)); q = o; } while (--c && (s >> 3 & 15));
    }
}
static inline u16 tempo_(void) { const u16 v = GET_VCOUNTER; return v >= 224 ? v - 224 : v + 38; }      // linhas de TV desde o comeco deste quadro
#define TEMPO_ tempo_()
static void nevoa_anda(void)
{
    const u8 f = V->nev_vez++ & 7; nevoa_fila(f, (u32 *)V->rolagem);
    DMA_queueDma(DMA_VRAM, V->rolagem, (T_C3 + (f << 4)) << 5, 256, 2); DMA_queueDma(DMA_VRAM, V->rolagem + 256, (T_C3 + 128 + (f << 4)) << 5, 256, 2);
}
static void poe_c3(void)
{
    if (NEVOA)
    {
        u16 d[128]; u8 j; jan_x[1] = jan_x[0]; jan_y[1] = jan_y[0];
        for (j = 0; j < 7; j++) V->nev_cod[j] = T_C3 + (j & 4 ? 128 : 0) + ((j & 3) << 13);
        memset(V->rolagem, 0, 1024); for (j = 0; j < 8; j++) { nevoa_fila(j, (u32 *)V->rolagem); DMA_doDma(DMA_VRAM, V->rolagem, (T_C3 + (j << 4)) << 5, 256, 2); DMA_doDma(DMA_VRAM, V->rolagem + 256, (T_C3 + 128 + (j << 4)) << 5, 256, 2); }
        for (j = 0; j < 16; j++) { monta_linha(1, jan_y[0] + j, d); DMA_doDma(DMA_VRAM, d, VDP_BG_A + (((jan_y[0] + j) & 15) << 8), 128, 2); }
        return;
    }
    const u16 *m = I->c3_mapa; u16 d[64], l = (I->banco & 3) << 13, i, k;
    for (i = 0; i < 32; i++) { for (k = 0; k < 64; k++) { const u16 w = *m++; d[k] = w & 0x7FF ? (w & 0x1800) | l | ((w & 0x7FF) + T_C3) : T_TERRA; } DMA_doDma(DMA_VRAM, d, VDP_BG_A + (i << 7), 64, 2); }
}
static u8 vivos(void)
{
    u8 j, on = 0; const bool nada = !(B_(0x46) & 0x40) && !(B_(0x47) | B_(0x48) | B_(0x49)) && !(B_(0x43) & 3 && B_(0x38) & 0x88);      // somar zero nao muda nada
    for (j = 0; j < 2; j++)
    {
        const MrJanela *const J = &mr_jan[j];
        if (nada) rec_vivo[j] = 0; else if (B_(0x4A) & 2 << j && J->tipo && (((B_(0x3A) & 0x20 << (j << 1)) && (B_(0x45) & 0x30) == 0x10) || (j && B_(0x43) && B_(0x38) & 0x88))) rec_vivo[j] = 3; else if (rec_vivo[j]) rec_vivo[j]--;
        if (rec_vivo[j] && J->tipo && (J->r || J->tipo == 3)) on |= 1 << j;
    }
    return on;
}
static u32 rec_q;
static u16 chao_medio(void)                 // a cor media do chao em volta do centro do recorte (16 celulas de 8, 8 pontos de cada)
{
    const MrJanela *const J = &mr_jan[mr_jan[1].tipo && B_(0x4A) & 4 ? 1 : 0]; const s16 p = J->r >> 1; u16 r = 0, g = 0, b = 0, n = 0; u8 k, i;
    for (k = 0; k < 16; k++)
    {
        const s16 X = J->x + (s16)W_(0x22) + ((k & 3) * p) - p, Y = J->y + (s16)W_(0x28) + 1 + ((k >> 2) * p) - p; const u16 w = (I->blocos + mulu(bloco(volta96(X >> 4), (Y >> 4) & 63), I->passo))[(X >> 3 & 1) | (Y >> 2 & 2)];
        const u8 l = (w >> 13 & 3) * 15; u8 t[8];
        if (l > 30) continue;
        SYS_disableInts(); VDP_setAutoInc(4); *(vu32 *)0xC00004 = VDP_READ_VRAM_ADDR(((u32)(T_TERRA + (w & 0x7FF)) << 5) + (k & 2)); for (i = 0; i < 8; i++) { const u16 v = *(vu16 *)0xC00000; t[i] = k & 1 ? v : v >> 8; } VDP_setAutoInc(2); SYS_enableInts();      // na ROM os desenhos estao apertados: le do video
        for (i = 0; i < 8; i++) { const u8 c = t[i] >> 4; if (c) { const u16 v = *V->fonte[l + c - 1]; r += v & 31; g += v >> 5 & 31; b += v >> 10 & 31; n++; } }
    }
    return n ? divu(b, n) << 10 | divu(g, n) << 5 | divu(r, n) : 0;
}
static u16 cor_recorte(void)                // a cor do lado de dentro: o chao medio com a cor fixa por cima
{
    u16 c; const u32 q = (u32)(B_(0x46) & 0xC0) << 16 | (u32)(B_(0x48) & 31) << 10 | (B_(0x49) & 31) << 5 | (B_(0x47) & 31);
    if (B_(0x43) & 3 && B_(0x38) & 0x88) c = W_(0x920);
    else c = chao_medio();
    return misto(c, q);
}
static void malha(void)                     // C2:7B20 em 2300: a malha de 32 em 32 pontos por cima do mapa
{
    u16 *m = V->rec[0]; u32 *q = V->leva; u8 i, x, y;
    if (rec_on) return;
    rec_on = 2; cor62 = paleta[62]; cor63 = paleta[63]; paleta[63] = 0x04E4; rec_mudou = TRUE; rec_x = 0; limpa_a();
    for (i = 0; i < 8; i++) { q[i] = 0xF; q[8 + i] = i == 6 ? 0xFFFFFFFF : 0; q[16 + i] = i == 6 ? 0xFFFFFFFF : 0xF; }
    DMA_doDma(DMA_VRAM, q, T_REC << 5, 48, 2);
    for (y = 0; y < 28; y++) for (x = 0; x < 32; x++) { const u8 k = ((x & 3) == 3) | ((y & 3) == 3) << 1; *m++ = k ? TILE_ATTR_FULL(PAL3, 0, 0, 0, T_REC - 1 + k) : T_TERRA;      /* na mesma sombra do chao */ }
    for (y = 0; y < 28; y++) DMA_doDma(DMA_VRAM, V->rec[y], VDP_BG_A + (y << 7), 32, 2);
}
static void nave4(void)                     // 12000: a nave no fundo do mar. O SNES soma a camada 1 no mar; aqui ela vai no plano A, com as cores dela ja somadas a cor do mar
{
    u8 i, x, y;
    if (rec_on != 4)
    {
        const u16 *w;
        if (rec_on) { paleta[62] = cor62; paleta[63] = cor63; }
        cor62 = paleta[62]; cor63 = paleta[63]; rec_on = 4; rec_x = 0; limpa_a(); w = nave4_mapa;
        DMA_doDma(DMA_VRAM, (void *)nave4_tiles, T_REC << 5, NAVE4_TILES << 4, 2);
        for (y = 0; y < 12; y++) { u16 *const m = V->rec[y]; for (x = 0; x < 16; x++, w++) m[x] = (*w & 0x7FF) ? TILE_ATTR_FULL(PAL3, 0, 0, 0, T_REC) + *w : T_TERRA; }
        for (y = 0; y < 12; y++) DMA_doDma(DMA_VRAM, V->rec[y], VDP_BG_A + (((38 + y) & 31) << 7) + ((82 & 63) << 1), 16, 2);
    }
    for (i = 1; i < 16; i++)
    {
        const u16 a = W_(0x9C0 + (i << 1)), b = 0x1064; u16 r = (a & 31) + (b & 31), g = (a >> 5 & 31) + (b >> 5 & 31), z = (a >> 10 & 31) + (b >> 10); if (r > 31) r = 31; if (g > 31) g = 31; if (z > 31) z = 31;
        { const u16 c = cor_md(z << 10 | g << 5 | r, 1); if (paleta[48 + i] != c) { paleta[48 + i] = c; rec_mudou = TRUE; } }
    }
}
#define COL7 29
static u16 rec_y;
static void malha7(void)                    // 1999: a malha do visor. Cada celula leva a mesma prioridade da celula do chao que esta debaixo, senao o mar clareava ou a linha sumia
{
    const s16 X0 = VX_(0), Y0 = VY_(0) + 1; const u8 cx = X0 & 7, cy = Y0 & 7, lx = (COL7 + cx) & 7, ly = (28 + cy) & 7; u32 *const q = V->leva, v = 0xFUL << ((7 - lx) << 2); u16 m[33]; u8 i, x, y;
    if (rec_on) return;
    rec_on = 2; cor62 = paleta[62]; cor63 = paleta[63]; rec_x = -cx; rec_y = cy; limpa_a();
    for (i = 0; i < 8; i++) { q[i] = v; q[8 + i] = i == ly ? 0xFFFFFFFF : 0; q[16 + i] = i == ly ? 0xFFFFFFFF : v; }
    DMA_doDma(DMA_VRAM, q, T_REC << 5, 48, 2);
    for (y = 0; y < 29; y++)
    {
        const s16 Y = (Y0 & ~7) + (y << 3); const u8 b = (y & 3) == ((28 + cy) >> 3 & 3) ? 2 : 0;
        for (x = 0; x < 33; x++)
        {
            const s16 X = (X0 & ~7) + (x << 3); const u8 k = b | ((x & 3) == ((COL7 + cx) >> 3 & 3)); m[x] = T_TERRA;
            if (k) { const u16 w = (I->blocos + mulu(bloco(volta96(X >> 4), (Y >> 4) & 63), I->passo))[(X >> 3 & 1) | (Y >> 2 & 2)]; m[x] = (w & 0x8000) | TILE_ATTR_FULL(PAL3, 0, 0, 0, T_REC - 1 + k); }
        }
        DMA_doDma(DMA_VRAM, m, VDP_BG_A + (y << 7), 33, 2);
    }
}
// rec_ass: linha de celulas que so tem celula cheia: quantas
static void mundo_cortina(void)                   // C6:E241: o preto entra pela esquerda com a beira rasgada (portal). Metade do plano A e preta e cada linha rola ate a beira dela
{
    static u8 era; u8 *const b = V->meio[0], y; u16 i, *m = V->rec[0];
    if (rec_on != 3)
    {
        if (!rec_on) { cor62 = paleta[62]; cor63 = paleta[63]; }
        rec_on = 3; paleta[63] = 0; rec_mudou = TRUE; era = 0; limpa_a(); memset(b, 0, 224); memset(V->leva, 0xFF, 32); DMA_doDma(DMA_VRAM, V->leva, T_REC << 5, 16, 2);
        for (i = 0; i < 32; i++) m[i] = TILE_ATTR_FULL(PAL3, 1, 0, 0, T_REC);
        for (y = 0; y < 28; y++) DMA_doDma(DMA_VRAM, m, VDP_BG_A + (y << 7) + 64, 32, 2);
        VDP_setScrollingMode(HSCROLL_LINE, VSCROLL_PLANE);
    }
    for (; era != mr_ef.cortina; era++)
        for (i = 0; i < 224;) { const u16 a = random(); u8 n = 3 + (a & 31), d = 8 + (a >> 8 & 3); for (; n && i < 224; n--, i++) b[i] = b[i] > 255 - d ? 255 : b[i] + d; }
    if (V->p[20].chave != 0xFFFFFFFF) tira_peca(20);
    V->p[20].uso = agora_ + 1;
}
static u8 *sobe(u8 *L, s16 l, s16 passo, u8 r, u8 dobro)      // escreve as larguras a partir da linha l, para cima ou para baixo, uma por linha (dobro: forma achatada, uma sim, uma nao)
{
    const u8 *m = mr_meio + dobro; s16 n = dobro ? (r + 1) >> 1 : r + 1; const u8 pulo = 1 + dobro;
    if (passo < 0) { if (l > 223) { const s16 f = l - 223; l = 223; n -= f; m += f << dobro; } if (n > l + 1) n = l + 1; }
    else { if (l < 0) { n += l; m += -l << dobro; l = 0; } if (n > 224 - l) n = 224 - l; }
    if (n > 0) { u8 *p = L + l; do { const u8 w = *m; m += pulo; *p = w ? w : 1; p += passo; } while (--n); }
    return L;
}
// 600 d.C.: o chao e de sombra, e uma celula da frente no plano A acendia o chao inteiro em volta da beira. A beira vai no plano de tras (fica o chao como e) e, por cima, em sprites
// da frente com a cor 14 da linha 0 (a da nevoa, que nao aparece enquanto o recorte esta na tela; a 14 e a 15 da linha 3 sao sombra e luz em sprite)
static u8 beira_n, chuvisco; static bool troca_cor;
#define BEIRA ((VDPSprite *)V->rolagem)        // o lugar dos desenhos da nevoa, parada enquanto o recorte esta na tela (poe_c3 limpa)
static void beira_poe(u8 col, u8 y, u16 a, u16 pal)
{
    const s16 X = (col << 3) + rec_x; VDPSprite *const e = &BEIRA[beira_n]; if (beira_n >= 60 || X <= -8 || X > 255) return;
    beira_n++; e->y = (y << 3) + 128; e->size = 0; e->attribut = (a & 0x1FFF) | 0x8000 | pal; e->x = X + 128;
}
static void recorte_simples(const MrJanela *J)      // uma forma so, cheia (o caso comum): monta as larguras de uma vez e so mexe no que mudou
{
    const u32 TINTA = NEVOA ? 0xEEEEEEEE : 0xFFFFFFFF; u8 L[232], *p = L, y, n = 1; const u8 r = J->r > 127 ? 127 : J->r, t = J->tipo; const s16 cy = J->y; s16 k; u32 linhas = 0, *q = V->leva + ((LEVA - 12) << 5), a0 = 0, a1 = 0; u8 antes = 0xFF, ext[28][2];
    leva_max = LEVA - 12; mr_circulo(J->r); memset(L, 0, 224); rec_x = J->x - 256; memset(q, 0xFF, 32); q += 8;
    if (t != 3 || r) { sobe(L, cy - 1, -1, r, t == 2); sobe(L, t == 3 ? cy + (s16)J->h : cy, 1, r, t == 2 || t == 4); }
    if (t == 3) for (k = cy < 0 ? 0 : cy; k < cy + (s16)J->h && k < 224; k++) L[k] = r ? r : 1;
    for (y = 0; y < 28; y++, p += 8)
    {
        u16 *const m = V->rec[y]; u32 *g = (u32 *)m; const u32 b0 = *(u32 *)p, b1 = *(u32 *)(p + 4), CHEIO_ = (u32)TILE_ATTR_FULL(PAL3, 1, 0, 0, T_REC) << 16 | TILE_ATTR_FULL(PAL3, 1, 0, 0, T_REC), VAGO_ = (u32)T_TERRA << 16 | T_TERRA; u8 i, c, ma, mi, cheio, fim;
        if (!(b0 | b1)) { if (rec_linhas >> y & 1) { for (c = 4; c; c--) { *g++ = VAGO_; *g++ = VAGO_; *g++ = VAGO_; *g++ = VAGO_; } DMA_queueDma(DMA_VRAM, m, VDP_BG_A + (y << 7) + 32, 32, 2); } antes = 0xFF; rec_ass[y] = 0xFF; continue; }
        linhas |= 1UL << y;
        if (antes != 0xFF && b0 == a0 && b1 == a1)
        {
            ext[y][0] = ext[antes][0]; ext[y][1] = ext[antes][1];
            if (rec_ass[antes] != 0xFF && rec_ass[antes] == rec_ass[y] && rec_linhas >> y & 1) continue;
            rec_ass[y] = rec_ass[antes]; memcpy(m, V->rec[antes], 64);
        }
        else
        {
            a0 = b0; a1 = b1; antes = y;
            for (i = ma = 0, mi = 255; i < 8; i++) { const u8 w = p[i]; if (w > ma) ma = w; if (w < mi) mi = w; }
            cheio = mi >> 3; fim = (ma + 7) >> 3; if (fim > 16) fim = 16; if (cheio > fim) cheio = fim;
            if (n + fim - cheio > 48) cheio = fim;                                                  // nao cabe mais beirada: fica cheio
            ext[y][0] = cheio; ext[y][1] = fim;
            if (cheio == fim) { if (rec_ass[y] == cheio && rec_linhas >> y & 1) continue; rec_ass[y] = cheio; } else rec_ass[y] = 0xFF;
            for (c = 4; c; c--) { *g++ = VAGO_; *g++ = VAGO_; *g++ = VAGO_; *g++ = VAGO_; }
            { u16 *h = m + 16 - cheio; for (c = cheio; c; c--) { *(u32 *)h = CHEIO_; h += 2; } }
            if (cheio != fim)
            {
                const u8 x0 = cheio << 3, nc = fim - cheio; u32 *z = q; u16 a = TILE_ATTR_FULL(PAL3, !NEVOA, 0, 0, T_REC + n), *e = m + 15 - cheio, *d = m + 16 + cheio;
                for (c = nc; c; c--) { *z++ = 0; *z++ = 0; *z++ = 0; *z++ = 0; *z++ = 0; *z++ = 0; *z++ = 0; *z++ = 0; *e-- = a; *d++ = a++ | TILE_ATTR_HFLIP_MASK; }
                for (i = 0; i < 8; i++) { s16 u = p[i] - x0; z = q + i; while (u >= 8) { *z = TINTA; z += 8; u -= 8; } if (u > 0) *z = DIR_[u] & TINTA; }
                q += nc << 3; n += nc;
            }
        }
        DMA_queueDma(DMA_VRAM, m, VDP_BG_A + (y << 7) + 32, 32, 2);
    }
    rec_linhas = linhas;
    if (NEVOA) { u8 c; beira_n = 0; for (y = 0; y < 28; y++) if (linhas >> y & 1) for (c = ext[y][0]; c < ext[y][1]; c++) { beira_poe(31 - c, y, V->rec[y][15 - c], 0); beira_poe(32 + c, y, V->rec[y][16 + c], 0); } }
    DMA_queueDma(DMA_VRAM, V->leva + ((LEVA - 12) << 5), T_REC << 5, n << 4, 2);
}
static u8 raio_n, raio_cor[2]; static u32 raio_era[2];
static void raio_linhas(const MrJanela *J, s16 de, u16 at_cheio, u32 *q)      // 32 linhas do raio a partir da linha 'de' da tela, 16 pontos de largura (duas colunas de 4 celulas)
{
    u8 i; const u32 A = (at_cheio >> 4 & 15) * 0x11111111UL, B = (at_cheio & 15) * 0x11111111UL;
    for (i = 0; i < 32; i++, q++)
    {
        u8 u = largura_na(J, mr_meio, de + i - J->y); u32 c = A, d;
        if (mr_ef.grade == 2 && u) { const s16 z = de + i - mr_ef.grade_em; if (z >= 40) u = 0; else if (z >= 12) c = B; }
        if (u > 8) u = 8; d = DIR_[u]; q[0] = c & (u ? 0xFFFFFFFFUL >> ((8 - u) << 2) : 0); q[32] = c & (u ? 0xFFFFFFFFUL << ((8 - u) << 2) : 0); (void)d;
    }
}
static void raios(void)                     // ceu de 12000: o plano A e chao, entao o raio vai por sprites, com a cor mais perto que as paletas tem
{
    const u8 on = vivos(); u8 j, i;
    if (!on) { if (raio_n) { raio_n = 0; leva_max = LEVA; } return; }
    for (i = 20; i < 32; i++) { if (V->p[i].chave != 0xFFFFFFFF) tira_peca(i); V->p[i].uso = agora_ + 1; }
    if (!raio_n || rec_q != *(u32 *)&W_(0x48))
    {
        const u16 c = cor_recorte(); u8 l, m; u32 menor = 0xFFFFFFFF; rec_q = *(u32 *)&W_(0x48); raio_n = 1; raio_era[0] = raio_era[1] = 0;
        for (m = 0; m < 2; m++)
        {
            const s16 k = m ? 1 : 0, R = (c & 31) << 3 >> k, G = (c >> 5 & 31) << 3 >> k, Bl = (c >> 10 & 31) << 3 >> k; menor = 0xFFFFFFFF;
            for (l = m ? raio_cor[0] >> 4 : 0; l < (m ? (raio_cor[0] >> 4) + 1 : 4); l++) for (i = 1; i < (l == 3 ? 14 : 16); i++)
            {
                const u16 q = paleta[(l << 4) + i]; const s16 r = NIVEL9[q & 14] - R, g = NIVEL9[q >> 4 & 14] - G, b = NIVEL9[q >> 8 & 14] - Bl; const u32 E = (u32)muls(r, r) + 2 * (u32)muls(g, g) + (u32)muls(b, b);
                if (E < menor) { menor = E; raio_cor[m] = l << 4 | i; }
            }
        }
    }
    leva_max = LEVA - 12;
    for (j = 0; j < 2; j++) if (on >> j & 1 && mr_jan[j].tipo == 3)
    {
        const MrJanela *const J = &mr_jan[j]; const u16 t = T_REC + j * 24, a = TILE_ATTR_FULL(raio_cor[0] >> 4, 1, 0, 0, t); const s16 X = J->x - 8, topo = J->y - J->r; s16 fim = J->y + (s16)J->h + J->r, y; const u32 era = (u32)J->r << 24 | (u32)(fim - topo < 32 ? fim - topo : 32) << 16 | (mr_ef.grade == 2 ? mr_ef.grade_em : 1);
        if (mr_ef.grade == 2 && fim > (s16)mr_ef.grade_em + 40) fim = mr_ef.grade_em + 40;
        if (raio_era[j] != era)
        {
            u32 *const q = V->leva + ((LEVA - 12) << 5) + j * 192; raio_era[j] = era; mr_circulo(J->r);
            raio_linhas(J, topo, raio_cor[0] << 4 | (raio_cor[1] & 15), q); raio_linhas(J, topo + 32 < fim - 64 ? topo + 32 : J->y, raio_cor[0] << 4 | (raio_cor[1] & 15), q + 64); raio_linhas(J, fim - 32, raio_cor[0] << 4 | (raio_cor[1] & 15), q + 128);
            if (fim - topo >= 32) { u8 k; const u32 c = (raio_cor[0] & 15) * 0x11111111UL, u = J->r ? J->r : 1; for (k = 0; k < 32; k++) { q[64 + k] = c & 0xFFFFFFFFUL >> ((8 - u) << 2); q[96 + k] = c & 0xFFFFFFFFUL << ((8 - u) << 2); } }
            DMA_queueDma(DMA_VRAM, q, t << 5, 384, 2);
        }
        if (topo > -32 && topo < 224 && n_spr < 60) CADEIA(0, X, topo, SPRITE_SIZE(2, 4), a)
        for (y = topo + 32; y < fim - 32; y += 32) if (y > -32 && y < 224 && n_spr < 60) CADEIA(0, X, y, SPRITE_SIZE(2, 4), a + 8)
        if (fim - topo > 32 && fim > 0 && fim - 32 < 224 && n_spr < 60) CADEIA(0, X, fim - 32, SPRITE_SIZE(2, 4), a + 16)
    }
}
static u32 fatia(s8 u, u8 lado)             // 8 pontos de um lado do centro, com os u mais perto dele acesos
{
    if (u <= 0) return 0; if (u >= 8) return 0xFFFFFFFF;
    return lado ? 0xFFFFFFFFUL << ((8 - u) << 2) : 0xFFFFFFFFUL >> ((8 - u) << 2);
}
static void raio_plano(const MrJanela *J, const MrJanela *D)     // raio fino nos outros mapas: uma coluna so de celulas do plano A (duas, se for largo), para nao acender o chao do lado. D: o miolo, quando o SNES reveza um raio largo com um fino: por fora fica meia cor
{
    u16 *const m = V->rec[0]; u32 *q = V->leva + ((LEVA - 12) << 5); u8 y, i, n = 0, c; s16 lin; const u8 nc = J->r > 4 ? 2 : 1;
    leva_max = LEVA - 12; rec_x = J->x - 256 - (nc << 2); mr_circulo(J->r); memcpy(V->meio[0], mr_meio, 128); if (D) { mr_circulo(D->r); memcpy(V->meio[1], mr_meio, 128); }
    for (c = 0; c < nc; c++)
    {
        u16 *const mc = m + c * 28; const u32 *a = NULL; lin = 0;
        for (y = 0; y < 28; y++)
        {
            u32 algum = 0, dif = 0, b[8];
            for (i = 0; i < 8; i++, lin++)
            {
                u8 u = largura_na(J, V->meio[0], lin - J->y); u32 cor = 0xFFFFFFFF, p, f;
                if (mr_ef.grade == 2 && u) { const s16 z = lin - mr_ef.grade_em; if (z >= 40) u = 0; else if (z >= 12) cor = 0xEEEEEEEE; }
                if (nc == 1) { if (u > 4) u = 4; p = fatia(u + 4, 0) & fatia(u + 4, 1); } else p = fatia(u, c);
                f = p & cor;
                if (D) { const u8 w = largura_na(D, V->meio[1], lin - D->y); const u32 g = nc == 1 ? fatia((w > 4 ? 4 : w) + 4, 0) & fatia((w > 4 ? 4 : w) + 4, 1) : fatia(w, c); f = (g & cor) | (p & ~(w ? g : 0) & 0xEEEEEEEE); if (!w) f = p & 0xEEEEEEEE; }
                if (NEVOA) f = p & 0xEEEEEEEE;
                b[i] = f; algum |= f; dif |= a ? f ^ a[i] : 1;
            }
            if (!algum) { mc[y] = T_TERRA; a = NULL; }
            else if (a && !dif) mc[y] = mc[y - 1];
            else if (n < 48) { memcpy(q, b, 32); a = q; q += 8; mc[y] = TILE_ATTR_FULL(PAL3, !NEVOA, 0, 0, T_REC + n); n++; }
        }
    }
    rec_linhas = 0;
    for (c = 0; c < nc; c++) DMA_queueDma(DMA_VRAM, m + c * 28, VDP_BG_A + 64 + (c << 1), 28, 128);
    if (NEVOA) { beira_n = 0; for (c = 0; c < nc; c++) for (y = 0; y < 28; y++) if (m[c * 28 + y] != T_TERRA) beira_poe(32 + c, y, m[c * 28 + y], mr_ef.grade == 2 && (s16)(y << 3) - mr_ef.grade_em >= 12 ? 0x2000 : 0); }
    if (n) DMA_queueDma(DMA_VRAM, V->leva + ((LEVA - 12) << 5), T_REC << 5, n << 4, 2);
}
static void cortina12(void)                 // a mundo_cortina no ceu de 12000, onde o plano A e chao; la ela abre (Var22 = 2), da direita para a esquerda: o preto vai em sprites de 32 x 32, com a beira em degraus de 32 linhas
{
    static u8 era; static u16 tom; u8 *const b = V->meio[0]; u8 i; s16 x;
    if (raio_n != 9)
    {
        u16 menor = 0xFFFF, c; raio_n = 9; era = 0; memset(b, 255, 7);
        for (i = 1; i < 48; i++) { c = paleta[i]; c = (c & 14) + (c >> 4 & 14) + (c >> 8 & 14); if ((i & 15) && c < menor) { menor = c; tom = i; } }
        memset(V->leva + ((LEVA - 16) << 5), (tom & 15) * 17, 512); DMA_queueDma(DMA_VRAM, V->leva + ((LEVA - 16) << 5), T_REC << 5, 256, 2);
    }
    for (i = 20; i < 32; i++) { if (V->p[i].chave != 0xFFFFFFFF) tira_peca(i); V->p[i].uso = agora_ + 1; }
    for (; era != mr_ef.cortina; era++) for (i = 0; i < 7; i++) { const u8 d = 8 + (random() & 3); b[i] = b[i] < d ? 0 : b[i] - d; }
    for (i = 0; i < 7; i++) for (x = b[i] == 255 ? 224 : b[i] - 32; b[i] && x > -32 && n_spr < 60; x -= 32) CADEIA(0, x, i << 5, SPRITE_SIZE(4, 4), TILE_ATTR_FULL(tom >> 4, 1, 0, 0, T_REC))
}
static void recorte(void)
{
    static bool fino; const u8 on = I->passo == 12 ? 0 : vivos(), op = rec_ops & 1, op_antes = rec_ops >> 1 & 1; u8 j, n = 1, y; const MrJanela *const J0 = &mr_jan[on & 1 ? 0 : 1], *J1 = NULL;
    u32 linhas = 0; u32 *q = V->leva + ((LEVA - 12) << 5);
    const bool par = on && mr_jan[0].tipo == 3 && mr_jan[1].tipo == 3 && mr_jan[0].x == mr_jan[1].x, e_fino = par || (on != 3 && J0->tipo == 3 && J0->r <= 8);
    if (mr_ef.cortina && I->passo != 12) { mundo_cortina(); return; }
    if (mr_qual == 4 && (B_(0x42) & 1) && !(B_(0x41) & 1)) { for (y = 20; y < 32; y++) { if (V->p[y].chave != 0xFFFFFFFF) tira_peca(y); V->p[y].uso = agora_ + 1; } nave4(); return; }
    if (V->buf_pacote == 0x82 && mr_qual == 2) { malha(); V->malha = 1; }
    if (mr_qual == 7 && B_(0x45) == 2 && (B_(0x42) & 4))          // a mesma malha no visor de 1999, que some aos poucos
    {
        const u16 c = W_(0x942); const u16 g = c >> 5 & 31;
        if (g >= 4) { malha7(); V->malha = 1; { const u16 q = cor_md((min(31, (c >> 10) + 5)) << 10 | (g + 6) << 5 | 2, 1); if (paleta[63] != q) { paleta[63] = q; rec_mudou = TRUE; } } }
        else if (rec_on == 2) V->malha = 0;
    }
    if (V->malha) { if (V->p[20].chave != 0xFFFFFFFF) tira_peca(20); V->p[20].uso = agora_ + 1; return; }
    if (rec_on && on && fino != e_fino) { rec_on = 0; paleta[62] = cor62; paleta[63] = cor63; }      // mudou de feitio: comeca de novo
    fino = on && e_fino;
    if (!on) { if (rec_on) { rec_on = 0; if (beira_n) { beira_n = 0; V->vi[13] = V->vi[28] = 0xFFFF; troca_cor = TRUE; } leva_max = LEVA; paleta[62] = cor62; paleta[63] = cor63; rec_mudou = TRUE; limpa_a(); c3_posta = FALSE; } return; }
    if (!rec_on) { rec_on = 1; memset(rec_ass, 0xFF, 28); cor62 = paleta[62]; cor63 = paleta[63]; rec_cor = 0xFFFF; rec_linhas = 0; limpa_a(); for (y = 0; y < 28; y++) for (j = 0; j < 32; j++) V->rec[y][j] = T_TERRA; }
    rec_xor = op ? (op_antes ? 2 : 1) : op_antes ? 1 : 0; // 2 = so o anel; 1 = o SNES pisca entre o anel e o cheio: por dentro fica meia cor
    if (B_(0x4C) & 2 || rec_cor == 0xFFFF || rec_q != (*(u32 *)&W_(0x48) ^ B_(0x43))) { const u16 c = cor_recorte(); rec_q = *(u32 *)&W_(0x48) ^ B_(0x43); if (c != rec_cor) { rec_cor = c; paleta[63] = cor_md(c, 0); paleta[62] = cor_md((c >> 1) & 0x3DEF, 0); rec_mudou = TRUE; } }
    {
        u32 *const era = SOBRA->era; const u32 *const e = (const u32 *)mr_jan; const u32 w = (u32)on << 24 | (u32)rec_xor << 16 | (mr_ef.grade == 2 ? mr_ef.grade_em : 0xFFFF); if (V->p[20].uso != agora_) rec_linhas |= 1UL << 31;      // acabou de comecar
        for (j = 20; j < 32; j++) { if (V->p[j].chave != 0xFFFFFFFF) tira_peca(j); V->p[j].uso = agora_ + 1; }
        if (era[0] == e[0] && era[1] == e[1] && era[2] == e[2] && era[3] == e[3] && era[4] == w && !(rec_linhas >> 31)) { leva_max = LEVA; return; }
        era[0] = e[0]; era[1] = e[1]; era[2] = e[2]; era[3] = e[3]; era[4] = w; rec_linhas &= 0x7FFFFFFF;
    }
    if (fino) { if (par) raio_plano(mr_jan[0].r >= mr_jan[1].r ? &mr_jan[0] : &mr_jan[1], mr_jan[0].r >= mr_jan[1].r ? &mr_jan[1] : &mr_jan[0]); else raio_plano(J0, NULL); return; }
    if (on != 3 && !rec_xor && mr_ef.grade != 2) { recorte_simples(J0); return; }
    beira_n = 0;
    u8 ext[28][2];
    memset(rec_ass, 0xFF, 28);
    leva_max = LEVA - 12; for (j = 0; j < 2; j++) if (on >> j & 1) { mr_circulo(mr_jan[j].r); memcpy(V->meio[j], mr_meio, 128); }
    if (on == 3) J1 = &mr_jan[1];
    rec_x = J0->x - 256; memset(q, 0xFF, 32); memset(q + 8, 0xEE, 32); q += 16; n = 2;
    {
        u32 A_[4], P_[4] = {0, 0, 0, 0}; u8 *const a = (u8 *)A_, *const b = a + 8, antes = 0xFF; s16 lin = 0;
        for (y = 0; y < 28; y++)
        {
            u8 i, c, ma = 0, mi = 255; u16 *const m = V->rec[y];
            for (i = 0; i < 8; i++, lin++)
            {
                u8 u = largura_na(J0, V->meio[on & 1 ? 0 : 1], lin - J0->y), v = J1 ? largura_na(J1, V->meio[1], lin - J1->y) : 0;
                if (mr_ef.grade == 2 && J0->tipo == 3 && u) { const s16 z = lin - mr_ef.grade_em; if (z >= 40) u = 0; else if (z >= 12) v = u; }      // a ponta do raio se apaga aos poucos
                if (v > u) { const u8 t = u; u = v; v = t; }
                if (!rec_xor && mr_ef.grade != 2) v = 0;
                a[i] = u; b[i] = v; if (u > ma) ma = u; if (u < mi) mi = u;
            }
            if (!ma) { if (rec_linhas >> y & 1) { for (c = 0; c < 32; c++) m[c] = T_TERRA; DMA_queueDma(DMA_VRAM, m, VDP_BG_A + (y << 7) + 32, 32, 2); } antes = 0xFF; continue; }
            linhas |= 1UL << y; if (NEVOA) { ext[y][0] = mi >> 3; ext[y][1] = (ma + 7) >> 3; if (ext[y][1] > 16) ext[y][1] = 16; }
            if (antes != 0xFF && A_[0] == P_[0] && A_[1] == P_[1] && A_[2] == P_[2] && A_[3] == P_[3]) memcpy(m, V->rec[antes], 64);
            else
            {
                u8 bma = 0, bmi = 255; const bool meia = rec_xor == 1 || mr_ef.grade == 2; for (i = 0; i < 8; i++) { if (b[i] > bma) bma = b[i]; if (b[i] < bmi) bmi = b[i]; }
                const u32 TINTA = NEVOA ? 0xEEEEEEEE : 0xFFFFFFFF;
                for (c = 0; c < 16; c++)
                {
                    const u8 x0 = c << 3; u16 t = T_TERRA;
                    if (x0 < ma)
                    {
                        if (mi >= x0 + 8 && bma <= x0) t = TILE_ATTR_FULL(PAL3, 1, 0, 0, T_REC);
                        else if (bmi >= x0 + 8) t = meia ? TILE_ATTR_FULL(PAL3, 1, 0, 0, T_REC + 1) : T_TERRA;
                        else
                        {
                            if (n < 48) { for (i = 0; i < 8; i++) { const s16 u = a[i] - x0, v = b[i] - x0; const u32 U = DIR_[u < 0 ? 0 : u > 8 ? 8 : u], W = DIR_[v < 0 ? 0 : v > 8 ? 8 : v]; *q++ = NEVOA && meia ? U & TINTA : (U & ~W & TINTA) | (meia ? U & W & 0xEEEEEEEE : 0); } n++; }
                            t = TILE_ATTR_FULL(PAL3, !NEVOA, 0, 0, T_REC + n - 1);
                        }
                    }
                    m[15 - c] = t; m[16 + c] = t == T_TERRA ? t : t | TILE_ATTR_HFLIP_MASK;
                }
            }
            P_[0] = A_[0]; P_[1] = A_[1]; P_[2] = A_[2]; P_[3] = A_[3]; antes = y;
            DMA_queueDma(DMA_VRAM, m, VDP_BG_A + (y << 7) + 32, 32, 2);
        }
    }
    if (NEVOA) for (y = 0; y < 28; y++) if (linhas >> y & 1) { u8 c; for (c = ext[y][0]; c < ext[y][1]; c++) { const u16 a = V->rec[y][16 + c]; if (a == T_TERRA || a & 0x8000) continue; beira_poe(32 + c, y, a, 0); beira_poe(31 - c, y, V->rec[y][15 - c], 0); } }
    rec_linhas = linhas;
    DMA_queueDma(DMA_VRAM, V->leva + ((LEVA - 12) << 5), T_REC << 5, n << 4, 2);
}
static u8 desenha_tudo(void)
{
    u8 a, i, ult = 0;
#ifdef CONTAS
    { u8 z; conta_p = conta_; conta_a[6] = n_spr; for (z = 0; z < 8; z++) { conta_[z] = conta_a[z]; conta_a[z] = 0; } }
#endif
    if (p3_quer) linha3_deles();
    agora_++; n_leva = 0; n_ja = 0; memset(c_cab, 0xFF, 4); n_spr = 1; n_tr = 0;
    vdpSpriteCache[0].y = 0; vdpSpriteCache[0].size = 0; vdpSpriteCache[0].attribut = 0; vdpSpriteCache[0].x = 1;
    if (I->passo == 12) { if (mr_ef.cortina) cortina12(); else raios(); }
    vista_anda();
    if (B_(0x41) & 0x10) for (a = mr_prox[64]; a != 64; a = mr_prox[a]) { const u8 de = n_spr; desenha_um(&mr_fila[a]); if (rec_on == 1 && (mr_fila[a].quadro == 0xC3F00B || mr_fila[a].quadro == 0xC3F03C)) for (i = de; i < n_spr; i++) vdpSpriteCache[i].attribut &= 0x7FFF; }      // a luz do SNES tambem clareia a sombra do Lavos: aqui a sombra passa para tras da luz
    if (rec_on == 1 && beira_n && n_spr < 76 && !chuvisco)
    {
        const VDPSprite *b = BEIRA; VDPSprite *d = &vdpSpriteCache[n_spr]; i = beira_n; if (i > 76 - n_spr) i = 76 - n_spr;
        if (c_cab[0] == 0xFF) c_cab[0] = n_spr; else vdpSpriteCache[c_fim[0]].link = n_spr;
        for (; i; i--) { *d = *b++; d->link = ++n_spr; d++; }
        c_fim[0] = n_spr - 1; if (paleta[30] != paleta[62]) { paleta[30] = paleta[62]; rec_mudou = TRUE; } if (paleta[14] != paleta[63]) rec_mudou = TRUE;
        paleta[14] = paleta[63];
    }
    if (I->n_nuvem && !persp_on && !rec_on && (B_(0x41) | B_(0x42)) & 4) nuvens();
    for (; mascara < 224 && n_spr < 60; mascara += 32) for (i = 1; i < 2; i--) { VDPSprite *const s_ = &vdpSpriteCache[n_spr]; s_->y = mascara + 128; s_->size = SPRITE_SIZE(1, 4); s_->attribut = 0; s_->x = i; vdpSpriteCache[ult].link = n_spr; ult = n_spr++; }
    mascara = 0xFFFF; chao_y = -999;
    for (i = 0; i < 4; i++) if (c_cab[i] != 0xFF) { vdpSpriteCache[ult].link = c_cab[i]; ult = c_fim[i]; }
    vdpSpriteCache[ult].link = n_spr; vdpSpriteCache[n_spr].y = 0; vdpSpriteCache[n_spr].size = 0; vdpSpriteCache[n_spr].attribut = 0; vdpSpriteCache[n_spr].x = 1; n_spr++;
    tapada_volta(); return n_spr;
}

// ------------------------------------------------------------------ rolagem
static bool rola_tudo;      // a tela foi refeita: manda a onda de novo
#define LADO(p, x) (R[p] = (x), lado = TRUE)
#define ALTO_(p, x) (R[p] = (x))
static inline __attribute__((always_inline)) bool rola_(s16 *const R)       // a rolagem deste quadro, em R; TRUE = a de lado tambem (na rolagem por linha ela vai na tabela)
{
    const s16 xb = -(s16)VX_(0); const bool c3 = I->n_c3 != 0; bool lado = FALSE;
    if (mr_ef.ruido)                        // C2:7A56: chuvisco de televisao: cada linha num lugar qualquer
    {
        s16 *d = V->rolagem; u16 i, k = mr_ef.ruido_em; for (i = 224; i; i--, k++) { const u16 v = mulu(k & 255, 0x9E37) ^ mulu(k & 255, 0x35); *d++ = v; *d++ = v; }
        if (!chuvisco) { chuvisco = 1; VDP_setScrollingMode(HSCROLL_LINE, VSCROLL_PLANE); }
        DMA_queueDma(DMA_VRAM, V->rolagem, VDP_HSCROLL_TABLE, 448, 2); ALTO_(3, VY_(0) + 1); return lado;
    }
    if (chuvisco) { chuvisco = 0; if (NEVOA) memset(V->rolagem, 0, 1024); VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_PLANE); }
    if (rec_on == 4) { LADO(1, xb); LADO(0, xb); ALTO_(3, VY_(0) + 1); ALTO_(2, VY_(0) + 1); return lado; }
    if (rec_on == 3) { u16 i; s16 *d = V->rolagem; const u8 *b = V->meio[0]; for (i = 224; i; i--) { const u8 e = *b++; *d++ = e == 255 ? 256 : e; *d++ = xb; } rola_tudo = TRUE; DMA_queueDma(DMA_VRAM, V->rolagem, VDP_HSCROLL_TABLE, 448, 2); ALTO_(3, VY_(0) + 1); ALTO_(2, 0); return lado; }
    if (rec_on) { if (mr_qual == 2) { static u32 era_v; u32 *d = (u32 *)V->rolagem; const u32 v = (u32)rec_x << 16 | (u16)xb; u16 i; if (v != era_v || !rola_tudo) { era_v = v; for (i = 224; i; i--) *d++ = v; rola_tudo = TRUE; DMA_queueDma(DMA_VRAM, V->rolagem, VDP_HSCROLL_TABLE, 448, 2); } } else { LADO(1, xb); LADO(0, rec_x); } (void)0; ALTO_(3, VY_(0) + 1); ALTO_(2, mr_qual == 7 && V->malha ? rec_y : 0); return lado; }
    if (NEVOA) { LADO(1, xb); LADO(0, xb); ALTO_(3, VY_(0) + 1); ALTO_(2, VY_(0) + 1); if (c3_posta) { if (V->nev_vez & 0x80 || TEMPO_ < 178) { V->nev_vez &= 0x7F; nevoa_anda(); } else V->nev_vez |= 0x80; } return lado; }      // quadro cheio: a fila da nevoa fica para o seguinte
    if (mr_qual == 2)
    {
        u16 i, k = V->onda; s16 *d = V->rolagem; const s16 xa = -(s16)W_(0x24); static u32 era_x; static u16 era_k; const u16 kk = k;
        if (era_k == kk && era_x == ((u32)xa << 16 | (u16)xb) && !rola_tudo) goto altura;
        era_k = kk; era_x = (u32)xa << 16 | (u16)xb; rola_tudo = FALSE;
        { u32 *q = (u32 *)d; const u32 par = (u32)xa << 16 | (u16)xb; for (i = 28; i; i--, k += 4) { const u32 im = (u32)(xa - ((s16)seno[k >> 2 & 255] << 1)) << 16 | (u16)xb; *q++ = par; *q++ = im; *q++ = par; *q++ = im; *q++ = par; *q++ = im; *q++ = par; *q++ = im; } }      // C2:7759: a poeira do futuro treme nas linhas impares
        DMA_queueDma(DMA_VRAM, V->rolagem, VDP_HSCROLL_TABLE, 448, 2);
    }
    else { LADO(1, xb); LADO(0, c3 ? -(s16)W_(0x24) : I->passo == 12 ? -(s16)VX_(1) : 0); }
altura:
    ALTO_(3, VY_(0) + 1); ALTO_(2, c3 ? W_(0x2A) + 1 : I->passo == 12 ? VY_(1) + 1 + (mr_ef.onda == 3 ? (s16)(sinFix16((mr_ef.onda_f + 1792) & 1023) * 3 / 64) : 0) : 0);        // C6:E5C5: a terra balanca ate 3 linhas; no SNES a onda corre pela tela, aqui balanca inteira
    return lado;
}
static void rola(void) { mapa_rola = 0; mapa_rola = rola_(rola_par[0]) ? 2 : 1; }      // no intervalo da TV, junto com os sprites: ate a 1.0.7 ia na hora, e a imagem se partia ao andar (de 10 a 50% dos quadros) [CERTO: medido em 30/12/2026, relato da comunidade]

// ------------------------------------------------------------------ o que o motor pede
void mundo_nome(u8 n) { memset(V->letreiro, 0, sizeof(V->letreiro)); solta.t = n && n < 112 ? mundo_nomes_txt + mundo_nome_de[n] : NULL; solta.volta = NULL; solta.x = 0; obra = 0; if (!n) DMA_queueDma(DMA_VRAM, V->letreiro, T_NOME << 5, NOME_T * 2 * 16, 2); }
bool mundo_letra(u8 *l)
{
    if (!solta.t) return FALSE;
    if (!escreve_solta(&solta, V->letreiro, NOME_T, 1, 2, 1)) { DMA_queueDma(DMA_VRAM, V->letreiro, T_NOME << 5, NOME_T * 2 * 16, 2); solta.t = NULL; return FALSE; }
    *l = solta.x; return TRUE;
}
static void carrega_pacote(u8 k, u16 t, u16 n) { u16 i; const u16 b = obj_pacote[k]; for (i = 0; i < n && t + i < 512; i++) V->vt[t + i] = obj_lugar[b + i]; }
void mundo_video(u32 de, u16 para, u16 n)
{
    const u16 d = de; u16 b, t = para >> 4, i;
    if (V->buf_pacote & 0xC0) return;       // plano 3: quem desenha e malha()
    if ((de >> 16) == 0x7E && d >= 0xC800 && d < 0xD800) b = obj_pacote[1] + ((d - 0xC800) >> 5);
    else if ((de >> 16) == 0x7F && d >= 0x9000) b = obj_pacote[V->buf_pacote] + ((d - 0x9000) >> 5);
    else if ((de >> 16) == 0x7E && d >= 0x8600 && d < 0x8B00) return;      // as letras do nome: aqui vao direto (mundo_letra)
    else { mr_erro(0xB0000000 | (de & 0xFFFFFF)); return; }
    if (para >= 0x6000 && para < 0x8000) t = (para - 0x6000) >> 4;      // na cena em perspectiva os desenhos moram em 6000 (OBSEL 63)
    else if (para >= 0x2000) { mr_erro(0xB1000000 | para); return; }
    for (i = 0; i < n >> 5; i++) V->vt[(t + i) & 511] = obj_lugar[b + i];
}
u8 mundo_cores(u16 a) { a -= 0xC000; if (a < mr_mapa->n_ciclo) return mr_mapa->ciclo[a]; if (a >= 0x600 && a < 0x6E0) return cores_c600[a - 0x600]; mr_erro(0x7EC000 + a); return 0; }
void mundo_pacote(u32 pc) { const u16 d = pc; if (d == 0xE028) V->buf_pacote = 2; else if (d == 0xE64A) V->buf_pacote = 13; else if (d == 0x7B5A) V->buf_pacote = 3; else if (d == 0x7B9F) return; /* so cores */ else if (d == 0x7AFC) V->buf_pacote = 0x40 | B_(8) / 3; else if (d == 0x7B20) V->buf_pacote = 0x80 | B_(8) / 3; /* desenhos e mapa do plano 3 */ else mr_erro(pc); }
void mundo_efeito(u32 pc)
{
    const bool anda = !(B_(0x1C) & 0x80) && !(B_(0x294) & 8);
    switch ((u16)pc)
    {
        case 0x7652: if (anda) V->onda++; break;
        case 0x7759: if (anda) V->onda += 4; break;
        case 0x7BD8: V->buf_pacote = 14; break;
        case 0x7B9F: break;
        default: mr_erro(pc);
    }
}
void mundo_som(u8 c, u8 a, u8 b, u8 d)
{
    switch (c)
    {
        case 0x10: case 0x11: if (a) toca_musica(a); else toca_musica(0); break;
        case 0x14: toca_vinheta(a); break;
        case 0x18: case 0x19: efeito(a); break;
        case 0x80: case 0x81: volume_musica(a, b); break;
        case 0x82: case 0x83: volume_efeitos(a, b); break;
        case 0x85: case 0x86: andamento_musica(a, b); break;
        case 0x88: ramo_musica(a); break;                // o ponto da historia: a musica 13 tem uma parte que so toca depois
        case 0xF0: toca_musica(0); efeito(255); break;
        case 0xF2: efeito(255); break;
    }
}

// ------------------------------------------------------------------ carga e laco
#ifdef PERFIL
u16 *perfil_anel(void) { return (u16 *)V->meio; }
#endif
static void abre_bancos(void) { u8 b[4] = {0, 0, 0, 0}; b[MUNDO_BANCO & 3] = MUNDO_BANCO; b[IMAGEM_BANCO(I) & 3] = IMAGEM_BANCO(I); abre_cena(b); }
static void poe_cenario(void)               // tudo que vai para a memoria de video, com a tela apagada
{
    u16 i, k; const MundoImg *const M = I;
    abre_bancos();
    {   // os desenhos do chao vem apertados, em pedacos de 14 KB: abrem na propria memoria da tela, que ainda vai ser zerada
        extern void abre_zx0(const u8 *de, u8 *para); u16 p, n; _Static_assert(sizeof(Tela9) >= 14336, "mapa: o pedaco nao cabe");
        for (p = n = 0; n < M->n_tiles; p++, n += 448) { abre_zx0(M->tiles + ((const u16 *)M->tiles)[p], (u8 *)V); VDP_loadTileData((const u32 *)V, T_TERRA + n, min(448, M->n_tiles - n), DMA); }
    }
    p3_feita = 0; p3_era = 0; memset(V, 0, sizeof(Tela9)); memset(V->conta_de, 0xFF, 512); memset(V->vista, 0xFF, 512); n_ta = suja_a = 0; vis_x = 999;
#ifdef PERFIL
    ((u16 *)V->meio)[0] = 2;
#endif
   
    T_COBRE = T_TERRA + M->n_tiles; T_C3 = T_COBRE + COBRES; T_REALCE = T_C3 + M->n_c3;
    t_mais = T_REALCE + M->n_realce; i = (1536 - t_mais) >> 2; n_pecas = 46 + (i > 80 ? 80 : i); t_mais -= 46 << 2;
    esquece_pecas(); agora_ = 2; rola_tudo = TRUE; fixa = 0; sem_sombra = FALSE;
    VDP_fillTileData(0, T_TERRA, 1, TRUE); 
    VDP_fillTileData(0, T_NOME, NOME_T * 2, TRUE);
    if (M->c3_tiles) VDP_loadTileData(M->c3_tiles, T_C3, M->n_c3, DMA);
    if (M->n_realce) VDP_loadTileData(M->realce, T_REALCE, M->n_realce, DMA);
    for (k = 0; k < 4; k++) if (mapa_ficha[mr_qual][k] < 14) { const u16 p9 = mapa_ficha[mr_qual][k], n9 = obj_pacote[p9 + 1] - obj_pacote[p9]; carrega_pacote(p9, k << 7, n9 > 256 ? 256 : n9); }      // pacote maior que a vaga passa para a vaga seguinte
    for (k = 0; k < 3; k++) if (mr_grupo[k] < 8) { const u16 g = mr_grupo[k]; carrega_pacote(0, 256 + (k << 5), 32); for (i = 0; i < 32; i++) V->vt[256 + (k << 5) + i] = obj_lugar[obj_pacote[0] + (g << 5) + i]; for (i = 0; i < 2; i++) { V->vt[352 + (k << 1) + i] = obj_lugar[obj_pacote[0] + 224 + (g << 1) + i]; V->vt[368 + (k << 1) + i] = obj_lugar[obj_pacote[0] + 240 + (g << 1) + i]; } }
    k = 0; for (i = 0; i < 3; i++) if (mr_grupo[i] < 7) k |= 1 << mr_grupo[i];
    memset(paleta, 0, 128); { const u16 *p = M->pal3 + pal3_qual[k & 127] * 13; for (i = 0; i < 13; i++) paleta[49 + i] = p[i]; }
    cores_terreno(TRUE); cores_sprites(TRUE);
    c3_posta = M->n_c3 && !NEVOA; rec_on = rec_vivo[0] = rec_vivo[1] = 0; leva_max = LEVA; if (c3_posta) poe_c3();
    else VDP_fillTileMap(VDP_BG_A, T_TERRA, 0, 64 * 32);
    VDP_setAutoInc(2);
    falta_refazer = 0; janela(TRUE); if (NEVOA) { poe_c3(); c3_posta = TRUE; }
    VDP_setScrollingMode(mr_qual == 2 ? HSCROLL_LINE : HSCROLL_PLANE, VSCROLL_PLANE);
    solta.t = NULL; rola();
}
static u16 atr_antes; static u8 divida;
#ifdef RELOGIO                             // medicao de desenvolvimento: linhas de TV de cada parte do quadro
vu16 relogio[8];
#define rel_a relogio[0]
static u16 rel_v(void) { u16 v, t; do { t = vtimer; v = GET_VCOUNTER; } while (t != (u16)vtimer); return t * 262 + (v >= 224 ? v - 224 : v + 38); }
#define MARCA(i) { const u16 v_ = rel_v(); if (i) relogio[i] = v_ - rel_a; rel_a = v_; }
#else
#define MARCA(i)
#endif
static void persp_entra(void)
{
    u8 b[4] = {DIAL_BANCO, 0, 0, 0}, j; b[MUNDO_BANCO & 3] = MUNDO_BANCO; b[IMAGEM_BANCO(I) & 3] = IMAGEM_BANCO(I); abre_cena(b);
    DMA_flushQueue(); persp_on = TRUE; persp_abre(V->conta_de); sem_sombra = TRUE; rec_on = 0;
    t_mais = 940; n_pecas = 126; t_mais -= 46 << 2; esquece_pecas(); for (j = 0; j < 16; j++) V->conta_cl[j].q = 0; classe_velha = 0x7FF; p3_quer = p3_feita = 0;
}
static void um_quadro(void)
{
    static u16 gasto, custo;            // linhas de TV que o quadro anterior levou, e as que um passo das regras leva
    u16 h = 0; MARCA(0)
    if (botoes & BUTTON_RIGHT) h |= 1; if (botoes & BUTTON_LEFT) h |= 2; if (botoes & BUTTON_DOWN) h |= 4; if (botoes & BUTTON_UP) h |= 8;
    B_(0xF6) = B_(0xF0) = acao_nova; B_(0xF7) = B_(0xF1) = h & ~B_(0xF9); B_(0xF8) = B_(0xF2) = acao_ctl; B_(0xF9) = B_(0xF3) = h;
    {
        const u16 perdidos = atrasos - atr_antes; const u8 modo = B_(0x27C); static u8 vez; static bool dobro, dois;      // dobro: a cena pesa mais que um quadro; as regras andam duas vezes por imagem
        atr_antes = atrasos; divida += perdidos; if (divida > 6) divida = 6;
        const u8 passos = perdidos > 1 || persp_on ? min(divida, 3) : 1;      // a imagem levou 3 quadros ou mais: a historia anda o que faltou, para durar o mesmo que no SNES
        if (!dois) { if (!perdidos) { if (dobro) divida = 0; dobro = FALSE; V->mal = 0; } else if (V->mal < 3) V->mal++; else dobro = TRUE; }      // so com 4 atrasos seguidos num passo so: um atraso solto ligava o dobro, que atrasava mais 7 quadros
       
        dois = divida && (passos > 1 || persp_on ? 1 : dobro ? (++vez & 7) != 0 : !perdidos && gasto + custo < 236);      // atrasou: o passo que faltou vem num quadro com folga
        if (dois)
        {
            u8 perdidos = passos; divida -= perdidos;
            mr_so_regras = TRUE; while (perdidos-- && B_(0x27C) == modo) { mr_quadro(); ANOTA_OP if (B_(0x4C) & 2) troca_cor = TRUE; B_(0xF6) = B_(0xF0) = B_(0xF7) = B_(0xF1) = 0; } mr_so_regras = FALSE;
        }
        if (B_(0x27C) == modo) { u16 a = GET_VCOUNTER, b; mr_quadro(); b = GET_VCOUNTER; ANOTA_OP a = a >= 224 ? a - 224 : a + 38; b = b >= 224 ? b - 224 : b + 38; if (b > a) { b -= a; custo = b > custo ? b : custo - ((custo - b + 7) >> 3); } }
    }
    MARCA(1)
    mundo_x = P2_(0x283); mundo_y = P2_(0x285);
    if (mr_ef.grade == 9 && !persp_on) persp_entra();
    if (!persp_on) janela(FALSE);
    if (persp_on)
    {
        const u8 l = LUZ_; if (B_(0x4C) & 2 || troca_cor) { troca_cor = FALSE; cores_pede = TRUE; }
        if (!cores_falta && cores_pede) { cores_pede = FALSE; cores_falta = 8; }
        if (cores_falta) cores_sprites(FALSE);
        if (l != nivel) { nivel = l; clareia(l, 0); }
    }
    else
    {
        const u8 l = LUZ_; bool m = FALSE;
        {
            const u32 f = soma_fixa();
            if (f != fixa)
            {
                const bool ss = f && !(f & 0x800000) && (f & 31) >= 12 && (f >> 5 & 31) >= 12 && (f >> 10 & 31) >= 12;
                if (!f != !fixa) { u8 j; for (j = 0; j < 16; j++) V->conta_cl[j].q = 0; classe_velha = 0x7FF; }
                fixa = f; troca_cor = TRUE; if (ss != sem_sombra) { sem_sombra = ss; VDP_setHilightShadow(!ss); }
            }
        }
        if (I->n_c3 && !rec_on) { const bool q = ((B_(0x41) | B_(0x42)) & 4) != 0 || nivel == 0; if (q != c3_posta) { c3_posta = q; if (q) poe_c3(); else limpa_a(); } }
        if (B_(0x4C) & 2 || troca_cor) { troca_cor = FALSE; m = cores_terreno(FALSE); cores_pede = TRUE; }
        if (!cores_falta && cores_pede) { cores_pede = FALSE; cores_falta = 8; }      // termina a volta antes de comecar outra: com a cor mudando todo quadro, a linha 0 nunca chegava
        if (cores_falta) cores_sprites(FALSE);
        if (veu) { if (veu > 1) veu--; }
        MARCA(2) recorte(); MARCA(3) if (rec_mudou || cores_vao) { rec_mudou = cores_vao = FALSE; m = TRUE; }
        if (l != nivel) { nivel = l; clareia(l, 0); } else if (m) { if (l == 15 && brilho == 15) DMA_queueDma(DMA_CRAM, paleta, 0, 64, 2); else aplica_brilho(); }
    }
    MARCA(4) if (!persp_on) rola();
    som_quadro(); MARCA(5)
    { const u8 n = desenha_tudo(); const u16 v = GET_VCOUNTER; gasto = v >= 224 ? v - 224 : v + 38; MARCA(6)
        if (persp_on) persp_passo((u8 *)V->col, (u8 *)V->rec);
        fecha_sprites(n); if (persp_on) persp_mostra(); MARCA(7) }      // fecha_sprites espera o quadro
}
// O menu usa a memoria do motor: o estado do mapa espera na lista das pessoas (vazia no mapa; o menu a guarda e devolve) e, o que nao cabe, na memoria de video que ele deixa livre
static const struct {u16 onde, bytes;} vagas9[2] = {{0xE800, 0x800}, {0xF680, 0x980}};
static void guarda9(bool volta)
{
    u16 *o = (u16 *)obj, k = 0, c = 0, n = (sizeof(Objeto) - 2) * MAX_OBJ >> 1, i, j; static u16 soma; u16 s = 0; bool ram = TRUE;
    const struct {u8 *p; u16 bytes;} ped[4] = {{mr_base - 0x2FF, 0x300}, {mr_base - 0xB2F, 0xB30 - 0x4FC}, {mr_base - 0x1BFF, 0x1C00 - 0xB30}, {((Mapa9 *)fita_memoria())->resto, 512}};
    _Static_assert((sizeof(Objeto) - 2) * MAX_OBJ + 0x800 + 0x980 >= 0x300 + 0xB30 - 0x4FC + 0x1C00 - 0xB30 + 512, "o estado do mapa nao cabe");
    VDP_setAutoInc(2);
    if (volta) memset(menu_texto, 0, MENU_TEXTO);
    for (i = 0; i < 4; i++)
    {
        u16 *p = (u16 *)ped[i].p;
        for (j = ped[i].bytes >> 1; j; j--, p++)
        {
            if (!n) { if (!ram) k++; ram = FALSE; n = vagas9[k].bytes >> 1; *(vu32 *)0xC00004 = volta ? VDP_READ_VRAM_ADDR((u32)vagas9[k].onde) : VDP_WRITE_VRAM_ADDR((u32)vagas9[k].onde); }
            if (ram) { if (c == offsetof(Objeto, carregado) >> 1) o++, c++; if (volta) *p = *o++; else *o++ = *p; if (++c == sizeof(Objeto) >> 1) c = 0; }      // 'carregado' fica de fora: objetos_devolve() o apaga
            else if (volta) *p = *(vu16 *)0xC00000; else *(vu16 *)0xC00000 = *p;
            s = (s << 1 | s >> 15) ^ *p; n--;
        }
    }
    if (!volta) soma = s; else { memset(obj, 0, sizeof(Objeto) * MAX_OBJ); if (s != soma) mr_erro(0xFEFEFEFE); }
}
static bool voltou;
static void volta_menu(void)                // depois do menu, o mapa de volta como estava
{
    u16 i;
    abre_bancos(); DMA_flushQueue(); for (i = 0; i < 3; i++) mr_grupo[i] = grupo[i];      // o menu troca as vagas 0 e 1
    { Mapa9 *const m9 = fita_memoria(); guarda9(TRUE); memset(id_viva, 0xFF, 512); if (mr_mapa->onde) for (i = 0; i < mr_mapa->n_vagas; i++) { const u16 c = mr_mapa->lugar[i]; if (m9->resto[i * 2] != PAG8(mr_mapa->camadas, c) || m9->resto[i * 2 + 1] != PAG8(mr_mapa->camadas, c + 6144)) mundo_celula(c % 96, c / 96); } }
    mr_cores_grupo(); poe_cenario(); nivel = LUZ_; atr_antes = atrasos; divida = 0; B_(0x27C) = 1; voltou = TRUE;
}
static void passo_nada(void) { som_quadro(); fecha_sprites(0); }
static void passo_menu(void) { extern void atualiza_brilho(void); if (voltou) um_quadro(); else passo_nada(); atualiza_brilho(); }      // o menu apaga e acende a tela chamando isto: na volta o mapa ja anda
u8 mundo_lado(void) { return B_(0x104) & 3; }
static void apaga(u8 n) { while (n--) { um_quadro(); if (brilho) clareia(brilho > 0 ? brilho - 1 : 0, 0); nivel = LUZ_; } }

static void mapa_do_select(void)            // C2:4ABF, modo 6: o mapa inteiro (mapao.c) no lugar do cenario, e o cenario de volta como estava
{
    extern void mapao(void *memoria, u16 px, u16 py, const s16 *epoch, const u8 *nome, u16 nome_x);
    static const u8 texto[8] = {0x6A, 0x6B, 0x6C, 0x6D, 0x6E, 0x6E, 0x6E, 0x6A}, lugar[8] = {0x66, 0x68, 0x64, 0x56, 0x62, 0x62, 0x62, 0};
    u8 k = texto[mr_qual]; s16 ep[2];
    if ((k == 0x6C && B_(0x1BA6) < 0x36) || (k == 0x6B && !(B_(0x1BAD) & 1))) k = 0x6F;      // a epoca que ninguem descobriu ainda
    ep[0] = P2_(0x290); ep[1] = P2_(0x292);
    apaga(16); clareia(0, 0); fecha_sprites(0);
    mapao(V, P2_(0x283), P2_(0x285), (P2_(0x29F) & 0x1FF) == 0x1F0 + mr_qual ? ep : NULL, mundo_nomes_txt + mundo_nome_de[k], lugar[mr_qual]);
    VDP_setEnable(FALSE); poe_cenario(); VDP_setEnable(TRUE); atr_antes = atrasos; divida = 0;
    { u8 k; for (k = 1; k < 16; k++) { nivel = LUZ_; um_quadro(); clareia(k, 0); } }
    if (B_(0x1B58)) B_(0x1B59)++;
    B_(0x27C) = 1; botoes_novos = acao_nova = 0;
}

static void seletor(void)                   // C2:25F0, modo 8: o seletor de epocas (dial.c); o destino fica em 02AF e a nave segue o roteiro dela
{
    extern void dial(void *memoria); extern void mr_semeia_(void); u8 b[4] = {DIAL_BANCO, 0, 0, 0};
    mundo_som(0x82, 0, 0xFF, 0); apaga(16); clareia(0, 0); fecha_sprites(0);
    abre_cena(b); dial(V);
    VDP_setEnable(FALSE); poe_cenario(); VDP_setEnable(TRUE); nivel = 0xFF; atr_antes = atrasos; divida = 0; B_(0x1D) = 0;
    if (!(mem[0x1F4] & 0x0A) && !(mem[0x1F5] & 2))      // nas duas viagens da historia a tela fica preta e o roteiro segue sozinho
    {
        u8 k; mr.X = 0x2EC4; mr.AL = 0xC2; mr_chama(mr_semeia_);
        if (B_(0x1B58)) B_(0x1B59)++;
        for (k = 0; k < 17; k++) um_quadro();
        B_(0x27C) = 1;
    }
    botoes_novos = acao_nova = 0;
}

const Entrada *mundo(u8 qual, u8 x, u8 y, u8 dir)
{
    static Entrada e; u16 i;
    mr_qual = qual & 7; I = &imagens[mr_qual];
    objetos_solta(); abre_bancos(); { extern u8 fita_on; fita_on = TRUE; }       // a cena de antes nao anima mais nada aqui (o banco dela saiu); a proxima desliga (main.c)
    for (i = 0; i < 3; i++) mr_grupo[i] = grupo[i];
    { Mapa9 *const m9 = fita_memoria(); V = &m9->t; id_viva = m9->ids; mr_memoria(menu_texto, m9->resto); memset(id_viva, 0xFF, 512); }
    clareia(0, 0); quadros_jogo = 0; mundo_faltou = 0; veu = 0; obra = 0;
    p3_quer = p3_feita = 0; p3_era = 0;
    memset(&mr_ef, 0, sizeof(mr_ef)); memset(mr_jan, 0, sizeof(mr_jan));
    mr_entra(mr_qual, x, y, dir | destino.desvio << 2);      // o byte inteiro do SNES: os bits 6 e 7 escolhem o que os roteiros mostram ao chegar
    VDP_setEnable(FALSE); DMA_flushQueue(); poe_cenario(); VDP_setEnable(TRUE); nivel = 0;
    atr_antes = atrasos; divida = 0;
#ifdef PERFIL
    { extern u16 *perfil; extern vu16 perfil_on; extern void perfil_hint(void); u16 *const anel = (u16 *)V->meio; anel[0] = 2; perfil = anel; perfil_on = 1; SYS_setHIntCallback((VoidCallback *)perfil_hint); VDP_setHIntCounter(7); VDP_setHInterrupt(TRUE); }
#endif
    while (TRUE)
    {
        const u8 m = B_(0x27C);
        if (m == 5 || m == 9)
        {
            mr_sai();                       // o menu olha e salva o estado do voo e as marcas do mapa (7F:01F0)
            apaga(17); clareia(0, 0); fecha_sprites(0); VDP_setEnable(FALSE); guarda9(FALSE); VDP_setEnable(TRUE);
            voltou = FALSE; if (m == 5) menu_jogo_com(passo_menu, volta_menu); else troca_grupo_com(passo_menu, volta_menu);
            if (B_(0x1B58)) B_(0x1B59)++;
            B_(0x27C) = 1; botoes_novos = acao_nova = 0;
        }
        else if (m == 3)
        {
            const u8 *const L = &B_(MR_LISTA_A + P2_(0x1B32)); const u16 c = L[-3] | (L[-4] & 1) << 8;
            if (c == 0x1FF) { mr_roteiro_d(L[-5]); continue; }
            if (existe_cena(c)) { e.cena = c; e.dir = L[-4] >> 1 & 3; e.desvio = L[-4] >> 3; e.px = L[-5]; e.py = L[-6]; e.x = mundo_x >> 4; e.y = mundo_y >> 4; e.nome = B_(0x20C); break; }
            mundo_nome(0); solta.t = mundo_em_obra; { u8 l; while (mundo_letra(&l)); } obra = 100; obra_larg = solta.x; B_(0x27C) = 1;
        }
        else if (m == 2 || m == 4) { const u16 c = B_(0x100) | (B_(0x101) & 1) << 8; e.cena = c; e.px = B_(0x102); e.py = B_(0x103); e.dir = B_(0x104) & 3; e.desvio = B_(0x104) >> 2; break; }
        else if (m == 6) mapa_do_select();
        else if (m == 8) seletor();
        if (obra && !--obra) mundo_nome(0);
        um_quadro();
    }
    apaga(18); clareia(0, 0); nivel = 0;
    for (i = 0; i < 4; i++) passo_nada();   // 3 a 14 quadros pretos antes de a cena mudar; a carga do lugar espera em preto_snes (main.c) [CERTO:]
    if (persp_on) { persp_fecha(); persp_on = FALSE; }
    mr_sai(); volume_efeitos(0, 255);       // C2:24D5: a cena seguinte recebe os efeitos inteiros (a 382, depois do voo da historia)
    VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_PLANE);
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0);
    fecha_sprites(0); i = 0;
    memset(menu_texto, 0, MENU_TEXTO);
    return &e;
}

#include "eras.h"
#include "jogo.h"
#include "golpe.h"
#include "golpe_dados.h"
#include "efeito_tela.h"
#include "tabelas_rom.h"
u16 cor_da_cena(u16 c), cor_mat(u16 c, u8 modo, u8 mask, u8 k); u32 estado_da_cena(void);      // tela.c
// O segundo interpretador da luta (CD:1609 e CD:1654): os efeitos de tela que andam junto com um golpe. Dois roteiros por efeito, cada um no seu ritmo; as
// variaveis sao as do golpe (7E:5D80): a 1B liga o efeito e volta a 0 quando ele acaba, a 1A e o aviso "ja atingiu". Aqui ficam o tempo, as variaveis, os sons,
// as cores e o tremor, para os 146 roteiros do jogo; as formas (circulos, triangulos, camada 3) sao guardadas para quem desenha.
#define F (*fx)
static FxTela *fx; static u8 *v_;
#define V_(k) v_[-(s16)(k)]     // na memoria das regras os enderecos do SNES andam para tras
//           // v_: as variaveis do golpe
u16 fx_falta;                               // formas pedidas que ainda nao desenhamos (o vigia mostra)
// bytes de dados depois de cada comando (80 a F9); conferido nos 146 roteiros por ferramentas/efeitos_tela.py
static const u8 dados[0x7A] = {
    1,1,1,1,0,1,0,1,1,4,4,1,1,1,7,3, 1,2,0,3,1,1,1,3,1,1,1,1,2,1,1,1, 1,1,4,7,7,1,1,4,9,2,1,1,2,1,1,1, 1,2,1,1,1,1,1,1,1,1,1,1,5,1,1,1,
    8,1,5,0,1,1,7,1,1,0,2,2,1,1,1,1, 1,1,1,1,1,2,2,1,2,2,2,1,1,1,1,3, 1,0,1,1,1,1,1,1,1,1,2,1,1,1,1,0, 1,1,1,1,1,1,1,1,2,2};
#define ERA_VEM raio_c4                     // efeitos 7B a 7F e 84: quadros ate o cenario pedido pelo F2 estar pronto, no SNES (medido: 20, e 67 no primeiro, que limpa tudo); eles nao tem C4 nem 90
#define NO_TUNEL (luta_pede[2] & 1 && ((F.n >= 0x7B && F.n <= 0x7F) || F.n == 0x84))
extern void tunel_pede(u8 f);
extern bool c3_cheia(u8 n, u8 pag);
static u8 luz_da_pagina(void);
#define PULO ((FxPulo *)F.formas.guarda)
_Static_assert(sizeof(FxPulo) <= sizeof(((FxFormas *)0)->guarda) && !(__builtin_offsetof(FxTela, formas.guarda) & 1), "pulo");
#define PAL(p) (gd_fx_rot + ((p)[0] | (p)[1] << 8) - GD_FX0)       // endereco do banco D1 -> o nosso

void fx_comeca(FxTela *m, u8 *vars, u8 n)
{
    u8 i; const u8 *e = gd_fx + 4 * n;
    fx = m; v_ = vars; memset(fx, 0, sizeof(*fx)); fx_falta = 0;
    if (n == 0xFF) return;
    for (i = 0; i < 2; i++) if (e[i] != 0xFF)
    {
        FxCanal *c = &F.canal[i]; const u8 *p = PAL(gd_fx_rot + 2 * e[i]);
        c->anda = 1; c->ritmo = *p & 15; c->conta = 1; c->pc = p + 1;
    }
    F.cor_ini[0] = F.cor[0] = e[2]; F.cor_ini[1] = F.cor[1] = e[3]; F.tem = 1; F.n = n; F.pag_cheia = gd_fx_cheia[n]; F.nivel = F.nivel_fim = 255;
    F.formas.grupo = n == 0x47 ? 4 : n == 0x22 || n == 0x48 ? 3 : n == 0x27 || n == 0x72 ? 5 : 0;
}

static void anima_cor(const u8 *p)          // 8E: clarear (4) ou escurecer (5) um pedaco da paleta aos poucos
{
    const u8 modo = p[0] >> 4, r = p[5] & 7, passo = p[5] & 0xF8, cada = p[6] & 15; const u16 fim = p[1] + p[2]; const u8 dif = p[3] > p[4] ? p[3] - p[4] : p[4] - p[3];
    if (r < 4) F.cores[r] = modo && passo ? (dif + passo - 1) / passo * (cada ? cada : 1) + 1 : 0;
    if (p[1] == 0x20 && p[2] == 0x30 && NO_TUNEL) { era_luz(p[4] > p[3]); return; }      // na ultima luta as cores 20 a 4F sao as do cenario da epoca (F2)
    if ((modo != 4 && modo != 5) || p[2] < 0x18) return;                 // pedacos pequenos sao as cores da propria camada 3
    if (p[1] <= 0x19 && fim > 0x1B) F.solta = 0;                         // pega tambem as cores da camada 3 (19 a 1B)
    else if (!F.solta && (estado_da_cena() >> 8) != (modo << 8 | (p[0] & 7))) { F.solta = 1; F.presa = estado_da_cena(); }      // nao pega: elas ficam como o clarao de antes deixou
    mat_degrau = passo ? passo : 8;
    if (p[1] >= 0x80 && fim <= 0xD0 && golpe_grupo_na_2()) { F.giros[2] = 33; return; }      // so os inimigos escurecem, mas alguem do grupo divide a paleta com eles: eles somem no meio do escurecer
    cor_tela(modo << 4 | (p[0] & 7), p[1] < 0x80 ? 0 : 0x80, p[1] >= 0x80 && fim <= 0xD0 ? 0x50 : p[1] >= 0x80 || fim <= 0x80 ? 0x80 : 0xFF, (p[3] & 0xF0) | p[4] >> 4, cada ? cada : 1);
    F.tingiu = 1; if (p[1] < 0x80) golpe_cenario_muda();
}

static void gira_cor(const u8 *p)            // 8E tipos 2 e 3: as cores 1, 2 e 3 da camada 3 trocam de lugar em roda, uma vez a cada p[6] & 15 quadros (medido no Hypno Wave: 3 = cada desenho toma a cor anterior)
{
    const u8 modo = p[0] >> 4;
    if (p[1] != 0x19 || p[2] != 2) return;
    if (modo == 2 || modo == 3) { F.log3 = (F.log3 & 0xCF) | modo << 4; F.FX_GIRA = modo == 3 ? 2 : 1; F.FX_GIRA_CADA = p[6] & 15 ? p[6] & 15 : 1; F.FX_GIRA_CONTA = p[6] >> 4 ? p[6] >> 4 : 1; } else if (!modo) F.log3 &= 0xCF;
}
static void nivel_cor(const u8 *p)          // 8E tipo 5 nas cores da camada 3: de p[3] a p[4], 255 = a cor cheia, 0 = nada
{
    if ((p[0] >> 4 != 5 && p[0] >> 4 != 4) || p[2] >= 0x18 || p[1] < 0x18) return;
    F.clareia = p[0] >> 4 == 4;           // 4: vai para o branco (0 = a cor certa); 5: vai para o preto (255 = a cor certa)
    F.nivel = p[3]; F.nivel_fim = p[4]; F.nivel_passo = p[5] & 0xF8 ? p[5] & 0xF8 : 8; F.nivel_cada = F.nivel_conta = p[6] & 15 ? p[6] & 15 : 1;
}
static const s8 queda[128] = {ROM_QUEDA};       // CE:F1D2: os pulos dos comandos 80 0A e 0B (o sapo do Frog Squash)
static s8 vezes(u8 ang, u8 r) { const s16 v = seno[ang]; return v < 0 ? -(s8)(mulu(-v * 2 + 1, r) >> 8) : (s8)(mulu(v * 2 + 1, r) >> 8); }
static void passeia(FxCanal *c, u8 modo, u8 x, u8 y, u8 r)          // CD:1CBF: duas voltas somadas, cada uma no seu passo
{
    static const u8 raios[2][4] = {{0x20, 0x20, 0x4B, 0x20}, {0x08, 0x10, 0x08, 0x10}}; u8 raio[4], *g = F.giros, i;
    for (i = 0; i < 4; i++) raio[i] = modo & 0x80 ? (i == 2 ? r << 1 : r) : raios[modo ? modo - 1 & 1 : 0][i];
    g[2] += 6; g[1] += 5; g[0] += 2;
    c->sx = -(s16)(u8)(vezes(g[2] + 64, raio[2]) + x + vezes(g[0] + 64, raio[0]));
    c->sy = -(s16)(u8)(vezes(g[1], raio[3]) + y + vezes(g[0], raio[1]));
}
static u8 comando(FxCanal *c)               // TRUE enquanto o passo segue. As esperas (A9, BF, D5...) voltam alguns bytes, para um desenho que ja encerra o quadro
{
    const u8 *p = c->pc; const u8 o = *p++, a = p[0]; u8 k;
    if (o < 0x80) { c->pc = p; if (o != 0x7F) F.pagina = o + c->base; forma_fim_passo(&F.formas); return FALSE; }
    if (o == 0xFF || o > 0xF9) { c->anda = 0; return FALSE; }
    c->pc = p + dados[o - 0x80];
    if (F.formas.lista && o >= 0x88 && forma_comando(&F.formas, o, p, v_, F.val, F.forma) && o != 0x88 && o != 0x8B) return TRUE;
    switch (o)
    {
        case 0x80: if (!a) F.arco = 1; else if (a == 1) F.arco = F.arco % 96 + 1; else if (a == 9) F.olho = 1; else if (a == 0x0A) c->y += queda[c->queda++ & 127]; else if (a == 0x0B) c->y -= queda[c->queda++ & 127]; else if (a == 0x13) V_(0x1A) = 1; else if (a == 0x17) tunel_pede(9); else if (a == 0x19) F.giro = 1; else if (a == 0x1B) golpe_some_inimigos(1); break;
        case 0x81: c->ritmo = c->conta = a; break;
        case 0x82: { static const s8 dx[8] = {1, 0, -1, 1, -1, 1, 0, -1}, dy[8] = {-1, -1, -1, 0, 0, 1, 1, 1}; const s8 d = (a & 31) + 1; c->x += dx[a >> 5] * d; c->y += dy[a >> 5] * d; } break;
        case 0x85: c->base = 0;             __attribute__((fallthrough));     // segue como o 83
        case 0x83: c->voltas = a + 1; c->laco = p + 1; break;
        case 0x86: c->base++; __attribute__((fallthrough));
        case 0x84: if (--c->voltas) c->pc = c->laco; else if (o == 0x86) c->base = 0; break;
        case 0x88: if (a == 0) F.a_vista = 0; else if (a < 3) F.a_vista &= ~a; else F.a_vista |= 4; break;      // 3: a janela toda aberta
        case 0x89: k = a & 1; F.val[2 + k] += p[1]; F.val[4 + k] = min((u8)(F.val[4 + k] + p[2]), 0xDF); F.val[k] += p[3]; break;
        case 0x8A: k = a & 1; F.forma[k] = a >> 4; F.val[2 + k] = p[1]; F.val[4 + k] = p[2]; F.val[k] = p[3]; break;
        case 0x8B: if (F.val[a & 1] & 127) F.a_vista |= 1 << (a & 1); else F.a_vista &= ~(1 << (a & 1)); break;
        case 0x8E: anima_cor(p); nivel_cor(p); gira_cor(p); break;
        case 0x90: k = a & 15; F.raio_c4 = a & 0x80 ? (F.raio_c4 > k ? F.raio_c4 - k : 0) : min(F.raio_c4 + k, 15); break;      // CD:2EF7: o tamanho do mosaico (so a fuga usa; ela nao tem C4)
        case 0x91: c->retorno = p + 2; c->pc = PAL(p); break;
        case 0x92: c->pc = c->retorno; break;
        // a conta de cores do video: 9A diz onde vale (bits 4 e 5: 0 = na tela toda, 1 = so dentro da janela) e se soma a cor fixa (bit 1 = 0), 9B em que camadas, 9C a cor
        case 0x93: F.onde = p[1]; F.soma = p[2]; F.camadas = (F.camadas & 0x0F) | a << 4; break;
        case 0x9D: F.camadas = (F.camadas & 0xF0) | (a & 15); break;
        case 0x9E: F.camadas = (F.camadas & 0x0F) | a << 4; break;
        case 0xAA: c->sx = -V_(32 + 2 * (a & 7)); c->sy = -V_(33 + 2 * (a & 7)); break;
        case 0xDF: c->sx = -(s16)((random() & p[2]) + a); c->sy = -(s16)((random() & p[2]) + p[1]); break;
        case 0x95: F.jan3 = F.n == 0x2F ? 0 : a & 15; break;       // Dark Mist: a janela so reparte a mancha em tres fatias que piscam, uma por passo (na tela do SNES ve-se a mancha inteira): aqui ela fica inteira
        case 0x96: F.janc = a & 0xF0; break;
        case 0x98: F.log3 = (F.log3 & 0xFC) | (a >> 4 & 3); break;
        case 0x99: F.logc = a >> 2 & 3; break;
        case 0x8F:                          // CD:253B: a camada ondula, uma linha de cada vez
            F.onda_quem = (a & 0xE0) | (p[3] & 0x80 ? 4 : 8); F.onda_amp = p[1]; if (!(F.quadro & (p[2] & 31))) F.onda_ang += p[3] & 0x7F; break;
        case 0xC4: k = F.quadro & 3 ? F.raio_c4 : ++F.raio_c4; passeia(c, a, 0x80, 0x87, k); if (F.quadro & 1) { c->sx = (s16)(0xFF00 | (u8)-c->sx); c->sy = (s16)(0xFF00 | (u8)-c->sy); } break;      // CD:1C7B: da voltas cada vez maiores no meio da tela, um quadro de cada lado
        case 0xC5: passeia(c, a + 1, V_(32), V_(33), 0); break;                         // CD:1C63: da voltas em torno do ponto 0
        case 0xBD: F.forma[a & 1] = a >> 4; break;
        case 0x94: F.log3 = (F.log3 & 0x3B) | (a & 0xAA ? 4 : 0) | ((a & 0x33) == 0x22 ? 0x40 : 0) | ((a & 0xCC) == 0x88 ? 0x80 : 0); break;       // a janela tira o cenario onde a forma esta
        case 0xEA: { const u16 w = a | p[1] << 8; u16 r = 0; for (k = 0; k < 3; k++) { const u8 v = w >> (5 * k) & 31; if (v) r |= min((v + 2) * 14 / 31, 14) << (4 * k); } FX_FUNDO(fx) = r; F.log3 = (F.log3 & 0xF7) | (r ? 8 : 0); } break;      // CD:1864: a cor de tras de tudo
        case 0xB4: { const FxObj *t = &F.formas.obj[a & 1]; forma_centro(&F.formas.obj[a & 1]); c->x = -(s16)t->x; c->y = -(s16)t->y; } break;      // CD:1FA0: a camada vai para o meio do triangulo
        case 0xC8: { u8 x, y; golpe_lugar(3, &x, &y); c->sy += (u8)(0x6F - y); } break;        // CD:1B9F
        case 0xD7:                          // CD:19E5: tres tremidas sorteadas, postas (0-2) e tiradas (40-42)
            { u8 *g = F.formas.guarda[0]; if (a & 0x80) { for (k = 0; k < 6; k++) g[k] = random() & 31; } else { g += a & 3; if (a & 0x40) { c->sy += g[0]; c->sx += g[3]; } else { c->sy -= g[0]; c->sx -= g[3]; } } } break;
        case 0xE7: if (!(a & 0x80)) F.FX_SOMA += a; else if (a != 0xFF) F.FX_SOMA = 0; F.onda_quem = 0x81; F.onda_amp = F.FX_SOMA; break;      // CD:187E: o cristal cortado: faixas de 32 linhas, uma para cada lado
        case 0xEB: case 0xED: F.FX_SOMA += a; F.onda_quem = 0x82; F.onda_amp = 0x60 - F.FX_SOMA; F.onda_ang = F.quadro << 1; break;      // D1:EFE3 e EEC4: a onda larga (a parte de cima para baixo, uma linha de cada vez, o video nao faz)
        case 0xB3: F.onda_quem = 0x82; F.onda_amp = 0x32; F.onda_ang = F.quadro << 2; break;     // CD:1FC8
        case 0xF3: F.FX_SOMA += a; F.onda_quem = 0x82; F.onda_amp = 0x60 - F.FX_SOMA; F.onda_ang = (u8)(F.giros[1]++ + 0xA8) << 1; break;      // D1:EFD0
        case 0xEC: F.FX_SOMA += a; F.onda_quem = 0; fx_falta = o; break;
        case 0xF2: if (NO_TUNEL) { era_pede(a); F.ERA_VEM = a == 5 ? 67 : c->voltas ? 18 : 20; break; } __attribute__((fallthrough));
        case 0xF8: fx_falta = o; break;     // F2: outro cenario inteiro; F8: uma cor do cenario (o mosaico, 90, e do
        case 0x9A: F.onde = a; break;
        case 0x9B: F.soma = a; break;
        case 0x9C:
            if (!p[1]) { F.luz = a; break; }
            { s8 k_ = (F.luz & 31) + (s8)p[1]; if (k_ < 0) k_ = 0; if (k_ > 31) k_ = 31; F.luz = (F.luz & 0xE0) | k_; }
            break;
        case 0xA9: if (!V_(a % 48)) c->pc = p - p[1] + 1; break;
        case 0xAB: k = a >> 7; F.val[2 + k] = V_(32 + 2 * (a & 7)); F.val[4 + k] = V_(33 + 2 * (a & 7)); break;       // os pontos que os comandos 3D a 40 do golpe guardaram
        case 0xB9: F.cor[0] = F.cor[1] = a; F.solta = 1; F.presa = 0; break;
        case 0xBF: if (F.cores[0] | F.cores[1] | F.cores[2] | F.cores[3]) c->pc = p - a + 1; break;
        case 0xC0: if (a & 0x80) golpe_treme(NULL); else golpe_treme(p + 1); break;
        case 0xC3: V_(0x0F)++; break;
        case 0xCA: c->pc = PAL(p); break;
        case 0xCB: break;                   // so com o fundo em outro modo (99D2 = 1), que nenhuma luta nossa usa
        case 0xCD: if (c == F.canal) { PULO->passo = divu(0xFFFF, a); PULO->vel = PULO->pos = 0xFFFF; PULO->desce = 0; PULO->de = c->y; } break;      // CD:1AEB: comeca um pulo de a passos para cada lado
        case 0xCE:                          // D1:F559: um passo do pulo (so o sapo do arco-iris usa; os olhos vao presos nele)
            if (c != F.canal) break;
            if (!PULO->desce) { if (PULO->vel < PULO->passo) PULO->desce = 1; else PULO->vel -= PULO->passo; PULO->pos += PULO->vel; }
            else { if ((u16)(PULO->vel + PULO->passo) < PULO->passo) PULO->desce = 0; else PULO->vel += PULO->passo; PULO->pos -= PULO->vel; }
            c->y = PULO->de + (s16)(PULO->pos >> 16); break;
        case 0xD0: case 0xD1: k = V_(a % 48); k = o == 0xD0 ? k & 15 : k >> 4; c->pc = PAL(p + 1 + 2 * k); break;
        case 0xD2: F.cor[0] = F.cor[1] = V_(0x0A); F.solta = 1; F.presa = 0; break;
        case 0xD3: k = F.val[a & 7] + V_(0x0C); F.val[a & 7] = min(k, V_(0x0E)); break;
        case 0xD4: k = F.val[a & 7]; F.val[a & 7] = k > V_(0x09) ? k - V_(0x09) : 0; break;
        case 0xD5: if (F.val[a & 7]) c->pc = p - p[1] + 1; break;
        case 0xD6: if (F.val[a & 7] != V_(0x0E)) c->pc = p - p[1] + 1; break;
        case 0xD8: if (a & 0x80) V_((a & 127) % 48) = 0; else V_(a % 48) += p[1]; break;
        case 0xDC: case 0xE4: golpe_som(a); break;
        case 0xE5: V_(a % 48)++; break;
        case 0xF0: F.val[a & 7] = V_(0x0F); break;
        case 0xF6: if (!F.giro) c->pc = p - a + 1; F.giro = 0; break;
        // Estes existem nos roteiros e nao mudam nada aqui:
        case 0x87: case 0xB7: break;        // onde os desenhos da camada 3 vao na memoria do SNES: a nossa escolhe o lugar (camada3.c)
        case 0xA0: case 0xB0: break;        // que camadas a janela tira da tela de baixo, e o modo do video do SNES: a conta das janelas (fx_dupla) e a da camada 3 ja saem prontas para o Mega
        case 0xC1: case 0xDE: case 0xE0: case 0xE2: break;        // espera por uma linha da TV e tarefas do apagamento do SNES
        case 0xC9: case 0xE1: break;        // os lutadores trocam de fileira de paleta (0 a 3 por 4 a 7) e as cores vao junto: so liga a conta de cores nos bonecos, que o Mega nao tem
        case 0xE6: case 0xEF: break;        // segura e solta as animacoes de cor do SNES: as nossas param com o efeito
        case 0xF1: if (NO_TUNEL && (F.ERA_VEM || era_ocupada())) c->pc = p - a + 1; break;
        case 0xF5: break;        // espera o cenario do F2 e guarda uma mascara para o A0
        default: if (F.formas.lista) fx_falta = o; break;       // comando que ninguem conhece: o vigia mostra
    }
    return TRUE;
}

                        // tela.c
u16 fx_nivel_cor(u16 w)                      // a cor da camada 3 na altura em que o 8E a deixou (ou tao escura quanto o cenario), 0 a 14 por canal
{
    const u8 n = F.nivel; u16 r = 0; u8 i;
    if (!F.nivel_passo) return !F.solta ? cor_da_cena(w) : F.presa ? cor_mat(w, F.presa >> 16, F.presa >> 8, F.presa) : w;
    for (i = 0; i < 12; i += 4) { const u8 v = w >> i & 15; r |= (F.clareia ? v + ((u16)((14 - v) * n + 128) >> 8) : (u16)(v * n + 128) >> 8) << i; }
    return r;
}
static u16 media_pagina(void) { const u16 a = gd_fx_media_ini[F.n], n = gd_fx_media_ini[F.n + 1] - a; return gd_fx_media[a + (F.pagina < n ? F.pagina : n - 1)]; }
static u16 cor_pagina(void)                 // a cor que mais aparece na pagina que enche a tela, na altura em que o 8E a deixou
{
    const u8 c = F.pag_cheia >> 5; u16 w;
    if (F.cor[c >> 2] == 0xFF) return 0;
    const u16 media_ = media_pagina();
    w = F.cor[0] == F.cor_ini[0] && F.cor[1] == F.cor_ini[1] && media_ ? media_ : gd_fx_cor[4 * F.cor[c >> 2] + (c & 3)] & 0xEEE;
    return fx_nivel_cor(w);
}
static u8 luz_da_pagina(void)               // a pagina que enche a tela vira luz na tela toda: os canais fortes dela, na forca media
{
    const u16 w = cor_pagina(); u8 i, m = 0, k = 0;
    for (i = 0; i < 12; i += 4) m = max(m, w >> i & 15);
    if (!m) return 0;
    for (i = 0; i < 3; i++) if ((w >> (4 * i) & 15) * 2 >= m) k |= 0x20 << i;
    i = m * 2; return k | min(i, 31);
}
// As duas janelas do video, cada uma com o seu papel. Para cada ponto (1: so na janela 1; 2: so na 2; 3: nas duas), em 2 bits: 0 = nada, 1 = preto (o cenario some ou a camada 3
// cobre), 2 = a cor da luz. 0 em tudo: as formas sao uma so, como antes. As contas sao as do video do SNES (W12SEL, W34SEL, WOBJSEL, WBGLOG, WOBJLOG, CGWSEL)
static bool na_janela(u8 sel, u8 op, u8 i)
{
    const bool a = (i ^ sel) & 1, b = (i >> 1 ^ sel >> 2) & 1;
    if (!(sel & 8)) return (sel & 2) && a;
    if (!(sel & 2)) return b;
    return op == 0 ? a | b : op == 1 ? a & b : op == 2 ? a ^ b : !(a ^ b);
}
u8 fx_dupla(const FxTela *m)
{
    const u8 w = m->janc >> 4, d = m->onde >> 4 & 3; u8 r = 0, i;
    const bool c3 = m->jan3 && m->pag_cheia && (m->jan3 == 0x0B || (w && !(m->onde & 2) && m->camadas & 4));
    if (!c3 && !(m->log3 & 0xC0 && w)) return 0;
    for (i = 1; i < 4; i++)
    {
        const bool den = na_janela(w, m->logc, i), conta = !d || (d == 1 ? den : d == 2 && !den); u8 k;
        if (c3) k = na_janela(m->jan3, m->log3 & 3, i) ? 0 : w && !conta ? 1 : 2;
        else k = (m->log3 & 0x40 && i & 1) || (m->log3 & 0x80 && i & 2) ? 1 : conta ? 2 : 0;
        r |= k << (2 * i);
    }
    return r;
}
u16 fx_cor_forma(FxTela *m, bool *xor)      // a cor da luz dentro das formas (0 = nada a mostrar), e se as duas janelas se cortam em vez de se somar
{
    u16 c = 0; u8 i;
    if (!m->tem) return 0;
    if ((m->log3 & 12) == 12) { *xor = FALSE; return FORMA_FURO | FX_FUNDO(m); }
    if (m->janc & 0xA0 && m->onde & 0x30 && !(m->onde & 2) && m->soma & 7)
    {
        *xor = m->logc >= 2; for (i = 0; i < 3; i++) if (m->luz & (0x20 << i)) c |= (((m->luz & 31) * 14 + 16) >> 5) << (4 * i);
        return fx_dupla(m) ? c | FORMA_DUPLA : c;
    }
    if (m->jan3 && m->camadas & 0x44 && m->pag_cheia) { *xor = (m->log3 & 2) != 0; c = cor_pagina(); return c || gd_fx_cor[4 * m->cor[0] + 3] || m->cor[0] == 0xFF ? c : FORMA_ARCO; }
    return 0;
}

void fx_quadro(void)                        // um quadro; so anda com a variavel 1B ligada
{
    u8 i, k, parados = 0;
    if (!fx || !F.tem || !V_(0x1B)) return;
    F.quadro++;
    for (i = 0; i < 4; i++) if (F.cores[i]) F.cores[i]--;
    if (NO_TUNEL && F.ERA_VEM) F.ERA_VEM--;
    if (F.log3 & 0x30 && !--F.FX_GIRA_CONTA) { F.FX_GIRA_CONTA = F.FX_GIRA_CADA; F.FX_GIRA += F.log3 & 0x10 ? 2 : 1; if (F.FX_GIRA > 2) F.FX_GIRA -= 3; }
    if (F.nivel != F.nivel_fim && !--F.nivel_conta)
    {
        F.nivel_conta = F.nivel_cada;
        if (F.nivel < F.nivel_fim) F.nivel = F.nivel_fim - F.nivel > F.nivel_passo ? F.nivel + F.nivel_passo : F.nivel_fim;
        else F.nivel = F.nivel - F.nivel_fim > F.nivel_passo ? F.nivel - F.nivel_passo : F.nivel_fim;
    }
    for (i = 0; i < 2; i++)
    {
        FxCanal *c = &F.canal[i];
        if (!c->anda) { parados++; continue; }
        if (--c->conta) continue;
        c->conta = c->ritmo;
        for (k = 0; k < 120 && comando(c); k++);
    }
    if (parados == 2) { V_(0x1B) = 0; F.tem = 0; F.a_vista = F.olho = 0; F.soma = 0; F.jan3 = F.janc = F.onda_quem = 0; }
    // cor fixa na tela toda: a tinta da tela (F1 dos roteiros faz a mesma conta)
    // com a segunda tela (onde & 2) a cor fixa vale onde ela esta vazia: so a camada 3, por cima, tem a sua (X Strike: o clarao branco)
    k = !(F.onde & 0x30) && (F.soma & 7) && !(F.onde & 2 && F.camadas & 0x30) ? F.luz : 0;
    bool so_fundo = !(F.soma & 0x10);       // a conta de cores do video pega os bonecos so com o bit 4 (o clarao branco do X Strike deixa todos como estao)
    if (F.onde & 2 && F.camadas & 0x44 && !F.jan3 && F.pag_cheia && F.pagina < 0x7F && gd_c3_de[F.n] != 0xFF && c3_cheia(F.n, F.pagina)) { k = luz_da_pagina(); so_fundo = FALSE; }
    if (!(k & 31)) k = 0;
    if (k != F.tinge) { F.tinge = k; pinta_tela(k, (F.soma & 0x80) | (so_fundo ? 0x40 : 0)); }
    if (F.n == FX_FUGA) { fx_mosaico(&F); if (F.giros[2] && !--F.giros[2]) golpe_some_inimigos(0); }
}

// ------------------------------------------------------------------ circulo de luz: a janela do SNES soma uma cor so dentro dele. Aqui e uma malha dessa cor (ponto sim, ponto nao)
// em sprites atras de todos: um quarto do circulo em 4 blocos de 32x32, espelhado nos outros tres
u8 fx_usa_luz(u8 n)                         // o efeito tem circulo com cor fixa? (olha o roteiro: 8A e 9C com cor)
{
    u16 i; const u8 *p; u8 f = 0, c = 0;
    if (n == 0xFF) return FALSE;
    p = PAL(gd_fx_rot + 2 * gd_fx[4 * n]) + 1;
    for (i = 0; i < 200 && *p != 0xFF; i++) { if (*p < 0x80) { p++; continue; } if (*p == 0x8A) f = 1; if (*p == 0x9C && (p[1] & 0xE0) && p[2] && !(p[2] & 0x80)) c = 1; p += 1 + dados[*p - 0x80]; }
    return f && c;
}
bool fx_chapada(u8 camadas, u8 onde, u8 soma) { return !(camadas & 0x40) && !(onde & 2 && soma & 4); }      // a camada 3 so na tela principal e sem conta de cores: aparece chapada
bool fx_abre_chapada(u8 n)                  // como ela vai aparecer: olha o comeco do roteiro, para ja carregar os desenhos nas cores certas
{
    u8 v, cam = 0, onde = 0, soma = 0; bool vai = FALSE;
    for (v = 0; v < 2; v++) if (gd_fx[4 * n + v] != 0xFF)
    {
        const u8 *p = PAL(gd_fx_rot + 2 * gd_fx[4 * n + v]) + 1; u16 i;
        for (i = 0; i < 200 && *p != 0xFF; i++)
        {
            if (*p < 0x80) { if (vai && *p < 0x7F) return fx_chapada(cam, onde, soma); p++; continue; }
            if (*p == 0x93) { cam = (cam & 0x0F) | p[1] << 4; onde = p[2]; soma = p[3]; }
            else if (*p == 0x9A) onde = p[1];
            else if (*p == 0x9B) soma = p[1];
            else if (*p == 0x9E) cam = (cam & 0x0F) | p[1] << 4;
            else if (*p == 0x9D) cam = (cam & 0xF0) | (p[1] & 15);
            if (cam & 0x44) vai = TRUE;
            p += 1 + dados[*p - 0x80];
        }
    }
    return vai && fx_chapada(cam, onde, soma);
}
u8 fx_cor_abre(u8 n)                         // o conjunto de cores que vale quando o primeiro desenho aparece (FF: o de partida, ou so se sabe na hora)
{
    extern bool c3_desenho(u8 n, u8 pag); const u8 *p; u8 c = 0xFF, cam = 0; u16 i;
    if (gd_fx[4 * n] == 0xFF) return 0xFF;
    p = PAL(gd_fx_rot + 2 * gd_fx[4 * n]) + 1;
    for (i = 0; i < 200 && *p != 0xFF; i++)
    {
        if (*p < 0x80) { if (cam && *p < 0x7F && gd_c3_de[n] != 0xFF && !c3_cheia(n, *p) && c3_desenho(n, *p)) return c; p++; continue; }
        if (*p == 0x93) cam = (cam & 4) | (p[1] & 4) << 4;
        else if (*p == 0x9E) cam = (cam & 4) | (p[1] & 4) << 4;
        else if (*p == 0x9D) cam = (cam & 0x40) | (p[1] & 4);
        else if (*p == 0xB9) c = p[1];
        else if (*p == 0xD2) c = 0xFF;
        p += 1 + dados[*p - 0x80];
    }
    return 0xFF;
}
bool fx_gira(u8 n)                          // o roteiro roda as cores da camada 3?
{
    u8 v; u16 i;
    if (gd_fx[4 * n + 2] != gd_fx[4 * n + 3]) return FALSE;              // so com um conjunto de cores ha lugar para as tres
    for (v = 0; v < 2; v++) if (gd_fx[4 * n + v] != 0xFF)
    {
        const u8 *p = PAL(gd_fx_rot + 2 * gd_fx[4 * n + v]) + 1;
        for (i = 0; i < 200 && *p != 0xFF; i++) { if (*p < 0x80) { p++; continue; } if (*p == 0x8E && (p[1] >> 4 == 2 || p[1] >> 4 == 3) && p[2] == 0x19 && p[3] == 2) return TRUE; p += 1 + dados[*p - 0x80]; }
    }
    return FALSE;
}
void fx_tiles(u16 tile) { F.tile = tile; F.feito_r = 0; }
static const u32 mascara_ate[9] = {0, 0xF0000000, 0xFF000000, 0xFFF00000, 0xFFFF0000, 0xFFFFF000, 0xFFFFFF00, 0xFFFFFFF0, 0xFFFFFFFF};
static u8 maior(void) { const u8 a = F.a_vista & 1 ? F.val[0] & 127 : 0, b = F.a_vista & 2 ? F.val[1] & 127 : 0; return b > a ? 1 : 0; }
static void faz_bloco(u8 b, u8 r, u32 *d)   // bloco b (0: junto do centro, 1: ao lado, 2: embaixo, 3: o canto) de um circulo de raio r
{
    u8 larg[32], y, c, l; const u8 x0 = b & 1 ? 32 : 0, y0 = b & 2 ? 32 : 0; const u32 cc = F.cor_luz * 0x11111111UL; u16 r2 = r * r;
    s16 w = r;
    for (y = 0; y < 32; y++)
    {
        const u8 yy = y0 + y;
        if (yy >= r) { larg[y] = 0; continue; }
        while (w && (u16)(w * w) + (u16)(yy * yy) > r2) w--;
        larg[y] = w > x0 ? min(w - x0, 32) : 0;
    }
    for (c = 0; c < 32; c += 8) for (l = 0; l < 32; l++)
        *d++ = mascara_ate[larg[l] <= c ? 0 : min(larg[l] - c, 8)] & cc & (l & 1 ? 0xF0F0F0F0 : 0x0F0F0F0F);
}
// Os olhos do sapo gigante (80 09, CD:2BFC): 16 bonecos presos a camada 3, 48 pontos para dentro dela. A metade direita e a esquerda espelhada
u16 fx_olhos(u16 n)
{
    static const u8 meio[8][3] = {{0, 0, 0}, {32, 0, 2}, {16, 16, 4}, {32, 16, 6}, {0, 32, 8}, {16, 32, 10}, {0, 48, 12}, {16, 48, 14}};
    s16 x, y; u8 i;
    if (!fx || !F.olho || !c3_sapo(&x, &y)) return n;
    for (i = 0, x += 48; i < 8; i++) { n = golpe_bloco(n, meio[i][2], x + meio[i][0], y + meio[i][1], FALSE); n = golpe_bloco(n, meio[i][2], x + 80 - meio[i][0], y + meio[i][1], TRUE); }
    return n;
}
u16 fx_sprites(u16 n)
{
    const u8 k = maior(), r = min(F.val[k] & 127, 63);
    u8 b; s16 x, y;
    if (!fx || !F.tile || !F.tem || !(F.a_vista & 3) || !(F.soma & 7) || (F.onde & 2) || !(F.luz & 31)) return n;
    if (F.feito_t != F.luz)
    {
        const u8 v = min((F.luz & 31) >> 1, 7) ; u16 c = 0;     // a malha cobre metade dos pontos: a cor vai em dobro
        if (F.luz & 0x20) c |= v << 1;
        if (F.luz & 0x40) c |= v << 5;
        if (F.luz & 0x80) c |= v << 9;
        F.feito_t = F.luz; golpe_cor(c, &F.pal_luz, &b);
        if (b != F.cor_luz) { F.cor_luz = b; F.feito_r = 0; }
    }
    if (F.feito_r != r || F.vez)
    {
        const u8 q = r <= 32 ? 1 : 4; u8 *m = fx_bloco();
        if (F.feito_r != r && !F.vez) { F.vez = q; F.feito_r = r; }
        if (m) { b = --F.vez; if (F.vez >= q) b = F.vez = 0; faz_bloco(b, F.feito_r, (u32 *)m); DMA_queueDma(DMA_VRAM, m, (F.tile + 16 * b) * 32, 256, 2); }
    }
    x = F.val[2 + k]; y = F.val[4 + k];
    for (b = 0; b < (F.feito_r <= 32 ? 1 : 4); b++)
    {
        const s16 dx = b & 1 ? 32 : 0, dy = b & 2 ? 32 : 0; const u16 t = F.tile + 16 * b;
        n = golpe_peca32(n, x + dx, y + dy, TILE_ATTR_FULL(F.pal_luz, 0, 0, 0, t)); n = golpe_peca32(n, x - 32 - dx, y + dy, TILE_ATTR_FULL(F.pal_luz, 0, 0, 1, t));
        n = golpe_peca32(n, x + dx, y - 32 - dy, TILE_ATTR_FULL(F.pal_luz, 0, 1, 0, t)); n = golpe_peca32(n, x - 32 - dx, y - 32 - dy, TILE_ATTR_FULL(F.pal_luz, 0, 1, 1, t));
    }
    return n;
}

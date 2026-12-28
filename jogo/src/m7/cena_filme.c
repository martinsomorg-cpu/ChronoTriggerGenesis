// Toca qualquer cena convertida por ferramentas/filme_md.py: partes de chao (motor de giro) e de fundo, sprites, cores e cargas de video, tudo no relogio da TV.
// Se uma imagem do chao leva 2 ou 3 quadros, a seguinte ja sai na posicao certa: a cena dura o mesmo que no SNES.
#include "bancada.h"
#include "m7_giro.h"
#include "filme.h"
#include "m7_memoria.h"
volatile u16 filme_t, filme_carga, filme_t0; 
#define t0 filme_t0
static const Filme *fi; volatile u16 filme_pula;
void (*filme_toca)(u16 efeito); const u16 *filme_efeitos;     // efeitos que a propria cena toca: pares (quadro, numero do SNES), 65535 no fim; o jogo poe em filme_toca a sua funcao de tocar
const u16 filme_efeitos_26[] = { 46, 0xDB, 408, 0xDA, 661, 0xDB, 840, 0xDA, 1108, 0xDB, 65535 };       // ferramentas/som_cenas.py
// ---- cores e cargas: no intervalo da TV
extern const u8 filme_banco[]; extern const u16 filme_linhas[];       // comuns a todos os filmes (ferramentas/filme_banco.py)
static const u16 *cor_, *ordem_, *escr_, *corr_; static u16 uso_feito, corr_feito, cor_falta; static vu16 dispara[2];
// Linhas que ainda cabem de trabalho neste intervalo. O contador vai de E0 a EA e volta a E5: de E0 a EA conta sempre a menor sobra. Passar do fim faz a tela inteira piscar (a tabela da rolagem perde o comeco do quadro)
#define ULTIMA 0xF9
static u16 folga(void) { u16 v = *(vu8 *)0xC00008; return v < 0xE0 || v >= ULTIMA ? 0 : ULTIMA - (v < 0xEB ? 0xEB : v); }
u16 filme_relogio(void) { return vtimer - t0; }
static void carrega(u16 t, u16 espaco)   // copia pedacos do banco para a memoria de video enquanto houver linhas: so os registradores do DMA, sem as conferencias da SGDK (filme_banco comeca em multiplo de 32: um bloco nunca atravessa os 128 KB)
{
    vu32 *const ctrl = (vu32 *)0xC00004; vu16 *const cw = (vu16 *)0xC00004; const u32 banco = (u32)filme_banco >> 1;
    while (*ordem_ != 65535) {
        const Uso *u = fi->usos + *ordem_; const u16 *c; u16 feito, para, falta; if (u->t > t) return;
        if (!uso_feito) { corr_ = u->corridas; corr_feito = 0; }
        c = corr_; feito = corr_feito; falta = u->n - uso_feito; para = (u->bloco + uso_feito) * 32;
        while (falta) {
            u16 n = c[1] - feito, l = folga(); u32 a;
            if (l < 2 || !espaco) { corr_ = c; corr_feito = feito; uso_feito = u->n - falta; return; }
            l = (l - 1) * 5; if (n > l) n = l; if (n > espaco) n = espaco;
            a = banco + ((u32)(u16)(c[0] + feito) << 4); l = (u16)-(u16)a >> 4; if (l && n > l) n = l;
            *ctrl = 0x94009300 | (u32)(n >> 4) << 16 | (u8)(n << 4); *ctrl = 0x96009500 | (a & 0xFF00) << 8 | (u8)a; *cw = 0x9700 | (u16)(a >> 16);
            dispara[0] = 0x4000 | (para & 0x3FFF); dispara[1] = 0x80 | para >> 14; *cw = dispara[0]; *cw = dispara[1];
            para += n << 5; falta -= n; espaco -= n; feito += n; if (feito == c[1]) { c += 2; feito = 0; }
        }
        uso_feito = 0; ordem_++; filme_carga++;
    }
}
u16 filme_cores_ate;            // as cores deste quadro em diante esperam: sao da parte seguinte, que ainda nao esta na tela
static u16 cor_para;          // as cores deste quadro em diante esperam a imagem do corte (giro)
static bool junto; static u16 adiante;                      // partes sem giro: os sprites copiados neste intervalo sao os do quadro seguinte, e as cores e letras tem de ser do mesmo (senao o credito novo aparece aceso 1 quadro, com as cores do anterior)
void filme_intervalo(u16 espaco)         // espaco: blocos que ainda cabem neste intervalo
{
    u16 t = vtimer - t0 + adiante; vu32 *ctrl = (vu32 *)0xC00004; vu16 *dados = (vu16 *)0xC00000;
    *(vu16 *)ctrl = 0x8F02; if (filme_efeitos && *filme_efeitos <= t && *filme_efeitos != 65535) { if (filme_toca) filme_toca(filme_efeitos[1]); filme_efeitos += 2; }
    while (cor_falta || (cor_[0] <= t && cor_[0] < filme_cores_ate && cor_[0] < cor_para)) {        // de 8 em 8 cores, enquanto houver linhas: o resto da troca fica para o quadro seguinte
        u16 n; if (folga() < 3) break;
        if (!cor_falta) { cor_falta = cor_[1]; cor_ += 2; }
        n = cor_falta > 8 ? 8 : cor_falta; cor_falta -= n; while (n--) { u16 w = *cor_++; *ctrl = 0xC0000000 | ((u32)(u16)((w >> 11 & 0x1E) | (w & 1) << 5 | (w & 16) << 2) << 16); *dados = w; }
    }
    carrega(t, espaco);
    { u16 m = 0; while (escr_[0] <= t && escr_[0] != 65535 && m < 200 && folga() > 4) { const u16 *l = filme_linhas + escr_[2]; u16 n = *l++; *ctrl = VDP_WRITE_VRAM_ADDR((u32)escr_[1]); escr_ += 3; m += (n & 0x7FFF) + 8;
        if (n & 0x8000) { n &= 0x7FFF; while (n--) *dados = *l++; } else { u16 alto = *l++; const u8 *b = (const u8 *)l; while (n--) { u16 x = *b++; if (x) x |= alto; *dados = x; } } } }     // letras e molduras no plano A
}
// ---- sprites: a lista do quadro t, descomprimida
#define ATORES 32
static const u8 *lis_, *rolo_; static u8 *lis_fim; static u16 lis_t, n_at;
// A lista vem apertada (ferramentas/aperto/rolo.py) e abre aos poucos: 1.024 bytes ja lidos ficam atras, que as copias olham, e sempre ha pelo menos ADIANTE bytes abertos a frente (um passo da lista tem no maximo 194)
#define ROLO M7_EM(m7_privada, 3200, u8)         // o fim dela: antes ficam as estrelas (m7_estrelas.c)
#define ADIANTE 200
#define ROLO_FIM (ROLO + M7_PRIVADA - 3200)
static void abre_lista(void)
{
    u8 *f = lis_fim; const u8 *r = rolo_;
    while ((u16)(f - lis_) < ADIANTE) {
        u16 c, n;
        if (f + 128 > ROLO_FIM) { const u16 d = f - 1024 - ROLO, a = (1024 + 3) >> 2; u32 *p = (u32 *)ROLO; const u32 *q = (const u32 *)(ROLO + (d & ~3)); u16 k = a + 1; while (k--) *p++ = *q++; f -= d & ~3; lis_ -= d & ~3; }
        c = *r++;
        if (c < 128) do *f++ = *r++; while (c--);
        else { const u8 *q; n = (c >> 4 & 7) + 3; q = f - ((c & 15) << 8 | *r++) - 1; if (n == 10) n += *r++; while (n--) *f++ = *q++; }
    }
    lis_fim = f; rolo_ = r;
} static struct { u16 uso; s16 x, y; } at[ATORES]; static bool fim_lista;
u16 filme_sprites(u16 t, VDPSprite *l)   // devolve quantos sprites; sempre pelo menos 1
{
    u16 i, n = 0;
    while (!fim_lista) {
        const u8 *q; abre_lista(); q = lis_; if (lis_t + q[0] > t) break; lis_t += *q++; i = *q++; if (i == 254) { fim_lista = TRUE; break; } if (i == 255) { lis_ = q; continue; } n_at = i;       // 255 = so passa o tempo; 254 = fim, e a ultima imagem fica
        for (i = 0; i < n_at; i++) {
            u8 o = *q++; if (!o) continue;
            if (o & 0x80) { at[i].uso = (o & 0x7F) << 8 | q[0]; at[i].x = (q[1] << 1 | q[2] >> 7) - 64; at[i].y = (q[3] | q[4] << 8) - 64; q += 5; }
            else { s8 d = o << 4; at[i].x += d >> 4; at[i].y += (s8)*q++; }
        }
        lis_ = q;
    }
    for (i = n_at; i; i--) {             // o ultimo da lista fica na frente
        const Uso *u = fi->usos + at[i - 1].uso; const u16 *f = u->figura; u16 k = *f++, b = u->bloco; s16 x = at[i - 1].x + 128, y = at[i - 1].y + 128;
        for (; k && n < 64; k--, f += 4) { l[n].y = y + (s16)f[0]; l[n].size = f[1] >> 8; l[n].link = n + 1; l[n].attribut = f[2] + b; l[n].x = x + (s16)f[3]; n++; }
    }
    if (!n) { l[0].y = 0; l[0].size = 0; l[0].attribut = 0; l[0].x = 128; n = 1; }
    l[n - 1].link = 0; return n;
}
// ---- caminhos retos
s16 filme_valor(const Trecho **p, u16 t) { const Trecho *q = *p; while (t >= q[1].t) q++; *p = q; return q->v + (s16)((q->passo * (s32)(t - q->t)) >> 16); }
// ---- chao
#define ADIANTA 7                        // medido contra as fotos do SNES (ferramentas/fase.py): o quadro do meio dos 3 em que a imagem fica na tela
static volatile u16 mapa_a; static volatile s16 sobe; static u16 vistas; static VDPSprite lista[64];
#define SOLTOS 40                        // cena 26: os sprites da cena (ponteiros do painel) andam em todo quadro da TV, sem esperar a imagem do chao; moram da posicao 40 da tabela em diante
// O laco principal descomprime a lista de alguns quadros adiante; no intervalo da TV so se copia a do quadro certo
#define ATRASA 1                         // medido: assim os ponteiros mostram a mesma foto do SNES que o chao
static struct { u16 t, n, mapa; s16 sobe; VDPSprite s[6]; } solto[8]; static u16 solto_t, solto_ini; static u16 mapa_na_tela; static bool soltos; static s16 treme; static const u16 *solto_e;      // e a tremida do painel (plano A), do mesmo quadro que eles, qualquer que seja o horizonte da imagem do chao que esta na tela
static void adianta_soltos(void)
{
    u16 ate = filme_relogio() + 8 - ATRASA, i, t;
    while (solto_t < ate) {
        VDPSprite l_[12]; const u16 k = solto_t & 7; solto[k].t = 0xFFFF; t = solto_t > solto_ini ? solto_t - solto_ini : 0; while (solto_e[3] <= t) solto_e += 3;
        solto[k].n = i = filme_sprites(solto_t, l_); while (--i) l_[i - 1].link += SOLTOS;
        memcpy(solto[k].s, l_, solto[k].n * 8); solto[k].sobe = ((s16)solto_e[1] >> 12) - 56; { const u16 p = l_[0].y ? l_[0].attribut >> 13 & 3 : 0; solto[k].mapa = p == 2 || (p != 3 && solto_e[1] & 0x100) ? 0x28 : 0x30; }      // paleta 2 = ponteiros, so com o painel; 3 = nave e faiscas, so sem ele
        solto[k].t = solto_t++;
    }
}
static void anda_soltos(void)
{
    const u16 t = filme_relogio() - ATRASA, k = t & 7; vu32 *ctrl = (vu32 *)0xC00004, *dados = (vu32 *)0xC00000; const u32 *l = (const u32 *)solto[k].s; u16 i;
    if (solto[k].t != t || folga() < 3) return;
    *ctrl = VDP_WRITE_VRAM_ADDR((u32)0xD000 + SOLTOS * 8);
    if (solto[k].mapa != mapa_na_tela) { *dados = 0; *dados = 128; return; }      // corte de camera: o chao na tela ainda e (ou ja e) o da outra tomada; os sprites esperam
    treme = solto[k].sobe; giro_sobe = treme + giro_na_tela; for (i = solto[k].n * 2; i; i--) *dados = *l++;
}
// Corte de camera na cena 26: a imagem da outra tomada, o plano A e as 30 cores que mudam com ela entram no mesmo intervalo da TV.  Antes, um quadro com as cores trocadas virava faixas de ruido
static volatile u16 corte_n, corte_t; static u16 pedidas;      // numero da imagem do corte (0 = nenhum a caminho), quadro em que ela entra, imagens ja pedidas ao motor
static u16 quadro_do_corte(u16 t)        // a troca das cores mais perto do quadro t
{
    const u16 *p; u16 r = t; SYS_disableInts(); p = cor_ + cor_falta; SYS_enableInts();
    for (; p[0] != 65535 && p[0] <= t + 4; p += 2 + p[1]) if (p[0] + 4 >= t && p[1] >= 20) { r = p[0]; break; }
    return r;
}
static void ve_corte(void)
{
    if (!corte_n) return;
    if ((s16)(giro_imagens - corte_n) >= 0) { corte_n = 0; cor_para = 0xFFFF; } else if ((u16)(filme_relogio() + 1) >= corte_t && giro_pronta()) giro_segura = 0;      // so com a imagem ja toda no video: o intervalo da troca fica livre para as cores
}
static void no_giro(void) { u16 p = giro_parte(); ve_corte(); filme_intervalo(200); if (giro_imagens != vistas) { vistas = giro_imagens; *(vu16 *)0xC00004 = 0x8200 | mapa_a; mapa_na_tela = mapa_a; if (!soltos) giro_sobe = sobe; } if (soltos) { giro_sobe = treme + giro_na_tela; anda_soltos(); } if (!p && folga() > 8) JOY_update(); }
// Nevoa e penumbra sem pontilhado (cena 26). Nevoa: cada grupo de fileiras usa a textura que ja traz o seu branco (cena_26_0_nevoa) e a copia do mapa com a paleta 3, de tons claros. Penumbra: a copia do mapa com a paleta 2, mais escura
typedef struct { u16 livre; u8 nevoa[224], penumbra[224]; u16 sobe[]; } Nevoa;            // por linha: degrau da nevoa (0 a 7), copia do mapa da penumbra (0 ou 2), + 0x40 onde o plano A tapa tudo; sobe: de tres em tres (quadro, linhas que a nevoa ja subiu, linhas que ja desceu; 64 = tudo branco no plano A, chao puro)
extern const u32 cena_26_0_nevoa[]; static u8 nivel[224]; static u32 tapadas[64], nev_tex[3 * 65 + 1];
static void poe_nevoa(const CenaGiro *z, const GiroForma *f, const Nevoa *v, bool nevoa, u16 s, u16 d, bool puro)
{
    u16 y, r, a; const u8 *p = nevoa ? v->nevoa : v->penumbra;
    if (nevoa && !puro) {
        const u16 *g = f->grupos; u32 *l = nev_tex; for (y = r = 0; (a = g[0]); g += 2) {
            u16 h = 0, c, k; while (a--) h += f->alturas[r++];
            c = y + (h >> 1); if (c > 223) c = 223; k = v->nevoa[c >= 112 ? (c - d < 112 ? 112 : c - d) : c + s > 111 ? 111 : c + s] & 7;
            if (k) { *l++ = 1; *l++ = cena_26_0_nevoa[k - 1]; *l++ = cena_26_0_nevoa[k - 1]; } else for (a = 0; a < 3; a++) *l++ = (u32)z->tex[a];
            for (; h; h--, y++) if (y < 224) nivel[y] = k ? 44 : 0;
        }
        *l = 0; giro_nevoa = nev_tex;
    } else { for (y = 0; y < 224; y++) nivel[y] = nevoa ? 0 : (p[y] & 3) * 44; giro_nevoa = 0; }
    for (y = r = 0; r < 64; r++) { u8 k = 0x40; for (a = f->alturas[r]; a; a--, y++) if (y < 224) k &= p[y]; tapadas[r] = k ? 1 : 2; }
    giro_niveis(nivel); giro_ocultas = tapadas;
}
bool filme_corte; static bool q_terra;      // o giro acabou e a parte seguinte e a Terra: a tela fica apagada ate ela trocar o mapa
static void giro(const CenaGiro *z, u16 ini, u16 ate)
{
    const Nevoa *nv = 0; const u16 *ns = 0; u16 qual_ = 0xFFFF; pedidas = corte_n = 0; cor_para = 0xFFFF;
    const Trecho *c[5]; const u16 *e = z->eventos; u16 i, t; GiroCamera g; for (i = 0; i < 5; i++) c[i] = z->caminho[i];
    VDP_setHilightShadow(z->sombra); mapa_a = 0x30; vistas = 0;
    if (z->sobre) { const u16 *s = z->sobre; u16 y; const u16 nt = s[0] & 0x7FFF; if (s[0] & 0x8000) { nv = (const Nevoa *)(s + 17 + 896 + nt * 16); ns = nv->sobe; } PAL_setPalette(PAL1, s + 1, CPU); DMA_doVRamFill(0xA000, 0x1000, 0, 1); DMA_waitCompletion(); VDP_setAutoInc(2); for (y = 0; y < 28; y++) DMA_doDma(DMA_VRAM, (void *)(s + 17 + y * 32), 0xA000 + y * 128, 32, 2); DMA_doDma(DMA_VRAM, (void *)(s + 17 + 896), 513 * 32, nt * 16, 2);
        if (nv) for (y = 0; y < 16; y++) { u16 x, m[64]; for (x = 0; x < 64; x++) m[x] = (y < 8 ? 0x6000 : 0x4000) + (x < 32 ? 1 : 257 - 32) + x + (y & 7) * 32; DMA_doDma(DMA_VRAM, m, VDP_BG_B + ((GIRO_PLANO + (y < 8 ? 11 : 22 - 8) + y) & 31) * 128, 64, 2); }
    }
    soltos = nv != 0; if (nv) { u16 i; for (i = 0; i < 8; i++) solto[i].t = 0xFFFF; solto_t = filme_relogio(); solto_ini = ini; solto_e = e; adianta_soltos(); }
    treme = -56; giro_no_intervalo = no_giro; giro_faixa = 0; giro_metade = 0; giro_liga(z->tex, 1, 257, z->formas[e[1] & 255], e[2]);
    while (!bancada_sai()) {
        t = filme_relogio(); if (t >= ate) break; filme_t = t; t += ADIANTA; if (!nv) i = filme_sprites(t, lista); else adianta_soltos(); t = t > ini ? t - ini : 0; if (t >= z->n) t = z->n - 1;
        if (nv) { const u16 *f = e, v = e[1] & 0x100; while (f[3] <= t + 3) { f += 3; if ((f[1] & 0x100) != v) { if (f[0] > t) t = f[0]; corte_t = quadro_do_corte(ini + f[0]); cor_para = corte_t; giro_segura = pedidas + 1; corte_n = pedidas + 1; break; } } }      // o corte esta perto: ja desenha a outra tomada, que espera pronta
        while (e[3] <= t) e += 3;
        giro_forma(z->formas[e[1] & 255]);
        if (nv) { while (ns[3] <= t) ns += 3; { u16 q = e[1] & 0x100 ? 0x100 + ns[1] + (ns[2] << 9) : e[1] & 255;             if (q != qual_) { qual_ = q; poe_nevoa(z, z->formas[e[1] & 255], nv, (e[1] & 0x100) != 0, ns[1], ns[2] & 63, q >> 15); lista[0].y = 0; lista[0].size = 0; lista[0].attribut = 0; lista[0].x = 128; lista[0].link = SOLTOS; } } i = 1; }
        g.escala = filme_valor(&c[0], t); g.angulo = filme_valor(&c[1], t); g.x = filme_valor(&c[2], t); g.y = filme_valor(&c[3], t) & 1023; g.altura = filme_valor(&c[4], t); g.horizonte = e[2];
        giro_quadro(&g, lista, i); pedidas++; mapa_a = e[1] & 0x100 ? 0x28 : 0x30; sobe = ((s16)e[1] >> 12) + (s16)(e[2] & ~1) - 56;      // valem quando esta imagem aparecer
    }
    giro_segura = 0; giro_espera(); cor_para = 0xFFFF; giro_nevoa = 0; giro_no_intervalo = 0; filme_corte = q_terra;
    if (filme_corte) { while (*(vu8 *)0xC00008 > 187); while (*(vu8 *)0xC00008 < 188); VDP_setEnable(FALSE); }      // a Terra troca o mapa inteiro: apaga a tela na linha 188 (ali os dois lados do corte sao pretos) e troca tudo antes do quadro seguinte
    else if (filme_cores_ate != 0xFFFF) { while (*(vu16 *)0xC00004 & 8); while (!(*(vu16 *)0xC00004 & 8)); }      // a parte seguinte troca tudo neste mesmo intervalo
    giro_desliga(); VDP_setHilightShadow(FALSE); VDP_setBGAAddress(0xC000); VDP_setVerticalScroll(BG_B, 0);
}
bool filme_segura;
u16 filme_para;                 // a cena 2F e a 2E que volta ao roteiro antes dos creditos correrem
bool filme_quadro(u16 ate)               // partes sem giro: espera o intervalo da TV, faz cores, cargas e sprites. FALSE = acabou a parte
{
    u16 n, t = filme_relogio(); filme_t = t; adiante = junto && t < ate; n = filme_sprites(t + 1, lista);
    SYS_disableInts(); while (!(*(vu16 *)0xC00004 & 8)); DMA_doDma(DMA_VRAM, lista, 0xD000, n * 4, 2); return t < ate && t < filme_para;
}
void filme_solta(void) { SYS_enableInts(); JOY_update(); while (*(vu16 *)0xC00004 & 8); }
void cena_filme(const void *p)
{
    const Parte *q; fi = p; bancada_tela(); { u16 i; for (i = 0; i < 64; i++) PAL_setColor(i, 0); }
    cor_ = fi->cores; ordem_ = fi->ordem; escr_ = fi->escritas; uso_feito = cor_falta = 0; rolo_ = fi->lista; lis_ = lis_fim = ROLO; lis_t = 0; n_at = 0; fim_lista = FALSE; filme_carga = 0; filme_cores_ate = cor_para = 0xFFFF;
    if (!fi->partes->tipo && !filme_pula) {      // as figuras do quadro 0 entram com a tela ainda preta: ligar o giro leva uns quadros, e a primeira do 2B chegava tarde
        u16 i; for (i = 0; i < 12 && *ordem_ != 65535 && fi->usos[*ordem_].t < 8; i++) { bool z80; SYS_doVBlankProcess(); z80 = Z80_getAndRequestBus(TRUE); *(vu16 *)0xC00004 = 0x8F02; carrega(7, 200); if (!z80) Z80_releaseBus(); }
    }
    SYS_doVBlankProcess(); t0 = vtimer - filme_pula;
    for (q = fi->partes; q->dados; q++) { if (filme_relogio() >= q->ate) continue; adiante = 0; junto = q->tipo != 5; /* a Black Omen nao tem sprites: os planos dela sao os do quadro atual */ filme_cores_ate = !q->tipo && q[1].dados && q[1].tipo ? q->ate : 0xFFFF; q_terra = !q->tipo && q[1].dados && q[1].tipo == 3; if (!q->tipo) giro(q->dados, q->ini, q->ate); else filme_parte[q->tipo](q->dados, q->ini, q->ate); if (filme_relogio() < q->ate) break; }
    if (!q->dados && filme_segura) while (!bancada_sai()) SYS_doVBlankProcess();       // The End fica na tela ate desligar
    VDP_setEnable(FALSE);
}

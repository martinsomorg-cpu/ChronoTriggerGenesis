// Executa os roteiros das cenas, ja traduzidos no PC por ferramentas/roteiros.py.
// Cada objeto tem 16 funcoes: 0 = preparar e rotina propria, 1 = apertaram A, 2 = encostaram, 3 em diante = chamadas.
// Funcao chamada com prioridade menor (numero) interrompe a outra, que fica guardada na pilha do objeto.
#include "jogo.h"
u8 tunel;
#ifdef MEDE
void marca(u8 k);
#else
#define marca(k)
#endif

u8 mem[1028];
#define LOCAL(n)    mem[0x200 + ((u16)(n) << 1)]
#define L16(n)      (LOCAL(n) | mem[0x201 + ((u16)(n) << 1)] << 8)      // os comandos de 16 bits usam tambem o byte alto
#define MAX_PASSOS  5                       // comandos por vez de cada objeto
#define GRUPO(n)    ((n) == 0 ? lider : (n) <= 2 ? seguidor[(n) - 1] : NADA)      // vaga do grupo -> objeto

static const u8 *cod;
static u8 indo;                             // o grupo esta indo para os lugares marcados
static u8 iniciando, sorteado;              // preparando a cena; posicao na tabela de sorteio (o $F8 do original)
u8 item_num[256], item_qtd[256];            // inventario: item e quantidade de cada vaga (7E2400 e 7E2500 no original)
// botoes do SNES -> Mega Drive (aprovado pelo autor em 15/12/2026): A = A, B = B, X, Y, L = Z, R = C. Fugir da batalha e segurar L e R: o Z e o C ficam um em cima do outro
static const u16 snes_botao[6] = {BUTTON_A, BUTTON_B, BUTTON_X, BUTTON_Y, BUTTON_Z, BUTTON_C};

static u16 funcao(u8 o, u8 f) { return cena->roteiro->funcoes[((u16)o << 4) + f]; }

static void interrompe(Objeto *o, u8 pri, u16 pc)
{
    o->pilha[o->prioridade] = o->pc;
    o->pc = pc; o->prioridade = pri;
    o->ocupado = o->falta = 0;
}

// Chama a funcao de outro objeto. modo 0: so avisa; 1: espera comecar; 2: espera terminar. Devolve TRUE se pode seguir.
static u8 chama(Objeto *de, u8 alvo, u8 fp, u8 modo)
{
    Objeto *o = &obj[alvo];
    u8 pri = fp >> 4 & 7;
    if (modo == 2 && de->chamou)
    {
        if (o->tipo != T_FORA && !o->dorme && o->prioridade <= pri) return FALSE;
        de->chamou = FALSE;
        return TRUE;
    }
    if (alvo == NADA) return TRUE;
    if (modo && o->trava) return FALSE;
    if (o->trava || o->tipo == T_FORA || o->dorme) return TRUE;
    if (pri < o->prioridade)
    {
        interrompe(o, pri, funcao(alvo, fp & 15));
        if (modo == 2) { de->chamou = TRUE; return FALSE; }
        return TRUE;
    }
    if (modo) return FALSE;
    if (pri > o->prioridade && !o->pilha[pri]) o->pilha[pri] = funcao(alvo, fp & 15);
    return TRUE;
}

static void poe16(u8 n, u16 v) { LOCAL(n) = v; mem[0x201 + ((u16)n << 1)] = v >> 8; }

void ganha_item(u8 i)                // CA: mais 1, ate 99; item novo vai para a primeira vaga livre (C1:CFC2) [CERTO]
{
    u16 k, livre = 0xFFFF;
    if (!i) return;
    for (k = 0; k < 256; k++)
    {
        if (item_num[k] == i) { if (item_qtd[k] < 99) item_qtd[k]++; return; }
        if (!item_num[k] && livre == 0xFFFF) livre = k;
    }
    if (livre == 0xFFFF) livre = 0;
    item_num[livre] = i; item_qtd[livre]++;
}

void perde_item(u8 i)
{
    u16 k;
    if (i) for (k = 0; k < 256; k++) if (item_num[k] == i) { if (item_qtd[k] && !--item_qtd[k]) item_num[k] = 0; return; }
}

static u8 tem_item(u8 i) { u16 k; if (i) for (k = 0; k < 256; k++) if (item_num[k] == i) return TRUE; return FALSE; }

static u8 vaga(u8 heroi) { u8 i; for (i = 0; i < 3; i++) if (grupo[i] == heroi) return i; return NADA; }

static u8 compara(u16 a, u16 b, u8 op)
{
    switch (op & 7)
    {
        case 0: return a == b;
        case 1: return a != b;
        case 2: return a > b;
        case 3: return a < b;
        case 4: return a >= b;
        case 5: return a <= b;
        case 6: return (a & b) != 0;
        default: return (a | b) != 0;
    }
}

static void comeca_andar(Objeto *o, u8 curso, u8 vira)
{
    if (vira) o->dir = direcao[curso];
    if (desvia(o))
    {
        curso += 0x30;
        if (vira) o->dir = direcao[curso];
    }
    rumo(o, curso);
}

static u8 centraliza(Objeto *o)             // ultimos passos ate o meio do bloco, 1 pixel por vez
{
    u8 x = o->x & 0xF0, y = o->y & 0xF0;
    o->vx = x == 0x80 ? 0 : x < 0x80 ? 16 : -16;
    o->vy = y == 0xF0 ? 0 : 16;
    if (!o->vx && !o->vy) return FALSE;
    o->falta = 1;
    return TRUE;
}

static u8 vai_bloco(Objeto *o, u8 tx, u8 ty, u8 vira)      // TRUE = chegou
{
    if (o->falta) return FALSE;
    if ((o->x >> 8) == tx && (o->y >> 8) == ty)
    {
        if ((o->destino & 1) && centraliza(o)) { if (vira) anima_andar(o); return FALSE; }
        if (vira) anima_parado(o);
        return TRUE;
    }
    o->falta = o->solta = o->atraso;
    comeca_andar(o, curso_para(o, tx << 8, ty << 8), vira);
    if (vira) anima_andar(o);
    return FALSE;
}

static u8 vai_objeto(Objeto *o, u8 alvo, u8 vira)
{
    const Objeto *a = &obj[alvo];
    s16 dx, dy;
    if (o->falta) return FALSE;
    if (alvo == NADA || a->tipo == T_FORA) { anima_parado(o); return TRUE; }
    dx = (a->x >> 8) - (o->x >> 8); dy = (a->y >> 8) - (o->y >> 8);
    if (abs(dx) < 2 && abs(dy) < 2) { anima_parado(o); return TRUE; }
    o->falta = o->solta = o->atraso;
    comeca_andar(o, curso_para(o, a->x, a->y), vira);
    if (vira) anima_andar(o);
    return FALSE;
}

static u8 trecho(Objeto *o, u8 alvo, u8 n)  // 98: um so trecho de n quadros na direcao do outro (C0:534A) [CERTO]
{
    const Objeto *a = &obj[alvo];
    if (o->ocupado) { if (o->falta) return FALSE; o->ocupado = FALSE; return TRUE; }
    if (alvo == NADA || a->tipo == T_FORA || (abs((a->x >> 8) - (o->x >> 8)) < 2 && abs((a->y >> 8) - (o->y >> 8)) < 2)) { anima_parado(o); return TRUE; }
    o->falta = o->solta = n; o->ocupado = TRUE;
    comeca_andar(o, curso_para(o, a->x, a->y), TRUE);
    anima_andar(o);
    return FALSE;
}

static u8 anda_angulo(Objeto *o, u8 curso, u8 quanto, u8 vira)
{
    if (o->ocupado)
    {
        if (o->falta) return FALSE;
        o->ocupado = FALSE;
        if (vira) anima_parado(o);
        return TRUE;
    }
    if (vira) o->dir = direcao[curso];
    o->solta = 0x80; o->falta = quanto; o->ocupado = TRUE;
    rumo(o, curso);
    if (vira) anima_andar(o);
    return FALSE;
}

static u8 pula(Objeto *o, u8 tx, u8 ty, u8 h)       // 7A x y h: pulo ate o bloco; os quadros saem do lado que muda (C0:4D06) [CERTO]
{
    s16 d; u16 n = 0;
    if (o->ocupado) { if (o->pulo) return FALSE; o->ocupado = FALSE; return TRUE; }
    { const u8 c = o->colide; o->colide = 0; rumo(o, curso_para(o, tx << 8, ty << 8)); o->colide = c; }     // no ar nao desvia de parede
    d = abs((s16)tx - (o->x >> 8));
    if (d && o->vx) n = ((u16)d << 8) / abs(o->vx);
    else
    {
        d = abs((s16)ty - (o->y >> 8));
        if (d && o->vy) n = ((u16)d << 8) / abs(o->vy);
    }
    if (!n) return TRUE;
    o->falta = 0;
    o->pulo = n > 255 ? 255 : n; o->pulo_g = h; o->ocupado = TRUE;
    o->pulo_vy = o->vy - (s16)((o->pulo * h) >> 1);
    return FALSE;
}

static void olha_para(Objeto *o, const Objeto *a)
{
    if ((o->x >> 8) == (a->x >> 8) && (o->y >> 8) == (a->y >> 8))
    {
        Objeto t = *o;                      // no mesmo bloco, vale a posicao fina
        t.x = (o->x & 255) << 8; t.y = (o->y & 255) << 8;
        o->dir = direcao[curso_para(&t, (a->x & 255) << 8, (a->y & 255) << 8)];
    }
    else o->dir = direcao[curso_para(o, a->x, a->y)];
    o->tempo = 0;
}

static u8 anima_vezes(Objeto *o, u8 n, u8 vezes)
{
    if (o->vezes == 1)
    {
        o->vezes = o->passo = o->tempo = 0;
        if (o->anim == NADA) { o->anim = 0; o->modo = A_LIVRE; }
        else o->modo = A_FIXA;
        return TRUE;
    }
    if (o->vezes && o->extra == n) return FALSE;
    anima(o, n, A_VEZES);
    o->vezes = vezes;
    return FALSE;
}

static u8 espera(Objeto *o, u8 n)
{
    if (o->espera >= n) { o->espera = 0; return TRUE; }
    o->espera++;
    return FALSE;
}

// Executa um comando. Devolve FALSE quando o objeto deve passar a vez.
static u8 comando(Objeto *o)
{
    const u8 *p = cod + o->pc, *a = p + 1;
    u16 w;
    u8 n, eu = o->num;
    Objeto *b;
#define SEGUE(t)    do { o->pc += (t); return TRUE; } while (0)
#define CEDE(t)     do { o->pc += (t); return FALSE; } while (0)
#define SE(c, t)    do { if (c) o->pc += (t) + 2; else o->pc = p[t] << 8 | p[(t) + 1]; return TRUE; } while (0)
    switch (*p)
    {
        case 0x00:
            if (o->prioridade >= 7) return FALSE;
            o->pilha[o->prioridade] = 0;
            while (++o->prioridade < 7 && !o->pilha[o->prioridade]);
            o->pc = o->pilha[o->prioridade];
            return TRUE;
        case 0x01: SEGUE(1);
        case 0x02: chama(o, a[0], a[1], 0); SEGUE(3);
        case 0x03: if (chama(o, a[0], a[1], 1)) SEGUE(3); return FALSE;
        case 0x04: if (chama(o, a[0], a[1], 2)) SEGUE(3); return FALSE;
        case 0x05: chama(o, GRUPO(a[0]), a[1], 0); SEGUE(3);
        case 0x06: if (chama(o, GRUPO(a[0]), a[1], 1)) SEGUE(3); return FALSE;
        case 0x07: if (chama(o, GRUPO(a[0]), a[1], 2)) SEGUE(3); return FALSE;
        case 0x08: o->trava = TRUE; SEGUE(1);
        case 0x09: o->trava = FALSE; SEGUE(1);
        case 0x0A: obj[a[0]].tipo = T_FORA; obj[a[0]].visivel = FALSE; if (a[0] == eu) CEDE(2); SEGUE(2);     // tirar a si mesmo para o roteiro dele: a gente da Feira na volta (cena 8, obj22: 0A 2C e o salto para a fala) nao fala sozinha [CERTO: out/t113_s]
        case 0x0B: obj[a[0]].dorme = TRUE; if (a[0] == eu) CEDE(2); SEGUE(2);
        case 0x0C: obj[a[0]].dorme = FALSE; SEGUE(2);
        case 0x0D: o->colide = a[0]; SEGUE(2);
        case 0x0E: o->destino = a[0]; SEGUE(2);
        case 0x0F: o->dir = CIMA; o->tempo = 0; CEDE(1);
        case 0x17: o->dir = BAIXO; o->tempo = 0; CEDE(1);
        case 0x1B: o->dir = ESQ; o->tempo = 0; CEDE(1);
        case 0x1D: o->dir = DIR; o->tempo = 0; CEDE(1);
        case 0xA6: o->dir = a[0] & 3; o->tempo = 0; CEDE(2);
        case 0x1E: obj[a[0]].dir = CIMA; SEGUE(2);
        case 0x1F: obj[a[0]].dir = BAIXO; SEGUE(2);
        case 0x25: obj[a[0]].dir = ESQ; SEGUE(2);
        case 0x26: obj[a[0]].dir = DIR; SEGUE(2);
        case 0xA8: olha_para(o, &obj[a[0]]); CEDE(2);
        case 0xA9: if (GRUPO(a[0]) != NADA) olha_para(o, &obj[lider]); CEDE(2);

        // desvios
        case 0x10: o->pc = a[0] << 8 | a[1]; return TRUE;
        case 0x12: SE(compara(LOCAL(a[0]), a[1], a[2]), 4);
        case 0x13: SE(compara(LOCAL(a[0]) | mem[0x201 + a[0] * 2] << 8, a[1] | a[2] << 8, a[3]), 5);
        case 0x14: SE(compara(LOCAL(a[0]), LOCAL(a[1]), a[2]), 4);
        case 0x16: SE(compara(mem[a[0] | (a[2] & 0x80) << 1], a[1], a[2]), 4);
        case 0x18: SE(mem[0] < a[0], 2);
        case 0x1A: SE(o->resultado == a[0], 2);
        case 0x27: SE(obj[a[0]].na_tela, 2);     // $0F00 (C0:662C): perto da tela, e nao so visivel; na 132 o obj0 so chama os Inimigo3 quando eles entram na tela [CERTO]
        case 0xD2: SE(vaga(a[0]) != NADA, 2);               // o heroi esta no grupo ativo (C2:8C75)
        case 0xCF:                                          // no grupo ou na reserva (C2:8CCF)
            n = vaga(a[0]) != NADA;
            for (w = 0; w < 6; w++) if (reserva[w] == a[0]) n = TRUE;
            SE(n, 2);
        case 0xD3:                                          // o heroi entra no grupo, na primeira vaga livre (C2:8C79); acaba a vez [CERTO]
            for (n = 0; n < 6; n++) if (reserva[n] == a[0]) reserva[n] = NADA;      // sai da reserva
            if (vaga(a[0]) == NADA) for (n = 0; n < 3; n++) if (grupo[n] == NADA) { grupo[n] = a[0]; break; }
            CEDE(2);
        case 0xD4: n = vaga(a[0]); if (n != NADA) sai_do_grupo(n); SEGUE(2);
        case 0x20: LOCAL(a[0]) = grupo[0]; SEGUE(2);
        case 0x24: n = GRUPO(a[0]); LOCAL(a[1]) = n != NADA ? obj[n].dir : 0; SEGUE(3);
        case 0xCA: ganha_item(a[0]); SEGUE(2);
        case 0xCB: perde_item(a[0]); SEGUE(2);
        case 0xC9: SE(tem_item(a[0]), 2);
        case 0x34: case 0x35: case 0x36: case 0x37: case 0x38: case 0x39: SE(botoes & snes_botao[*p - 0x34], 1);      // segurado agora
        case 0x3F: case 0x40: case 0x41: case 0x42: case 0x43: case 0x44:          // apertado desde a ultima pergunta: vale uma vez so
            w = snes_botao[*p - 0x3F]; n = (botoes_desde & w) != 0; botoes_desde &= ~w;
            SE(n, 1);
        case 0x15: SE(compara(L16(a[0]), L16(a[1]), a[2]), 4);

        // memoria
        case 0x19: o->resultado = LOCAL(a[0]); SEGUE(2);
        case 0x21: b = &obj[a[0]]; LOCAL(a[1]) = b->x >> 8; LOCAL(a[2]) = b->y >> 8; SEGUE(4);
        case 0x22: b = &obj[lider]; LOCAL(a[1]) = b->x >> 8; LOCAL(a[2]) = b->y >> 8; SEGUE(4);
        case 0x48:
        {
            const u16 m = a[0] << 8 | a[1];
            if (m >= 0x800) { b = &obj[a[1]]; LOCAL(a[2]) = b->tipo; SEGUE(4); }   // 7E1100 = o tipo do objeto, o mesmo do nosso (0 a 2 grupo, 4 gente, 5 inimigo, 7 sem desenho, 80 fora) [CERTO: lido no SNES na 132 e na 203]
            LOCAL(a[2]) = m < 0x404 ? mem[m] : grupo[m - 0x404] == NADA ? 0x80 : grupo[m - 0x404];   // 404 a 406: as vagas do grupo (7E2980) [CERTO]
            SEGUE(4);
        }
        case 0x4A: mem[a[0] << 8 | a[1]] = a[2]; SEGUE(4);
        case 0x4C: mem[a[0] << 8 | a[1]] = LOCAL(a[2]); SEGUE(4);
        case 0x4F: LOCAL(a[1]) = a[0]; SEGUE(3);
        case 0x49: LOCAL(a[0]) = cena_anterior; mem[0x201 + ((u16)a[0] << 1)] = cena_anterior >> 8; SEGUE(2);     // 49 7E0105: a cena de onde o grupo veio (SNES $0105)
        case 0x51: LOCAL(a[1]) = LOCAL(a[0]); SEGUE(3);
        case 0x53: LOCAL(a[2]) = mem[a[0] | (a[1] & 1) << 8]; SEGUE(4);
        case 0x56: mem[a[1] | (a[2] & 1) << 8] = a[0]; SEGUE(4);
        case 0x5A: mem[0] = a[0]; SEGUE(2);
        case 0x5B: LOCAL(a[1]) += a[0]; SEGUE(3);
        case 0x5D: LOCAL(a[1]) += LOCAL(a[0]); SEGUE(3);
        case 0x5F: LOCAL(a[1]) -= a[0]; SEGUE(3);
        case 0x61: LOCAL(a[1]) -= LOCAL(a[0]); SEGUE(3);
        case 0x63: LOCAL(a[1]) |= 1 << (a[0] & 7); SEGUE(3);
        case 0x64: LOCAL(a[1]) &= ~(1 << (a[0] & 7)); SEGUE(3);
        case 0x65: mem[a[1] | (a[0] & 0x80) << 1] |= 1 << (a[0] & 7); SEGUE(3);
        case 0x66: mem[a[1] | (a[0] & 0x80) << 1] &= ~(1 << (a[0] & 7)); SEGUE(3);
        case 0x67: LOCAL(a[1]) &= a[0]; SEGUE(3);
        case 0x69: LOCAL(a[1]) |= a[0]; SEGUE(3);
        case 0x6B: LOCAL(a[1]) ^= a[0]; SEGUE(3);
        case 0x71: LOCAL(a[0])++; SEGUE(2);
        case 0x73: LOCAL(a[0])--; SEGUE(2);
        case 0x75: LOCAL(a[0]) = 1; SEGUE(2);
        case 0x77: LOCAL(a[0]) = 0; SEGUE(2);
        case 0x58: mem[a[1] << 8 | a[2]] = LOCAL(a[0]); SEGUE(4);
        case 0x7F: LOCAL(a[0]) = sorteio[++sorteado]; SEGUE(2);
        case 0x6F: LOCAL(a[1]) = a[0] ? LOCAL(a[1]) >> a[0] : 0; SEGUE(3);
        case 0x72: poe16(a[0], L16(a[0]) + 1); SEGUE(2);
        case 0x60: poe16(a[2], L16(a[2]) - (a[0] | a[1] << 8)); SEGUE(4);
        case 0x5E: poe16(a[1], L16(a[1]) + L16(a[0])); SEGUE(3);

        // personagem
        case 0x57:                                          // heroi: so aparece se estiver no grupo
            n = vaga(a[0]);
            if (n == NADA) { o->tipo = T_FORA; o->visivel = FALSE; SEGUE(3); }
            objeto_carrega(o, T_LIDER + n, a[1]);
            o->atraso = 1; o->colide = 0;
            if (!n) lider = eu;
            else                                            // nasce em cima do lider, como no original (C0:4366)
            {
                seguidor[n - 1] = eu;
                if (lider != NADA && iniciando) { o->x = obj[lider].x; o->y = obj[lider].y; o->dir = obj[lider].dir; }
            }
            hist_ab = hist_ac = hist_ad = 0;
            SEGUE(3);
        case 0x82: objeto_carrega(o, T_FIXO + a[0], a[1]); SEGUE(3);
        case 0x83: objeto_carrega(o, T_INIMIGO, a[0]); batalha_inscreve(eu, a[1], a[2]); SEGUE(4);     // inimigo a[1] na vaga a[2] da batalha
        case 0xD8: if (!batalha_vez(a[0] | a[1] << 8)) return FALSE; SEGUE(3);       // batalha: o roteiro espera ela acabar
        case 0x7C: obj[a[0]].visivel = TRUE; obj[a[0]].oculto = FALSE; CEDE(2);
        case 0x7D: obj[a[0]].visivel = FALSE; CEDE(2);
        case 0x90: o->visivel = TRUE; o->oculto = FALSE; CEDE(1);
        case 0x91: o->visivel = FALSE; o->oculto = TRUE; CEDE(1);
        case 0x84: o->solido = a[0]; SEGUE(2);
        case 0x87: o->atraso = o->conta = a[0] + 1; SEGUE(2);
        case 0x89: o->vel = a[0]; SEGUE(2);
        case 0x8A: o->vel = LOCAL(a[0]); SEGUE(2);
        case 0x8B: objeto_poe(o, a[0], a[1]); SEGUE(3);
        case 0x8C: w = o->x & 255; objeto_poe(o, LOCAL(a[0]), LOCAL(a[1])); o->x = (o->x & ~255) | w; SEGUE(3);      // o x fino fica
        case 0x88:                                          // cores do proprio desenho (C0:4892)
            if (!a[0]) { cor_volta(o); SEGUE(2); }
            n = a[0] & 0xF0;
            if (n == 0x20 || n == 0x30) { cor_gira(o, n, a[1], a[2]); SEGUE(4); }
            if (n == 0x40 || n == 0x50) { cor_some(o, a[0], a[1], a[2], a[3]); SEGUE(5); }      // a Hero2 clareando antes de sumir (122)
            if (n >= 0x80) { w = a[1] | a[2] << 8; cor_poe(o, a[0] & 15, a + 3, (w - 2) >> 1); o->pc += 2 + w; return TRUE; }
            SEGUE(2);
        case 0xFF:                                          // FF 90 x y r: janela redonda (iris do teletransporte); FF 91 fecha. FF 80/81: tunel (na troca de cena, main.c)
            if (a[0] == 0x80 || a[0] == 0x81) SEGUE(2);     // tunel: tocado na troca de cena (o DD antes dele ja o viu)
            // no SNES a janela cresce 1 ponto por quadro ate o raio (e fecha do mesmo jeito): aqui ela abre inteira na metade do caminho,
            // porque recortar o redemoinho a cada raio nao cabe no 68000 [CERTO: out/pp_s2.png, raio 1 a 32 em 32 quadros]
            if (a[0] == 0x90) { circulo_x = a[1]; circulo_y = a[2]; circulo_r = a[3]; circulo_vai = TRUE; circulo_muda = circulo ? 0 : a[3] / 2; SEGUE(5); }
            circulo_vai = FALSE; circulo_muda = circulo ? circulo_r / 2 : 0; SEGUE(2);
        case 0xF9: restaura(1); SEGUE(1);
        case 0xFA: restaura(2); SEGUE(1);
        case 0xD1: for (n = 0; n < 6; n++) if (reserva[n] == a[0]) reserva[n] = NADA; SEGUE(2);      // sai da reserva (C0:38D3, C2:8004 com A = 5) [SUPOSICAO: o nome; a ordem dos comandos de grupo]
        case 0xF8: restaura(3); SEGUE(1);                                // enche HP e MP (C2 6 e 7): ainda sem atributos (sessao 3); o carry de antes fica, e o objeto segue (C2:8C36 PHP/PLP)
        case 0x8D: o->x = a[0] | a[1] << 8; o->y = a[2] | a[3] << 8; frente_parado(o); SEGUE(5);      // como o 8B, acerta quem fica na frente (a moca sentada no chafariz da cena 5, conferida no SNES)
        case 0x8E:
            o->prio_fixa = !(a[0] & 0x80);
            o->lista = a[0] & 0x80 ? 0 : a[0] & 0x0C;      // C0:B334: 8 vai para a lista da frente (OAM 0x720), 4 para a de tras (0x8A0) [CERTO]
            o->atras = o->prio_fixa && (a[0] & 3) < 2 && (a[0] >> 4 & 3) < 2 && !(cena->elenco[o->elenco].pal & 0x40);   // o cobertor do quarto (pal 0x40) ja e o cenario por cima do Hero1: no SNES ele apaga o Hero1 por estar antes na lista de sprites
            if (o->prio_fixa) { o->cima = (a[0] & 3) == 3; o->baixo = (a[0] >> 4 & 3) == 3; }
            else frente_parado(o);
            // so uma metade atras (8E 12: soldados sentados da 123, so o capacete aparece sobre a cadeira) [CERTO: foto do SNES, out/coz2d.png]
            o->some = o->prio_fixa && !o->atras && !(cena->elenco[o->elenco].pal & 0x40) ? ((a[0] & 3) < 2) | ((a[0] >> 4 & 3) < 2) << 1 : 0;
            SEGUE(2);

        // movimento
        case 0x92: if (anda_angulo(o, a[0], a[1], TRUE)) SEGUE(3); return FALSE;
        case 0x9C: if (anda_angulo(o, a[0], a[1], FALSE)) SEGUE(3); return FALSE;
        case 0x96: if (vai_bloco(o, a[0], a[1], TRUE)) SEGUE(3); return FALSE;
        case 0x97: if (vai_bloco(o, LOCAL(a[0]), LOCAL(a[1]), TRUE)) SEGUE(3); return FALSE;
        case 0x9D: if (anda_angulo(o, LOCAL(a[0]), LOCAL(a[1]), FALSE)) SEGUE(3); return FALSE;
        case 0x98: if (trecho(o, a[0], a[1])) SEGUE(3); return FALSE;
        case 0xA0: if (vai_bloco(o, a[0], a[1], FALSE)) SEGUE(3); return FALSE;
        case 0x94: if (vai_objeto(o, a[0], TRUE)) SEGUE(2); return FALSE;
        case 0x9E: if (vai_objeto(o, a[0], FALSE)) SEGUE(2); return FALSE;
        case 0x95: if (vai_objeto(o, GRUPO(a[0]), TRUE)) SEGUE(2); return FALSE;
        case 0x9F: if (vai_objeto(o, GRUPO(a[0]), FALSE)) SEGUE(2); return FALSE;
        case 0xB5: vai_objeto(o, a[0], TRUE); return FALSE;
        case 0xB6: vai_objeto(o, GRUPO(a[0]), TRUE); return FALSE;
        case 0xAF:                                          // o mesmo do B0 uma vez e passa a vez (C0:2FFD chama o B0 e soma 1; o B0 sempre sai com CLC) [CERTO]
            if (eu == lider) { jogador_anda(o); encosta(); }
            else if (o->tipo == T_GRUPO1 || o->tipo == T_GRUPO2) segue(o, o->tipo - T_GRUPO1);
            CEDE(1);
        case 0xB0:
            if (eu == lider) { marca(12); jogador_anda(o); marca(13); encosta(); marca(14); }
            else if (o->tipo == T_GRUPO1 || o->tipo == T_GRUPO2) segue(o, o->tipo - T_GRUPO1);
            return FALSE;
        case 0xD9:                                          // cada um do grupo vai para o seu lugar (x, y de cada vaga; bit 7 = para onde olha)
        {
            static u8 chegou;
            u8 k, falta = FALSE;
            if (!indo)
            {
                if (!obj[lider].prioridade) return FALSE;
                for (k = 0; k < 3; k++)
                    if (GRUPO(k) != NADA) { b = &obj[GRUPO(k)]; if (b->prioridade) interrompe(b, 0, 0); b->dorme = TRUE; }
                indo = TRUE; chegou = 0;
                o->conta = 1; return FALSE;     // o grupo anda a cada quadro, mesmo se quem manda roda de 4 em 4 (chegada na cena 8: 1 passo por quadro no SNES; rota da 130: 3985 -> 3719, SNES 3481) [CERTO: out/pt_s.txt]
            }
            for (k = 0; k < 3; k++)
            {
                u8 vel;
                if (GRUPO(k) == NADA || (chegou >> k & 1)) continue;
                b = &obj[GRUPO(k)];
                vel = b->vel; b->vel = 64; b->colide = 0;
                n = vai_bloco(b, a[2 * k] & 0x7F, a[2 * k + 1] & 0x7F, TRUE);
                b->vel = vel;
                if (!n) { falta = TRUE; continue; }
                b->dir = (a[2 * k] & 0x80 ? 2 : 0) | (a[2 * k + 1] & 0x80 ? 1 : 0);
                b->prioridade = 7; b->pc = b->pilha[7]; b->dorme = FALSE;
                chegou |= 1 << k;
            }
            if (falta) { o->conta = 1; return FALSE; }
            indo = 0;
            CEDE(7);
        }
        case 0xDA: explora = TRUE; CEDE(1);

        // animacao
        case 0xAA: anima(o, a[0], A_FIXA); SEGUE(2);
        case 0xB3: anima(o, 0, A_FIXA); SEGUE(1);
        case 0xB4: anima(o, 1, A_FIXA); SEGUE(1);
        case 0xAE: o->anim = o->passo = o->tempo = o->vezes = 0; o->modo = A_LIVRE; SEGUE(1);
        case 0xAB: if (anima_vezes(o, a[0], 2)) SEGUE(2); return FALSE;
        case 0xB7: if (anima_vezes(o, a[0], a[1] + 1)) SEGUE(3); return FALSE;
        case 0xAC: anima(o, a[0], A_POSE); CEDE(2);

        // tempo
        case 0xAD: if (espera(o, a[0])) SEGUE(2); return FALSE;
        case 0xB9: if (espera(o, 4)) SEGUE(1); return FALSE;
        case 0xBA: if (espera(o, 8)) SEGUE(1); return FALSE;
        case 0xBC: if (espera(o, 16)) SEGUE(1); return FALSE;
        case 0xBD: if (espera(o, 32)) SEGUE(1); return FALSE;
        case 0xB1: CEDE(1);
        case 0xB2: return FALSE;

        // falas
        case 0xBB: case 0xC1: case 0xC2: case 0xC0: case 0xC3: case 0xC4:
            if (fala_estado) return FALSE;
            if (o->falando) { o->falando = FALSE; if (*p == 0xC0 || *p == 0xC3 || *p == 0xC4) o->resultado = escolhida; SEGUE(*p == 0xBB || *p == 0xC1 || *p == 0xC2 ? 3 : 4); }
            o->falando = TRUE;
            fala(a[0] << 8 | a[1], o, *p == 0xC1 || *p == 0xC3 ? 1 : *p == 0xC2 || *p == 0xC4 ? 2 : 0, *p == 0xC0 || *p == 0xC3 || *p == 0xC4 ? a[2] : 0);
            fala_solta = *p == 0xBB && o->prioridade == 7 && o->num >= 8;     // SNES 203: o Inimigo3 canta e o Hero1 sobe com a caixa aberta (out/pc203.py) [CERTO]; a regra geral [SUPOSICAO]
            return FALSE;

        // cena
        case 0xDC: case 0xDD: case 0xDE: case 0xDF: case 0xE0: case 0xE1:
            w = a[0] | a[1] << 8;
            muda_cena(w & 0x1FF, w >> 9 & 3, w >> 11 & 3, a[2], a[3]);
            {                                               // FF 80/81 logo depois (o original segue o roteiro ate a troca): viagem pelo tunel do tempo
                u16 q = o->pc + 5, k;           // segue o roteiro traduzido: salto (10 hh ll) e musica (EA n)
                for (k = 0; k < 6; k++)
                {
                    const u8 *c = cod + q;
                    if (c[0] == 0xFF && (c[1] == 0x80 || c[1] == 0x81)) { tunel = TRUE; break; }
                    if (c[0] == 0x10) q = c[1] << 8 | c[2];
                    else if (c[0] == 0xEA) { if (c[1] != 55 || cena->numero != 8) toca_musica(c[1]); q += 2; }     // a 55 no tunel da volta (113), como no SNES; na Feira ela nao muda nada [CERTO: out/mt113_s.txt]
                    else break;
                }
            }
            CEDE(5);
        case 0xE3: explora = a[0]; SEGUE(2);
        case 0xE7: if (camera_vai(a[0], a[1])) SEGUE(3); return FALSE;
        case 0xE4: case 0xE5:               // bit 7: so os bits da mascara (cozinha da 123: prato e comida do soldado, cada um por si)
            if ((a[0] & 0xC0) == 0x40)       // copia na hora (130): origem x, y, largura, altura e destino, em blocos (rola.c)
            {
                if (*p == 0xE5 && cena->rola) { rola_copia2(a); CEDE(8); }
                copia_blocos(a[1], a[2], a[3], a[4], a[5], a[6]);
                if (*p == 0xE4) SEGUE(8); CEDE(8);
            }
            n = a[0] & 0x80 ? (estado & ~(a[0] >> 3 & 7)) | (a[0] & 7) : a[0];
            // E5 com rolagem (C0, medido na porta da 120 no SNES): trava o jogador no quadro seguinte, leva a camera ao ponto da entrada da cena
            // (centrada no bloco do lider), 1 ponto por quadro, e so entao troca o desenho; o roteiro segue andando [CERTO: out/desloca.py, quadros 181 a 203]
            if (*p == 0xE5 && cena->rola) { rola_copia(n, a[1], a[2], a[3], a[4], a[5]); CEDE(7); }
            mostra_estado(n);
            if (*p == 0xE4) SEGUE(7); CEDE(7);
        case 0xF0:                          // na entrada da cena o original sempre acende 1 ponto por quadro
            clareia(a[0] >> 4, !(a[0] & 15) ? 0 : quadros_jogo < 16 ? 1 : (a[0] & 15) + 1); CEDE(2);
        case 0xF2: if (clareando()) return FALSE; CEDE(1);

        case 0xE2:                          // o destino vem da memoria: cena, x, y, direcao
            muda_cena(LOCAL(a[0]), LOCAL(a[3]) & 3, LOCAL(a[3]) >> 2 & 3, LOCAL(a[1]), LOCAL(a[2])); CEDE(5);
        case 0xC8: if (a[0] >> 6 == 3) da_nome(a[0] & 7); else if (a[0] >> 6 == 2) loja_jogo(a[0] & 0x3F); CEDE(2);     // C0+: nome; 80+: loja (parte 11)
        case 0x55: LOCAL(a[0]) = mem[0]; SEGUE(2);
        case 0xCC: SE(ouro >= (u16)(a[0] | a[1] << 8), 3);
        case 0xCD: ouro += (u16)(a[0] | a[1] << 8); if (ouro > 9999999UL) ouro = 9999999; SEGUE(3);
        case 0xCE: w = a[0] | a[1] << 8; ouro = ouro > w ? ouro - w : 0; SEGUE(3);

        // som
        case 0xE8: efeito(a[0]); CEDE(2);
        case 0xEA: if (a[0] != 55 || cena->numero != 8) toca_musica(a[0]); CEDE(2);     // no Maquina1 da Feira o SNES segue com a 24 depois do EA 37 (gravado, 15/12); na 113 ele toca a 55 [CERTO: out/mt113_s.txt]
        case 0xEB: volume_musica(a[0], a[1]); CEDE(3);
        case 0xED: CEDE(1);
        case 0xEE: if (vinheta_tocando()) return FALSE; CEDE(1);         // espera a musica curta do EC 14 acabar (C0:3CC5) [CERTO]
        case 0xEC: toca_vinheta(a[0]); CEDE(2);                            // EC 14 n: musica curta por cima (C0:3C98)
        case 0x2E: cor_tela(a[0], a[1], a[2], a[3], a[4]); SEGUE(6);      // so 4X/5X chegam aqui (roteiros.py)
        case 0xF1: pinta_tela(a[0], a[0] ? a[1] : 0); if (a[0] && a[1]) CEDE(3); if (a[0]) SEGUE(3); SEGUE(2);     // C0:3D07 [CERTO]
        case 0xF3: if (pintando()) return FALSE; CEDE(1);
        case 0x7A: if (pula(o, a[0], a[1], a[2])) SEGUE(4); return FALSE;
        default: SEGUE(1);
    }
}

static u8 toque_agora = NADA;
void encosta(void)                          // o jogador empurrou alguem: a pessoa pode reagir
{
    Objeto *o = &obj[encostado];
    if (encostado == NADA || o->trava || o->tipo == T_FORA || o->dorme || o->prioridade < 3) return;
    interrompe(o, 2, funcao(encostado, 2));
    toque_agora = encostado;                // roda ja neste quadro, de novo no seguinte e depois no compasso dele (porta da 120: SNES nos quadros 180, 181 e 185) [CERTO]
    o->conta = 1;
}

// Bau na frente (C0:1DF4): olhando para cima, o bloco de cima ou o de dois acima; para baixo, esquerda e direita, o vizinho. Fechado: liga o bit
// em 7F0001, som 101 (C0:1BA7, comando 19 com o lado), da o item ou o ouro e mostra a mensagem [CERTO: 123, 200, out/bau_*_s]
static u8 abre_bau(const Objeto *c)
{
    const u8 bx = c->x >> 8, by = c->y >> 8;
    u8 k = c->dir == CIMA ? (bau_da_frente(bx, by - 1) ?: bau_da_frente(bx, by - 2)) : c->dir == BAIXO ? bau_da_frente(bx, by + 1) :
           bau_da_frente(c->dir == ESQ ? bx - 1 : bx + 1, by);
    const u16 *b;
    if (!k) return FALSE;
    b = bau_dados(k);
    if (mem[1 + (b[1] >> 3)] >> (b[1] & 7) & 1) { fala(FALA_VAZIO, c, 0, 0); return TRUE; }     // ja aberto: "Empty!", sem som [CERTO: out/bau_123v_s; o som, SUPOSICAO pela fila]
    mem[1 + (b[1] >> 3)] |= 1 << (b[1] & 7);
    bau_desenha(k); efeito(101);
    if (b[2] & 0x8000) { const u16 g = (b[2] & 0x7FFF) << 1; ouro += g; mem[0x400] = g; mem[0x401] = g >> 8; fala(FALA_OURO, c, 0, 0); }
    else if (!(b[2] & 0x4000)) { ganha_item(b[2] & 0xFF); mem[0x200] = b[2]; fala(FALA_BAU, c, 0, 0); }
    return TRUE;
}

void conversa(void)                         // botao A: quem esta logo a frente responde
{
    const Objeto *c = &obj[lider];
    Objeto *o;
    u8 i = encostado;
    if (!explora || fala_estado || clareando() || lider == NADA || trava_jogador) return;
    if (abre_bau(c)) return;
    if (i == NADA || !obj[i].visivel)
    {
        for (i = n_obj - 1; i; i--)
        {
            s16 dx = obj[i].x - c->x, dy = obj[i].y - c->y, t;
            if (i == lider || !obj[i].visivel || obj[i].tipo == T_FORA) continue;
            if (c->dir >= ESQ) { t = dx; dx = dy; dy = t; }
            if (c->dir == CIMA || c->dir == ESQ) dy = -dy;
            if (dy >= 0 && dy < 0x1C0 && abs(dx) < 0xC0) break;
        }
        if (!i) return;
    }
    o = &obj[i];
    if (o->trava || o->tipo == T_FORA || o->dorme || o->prioridade < 2) return;
    interrompe(o, 1, funcao(i, 1));
    o->conta = 0;
}

void roteiros_inicia(void)                  // roda a preparacao de cada objeto e a do cenario
{
    u16 i, f, max;
    cod = cena->roteiro->codigo;
    memset(&mem[0x200], 0, 0x200);
    n_obj = cena->roteiro->objetos;
    indo = 0; lider = seguidor[0] = seguidor[1] = NADA; explora = iniciando = TRUE; botoes_desde = 0;
    for (i = 0; i <= n_obj; i++)
    {
        Objeto *o = &obj[i < n_obj ? i : 0];
        u16 volta = o->pc;
        if (i < n_obj && o->tipo == T_FORA) continue;
        f = funcao(i < n_obj ? i : 0, i < n_obj ? 0 : 1);       // por ultimo, a funcao 1 do objeto 0: arruma o mapa
        for (o->pc = f, max = 400; cod[o->pc] && max; max--) comando(o);
        o->pc++;
        if (i == n_obj) { o->pc = volta; o->ocupado = o->falta = 0; }
    }
    iniciando = FALSE;
}

#if defined(PERFIL) || defined(MEDE)
volatile u8 cmd_conta[MAX_OBJ], cmd_op[MAX_OBJ], cmd_pri[MAX_OBJ];
#endif
void roteiros_roda(void)
{
    static u8 prontos[MAX_OBJ];
    u16 i, n = 0;
    Objeto *o = obj;
    lider_andou = FALSE;                    // o lider marca de novo se andar neste quadro
    cores_quadro();
    for (i = 0; i < n_obj; i++, o++)        // primeiro decide de quem e a vez, depois executa
    {
        if (o->tipo == T_FORA || o->dorme) continue;
        if (o->conta && --o->conta) continue;
        o->conta = o->atraso;
        prontos[n++] = i;
        if (i == lider) { u16 k = n - 1; for (; k; k--) prontos[k] = prontos[k - 1]; prontos[0] = i; }
    }
    for (i = 0; i < n; i++)
    {
        u8 k = MAX_PASSOS;
        o = &obj[prontos[i]];
        if (o->dorme || o->tipo == T_FORA) continue;    // dormiu ou saiu neste quadro por outro (D9 poe o grupo para dormir com o pc 0: rodar ali levava a Hero2 e a Hero3 para o canto da 113) [CERTO: out/pt113_m.txt]
        if (cod[o->pc] == 0xB2 && i) continue;      // B2 so passa a vez (o mais comum: gente parada); a chamada custava ~900 ciclos cada
#if defined(PERFIL) || defined(MEDE)
        cmd_op[prontos[i]] = cod[o->pc]; cmd_pri[prontos[i]] = o->prioridade;
        while (k-- && (cmd_conta[prontos[i]]++, comando(o)));
#else
        while (k-- && comando(o));
#endif
        if (!i)
        {
            marca(10);
            if (toque_agora != NADA)        // o lider (o primeiro) acabou de tocar alguem: entra na lista deste quadro, se ja nao estava
            {
                u16 j;
                for (j = 1; j < n && prontos[j] != toque_agora; j++);
                if (j == n && obj[toque_agora].tipo != T_FORA && !obj[toque_agora].dorme) prontos[n++] = toque_agora;
                toque_agora = NADA;
            }
        }
    }
}

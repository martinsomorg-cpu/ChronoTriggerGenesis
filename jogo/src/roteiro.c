// tamanho:
#pragma GCC optimize ("O2", "no-tree-loop-distribute-patterns")
// Executa os roteiros das cenas, ja traduzidos no PC por ferramentas/roteiros.py.
// Cada objeto tem 16 funcoes: 0 = preparar e rotina propria, 1 = apertaram A, 2 = encostaram, 3 em diante = chamadas.
// Funcao chamada com prioridade menor (numero) interrompe a outra, que fica guardada na pilha do objeto.
#include "jogo.h"
#include "regras.h"
#include "tabelas_rom.h"
u8 tunel;
#ifdef MEDE
void marca(u8 k);
#else
#define marca(k)
#endif

u8 mem[1082];                               // 0x406 em diante: 7E027E a 7E02B0, onde a Epoch esta e o estado do voo (guardado; o mapa-mundi ainda nao le)
#define LOCAL(n)    mem[0x200 + ((u16)(n) << 1)]
#define L16(n)      (LOCAL(n) | mem[0x201 + ((u16)(n) << 1)] << 8)      // os comandos de 16 bits usam tambem o byte alto
#define FIM_D9      2
#define MAX_PASSOS  5                       // comandos por vez de cada objeto
#define GRUPO(n)    ((n) == 0 ? lider : (n) <= 2 ? seguidor[(n) - 1] : NADA)      // vaga do grupo -> objeto

static const u8 *cod;
static u8 indo;                             // o grupo esta indo para os lugares marcados
u8 sorteado;                                // posicao na tabela de sorteio ($01F8 do original): serve ao 7F e a quem bate na parede
static u8 iniciando;              // preparando a cena; posicao na tabela de sorteio (o $F8 do original)
u8 item_num[256], item_qtd[256];            // inventario: item e quantidade de cada vaga (7E2400 e 7E2500 no original)
// botoes do SNES -> Mega Drive (aprovado pelo autor em 15/12/2026): A = A, B = B, X, Y, L = Z, R = C. Fugir da batalha e segurar L e R: o Z e o C ficam um em cima do outro
static const u16 snes_botao[6] = {BUTTON_A, BUTTON_B, BUTTON_X, BUTTON_Y, BUTTON_Z, BUTTON_C};

static u8 quem_obj[7];                       // o objeto de cada heroi nesta cena, esteja ou nao no grupo
static u16 funcao(u8 o, u8 f)                // as 16 funcoes vem magras: so as que mudam em relacao a anterior (converter.py, funcoes_magras)
{
    const u16 *q = cena->roteiro->funcoes; u16 m;
    for (q += q[o], m = *q >> 1; f--; m >>= 1) if (m & 1) q++;
    return q[1];
}

static void interrompe(Objeto *o, u8 pri, u16 pc)
{
    o->pilha[o->prioridade] = o->pc;
    o->pc = pc; o->prioridade = pri;
    o->ocupado = o->falta = 0;
}

// O trecho da ROM que leva um companheiro ate o lider (C0:5D37), com os saltos no nosso formato: para o controle, vel 40, 0D 00, 0E 02, AE, vai ate o lider, conta mais um em 7F03FE
// e espera a conta chegar a 3 para devolver o controle.
#define TRECHO 0xFF00
static const u8 trecho_rom[] = {ROM_TRECHO, 0xFF, 24, 0xE3, 1, 0, 0x10, 0xFF, 15,
    0xFF, 0x9D, 0};                          // o empurrao (7F377F: 96 x y, FF 9D, 00): aqui o FF 9D ja anda ate emp_bx, emp_by
#define TRECHO_EMPURRAO (TRECHO + 27)
static u8 emp_bx = NADA, emp_by;             // para onde vai quem foi empurrado; NADA = ninguem (bit 1 do $0154)
#define NO_PC(o) ((o)->pc >= TRECHO ? trecho_rom + ((o)->pc - TRECHO) : cod + (o)->pc)
void grupo_reune(void)                      // C0:034B e C0:345A
{
    u8 k;
    if (seguidor[0] == NADA) { explora = TRUE; return; }
    mem[0x3FE] = seguidor[1] == NADA ? 2 : 1; mem[0x3FF] = 0;
    for (k = 0; k < 2; k++) if (seguidor[k] != NADA) interrompe(OBJP(seguidor[k]), 0, TRECHO);
}

// Chama a funcao de outro objeto. modo 0: so avisa; 1: espera comecar; 2: espera terminar. Devolve TRUE se pode seguir.
static u8 chama(Objeto *de, u8 alvo, u8 fp, u8 modo)
{
    Objeto *o = OBJP(alvo);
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
    if (!i || i == 0x5A || i == 0x7B || i == 0x94) return;      // os "sem nada" de cada tipo nunca entram na bolsa (C2, Menu_AddItem)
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

// O 0B liga o bit 7 do proprio compasso ($1000). Quem ja estava na fila do quadro ainda roda uma vez, e esse passo dura 128 quadros a mais, sem
// parar na divisa do bloco: a gente da 119 desliza pelo mapa [CERTO: C0:5A46 nao confere $1000 nem $1100 de quem ja esta na fila; medido na 119]
#define PASSOS(o)   ((o)->atraso | ((o)->dorme ? 0x80 : 0))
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
    if (*(const u8 *)&o->x == tx && *(const u8 *)&o->y == ty)
    {
        if ((o->destino & 1) && centraliza(o)) { if (vira) anima_andar(o); return FALSE; }
        if (vira) anima_parado(o);
        return TRUE;
    }
    o->falta = o->solta = PASSOS(o);
    comeca_andar(o, curso_bloco(o, tx, ty), vira);
    if (vira) anima_andar(o);
    return FALSE;
}

static u8 em_cima(Objeto *o, const Objeto *a)      // 0E bit 1: chegou perto, vai ate ficar em cima do outro, 1 ponto por vez (C0:30B3)
{
    const u16 x = o->x & 0xFFF0, y = o->y & 0xFFF0, ax = a->x & 0xFFF0, ay = a->y & 0xFFF0;
    if (!(o->destino & 2)) return FALSE;
    o->vx = ax == x ? 0 : ax > x ? 16 : -16; o->vy = ay == y ? 0 : ay > y ? 16 : -16;
    if (ax == x && ay == y) return FALSE;
    o->falta = o->solta = 1;                // solta: pode cruzar a divisa do bloco (o 30B3 grava os dois contadores)
    return TRUE;
}

static u8 vai_objeto(Objeto *o, u8 alvo, u8 vira)
{
    const Objeto *a = OBJP(alvo);
    s16 dx, dy;
    if (o->falta) return FALSE;
    if (alvo == NADA || a->tipo == T_FORA) { if (vira) anima_parado(o); return TRUE; }
    dx = (a->x >> 8) - (o->x >> 8); dy = (a->y >> 8) - (o->y >> 8);
    if (abs(dx) < 2 && abs(dy) < 2)
    {
        if (em_cima(o, a)) { if (vira) anima_andar(o); return FALSE; }
        if (vira) anima_parado(o);
        return TRUE;
    }
    o->falta = o->solta = PASSOS(o);
    comeca_andar(o, curso_para(o, a->x, a->y), vira);
    if (vira) anima_andar(o);
    return FALSE;
}

static u8 trecho_bloco(Objeto *o, u8 tx, u8 ty, u8 n)      // 9A: um so trecho de n quadros na direcao do bloco (C0:4FEA)
{
    if (o->ocupado) { if (o->falta) return FALSE; o->ocupado = FALSE; anima_parado(o); return TRUE; }
    if ((o->x >> 8) == tx && (o->y >> 8) == ty) return vai_bloco(o, tx, ty, TRUE);
    o->falta = o->solta = n; o->ocupado = TRUE;
    comeca_andar(o, curso_bloco(o, tx, ty), TRUE);
    anima_andar(o);
    return FALSE;
}

static u8 trecho(Objeto *o, u8 alvo, u8 n)  // 98: um so trecho de n quadros na direcao do outro (C0:534A) [CERTO]
{
    const Objeto *a = OBJP(alvo);
    if (o->ocupado) { if (o->falta) return FALSE; o->ocupado = FALSE; return TRUE; }
    if (alvo == NADA || a->tipo == T_FORA || (abs((a->x >> 8) - (o->x >> 8)) < 2 && abs((a->y >> 8) - (o->y >> 8)) < 2))
    {
        if (alvo != NADA && a->tipo != T_FORA && em_cima(o, a)) { anima_andar(o); return FALSE; }
        anima_parado(o); return TRUE;
    }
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
    { const u8 c = o->colide; o->colide = 0; rumo(o, curso_bloco(o, tx, ty)); o->colide = c; }     // no ar nao desvia de parede
    d = abs((s16)tx - (o->x >> 8));
    if (d && o->vx) n = ((u16)d << 8) / abs(o->vx);
    else
    {
        d = abs((s16)ty - (o->y >> 8));
        if (d && o->vy) n = ((u16)d << 8) / abs(o->vy);
    }
    if (!n) n = h;                          // ja esta no bloco: pula no lugar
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
    if (o->espera > n) o->espera = 0;       // sobrou de outra funcao: conta do zero (C0:2F6C)
    if (o->espera >= n) { o->espera = 0; return TRUE; }
    o->espera++;
    return FALSE;
}

// Enderecos do SNES que os roteiros leem e escrevem (roteiros.py): 0 a 3FF = 7F0000; 400 a 405 = 7E0200 (os numeros das falas); com o bit 15, 7E0000 a 7E3FFF
extern void jogo_terminado(void);
u8 corrida_volta[4];              // 7E0380: o que a corrida devolve ao roteiro (cenas 223, 225 e 271)
static u8 longe_le(u16 m)
{
    if (m < sizeof(mem)) return mem[m];
    m &= 0x3FFF;
    if (m == 0x2142) return vtimer >> 5 & 15;      // 432: espera o compasso que a musica conta (porta 2 do chip de som); aqui um relogio, para a cena sempre seguir
    if (m >= 0x1100 && m < 0x1180) { const u8 k = (m & 0x7F) >> 1; return k < n_obj ? OBJP(k)->tipo : T_FORA; }      // o tipo do objeto, o mesmo do nosso [CERTO: lido no SNES na 132 e na 203]
    if (m >= 0x1600 && m < 0x1600 + 2 * n_obj) return OBJP((m & 0x7F) >> 1)->dir;
    if (m >= 0x2600 && m < 0x2600 + REGRAS_FICA) return regras_fica[REGRAS_FICA - 1 - (m - 0x2600)];
    if (m >= 0x2980 && m < 0x2983) return grupo[m - 0x2980] == NADA ? 0x80 : grupo[m - 0x2980];
    if (m >= 0x2983 && m < 0x2989) return reserva[m - 0x2983] == NADA ? 0x80 : reserva[m - 0x2983];
    if (m >= 0x2C53 && m < 0x2C56) return ouro >> ((m - 0x2C53) << 3);
    if (m >= 0x380 && m < 0x384) return corrida_volta[m - 0x380];
    switch (m) { case 0x105: return cena_anterior; case 0x106: return cena_anterior >> 8; case 0x107: case 0x108: case 0x109: return lugar_ant[m - 0x107]; case 0x110: return sem_menu; case 0x111: return sem_pausa; }
    return 0;
}
static void longe_poe(u16 m, u8 v)
{
    if (m < sizeof(mem)) { mem[m] = v; return; }
    m &= 0x3FFF;
    if (m >= 0x1600 && m < 0x1600 + 2 * n_obj) OBJP((m & 0x7F) >> 1)->dir = v & 3;
    else if (m >= 0x2600 && m < 0x2600 + REGRAS_FICA) regras_fica[REGRAS_FICA - 1 - (m - 0x2600)] = v;
    else if (m >= 0x2980 && m < 0x2983) grupo[m - 0x2980] = v & 0x80 ? NADA : v;
    else if (m >= 0x2983 && m < 0x2989) reserva[m - 0x2983] = v & 0x80 ? NADA : v;
    else if (m >= 0x2C53 && m < 0x2C56) { const u8 d = (m - 0x2C53) << 3; ouro = (ouro & ~((u32)255 << d)) | (u32)v << d; }
    else if (m >= 0x380 && m < 0x384) corrida_volta[m - 0x380] = v;
    else if (m == 0x105) cena_anterior = (cena_anterior & 0xFF00) | v;
    else if (m == 0x1D2A || m == 0x1D2B) chao_empurra(m, v);
    else if (m >= 0x1680 && m < 0x1680 + 2 * n_obj) { if (!(m & 1)) anima(OBJP((m & 0x7F) >> 1), v, A_FIXA); }      // a pose de outro personagem (Obj_AnimRow: a 280)
    else if (m >= 0x1D1A && m < 0x1D58) rola_poe(m, v);
    else if (m == 0x29AC) luta_pede[0] = v;       // qual das lutas ensaiadas (C1:B725)
    else if (m == 0x29AE) luta_pede[1] = v;       // a musica que volta depois da luta (C0:1BE6)
    else if (m == 0x2A21) luta_pede[2] = v;       // bit 7: a musica volta mesmo na luta que mantem a do roteiro (CD:03B4)
    else if (m == 0x110) sem_menu = v;
    else if (m == 0x111) sem_pausa = v;
}
static u8 bem_dentro(const Objeto *o)       // 28 e 8F: 2 blocos para dentro da tela (C0:6655)
{
    const u8 x = (o->x >> 8) - (cam_x >> 4), y = (o->y >> 8) - (cam_y >> 4);
    return x >= 2 && x < 0x0E && y >= 2 && y < 0x0D;
}

// Executa um comando. Devolve FALSE quando o objeto deve passar a vez.
#define LADO(w) (E_MUNDO((w) & 0x1FF) ? ((w) >> 9 & 15) | ((w) >> 8 & 0x80) : (w) >> 9 & 3)
#define DESVIO(w) (E_MUNDO((w) & 0x1FF) ? 0 : (w) >> 11 & 3)
extern u8 ha_atras;                         // objetos.c
// Os comandos que so mexem na memoria (contas, desvios, andar, virar, esperar): podem rodar com a copia do quadro passado ainda pendente (tela.c). Os outros copiam antes.
static const u8 so_memoria[32] = {0xFF, 0xFB, 0xFF, 0xFF, 0xFF, 0x21, 0xF3, 0x83, 0x1F, 0x81, 0x4F, 0xE8, 0xFB, 0x8A, 0xEE, 0xF0, 0x90, 0x86, 0xF7, 0xF7, 0xC3, 0xFF, 0xFF, 0x36, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00};
static u8 comando(Objeto *o)
{
    const u8 *p = NO_PC(o), *a = p + 1;
    u16 w;
    u8 n, eu = o->num;
    Objeto *b;
#define SEGUE(t)    do { o->pc += (t); return TRUE; } while (0)
#define CEDE(t)     do { o->pc += (t); return FALSE; } while (0)
#define SE(c, t)    do { if (c) o->pc += (t) + 2; else o->pc = p[t] << 8 | p[(t) + 1]; return TRUE; } while (0)
    if (pendente) { if (so_memoria[*p >> 3] & 1 << (*p & 7)) copia_se_der(2); else copia_ja(); }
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
        case 0x0A: OBJP(a[0])->tipo = T_FORA; OBJP(a[0])->visivel = FALSE; if (a[0] == eu) CEDE(2); SEGUE(2);     // tirar a si mesmo para o roteiro dele: a gente da Feira na volta (cena 8, obj22: 0A 2C e o salto para a fala) nao fala sozinha [CERTO: out/t113_s]
        case 0x0B: OBJP(a[0])->dorme = TRUE; if (a[0] == eu) CEDE(2); SEGUE(2);
        case 0x0C: OBJP(a[0])->dorme = FALSE; SEGUE(2);
        case 0x0D: o->colide = a[0]; SEGUE(2);
        case 0x0E: o->destino = a[0]; SEGUE(2);
        case 0x0F: o->dir = CIMA; o->tempo = 0; CEDE(1);
        case 0x17: o->dir = BAIXO; o->tempo = 0; CEDE(1);
        case 0x1B: o->dir = ESQ; o->tempo = 0; CEDE(1);
        case 0x1D: o->dir = DIR; o->tempo = 0; CEDE(1);
        case 0xA6: o->dir = a[0] & 3; o->tempo = 0; CEDE(2);
        case 0x1E: OBJP(a[0])->dir = CIMA; OBJP(a[0])->tempo = 0; CEDE(2);
        case 0x1F: OBJP(a[0])->dir = BAIXO; OBJP(a[0])->tempo = 0; CEDE(2);
        case 0x25: OBJP(a[0])->dir = ESQ; OBJP(a[0])->tempo = 0; CEDE(2);
        case 0x26: OBJP(a[0])->dir = DIR; OBJP(a[0])->tempo = 0; CEDE(2);
        case 0xA8: if (OBJP(a[0])->tipo & 0x80) SEGUE(2); olha_para(o, OBJP(a[0])); CEDE(2);
        case 0xA9: if ((n = GRUPO(a[0])) == NADA || (OBJP(n)->tipo & 0x80)) SEGUE(2); olha_para(o, OBJP(n)); CEDE(2);      // o integrante pedido, nao sempre o lider (C0:55EE)

        // desvios
        case 0x10: o->pc = a[0] << 8 | a[1]; return TRUE;
        case 0x12: SE(compara(LOCAL(a[0]), a[1], a[2]), 4);
        case 0x13: SE(compara(LOCAL(a[0]) | mem[0x201 + a[0] * 2] << 8, a[1] | a[2] << 8, a[3]), 5);
        case 0x14: SE(compara(LOCAL(a[0]), LOCAL(a[1]), a[2]), 4);
        case 0x16: SE(compara(mem[a[0] | (a[2] & 0x80) << 1], a[1], a[2]), 4);
        case 0x18: SE(mem[0] < a[0], 2);
        case 0x1A: SE(o->resultado == a[0], 2);
        case 0x27: SE(OBJP(a[0])->na_tela, 2);     // $0F00 (C0:662C): perto da tela, e nao so visivel; na 132 o obj0 so chama os Hench quando eles entram na tela [CERTO]
        case 0xD2: SE(vaga(a[0]) != NADA, 2);               // o heroi esta no grupo ativo (C2:8C75)
        case 0xCF:                                          // no grupo ou na reserva (C2:8CCF)
            n = vaga(a[0]) != NADA;
            for (w = 0; w < 6; w++) if (reserva[w] == a[0]) n = TRUE;
            SE(n, 2);
        case 0xD3:                                          // o heroi entra no grupo, na primeira vaga livre (C2:8C79); acaba a vez [CERTO]
            for (n = 0; n < 6; n++) if (reserva[n] == a[0]) reserva[n] = NADA;      // sai da reserva
            if (vaga(a[0]) == NADA) for (n = 0; n < 3; n++) if (grupo[n] == NADA) { grupo[n] = a[0]; break; }
            if (vaga(a[0]) == NADA) { reserva_poe(grupo[2]); grupo[2] = a[0]; }     // cheio: o terceiro vai para a frente da reserva
            else ENTROU |= 0x80 >> a[0];                    // C2:8C99
            CEDE(2);
        case 0xD4: n = vaga(a[0]); if (n != NADA) sai_do_grupo(n); CEDE(2);
        case 0x20: LOCAL(a[0]) = grupo[0]; SEGUE(2);
        case 0x24: n = GRUPO(a[0]); LOCAL(a[1]) = n != NADA ? OBJP(n)->dir : 0; SEGUE(3);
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
        case 0x21: b = OBJP(a[0]); n = !b->x && !b->y; LOCAL(a[1]) = n ? 255 : b->x >> 8; LOCAL(a[2]) = n ? 255 : b->y >> 8; SEGUE(4);      // quem nunca foi posto vale 255 la
        case 0x22: if ((n = GRUPO(a[0])) == NADA) { LOCAL(a[1]) = 255; LOCAL(a[2]) = 0; SEGUE(4); } b = OBJP(n); LOCAL(a[1]) = b->x >> 8; LOCAL(a[2]) = b->y >> 8; SEGUE(4);
        case 0x48: LOCAL(a[2]) = longe_le(a[0] << 8 | a[1]); SEGUE(4);
        case 0x49: w = a[0] << 8 | a[1]; poe16(a[2], longe_le(w) | longe_le(w + 1) << 8); SEGUE(4);
        case 0x4A: longe_poe(a[0] << 8 | a[1], a[2]); SEGUE(4);
        case 0x4B: w = a[0] << 8 | a[1]; longe_poe(w, a[2]); longe_poe(w + 1, a[3]); SEGUE(5);
        case 0x4C: longe_poe(a[0] << 8 | a[1], LOCAL(a[2])); SEGUE(4);
        case 0x4D: w = a[0] << 8 | a[1]; longe_poe(w, LOCAL(a[2])); longe_poe(w + 1, L16(a[2]) >> 8); SEGUE(4);
        case 0x4E: for (w = a[0] << 8 | a[1], n = 0; n < a[2]; n++) longe_poe(w + n, a[3 + n]); SEGUE(4 + n);
        case 0x1C: o->resultado = longe_le(a[0] << 8 | a[1]); SEGUE(3);
        case 0x50: poe16(a[2], a[0] | a[1] << 8); SEGUE(4);
        case 0x52: poe16(a[1], L16(a[0])); SEGUE(3);
        case 0x76: poe16(a[0], 1); SEGUE(2);
        case 0x23: LOCAL(a[1]) = OBJP(a[0])->dir; SEGUE(3);
        case 0x28: SE(bem_dentro(OBJP(a[0])), 2);
        case 0x2D: SE(botoes, 1);
        case 0x30: SE(acao_ctl & AC_CORRE, 1);
        case 0x31: SE(acao_ctl & AC_OK, 1);
        case 0x7E: o->visivel = FALSE; batalha_espera(eu, TRUE); CEDE(1);
        case 0xA7: o->dir = LOCAL(a[0]) & 3; o->tempo = 0; CEDE(2);
        case 0x8F: if (bem_dentro(o) && !o->falta) { anima_parado(o); SEGUE(2); } if (vai_objeto(o, GRUPO(a[0]), TRUE)) SEGUE(2); return FALSE;
        case 0x99: if (trecho(o, GRUPO(a[0]), a[1])) SEGUE(3); return FALSE;
        case 0x9A: if (trecho_bloco(o, a[0], a[1], a[2])) SEGUE(4); return FALSE;
        case 0xA1: if (vai_bloco(o, LOCAL(a[0]), LOCAL(a[1]), FALSE)) SEGUE(3); return FALSE;
        case 0xC7: ganha_item(LOCAL(a[0])); SEGUE(2);
        case 0xD0:                                          // mais um na reserva, se ainda nao estiver em lugar nenhum (C2:8CE5)
            n = vaga(a[0]) != NADA;
            for (w = 0; w < 6; w++) if (reserva[w] == a[0]) n = TRUE;
            if (!n) for (w = 0; w < 6; w++) if (reserva[w] == NADA) { reserva[w] = a[0]; ENTROU |= 0x80 >> a[0]; break; }
            CEDE(2);
        case 0xD5: equipa(a[0], a[1]); CEDE(3);
        case 0xD6: if ((n = vaga(a[0])) != NADA) { if (GRUPO(n) != NADA) OBJP(GRUPO(n))->tipo = T_FIXO; grupo[n] = NADA; if (!n) lider = NADA; else seguidor[n - 1] = NADA; SEGUE(2); } CEDE(2);      // sai do desenho do grupo, sem subir ninguem (C0:3A07)
        case 0xD7: LOCAL(a[1]) = 0; for (w = 0; w < 256; w++) if (item_num[w] == a[0]) { LOCAL(a[1]) = item_qtd[w]; break; } SEGUE(3);
        case 0xE6: rola_desliza(a[0], a[1], a[2], a[3]); SEGUE(5);
        case 0xF4: campo_treme = a[0]; SEGUE(2);
        case 0x4F: LOCAL(a[1]) = a[0]; SEGUE(3);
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
        case 0x7F: LOCAL(a[0]) = sorteio[++sorteado]; SEGUE(2);
        case 0x6F: LOCAL(a[1]) = a[0] ? LOCAL(a[1]) >> a[0] : 0; SEGUE(3);
        case 0x72: poe16(a[0], L16(a[0]) + 1); SEGUE(2);
        case 0x60: poe16(a[2], L16(a[2]) - (a[0] | a[1] << 8)); SEGUE(4);
        case 0x5E: poe16(a[1], L16(a[1]) + L16(a[0])); SEGUE(3);

        // personagem
        case 0x57:                                          // heroi: so aparece se estiver no grupo
            n = vaga(a[0]); if (a[0] < 7) quem_obj[a[0]] = eu;
            if (n == NADA) { o->tipo = T_FORA; SEGUE(3); }       // C0:421E nao mexe em quem aparece (1A81): um 81, 82 ou 83 depois mostra (275)
            objeto_carrega(o, T_LIDER + n, a[1]); o->visivel = TRUE; arma_pinta(o, a[0]);
            o->atraso = 1; o->colide = 0; o->solido = 1;
            if (!n) lider = eu; else seguidor[n - 1] = eu;
            if (!n || lider == NADA) { o->x = entrada.x; o->y = entrada.y; o->dir = entrada.dir; }       // o lider nasce na entrada da cena; os outros, em cima dele (C0:42E0 a 4475) [CERTO]
            else { o->x = OBJP(lider)->x; o->y = OBJP(lider)->y; o->dir = OBJP(lider)->dir; o->vx = 0; }
            hist_zera(); if (!n) pisa_entrada(o);
            SEGUE(3);
        case 0x82: objeto_carrega(o, T_FIXO + a[0], a[1]); o->dir = BAIXO; o->anim = o->passo = o->tempo = 0; SEGUE(3);
        case 0x83: objeto_carrega(o, T_INIMIGO, a[0]); o->dir = BAIXO; o->anim = o->passo = o->tempo = 0; batalha_inscreve(eu, a[1], a[2]); SEGUE(4);     // inimigo a[1] na vaga a[2] da batalha
        case 0xD8: if (!batalha_vez(a[0] | a[1] << 8)) return FALSE; CEDE(3);       // batalha: o roteiro espera ela acabar
        case 0x7C: OBJP(a[0])->visivel = TRUE; CEDE(2);
        case 0x7D: OBJP(a[0])->visivel = FALSE; batalha_espera(a[0], FALSE); CEDE(2);
        case 0x90: o->visivel = TRUE; CEDE(1);
        case 0x91: o->visivel = FALSE; batalha_espera(eu, FALSE); CEDE(1);
        case 0x84: o->solido = a[0]; SEGUE(2);
        case 0x87: o->atraso = a[0] + 1; o->conta = PASSOS(o); SEGUE(2);      // dado a quem dorme, o bit 7 entra na conta: ao acordar, espera mais 128 quadros (C0:4870) [CERTO: a Leene da 206]
        case 0x89: o->vel = a[0]; SEGUE(2);
        case 0x8A: o->vel = LOCAL(a[0]); SEGUE(2);
        case 0x8B: objeto_poe(o, a[0], a[1]); SEGUE(3);
        case 0x8C: w = o->x & 255; objeto_poe(o, LOCAL(a[0]), LOCAL(a[1])); o->x = (o->x & ~255) | w; SEGUE(3);      // o x fino fica
        case 0x88:                                          // cores do proprio desenho (C0:4892)
            if (!a[0]) { cor_volta(o); SEGUE(2); }
            n = a[0] & 0xF0;
            if (n == 0x20 || n == 0x30) { cor_gira(o, n, a[1], a[2]); SEGUE(4); }
            if (n == 0x40 || n == 0x50) { cor_some(o, a[0], a[1], a[2], a[3]); SEGUE(5); }      // a Marle clareando antes de sumir (122)
            if (n >= 0x80) { w = a[1] | a[2] << 8; cor_poe(o, a[0] & 15, a + 3, (w - 2) >> 1); o->pc += 2 + w; return TRUE; }
            SEGUE(2);
        case 0xFF:                                          // FF 90 x y r: janela redonda (iris do teletransporte); FF 91 fecha. FF 80/81: tunel (na troca de cena, main.c)
            if (a[0] >= 0x92 && a[0] <= 0x95) { if (cortina(a[0] - 0x92)) CEDE(2); return FALSE; }       // abre e fecha com borda rasgada (cortina.c)
            if (a[0] == 0x9D) { if (!vai_bloco(o, emp_bx, emp_by, TRUE)) return FALSE; emp_bx = NADA; CEDE(2); }     // fim do empurrao
            if (a[0] == 0x9F) { jogo_terminado(); CEDE(2); }      // a 479, no fim: marca o jogo como terminado no save
            if (a[0] == 0x9E) { static u16 desde; if (!desde) desde = quadros_jogo | 1; if ((u16)(quadros_jogo - desde) < 107) return FALSE; desde = 0; CEDE(2); }      // so na 172 (C0:264F): o jogo inteiro espera 33 + 20 + 32 + 20 + 2 quadros enquanto o circulo abre e fecha
            if (a[0] == 0x96) SYS_hardReset();                              // C0:4155: o jogo recomeca do logotipo (depois da derrota que vira final, cena 172)
            if (a[0] == 0x97) { facho_circulo(a[1], a[2], a[3]); CEDE(5); }
            if (a[0] == 0x99 || a[0] == 0x9A) { facho_eclipse(a[0] & 2); CEDE(2); }
            if (a[0] == 0x98) { facho_encolhe(); CEDE(2); }
            if (a[0] == 0x9C) { facho_apaga(); CEDE(2); }
            if (a[0] < 0x90 || a[0] == 0x9B) { if (!tunel) { muda_cena(destino.cena, destino.dir, destino.desvio, destino.x, destino.y); tunel = a[0] + 1; if (a[0] == 0x9B) corta_cena(FALSE); } return FALSE; }      // cena de Mode 7 (m7_jogo.c), tocada na troca de cena; o roteiro para aqui, como no SNES
            // no SNES a janela cresce 1 ponto por quadro ate o raio (e fecha do mesmo jeito): aqui ela abre inteira na metade do caminho,
            // porque recortar o redemoinho a cada raio nao cabe no 68000 [CERTO: out/pp_s2.png, raio 1 a 32 em 32 quadros]
            { extern bool facho_disco(u8 x, u8 y, u8 r); facho_disco(a[1], a[2], a[0] == 0x90 ? a[3] : 0); }
            if (a[0] == 0x90) { circulo_x = a[1]; circulo_y = a[2]; circulo_r = a[3]; circulo_vai = TRUE; circulo_muda = circulo ? 0 : a[3] / 2; CEDE(5); }
            circulo_vai = FALSE; circulo_muda = circulo ? circulo_r / 2 : 0; CEDE(2);
        case 0xFE: facho_pontos(a); CEDE(18);               // quatro pontos andando: o facho de luz (facho.c)
        case 0xF9: restaura(1); CEDE(1);
        case 0xFA: restaura(2); CEDE(1);
        case 0xD1: for (n = 0; n < 6; n++) { if (reserva[n] == a[0]) reserva[n] = NADA; if (n < 3 && grupo[n] == a[0]) grupo[n] = NADA; } CEDE(2);      // sai da lista, esteja onde estiver (C0:38D3)
        case 0xF8: restaura(3); CEDE(1);                    // enche HP e MP (C0:3E5C)
        case 0x8D: o->x = a[0] | a[1] << 8; o->y = a[2] | a[3] << 8; frente_parado(o); SEGUE(5);      // como o 8B, acerta quem fica na frente (a moca sentada no chafariz da cena 5, conferida no SNES)
        case 0x8E:
            o->prio_fixa = !(a[0] & 0x80);
            o->lista = a[0] & 0x80 ? 0 : a[0] & 0x0C;      // C0:B334: 8 vai para a lista da frente (OAM 0x720), 4 para a de tras (0x8A0) [CERTO]
            o->atras = o->prio_fixa && (a[0] & 3) < 2 && (a[0] >> 4 & 3) < 2 && !((cena_atual == 2 || cena_atual == 271) && cena->elenco[o->elenco].pal & 0x40); if (o->atras) ha_atras = TRUE;   // o cobertor do quarto (pal 0x40) ja e o cenario por cima do Crono: no SNES ele apaga o Crono por estar antes na lista de sprites
            if (o->prio_fixa) { o->cima = (a[0] & 3) == 3; o->baixo = (a[0] >> 4 & 3) == 3; }
            else frente_parado(o);
            // so uma metade atras (8E 12: soldados sentados da 123, so o capacete aparece sobre a cadeira) [CERTO: foto do SNES, out/coz2d.png]
            o->some = o->prio_fixa && !o->atras && !((cena_atual == 2 || cena_atual == 271) && cena->elenco[o->elenco].pal & 0x40) ? ((a[0] & 3) < 2) | ((a[0] >> 4 & 3) < 2) << 1 : 0;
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
            static u8 chegou, vez, fim;
            u8 k, falta = FALSE;
            if (!(indo & 1))
            {
                if (!OBJP(lider)->prioridade) return FALSE;
                for (k = 0; k < 3; k++)
                    if (GRUPO(k) != NADA) { b = OBJP(GRUPO(k)); if (b->prioridade) interrompe(b, 0, 0); b->dorme = TRUE; b->anim = b->passo = b->tempo = b->vezes = 0; b->modo = A_LIVRE; }       // o AE do trecho 7F3720
                indo |= 1; explora = FALSE; chegou = vez = fim = 0;
                o->conta = 1; return FALSE;     // o grupo anda a cada quadro, mesmo se quem manda roda de 4 em 4 (chegada na cena 8: 1 passo por quadro no SNES; rota da 130: 3985 -> 3719, SNES 3481) [CERTO: out/pt_s.txt]
            }
            for (k = 0; k < 3; k++)
            {
                if (GRUPO(k) == NADA || (chegou >> k & 1)) continue;
                b = OBJP(GRUPO(k));
                b->vel = 64; b->colide = 0; b->dorme = FALSE;               // como o trecho 7F3720 do original (89 40, 0D 00, 96 x y): ficam assim depois
                n = vai_bloco(b, a[2 * k] & 0x7F, a[2 * k + 1] & 0x7F, TRUE);
                b->dorme = TRUE;
                if (!n) { falta = TRUE; continue; }
                b->dir = (a[2 * k] & 0x80 ? 2 : 0) | (a[2 * k + 1] & 0x80 ? 1 : 0);
                chegou |= 1 << k;                           // e espera ali ate o ultimo chegar (o 12 FE 04 do trecho 7F3720)
            }
            if (++vez == o->atraso) vez = 0;                    // quem manda so olha na vez dele, e o trecho de cada um leva FIM_D9 quadros para voltar depois de chegar
            if (!falta && fim < 100) fim++;
            if (fim < FIM_D9 || vez) { o->conta = 1; return FALSE; }
            for (k = 0; k < 3; k++) if (GRUPO(k) != NADA) { b = OBJP(GRUPO(k)); b->pilha[0] = 0; b->prioridade = 0; while (++b->prioridade < 7 && !b->pilha[b->prioridade]); b->pc = b->pilha[b->prioridade]; b->dorme = FALSE; }
            indo &= ~1; hist_aqui();
            CEDE(7);
        }
        case 0xDA:                                          // os companheiros vao ate o lider, e o roteiro espera
            if (seguidor[0] == NADA) CEDE(1);
            if (!(indo & 2)) { indo |= 2; grupo_reune(); return FALSE; }
            if (mem[0x3FE] < 3) return FALSE;
            indo &= ~2; hist_aqui(); SEGUE(1);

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
            fala_solta = *p != 0xC0 && *p != 0xC3 && *p != 0xC4;     // so a pergunta com escolha prende o jogador ($62, C0:3697); nas outras ele anda com a caixa aberta [CERTO]
            return FALSE;

        // cena
        case 0xDC: SEGUE(5);                // so guarda a cena anterior ($0120), que volta de um menu especial; ninguem a usa aqui [SUPOSICAO]
        case 0xE0:                          // com a tela escurecendo; o roteiro fica parado neste comando ate a troca (C0:3AB7) [CERTO]
            w = a[0] | a[1] << 8;
            muda_cena(w & 0x1FF, LADO(w), DESVIO(w), a[2], a[3]); return FALSE;
        case 0xDF: case 0xE1:               // na hora, sem escurecer (C0:3B9C); o DF chega com a tela apagada e o roteiro de la acende
            w = a[0] | a[1] << 8;
            muda_cena(w & 0x1FF, LADO(w), DESVIO(w), a[2], a[3]); corta_cena(*p == 0xDF); return FALSE;
        case 0xDD: case 0xDE:               // so marca a cena; quem troca e o FF que vem depois (C0:3B1B)
            w = a[0] | a[1] << 8;
            destino.cena = w & 0x1FF; destino.dir = LADO(w); destino.desvio = DESVIO(w); destino.x = a[2]; destino.y = a[3];
            { extern void chega_preta(bool sim); chega_preta(*p == 0xDE && (destino.cena == 474 || destino.cena == 86)); }     // DE: o lugar chega apagado e o roteiro dele acende (C0:3B45). Nos outros destinos do DE as nossas chegadas ja esperam por outro caminho
            SEGUE(5);
        case 0xE3: explora = a[0]; SEGUE(2);
        case 0xE7: if (!(indo & 4)) { indo |= 4; explora = FALSE; } if (camera_vai(a[0], a[1])) { indo &= ~4; SEGUE(3); } return FALSE;
        case 0xE4: case 0xE5:               // copia de um pedaco do mapa: a[0] = numero da copia (rola.c); nas telas paradas (quarto e cozinha), o desenho do cenario
            // E5 com rolagem (C0, medido na porta da 120 no SNES): trava o jogador no quadro seguinte, leva a camera ao ponto da entrada da cena
            // (centrada no bloco do lider), 1 ponto por quadro, e so entao troca o desenho; o roteiro segue andando [CERTO: quadros 181 a 203]
            if (*p == 0xE5 && cena->rola) { rola_copia(a[0], a[1], a[2], a[3], a[4], a[5]); CEDE(7); }
            if (cena->rola) copia_mapa(a[0]); else mostra_estado(a[0]);
            if (*p == 0xE4 && a[2] == 128 && a[4] == 128) SEGUE(7);     // esta copia nao existe no SNES: roteiros.py a poe para apagar a camada 3 dos creditos
            CEDE(7);
        case 0xF0:                          // na entrada da cena o original sempre acende 1 ponto por quadro
            clareia(a[0] >> 4, !(a[0] & 15) ? 0 : quadros_jogo < 16 ? 1 : (a[0] & 15) + 1); CEDE(2);
        case 0xF2: if (clareando()) return FALSE; CEDE(1);

        case 0xE2:                          // o destino vem da memoria: cena, x, y, direcao
            muda_cena(L16(a[0]) & 0x1FF, LOCAL(a[3]) & (E_MUNDO(LOCAL(a[0])) ? 63 : 3), LOCAL(a[3]) >> 2 & 3, LOCAL(a[1]), LOCAL(a[2])); return FALSE;     // no mapa-mundi os 6 bits de baixo dizem por onde se chega (Mode 7)
        case 0xC8: if (a[0] >> 6 == 3) da_nome(a[0] & 7); else if (a[0] >> 6 == 2) loja_jogo(a[0] & 0x3F); else if (!a[0]) troca_grupo(); else if (!(a[0] & 1)) menu_salva(); CEDE(2);     // 00: troca do grupo; 40: salvar; 41: so no jogo novo (C0:0CED)
            // C0+: nome; 80+: loja (parte 11)
        case 0x55: LOCAL(a[0]) = mem[0]; SEGUE(2);
        case 0xCC: SE(ouro >= (u16)(a[0] | a[1] << 8), 3);
        case 0xCD: ouro += (u16)(a[0] | a[1] << 8); if (ouro > 9999999UL) ouro = 9999999; SEGUE(3);
        case 0xCE: w = a[0] | a[1] << 8; if (ouro >= w) ouro -= w; SEGUE(3);      // sem dinheiro que chegue, nao tira nada (visto no SNES)

        // som
        case 0xE8: efeito(a[0]); CEDE(2);
        case 0xEA: luta_pede[1] = 0xFF; if (a[0] != 55 || cena->numero != 8) toca_musica_roteiro(a[0]); CEDE(2);     // no Telepod da Feira o SNES segue com a 24 depois do EA 37 (gravado, 15/12); na 113 ele toca a 55 [CERTO: out/mt113_s.txt]
        case 0xEB: volume_musica(a[0], a[1]); volume_efeitos(0, 255); CEDE(3);
        case 0xED: if (volume_andando()) return FALSE; CEDE(1);         // espera a descida do volume (C0:3CBC) [CERTO]
        case 0xEE: if (vinheta_tocando()) return FALSE; CEDE(1);         // espera a musica curta do EC 14 acabar (C0:3CC5) [CERTO]
        case 0xEC:                                                          // ordem direta para o motor de som (C0:3C98)
            switch (a[0])
            {
                case 0x14: toca_vinheta(a[1]); break;                       // musica curta por cima
                case 0x11: toca_musica_b(a[1]); break;
                case 0x18: case 0x19: efeito(a[1]); break;                  // efeito com o lado escolhido (o som gravado do Mega Drive sai no meio)
                case 0x88: ramo_musica(a[1]); break;
                case 0x82: case 0x83: volume_efeitos(a[1], a[2]); break;
                case 0x85: case 0x86: andamento_musica(a[1], a[2]); break;
                case 0xF0: toca_musica(0); efeito(255); break;
                case 0xF2: efeito(255); break;
            }
            CEDE(4);
        case 0x29: creditos_comeca(a[0]); SEGUE(2);          // texto dos creditos por cima da cena (creditos.c)
        case 0x2A: creditos_limpa(0); CEDE(1);
        case 0x2B: creditos_limpa(1); CEDE(1);
        case 0x2C: creditos_lugar(a[0], a[1]); CEDE(3);
        case 0x2F: creditos_linha(a[0], a[1]); SEGUE(3);
        case 0x32: creditos_escreve(); CEDE(1);
        case 0x2E: if (a[0] == 0x81) { creditos_cor(a[1]); SEGUE(4); } if (a[0] & 0x80) { rola_cor(a[1], a[2]); SEGUE(4); } if (a[0] & 8) cor_parte(a[0], cena->rola->tintas[a[1]], a[2] & 3, a[3], a[4], a[2] & 4 ? a[1] + 1 : 0); else cor_tela(a[0], a[1], a[2], a[3], a[4]); SEGUE(6);      // so 4X/5X chegam aqui (roteiros.py)
        case 0xF1: pinta_tela(a[0], a[0] ? a[1] : 0); if (a[0] && (a[1] & 0x1F)) CEDE(3); if (a[0]) SEGUE(3); SEGUE(2);     // C0:3D07 [CERTO]
        case 0xF3: if (pintando()) return FALSE; CEDE(1);
        case 0x7A: if (pula(o, a[0], a[1], a[2])) SEGUE(4); return FALSE;
        default: SEGUE(1);
    }
}

static u8 toque_agora = NADA;
static u8 empurra(Objeto *o)                // C0:31B1: quem pode ser empurrado vai um bloco adiante, e so depois roda a reacao dele [CERTO]
{
    if (emp_bx == NADA && o->prioridade && (o->solido & 2))
    {
        const u8 d = OBJP(lider)->dir, bx = (o->x >> 8) + (d == DIR) - (d == ESQ), by = (o->y >> 8) + (d == BAIXO) - (d == CIMA);
        if (!bloco_fechado(bx, by)) { emp_bx = bx; emp_by = by; interrompe(o, 0, TRECHO_EMPURRAO); return TRUE; }
    }
    return FALSE;
}

void encosta(void)                          // o jogador empurrou alguem: a pessoa pode reagir
{
    Objeto *o = OBJP(encostado);
    u8 novo = FALSE;
    if (encostado == NADA || o->trava || o->tipo == T_FORA || o->dorme) return;
    if (o->prioridade >= 3) { interrompe(o, 2, funcao(encostado, 2)); novo = TRUE; }
    if (empurra(o)) novo = TRUE;
    if (!novo) return;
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
    if (b[2] & 0x8000) { const u16 g = (b[2] & 0x7FFF) << 1; ouro += g; if (ouro > 9999999UL) ouro = 9999999; mem[0x400] = g; mem[0x401] = g >> 8; fala(FALA_OURO, c, 0, 0); }
    else if (!(b[2] & 0x4000)) { ganha_item(b[2] & 0xFF); mem[0x200] = b[2]; fala(FALA_BAU, c, 0, 0); }
    return TRUE;
}

void fala_refaz(void)                       // volta do menu com a caixa aberta: a fala recomeca do inicio (C0:011B). Quem falava ainda esta no comando dela
{
    u8 i;
    if (!fala_estado) return;
    fala_limpa();
    for (i = 0; i < n_obj; i++) OBJP(i)->falando = FALSE;
}

void conversa(void)                         // botao A: quem esta logo a frente responde
{
    const Objeto *c = OBJP(lider);
    u8 i = encostado;
    if (!explora || (fala_estado && !fala_solta) || lider == NADA || trava_jogador) return;
    if (i == NADA)                          // C0:1CFC: do numero maior para o menor, a menos de 28 pontos a frente e 12 para o lado (as subtracoes sem SEC) [CERTO]
        for (i = n_obj - 1; i; i--)
        {
            const Objeto *o = OBJP(i);
            s16 f, l;
            if (i == lider || !o->na_tela || o->tipo == T_FORA) continue;
            if (c->dir >= ESQ) { f = o->x - c->x; l = o->y - c->y; } else { f = o->y - c->y; l = o->x - c->x; }
            if (i < lider) f--;
            if (c->dir == CIMA || c->dir == ESQ) f = ~f;
            l--; if (l < 0) l = ~l;
            if (f >= 0 && f < 0x1C0 && l < 0xC0) break;
        }
    if (i && i != NADA)
    {
        Objeto *o = OBJP(i);
        if (!(o->trava || o->tipo == T_FORA || o->dorme || o->prioridade < 2)) { interrompe(o, 1, funcao(i, 1)); o->conta = 0; }
        if (!(o->trava || o->tipo == T_FORA || o->dorme) && empurra(o)) { toque_agora = i; o->conta = 1; }     // o alvo do A fica em $01EB e, no mesmo quadro, vale como toque (C0:3154): quem se empurra anda um bloco [CERTO: 125, 166, 169, 171, 469]
    }
    if (!fala_estado) abre_bau(c);          // com a caixa aberta, nao (C0:1DF4); o bloco da frente e conferido com ou sem alguem (C0:1AAC termina sempre em 1DF4) [CERTO]
}

void roteiros_refaz_grupo(void)             // C0:1A03: o grupo mudou no menu: a preparacao de cada heroi roda de novo, e cada vaga volta para onde estava
{
    static const u8 ordem[7] = {0, 1, 2, 4, 3, 5, 6}; struct { s16 x, y; u8 dir, prio, cima, baixo; } era[3]; u8 i, k; u16 max; const u8 pode = explora, h[3] = {hist_ab, hist_ac, hist_ad};
    for (i = 0; i < 3; i++) if ((k = GRUPO(i)) != NADA) { const Objeto *o = OBJP(k); era[i].x = o->x; era[i].y = o->y; era[i].dir = o->dir; era[i].prio = o->prio_fixa; era[i].cima = o->cima; era[i].baixo = o->baixo; } else era[i].x = -1;
    cod = cena->roteiro->codigo; lider = seguidor[0] = seguidor[1] = NADA; iniciando = TRUE;
    for (i = 0; i < 7; i++) if ((k = quem_obj[ordem[i]]) != NADA)
    {
        Objeto *o = OBJP(k);
        for (o->pc = funcao(k, 0), max = 400; cod[o->pc] && max; max--) comando(o);
        o->pc++; memset(o->pilha, 0, sizeof(o->pilha)); o->prioridade = 7; o->ocupado = o->falta = 0;
    }
    if (cena_atual == 464 || cena_atual == 125)       // o roteiro do lugar roda de novo depois da troca (C0:01A5): no Fim dos Tempos ele mostra quem ficou e esconde quem entrou
    {
        Objeto *o = OBJP(0); const u16 volta = o->pc; const u8 oc = o->ocupado, fa = o->falta;
        for (o->pc = funcao(0, 1), max = 400; cod[o->pc] && max; max--) comando(o);
        o->pc = volta; o->ocupado = oc; o->falta = fa;
    }
    iniciando = FALSE; explora = pode; hist_ab = h[0]; hist_ac = h[1]; hist_ad = h[2];
    for (i = 0; i < 3; i++) if ((k = GRUPO(i)) != NADA && era[i].x != -1) { Objeto *o = OBJP(k); o->x = era[i].x; o->y = era[i].y; o->dir = era[i].dir; o->prio_fixa = era[i].prio; o->cima = era[i].cima; o->baixo = era[i].baixo; }
}
void roteiros_inicia(void)                  // roda a preparacao de cada objeto e a do cenario. Mesmo a de quem o objeto 0 ja tirou com 0A: o 82 traz de volta (C0:5709 nao pula ninguem) [CERTO]
{
    u16 i, f, max;
    cod = cena->roteiro->codigo;
    memset(&mem[0x200], 0, 0x200);
    n_obj = cena->roteiro->objetos;
    memset(quem_obj, NADA, 7); indo = 0; emp_bx = NADA; lider = seguidor[0] = seguidor[1] = NADA; explora = iniciando = TRUE; botoes_desde = 0;
    campo_treme = sem_menu = sem_pausa = 0; rola_desliza(0, 0, 255, 0);
    for (i = 0; i <= n_obj; i++)
    {
        Objeto *o = OBJP(i < n_obj ? i : 0);
        u16 volta = o->pc;
        f = funcao(i < n_obj ? i : 0, i < n_obj ? 0 : 1);       // por ultimo, a funcao 1 do objeto 0: arruma o mapa
        for (o->pc = f, max = 400; cod[o->pc] && max; max--) comando(o);
        o->pc++;
        if (i == n_obj) { o->pc = volta; o->ocupado = o->falta = 0; }
    }
    iniciando = FALSE;
}

#if defined(PERFIL_CMD)      // gasta 200 bytes de memoria fixa: na ROM de medir a velocidade ela faltava e o jogo parecia parado
volatile u8 cmd_conta[MAX_OBJ], cmd_op[MAX_OBJ], cmd_pri[MAX_OBJ];
#endif
void roteiros_roda(void)
{
    static u8 prontos[MAX_OBJ];
    u16 i = 0, n = 0;
    Objeto *o = obj;
    if (pendente) copia_se_der(8);
    cores_quadro();
    const u8 preso = facho_prende();
    if (preso == 1) { for (; i < n_obj; i++, o++) if (o->conta > 1) o->conta--; return; }      // sem tempo para roteiro neste quadro: quem ja devia rodar espera
    if (!preso)                             // primeiro decide de quem e a vez, depois executa
    {
        extern u16 vez_comum(Objeto *o, u32 quantos, u8 *prontos, u32 fora);     // gente.s: a mesma conta do laco de baixo
        n = vez_comum(obj, n_obj, prontos, T_FORA); asm volatile("" : : : "memory");
        if (lider != NADA) for (i = 0; i < n && prontos[i] <= lider; i++) if (prontos[i] == lider) { for (; i; i--) prontos[i] = prontos[i - 1]; prontos[0] = lider; break; }
    }
    else for (i = 0; i < n_obj; i++, o++)
    {
        u8 c;
        if (o->dorme || o->tipo == T_FORA) continue;
        if ((c = o->conta) > 1) { o->conta = c - 1; continue; }
        o->conta = preso ? 1 : o->atraso;
        prontos[n++] = i;
        if (i == lider) { u16 k = n - 1; for (; k; k--) prontos[k] = prontos[k - 1]; prontos[0] = i; }
    }
    if (pendente) sinal_liga();              // so_memoria nao toca no video nem no som; os outros comandos chamam copia_ja() antes, que desliga isto
    for (i = 0; i < n; i++)
    {
        u8 k = MAX_PASSOS;
        o = OBJP(prontos[i]);
        if ((o->dorme || o->tipo == T_FORA) && o->tipo < T_FIXO) continue;    // do grupo: dormiu ou saiu neste quadro por outro (D9 poe o grupo para dormir com o pc 0: rodar ali levava a Marle e a Lucca para o canto da 113) [CERTO: out/pt113_m.txt]
        if (*NO_PC(o) == 0xB2 && i) continue;      // B2 so passa a vez (o mais comum: gente parada); a chamada custava ~900 ciclos cada
#if defined(PERFIL_CMD)      // gasta 200 bytes de memoria fixa: na ROM de medir a velocidade ela faltava e o jogo parecia parado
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
                if (j == n && OBJP(toque_agora)->tipo != T_FORA && !OBJP(toque_agora)->dorme) prontos[n++] = toque_agora;
                toque_agora = NADA;
            }
        }
    }
    sinal_manda = FALSE;
}

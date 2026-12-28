/* Parte pesada do motor de giro. Ordem de Par em m7_giro.c. Dentro de giro_desenha, a4, a5 e a6 sao da interrupcao de linha. */
    .equ P_DEST,0
    .equ P_TEX,4
    .equ P_GRUPOS,16
    .equ P_W,20
    .equ P_T,24
    .equ P_CU,28
    .equ P_CV,32
    .equ P_ESCALA,36
    .equ P_PU,38
    .equ P_PV,40
    .equ P_N,42
    .equ P_PERTO,44
    .equ P_PASSO,48                     /* 3 x (8 ou 7, nada): a reducao anda 256 ou 128 bytes por fileira da textura; 62 = ja ha raio de 128 nesta imagem */
    .equ P_TEM7,62
    .equ P_DU,64                        /* passos do raio de 128 */
    .equ P_DV7,66
    .equ P_VIRA,70
    .equ P_PV7,72
    .equ P_CV7,74
    .equ P_PVA,78                       /* os que valem para o grupo */
    .equ P_CVA,80
    .equ P_ESCURO,84                    /* mascara de cada fileira junto do horizonte (chao no modo de sombra), ou 0 */
    .equ P_NEVOA,88
    .equ P_LIMITE,92                    /* por reducao: mascara de fileira e a fileira abaixo da qual a metade que sobe comeca uma volta adiante (0 = nunca) */
    .equ P_ANDA,104                     /* bytes de uma volta */
    .equ P_LIM,116                      /* mascara e limite que valem para o grupo */
    .globl giro_hint_r, giro_hint_c, giro_vint_s, giro_raio, giro_desenha

giro_hint_r:                            /* a6 anda pela tabela: contagem ate a proxima, rolagem do plano B; a4 = o endereco dela para o video */
                                        /* sem fechar a do intervalo: a ultima troca da tela sai na linha 222 e acaba antes da 224 (modela e prepara cortam as de baixo) */
    move.w  (%a6)+,(%a5)
    move.l  %a4,(%a5)
    move.w  (%a6)+,-4(%a5)
    rte
giro_hint_c:                            /* o mesmo, quando o programa em C esta rodando */
    move.w  #0x2700,%sr
    move.l  %a0,-(%sp)
    move.l  giro_onde,%a0
    move.w  (%a0)+,0xC00004
    move.l  #0x40020010,0xC00004
    move.w  (%a0)+,0xC00000
    move.l  %a0,giro_onde
    move.l  (%sp)+,%a0
    rte
giro_vint_s:
    move.w  #0x2300,%sr                 /* uma interrupcao de linha que ficou esperando sai ja, no fim da tabela velha */
    nop
    nop
    move.w  #0x2600,%sr
    move.l  giro_onde,%d0
    cmp.l   #giro_hint_r,hintCaller+2
    bne.s   2f
    move.l  %a6,%d0
2:  sub.l   giro_tab,%d0
    move.w  %d0,giro_gasto
    jsr     giro_vint
    move.w  #0x2300,%sr                 /* uma interrupcao de linha que ficou esperando sai agora, no fim da tabela velha: depois ela gastaria a primeira entrada da nova */
    nop
    nop
    move.w  #0x2600,%sr
    jsr     giro_vint_fim
    cmp.l   #giro_hint_r,hintCaller+2
    bne.s   1f
    move.l  giro_tab,%a6
    rts
1:  move.l  giro_tab,giro_onde
    rts

/* void giro_raio(u16 du, s32 dv, bool vira): giro_r[j] = (V inteiro << 8) + U inteiro depois de j meios pontos; du = fracao de U, dv = V em 8.24 (menos de 1 em modulo, com 15 casas: a conta em 16 bits e exata) */
giro_raio:
    movem.l %d2-%d7,-(%sp)
    move.w  30(%sp),%d2
    move.l  32(%sp),%d3
    lea     giro_r,%a0
    move.w  #256,%d5
    move.w  38(%sp),%d7
    bsr.s   raio
    movem.l (%sp)+,%d2-%d7
    rts
/* o mesmo para a textura que anda 128 por fileira.  a0 = Par */
giro_raio7:
    move.l  %a0,-(%sp)
    move.w  P_DU(%a0),%d2
    move.l  P_DV7(%a0),%d3
    move.w  P_VIRA(%a0),%d7
    lea     giro_r7,%a0
    move.w  #128,%d5
    bsr.s   raio
    move.l  (%sp)+,%a0
    rts
/* d2 = fracao de U por passo, d3 = V por passo (8.24), d5 = bytes por fileira, d7 = U anda para a esquerda (o raio sai com o sinal trocado, a partir de V trocado), a0 = destino. A cada passo soma as fracoes; quem passa de 1 anda uma fileira ou um ponto */
raio:
    move.w  #0x8000,%d0                 /* meio: arredonda para o mais proximo. Do centro para os dois lados o erro e igual (truncando, as metades da tela se afastavam e o meio fazia um bico) */
    move.w  %d0,%d1
    moveq   #0,%d6
    tst.w   %d7
    beq.s   1f
    neg.l   %d3
    neg.w   %d5
1:  tst.l   %d3
    bpl.s   2f
    neg.l   %d3
    neg.w   %d5
2:  lsr.l   #8,%d3
    move.w  #33,%d4
    tst.w   %d7
    bne     4f
3:  .rept 8
    move.w  %d6,(%a0)+
    add.w   %d3,%d1
    bcc.s   .+4
    add.w   %d5,%d6
    add.w   %d2,%d0
    addx.w  %d7,%d6
    .endr
    dbra    %d4,3b
    rts
4:  moveq   #0,%d7
5:  .rept 8
    move.w  %d6,(%a0)+
    add.w   %d3,%d1
    bcc.s   .+4
    add.w   %d5,%d6
    add.w   %d2,%d0
    subx.w  %d7,%d6
    .endr
    dbra    %d4,5b
    rts

/* void giro_desenha(Par *p) */
giro_desenha:
    movem.l %d2-%d7/%a2-%a6,-(%sp)
    move.l  48(%sp),%a0
    move.w  %sr,-(%sp)
    move.w  #0x2700,%sr
    lea     0xC00004,%a5
    move.l  #0x40020010,%a4
    move.l  giro_onde,%a6
    cmp.l   #giro_hint_c,hintCaller+2   /* ainda sem interrupcao de linha (primeira imagem) */
    bne.s   1f
    move.l  #giro_hint_r,hintCaller+2
1:  move.w  (%sp)+,%sr
    move.w  P_N(%a0),%d4
    moveq   #8,%d5
/* O grupo inteiro existe em duas versoes: 1 = sem lista de fileiras escuras ou escondidas (P_ESCURO = 0), 2 = com ela.  Comeca na 2 se ha lista; quando ela acaba, segue na 1 */
    tst.l   P_ESCURO(%a0)
    bne     .Lgrupo2
    .macro PREPARA                      /* escolhe a reducao e monta o programa do grupo */
    move.w  (%a1)+,%d0
    move.l  %a1,P_GRUPOS(%a0)
    mulu.w  P_ESCALA(%a0),%d0           /* escala x 2048 */
    moveq   #4,%d6
    lea     P_TEX(%a0),%a1
    move.l  P_NEVOA(%a0),%d1            /* faixas de nevoa: cada grupo de fileiras tem as suas texturas, ja escurecidas */
    beq.s   1f
    move.l  %d1,%a1
    tst.l   (%a1)
    beq.s   3f
    add.l   #12,%d1
    move.l  %d1,P_NEVOA(%a0)
    bra.s   1f
3:  clr.l   P_NEVOA(%a0)
    lea     P_TEX(%a0),%a1
1:  move.l  (%a1),%d1
    move.l  %d1,P_T(%a0)
    subq.l  #1,%d1                      /* 1 = esta nevoa so tem a segunda reducao: usa ela mesmo de perto */
    beq.s   4f
    move.l  #0x100000,%d1
    cmp.l   P_PERTO(%a0),%d0
    bls.s   2f
4:  move.l  #0x100000,%d1
    lsr.l   #1,%d0
    moveq   #5,%d6
    move.l  4(%a1),P_T(%a0)
    cmp.l   %d1,%d0
    bls.s   2f
    lsr.l   #1,%d0
    moveq   #6,%d6
    move.l  8(%a1),P_T(%a0)
    cmp.l   %d1,%d0
    bls.s   2f
    move.l  %d1,%d0
2:  move.w  %d6,%d1
    add.w   %d1,%d1
    add.w   %d1,%d1
    move.l  P_LIMITE-16(%a0,%d1.w),P_LIM(%a0)
    lsl.l   #2,%d0
    move.w  %d0,%d2
    swap    %d0
    cmp.w   #6,%d0
    bcc.s   3f
    moveq   #6,%d0
3:  mulu.w  #102,%d0
    lea     giro_variantes-6*102,%a1
    add.l   %d0,%a1
    lea     102(%a1),%a2
    move.w  P_PASSO-16(%a0,%d1.w),%d3    /* 8 ou 7 */
    move.l  %a0,-(%sp)
    btst    #0,%d3
    beq.s   9f
    tst.b   P_TEM7+1(%a0)               /* 0 = falta fazer o raio, 1 = feito */
    bne.s   8f
    addq.b  #1,P_TEM7+1(%a0)
    movem.l %d2-%d7,-(%sp)
    bsr     giro_raio7
    movem.l (%sp)+,%d2-%d7
8:  tst.b   P_TEM7(%a0)                 /* qual par de V esta valendo */
    bne.s   11f
    st      P_TEM7(%a0)
    move.w  P_PV7(%a0),P_PVA(%a0)
    move.l  P_CV7(%a0),P_CVA(%a0)
11: lea     giro_r7,%a0
    bra.s   10f
9:  tst.b   P_TEM7(%a0)
    beq.s   12f
    sf      P_TEM7(%a0)
    move.w  P_PV(%a0),P_PVA(%a0)
    move.l  P_CV(%a0),P_CVA(%a0)
12: lea     giro_r,%a0
10:
    lea     giro_codigo,%a3
    move.w  #0x8000,%d1
    .rept 4
    add.w   %d2,%d1
    bcs.s   4f
    jsr     (%a1)
    bra.s   5f
4:  jsr     (%a2)
5:  lea     80(%a3),%a3
    .endr
    move.w  (%a0),%d2                   /* quanto a textura anda em meia tela: a mesma metade do programa serve aos dois lados */
    move.l  (%sp)+,%a0
    move.l  P_W(%a0),%a3
    move.l  P_DEST(%a0),%a2
    subq.w  #1,%d7
    .endm
    .macro CONTA s                      /* a1 = meio da fileira na textura */
    move.w  (%a3)+,%d0
    move.w  %d0,%d1
    muls.w  P_PU(%a0),%d0
    muls.w  P_PVA(%a0),%d1
    add.l   P_CU(%a0),%d0
    add.l   P_CVA(%a0),%d1
    swap    %d0
    asr.w   %d6,%d0
    swap    %d1
    asr.w   %d6,%d1
    and.w   P_LIM(%a0),%d1              /* a textura da a volta: a fileira cai sempre na mesma copia */
    cmp.w   P_LIM+2(%a0),%d1
    bcs     .Lpula\s
    ext.l   %d0
    ext.l   %d1
    asl.l   %d3,%d1
    add.l   %d1,%d0
    move.l  P_T(%a0),%a1
    add.l   %d0,%a1
    .endm
    .macro DESENHA
    sub.w   %d2,%a1
    jsr     giro_codigo
    add.w   %d2,%a1
    jsr     giro_codigo
    .endm
    .macro PROXIMA s
    lea     -1020(%a2),%a2
    subq.w  #1,%d5
    bne.s   6f
    moveq   #8,%d5
    lea     992(%a2),%a2
6:  subq.w  #1,%d4
    beq     .Lfim
    dbra    %d7,.Lfileira\s
    move.l  %a3,P_W(%a0)
    move.l  %a2,P_DEST(%a0)
    bra     .Lgrupo\s
    .endm
.Lgrupo1:
    move.l  P_GRUPOS(%a0),%a1
    move.w  (%a1)+,%d7
    beq     .Lfim
    PREPARA
.Lfileira1:
    CONTA   1
    DESENHA
.Lfeita1:
    PROXIMA 1
/* perto do comeco da textura: a metade que sobe (a de endereco menor) sai de uma volta adiante, onde o desenho e o mesmo */
.Lpula1:
    bsr.s   pula
    bra.s   .Lfeita1
pula:
    ext.l   %d0
    ext.l   %d1
    asl.l   %d3,%d1
    add.l   %d1,%d0
    move.l  P_T(%a0),%a1
    add.l   %d0,%a1
    move.w  %d6,%d0
    add.w   %d0,%d0
    add.w   %d0,%d0
    move.l  P_ANDA-16(%a0,%d0.w),%d0
    sub.w   %d2,%a1
    tst.w   %d2
    bmi.s   1f
    add.l   %d0,%a1
    jsr     giro_codigo
    sub.l   %d0,%a1
    add.w   %d2,%a1
    jmp     giro_codigo
1:  jsr     giro_codigo
    add.w   %d2,%a1
    add.l   %d0,%a1
    jmp     giro_codigo
.Lgrupo2:
    move.l  P_GRUPOS(%a0),%a1
    move.w  (%a1)+,%d7
    beq     .Lfim
    cmp.w   #1,%d7                      /* fileira sozinha e toda preta (junto do horizonte): so limpa, sem preparar o programa */
    bne.s   .Lnormal
    move.l  P_ESCURO(%a0),%a2
    tst.l   (%a2)
    bne.s   .Lnormal
    addq.l  #4,P_ESCURO(%a0)
    addq.l  #2,%a1
    move.l  %a1,P_GRUPOS(%a0)
    addq.l  #2,P_W(%a0)
    move.l  P_DEST(%a0),%a2
    moveq   #0,%d1
    moveq   #7,%d0
1:  move.l  %d1,(%a2)
    move.l  %d1,32(%a2)
    move.l  %d1,64(%a2)
    move.l  %d1,96(%a2)
    lea     128(%a2),%a2
    dbra    %d0,1b
    lea     -1020(%a2),%a2
    subq.w  #1,%d5                      /* as pretas sao as primeiras: nunca enchem um bloco nem a tela */
    subq.w  #1,%d4
    move.l  %a2,P_DEST(%a0)
    bra.s   .Lgrupo2
.Lnormal:
    PREPARA
.Lfileira2:
    move.l  P_ESCURO(%a0),%a1
    move.l  (%a1)+,%d0
    move.l  %a1,P_ESCURO(%a0)
    subq.l  #2,%d0                      /* mascara: 2 = fileira normal, e a lista continua; 1 = escondida pelo plano A: nem desenha; FFFFFFFF = a lista acabou */
    bne.s   .Lescuro
    CONTA   2
    DESENHA
.Lfeita2:
    PROXIMA 2
.Lpula2:
    bsr     pula
    bra.s   .Lfeita2
.Lescuro:
    addq.l  #1,%d0
    bne.s   3f
    addq.l  #2,%a3
    lea     1024(%a2),%a2
    bra.s   .Lfeita2
3:  addq.l  #1,%d0
    cmp.l   #0xFFFFFFFF,%d0
    bne.s   1f
    clr.l   P_ESCURO(%a0)
    bra     .Lfileira1
1:  move.l  %d0,-(%sp)                  /* apagar bits do indice da cor escurece */
    CONTA   3
    DESENHA
9:  move.l  (%sp)+,%d1
    lea     -1024(%a2),%a1
    moveq   #7,%d0
4:  and.l   %d1,(%a1)
    and.l   %d1,32(%a1)
    and.l   %d1,64(%a1)
    and.l   %d1,96(%a1)
    lea     128(%a1),%a1
    dbra    %d0,4b
    bra     .Lfeita2
.Lpula3:
    bsr     pula
    bra.s   9b
.Lfim:
    move.w  %sr,-(%sp)
    move.w  #0x2700,%sr
    cmp.l   #giro_hint_r,hintCaller+2
    bne.s   7f
    move.l  %a6,giro_onde
    move.l  #giro_hint_c,hintCaller+2
7:  move.w  (%sp)+,%sr
    movem.l (%sp)+,%d2-%d7/%a2-%a6
    rts

/* void giro_faixa_linhas(const s32 x[4], const s32 anda[3][4], u8 *b, u16 n, u16 cor, const u8 *alturas): x = 2 limites da esquerda, 2 da direita (1/512 de par de pontos); anda = quanto cada um anda ate a fileira seguinte, se as duas somam 4, 5 ou 6 linhas */
    .globl giro_faixa_linhas
giro_faixa_linhas:
    movem.l %d2-%d7/%a2-%a6,-(%sp)      /* 44 bytes */
    move.l  48(%sp),%a0
    move.l  52(%sp),%a1
    move.l  56(%sp),%a4
    move.l  68(%sp),%a2
    movem.l (%a0),%d0-%d3
    moveq   #0,%d7
1:  move.l  %d0,%d4
    cmp.l   %d1,%d4
    bge.s   2f
    move.l  %d1,%d4
2:  move.l  %d2,%d5
    cmp.l   %d3,%d5
    ble.s   3f
    move.l  %d3,%d5
3:  cmp.l   %d5,%d4
    bge.s   7f
    tst.l   %d5
    ble.s   7f
    cmp.l   #0x10000,%d4
    bge.s   7f
    tst.l   %d4
    bpl.s   4f
    moveq   #0,%d4
4:  cmp.l   #0x10000,%d5
    ble.s   5f
    move.l  #0x10000,%d5
5:  moveq   #9,%d6
    lsr.l   %d6,%d4
    lsr.l   %d6,%d5
    sub.w   %d4,%d5
    ble.s   7f
    subq.w  #1,%d5
    move.w  %d4,%d6                     /* byte = (j / 4) * 32 + j % 4 */
    and.w   #0xFFFC,%d6
    lsl.w   #3,%d6
    and.w   #3,%d4
    add.w   %d4,%d6
    lea     (%a4,%d6.w),%a5
    not.w   %d4
    and.w   #3,%d4                      /* quantos faltam no bloco */
    move.b  67(%sp),%d6
6:  move.b  %d6,(%a5)+
    dbra    %d4,8f
    moveq   #3,%d4
    lea     28(%a5),%a5
8:  dbra    %d5,6b
7:  moveq   #0,%d4
    move.b  (%a2)+,%d4
    add.b   (%a2),%d4
    subq.w  #4,%d4
    lsl.w   #4,%d4
    lea     (%a1,%d4.w),%a3
    add.l   (%a3)+,%d0
    add.l   (%a3)+,%d1
    add.l   (%a3)+,%d2
    add.l   (%a3)+,%d3
    addq.w  #1,%d7
9:  addq.l  #4,%a4
    move.w  %d7,%d4
    and.w   #7,%d4
    bne.s   10f
    lea     992(%a4),%a4
10: cmp.w   62(%sp),%d7
    bcs     1b
    movem.l (%sp)+,%d2-%d7/%a2-%a6
    rts

/* u16 giro_luz_celas(Luz *l): varre o chao pronto, de baixo para cima, em blocos de 8 x 8 pontos da tela; onde ha branco (byte EE: o unico do chao com o bit alto ligado, ver giro_sombra.py), copia o bloco para um sprite. Vizinhos na mesma faixa viram um sprite so, de ate 4 */
    .equ L_TELA,0
    .equ L_LINHAS,4
    .equ L_DEST,8
    .equ L_SPR,12
    .equ L_Y,16
    .equ L_ATR,18
    .equ L_BLOCOS,20
    .equ L_SPRITES,22
    .equ L_FAIXA,24
    .equ L_PILHA,26
    .globl giro_luz_celas
    .equ LUZ_TRES,9                     /* da faixa 9 em diante cada uma tem 3 fileiras, de 3, 3 e 2 linhas; antes, 4 de 2 (giro_forma_pista72) */
    .equ LUZ_PRIMEIRA,3                 /* acima dela a nevoa apaga o branco: basta o do proprio chao */
    .macro  sprite_novo                 /* d5 = blocos do sprite aberto; d1 = x */
    subq.w  #1,%d2
    bcs     .Lcheio
    tst.w   %d5
    beq.s   1f
    subq.w  #1,%d5
    addq.b  #4,-6(%a4)                  /* mais um bloco de largura */
    bra.s   2f
1:  subq.w  #1,%d7
    bcs     .Lsemsprite
    move.l  %d7,%d0
    swap    %d0
    move.w  %d0,(%a4)+
    clr.w   (%a4)+
    move.w  %a2,(%a4)+
    move.w  %d1,(%a4)+
    moveq   #3,%d5                      /* cabem mais 3 */
2:  addq.w  #1,%a2
    .endm
giro_luz_celas:
    movem.l %d2-%d7/%a2-%a6,-(%sp)
    move.l  48(%sp),%a6
    move.l  %sp,L_PILHA(%a6)
    move.l  L_LINHAS(%a6),%a1
    move.w  L_ATR(%a6),%a2
    move.l  L_DEST(%a6),%a3
    move.l  L_SPR(%a6),%a4
    move.w  L_Y(%a6),%d7
    swap    %d7
    move.w  L_SPRITES(%a6),%d7          /* alto: y; baixo: sprites que ainda cabem */
    move.w  L_BLOCOS(%a6),%d2
    move.l  #0x80808080,%d3
.Lfaixa:
    lea     -16(%a1),%a1
    sub.l   #0x80000,%d7
    move.l  L_TELA(%a6),%a5
    moveq   #0,%d5
    cmp.w   #LUZ_TRES,L_FAIXA(%a6)
    bcc     .Ltres
    add.w   (%a1),%a5                   /* 4 fileiras de 2 linhas: metade de um bloco, em seguida */
    moveq   #15,%d6                     /* 16 pares de blocos: os dois num teste so */
3:  move.l  (%a5)+,%d0
    or.l    (%a5)+,%d0
    or.l    (%a5)+,%d0
    or.l    (%a5)+,%d0
    lea     16(%a5),%a5
    or.l    (%a5)+,%d0
    or.l    (%a5)+,%d0
    or.l    (%a5)+,%d0
    or.l    (%a5)+,%d0
    lea     16(%a5),%a5
    and.l   %d3,%d0
    bne.s   5f
    moveq   #0,%d5
    dbra    %d6,3b
    bra     .Lprox
5:  lea     -64(%a5),%a5
    moveq   #1,%d4
6:  move.l  (%a5),%d0
    or.l    4(%a5),%d0
    or.l    8(%a5),%d0
    or.l    12(%a5),%d0
    and.l   %d3,%d0
    bne.s   8f
    moveq   #0,%d5
7:  lea     32(%a5),%a5
    dbra    %d4,6b
    dbra    %d6,3b
    bra     .Lprox
8:  moveq   #31,%d1
    sub.w   %d6,%d1
    sub.w   %d6,%d1
    sub.w   %d4,%d1
    lsl.w   #3,%d1
    add.w   #128,%d1
    sprite_novo
    .irp    k,0,4,8,12
    move.l  \k(%a5),%d0
    move.l  %d0,(%a3)+
    move.l  %d0,(%a3)+
    .endr
    bra.s   7b
.Ltres:                                 /* fileiras de 3, 3 e 2 linhas */
    move.l  %a1,L_LINHAS(%a6)
    move.l  %a5,%a0
    add.w   2(%a1),%a0
    move.w  14(%a1),%d0
    move.w  8(%a1),%a1
    add.l   %a5,%a1
    add.w   %d0,%a5
    moveq   #15,%d6
3:  move.l  (%a0),%d0
    or.l    (%a1),%d0
    or.l    (%a5),%d0
    or.l    32(%a0),%d0
    or.l    32(%a1),%d0
    or.l    32(%a5),%d0
    and.l   %d3,%d0
    bne.s   5f
    moveq   #0,%d5
    lea     64(%a0),%a0
    lea     64(%a1),%a1
    lea     64(%a5),%a5
    dbra    %d6,3b
    move.l  L_LINHAS(%a6),%a1
    bra     .Lprox
5:  moveq   #1,%d4
6:  move.l  (%a0),%d0
    or.l    (%a1),%d0
    or.l    (%a5),%d0
    and.l   %d3,%d0
    bne.s   8f
    moveq   #0,%d5
7:  lea     32(%a0),%a0
    lea     32(%a1),%a1
    lea     32(%a5),%a5
    dbra    %d4,6b
    dbra    %d6,3b
    move.l  L_LINHAS(%a6),%a1
    bra.s   .Lprox
8:  moveq   #31,%d1
    sub.w   %d6,%d1
    sub.w   %d6,%d1
    sub.w   %d4,%d1
    lsl.w   #3,%d1
    add.w   #128,%d1
    sprite_novo
    move.l  (%a0),%d0
    move.l  %d0,(%a3)+
    move.l  %d0,(%a3)+
    move.l  %d0,(%a3)+
    move.l  (%a1),%d0
    move.l  %d0,(%a3)+
    move.l  %d0,(%a3)+
    move.l  %d0,(%a3)+
    move.l  (%a5),%d0
    move.l  %d0,(%a3)+
    move.l  %d0,(%a3)+
    bra.s   7b
.Lprox:
    subq.w  #1,L_FAIXA(%a6)
    cmp.w   #LUZ_PRIMEIRA,L_FAIXA(%a6)
    bcc     .Lfaixa
    bra.s   .Lpronto
.Lsemsprite:
.Lcheio:                                /* acabou o lugar: ficam sem brilho so os de mais longe */
    addq.w  #1,%d2
.Lpronto:                               /* a6 = Luz em qualquer ponto de saida */
    move.l  L_PILHA(%a6),%sp
    move.w  %d2,L_BLOCOS(%a6)
    move.l  %a4,%d0
    sub.l   L_SPR(%a6),%d0
    lsr.l   #3,%d0
    movem.l (%sp)+,%d2-%d7/%a2-%a6
    rts

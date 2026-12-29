* A gente da cena na lista de sprites do video: os lacos que rodam para toda gente, todo quadro (objetos.c, poe_gente). Os numeros abaixo sao lugares das estruturas; o C confere cada um.
    .equ    O_NUM, 14
    .equ    O_CIMA, 39
    .equ    O_BAIXO, 40
    .equ    O_FICHA, 60
    .equ    O_PAL, 68
    .equ    O_TILE, 72
    .equ    O_CARREGADO, 76
    .equ    O_SOME, 85
    .equ    K_PQ, 4
    .equ    K_TIPO, 16
    .equ    K_N, 17
    .equ    F_QUADROS, 4
    .equ    F_DADOS, 8
    .equ    F_BANCO, 24
    .equ    G_LO, 0
    .equ    G_FIM, 4
    .equ    G_SPRITES, 8
    .equ    G_COB, 12
    .equ    G_CX, 16
    .equ    G_CY, 18
    .equ    G_N, 20
    .equ    G_TIPO, 22
    .equ    G_BANCO, 23
    .text
* As pecas de um desenho: d2 quantas - 1, d3 x, d4 y (ja com os 128 do video), d5 atributos, d6 numero, a0 lista do video, a1 pecas (dx, dy, 0, tamanho)
    .macro  PECAS tabela
9:  move.b  (%a1)+,%d0
    ext.w   %d0
    add.w   %d3,%d0
    move.b  (%a1)+,%d1
    ext.w   %d1
    add.w   %d4,%d1
    move.w  %d1,(%a0)+
    moveq   #15,%d1
    and.w   (%a1)+,%d1
    addq.b  #1,%d6
    move.b  %d1,(%a0)+
    move.b  %d6,(%a0)+
    move.w  %d5,(%a0)+
    move.w  %d0,(%a0)+
    move.b  \tabela(%pc,%d1.w),%d1
    add.w   %d1,%d5
    dbra    %d2,9b
    .endm
    .align  2
    .globl  pecas_poe
* u16 pecas_poe(u32 s, u32 x, u32 y, u32 atr, u32 n, u16 *para, const u16 *d)       n: numero da primeira; devolve o da seguinte
pecas_poe:
    movem.l %d2-%d6,-(%sp)
    movem.l 24(%sp),%d2-%d6/%a0-%a1
    subq.w  #1,%d2
    bcs.s   2f
    PECAS   tiles_tam
2:  moveq   #0,%d0
    move.b  %d6,%d0
    movem.l (%sp)+,%d2-%d6
    rts
tiles_tam:
    .byte   1,2,3,4,2,4,6,8,3,6,9,12,4,8,12,16
    .align  2
    .globl  gente_comum
* void gente_comum(Gente *g)        poe quem esta parado, sem nada do cenario por cima e com o banco do desenho ja aberto. Para no primeiro que nao e assim (o C faz esse) ou no fim
gente_comum:
    movem.l %d2-%d7/%a2-%a6,-(%sp)
    move.l  48(%sp),%a5
    move.l  G_LO(%a5),%a3
    move.l  G_FIM(%a5),%d7
    move.l  G_COB(%a5),%a6
    move.w  G_N(%a5),%d6
    move.w  %d6,%d0
    lsl.w   #3,%d0
    move.l  G_SPRITES(%a5),%a4
    add.w   %d0,%a4
    bra.s   3f
1:  addq.l  #4,%a3                  /* este nao aparece, ou ja foi */
3:  cmp.l   %a3,%d7
    bls     fim
    move.l  (%a3),%a2
    move.l  (%a2),%d2               /* x e y */
    move.w  %d2,%d4
    asr.w   #4,%d4
    sub.w   G_CY(%a5),%d4
    moveq   #16,%d0
    add.w   %d4,%d0
    cmp.w   #316,%d0
    bhi.s   1b
    move.l  %d2,%d3
    swap    %d3
    asr.w   #4,%d3
    sub.w   G_CX(%a5),%d3
    moveq   #64,%d0
    add.w   %d3,%d0
    cmp.w   #384,%d0
    bhi.s   1b
    move.w  O_CARREGADO(%a2),%d5
    cmp.w   #-1,%d5
    beq.s   1b
    and.w   #0x7FFF,%d5
    tst.b   O_CIMA(%a2)
    beq.s   7f
    tst.b   O_BAIXO(%a2)
    bne.s   8f                      /* as duas metades na frente do cenario: nada passa por cima (quase toda a gente das pracas) */
7:  moveq   #0,%d0
    move.b  O_NUM(%a2),%d0
    add.w   %d0,%d0                 /* vezes 146, o tamanho de cada cobertura */
    move.w  %d0,%d1
    lsl.w   #3,%d1
    add.w   %d1,%d0
    lsl.w   #3,%d1
    add.w   %d1,%d0
    lea     (%a6,%d0.w),%a0
    cmp.l   (%a0),%d2               /* parado: o que passa na frente dele nao mudou */
    bne     fim
    cmp.w   K_PQ(%a0),%d5
    bne     fim
    move.b  G_TIPO(%a5),%d0
    tst.b   O_CIMA(%a2)
    beq.s   4f
    addq.b  #1,%d0
4:  tst.b   O_BAIXO(%a2)
    beq.s   5f
    addq.b  #2,%d0
5:  cmp.b   K_TIPO(%a0),%d0
    bne     fim
    move.b  K_N(%a0),%d0
    or.b    O_SOME(%a2),%d0
    bne     fim
8:  move.l  O_FICHA(%a2),%a1
    move.b  F_BANCO(%a1),%d0
    beq.s   6f
    cmp.b   G_BANCO(%a5),%d0
    beq.s   6f
    move.b  %d0,G_BANCO(%a5)        /* o desenho deste mora noutro banco: abre a janela 4 */
    moveq   #0,%d1
    move.b  %d0,%d1
    lea     banco_fisico,%a0
    moveq   #0,%d0
    move.b  (%a0,%d1.w),%d0
    move.l  %d0,-(%sp)
    pea     4.w
    jsr     SYS_setBank
    addq.l  #8,%sp
    move.l  O_FICHA(%a2),%a1
6:  move.b  O_PAL(%a2),%d1
    moveq   #0x33,%d0
    and.w   %d1,%d0
    cmp.w   #3,%d0
    bhi     fim
    ror.w   #3,%d0                  /* a linha de cor, nos bits 13 e 14 */
    move.l  F_QUADROS(%a1),%a0
    add.w   %d5,%d5
    moveq   #0,%d1
    move.w  (%a0,%d5.w),%d1
    add.l   %d1,%d1
    move.l  F_DADOS(%a1),%a1
    add.l   %d1,%a1
    move.w  #0x8000,%d5
    or.w    %d0,%d5
    or.w    O_TILE(%a2),%d5
    moveq   #0,%d2
    move.b  (%a1),%d2
    move.w  %d2,%d0
    add.w   %d6,%d0
    cmp.w   #62,%d0                 /* a lista do video esta no fim: o C decide */
    bhi     fim
    addq.l  #4,%a3
    subq.w  #1,%d2
    bcs     3b
    addq.l  #6,%a1
    moveq   #0x40,%d0
    add.w   %d0,%d0
    add.w   %d0,%d3
    add.w   %d0,%d4
    move.l  %a4,%a0
    PECAS   tiles_tam2
    move.l  %a0,%a4
    bra     3b
fim:
    move.l  %a3,G_LO(%a5)
    and.w   #255,%d6
    move.w  %d6,G_N(%a5)
    movem.l (%sp)+,%d2-%d7/%a2-%a6
    rts
tiles_tam2:
    .byte   1,2,3,4,2,4,6,8,3,6,9,12,4,8,12,16

* ---- move_objetos: anda e anima todo mundo da cena (fora da luta)
    .equ    O_TIPO, 6
    .equ    O_VISIVEL, 7
    .equ    O_DIR, 8
    .equ    O_CHAVE, 10
    .equ    O_FALTA, 16
    .equ    O_ATRASO, 18
    .equ    O_CONTA, 19
    .equ    O_DORME, 20
    .equ    O_ANIM, 28
    .equ    O_TEMPO, 30
    .equ    O_VEZES, 33
    .equ    O_PEDACOS, 69
    .equ    O_QUADRO, 74
    .equ    O_ATRAS, 78
    .equ    O_LISTA, 79
    .equ    O_PULO, 80
    .equ    O_NA_TELA, 84
    .equ    O_TAM, 88
    .equ    F_PEDACOS, 22
    .align  2
    .globl  move_comum
* u8 *move_comum(Objeto *o, u32 quantos, const Janela *j, u8 *lista)        devolve o fim da lista de quem esta perto da tela
move_comum:
    movem.l %d2-%d7/%a2-%a4,-(%sp)
    move.l  40(%sp),%a2
    move.l  44(%sp),%d7
    move.l  48(%sp),%a4
    move.l  52(%sp),%a3
    movem.w (%a4)+,%d2-%d5          /* x0, largura, y0, altura; a4: x e y de quem ainda conta como perto */
    subq.w  #1,%d7
    bcs     9f
1:  move.w  (%a2),%d0
    sub.w   %d2,%d0
    cmp.w   %d3,%d0
    bcc     20f
    move.w  2(%a2),%d0
    sub.w   %d4,%d0
    cmp.w   %d5,%d0
    bcc.s   20f
    move.b  O_TIPO(%a2),%d6
    bmi.s   20f
    tst.b   O_VISIVEL(%a2)
    beq.s   20f
    tst.b   O_NA_TELA(%a2)
    beq     30f
2:  cmp.b   #7,%d6
    bcc.s   8f
    move.b  O_FALTA(%a2),%d0
    or.b    O_PULO(%a2),%d0
    bne     40f
3:  tst.l   O_FICHA(%a2)
    beq.s   8f
    tst.b   O_PULO(%a2)
    bne     50f
4:  move.b  O_NUM(%a2),(%a3)+
    move.b  O_TEMPO(%a2),%d0
    beq     60f
    subq.b  #1,%d0
    move.b  %d0,O_TEMPO(%a2)
    beq     60f
    move.l  O_ANIM(%a2),%d0
    move.l  O_CHAVE(%a2),%d1
    eor.l   %d1,%d0
    and.l   #0xFFFF00FF,%d0
    bne     70f
    move.b  O_DIR(%a2),%d0
    cmp.b   O_CHAVE+2(%a2),%d0
    bne     70f
8:  lea     O_TAM(%a2),%a2
    dbra    %d7,1b
9:  move.l  %a3,%d0
    movem.l (%sp)+,%d2-%d7/%a2-%a4
    rts
20: tst.b   O_NA_TELA(%a2)          /* longe da janela: so o passo */
    bne.s   25f
21: tst.b   O_VEZES(%a2)
    beq.s   22f
    move.b  #2,O_VEZES(%a2)
22: move.b  O_FALTA(%a2),%d0
    or.b    O_PULO(%a2),%d0
    beq.s   8b
    cmp.b   #7,O_TIPO(%a2)
    bcc.s   8b
    move.l  %a2,-(%sp)
    jsr     integra
    addq.l  #4,%sp
    bra.s   8b
25: move.l  %a2,-(%sp)
    jsr     sai_da_janela
    addq.l  #4,%sp
    clr.b   O_NA_TELA(%a2)
    bra.s   21b
30: move.l  %a2,-(%sp)
    jsr     entra_na_janela
    addq.l  #4,%sp
    move.b  #1,O_NA_TELA(%a2)
    move.b  O_TIPO(%a2),%d6
    bra     2b
40: move.l  %a2,-(%sp)
    jsr     integra
    addq.l  #4,%sp
    bra     3b
50: move.w  (%a2),%d0               /* no meio de um pulo: num passo pode sair de perto */
    sub.w   (%a4),%d0
    cmp.w   #384*16,%d0
    bcc.s   8b
    move.w  2(%a2),%d0
    sub.w   2(%a4),%d0
    cmp.w   #336*16,%d0
    bcc     8b
    bra     4b
60: pea     1.w
    bra.s   71f
70: clr.l   -(%sp)
71: move.l  %a2,-(%sp)
    jsr     passa_animacao
    addq.l  #8,%sp
    bra     8b

* ---- roteiros_roda: de quem e a vez neste quadro
    .globl  vez_comum
* u16 vez_comum(Objeto *o, u32 quantos, u8 *prontos, u32 fora)      fora: o tipo de quem nao existe
vez_comum:
    movem.l %d2-%d4/%a2,-(%sp)
    move.l  20(%sp),%a0
    move.l  24(%sp),%d0
    move.l  28(%sp),%a1
    move.l  32(%sp),%d3
    move.l  %a1,%a2
    moveq   #0,%d2
    subq.w  #1,%d0
    bcs.s   9f
1:  tst.b   O_DORME(%a0)
    bne.s   3f
    cmp.b   O_TIPO(%a0),%d3
    beq.s   3f
    subq.b  #1,O_CONTA(%a0)
    bhi.s   3f
    move.b  O_ATRASO(%a0),O_CONTA(%a0)
    move.b  %d2,(%a1)+
3:  lea     O_TAM(%a0),%a0
    addq.b  #1,%d2
    dbra    %d0,1b
9:  move.l  %a1,%d0
    sub.l   %a2,%d0
    movem.l (%sp)+,%d2-%d4/%a2
    rts

* ---- desenha_objetos: quem aparece, na ordem do desenho
    .equ    A_PERTO, 0
    .equ    A_VISTO, 4
    .equ    A_ORDEM, 8
    .equ    A_LO, 12
    .equ    A_CHAVE, 16
    .equ    A_REC, 20
    .equ    A_N_PERTO, 24
    .equ    A_Q, 26
    .equ    A_CAM, 28
    .equ    A_LIDER, 30
    .equ    A_SEG, 31
    .globl  arruma_comum
* u16 arruma_comum(Arruma *a)       devolve 1 se alguem tem desenho novo para copiar
arruma_comum:
    movem.l %d2-%d7/%a2-%a6,-(%sp)
    move.l  48(%sp),%a6
    move.l  A_PERTO(%a6),%a0
    move.l  A_VISTO(%a6),%a1
    move.l  A_LO(%a6),%a2           /* emprestado: os que chegaram agora */
    moveq   #2,%d2
    moveq   #1,%d3
    moveq   #0,%d0
    move.w  A_N_PERTO(%a6),%d7
    bra.s   2f
1:  move.b  (%a0)+,%d0
    tst.b   (%a1,%d0.w)
    bne.s   0f
    move.b  %d0,(%a2)+
0:  move.b  %d2,(%a1,%d0.w)
2:  dbra    %d7,1b
    move.l  A_ORDEM(%a6),%a0        /* quem ja estava, na ordem do quadro anterior (quase sempre ja certa) */
    move.l  %a0,%a3
    move.w  A_Q(%a6),%d7
    bra.s   4f
3:  move.b  (%a0)+,%d0
    cmp.b   (%a1,%d0.w),%d2
    beq.s   0f
    clr.b   (%a1,%d0.w)
    dbra    %d7,3b
    bra.s   5f
0:  move.b  %d3,(%a1,%d0.w)
    move.b  %d0,(%a3)+
4:  dbra    %d7,3b
5:  move.l  A_LO(%a6),%a0
    bra.s   7f
6:  move.b  (%a0)+,%d0
    move.b  %d3,(%a1,%d0.w)
    move.b  %d0,(%a3)+
7:  cmp.l   %a0,%a2
    bhi.s   6b
    move.l  A_ORDEM(%a6),%a0
    move.l  %a3,%d7
    sub.l   %a0,%d7
    move.w  %d7,A_Q(%a6)
    beq     19f
    subq.w  #1,%d7
    move.w  %d7,%d6
    lea     obj_em,%a4              /* a chave: lista, faixa de 4 pontos na tela, ordem no grupo, numero */
    move.l  A_CHAVE(%a6),%a5
    moveq   #-1,%d0
    move.l  %d0,(%a5)+
    move.w  A_CAM(%a6),%d5
    move.b  A_LIDER(%a6),%d4
    move.b  A_SEG(%a6),%d3
10: moveq   #0,%d2
    move.b  (%a0)+,%d2
    move.w  %d2,%d0
    add.w   %d0,%d0
    add.w   %d0,%d0
    move.l  (%a4,%d0.w),%a2
    move.w  2(%a2),%d0
    sub.w   %d5,%d0
    and.w   #0xFC0,%d0
    tst.w   O_ATRAS(%a2)
    bne.s   14f
    or.w    #0x8000,%d0
11: cmp.b   %d2,%d4
    beq.s   16f
    cmp.b   %d2,%d3
    beq.s   17f
12: swap    %d0
    move.w  %d2,%d0
    move.l  %a5,%a3
13: move.l  -(%a3),%d1
    cmp.l   %d0,%d1
    bcc.s   0f
    move.l  %d1,4(%a3)
    bra.s   13b
0:  move.l  %d0,4(%a3)
    addq.l  #4,%a5
    dbra    %d7,10b
    bra.s   18f
14: tst.b   O_ATRAS(%a2)            /* atras de tudo: 0; senao a lista do 8E: 8 na frente, 4 atras dos comuns */
    bne.s   11b
    move.b  O_LISTA(%a2),%d1
    btst    #3,%d1
    beq.s   15f
    or.w    #0xC000,%d0
    bra.s   11b
15: btst    #2,%d1
    beq.s   0f
    or.w    #0x4000,%d0
    bra.s   11b
0:  or.w    #0x8000,%d0
    bra.s   11b
16: addq.w  #2,%d0
    bra.s   12b
17: addq.w  #1,%d0
    bra.s   12b
18: move.l  A_CHAVE(%a6),%a5
    addq.l  #6,%a5
    move.l  A_ORDEM(%a6),%a0
    move.l  A_LO(%a6),%a3
    move.l  A_REC(%a6),%a1
    moveq   #0,%d5
20: move.w  (%a5)+,%d0
    addq.l  #2,%a5
    move.b  %d0,(%a0)+
    add.w   %d0,%d0
    add.w   %d0,%d0
    move.l  (%a4,%d0.w),%a2
    move.l  %a2,(%a3)+
    tst.l   (%a1,%d0.w)
    bne.s   21f
    move.w  O_QUADRO(%a2),%d0
    cmp.w   O_CARREGADO(%a2),%d0
    bne.s   21f
    moveq   #0,%d0
    move.b  O_PEDACOS(%a2),%d0      /* falta lugar na memoria de video? */
    move.l  O_FICHA(%a2),%a2
    cmp.w   F_PEDACOS(%a2),%d0
    bcs.s   21f
    dbra    %d6,20b
    bra.s   22f
21: moveq   #1,%d5
    dbra    %d6,20b
22: move.w  %d5,%d0
    ext.l   %d0
    movem.l (%sp)+,%d2-%d7/%a2-%a6
    rts
19: moveq   #0,%d0
    movem.l (%sp)+,%d2-%d7/%a2-%a6
    rts

* ---- passo_lider: em quem o Crono encosta (C0:9923)
    .globl  toca_comum
* u16 toca_comum(const Objeto *o, u32 i, u32 px, u32 py, u32 seg)      do objeto i para tras ate o 1; px e py ja com a conta 1 menor do original; devolve o numero de quem foi tocado, ou 0
toca_comum:
    movem.l %d2-%d5,-(%sp)
    movem.l 20(%sp),%a0
    movem.l 24(%sp),%d0-%d3         /* i, px, py, seg */
    move.w  %d0,%d4
    beq.s   9f
    bra.s   2f
1:  lea     -O_TAM(%a0),%a0
    subq.w  #1,%d4
    beq.s   9f
2:  tst.b   O_NA_TELA(%a0)
    beq.s   1b
    move.b  O_TIPO(%a0),%d0         /* o grupo nao conta, nem quem nao existe */
    bmi.s   1b
    subq.b  #3,%d0
    bcs.s   1b
    move.w  2(%a0),%d0
    sub.w   %d2,%d0
    cmp.w   %d3,%d4
    bcc.s   3f
    subq.w  #1,%d0
3:  add.w   #223,%d0
    cmp.w   #446,%d0
    bhi.s   1b
    move.w  (%a0),%d0
    sub.w   %d1,%d0
    add.w   #223,%d0
    cmp.w   #446,%d0
    bhi.s   1b
9:  moveq   #0,%d0
    move.w  %d4,%d0
    movem.l (%sp)+,%d2-%d5
    rts

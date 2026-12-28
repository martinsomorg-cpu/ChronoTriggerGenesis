/* Listas de sprites do motor. O byte "link" nunca e tocado: a corrente fica pronta desde o comeco. */
/* u16 m7_molde(VDPSprite *s, const s16 *molde, s16 x, s16 y, u16 atributo): poe um desenho feito de varios sprites; devolve quantos. */
/*   molde: quantos; depois, para cada um: dy, forma << 8, blocos a somar, dx */
    .globl m7_molde
m7_molde:
    move.l  4(%sp),%a0
    move.l  8(%sp),%a1
    movem.l %d2-%d5,-(%sp)
    move.w  30(%sp),%d3
    add.w   #128,%d3
    move.w  34(%sp),%d4
    add.w   #128,%d4
    move.w  38(%sp),%d5
    moveq   #0,%d0
    move.w  (%a1)+,%d0
    move.w  %d0,%d1
    subq.w  #1,%d1
1:  move.w  (%a1)+,%d2
    add.w   %d4,%d2
    move.w  %d2,(%a0)+
    move.b  (%a1),(%a0)
    addq.l  #2,%a0
    addq.l  #2,%a1
    move.w  (%a1)+,%d2
    add.w   %d5,%d2
    move.w  %d2,(%a0)+
    move.w  (%a1)+,%d2
    add.w   %d3,%d2
    move.w  %d2,(%a0)+
    dbra    %d1,1b
    movem.l (%sp)+,%d2-%d5
    rts

/* VDPSprite *m7_poe_marcas(VDPSprite *s, const M7Marca *m, u16 n, const M7Linha *t, u16 c, u16 atributo, s16 dh, u16 y, VDPSprite *fim) */
    .globl m7_poe_marcas
m7_poe_marcas:
    movem.l %d2-%d7/%a2-%a6,-(%sp)    /* 44 bytes */
    move.l  48(%sp),%a0
    move.l  52(%sp),%a1
    move.w  58(%sp),%d5
    move.l  60(%sp),%a2
    move.w  66(%sp),%d6
    move.w  70(%sp),%a5
    move.w  74(%sp),%a3
    move.w  78(%sp),%a4
    moveq   #-1,%d0
    subq.w  #1,%d5
    bmi     9f
1:  move.w  (%a1),%d1
    cmp.b   2(%a1),%d0    /* marcas da mesma linha andam juntas: a conta da posicao e uma so */
    beq.s   2f
    moveq   #0,%d0
    move.b  2(%a1),%d0
    move.w  %d0,%d4
    lsl.w   #3,%d4
    lea     4(%a2,%d4.w),%a6
    move.w  (%a6)+,%d2
    move.w  %d6,%d3
    mulu.w  %d2,%d3
    swap    %d3
    add.w   (%a6),%d3
    cmp.w   %d2,%d3
    blt.s   2f
    sub.w   %d2,%d3
2:  sub.w   %d3,%d1
    cmp.w   #-32,%d1
    bgt.s   3f
    add.w   %d2,%d1
3:  cmp.w   #256,%d1
    bge.s   8f
    cmp.l   80(%sp),%a0
    bcc.s   9f
    moveq   #0,%d4
    move.b  3(%a1),%d4
    add.w   %a4,%d4
    move.w  %a3,%d7
    beq.s   4f
    muls.w  8(%a1),%d7
    addq.w  #8,%d7
    asr.w   #4,%d7
    add.w   %d7,%d4
4:  move.w  %d4,(%a0)+
    move.b  4(%a1),(%a0)
    addq.l  #2,%a0
    moveq   #0,%d4
    cmp.w   #69,%d1    /* um desenho para cada terco da tela */
    blt.s   5f
    cmp.w   #154,%d1
    blt.s   6f
    move.b  7(%a1),%d4
    bra.s   7f
5:  move.b  5(%a1),%d4
    bra.s   7f
6:  move.b  6(%a1),%d4
7:  add.w   %a5,%d4
    move.w  %d4,(%a0)+
    move.w  %d1,%d4
    add.w   #128,%d4
    move.w  %d4,(%a0)+
    add.w   %d2,%d1
    bra.s   3b
8:  lea     10(%a1),%a1
    dbra    %d5,1b
9:  move.l  %a0,%d0
    movem.l (%sp)+,%d2-%d7/%a2-%a6
    rts

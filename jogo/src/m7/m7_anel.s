/* Atualiza o anel: posicao, rolagem e so os pontos novos, de 8 em 8. Primeiro as linhas soltas, depois os pares (qualquer conta pode ser 0).
   Nao pode ser interrompido por codigo que mexa no video.  void m7_anel(Estado *e, u16 c, u16 soltas, u16 pares, u16 rolagem) */
    .text
    .align 2
    .globl m7_anel
m7_anel:
    movem.l %d2-%d7/%a2-%a6,-(%sp)
    move.l  48(%sp),%a0
    move.w  54(%sp),%a1
    move.w  66(%sp),%a6
    lea     0xC00000,%a4
    lea     0xC00004,%a5
    move.w  58(%sp),%d7
    subq.w  #1,%d7
    bmi     sfim
slin:
    move.l  (%a0)+,%a2                  /* linha esticada */
    move.w  %a1,%d0
    move.w  (%a0)+,%d2                  /* pontos de uma volta */
    mulu.w  %d2,%d0
    swap    %d0
    add.w   (%a0)+,%d0                  /* acerto: menos meia tela */
    cmp.w   %d2,%d0
    bcs.s   1f
    sub.w   %d2,%d0
1:  move.w  (%a0),%d3                   /* posicao antiga */
    move.w  %d0,(%a0)+
    move.w  (%a0)+,%d4                  /* giro do anel */
    sub.w   %d0,%d3                     /* pontos novos na esquerda */
    bcc.s   2f
    add.w   %d2,%d3
    sub.w   %d2,%d4
    move.w  %d4,-2(%a0)
2:  add.w   %d0,%d4
    move.w  %d4,%d5
    neg.w   %d5
    move.w  %a6,(%a5)                   /* rolagem, direto no video */
    move.w  #3,(%a5)
    move.w  %d5,(%a4)
    addq.w  #4,%a6
    subq.w  #1,%d3
    cmp.w   #55,%d3                     /* 0 ou mais de 56 pontos novos: caso raro */
    bhi     sraro
    moveq   #7,%d5
    and.w   %d0,%d5
    add.w   %d5,%d3
    lsr.w   #3,%d3                      /* blocos inteiros a escrever */
    sub.w   %d5,%d0
    add.w   #256,%d0                    /* a outra ponta da tela cai depois do fim da linha? entao le do comeco dela */
    cmp.w   %d2,%d0
    bcs.s   3f
    lsr.w   #1,%d0
    add.w   %d0,%a2
    move.l  %a2,%a3
    lsr.w   #1,%d2
    sub.w   %d2,%a3
    bra.s   7f
3:  lsr.w   #1,%d0
    add.w   %d0,%a2
    move.l  %a2,%a3
7:  lea     -128(%a2),%a2
    and.w   #0xF8,%d4
    add.w   %d4,%d4
    add.w   %d4,%d4
    move.l  (%a2)+,%d0
    add.w   %d5,%d5
    beq.s   4f
    add.w   %d5,%d5
    move.l  (%a3),%d1
    eor.l   %d0,%d1
    and.l   smasc(%pc,%d5.w),%d1
    eor.l   %d1,%d0
4:  move.w  (%a0)+,%d6
    move.w  (%a0)+,%d5
    move.w  %d4,%d1
    or.w    %d6,%d1
    move.w  %d1,(%a5)
    move.w  %d5,(%a5)
    move.l  %d0,(%a4)
    bra.s   6f
smasc: .long 0, 0xF0000000, 0xFF000000, 0xFFF00000, 0xFFFF0000, 0xFFFFF000, 0xFFFFFF00, 0xFFFFFFF0
5:  add.w   #32,%d4
    and.w   #0x3E0,%d4
    move.w  %d4,%d1
    or.w    %d6,%d1
    move.w  %d1,(%a5)
    move.w  %d5,(%a5)
    move.l  (%a2)+,(%a4)
6:  dbra    %d3,5b
    dbra    %d7,slin
    bra.s   sfim
sraro:                                   /* nada novo, ou quase tudo (linha trocada de escala, camera para tras): refaz a entrada inteira */
    addq.w  #1,%d3
    beq.s   snada
    move.l  %a0,-(%sp)
    move.l  %a1,-(%sp)
    move.w  %a6,%d0
    subq.w  #4,%d0
    move.l  %d0,-(%sp)
    pea     0.w
    move.l  %a1,-(%sp)
    pea     -12(%a0)
    bsr     m7_inteira
    lea     16(%sp),%sp
    move.l  (%sp)+,%a1
    move.l  (%sp)+,%a0
snada:
    addq.l  #4,%a0
    dbra    %d7,slin
sfim:
    move.w  62(%sp),%d7
    subq.w  #1,%d7
    bmi     pfim
plin:
    move.l  (%a0)+,%a2                  /* linha esticada */
    move.w  %a1,%d0
    move.w  (%a0)+,%d2                  /* pontos de uma volta */
    mulu.w  %d2,%d0
    swap    %d0
    add.w   (%a0)+,%d0                  /* acerto: menos meia tela */
    cmp.w   %d2,%d0
    bcs.s   1f
    sub.w   %d2,%d0
1:  move.w  (%a0),%d3                   /* posicao antiga */
    move.w  %d0,(%a0)+
    move.w  (%a0)+,%d4                  /* giro do anel */
    sub.w   %d0,%d3                     /* pontos novos na esquerda */
    bcc.s   2f
    add.w   %d2,%d3
    sub.w   %d2,%d4
    move.w  %d4,-2(%a0)
2:  add.w   %d0,%d4
    move.w  %d4,%d5
    neg.w   %d5
    move.w  %a6,(%a5)                   /* rolagem, direto no video */
    move.w  #3,(%a5)
    move.w  %d5,(%a4)
    move.w  %d5,(%a4)                   /* plano B: nao tem nada desenhado aqui embaixo */
    move.w  %d5,(%a4)
    addq.w  #8,%a6
    subq.w  #1,%d3
    cmp.w   #55,%d3
    bhi     praro
    moveq   #7,%d5
    and.w   %d0,%d5
    add.w   %d5,%d3
    lsr.w   #3,%d3                      /* blocos inteiros a escrever */
    sub.w   %d5,%d0
    add.w   %d0,%a2
    lea     256(%a2),%a3
    add.w   #256,%d0                    /* a outra ponta da tela cai depois do fim da linha? entao le do comeco dela */
    cmp.w   %d2,%d0
    bcs.s   3f
    sub.w   %d2,%a3
3:
    and.w   #0xF8,%d4
    add.w   %d4,%d4
    add.w   %d4,%d4
    move.l  (%a2)+,%d0
    move.l  (%a2)+,%d2
    add.w   %d5,%d5
    beq.s   4f
    add.w   %d5,%d5                     /* o bloco da emenda mostra as duas pontas da tela */
    move.l  pmasc(%pc,%d5.w),%d5
    move.l  (%a3)+,%d1
    eor.l   %d0,%d1
    and.l   %d5,%d1
    eor.l   %d1,%d0
    move.l  (%a3),%d1
    eor.l   %d2,%d1
    and.l   %d5,%d1
    eor.l   %d1,%d2
4:  move.w  (%a0)+,%d6
    move.w  (%a0)+,%d5
    move.w  %d4,%d1
    or.w    %d6,%d1
    move.w  %d1,(%a5)
    move.w  %d5,(%a5)
    move.l  %d0,(%a4)
    move.l  %d2,(%a4)
    bra.s   6f
pmasc: .long 0, 0xF0000000, 0xFF000000, 0xFFF00000, 0xFFFF0000, 0xFFFFF000, 0xFFFFFF00, 0xFFFFFFF0
5:  add.w   #32,%d4
    and.w   #0x3E0,%d4
    move.w  %d4,%d1
    or.w    %d6,%d1
    move.w  %d1,(%a5)
    move.w  %d5,(%a5)
    move.l  (%a2)+,(%a4)
    move.l  (%a2)+,(%a4)
6:  dbra    %d3,5b
    dbra    %d7,plin
    bra.s   pfim
praro:                                   /* nada novo, ou quase tudo (linha trocada de escala, camera para tras): refaz a entrada inteira */
    addq.w  #1,%d3
    beq.s   pnada
    move.l  %a0,-(%sp)
    move.l  %a1,-(%sp)
    move.w  %a6,%d0
    subq.w  #8,%d0
    move.l  %d0,-(%sp)
    pea     1.w
    move.l  %a1,-(%sp)
    pea     -12(%a0)
    bsr     m7_inteira
    lea     16(%sp),%sp
    move.l  (%sp)+,%a1
    move.l  (%sp)+,%a0
pnada:
    addq.l  #4,%a0
    dbra    %d7,plin
pfim:
    movem.l (%sp)+,%d2-%d7/%a2-%a6
    rts
    .globl m7_inteira
/* Refaz uma entrada inteira, com o anel dela voltando ao comeco: 32 blocos seguidos, sem dar a volta.
   void m7_inteira(Estado *e, u16 c, u16 par, u16 rolagem) */
m7_inteira:
    movem.l %d2-%d7/%a2-%a6,-(%sp)
    move.l  48(%sp),%a0
    move.w  54(%sp),%d0
    move.w  62(%sp),%a6
    lea     0xC00000,%a4
    lea     0xC00004,%a5
    move.l  (%a0)+,%a2
    move.w  (%a0)+,%d2
    mulu.w  %d2,%d0
    swap    %d0
    add.w   (%a0)+,%d0
    cmp.w   %d2,%d0
    bcs.s   1f
    sub.w   %d2,%d0
1:  move.w  %d0,(%a0)+
    moveq   #7,%d5
    and.w   %d0,%d5
    sub.w   %d5,%d0
    move.w  %d0,%d1
    neg.w   %d1
    move.w  %d1,(%a0)+
    move.w  (%a0)+,%d3
    move.w  (%a0),%d4
    move.w  %d5,%d1
    neg.w   %d1
    move.w  %a6,(%a5)
    move.w  #3,(%a5)
    move.w  %d1,(%a4)
    move.w  #0,(%a4)
    tst.w   58(%sp)
    beq.s   1f
    move.w  %d1,(%a4)
1:  move.w  %d2,%a3                     /* pontos de uma volta */
    add.w   #64,%d2                     /* pontos guardados: uma volta e mais 64, e nunca menos de 264 (pista.py) */
    cmp.w   #264,%d2
    bcc.s   2f
    move.w  #264,%d2
2:  sub.w   %d0,%d2
    lsr.w   #3,%d2
    subq.w  #1,%d2                      /* blocos seguidos que ha depois do primeiro */
    move.w  %d3,%d7                     /* endereco inteiro num registro: soma 32 a cada bloco */
    swap    %d7
    move.w  %d4,%d7
    move.l  #0x200000,%d3
    add.w   %d5,%d5
    add.w   %d5,%d5
    move.l  qmasc(%pc,%d5.w),%d6
    move.w  %d0,%d1
    add.w   #256,%d1
    moveq   #31,%d5                     /* quantos faltam */
    tst.w   58(%sp)
    bne     qp
    bra     qs
qmasc: .long 0, 0xF0000000, 0xFF000000, 0xFFF00000, 0xFFFF0000, 0xFFFFF000, 0xFFFFFF00, 0xFFFFFFF0
qfim:
    movem.l (%sp)+,%d2-%d7/%a2-%a6
    rts
qs: lsr.w   #1,%d0
    add.w   %d0,%a2
    move.w  %a3,%d4
    lsr.w   #1,%d4                      /* em bytes */
    lea     128(%a2),%a0
    cmp.w   %a3,%d1
    bcs.s   1f
    sub.w   %d4,%a0
1:  move.w  %d4,%a3
    move.w  %d4,%d1
    lsr.w   #2,%d1
    move.w  %d1,%a1                     /* blocos de uma volta: o que ha a mais depois de voltar */
    move.l  (%a2)+,%d0
    move.l  (%a0),%d1
    eor.l   %d0,%d1
    and.l   %d6,%d1
    eor.l   %d1,%d0
    move.l  %d7,(%a5)
    move.l  %d0,(%a4)
qs2:                                    /* d5 = faltam, d2 = ha seguidos */
    move.w  %d5,%d0
    cmp.w   %d2,%d0
    bls.s   1f
    move.w  %d2,%d0
1:  sub.w   %d0,%d5
    neg.w   %d0
    add.w   #31,%d0
    mulu.w  #6,%d0
    jmp     qs3(%pc,%d0.w)
qs3:
    .rept 31
    add.l   %d3,%d7
    move.l  %d7,(%a5)
    move.l  (%a2)+,(%a4)
    .endr
    tst.w   %d5
    beq     qfim
    sub.w   %a3,%a2                     /* a linha da a volta */
    move.w  %a1,%d2
    bra     qs2
qp: add.w   %d0,%a2
    lea     256(%a2),%a0
    cmp.w   %a3,%d1
    bcs.s   1f
    sub.w   %a3,%a0
1:  move.w  %a3,%d1
    lsr.w   #3,%d1
    move.w  %d1,%a1
    move.l  (%a2)+,%d0
    move.w  %d2,%d4
    move.l  (%a2)+,%d2
    move.l  (%a0)+,%d1
    eor.l   %d0,%d1
    and.l   %d6,%d1
    eor.l   %d1,%d0
    move.l  (%a0),%d1
    eor.l   %d2,%d1
    and.l   %d6,%d1
    eor.l   %d1,%d2
    move.l  %d7,(%a5)
    move.l  %d0,(%a4)
    move.l  %d2,(%a4)
    move.w  %d4,%d2
qp2:                                    /* d5 = faltam, d2 = ha seguidos */
    move.w  %d5,%d0
    cmp.w   %d2,%d0
    bls.s   1f
    move.w  %d2,%d0
1:  sub.w   %d0,%d5
    neg.w   %d0
    add.w   #31,%d0
    mulu.w  #8,%d0
    jmp     qp3(%pc,%d0.w)
qp3:
    .rept 31
    add.l   %d3,%d7
    move.l  %d7,(%a5)
    move.l  (%a2)+,(%a4)
    move.l  (%a2)+,(%a4)
    .endr
    tst.w   %d5
    beq     qfim
    sub.w   %a3,%a2                     /* a linha da a volta */
    move.w  %a1,%d2
    bra     qp2

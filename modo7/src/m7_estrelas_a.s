/* void estrelas_passo(Estrela *e, u16 n, const u32 *linha, const u16 *inverso, const u32 *forma, u16 *sorte, s16 vz, s16 vx, s16 vy) */
    .globl estrelas_passo
estrelas_passo:
    movem.l %d2-%d7/%a2-%a6,-(%sp)      /* 44 bytes: os argumentos comecam em 48(sp) */
    move.l  48(%sp),%a0                 /* estrelas */
    move.w  54(%sp),%d7
    subq.w  #1,%d7
    move.l  56(%sp),%a1                 /* linha */
    move.l  60(%sp),%a2                 /* inverso */
    move.l  64(%sp),%a3                 /* forma */
    move.l  68(%sp),%a6
    move.w  (%a6),%d6                   /* sorte */
    lea     0xC00004,%a4
    lea     0xC00000,%a5
1:  moveq   #0,%d5
    move.b  4(%a0),%d5                  /* apaga a de antes */
    cmp.w   #224,%d5
    bcc.s   2f
    moveq   #0,%d0
    move.b  3(%a0),%d0
    and.w   #0xF8,%d0
    lsl.w   #2,%d0
    swap    %d0
    move.w  %d5,%d1
    lsl.w   #2,%d1
    add.l   (%a1,%d1.w),%d0
    move.l  %d0,(%a4)
    moveq   #0,%d0
    move.l  %d0,(%a5)
    not.w   %d5
    and.w   #7,%d5
    beq.s   2f
    move.l  %d0,(%a5)
2:  move.b  2(%a0),%d2                  /* z anda; ao sair da faixa, sorteia outra */
    move.b  75(%sp),%d0
    bmi.s   3f
    add.b   %d0,%d2
    cmp.b   #0x7F,%d2
    bcs.s   5f
    bra.s   4f
3:  add.b   %d0,%d2
    bpl.s   5f
4:  mulu.w  #31421,%d6
    add.w   #6927,%d6
    move.w  %d6,(%a0)
    and.b   #0x7F,%d2
5:  move.b  %d2,2(%a0)
    ext.w   %d2                         /* 0 a 127 */
    move.w  %d2,%d3
    add.w   %d3,%d3
    move.w  (%a2,%d3.w),%d3             /* 32768 * 128 / (z + 128) */
    move.b  (%a0),%d0
    add.b   79(%sp),%d0
    move.b  %d0,(%a0)
    ext.w   %d0
    bmi.s   6f
    mulu.w  %d3,%d0
    add.l   %d0,%d0
    swap    %d0
    add.w   #128,%d0
    bra.s   7f
6:  neg.w   %d0
    mulu.w  %d3,%d0
    add.l   %d0,%d0
    swap    %d0
    neg.w   %d0
    add.w   #128,%d0
7:  move.b  1(%a0),%d1
    add.b   83(%sp),%d1
    move.b  %d1,1(%a0)
    ext.w   %d1
    bmi.s   8f
    mulu.w  %d3,%d1
    add.l   %d1,%d1
    swap    %d1
    add.w   #112,%d1
    bra.s   9f
8:  neg.w   %d1
    mulu.w  %d3,%d1
    add.l   %d1,%d1
    swap    %d1
    neg.w   %d1
    add.w   #112,%d1
9:  cmp.w   #224,%d1
    bcc.s   20f
    cmp.w   #256,%d0
    bcc.s   20f
    move.b  %d0,3(%a0)
    move.b  %d1,4(%a0)
    and.w   #0x78,%d2                   /* forma: distancia / 8, depois a coluna dentro do bloco */
    move.w  %d0,%d4
    and.w   #7,%d4
    or.w    %d4,%d2
    lsl.w   #3,%d2
    move.w  %d0,%d4
    moveq   #0,%d0
    move.w  %d4,%d0
    and.w   #0xF8,%d0
    lsl.w   #2,%d0
    swap    %d0
    move.w  %d1,%d4
    lsl.w   #2,%d4
    add.l   (%a1,%d4.w),%d0
    move.l  %d0,(%a4)
    move.l  (%a3,%d2.w),(%a5)
    not.w   %d1
    and.w   #7,%d1
    beq.s   30f
    move.l  4(%a3,%d2.w),(%a5)
    bra.s   30f
20: st      4(%a0)
30: addq.l  #8,%a0
    dbra    %d7,1b
    move.w  %d6,(%a6)
    movem.l (%sp)+,%d2-%d7/%a2-%a6
    rts

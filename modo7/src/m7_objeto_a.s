/* void m7_objeto_linhas(codigo, dest, tex, s32 u, s32 v, s16 b, s16 d, u16 n): n = fileiras | fileiras ate o fim do primeiro sprite << 8 */
    .globl m7_objeto_linhas
m7_objeto_linhas:
    movem.l %d2-%d7/%a2-%a4,-(%sp)      /* 36 bytes */
    move.l  40(%sp),%a3
    move.l  44(%sp),%a4
    move.l  48(%sp),%a1
    move.l  52(%sp),%d2
    move.l  56(%sp),%d3
    move.w  62(%sp),%d4
    move.w  66(%sp),%d5
    move.w  70(%sp),%d6
    move.w  %d6,%d7
    lsr.w   #8,%d7
    and.w   #0xFF,%d6
    ext.l   %d4
    ext.l   %d5
    subq.w  #1,%d6
1:  move.w  %d3,%d0                     /* (v >> 8) * 128 + (u >> 8) */
    and.w   #0xFF00,%d0
    asr.w   #1,%d0
    move.w  %d2,%d1
    asr.w   #8,%d1
    add.w   %d1,%d0
    lea     (%a1,%d0.w),%a0
    move.l  %a4,%a2
    jsr     (%a3)
    addq.l  #4,%a4
    add.w   %d4,%d2
    add.w   %d5,%d3
    subq.w  #1,%d7
    bne.s   2f
    moveq   #24,%d7
    lea     480(%a4),%a4                /* fileira de sprites de baixo: 18 blocos adiante, menos os 3 ja andados */
2:  dbra    %d6,1b
    movem.l (%sp)+,%d2-%d7/%a2-%a4
    rts

/* void m7_objeto_dobro(const u8 *tex, const s16 *passo, const u16 *onde, u8 *dest, u16 n): uma fileira com pontos de 2 x 2; tex ja no ponto de partida */
    .globl m7_objeto_dobro
m7_objeto_dobro:
    movem.l %d2-%d3/%a2-%a3,-(%sp)      /* 16 bytes */
    move.l  20(%sp),%a0
    move.l  24(%sp),%a1
    move.l  28(%sp),%a2
    move.l  32(%sp),%a3
    move.w  38(%sp),%d3
    subq.w  #1,%d3
1:  move.w  (%a1)+,%d0
    move.w  (%a2)+,%d2
    move.b  (%a0,%d0.w),%d0
    move.b  %d0,%d1
    lsr.b   #4,%d1
    or.b    %d1,%d0
    move.b  %d0,(%a3,%d2.w)
    move.b  %d0,4(%a3,%d2.w)
    dbra    %d3,1b
    movem.l (%sp)+,%d2-%d3/%a2-%a3
    rts

/* void filme_fileira(const u8 *tex, const u16 *cols, u8 *dest, u16 n): uma linha de n blocos, um ponto da textura (cor * 17) por ponto da tela */
    .globl filme_fileira
filme_fileira:
    movem.l %d2-%d6/%a2,-(%sp)          /* 24 bytes */
    move.l  28(%sp),%a0
    move.l  32(%sp),%a1
    move.l  36(%sp),%a2
    move.w  42(%sp),%d6
    subq.w  #1,%d6
    move.b  #0xF0,%d4
    moveq   #15,%d5
1:  .rept 4
    move.w  (%a1)+,%d0
    move.b  (%a0,%d0.w),%d1
    and.b   %d4,%d1
    move.w  (%a1)+,%d0
    move.b  (%a0,%d0.w),%d2
    and.b   %d5,%d2
    or.b    %d2,%d1
    move.b  %d1,(%a2)+
    .endr
    lea     28(%a2),%a2
    dbra    %d6,1b
    movem.l (%sp)+,%d2-%d6/%a2
    rts

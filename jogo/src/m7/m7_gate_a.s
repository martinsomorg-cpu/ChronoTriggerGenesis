/* void gate_gira(u16 *dest, const u16 *pecas, u16 *est, u16 linhas, const u8 *cobre): giro do mapa (C3Mod_RotateMap, 7E:7441), com os vai-um que a ROM deixa passar. */
/* est: 0 = Y, 1 = X (do comeco da linha), 2 = a, 3 = 2b, 4 = -b, 5 = 2a; sai com Y e X da linha seguinte. cobre: por linha, quantas casas de cada lado do meio o portal ja cobre (so anda, nao desenha) */
    .globl gate_gira, gate_linhas, gate_beira, gate_recorta
gate_gira:
    movem.l %d2-%d7/%a2-%a6,-(%sp)
    move.l 48(%sp),%a0
    move.l 52(%sp),%a1
    move.l 56(%sp),%a2
    move.l 60(%sp),%d0
    move.l 64(%sp),%a4
    subq.l #6,%sp
    move.w %d0,2(%sp)
    move.w 8(%a2),%d4
    move.w 10(%a2),%d5
    move.w #0x3FC0,%d6
    move.w #0x7FE,%d7
1:  moveq #0,%d0
    move.b (%a4)+,%d0
    add.w %d0,%d0
    lea gira_pula(%pc),%a5
    move.w (%a5,%d0.w),%d1
    lea gira_casas(%pc),%a6
    lea (%a6,%d1.w),%a5
    move.w #128,%d1
    add.w %d0,%d0
    move.w %d0,4(%sp)
    add.w %d0,%d0
    sub.w %d0,%d1
    lea gira_anda(%pc),%a6
    lea (%a6,%d1.w),%a6
    move.w (%a2),%d2
    move.w 2(%a2),%d3
    move.w 6(%a2),%d0
    add.w 4(%a2),%d2
    addx.w %d0,%d3
    move.w %d2,(%a2)
    move.w %d3,2(%a2)
    lea 2f(%pc),%a3
    jmp (%a5)
2:  adda.w 4(%sp),%a0
    lea 3f(%pc),%a3
    jmp (%a6)
3:  subq.w #1,2(%sp)
    bne 1b
    addq.l #6,%sp
    movem.l (%sp)+,%d2-%d7/%a2-%a6
    rts
gira_anda:
    .rept 32
    add.w %d4,%d2
    addx.w %d5,%d3
    .endr
    jmp (%a5)
gira_casas:
    .rept 16
    add.w %d4,%d2
    addx.w %d5,%d3
    move.w %d3,(%sp)
    moveq #0,%d0
    moveq #0,%d1
    move.b (%sp),%d0
    addx.w %d1,%d0
    move.w %d2,%d1
    lsr.w #2,%d1
    and.w %d6,%d1
    add.w %d1,%d0
    and.w %d7,%d0
    move.w (%a1,%d0.w),(%a0)+
    .endr
gira_fim:
    jmp (%a3)
gira_pula:
    .set k,0
    .rept 17
    .word (gira_fim-gira_casas)/16*k
    .set k,k+1
    .endr
/* void gate_linhas(u32 *dest, const u16 *onda, const u32 *desenho, u16 pares): 16 linhas por par, cada uma com a rolagem dela; duas casas (16 pontos) por fileira de casas */
gate_linhas:
    movem.l %d2/%a2,-(%sp)
    move.l 12(%sp),%a2
    move.l 16(%sp),%a0
    move.l 20(%sp),%a1
    move.l 24(%sp),%d2
    subq.w #1,%d2
1:  .set o,0
    .rept 2
    .rept 8
    move.w (%a0)+,%d0
    move.l o(%a1,%d0.w),(%a2)+
    move.l o+4(%a1,%d0.w),28(%a2)
    .set o,o+8
    .endr
    lea 32(%a2),%a2
    .endr
    dbra %d2,1b
    movem.l (%sp)+,%d2/%a2
    rts
/* void gate_beira(u32 *dest, const u32 *recorte, const u32 *fundo, const u16 *de, u16 n): casas da beira = fundo e recorte */
gate_beira:
    movem.l %d2-%d6/%a2-%a4,-(%sp)
    move.l 36(%sp),%a2
    move.l 40(%sp),%a1
    move.l 44(%sp),%a3
    move.l 48(%sp),%a4
    move.l 52(%sp),%d6
    subq.w #1,%d6
1:  move.w (%a4)+,%d5
    lea (%a3,%d5.w),%a0
    .rept 2
    movem.l (%a0)+,%d0-%d3
    and.l (%a1)+,%d0
    and.l (%a1)+,%d1
    and.l (%a1)+,%d2
    and.l (%a1)+,%d3
    movem.l %d0-%d3,(%a2)
    lea 16(%a2),%a2
    .endr
    dbra %d6,1b
    movem.l (%sp)+,%d2-%d6/%a2-%a4
    rts
/* void gate_recorta(u32 *d, const u8 *meia, const u32 (*v)[2]): o recorte de 4 casas da beira (direita, esquerda, e as duas de cima, espelhadas) */
gate_recorta:
    movem.l %d2-%d3/%a2-%a3,-(%sp)
    move.l 20(%sp),%a0
    move.l 24(%sp),%a1
    move.l 28(%sp),%a2
    lea 128(%a0),%a3
    moveq #7,%d3
1:  moveq #0,%d0
    move.b (%a1)+,%d0
    lsl.w #3,%d0
    move.l (%a2,%d0.w),%d1
    move.l 4(%a2,%d0.w),%d2
    move.l %d1,(%a0)
    move.l %d2,32(%a0)
    addq.l #4,%a0
    move.l %d2,-(%a3)
    move.l %d1,-32(%a3)
    dbra %d3,1b
    movem.l (%sp)+,%d2-%d3/%a2-%a3
    rts

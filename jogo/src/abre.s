/* Descompressor do formato ZX0 v2 (Einar Saukas), escrito para velocidade no 68000.  void abre_zx0(const u8 *de, u8 *para);  para: memoria comum, de qualquer endereco.
   d1 = fila de bits (0 = vazia: o bit de guarda saiu), d2 = distancia negativa, d0 = quanto copiar.  Compressor: modo7/ferramentas/aperto/zx0.js */
    .text
    .align 2
    .globl abre_zx0
    .macro BIT                          /* carry = proximo bit */
    add.b   %d1,%d1
    bne.s   9f
    move.b  (%a0)+,%d1
    addx.b  %d1,%d1
9:
    .endm
abre_zx0:
    movem.l 4(%sp),%a0-%a1
    movem.l %d2-%d3/%a2,-(%sp)
    moveq   #-128,%d1
    moveq   #-1,%d2
    moveq   #0,%d3
    bra.s   literais
/* ---- copia de tras: d0 bytes a partir de a1+d2 */
copia:
    lea     (%a1,%d2.l),%a2
    move.w  %d0,%d3
    subq.w  #1,%d3
    lsr.w   #4,%d3
    neg.w   %d0
    and.w   #15,%d0
    add.w   %d0,%d0
    jmp     tras16(%pc,%d0.w)
tras16:
    .rept 16
    move.b  (%a2)+,(%a1)+
    .endr
    dbra    %d3,tras16
    BIT
    bcs     nova
/* ---- literais */
literais:
    moveq   #1,%d0
1:  BIT
    bcs.s   2f
    BIT
    addx.w  %d0,%d0
    bra.s   1b
2:  move.w  %d0,%d3
    subq.w  #1,%d3
    lsr.w   #4,%d3
    neg.w   %d0
    and.w   #15,%d0
    add.w   %d0,%d0
    jmp     lit16(%pc,%d0.w)
lit16:
    .rept 16
    move.b  (%a0)+,(%a1)+
    .endr
    dbra    %d3,lit16
    BIT
    bcs     nova
    moveq   #1,%d0                      /* de novo da mesma distancia */
1:  BIT
    bcs     copia
    BIT
    addx.w  %d0,%d0
    bra.s   1b
/* ---- distancia nova */
nova:
    moveq   #-2,%d0
1:  BIT
    bcs.s   2f
    BIT
    addx.w  %d0,%d0
    bra.s   1b
2:  addq.b  #1,%d0
    beq.s   acabou
    move.w  %d0,%d2
    lsl.w   #8,%d2
    move.b  (%a0)+,%d2
    ext.l   %d2
    moveq   #1,%d0
    asr.l   #1,%d2                      /* o bit que sai e o primeiro do comprimento */
    bcs.s   3f
4:  BIT
    addx.w  %d0,%d0
    BIT
    bcc.s   4b
3:  addq.w  #1,%d0
    bra     copia
acabou:
    movem.l (%sp)+,%d2-%d3/%a2
    rts

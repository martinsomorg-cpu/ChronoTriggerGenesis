/* void m7_monta(u8 *para, const u16 *lista, const u8 *blocos, u16 n): junta n blocos de 32 bytes, repetidos no cartucho so uma vez; a lista diz onde cada um comeca */
    .text
    .align  2
    .globl  m7_monta
m7_monta:
    movem.l %d2-%d7/%a2-%a4,-(%sp)
    movem.l 40(%sp),%a0-%a2
    move.w  54(%sp),%d0
    bra.s   2f
1:  moveq   #0,%d1
    move.w  (%a1)+,%d1
    lea     (%a2,%d1.l),%a3
    movem.l (%a3),%d1-%d7/%a4
    movem.l %d1-%d7/%a4,(%a0)
    lea     32(%a0),%a0
2:  dbra    %d0,1b
    movem.l (%sp)+,%d2-%d7/%a2-%a4
    rts

* Abre o que ferramentas/rolo.py apertou, um pouco de cada vez.  void rolo_anda(Rolo *r, u16 n);   n = quantos bytes abrir (passa ate 127)
* 0nnnnnnn = n + 1 bytes novos | 1nnndddd dddddddd = copia n + 3 (n = 7: mais um byte, + 10) de tras d + 1
    .text
    .align  2
    .globl  rolo_anda
rolo_anda:
    movem.l %d2-%d3/%a2-%a4,-(%sp)
    move.l  24(%sp),%a0
    moveq   #0,%d1
    move.w  30(%sp),%d1
    movem.l (%a0),%a1-%a3           /* de onde, para onde, fim */
    move.l  %a3,%d3
    sub.l   %a2,%d3
    cmp.l   %d1,%d3
    bls.s   1f
    lea     (%a2,%d1.l),%a3
1:  cmpa.l  %a3,%a2
    bcc.w   9f
    moveq   #0,%d0
    move.b  (%a1)+,%d0
    bmi.w   3f
    not.w   %d0                     /* pula os 127 - n primeiros */
    add.w   %d0,%d0
    lea     2f+256(%pc),%a0
    jmp     (%a0,%d0.w)
2:  .rept 128
    move.b  (%a1)+,(%a2)+
    .endr
    bra.w   1b
3:  move.w  %d0,%d2
    andi.w  #15,%d2
    lsl.w   #8,%d2
    move.b  (%a1)+,%d2
    lsr.w   #4,%d0
    andi.w  #7,%d0
    addq.w  #2,%d0
    cmpi.w  #9,%d0
    bne.s   4f
    moveq   #0,%d1
    move.b  (%a1)+,%d1
    add.w   %d1,%d0
4:  move.l  %a2,%a4
    suba.w  %d2,%a4
    subq.l  #1,%a4
    not.w   %d0
    add.w   %d0,%d0
    lea     5f+256(%pc),%a0
    jmp     (%a0,%d0.w)
5:  .rept 128
    move.b  (%a4)+,(%a2)+
    .endr
    bra.w   1b
9:  move.l  24(%sp),%a0
    movem.l %a1-%a2,(%a0)
    movem.l (%sp)+,%d2-%d3/%a2-%a4
    rts

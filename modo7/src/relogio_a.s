/* Relogio do tempo: rolagem do fundo e desenho do ponteiro */
    .globl relogio_linha, relogio_desenha, ponteiro_pinta
    .text
    .align 2
/* interrupcao de linha, em todas (de 2 em 2 o par ficaria deslocado de 1 linha): a linha L mostra a fileira L / 2 do desenho.  Primeiro escreve, depois
   prepara a proxima, pela linha em que o video esta de verdade: contar as interrupcoes errava de 1 quando a ultima da tela encontrava a do intervalo.
   O endereco ja esta armado, com avanco 0.  relogio_conta: a rolagem da linha 0 */
relogio_linha:
    move.w  relogio_rola,0xC00000
    move.w  #0x2700,%sr                 /* a do fim da tela nao pode entrar no meio desta conta */
    move.w  %d0,-(%sp)
    clr.w   %d0                         /* so a metade de baixo, que e a guardada */
    move.b  0xC00008,%d0                /* linha que comeca agora; do fim da tela em diante, a proxima e a 1 */
    cmpi.w  #223,%d0
    bcs.s   1f
    move.w  #-1,%d0
1:  addq.w  #3,%d0                      /* o que se escreve na interrupcao da linha V so vale na V + 1, e isto so sera escrito na proxima */
    lsr.w   #1,%d0
    neg.w   %d0
    add.w   relogio_conta,%d0
    move.w  %d0,relogio_rola
    move.w  (%sp)+,%d0
    rte
/* Monta 8 fileiras do fundo, cada uma copiada do fio do seu angulo (relogio_fundo: 128 enderecos), a partir do ponto que relogio_lugar diz
   (de 4 em 4 pontos; o resto, 0 a 3, vai para a rolagem da linha).  33 colunas de blocos.
   void relogio_desenha(u8 *dest, s16 *rolagem, u16 angulo, u16 fileira)   angulo da primeira das 8, de 0 a 127 */
relogio_desenha:
    movem.l %d2-%d7/%a2-%a5,-(%sp)
    movea.l 44(%sp),%a1
    movea.l 48(%sp),%a2
    move.w  54(%sp),%d2
    lea     relogio_fundo,%a3
    lea     relogio_lugar,%a4
    move.w  %d2,%d0
    mulu.w  #224,%d0
    adda.l  %d0,%a4
    move.w  58(%sp),%d0
    add.w   %d0,%d0
    adda.w  %d0,%a4
    add.w   %d2,%d2
    add.w   %d2,%d2
    moveq   #8-1,%d5
.Lfileira:
    movea.l 0(%a3,%d2.w),%a0
    moveq   #0,%d0
    move.w  (%a4),%d0
    moveq   #3,%d1
    and.w   %d0,%d1
    neg.w   %d1
    move.w  %d1,(%a2)+
    move.w  %d1,(%a2)+
    lsr.w   #1,%d0
    andi.w  #0xFFFE,%d0
    adda.l  %d0,%a0
    .set i,0
    .rept 32
    move.l  (%a0)+,i(%a1)
    .set i,i+32
    .endr
    move.w  (%a0),1024(%a1)
    addq.l  #4,%a1
    lea     226(%a4),%a4
    addq.w  #4,%d2
    cmpi.w  #512,%d2
    bne.s   1f
    moveq   #0,%d2
    lea     -28672(%a4),%a4
1:  dbf     %d5,.Lfileira
    movem.l (%sp)+,%d2-%d7/%a2-%a5
    rts
/* Ponteiro: pinta de cor 15 os trechos (esquerda, direita) de cada linha num quadro de 48 x 48, metade de cima e metade de baixo, 6 colunas de 3 blocos cada.  void ponteiro_pinta(u32 *dest, const u8 *trechos, u16 linhas) */
ponteiro_pinta:
    movem.l %d2-%d7/%a2-%a3,-(%sp)
    movea.l 36(%sp),%a0
    movea.l 40(%sp),%a1
    move.w 46(%sp),%d7
    movea.l %a0,%a2
    moveq #0,%d0
    move.w #47,%d6
1:  .rept 6
    move.l %d0,(%a2)+
    .endr
    dbra %d6,1b
    moveq #24,%d6
    subq.w #1,%d7
2:  moveq #0,%d1
    moveq #0,%d2
    move.b (%a1)+,%d1
    move.b (%a1)+,%d2
    move.w %d1,%d3
    lsr.w #3,%d3
    move.w %d2,%d4
    lsr.w #3,%d4
    andi.w #7,%d1
    lsl.w #2,%d1
    andi.w #7,%d2
    lsl.w #2,%d2
    move.l esq_(%pc,%d1.w),%d1
    move.l dir_(%pc,%d2.w),%d2
    sub.w %d3,%d4
    mulu #96,%d3
    lea (%a0,%d3.w),%a2
    subq.w #1,%d4
    bmi 4f
    or.l %d1,(%a2)
    lea 96(%a2),%a2
    moveq #-1,%d5
    bra 5f
3:  move.l %d5,(%a2)
    lea 96(%a2),%a2
5:  dbra %d4,3b
    or.l %d2,(%a2)
    bra 6f
4:  and.l %d2,%d1
    or.l %d1,(%a2)
6:  addq.l #4,%a0
    subq.w #1,%d6
    bne 7f
    lea 480(%a0),%a0
7:
    dbra %d7,2b
    movem.l (%sp)+,%d2-%d7/%a2-%a3
    rts
esq_: .long 0xFFFFFFFF,0x0FFFFFFF,0x00FFFFFF,0x000FFFFF,0x0000FFFF,0x00000FFF,0x000000FF,0x0000000F
dir_: .long 0xF0000000,0xFF000000,0xFFF00000,0xFFFF0000,0xFFFFF000,0xFFFFFF00,0xFFFFFFF0,0xFFFFFFFF

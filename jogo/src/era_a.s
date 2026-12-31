* Abre os desenhos dos cenarios das epocas da ultima luta (ferramentas/eras.py): um codigo curto por ponto.  void era_blocos(EraLe *l, u32 *para, u16 n, const u8 *tab, const u8 *fila);   n blocos de 8x8, ate 8 por vez
* Cada ponto: se o da esquerda e o de cima sao iguais vale a primeira tabela, senao a segunda; o simbolo diz "o da esquerda", "o de cima" ou o lugar na fila de palpites da cor da esquerda.
* d0 = os proximos bits (sempre 8 ou mais no alto da palavra), d1 = quantos ha alem dos 8, d2 = cor da esquerda, d3 = a de cima, d4 = a linha que se forma, d7 = a linha de cima
    .section .gcc_except_table.tela_c,"ax",@progbits      /* depois do codigo comum: ali cada 4 KB conta (o alinhamento das letras dos creditos) */
    .align  2
    .globl  era_blocos
    .macro  MAIS                    /* faltou bit: entra mais um byte */
    moveq   #0,%d6
    move.b  (%a0)+,%d6
    neg.w   %d1
    lsl.w   %d1,%d6
    or.w    %d6,%d0
    neg.w   %d1
    addq.w  #8,%d1
    .endm
    .macro  IGUAIS fim              /* esquerda = cima: o bit 0 repete a cor; senao a tabela e a fila */
    add.w   %d0,%d0
    bcs.s   8f
    subq.w  #1,%d1
    jbpl   \fim
    MAIS
    jbra   \fim
8:  moveq   #0,%d5
    roxr.w  #1,%d0                  /* devolve o bit (o X ainda e ele) */
    move.w  %d0,%d5
    lsr.w   #8,%d5
    move.b  (%a2,%d5.w),%d5
    move.w  %d5,%d6
    lsr.w   #4,%d6
    lsl.w   %d6,%d0
    sub.w   %d6,%d1
    bpl.s   7f
    MAIS
7:  and.w   #15,%d5
    lsl.w   #4,%d2
    add.w   %d2,%d5
    move.b  -1(%a3,%d5.w),%d2
    .endm
era_blocos:
    movem.l %d2-%d7/%a2-%a6,-(%sp)  /* 44 */
    move.l  48(%sp),%a6
    move.l  52(%sp),%a1
    move.w  58(%sp),%d7
    subq.w  #1,%d7
    move.w  %d7,58(%sp)
    move.w  %d7,-(%sp)              /* 2(sp): blocos que faltam */
    clr.w   -(%sp)                  /* 0(sp): linhas que faltam */
    move.l  (%a6),%a0
    movem.w 4(%a6),%d0-%d1
    movem.l 64(%sp),%a2-%a3
    lea     256(%a2),%a4
    moveq   #0,%d2                  /* o primeiro bloco comeca do zero; os outros, da beira do bloco de antes */
    bra.s   1f
.Lbloco:
    moveq   #0,%d2
    move.b  -29(%a1),%d2
    and.w   #15,%d2
1:  moveq   #1,%d4                  /* a primeira linha nao tem outra em cima; o 1 sai pelo alto no oitavo ponto */
3:  IGUAIS  4f
4:  lsl.l   #4,%d4
    jbcs   5f
    or.b    %d2,%d4
    jbra   3b
5:  or.b    %d2,%d4
    move.l  %d4,(%a1)+
    move.l  %d4,%d7
    move.w  #6,(%sp)
.Llinha:
    moveq   #0,%d2
    move.w  2(%sp),%d5              /* no primeiro bloco a esquerda e 0 */
    cmp.w   62(%sp),%d5             /* (n - 1 ficou no lugar do argumento) */
    beq.s   1f
    move.b  -29(%a1),%d2
    and.w   #15,%d2
1:  moveq   #1,%d4
.Lponto:
    rol.l   #4,%d7
    moveq   #15,%d3
    and.b   %d7,%d3
    cmp.b   %d2,%d3
    jbne   .Loutra
    IGUAIS  .Lpronto
.Lpronto:
    lsl.l   #4,%d4
    jbcs   .Lfim
    or.b    %d2,%d4
    jbra    .Lponto
.Loutra:
    moveq   #0,%d5
    move.w  %d0,%d5
    lsr.w   #8,%d5
    move.b  (%a4,%d5.w),%d5
    move.w  %d5,%d6
    lsr.w   #4,%d6
    lsl.w   %d6,%d0
    sub.w   %d6,%d1
    bpl.s   1f
    MAIS
1:  and.w   #15,%d5
    jbeq    .Lpronto                /* 0: o da esquerda */
    subq.w  #2,%d5
    bpl.s   2f
    move.b  %d3,%d2                 /* 1: o de cima */
    jbra    .Lpronto
2:  lsl.w   #4,%d2                  /* a fila da cor da esquerda, sem a de cima */
    lea     (%a3,%d2.w),%a5
3:  cmp.b   (%a5)+,%d3
    jbeq   3b
    dbf     %d5,3b
    move.b  -1(%a5),%d2
    jbra    .Lpronto
.Lfim:
    or.b    %d2,%d4
    move.l  %d4,(%a1)+
    move.l  %d4,%d7
    subq.w  #1,(%sp)
    jbpl   .Llinha
    subq.w  #1,2(%sp)
    jbpl   .Lbloco
    addq.l  #4,%sp
    move.l  %a0,(%a6)
    movem.w %d0-%d1,4(%a6)
    movem.l (%sp)+,%d2-%d7/%a2-%a6
    rts

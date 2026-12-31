* As celulas de uma fileira (mapa_anda) ou coluna (mapa_desce) do cenario, dos blocos dela: rola.c, do_mapa. E a mesma conta do C; la cada celula levava uns 380 ciclos, aqui uns 130.
* u32 mapa_desce(u32 pares, u32 sobra, u32 impar, u16 *falta, u16 *d, u8 *dono, const u16 *blocos, const u8 *lugar, const u8 *metades, const u8 *metade_da_camada)
* impar: a primeira celula e a segunda do bloco dela; pares: blocos inteiros; sobra: no fim, so a primeira celula de um bloco. Devolve o fim da lista das pecas que faltam na memoria de video.
    .text
    .equ    TILE_MEXE, 1408
    .macro  BLOCO
    moveq   #0,%d0
    move.w  (%a3)+,%d0
    move.w  (%a6,%d0.l),%d0
    and.w   #0xFFF0,%d0
    lsr.w   #1,%d0
    .endm
    .macro  CELULA de
    move.w  \de(%a5,%d0.w),%d1
    move.w  %d1,%d2
    add.w   %d2,%d2
    and.w   %d6,%d2
    beq.s   2f
    move.w  (%a4,%d2.w),%d3
    cmp.w   #TILE_MEXE,%d3
    bge.s   1f
    move.w  %d3,%d4
    add.w   %d4,%d4
    cmp.w   (%a2,%d4.w),%d2
    beq.s   1f
    move.w  %d2,(%a2,%d4.w)
    move.w  %d2,(%a0)+
    move.w  %d3,(%a0)+
1:  and.w   %d7,%d1
    or.w    %d3,%d1
    move.w  %d1,(%a1)+
    bra.s   3f
2:  and.w   %d7,%d1
    move.w  %d1,(%a1)+
3:
    .endm
    .macro  FAZ nome segunda
    .align  2
    .globl  \nome
\nome:
    movem.l %d2-%d7/%a2-%a6,-(%sp)
    movem.l 48(%sp),%d5-%d7/%a0-%a6
    move.w  #0xFFE,%d6
    tst.w   %d7
    beq.s   8f
    move.w  #0xF800,%d7
    BLOCO
    CELULA  \segunda
    bra.s   4f
8:  move.w  #0xF800,%d7
4:  subq.w  #1,%d5
    bcs.s   6f
5:  BLOCO
    CELULA  0
    CELULA  \segunda
    dbra    %d5,5b
6:  tst.w   54(%sp)
    beq.s   7f
    BLOCO
    CELULA  0
7:  move.l  %a0,%d0
    movem.l (%sp)+,%d2-%d7/%a2-%a6
    rts
    .endm
    FAZ     mapa_desce 4
    FAZ     mapa_anda 2

* As mesmas, para o cenario com muitas paginas de desenhos (rola.c, mapa_muitas; em C cada celula levava uns 380 ciclos): 'lugar' e a lista dos trechos, um por pagina, e a pagina do bloco
* esta nos 3 bits de baixo da metade dele. d6: a pagina, ja nos bits 12 a 14 do numero do desenho
    .macro  BLOCO_M
    moveq   #0,%d0
    move.w  (%a3)+,%d0
    move.w  (%a6,%d0.l),%d0
    moveq   #7,%d6
    and.w   %d0,%d6
    sub.w   %d6,%d0
    move.w  %d6,%d4
    add.w   %d4,%d4
    add.w   %d4,%d4
    move.l  76(%sp),%a4
    move.l  (%a4,%d4.w),%a4
    ror.w   #4,%d6
    .endm
    .macro  CELULA_M de
    move.w  \de(%a5,%d0.l),%d1
    move.w  %d1,%d2
    add.w   %d2,%d2
    and.w   #0xFFE,%d2
    beq.s   2f
    move.w  (%a4,%d2.w),%d3
    cmp.w   #TILE_MEXE,%d3
    bge.s   1f
    or.w    %d6,%d2
    move.w  %d3,%d4
    add.w   %d4,%d4
    cmp.w   (%a2,%d4.w),%d2
    beq.s   1f
    move.w  %d2,(%a2,%d4.w)
    move.w  %d2,(%a0)+
    move.w  %d3,(%a0)+
1:  and.w   %d7,%d1
    or.w    %d3,%d1
    move.w  %d1,(%a1)+
    bra.s   3f
2:  and.w   %d7,%d1
    move.w  %d1,(%a1)+
3:
    .endm
    .macro  FAZ_M nome segunda
    .align  2
    .globl  \nome
\nome:
    movem.l %d2-%d7/%a2-%a6,-(%sp)
    movem.l 48(%sp),%d5-%d7/%a0-%a6
    tst.w   %d7
    beq.w   8f
    move.w  #0xF800,%d7
    BLOCO_M
    CELULA_M \segunda
    bra.w   4f
8:  move.w  #0xF800,%d7
4:  subq.w  #1,%d5
    bcs.w   6f
5:  BLOCO_M
    CELULA_M 0
    CELULA_M \segunda
    dbra    %d5,5b
6:  tst.w   54(%sp)
    beq.w   7f
    BLOCO_M
    CELULA_M 0
7:  move.l  %a0,%d0
    movem.l (%sp)+,%d2-%d7/%a2-%a6
    rts
    .endm
    FAZ_M   mapa_desce_m 4
    FAZ_M   mapa_anda_m 2

* Os motores de som do SGDK que o jogo nao carrega (o dele e motor_som.s): so os nomes, para os 15 KB deles nao virem da biblioteca para o cartucho
        .section .rodata_bin
        .align  2
        .globl  drv_xgm, drv_dpcm2, drv_pcm, drv_pcm4
drv_xgm:
drv_dpcm2:
drv_pcm:
drv_pcm4:
        dc.w    0

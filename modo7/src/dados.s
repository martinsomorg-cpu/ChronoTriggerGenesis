    .section .rodata
    .align 2
    .include "dados/pista_tab.s"
    .globl pista_cor, ceu_cor, ceu_mapa, ceu_blocos, ceu_blocos_fim
pista_cor: .incbin "dados/pista_cor.bin"
ceu_cor: .incbin "dados/ceu_cor.bin"
ceu_mapa: .incbin "dados/ceu_mapa.bin"
ceu_blocos: .incbin "dados/ceu_blocos.bin"
ceu_blocos_fim:
    .align 2
pista_linhas: .incbin "dados/pista_linhas.bin"
    .align 2
    .include "dados/marcas_tab.s"
marcas_blocos: .incbin "dados/marcas.bin"
    .align 2
    .include "dados/motos_tab.s"
    .globl motos_cor_eu, motos_cor_ele, placar_blocos
motos_cor_eu: .incbin "dados/motos_cor_eu.bin"
motos_cor_ele: .incbin "dados/motos_cor_ele.bin"
placar_blocos: .incbin "dados/placar.bin"
    .align 2
motos_blocos: .incbin "dados/motos.bin"
    .align 2
    .include "dados/giro_tabelas.s"
    .include "dados/giro_pista_tab.s"
    .include "dados/giro_pista_luz.s"
    .globl giro_pista_cor, roteiros
giro_pista_cor: .incbin "dados/giro_pista_cor.bin"
    .globl apaga_cor
apaga_cor: .incbin "dados/apaga_cor.bin"
roteiros: .incbin "dados/roteiros.bin"
    .align 2
giro_pista_tex: .incbin "dados/giro_pista.bin"
    .align 2
    .include "dados/tunel_tab.s"
    .include "dados/gate9b.s"
    .include "dados/iris_tab.s"
    .include "dados/casco_tab.s"
    .globl lavos_tex, lavos_cor
lavos_cor: .incbin "dados/lavos_cor.bin"
lavos_tex: .incbin "dados/lavos.bin"
    .align 2
    .include "dados/relogio_tab.s"
    .include "dados/filme_banco.s"
    .include "dados/filme_26.s"
    .include "dados/filme_2B.s"
    .include "dados/filme_2A.s"
    .include "dados/filme_2E.s"
    .include "dados/filme_07.s"
    .include "dados/filme_2D.s"
    .include "dados/filme_23.s"
    .include "dados/filme_161.s"
    .include "dados/filme_261.s"
    .include "dados/filme_361.s"
    .include "dados/filme_461.s"
    .include "dados/filme_561.s"
    .macro som nome, arquivo
    .balign 256
    .globl \nome, \nome\()_fim
\nome: .incbin "\arquivo"
\nome\()_fim:
    .endm
    som som_150, "dados/som_150.bin"
    som som_151, "dados/som_151.bin"
    som som_152, "dados/som_152.bin"
    som som_064, "dados/som_064.bin"
    som musica_44, "dados/musica_44.xgc"
    som musica_27, "dados/musica_27.xgc"

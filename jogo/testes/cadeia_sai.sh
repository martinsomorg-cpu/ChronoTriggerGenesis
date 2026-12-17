#!/bin/bash
# depois da Hero2 (md_122m, de testes/cadeia_volta.sh): sai do quarto da rainha, desce a torre 468 (escadas da esquerda), a despedida do Hero5
# na escada da 120 e a saida do castelo para o mapa (497). Mesmo caminho no SNES: troque m por s e md_ por snes_.
cd "$(dirname "$0")/.."
L=${1:-m}; [ "$L" = s ] && E=snes || E=md
A=$(for i in $(seq 1 25); do printf "b:A "; done)
python testes/anda.py $L out/${E}_122m.sta out/${E}_v468.sta v468 656,687 656,727 680,727 680,911 o:RIGHT 688,935 696,935 696,943 864,943 864,839 o:RIGHT 872,815 880,815 h:UP:60 h:LEFT:20 h:UP:20 w:100 2>&1 | grep "^fim" > out/sai_$L.txt
python testes/anda.py $L out/${E}_v468.sta out/${E}_v120.sta v120 h:LEFT:40 w:90 h:LEFT:40 w:90 h:LEFT:40 w:120 2>&1 | grep "^fim" >> out/sai_$L.txt
python testes/anda.py $L out/${E}_v120.sta out/${E}_vsai.sta vsai 592,159 592,300 604,300 612,390 $A 612,400 616,445 616,520 520,520 504,560 504,639 504,700 504,780 504,863 h:DOWN:60 w:200 2>&1 | grep "^fim" >> out/sai_$L.txt
cat out/sai_$L.txt | tr '\n' ' '; echo

#!/bin/bash
# do estado da volta da 108 (md_108 / snes_108) ate a entrada da Catedral (129): sai do castelo, mapa, floresta (119) de cima para baixo, mapa, 129
# uso: bash testes/cadeia129.sh s|m   (o do SNES so precisa uma vez)
cd "$(dirname "$0")/.."
L=$1; N=$([ $L = s ] && echo snes || echo md)
R="V:604;300,V:612;400,V:616;445,V:504;445,DOWN:330,V:504;870,V:488;870,DOWN:60,-:250,DOWN:40,-:10"
python testes/segura.py $L out/${N}_108.sta "$R" sai120 out/${N}_sai120.sta > out/sai120_$L.log 2>&1
python testes/mapa_vai.py $L out/${N}_sai120.sta 119 out/${N}_119n.sta 1 > out/mv119n_$L.log 2>&1
python testes/rota.py $L 119s out/${N}_119n.sta out/${N}_119s.sta $(cat testes/rota119s.txt) 312,760 > out/rota119s_$L.log 2>&1
python testes/mapa_vai.py $L out/${N}_119s.sta 129 out/${N}_129.sta 1 > out/mv129_$L.log 2>&1
grep -h "^fim" out/rota119s_$L.log; grep -h entrou out/mv129_$L.log

#!/bin/bash
# continua a cadeia do nosso jogo da entrada do castelo (md_120b) ate o quarto da rainha (122); mesmos passos que no SNES (snes_*.sta)
cd "$(dirname "$0")/.."
L=${1:-m}; [ "$L" = s ] && E=snes || E=md
python testes/segura.py $L out/${E}_120b.sta "V:504;445,V:616;445,V:612;400,V:604;300,V:592;165,V:592;140,UP+RIGHT:40,-:60,RIGHT:150,-:60,RIGHT:150,-:60,RIGHT:150,-:120,A:300" c468 out/${E}_122.sta > out/c468_$L.log 2>&1
python testes/segura.py $L out/${E}_122.sta "V:860;780,V:860;913,DOWN:3,A:600,V:860;940,V:830;948,V:676;948,V:676;916,UP:30,A:300,V:676;880,V:676;800,V:650;727,UP:60,A:6000" c122 out/${E}_122q.sta > out/c122_$L.log 2>&1
grep fim out/c468_$L.log out/c122_$L.log

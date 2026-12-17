#!/bin/bash
# do quarto da rainha (122, depois da Hero2 sumir) de volta a 120: a Hero3 chega. s ou m
cd "$(dirname "$0")/.."
L=${1:-m}; [ "$L" = s ] && E=snes || E=md
python testes/segura.py $L out/${E}_122q.sta "V:676;760,V:676;800,V:678;860,DOWN:60,-:20,DOWN:60,V:676;916,V:676;948,V:830;948,V:860;940,V:860;913,V:860;780,V:872;740,UP+RIGHT:30,-:90,LEFT:120,-:60,LEFT:120,-:60,LEFT:120,-:120,A:4000" cluc out/${E}_luc.sta > out/cluc_$L.log 2>&1
grep "^V\|fim" out/cluc_$L.log | tr '\n' ' '; echo

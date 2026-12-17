#!/bin/bash
# 120 (torre da direita, depois da Hero2 sumir): desce ao salao do trono e espera a Hero3. s ou m
cd "$(dirname "$0")/.."
L=${1:-m}; [ "$L" = s ] && E=snes || E=md
python testes/segura.py $L out/${E}_luc.sta "V:592;165,V:604;300,V:612;400,V:616;445,V:560;445,A:3000" cluc2 out/${E}_luc2.sta > out/cluc2_$L.log 2>&1
grep "^V\|fim" out/cluc2_$L.log | tr '\n' ' '; echo

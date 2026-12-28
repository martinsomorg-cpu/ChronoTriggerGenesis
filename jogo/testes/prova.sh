#!/bin/bash
# prova das rotinas das regras refeitas a mao contra as traduzidas; no fim volta a ROM normal. bash testes/prova.sh [quadros]
cd "$(dirname "$0")/.."; touch src/main.c; MEDIR=-DPROVA python ferramentas/regras.py; MEDIR=-DPROVA cmd //c '.\monta.cmd' > out/def/prova.txt 2>&1; grep -a "rror\|undefined" out/def/prova.txt | head -5
Q=${1:-10000} python testes/prova_nativas.py < /dev/null 2>&1 | grep -a "^PROVA"; touch src/main.c; python ferramentas/regras.py > /dev/null

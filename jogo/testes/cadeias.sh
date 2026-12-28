#!/bin/bash
# todas as cadeias do nosso, em ordem (depois de recompilar): ate md_130.sta
cd "$(dirname "$0")/.."
t0=$(date +%s)
bash testes/cadeia_toda.sh || { echo FALHOU_toda; exit 1; }
bash testes/cadeia129.sh m; bash testes/cadeia130.sh; bash testes/cadeia131.sh
echo tempo $(( $(date +%s) - t0 ))s
bash testes/cadeia198.sh
bash testes/cadeia_volta.sh
bash testes/cadeia_sai.sh
bash testes/cadeia_600.sh
python testes/heap_estados.py out/md_*.sta 2>/dev/null | tail -8

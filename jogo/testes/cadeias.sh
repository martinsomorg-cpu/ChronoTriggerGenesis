#!/bin/bash
# todas as cadeias do nosso, em ordem (depois de recompilar), ate o fim do prologo (cena 8). All the chains of our ROM, in order, to the end of the prologue
cd "$(dirname "$0")/.."
t0=$(date +%s)
bash testes/cadeia_toda.sh || { echo FALHOU_toda; exit 1; }
bash testes/cadeia129.sh m; bash testes/cadeia130.sh; bash testes/cadeia131.sh
echo tempo $(( $(date +%s) - t0 ))s
bash testes/cadeia198.sh
bash testes/cadeia_volta.sh
bash testes/cadeia_sai.sh
bash testes/cadeia_600.sh

# Todas as provas do Mode 7 na ROM atual, no maximo 4 processos ao mesmo tempo -> out/provas/*.txt e o resumo em out/provas/RESUMO.txt
cd "$(dirname "$0")/.."; P=out/provas; mkdir -p $P; r() { local n=$1; shift; timeout 1500 python "$@" > $P/$n.txt 2>&1 || echo "FALHOU (saida $?)" >> $P/$n.txt; }
r regras_turbo ferramentas/confere_regras.py turbo & r regras_vence ferramentas/confere_regras.py vence & r regras_perde ferramentas/confere_regras.py perde & r atraso ferramentas/atraso.py & wait
for n in 26 2A 2B 2E; do r cargas_$n ferramentas/filme_cargas.py $n & done; wait
for n in 26 2A 2B 2E; do r corre_$n ferramentas/filme_corre.py $n out/corre_$n.npz & done; wait
for n in "26 3100" "2A 15000" "2B 5600" "2E 8500"; do set -- $n; r pisca_$1 ferramentas/pisca.py $1 $2 & done; wait
for n in 26 2A 2B 2E; do r juiz_$n ferramentas/juiz.py $n & done; wait
for n in 07 2D 23 161; do r cargas_$n ferramentas/filme_cargas.py $n & done; wait; for n in 07 2D 23 161; do r corre_$n ferramentas/filme_corre.py $n out/corre_$n.npz & done; wait          # telas especiais (bloco 6b)
for n in "07 1400" "2D 3300" "23 600" "161 110"; do set -- $n; r pisca_$1 ferramentas/pisca.py $1 $2 & done; wait; for n in 07 2D 23 161; do r juiz_$n ferramentas/juiz.py $n & done; wait; for n in 261 361 461 561; do r juiz_$n ferramentas/juiz.py $n & done; wait
for n in 24 E0 80 81; do r juiz_$n ferramentas/juiz.py $n & done; wait
(export FOTOS=1; r mesmo_quadro ferramentas/mesmo_quadro.py; r juiz_ceu ferramentas/juiz_ceu.py; r juiz_corrida ferramentas/juiz.py corrida) & r juiz_82 ferramentas/juiz.py 82 & r juiz_83 ferramentas/juiz.py 83 & r relogio ferramentas/ve_relogio.py & wait
r juiz_motos ferramentas/juiz_motos.py out/juiz/pares_largada.npz out/juiz/pares_corrida.npz out/juiz/pares_vitoria.npz & r mede_largada ferramentas/mede_giro.py largada & r mede_vitoria ferramentas/mede_giro.py vitoria & wait; r fim_largada ferramentas/fim_vint.py largada & r fim_vitoria ferramentas/fim_vint.py vitoria & r pedaco ferramentas/juiz_pedaco.py out/juiz/pares_*.npz --folha out/provas/pedaco.png & (cd out/juiz; for q in pares_*.npz; do case $q in pares_[1-5]61.npz) continue;; esac; python ../../ $q 2>&1; done > ../provas/aspecto.txt) & wait
r chao_largada ferramentas/chao_minimo.py out/juiz/pares_largada.npz 30 & r chao_vitoria ferramentas/chao_minimo.py out/juiz/pares_vitoria.npz 30 & wait
r cortes ferramentas/cortes.py
r blast_tudo ferramentas/blast_tudo.py; r blast_vence ferramentas/blast_vence.py
(sha1sum out/rom.bin; grep -h "MOTOS\|CHAO\|CORTES\|passa\|JUIZ\|TRAMA\|CEU\|PISCA\|CARGAS\|FILME\|diferenc\|atras\|imagens\|FALHOU\|Error" $P/*.txt) | cut -c1-330 > $P/RESUMO.txt

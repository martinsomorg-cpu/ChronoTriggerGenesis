# As duas reguas da outra revisao (trama e aspecto) nas cenas pedidas: bash ferramentas/regua.sh corrida E0 80 ...   (corrida = largada, corrida e vitoria)
cd "$(dirname "$0")/.."; L=""; for n in "$@"; do if [ $n = corrida ]; then FOTOS=1 python ferramentas/mesmo_quadro.py 2>/dev/null | grep "quadros da\|difer"; L="$L largada corrida vitoria"; else L="$L $n"; fi; python ferramentas/juiz.py $n 2>/dev/null | grep "JUIZ\|TRAMA" | cut -c1-170; done
cd out/juiz; for n in $L; do echo pares_$n.npz; done | xargs python ../../

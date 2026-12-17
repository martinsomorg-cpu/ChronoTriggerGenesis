# uso: vozes.sh S musica segundos [vozes]      (na musica 1 as vozes vao aos pares: "04 15 26 3"; o arquivo leva o nome da primeira)
S=$1; N=$(printf %02d $2); M=$((10#$N)); V=${4:-"0 1 2 3 4 5 6 7"}; D=$S/m$N; mkdir -p $D; cp res/musica_$N.xgc $D/inteira_antes.xgc
for v in $V; do VOZES=$v python ferramentas/musica.py $M 2>&1 | grep -v "^musica $M"; cp res/musica_$N.xgc $D/v${v:0:1}.xgc; done
for v in $V; do python ferramentas/voz_mega.py $D/v${v:0:1}.xgc $D/n${v:0:1}.npy $3 $M 2>/dev/null; done
python ferramentas/comparar_vozes.py $M $D/n

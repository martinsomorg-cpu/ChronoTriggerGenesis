#!/bin/bash
# a volta por 600 d.C. (md_vsai, de testes/cadeia_sai.sh): mapa ate a floresta 119, floresta de cima para baixo, mapa ate o Vila1 Canyon 112,
# o canyon ate a sala do portal 113. Mesmo caminho no SNES: bash testes/cadeia_600.sh s
cd "$(dirname "$0")/.."
L=${1:-m}; [ "$L" = s ] && E=snes || E=md
python testes/mapa_vai.py $L out/${E}_vsai.sta 119 out/${E}_v119.sta 1 2>&1 | grep entrou > out/v600_$L.txt
python testes/rota.py $L v119 out/${E}_v119.sta out/${E}_v119f.sta $(cat testes/rota119v.txt) 2>&1 | grep "^fim" >> out/v600_$L.txt
python testes/mapa_vai.py $L out/${E}_v119f.sta 112 out/${E}_v112.sta 1 2>&1 | grep entrou >> out/v600_$L.txt
python testes/rota.py $L v112 out/${E}_v112.sta out/${E}_v113.sta $(cat testes/rota112v.txt) 2>&1 | grep "^fim" >> out/v600_$L.txt
cat out/v600_$L.txt | tr '\n' ' '; echo
# sala do portal 113 -> tunel curto -> Feira (cena 8, 1000 d.C.): fim do prologo, com o Hero1 e a Hero2 no grupo
A=$(for i in $(seq 1 100); do printf "b:A "; done)
python testes/anda.py $L out/${E}_v113.sta out/${E}_v8.sta t113 $A 2>&1 | grep "^fim" >> out/v600_$L.txt
cat out/v600_$L.txt | tail -n 1

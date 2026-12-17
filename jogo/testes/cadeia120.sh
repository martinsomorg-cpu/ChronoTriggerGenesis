#!/bin/bash
# refaz os estados do nosso ate a entrada do castelo (120, depois da fala dos guardas)
cd "$(dirname "$0")/.."
bash testes/cadeia.sh || exit 1
P=$(cat testes/rota119.txt); python testes/rota.py m 119 out/md_119.sta out/md_fim119.sta $P > out/rota119_m.log 2>&1
python testes/mapa_vai.py m out/md_fim119.sta 120 out/md_120.sta 1 > out/mv120.log 2>&1
python testes/cena_a.py m out/md_120.sta 3000 c120 out/md_120b.sta > out/c120_m.log 2>&1
tail -1 out/cadeia_t15.log; grep "^fim" out/rota119_m.log; grep entrou out/mv120.log

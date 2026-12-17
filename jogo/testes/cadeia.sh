#!/bin/bash
# refaz os estados do nosso jogo depois que a memoria muda: 113 -> 112 -> mapa -> 119 (floresta)
cd "$(dirname "$0")/.."
python testes/heap_livre.py > out/heap_livre.log 2>&1 || { echo POUCA_MEMORIA; exit 1; }
python testes/t15.py full > out/cadeia_t15.log 2>&1 || exit 1
P=$(cat testes/rota112.txt); python testes/rota.py m 112 out/md_112.sta out/md_fim112.sta $P > out/cadeia_112.log 2>&1
python testes/md_mapa600.py > out/cadeia_mapa.log 2>&1
python testes/mapa_vai.py m out/md_mapa600.sta 119 out/md_119.sta > out/cadeia_119.log 2>&1
python testes/onde_sta.py out/md_119.sta 2>/dev/null | tail -1

#!/bin/bash
# refaz todos os estados do nosso, do comeco ate a Hero3 na 120 (depois de mudar o codigo)
cd "$(dirname "$0")/.."
bash testes/cadeia120.sh && bash testes/cadeia122.sh m && bash testes/cadeia_luc.sh m && bash testes/cadeia_luc2.sh m
python testes/cena_a.py m out/md_luc2.sta 4000 c108 out/md_108.sta > out/c108_m.log 2>&1; tail -1 out/c108_m.log

#!/bin/bash
# a volta do Chefe1 (md_198c, de testes/cadeia198.sh): sai da 198 (o chanceler de verdade), sala do trono 120 (o Hero5 vai embora),
# fala com a Rainha no trono (7F:00A9 bit 6), torre 468 e quarto da rainha 122: a Hero2 volta. Grava out/md_122m.sta.
# No SNES o mesmo caminho, mas na 468 e preciso ir por x 152 (python testes/anda.py s out/snes_468.sta out/snes_122.sta s468 152,640 152,100 ...):
# desde 16/12/2026 o preto e a volta do controle seguem o SNES (main.c, preto_snes): o caminho e o mesmo do SNES
cd "$(dirname "$0")/.."
A60=$(for i in $(seq 1 60); do printf "b:A "; done); A40=$(for i in $(seq 1 40); do printf "b:A "; done)
python testes/anda.py m out/md_198c.sta out/md_198e.sta a198e w:300 128,300 128,390 128,470 128,500 w:200 2>&1 | grep "^fim" > out/volta_m.txt
python testes/anda.py m out/md_198e.sta out/md_120v.sta v120 $A60 2>&1 | grep "^fim" >> out/volta_m.txt
python testes/anda.py m out/md_120v.sta out/md_120w.sta l120 520,472 o:UP b:A b:A b:A b:A b:A b:A b:A b:A b:A b:A 2>&1 | grep "^fim" >> out/volta_m.txt
python testes/anda.py m out/md_120w.sta out/md_468.sta t468 600,479 600,151 608,151 608,143 616,143 616,120 2>&1 | grep "^fim" >> out/volta_m.txt
python testes/anda.py m out/md_468.sta out/md_468b.sta s468 152,640 152,100 h:UP:60 2>&1 | grep "^fim" >> out/volta_m.txt     # com o preto do SNES (16/12/2026) o grupo para na 468 como no SNES: sobe pela escada da direita
python testes/anda.py m out/md_468b.sta out/md_122m.sta m122 888,790 860,790 860,913 o:DOWN b:A 860,940 830,948 676,948 676,916 h:UP:30 h:A:300 676,880 676,800 650,727 h:UP:60 $A40 2>&1 | grep "^fim" >> out/volta_m.txt
cat out/volta_m.txt | tr '\n' ' '; echo

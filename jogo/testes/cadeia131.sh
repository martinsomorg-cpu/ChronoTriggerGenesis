#!/bin/bash
# do md_130b (depois da luta do corredor) ao salao de cima, 131 e 132, com o HP cheio (CURA: o A de 12 em 12 quase perde as lutas)
# uso: bash testes/cadeia131.sh   (grava out/md_131.sta e out/md_132.sta; fotos em out/a130_m, out/r131_m; do SNES: out/snes_131.sta e out/snes_132.sta)
cd "$(dirname "$0")/.."
CURA=1 python testes/anda.py m out/md_130b.sta out/md_131.sta a130 864,700 864,572 732,572 732,564 716,564 716,556 636,556 640,556 640,90 640,50 2>&1 | grep "^batalha\|^fim" > out/a130_m.txt
tail -1 out/a130_m.txt
CURA=1 python testes/anda.py m out/md_131.sta out/md_132.sta r131 $(cat testes/rota131.txt) 2>&1 | grep "^batalha\|^fim\|^[0-9]" > out/r131_m.txt
tail -1 out/r131_m.txt

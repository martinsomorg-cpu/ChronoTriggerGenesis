#!/bin/bash
# da 132 (md_132.sta, de testes/cadeia131.sh) a 198 e a luta do Chefe1, com o HP cheio (CURA)
# uso: bash testes/cadeia198.sh   (grava out/md_198.sta e out/md_198c.sta; fotos em out/a132_m e out/a198_m; do SNES: out/snes_198b.sta, a198_s)
cd "$(dirname "$0")/.."
CURA=1 python testes/anda.py m out/md_132.sta out/md_198.sta a132 128,623 128,600 128,560 2>&1 | grep "^batalha\|^fim" > out/a132_m.txt
tail -1 out/a132_m.txt
CURA=1 python testes/anda.py m out/md_198.sta out/md_198c.sta a198 128,260 128,220 128,200 2>&1 | grep "^batalha\|^fim\|^[0-9]" > out/a198_m.txt
tail -1 out/a198_m.txt

#!/bin/bash
# refaz o estado da 120 com a ROM de agora e abre o menu: bash testes/teste_menu.sh pasta sequencia...
cd "$(dirname "$0")/.."
bash testes/cadeia120.sh > /dev/null 2>&1
P=$1; shift
python testes/teste_menu.py out/md_120b.sta $P mdx=L "$@" 2>/dev/null | grep mj_log
ls $P | tail -1

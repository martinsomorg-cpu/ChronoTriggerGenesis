#!/bin/bash
# do md_129 (entrada da Catedral) ate a 130: batalha das Naga-ettes (B: ate acabar), Frog, nome (K: ate a tela escurecer, START),
# orgao (46,151 olhando para cima, A), porta escondida
# uso: bash testes/cadeia130.sh   (grava out/md_130.sta; fotos em out/bt129m_m, bt129n_m, org129_m, porta129_m, p129c_m)
cd "$(dirname "$0")/.."
for W in 200 203 207 211 215 219 223 227 231 235; do   # a luta depende do sorteio: a espera muda o sorteio; fica a primeira vencida
  CURA=1 python testes/cozinha.py m out/md_129.sta bt129m f:5 w:$W "v:128;200" o:UP B:12000 > out/bt129m.log 2>&1
  python testes/cena_depois.py out/bt129m_m_fim.sta 900 2>/dev/null | grep -q "cena 129" && { echo venceu com w:$W; break; }; echo perdeu com w:$W     # perdida: o jogo volta ao comeco
done
python testes/cozinha.py m out/bt129m_m_fim.sta bt129n f:5 K:6000 w:100 > out/bt129n.log 2>&1
python testes/cozinha.py m out/bt129n_m_fim.sta org129 f:5 "b:START;60" a:900 "v:46;151" o:UP "b:A;600" > out/org129m.log 2>&1
python testes/cozinha.py m out/org129_m_fim.sta porta129 f:5 "r:60;180" "r:200;180" "r:200;130" > out/porta129_m.log 2>&1
python testes/segura.py m out/porta129_m_fim.sta "V:206;136,UP:80,-:150" p129c out/md_130.sta > out/p129c_m.log 2>&1
grep "^fim" out/p129c_m.log
# corredor da 130: tocar o Diablos que patrulha (luta), ate depois da luta -> out/md_130b.sta (o do SNES: out/snes_130b.sta)
python testes/rota.py m 130b out/md_130.sta out/md_130b.sta 857,698 712,698 700,698 > out/rota130b_m.log 2>&1
grep "^fim" out/rota130b_m.log

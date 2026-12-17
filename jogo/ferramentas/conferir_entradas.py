"""Diz o que falta antes de converter: ROM, programas e capturas do original. Sai com erro se faltar algo obrigatorio."""
import sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
ENTRADAS = [('jogo/dados_privados/rom.sfc', 'a sua ROM'), ('referencia/gabarito/mao.png', 'recorte da mãozinha das perguntas, de uma tela do original com uma escolha aberta'), ('referencia/gabarito/feira.sta', 'estado: jogador livre na praça da feira (efeitos sonoros)'), ('referencia/gabarito/mapa_entrada.sta', 'estado: chegada ao primeiro mapa do mundo, saindo de casa (as cores da água, em `mundo.py`)'), ('referencia/gabarito/mapa1000.sta', 'estado: jogador livre no primeiro mapa do mundo (mapa e gravação de músicas)'), ('referencia/gabarito/mapa600_entrada.sta', 'estado: chegada ao mapa do mundo da segunda época'), ('referencia/gabarito/fim_nome.sta', 'estado: logo depois de confirmar o primeiro nome (o voo da abertura)'), ('referencia/gabarito/nome_hero2.sta', 'estado: tela de nome da segunda personagem aberta'), ('referencia/gabarito/nome_hero3.sta', 'estado: tela de nome da terceira personagem aberta'), ('referencia/gabarito/nome_hero5.sta', 'estado: tela de nome do espadachim aberta'), ('referencia/gabarito/menu/', 'pasta: um estado por tela do menu e da loja, e em `desc/` um por descrição de item e de técnica (os nomes estão em `menu_jogo.py`)'), ('jogo/out/snes_bt/', 'pasta: fotos 256x224 de uma luta no original, por número de quadro (os quadros estão em `batalha.py`)'), ('jogo/out/ef30/', 'pasta: o efeito de cada técnica, gravado quadro a quadro de uma luta do original (os nomes estão em `efeitos_tec.py`)'), ('jogo/out/snes_tun/e12720.sta', 'estado: começo do túnel do tempo (cena sem jogador; ver `cenas_fita.py`)'), ('jogo/dados_privados/som/abertura_gaivotas.wav', 'gravação do original: a música da abertura no mar, com as gaivotas (ver `abertura()`, em `musica.py`)'), ('jogo/ferramentas/batalha_glifos.npy', 'as letras da batalha, tiradas da memória de vídeo do original (ver `batalha.py`)')]
PROGRAMAS = ["ferramentas/SGDK-2.11/bin/make.exe", "ferramentas/emulador-teste/snes9x_libretro.dll", "ferramentas/emulador-teste/genesis_plus_gx_libretro.dll"]
falta = [(p, "programa: veja o COMO_USAR.md") for p in PROGRAMAS if not (R / p).exists()]
for p, d in ENTRADAS:
    f = R / p
    if not f.exists() or (f.is_dir() and not any(f.iterdir())): falta.append((p, d.replace("`", "")))
if not (R / "jogo/dados_privados/efeitos").exists(): falta.append(("jogo/dados_privados/efeitos/", "rode: python ferramentas/gravar_efeitos.py tudo"))
if (R / "jogo/dados_privados/rom.sfc").exists():
    sys.path.insert(0, str(Path(__file__).resolve().parent)); from rom_confere import problema
    p = problema((R / "jogo/dados_privados/rom.sfc").read_bytes())
    if p: falta.append(("jogo/dados_privados/rom.sfc", p))
for p, d in falta: print(f"falta  {p}\n       {d}")
print("tudo no lugar" if not falta else f"{len(falta)} itens faltando")
sys.exit(1 if falta else 0)

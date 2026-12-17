"""Diz o que falta antes de converter: ROM, programas e capturas do original. Sai com erro se faltar algo obrigatorio."""
import sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
ENTRADAS = [('jogo/dados_privados/rom.sfc', 'your ROM (HOW_TO_USE.md, step 2)'),
            ('referencia/gabarito/mao.png', 'crop of the little hand cursor used in questions, from a screen of the original with a choice open'),
            ('referencia/gabarito/feira.sta', 'state: player free to move in the fair plaza (sound effects)'),
            ('referencia/gabarito/mapa_entrada.sta', 'state: arrival on the first world map, leaving the house (the water colors, in mundo.py)'),
            ('referencia/gabarito/mapa1000.sta', 'state: player free on the first world map (map and music recording)'),
            ('referencia/gabarito/mapa600_entrada.sta', 'state: arrival on the world map of the second era'),
            ('referencia/gabarito/fim_nome.sta', 'state: right after confirming the first name (the flight in the intro)'),
            ('referencia/gabarito/nome_hero2.sta', 'state: name screen of the second character open'),
            ('referencia/gabarito/nome_hero3.sta', 'state: name screen of the third character open'),
            ('referencia/gabarito/nome_hero5.sta', 'state: name screen of the swordsman open'),
            ('referencia/gabarito/menu/', 'folder: one state per menu and shop screen, and in desc/ one per item and technique description (the names are in menu_jogo.py)'),
            ('jogo/out/snes_bt/', 'folder: 256x224 screenshots of a battle in the original, by frame number (the frames are in batalha.py)'),
            ('jogo/out/ef30/', 'folder: the effect of each technique, recorded frame by frame from a battle of the original (the names are in efeitos_tec.py)'),
            ('jogo/out/snes_tun/e12720.sta', 'state: start of the time tunnel (scene with no player; see cenas_fita.py)'),
            ('jogo/dados_privados/som/abertura_gaivotas.wav', 'recording of the original: the intro music at sea, with the seagulls (see abertura(), in musica.py)'),
            ('jogo/ferramentas/batalha_glifos.npy', 'the battle font, taken from the video memory of the original (see batalha.py)')]
PROGRAMAS = ["ferramentas/SGDK-2.11/bin/make.exe", "ferramentas/emulador-teste/snes9x_libretro.dll", "ferramentas/emulador-teste/genesis_plus_gx_libretro.dll"]
falta = [(p, "program: see HOW_TO_USE.md, step 1") for p in PROGRAMAS if not (R / p).exists()]
for p, d in ENTRADAS:
    f = R / p
    if not f.exists() or (f.is_dir() and not any(f.iterdir())): falta.append((p, d.replace("`", "")))
# the first and the last effect that gravar_efeitos.py tudo records (0 to 254 on the USA ROM), and the chest sound
if not all((R / "jogo/dados_privados/efeitos" / f).exists() for f in ("000.wav", "101.wav", "254.wav")): falta.append(("jogo/dados_privados/efeitos/", "run, from the jogo folder: python ferramentas/gravar_efeitos.py tudo (HOW_TO_USE.md, step 4)"))
import shutil
if not shutil.which("java"): falta.append(("java", "program: Java, on the PATH (the music and the intro tapes use it; HOW_TO_USE.md, step 1)"))
ef = R / "jogo/dados_privados/efeitos"
if ef.exists():
    for qual, nums in (("demo", (77, 85, 107, 108, 114, 117, 118, 163)), ("voo", (69,))):     # the cuts of CORTES in so_efeitos.py, saved as the number + 256
        if any(not (ef / ("%03d.wav" % (n + 256))).exists() for n in nums):
            falta.append((f"jogo/dados_privados/efeitos/ ({qual})", f"run, from the jogo folder: python ferramentas/so_efeitos.py {qual} (HOW_TO_USE.md, step 4)"))
if (R / "jogo/dados_privados/rom.sfc").exists():
    sys.path.insert(0, str(Path(__file__).resolve().parent)); from rom_confere import problema
    p = problema((R / "jogo/dados_privados/rom.sfc").read_bytes())
    if p: falta.append(("jogo/dados_privados/rom.sfc", p))
for p, d in falta: print(f"missing  {p}\n         {d}")
print("everything in place" if not falta else f"{len(falta)} item(s) missing. The captures (states, photos, recordings) all come from: python ferramentas/make_captures.py (HOW_TO_USE.md, step 3)")
sys.exit(1 if falta else 0)

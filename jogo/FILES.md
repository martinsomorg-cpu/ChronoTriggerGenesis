# ChronoTriggerGenesis: what each file does

English version of [LEIA-ME.md](LEIA-ME.md). How to install, convert, build and play: [../HOW_TO_USE.md](../HOW_TO_USE.md). How to go past the prologue: [../CONTINUING.md](../CONTINUING.md). Names like `Hero1` are placeholders; the table in the [README](../README.md#names-in-the-code-and-docs) says who they are.

## Files

- **Engine (`src/`)**
  - `main.c`: main loop, scene changes and exits.
  - `tela.c`: screen splits, colors, brightness and background.
  - `objetos.c`: movement, collision, animation and drawing of the characters.
  - `roteiro.c`: runs the event scripts and opens the chests (`abre_bau`; the opened chest is drawn in `rola.c`).
  - `fala.c`: the dialogue box. `som.c`: music, sound effects and the sound test screen.
  - `fita.c`: plays the scenes with no player (title, attract demo and the flight).
  - `menu.c`: the Active/Wait and naming screens. `mundo.c`: the world map. `bancos.c`: cartridge bank switching.
  - `menu_jogo.c`: the in-game menu (X on the field): icon bar, status, equipment, items, techs, settings and party swap. Its graphics come from `ferramentas/menu_jogo.py` (`res/menu_jogo.bin`, in 2 banks of its own opened by `abre_bloco`; the SNES per-column scrolling is redone in the line interrupt). Equipment swap, items (type, color, scrolling, description, use) and the stats math (`atributos_de`, in `batalha.c`, the same one the battle uses). Techs per hero: tech points and learning come from the ROM tables (`her_tpf`/`her_tec` in `batalha.c`). The same menu opens on the world map (`menu_jogo_com`, with the way back in `mundo.c`).
  - `batalha.c`: the battle engine.
- `src/dados.c` and `res/`: generated, do not edit.
- **Converters (`ferramentas/`)**
  - `converter.py`: makes the data. It uses `rom.py` (reads the SNES ROM; `rom_confere.py` checks it first), `cores.py` (chooses the colors), `fichas.py` (characters cut into tiles) and `roteiros.py` (translates the scripts).
  - `mundo.py`: converts the world map (`mundo_rom.py` reads it from the ROM). It caches its work in `out/mundo_0.pkl`; run alone, it redoes it and draws `out/mundo_*.png`. In 600 AD the SNES layer 3 becomes shadow sprites (color 15 of palette 3, 32×32 blocks, `desenha_nuvens`); to redo only 600 AD: `mundo.pega(True, 1)`, then `converter.py`.
  - `efeitos_tec.py`: the tech visual effects, recorded from the SNES (`make_captures.py` → `out/ef30/*.pkl`). `gera` writes `src/efeitos_tec.c/.h` in bank 13 (bank slot 3 of the processor during the battle), with the attack and the path of the user. Slash, Aura and Aura Whirl are in it too. Test on ours: `testes/tec30.py` and `testes/folha30.py`.
  - `luz.py`: the light of the windows and the altar over the characters (a map per block and a light table per drawing, `luz_cenas`; `luz_ve` in `objetos.c`).
  - `batalha.py`: the battle tables (enemies, attacks, techs, messages; `MSGS` 3 is the "Double Technique" title). After changing it, run `python ferramentas\batalha.py`.
  - `menu_jogo.py`: the menu graphics, including the hero figures on the tech and swap screens (`bon*`, state `tec_m` from `make_captures.py`; `boneco()` in `menu_jogo.c`, tiles at 0xD800, palette 3).
  - **`receita.py N`: a new song in one command**, from the SNES to the checker. The choices are saved in `ferramentas/receitas/NN.json`.
  - `refina.py`: color finishing, used by the map and ready for other backgrounds.
  - `musica.py`: makes the songs. It uses `partitura.py` (reads the notes from the ROM), `timbres.py` (synthesized sounds) and `amostras.py` (sampled instruments, from the ROM).
  - `empacota.py`: packs the music in the engine's format (SGDK's loses the loop). `gravar_original.py` and `comparar_som.py`: record the SNES music and compare it with ours. `ajusta_timbre.py`: searches the chip settings for an instrument.
  - `gravar_efeitos.py`, `efeitos.py` and `comparar_efeitos.py`: record the SNES sound effects, convert and compare them. `so_efeitos.py`: records the effects inside the intro, with the music muted; they come out with the number + 256.
  - `cenas_fita.py`, `tomada.py`, `fontes.py` and `fita.py`: make the intro "tapes" from the original (`ppu.py` reads the SNES video). They cache their work in `out/fita`: delete the scene's `.md` after changing `fita.py`, and its `.pkl` too after changing the others. `conferir_fita.py demo|voo` compares the video memory. `telas.py`: choice screens.
  - `cartucho.py`: the ROM map above 4 MB; glues the songs and tapes at the end and checks the songs against `aprovadas/` when that folder exists (it is not in the repository: it holds the songs you approved). `makefile`: SGDK's, with that map.
  - `make_captures.py`: makes every capture of the original that the converters need (HOW_TO_USE.md, step 3). `conferir_entradas.py`: lists what is missing.
- `motor_som/`: a copy of SGDK's XGM2 sound driver with one change of ours, the volume of the sampled sounds in the music (the sound effects do not change). `ferramentas/motor_som.py` assembles it and writes `src/motor_som.s`. MIT license, by Stephane Dallongeville: see [../THIRD_PARTY.md](../THIRD_PARTY.md). `src/boot/` also comes from SGDK.
- `PLACAR.md`: generated; a rough count of how much of the scripts already runs. It counts scenes 1 and 2 twice (they are built twice: scene 1 as the kitchen, scene 2 as the bedroom) and the two black screens (271 and 108); its `Roteiros` line counts only the scripts of scenes 1 and 2, and its song count (29) is not the 27 songs in the ROM. The exact count for the 56 scenes: `python testes/next_scenes.py --missing`.
- `testes/`: tests on our game. `bash testes/cadeias.sh` plays the whole prologue, scene by scene, and saves a state at each stop (`out/md_*.sta`); `teste_menu*.py`, `tec30.py` and `folha30.py` test the menu and the techs; `next_scenes.py` lists the next scenes and the script commands still missing.
- `dados_privados/`: your original ROM and the data extracted from it. Never publish it.

## Other tools

Helpers used by the ones above, or for one kind of check. Most of them start with a few lines (in Portuguese) on what they do and how to run them. Some comments cite proof scripts in `out/` that are not published.

- `ferramentas/igual_rom.py`: do two builds of ours play the same? Compares image and sound with the same buttons, in the attract demo and the start up to the bedroom.
- `ferramentas/padrao.py N`: checks a converted song against the sound rules, before a human listens.
- `ferramentas/testar.py`: plays our ROM alone (no window) and checks the result. `ferramentas/pula.py`: takes the game straight to a scene (emulator only, by changing memory).
- `ferramentas/original.py`: runs the original SNES ROM with no window, as the reference. `ferramentas/passeio.py`: walks the original like a player, to save starting states and reference pictures (`Nosso` walks ours). `ferramentas/passeio_mapa.py`: the same walk over the whole world map, on both ROMs.
- `ferramentas/comparar_abertura.py`: plays the intro on our ROM and compares it, frame by frame, with saved pictures of the original (`referencia/gabarito/abertura`; it records the missing ones). `comparar_quarto.py`: plays the bedroom scene on both ROMs with the same buttons and compares frame by frame.
- `ferramentas/teste_etapa1.py`: plays the first stage and then walks at random, checking for locks and speed.
- `ferramentas/ver_roteiro.py`: lists a scene's script with its dialogue. `ferramentas/desmonta.py`: reads the original's 65816 code, to find the game's rules.
- `ferramentas/cena_grande.py`: scrolling backgrounds (the fair and similar): both layers, with the layer 3 light or shadow already added, become Genesis tiles and colors. `ferramentas/folha_gente.py`: a sheet of a scene group's characters, SNES on top, Genesis colors below.
- `ferramentas/fases_portal.py`: records, from our game, the cut-outs of the portal swirl in each color phase.
- Music tuning: `acerta.py` (searches the recipe settings that bring a song closer to the SNES), `afina_vozes.py` (the tuning of each instrument), `ajusta_real.py` (searches the chip voice that matches the measured harmonics), `comparar_vozes.py` (compares a song voice by voice), `voz_mega.py`, `info_musica.py`, `entrega_par.py` and `entrega_som.py` (audio for a human to listen to, SNES then Genesis), `vozes.sh`.
- BlastEm: `blastem.ps1` (plays a ROM with no screen and saves pictures and sound), `blastem_tela.ps1` (a picture of the BlastEm window), `blastem_ram.py` (reads the game memory from BlastEm).
- `testes/`: `anda.py`, `rota.py`, `segura.py` and `cena_a.py` walk or press buttons on both ROMs (`s` = original, `m` = ours); the `cadeia*.sh` are the scene chains that `cadeias.sh` runs; `onde_sta.py` says where a state is; `heap_livre.py` shows the free memory.
- `testes/`, steps used by the chains: `t12.py`, `t15.py`, `mapa_vai.py`, `md_mapa600.py`, `cena_depois.py`, `cozinha.py` and the `rota*.txt` route files; `md_estado.py` saves and loads states of the test core.

## Technical notes

- Heroes (Hero1, Hero2, Hero3): one character sheet in the fixed part for every scene, with the color swap done on the copy (`converter.py`). Ready-made sheets per scene cost about 2 MB. In the scene 132 battle, Hero3 uses the ready-made sheet (`PRONTOS_LUTA`, `converter.py`).
- The sound effects of the fixed part sit at 0x8D100 (`EFEITOS` in `cartucho.py`), so the code can grow without moving the sound. If the linker says "codigo passou do endereco dos efeitos" (the code went past the effects address), move more tables to `DEPOIS_EFEITOS` (`converter.py`).
- Menu: with the picture on, the video chip takes only about 2 VSRAM writes per line, so `menu_jogo.py` (`remapeia`) changes the scrolling only where the phase changes, and does the changes early.
- Menu test on the core: `bash testes/teste_menu.sh folder -:20 X:1 -:40 ...` (the Genesis X button is the L of the RetroPad, 6-button pad).
- Menu with a test inventory: `python testes/teste_menu2.py out/md_120b.sta folder -:20 X:1 ...` (after `bash testes/cadeia120.sh`).
- Item and tech descriptions: plane B patches taken from SNES photos (`menu/desc/`, from `make_captures.py`). A cell written by the C code goes in `DINAMICO` (`menu_jogo.py`); `out/menu_it_dyn.png` shows the item list as the C code writes it.
- Shops and menu: numbers with `div10` (`divu.w`), plane A lines only where something changed (`lj_parcial`), and the line interrupt only on lines with a change.
- The picture follows the "Padrão de imagem" (picture standard) in `PLANO.md`. The converter writes `out/cores_*.png` with the original on top and the converted one below: look at it before building.
- Change colors mid-screen only during the horizontal blank (`troca_cores`). Outside it, dots show up in BlastEm and on real hardware; Genesis Plus GX does not show them. Always check in both.
- Do not use `SYS_doVBlankProcess` with the screen split at line 211: it wakes up too early.
- Menu: a plane A letter (priority 1) over a shadowed background lights up the whole cell; the background under a letter uses the light palette (`forca_luz`, `menu_jogo.py`). A screen with the same scrolling on every column uses the whole plane (1 write per change, 1 line before).
- Free VRAM during the menu: 0xD800–0xDFFF and 0xF700–0xFFFF (the equipment list and the descriptions).

# ChronoTriggerGenesis: how to use

An engine in C (SGDK) and tools in Python for porting Chrono Trigger (SNES) to the Sega Genesis / Mega Drive.

**You need your own copy of the game.** The engine and the tools contain no ROM, graphics, music, text or tables from any game. The converters generate everything on your PC, from the copy you dump from your own cartridge. Do not publish what they generate.

The setup checks and the main error messages are in English. Most other output of the tools is in Portuguese, and so are the file and folder names (`jogo` = game, `ferramentas` = tools, `referencia` = reference, `gabarito` = reference captures, `dados_privados` = private data).

## 1. What to install

| What | Version used | Where to put it |
|---|---|---|
| Windows | 11 (10 should work, not tried) | |
| [Python](https://www.python.org) | 3.14 was used. It needs 3.12 or newer (`converter.py` uses f-strings from 3.12); 3.12 and 3.13 not tried | the 64-bit installer (the emulator cores are 64-bit), on the PATH. Then: `pip install numpy pillow` |
| [Git for Windows](https://gitforwindows.org) | any | for Git Bash, which runs the `.sh` tests (`testes\cadeias.sh`...). Not needed to build and play |
| Java | 8 or newer | on the PATH (SGDK uses it for sound) |
| [SGDK](https://github.com/Stephane-D/SGDK/releases) | 2.11, the Windows package | `ferramentas\SGDK-2.11\` (`bin`, `inc`, `lib`... go inside it) |
| [libretro cores](https://buildbot.libretro.com/nightly/windows/x86_64/latest/) | `snes9x_libretro.dll` and `genesis_plus_gx_libretro.dll`, 64-bit. Tested with Snes9x 1.63 (f79edac) and Genesis Plus GX 1.7.4 (51348f6); SHA-1 of the tested files: `f11612f50d841710b5b03a44bbe37c00f913e617` and `beb7fceea870cc5d0c3de7f82c96278ce4ad2a89`. The link has the latest builds, which may be newer. They come zipped: extract the `.dll` | `ferramentas\emulador-teste\` (the converters and the tests run both ROMs through them, headless) |
| [BlastEm](https://www.retrodev.com/blastem/) | 0.6.2, win32 | `ferramentas\blastem\blastem-win32-0.6.2\` (to play) |

Get the folder with `git clone https://github.com/martinsomorg-cpu/ChronoTriggerGenesis C:\ctg` (or, on GitHub, Code → Download ZIP, and extract it). Use a short path without spaces or accents, such as `C:\ctg\` (paths with spaces were not tried). The folder looks like this:

```
ctg\
  HOW_TO_USE.md   PLANO.md
  ferramentas\   SGDK-2.11\  emulador-teste\  blastem\      <- you install these
  referencia\gabarito\                                      <- your captures of the original (step 3)
  jogo\          src\  ferramentas\  motor_som\  compilar.cmd ...
```

## 2. Where to put your ROM

`jogo\dados_privados\rom.sfc` (create the `dados_privados` folder: it is not in the repository)

No copier header, 4,194,304 bytes, North American version. The addresses used by the tools are for that version. The SHA-256 of the one that was used starts with `06D1C2B0`:

```powershell
Get-FileHash jogo\dados_privados\rom.sfc
```

The tools check it themselves and stop with a clear message if it is the wrong version or has a header. To check it on its own, from the `jogo\` folder:

```powershell
python ferramentas\rom_confere.py
```

If it says the ROM has a 512-byte copier header, `python ferramentas\rom_confere.py --strip-header` removes it and keeps a copy of the original.

## 3. The captures of the original

Not everything can be read straight from the ROM. The converter learns some screens by **watching the original game run**: it opens a snes9x save state, reads the video memory and converts it. Those states have game graphics inside them, so they are not included here: you make your own, once.

**The easy way:** one command makes all of them. From the `jogo\` folder, after steps 1 and 2 (a few minutes):

```powershell
python ferramentas\make_captures.py
```

It powers on your ROM in the `snes9x_libretro.dll` core, with no window, and plays the prologue by itself on a fixed route: it presses the buttons, wins the battles and saves each capture where the converters look for it. The emulator is deterministic, so the same ROM always gives the same captures with the core versions of step 1. Its work states stay in `jogo\out\capturas\` (delete that folder to start over); `--list` shows the stages and `--from NAME` starts again at one of them.

**By hand, instead:** the states are from the same core (the raw output of `retro_serialize`). `jogo\ferramentas\original.py` runs the original and saves them: `open(file, "wb").write(o.estado())`. `jogo\ferramentas\passeio.py` walks through the game by script. `make_captures.py` shows the route and the frame of each capture.

To see what is missing, at any time:

```powershell
python jogo\ferramentas\conferir_entradas.py
```

| File | What it is |
|---|---|
| `referencia/gabarito/mao.png` | crop of the little hand cursor used in questions, from a screen of the original with a choice open |
| `referencia/gabarito/feira.sta` | state: player free to move in the fair plaza (sound effects) |
| `referencia/gabarito/mapa_entrada.sta` | state: arrival on the first world map, coming out of the house (the colors of the water, in `mundo.py`) |
| `referencia/gabarito/mapa1000.sta` | state: player free to move on the first world map (map and music recording) |
| `referencia/gabarito/mapa600_entrada.sta` | state: arrival on the world map of the second era |
| `referencia/gabarito/fim_nome.sta` | state: right after confirming the first name (the flight in the intro) |
| `referencia/gabarito/nome_hero2.sta` | state: name screen of the second character open |
| `referencia/gabarito/nome_hero3.sta` | state: name screen of the third character open |
| `referencia/gabarito/nome_hero5.sta` | state: name screen of the swordsman open |
| `referencia/gabarito/menu/` | folder: one state per menu and shop screen, plus in `desc/` one per item and technique description (the names are in `menu_jogo.py`) |
| `jogo/out/snes_bt/` | folder: 256x224 screenshots of a battle in the original, by frame number (the frames are listed in `batalha.py`) |
| `jogo/out/ef30/` | folder: the effect of each technique, recorded frame by frame from a battle in the original (the names are in `efeitos_tec.py`) |
| `jogo/out/snes_tun/e12720.sta` | state: start of the time tunnel (non-interactive scene; see `cenas_fita.py`) |
| `jogo/dados_privados/som/abertura_gaivotas.wav` | recording of the original: the intro music at sea, with the seagulls (see `abertura()`, in `musica.py`) |
| `jogo/ferramentas/batalha_glifos.npy` | the battle font, taken from the video memory of the original (see `batalha.py`) |
| `jogo/ferramentas/fases_portal.pkl` (optional) | generated by `fases_portal.py` after the first build; without it the game still builds and computes the portal at runtime |


What does **not** need a capture (it comes from the ROM alone): backgrounds, collision, characters, scripts, dialogue, chests, enemies, techniques and most of the music. The songs that are recorded whole are recorded by `musica.py` on its own, and the sound effects come from three commands (step 4).

## 4. Record the sound effects

From the `jogo\` folder, once, to record the sound effects of the original (a few minutes). The first command records them one by one in the fair; the other two record the ones the intro and the flight use, with the music muted:

```powershell
python ferramentas\gravar_efeitos.py tudo
```

```powershell
python ferramentas\so_efeitos.py demo
```

```powershell
python ferramentas\so_efeitos.py voo
```

## 5. Build

From the `jogo\` folder. It converts everything and builds the ROM. The first time takes a while (the color choices and the non-interactive scenes are cached in `out\` for the next runs):

```powershell
.\compilar.cmd
```

The output is `jogo\jogo.bin`. To only recompile the C code, without regenerating the data:

```powershell
.\monta.cmd
```

## 6. Play

```powershell
.\Jogar.cmd
```

On the BlastEm keyboard: arrows move, `A` talks and confirms, holding `S` runs, `Q` opens the menu (the Genesis X button; it needs a 6-button pad, the BlastEm default), `Enter` is START. In the menu, `S` goes back and closes it. Holding `S` while powering on opens the sound test screen. `Jogar.cmd` plays `jogo.bin`, which `compilar.cmd` and `monta.cmd` update.

## 7. How to keep going

- **Going past the prologue:** follow [CONTINUING.md](CONTINUING.md), step by step (where the next scenes come from, adding scenes, script commands, captures, music, battle and the checks).
- **Read [ROADMAP.md](ROADMAP.md)** for what is still missing, where to change it and how to check it.
- **Read `PLANO.md`** (in Portuguese). Section 0 has the ground rules and the table of recipes: for music, sound effects, backgrounds, scripts and a whole scene there is already a working path, each with its own checker. Sections 3 and 4 hold what has already been learned about the console, the sound and the cartridge.
- **The method is always the same:** run the original and your ROM with the same button presses (`original.py`, `testar.py`, `passeio.py`), compare image, position and sound, fix the recipe and repeat.
- **New scene:** add its number to `GRUPOS`, in `converter.py`.
- **New song:** `python ferramentas\receita.py N`.
- **An internal change that should not be visible:** `python ferramentas\igual_rom.py old.bin new.bin`.
- `jogo\FILES.md` says what each file does (in Portuguese: `jogo\LEIA-ME.md`).

## If something goes wrong

| Message or symptom | What to do |
| --- | --- |
| `wrong ROM` or `copier header` | Step 2: only the USA version works; `rom_confere.py --strip-header` removes a header |
| `ModuleNotFoundError: numpy` (or `PIL`) | `pip install numpy pillow` |
| `conferir_entradas.py` lists something missing | Follow the line it prints: a program (step 1), a capture (step 3) or the sound effects (step 4) |
| The build stops with `java` not found | Install Java and put it on the PATH (SGDK uses it for sound) |
| `cartucho: over 16 MB` | The ROM went over 16 MB: see CONTINUING.md, section 1 |
| Anything else | Open an issue on GitHub with the step, the command and the last lines of the error. Never attach the ROM, save states or captures |

## What was verified in this folder

On 17 Dec 2026 this folder was copied to an empty place and got only SGDK, the two cores and the ROM: no capture at all. `make_captures.py` made every capture of step 3 by itself, from power-on, in 3 min 16 s. `conferir_entradas.py` found nothing missing. The three effect commands of step 4 and `compilar.cmd` (36 min, a PC with 28 cores) built a 15.9 MB ROM that runs.

It is not byte-identical to ours, and cannot be: the recordings of the sound chip (the effects recorded in the fair, the intro song with the seagulls, song 33) depend on the chip's history, which another route changes a little. The menu screens come from a state with the same scene and party but different HP (battle dice), and `fases_portal.pkl` is not made here (see ROADMAP.md). `igual_rom.py` against our ROM: the image is the same in 12,449 of 12,480 frames of the demo and 4,747 of 4,980 up to the bedroom. The frames that differ are two non-interactive scenes that our own folder keeps in an older cache (the same scenes come out the same from these captures and from ours). The sound differs by 1.6 to 2.0 dB on average.


The same test was repeated on 17 Dec 2026 from fresh clones of commits `b55240b` and `2557ce0` (the ROM check, then the fixes of an independent review): same result both times, with `compilar.cmd` taking 25 and 24 minutes, and the ROM came out byte-identical to the first run (16,646,144 bytes, SHA-1 `d5c65b2def817c02ce58f4a16680eabb77ba35e7`; to see yours, in PowerShell, from `jogo\`: `Get-FileHash -Algorithm SHA1 jogo.bin`): two builds from scratch on the same PC, with the core versions of step 1, give the same ROM. With other core versions the ROM may differ (not tried). `bash testes/cadeias.sh` then played the whole prologue by itself (2 min 42 s).

## Credits

- The [MIT license](LICENSE) of this repository covers our code only. It does not cover the game or the ROM, nor anything generated from them.
- [SGDK](https://github.com/Stephane-D/SGDK), by Stephane Dallongeville, MIT license. `jogo\motor_som\` is a modified copy of its XGM2 sound driver, and `jogo\src\boot\` comes from its template.
- The names of characters and places from the source game were replaced with neutral names (`hero1`, `chefe1`...), in most comments and in the plan. The project is not affiliated with the owners of any game or with the console manufacturers.

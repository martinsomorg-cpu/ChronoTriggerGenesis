# Continuing the port past the prologue

This repository rebuilds the prologue and is the base for going further. It is **not** a converter that ports the whole game by itself: each new chapter needs work on the converters and on the engine, checked against the original. This guide says what that work is, where it goes in the code and how to check it.

Read it after [HOW_TO_USE.md](HOW_TO_USE.md) (you need a working build of the prologue first). [ROADMAP.md](ROADMAP.md) lists what is missing, item by item, and [PLANO.md](PLANO.md) (in Portuguese) has the rules, the recipes and the lessons learned. [jogo/FILES.md](jogo/FILES.md) says what each file does (Portuguese original: [jogo/LEIA-ME.md](jogo/LEIA-ME.md)).

> [!WARNING]
> **Nothing past the prologue has been tried yet.** The steps below are the ones that built the prologue, applied to the next chapters. Where a step was never run on a scene outside the prologue, it says *not tried yet*. Expect surprises.

All commands run from the `jogo\` folder unless said otherwise. Run the `.sh` scripts in **Git Bash** (right-click the `jogo` folder > *Open Git Bash here*), not in PowerShell: there, `bash` may be the one from WSL, or not exist. In Git Bash, write paths with `/` (`out/rom.bin`).

## 0. Before you change anything: a baseline

1. Build the prologue as in HOW_TO_USE.md and keep a copy of the ROM: `copy out\rom.bin base.bin` (keep it outside `out\`, which the build rewrites).
2. Run the scene chains once, so you know they pass on your build:

   ```bash
   bash testes/cadeias.sh
   ```

   It plays **our** ROM through the whole prologue (about 3 minutes) in the headless test emulator (Genesis Plus GX core), scene after scene, and saves a state at each stop (`out\md_*.sta`), with photos in `out\`. Every chain prints a `fim` line with the scene it reached; `FALHOU` or a missing line means it broke. See [Checking your work](#8-checking-your-work) for what each chain does.

From then on, every change is compared with this baseline and with the original.

## 1. First: make room on the cartridge

The prologue ROM built from scratch from this repository takes **15.88 of the 16 MB** the build accepts. Measured from the author's build (15.6 MB):

| What | Space |
| --- | --- |
| Engine code | about 0.5 MB |
| Scenes: maps, graphics, scripts, text and effects of the prologue | about 7.3 MB |
| The 27 songs (XGM2, mostly sampled sound) | about 4.2 MB, roughly 160 KB per song |
| The intro "tapes" (title, attract demo, flight, time tunnel) and the game menu | about 2.1 MB |
| Unused at the end of the scene banks (512 KB each, not filled to the end) | about 1.5 MB |

`ferramentas/cartucho.py` stops the build past 16 MB (`cartucho: over 16 MB`), because the test emulator core no longer sees the banks above it. So **the first job of anyone who continues is to free space**; no new chapter fits before that. The numbers of each build are in `out\secoes.txt` and `out\cartucho.json`.

Where the space can come from (none of this is implemented; the savings are estimates):

- **Compress the graphics and maps.** Today `converter.py` writes the tiles and maps of every scene as plain C arrays (`src/dados*.c`, one file per bank) with no compression. SGDK has decompressors on the console side (LZ4W, fast; APLIB, smaller) and its `rescomp` tool can produce compressed tilesets and maps. Two ways: make the converter emit `.res` entries with compression for `rescomp`, or compress the arrays in Python in a format SGDK unpacks and call the unpacker when a scene loads (the scene loader is in `src/main.c` and `src/tela.c`; the bank switching in `src/bancos.c`). Watch the RAM: unpacking needs a buffer, and VRAM uploads happen while the screen is off. This is likely the biggest saving.
- **Use the free ends of the scene banks.** About 1.5 MB is unused at the ends of the scene banks. Today only the end of the last one takes songs (`cartucho.py`); songs that fit could go into the others too (not tried).
- **Make the songs smaller.** Most of each song is sampled sound (`ferramentas/amostras.py`, called by `musica.py`; the songs are packed by `empacota.py` and glued at the end of the ROM by `cartucho.py junta`). Share instruments between songs, shorten the samples, loop instead of storing long passages, and move more instruments to pure FM (`timbres.py`). Every song changed this way has to pass its checker again (`python ferramentas/padrao.py N`) and the human ear.
- **A bigger cartridge**, only if the ones above are not enough: the mapper in `cartucho.py` would have to go past 16 MB, and testing would need an emulator, and a flash cart or real hardware, that support it.

Check after each change: `python ferramentas/igual_rom.py base.bin out\rom.bin` (image and sound must not change; it covers the attract demo and the start up to the bedroom only), `bash testes/cadeias.sh` (in Git Bash), and look at the scenes your change touches: there is no automatic image check for the other scenes yet.

## 2. Find the next scenes

A **scene** is a location of the original: a map, its script and its characters, numbered as in the ROM (0 to 511). The prologue is the list `GRUPOS` in `ferramentas/converter.py`. The scene numbers come from the ROM itself: each scene has exits to other scenes, and its script changes scene with the commands `DC` to `E1`.

List the scenes that the converted ones lead to and that are not converted yet:

```powershell
python testes/next_scenes.py
```

Show where one scene leads (its exits and the scene changes of its script):

```powershell
python testes/next_scenes.py 8
```

On the prologue build this says that scene 8 (where the prologue ends) leads by script to **464** and **467**, which are not converted; those are the first candidates for the next chapter. 496 and 497 show up as reached from almost every scene: they are probably the two world maps, which are converted separately (`mundo.py`), not as scenes [guess]. The list has every exit, also the ones the story only opens later, so it does not tell the order.

**To know the order**, follow the original: run it from the end of the prologue and write down the scene number each time it changes (the current scene is at `0x0100` in the SNES memory: `o.u16(0x100)` with `ferramentas/original.py`). `make_captures.py` already plays most of the prologue in the original and keeps its work states in `out\capturas\` (`--list` shows the stages): its route ends back in the canyon (scene 112, state `v112`). Start from there, play through the gate to scene 8 and on. *Not tried yet.*

To read the script of a scene, with its dialogue: `python ferramentas/ver_roteiro.py 464 > out\rot464.txt`.

## 3. Add a scene

1. Add its number to `GRUPOS` in `ferramentas/converter.py`. Each entry is a tuple: scenes in the same tuple share one set of colors, which is what scenes of the same map need (they scroll into each other). Add one chapter at a time, not the whole game.
2. Check the party lists right below `GRUPOS`: `AUSENTES` (heroes the story keeps out of the party in a scene), `COM_HERO5` (Frog in the party), `CATEDRAL`, `VOLTA600`. A hero who is in the party in the original but not in our list will be missing, and the other way round.
3. If the scene has sound effects, add its number to `CENAS` in `ferramentas/efeitos.py` and record them (section 5).
4. Build: `.\compilar.cmd` (the full conversion; `.\monta.cmd` only recompiles the C).
5. Read `PLACAR.md` (written by every build, in the `jogo\` folder): the row *Comandos dos roteiros dessas cenas que o jogo executa* is how many script commands of the converted scenes the engine runs, out of the total. For the commands of a given scene that the engine does not run yet:

   ```powershell
   python testes/next_scenes.py --missing 464 467
   ```

   On the prologue build: scene 464 has 62 of its 1,977 commands missing (`33`, `A1`, `FF`, `31` and others), and scene 467 has 16 (`F4` and two battles, `D8`, whose enemies are not in the battle tables yet). A missing command becomes "do nothing" (or "end the turn"), and a missing condition counts as false, so the scene can still load, but it will not play right.
6. Walk the scene in both ROMs and compare (section 8).

*Not tried yet past the prologue.* Expect new characters (`fichas.py`), map layouts and color limits (`cores.py`, `refina.py`) that the prologue never needed.

## 4. Implement a missing script command

The engine runs the original's event scripts. Each command keeps its number from the original; two places know about them:

- **`ferramentas/roteiros.py`** translates each script for our engine. `FAZ` is the set of commands that go through unchanged. The long `if`/`elif` in `Traduzido.__init__` handles the ones whose operands need translating (memory addresses, objects, dialogue, characters, scene changes). Anything not handled becomes `NADA` (or `CEDE`, if the command ends the object's turn in the original) and is counted in `fora`.
- **`src/roteiro.c`**, function `comando()`: a `switch (*p)` with one `case` per command. `a` points at the operands. `SEGUE(n)` skips `n` bytes and goes on in the same frame, `CEDE(n)` skips `n` bytes and ends the object's turn for this frame, and `SE(cond, n)` is a conditional jump.

A real example, command `49` (read the scene the party came from). In `roteiros.py`, only the form that reads SNES address `7E:0105` is translated, to a shorter command:

```python
elif op == 0x49 and (a[0] | a[1] << 8 | a[2] << 16) == 0x7E0105:
    novo = [0x49, a[3]]
```

and in `roteiro.c` the engine does it:

```c
case 0x49: LOCAL(a[0]) = cena_anterior; mem[0x201 + ((u16)a[0] << 1)] = cena_anterior >> 8; SEGUE(2);
```

The steps for a new command:

1. Find what it does in the original. Read it in the scripts that use it (`ver_roteiro.py`), and watch it run in the original (`original.py`: read the memory before and after). Many comments in `roteiro.c` and `roteiros.py` give the address of the command's routine in the original (like `C0:3C98`), which is where to look in a disassembler.
2. If it runs with the same operands, add it to `FAZ`; if not, add an `elif` that translates it.
3. Add the `case` in `comando()`, with the right length for `SEGUE`/`CEDE`.
4. Rebuild and check: the `--missing` count goes down, and the scene plays the same as the original (section 8).

## 5. Captures, music and sound effects

**Captures.** Most things come straight from the ROM. Some screens are learned by watching the original run: menus and shops, the battle font and photos, the tech effects, the non-interactive scenes. `make_captures.py` makes all of the prologue's. A new chapter needs a new capture only when a converter asks for a state or photo it cannot read from the ROM (`conferir_entradas.py` lists what the build needs).

To add one, add a stage at the end of `make_captures.py`. A stage is a function with `@stage`, run in order; it starts from the state the previous stage saved and saves its own:

```python
@stage
def next_chapter():
    """The prologue's end to ... (what this stage captures)."""
    load("v112")                   # a work state saved by an earlier stage (out/capturas/)
    route([(64, 140), (8, 140)])   # a sketch: walk, talk and fight with route(), walk(), world_go(), mash(), steps(), fight()
    keep("my_capture")             # a capture for the converters: referencia/gabarito/my_capture.sta
    save("after_next_chapter")     # a work state for the next stage
```

Only buttons, positions, frame counts and memory addresses go in the file, nothing taken from the ROM. Add the new file to `ENTRADAS` in `conferir_entradas.py`, then run `python ferramentas/make_captures.py --from next_chapter`. *Not tried yet past the prologue.*

**Music.** A new song is one command, from the SNES recording to the checker:

```powershell
python ferramentas\receita.py N
```

The choices are saved in `ferramentas/receitas/NN.json` (delete it to start over). Then add `N` to `USADAS` in `ferramentas/musica.py` and rebuild. It must pass `python ferramentas/padrao.py N` and the human ear. Mind the space (section 1): each song costs about 160 KB today.

**Sound effects.** Add the scene to `CENAS` in `ferramentas/efeitos.py`, record the effects the new scripts ask for (`python ferramentas/gravar_efeitos.py 61 78 ...`, or `tudo`), rebuild and check with `python ferramentas/comparar_efeitos.py`.

## 6. Battle

What exists: the ATB gauge, attack, damage and healing techs, dual techs, items, messages, EXP, tech points, level up and one boss. The data come from `ferramentas/batalha.py` (it writes `src/batalha_dados.c`; run `python ferramentas/batalha.py` after changing it), and the engine is `src/batalha.c`.

- **A new enemy:** add its number to `INIMIGOS` in `batalha.py` and its attacks to `GOLPES` (power, defense, sound, how it attacks, message and frame timing, measured in the original). `roteiros.py` only keeps a battle command (`D8`) when every enemy of the scene is in `INIMIGOS`, so a scene with an unknown enemy has no battle at all.
- **A new tech:** `TECS` and `TECS_P` in `batalha.py`. Its visual effect is a recording of the original today (`efeitos_tec.py`, from captures made by `make_captures.py`), so a new tech also needs a new capture. ROADMAP.md proposes a general reader for the original's effect scripts instead, which scales to the whole game.
- **What is missing for later fights:** magic and elements, triple techs, bosses with several parts and more enemy behavior scripts. They go in `src/batalha.c`, with the tables in `batalha.py`. *Not started.*

Check: the same fight in both ROMs, frame by frame (section 8). `testes/tec30.py` plays our ROM to a fight and uses one tech, with a photo every 2 frames (`python testes/tec30.py 0 1 name`, then `python testes/folha30.py name` puts them on one sheet).

## 7. The world maps and the special parts

The world maps of the other eras (`mundo.py`, `mundo_rom.py`), the Epoch and time travel, the End of Time and the scenes that rotate the screen on the SNES all need new work. The prologue's flight shows how rotation was redone with tricks (`cenas_fita.py`, `fita.py`). *Not started.*

## 8. Checking your work

The method is always the same: the same button presses on the original and on our ROM, then compare image, position and sound. Nothing goes in without passing, and a human still plays and approves it.

| To check | Command |
| --- | --- |
| A change that should not show (refactor, compression) | `python ferramentas/igual_rom.py base.bin out\rom.bin [frames]`: every frame of image and the sound, with the same buttons, in the attract demo and the start up to the bedroom (not the other scenes) |
| The whole prologue still plays (regression) | `bash testes/cadeias.sh` |
| A walk in both ROMs | `python testes/anda.py s\|m state_in state_out name x,y x,y ...` (`s` = SNES original, `m` = ours); also `testes/rota.py`, `testes/segura.py` and `testes/cena_a.py`, each explained in its first lines (in Portuguese) |
| Our ROM, headless, with photos | `python ferramentas/testar.py folder` |
| The original, by script | `ferramentas/original.py` and `ferramentas/passeio.py` (`Passeio` walks the original; `Nosso` walks ours) |
| Where a state is | `python testes/onde_sta.py out\md_120.sta` |
| Free memory on the console | `python testes/heap_livre.py` |
| The game menu | `bash testes/teste_menu.sh folder -:20 X:1 -:40 ...` (photos of each step; the Genesis X button is the L of the RetroPad); `python testes/teste_menu2.py out\md_120b.sta folder ...` does the same with a test inventory |
| A song | `python ferramentas/padrao.py N` |
| Sound effects | `python ferramentas/comparar_efeitos.py` |

The `s` side of the walk scripts needs a state of the original at the same place. The chains in `testes/` were written for our ROM (`m`), and the states of the original they name (`out\snes_*.sta`) are not made by `make_captures.py`; save your own with `original.py` (`open(file, "wb").write(o.estado())`) or use the work states in `out\capturas\`. *Not tried yet.*

For a new chapter, add a chain to `testes/`: one script that starts from the last state of `cadeias.sh` and walks to the end of the chapter, then call it at the end of `cadeias.sh`.

## 9. For your AI agent

This port was built with an AI coding agent running on the author's PC, and the scripts are made for that. Use an agent that runs commands on your machine (Claude Code, Codex or similar); a plain chat cannot build the ROM or run the checks. Paste this to it:

```text
You are continuing ChronoTriggerGenesis, a native Genesis/Mega Drive port of the SNES game, built from my own ROM
(jogo/dados_privados/rom.sfc). The prologue is done. Your job is the next chapter, one chapter at a time.

Read first, in this order: CONTINUING.md (the steps), PLANO.md (rules, recipes and lessons; in Portuguese),
ROADMAP.md (what is missing) and jogo/FILES.md (what each file does). Read only the parts of the code you will change.

Rules:
- Before any new chapter, free cartridge space (CONTINUING.md, section 1): the ROM built from scratch is at 15.88 of 16 MB.
- Keep a copy of the last good ROM. After every change: python ferramentas/igual_rom.py base.bin out/rom.bin
  for changes that should not show (it covers only the attract demo and the start up to the bedroom),
  and bash testes/cadeias.sh (in Git Bash) to check that the prologue still plays.
- Every new scene is checked against the original with the same buttons (image, position, sound), using the
  scripts in testes/ and ferramentas/. Do not call something done without that check.
- Use the recipes that already work (PLANO.md, section 0) instead of inventing new ways.
- Heavy work (comparisons, recordings, parameter searches) goes into local scripts that write to files; report
  only a short summary. At most 8 emulators at the same time.
- Nothing taken from the ROM goes into the repository (no .sta, .png, .wav, .pkl or .bin).
- Mark what you checked and what you only suppose. At the end of each chapter, update PLANO.md, ROADMAP.md
  and jogo/FILES.md (and jogo/LEIA-ME.md), and ask me to play it in BlastEm before going on.
```

## What was checked, and what was not

- Checked: everything up to the end of the prologue, as described in HOW_TO_USE.md. The commands of `testes/next_scenes.py` were run on the prologue build and gave the numbers above.
- Checked on 17 Dec 2026: `testes/cadeias.sh`, with the published `ferramentas/` and `testes/` in an empty folder that had only the built ROM (`out/rom.bin` and `out/symbol.txt`), the two cores and the SNES ROM. It reached the end of the prologue (scene 8) in 2 min 38 s.
- Not run from a fresh folder: the other scripts of `testes/` (menu and tech tests). They are the ones used during the prologue, with the paths changed from `out/` to `testes/`.
- Not tried: any scene, command, capture, song or fight past the prologue; any of the ways to free space in section 1; the `s` (original) side of the chain scripts from a fresh folder.

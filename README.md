# ChronoTriggerGenesis

**A native Sega Genesis / Mega Drive port of *Chrono Trigger* (SNES)**, playable from power-on to the end of the prologue.

This kit rebuilds the prologue and is the base for going further; it is not a converter that ports the whole game by itself. How to continue past the prologue, step by step: **[CONTINUING.md](CONTINUING.md)**.

It is not an emulator. An engine written in C with [SGDK](https://github.com/Stephane-D/SGDK) runs on the console and executes the game's own event scripts, and a set of Python converters turns the maps, graphics, text, battles and music of your SNES ROM into a Genesis ROM.

▶️ **[Watch the 2:38 demo on YouTube](https://www.youtube.com/watch?v=LGf3WjCYdx4)** (the titles on screen are in Portuguese)

> [!IMPORTANT]
> **You need your own copy of the game.** The engine and the tools contain no ROM data, no game code and no game assets. The Genesis ROM is built on your computer from your own dump of *Chrono Trigger* for SNES. See [Your ROM](#your-rom).

## Disclaimers

- This is an unofficial fan project, not affiliated with or endorsed by Square Enix, Nintendo or Sega. *Chrono Trigger* is a trademark of Square Enix.
- **AI assistance:** this project was developed with Claude (Anthropic) through Claude Code. Claude did the analysis of the original, wrote the engine, the converters, the checkers and the documentation, under the direction of the repository owner, who played and approved every step.

## Status

The whole prologue can be played, and a test bot plays it from start to finish:

1. Title screen, attract demo, Active/Wait, naming and the flight over the map.
2. Crono's room, the house and his mother.
3. The world map of 1000 AD.
4. The Millennial Fair: Marle, Lucca, the Telepod and the portal.
5. 600 AD: Truce Canyon, the world map, Truce and Guardia Forest.
6. Guardia Castle: the queen, Marle vanishing, Lucca arriving.
7. The Cathedral: the Naga-ettes, Frog, the organ and the inner rooms.
8. The Yakra boss fight.
9. The way back: Marle returns, Frog leaves, the portal and the Fair of 1000 AD again.

| Part | What works |
|---|---|
| Scenes | 56 scenes converted, with their characters, dialogue and original scripts. The engine runs 99.4% of the script commands used in them (`python testes/next_scenes.py --missing`, from the `jogo` folder) |
| World map | 1000 AD and 600 AD, with scrolling, entrances, place names and music by region |
| Battle | ATB gauge, attack, damage and healing techs, dual techs, items, messages, EXP, tech points, level up and the Yakra boss |
| Menu | Status, equipment, items, techs, settings and party swap; shops (buy and sell) |
| Chests | The 25 chests of the converted scenes, read from the ROM's chest table (it has 26 entries for these scenes; the one in scene 12 is not a drawn chest). 22 were checked in the game; the 3 in scenes 13, 14 and 51 were not yet |
| Music and sound | Converted to the YM2612 + PSG (XGM2 driver). Each song is checked against a recording of the SNES before it goes in |

What is different because it is a Genesis:

- **Colors:** 4 palettes of 16 on screen (61 usable colors) from a palette of 512, against 256 from 32,768 on the SNES. Some tones shift.
- **Transparency:** almost none on the Genesis. Clouds and crystals are dithered, and some light effects are simpler.
- **Sound:** a different chip. Flutes, strings and bass are FM-synthesized, and sound effects lose what is above 5 kHz (the sampled instruments of the songs, above 6.5 kHz).
- **Mode 7 style rotation** (the flight in the intro) is redone with pre-made frames, so it is simpler. The later scenes that use it (the race, the time machine flights) are not done yet.

Tested on Windows 11 (Windows 10 not tried), in BlastEm 0.6.2 and Genesis Plus GX. The ROM is about 16 MB, with bank switching. Not tested on real hardware.

What is still missing is listed in **[ROADMAP.md](ROADMAP.md)**, item by item. The rest of the game (after the prologue) is not converted; [CONTINUING.md](CONTINUING.md) says how to go on, starting with freeing cartridge space.

## Your ROM

| Version | Size | SHA-1 | SHA-256 |
| --- | --- | --- | --- |
| USA (North America) | 4,194,304 bytes, no copier header | `de5822f4f2f7a55acb8926d4c0eaa63d5d989312` | `06d1c2b06b716052c5596aaa0c2e5632a027fee1a9a28439e509f813c30829a9` |

> [!CAUTION]
> Only this version works: the tools read the game at addresses of the North American release. Dump it from your own cartridge and put it at `jogo\dados_privados\rom.sfc`.

## Building

Windows only (the build scripts are `.cmd`). Full instructions in **[HOW_TO_USE.md](HOW_TO_USE.md)** (in Portuguese: [COMO_USAR.md](COMO_USAR.md)). In short:

1. Install Python 3.12 or newer (64-bit) with `pip install numpy pillow`, Java, Git for Windows (for the tests), SGDK 2.11, the `snes9x` and `genesis_plus_gx` libretro cores, and BlastEm.
2. Put your ROM at `jogo\dados_privados\rom.sfc` (create the `dados_privados` folder).
3. From the `jogo\` folder: `python ferramentas\make_captures.py` runs the original in the background and makes every capture the converters need (3 to 4 minutes).
4. Still in `jogo\`: `python ferramentas\gravar_efeitos.py tudo`, then `python ferramentas\so_efeitos.py demo` and `python ferramentas\so_efeitos.py voo`, to record the sound effects of the original.
5. `.\compilar.cmd`: converts everything and builds the ROM (24 to 36 minutes the first time, measured on a 28-core PC; longer on a smaller one).
6. `.\Jogar.cmd`: plays it in BlastEm.

## Controls

On the BlastEm keyboard:

| Key | Action |
| --- | --- |
| Arrows | Move |
| `A` | Talk, confirm |
| Hold `S` | Run |
| `Q` | Menu (the Genesis X button) |
| `S` in the menu | Back; it also closes the menu, as `Q` does |
| `Enter` | START |
| Hold `S` while powering on | Sound test screen |

The menu needs a 6-button pad, which is the BlastEm default. In another emulator, set the controller to a 6-button pad.

## How it works

- **Engine (`jogo\src\`)**: C on SGDK. It interprets the game's original event script commands, so scenes, dialogue, chests and battles follow the game's own logic, and draws them with the Genesis hardware.
- **Converters (`jogo\ferramentas\`)**: read backgrounds, collision, characters, scripts, text, chests, enemies, techs and music straight from your ROM and turn them into Genesis data.
- **Captures**: some screens are learned by watching the original run in an emulator. `make_captures.py` makes all of them from your ROM, by script.
- **Checkers**: our ROM is played with the same button presses as the original and compared with it: frame by frame in the intro (`comparar_abertura.py`, against saved pictures of the original) and in the bedroom (`comparar_quarto.py`, both ROMs), and by photos and positions in the walk scripts of `jogo/testes/`. `passeio.py` walks the original to save the starting states and reference pictures, and `comparar_som.py` and `comparar_efeitos.py` compare the music and the sound effects with recordings of the original. `igual_rom.py` compares two builds of ours, and `jogo/testes/cadeias.sh` plays the whole prologue on our ROM to catch regressions. Each recipe has its checker; what was not compared yet is listed in ROADMAP.md.

[PLANO.md](PLANO.md) explains the method, the recipes and what was learned along the way (in Portuguese). [CONTINUING.md](CONTINUING.md) is the step-by-step guide for going past the prologue.

## Names in the code and docs

`PLANO.md`, `ROADMAP.md`, `jogo/LEIA-ME.md` (in English: [jogo/FILES.md](jogo/FILES.md)) and the code comments were written with placeholder names instead of the game's. They mean:

| Placeholder | Real name |
| --- | --- |
| `Hero1` | Crono |
| `Hero2` | Marle |
| `Hero3` | Lucca |
| `Hero4` | Robo |
| `Hero5` | Frog |
| `Hero6` | Ayla |
| `Hero7` | Magus |
| `Chefe1` | Yakra |
| `Chefe2` | Ozzie |
| `Chefe3` | Flea |
| `Rainha` | Leene (the queen) |
| `Vila1` | Truce |
| `Maquina1` | Telepod |
| `Nave1` | Epoch |
| `Nave2` | Blackbird |
| `Inimigo1` | Naga-ettes |
| `Inimigo2` | Diablos |
| `Inimigo3` | Hench |
| `Inimigo4` | Gnasher |
| `Tec1` | Cyclone |
| `Tec2` | Flame Toss |
| `Tec3` | Slurp |
| `Item1` | Tonic |
| `Item2` | Ether |
| `o jogo de origem` | Chrono Trigger |
| `GPKT` | CTMD, the project's working name |
| `letreiro` | the word *trigger* |
| `quadrado` | the word *square* |

## Continuing with an AI agent

This port was built with an AI coding agent (Claude Code) running on the author's PC, and the repository is set up for that:

- Use an agent that can run commands on your machine (Claude Code, Codex or similar). A plain chat cannot build the ROM or run the checks.
- Point it at [CONTINUING.md](CONTINUING.md) first: the steps for the next chapters and, in section 9, a prompt to paste. Then `PLANO.md`: the ground rules, the recipes that already work and the lessons learned. It is in Portuguese, which is fine for the agent.
- Then give it one item of `ROADMAP.md` at a time. Each item says where to work and how to check it.
- Every change has a scripted check (frame-by-frame and sound comparison with the original, scene chains), so the agent can verify its own work.
- A human still has to play the result in an emulator and approve it: the checks catch numbers, not taste.

## License

The source code is MIT-licensed. It does not cover the game, the ROM or anything generated from them. See [LICENSE](LICENSE).

## Credits

- [SGDK](https://github.com/Stephane-D/SGDK) by Stephane Dallongeville, including the XGM2 sound driver (MIT). `jogo/motor_som/` is a modified copy of that driver and `jogo/src/boot/` comes from SGDK's project template: see [THIRD_PARTY.md](THIRD_PARTY.md).
- The [libretro](https://www.libretro.com) cores [snes9x](https://github.com/libretro/snes9x) and [Genesis Plus GX](https://github.com/libretro/Genesis-Plus-GX), used headless by the converters and the checkers.
- [BlastEm](https://www.retrodev.com/blastem/) by Michael Pavone, for playing and testing.
- [NumPy](https://numpy.org) and [Pillow](https://python-pillow.org).
- Developed with [Claude Code](https://claude.com/claude-code).

---

Em português: port nativo do *Chrono Trigger* (SNES) para o Mega Drive, jogável do começo ao fim do prólogo. Motor em C (SGDK 2.11) e conversores em Python que montam a ROM a partir da ROM do próprio usuário; o motor e as ferramentas não contêm nada do jogo. Comece por [COMO_USAR.md](COMO_USAR.md).

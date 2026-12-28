# ChronoTriggerGenesis

**A native Sega Genesis / Mega Drive port of *Chrono Trigger* (SNES), and the converter, engine and checkers that build it from your own ROM.**

It is not an emulator. An engine written in C with [SGDK](https://github.com/Stephane-D/SGDK) runs on the console and executes the game's own event scripts. Python tools read the maps, graphics, text, battle rules, techniques, menus and songs straight from your SNES ROM and turn them into a Genesis ROM.

▶️ **[Watch version 1.0 side by side with the SNES on YouTube](https://youtu.be/_79x4oW19zw)**

> [!IMPORTANT]
> **You need your own copy of the game.** This repository contains no ROM data, no game code and no game assets. The Genesis ROM is built on your computer from your own dump of *Chrono Trigger* for SNES. See [Your ROM](#your-rom).

## Disclaimers

- This is an unofficial fan project, not affiliated with or endorsed by Square Enix, Nintendo or Sega. *Chrono Trigger* is a trademark of Square Enix.
- **AI assistance:** this project was developed with Claude (Anthropic) through Claude Code. Claude did the analysis of the original, wrote the engine, the converters, the checkers and the documentation, under the direction of the repository owner.

## Status

All 512 scenes of the original are converted from your ROM into one Genesis ROM of 15 MB. A program played 501 of them on both games, in emulators, and compared the picture, the moving scenery, the characters, the texts, the battles, the exits and the sound: **383 show no difference above the limits and 118 show at least one**. The other 11 are leftover rooms that the game never enters. Nobody has played the whole story from start to end yet.

The table below is printed by the project itself (`python ferramentas\cobertura.py`, inside `jogo`); nothing in it is typed by hand.

| In your ROM | Total | Done | Partial | Missing |
| --- | --- | --- | --- | --- |
| Scenes in the ROM table | 512 | 496 | 16 | 0 |
| Kinds of script command | 263 | 263 | 0 | 0 |
| Script commands, one by one | 155,800 | 155,800 | 0 | 0 |
| Enemies that some scene loads | 237 | 237 | 0 | 0 |
| Scenes with battles | 192 | 192 | 0 | 0 |
| Techs and items in battle (heroes and enemies) | 415 | 415 | 0 | 0 |
| Songs the scenes ask for | 76 | 76 | 0 | 0 |
| Sound effects the scripts ask for | 164 | 164 | 0 | 0 |
| Chests | 249 | 249 | 0 | 0 |
| World maps | 8 | 8 | 0 | 0 |
| Kinds of script command of the world maps | 83 | 83 | 0 | 0 |

`Done` means the converter and the engine handle it. It does not mean that it looks the same.

What is different because it is a Genesis:

- **Colors:** 4 palettes of 16 on screen, from a palette of 512, against 256 from 32,768 on the SNES. The converter looks for the best arrangement for each scene and measures the distance to the best the console could do.
- **Transparency:** the Genesis has almost none. Fog, water and clouds are averaged into the colors behind them or drawn in a pattern; light beams and flashes change the palette.
- **Sound:** another chip. Songs and effects are rebuilt for the YM2612, the PSG and one PCM channel mix.
- **Speed:** the console draws less per frame. The places that run slower than the SNES are listed in [ROADMAP.md](ROADMAP.md).

Compared by program, in emulators: 501 scenes, 383 with no difference above the limits; the 118 others by kind (a scene can have more than one): drawing 60, scenery that should move 33, a character in another place or pose 33, color 6, text 4, sound 4, scene exit 4. Characters on screen equal in 4,210 of 4,336 checks. The music and effects that the scenes ask for are equal in 611 of 618 cases. The build from an empty folder was made on the author's PC, following this guide.

Not tested: a real console, a flash cartridge, another PC, Linux or macOS, the whole story in one go.

What is missing, item by item: **[ROADMAP.md](ROADMAP.md)**. What changed in each version: [CHANGELOG.md](CHANGELOG.md).

## Your ROM

| Version | Size | SHA-1 | SHA-256 |
| --- | --- | --- | --- |
| USA (North America) | 4,194,304 bytes, no copier header | `de5822f4f2f7a55acb8926d4c0eaa63d5d989312` | `06d1c2b06b716052c5596aaa0c2e5632a027fee1a9a28439e509f813c30829a9` |

> [!CAUTION]
> Only this version works: the tools read the game at addresses of the North American release. Dump it from your own cartridge. The installer checks the file and says what is wrong if it is another version.

## Building

On Windows 10 or 11, 64-bit, with about 3 GB free:

1. Install [Python 3.12 or newer, 64-bit](https://www.python.org/downloads/windows/), with **Add python.exe to PATH** ticked.
2. Download this repository (green **Code** button, **Download ZIP**) and extract it to a short path without spaces or accents, for example `C:\ctg`.
3. Drop your SNES ROM file on **`install.cmd`**. It downloads and checks the tools, checks the ROM and builds the game: 60 to 90 minutes on Intel Core i7-14700KF, 20 cores, 64 GB of memory, longer with fewer cores.
4. Double-click **`play.cmd`**.

Each step, and what to do when something goes wrong: **[HOW_TO_USE.md](HOW_TO_USE.md)** (in Portuguese: [COMO_USAR.md](COMO_USAR.md)).

The build makes two files with the same game: `jogo\out\rom.bin`, for RetroArch and other emulators, and `jogo\out\rom_everdrive.bin`, for BlastEm and for flash carts that use the `SEGA SSF` mapper.

## Controls

| Genesis pad | Action |
| --- | --- |
| D-pad | Move |
| A | Talk, confirm |
| B | Run; back in the menus |
| X | Menu |
| Y | Swap the party; moves the text box while someone talks |
| START | Pause |
| START + MODE + Z + C | Restart (L + R + SELECT + START on the SNES) |

A 6-button pad is best. With a 3-button pad everything can still be reached: the combinations are in [HOW_TO_USE.md](HOW_TO_USE.md).

## How it works

- **Engine (`jogo\src\`)**: C on SGDK. It runs the game's own event script commands, so scenes, dialogue, chests and battles follow the game's logic, and draws them with the Genesis hardware.
- **Translators (`jogo\ferramentas\`)**: battle rules, menus and world map rules are translated from the game's own program into C, on your computer, during the build.
- **Converters (`jogo\ferramentas\`, `modo7\`)**: backgrounds, collision, characters, text, chests, enemies, techniques, songs and the rotating scenes, for every scene of the ROM and not only the ones someone prepared.
- **Judges (`jogo\testes\`)**: the same button presses on the SNES game and on ours, compared by program: image, tone, people, animation, camera, text, history, battle memory, menus and saved games. A build is marked as ready only when they pass.

[CONTINUING.md](CONTINUING.md) explains how to try more scenes, fix a cause and check it. [CONTRIBUTING.md](CONTRIBUTING.md) is for who wants to send a fix.

## Working with an AI agent

This port was built with an AI coding agent (Claude Code) running on the author's PC, and the repository is set up for that: use an agent that can run commands on your machine, point it at [CONTINUING.md](CONTINUING.md) and give it one item of [ROADMAP.md](ROADMAP.md) at a time. A person still has to play the result: the judges measure differences, not taste.

## License

The source code is MIT-licensed. It does not cover the game, the ROM or anything generated from them. See [LICENSE](LICENSE).

## Credits

- [SGDK](https://github.com/Stephane-D/SGDK) by Stephane Dallongeville, including the XGM2 sound driver (MIT). `jogo/motor_som/` is a modified copy of that driver and `jogo/src/boot/` comes from SGDK's project template: see [THIRD_PARTY.md](THIRD_PARTY.md).
- The [libretro](https://www.libretro.com) cores [snes9x](https://github.com/libretro/snes9x) and [Genesis Plus GX](https://github.com/libretro/Genesis-Plus-GX), used headless by the converters and the checkers.
- [BlastEm](https://www.retrodev.com/blastem/) by Michael Pavone, for playing and testing.
- [ChronoRET](https://github.com/Akill/ChronoRET) by Akill (MIT): the commented disassembly of the original used as the map of the game's code. None of its text is in this repository.
- [NumPy](https://numpy.org) and [Pillow](https://python-pillow.org).
- Developed with [Claude Code](https://claude.com/claude-code).

---

Em português: port nativo do *Chrono Trigger* (SNES) para o Mega Drive, com o conversor, o motor e os conferidores que montam a ROM a partir da ROM do próprio usuário; aqui não há nada do jogo. Comece por [COMO_USAR.md](COMO_USAR.md).

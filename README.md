# ChronoTriggerGenesis

**The whole of *Chrono Trigger* (SNES) running on the Sega Genesis / Mega Drive, built on your computer from your own copy of the game.**

## Download

[![Download ChronoTriggerGenesis.zip](https://img.shields.io/badge/DOWNLOAD-ChronoTriggerGenesis.zip-2ea44f?style=for-the-badge)](https://github.com/martinsomorg-cpu/ChronoTriggerGenesis/releases/latest/download/ChronoTriggerGenesis.zip)

**This is the file you need.** The list of files above is the source code: to play, you do not have to open any of it.

On a PC with Windows 10 or 11:

1. Extract the ZIP to a short folder, such as `C:\ctg`.
2. Install [Python](https://www.python.org/downloads/windows/) and tick **Add python.exe to PATH**.
3. Drop your own *Chrono Trigger* SNES ROM (North American version) on **`install.cmd`** and wait. It does everything by itself. The first time takes 60 to 90 minutes on a fast PC.
4. Double-click **`play.cmd`** and have fun!

The ZIP does not bring the game. It brings the program that builds the Mega Drive version from your own copy. Any trouble? The step by step is in [HOW_TO_USE.md](HOW_TO_USE.md) (em português: [COMO_USAR.md](COMO_USAR.md)).

**Is it safe?** There is no ready-made program in the ZIP (no `.exe`, no `.dll`), only files that you can open and read here on GitHub. The [page of the version](https://github.com/martinsomorg-cpu/ChronoTriggerGenesis/releases/latest) has the VirusTotal report of the ZIP and its hash, the number that shows whether your copy is exactly the one published here.

## What is this?

Hi, and welcome! This project takes the SNES game that you already have and turns it into a real Mega Drive game: maps, story, battles, music, the bike race, everything.

It is **not an emulator**: it is a program made for the Mega Drive. The tools here read your SNES ROM, translate the rules of the game to the Mega Drive processor, convert the drawings, the texts and the songs, and put it all together with an engine written for this console. You drop your ROM on one file, wait, and play.

▶️ **[Watch version 1.0 side by side with the SNES on YouTube](https://youtu.be/_79x4oW19zw)**

These pictures were taken from version 1.0.9 running as a Mega Drive game in an emulator:

<p>
<img src="pictures/photo_fair.png" width="205" alt="The Millennial Fair">
<img src="pictures/photo_map.png" width="205" alt="The world map of 1000 A.D.">
<img src="pictures/photo_battle.png" width="205" alt="A battle in the castle of Magus">
<img src="pictures/photo_menu.png" width="205" alt="The menu">
<br>
<img src="pictures/photo_trial.png" width="205" alt="The trial">
<img src="pictures/photo_race.png" width="205" alt="The bike race">
<img src="pictures/photo_castle.png" width="205" alt="The top of the castle of Magus">
<img src="pictures/photo_bridge.png" width="205" alt="The fight on the bridge">
</p>

## Is this an "AI game"?

No. The game is the original *Chrono Trigger*, made by people in 1995. What was built here is the program that translates it to the Mega Drive.

| Part | Where it comes from |
| --- | --- |
| Story, texts, maps, characters and drawings | your own SNES ROM, converted to what the Mega Drive can show |
| Songs | the original notes, played by the sound chips of the Mega Drive, with instruments chosen by a program to sound close to the original ones. Drums, voices and a few instruments are recordings of the original sounds |
| Rules of the battles, the menus, the world maps and the bike race | the original machine code, translated by program |
| The engine, the translator and the other tools | code written for this project with Claude Code, an AI programming tool, directed and tested by a person |
| What runs when you build the ROM | ordinary programs that follow fixed rules. No AI runs on your computer |

So AI was used here as a programming tool. It did not draw the art, compose the music or write the story. All the code is open, and [HOW_IT_WORKS.md](HOW_IT_WORKS.md) tells what each part does.

## Why does this exist?

Out of pure curiosity.

The SNES version of *Chrono Trigger* is perfect. It never needed a Mega Drive version, and this one is not here to replace it or to beat it. If you want the game at its best, play the original.

But I have been a fan of *Chrono Trigger* and of the Mega Drive since I was a kid, and one question never left my head: **"what would Chrono be like on the Mega Drive?"** The console never got the game, so I decided to find out.

And yes, it is the "wrong" direction, which is what makes it fun: taking a game built around everything the SNES does best to an older console, with fewer colors, no transparency, no Mode 7 and a completely different sound chip. The Mega Drive has the faster processor, and here it has to do by itself a lot of what the SNES leaves to its special chips. Some things look and sound different, and some are simply not as good as the original. Seeing how close it could get was the whole point, and [HOW_IT_WORKS.md](HOW_IT_WORKS.md) tells how each part was done.

### And it opens doors

To answer that question, I needed a way to make these two consoles understand each other. That may be worth more than the game itself:

- a **translator** that reads SNES machine code and writes the same program for the Mega Drive. It did the battles, the menus, the world maps and the bike race: about 65,000 lines of C that nobody typed;
- a **listener** that runs the SNES sound program on your PC, writes down every note, and looks for the closest sound on the Mega Drive synthesizer;
- **Mode 7 with no special chip**, only with the processor. [How it was built, step by step](TECHNICAL_GUIDE.md#1-mode-7-without-mode-7), and [an example to use in your own project](examples/turning_floor/);
- **judges** that play both games with the same buttons and point at each difference.

A taste of what you find when you cross the two machines: they store numbers in opposite orders. The SNES keeps the small half of a number first, the Mega Drive keeps the big half first. Swapping the halves at every access would cost time all through the game. So the port keeps the SNES memory **backwards**, from the last byte to the first, and most numbers are read the right way round with no swap at all.

These tools were made for this game and will not port another one by themselves. But the ideas go well beyond it, and it is all open source. If you dream of another SNES game on the Mega Drive, or just like to know how these consoles think, start here: **[Opening doors: what this teaches for other ports](HOW_IT_WORKS.md#22-opening-doors-what-this-teaches-for-other-ports)**.

If you ever asked yourself the same question, this is for you. Have fun!

## Where do you want to go?

| I want to... | Go to |
| --- | --- |
| play it | [Download](#download), or the full guide in [HOW_TO_USE.md](HOW_TO_USE.md) (em português: [COMO_USAR.md](COMO_USAR.md)) |
| understand how it was done, with no need to be a programmer | **[HOW_IT_WORKS.md](HOW_IT_WORKS.md)** (em português: [COMO_FUNCIONA.md](COMO_FUNCIONA.md)) |
| **see exactly how each piece was built**, with formulas, code and numbers: Mode 7, translator, colors, sound, cartridge | **[TECHNICAL_GUIDE.md](TECHNICAL_GUIDE.md)** (em português: [GUIA_TECNICO.md](GUIA_TECNICO.md)) |
| put a Mode 7 floor in my own Mega Drive project | [`examples/turning_floor`](examples/turning_floor/), a small program that you build and drive |
| port another game, or see how the two consoles compare inside | [Opening doors](HOW_IT_WORKS.md#22-opening-doors-what-this-teaches-for-other-ports) (em português: [Portas abertas](COMO_FUNCIONA.md#22-portas-abertas-o-que-isto-ensina-para-outros-ports)) |
| know if it runs on my console | [Does it run on a real Mega Drive?](#does-it-run-on-a-real-mega-drive) |
| know what is still different from the SNES | [ROADMAP.md](ROADMAP.md) |
| change something or help | [CONTINUING.md](CONTINUING.md) and [CONTRIBUTING.md](CONTRIBUTING.md) |

> [!IMPORTANT]
> **You need your own copy of the game.** The engine and the tools contain no game data, no game code and no game assets. They build the Genesis ROM on your computer from your own dump of *Chrono Trigger* for SNES. See [Your ROM](#your-rom).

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
- **Transparency:** the Genesis has almost none. Fog, water and clouds are averaged into the colors behind them or drawn in a pattern; light beams are made of sprites or of the console's light mode; flashes change the palette.
- **Sound:** another chip. Songs and effects are rebuilt for the YM2612, the PSG and one PCM channel mix.
- **Speed:** the console draws less per frame. The places that run slower than the SNES are listed in [ROADMAP.md](ROADMAP.md).

Compared by program, in emulators: 501 scenes, 383 with no difference above the limits; the 118 others by kind (a scene can have more than one): drawing 60, scenery that should move 33, a character in another place or pose 33, color 6, text 4, sound 4, scene exit 4. Characters on screen equal in 4,210 of 4,336 checks. The music and effects that the scenes ask for are equal in 611 of 618 cases. These numbers are from version 1.0, and part of the comparison was repeated on 1.0.2 and on 1.0.3: in 1,828 places of the game, the scenery is as close to the SNES on 1.0.3 as it was on 1.0.2 (1,298 of them with at most 5% of it different, on both). The build was tested on the author's PC only. In the 1.0.1 test, the installer started from an empty folder and downloaded every tool. For 1.0.3, every step of the build was run in an empty folder, with the files of this page and the tools already downloaded (66 minutes); after the last changes to the engine, the steps they touch were run again there, and the ROM came out the same as the author's, byte for byte. The one part that was not run is the download of BlastEm 1.0.0.

Not tested by us: a real console, a flash cartridge, another PC, Linux or macOS, the whole story in one go. From a real console we have one photo of the title screen, posted by a player.

What is missing, item by item: **[ROADMAP.md](ROADMAP.md)**. What changed in each version: [CHANGELOG.md](CHANGELOG.md).

## Does it run on a real Mega Drive?

It was made for that: it uses only what the console has, with no helper chip. But it does not fit in a normal cartridge, and it is worth explaining why.

The Mega Drive processor only *sees* 4 MB of a cartridge, and this game needs 15. The SNES keeps everything packed and has chips that assemble the picture and play the instruments during the game. The Mega Drive does not have those chips, so part of the work is stored already done. The sound alone takes about 4.6 MB.

The way out is called **bank switching**. The game is split into 30 slices of 512 KB, and a circuit in the cartridge changes the slices that the console sees, too fast for you to notice. *Super Street Fighter II* already did it on the Mega Drive, with 5 MB.

| Cartridge | Size it takes, by the maker's numbers | Fits? |
| --- | --- | --- |
| Mega EverDrive X7 | 15 MB | yes, exactly |
| Mega EverDrive Pro | 16 MB | yes |
| Mega EverDrive X3, X5 and Core | 7 MB | no |
| Normal 4 MB cartridge | 4 MB | no |

**It has already started on a real console:** a player posted on X a photo of the title screen, running on a Sega Nomad, the portable Genesis, with a Mega EverDrive Pro. That is all we know so far. Our own tests were only in emulators, and we have no report yet of how the rest of the game goes on a console. If you have one of these cartridges, please open an issue and tell us, good or bad. There is more about this in [HOW_IT_WORKS.md](HOW_IT_WORKS.md#3-why-it-does-not-fit-in-a-normal-4-mb-cartridge).

## Your ROM

| Version | Size | SHA-1 | SHA-256 |
| --- | --- | --- | --- |
| USA (North America) | 4,194,304 bytes, no copier header | `de5822f4f2f7a55acb8926d4c0eaa63d5d989312` | `06d1c2b06b716052c5596aaa0c2e5632a027fee1a9a28439e509f813c30829a9` |

> [!CAUTION]
> Only this version works: the tools read the game at addresses of the North American release. Dump it from your own cartridge. The installer checks the file and says what is wrong if it is another version.

## Building

You do not need to know how to program. On a PC with Windows 10 or 11, 64-bit, and about 6 GB free:

1. Install [Python 3.12 or newer, 64-bit](https://www.python.org/downloads/windows/), with **Add python.exe to PATH** ticked.
2. [Download the ZIP](https://github.com/martinsomorg-cpu/ChronoTriggerGenesis/releases/latest/download/ChronoTriggerGenesis.zip) and extract it to a short path without spaces or accents, for example `C:\ctg`.
3. Drop your SNES ROM file on **`install.cmd`**. It downloads and checks the tools, checks the ROM and builds the game: 60 to 90 minutes on Intel Core i7-14700KF, 20 cores, 64 GB of memory, longer with fewer cores.
4. Double-click **`play.cmd`** and have fun!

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
| MODE | Select: the time gauge and the map |
| Z, C | L and R; both together run away from a battle |
| START | Pause |
| START + MODE + Z + C | Restart (L + R + SELECT + START on the SNES) |

A 6-button pad is best. With a 3-button pad everything can still be reached: the combinations are in [HOW_TO_USE.md](HOW_TO_USE.md).

## How it works

The idea in one sentence: **the game is translated, not imitated.** Nobody decides here how strong an enemy is or which note comes next. The tools read it from your ROM.

- **Battles, enemies, menus, shops and world maps:** a program reads the machine code of the SNES game and writes the same instructions for the Mega Drive processor.
- **Story:** the engine carries out the original scripts, all 155,800 orders of them.
- **Maps and colors:** three pictures on top of each other become two, and up to 256 colors become 64. A program looks for the closest result, scene by scene.
- **Fog, light, snow:** the console has no transparency, so each effect has its own solution.
- **Mode 7:** the processor turns and stretches the picture by itself, with no helper chip ([the details](TECHNICAL_GUIDE.md#1-mode-7-without-mode-7)).
- **Music and effects:** the original sound program plays on your PC, every note is written down, and a program looks for the closest sound on the Mega Drive synthesizer.

**The full story, part by part and in plain language: [HOW_IT_WORKS.md](HOW_IT_WORKS.md). The formulas, the code and the numbers: [TECHNICAL_GUIDE.md](TECHNICAL_GUIDE.md).**

Where each kind of work is, in the files:

- **Engine (`jogo\src\`)**: C on SGDK. It runs the game's own event script commands, so scenes, dialogue, chests and battles follow the game's logic, and draws them with the Genesis hardware.
- **Translators (`jogo\ferramentas\`)**: battle rules, menus and world map rules are translated from the game's own program into C, on your computer, during the build.
- **Converters (`jogo\ferramentas\`, `modo7\`)**: backgrounds, collision, characters, text, chests, enemies, techniques, songs and the rotating scenes, for every scene of the ROM and not only the ones someone prepared.
- **Judges (`jogo\testes\`)**: the same button presses on the SNES game and on ours, compared by program: image, tone, people, animation, camera, text, history, battle memory, menus and saved games. A scene is marked as ready only when all of them pass; the ones that do not are listed in [ROADMAP.md](ROADMAP.md).

The whole game is already ported, so there are no scenes left to add. If you find something different from the SNES and want to fix it, [CONTINUING.md](CONTINUING.md) shows how to find the cause, change it and compare the result with the original. [CONTRIBUTING.md](CONTRIBUTING.md) says how to send your fix.

## Working with an AI agent

This port was built with an AI coding agent (Claude Code) running on the author's PC, and the repository is set up for that: use an agent that can run commands on your machine, point it at [CONTINUING.md](CONTINUING.md) and give it one item of [ROADMAP.md](ROADMAP.md) at a time. A person still has to play the result: the judges measure differences, not taste.

## License

The source code is MIT-licensed. It does not cover the game, the ROM or anything generated from them. See [LICENSE](LICENSE).

## Credits

- [SGDK](https://github.com/Stephane-D/SGDK) by Stephane Dallongeville, including the XGM2 sound driver (MIT). `jogo/motor_som/` is a modified copy of that driver and `jogo/src/boot/` comes from SGDK's project template: see [THIRD_PARTY.md](THIRD_PARTY.md).
- The [libretro](https://www.libretro.com) cores [snes9x](https://github.com/libretro/snes9x) and [Genesis Plus GX](https://github.com/libretro/Genesis-Plus-GX), used headless by the converters and the checkers.
- [BlastEm](https://www.retrodev.com/blastem/) by Michael Pavone, for playing and testing.
- [ChronoRET](https://github.com/ThisIsAkill/ChronoRET) by ThisIsAkill (MIT): the commented disassembly of the original used as the map of the game's code. None of its text is in this repository.
- [NumPy](https://numpy.org) and [Pillow](https://python-pillow.org).
- Developed with [Claude Code](https://claude.com/claude-code).

---

Em português: a versão de SNES é perfeita e não precisava de outra. Isto nasceu da curiosidade de um fã de *Chrono Trigger* e de Mega Drive desde pequeno: "como seria o Chrono no Mega?". É um port nativo, o jogo inteiro, com o conversor, o motor e os conferidores que montam a ROM no seu PC a partir da sua própria cópia. O motor e as ferramentas não trazem nada do jogo. Para jogar, comece por [COMO_USAR.md](COMO_USAR.md). Para entender como cada coisa foi feita, em linguagem simples, leia [COMO_FUNCIONA.md](COMO_FUNCIONA.md).

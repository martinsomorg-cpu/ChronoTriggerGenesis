# How to use

Em português: [COMO_USAR.md](COMO_USAR.md).

Welcome! This guide takes you from zero to playing, one step at a time. You do not need to know how to program: most of it is dropping one file on another and waiting. If you are curious about what happens meanwhile, [HOW_IT_WORKS.md](HOW_IT_WORKS.md) tells the whole story.

You need a Windows 10 or 11 PC (64-bit), about 6 GB free, an internet connection for the first install, and **your own dump of *Chrono Trigger* for SNES, USA version** (4,194,304 bytes, SHA-1 `de5822f4f2f7a55acb8926d4c0eaa63d5d989312`). The tools bring nothing from the game: everything comes from your copy.

## 1. Get the files

Download **[ChronoTriggerGenesis.zip](https://github.com/martinsomorg-cpu/ChronoTriggerGenesis/releases/latest/download/ChronoTriggerGenesis.zip)**, the only file you need from this project, and extract it to a short path with no spaces or accents, for example `C:\ctg`. The compiler does not accept other paths.

Want to check the file first? The [page of the version](https://github.com/martinsomorg-cpu/ChronoTriggerGenesis/releases/latest) has its VirusTotal report and its hash, and shows how to compare it with the one on your PC.

## 2. Install everything

Install [Python 3.12 or newer, 64-bit](https://www.python.org/downloads/windows/) and tick **Add python.exe to PATH**. Then open a terminal in the folder and run:

```
.\install.cmd
```

It downloads the compiler (SGDK 2.11), Java if the PC has none, the two emulator cores and BlastEm, each into `ferramentas\`, and checks every file. Nothing is installed in Windows itself. If something is missing it says what, and running it again continues from there. `.\install.cmd --check` only looks.

## 3. Build the game

Drop the ROM file on `install.cmd`, or run:

```
.\install.cmd C:\path\to\your\rom.sfc
```

This checks the ROM (a copier header is removed; another version is refused with the reason), copies it to `jogo\dados_privados\rom.sfc` and builds. The first build took 60 to 90 minutes on the author's PC (Intel Core i7-14700KF, 20 cores, 64 GB of memory); a PC with fewer cores takes longer. The next ones redo only what changed. To build again later:

```
.\build.cmd
```

| | |
| --- | --- |
| The game | `jogo\out\rom.bin` (15 MB) |
| The same game for flash cartridges and BlastEm | `jogo\out\rom_everdrive.bin` |
| Messages of each step | `jogo\out\build\` |

If a step fails, the build stops there, shows the reason and the command that goes on from that step.

## 4. Play

`play.cmd` opens the game in BlastEm. Any emulator with bank switching works: Genesis Plus GX, or RetroArch with that core, take `rom.bin`. BlastEm and flash cartridges take `rom_everdrive.bin`.

**Sound in emulators.** The real Mega Drive has a filter on its sound output that softens the high notes. BlastEm imitates it. In RetroArch with Genesis Plus GX it is off by default: turn on *Core Options > Audio > Audio Filter > Low-Pass*, or a light high hiss stays over some songs.

Flash cartridges, by the numbers of the maker: the game is exactly 15 MB, which is the limit of the Mega EverDrive X7 and below the 16 MB of the Pro. It does not fit the X3, X5 and Core (7 MB). A player posted a photo of the title screen running on a Sega Nomad with the Pro. **We have no report of the whole game on a cartridge yet.**

**The game does not open in RetroArch?** Update the Genesis Plus GX core (*Online Updater > Update Installed Cores*). Old builds of it refuse games bigger than 10 MB, and this one has 15.

**Coming from another version?** Unpack this one into a new, empty folder. The build keeps converted scenes in `jogo\out`, and old ones would end up in your ROM. The same goes for you if you change `converter.py`, `fino.py` or `rom.py`: delete `jogo\out\grupo_*.pkl` first.

| 6-button pad | 3-button pad | Action |
| --- | --- | --- |
| A | A | Talk, confirm |
| B (hold) | B (hold) | Run; back in the menus |
| X | C | Menu |
| Y | Start + A | Swap the party |
| Mode | Start + B | Select: the time gauge and the map |
| Z, C | Start + Left, Start + Right | L and R |
| L + R together | Start + C | Run away from a battle |
| L + R together, then A | Start + C, then A | The password of the door in Arris Dome |
| Start | Start alone | Pause |
| Start + Mode + Z + C | A + B + C + Start | Restart the game |

**On the keyboard, in BlastEm** (you can change the keys in its menu, `Esc`):

| Key | Button | In the game |
| --- | --- | --- |
| Arrows | D-pad | Walk |
| A | A | Talk, confirm |
| S (hold) | B | Run; back in the menus |
| Q | X | Open the menu |
| W | Y | Swap the party |
| F | Mode | The time gauge and the map |
| E, D | Z, C | L and R; both together run away from a battle |
| Enter | Start | Pause |

To begin at any scene, for tests, hold C while turning on: Up and Down choose the line, Left and Right change the number, A and B jump 16, Start begins. B while turning on opens the list of songs and sounds.

The game saves on the cartridge memory, at the save points and on the world map, as in the original. BlastEm writes your save to the disk when you close its window, so close it by the X instead of ending the program.

## If something goes wrong

- **The message says which file is missing or wrong.** Run `.\install.cmd --check`.
- **A step of the build failed.** Read the last lines it showed, fix the cause and use the command it printed (`.\build.cmd --from N`).
- **You want to ask for help.** Double-click `report.cmd` and attach the ZIP it makes to the issue. It has the messages, the versions and the checks, without your user name, without the ROM and without anything from the game.
- **The game stops on a black screen that starts with an error name.** Take a picture of the screen, or a screenshot, and attach it to the issue. It says the version, which ROM it is, the scene, the point of the story and where the program was.
- **An antivirus blocks the compiler.** Allow the folder `ferramentas\SGDK-2.11`.

## What was tested, and what was not

Compared by program, in emulators: 501 scenes, 383 with no difference above the limits; the 118 others by kind (a scene can have more than one): drawing 60, scenery that should move 33, a character in another place or pose 33, color 6, text 4, sound 4, scene exit 4. Characters on screen equal in 4,210 of 4,336 checks. The music and effects that the scenes ask for are equal in 611 of 618 cases. These numbers are from version 1.0, and part of the comparison was repeated on 1.0.2 and on 1.0.3: in 1,828 places of the game, the scenery is as close to the SNES on 1.0.3 as it was on 1.0.2 (1,298 of them with at most 5% of it different, on both). The build was tested on the author's PC only. In the 1.0.1 test, the installer started from an empty folder and downloaded every tool. For 1.0.3, every step of the build was run in an empty folder, with the files of this page and the tools already downloaded (66 minutes); after the last changes to the engine, the steps they touch were run again there, and the ROM came out the same as the author's, byte for byte. The one part that was not run is the download of BlastEm 1.0.0.

Not tested by us: a real console, a flash cartridge, another PC, Linux or macOS, the whole story in one go. From a real console we have one photo of the title screen, posted by a player.

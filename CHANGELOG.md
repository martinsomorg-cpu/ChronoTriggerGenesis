# Changelog

The version is in `jogo/src/versao.h`. The game shows it on the scene chooser (hold C while turning on) and on the error screen.

## 1.0.2 (December 2026)

The first fixes that came from playing. To get them, build the game again in a new, empty folder.

- **The item you win in a battle has the right name.** A Hetake, the mushroom of Guardia Forest, gives a Tonic, but the message could say "Mirage Hand". The bag was always right, only the name was wrong: the original keeps this one name in another part of its memory, and the port was reading the place of the other battle names. The item taken with Charm uses the same message.
- **No more strange tone after a battle.** When somebody learned a tech, its sound was played with the instruments of the field instead of the ones of the battle, and it could go on, high and out of tune, over the music of the forest until you opened the menu. Now the battle uses its own version of these sounds, and a new song silences the sound before it, as measured on the SNES.
- **The Hetake has its drawing back.** The converter chose its palette by the average color, and the mushroom was left with three colors and no shadow. Now the converter also looks at how much of the drawing would be lost. In the whole game this changed five cases, each one checked beside the SNES.
- **No more small dark square in the battle window.** It was rare (2 of 560 battles): the console was interrupted between saying where to write and writing.
- **The game no longer depends on an exact amount of free memory to start.** Anyone who changed the code and added a few bytes of variables could get a black screen.
- **BlastEm 1.0.0 instead of 0.6.2.** The old one closed by itself in some battles. `install.cmd` gets the new one, and the guides now list the keys of the keyboard.

## 1.0.1 (December 2026)

The game is the same, byte for byte (that is why it still shows 1.0). Only the installer and the guides changed.

- `install.cmd` stopped with an error right after it opened the first tool, on every PC without the tools: the SGDK package brings a read-only folder, and the installer could not delete its temporary copy.
- New page [HOW_IT_WORKS.md](HOW_IT_WORKS.md) ([COMO_FUNCIONA.md](COMO_FUNCIONA.md) in Portuguese), and friendlier guides.

## 1.0 (December 2026)

**Building**
- One installer (`install.cmd`) and one build command (`build.cmd`), with fixed versions, a checksum for each download and messages that say what to do. No more manual captures: the build plays the original by itself, with no window, for the few things that are not in the ROM as data.
- `report.cmd` packs what an issue needs, without your name. `jogo\ferramentas\cobertura.py` prints the coverage of the whole game from the ROM. `check_repo.py` refuses game data, private data, broken links and broken Python.
- `testes/judge.py` runs every comparison with the SNES. `testes/try_scenes.py` converts, builds and judges any scenes in one command.

- The game says where it stopped: an error screen with version, ROM, scene and point of the story. Hold C while turning on to begin at any scene.

**Whole game instead of the prologue**
- Any scene of the ROM can be converted; the lists written by hand for the prologue are gone.
- Battle rules, enemy behavior, techniques, menus, shops, saving and the world maps are translated from the game's own program instead of being recorded or redrawn.
- The rotating scenes (race, tunnels, clock, flights) are drawn by the console from the game's data.
- Save files use the layout of the original. 48 saves made on the SNES were opened and saved again on both consoles: 47 came out identical, byte for byte (clock and random seed aside), and the other differs by one bit.
- New Game + was played on both consoles from the same save, from the menu to the first morning: same items, same party data.

**Fixed**
- Saving at a save point stored the wrong place in the room. The save screen now opens on the file you loaded, as on the SNES, and the menu remembers its cursors.
- The game stopped when the menu was closed in two scenes with the Epoch.
- Options that did nothing in battle: battle speed, message speed, type of gauge, help text and both cursor memories.
- The play time went back to zero after 18 hours and 12 minutes, and was saved wrong.
- Dark bands on the save screen when you saved right after loading a game.
- World map of 600 A.D.: square clouds, large black gaps, flat sea and flickering shadows (a few small black squares remain, see the roadmap).
- Battles: Crono without his sword, characters facing the wrong way, the Cyclone turning black behind the window, damage numbers out of time, no green numbers and no sound for healing, wrong sound for Frog's attack, and the missing fight against Gato at the Fair.
- Menus: dark squares behind the letters, and lists drawn over the frame.
- Text boxes with pieces of other graphics inside.
- Fog, light beams, colored light and blinking lights now follow the rules of the original. Fog leaves the screen during magic.
- Colors pulled to one side, moving patterns in still pictures, people cut or missing, entry flashes, camera limits, and speed in many scenes.

**Sound**
- New mixer: up to three recorded sounds at once, each with its own volume, together with the FM chip.
- The 82 songs and the 345 effects are converted by one rule, straight from the ROM.
- Measured inside the game against the SNES: of the 26 songs that the first release also had, 17 are closer now, 4 are the same and 5 are a little behind (6, 17, 33, 41 and 48).

**Console**
- 3-button pads, 50 Hz consoles with the clock of the game kept right, restart by the original button combination, and a second ROM file for flash carts.

**Known differences from the SNES:** see [ROADMAP.md](ROADMAP.md).

## 0.1 (December 2026)

First public version: the prologue, from power-on to the return to the Fair.

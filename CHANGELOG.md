# Changelog

The version is in `jogo/src/versao.h`. The game shows it on the scene chooser (hold C while turning on) and on the error screen.

## 1.0.5 (December 2026)

**The names of the places are back on the world map.** On the SNES, when Crono stands at an entrance, the name of the place appears above him: "Crono's house", "Guardia Forest", "Zenan Bridge". Here nothing appeared, since version 1.0.

- **What it was.** The rules of the map are translated from the game's own program, and the parts that draw are cut out, because the Mega Drive draws in its own way. One of these cuts was in the wrong place, and took with it the part that writes the name, one letter at a time. Now that part is translated too.
- **A second mistake, hidden behind the first.** "Guardia Forest" came out as "Guardia Fores". The program that writes the letters thought that there was no more room, and there was. The names were also two dots too high. Both are right now.
- **How we checked.** A robot stood at 201 entrances, in seven maps, and the right name appeared at all of them. It could not step on 12 others. We compared the width of 35 names with the SNES, and 34 are equal. The other one differs by one dot, because the saved game that we used on the SNES says "Krono".
- **A scrambled map that you probably never saw.** If the game went to the world map while a dialogue box was open, the whole map came out scrambled. Only our test robot managed to do it, but it is fixed.

**Crono's legs keep up with him in the crowd.** In the Fair, near many people, he still seemed to slide, even when walking.

- **What it was.** Every step needs a new drawing of Crono, and it has to be sent to the video chip. Only a few drawings fit in each picture, so the people on screen took turns, and Crono waited in the same line as everybody else. His body moved on time, but his legs stayed in the old position. We measured it: he could wait up to 37 pictures, more than half a second.
- **What changed.** Crono, and the two who follow him, now go first. In the same test, no wait was longer than 5 pictures. The other people gained too: a rule that made them wait made no sense in crowded places, and without it their average wait went from 10 pictures to 7.
- **The cost.** Running around the Fair, the game now loses about 33 of every 660 pictures. It was 29 before.

**The sound was looked at again, from the opening to the last song.** The camera flies over the sea to the Fair, before Crono's bedroom. In that scene you could hear a metallic whistle under the waves, a bell full of hiss, and fireworks that went "click". Each one led us to a mistake that was much bigger than the opening.

- **The metallic whistle.** We copied the wind and the sea of the SNES in the wrong way. The original has four very short recordings for them, a few thousandths of a second each. When the chip of the SNES repeats a recording, it does not go back to the exact beginning: it goes on from where it is, and in these four each turn comes out different. That is what turns them into wind. We repeated one single turn, and a piece that short, repeated without a change, is a whistle. It had been like that since version 1.0, in 16 songs and 76 sound effects. All of them were made again.
- **The bell.** It was a recording in 8 bits, and as the bell faded only the hiss was left. The notes of a bell are not like those of a flute or a piano, and our program for finding instruments did not know that. Now nothing in it is recorded: it is made only by the synthesizer, with 24 pure tones, on almost the same frequencies as the original, and it fades like the original. A faint buzz stays at the end of each ring: it comes from the chip of the first Mega Drive models.
- **The first ring that got louder.** The new bell showed another mistake: its first ring grew when it should fade. The sound driver that we use, from the SGDK library, turned the music down in the wrong way, and some notes never faded while the volume was low. It could happen in any song playing below full volume. We changed one instruction. In 16 songs that we measured, half of the volume now lowers the sound by 6.3 decibels on average, and the right number is 6.
- **More instruments closer to the original.** With what we learned from the bell, we looked for all the instruments again. Fourteen of them have new recipes, and each song was made in several ways, to keep the closest one.
- **The beat that was missing.** In 35 songs, one or more notes fall exactly at the point where the song repeats. In most of them it is a drum or another recorded sound, and in eight it is also a note of the synthesizer. They played the first time, and never again. Now they play every time.
- **The top of the sea.** The waves of the SNES are pure noise. The noise voice of the Mega Drive has too many low sounds, up to 18 decibels more, and that was the "radio" noise. Our recordings, on the other hand, have nothing above 6,600 Hz, and that sounded muffled. Now they work together: the recording makes the body of the wave, and the noise voice, very quiet, only the top.
- **The fireworks.** The SNES game has two sets of sound effects, one for battles and one for the rest. Our recorded opening asked for the right number in the wrong set, so you heard a battle sound. The right one is a deep boom that uses an instrument of the song that is playing, and it was not even in the cartridge.
  Now it is the right boom, a little quieter than on the SNES, because of the limit of the 8-bit sound of the Mega Drive.
- **Nine sounds that were missing.** The fireworks made us look for other effects that the game asks for and that the cartridge did not have. There were nine: eight on the world maps and one in the menus. The game asked, and nothing played. Now all of them are there, and the build stops if one is ever missing again.
- **How we checked.** A new program plays the 82 songs in the finished game and compares each one with the SNES. It has separate marks for "it whistles where the SNES blows" and "it hisses where the SNES sings", because an average hides both. On average, the difference to the SNES went from 5.76 to 5.50 (zero would be the same sound). That is a small step for the whole. It is a big one for some songs: 17 are clearly closer, and the best two went from 9.6 to 5.0 and from 10.9 to 7.3. Eight got a little worse.
- **What is still a limit.** Drums, voices and some effects are still recordings in 8 bits at 13,300 samples per second, the same as in many games of the Mega Drive. They cannot be as clean as on the SNES. And four songs are still far from the original: they are in the [roadmap](ROADMAP.md).

**Songs that should come in slowly now do.** In many scenes the game lowers the music, starts the next song in silence, and then raises the volume. Here every new song jumped straight to full volume, so these entrances were lost.

- **What changed.** We asked the sound program of the SNES itself: a new song never changes the volume, and it is the arrival in a scene that brings it back to full. Now ours works in the same way.
- **How we checked.** We visited 499 scenes with the old and the new version. No song went silent because of the change, and the six scenes where the volume is now lower are scenes where the game asks for it.

We tested it in two emulators, Genesis Plus GX and BlastEm. We did not test it on a real console, and we did not play the whole story again.

## 1.0.4 (December 2026)

**The game answers your buttons sooner.** Somebody who played v0.1 on video noticed a small delay between pressing a direction and seeing Crono walk, in his bedroom. We measured it beside the SNES, picture by picture, and there was one: on version 1.0.3 the movement appeared one TV picture later than on the SNES, 1/60 of a second.

- **What it was.** In heavy places, the engine starts the next picture while the finished one still waits to be shown. That keeps the game smooth, but it reads the buttons earlier, and so you see the answer one picture later. Light places do not need it, and the engine should turn it off there. It almost never did: when it counted how much work a picture takes, it also counted the time spent waiting for the TV, so every place looked heavy.
- **What changed.** The waiting is no longer counted. In Crono's bedroom, in all 96 measurements, the picture now answers at the same moment as on the SNES. We looked at 464 scenes: on 1.0.3 this mode stayed on all the time in 405 of them, and now in 74.
- **Where the delay stays.** In the heaviest places, such as the entrance of the Fair, that one picture is still there on purpose: without it, the game would stutter.
- **The Fair is as smooth as before.** We ran around it 48 times on each version, and both lose about 29 of every 660 pictures. (The 20 that we gave for 1.0.3, below, came from only a few runs. With 48, the average is 29.) In 1,125 places of the game, the result was also practically the same.
- **The stairs of the Fair.** The same person found that Crono climbs them too fast. We measured three of them beside the SNES, walking and running: he takes the same time there, with a difference of two pictures at most.

We tested it in two emulators, Genesis Plus GX and BlastEm. We did not test it on a real console, and we did not play the whole story again.

## 1.0.3 (December 2026)

**First of all, I am sorry.** Versions 1.0, 1.0.1 and 1.0.2 were slower than they should have been, and I published them saying that everything was ready. You could see it in the first minutes: the Millennial Fair dragged, and Crono slid instead of running. My tests entered each scene and compared the pictures with the SNES, but none of them came in through the entrance and ran around, as anybody would. Now they do. If you built one of those versions, please build this one, in a new, empty folder.

- **The Fair is smooth.** Coming in through the entrance and running around, as a player does, version 1.0.2 lost about 134 of every 660 pictures, one in five. This one loses about 20, one in thirty. Three things did it. The strips of map that come in at the edges of the screen are prepared a little before you need them. The console no longer sits waiting for the TV: while a finished picture waits for its turn, the next one is already being made. And when there are too many people to draw all of them again in time, the game draws one picture in full and, in the next one or two, only *moves* what is already there: the scenery, Crono and his friends. The movement stays smooth, and only the change of pose waits a moment.
- **Crono runs instead of sliding.** When the game got late, it walked three steps at once to catch up, and that was the slide: two dots in one picture, eight in the next. Now it catches up one step at a time.
- **The bottom edge of the picture is quiet.** Now and then, one extra line of the scenery flashed in the black strip below the picture. It is almost gone.
- **It is for the whole game, not only for the Fair.** We measured about 5,000 places and moments of the story, in all the scenes where you walk: standing, walking and running. The ones that lost more than one picture in five went from 131 to 3, and those that lost more than one in twenty went from 419 to 143. The heaviest jobs were also rewritten, some of them in the processor's own language: the people on screen, the scenery that passes in front of them, blinking lights, light beams and the credits.
- **The text of the Battle Mode screen changes on time.** When you moved between Active and Wait, the text below took a moment to follow. Now it starts to change right away and finishes close to the time of the SNES. We compared this screen with the original, choice by choice, and it is equal.
- **The screen where the story asks you to change the party is complete.** Only two characters appeared there, standing still, and one of them could look dark for no reason. The blue waves behind the windows were using all the time that the console has to send drawings to the screen, so the characters never got their turn. Now they go first, and everybody is there, moving, as on the SNES.
- **The Techs screen shows the right MP.** For the techs done by two or three characters, "MP Used" showed wrong numbers. And each of the five rocks now turns on its tech only for the right trio: opening and closing the menu used to turn it on for any party. Both came from the same place: in a few spots, our translation of the original menu program was reading the wrong part of the memory. Now the build stops if that ever happens again.
- **The build makes everything by itself.** Some packed graphics came ready inside the project. Now a small program packs them on your PC, from your ROM, like all the rest.
- **For those who change the code:** two new judges. One runs through the scenes and checks that no strip of the map is missing at the edges of the screen; the other checks that the program never runs out of its working memory.

What is still slow, scene by scene, is in the [roadmap](ROADMAP.md). During an attack, a battle shows about 30 pictures per second.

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
- The 82 songs and the 346 effects are converted by one rule, straight from the ROM.
- Measured inside the game against the SNES: of the 26 songs that the first release also had, 17 are closer now, 4 are the same and 5 are a little behind (6, 17, 33, 41 and 48).

**Console**
- 3-button pads, 50 Hz consoles with the clock of the game kept right, restart by the original button combination, and a second ROM file for flash carts.

**Known differences from the SNES:** see [ROADMAP.md](ROADMAP.md).

## 0.1 (December 2026)

First public version: the prologue, from power-on to the return to the Fair.

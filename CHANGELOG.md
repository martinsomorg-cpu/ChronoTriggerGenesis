# Changelog

The version is in `jogo/src/versao.h`. The game shows it on the scene chooser (hold C while turning on) and on the error screen.

## 1.0.7 (December 2026)

**The Reset button works.** If you pressed Reset in the middle of the game, it came back broken: the title in the wrong colors, the list of saved games scrambled. A player told us on Reddit, and it was true. It had been like this since the first version.

- **What it was.** The Reset button of the Mega Drive does not turn the console off. The memory stays as it was, and it is the game that has to clean it. Ours did not: the library that we use cleans the memory only when the console is turned on. So the new game started with pieces of the old one.
- **What changed.** Reset now goes through the same door as turning the console on, and everything starts from zero. Your saved games stay where they are.
- **How we checked.** A new test presses Reset in 40 moments: in the demo, in battles, with the menu open, on the world map, in the Mode 7 scenes, in the middle of a change of scene, and right after saving. Then it compares the picture and the sound of the next 20 seconds with a game that has just been turned on. They are the same in all of them. In version 1.0.6, 36 of the 40 were wrong.

Nothing else changed: the two versions differ in 5 bytes, and two of them are the version number.

### The technical side of 1.0.7

| What | Why it broke | How it was fixed | Where | Measured |
| --- | --- | --- | --- | --- |
| Reset in the middle of the game | On a warm reset, the start code of SGDK jumps to `_reset_entry`, which starts the drivers again and calls `main`, but does not clear the variables. The game expects them at zero | The warm reset jumps to `_start_entry`, which clears the 64 KB and copies the initial values, as on power on. The code is in the first 1 MB, which never changes bank, so it does not matter which banks were in use | `src/boot/sega.s` (`SkipInit`) | `testes/reinicio.py`: 40 of 40 moments in Genesis Plus GX (4 of 40 in 1.0.6). In BlastEm, with its own reset key: on the title, in a scene and in a battle |

## 1.0.6 (December 2026)

Most of this version came from people who watched the video or played the game and wrote to us. Each report was checked beside the SNES game before anything was changed. The technical details are in the table at the end.

**The music of the demo does not stop any more.** If you leave the title screen alone, the game plays by itself, and the main theme should go from beginning to end. Here it stopped in the middle and started again. The demo asks for song number 255, which does not exist. The SNES ignores it, and our game understood it as "stop". Now it ignores it too.

**The black bar at the bottom does not flicker.** Two things made it blink during battles. Sometimes one line of the scenery appeared inside the bar, for one picture. And when a heavy spell sent too many drawings to the video chip, a whole picture came out wrong. We looked at 9,810 pictures of the demo, one by one, and found neither of them. The bar itself is still there: it is the time that the console needs to receive new drawings.

**In battle, everybody waits for the attack.** On the SNES, while someone attacks, the characters and enemies that are not part of it stand still. Here they kept moving. Now they stop too. The rules of the battle are the ones of the original, so it is not easier or harder than before.

**The text of the battle is in its place.** The text at the bottom was two dots too high, and the numbers of HP, MP and items used letters that were too wide. Now both are as on the SNES.

**The window style that you choose is used everywhere.** The menu has eight styles of window, and until now the choice changed only the menus. Now the dialogue boxes and the windows of the battle change too.

**The flowers in the mountains have green leaves again.** They had taken the color of the grass around them.

**The End of Time looks like a stone place again.** Outside the light of the lamp post, the floor had blue and green dots, brighter than on the SNES. The bricks of the bridge had almost disappeared, and the door had lost its brown. Three shades of stone had become one, because the Mega Drive has very few dark colors. Now the dark floor is dark, and you can see the bricks and the round stones under the light. Two more scenes had the same problem and were fixed too: the night party of Ayla's village, where parts of the ground were black blocks, and a dark forest, where the ground was full of gray dots. They are closer to the SNES now, but not equal: the sea of the End of Time is bluer, the edge of the light is less soft, and the ground of the party is still grayer than it should be.

### The technical side of 1.0.6

| What | Why it broke | How it was fixed | Where | Measured |
| --- | --- | --- | --- | --- |
| Demo music stops | Command `EA FF` in a script. The original ignores songs from 83 on; ours read 255 as silence | `toca_musica` returns when the number is 255 | `src/som.c` | The song plays from start to end in two loops of the demo |
| A line of scenery in the bar | The screen split that closes the picture ran one line late in heavy battles | More room before the last split | `src/tela.c` | 30 pictures before, 0 now, in 9,810 |
| A whole picture without its splits | The copy to video memory was timed before knowing everything that was still waiting, and ran into the visible picture | In battle, the rules run first, and the start of the copy is chosen by the real amount left. If a copy still arrives late, the first split measures the delay and takes it out of the next ones, so the end of the picture stays in its line | `src/tela.c` (`corte_linha`, `fecha_quadro`) | 3 pictures before, 0 now. With the copy forced to be late, the bar blinks without the correction and does not with it. The heaviest battle of the demo is about 1% longer, the others are the same |
| Enemies move during attacks | The animation of the scene did not look at the state of the battle | It stops while an action is running | `src/batalha.c` (`luta_para`), `src/objetos.c` | 9 attacks beside the SNES |
| Battle text | Text drawn at line 188 instead of 190; digits taken from the dialogue font | Right line; the small digits of the battle font (`73` to `7C`) | `src/batalha.c`, `ferramentas/batalha.py` | The item list is equal, dot by dot |
| Window style | Only the default style was in the cartridge for boxes and battles | A new tool makes the eight styles from the ROM. The tiles stay in the bank of the battle rules, and only the colors in the fixed part. What repeats is stored once, because the game has to stay in 15 MB, the limit of the Mega EverDrive X7 | `ferramentas/janelas.py`, `src/tela.c`, `src/batalha.c` | Dialogue in styles 1, 3, 5 and 7 and battle in 5 and 7, beside the SNES |
| Green of the flowers | No palette of these scenes had it | One color was twice in a palette. The second one is now the green, and the flowers use both layers: the old drawing behind, and only the green dots in front | `ferramentas/fino.py` (`folhas`) | Scenes 142, 143 and 144. It did not fit in 205 |
| Dark scenes | Each color of the SNES went to the nearest color of the Mega Drive, one by one. In the dark, three shades of stone became the same one, and almost black became gray | The colors of the two scenery palettes, the palette of each tile, and what each SNES color becomes are now chosen together, and two shades that touch on the SNES must stay different. Where it helps, two colors of similar brightness are mixed dot by dot. In the party, many dark tiles had become a single black one: each has its own drawing again, and the room came from joining tiles that look almost the same | `ferramentas/tons.py` (`tons`, `chao`) | End of Time (84, 379, 464 and 465), the forest (474) and the party (280), beside the SNES. In the dark floor, the average red, green and blue was 10, 17, 15 and is now 3, 3, 2; on the SNES it is 5, 10, 8. They still fit in the video memory. Walking beside the lamp post for 360 pictures, 6 times, the game loses about 10 of them; before, about 9 |

## 1.0.5 (December 2026)

What you will notice comes first, in plain words. After it, "The technical side of 1.0.5" says what broke, why, how it was fixed and in which file.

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
- **How we checked.** A new program plays the 82 songs in the finished game and compares each one with the SNES. It has separate marks for "it whistles where the SNES blows" and "it hisses where the SNES sings", because an average hides both. On average, the difference to the SNES went from 5.80 to 5.50 (zero would be the same sound). That is a small step for the whole. It is a big one for some songs: 18 are closer, and the best two went from 9.6 to 5.0 and from 10.9 to 7.3. Ten got a little worse.
- **What is still a limit.** Drums, voices and some effects are still recordings in 8 bits at 13,300 samples per second, the same as in many games of the Mega Drive. They cannot be as clean as on the SNES. And four songs are still far from the original: they are in the [roadmap](ROADMAP.md).

**Songs that should come in slowly now do.** In many scenes the game lowers the music, starts the next song in silence, and then raises the volume. Here every new song jumped straight to full volume, so these entrances were lost.

- **What changed.** We asked the sound program of the SNES itself: a new song never changes the volume, and it is the arrival in a scene that brings it back to full. Now ours works in the same way.
- **How we checked.** We visited 499 scenes with the old and the new version. No song went silent because of the change, and the six scenes where the volume is now lower are scenes where the game asks for it.

We tested it in two emulators, Genesis Plus GX and BlastEm. We did not test it on a real console, and we did not play the whole story again.

### The technical side of 1.0.5

The same changes, for those who want to know exactly what broke, why, how it was fixed and where. Song, sample and effect numbers are the ones of the original.

**World map**

| What | Why it broke | How it was fixed | Where | Measured |
| --- | --- | --- | --- | --- |
| No names at the entrances | The map program is translated from the 65816 code, with a list of routines to cut. `C2:5699` was on the list, pointing to an empty function. It is state 2 of the task at `C2:5628`: it writes the letters and moves on to state 3, so the task never got there | Entry removed; the routine is translated like the others | `mapas/cortes.json` | 201 entrances right, 0 wrong, 12 not reached |
| "Guardia Fores" | The writer reserved three columns of 8 dots for each letter, and gave up on any that began after dot 80 | It now adds the real width of the letter | `src/fala.c`, `escreve_solta` | 34 of 35 widths equal |
| Names too high | Sprite placed at `y - 48` | `y - 46`, lines 68 to 75, as on the SNES | `src/mundo.c` | |
| Scrambled map | The dialogue box changes the background and window addresses in the middle of the picture. If it was turned off at that moment, they stayed changed | They are put back when the box is turned off | `src/tela.c`, `liga_cortes` | |

**Crono in the crowd**

- **Why.** `desenha_objetos` shared the drawings sent to the video chip in turns, with a limit per picture, and the leader waited like everybody else. Another rule made a character wait for the TV beam to pass him, and in a crowded scene, where each drawing already takes more than one TV picture, that only added delay.
- **How.** The leader and the two followers go first, and the others take turns with what is left. In crowded scenes nobody waits for the beam.
- **Where.** `src/objetos.c`.
- **Measured.** Longest wait of Crono: 37 pictures before, 3 to 5 now, depending on the run. Average wait of the others who walk: 10.1 before, 7.1 now. The cost in the Fair is almost 4 pictures more lost in every 660. In 595 other places, walking lost 810 of 136,543 pictures, against 777.

**Sound: the recordings of the SNES**

- **The loop of a sample.** SNES samples are packed in blocks (BRR), and each block is unpacked from the last two values of the previous one. At the loop, the chip keeps these two values from the *end* of the sample. We unpacked the loop once and repeated the result. For most samples it is the same. For 104, 106, 107 and 108, which are wind and water, each turn is different, and our copy of 2 to 7 thousandths of a second became a steady tone. In the opening it was at 4,842 Hz, up to 26 dB above the SNES. Now we go on unpacking until the result really repeats, or for 12 seconds. Songs: 5, 17, 25, 26, 33, 34, 40, 50, 53, 58, 67, 71, 74, 75, 76 and 82. Where: `ferramentas/amostras.py`, `som/dsp.py`, `som/amostra16.py`.
- **The instruments.** The search assumed that the tones of an instrument are 1, 2, 3... times the note. `som/senos.py` does not assume it: it starts from the old recipe and from four pure waves, changes them little by little, and keeps what sounds closest. It replaced the recipes of samples 2, 4, 8, 9, 31, 32, 33, 36, 38, 39, 40, 52, 58 and 116.
- **The bell (song 18, sample 39).** `som/aditiva.py` measures the six strongest tones of each of its four notes and gives each one an oscillator of the chip. The converter of the first Mega Drive models adds a fixed step to quiet sounds, up to 9 dB in the tail of the bell, so the program asks for that much less.
- **The sea (songs 17 and 75).** The SNES sends out its whole 15-bit noise register, which has almost no low sounds. The Mega Drive sends one bit, which has all of them. The waves are now recordings at 13,300 samples per second, and the noise voice, at its fastest setting, only fills the part above 6,600 Hz. Where: `MAR` and `BRISA`, in `som/toca_md.py`.

**Sound: the engine**

- **Notes lost at the loop point.** A recorded sound leaves one picture early, to arrive on time. If it was exactly on the first picture of the loop, it ended up outside it. Rounding did the same to notes that begin a fraction of a picture before that point. Recorded sounds were lost in 33 songs (4, 8 to 12, 14, 21 to 24, 27, 31, 35, 39 to 42, 44, 49, 51, 52, 54, 56, 57, 65, 66, 68 to 70, 73, 78 and 81), and notes of the synthesizer in 8 (7, 8, 29, 35, 42, 54, 57 and 66). Songs 3, 6, 19 and 77 had the opposite: a note played twice. Each repetition was also one picture, or 17 ms, too long. Where: `emenda` and `xgm`, in `som/toca_md.py`. In ten songs, we compared the second pass with the first, in the finished game, and they are the same.
- **Volume of the synthesizer.** XGM2, the sound driver of SGDK 2.11, adds the attenuation to the total level (TL) of each oscillator, which is right, and also to the sustain level (SL), which does not depend on the volume in the chip. An instrument with `D1R = 0` and `SL = 0` never began to fall while the music was low. One instruction changed (`ADD` to `CP`, same size and same time). In 16 songs, volumes 128, 64 and 32 of 255 should lower the sound by 6, 12 and 18 dB. It was 5.1, 12.5 and 17.1, and in the bell half of the volume was 2.7 dB *louder*. Now it is 6.3, 13.3 and 17.4. Where: `ferramentas/motor_som.py`.
- **Volume when the song changes.** The order `EA` of the scripts starts a song and does not touch the volume. The full volume comes back when a scene begins (`C0:1B5F`). We did it in every `EA`. Where: `toca_musica_roteiro` and `volume_da_cena`, in `src/som.c`.
- **A recording that went on under the next song.** Stopping the music did not stop recorded channel 3, because sound effects use it too. Now it stops, unless an effect is playing. Where: `cala_gravado`, in `src/som.c`.

**Sound effects**

- **The fireworks.** The flight asked for effect 256 + 69, and 256 means "the battle set". The right one is 69, with instrument 32 of song 17. Where: `ferramentas/cenas_fita.py` and `som/musica_do_efeito.json`.
- **The nine that were missing.** 70, 76, 212, 213, 229, 230, 231 and 232, asked for by the scripts of the world maps, and 138, by a menu. The list of effects in use came only from the scripts of the scenes. Now it reads the maps too, and `som_banco.py` stops the build if an effect is missing.

**The judge of the songs**

`testes/juiz_ouvido.py` plays each of the 82 songs for 20 seconds, in the finished game and in the original sound program, and compares them in bands of a third of an octave, every 10 ms. It gives separate marks for tones that the SNES does not have and for hiss that it does not have.

| Average of 82 songs (lower is closer) | 1.0.4 | 1.0.5 |
| --- | --- | --- |
| General mark | 5.80 | 5.50 |
| Loudness in each band, in dB | 4.11 | 3.91 |
| Extra tones (whistles) | 1.95 | 1.77 |
| Extra hiss | 1.41 | 1.40 |

18 songs got closer by 0.15 or more: 5, 7, 16, 17, 18, 33, 34, 37, 46, 58, 62, 63, 67, 74, 75, 76, 77 and 81. Ten got worse, by 0.6 at most: 1, 9, 20, 32, 38, 40, 42, 50, 55 and 71.

**What was tested.** All the sound made from scratch comes out identical, file by file. In the finished game: from the title to the Fair by the buttons, 96 presses in Crono's bedroom (the picture answers in two pictures, as in 1.0.4), the names on the map, the music and the volume in 499 scenes, the working memory, and BlastEm. The game is still 15 MB, with 55 KB free.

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

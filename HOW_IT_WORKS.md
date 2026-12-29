# How it works

Em português: [COMO_FUNCIONA.md](COMO_FUNCIONA.md).

Hi, and welcome! This page tells how a Super Nintendo game ended up running on a Mega Drive (the Sega Genesis, in North America): the idea, the tricks, and what we did for each part, from the music to the bike race.

You do not need to be a programmer to read it. When a technical word shows up, it is explained right there or in the [small dictionary](#small-dictionary) at the end. If you *are* a programmer, each part ends with the files where the work is done, and the **[technical guide](TECHNICAL_GUIDE.md)** has the formulas, the code and the numbers, with enough detail to do the same in your own project.

**On this page**

1. [The idea in one minute](#1-the-idea-in-one-minute)
2. [Two very different consoles](#2-two-very-different-consoles)
3. [Why it does not fit in a normal 4 MB cartridge](#3-why-it-does-not-fit-in-a-normal-4-mb-cartridge)
4. [How the whole game was squeezed into 15 MB](#4-how-the-whole-game-was-squeezed-into-15-mb)
5. [Maps and scenery](#5-maps-and-scenery)
6. [Colors](#6-colors)
7. [Fog, light, snow and other visual effects](#7-fog-light-snow-and-other-visual-effects)
8. [Moving scenery](#8-moving-scenery)
9. [Characters and their animation](#9-characters-and-their-animation)
10. [The story: scripts and texts](#10-the-story-scripts-and-texts)
11. [Battles](#11-battles)
12. [World maps and time travel](#12-world-maps-and-time-travel)
13. [Mode 7: the bike race, the clock, the tunnels](#13-mode-7-the-bike-race-the-clock-the-tunnels)
14. [Music](#14-music)
15. [Sound effects](#15-sound-effects)
16. [Menus, shops and saved games](#16-menus-shops-and-saved-games)
17. [Does it run on a real Mega Drive?](#17-does-it-run-on-a-real-mega-drive)
18. [How we know it is close to the original](#18-how-we-know-it-is-close-to-the-original)
19. [What happens when you press "build"](#19-what-happens-when-you-press-build)
20. [I want to change something. Where do I start?](#20-i-want-to-change-something-where-do-i-start)
21. [Questions you may have](#21-questions-you-may-have)
22. [Opening doors: what this teaches for other ports](#22-opening-doors-what-this-teaches-for-other-ports)
23. [Small dictionary](#small-dictionary)

---

## 1. The idea in one minute

There are three usual ways to bring a game to another console:

- **Emulate it.** The new machine pretends to be the old one. A Mega Drive is far too slow to pretend to be a SNES.
- **Remake it.** Somebody plays the original, takes notes and builds everything again by hand. It takes years, and the result is what that person remembers of the game.
- **Translate it.** This is what we do.

*Translate* means that nobody decides here how strong an enemy is, how long Crono waits before he speaks, or which note comes next in a song. All of that is already written in the game. Our programs **read it from your own ROM** and rewrite it in the language of the Mega Drive.

There are three kinds of work, and each part of this page is one of them, or a mix:

| What | How it gets to the Mega Drive |
| --- | --- |
| **The rules** (battle, enemies, menus, shops, world map, bike race) | A program reads the machine code of the SNES game and writes the same instructions for the Mega Drive processor. |
| **The content** (maps, drawings, colors, scripts, texts, songs) | Converters turn each thing into a format that the Mega Drive can show or play. |
| **The machine** (putting the picture on the TV, making the sound) | Written from zero for the Mega Drive. The two consoles have nothing in common here, so there is nothing to translate. |

That is also why there is nothing from the game in the source code. What you find there is the *translator*. The game comes from your ROM, on your computer.

## 2. Two very different consoles

They were rivals in the same shops, but inside they are opposites. The SNES has a slower processor surrounded by special chips that do beautiful things on their own. The Mega Drive has a faster processor and simpler chips around it.

| | SNES | Mega Drive |
| --- | --- | --- |
| Colors on the screen | up to 256, out of 32,768 | 64 (4 palettes of 16), out of 512 |
| Pictures on top of each other | 3 in most scenes of this game | 2 |
| Transparency | made by the video chip | does not exist |
| Rotating and stretching a picture (Mode 7) | made by the video chip | does not exist |
| Sprites (the moving figures) at this screen width | 128 | 64 |
| Sound | 8 voices that play recorded instruments, with echo | 6 synthesizer voices (FM), 3 simple tones and noise; one of the FM voices can play recordings instead. No echo |

So for each thing that the SNES chips do alone, we had two choices: do it with the Mega Drive processor while you play, or prepare it on your PC during the build. Most of this page is about those choices.

## 3. Why it does not fit in a normal 4 MB cartridge

It is a fair question: *"the SNES game has 4 MB. Why does yours have 15?"*

**First, the SNES cartridge is packed very tightly.** It stores things small and *assembles* them while you play: the video chip mixes the layers, adds the light, turns the picture. The Mega Drive has no chip for that. Some of those results have to be stored already done, and that takes room.

**Second, the sound alone passes 4 MB.** The SNES plays small recordings of instruments at any pitch, with echo, in a separate chip. For the Mega Drive we store the music as orders for its synthesizer, plus the recordings of drums and voices, plus the 356 sound effects. That is about 4.6 MB before the first drawing.

This is roughly where the 15 MB go:

| What | About |
| --- | --- |
| Scenery, characters, scripts, texts, battles, menus and the program itself | 7.5 MB |
| Music | 3.2 MB |
| Mode 7 scenes (bike race, clock, endings) | 1.8 MB |
| Sound effects | 1.4 MB |
| World maps | 0.6 MB |
| Other small parts and gaps | 0.5 MB |

**And here is the real problem: the Mega Drive processor only sees 4 MB of a cartridge.** It is not a matter of buying a bigger memory chip. The console has no addresses for the rest, like a street whose numbers end at 4,000.

### The way out: switching banks

Imagine a desk where only 8 folders fit, and a cabinet with 30 folders. You cannot open all 30 at once, but you can put one back and take another so fast that nobody notices.

That is **bank switching**:

- The game is split into **30 banks** of 512 KB (the folders in the cabinet). 30 × 512 KB = exactly 15 MB.
- The console sees **8 windows** of 512 KB (the places on the desk). 8 × 512 KB = the 4 MB it can see.
- A small circuit *in the cartridge* listens to the game. When the game writes a number to a special address, the circuit shows another bank in that window.

This is not our invention, and it is not a hack of the console. It was done in the shops of the time: [*Super Street Fighter II*](https://en.wikipedia.org/wiki/Super_Street_Fighter_II) came out on the Mega Drive with 5 MB and used [this same technique](https://en.wikipedia.org/wiki/Bank_switching).

This is how the port uses the 8 windows:

| Window | What stays there |
| --- | --- |
| 1 and 2 | The program, the heroes, the letters. Always there, never switched |
| 3, 4, 5 and 6 | The scene you are in. They change while the screen is black, between one room and the next. In battle, one of them also lends its place to the battle rules for an instant |
| 7 | The song that is playing. The sound processor reads it all the time |
| 8 | The sound effect that is playing. It changes at the moment the effect starts |

A converter works like a Tetris player: it decides which scenes, songs and effects share a bank, so that nothing a scene needs is ever outside the desk, and almost no space is wasted.

**In the files:** `jogo/ferramentas/cartucho.py` (arranges the cartridge), `jogo/src/bancos.c` (switches the windows).

## 4. How the whole game was squeezed into 15 MB

The first version of this project (v0.1) used 15.6 MB just for the prologue. The first estimate for the whole game passed 21 MB. This is what made it fit:

- **Store the drawing once, not the result.** Many rooms use the same drawing with another light or another set of colors. Now the cartridge keeps the drawing and a small *recipe*: "take this, add this light, use these colors". The console follows the recipe while it loads the room.
- **Maps in pieces.** A map is a list of small blocks that repeat, as on the SNES, and not one big picture.
- **One sound collection for the whole game.** Before, each song brought its own drums and instruments. Now all the songs share the same ones.
- **Recordings in half the space.** Each byte of a recording holds two steps of the sound wave instead of one.
- **Texts in half the space.** The most common letters use fewer bits, and which letters are common depends on the letter before (after a "q" there is almost always a "u").
- **Calculate instead of recording.** In v0.1 the time tunnel was a prepared animation of 609 KB. Now the console draws it live, with about 12 KB, and it is smoother.

## 5. Maps and scenery

**On the SNES** a scene is made of up to three pictures, one over the other: usually the floor and walls, the things that go in front of you (roofs, treetops), and a third one with fog, light or shadow.

**Here** there are only two pictures. The converter takes the three layers of each of the 512 scenes and works out what you would see at each dot. The third layer, when it is a light or a shadow that stands still, is mixed into the colors of the other two. What comes out is two pictures, cut into tiles of 8 × 8 dots, which is how the Mega Drive draws.

Three things come straight from the original and are not redrawn:

- **where you can walk**, and what stops you;
- **who goes behind what**: a character passes behind a column or under a bridge as in the original;
- **the camera**: the rules of how it follows you were read from the program of the game.

Video memory is the hard limit: 64 KB for everything on screen. In big maps, the engine prepares each new row and column of the scene a little before you see it, so that running does not make the game stumble. In a few very crowded scenes there are more different tiles than fit, and similar ones are used in their place. Those scenes are listed in the [roadmap](ROADMAP.md).

**In the files:** `jogo/ferramentas/rom.py` (reads the ROM), `jogo/ferramentas/cena_grande.py` and `jogo/ferramentas/converter.py` (convert the scenes), `jogo/src/rola.c` (camera and scrolling).

## 6. Colors

This was one of the hardest parts, and one of the most criticized in the first version, with good reason.

The SNES can show 256 colors at a time, picked from 32,768. The Mega Drive shows 64, in **four palettes of 16**, picked from only 512. And there is a catch: each little 8 × 8 tile can use only one of the four palettes.

So the converter solves a puzzle for each group of scenes:

1. It counts all the colors that the scene uses on the SNES, already with the light on.
2. It looks for the four palettes that make the smallest difference in the whole picture.
3. It chooses a palette for each tile, and then a color for each dot, watching the neighbors, so that the same grass does not get a different green in each tile.
4. When a tone does not exist on the Mega Drive, it can mix two close ones in a fine pattern that the eye joins.

There is also a trick of the console itself, called **shadow and highlight**: it can make a part of the screen darker or lighter without spending palette colors. We use it for dark rooms, light effects and the Mode 7 scenes.

It is not the same as the SNES, and it cannot be. But no color is chosen by hand: it is the same calculation for every scene, and a program measures how far each one is from the original and from the best that the console could do.

**In the files:** `jogo/ferramentas/cores.py`, `jogo/ferramentas/refina.py`, `jogo/ferramentas/fino.py`.

## 7. Fog, light, snow and other visual effects

The SNES makes them with transparency: it adds or subtracts the colors of two pictures. The Mega Drive cannot, so each kind of effect got its own solution:

| Effect | What we do |
| --- | --- |
| **Fog and clouds** | Over black, the real fog moves behind "holes" opened in the dark parts. Over the rest of the picture it is mixed into the colors, and there it stands still |
| **Snow** | The flakes are small sprites with the speed of the original. In light snow they are all there. In heavy snow (2 of the 8 snowy scenes) there is about one in four, because ours are solid and the SNES ones are see-through: all of them would hide the picture |
| **Night, sunset, flashes, fades** | The whole palette is recalculated by the same command that the original uses |
| **Beams and circles of light** | The shape is calculated line by line with the math of the original, and filled with sprites or with the console's light mode |
| **Curtains and round openings between scenes** | The Mega Drive has a "window" that can cover part of the screen. We change its size several times while the TV draws one picture |
| **Screen shaking** | The same movement as the original |

**In the files:** `jogo/src/tela.c`, `jogo/src/facho.c`, `jogo/src/formas.c`, `jogo/src/cortina.c`, `jogo/src/neve.c`, `jogo/ferramentas/neve.py`, `jogo/ferramentas/luz.py`.

## 8. Moving scenery

Water, torches, machines, flags: on the SNES they move in two ways. Either the drawing of a tile is replaced by the next one, or the colors take turns while the drawing stands still.

The converter reads from the ROM which tiles move, how many pictures they have and **how long each picture lasts**, and the engine repeats that rhythm.

Water taught us a lesson. It is made of three or four tones that are almost equal, taking turns. Rounded one by one to the 512 colors of the Mega Drive, they stopped being "almost equal", and the whole sea blinked. Now the tones of each water are chosen *together*, so that only the waves move.

### Keeping it smooth when you run

The TV shows 60 pictures per second, and it waits for nobody: if a picture is not ready, the old one stays on the screen, and you feel a stutter. The Mega Drive processor has a lot to do in that time, because it assembles the scenery and the people by itself. In a crowded place, such as the Millennial Fair, it did not fit. This is what the engine does about it, since version 1.0.3:

- **It works ahead.** While you walk, it prepares the next strips of the map, a little before they come in at the edges of the screen. When their moment comes, they are only copied.
- **It does not stand in line.** A finished picture can only be sent to the screen in the short pause between one TV picture and the next. The engine used to wait for that pause doing nothing. Now it leaves the picture ready and starts the next one. This has a price: the buttons are read earlier, and you see the answer one picture later. So, since version 1.0.4, it is only for the places that are heavy enough to need it. In the others, Crono answers as fast as on the SNES.
- **In heavy places, it draws one picture in full and only moves the next.** Drawing thirty people again takes longer than one TV picture. So, between two full pictures, the game shows one or two "light" ones: the same drawings, taken to their new places. The scenery scrolls, and Crono and his friends walk. The eye follows the movement, and it is smooth.
- **If it still gets late, it catches up little by little,** one step at a time, so that nobody jumps.

**In the files:** `jogo/ferramentas/cena_grande.py`, `jogo/src/rola.c`, `jogo/ferramentas/mapas/agua.py`; the smooth running is in `jogo/src/main.c` and `jogo/src/tela.c`.

## 9. Characters and their animation

Each character of the SNES is a set of small pieces that are put together like a puzzle for each pose. We keep it that way: each set of drawings goes into the cartridge **once**, and each pose is only a list saying which pieces go where. The colors are applied when the piece goes to the screen, according to the scene, and so the same guard works by day and by night.

How they behave also comes from the ROM: walking speed, collision, which picture of the step comes next, who stands in front, how the party follows Crono. Compared with the SNES game, 4,210 of 4,336 characters were in the same place and in the same pose.

Even Crono's sword follows the game: it changes color when you change the weapon.

**In the files:** `jogo/ferramentas/fichas.py` (drawings and poses), `jogo/src/objetos.c` (movement, collision, drawing).

## 10. The story: scripts and texts

*Chrono Trigger* does not have its story inside the main program. Each scene has a **script**, and in it each person and each door has its own small list of orders: "walk to here", "turn around", "say this", "if the player already did that, then...".

That is very good news for a port. If the engine understands the orders, the whole story comes along: secrets, side quests and the scenes that change with what you have done.

There are 155,800 orders in the ROM, of 263 different kinds. The converter reads all of them and the engine carries them out, in the same order and with the same waiting times. If the converter ever finds an order that it does not know, the build **stops and says so**. Nothing is skipped in silence.

The texts come from the ROM too, with the names you gave to the characters, the pauses, the speed you chose and the questions with answers.

**In the files:** `jogo/ferramentas/roteiros.py` (reads the scripts), `jogo/src/roteiro.c` (carries them out), `jogo/src/fala.c` (text box), `jogo/ferramentas/letras.py` (packs the texts). Want to read the script of a scene? Run `python ferramentas\ver_roteiro.py 84` inside `jogo`.

## 11. Battles

As in the original, battles happen in the place where you are, with no separate screen. There are 192 scenes with battles, 237 enemies and 415 techs and items.

A battle is two different things here:

**The rules.** Who acts first, how the time bars fill, what each enemy decides, how much damage it does, poison, sleep, experience, items. This is the machine code of the original, translated by a program to the Mega Drive processor. We did not copy any formula from a guide. In a test with 4,500 attacks, the translated code gave the same result as the original in all of them.

**The show.** Each move has its own small script on the SNES: "run to the enemy, raise the sword, throw three sparks, shake the screen". The engine reads that same script. The drawings of the effects come from the ROM, and the parts that depend on transparency use the solutions of [part 7](#7-fog-light-snow-and-other-visual-effects). That is why some spells have a solid disc where the SNES has a see-through one.

**In the files:** `jogo/ferramentas/regras.py` and `jogo/ferramentas/traduz_regras.py` (translate the rules), `jogo/ferramentas/golpe_motor.py` and `jogo/ferramentas/golpe_dados.py` (moves), `jogo/src/batalha.c`, `jogo/src/golpe.c`, `jogo/src/efeito_tela.c`.

## 12. World maps and time travel

The world maps are almost another game inside the game, with their own program: walking, entering places, flying the Epoch, riding a Dactyl, the clouds, the time gauge.

So they got the same treatment as the battles. The program of the original map was translated whole, and the drawing was written for the Mega Drive. All 8 maps are there, with their scripts, the map that opens with Select, the choice of era in the Epoch, and the view from above in perspective.

**In the files:** `jogo/ferramentas/mapas/` (converters and translator), `jogo/src/mundo.c`, `jogo/src/mundo_motor.c`, `jogo/src/mapao.c`, `jogo/src/dial.c`, `jogo/src/persp.c`.

## 13. Mode 7: the bike race, the clock, the tunnels

Mode 7 is the most famous trick of the SNES: the video chip takes a flat picture and turns, stretches or lays it down as a floor. The Mega Drive has nothing like it. There is no extra chip in our cartridge either, so **the processor of the console does all the work**, in assembly.

There is no single trick for everything. Each scene uses the cheapest one that works:

- **The road of the bike race.** While the road goes straight ahead, each line of the TV is moved separately, and that gives the depth. It runs at 60 pictures per second. The rules of the race (speed, boost, bumps, who wins) are the original program, translated.
- **The turning views** (start and finish of the race, the endings). Here the processor calculates the picture dot by dot, in small blocks, going through the original drawing at an angle. It makes 14 to 20 new pictures per second, while the sky, the bikes and the letters keep moving at 60.
- **The clock.** Its background waves, and it has its own drawing, at 18.7 new pictures per second. The hands and the letters move at 60.
- **The time tunnels.** The console draws the color bands once and then only moves each line. They run at 60 pictures per second.

**How can a processor turn a whole floor?** This is the hardest one, and the idea fits in four steps:

1. **Each line of the floor is a straight walk over the original picture.** Near the horizon the steps are long, near your feet they are short. All the lines walk in the same direction: the one of the camera.
2. **So the way is calculated only once per picture.** The engine writes down where it would be after each small step.
3. **Then it writes a small program for itself**, in which each instruction already carries the place of its dot: "copy the dot that is 12 places from here, the one that is 525 places from here...". There is no calculation left when it draws. That is more than twice as fast as calculating each dot.
4. **It draws less than it shows.** 64 rows of 128 dots become 168 lines of 256, because the video chip can be told to repeat a line, and each dot is two dots wide.

On the left, what the formula gives. On the right, the same view on the Mega Drive:

![The formula and the Mega Drive](examples/turning_floor/formula.png)

**Want to do it yourself?** The [technical guide](TECHNICAL_GUIDE.md#1-mode-7-without-mode-7) explains each engine with its formulas, code, time budget and mistakes. And [`examples/turning_floor`](examples/turning_floor/) is a small floor with nothing of the game inside: build it, drive on it, and put your own picture in it.

**In the files:** `jogo/src/m7/` (`m7_giro.c` turns, `cena_corrida.c` is the race, `cena_tunel.c` the tunnels), `jogo/ferramentas/corrida_regras.py` (race rules), `modo7/` (converters of the drawings).

## 14. Music

The SNES plays *recordings* of instruments. The Mega Drive has an **FM synthesizer**: it makes sounds by calculation, like a keyboard of the 80s. The same score played on both never sounds the same. The work is to get as close as possible.

This is what happens to each of the 82 songs during the build:

1. **We let the original play itself.** The sound program of the SNES game runs on your PC, in a simulation of its sound chip. While it plays, we write down everything: each note, when it starts and ends, pitch, volume, side and echo. Nothing is transcribed by ear.
2. **We look for the instruments.** An FM voice has dozens of settings. For each instrument, at each pitch it plays, a program tries combinations and keeps the one whose sound is closest to the original recording. A bell is a special case: its tones follow no simple rule, so the one of the opening is built from 24 pure tones, one by one.
3. **What FM does badly stays recorded.** Drums, voices and a few instruments are real recordings. Up to three play at the same time, each with its own volume.
4. **We share out the voices.** The music has to fit in the voices of the console. A program tries the divisions and chooses the one that loses the least: cutting a loud note costs a lot, cutting the tail of a soft one costs little.
5. **We imitate the echo.** The Mega Drive has none, so notes with echo die away more slowly, following the curve that the echo would have.
6. **We listen to the result.** A program plays all the songs in the finished game, next to the SNES, and gives each one a mark. We made every song in five ways and kept the best one of each.

On the console, a small program of ours runs on the sound processor (the Z80). It is a changed version of XGM2, the sound driver of SGDK, and it plays everything without slowing down the game.

How good is it? We measured the 26 songs that v0.1 also had, inside the game, against the SNES: 17 are closer to the original now, 4 are the same and 5 are a little behind. It still sounds like a Mega Drive, and we like that.

**In the files:** `jogo/ferramentas/som/spc.py` and `jogo/ferramentas/som/notas_rom.py` (play the original and write down the notes), `jogo/ferramentas/som/timbre_auto.py` (finds the instruments), `jogo/ferramentas/som/senos.py` (looks for them again, by ear), `jogo/ferramentas/som/aditiva.py` (the bell), `jogo/ferramentas/som/toca_md.py` (shares out the voices), `jogo/motor_som/` (the driver).

## 15. Sound effects

Swords, doors, cursors, thunder: there are 356, counting the ones that only exist in battle.

The exact sound of each effect is calculated from the ROM. Then the converter makes **several versions** of it: recorded in different ways, with or without the noise voice of the Mega Drive, or made only with simple tones. It compares each version with the original and keeps the closest one. Effects that never end, such as wind or an engine, have their repeating part found by the program, so that you do not hear the seam.

During the game an effect borrows one of the three recorded voices from the music and gives it back at the end. The SNES does the same.

**In the files:** `jogo/ferramentas/som/efeito_exato.py`, `jogo/ferramentas/som/efeitos_md.py`, `jogo/ferramentas/som_banco.py`, `jogo/src/som.c`.

## 16. Menus, shops and saved games

Equipment, techs, items, shops, naming, party, options, save and load, New Game +: all of it is the menu program of the original, translated whole to the Mega Drive processor. So the prices, the order of the items and the small habits of the menu are the same. Only the drawing on the screen is ours.

**Your saves travel.** They are kept in the same format as on the SNES. We opened 48 SNES saves and saved them again on both consoles: 47 came out identical, byte for byte (clock and random seed aside), and the other differs by one bit.

The program also finds out how your cartridge or emulator stores the saved games, because the big ones do it in more than one way.

**In the files:** `jogo/ferramentas/menu_regras.py` (translates), `jogo/src/menu_tela.c` (draws and saves).

## 17. Does it run on a real Mega Drive?

It is a real Mega Drive program: it uses only what the console has, with no helper chip. What it needs is a cartridge with bank switching and room for 15 MB.

- **An ordinary 4 MB cartridge: no.** See [part 3](#3-why-it-does-not-fit-in-a-normal-4-mb-cartridge).
- **Flash cartridges**, the ones that take a memory card: it depends on the size. The [Mega EverDrive X7](https://krikzz.com/store/home/33-mega-everdrive-x7.html) takes games of up to 15 MB, exactly our size, and we stopped at 15 because of it. The [Mega EverDrive Pro](https://krikzz.com/our-products/cartridges/mega-everdrive-pro.html) has 16 MB. The X3, X5 and Core stop at 7 MB, so it does not fit.
- **Emulators:** yes. We use Genesis Plus GX (also inside RetroArch) and BlastEm all the time.

> [!NOTE]
> **To be honest with you: from a real console, we have only one photo so far.** A player posted the title screen running on a Sega Nomad, the portable Genesis, with a Mega EverDrive Pro. How the rest of the game goes there, with sound, battles and saves, nobody has told us yet. Our own tests were in two emulators. If you have one of these cartridges, your report would help a lot, good or bad.

The build makes two files with the same game. Only the first line of the header changes, because each program recognizes big games by a different name:

| File | For |
| --- | --- |
| `jogo\out\rom.bin` | RetroArch, Genesis Plus GX |
| `jogo\out\rom_everdrive.bin` | flash cartridges, BlastEm |

## 18. How we know it is close to the original

By eye you get tired, and you forgive things. So we made **judges**: programs that play the SNES game and this one at the same time, with the same buttons, and compare the picture, the characters, the texts, the battles and the sound.

| What was compared | Same as the SNES |
| --- | --- |
| Scenes entered at different points of the story (all 512, some more than once) | 553 of 618 |
| Characters in the same place and pose | 4,210 of 4,336 |
| Texts | 4,820 of 4,912 |
| Situations with the right song and effects | 611 of 618 |
| Random buttons, 44 hours of play | 0 crashes |

The first four lines were measured on version 1.0. The comparison was repeated on the later versions: the scenes gave 557 of 618 on 1.0.2 and 556 on 1.0.3, and the songs gave 610 and 611.

A judge measures. It does not have taste, and it does not replace a person playing. What is still different is written down in the [roadmap](ROADMAP.md), with no makeup.

**In the files:** `jogo/testes/` and `jogo/testes/juizes/`.

## 19. What happens when you press "build"

You drop your ROM on `install.cmd` and wait. While you have a coffee (or two: the first time takes 60 to 90 minutes on a fast PC), this happens:

1. **Your ROM is checked.** It has to be the North American version. If it is not, the program says so and stops.
2. **The sound** is played, written down and converted.
3. **The Mode 7 scenes** and the rules of the race are converted.
4. **The world maps, the battle rules, the moves and the effects** are translated and converted.
5. **The 512 scenes** are converted, several at a time.
6. **A check** makes sure that nothing in the ROM was left out in silence.
7. **The credits, the battle screen and the menus** are prepared.
8. **The compiler** turns everything into a Mega Drive program, and the cartridge is arranged in banks.

If a step fails, the build stops there, says why and shows the command to go on from that point. The next builds only redo what changed.

The step by step, with what to do if something goes wrong, is in [HOW_TO_USE.md](HOW_TO_USE.md).

## 20. I want to change something. Where do I start?

Great! The easiest path:

1. Build the game once, as in [HOW_TO_USE.md](HOW_TO_USE.md).
2. Choose something small in [ROADMAP.md](ROADMAP.md), or something you saw while playing.
3. Look at the table below to find the file.
4. Try your change in one scene: `python testes\try_scenes.py 84`, inside `jogo`. It builds a small ROM with that scene only and compares it with the SNES.
5. Send it. [CONTRIBUTING.md](CONTRIBUTING.md) explains how.

| I want to change... | Look at |
| --- | --- |
| the colors of a scene | `jogo/ferramentas/refina.py`, `jogo/ferramentas/fino.py` |
| what a scene shows | `jogo/ferramentas/cena_grande.py`, `jogo/ferramentas/converter.py` |
| how people walk or animate | `jogo/src/objetos.c` |
| the text box | `jogo/src/fala.c` |
| how a spell looks | `jogo/src/golpe.c`, `jogo/src/efeito_tela.c` |
| an instrument of the songs | `jogo/ferramentas/som/timbre_auto.py` |
| a sound effect | `jogo/ferramentas/som/efeitos_md.py` |
| the menu on the screen | `jogo/src/menu_tela.c` |
| the bike race | `jogo/src/m7/cena_corrida.c` |
| the speed of the game | `jogo/src/main.c`, `jogo/src/tela.c`, `jogo/src/rola.c`, `jogo/src/objetos.c` |

The names of the files and the comments are in Portuguese, the language of the author. [CONTINUING.md](CONTINUING.md) goes deeper, and [`jogo/FILES.md`](jogo/FILES.md) says what each file does.

## 21. Questions you may have

**Do I need my own copy of the game?** Yes. *Chrono Trigger* belongs to Square Enix, and the tools build everything from your own copy.

**Is it an emulator?** No. The console runs a program made for it. The SNES simulation only runs on your PC, during the build, to read the music and to compare the results.

**Why does a busy place run slower than on the SNES?** Because there the video chips do much of the work, and here the processor does. Version 1.0.3 took away most of this difference; [part 8](#keeping-it-smooth-when-you-run) tells how. What is left is in the [roadmap](ROADMAP.md).

**Does it work with the Japanese or European version, or with a translated ROM?** No. The tools look for each thing at the exact address of the North American version.

**Can I use this to port another game?** Not directly: it knows the formats of this game only. But the ideas, the engine, the translator of machine code, the sound converter and the judges are open source, and they are a good starting point. [Part 22](#22-opening-doors-what-this-teaches-for-other-ports) says what can be reused, and how.

**Is the whole game there?** Every scene, battle, map, song and script of the ROM was converted. Nobody has played the whole story from start to end in one go yet, so you may find something that we did not see.

**Was it made with AI?** The game, no: the story, the drawings and the songs are the original ones, read from your ROM and translated. The program that translates them, yes: the engine and the tools were written with Claude Code, an AI coding agent, directed and tested by a person. When you build the ROM, no AI runs: they are ordinary programs that follow fixed rules. The README has [a table with where each part comes from](README.md#is-this-an-ai-game).

## 22. Opening doors: what this teaches for other ports

This project began with one question about one game. On the way, we had to find out how to say on one machine what was written for the other, and that is useful to anybody who wants to try another port, or who is just curious about how these consoles think.

### Where the two machines disagree

Both processors add, compare and jump. The trouble is in the habits:

| The habit | SNES (65816) | Mega Drive (68000) | What the translator does |
| --- | --- | --- | --- |
| **Which half of a number comes first in memory** | the small one | the big one | Keeps the SNES memory backwards (see below) |
| **The size of a number** | The program switches the processor between 8 and 16 bits as it goes, and the same bytes then mean something else | Each instruction says its own size | Follows every path of the program and remembers the size at each point. If a routine is used in two sizes, it writes two versions |
| **Notes left after each calculation** ("it was zero", "it was negative", "one was carried") | Many instructions leave them, even a simple load | Also, but not in the same cases, and after a subtraction the "carried" note means the opposite | Looks ahead and only writes the notes that somebody will read. |
| **Working memory** | 128 KB | 64 KB | Gives a place only to the parts that the rules really use. If the program asks for an address with no place, the build stops and says so |

**The backwards memory** is our favorite. Take the number 258, which is 1 × 256 + 2. The SNES writes it as `2, 1`, and the Mega Drive expects `1, 2`. Swapping the two halves at each access would cost time in every line of the rules. But if the whole memory is stored from the last byte to the first, `2, 1` becomes `1, 2` by itself, and the 68000 reads it in one go. It only needs a detour when the number starts at an odd address, because the 68000 refuses to read two bytes together from there.

### One translation, two languages

The translator writes the same program twice: in **C**, for the Mega Drive, and in **JavaScript**, for the PC. The second one is there only to be tested. It runs next to a simulated SNES processor that executes the original code, with the same memory and the same buttons, and the results are compared. So a mistake shows up on the PC, long before there is a picture on the screen.

### What you can take with you

| Piece | What it does | What is tied to this game |
| --- | --- | --- |
| `jogo/ferramentas/traduz_regras.py` | 65816 machine code → C and JavaScript | It needs to be told where each program begins, which bytes are code, and where to cut (drawing and sound are left out). Here it translated four separate programs: battles, menus, world maps and bike race |
| `jogo/ferramentas/regras/cpu.js` | The SNES processor in JavaScript, to run the original logic on the PC | Little: it runs the code it is given, starting from a saved moment of the game |
| `jogo/ferramentas/som/spc.py` | Runs the SNES sound program and writes down everything it sends to the sound chip | How to ask for a song is different in each game |
| `jogo/ferramentas/som/timbre_auto.py` | Given a recording, finds the settings of the FM synthesizer that sound closest to it | Almost nothing: it works from the sound itself |
| `jogo/ferramentas/cores.py` | Chooses the Mega Drive colors closest to the original ones | The idea serves any picture. What feeds it knows the scenes of this game |
| `jogo/src/m7/m7_giro.c` | Turns and stretches a flat picture by software | It works alone: [`examples/turning_floor`](examples/turning_floor/) uses it outside the game, and the [technical guide](TECHNICAL_GUIDE.md#110-use-it-in-your-own-project) shows how |
| `jogo/ferramentas/cartucho.py`, `jogo/src/bancos.c` | Games of more than 4 MB, by switching banks | How the 8 windows are shared was decided for this game |

### If you want to try another game

This is the order we would follow today, after getting several things wrong:

1. **Make the judge first.** Before drawing anything, have a program that runs the original, presses buttons and saves what it sees. Without it, you are guessing.
2. **Find what is already written as data.** Scripts, maps and tables come along almost for free once you understand their format. In this game, that was the whole story.
3. **Translate the rules, do not imitate them.** Copying a formula from a guide is quick. Finding out what the guide did not say is not.
4. **Write the drawing and the sound from zero**, for the machine you are going to. Here the two consoles have nothing in common, and imitating the video chip of the other one is too slow.
5. **Decide early what the PC prepares and what the console does.** Everything ready in the cartridge is fast and big. Everything done live is small and slow. Almost every choice in this port was about that.
6. **Play it like a player.** Our judges approved scenes that dragged, because none of them came in through the door and ran. Measure that too.

If you try, tell us in the [discussions](https://github.com/martinsomorg-cpu/ChronoTriggerGenesis/discussions). We would love to see it.

## Small dictionary

- **ROM:** the file with the contents of a cartridge.
- **Bank:** a slice of 512 KB of the cartridge.
- **Tile:** a small square of 8 × 8 dots. The scenery is made of them.
- **Palette:** a set of 16 colors that a drawing can use.
- **Sprite:** a figure that moves freely over the scenery.
- **FM:** a way of making sound by calculation, used by the Mega Drive synthesizer (the YM2612 chip).
- **68000 and Z80:** the two processors of the Mega Drive. The first runs the game, the second takes care of the sound.
- **65816:** the processor of the SNES.
- **Assembly:** the language closest to the machine. Hard to write, very fast.
- **SGDK:** the free kit used to make programs for the Mega Drive.
- **Header:** the first lines of a ROM file, with the name of the game and the type of cartridge.

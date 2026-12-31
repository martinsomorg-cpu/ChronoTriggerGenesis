# Changelog

The version is in `jogo/src/versao.h`. The game shows it on the scene chooser (hold C while turning on) and on the error screen.

## 1.0.9 (December 2026)

This version fixes mistakes that could spoil a whole game: a ship that disappeared, a hero who vanished, a door that would not open. Most of them had been there since the first version, and nobody had told us about them. We found them by comparing our game with the original, rule by rule. The [decompilation of Chrono Trigger](https://github.com/jeff-strutb/chronotrigger), a project of another fan, showed us where to look. Thank you! We copied nothing from it: each difference was then checked in the original game, running beside ours.

**You can keep your saved game.** Games saved in older versions open in this one, and what they had lost comes back when you load them.

### What could stop your game

**The Epoch and the Dactyls come back when you load a game.** If you saved, turned the console off and loaded, the ship was not on the map any more, and you could not board it. The same happened with the Dactyls, and on their island there was no way out. Now they are where you left them. In a game that was saved without them, they come back to a place where you can reach them.

**You cannot save while you fly.** Over the sea, the menu let you save. When you loaded that game, Crono was standing in the middle of the ocean, with no ship. On the SNES the menu refuses, and now ours refuses too. If you have a game like that, it opens with the ship beside you.

**With a 3-button pad, the door of Arris Dome opens.** The password there is "hold L and R, and press A". On a 3-button pad those buttons could never be down together, so the story stopped. Now you hold Start and C, and press A.

**Nobody disappears from your group.** When the story takes someone out of the group, or puts someone in, the last one of those who wait could fall off the list and never come back. Now the list works as on the SNES. If you had lost someone, that person is waiting for you when you load the game. Those who are away because of the story stay away.

**Your heroes learn magic after Spekkio.** The battle did not know that you had already met him, so everybody stopped at the first three or four techs. Now they go on learning, up to the eighth.

**Whoever falls in a battle gets up with 1 HP.** On the SNES, a hero who fell has 1 HP when the battle ends. Here it was 0, and that hero began the next battle on the ground. After a battle that the story lets you lose, the next one could be over before it started.

**Double and triple techs give experience to everybody.** After one of them, the friends who wait outside the battle got nothing for that victory. And in 34 of these techs the screen showed only the first part of the damage: a Fire Whirl that took 114 HP said 26. The HP taken was always right. Now the number and the experience are right too.

**A battle with no enemy near gives the control back.** It was rare, but the game could wait forever.

### What you will notice while playing

**It runs smoother.** In a test that walks and runs in 5,349 places of the game, it loses 44% fewer frames than version 1.0.8. The portal at night went from one lost frame in five to one in twenty-five. The heaviest place, a mountain with waterfalls (scene 205), is still slow: it loses one in three.

**Sounds do not vanish when the music is silent.** In many scenes the story turns the music down to zero, and most sound effects went with it, even the one of the treasure chest. Of the 278 effects we recorded that way, 174 were mute. Now none is.

**The last battle changes color.** The tunnel behind the last enemy goes from green to orange, red, purple and blue as it loses life, as on the SNES. The flashes at the end are there too.

**Battles follow more rules of the original.** Beaten enemies stay down. Enemies that hide behind another one appear at the right moment, and the ones that change their form do it. A fallen hero cannot be chosen for a Tonic. The items that you use in a battle that you may lose come back. On the Blackbird, a hero with no weapon stays out of the fight. The Wonder Shot, which hit for 1, follows the clock of the game again. Items stolen with Charm go to your bag. The money from a chest stops at 9,999,999. The battle uses the buttons that you choose in the menu.

**C does not open the menu by accident.** With a 6-button pad, in crowded places, the game could take your pad for a 3-button one for an instant, and there C is the menu button.

**Stereo and mono work.** The option was in the menu and did nothing.

**The light of one place stays in that place.** Some scenes put a color over the whole screen: a torch, a spell, a lightning. In nine of them, if you left while the color was on, the next place kept it, and could stay purple or green for a long time. On the SNES every place begins with no color, and now ours does too. The same colors also go dark together with the screen. Before, the screen of some scenes turned green or gray for half a second where it should be black.

**Smaller things.** When you change your group at the End of Time, the people standing there change too. White flashes do not leave black squares, and the pillar of light does not turn pink. Some places that loaded in silence have their music. B + Start closes the whole menu. The numbers of MP rise slowly.

**A screen when you turn it on.** A viewer asked for the message that the Mega Drive itself shows with licensed games. Ours tells the truth: "NOT PRODUCED BY OR UNDER LICENSE FROM SEGA ENTERPRISES LTD. :(". It uses the same letters, stays for about three seconds, and does not come back when you press Reset.

**There are pictures of the game on the front page.** A viewer asked for them.

**In our texts, a frame is now called a frame.** We used to write "pictures per second". Thank you to the viewer who pointed it out.

### What is still different

The pictures of each era, which on the SNES appear behind the last enemy after "Time warp", are drawn and working, but they do not fit in the cartridge yet: they need 5 KB more than what is left. The rest of the list is in the [roadmap](ROADMAP.md).

### The technical side of 1.0.9

| What | Why it broke | How it was fixed | Where | Measured |
| --- | --- | --- | --- | --- |
| Ship and Dactyls | Saving and loading used their own copy of `7E:027E` to `7E:02A2`, and the map used another. Nobody copied one to the other | One place only. A file saved without them is repaired when it is opened: the wings by `7F:00BA` bit 7, the ship at the End of Time by `7F:00AB` bit 7, and the position by the point of the story | `src/menu_tela.c` (`conserta_arquivo`), `src/mundo_motor.c` (`voo_conserta`) | 18 saved games, damaged and healthy, through the real menu: open, board, fly, land, save and open again. A game saved in 1.0.8 opens in 1.0.9, and the opposite too |
| Saving in flight | The menu looked at the copy that never knew about the flight | The map hands over its state before the menu opens (`C2:CEDC` does the rest) | `src/mundo.c` | 0 bytes of the save memory change in flight |
| 3-button pad | While Start was down, A always became Y | With C, Left or Right also down, A stays A | `src/tela.c` (`de_tres`) | Scene 216: the passage opens with Start + C and A, and with Start + Left + Right and A |
| C opens the menu | A 6-button pad counts the times it is read, and starts again only after 1.5 ms of rest. When a step of the game ended near the start of the interval of the TV, we read it twice in a row, and the second time it answered like a 3-button pad | A second reading within 32 lines uses the result of the first | `src/tela.c` (`seis_botoes`), `src/menu_tela.c` | Holding C for 900 frames at the Fair: the menu opened by itself before, and now it does not. Wrong readings in four crowded scenes: none |
| Light that follows you | The command `F1` adds a color to the screen. The original turns it off at the start of every scene (`C0:0BA0`), and nobody did it here. The color was also added after the brightness of the screen, so it shone on a black screen, and it covered everything while a beam of light waited for the screen to open | It goes back to zero at the start of a scene, it is multiplied by the brightness, and with a beam on it stays inside the beam | `src/tela.c` (`cor_limpa`, `tinta_vale`, `tinge`) | A new test, `testes/sobra_cena.py`, goes through the 512 scenes, jumps to a quiet one and compares the picture. In 1.0.8, 9 scenes left something behind. Now none does |
| Lost member | The original pushes the waiting list only up to the first empty place (`C2:8CBE`). Ours pushed all six | The same rule in the commands `D3`, `D4` and in the exit of a member. When a file from the end of the game is opened, whoever has joined, is nowhere and was not taken by the story goes back to the list | `src/objetos.c` (`reserva_poe`), `src/roteiro.c`, `src/menu_tela.c` | Scene 227 beside the SNES: the same list. Seven saved games for the repair |
| Magic | The rule `C1:F45F` reads `7F:01E0` in the memory of the battle, and nobody wrote it there | It is copied before the battle | `src/regras.c` (`regras_prepara`) | Crono learns up to 8 techs and Frog 7. Without the mark, none |
| Double and triple techs | The rule `C1:EB68` adds the damage of one part to the part before it. It uses a base address (`7E:AD70`) that is one record before the table, and always with a big index. Our translation kept those 4 bytes in another place of the memory, so the sum fell on `7E:29AC` to `7E:29DC`, where the game keeps who has joined | The translator points the four accesses to the table itself | `ferramentas/regras.py` (`gera`) | 1,235 uses of the techs of every group, rule by rule against the original code: 0 different. Fire Whirl shows 114, and all seven get experience |
| 0 HP | The end of the battle (`CF:FBE5`) was an empty function | 0 becomes 1 in the seven records | `src/regras.c` | The fallen hero has 1 |
| Battle with nobody near | The command returned without giving the control back (`C0:024C`) | It gives it back | `src/batalha.c` | Scene 260 |
| Beaten enemies, partners in hiding, changes of form | Our battle only hid the beaten ones, and let everybody in at once | The script of a beaten enemy is turned off (`C0:07EC`). Those marked by the command `7E` wait, and who can be seen follows `7E:9FF7` | `src/batalha.c`, `src/roteiro.c` | Scenes 110, 147, 219 and 260. We entered 221 moments where the story may ask for a battle. In 33 of them the battle started, and we won it: the story went on as on the SNES in all 33 |
| Tonic on the fallen, items, Wonder Shot, Charm, buttons | Bytes that the rules read and that our side never wrote: `7E:A0A8`, `7E:0401`, `7E:A09B`. Fixed buttons in the battle | Each byte has its value before the rule reads it. The items used are written down and given back. The battle reads the actions chosen in the menu | `src/regras.c`, `src/batalha.c` | Each one in the battle, before and after |
| Mute effects | A recorded effect used the volume of the music | While the music is low, the third volume level belongs to the effect | `src/som.c` | 278 effects with the music at zero: 174 mute before, 0 now. With the music at full volume, the 82 songs are the same as in 1.0.8 |
| Mono | The option had no effect on the sound driver | In mono, the driver sends each voice of the FM chip to both sides. The other sounds were already in the center | `ferramentas/motor_som.py`, `src/som.c` | Through the real menu |
| Lost frames | A finished frame was sent to the video chip only when some part of the program asked "has the TV finished?". A long calculation passed that moment without asking, and the frame lost its turn. In the scenes with many pages of tiles, the strip of scenery that enters the screen was also slow | The signal of the TV itself sends the frame that waits. The strip is made in assembly, and the beam of light needs about half of the time | `src/tela.c` (`sinal_liga`, `copia_no_sinal`), `src/mapa.s`, `src/rola.c`, `src/facho.c` | 5,349 places: 15,333 lost frames in 1.0.8 and 8,661 now, of 2.75 million. On BlastEm, running at the Fair: 11, 16 and 15 of 540 (1.0.8: 28, 21 and 19) |
| Flashes, pillar of light, tunnel | A strong light removed the shadow of the video chip too late, and the colors doubled. The colors of the tunnel by the life of the last enemy were not made | The shadow leaves before the light. Nine sets of colors come from the ROM | `src/tela.c`, `src/facho.c`, `src/efeito_tela.c`, `src/rola.c`, `ferramentas/golpe_dados.py` | 186 lights in 91 scenes beside the SNES. The last battle until both endings |
| Opening screen | New | The letters are drawn before the game starts. Reset and the restart of the game skip it | `src/boot/sega.s`, `src/sem_licenca.h`, `src/main.c` | Dot by dot against the original message: 0 of 1,381 different in the three lines. Seen in Genesis Plus GX and BlastEm |

## 1.0.8 (December 2026)

**An attack could go on forever, and now it cannot.** A player sent us a video: in the forest, Lucca attacks, walks across the screen, comes back on the other side, and never stops. The battle was stuck, and the only way out was to start the game again. It was our mistake, and it had been there since the first version.

- **What it was.** After an attack, the character walks back to their place, and the game looks for the way, square by square. That search was too slow on the Mega Drive, so we wrote a faster one by hand, with a shortcut: it stopped as soon as it found the place. When the place was exactly two squares away, the shortcut could leave a wrong square in the middle of the way. The character followed it and never arrived. It was rare, about one attack in a thousand, but it could happen to anyone who walks in an attack, enemies too.
- **What changed.** The search now finishes its work before it answers, like the one of the original game.
- **How we checked.** We made the same attack get stuck here, and with the fix it ends in less than three seconds. Then we compared our search with the real code of the SNES game in 12,000 different maps. Before, 331 ways were different, and 35 of them never ended. Now all of them are the same. Robots also fought in 74 scenes, with more than 5,000 attacks, and none got stuck.

**You can choose the target of Cyclone.** Techs that hit an area, like Cyclone and Slash, always stayed on the first enemy. On the SNES, the directional buttons move them to another one. The same player told us about it. Now they move here too, in the same order as on the SNES.

**The characters who are waiting also learn.** On the SNES, those who are not in the group of three get part of the experience of each battle: three quarters of it. Here they got nothing, and stayed at the level where you left them. We found this one while looking for other mistakes of the same kind. Now they get the same as on the SNES. If you have a saved game from an older version, you can keep playing it, and they start to learn from now on. The experience that they lost before does not come back.

**The world map does not break in two when you walk.** While the map moved, the top of the picture was often one step ahead of the bottom. A viewer noticed it. Between 10% and 50% of the frames were like that, depending on the map. Now it is none of them, on the eight maps and in flight. The map also skips fewer frames than before, mainly when you fly.

**A strip of the wrong ground in 12000 B.C.** When you closed the menu on that map, a strip of the ground could come back wrong. It does not any more.

**The music of the world map comes back.** If you changed the group of three on the world map, the music stopped and stayed silent. Now it goes on.

**The jungle of 65,000,000 B.C. looks better.** Two viewers pointed at the grass, and they were right. The shadows of the ground, almost flat on the SNES, were full of dots, and the edge of the sand had yellow squares. We looked at the ground piece by piece, together with what is around each piece, and chose the colors again.

**People in the shadow and in the smoke have better colors.** In the shadow of the jungle, a green enemy turned brown. In a village full of smoke, the people were brown, and Crono had purple hair. They are closer to the SNES now, in twenty scenes.

### The technical side of 1.0.8

| What | Why it broke | How it was fixed | Where | Measured |
| --- | --- | --- | --- | --- |
| Attack that never ends | The way back (`18 19` in the attack script) uses the path search at `C1:4A71`. The original finishes the whole wave before it traces the way back. Our hand-written version stopped at the first hit, so at a distance of exactly two squares an unmarked square could enter the way | The start is marked when the wave ends, and only if the distance is more than one | `ferramentas/golpe_motor.py` (`f_C14A71_10`) | Against the SNES code, running in a 65816 simulator, in 12,000 maps: 331 different before, 0 now. 5,793 attacks played by robots: 0 stuck, the longest took 659 frames |
| Target of the area techs | In these target modes, the rule of the original reads the directional buttons at `7E:00EF`. Our battle never wrote there | The battle writes the buttons before it calls the rule | `src/batalha.c` (`escolhe_alvo`) | 54 techs of the seven characters beside the SNES, button by button: the same targets. The techs that two or three characters do together, in eleven groups, and the five that need a stone: the same targets too |
| Experience of those who wait | The rule gives it only to those marked at `7E:29AF` (who has already joined). Nobody set the marks | Commands `D3` and `D0` set them, as in `C2:8C93`. They go to the battle and to the saved game. An older saved game gets them from the list of characters | `src/roteiro.c`, `src/regras.c`, `src/menu_tela.c`, `src/main.c` | The same battle on both: 38 points for the three, 28 for the others, and the same new levels. A game saved in 1.0.7 opens in 1.0.8, and the opposite too |
| Map broken in two | The position was sent to the video chip as soon as it was ready, in the middle of the frame | It goes between two frames, together with the characters. A frame that is one line late is not lost any more, if the copy still fits | `src/mundo.c`, `src/tela.c`, `src/rola.c` | 0 broken frames. In eight starting points, 1,448 lost frames in 17,280 before, and 1,099 now. Flying: 610 in 3,840 before, and 346 now |
| Strip of wrong ground | Two rows used the same buffer before the first one was copied | The second one waits | `src/rola.c`, `src/mundo.c` | 44 of 48 times wrong before, 0 now |
| Silent map | The screen that changes the group reads the song of the map at `7E:02AE`. Nobody wrote it | It is written when the menu opens on a map | `src/menu_tela.c` | On the map and inside a place, with the marks of the story on and off |
| Jungle | Each SNES color became a fixed color in each palette. A soft shadow fell between two distant greens and became dots | A new tool tries other palettes and softer mixes for each tile, with its neighbors, and keeps the one that looks more like the SNES | `ferramentas/revisa.py`, `ferramentas/fino.py`, `ferramentas/converter.py` | Scenes 281, 282 and 339 beside the SNES. No new tiles, and walking is as fast as before |
| Colors in shadow and light | Each person had only one of the four palettes, chosen for the normal light. Smoke that moves counted as if it covered the whole person all the time | In the shadow or in the light, a person can use another palette, when the error falls 30% or more. Moving smoke counts by its average. In scenes where the light is layer 1 or 2, it does not touch people of priority 3, who stand in front of it | `ferramentas/luz.py`, `ferramentas/converter.py`, `src/objetos.c` (`luz_ve`) | 264 pictures in 28 scenes, beside the SNES, and people placed in the light of the End of Time (84, 379 and 464) |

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

**The black bar at the bottom does not flicker.** Two things made it blink during battles. Sometimes one line of the scenery appeared inside the bar, for one frame. And when a heavy spell sent too many drawings to the video chip, a whole frame came out wrong. We looked at 9,810 frames of the demo, one by one, and found neither of them. The bar itself is still there: it is the time that the console needs to receive new drawings.

**In battle, everybody waits for the attack.** On the SNES, while someone attacks, the characters and enemies that are not part of it stand still. Here they kept moving. Now they stop too. The rules of the battle are the ones of the original, so it is not easier or harder than before.

**The text of the battle is in its place.** The text at the bottom was two dots too high, and the numbers of HP, MP and items used letters that were too wide. Now both are as on the SNES.

**The window style that you choose is used everywhere.** The menu has eight styles of window, and until now the choice changed only the menus. Now the dialogue boxes and the windows of the battle change too.

**The flowers in the mountains have green leaves again.** They had taken the color of the grass around them.

**The End of Time looks like a stone place again.** Outside the light of the lamp post, the floor had blue and green dots, brighter than on the SNES. The bricks of the bridge had almost disappeared, and the door had lost its brown. Three shades of stone had become one, because the Mega Drive has very few dark colors. Now the dark floor is dark, and you can see the bricks and the round stones under the light. Two more scenes had the same problem and were fixed too: the night party of Ayla's village, where parts of the ground were black blocks, and a dark forest, where the ground was full of gray dots. They are closer to the SNES now, but not equal: the sea of the End of Time is bluer, the edge of the light is less soft, and the ground of the party is still grayer than it should be.

### The technical side of 1.0.6

| What | Why it broke | How it was fixed | Where | Measured |
| --- | --- | --- | --- | --- |
| Demo music stops | Command `EA FF` in a script. The original ignores songs from 83 on; ours read 255 as silence | `toca_musica` returns when the number is 255 | `src/som.c` | The song plays from start to end in two loops of the demo |
| A line of scenery in the bar | The screen split that closes the picture ran one line late in heavy battles | More room before the last split | `src/tela.c` | 30 frames before, 0 now, in 9,810 |
| A whole frame without its splits | The copy to video memory was timed before knowing everything that was still waiting, and ran into the visible picture | In battle, the rules run first, and the start of the copy is chosen by the real amount left. If a copy still arrives late, the first split measures the delay and takes it out of the next ones, so the end of the picture stays in its line | `src/tela.c` (`corte_linha`, `fecha_quadro`) | 3 frames before, 0 now. With the copy forced to be late, the bar blinks without the correction and does not with it. The heaviest battle of the demo is about 1% longer, the others are the same |
| Enemies move during attacks | The animation of the scene did not look at the state of the battle | It stops while an action is running | `src/batalha.c` (`luta_para`), `src/objetos.c` | 9 attacks beside the SNES |
| Battle text | Text drawn at line 188 instead of 190; digits taken from the dialogue font | Right line; the small digits of the battle font (`73` to `7C`) | `src/batalha.c`, `ferramentas/batalha.py` | The item list is equal, dot by dot |
| Window style | Only the default style was in the cartridge for boxes and battles | A new tool makes the eight styles from the ROM. The tiles stay in the bank of the battle rules, and only the colors in the fixed part. What repeats is stored once, because the game has to stay in 15 MB, the limit of the Mega EverDrive X7 | `ferramentas/janelas.py`, `src/tela.c`, `src/batalha.c` | Dialogue in styles 1, 3, 5 and 7 and battle in 5 and 7, beside the SNES |
| Green of the flowers | No palette of these scenes had it | One color was twice in a palette. The second one is now the green, and the flowers use both layers: the old drawing behind, and only the green dots in front | `ferramentas/fino.py` (`folhas`) | Scenes 142, 143 and 144. It did not fit in 205 |
| Dark scenes | Each color of the SNES went to the nearest color of the Mega Drive, one by one. In the dark, three shades of stone became the same one, and almost black became gray | The colors of the two scenery palettes, the palette of each tile, and what each SNES color becomes are now chosen together, and two shades that touch on the SNES must stay different. Where it helps, two colors of similar brightness are mixed dot by dot. In the party, many dark tiles had become a single black one: each has its own drawing again, and the room came from joining tiles that look almost the same | `ferramentas/tons.py` (`tons`, `chao`) | End of Time (84, 379, 464 and 465), the forest (474) and the party (280), beside the SNES. In the dark floor, the average red, green and blue was 10, 17, 15 and is now 3, 3, 2; on the SNES it is 5, 10, 8. They still fit in the video memory. Walking beside the lamp post for 360 frames, 6 times, the game loses about 10 of them; before, about 9 |

## 1.0.5 (December 2026)

What you will notice comes first, in plain words. After it, "The technical side of 1.0.5" says what broke, why, how it was fixed and in which file.

**The names of the places are back on the world map.** On the SNES, when Crono stands at an entrance, the name of the place appears above him: "Crono's house", "Guardia Forest", "Zenan Bridge". Here nothing appeared, since version 1.0.

- **What it was.** The rules of the map are translated from the game's own program, and the parts that draw are cut out, because the Mega Drive draws in its own way. One of these cuts was in the wrong place, and took with it the part that writes the name, one letter at a time. Now that part is translated too.
- **A second mistake, hidden behind the first.** "Guardia Forest" came out as "Guardia Fores". The program that writes the letters thought that there was no more room, and there was. The names were also two dots too high. Both are right now.
- **How we checked.** A robot stood at 201 entrances, in seven maps, and the right name appeared at all of them. It could not step on 12 others. We compared the width of 35 names with the SNES, and 34 are equal. The other one differs by one dot, because the saved game that we used on the SNES says "Krono".
- **A scrambled map that you probably never saw.** If the game went to the world map while a dialogue box was open, the whole map came out scrambled. Only our test robot managed to do it, but it is fixed.

**Crono's legs keep up with him in the crowd.** In the Fair, near many people, he still seemed to slide, even when walking.

- **What it was.** Every step needs a new drawing of Crono, and it has to be sent to the video chip. Only a few drawings fit in each frame, so the people on screen took turns, and Crono waited in the same line as everybody else. His body moved on time, but his legs stayed in the old position. We measured it: he could wait up to 37 frames, more than half a second.
- **What changed.** Crono, and the two who follow him, now go first. In the same test, no wait was longer than 5 frames. The other people gained too: a rule that made them wait made no sense in crowded places, and without it their average wait went from 10 frames to 7.
- **The cost.** Running around the Fair, the game now loses about 33 of every 660 frames. It was 29 before.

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
| Scrambled map | The dialogue box changes the background and window addresses in the middle of the frame. If it was turned off at that moment, they stayed changed | They are put back when the box is turned off | `src/tela.c`, `liga_cortes` | |

**Crono in the crowd**

- **Why.** `desenha_objetos` shared the drawings sent to the video chip in turns, with a limit per frame, and the leader waited like everybody else. Another rule made a character wait for the TV beam to pass him, and in a crowded scene, where each drawing already takes more than one TV frame, that only added delay.
- **How.** The leader and the two followers go first, and the others take turns with what is left. In crowded scenes nobody waits for the beam.
- **Where.** `src/objetos.c`.
- **Measured.** Longest wait of Crono: 37 frames before, 3 to 5 now, depending on the run. Average wait of the others who walk: 10.1 before, 7.1 now. The cost in the Fair is almost 4 frames more lost in every 660. In 595 other places, walking lost 810 of 136,543 frames, against 777.

**Sound: the recordings of the SNES**

- **The loop of a sample.** SNES samples are packed in blocks (BRR), and each block is unpacked from the last two values of the previous one. At the loop, the chip keeps these two values from the *end* of the sample. We unpacked the loop once and repeated the result. For most samples it is the same. For 104, 106, 107 and 108, which are wind and water, each turn is different, and our copy of 2 to 7 thousandths of a second became a steady tone. In the opening it was at 4,842 Hz, up to 26 dB above the SNES. Now we go on unpacking until the result really repeats, or for 12 seconds. Songs: 5, 17, 25, 26, 33, 34, 40, 50, 53, 58, 67, 71, 74, 75, 76 and 82. Where: `ferramentas/amostras.py`, `som/dsp.py`, `som/amostra16.py`.
- **The instruments.** The search assumed that the tones of an instrument are 1, 2, 3... times the note. `som/senos.py` does not assume it: it starts from the old recipe and from four pure waves, changes them little by little, and keeps what sounds closest. It replaced the recipes of samples 2, 4, 8, 9, 31, 32, 33, 36, 38, 39, 40, 52, 58 and 116.
- **The bell (song 18, sample 39).** `som/aditiva.py` measures the six strongest tones of each of its four notes and gives each one an oscillator of the chip. The converter of the first Mega Drive models adds a fixed step to quiet sounds, up to 9 dB in the tail of the bell, so the program asks for that much less.
- **The sea (songs 17 and 75).** The SNES sends out its whole 15-bit noise register, which has almost no low sounds. The Mega Drive sends one bit, which has all of them. The waves are now recordings at 13,300 samples per second, and the noise voice, at its fastest setting, only fills the part above 6,600 Hz. Where: `MAR` and `BRISA`, in `som/toca_md.py`.

**Sound: the engine**

- **Notes lost at the loop point.** A recorded sound leaves one frame early, to arrive on time. If it was exactly on the first frame of the loop, it ended up outside it. Rounding did the same to notes that begin a fraction of a frame before that point. Recorded sounds were lost in 33 songs (4, 8 to 12, 14, 21 to 24, 27, 31, 35, 39 to 42, 44, 49, 51, 52, 54, 56, 57, 65, 66, 68 to 70, 73, 78 and 81), and notes of the synthesizer in 8 (7, 8, 29, 35, 42, 54, 57 and 66). Songs 3, 6, 19 and 77 had the opposite: a note played twice. Each repetition was also one frame, or 17 ms, too long. Where: `emenda` and `xgm`, in `som/toca_md.py`. In ten songs, we compared the second pass with the first, in the finished game, and they are the same.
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

**What was tested.** All the sound made from scratch comes out identical, file by file. In the finished game: from the title to the Fair by the buttons, 96 presses in Crono's bedroom (the picture answers in two frames, as in 1.0.4), the names on the map, the music and the volume in 499 scenes, the working memory, and BlastEm. The game is still 15 MB, with 55 KB free.

## 1.0.4 (December 2026)

**The game answers your buttons sooner.** Somebody who played v0.1 on video noticed a small delay between pressing a direction and seeing Crono walk, in his bedroom. We measured it beside the SNES, frame by frame, and there was one: on version 1.0.3 the movement appeared one TV frame later than on the SNES, 1/60 of a second.

- **What it was.** In heavy places, the engine starts the next frame while the finished one still waits to be shown. That keeps the game smooth, but it reads the buttons earlier, and so you see the answer one frame later. Light places do not need it, and the engine should turn it off there. It almost never did: when it counted how much work a frame takes, it also counted the time spent waiting for the TV, so every place looked heavy.
- **What changed.** The waiting is no longer counted. In Crono's bedroom, in all 96 measurements, the picture now answers at the same moment as on the SNES. We looked at 464 scenes: on 1.0.3 this mode stayed on all the time in 405 of them, and now in 74.
- **Where the delay stays.** In the heaviest places, such as the entrance of the Fair, that one frame is still there on purpose: without it, the game would stutter.
- **The Fair is as smooth as before.** We ran around it 48 times on each version, and both lose about 29 of every 660 frames. (The 20 that we gave for 1.0.3, below, came from only a few runs. With 48, the average is 29.) In 1,125 places of the game, the result was also practically the same.
- **The stairs of the Fair.** The same person found that Crono climbs them too fast. We measured three of them beside the SNES, walking and running: he takes the same time there, with a difference of two frames at most.

We tested it in two emulators, Genesis Plus GX and BlastEm. We did not test it on a real console, and we did not play the whole story again.

## 1.0.3 (December 2026)

**First of all, I am sorry.** Versions 1.0, 1.0.1 and 1.0.2 were slower than they should have been, and I published them saying that everything was ready. You could see it in the first minutes: the Millennial Fair dragged, and Crono slid instead of running. My tests entered each scene and compared the pictures with the SNES, but none of them came in through the entrance and ran around, as anybody would. Now they do. If you built one of those versions, please build this one, in a new, empty folder.

- **The Fair is smooth.** Coming in through the entrance and running around, as a player does, version 1.0.2 lost about 134 of every 660 frames, one in five. This one loses about 20, one in thirty. Three things did it. The strips of map that come in at the edges of the screen are prepared a little before you need them. The console no longer sits waiting for the TV: while a finished frame waits for its turn, the next one is already being made. And when there are too many people to draw all of them again in time, the game draws one frame in full and, in the next one or two, only *moves* what is already there: the scenery, Crono and his friends. The movement stays smooth, and only the change of pose waits a moment.
- **Crono runs instead of sliding.** When the game got late, it walked three steps at once to catch up, and that was the slide: two dots in one frame, eight in the next. Now it catches up one step at a time.
- **The bottom edge of the picture is quiet.** Now and then, one extra line of the scenery flashed in the black strip below the picture. It is almost gone.
- **It is for the whole game, not only for the Fair.** We measured about 5,000 places and moments of the story, in all the scenes where you walk: standing, walking and running. The ones that lost more than one frame in five went from 131 to 3, and those that lost more than one in twenty went from 419 to 143. The heaviest jobs were also rewritten, some of them in the processor's own language: the people on screen, the scenery that passes in front of them, blinking lights, light beams and the credits.
- **The text of the Battle Mode screen changes on time.** When you moved between Active and Wait, the text below took a moment to follow. Now it starts to change right away and finishes close to the time of the SNES. We compared this screen with the original, choice by choice, and it is equal.
- **The screen where the story asks you to change the party is complete.** Only two characters appeared there, standing still, and one of them could look dark for no reason. The blue waves behind the windows were using all the time that the console has to send drawings to the screen, so the characters never got their turn. Now they go first, and everybody is there, moving, as on the SNES.
- **The Techs screen shows the right MP.** For the techs done by two or three characters, "MP Used" showed wrong numbers. And each of the five rocks now turns on its tech only for the right trio: opening and closing the menu used to turn it on for any party. Both came from the same place: in a few spots, our translation of the original menu program was reading the wrong part of the memory. Now the build stops if that ever happens again.
- **The build makes everything by itself.** Some packed graphics came ready inside the project. Now a small program packs them on your PC, from your ROM, like all the rest.
- **For those who change the code:** two new judges. One runs through the scenes and checks that no strip of the map is missing at the edges of the screen; the other checks that the program never runs out of its working memory.

What is still slow, scene by scene, is in the [roadmap](ROADMAP.md). During an attack, a battle shows about 30 frames per second.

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

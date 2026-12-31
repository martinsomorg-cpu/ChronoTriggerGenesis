# Roadmap

The whole game is ported. This page lists what still differs from the SNES game in version 1.0.8, and what could get better. Every item says what you see, where the code is, and which judge proves the fix. **small** = a good first change.

The whole list, scene by scene, is made from your ROM. Inside `jogo`, `python ferramentas\cobertura.py` writes `out\cobertura.txt`, and `python testes\judge.py` writes the score of the scenes you built. The paths in the tables start in `jogo` too.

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

## What you can see

| What | Where it shows | Where to change it | Judge |
| --- | --- | --- | --- |
| **Moving see-through layers.** The SNES puts a third picture (fog, falling snow, clouds) over the whole scene. The Mega Drive has two. Over black, fog is just fog, so there the program opens holes and the real layer moves behind them; on the rest of the picture it stays still, mixed into the colors. Snow falls as small sprites: all the flakes where it is light, about one in four where it is heavy (262 and 263). | Still where the two pictures are already taken: fog in 221, clouds in 176 and 446 (they follow the background). Slanted light in 292. Moving frame in 392 to 394 | `ferramentas/cena_grande.py` (`nevoa`, `pesos`), `src/neve.c` | `testes/juizes/juiz_anima.py` |
| **The wave effect of that same layer.** | 14 scenes that write to `7E1DF9` | `src/tela.c` | `testes/juizes/juiz_anima.py` |
| **Plain areas.** Where the SNES has eight very close shades, ours often has one or two: light snow and stone come out flat. The console can do better: a picture of the SNES screen reduced to 60 of the 512 colors keeps the drawing (0 to 14% of error in the scenes measured). What loses it is how the colors are shared among 4 palettes and blocks of 8 x 8 dots. | 86, 265, 347, 365, 422, 424, 429, 457, 458, 481, 497, 500 | `ferramentas/refina.py` | `ferramentas/perda.py` (`pior_tela`) |
| **Brown dark backgrounds turn gray.** Dark browns do not exist in the 512 colors. | 369, 373, 374 | none known | `testes/juiz_imagem.py` |
| **The light tint also covers the characters.** On the SNES some character palettes stay out of it. | scenes with command `F1` | `src/tela.c` (`tons`) | `testes/juiz_tinta.py` |
| **Deep dark backgrounds turn black.** Some very dark blues and grays are not in the 512 colors. | 29, 167, 344, 478 and others | none known | `testes/juiz_imagem.py` |
| **The room of the Mammon Machine opens on a flat color.** On the SNES the dark water already moves there. | 422 | `ferramentas/converter.py`, `src/tela.c` (`clarao`) | `testes/juiz_imagem.py` |
| **Some battle moves.** The blue disc of the healing moves and of Rocket Roll is solid; the pillar of Sword Stream comes about 24 frames late; the colors of Ice Toss, Antipode 2 and Super Volt differ. | battles | `ferramentas/golpe_dados.py`, `src/efeito_tela.c` | `testes/juizes/juiz_golpes.py` |
| **Crowded scenes with simplified graphics.** The scene asks for more tiles than fit in video memory, so some are replaced by similar ones. | 292 (asks for 1,064, and 624 fit), 279, 282, 331, 332, 347, 349 and others | `ferramentas/converter.py` | `testes/juizes/juiz_cenas.py` |
| **People can show in front of very dark parts in foggy scenes.** There the dark tiles are cut out so the moving fog shows, and a cut-out tile cannot hide anybody. About 500 tiles that a character can reach, out of 661,911 in the whole game. | 209 to 218, 220, 226, 241, 242, 344 | `ferramentas/cena_grande.py` (`escuras`) | `testes/juiz_cobre.py` |
| **Color steps between squares of 8 dots** where the SNES has a smooth change: the same SNES color falls on two near colors, one in each palette. | 279 (grass), 196 and 264 (cave edges), weaker in others | `ferramentas/cores.py`, `ferramentas/cena_grande.py` | none yet |
| **The front edge of an elevator shows over its frame.** On the SNES the frame hides it. | 127 | `ferramentas/cena_grande.py` | `testes/juizes/juiz_cenas.py` |
| **The fog comes back 20 to 30 frames early** after a spell. | the 14 scenes with fog and battles | `src/camada3.c` | `testes/juizes/juiz_golpes.py` |
| **The pictures of each era in the last battle.** After "Time warp", and in the flashes at the end, the SNES shows a place of each era behind the enemy. They are ready, but they need 5 KB more than the cartridge has left. To see them, build with the variable `ERAS=1` and free that space. | 479 | `ferramentas/eras.py`, `src/eras.c` | none yet |
| **Marks of sleep, poison and confusion** do not appear over the characters, and the bosses fall without their long effect. | battles | `src/batalha.c`, `src/efeito_tela.c` | `testes/juizes/juiz_golpes.py` |
| **The battle window can open with a few wrong tiles** for half a second, when there are many enemies. Seen in a video of version 1.0.4, and we have not found the cause. In a crowded battle, about once in a minute or two, the top of the window is also missing for one frame. | battles with four or more enemies | `src/batalha.c` | none yet |
| **The night fair: floor and lamps.** The stones are slightly less blue than on the SNES, and a little under half of the lamps shine at half brightness. Lighting more of them needs more tiles than fit in video memory. | 80, 81 | `ferramentas/fino.py` (`mancha`, `acende`) | `testes/juizes/juiz_cenas.py` |
| **Colors that turn another shade.** The orange floor turns brown, the pink sky turns purple, the green of the flowers in one mountain scene turns yellow (in the others it was fixed in 1.0.6), the brown columns of the throne room turn gray, and the dark sea of the End of Time is a purer blue (the stone, the door and the floor there were fixed in 1.0.6). The ground of the night party of Ayla's village is still grayer and more dotted. | 204, 301, 205, 206, 280, 464 | `ferramentas/refina.py` | `testes/juiz_imagem.py` |
| **World maps.** Mode 7 rocks a little more yellow, blocks of 8 dots in some shadows, black squares where mountain meets sea in 600 A.D. The names of the places are white and stay in front of the clouds; on the SNES they are light gray, and the clouds pass over them. | maps 1, 3 and 7 | `ferramentas/mapas/` | `testes/juizes/juiz_mapas.py` |

## Scenes to look at

What the judges accused when the whole game was measured, on version 1.0, by kind. The later versions fixed a few of them, so run `python testes\judge.py` on a scene before you work on it. A scene can be in more than one line. Some are only two pictures taken at different moments: look before you fix.

- **drawing** (60): 21 28 46 60 84 86 126 145 176 198 203 207 244 245 246 260 262 263 265 280 292 332 347 349 363 366 377 379 392 393 394 395 415 416 422 424 432 442 443 444 445 446 449 457 458 464 467 473 474 479 481 482 483 484 485 493 495 497 498 500
- **color** (6): 28 86 198 203 207 347
- **scenery that should move** (33): 86 100 129 139 140 176 198 203 206 221 251 254 273 274 281 282 292 319 339 371 372 373 392 393 394 405 408 410 412 414 446 457 472
- **text** (4): 204 432 472 473
- **a character in another place or pose** (33): 1 5 12 21 32 72 80 115 116 120 130 137 138 139 155 165 206 217 229 232 245 284 286 311 318 334 342 414 416 423 426 460 469
- **sound** (4): 80 96 433 475
- **scene exit** (4): 107 348 350 456

## What you can feel

| What | Where to change it | Judge |
| --- | --- | --- |
| **Speed of the busiest scenes**: 205 loses one frame in three; 496, one in ten; 27, one in twelve; 280, one in fifteen; 500, 450, 167 (Magus's Castle) and 494, one in twenty or a little more; 89 (the bridge at night), 202, 66, 85 (the portal at night), 165 and 267, one in thirty or forty. The other scenes lose less than that, and most of them lose none. On the world map of 12000 B.C., more than one frame in four. In the heaviest scenes, the people around you change pose fewer times per second (the picture moves instead of being drawn again). In battle, an attack shows about 30 frames per second (the speed of the fight is right). The Mega Drive processor does more work per frame than the SNES one, because the scroll, the tiles and the sprites of this game are built by the program. | `src/main.c`, `src/tela.c`, `src/rola.c`, `src/objetos.c` | `testes/mede_atraso.py` |
| **Black screen 0.7 to 1 second longer when entering** scenes 6, 8, 92 to 95 and 439. In 482 of the 496 scenes measured, the difference is at most 10 frames. | `src/main.c` | `testes/mede_atraso.py` |
| **In the heaviest scenes, the movement appears one frame (1/60 of a second) after the SNES.** The engine starts the next frame before the finished one is shown (`aperto`, in `main.c`): without that, these scenes stutter. The entrance of the Fair is one of them. | `src/main.c`, `src/tela.c` | none yet: compare the picture with and without the button, from the same saved state |
| **The menu opens slower than on the SNES.** | `src/menu_tela.c` | `testes/juiz_menus.py` |
| **Songs that lost their modulation** (the slow change of volume between channels): 17, 52, 71, 74 and 75. | `ferramentas/som/toca_md.py` | `testes/juiz_ouvido.py` |
| **Songs that are still far from the SNES**: 37, 50 and 55 (the judge gives them more than 10, and the average of the 82 songs is 5.5), and 53, a steady wind that plays about 12 decibels too quiet. In song 18, the bell of the opening, a faint buzz stays at the end of each ring. | `ferramentas/som/escolhas.json`, `toca_md.py` and `aditiva.py`, in the same folder | `testes/juiz_ouvido.py` |
| **Pitch of a song changed by the script** (command `EC` 85, scene 178). Only the tempo changes. | `ferramentas/roteiros.py`, `src/som.c` | `ferramentas/cobertura.py` |
| **Loading.** The SNES stays black longer, probably while it sends a song to its sound chip (scene 79, about 4 seconds). Here the song is already in the cartridge, so the next scene comes sooner. Not a defect. | | |

## What nobody checked

- A real console and a flash cartridge, beyond the title screen: a player posted a photo of it on a Sega Nomad with a Mega EverDrive Pro. We used two emulators.
- A television at 50 Hz. The clock and the length of a battle were compared at 50 Hz in the emulator only.
- The whole story from start to end in one go. The judges enter each scene on its own.

## Ideas

- **small** Run `report.cmd` on another computer and tell us what is missing from the guide.
- **small** Play a chapter and write down the scene number (test mode shows it) of anything that looks wrong.
- A smaller ROM: the end of `out\build\22.txt`, the last step of the build, shows how much each bank of the cartridge uses.

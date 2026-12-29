# Continuing the port

Thank you for wanting to go further! The whole game is already ported: all 512 scenes, the battles, the menus and the songs. What is left is making it closer to the SNES. This page says how the pieces fit, and how to change one. The [technical guide](TECHNICAL_GUIDE.md) explains how each piece was built, with formulas and numbers. If you are new here, read [HOW_IT_WORKS.md](HOW_IT_WORKS.md) first: it explains the ideas in plain language. Build the game first ([HOW_TO_USE.md](HOW_TO_USE.md)). What is left to do is in [ROADMAP.md](ROADMAP.md); how to send a change is in [CONTRIBUTING.md](CONTRIBUTING.md). All commands run inside `jogo\`.

## The idea

The SNES game is translated, not imitated. Three kinds of work, each with its own way:

| What | How | Where |
| --- | --- | --- |
| Rules: menus, battle, enemy behavior, world map, battle moves | A program reads the 65816 code of your ROM and writes C or 68000 code that does the same. Nobody types a formula by hand. The result is generated on your PC and never goes to GitHub | `menu_regras.py`, `regras.py`, `golpe_motor.py`, `mapas/mundo_regras.py` |
| Data: maps, graphics, colors, scripts, texts, enemies, songs | Converted from the ROM into what the Genesis reads | `converter.py`, `cena_grande.py`, `roteiros.py`, `golpe_dados.py`, `som_banco.py`, `mapas/` |
| Drawing, video memory, sound driver | Written by hand for the Genesis, in C and 68000/Z80 assembly | `src/`, `motor_som/` |

What the original does is never decided by eye: a **judge** plays both games side by side and compares.

## The build, step by step

`python build.py --list` shows the steps. Each writes its messages to `out\build\`. `build.cmd --from N --to M` runs only some. The long one is the scenes: it works in groups, in parallel (`CTMD_PROCESSOS` sets how many), and keeps each finished group in `out\`, so a change to one scene redoes one group. A change in `cena_grande.py`, `refina.py`, `cores.py` or the other files listed in `arquivo_grupo()` (in `converter.py`) redoes all of them. A change in any other file of the converter, such as `converter.py`, `fino.py` or `rom.py`, is not noticed: delete `out\grupo_*.pkl` first.

## Try a scene

```
python testes\try_scenes.py 84,100
```

It converts only those scenes in a folder of their own, builds a small ROM and compares each one with the SNES. Nothing in your build changes. Two scenes take two to three minutes the first time.

To read the original script of a scene, with the texts: `python ferramentas\ver_roteiro.py 84`.

## The scene list

`GRUPOS` in `ferramentas\cenas_feitas.py`. Scenes in the same parentheses share one set of colors, which is what the places of one map need. Every scene number is there, and only there. The list has all 512, in 178 groups.

## The judges

```
python testes\judge.py            all the scenes
python testes\judge.py 5,8,120    only these
```

| Judge | What it compares |
| --- | --- |
| picture and colors | Our screen against the SNES at up to 4 places of each scene, and how far it is from the best the Genesis can show |
| tone, flash, checkerboard | A color pulled to one side; a flash when entering; dots where the SNES has none |
| characters | Who is on screen, where, which pose, which colors |
| moving scenery | Every animated tile, and its rhythm |
| texts | Every line of every scene |
| story | 30 seconds of each scene at each moment of the story: who moves, who speaks, what starts |
| smooth areas, blinking | A big area that lost its drawing and became one color; an area that blinks only on our side |
| tint | The color of the whole screen at the peak of each light effect of the scripts |
| camera, menu | The camera follows as in the original; the menu opens and closes. `nao abriu` (did not open) in a scene with a long conversation is not proof of a defect: this judge does not look at the SNES, so look there first |

`out\TRAVA.txt` is the verdict. A scene is ready only when every judge compared it and none refused it. The pictures of both games are in `out\judge\fotos`: look at them, a number does not see everything.

## Add or fix a script command

The scenes run the original scripts. `ferramentas\roteiros.py` translates each one: a command with the same operands goes through (`FAZ`), the others have an `elif` in `Traduzido`. `src\roteiro.c`, function `comando()`, runs them: one `case` per command; `SEGUE(n)` skips `n` bytes and goes on in this frame, `CEDE(n)` ends the object's turn.

`python ferramentas\cobertura.py` lists what each scene asks for and the port does not do. The build stops when that list grows.

## Find a defect

- Hold **C** while turning on to begin at any scene, place and point of the story (`src\oficina.c`). Position 0, 0 uses the first exit of the scene.
- If the game hits an error, the screen shows the version, the checksum of the ROM, the scene, the point of the story, the registers and the stack. Look for the addresses in `out\symbol.txt`: the name with the largest address below is the function. The screen is the MD Debugger that comes with SGDK; `src\boot\sega.s` adds our line.
- A judge that finds nothing is not proof by itself: it must have measured this ROM. They erase what they measured from the previous one before starting.

## Memory of the console

The Genesis has 64 KB. The fixed part ends at the symbol `_bend` (in `out\symbol.txt`), which is `e0ff7540` in version 1.0.5. The rest is lent to the scenes, the menu and the Mode 7 parts, and at the fullest moment only about 20 bytes are left. So a few new variables in `src\` are fine, and a new table in memory is not: put it in the cartridge (`const`). When the memory runs out the game slows down or stops, with no message, so check `_bend` after any change in `src\`. The Mode 7 parts are the exception: the build stops if they no longer fit.

The program stack is another 2,560 bytes, and in the fullest scenes it comes within about 160 bytes of its end. If it goes past, the game breaks later and somewhere else. After a change in code that runs on every picture, check it with `testes\juiz_pilha.py`.

## Cartridge space

The game fills 15 MB, and 15 MB is the limit this project set for itself. The end of `out\build\22.txt`, the last step of the build, shows how much of each 512 KB bank is in use. Whoever adds something big has to save space somewhere else.

## If you work with an AI agent

This port was made with one (Claude Code). What worked: give it this file, one item of `ROADMAP.md` and the judge of that item; ask for the number before and after; refuse a fix that names a scene. The machine does the comparing, a person plays the result.

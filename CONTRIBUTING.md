# Contributing

Thank you for looking at this. The rule of the project is short: **the SNES game is the judge**. A change is right when the port is closer to the original than before, measured, and never because it looks better to someone.

## Before you start

1. Build the game once ([HOW_TO_USE.md](HOW_TO_USE.md)) and run `python testes\judge.py` in `jogo`. It plays both games side by side and writes `out\TRAVA.txt`, the list of what is ready and what is not, scene by scene.
2. Pick something from that list or from [ROADMAP.md](ROADMAP.md). The small ones are marked **small**.
3. Read [CONTINUING.md](CONTINUING.md): how the converter, the engine and the judges fit together.

## Rules for a change

- **Fix the rule, not the scene.** The converter reads rules from the ROM and applies them to the whole game. A line that only helps scene 87 is refused; find why scene 87 is different.
- **Take numbers from the ROM.** No table typed by hand from watching the screen, and no guess in the code. If you must guess, write `[SUPOSICAO]` beside it so that it is found.
- **Nothing may be lost in silence.** What the converter cannot do goes to its list of missing things (`cobertura.py`), and that list stops the build when it grows.
- **Show the test.** Say which command proves the change, with its result before and after. For the engine, also run `python testes\judge.py` on the scenes you touched.

## What never goes in

Nothing from the game: no ROM, pictures, music, text, saves, emulator states, and no code translated from the game (the build makes it on each PC and `.gitignore` keeps it out). `python check_repo.py` looks for all of it, and GitHub runs it on every pull request.

## Reporting a problem

Open an issue with the ZIP of `report.cmd`, the scene or the place, what the SNES does and what the port does. A picture of both helps most.

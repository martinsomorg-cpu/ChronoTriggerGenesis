# Third-party code in this repository

- `jogo/motor_som/`: a modified copy of the XGM2 sound driver of [SGDK](https://github.com/Stephane-D/SGDK), by Stephane Dallongeville, MIT license. What changed: the sampled sounds go through a mixer written for this project (three at once, each with its own volume, at 13.3 kHz, stored in half the size), and the music keeps its tempo when the game runs late. `jogo/ferramentas/motor_som.py` applies the changes during the build. License text: [jogo/motor_som/LICENSE-SGDK.txt](jogo/motor_som/LICENSE-SGDK.txt).
- `jogo/src/boot/` (`sega.s`, `rom_head.c`): from SGDK's project template (`sega.s` was written by Paul W. Lee and modified by Charles Coty and Stephane Dallongeville). Same MIT license: [jogo/motor_som/LICENSE-SGDK.txt](jogo/motor_som/LICENSE-SGDK.txt).

Everything else is under the MIT license in [LICENSE](LICENSE).

Not included (each user downloads them): SGDK itself, the libretro cores (Snes9x, Genesis Plus GX), BlastEm, Python, NumPy, Pillow and Java.

- The addresses and routine names in `jogo/ferramentas/menu_regras.json`, `jogo/ferramentas/mapas/*.json` and `jogo/ferramentas/regras_exec.json` were found with the help of [ChronoRET](https://github.com/ThisIsAkill/ChronoRET), a commented disassembly by Akill (MIT license). Its text is not included.
- The world maps are compressed in the [ZX0](https://github.com/einar-saukas/ZX0) format, created by Einar Saukas. The compressor (`jogo/ferramentas/mapas/zx0.py`) and the decompressor (`jogo/src/abre.s`) were written for this project.
- The error screen of the game is the MD Debugger by Vladikcomper. It is part of SGDK, which `install.cmd` downloads; it is not in this repository.

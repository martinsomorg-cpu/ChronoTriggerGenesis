# Third-party code in this repository

- `jogo/motor_som/`: a modified copy of the XGM2 sound driver of [SGDK](https://github.com/Stephane-D/SGDK), by Stephane Dallongeville, MIT license. The change: the volume of the sampled sounds in the music (the sound effects do not change). License text: [jogo/motor_som/LICENSE-SGDK.txt](jogo/motor_som/LICENSE-SGDK.txt).
- `jogo/src/boot/` (`sega.s`, `rom_head.c`): from SGDK's project template (`sega.s` was written by Paul W. Lee and modified by Charles Coty and Stephane Dallongeville). Same MIT license: [jogo/motor_som/LICENSE-SGDK.txt](jogo/motor_som/LICENSE-SGDK.txt).

Everything else is under the MIT license in [LICENSE](LICENSE).

Not included (each user downloads them): SGDK itself, the libretro cores (Snes9x, Genesis Plus GX), BlastEm, Python, NumPy, Pillow, Java and Git for Windows.

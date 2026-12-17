# GenesisPortKit

An engine in C (SGDK 2.11) and a set of Python tools for porting an SNES RPG natively to the Sega Genesis / Mega Drive. It is not an emulator: the engine runs on the console and executes the game's original event scripts.

**There is no ROM and no game data in this repository.** No graphics, music, text or game tables. You bring your own ROM, dumped from your own cartridge, and the converters build everything from it on your PC. Some steps also need save states and captures of the original running in an emulator; one script (`make_captures.py`) makes them all from your ROM.

- **[HOW_TO_USE.md](HOW_TO_USE.md)**: what to install, where to put your ROM, how to convert, build, play and keep going. In Portuguese: [COMO_USAR.md](COMO_USAR.md).
- **[ROADMAP.md](ROADMAP.md)**: what is still missing, file by file, and how to check each item.
- **[PLANO.md](PLANO.md)**: the working plan, with the method, the recipes and what was learned along the way. It is in Portuguese, as are most code comments and file names.
- **[LICENSE](LICENSE)**: MIT. It covers our code only, not the game, not the ROM and not anything generated from it.

---

Em português: motor em C (SGDK 2.11) e ferramentas em Python para portar um RPG de SNES para o Mega Drive, a partir da ROM do próprio usuário. Não contém ROM nem material de jogo nenhum. Comece por [COMO_USAR.md](COMO_USAR.md).

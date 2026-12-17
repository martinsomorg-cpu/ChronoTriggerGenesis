# ChronoTriggerGenesis

An engine in C (SGDK 2.11) and a set of Python tools that port **Chrono Trigger** (SNES) natively to the Sega Genesis / Mega Drive, currently up to the end of the prologue. It is not an emulator: the engine runs on the console and executes the game's original event scripts.

**It is built for this one game.** The engine runs Chrono Trigger's own script commands, and the converters read its maps, text, compression and music formats, so another game would need most of it rewritten. What may help with other SNES-to-Genesis ports: the graphics and palette conversion, the bank switching past 4 MB, the tools that run the original and the port side by side and compare image and sound frame by frame, and the method in `PLANO.md`.

**There is no ROM and no game data in this repository.** No graphics, music, text or game tables. You bring your own ROM, dumped from your own cartridge, and the converters build everything from it on your PC. Some steps also need save states and captures of the original running in an emulator; one script (`make_captures.py`) makes them all from your ROM.

- **[HOW_TO_USE.md](HOW_TO_USE.md)**: what to install, where to put your ROM, how to convert, build, play and keep going. In Portuguese: [COMO_USAR.md](COMO_USAR.md).
- **[ROADMAP.md](ROADMAP.md)**: what is still missing, file by file, and how to check each item.
- **[PLANO.md](PLANO.md)**: the working plan, with the method, the recipes and what was learned along the way. It is in Portuguese, as are most code comments and file names.
- **[LICENSE](LICENSE)**: MIT. It covers our code only, not the game, not the ROM and not anything generated from it.

## Continuing with an AI agent

This port was built with an AI coding agent (Claude Code) running on the author's PC, and the repository is set up for that:

- Use an agent that can run commands on your machine (Claude Code, Codex or similar). A plain chat cannot build the ROM or run the checks.
- Point it at `PLANO.md` first: the ground rules, the recipes that already work and the lessons learned. It is in Portuguese, which is fine for the agent.
- Then give it one item of `ROADMAP.md` at a time. Each item says where to work and how to check it.
- Every change has a scripted check (frame-by-frame and sound comparison with the original, scene chains), so the agent can verify its own work.
- A human still has to play the result in an emulator and approve it: the checks catch numbers, not taste.

---

Em português: motor em C (SGDK 2.11) e ferramentas em Python que portam o Chrono Trigger (SNES) para o Mega Drive, a partir da ROM do próprio usuário. É feito para esse jogo só; para outros jogos servem o método e algumas ferramentas (gráficos, bancos, comparação com o original). Não contém ROM nem material de jogo nenhum. Comece por [COMO_USAR.md](COMO_USAR.md).

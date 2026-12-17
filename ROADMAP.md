# Roadmap

What is still missing in the port, as of December 2026. The prologue plays from power-on to its end (scene 8) without a failure, with every technique of the prologue; the items below are what is left. Each one says what is missing, where to change it and how to check it. `PLANO.md` (in Portuguese) has the detail, in section 10. The method is always the one in `HOW_TO_USE.md`, step 7: the same button presses on the original and on our ROM, then compare image, position and sound.

## After the prologue

- **A general reader for the effect scripts of the original.** Today each technique's effect is a recording, frame by frame (`jogo/ferramentas/efeitos_tec.py`, from `make_captures.py`). The original runs effect scripts through one interpreter: in Python first (`jogo/ferramentas/efeito_roteiro.py`, new), then in C in place of `src/efeitos_tec.c`. Check: the Python reader gives the same work memory as the original, frame by frame, for every technique. Run them up to 8 at a time and list only the ones that differ.

## Battle and menus

- **Hero figures on the use-item screen.** The original shows them; ours does not. Change `jogo/src/menu_jogo.c` and `ferramentas/menu_jogo.py` (the figures already exist for the technique and swap screens). Check: photo of the screen against the original's `menu/i_a*.sta`.
- **Swap and technique screens with the three heroes.** Today it is a fixed photo with one hero. Change `src/menu_jogo.c` and `menu_jogo.py`. Check: photos against `menu/troca*.sta` and `menu/tec_m.sta`.
- **A double technique shown greyed when the pair is not ready.** Ours only shows it when it is ready. Change `src/batalha.c` (the technique list, `TITULO_DUPLA`). Check: the technique list photo in a battle where only one of the pair is ready.
- **Rest of the battle load (140 to 220 late lines).** It is probably the battle itself [guess]. The swordsman in scene 132 still uses the single figure (a group of colors turning). Change `src/batalha.c` and `src/objetos.c`. Check: late frames measured over 1,500 frames of the scene 132 battle, against the last base.
- **The second message of the battle (`MSGS` in `ferramentas/batalha.py`).** Its photo shows the same enemy message as the first one, not the technique's description [guess: it should be the description]. Change the photo or the strip in `MSGS`. Check: the message strip of the technique in a battle on our ROM against the original.
- **Two techniques without rings.** The rings of one technique and the ring of one double are a background layer of the original that the Mega Drive does not add on top. Change `src/batalha.c` (a sprite or plane version). Check: technique photos against the original's.

## Scenes

- **The inn of scene 12.** Missing. Change `ferramentas/converter.py` (groups) and the scene's script path. Check: photos and positions against the original, the same buttons on both.
- **Scene 135 against the original.** Never compared. Check: the same buttons on both, photos and positions.
- **Light from the windows and the altar over the characters.** It works, but the tone is much weaker than on the original: the figure palettes lack the light colors (`ferramentas/luz.py`, `luz_ve` in `src/objetos.c`). Check: photos of scenes 129, 130, 132 and 198 to 202 against the original.
- **The box of scene 123.** It did not happen again in 45 positions. Check: walk the same 45 positions on both ROMs.
- **The fountain girl and the first hero cut off on the bridge.** These are open from part 5b. They need checking on BlastEm, with a window.
- **Old defects from the list in part 6 of the plan.** See `PLANO.md`.

## Music

- **Redo songs 69, 33 and 60.** Fix 12, 16, 43, 46 and 61 in the recipe without touching the approved ones. Make 22, 27, 41, 36 and 21 (scene 202 has no music today: song 21 is not in the ROM yet). Use `ferramentas/receita.py N` and the checker of each recipe. Check: by ear, plus the recipe's own checker.

## Building from the repository

- **Portal phases (`fases_portal.pkl`, optional).** `ferramentas/fases_portal.py` runs our ROM through the story with a route script that is not published (`out/t12.py`). Without the pkl the game still builds and computes the portal swirl at runtime, but the ROM is not byte-identical to ours. Fix: publish the route as a function in `fases_portal.py`. Check: `ferramentas/igual_rom.py` against a build that has the pkl.
- **The sound recordings cannot be byte-identical to ours.** They depend on the sound chip's history (echo buffer, timer phase). This covers the sound effects recorded in the fair and the intro song with the seagulls. A route other than ours, such as `make_captures.py`, records them a little differently. Check: by ear. `igual_rom.py` shows only the sound banks changing.

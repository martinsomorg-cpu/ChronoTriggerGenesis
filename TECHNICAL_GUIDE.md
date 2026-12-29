# Technical guide: how each piece was built

*Em português: [GUIA_TECNICO.md](GUIA_TECNICO.md)*

[HOW_IT_WORKS.md](HOW_IT_WORKS.md) tells the story in plain words. This guide is the other half: the formulas, the data formats, the budgets in cycles and the mistakes, with enough detail for you to do the same in **your own project**, with another game or with none.

It starts with **Mode 7 on a Mega Drive with no helper chip**, which is what people ask about the most, and there is a [small example that you can build and drive](examples/turning_floor/), with nothing of the game inside.

**How to read it**

- Numbers starting with `0x` and addresses are hexadecimal. A "line" is a line of the TV; a "picture" is one full image of the TV (60 per second).
- *In theory* means added up from the instruction times in the 68000 manual. *Measured* means read inside an emulator (Genesis Plus GX, and BlastEm where it says so). Nothing here was measured on a real console.
- The names in the code are in Portuguese. The ones you will meet the most: *giro* = turn, *anel* = ring, *pista* = road, *túnel* = tunnel, *relógio* = clock, *raio* = ray, *fileira* = row, *quadro* = picture, *forma* = layout, *sombra* = shadow, *faixa* = strip, *liga / desliga* = turn on / off, *acha* = find, *regras* = rules, *juiz* = judge.

## Contents

1. [Mode 7 without Mode 7](#1-mode-7-without-mode-7)
   - [What the SNES does](#11-what-the-snes-does) · [What the Mega Drive gives you](#12-what-the-mega-drive-gives-you) · [Which engine for which scene](#13-which-engine-for-which-scene)
   - [Engine A: a floor that turns](#14-engine-a-a-floor-that-turns) · [Engine B: a road that does not turn, at 60](#15-engine-b-a-road-that-does-not-turn-at-60) · [Engine C: a loose object](#16-engine-c-a-loose-object-that-turns-and-grows) · [Engine D: the tunnels](#17-engine-d-the-time-tunnels) · [The map seen from above](#18-the-world-map-seen-in-perspective)
   - [Where the camera comes from](#19-where-the-camera-comes-from) · [Use it in your project](#110-use-it-in-your-own-project) · [What did not work](#111-what-did-not-work-and-what-is-still-different)
2. [Translating the program of a SNES game](#2-translating-the-program-of-a-snes-game)
3. [Scenery and colors](#3-scenery-and-colors)
4. [Keeping 60 pictures per second](#4-keeping-60-pictures-per-second)
5. [Sound](#5-sound)
6. [More than 4 MB](#6-more-than-4-mb)
7. [Judges: how to know that it is right](#7-judges-how-to-know-that-it-is-right)

---

## 1. Mode 7 without Mode 7

### 1.1 What the SNES does

In Mode 7 the video chip has one flat picture of 1024 × 1024 dots. For each dot of the screen it calculates which dot of the picture to show, with four numbers (a matrix) and a center:

```
picture x = A·(screen x − cx) + B·(screen y − cy) + cx
picture y = C·(screen x − cx) + D·(screen y − cy) + cy
```

With `A = D = S·cos` and `B = −C = S·sin`, the picture turns and stretches. `S` is the **scale**: how many dots of the picture go by for each dot of the screen (the SNES writes it with 256 = 1).

That alone gives a flat sheet. The floor appears when the program **changes the four numbers on every line** of the TV: near the horizon `S` is large (a lot of floor fits in one line), near your feet it is small. The chip does the calculation for every dot, for free. The main processor only prepares a table with one matrix per line.

### 1.2 What the Mega Drive gives you

The video chip of the Mega Drive has nothing of this. What it does have:

| What | How we use it |
| --- | --- |
| A horizontal scroll **for each line** | moves each line on its own, without drawing it again |
| A vertical scroll that can be changed **in the middle of the picture** | repeats a line: calculate one, show two or three |
| An interrupt at the end of a line that you choose (H-int) | the moment to make that change |
| Fast copy from RAM to video (DMA), good only in the pause between two pictures | sends the finished drawing |
| Shadow mode | dark tones that do not use up colors |

And the budget, in a console of 60 pictures per second, with a screen 256 dots wide:

- The 68000 has about **128,000 cycles** per picture (262 lines of 488 cycles).
- In the pause between pictures, the DMA sends about **167 bytes per line**, and the pause has 38 lines: some 6 KB at most, with the processor stopped while it copies.
- A floor of 256 × 168 dots has 43,008 dots. That leaves **3 cycles per dot** to do it at 60. The fastest instruction of the 68000 takes 4.

So a full floor, dot by dot, 60 times per second, does not exist on this machine. Everything below is about choosing what to give up, scene by scene.

### 1.3 Which engine for which scene

| Scene | What moves in it | Engine | New pictures per second (measured) |
| --- | --- | --- | --- |
| Bike race, on the straight | the road only runs sideways; the camera tilts | **B**, lines that turn in a ring | 60 |
| Start of the race | the camera turns | **A**, floor drawn by program | 14.4 |
| Victory lap | the camera turns and rises | **A** | 16.5 |
| Lavos underground | turns, with fog | **A** | 18.9 |
| Endings, flights over the land | turns, any perspective | **A** | 19.9 to 20 |
| Shell of Lavos in space | one thing that turns and grows | **C**, loose object | 60 |
| Time tunnels | bands of light in perspective | **D**, scroll only | 60 |
| Epoch's clock | a background that waves | its own drawing, 112 rows shown 2 lines each | 18.7 |
| Map of 1000 A.D. from above | turns and moves away | a simpler version of A | changes only when the camera moves |

"New pictures" is only about the floor. In all of them the sky, the bikes, the letters and the needles go on moving at 60.

> The first rule we learned: **look at what the scene really does before writing an engine.** The race looks like the hardest one. But for almost all of it the camera does not turn, and a floor that does not turn can be done with almost no calculation.

### 1.4 Engine A: a floor that turns

Files: [`m7_giro.c`](jogo/src/m7/m7_giro.c) and [`m7_giro_a.s`](jogo/src/m7/m7_giro_a.s) (on the console), [`giro_tex.py`](modo7/ferramentas/giro_tex.py) (on the PC).

![What the formula gives and what the Mega Drive shows](examples/turning_floor/formula.png)

*On the left, the formula below calculated on a PC. On the right, the same camera on the Mega Drive, from the example of this repository.*

#### The camera

It is the camera of the SNES game: scale `K` (up to 255), angle (1024 = a full turn), line of the horizon `H`, the point of the floor it looks at `(x, y)`, and `h`, how far that point is from the bottom of the screen. This is the whole mathematics, in Python that runs:

```python
import numpy as np

def floor(T, K, h, angle, H, x, y, q0=24):
    """T: a picture of 512 x 512. Returns the lines of the screen from the horizon down."""
    a = angle * np.pi / 512; s, c = np.sin(a), np.cos(a); P = 223 + q0 - H
    sx = np.arange(256) - 128; out = []
    for r in range(224 - H):                        # r = lines below the horizon
        S = K * 255 / (r + q0)                      # scale of this line, 256 = one to one
        m = K * 4080 * (1 - P / (r + q0)) / 4096    # distance to the bottom line (negative = ahead)
        u = x - (h + m) * s - sx * S / 256 * c      # one step to the right walks (-cos, +sin) on the floor
        v = y - (h + m) * c + sx * S / 256 * s
        out.append(T[np.floor(v).astype(int) % 512, np.floor(u).astype(int) % 512])
    return np.array(out)
```

`q0` is how strong the perspective is: with 24, the line at the horizon has a scale of about 10 × `K`/256 and the bottom one, with `H` = 56, about 1.3 × `K`/256. The race program of the SNES uses the same division, `K·255 / (line + 24)`; we read it in the ROM and compared it with the matrix of each line in an emulator.

Two things in that code matter for everything that follows:

1. **Inside a line, the step never changes.** Each line of the floor is a straight walk across the picture, always by the same `(−S·cos, S·sin)`.
2. **All the lines walk in the same direction.** Only the length of the step changes, and where the walk starts.

#### First saving: fewer dots

The engine draws **128 dots per row** (each one is two dots wide) and **64 rows** instead of 168 lines. Each row is shown for 2 lines in the upper part (24 rows) and 3 in the lower part (40 rows): 24 × 2 + 40 × 3 = 168. That is 8,192 dots per picture instead of 43,008.

Why pairs of dots? In the Mega Drive, one byte holds **two neighboring dots** (4 bits of color each). If a dot of the floor is one byte, copying it is a single instruction, with no shifting and no joining.

#### Second saving: a program that writes itself

The classic way to walk across a picture with a slanted step adds two fractions and rebuilds an address for each dot. This is the loop of our world map in perspective, and it is a good one:

```
move.w  d0,d4            |  4   U
move.b  d1,d4            |  4   V
move.b  (a0,d4.w),(a1)+  | 18   read the picture, write the screen
add.l   d2,d0            |  8   next U, and the fraction of V
addx.b  d3,d1            |  4   next V
                         | 38 cycles per dot
```

But remember: inside a line the step never changes, and lines that are close to each other have almost the same step. So the path is the same, and only the starting point is different. Instead of calculating the path for each dot, the engine **writes it inside the instructions**:

```
move.b  12(a1),(a2)+     | 16
move.b  525(a1),(a2)+    | 16
move.b  781(a1),(a2)+    | 16
move.b  1294(a1),(a2)+   | 16
lea     28(a2),a2        |  8   jump to the next 8 x 8 tile
...
rts
```

`a1` is the middle of the row in the picture. The numbers 12, 525, 781... are how far from there each dot is. It is **18 cycles per dot**, less than half, and the numbers are only rewritten when the step changes.

That program lives in RAM (`giro_codigo`, 161 words): 16 tiles × (4 `move.b` + 1 `lea`) + `rts`. It draws **half** a row, 64 dots, and it is called twice. The step from the left edge to the middle is the same as from the middle to the right edge, so the same numbers serve both halves:

```
sub.w   d2,a1            | d2 = how far the picture walks in half a screen
jsr     giro_codigo      | left half
add.w   d2,a1
jsr     giro_codigo      | right half
```

#### Where do the numbers come from: one ray per picture

At the beginning of each picture, the engine walks **once** along the direction of the camera, in very small steps (half a dot of the picture), and writes down where it is. That is the ray, `giro_r[j]` = `(V << 8) + U` after `j` half dots:

```
move.w  d6,(a0)+         | write the position
add.w   d3,d1            | fraction of V
bcc.s   1f
add.w   d5,d6            |   one row down: +256 (or −256)
1:
add.w   d2,d0            | fraction of U
addx.w  d7,d6            |   d7 = 0: adds only what was carried
```

It is the old line-drawing algorithm, walking on a picture. Both fractions start at `0x8000`, one half, to round to the nearest dot. When they started at 0, the two halves of the screen moved away from each other and the floor had a beak in the middle.

Now, for a row of scale `S`, dot number `k` needs the entry `k·S` of that ray. To fill the program is to copy numbers from the ray to the instructions:

```
move.w  2j(a0),d(a3)     | 20 cycles: ray entry j → number of the instruction at d
```

And which `j`? It depends only on the scale. So the PC prepares **61 ready copies** of this filling code (`giro_variantes`), one for each whole step from 6 to 66 half dots per 16 dots of the row. Each copy fills 16 dots and has 102 bytes. The engine picks copy `n` or `n+1` for each of the 4 blocks of the half row, with an accumulator that decides when to use the larger one, and so gets the scales in between.

#### Third saving: rows that share the step

Filling the program costs 64 × 20 = 1,280 cycles, more than half of what drawing a row costs. Near your feet the scale changes little from one row to the next. So neighboring rows **share** one filling: 20 groups of 2 rows and 8 groups of 3. It is 28 fillings instead of 64, and the error at the edge of the screen stays below one dot. For the race, which has 72 rows, the PC chooses the groups by itself: it joins rows while the error at the edge is at most 6 dots.

#### The spiral: a picture with no edges

The floor of the race repeats. When the walk goes out of the right side of the picture, it must come in on the left. Checking that for each dot would ruin everything.

The picture is stored so that **row `v` starts where row `v−1` ends**. The address is `256·v + u`, and nobody cuts `u`: if it goes beyond 255, it falls into the next row of the memory, and that row begins with exactly the right dots, because the PC stored the picture slanted. Walking 256 dots to the side is the same as going down one row, and the camera calculation subtracts that slope. The horizontal turn costs nothing.

In the vertical direction, only the middle of the row is brought back into the picture, with an AND. Each half of the row then walks to one side only, up or down. The half that goes down finds a few extra rows stored after the end. The half that goes up, when it is too close to the beginning, starts one full turn further on, where the drawing is the same (`pula`, in the assembly).

#### Three sizes of the picture

Far away, a step can jump over 8 dots, and jumping makes the floor sparkle. So the picture is stored at 1/2, 1/4 and 1/8 of its size, and each group of rows uses the first one that fits (scale up to 512, up to 1024, and beyond). It is also what keeps the copies between 6 and 66.

A picture of 512 × 512 takes 64 + 16 + 8 KB (the smallest one is stored twice, side by side), plus the extra rows. The one in the example has 191 KB: its camera looks in every direction, a row can walk up to 130 rows up or down, and those extra rows are stored too. In the game, the PC calculates every view that the camera of each scene will have and stores **only the rows that some view reads**.

#### Showing a row for two or three lines

The drawing in video memory has 64 rows. The screen needs 168 lines. The vertical scroll says which line of the drawing appears on each line of the TV, so, to repeat a row, it goes back by one at the right moment. The line interrupt does it. This is all of it:

```
giro_hint_r:
    move.w  (a6)+,(a5)      | how many lines until the next one
    move.l  a4,(a5)         | "I am going to write the vertical scroll"
    move.w  (a6)+,-4(a5)    | the new value
    rte
```

Four instructions, because the drawing routine **gave up three registers** (`a4`, `a5`, `a6`) and leaves them ready for the interrupt. Nothing to save, nothing to load. When other code is running, a slower version enters in its place. In a layout with 64 rows there are about 104 of these per TV picture. At 116 cycles each, already with the entry of the interrupt, that is 12,000 cycles.

One detail that costs an afternoon: the chip only obeys a new counter value **one interrupt later**. So the table always carries the count two changes ahead, and the first interrupt of the screen only arms the next.

#### Two pictures, one switch

While one picture is on the screen, the next one goes to another place in video memory, a slice in each pause: 3 slices of up to 2,816 bytes (one picture has 8,192). That is why the limit is 20 pictures per second: 60 ÷ 3.

To switch, no map is rewritten. Plane B is 64 tiles wide, twice the screen, and has **both pictures side by side**. There are two complete tables of horizontal scroll, at `D800` and `DC00`: the first shows the left picture and the second is moved by 256 dots. Switching is writing **one register** (`0x8D`, the address of the table). The sprites of the new picture go in the same pause, so a sprite on the floor never slides.

#### Colors: a dot that is a pair

Each byte of the picture is a pair of colors, and it is the PC that chooses it. With 15 colors there are 120 different pairs. The palette is chosen already knowing that each dot will be a pair: the cost looks at the average of the two, punishes pairs with very different brightness, and gives more weight to the tone than to the brightness, because a brown road that turns gray is worse than one a little darker.

The scroll table also moves the odd lines by one dot. So the pairs do not become vertical stripes: they become a very fine checkerboard.

In the race, the floor uses **shadow mode**, and that has a story. We mixed two distant colors in a checkerboard to imitate the missing ones. Our judge of pictures compared averages of squares and approved everything. A person looked at it once and hated it. Shadow mode gives twice as many dark tones, neighboring dots can have almost the same color, and the checkerboard went from 8.3% of the 8 × 8 squares of the picture to 0.27%. The price: in shadow, white does not exist. The solution is a rule of the video chip: in shadow mode, the color 14 of a sprite (in palettes 0 to 2) is always shown at its normal brightness. The white of the picture is color 14. Around each white patch, the engine places sprites that are **copies of the floor itself**: everything stays the same, except the white, which lights up.

#### The bill

For one picture of the floor (64 rows, 28 groups):

| Part | Cycles, in theory |
| --- | --- |
| 64 rows: 2,376 to draw each one, about 370 to find its middle (two multiplications) | 176,000 |
| 28 fillings of the program | 53,000 |
| the ray (272 steps) | 8,000 |
| line interrupts during 3 TV pictures | 36,000 |
| processor stopped by the copies | 25,000 |
| **Total** | **298,000, or 611 lines** |

In the example, one picture takes **626 to 636 lines** (measured), out of the 786 lines of three TV pictures. The rest is left for the game.

### 1.5 Engine B: a road that does not turn, at 60

Files: [`m7.c`](jogo/src/m7/m7.c), [`m7_anel.s`](jogo/src/m7/m7_anel.s), [`pista.py`](modo7/ferramentas/pista.py).

On the straight, the camera only goes forward, and "forward" in this race is sideways on the picture. Each line of the screen always shows **the same row of the picture, always at the same scale**. Only the position changes, faster at the bottom and slower at the horizon.

So each line can be ready on the cartridge, **already stretched** for its distance. The PC makes them with the formula of the SNES (in the race, `K = 96 + H − 56`, so the camera also moves away as the horizon goes down). The 28 lines closest to the horizon also get darker, one step every 2 lines, as on the SNES. One lap of the road, 512 dots of the picture, becomes `512 · 256 / S` dots on that line, rounded to a multiple of 8.

On the screen, plane A is 256 dots wide and turns around: what goes out on one side comes in on the other. Each line is a **ring** of 256 dots with its own horizontal scroll. When the road moves 5 dots on that line:

1. the scroll of the line changes by 5;
2. the dots that left the screen are the place where the new ones will appear, and only those are written: 8 dots are 4 bytes, one single write to the video chip.

The position of each line comes from one multiplication: `position = (camera · dots in one lap) >> 16 + adjustment`. The camera is a 16-bit number that makes a full lap exactly when it overflows, and so it never needs to be cut.

The sizes: 96 entries, of which 23 are the single lines near the horizon and 73 are pairs of lines that share the position. It fills 22 rows of tiles. No drawing in RAM, no large copy: the processor writes straight to the video chip.

**When the camera tilts**, the horizon goes up or down, the scale of every line changes, and all of them have to be redone. That does not fit in one picture. There are 7 positions of the horizon (56, 61, 66, 71, 76, 82, 87), each one with its own lines. On the way from one to the other, up to 26 entries are replaced per picture, **right behind the beam of the TV**: the engine reads which line the TV is drawing and redoes the ones that have just been shown. For a few moments, some lines still have the scale of the previous position.

**The white marks of the road** are sprites tied to the floor, because the road is in shadow (the same reason as before). There is one set for each horizon.

**The rules of the race** (speed, boost, bumps, who wins) are not ours. They are the original program, [translated](#2-translating-the-program-of-a-snes-game). Compared with the memory of the SNES in three runs: 6,155 pictures, 0 differences.

### 1.6 Engine C: a loose object that turns and grows

Files: [`m7_objeto.c`](jogo/src/m7/m7_objeto.c), [`m7_objeto_a.s`](jogo/src/m7/m7_objeto_a.s).

The shell of Lavos floats in space, turning and growing, and has at most 48 × 48 dots. Here there is time for every dot, without pairs, at 60 pictures per second. The idea is the same as in engine A, a program written for each picture, but now two reads make a byte:

```
move.b  o(a0),d0         | left dot, from a copy with the color in the upper half
or.b    o(a0),d0         | right dot, from a copy with the color in the lower half
move.b  d0,(a2)+
```

The picture (128 × 128) is stored **twice**, one copy for each half of the byte. It takes twice the space and saves the shift. It receives the four numbers of the SNES matrix, as they are, and comes out as 4 sprites of 24 × 24.

### 1.7 Engine D: the time tunnels

Files: [`cena_tunel.c`](jogo/src/m7/cena_tunel.c), [`tunel.py`](modo7/ferramentas/tunel.py).

The tunnel looks like the most expensive effect of the game and is the cheapest one. On the SNES, each line shows a gradient that repeats, with a **fixed** scale, and only its position moves in waves. If the scale of a line never changes, it needs to be drawn only once.

- **Scale of each line:** `149479 / (|line − 111.5| + 9.9)`, with 256 = one to one. We found this formula by measuring the matrix of the SNES on each line.
- **When the scene opens**, the console draws the 224 lines, each one at its scale, with 7 steps of color and a 4 × 4 pattern that mixes them. It draws only half of the wave, from dark to light, 256 dots wide. The other half is the same drawing mirrored, by the map.
- **In each picture**, only the 224 values of horizontal scroll change: `peak − step · sine[((height + time) >> 3) & 63]`.
- **The colors** go from green to magenta and back in 256 pictures, by changing the palette.
- **The star in the middle** is on the other plane, stands still, and also only changes colors: 15 colors that walk along its rays.
- The SNES **adds** the two layers and divides by two. Here, both planes are in shadow mode, and that is the division.

The first version of this scene was a recording, with 609 KB, that changed the image 11.8 times per second. This one has about 12 KB and runs at 60.

### 1.8 The world map seen in perspective

File: [`persp.c`](jogo/src/persp.c).

It is the scene that shows where each place is on the map of 1000 A.D. It uses the 38-cycle loop shown above, with a picture 256 bytes wide: the high byte of the index is U and the low one is V. There are 128 × 112 dots of 2 × 2, and a line interrupt repeats each row.

It is slower than engine A, and that is fine. The camera also stands still, and then there is time to spare. So it has two qualities: while it moves, only half of the rows are calculated and each one is shown twice; when it stops, the picture is redone in full. The part of each row that falls outside the map is cut before it starts, with a division, and is not drawn.

### 1.9 Where the camera comes from

Moving the camera by eye would never be right. There were two ways:

- **When the SNES has a script**, we run it. The start and the victory lap of the race are small programs in the ROM, with orders such as "set the scale", "add 2 to the angle", "repeat 40 times, once per picture". [`roteiro.c`](jogo/src/m7/roteiro.c) carries out the same orders.
- **When it does not**, we measure. [`analisa.py`](modo7/ferramentas/analisa.py) runs the scene in an emulator with your ROM and writes down, for each picture, the matrix of the 224 lines. [`cenas.py`](modo7/ferramentas/cenas.py) takes the numbers apart (`S = √(A² + B²)`, and the angle by the arctangent of `B` and `A`), checks if it really is just turning and stretching, and finds the point it looks at. [`filme_md.py`](modo7/ferramentas/filme_md.py) turns that into five curves (scale, angle, x, y, height), made of straight pieces: "from picture `t` on, start at `v` and add `step` each time".

The curves are read by the clock of the TV, not by the count of drawn pictures. If one picture takes 3 and the next takes 4, the floor is still in the right place, and the scene lasts exactly as long as on the SNES.

The perspective does not have to be the one of the formula either: a layout can carry **any scale for each line** (`FormaLivre`, in `giro_tex.py`). The endings use it.

### 1.10 Use it in your own project

[`examples/turning_floor`](examples/turning_floor/) is a complete program, with 76 lines of C and 69 of Python, and nothing of *Chrono Trigger* in it. You walk on a floor, turn, move away and come closer, and there are balls standing on it.

![The example running](examples/turning_floor/turning_floor.png)

```
python examples/turning_floor/make.py                    the floor of the picture above
python examples/turning_floor/make.py my_picture.png     your picture, 512 x 512
```

It needs SGDK 2.11: `install.cmd` puts it in `ferramentas`, or point the `GDK` variable at yours. The ROM comes out in `examples/turning_floor/out/rom.bin`. In Genesis Plus GX it makes 20 new floors per second, with every button; in BlastEm we saw it start and draw correctly.

**The steps**, which you can follow in [`make.py`](examples/turning_floor/make.py) and [`main.c`](examples/turning_floor/main.c):

1. **The picture.** `T` holds a number for each dot and `rgb` the color of each number, from 0 to 31, like the SNES. Call `giro_tex.gera(name, T, rgb, views)`. `views` is a list of cameras (scale, height, angle, horizon, y): the converter stores only what they see. If your camera goes anywhere, give it many.
2. **The tables.** `giro_tex.tabelas((PISTA,))` writes the sine, the 61 filling programs and the layout of the 64 rows.
3. **Memory.** The engine asks for `m7_tela`, 18,432 bytes for the two pictures. It is your file `m7_memoria.h` that says how much. Counting its tables, the engine takes about 30,000 bytes of RAM, almost half of the console. It is the price of drawing in RAM with two pictures.
4. **Start:** `giro_inicio()`, then `giro_liga(picture, tile0, tile1, &giro_forma_pista, horizon)`. Each picture of the floor uses 256 tiles.
5. **For each picture:** change the camera and call `giro_quadro(&camera, sprites, count)`. It draws, queues the copy and comes back. If the previous picture has not gone yet, it waits.
6. **Something standing on the floor:** `giro_acha(&camera, x, y, &sx, &sy, &scale)` says where a point falls on the screen and how big it should be.
7. **To move forward**, add `sin(angle)` to `x` and `cos(angle)` to `y`.

**Video memory while it is on:** plane B at `E000`, sprites at `D000`, its two scroll tables from `D800` to `DFFF`. `video()`, in the example, shows how to set these addresses. Plane A is yours, but its vertical scroll follows the horizon.

**Traps we fell into, so that you do not have to:**

- **Never send an empty sprite list.** A DMA of zero is, for the chip, one of 128 KB. Send one sprite off the screen.
- **The horizon must be even.**
- **Compile with `-fno-lto`.** The assembly shares variables with the C, and the optimizer of the whole program does not see that.
- **Nobody else touches the line interrupt or the vertical scroll** while the engine is on. If you need to do something in each pause, use `giro_no_intervalo`.
- **Never turn the interrupts off near the top of the screen.** One late interrupt moves the whole floor by one line for one picture. We only saw it when a program checked 3,150 pictures in a row.
- **Measure the time by the TV** (`vtimer`), not by the number of floors drawn.

### 1.11 What did not work, and what is still different

Things we tried, measured and dropped. They may save you time:

| Idea | Why not |
| --- | --- |
| Pictures of the turning floor ready in the cartridge | The victory lap would take 7.1 MB. And, with some 5 KB per pause to send them, it would give the same 15 to 20 per second |
| Other palettes for different heights of the floor, changed in the middle of the screen | 4% less error, and it takes time from the drawing |
| One copy of the picture for each direction of the camera, with the pairs in the right order | 1.4 MB more, and the same measure |
| Mixing distant colors in a checkerboard | The average is right and the eye hates it |

**Still different from the SNES:** 14 to 20 floors per second instead of 60, dots of 2 × 2 or 2 × 3, and 15 colors where the road of the SNES has 45. We calculated the smallest error that this format could have, and most of what is left comes from the **age** of the picture (it arrives 2 to 4 TV pictures late), not from the drawing. So, if you want to improve this engine, more pictures per second is worth more than more dots.

---

## 2. Translating the program of a SNES game

Files: [`traduz_regras.py`](jogo/ferramentas/traduz_regras.py) (the translator), [`regras.py`](jogo/ferramentas/regras.py) (battles), [`menu_regras.py`](jogo/ferramentas/menu_regras.py) (menus), [`corrida_regras.py`](jogo/ferramentas/corrida_regras.py) (race), [`cpu.js`](jogo/ferramentas/regras/cpu.js) (the SNES processor in JavaScript).

The rules of a game (damage, decisions of the enemies, experience) are in its machine code. There are three ways to bring them: copy formulas from guides, which is incomplete; emulate the processor, which is too slow on a 68000; or **translate the machine code, instruction by instruction, once, on the PC**. We did the third. It gave about 65,000 lines of C.

**1. Follow the program.** We start from a few known entrances and follow every jump and call. In the 65816, the same bytes mean different things depending on two switches: `M` (the accumulator has 8 or 16 bits) and `X` (the same for the indexes). `REP` and `SEP` change them, `PHP` and `PLP` save and bring them back. So a function is not only an address, it is **address + M + X**: `f_C18006_10` is the routine at `C1:8006` when it is called with M = 1 and X = 0. The same routine can become two functions.

**2. Find the borders.** A list of addresses that are code separates code from data. Ours came from [ChronoRET](https://github.com/ThisIsAkill/ChronoRET), a commented disassembly by Akill. For a game without one, an emulator that writes down each address it executes would do. Tables of jumps are read up to where the next one begins. Then we say where to **cut**: calls that draw, play a sound or read the controller are replaced by calls to our own C.

**3. Find out what is really used.** Almost every instruction of the 65816 leaves notes behind (Z, N, C, V). Writing all of them in C would make the code much larger and slower. The translator goes through each function backwards and keeps, at each point, only what somebody will still read. The same goes for the registers.

**4. Write it.** An invented example, in the style of the output:

| 65816 | C |
| --- | --- |
| `LDA $10` | `A=RW(0x10);` |
| `CLC` | `C=0;` |
| `ADC $12,X` | `tv=RWX(0x12,X); tr=A+tv+C; A=tr&0xFFFF; Z=A;` |
| `STA $14` | `WW(0x14,A);` |
| `BEQ away` | `if(!Z)goto L_away;` |

`Z` keeps the value itself: "was it zero?" is answered only when somebody asks. The notes `N`, `C` and `V` of that `ADC` do not appear because nobody reads them.

**5. The memory, backwards.** The SNES keeps the small half of a number first, the 68000 the big half. If the memory of the SNES is stored **from the last byte to the first**, a 16-bit number is already in the order that the 68000 wants:

```c
#define RB(a) (*(M - (a)))                                /* 8 bits */
#define RW(a) ((a) & 1 ? two_bytes(M - (a)) : *(u16 *)(M - (a) - 1))    /* 16 bits */
```

The byte `a+1`, the big half, is at `M−a−1`, right before the byte `a`. `M` is an odd address, so when `a` is even one single read solves it. `M` stays in the register `a5` during all the rules.

**6. The memory, smaller.** The SNES has 128 KB of RAM, the Mega Drive has 64. The translator knows every address that the rules touch. Only the used stretches get a place, one next to the other, and for an address known on the PC, the place is calculated there and costs nothing in the game. If the program asks for an address without a place, the build stops and says which one.

**7. Smaller code.** In a SNES program, one routine falls into another or enters it halfway. Each entrance becomes a function, and the common part is repeated. [`junta_regras.py`](jogo/ferramentas/junta_regras.py) finds functions with the same ending and joins them, with a number that says where to enter. It also turns pushes and pulls of the SNES stack into ordinary variables.

**8. Prove it.** The same translation also comes out in **JavaScript**. On the PC, it runs side by side with `cpu.js`, which executes the original bytes, from the same memory. If one byte is different at the end, the test says which. It is how we compared 4,500 attacks, with no difference.

---

## 3. Scenery and colors

Files: [`cena_grande.py`](jogo/ferramentas/cena_grande.py), [`refina.py`](jogo/ferramentas/refina.py), [`cores.py`](jogo/ferramentas/cores.py), [`lugares.py`](jogo/ferramentas/lugares.py), [`rola.c`](jogo/src/rola.c).

**Three layers become two.** The header of each map says how the SNES mixes its three layers: which ones are on the screen, which ones are added or subtracted, and if the result is divided by two. The converter does that calculation for each dot. The third layer, when it is light or shadow, disappears into the colors of the other two.

**Colors are compared the way we see them.** All distances are in the CIE Lab space, not in RGB. And the steps of the Mega Drive are not equal: from measurements of the console, the 15 levels are

```
0  27  49  71  87  103  119  130  146  157  174  190  206  228  255
```

Normal colors use every other one (0, 49, 87, 119...). **Shadow mode uses the first half of the list, one by one**: almost twice as many dark tones. That is why it is worth so much in dark rooms.

**Choosing the palettes.** Each 8 × 8 cell of the screen can use one of 4 palettes in front, one of 4 behind, and be in shadow or not: 32 choices per cell. Two of the palettes are free for the scenery. The other two belong to the people and to Crono, and the scenery can use their colors too, but not change them. `refina.py` keeps changing one color of a free palette, calculates the best of the 32 for every cell, and keeps the change if the total goes down. The cost has three parts:

- the error of each dot;
- the error of the **average** of the cell, with weight 3. Without it, the same grass comes out in one tone in each cell and you see squares around things;
- the error in the **contrast between neighboring dots**, so that the texture does not become a flat patch.

**Colors that move** (water, fire) are not one color, they are a sequence. Each one is chosen as a whole, with a cost for the change between one state and the next. When we chose by the first state only, dots that should stand still blinked.

**Video memory as a map to be painted.** A big map has more different tiles than fit. Two tiles that can never be on the screen at the same time can share a place. That is the old problem of painting a map so that neighbors have different colors: the tiles are the countries, "can appear together" is the border, and the place in the memory is the color. The PC solves it once, for every position of the camera. In the game, the place of each tile is a table, and there is nothing to manage.

---

## 4. Keeping 60 pictures per second

Files: [`tela.c`](jogo/src/tela.c), [`rola.c`](jogo/src/rola.c), [`main.c`](jogo/src/main.c).

- **Do not leave work for the last moment.** When you walk, a new column of the map appears every 8 dots. Building it at once cost 65 to 150 lines in a single picture. Since the Millennial Fair already uses some 200 of the 262, that picture was lost: Crono stopped and jumped. Now the rows and columns around the screen are prepared before, a piece at a time. The plane has 64 × 32 cells and the screen only 32 × 28: there is room for that. The PC gives the tiles of the border places that nothing on the screen uses (only the fullest scenes go without this slack).
- **Prepare the copy, not only the data.** Asking SGDK for one copy took about 1,300 cycles, and a new row could ask for 24. Now the commands for the video chip are written ready in a list of our own: about 80 cycles each.
- **Do not wait standing still.** When a picture is ready before the TV finishes the current one, the calculations of the next one begin. What is left over in a light picture pays for a heavy one. A picture is only lost when the *average* does not fit.
- **The light picture.** With 30 people in the scene, drawing everybody again takes longer than one TV picture. So, in between, the game shows the previous picture **moved**: the scenery scrolls, the sprites go along with it, and Crono and his friends walk what they really walked. It is only an addition for each sprite. The eye follows movement much more than it follows the change of a pose.
- **Measure in lines of the TV.** Read the line counter before and after each part (`-DMEDE` turns this on). "It is slow" does not help. "Drawing people takes 113 lines in this room" does.

---

## 5. Sound

Files: [`spc.py`](jogo/ferramentas/som/spc.py), [`notas_rom.py`](jogo/ferramentas/som/notas_rom.py), [`timbre_auto.py`](jogo/ferramentas/som/timbre_auto.py), [`senos.py`](jogo/ferramentas/som/senos.py), [`aditiva.py`](jogo/ferramentas/som/aditiva.py), [`toca_md.py`](jogo/ferramentas/som/toca_md.py), [`efeitos_md.py`](jogo/ferramentas/som/efeitos_md.py), [`motor_som/`](jogo/motor_som/).

**1. Let the original play.** The sound of the SNES is a program for its own processor, the SPC700. `spc.py` runs that program on the PC and writes down everything it sends to the sound chip: `(second, register, value)`. There is no need to understand how the game stores its music. From this list, `notas_rom.py` puts each note together: when it begins, when it is released, which sample, pitch, volume of each side, envelope, echo.

**A trap in the samples.** A SNES sample is packed in blocks, and each block is unpacked *from the last two values of the previous one*. When a sample reaches its end and jumps back to the loop, the chip does not begin again: it goes on from the values it has. In almost every sample the second loop comes out equal to the first. In four of this game (104, 106, 107 and 108, the wind and the sea) every loop comes out different, and that is what makes a breath of wind out of a few milliseconds of data. Unpack them once, repeat that piece, and you get a metallic whistle. That was our mistake until version 1.0.4. Now `dsp.py` and `amostras.py` keep unpacking until the state repeats. If you write a SNES sound tool, check this one against a real emulator.

**2. Look for the instruments.** The YM2612 makes sound with 4 oscillators that change one another, connected in 8 ways. `timbre_auto.py` takes a sample, plays it at the pitch of the note, and measures the strength of each harmonic up to 9 kHz. Then it breeds candidates: 2,400 at first, 45 generations, keeping the closest ones, mixing and changing them a little. The distance is in decibels, weighted by how the ear hears, and it counts half of the filter of the console: that way it does not sound shrill in an emulator without the filter, nor muffled on a console. The same sample gets a different sound every 4 semitones, because a piano does not have the same harmonics at both ends.

Two kinds of instrument escape from that search, because it assumes that the tones of a note are 1, 2, 3... times the note.

- **`senos.py`** drops that idea. It starts from the recipe we have and from another made of four pure tones, changes them hundreds of times, and lets the "ear" of item 7 decide. It keeps the new one only when it is clearly closer, in the whole instrument.
- **`aditiva.py`** is for the bell of the opening. Its tones are about 1.46, 2.17, 3.0, 3.95, 5.0 and 6.1 times the note. The song has only 4 notes and the chip has 24 oscillators, so each note gets 6 pure tones, each with its own volume and its own fall. The four oscillators of a channel can only be at whole multiples of one frequency, so the program searches for the way to share the 24 tones that goes least out of tune: 1.4 hundredths of a semitone on average. One more detail, about the end of each ring. The converter of the first Mega Drive models adds a small fixed step to every sound that is not silent, so a very quiet channel comes out louder than asked, and with a buzz. We measured up to 9 dB in the tail of the bell. So the program calculates how much the step will add and asks for that much less, and it puts the four tones that last longest in the same channel, so that the other five can go silent early.

**3. The envelopes.** The speed at which a note dies in the YM2612, in decibels per second, for a rate `R` from 0 to 63, already with the pitch:

```
0.09375 · 17755.7 / 2^(11 − R/4) · (0.5, 0.625, 0.75, 0.875)[R mod 4]
```

(`R/4` without the fraction; checked in an emulator, with an error of up to 3%). On the SNES side, the fall is a curve down to 1/8 of the volume, and from there a straight line to silence. Using only the curve left notes that never died.

**4. Who plays what.** The music has up to 8 voices and the chip has 5 FM channels (the sixth gives its place to the recorded sound), 3 square waves and a noise. `toca_md.py` goes through the song note by note, keeping the 40 best arrangements alive. Each thing has a price: cutting a note that is still sounding, losing a note, changing the instrument of a channel, playing in a channel that imitates it badly. What suffers most, per KB, becomes a recording. The choice is made by instrument, as long as it fits, so that a melody does not jump between a recorded and a synthesized sound.

The noise of the two consoles is not the same. The SNES sends out the whole 15-bit register, and that takes away the low sounds; the Mega Drive sends one bit, which has all of them. In a cymbal nobody notices. In the two songs of the sea, where the noise *is* the song, the low sounds were up to 18 dB too loud, so there each wave is a recording (`MAR`, in `toca_md.py`). A recording at 13,300 samples per second ends at 6,600 Hz, and the sea of the SNES goes far above that, so the noise of the chip plays along, very quiet and at its highest setting, only to fill the top (`BRISA`).

A recorded sound cannot change its volume in the middle. A wind that grows for 18 seconds would come in late and already loud, so it starts again at each step of 3 dB. In a breath of wind, nobody hears the seam.

**The point where the song repeats** deserves a test of its own. A recorded sound leaves one picture early, to arrive on time. When a beat was exactly at the point of the repetition, it stayed on the wrong side of it, and played only the first time. Rounding does the same: a note that begins a fraction of a picture before that point belongs to the repetition, and if it is rounded to the picture before, it is lost, on any channel. We had both mistakes, in 35 songs, and a comparison of the first seconds of each song never sees them. And the command "go back" costs one picture: count it, or each repetition gets 17 ms longer.

**If you use XGM2, look at how it lowers the volume of the synthesizer.** The driver of SGDK 2.11 adds the attenuation to the total level of each oscillator, which is right, and also to its sustain level, which is not: in the chip, the sustain level is a point of the envelope and does not depend on the volume. With an instrument that only starts to fall after that point, a note played at low volume never falls. We found it because the first ring of the bell got louder when it should fade: at half volume it came out 2.7 dB louder, and not 6 dB lower. The fix changes one instruction and has the same size and the same time ([`motor_som.py`](jogo/ferramentas/motor_som.py), `updateSLRRFast`).

**5. The echo.** The Mega Drive has none. The volume of the note plus its echoes is calculated for each moment, and the note on the chip follows that curve.

**6. On the console.** The driver is XGM2, from SGDK, changed by us: 3 recorded channels at 13.3 kHz, now with a volume each, through tables of 256 bytes. The main change was the clock: one sample every 268.8 cycles of the Z80, with each path of the program counted to take the same time. The original lost 31 to 40 samples per second inside our game.

**7. Effects.** For each one, several versions are made (three cuts of the recording, with and without the noise of the chip, square waves) and compared with the exact sound of the SNES, in 40 bands, every 10 thousandths of a second. The closest one stays. For effects without an end, the program looks for the point where the sound repeats itself best.

**8. Listen to everything again.** [`juiz_ouvido.py`](jogo/testes/juiz_ouvido.py) plays the 82 songs in the finished ROM and compares each one with the SNES. An average hides exactly what bothers the ear most, so two things have their own number: `tom` (we whistle where the SNES blows) and `chia` (we hiss where the SNES sings). With it, the converter's settings were chosen by a tournament: every song was made in five ways, and the closest one stayed.

---

## 6. More than 4 MB

Files: [`cartucho.py`](jogo/ferramentas/cartucho.py), [`bancos.c`](jogo/src/bancos.c).

The 68000 of the Mega Drive sees 4 MB of cartridge. With the bank switching that Sega used in *Super Street Fighter II*, these 4 MB are 8 windows of 512 KB, and the program chooses what appears in 7 of them.

| Window | Address | What is there |
| --- | --- | --- |
| 0 and 1 | `000000` | code, heroes, letters: always there |
| 2 to 5 | `100000` | the current scene |
| 6 | `300000` | the song that is playing: the sound processor reads it all the time |
| 7 | `380000` | the sound effect that is playing |

**The trick that saved the C code:** bank `N` can only be shown in window `2 + N mod 4`. It looks like a limitation, but it means that the address of everything is known when the program is compiled. The pointers of C are simply right, with no conversion. Before using a scene, it is enough to call its banks.

Very large files (music, recordings) do not go through the compiler. They are glued into the ROM afterwards, in the holes that were left, and the compiler only receives their addresses.

Two warnings. A copy to video memory **cannot cross a 128 KB border** of the cartridge. And emulators recognize this kind of cartridge by its header, each one in its own way: that is why the build makes two files, with only the first line changed.

---

## 7. Judges: how to know that it is right

Files: [`jogo/testes/juizes/`](jogo/testes/juizes/), [`modo7/ferramentas/juiz.py`](modo7/ferramentas/juiz.py).

A judge runs both games in emulators, from the same moment of the story and with the same buttons, and compares. What we would tell our past selves:

1. **Start by the memory, not by the picture.** The position of each character is a number in the RAM of both games. Comparing numbers gives a clear answer.
2. **An average is blind.** Comparing averages of 16 × 16 squares approved a horrible checkerboard and a sky that should move and stood still. For each thing the eye complains about, make a measure for that thing: checkerboard, blocks, saturation, something that stopped.
3. **Compare with neighbors in time.** If the picture of the SNES that looks most like yours is the one from 3 pictures ago, your scene is late, even if the error looks small.
4. **Test the judge with something wrong.** A judge that never refuses is not telling you anything. Run it on an old version with a defect you know: it has to complain.
5. **Calculate the best possible result.** Knowing how far you are from the SNES is not enough. Knowing how far you are from **the best that this console could do** tells you if it is worth going on.
6. **Look at it. And play.** All the judges approved a Millennial Fair that dragged, because none of them came in through the door and ran.

---

## Want to go on?

- [HOW_IT_WORKS.md](HOW_IT_WORKS.md): the same journey, in plain words, with the parts that are not here (story, battles, menus).
- [`jogo/FILES.md`](jogo/FILES.md): what each file does.
- [ROADMAP.md](ROADMAP.md): what is still different from the SNES.
- [Discussions](https://github.com/martinsomorg-cpu/ChronoTriggerGenesis/discussions): ask, correct us, show what you made.

If you use any of this in a project of yours, we would love to know.

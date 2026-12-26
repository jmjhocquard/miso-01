# Technical notes

## How he is made

There is no hand-made file at the start. Scripts write the shape, the surfaces, the skeleton and the moves into a `.blend` that you can open and edit.

| Script | Role |
|---|---|
| `scripts/build/form.py`, `fields.py` | The shape as distances: bulb, stalk, arms, hands, feet, bowl, ladle. Everything else measures against it |
| `scripts/build/cage.py` | One continuous mesh of quads laid over that shape, with loops round eyes, mouth, shoulders and fingers |
| `scripts/build/parts.py`, `bowls.py` | Ladle, bean, food, eyes; the drawings of the eight bowls |
| `scripts/build/paint.py`, `maps.py` | Where the red ran, and the colour, relief and gloss of every surface |
| `scripts/build/model.py`, `look.py` | The Blender scene: meshes, materials, light |
| `scripts/anim/rig.py` | Joints and weights |
| `scripts/anim/puppet.py`, `clips.py` | The solver that moves him, and the 70 moves in words he understands: *look there, rim, wave, yawn* |
| `scripts/anim/bake.py`, `check.py` | Every frame of every move, and the check of all of them |
| `scripts/build/export.py`, `pack.mjs` | Models, maps and moves for the page and for download |
| `scripts/build/actions.py`, `reopen.py` | The Blender file that people take away; opens the GLB again and compares |
| `scripts/build/plates.py`, `sheet.mjs`, `thumbs.mjs`, `zips.py` | Pictures, character sheet, parcels |

The solver is plain Python with numpy and knows nothing about Blender. Blender, the page and the checks all read the same frames, so there is only one truth about a pose.

### Build him yourself

You need Blender 5.3, Node.js 22 or newer, Python 3.14 and a Bash shell (Git Bash on Windows). This was built on Windows 11 with an AMD card. Other systems have not been tried.

```bash
export BLENDER=/path/to/blender     # add CPU=1 to work without a graphics card
cd site && npm ci --ignore-scripts && cd ..
sh scripts/build/miso.sh                 # surfaces, body, moves, files for the page
cd site && npm run dev              # leave it running: the little films are taken from the page
sh scripts/build/renew.sh                # films, pictures, parcels
```

## Checks

`scripts/anim/check.py` walks through every frame of every move on the finished body. One unit is 18.1 cm. No limit has been loosened to let a move pass: a move that failed was changed.

| What | Limit | Worst found |
|---|---|---|
| Hand, arm or belly in the wall of the bowl | 1.2 mm | 1.1 mm, Worried |
| Hand or arm in his own body | 1.1 mm | 0.8 mm, DropBean |
| Foot in the bottom of the bowl or in the table | 0.7 mm | 0.4 mm, DiveIn |
| Belly or hand in the table | 1.4 mm | 0.1 mm, Trip |
| A standing foot moves over the table, from frame to frame | 0.5 mm | 0.4 mm, FallBack |
| A hand misses what it reaches for | 1.1 mm | 0.0 mm |
| The ladle misses its place | 2.2 mm | 1.3 mm, Stir |
| Ladle, neck and cup, in the bowl | 0.7 mm | 0.1 mm, Stir |
| Ladle, neck and cup, in his body | 1.1 mm | 0.6 mm, HopOut |
| Stalk in the bowl | 0.7 mm | 0.0 mm |
| Stalk in his body | 1.1 mm | 0.2 mm, Serve |
| Tofu, leek or seaweed in the wall of the bowl | 0.7 mm | 0.0 mm |
| Tofu, leek or seaweed in an arm | 0.7 mm | 0.2 mm, Applause |
| Tofu, leek or seaweed in his belly | 1.1 mm | 1.1 mm, Stir |
| A piece in the broth changes its speed from one frame to the next | 3.6 mm | 3.1 mm, Serve |
| An arm turns from one frame to the next | 46° | 29°, FallBack |
| A hand turns from one frame to the next | 60° | 55°, Hop |
| An arm changes its speed from one frame to the next | 22° | 22°, Shy |
| The eyes turn aside | 23° | 23°, Tiptoe |
| An arm is longer than at rest | 4 % | 4 %, Nibble |
| A leg is longer than at rest | 65 % | 61 %, PeekIn |
| Start and end differ from the place they have to meet | 0.3 mm | 0.1 mm, FallAsleep |

A second check, `scripts/anim/touch.py`, does in Blender what the first cannot do with plain shapes. It lays the real skin on every frame and measures it against the real meshes of eyes, lids, ladle, bean, bowl, belly, legs, the other arm and the pieces in the broth; the ladle and the pieces also against the bowl and his body, and every piece against the bean, the ladle and the other pieces. The skin may give 1 mm on hard things and half of that on the face; nothing may go into an eye. No move has a finding.

The first check also compares the beginning and the end of each move, joints and swimming pieces, with the place it has to meet, and the page compares again (`web/tests/moves.test.ts`): each joint within .0005 of the solver, each end within one millimetre, and nothing faster than a fall from his own height.

What the numbers do not see, eyes have to. Every move was also looked at as a row of pictures from two sides.

## Models

| File | Triangles | Size | Notes |
|---|---|---|---|
| `miso-01.glb` | 101,868 with the bowl and its broth | 20.0 MB | For any program: glTF 2.0, textures inside, 96 joints, 70 animations, real size. One extension, which a program may ignore (`KHR_materials_clearcoat`) |
| `miso.glb` (page) | 85,220 | 750 KB | Meshopt compression, no pictures inside |
| One bowl (page) | 16,576 | 93 KB, maps apart | Fetched when it is chosen |
| 70 moves (page) | | 2.0 MB | One small file each, fetched when needed |

**Not in the models:** the light under the skin, the live broth, drops, steam, the controls. In other programs the broth is a still surface and he looks harder than he does here.

## Website

Astro builds three static pages. TypeScript, three.js, GSAP and Tailwind CSS do the rest; there is no framework in the browser.

- **First words, then him.** The page is complete without 3D: every part has a still picture of him, taken from the same camera. The live figure is loaded after the page has been painted and takes the place of the still one.
- **One figure, one canvas.** The canvas is fixed behind the words. Each part of the page has a place for him, a camera, a light and something to do (`web/src/page/acts.ts`).
- **Own move files.** `pack.mjs` writes each move as differences between frames, in whole numbers, compressed. `web/src/toy/moves.ts` unpacks it in the browser, and `player.ts` decides what comes next: [STATES.md](STATES.md).
- **Broth.** A net of 56 by 56 heights moved by the wave equation, 120 times a second. The wall and his body throw waves back. His belly pushes it, drops hit it, a finger draws through it, and no broth is made or lost. Splashes are a crown of drops on ballistic paths and a thin sheet that tears; each drop that falls back makes its own ring. It is an approximation: it cannot foam or spill over the rim.
- **Skin.** Light wraps past the edge of the shadow and turns warm on the way. The red has a clear coat and becomes orange where it is thin. The ladle lets light through.
- **Bowls.** Eight sets of maps on one shape. Changing the bowl lets the new glaze run down over the old one.
- **It rests.** Nothing is drawn while the tab is hidden, while he is out of sight, or while he holds still. If pictures come too slowly, the resolution goes down in steps.
- **It fails quietly.** Without WebGL 2, without scripts, after a broken download or a lost graphics context the still pictures stay, and the Studio plays its little films instead.
- **Numbers on the pages** come from the files, and unit tests count again.

### Measured

26 December 2026, on the finished page, served by the same computer (Windows 11, 16 processor cores, Radeon RX 9070 XT, 60 pictures a second at most). Other programs were using the card and the memory at the same time. No network is in these times, and no phone was measured. WebKit for Windows is a test build without Safari's way of showing pictures and says little about Safari. `npm run preview`, then `node tools/measure.mjs chromium` measures again.

| | Chromium | Firefox | WebKit |
|---|---|---|---|
| Landing, loaded until he is live, 1440 × 900 | 3.9 MB | 3.3 MB | 3.4 MB |
| Landing, loaded when it was read to the end | 6.1 MB | 6.1 MB | 6.2 MB |
| First words, ms | 292 | 315 | 113 |
| Largest thing on the first screen, ms | 292 | 315 | 252 |
| He is live, ms | 1055 | 3718 | 1441 |
| Movement of the layout (CLS) | 0.0015 | 0 | 0 |
| Time between two pictures while scrolling, ms, middle / 95 % | 16.7 / 16.8 | 16.7 / 16.7 | 30 / 42 |
| The same at 390 × 844, three points per pixel | 16.7 / 16.7 | 16.7 / 16.7 | 44 / 65 |
| The same in the Studio during a jump | 16.7 / 16.8 | 16.7 / 16.7 | 37 / 47 |
| Work for one picture in the Studio, ms, middle / 95 % | 1.5 / 3.8 | 2 / 3 | 1 / 2 |
| Triangles, draw calls | 211,962, 20 | 211,962, 20 | 211,962, 20 |

### Tests

`npm run test:unit` runs 229 tests: the 70 moves against the solver, the player from any move into any other, broth, files and numbers. `npm run build && npm run test:e2e` runs 52 scenarios in a browser. `SOFT=1` draws on the processor, for computers without a graphics card.

26 December 2026, on the finished page: Chromium and Firefox 52 of 52 each, WebKit 51 of 51, Playwright's simulated Android phone and simulated iPhone 40 of 40 each. The rest is left out on purpose: the way of the Tab key through the links in WebKit, mouse, keyboard and wide screens on a phone. A simulated phone is a small window with touch on this computer, not a phone. 229 of 229 unit tests.

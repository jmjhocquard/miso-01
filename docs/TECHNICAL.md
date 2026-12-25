# Technical notes

## How he is made

There is no hand-made file at the start. Scripts write the sculpt, the rig, the clips and the materials into a `.blend` that you can open and edit.

| Script in `scripts/build/` | Role |
|---|---|
| `skin.py` | One continuous mesh of quads for bulb, stalk, eyelids, mouth, arms and hands. Arms and bulb are one smooth form, blended before the mesh is laid over it, so there is no seam to hide |
| `props.py` | Bowl, soup, ladle, cord, bean, pod, tofu, leek, seaweed |
| `rig.py`, `pose.py`, `grip.py` | Bones, weights, controls, poses. `grip.py` closes a hand on the rim until palm and finger pads touch |
| `roll.py` | How a bowl without feet moves: tilted on the edge of its ring, turning, never sliding |
| `slosh.py` | The soup |
| `clips.py`, `curves.py`, `arms.py`, `anim.py` | The keys of the clips, the springs that answer them, the way of the hands along the rim, and the actions in Blender |
| `uv.py`, `textures.py`, `lookdev.py` | Layout, maps, materials, light, cameras |
| `export.py`, `glb.mjs`, `glb_release.mjs` | Models for the site and for download |
| `strings.py` | What each control of the rig does to the skeleton, for the pose lab |
| `box.py` | His box: board, print, tray, and whether he fits |
| `plates.py`, `making.py`, `breakdown.py`, `playblast.py` | Pictures, pictures of how he is made, films |
| `trace.py` | Heights of body, hand, ladle and bean through one clip, from the exported model |

### Build him yourself

You need Blender 5.3, Node.js 22 or newer and a Bash shell (Git Bash on Windows). This was built on Windows 11 with an AMD card. Other systems have not been tried.

```bash
export BLENDER=/path/to/blender     # add MISO_CPU=1 to work without a graphics card
cd site && npm ci --ignore-scripts && cd ..
sh scripts/build/toy.sh build check export
sh scripts/build/toy.sh strings box
sh scripts/build/toy.sh plates film      # the slow part
```

## Soup

The soup fills a ring between a round body and a round bowl. In such a ring it can only swing in certain shapes, each with its own speed. The six slowest are kept, each a damped pendulum with two directions. The bowl's acceleration and tilt push them, and so does a finger. What this gives:

- **The amount stays the same.** The waves add up to zero over the surface, and the level rises by exactly what the body pushes aside when he sinks.
- **The same result at any frame rate.** It always moves in steps of a 120th of a second, however many pictures the screen shows, and a long pause is not made up for.
- **One soup in two places.** Blender bakes the clips with `slosh.py`, the site calculates live with `slosh.ts`. A test holds both to the same recorded values.
- **Tofu, leek and seaweed** float on the surface, drift, tilt with it, and keep away from skin and wall.

It is an approximation. It cannot break, splash or foam. The drops in the clips are animated by hand on ballistic paths.

## Checks

| Check | What it measures |
|---|---|
| `cage_check.py` | No defective edge, no thin quad, blunt fingertips |
| `clip_check.py` | Every frame of every clip on the finished meshes: hands in the rim at most .0065 (1.2 mm on a toy of 18.1 cm), nothing through the wall of the bowl, soup below the lip, floating pieces outside skin and wall, bean in its ladle, joints without jumps |
| `glb_arms.py`, `glb_pieces.py` | The same for arms, hands and what floats in the soup, in the exported model, without Blender |
| `roll_check.py` | The ring stays on the floor or is clearly in the air, and it does not slide |
| `slosh_check.py` | The soup against formulas and against the copy on the site |
| `strings_check.py` | The pose lab: every string at both ends, and 3,600 random mixtures of the fourteen that move bowl, body and hands; arms against bowl and body |
| `contact_check.py`, `lid_check.py` | Grips, and eyeballs behind their lids |
| `glb.mjs` | Every joint of the exported model against Blender, and the Khronos validator |

Worst values in the exported model over all 2,388 frames, in units of the scene (1 = 18.1 cm):

| | Measured | Limit |
|---|---|---|
| Hand or forearm in the rim | .0059 (1.1 mm), `Rock`, `Sink` and `Sulk` | .0065 |
| Floating piece in his skin | .0024 (0.4 mm), `Serve` frame 83 | .0045 |
| Floating piece in the wall | none touches it, nearest `Startle` frame 57 | .0015 |
| Joint of the site's compressed model against Blender | .00047 (0.09 mm), `Wonder` frame 44 | .0005 |
| Arm in the rim, poses of the pose lab | .0059 (1.1 mm) | .0065 |
| Khronos validator, both models | no errors, no warnings | none |

## Models

| File | Triangles | Size | Notes |
|---|---|---|---|
| `miso_01.glb` | 80,580 | 8.1 MB | For any program: plain glTF 2.0, no extensions, PNG colours of Red miso, 17 cm tall at rest |
| `miso.glb` (site) | 80,580 | 3.1 MB | Meshopt compression, no pictures inside |
| `miso_01_box.glb` | 4,180 | 1.3 MB | The box alone, without him, no extensions |

The two of him have 75 bones and all eighteen clips, and no morph targets. The maps of the site are separate WebP files, in two sizes.

**Not in the models:** light under the skin, the glaze that turns lighter where it is thin, the live soup, the controls, the studio. In other programs the soup moves as it was baked into the clips, and he looks harder than he does here.

**Why no KTX2:** the maps hold distances and shares, not pictures. Block compression damages both, and all of them together take 0.6 MB.

## Website

Astro builds four static pages. TypeScript and three.js do the rest; there is no framework in the browser.

- **The first page loads no 3D.** What moves there are animated AVIF pictures with a clear ground, filmed from the playground frame by frame (`tools/moves.mjs`, `tools/stills.mjs`, `tools/sheets.mjs`). They are fetched when they come into sight or under a finger. Where a browser cannot show them, still pictures stand in. This includes visitors who asked for reduced motion or for less data.
- **The playground** (`src/playground`, `src/stage`) loads model and maps after the page has been painted and shows how far it is. A **state machine** decides what he does next: [STATES.md](STATES.md). Clips play in one `AnimationMixer`; an interrupted clip is faded, a finished one leaves no weight behind.
- **The pose lab** does not use the mixer. It plays the recorded ways of 27 strings (`src/stage/strings.ts`), see [RIG.md](RIG.md#the-strings-of-the-pose-lab). A unit test compares it with the Python version that was measured against the bowl.
- **Colours by mixing.** The maps say how much of each colour lies where. A bath is a list of colours in `editions.json`, which Blender reads too. Materials, lamps and inspection views change numbers in the same shader and can be left without a trace; a test compares the pictures before and after.
- **Soft skin without subsurface scattering.** Light wraps a little past the edge of the shadow, most of it in red.
- **Contact shadows** come from eight invisible balls that follow the skeleton.
- **It rests.** Nothing is drawn while the tab is hidden or while he holds still.
- **It fails quietly.** Without WebGL 2, without scripts, after a broken download or a lost graphics context, the playground says what happened and shows a picture. The other pages do not need any of it.
- **Numbers on the pages** come from the files: `tools/facts.mjs` counts in the model at every build, `box.py` measures the box, and unit tests compare them again.

Addresses for testing: `playground/?light` (the version for phones), `?debug`, `?act=hop`, `?bath=edamame`, `#pose`, `#dress`, `#inspect`.

### Measured

One Windows computer with a Radeon RX 9070 XT, window 1440 x 900, picture 2366 x 1479, 25 December 2026. Other programs were using the same card. Milliseconds: middle value / 95 % of all pictures are faster than this. 16.7 ms is the pace of a 60 Hz screen.

| Browser | Loaded | He is there after | Between two pictures, he hops | Between two pictures, scrolling | Work for one picture |
|---|---|---|---|---|---|
| Chromium | 4.8 MB | 1.9 s | 16.7 / 16.8 | 16.7 / 16.8 | 1.2 / 2.5 |
| Firefox | 4.8 MB | 4.5 s | 16.7 / 16.7 | 16.7 / 16.7 | 2.0 / 3.0 |
| WebKit for Windows | 4.8 MB | 1.8 s | 37.0 / 45.0 | 16.0 / 30.0 | 1.0 / 2.0 |

The first page needs no 3D: .5 to .8 MB at the start and 1.8 to 2.6 MB once everything has been looked at. Its largest picture stands after .1 to .3 seconds, and nothing jumps (CLS 0). The longest gap while scrolling was a single one of 150 ms in Chromium.

One picture takes 35 draw calls and 161,078 triangles, shadows included. WebKit for Windows is a test build without Safari's way of showing pictures and says little about Safari. It is slower the more pixels it gets, and slower again while the card is busy: an earlier build of the page took 25 to 27 ms there with the card free. No phone was measured. The files came from the same computer, so the times do not include a network. `node scripts/tests/measure.mjs chromium` measures again.

### Tests

`npm run test:unit` checks soup, strings, shadows, states and the numbers on the pages. `npm run build && npm run test:e2e` runs 35 scenarios in a browser. `SOFT=1` draws on the processor, for computers without a graphics card.

25 December 2026, on the finished page: Chromium and Firefox 34 of 34 each, WebKit 33 of 33, Playwright's simulated iPhone and simulated Android phone 30 of 30 each. The rest is left out on purpose: touch on a computer, mouse and keyboard on a phone, a window enlarged four times on a phone. A simulated phone is a small window with touch on this computer, not a phone. 34 of 34 unit tests.

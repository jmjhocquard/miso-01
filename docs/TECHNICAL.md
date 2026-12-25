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
| `plates.py`, `playblast.py` | Pictures and films |

### Build him yourself

You need Blender 5.3, Node.js 22 or newer and a Bash shell (Git Bash on Windows). This was built on Windows 11 with an AMD card. Other systems have not been tried.

```bash
export BLENDER=/path/to/blender     # add MISO_CPU=1 to work without a graphics card
cd site && npm ci --ignore-scripts && cd ..
sh scripts/build/toy.sh build check export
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
| `contact_check.py`, `lid_check.py` | Grips, and eyeballs behind their lids |
| `glb.mjs` | Every joint of the exported model against Blender, and the Khronos validator |

Worst values in the exported model over all 1,560 frames, in units of the scene (1 = 18.1 cm):

| | Measured | Limit |
|---|---|---|
| Hand or forearm in the rim | .0062 (1.1 mm), `Serve` and `Sink` | .0065 |
| Floating piece in his skin | .0039 (0.7 mm), `Serve` frame 38 | .0045 |
| Floating piece in the wall | .0013 (0.2 mm), `Serve` frame 32 | .0015 |
| Joint of the site's compressed model against Blender | .00047 (0.09 mm), `Dip` frame 44 | .0005 |
| Khronos validator, both models | no errors, no warnings | none |

## Models

| File | Triangles | Size | Notes |
|---|---|---|---|
| `miso_01.glb` | 80,964 | 7.1 MB | For any program: plain glTF 2.0, no extensions, PNG colours of Red miso, 18.1 cm tall |
| `miso.glb` (site) | 80,964 | 2.3 MB | Meshopt compression, no pictures inside |

Both have 75 bones and all twelve clips. The maps of the site are separate WebP files, in two sizes.

**Not in the models:** light under the skin, the glaze that turns lighter where it is thin, the live soup, the controls, the studio. In other programs the soup moves as it was baked into the clips, and he looks harder than he does here.

**Why no KTX2:** the maps hold distances and shares, not pictures. Block compression damages both, and all of them together take 0.6 MB.

## Website

Astro builds a static page. TypeScript and three.js do the rest; there is no framework in the browser.

- **One figure for the whole page.** The canvas moves from chapter to chapter with the text. Scrolling turns him like a turntable and moves the camera. It never plays with his body.
- **A state machine** decides what he does next: [STATES.md](STATES.md).
- **Colours by mixing.** The maps say how much of each colour lies where. A bath is a list of colours in `editions.json`, which Blender reads too.
- **Soft skin without subsurface scattering.** Light wraps a little past the edge of the shadow, most of it in red.
- **Contact shadows** come from eight invisible balls that follow the skeleton.
- **It rests.** Nothing is drawn while he is out of sight or the tab is hidden.
- **It fails quietly.** Without WebGL 2, without scripts, after a broken download or a lost graphics context, the page keeps its text and shows pictures.

Addresses for testing: `?light` (the version for phones), `?debug`.

### Measured

One Windows computer with a Radeon RX 9070 XT, window 1440 x 900, picture 2366 x 1479, 25 December 2026. Other programs were using the same card. Milliseconds: middle value / 95 % of all pictures are faster than this. 16.7 ms is the pace of a 60 Hz screen.

| Browser | Loaded | He is there after | Between two pictures, he hops | Between two pictures, scrolling | Work for one picture |
|---|---|---|---|---|---|
| Chromium | 4.3 MB | 1.4 s | 16.7 / 16.7 | 16.7 / 16.7 | 1.3 / 1.7 |
| Firefox | 4.1 MB | 4.3 s | 16.7 / 17.0 | 16.7 / 33.3 | 2.0 / 4.0 |
| WebKit for Windows | 4.4 MB | 1.9 s | 46.0 / 51.0 | 33.0 / 55.0 | 1.0 / 2.0 |

One picture takes 35 draw calls and 161,846 triangles, shadows included. WebKit for Windows is a test build without Safari's way of showing pictures and says little about Safari. It is slower the more pixels it gets, and slower again while the card is busy: an earlier build of the page took 25 to 27 ms there with the card free. No phone was measured. The files came from the same computer, so the times do not include a network.

### Tests

`npm run test:unit` checks soup, shadows and states. `npm run build && npm run test:e2e` runs 30 scenarios in a browser. `SOFT=1` draws on the processor, for computers without a graphics card.

25 December 2026, on the finished page: Chromium, Firefox and WebKit 29 of 29 each, Playwright's simulated iPhone and simulated Android phone 28 of 28 each. The rest is left out on purpose: touch on a computer, mouse and keyboard on a phone. A simulated phone is a small window with touch on this computer, not a phone. 23 of 23 unit tests.

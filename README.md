# MISO / 01

**[Meet MISO in your browser](https://jmjhocquard.github.io/miso-01/)**

An original designer toy: a sleepy garlic bulb that grew its own soup ladle. When it nods off, the ladle hits it on the head. Eighteen centimetres of not being impressed, sculpted, rigged and animated in Blender, and playable on the web.

![MISO glancing sideways at its olive carton](web/public/gallery/packshot-1920.webp)

On the website you can turn the toy, wake it, make it jump, change its face, paint and light, look at it closely and open its box.

| | |
|---|---|
| ![MISO from the front, hand on belly](web/public/gallery/hero-1280.webp) | ![The honey-coloured ladle with one bean](web/public/gallery/detail_ladle-1280.webp) |
| ![The open hand](web/public/gallery/detail_hand_open-1280.webp) | ![The back, with a drip of paint and a printed mark](web/public/gallery/detail_back-1280.webp) |

## Downloads

All files are in the [latest release](https://github.com/jmjhocquard/miso-01/releases/latest).

| File | What it is | Size |
|---|---|---|
| `miso_01_mobile.glb` | Compressed model (Meshopt, WebP): 58,250 triangles, all poses and moves | 1.1 MB |
| `miso_01.glb` | Plain glTF 2.0 model: 128,970 triangles, all poses and moves | 5.3 MB |
| `miso_01.blend` | The scene for Blender 5.3: rig, materials, studio, carton | 41 MB |
| `miso_01_loop.mp4` | The six-second loop, 1080 x 1350, 24 frames per second | 3.2 MB |
| `miso_01_pictures.zip` | All stills at full size | 52 MB |

Please read the [artwork terms](LICENSE-ARTWORK.md) first. In short: look, learn and play in private, but do not publish or sell them.

## What is in this repository

| Folder | Contents |
|---|---|
| `scripts/` | The toy, written down: Blender scripts that build the sculpt, rig, prints, carton, animation and pictures, and the tests that measure them |
| `web/` | The website: TypeScript, React, React Three Fiber, Vite |
| `docs/` | [The design](docs/DESIGN.md) and [technical notes](docs/TECHNICAL.md) |

## Run the website

You need Node.js 22 or newer.

```bash
cd web
npm ci --ignore-scripts
npm run dev
```

Tests: `npm run test:unit`, and `npm run build && npx playwright install && npm run test:e2e` for the browsers.

To build the toy itself, see [the technical notes](docs/TECHNICAL.md#rebuild).

## What has been tested

| What | How | Result |
|---|---|---|
| Sculpt, rig and animation | 157 states measured: every frame of the loop, all poses and faces | all limits met |
| The tests themselves | 29 faults planted on purpose | all 29 reported |
| Models | Khronos glTF Validator 2.0.0-dev.3.10 | 0 errors, 0 warnings |
| Models | Opened in Blender 5.3 and compared with the master in every pose | at most 0.39 mm apart on an 18 cm toy |
| Website | Playwright in Chromium, Firefox and WebKit at desktop size | passed |
| Website | Tablet, Android phone and iPhone sizes | passed, **emulated** on a desktop computer |
| Accessibility | axe-core in every view, keyboard, reduced motion, no WebGL | passed, no problems found |

Not tested: real phones and tablets, Safari on a Mac or iPhone (WebKit is its engine, but not the same program), screen readers, and game engines. Automatic checks cannot prove that a site is accessible to everyone.

## Licence

The website's program code is under the [MIT licence](LICENSE). The character, its models, pictures, film, carton and the scripts that generate them are not: all rights are reserved, with the permissions in the [artwork terms](LICENSE-ARTWORK.md). Fonts and packages by other people are listed in the [credits](CREDITS.md).

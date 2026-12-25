# MISO / 01

**[Visit MISO in his bath](https://jmjhocquard.github.io/miso-01/)**

An original designer toy: a garlic bulb taking a very long hot bath in its own soup. The stalk that grows out of his head became a ladle, and in the ladle lies the last soybean. He has a bowl, no feet, and nowhere to be. Sculpted, rigged and animated in Blender, and alive on the web.

![MISO turns his head and looks at you over the rim of his bowl](web/src/assets/plates/plate-visitor.jpg)

The website has four pages: he is [introduced](https://jmjhocquard.github.io/miso-01/), you can [sit with him](https://jmjhocquard.github.io/miso-01/playground/) and pull his strings, read [how he got into the bowl](https://jmjhocquard.github.io/miso-01/process/), and see [who and what made him](https://jmjhocquard.github.io/miso-01/credits/).

| | |
|---|---|
| ![Close view of the edge between red glaze and pale skin](web/src/assets/plates/matter-dip.jpg) | ![Cloudy soup with tofu, leek and seaweed](web/src/assets/plates/matter-broth.jpg) |
| ![His box: one huge half-closed eye folded round the corner, and MISO beside it](web/src/assets/plates/box-both.jpg) | ![The skeleton of the figure inside a clear body](web/src/assets/plates/making-bones.jpg) |

## Downloads

All files are in the [latest release](https://github.com/jmjhocquard/miso-01/releases/latest).

| File | What it is | Size |
|---|---|---|
| `miso_01.glb` | glTF 2.0 model with eighteen clips, for any 3D program | 8.1 MB |
| `miso_01_box.glb` | His box, as a model of its own | 1.3 MB |
| `miso_01.blend` | The scene for Blender 5.3 with rig, clips, materials, lights, cameras and box | 5.6 MB |
| `miso_01_film.mp4` | Three clips as a film | 4.1 MB |
| `miso_01_pictures.zip` | 38 pictures at full size: plates, details, box, how he is made | 82 MB |

Please read the [artwork terms](LICENSE-ARTWORK.md) first. In short: look, learn and play in private, but do not publish or sell them.

## What is in this repository

| Folder | Contents |
|---|---|
| `scripts/build/` | The toy, written down: scripts that make sculpt, rig, soup, clips, materials, models and pictures |
| `scripts/tests/` | The scripts that measure him |
| `web/` | The website: Astro, TypeScript, three.js |
| `docs/` | [Design](docs/DESIGN.md), [rig](docs/RIG.md), [what he does next](docs/STATES.md), [technical notes](docs/TECHNICAL.md) |

Earlier versions are kept under their tags: [`v3.0.0`](https://github.com/jmjhocquard/miso-01/tree/v3.0.0), one long page, and [`v2.0.0`](https://github.com/jmjhocquard/miso-01/tree/v2.0.0), the standing figure with ears and clogs.

## Run the website

You need Node.js 22 or newer.

```bash
cd site
npm ci --ignore-scripts
npm run dev
```

Tests: `npm run test:unit`, and `npm run build && npx playwright install && npm run test:e2e` for the browsers. How to build the toy itself is in the [technical notes](docs/TECHNICAL.md#build-him-yourself).

## What has been tested

- **The site:** 35 scenarios in Chromium, Firefox and WebKit and in two simulated phones (iPhone, Android), all passed on 25 December 2026. They cover the four pages, all movements, the pose lab, looks and materials, pictures taken, memory, keyboard, reduced motion, automatic accessibility checks, and pages without 3D or scripts. 34 unit tests for soup, strings, shadows, states and the numbers on the pages.
- **The model:** no error and no warning in the Khronos glTF validator. Arms, hands, soup and everything in it were measured against bowl and skin in every frame of all eighteen clips, and in 3,600 random mixtures of the strings that move bowl, body and hands. The site shows the same shape as Blender to within a tenth of a millimetre (he is 17 cm tall).
- **The Blender file** opens in Blender 5.3.1 with all clips, the box and nothing missing.
- **The box:** he fits, measured with the exported model: 1.3 cm of air on either side, 0.7 cm above. It is a drawing; no box and no figure has been made.
- **Speed:** 60 pictures a second in Chromium and Firefox on a computer with a strong graphics card. [All numbers](docs/TECHNICAL.md#measured).

Known: seen exactly from the side, the eye that is nearer to you is only a slit.

Not tested: real phones and tablets, Safari on a Mac or iPhone (WebKit is its engine, but not the same program), screen readers, game engines, and whether he could be made as an object. Automatic checks cannot prove that a site is accessible to everyone.

## Licence

The website's program code (`web/`, without its pictures and models) is under the [MIT licence](LICENSE). The character, its models, pictures and film, and the scripts that generate them are not: all rights are reserved, with the permissions in the [artwork terms](LICENSE-ARTWORK.md). Fonts and packages by other people are listed in the [credits](CREDITS.md).

# MISO / 01

**[Visit MISO in his bath](https://jmjhocquard.github.io/miso-01/)**

An original designer toy: a garlic bulb taking a very long hot bath in its own soup. The stalk that grows out of his head became a ladle, and in the ladle lies the last soybean. He has a bowl, no feet, and nowhere to be. Sculpted, rigged and animated in Blender, and alive on the web.

![MISO turns his head and looks at you over the rim of his bowl](web/src/assets/plates/plate-visitor.jpg)

On the website you can stir his soup, startle him, change his bath and light, slow him down and look at him from every side.

| | |
|---|---|
| ![Close view of the edge between red glaze and pale skin](web/src/assets/plates/matter-dip.jpg) | ![Cloudy soup with tofu, leek and seaweed](web/src/assets/plates/matter-broth.jpg) |
| ![The skeleton of the figure inside a clear body](web/src/assets/plates/making-bones.jpg) | ![From behind: the red stripe and the mark on the bowl](web/src/assets/plates/plate-back.jpg) |

## Downloads

All files are in the [latest release](https://github.com/jmjhocquard/miso-01/releases/latest).

| File | What it is | Size |
|---|---|---|
| `miso_01.glb` | glTF 2.0 model with twelve clips, for any 3D program | 7.1 MB |
| `miso_01.blend` | The scene for Blender 5.3 with rig, clips and materials | 3.8 MB |
| `miso_01_film.mp4` | Three clips as a film | 4.3 MB |
| `miso_01_pictures.zip` | All pictures at full size | 42 MB |

Please read the [artwork terms](LICENSE-ARTWORK.md) first. In short: look, learn and play in private, but do not publish or sell them.

## What is in this repository

| Folder | Contents |
|---|---|
| `scripts/build/` | The toy, written down: scripts that make sculpt, rig, soup, clips, materials, models and pictures |
| `scripts/tests/` | The scripts that measure him |
| `web/` | The website: Astro, TypeScript, three.js |
| `docs/` | [Design](docs/DESIGN.md), [rig](docs/RIG.md), [what he does next](docs/STATES.md), [technical notes](docs/TECHNICAL.md) |

Version 2, the standing figure with ears and clogs, is kept under the tag [`v2.0.0`](https://github.com/jmjhocquard/miso-01/tree/v2.0.0).

## Run the website

You need Node.js 22 or newer.

```bash
cd site
npm ci --ignore-scripts
npm run dev
```

Tests: `npm run test:unit`, and `npm run build && npx playwright install && npm run test:e2e` for the browsers. How to build the toy itself is in the [technical notes](docs/TECHNICAL.md#build-him-yourself).

## What has been tested

- **The site:** 30 scenarios in Chromium, Firefox and WebKit and in two simulated phones (iPhone, Android), all passed on 25 December 2026. They cover the story, the studio, keyboard, reduced motion, automatic accessibility checks, and pages without 3D or scripts. 23 unit tests for soup, shadows and states.
- **The model:** no error and no warning in the Khronos glTF validator. Arms, hands, soup and everything in it were measured against bowl and skin in every frame of all twelve clips. The site shows the same shape as Blender to within 0.0005 of a unit (a tenth of a millimetre at 18 cm).
- **The Blender file** opens in Blender 5.3.1 with all clips.
- **Speed:** 60 pictures a second in Chromium and Firefox on a computer with a strong graphics card. [All numbers](docs/TECHNICAL.md#measured).

Not tested: real phones and tablets, Safari on a Mac or iPhone (WebKit is its engine, but not the same program), screen readers, game engines, and whether he could be made as an object. Automatic checks cannot prove that a site is accessible to everyone.

## Licence

The website's program code (`web/`, without its pictures and models) is under the [MIT licence](LICENSE). The character, its models, pictures and film, and the scripts that generate them are not: all rights are reserved, with the permissions in the [artwork terms](LICENSE-ARTWORK.md). Fonts and packages by other people are listed in the [credits](CREDITS.md).

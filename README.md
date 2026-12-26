# MISO / 01

**[Say hello to MISO](https://jmjhocquard.github.io/miso-01/)** · [Studio](https://jmjhocquard.github.io/miso-01/studio/) · [Take him away](https://jmjhocquard.github.io/miso-01/credits/)

![MISO sits in a blue bowl of soup and waves](web/public/share.jpg)

MISO is a garlic bulb who grew two feet, found a warm bowl and stayed. His stalk hardened into a ladle, and in the ladle he carries the one thing he owns: a soybean. An original designer toy, sculpted, rigged and animated in Blender, and alive on the web.

| | |
|---|---|
| ![MISO on tiptoe, looking into his own bowl](web/src/assets/feet.jpg) | ![Wheat miso with tofu, leek and seaweed, seen from above](web/src/assets/soup.jpg) |
| ![His eight bowls in a row, and MISO in front of them](web/src/assets/shelf.jpg) | ![Amber ladle with the soybean in it](web/src/assets/bean.jpg) |

- **The page** introduces him: who he is, how he feels, what the bowl, the ladle and the bean are, and eight baths to choose from. Put a finger in his soup.
- **The Studio** has all 68 of his moves as a library to look at, with play, pause, loop, speed and a time line, eight bowls, four broths, four lights and a photograph button.
- **Take away** has the files.

## Downloads

All files are in the [latest release](https://github.com/jmjhocquard/miso-01/releases/latest).

| File | What it is | Size |
|---|---|---|
| `miso-01.glb` | glTF 2.0: MISO, his bowl and 70 animations (68 moves, a hop out and a hop in) | 20.0 MB |
| `miso-01-blender.zip` | The scene for Blender 5.3: materials, light, 70 actions, handles to pose him | 28.7 MB |
| `miso-01-bowls.zip` | Eight bowls, each a GLB | 19.4 MB |
| `miso-01-textures.zip` | The painted surfaces of him and the bowls | 23.3 MB |
| `miso-01-wallpapers.zip` | Wide, tall and very wide | 17.2 MB |
| `miso-01-pictures.zip` | Nineteen pictures from Blender | 31.0 MB |
| `miso-01-sheet.png` | Character sheet: four sides, moods, colours, sizes | 3.0 MB |

Please read the [artwork terms](LICENSE-ARTWORK.md) first. In short: look, learn and play in private, but do not publish or sell them.

## What is in this repository

| Folder | Contents |
|---|---|
| `scripts/build/` | MISO, written down: scripts that make his body, bowls, surfaces, pictures and files |
| `scripts/anim/` | Skeleton, movement and the checks of every frame |
| `scripts/data/` | The eight bowls and four broths |
| `web/` | The website: Astro, TypeScript, Tailwind CSS, GSAP, three.js |
| `docs/` | [Design](docs/DESIGN.md), [rig](docs/RIG.md), [what he does next](docs/STATES.md), [technical notes](docs/TECHNICAL.md) |

Earlier versions stay under their tags: [`v3.1.0`](https://github.com/jmjhocquard/miso-01/tree/v3.1.0), [`v3.0.0`](https://github.com/jmjhocquard/miso-01/tree/v3.0.0) and [`v2.0.0`](https://github.com/jmjhocquard/miso-01/tree/v2.0.0).

## Run the website

You need Node.js 22 or newer.

```bash
cd site
npm ci --ignore-scripts
npm run dev
```

Tests: `npm run test:unit`, and `npm run build && npx playwright install && npm run test:e2e` for the browsers. How to build MISO himself is in the [technical notes](docs/TECHNICAL.md#build-him-yourself).

## What has been tested

- **The site:** 52 scenarios on the finished page. Chromium 52, Firefox 52, WebKit 51 (one is left out: the Tab key passes over links there), Playwright's simulated Android phone and simulated iPhone 40 each (mouse, keyboard and wide screens do not apply there). No failure. A simulated phone is a small window with touch on a computer, not a phone. 229 unit tests.
- **Movement:** all 70 clips, 8,696 frames, on the finished body: arms and hands against bowl and belly, feet against bowl and table, stalk and ladle against bowl and body, what swims in the broth against wall, arms and belly and how smoothly it moves, the reach and bend of both arms, jolts, and where the eyes point. A second check lays the real skin on every frame and looks whether a hand, an arm, the ladle or a piece of tofu goes into anything: eyes, lids, bean, ladle, bowl, belly, the other arm or another piece. No clip has a finding. [Limits and what they mean](docs/TECHNICAL.md#checks).
- **The page and Blender show the same pose:** every joint within a tenth of a millimetre of the solver, in every clip.
- **The GLB:** no error in the Khronos validator (its warnings say that the tangents are left to the program). Opened again in Blender: 70 animations, 96 bones, the same poses.
- **The Blender file** opens in Blender 5.3.1 with everything inside.
- **Speed:** on the computer he was made on, the landing page loads 3.9 MB until he is live, about one second after the page is opened in Chromium, and he then gets a new picture 60 times a second in Chromium and Firefox. WebKit for Windows is about half as fast. The files came from the same computer, so no network is in these times, and no phone was measured. [All numbers](docs/TECHNICAL.md#measured).

Not tested: real phones and tablets, Safari on a Mac or iPhone (WebKit is its engine, but not the same program), screen readers, game engines, and whether he could be made as an object. Automatic checks cannot prove that a site is accessible to everyone.

## Licence

The website's program code (`web/`, without its pictures, models, lettering and texts) is under the [MIT licence](LICENSE). The character, his models, pictures, lettering and the scripts that make them are not: all rights are reserved, with the permissions in the [artwork terms](LICENSE-ARTWORK.md). Both texts are the ones of the earlier versions. The lettering and drawings they speak of are now in `web/src/components/Wordmark.astro`, `Seal.astro`, `Icon.astro` and `web/src/brand/`. Fonts and packages by other people are listed in the [credits](CREDITS.md).

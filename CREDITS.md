# Credits and licences

## Made for this project

The character, sculpt, markings, animation, soup, box, pictures, texts and website are original. No outside models, textures, HDRI images, motion data or paid generation services were used.

The same list, with versions, is on the site under [Credits](https://jmjhocquard.github.io/miso-01/credits/).

Made with [Claude Code](https://claude.com/claude-code) under the direction of the project owner. Claude Opus 5.6 did the work, Claude Fable 5.2 gave the independent art and technical reviews.

## Tools

| Tool | Used for | Licence |
|---|---|---|
| [Blender 5.3.1](https://www.blender.org) | Meshing, rig, animation, rendering | GPL (the pictures and files made with it are not covered by it) |
| [Blender Agent Skills](https://github.com/EL4CTEO/blender-skills) by EL4CTEO | Working notes and mesh checks during production; not included here | MIT |
| [FFmpeg](https://ffmpeg.org) | Encoding the film | LGPL / GPL |
| [glTF Transform](https://gltf-transform.dev), [meshoptimizer](https://github.com/zeux/meshoptimizer), [sharp](https://sharp.pixelplumbing.com) | Compressing models and pictures | MIT, MIT, Apache-2.0 |
| [Khronos glTF Validator](https://github.com/KhronosGroup/glTF-Validator) | Checking the models | Apache-2.0 |
| [Astro](https://astro.build), [TypeScript](https://www.typescriptlang.org), [Vitest](https://vitest.dev), [Playwright](https://playwright.dev), [axe-core](https://github.com/dequelabs/axe-core) | Building and testing the site | MIT, Apache-2.0, MIT, Apache-2.0, MPL-2.0 |

## Delivered with the website

| Package | Licence |
|---|---|
| [three.js](https://threejs.org), with the meshoptimizer decoder | MIT |
| [Bagel Fat One](https://fonts.google.com/specimen/Bagel+Fat+One), copyright 2022 The Bagel Fat Project Authors, packaged by [Fontsource](https://fontsource.org) | SIL Open Font License 1.1 |
| [Bricolage Grotesque](https://fonts.google.com/specimen/Bricolage+Grotesque), copyright 2022 The Bricolage Grotesque Project Authors, packaged by [Fontsource](https://fontsource.org) | SIL Open Font License 1.1 |

The full licence texts are published with the site as `licences.txt`. `web/tools/licences.mjs` collects them from the installed packages at every build.

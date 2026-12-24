# Credits and licences

## Made for this project

The character, sculpt, markings, wordmark, carton, animation, pictures and website are original. No outside models, textures, HDRI images or paid generation services were used. The letters on the toy and its carton are drawn from strokes in `scripts/miso_pack.py`, not from a font.

Made with [Claude Code](https://claude.com/claude-code) (Claude Opus 5.6) under the direction of the project owner, including the review agents for art direction, technical art and visual checks.

## Tools

| Tool | Used for | Licence |
|---|---|---|
| [Blender 5.3.1](https://www.blender.org) | Meshing, rig, animation, rendering | GPL (the pictures and files made with it are not covered by it) |
| [Blender Agent Skills](https://github.com/EL4CTEO/blender-skills) by EL4CTEO | Working notes and mesh checks during production; not included here | MIT |
| [FFmpeg](https://ffmpeg.org) | Encoding the film | LGPL / GPL |
| [glTF Transform](https://gltf-transform.dev), [meshoptimizer](https://github.com/zeux/meshoptimizer), [Draco](https://github.com/google/draco), [sharp](https://sharp.pixelplumbing.com) | Compressing models and pictures | MIT, MIT, Apache-2.0, Apache-2.0 |
| [Khronos glTF Validator](https://github.com/KhronosGroup/glTF-Validator) | Checking the models | Apache-2.0 |
| [Vite](https://vite.dev), [TypeScript](https://www.typescriptlang.org), [Vitest](https://vitest.dev), [Playwright](https://playwright.dev), [axe-core](https://github.com/dequelabs/axe-core) | Building and testing the site | MIT, Apache-2.0, MIT, Apache-2.0, MPL-2.0 |

## Delivered with the website

| Package | Licence |
|---|---|
| [three.js](https://threejs.org), with the meshoptimizer decoder | MIT |
| [React](https://react.dev) | MIT |
| [React Three Fiber](https://r3f.docs.pmnd.rs) and its small helpers | MIT |
| [M PLUS Rounded 1c](https://fonts.google.com/specimen/M+PLUS+Rounded+1c), copyright 2016 The Rounded M+ Project Authors, packaged by [Fontsource](https://fontsource.org) | SIL Open Font License 1.1 |

The full licence texts are published with the site as `licences.txt`. `web/tools/licences.mjs` collects them from the installed packages at every build.

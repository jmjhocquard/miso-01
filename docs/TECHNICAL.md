# Technical notes

## How the toy is made

Everything comes from scripts. `scripts/miso_geo.py` describes each part as a signed distance field: a function that says how far a point is from the surface. Blender's OpenVDB turns the fields into meshes, and the vertex normals come from the exact fields.

| Script | Role |
|---|---|
| `miso_geo.py` | Distance fields for every part, the shapes of the printed markings, the skin weights of the arms |
| `miso_build.py` | Meshing, materials, rig, weights, studio, lights, cameras |
| `miso_uv.py`, `miso_print.py` | UVs and print maps |
| `miso_pack.py` | Carton, its artwork and lettering |
| `miso_solve_arm.py` | Finds the resting arm: finger pads on the belly, nothing inside anything |
| `miso_anim.py` | Poses, faces, the loop, and spring motion for the ladle and pods |
| `miso_export.py`, `miso_export_carton.py` | Models for the web, two detail levels |
| `miso_final.py`, `miso_movie.sh` | Final pictures and film |
| `miso_dump.py`, `miso_check.py`, `miso_selftest.py`, `miso_ranges.py` | The test suite, see below |
| `miso_roundtrip.py` | Opens the published model in Blender again and compares it with the master |

### Rebuild

You need Blender 5.3 and a Bash shell (Git Bash on Windows). Point `BLENDER` to the program. This was built and tested on Windows 11 only; the scripts should run on Linux and macOS, but nobody has tried.

```bash
export BLENDER=/path/to/blender
./run.sh build            # writes blender/miso_01.blend; the first build takes a few minutes
./run.sh check            # measures every state
./run.sh selftest         # plants faults and expects the checks to report them
./run.sh py scripts/miso_final.py stills all     # the pictures; set up for an AMD card (HIP), change the device at the top of the file for others
./run.sh py scripts/miso_export.py && ./run.sh py scripts/miso_export_carton.py
cd web && npm ci --ignore-scripts && node tools/models.mjs && npm run build
```

## Rig

28 controls in the `Controls` bone collection drive a flat set of 33 deform bones. A flat set matters: squash and stretch would shear under nested, unevenly scaled bones, and glTF cannot store shear.

| Control | Use |
|---|---|
| `CTRL_master` | The whole toy |
| `CTRL_body`, `CTRL_chest`, `CTRL_head` | Lean, squash, tilt. Squash keeps the volume by itself. |
| `CTRL_look` | Where the eyes point |
| `CTRL_lid.L/R` | Upper lids. The lower lids give way when an eye opens wide. |
| `CTRL_mouth`, with the shape keys `Gasp` and `Yawn` | Mouth |
| `CTRL_crest_1` to `4`, `CTRL_bowl`, `CTRL_bean` | Stalk, ladle, loose bean |
| `CTRL_pod_1` to `3`, `.L/.R` | Ears |
| `CTRL_arm`, `CTRL_mitt`, `CTRL_foot`, `.L/.R` | Limbs. `CTRL_foot` has a `roll` property for heel and toe. |

`.L` is the character's left, on the right in a front view. Actions have two slots, one for the rig and one for the mouth.

Working ranges from the neutral pose, one axis at a time, measured by `./run.sh ranges`:

| Control | From | To | What touches first |
|---|---|---|---|
| Head nod | -4 | 10 | body |
| Head side tilt | -10 | 10 | body |
| Head turn | -80 | 80 | nothing |
| Left arm raise / lower | 25 up | 4 down | pod above, body below |
| Left arm swing | -20 | 45 | body behind |
| Stalk curl, each joint | -16 | 3 | ladle on the head |
| Foot, heel up / toe up | 25 | 15 | belly |

The poses combine several controls on purpose and are checked as a whole, so some of them go beyond a single range.

## Checks

`./run.sh check` measures 157 states: all 144 frames of the loop, the poses and the faces. Lengths are given in thousandths of the toy's height (0.18 mm on an 18 cm toy).

- **Contacts.** 27 pairs of parts, each with its own limit for how deep a soft contact may go. The bean may not pass through the wall of its bowl: in an early version of the loop it did, and that test has stayed.
- **Motion.** The loop closes, no joint jumps or flicks between frames, no part hops out and back, feet on the ground do not slide, the hop is ballistic, squash keeps the volume.
- **Skin.** No edge stretches beyond twice its length (on the body: beyond what its own squash adds) or shrinks below a quarter, the shoulder ball stays rigid, the wrist does not dent the arm.
- **Meshes.** Closed, no zero-area faces, on their field, normals right.
- **Prints.** The orange edge has no corners and no steps.

`./run.sh selftest` plants 29 faults, from a bean outside its bowl to a step of 0.16 mm in the paint, and expects the suite to report each one.

## Print maps

The printed markings are stored as distance to the edge of each colour, not as pictures. The shader turns the distance into an edge one pixel wide at any zoom. The colours are ordinary numbers in the shader, so a new edition is a list of paints and needs no new file.

Each model has its own set of maps, worked out on that very model. A map made on the full sculpt does not fit a lighter mesh exactly, and at close range the difference shows as steps in the thin lash lines. Beyond the edge of each UV island the distance carries on in the plane of the nearest triangle, so both sides of a seam agree.

## Models

| File | Triangles | Size | Pictures inside | Khronos validator | Furthest from the master, posed and moving |
|---|---|---|---|---|---|
| `miso_01.glb` | 128,970 | 5.25 MB | 9, PNG | 0 errors, 0 warnings | 0.30 mm |
| `miso_01_mobile.glb` | 58,250 | 1.12 MB | 9, WebP | 0 errors, 0 warnings | 0.39 mm |
| `miso-desktop.glb` (website) | 128,970 | 1.50 MB | none | 0 errors, 0 warnings | not measured |
| `miso-mobile.glb` (website) | 58,250 | 0.95 MB | none | 0 errors, 0 warnings | not measured |
| `carton.glb` (website) | 2,032 | 0.02 MB | none | 0 errors, 0 warnings | not measured |

All toy models have 33 bones and 23 parts, one draw call each. The last column comes from opening the file in Blender 5.3 and comparing at least 700 points on each part (or every point of the small ones) with the master, on ten frames of the loop and in every pose and face. Lengths are for a toy 18 cm tall.


- The full file is plain glTF 2.0 with PNG textures, so that most programs can read it.
- The small file uses Meshopt compression and WebP. Three.js, Babylon.js and Blender 5.3 can read these; many other programs cannot, so use the full one there.
- The files the website loads carry no pictures at all, only shapes and movement.
- Draco made the test file slightly smaller, but it needs a second decoder and does not compress the animation. KTX2 was left out: it damages distance maps, and the site's models have no other pictures.

What glTF cannot carry: subsurface scattering, the controls, and the studio. The bowl uses `KHR_materials_transmission`; viewers without it show a solid amber bowl.

## Website

TypeScript, React, React Three Fiber and Three.js, built with Vite.

- **Vinyl.** three.js has no fast subsurface scattering, so the shader lets light wrap a little past the shadow line, most in red. That keeps the toy from looking like hard plastic.
- **Contact shadows.** 14 invisible balls follow the skeleton and darken whatever is near them, such as the body under the chin. The soft floor shadow is calculated from the same balls, as from a large softbox.
- **Poses.** Faces, poses and the loop blend into each other on the flat skeleton through a hidden hierarchy, so arms turn round their shoulders instead of cutting across.
- **Loads in two parts.** The page comes first (81 KB of compressed script), the 3D engine second (274 KB). Phones get a lighter model with its own print maps, a smaller shadow map and a coarser picture behind the resin.
- **Rests.** It draws only while something moves and stops when it is off screen.
- **Falls back.** Without WebGL 2 the page shows a picture and keeps its gallery and downloads. After a lost graphics context it builds the scene again.

### Measured

On one desktop computer (Radeon RX 9070 XT, Windows 11, Chromium 1440 x 900), production build, empty cache, with `web/tools/measure.mjs`. The phone row uses a phone's window size and files with the processor slowed down four times. It is a simulation, not a phone.

| | First text | Toy ready | Downloaded until then | Frame rate | Draw calls | Geometry in memory |
|---|---|---|---|---|---|---|
| Desktop | 0.4 s | 3.1 to 4.1 s | 2.2 MB | 60 (display limit) | 74 | 2.8 MB |
| Phone size | 0.4 s | 1.9 to 2.4 s | 1.7 MB | 60 (display limit) | 74 | 1.4 MB |
| Phone size, 10 Mbit/s | 0.7 s | 3.0 to 3.2 s | 1.7 MB | 60 (display limit) | 74 | 1.4 MB |

Times are the range of two runs. The draw calls count everything behind the resin twice, because the bowl looks through at a second picture of the scene.

Useful addresses for testing: `?quality=mobile`, `?quality=desktop`, `?nogl`, `?still`, `?debug`.

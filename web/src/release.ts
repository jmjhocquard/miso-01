/** Where the big files live. The site itself carries only what it shows. */
export const REPO = 'https://github.com/jmjhocquard/miso-01'
export const VERSION = 'v2.0.0'
export const FULL = `${REPO}/releases/download/${VERSION}/`
export const BUILD = { states: 157, faults: 29 }
export const FILES = [
  { name: 'Model for the web and phones', what: 'GLB, all poses and moves. The program must support Meshopt compression', size: '1.1 MB', url: `${FULL}miso_01_mobile.glb` },
  { name: 'Model, uncompressed', what: 'GLB, for most 3D programs', size: '5.3 MB', url: `${FULL}miso_01.glb` },
  { name: 'Blender scene', what: 'Rig, materials, studio and carton, for Blender 5.3', size: '41 MB', url: `${FULL}miso_01.blend` },
  { name: 'Film', what: 'MP4, the six-second loop', size: '3.2 MB', url: `${FULL}miso_01_loop.mp4` },
  { name: 'Pictures', what: 'ZIP, every still at full size', size: '52 MB', url: `${FULL}miso_01_pictures.zip` },
]

// The model for the release: plain glTF 2.0 with its pictures inside, no extension that a program must know. Colours of the first edition.
// After export.py (glb, maps, colours):   node scripts/build/glb_release.mjs   ->   scripts/exports/release/miso_01.glb
import { readFile, writeFile, mkdir } from 'node:fs/promises'
import { createRequire } from 'node:module'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
const V3 = path.dirname(path.dirname(fileURLToPath(import.meta.url))), need = createRequire(path.join(path.dirname(V3), 'web/package.json')), load = async (n) => import(pathToFileURL(need.resolve(n)))
const { NodeIO } = await load('@gltf-transform/core'), { dedup, prune, resample, weld } = await load('@gltf-transform/functions'), sharp = (await load('sharp')).default, validator = (await load('gltf-validator')).default
const SRC = path.join(V3, 'exports/source'), OUT = path.join(V3, 'exports/release'); await mkdir(OUT, { recursive: true })
const doc = await new NodeIO().read(path.join(SRC, 'miso_raw.glb')), root = doc.getRoot(), S = 2048
/** Red: open sky. Green: how rough. Blue: no metal anywhere. */
async function orm(sky, rough) {
  const a = await sharp(path.join(SRC, sky)).resize(S / 2, S / 2).removeAlpha().raw().toBuffer(), g = rough ? await rough() : null, o = Buffer.alloc(a.length)
  for (let i = 0; i < a.length; i += 3) { o[i] = a[i + 2]; o[i + 1] = g ? g[i / 3] : 255 }
  return sharp(o, { raw: { width: S / 2, height: S / 2, channels: 3 } }).png({ compressionLevel: 9 }).toBuffer()
}
/** The dipped red is smoother than the bare skin. The map holds the distance to its edge. */
const dipped = async () => { const m = await sharp(path.join(SRC, 'mark.png')).resize(S / 2, S / 2).greyscale().raw().toBuffer(); return Uint8Array.from(m, (v) => Math.round(255 * (0.54 - 0.18 * Math.min(1, Math.max(0, (v - 122) / 12))))) }
const picture = async (name, bytes) => doc.createTexture(name).setMimeType('image/png').setImage(bytes)
const skin = await picture('skin colour', await sharp(path.join(SRC, 'colour_skin.png')).removeAlpha().png({ compressionLevel: 9 }).toBuffer()), props = await picture('parts colour', await sharp(path.join(SRC, 'colour_props.png')).removeAlpha().png({ compressionLevel: 9 }).toBuffer())
const skinOrm = await picture('skin surface', await orm('tone.png', dipped)), propsOrm = await picture('parts surface', await orm('props.png'))
const editions = JSON.parse(await readFile(path.join(path.dirname(V3), 'web/src/data/editions.json'), 'utf8')), first = Object.values(editions)[0]
const lin = (hex) => [1, 3, 5].map((i) => { const v = parseInt(hex.slice(i, i + 2), 16) / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4 })
const ROUGH = { bowl: 0.3, ladle: 0.28, stub: 0.34, lash: 0.7, garnish: 0.5, pod: 0.5, bean: 0.42, eye_white: 0.12 }
for (const m of root.listMaterials()) {
  const n = m.getName().replace(/^MISO |\.\d{3}$/g, ''); m.setMetallicFactor(0).setBaseColorFactor([1, 1, 1, 1])
  if (n === 'skin') m.setBaseColorTexture(skin).setMetallicRoughnessTexture(skinOrm).setOcclusionTexture(skinOrm).setRoughnessFactor(1)
  else if (n in ROUGH) m.setBaseColorTexture(props).setMetallicRoughnessTexture(propsOrm).setOcclusionTexture(propsOrm).setRoughnessFactor(ROUGH[n])
  else if (n === 'iris' || n === 'pupil') m.setBaseColorFactor([...lin(n === 'iris' ? first.iris : first.ink), 1]).setRoughnessFactor(0.12)
  else if (n === 'glint') m.setBaseColorFactor([0, 0, 0, 1]).setEmissiveFactor([1, 1, 1]).setRoughnessFactor(1)
  else if (n === 'broth' || n === 'drops') m.setBaseColorFactor([...lin(first.broth).map((v, i) => v * 0.6 + lin(first.cloud)[i] * 0.4), 1]).setRoughnessFactor(0.16).setDoubleSided(true)
  else throw new Error(`no surface for ${n}`)
}
for (const s of root.listScenes()) for (const n of root.listNodes()) if (n.getSkin()) { n.setMatrix([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]); s.addChild(n) }
for (const m of root.listMeshes()) for (const p of m.listPrimitives()) p.setAttribute('COLOR_0', null)               // masks for the shader of the site; other programs would multiply them with the colour
root.getAsset().copyright = 'MISO / 01, all rights reserved. Terms: LICENSE-ARTWORK.md at github.com/jmjhocquard/miso-01'
await doc.transform(dedup({ keepUniqueNames: true }), weld(), resample({ tolerance: 1e-5 }), prune({ keepLeaves: true }))
// one unit is one toy height: the root carries the real size, 18.1 cm
const holder = doc.createNode('MISO_01').setScale([0.181, 0.181, 0.181]); for (const s of root.listScenes()) { for (const c of s.listChildren()) if (!c.getSkin()) { s.removeChild(c); holder.addChild(c) } s.addChild(holder) }
const bytes = await new NodeIO().writeBinary(doc), v = await validator.validateBytes(bytes, { maxIssues: 20, writeTimestamp: false }); await writeFile(path.join(OUT, 'miso_01.glb'), bytes)
let tri = 0; for (const m of root.listMeshes()) for (const p of m.listPrimitives()) tri += p.getIndices().getCount() / 3
console.log('GLB release', Math.round(bytes.length / 1000), 'KB', tri, 'triangles', root.listAnimations().length, 'clips', root.listSkins()[0].listJoints().length, 'joints, Khronos errors', v.issues.numErrors, 'warnings', v.issues.numWarnings, v.issues.messages.slice(0, 5)); process.exit(v.issues.numErrors ? 1 : 0)

// Turns the Blender exports (exports/source) into the published files, validates each one with the Khronos validator
// and measures the alternatives, so the choice of compression rests on numbers.   run: node tools/models.mjs
import { readFile, writeFile, mkdir, readdir } from 'node:fs/promises'
import { gzipSync, brotliCompressSync } from 'node:zlib'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { dedup, prune, resample, weld, meshopt, draco, textureCompress, cloneDocument } from '@gltf-transform/functions'
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer'
import draco3d from 'draco3dgltf'
import sharp from 'sharp'
import validator from 'gltf-validator'

const WEB = path.dirname(path.dirname(fileURLToPath(import.meta.url)))
const ROOT = path.dirname(WEB)
const SRC = path.join(ROOT, 'exports/source')
const OUT = path.join(ROOT, 'exports')
const PUB = path.join(WEB, 'public')
for (const d of ['models', 'prints']) await mkdir(path.join(PUB, d), { recursive: true })
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready])
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder,
  'draco3d.encoder': await draco3d.createEncoderModule(), 'draco3d.decoder': await draco3d.createDecoderModule(),
})
const kb = (n) => Math.round(n / 1000)
const report = { files: {}, compared: {} }

function facts(doc) {
  const root = doc.getRoot()
  let triangles = 0
  for (const m of root.listMeshes()) for (const p of m.listPrimitives()) triangles += p.getIndices().getCount() / 3
  const px = root.listTextures().map((t) => t.getSize())
  return {
    triangles, drawCalls: root.listMeshes().reduce((n, m) => n + m.listPrimitives().length, 0), joints: root.listSkins()[0]?.listJoints().length ?? 0,
    clips: root.listAnimations().map((a) => a.getName()), textures: px.length,
    textureMemoryKB: kb(px.reduce((n, [w, h]) => n + (w * h * 4 * 4) / 3, 0)), extensions: root.listExtensionsUsed().map((e) => e.extensionName).sort(),
  }
}

async function publish(doc, file) {
  const bytes = await io.writeBinary(doc)
  await writeFile(file, bytes)
  const v = await validator.validateBytes(bytes, { maxIssues: 0, writeTimestamp: false })
  const name = path.relative(ROOT, file).replaceAll('\\', '/')
  const codes = {}
  for (const m of v.issues.messages) codes[m.code] = (codes[m.code] ?? 0) + 1
  report.files[name] = { KB: kb(bytes.length), gzipKB: kb(gzipSync(bytes).length), ...facts(await io.readBinary(bytes)),
    khronos: { version: v.validatorVersion, errors: v.issues.numErrors, warnings: v.issues.numWarnings, infos: v.issues.numInfos, hints: v.issues.numHints, codes } }
  console.log(name, kb(bytes.length), 'KB', report.files[name].triangles, 'tris', JSON.stringify(report.files[name].khronos))
  if (v.issues.numErrors) process.exitCode = 1
}

/** glTF ignores the transform of a skinned mesh, so it belongs at the root of the scene and not under the armature. */
function rootSkinnedMeshes(doc) {
  for (const scene of doc.getRoot().listScenes()) for (const node of doc.getRoot().listNodes()) {
    if (!node.getSkin()) continue
    node.setMatrix([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])
    scene.addChild(node)
  }
}
const clean = [rootSkinnedMeshes, dedup(), weld(), resample({ tolerance: 1e-5 }), prune({ keepAttributes: false, keepLeaves: true })]
const POS = { quantizePosition: 14, quantizeNormal: 12, quantizeTexcoord: 14, quantizeWeight: 8 }

const desktop = await io.read(path.join(SRC, 'miso_01_desktop_raw.glb'))
await desktop.transform(...clean)
const mobile = await io.read(path.join(SRC, 'miso_01_mobile_raw.glb'))
await mobile.transform(...clean)

// 1. downloads. Desktop: core glTF with PNG, so every application can open it. Mobile: WebP and Meshopt.
await publish(desktop, path.join(OUT, 'miso_01.glb'))
const small = cloneDocument(mobile)
await small.transform(textureCompress({ encoder: sharp, targetFormat: 'webp', quality: 90, resize: [1024, 1024] }), meshopt({ encoder: MeshoptEncoder, level: 'medium', ...POS }))
await publish(small, path.join(OUT, 'miso_01_mobile.glb'))

// 2. the site: geometry and motion only. Colour comes from the print maps in the shader, so prints stay sharp and colours can change.
for (const [name, doc] of [['miso-desktop', desktop], ['miso-mobile', mobile]]) {
  const d = cloneDocument(doc)
  for (const m of d.getRoot().listMaterials()) m.setBaseColorTexture(null)
  await d.transform(prune({ keepAttributes: true, keepLeaves: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium', ...POS }))
  await publish(d, path.join(PUB, 'models', name + '.glb'))
}
const box = path.join(SRC, 'miso_01_carton_raw.glb')
const hasBox = await readFile(box).then(() => true, () => false)
if (hasBox) {
  const d = await io.read(box)
  await d.transform(dedup(), weld(), prune({ keepAttributes: true, keepLeaves: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium', ...POS }))
  await publish(d, path.join(PUB, 'models', 'carton.glb'))
}

// 3. alternatives, measured on the desktop download
async function measure(name, ...steps) {
  const d = cloneDocument(desktop)
  await d.transform(...steps)
  const b = await io.writeBinary(d)
  let tex = 0
  for (const t of d.getRoot().listTextures()) tex += t.getImage().byteLength
  report.compared[name] = { KB: kb(b.length), gzipKB: kb(gzipSync(b).length), brotliKB: kb(brotliCompressSync(b).length), texturesKB: kb(tex) }
}
const webp = () => textureCompress({ encoder: sharp, targetFormat: 'webp', quality: 90 })
await measure('plain, PNG')
await measure('plain, WebP', webp())
await measure('Meshopt medium, WebP', webp(), meshopt({ encoder: MeshoptEncoder, level: 'medium', ...POS }))
await measure('Meshopt high, WebP', webp(), meshopt({ encoder: MeshoptEncoder, level: 'high', ...POS }))
await measure('Draco, WebP', webp(), draco({ method: 'edgebreaker', quantizePosition: 14, quantizeNormal: 12, quantizeTexcoord: 14 }))
console.table(report.compared)

// 4. print maps: distances must survive exactly, so WebP is lossless here
// (each detail level of the toy has its own set; the carton's maps lie beside them)
report.printMapsKB = {}
for (const set of ['desktop', 'mobile', '']) {
  let bytes = 0
  await mkdir(path.join(PUB, 'prints', set), { recursive: true })
  for (const f of (await readdir(path.join(SRC, 'prints', set))).filter((x) => x.endsWith('.png'))) {
    const b = await sharp(path.join(SRC, 'prints', set, f)).removeAlpha().webp({ lossless: true, effort: 6 }).toBuffer()
    bytes += b.length
    await writeFile(path.join(PUB, 'prints', set, f.replace('.png', '.webp').toLowerCase()), b)
  }
  report.printMapsKB[set || 'carton'] = kb(bytes)
}
console.log('print maps, KB', report.printMapsKB)
await writeFile(path.join(OUT, 'report.json'), JSON.stringify(report, null, 1))

// Turns the Blender export into the file of the site and checks it.   run: node scripts/build/glb.mjs
import { readFile, writeFile, mkdir } from 'node:fs/promises'
import { gzipSync } from 'node:zlib'
import { createRequire } from 'node:module'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
const HERE = path.dirname(fileURLToPath(import.meta.url)), V3 = path.dirname(HERE), WEB = path.join(path.dirname(V3), 'web')
const need = createRequire(path.join(WEB, 'package.json')), load = async (n) => import(pathToFileURL(need.resolve(n)))
const { NodeIO } = await load('@gltf-transform/core'), { ALL_EXTENSIONS } = await load('@gltf-transform/extensions'), { dedup, prune, resample, weld, meshopt } = await load('@gltf-transform/functions')
const { MeshoptEncoder, MeshoptDecoder } = await load('meshoptimizer'), sharp = (await load('sharp')).default, validator = (await load('gltf-validator')).default
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready])
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const SRC = path.join(V3, 'exports/source'), OUT = path.join(V3, 'exports/web'); await mkdir(OUT, { recursive: true })
const proof = JSON.parse(await readFile(path.join(SRC, 'proof.json'), 'utf8')), doc = await io.read(path.join(SRC, 'miso_raw.glb')), root = doc.getRoot()

// column-major 4 x 4 helpers
const mul = (a, b) => { const o = new Array(16).fill(0); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]; return o }
const trs = ([x, y, z], [i, j, k, w], [a, b, c]) => [(1 - 2 * (j * j + k * k)) * a, 2 * (i * j + k * w) * a, 2 * (i * k - j * w) * a, 0, 2 * (i * j - k * w) * b, (1 - 2 * (i * i + k * k)) * b, 2 * (j * k + i * w) * b, 0, 2 * (i * k + j * w) * c, 2 * (j * k - i * w) * c, (1 - 2 * (i * i + j * j)) * c, 0, x, y, z, 1]
const YUP = [1, 0, 0, 0, 0, 0, -1, 0, 0, 1, 0, 0, 0, 0, 0, 1], ZUP = [1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1]
/** Largest error, in toy heights, of any joint against Blender, measured on points up to .1 away from the bone. */
function compare(d, bind = d) { // bind: the file whose rest pose counts. Packing moves the rest pose into its own units, so there it is the raw one
  const skin = d.getRoot().listSkins()[0], joints = skin.listJoints(), rest0 = bind.getRoot().listSkins()[0], ibm = rest0.getInverseBindMatrices(), place = new Map(rest0.listJoints().map((j, i) => [j.getName(), i])), up = new Map(); for (const n of d.getRoot().listNodes()) for (const c of n.listChildren()) up.set(c, n)
  let worst = [0, '']; const at = (samp, t, n) => {
    const T = samp.getInput().getArray(), V = samp.getOutput(), e = [], f = []; let i = 0; while (i < T.length - 2 && T[i + 1] <= t) i++
    const u = T.length < 2 ? 0 : Math.min(1, Math.max(0, (t - T[i]) / (T[i + 1] - T[i]))); V.getElement(i, e); V.getElement(Math.min(i + 1, T.length - 1), f)
    if (samp.getInterpolation() === 'STEP') return e
    if (n === 4) { let dot = 0; for (let k = 0; k < 4; k++) dot += e[k] * f[k]; const o = e.map((x, k) => x * (1 - u) + (dot < 0 ? -f[k] : f[k]) * u), l = Math.hypot(...o); return o.map((x) => x / l) }
    return e.map((x, k) => x * (1 - u) + f[k] * u)
  }
  for (const a of d.getRoot().listAnimations()) for (const [f, bones] of Object.entries(proof[a.getName()])) {
    const local = new Map(); for (const c of a.listChannels()) { const n = c.getTargetNode(), p = c.getTargetPath(); if (!local.has(n)) local.set(n, {}); local.get(n)[p] = at(c.getSampler(), f / 24, p === 'rotation' ? 4 : 3) }
    const world = (n) => { const l = local.get(n) ?? {}, m = trs(l.translation ?? n.getTranslation(), l.rotation ?? n.getRotation(), l.scale ?? n.getScale()); return up.has(n) ? mul(world(up.get(n)), m) : m }
    joints.forEach((j) => {
      const want = bones[j.getName()]; if (!want) return
      const inv = ibm.getElement(place.get(j.getName()), []), got = mul(ZUP, mul(mul(world(j), inv), YUP)), w = [0, 1, 2, 3].flatMap((c) => [0, 1, 2, 3].map((r) => want[r * 4 + c])), rest = joints.length
      // the bone head in rest: minus the translation of the inverse bind, turned back; points around it
      const inv3 = invert(mul(inv, YUP)), head = [inv3[12], inv3[13], inv3[14]]
      for (const o of [[0, 0, 0], [.1, 0, 0], [0, .1, 0], [0, 0, .1]]) { const p = head.map((x, k) => x + o[k]), at3 = (m) => [0, 1, 2].map((r) => m[r] * p[0] + m[4 + r] * p[1] + m[8 + r] * p[2] + m[12 + r]); const g = at3(got), h = at3(w), e = Math.hypot(g[0] - h[0], g[1] - h[1], g[2] - h[2]); if (e > worst[0]) worst = [e, `${a.getName()} f${f} ${j.getName()}`] }
    })
  }
  return worst
}
function invert(m) { // affine
  const [a, b, c, , d, e, f, , g, h, i, , x, y, z] = m, D = a * (e * i - f * h) - d * (b * i - c * h) + g * (b * f - c * e), q = [(e * i - f * h) / D, (c * h - b * i) / D, (b * f - c * e) / D, (f * g - d * i) / D, (a * i - c * g) / D, (c * d - a * f) / D, (d * h - e * g) / D, (b * g - a * h) / D, (a * e - b * d) / D]
  return [q[0], q[1], q[2], 0, q[3], q[4], q[5], 0, q[6], q[7], q[8], 0, -(q[0] * x + q[3] * y + q[6] * z), -(q[1] * x + q[4] * y + q[7] * z), -(q[2] * x + q[5] * y + q[8] * z), 1]
}
const facts = (d) => { const r = d.getRoot(); let tri = 0, prim = 0; for (const m of r.listMeshes()) for (const p of m.listPrimitives()) { tri += p.getIndices().getCount() / 3; prim++ } return { triangles: tri, prims: prim, joints: r.listSkins()[0].listJoints().length, skins: r.listSkins().length, clips: r.listAnimations().map((a) => a.getName()).join(' ') } }
const raw = await io.read(path.join(SRC, 'miso_raw.glb')), off = compare(raw); console.log('raw', facts(raw), 'against Blender', off)
for (const s of root.listScenes()) for (const n of root.listNodes()) if (n.getSkin()) { n.setMatrix([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]); s.addChild(n) }
{ // the broth is an open surface: it has to face up, or the browser hides it
  const p = root.listMeshes().find((m) => m.getName() === 'broth').listPrimitives()[0], N = p.getAttribute('NORMAL'), I = p.getIndices().clone(), q = []; let y = 0
  for (let i = 0; i < N.getCount(); i++) y += N.getElement(i, q)[1]
  if (y < 0) { console.log('BROTH FACES DOWN: turned here, rebuild the master'); for (let i = 0; i < I.getCount(); i += 3) { const k = I.getScalar(i); I.setScalar(i, I.getScalar(i + 1)); I.setScalar(i + 1, k) } p.setIndices(I); for (let i = 0; i < N.getCount(); i++) N.setElement(i, N.getElement(i, q).map((v) => -v)) }
}
for (const m of root.listMaterials()) m.setName(m.getName().replace(/\.\d{3}$/, ''))
const named = (d) => d.getRoot().listMeshes().flatMap((m) => m.listPrimitives().map((p) => `${m.getName()}:${p.getMaterial()?.getName()}`)).sort().join(' '), before = named(doc)      // the site finds its materials by name
await doc.transform(dedup({ keepUniqueNames: true }), weld(), resample({ tolerance: 2e-5 }), prune({ keepAttributes: true, keepLeaves: true }))
await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizationVolume: 'scene', quantizePosition: 14, quantizeNormal: 12, quantizeTexcoord: 14, quantizeWeight: 8 }))
const bytes = await io.writeBinary(doc), v = await validator.validateBytes(bytes, { maxIssues: 0, writeTimestamp: false }); await writeFile(path.join(OUT, 'miso.glb'), bytes)
console.log('web', Math.round(bytes.length / 1000), 'KB', facts(await io.readBinary(bytes)), 'Khronos errors', v.issues.numErrors, 'warnings', v.issues.numWarnings)
let sum = {}; for (const n of ['mark', 'tone', 'props']) for (const s of ['', '_small']) { const b = await sharp(path.join(SRC, `${n}${s}.png`)).removeAlpha().webp(n === 'mark' ? { lossless: true, effort: 5 } : { quality: 88, effort: 5 }).toBuffer(); await writeFile(path.join(OUT, `${n}${s}.webp`), b); sum[n + s] = Math.round(b.length / 1000) }
const after = await io.readBinary(bytes), kept = named(after) === before, skins = after.getRoot().listSkins().length, far = compare(after, raw)
console.log('web against Blender', far, 'limits .0001 raw, .0005 web (.1 mm)')
console.log('names of parts and materials', kept ? 'kept' : `LOST\n${before}\n${named(after)}`, 'skins', skins)
console.log('maps, KB', sum); if (v.issues.numErrors || !kept || skins !== 1 || !(off[0] < 1e-4) || !(far[0] < 5e-4)) process.exitCode = 1

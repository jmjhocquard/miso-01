// Turns the raw exports into the files of the page and checks them.   node scripts/build/pack.mjs [all|model|bowls|moves|maps|whole]
// `whole` makes the files that people take away instead: plain glTF 2.0 with its pictures inside, nothing a program must know.
import { readFile, writeFile, mkdir, readdir } from 'node:fs/promises'
import { deflateRawSync, inflateRawSync } from 'node:zlib'
import { createRequire } from 'node:module'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
const V4 = path.dirname(path.dirname(fileURLToPath(import.meta.url))), WEB = path.join(path.dirname(V4), 'web'), RAW = path.join(V4, 'exports/raw'), OUT = path.join(WEB, 'public/toy'), what = process.argv[2] ?? 'all', does = (n) => what === 'all' || what === n
const need = createRequire(path.join(WEB, 'package.json')), load = async (n) => import(pathToFileURL(need.resolve(n)))
const { NodeIO } = await load('@gltf-transform/core'), { ALL_EXTENSIONS } = await load('@gltf-transform/extensions'), { dedup, prune, weld, meshopt } = await load('@gltf-transform/functions')
const { MeshoptEncoder, MeshoptDecoder } = await load('meshoptimizer'), sharp = (await load('sharp')).default, validator = (await load('gltf-validator')).default
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready])
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
await mkdir(path.join(OUT, 'moves'), { recursive: true }); await mkdir(path.join(OUT, 'bowls'), { recursive: true })
const rig = JSON.parse(await readFile(path.join(V4, 'exports/clips.json'), 'utf8')), kb = (n) => Math.round(n / 1000) + ' KB'
let bad = 0; const fail = (...a) => { bad++; console.log('FAIL', ...a) }
const slim = (vol) => meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizationVolume: vol, quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 14, quantizeWeight: 8, quantizeColor: 8 })
async function finish(doc, file) {
  const bytes = await io.writeBinary(doc), v = await validator.validateBytes(bytes, { maxIssues: 20, writeTimestamp: false }); if (v.issues.numErrors) fail(file, v.issues.messages.slice(0, 5)); await writeFile(path.join(OUT, file), bytes)
  let tri = 0, vert = 0; for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) { tri += p.getIndices().getCount() / 3; vert += p.getAttribute('POSITION').getCount() }
  console.log(file, kb(bytes.length), tri, 'triangles', vert, 'points; Khronos errors', v.issues.numErrors, 'warnings', v.issues.numWarnings); return { bytes: bytes.length, tri, vert }
}
// -- 3 x 3 rows helpers
const Rm = (r) => [r.slice(0, 3), r.slice(3, 6), r.slice(6, 9)], T3 = (a) => a[0].map((_, i) => a.map((r) => r[i])), mm = (a, b) => a.map((r) => b[0].map((_, j) => r[0] * b[0][j] + r[1] * b[1][j] + r[2] * b[2][j])), mv = (a, v) => a.map((r) => r[0] * v[0] + r[1] * v[1] + r[2] * v[2])
const qm = ([x, y, z, w]) => [[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]]
const facts = {}
/** Lays the rest pose of the solver on the joints of the file, to the last digit: Blender rounds the roll of a bone. */
function settle(root) {
  const place = new Map(rig.bones.map((b) => [b.name, b])); let off = 0, seen = 0
  const ibm = new Map(); for (const s of root.listSkins()) for (const [i, j] of s.listJoints().entries()) (ibm.get(j) ?? ibm.set(j, []).get(j)).push([s.getInverseBindMatrices(), i])
  for (const j of root.listSkins()[0].listJoints()) {
    const b = place.get(j.getName()); if (!b) { fail('joint without a bone', j.getName()); continue }
    seen++; const p = b.parent ? place.get(b.parent) : null, R = Rm(b.R), PR = p ? Rm(p.R) : [[1, 0, 0], [0, 1, 0], [0, 0, 1]], pp = p ? p.p : [0, 0, 0]
    let t = mv(T3(PR), b.p.map((x, i) => x - pp[i])), r = mm(T3(PR), R); if (!p) { const Y = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]; t = mv(Y, b.p); r = mm(Y, R) }
    const gt = j.getTranslation(), gr = qm(j.getRotation()); off = Math.max(off, ...t.map((x, i) => Math.abs(x - gt[i])), ...r.flatMap((q, i) => q.map((x, k) => Math.abs(x - gr[i][k]))))
    const tr = r[0][0] + r[1][1] + r[2][2], q = [r[2][1] - r[1][2], r[0][2] - r[2][0], r[1][0] - r[0][1], 1 + tr], l = Math.hypot(...q), g = j.getRotation(); let e = l > .02 ? q.map((x) => x / l) : g; if (e.reduce((a, x, i) => a + x * g[i], 0) < 0) e = e.map((x) => -x); if (l <= .02) console.log('half turn kept', b.name)
    j.setTranslation(t).setRotation(e).setScale([1, 1, 1]); const RT = T3(R), h = mv(RT, b.p).map((x) => -x), I = mm(RT, [[1, 0, 0], [0, 0, -1], [0, 1, 0]]); for (const [a, i] of ibm.get(j)) a.setElement(i, [I[0][0], I[1][0], I[2][0], 0, I[0][1], I[1][1], I[2][1], 0, I[0][2], I[1][2], I[2][2], 0, ...h, 1])
  }
  console.log('joints', seen, 'of', rig.bones.length, 'rest pose against the solver', off.toExponential(1)); if (off > 2e-3 || seen !== rig.bones.length) fail('rest pose')
  for (const s of root.listScenes()) for (const n of root.listNodes()) if (n.getSkin()) { n.setMatrix([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]); s.addChild(n) }
  return seen
}
if (does('model')) {
  const doc = await io.read(path.join(RAW, 'miso_raw.glb')), root = doc.getRoot(), seen = settle(root)
  for (const m of root.listMaterials()) m.setName(m.getName().replace('raw ', '').replace(/\.\d+$/, ''))
  await doc.transform(dedup({ keepUniqueNames: true }), weld(), prune({ keepAttributes: true, keepLeaves: true })); await doc.transform(slim('scene')); facts.model = await finish(doc, 'miso.glb'); facts.joints = seen
}
if (does('bowls')) {
  facts.bowls = {}
  for (const e of JSON.parse(await readFile(path.join(V4, 'data/editions.json'), 'utf8'))) {
    const doc = await io.read(path.join(RAW, `bowl_${e.id}.glb`)); for (const m of doc.getRoot().listMaterials()) m.setName('bowl'); await doc.transform(weld(), prune({ keepAttributes: true })); await doc.transform(slim('mesh')); facts.bowls[e.id] = await finish(doc, `bowls/${e.id}.glb`)
  }
}
// one clip: a table of the channels, then whole numbers, channel by channel, each as the difference to the frame before, deflated together
const STEP = [2e-5, 1 / 16384, 1 / 8192]
function squeeze(c, X) {
  const N = c.n + 1, B = rig.bones.length, head = { n: c.n, still: [], move: [] }, parts = []
  for (let b = 0; b < B; b++) for (const [k, at, w] of [[0, 0, 3], [1, 3, 4], [2, 7, 3]]) {
    const q = (f, i) => Math.round(X[(f * B + b) * 10 + at + i] / STEP[k]); let still = true
    for (let i = 0; i < w && still; i++) for (let f = 1; f < N; f++) if (Math.abs(q(f, i) - q(0, i)) > 1) { still = false; break }
    if (still) { head.still.push([b, k, ...Array.from({ length: w }, (_, i) => +X[b * 10 + at + i].toFixed(6))]); continue }
    head.move.push([b, k, ...Array.from({ length: w }, (_, i) => q(0, i))]); for (let i = 0; i < w; i++) { let last = q(0, i); for (let f = 0; f < N; f++) { const v = q(f, i); parts.push(v - last); last = v } }
  }
  let j = Buffer.from(JSON.stringify(head)); if (j.length % 2) j = Buffer.concat([j, Buffer.from(' ')]); const l = Buffer.alloc(4); l.writeUInt32LE(j.length)
  if (parts.some((v) => v > 32767 || v < -32768)) throw new Error(c.name + ': a step too large')
  const body = Buffer.from(Int16Array.from(parts).buffer), lo = Buffer.alloc(body.length); for (let i = 0; i < parts.length; i++) { lo[i] = body[2 * i]; lo[parts.length + i] = body[2 * i + 1] }      // low halves first, then high halves: they are nearly all 0 or 255
  return deflateRawSync(Buffer.concat([l, j, lo]), { level: 9 })
}
if (does('moves')) {
  let sum = 0, most = [0, '']; facts.moves = {}
  for (const c of rig.clips) {
    const b = await readFile(path.join(V4, 'exports/clips', c.name + '.bin')), X = new Float32Array(b.buffer, b.byteOffset, b.length / 4), z = squeeze(c, X); await writeFile(path.join(OUT, 'moves', c.name + '.bin'), z); sum += z.length; facts.moves[c.name] = z.length; if (z.length > most[0]) most = [z.length, c.name]
  }
  console.log(rig.clips.length, 'clips', kb(sum), 'largest', most[1], kb(most[0]))
  await writeFile(path.join(WEB, 'src/data/moves.json'), JSON.stringify({ bones: rig.bones.map((b) => b.name), clips: rig.clips.map(({ name, n, cat, line, start, end, loop, events }) => ({ name, n, cat, line, start, end, loop, events })) }))
}
if (does('maps')) {
  facts.maps = {}; const web = async (from, to, w, q) => { const im = sharp(from).removeAlpha(), k = w ? im.resize({ width: w, kernel: 'lanczos3' }) : im, b = await k.webp(q).toBuffer(); await writeFile(path.join(OUT, to), b); facts.maps[to] = b.length; return b.length }
  const Q = { base: { quality: 90, effort: 5, smartSubsample: true }, orm: { quality: 86, effort: 5, smartSubsample: true }, nrm: { quality: 88, effort: 5, smartSubsample: true } }
  for (const k of ['base', 'orm', 'nrm']) { await web(path.join(V4, 'textures', `skin_${k}.png`), `skin_${k}.webp`, 0, Q[k]); await web(path.join(V4, 'textures', `skin_${k}.png`), `skin_${k}_s.webp`, 1024, Q[k]) }
  for (const f of await readdir(path.join(V4, 'textures/bowls'))) { const m = f.match(/^(\w+)_(base|orm|nrm)\.png$/); if (!m) continue; await web(path.join(V4, 'textures/bowls', f), `bowls/${m[1]}_${m[2]}.webp`, 0, Q[m[2]]); await web(path.join(V4, 'textures/bowls', f), `bowls/${m[1]}_${m[2]}_s.webp`, 1024, Q[m[2]]) }
  console.log('maps', Object.entries(facts.maps).map(([n, b]) => `${n} ${kb(b)}`).join(', '))
}
// ---------------------------------------------------------------- the files to take away
if (what === 'whole') {
  const { Document } = await load('@gltf-transform/core'), { KHRMaterialsClearcoat } = await load('@gltf-transform/extensions'), { mergeDocuments, unpartition } = await load('@gltf-transform/functions')
  const AWAY = path.join(V4, 'release/parts'); await mkdir(path.join(AWAY, 'bowls'), { recursive: true }); const eds = JSON.parse(await readFile(path.join(V4, 'data/editions.json'), 'utf8')), broths = JSON.parse(await readFile(path.join(V4, 'data/broths.json'), 'utf8')), TEX = path.join(V4, 'textures')
  const lin = (hex) => [1, 3, 5].map((i) => { const v = parseInt(hex.slice(i, i + 2), 16) / 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4 }), NOTE = 'MISO / 01, version 4.0.0, copyright 2026 jmjhocquard. Terms: LICENSE-ARTWORK.md at github.com/jmjhocquard/miso-01'
  const pic = async (doc, name, bytes) => doc.createTexture(name).setMimeType('image/png').setImage(bytes), plain = (f, w) => { const i = sharp(f).removeAlpha(); return (w ? i.resize({ width: w, kernel: 'lanczos3' }) : i).png({ compressionLevel: 9 }).toBuffer() }
  /** Red: how open to the sky. Green: how rough. Blue: metal, or nothing. A second picture says where the gloss lies. */
  async function surface(doc, name, metal) {
    const { data, info } = await sharp(path.join(TEX, name + '_orm.png')).removeAlpha().raw().toBuffer({ resolveWithObject: true }), coat = Buffer.from(data), raw = { raw: { width: info.width, height: info.height, channels: 3 } }
    for (let i = 0; i < data.length; i += 3) { coat[i] = coat[i + 1] = coat[i + 2] = data[i + 2]; if (!metal) data[i + 2] = 0 }
    return [await pic(doc, name + ' surface', await sharp(data, raw).png({ compressionLevel: 9 }).toBuffer()), metal ? null : await pic(doc, name + ' gloss', await sharp(coat, raw).png({ compressionLevel: 9 }).toBuffer())]
  }
  const gloss = (doc, m, v, rough, map) => m.setExtension('KHR_materials_clearcoat', doc.createExtension(KHRMaterialsClearcoat).createClearcoat().setClearcoatFactor(v).setClearcoatRoughnessFactor(rough).setClearcoatTexture(map ?? null))
  async function glaze(doc, m, ed) {
    const n = `bowls/${ed.id}`, [orm] = await surface(doc, n, true); m.setName(`Bowl ${ed.name}`).setBaseColorFactor([1, 1, 1, 1]).setBaseColorTexture(await pic(doc, n + ' colour', await plain(path.join(TEX, n + '_base.png')))).setNormalTexture(await pic(doc, n + ' relief', await plain(path.join(TEX, n + '_nrm.png'), 2048))).setMetallicRoughnessTexture(orm).setOcclusionTexture(orm).setRoughnessFactor(1).setMetallicFactor(1); if (ed.coat) gloss(doc, m, ed.coat * .6, .08)
  }
  const io2 = new NodeIO().registerExtensions(ALL_EXTENSIONS), size = async (doc, holder) => { for (const s of doc.getRoot().listScenes()) { for (const c of s.listChildren()) if (!c.getSkin() && c !== holder) { s.removeChild(c); holder.addChild(c) } s.addChild(holder) } }      // one unit is 18.1 cm: the root carries the real size
  async function save(doc, file) {
    doc.getRoot().getAsset().copyright = NOTE; doc.getRoot().getAsset().generator = 'scripts/build/pack.mjs'; await doc.transform(unpartition()); const bytes = await io2.writeBinary(doc), v = await validator.validateBytes(bytes, { maxIssues: 20, writeTimestamp: false }); if (v.issues.numErrors) fail(file, v.issues.messages.slice(0, 5)); await writeFile(path.join(AWAY, file), bytes)
    console.log(file, kb(bytes.length), 'Khronos errors', v.issues.numErrors, 'warnings', v.issues.numWarnings, v.issues.numWarnings ? v.issues.messages.filter((m) => m.severity === 1).slice(0, 2) : '')
  }
  for (const ed of eds) {
    const doc = await io.read(path.join(RAW, `bowl_${ed.id}.glb`)); for (const m of doc.getRoot().listMaterials()) await glaze(doc, m, ed); for (const n of doc.getRoot().listNodes()) if (n.getMesh()) n.setName(ed.name); await doc.transform(weld(), prune()); await size(doc, doc.createNode('Bowl').setScale([.181, .181, .181])); await save(doc, `bowls/miso-bowl-${ed.id}.glb`)
  }
  const doc = await io.read(path.join(RAW, 'miso_raw.glb')), root = doc.getRoot(); settle(root); const joints = new Map(root.listSkins()[0].listJoints().map((j) => [j.getName(), j]))
  const L = { face: ['Lids', .42, 0], eyes: ['Eyes', .14, .9, .02], glint: ['Glint', .4, 0], bean: ['Bean', .38, .2, .25], food: ['Food', .42, .35, .1], ladle: ['Ladle', .34, .6, .1], sip: ['Broth in the ladle', .09, .35, .03] }, soup = broths.find((b) => b.id === 'shinshu'), deep = lin(soup.deep), cloud = lin(soup.cloud)
  for (const m of root.listMaterials()) {
    const n = m.getName().replace('raw ', '').replace(/\.\d+$/, ''); m.setMetallicFactor(0).setBaseColorFactor([1, 1, 1, 1])
    if (n === 'skin') { const [orm, red] = await surface(doc, 'skin', false); m.setName('Skin').setBaseColorTexture(await pic(doc, 'skin colour', await plain(path.join(TEX, 'skin_base.png')))).setNormalTexture(await pic(doc, 'skin relief', await plain(path.join(TEX, 'skin_nrm.png')))).setMetallicRoughnessTexture(orm).setOcclusionTexture(orm).setRoughnessFactor(1); gloss(doc, m, .5, .14, red); continue }
    const [name, rough, coat, cr] = L[n]; m.setName(name).setRoughnessFactor(rough); if (coat) gloss(doc, m, coat, cr); if (n === 'glint') m.setBaseColorFactor([1, .97, .9, 1]).setEmissiveFactor([.85, .82, .77]); if (n === 'sip') m.setBaseColorFactor([...deep.map((v, i) => v * .6 + cloud[i] * .4), 1])
  }
  // his bowl hangs on its joint; so does the broth, a disc with a painted cloud
  const bd = await io.read(path.join(RAW, 'bowl_ripple.glb')), map = mergeDocuments(doc, bd), bowl = map.get(bd.getRoot().listNodes().find((n) => n.getMesh())); for (const m of bowl.getMesh().listPrimitives().map((p) => p.getMaterial())) await glaze(doc, m, eds.find((e) => e.id === 'ripple'))
  const R2 = Math.SQRT1_2; for (const s of root.listScenes().slice(1)) { s.listChildren().forEach((c) => s.removeChild(c)); s.dispose() } bowl.setName('bowl mesh').setTranslation([0, 0, 0]).setRotation([R2, 0, 0, R2]).setScale([1, 1, 1]); joints.get('bowl').addChild(bowl)
  const N = 512, noise = (() => { const g = new Map(), r = (x, y) => { const k = x * 7919 + y; if (!g.has(k)) { const h = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; g.set(k, h - Math.floor(h)) } return g.get(k) }, s = (t) => t * t * (3 - 2 * t); return (x, y) => { const i = Math.floor(x), j = Math.floor(y), u = s(x - i), v = s(y - j); return (r(i, j) * (1 - u) + r(i + 1, j) * u) * (1 - v) + (r(i, j + 1) * (1 - u) + r(i + 1, j + 1) * u) * v } })(), hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), A = hex(soup.deep), C = hex(soup.cloud), px = Buffer.alloc(N * N * 3)
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { let v = 0, a = .5; for (let o = 0, f = 5 / N; o < 5; o++, f *= 2, a /= 2) v += a * noise(x * f + o * 17, y * f + o * 31); const t = Math.min(1, Math.max(0, (v - .36) / .24)); for (let c = 0; c < 3; c++) px[(y * N + x) * 3 + c] = Math.round(A[c] + (C[c] - A[c]) * t * t * (3 - 2 * t)) }
  const n = 72, r = .354, P = [0, 0, 0], UV = [.5, .5], I = []; for (let i = 0; i < n; i++) { const w = 2 * Math.PI * i / n; P.push(r * Math.sin(w), -r * Math.cos(w), 0); UV.push(.5 + .5 * Math.sin(w), .5 + .5 * Math.cos(w)); I.push(0, 1 + i, 1 + (i + 1) % n) }
  const buf = root.listBuffers()[0], acc = (type, arr) => doc.createAccessor().setType(type).setArray(arr).setBuffer(buf), wet = doc.createMaterial('Broth').setMetallicFactor(0).setRoughnessFactor(.09).setBaseColorTexture(await pic(doc, 'broth colour', await sharp(px, { raw: { width: N, height: N, channels: 3 } }).png({ compressionLevel: 9 }).toBuffer())); gloss(doc, wet, .35, .03)
  joints.get('broth').addChild(doc.createNode('broth surface').setMesh(doc.createMesh('broth surface').addPrimitive(doc.createPrimitive().setMaterial(wet).setIndices(acc('SCALAR', Uint16Array.from(I))).setAttribute('POSITION', acc('VEC3', Float32Array.from(P))).setAttribute('NORMAL', acc('VEC3', Float32Array.from({ length: P.length }, (_, i) => +(i % 3 === 2)))).setAttribute('TEXCOORD_0', acc('VEC2', Float32Array.from(UV))))))
  // the moves: a channel that stands still has one key, one that moves keeps the keys that straight lines cannot replace
  let keys = 0; const WAY = [['translation', 0, 3, 2e-5], ['rotation', 3, 4, 6e-5], ['scale', 7, 3, 1e-4]], Yq = [-R2, 0, 0, R2]
  for (const c of rig.clips) {
    const b = await readFile(path.join(V4, 'exports/clips', c.name + '.bin')), X = new Float32Array(b.buffer, b.byteOffset, b.length / 4), F = c.n + 1, B = rig.bones.length, an = doc.createAnimation(c.name).setExtras({ about: c.line, loop: c.loop, starts: c.start, ends: c.end, events: c.events }), all = acc('SCALAR', Float32Array.from({ length: F }, (_, i) => i / 24)), one = acc('SCALAR', Float32Array.of(0)); let used = false
    for (let j = 1; j < B; j++) for (const [way, at, w, tol] of WAY) {                                       // joint 0 is the ground and never moves
      const v = (f, i) => X[(f * B + j) * 10 + at + i]; let still = true; for (let f = 1; f < F && still; f++) for (let i = 0; i < w; i++) if (Math.abs(v(f, i) - v(0, i)) > tol) { still = false; break }
      const node = joints.get(rig.bones[j].name), rest = way === 'translation' ? node.getTranslation() : way === 'rotation' ? node.getRotation() : node.getScale(); let K
      if (still) { if (rest.every((q, i) => Math.abs(q - v(0, i)) < tol)) continue; K = [0] }
      else { const S = new Set([0, F - 1]), todo = [[0, F - 1]]; while (todo.length) { const [p, q] = todo.pop(); let most = tol, m = -1; for (let f = p + 1; f < q; f++) for (let i = 0; i < w; i++) { const d = Math.abs(v(f, i) - (v(p, i) + (v(q, i) - v(p, i)) * (f - p) / (q - p))); if (d > most) { most = d; m = f } } if (m > 0) { S.add(m); todo.push([p, m], [m, q]) } } K = [...S].sort((p, q) => p - q); if (K.length > F * .75) K = Array.from({ length: F }, (_, i) => i) }
      const whole = K.length === F && F > 1; used ||= whole; const Y = K.flatMap((f) => { const o = Array.from({ length: w }, (_, i) => v(f, i)); if (way !== 'rotation') return o; const l = Math.hypot(...o); return o.map((q) => Math.round(q / l * 32767)) })
      const out = acc(w === 4 ? 'VEC4' : 'VEC3', way === 'rotation' ? Int16Array.from(Y) : Float32Array.from(Y)).setNormalized(way === 'rotation'), s = doc.createAnimationSampler().setInput(still ? one : whole ? all : acc('SCALAR', Float32Array.from(K, (f) => f / 24))).setOutput(out).setInterpolation('LINEAR'); an.addSampler(s).addChannel(doc.createAnimationChannel().setTargetNode(node).setTargetPath(way).setSampler(s)); keys += K.length
    }
  }
  await doc.transform(dedup({ keepUniqueNames: true }), weld(), prune({ keepLeaves: true, keepExtras: true })); await size(doc, doc.createNode('MISO 01').setScale([.181, .181, .181])); console.log(root.listAnimations().length, 'animations', keys, 'keys'); await save(doc, 'miso-01.glb')
}
const F = path.join(V4, 'exports/facts.json'), old = JSON.parse(await readFile(F, 'utf8').catch(() => '{}')); await writeFile(F, JSON.stringify({ ...old, ...facts }, null, 1)); process.exitCode = bad ? 1 : 0

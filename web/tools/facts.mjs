// Counts what is in the files the site delivers, for the pages that name numbers.   run: node tools/facts.mjs   (npm run build does)
import { readdir, readFile, stat, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import sharp from 'sharp'
const SITE = path.dirname(path.dirname(fileURLToPath(import.meta.url))), DIR = path.join(SITE, 'public/miso'), CM = 18.1
const glb = await readFile(path.join(DIR, 'miso.glb')), g = JSON.parse(glb.subarray(20, 20 + glb.readUInt32LE(12)).toString('utf8')), a = g.accessors, prims = g.meshes.flatMap((m) => m.primitives), size = async (f) => (await stat(path.join(DIR, f))).size
const maps = {}; for (const n of ['mark', 'tone', 'props']) for (const s of ['', '_small']) { const m = await sharp(path.join(DIR, `${n}${s}.webp`)).metadata(); maps[n + s] = [m.width, m.height] }
const facts = {
  files: { model: glb.length, maps: (await Promise.all(['mark', 'tone', 'props'].map((n) => size(`${n}.webp`)))).reduce((x, y) => x + y), small: (await Promise.all(['mark', 'tone', 'props'].map((n) => size(`${n}_small.webp`)))).reduce((x, y) => x + y), strings: await size('strings.json') },
  acts: await Promise.all((await readdir(path.join(DIR, 'act'))).map((f) => size(`act/${f}`))).then((x) => [Math.min(...x), Math.max(...x)]),
  meshes: g.meshes.length, vertices: prims.reduce((n, p) => n + a[p.attributes.POSITION].count, 0), triangles: prims.reduce((n, p) => n + a[p.indices].count / 3, 0), materials: g.materials.length, joints: g.skins[0].joints.length, morphs: prims.reduce((n, p) => n + (p.targets?.length ?? 0), 0),
  clips: g.animations.map((x) => x.name), seconds: +g.animations.reduce((n, x) => n + Math.max(...x.samplers.map((s) => a[s.input].max[0])), 0).toFixed(1), strings: JSON.parse(await readFile(path.join(DIR, 'strings.json'), 'utf8')).strings.length, maps, cm: CM,
}
await writeFile(path.join(SITE, 'src/data/facts.json'), JSON.stringify(facts, null, 1) + '\n'); console.log('FACTS', JSON.stringify(facts).slice(0, 700))

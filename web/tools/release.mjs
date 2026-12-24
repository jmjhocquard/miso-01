// Collects the files of a release: no local paths, no metadata, one checksum list.
// run: ./run.sh py scripts/miso_release_blend.py && node web/tools/release.mjs
import { createHash } from 'node:crypto'
import { copyFile, mkdir, readdir, readFile, rm, writeFile } from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { crc32, zstdCompressSync, constants } from 'node:zlib'
import sharp from 'sharp'

const ROOT = path.dirname(path.dirname(path.dirname(fileURLToPath(import.meta.url))))
const OUT = path.join(ROOT, 'release')
await mkdir(OUT, { recursive: true })
const PLAIN = 'miso_01_plain.blend'
for (const f of await readdir(OUT)) if (f !== PLAIN) await rm(path.join(OUT, f))

// the scene: every path into this computer is blanked, byte for byte, then the file is compressed the way Blender does it
const scene = await readFile(path.join(OUT, PLAIN))
let cleared = 0
for (const start of [ROOT, ROOT.replaceAll('\\', '/'), os.homedir(), os.homedir().replaceAll('\\', '/'), os.tmpdir()]) {
  const key = Buffer.from(start)
  for (let i = scene.indexOf(key); i >= 0; i = scene.indexOf(key, i + 1)) {
    const end = scene.indexOf(0, i)
    if (end - i > 1024) throw new Error('unexpected text at ' + i)
    scene.fill(0, i, end)
    cleared++
  }
}
await writeFile(path.join(OUT, 'miso_01.blend'), zstdCompressSync(scene, { params: { [constants.ZSTD_c_compressionLevel]: 12 } }))
await rm(path.join(OUT, PLAIN))
console.log('paths cleared in the scene:', cleared)

for (const f of ['miso_01.glb', 'miso_01_mobile.glb']) await copyFile(path.join(ROOT, 'exports', f), path.join(OUT, f))
await copyFile(path.join(ROOT, 'renders/miso_01_loop.mp4'), path.join(OUT, 'miso_01_loop.mp4'))
await copyFile(path.join(ROOT, 'LICENSE-ARTWORK.md'), path.join(OUT, 'LICENSE-ARTWORK.md'))

// the pictures: the same pixels without Blender's notes
const zip = []
for (const f of (await readdir(path.join(ROOT, 'renders'))).filter((x) => /^miso_01_.*\.png$/.test(x) && !/rig_\d/.test(x))) {
  const src = sharp(path.join(ROOT, 'renders', f))
  const png = await src.clone().png({ compressionLevel: 9 }).toBuffer()
  const same = Buffer.compare(await src.clone().raw().toBuffer(), await sharp(png).raw().toBuffer()) === 0
  if (!same) throw new Error('pixels changed: ' + f)
  await writeFile(path.join(OUT, f), png)
  zip.push([f, png])
}
zip.push(['LICENSE-ARTWORK.md', await readFile(path.join(ROOT, 'LICENSE-ARTWORK.md'))])

/** A plain ZIP: PNGs are compressed already, so the entries are only stored. */
function pack(entries) {
  const parts = []
  const list = []
  let at = 0
  for (const [name, data] of entries) {
    const n = Buffer.from(name)
    const h = Buffer.alloc(30)
    h.writeUInt32LE(0x04034b50, 0)
    h.writeUInt16LE(20, 4)
    h.writeUInt16LE(0x5d98, 12) // 2026-12-24
    h.writeUInt32LE(crc32(data), 14)
    h.writeUInt32LE(data.length, 18)
    h.writeUInt32LE(data.length, 22)
    h.writeUInt16LE(n.length, 26)
    const c = Buffer.alloc(46)
    c.writeUInt32LE(0x02014b50, 0)
    c.writeUInt16LE(20, 4)
    h.copy(c, 6, 4, 28)
    c.writeUInt32LE(at, 42)
    parts.push(h, n, data)
    list.push(c, n)
    at += 30 + n.length + data.length
  }
  const dir = Buffer.concat(list)
  const e = Buffer.alloc(22)
  e.writeUInt32LE(0x06054b50, 0)
  e.writeUInt16LE(entries.length, 8)
  e.writeUInt16LE(entries.length, 10)
  e.writeUInt32LE(dir.length, 12)
  e.writeUInt32LE(at, 16)
  return Buffer.concat([...parts, dir, e])
}
await writeFile(path.join(OUT, 'miso_01_pictures.zip'), pack(zip))

let sums = ''
const me = os.userInfo().username.toLowerCase()
for (const f of (await readdir(OUT)).sort()) {
  const b = await readFile(path.join(OUT, f))
  if (f !== 'LICENSE-ARTWORK.md' && b.toString('latin1').toLowerCase().includes(me + '\\')) throw new Error('local path left in ' + f)
  sums += `${createHash('sha256').update(b).digest('hex')}  ${f}\n`
  console.log(f.padEnd(36), (b.length / 1e6).toFixed(2), 'MB')
}
await writeFile(path.join(OUT, 'SHA256SUMS.txt'), sums)

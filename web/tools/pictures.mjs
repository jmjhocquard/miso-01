// Makes the pictures and the film of the site from the final renders.   run: node tools/pictures.mjs [folder with renders]
import { mkdir, readdir, rm, writeFile, copyFile, stat } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import sharp from 'sharp'

const WEB = path.dirname(path.dirname(fileURLToPath(import.meta.url)))
const SRC = path.resolve(process.argv[2] ?? path.join(path.dirname(WEB), 'renders'))
const PUB = path.join(WEB, 'public')
const WIDTHS = [640, 1280, 1920]
for (const d of ['gallery', 'making', 'film']) {
  await rm(path.join(PUB, d), { recursive: true, force: true })
  await mkdir(path.join(PUB, d), { recursive: true })
}
const webp = (img, w) => img.clone().resize({ width: w, kernel: 'lanczos3' }).webp({ quality: 84, smartSubsample: true, effort: 6 }).toBuffer()
let total = 0
const put = async (file, bytes) => {
  total += bytes.length
  await writeFile(path.join(PUB, file), bytes)
}
const sizes = {}
for (const f of (await readdir(SRC)).filter((x) => /^miso_01_.*\.png$/.test(x))) {
  const name = f.slice(8, -4)
  if (name.startsWith('rig_')) continue
  if (name === 'rig') continue
  const img = sharp(path.join(SRC, f)).removeAlpha()
  const { width, height } = await img.metadata()
  sizes[name] = [width, height]
  if (name === 'clay' || name === 'paint') await put(`making/${name}-1280.webp`, await webp(img, 1280))
  else if (name !== 'loop_beats') for (const w of WIDTHS.filter((w) => w <= width)) await put(`gallery/${name}-${w}.webp`, await webp(img, w))
}
// the rig: two views, the control shapes laid over the clay figure, on the page's own colour
const views = [0, 1].map((i) => ['a', 'b'].map((l) => path.join(SRC, `miso_01_rig_${i}${l}.png`)))
if (await stat(views[0][0]).catch(() => null)) {
  const one = await Promise.all(views.map(async ([a, b]) => sharp(a).composite([{ input: await sharp(b).toBuffer() }]).png().toBuffer()))
  const { width, height } = await sharp(one[0]).metadata()
  const both = await sharp({ create: { width: width * 2, height, channels: 4, background: '#00000000' } })
    .composite([{ input: one[0], left: 0, top: 0 }, { input: one[1], left: width, top: 0 }]).png().toBuffer()
  await writeFile(path.join(SRC, 'miso_01_rig.png'), await sharp(both).flatten({ background: '#e8ecef' }).png().toBuffer()) // the download needs its own light ground
  await put('making/rig-1600.webp', await sharp(both).webp({ quality: 88, alphaQuality: 95, effort: 6 }).toBuffer())
}
// the card that chat programs and social sites show for a link
const pack = path.join(SRC, 'miso_01_packshot.png')
if (sizes.packshot) await put('card.jpg', await sharp(pack).removeAlpha().resize(1200, 630, { fit: 'cover', position: 'centre' }).jpeg({ quality: 86, mozjpeg: true }).toBuffer())
const loop = path.join(SRC, 'miso_01_loop.mp4')
if (await stat(loop).catch(() => null)) {
  await copyFile(loop, path.join(PUB, 'film/miso_01_loop.mp4'))
  await put('film/poster.webp', await webp(sharp(path.join(SRC, 'loop_frames/f_0001.png')).removeAlpha(), 1080))
}
console.log(JSON.stringify(sizes), Math.round(total / 1000), 'KB of pictures')

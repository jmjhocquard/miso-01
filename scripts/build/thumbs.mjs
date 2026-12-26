// Pictures of the pages that are cut from the large plates.   node scripts/build/thumbs.mjs
import { mkdir } from 'node:fs/promises'
import { createRequire } from 'node:module'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
const V4 = path.dirname(path.dirname(fileURLToPath(import.meta.url))), WEB = path.join(path.dirname(V4), 'web'), sharp = createRequire(path.join(WEB, 'package.json'))('sharp'), P = (n) => path.join(V4, 'plates', n + '.png'), OUT = path.join(WEB, 'src/assets'); await mkdir(path.join(OUT, 'take'), { recursive: true })
const jpg = { quality: 92, chromaSubsampling: '4:4:4' }, save = (s, to) => s.jpeg(jpg).toFile(path.join(OUT, to + '.jpg'))
for (const n of ['bath', 'bean', 'feet', 'mark', 'rope', 'seam', 'shelf', 'soup']) await save(sharp(P(n)), n)
await sharp(P('share')).jpeg({ quality: 86 }).toFile(path.join(WEB, 'public/share.jpg'))
await save(sharp(P('wide')).resize(1600), 'take/wide'); await save(sharp(P('tall')).resize(900), 'take/tall'); await save(sharp(P('shelf')).resize({ width: 1600, height: 1000, fit: 'cover', position: 'center' }), 'take/shelf')
await save(sharp(P('share')).resize({ width: 1200, height: 750, fit: 'cover', position: 'right' }), 'take/glb')
await save(sharp(P('sheet_three')).extract({ left: 0, top: 130, width: 1300, height: 812 }), 'take/blender')
await save(sharp(P('soup')).resize({ width: 1200, height: 750, fit: 'cover' }), 'take/pictures')
await save(sharp(path.join(V4, 'release/out/miso-01-sheet.png')).resize(1200).extract({ left: 0, top: 0, width: 1200, height: 750 }), 'take/sheet')
// eight bowls in two rows, eight surfaces in eight stripes
const E = ['ripple', 'barrel', 'pod', 'koji', 'tofu', 'kabocha', 'dashi', 'mended'], w = 300, h = 375
await save(sharp({ create: { width: w * 4, height: h * 2, channels: 3, background: '#fff' } }).composite(await Promise.all(E.map(async (e, i) => ({ input: await sharp(P('cup_' + e)).resize({ width: w, height: h, fit: 'cover' }).toBuffer(), left: (i % 4) * w, top: Math.floor(i / 4) * h })))), 'take/bowls')
const S = await Promise.all(E.map(async (e) => { const f = path.join(V4, 'textures/bowls', e + '_base.png'), m = await sharp(f).metadata(); return { f, m } }))
await save(sharp({ create: { width: 1200, height: 750, channels: 3, background: '#fff' } }).composite(await Promise.all(S.map(async ({ f, m }, i) => ({ input: await sharp(f).extract({ left: Math.round(m.width * .30), top: Math.round(m.height * .28), width: Math.round(m.height * .115), height: Math.round(m.height * .575) }).resize(150, 750, { fit: 'fill' }).toBuffer(), left: i * 150, top: 0 })))), 'take/textures')
console.log('THUMBS')

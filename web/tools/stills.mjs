// Photographs him on the canvas of the built site: the pictures that stand in until the model has arrived, or for good without WebGL. Same renderer, so nothing jumps when he takes their place.
// First: npm run build && npm run preview -- --host 127.0.0.1      then: node tools/stills.mjs [shot ...]      Uses the graphics card for about a minute; SOFT=1 draws on the processor.
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from '@playwright/test'
import sharp from 'sharp'
const OUT = path.join(path.dirname(path.dirname(fileURLToPath(import.meta.url))), 'public/miso'), URL_ = process.env.SITE ?? 'http://127.0.0.1:4173/miso-01/'
// name: clip, second, flat, shot.
const FPS = 24, act = (id, frame) => [`act-${id}`, [id, frame / FPS, false, 'acts']]
const told = [...(await readFile(new URL('../src/data/clips.ts', import.meta.url), 'utf8')).matchAll(/id: '([\w-]+)'.*?still: \{ frame: (\d+)/g)].map((m) => act(m[1], +m[2]))
if (told.length !== 6) throw new Error(`${told.length} acts with a still moment, not 6`)
// One picture is as high as him divided by .6, see .still in story.css
const JOBS = { hero: ['soak', 0], lines: ['soak', 0, true], room: ['soak', 0], baths: ['soak', 0], acts: ['soak', 0], sit: ['serve', 2.3], end: ['sink', 1.9], ...Object.fromEntries(told) }
// the shadow on the table runs out before the picture ends
const fade = (x, y) => ({ blend: 'dest-in', input: Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="1500"><linearGradient id="g" x1="0" y1="0" x2="${x}" y2="${y}"><stop offset="0" stop-opacity="0"/><stop offset=".15"/><stop offset=".85"/><stop offset="1" stop-opacity="0"/></linearGradient><rect width="1500" height="1500" fill="url(#g)"/></svg>`) })
const pick = process.argv.slice(2), browser = await chromium.launch({ args: process.env.SOFT ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-compositing'] : ['--ignore-gpu-blocklist', ...(process.platform === 'win32' ? ['--use-angle=d3d11'] : [])] })
const page = await browser.newPage({ viewport: { width: 1500, height: 1500 } }); await mkdir(path.join(OUT, 'still'), { recursive: true })
await page.emulateMedia({ reducedMotion: 'reduce' }); await page.goto(`${URL_}?debug`); await page.waitForSelector('main[data-ready=true]', { state: 'attached', timeout: 60000 })
for (const [name, [clip, second, flat, shot = name]] of Object.entries(JOBS)) {
  if (pick.length && !pick.includes(name)) continue
  const url = await page.evaluate(([shot, clip, second, flat]) => {
    const { stage } = window.miso
    stage.frame(shot, true); stage.flat(!!flat, true); stage.play(clip, true); stage.seek(second)
    stage.gl.setPixelRatio(1); stage.gl.setSize(1500, 1500, false); stage.rig.resize(1500, 1500); stage.rig.to({ size: 0.6, x: 0, y: 0 }, true)
    stage.him.group.rotation.y = (stage.rig.turn * Math.PI) / 180; stage.him.update(0); stage.gl.render(stage.scene, stage.rig.camera)
    return stage.canvas.toDataURL('image/png')
  }, [shot, clip, second, flat])
  const png = await sharp(Buffer.from(url.split(',')[1], 'base64')).composite([fade(1, 0), fade(0, 1)]).png().toBuffer()
  for (const [s, w] of [['', 1500], ['_small', 760]]) await writeFile(path.join(OUT, 'still', `${name}${s}.webp`), await sharp(png).resize(w).webp({ quality: 86, alphaQuality: 92, effort: 6 }).toBuffer())
  console.log('STILL', name)
}
// the picture other pages show when somebody links here
const card = await browser.newPage({ viewport: { width: 1200, height: 630 } }); await card.emulateMedia({ reducedMotion: 'reduce' }); await card.goto(`${URL_}?debug`); await card.waitForSelector('main[data-ready=true]', { state: 'attached', timeout: 60000 }); await card.waitForTimeout(600)
await writeFile(path.join(OUT, '../share.jpg'), await sharp(await card.screenshot()).jpeg({ quality: 88, mozjpeg: true }).toBuffer()); console.log('STILL share'); await browser.close()

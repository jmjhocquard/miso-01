// Photographs him on the canvas of the site itself, with a clear ground: every picture of him that does not move. Same renderer as the playground, so nothing jumps when he takes the place of a picture.
// First: npm run dev (or a preview, SITE=...)      then: node tools/stills.mjs [name ...]      Uses the graphics card for about a minute; SOFT=1 draws on the processor.
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from '@playwright/test'
import sharp from 'sharp'
const OUT = path.join(path.dirname(path.dirname(fileURLToPath(import.meta.url))), 'public/miso/still'), URL_ = process.env.SITE ?? 'http://127.0.0.1:4321/miso-01/', FPS = 24, PX = 1500
const data = (f) => readFile(new URL(`../src/data/${f}`, import.meta.url), 'utf8')
const acts = [...(await data('clips.ts')).matchAll(/id: '([\w-]+)', clip.*?frames: \d+(?:, still: \{ frame: (\d+))?/g)].map((m) => [m[1], +(m[2] ?? 40)])
const baths = Object.keys(JSON.parse(await data('editions.json')))
// name: what he does, at which frame, seen how, how large in the picture. Acts are framed like tools/moves.mjs does it.
const JOBS = {
  hero: { shot: 'hero' }, studio: { shot: 'studio' }, stirred: { clip: 'startle', frame: 12, shot: 'hero' }, parts: { shot: 'lines', floor: '#EFE6D2' }, bones: { clip: 'greet', frame: 36, shot: 'studio', look: 'bones', floor: '#A92F14' }, end: { clip: 'sink', frame: 60, shot: 'end' }, sit: { clip: 'serve', frame: 55, shot: 'sit', floor: '#A92F14' }, walk: { clip: 'make-room', frame: 25, shot: 'acts', size: 0.56, y: -0.03, px: 720, floor: '#EFE6D2' },
  ...Object.fromEntries(acts.map(([id, frame]) => [`act-${id}`, { clip: id, frame, shot: 'acts', size: 0.56, y: -0.03, px: 720, floor: '#5A6321' }])),
  ...Object.fromEntries(baths.map((id) => [`bath-${id}`, { bath: id, shot: 'baths', px: 1100 }])),
}
// the shadow on the table runs out before the picture ends
const fade = (x, y) => ({ blend: 'dest-in', input: Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${PX}" height="${PX}"><linearGradient id="g" x1="0" y1="0" x2="${x}" y2="${y}"><stop offset="0" stop-opacity="0"/><stop offset=".15"/><stop offset=".85"/><stop offset="1" stop-opacity="0"/></linearGradient><rect width="100%" height="100%" fill="url(#g)"/></svg>`) })
const pick = process.argv.slice(2), browser = await chromium.launch({ args: process.env.SOFT ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-compositing'] : ['--ignore-gpu-blocklist', ...(process.platform === 'win32' ? ['--use-angle=d3d11'] : [])] })
const page = await browser.newPage({ viewport: { width: 1000, height: 1000 } }); await mkdir(OUT, { recursive: true })
await page.emulateMedia({ reducedMotion: 'reduce' }); await page.goto(`${URL_}playground/?debug`); await page.waitForSelector('main[data-ready=true]', { state: 'attached', timeout: 60000 })
await page.evaluate(() => { const { stage } = window.miso; cancelAnimationFrame(stage.raf); stage.tick = () => {}; stage.touch = () => {} })
for (const [name, { clip = 'soak', frame = 0, shot, flat = false, look = 'finished', bath = 'red-miso', size = 0.6, y = 0, px = PX, floor = '' }] of Object.entries(JOBS)) {
  if (pick.length && !pick.includes(name)) continue
  await page.evaluate((id) => document.querySelector(`[data-bath="${id}"]`).click(), bath)
  const url = await page.evaluate(([shot, clip, second, flat, look, size, y, px, floor]) => {
    const { stage } = window.miso
    if (floor) stage.floor(floor) // the ground he is shown on tints his shadow
    stage.keep({ left: 0, right: 0, top: 0, bottom: 0 }, true); stage.frame(shot, true); stage.flat(!!flat, true); stage.wear(look); stage.play('soak', true); stage.play(clip, true)
    for (let t = 0; t < second - 1e-6; t += 1 / 24) stage.him.update(1 / 24)
    for (let i = 0; i < 90; i++) stage.room.update(1 / 24) // the colour of the ground has arrived
    stage.gl.setPixelRatio(1); stage.gl.setSize(px, px, false); stage.rig.resize(px, px); stage.rig.to({ size, x: 0, y }, true)
    stage.him.group.rotation.y = (stage.rig.turn * Math.PI) / 180; stage.him.update(0); stage.gl.render(stage.scene, stage.rig.camera)
    return stage.canvas.toDataURL('image/png')
  }, [shot, clip, frame / FPS, flat, look, size, y, PX, floor])
  const png = await sharp(Buffer.from(url.split(',')[1], 'base64')).composite([fade(1, 0), fade(0, 1)]).png().toBuffer()
  for (const [s, w] of px > 800 ? [['', px], ['_small', 760]] : [['', px]]) {
    const one = sharp(png).resize(w)
    await writeFile(path.join(OUT, `${name}${s}.webp`), await one.clone().webp({ quality: 84, alphaQuality: 90, effort: 6 }).toBuffer())
    await writeFile(path.join(OUT, `${name}${s}.avif`), await one.clone().avif({ quality: 62, effort: 6 }).toBuffer())
  }
  console.log('STILL', name)
}
await browser.close()

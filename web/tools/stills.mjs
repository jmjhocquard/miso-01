// The still picture of every live part of the landing page: node tools/stills.mjs   (development server on 4321)
import { mkdirSync } from 'node:fs'
import sharp from 'sharp'
process.env.PLAYWRIGHT_BROWSERS_PATH ??= new URL('../../.tools/browsers', import.meta.url).pathname.slice(1)
const { chromium } = await import('@playwright/test')
const out = new URL('../public/stills/', import.meta.url).pathname.slice(1)
mkdirSync(out, { recursive: true })
const b = await chromium.launch({ args: ['--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu'] })
const p = await b.newPage({ viewport: { width: 700, height: 700 } })
p.on('pageerror', (e) => console.log('error', e.message))
await p.goto('http://127.0.0.1:4321/miso-01/lab/')
await p.waitForFunction(() => document.title === 'ready', null, { timeout: 60000 })
const ids = await p.evaluate(async () => { window.acts = await import('/miso-01/src/page/acts.ts'); return Object.keys(window.acts.ACTS) })
for (const id of ids) {
  if (process.argv.length > 2 && !process.argv.includes(id)) continue
  const url = await p.evaluate(async (id) => {
    const { stage, acts } = window
    const a = acts.ACTS[id]
    stage.show(false)
    if (a.broth) stage.broth(a.broth, true)
    await stage.bowl(a.bowl ?? 'ripple', true)
    stage.floor(a.ground, true)
    stage.light(a.light, true)
    const shot = acts.shotOf(a, acts.STILL)
    await stage.play(a.still[0], { who: 'page' })
    const { player } = stage.toy
    for (let i = 0; i < 400 && player.now.move.name !== a.still[0]; i++) stage.advance(1 / 24)
    const events = player.now.move.events.length > 0
    player.time = 0; player.mix.t = player.mix.d; stage.toy.calm()
    if (events) while (player.time * 24 < a.still[1]) stage.advance(1 / 48)
    else stage.seek(a.still[1] / 24)
    stage.frame(shot, true); stage.advance(0); stage.camera.to({}, true); stage.advance(0)
    const blob = await stage.snap(1500, 1500, null, shot)
    return new Promise((r) => { const f = new FileReader(); f.onload = () => r(f.result); f.readAsDataURL(blob) })
  }, id)
  const f = await sharp(Buffer.from(url.split(',')[1], 'base64')).resize(1200, 1200).webp({ quality: 84, alphaQuality: 82, effort: 6 }).toFile(`${out}${id}.webp`)
  console.log(id, Math.round(f.size / 1000), 'KB')
}
await b.close()

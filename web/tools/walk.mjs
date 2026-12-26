// Reads a page from top to bottom like a visitor and photographs every part: node tools/walk.mjs OUTDIR WxH [path] [ids,...] [still]
import { mkdirSync } from 'node:fs'
import sharp from 'sharp'
process.env.PLAYWRIGHT_BROWSERS_PATH ??= new URL('../../.tools/browsers', import.meta.url).pathname.slice(1)
const { chromium } = await import('@playwright/test')
const [out, size, path = '', ids = '', mode = ''] = process.argv.slice(2)
const [width, height] = size.split('x').map(Number)
mkdirSync(out, { recursive: true })
const b = await chromium.launch({ args: ['--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu'] })
const c = await b.newContext({ viewport: { width, height }, hasTouch: width < 900, isMobile: width < 900, deviceScaleFactor: 1, reducedMotion: mode === 'still' ? 'reduce' : 'no-preference' })
const p = await c.newPage()
p.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.log(m.text().slice(0, 400)) })
p.on('pageerror', (e) => console.log('ERROR', e.message))
await p.goto((process.env.SITE ?? 'http://127.0.0.1:4321/miso-01/') + path)
if (mode !== 'plain') await p.waitForFunction(() => document.documentElement.classList.contains('live'), null, { timeout: 20000 }).catch(() => console.log('not live'))
await p.waitForTimeout(1800)
const list = ids ? ids.split(',') : ['top', 'who', 'moods', 'story>1', 'story>2', 'story>3', 'soup', 'bowl', 'pantry', 'moves', 'bowls', 'matter', 'yours', 'take', 'end']
const shots = []
for (const id of list) {
  const y = await p.evaluate((id) => {
    const [a, n] = id.split('>')
    const el = n ? document.querySelector(`#${a} > :nth-child(${n})`) : document.getElementById(a.split('+')[0])
    const r = el.getBoundingClientRect()
    const extra = Number(a.split('+')[1] ?? 0) * innerHeight
    return r.top + scrollY + extra + (r.height > innerHeight * 1.05 && !extra && el.dataset.act ? (r.height - innerHeight) / 2 : 0)
  }, id)
  const from = await p.evaluate(() => scrollY)
  for (let i = 1; i <= 12; i++) { await p.evaluate((y) => scrollTo({ top: y, behavior: 'instant' }), from + ((y - from) * i) / 12); await p.waitForTimeout(45) }
  await p.waitForTimeout(2600)
  const f = `${out}/${String(shots.length).padStart(2, '0')}.png`
  await p.screenshot({ path: f })
  shots.push(f)
}
const wide = Number(process.env.TILE ?? (width > height ? 800 : 340))
const cols = Number(process.env.COLS ?? (width > height ? 3 : 7))
const tall = Math.round((wide * height) / width)
const rows = Math.ceil(shots.length / cols)
await sharp({ create: { width: cols * (wide + 8), height: rows * (tall + 8), channels: 3, background: '#888' } })
  .composite(await Promise.all(shots.map(async (f, i) => ({ input: await sharp(f).resize(wide, tall).toBuffer(), left: (i % cols) * (wide + 8), top: Math.floor(i / cols) * (tall + 8) })))).jpeg({ quality: 86 }).toFile(`${out}/all.jpg`)
await b.close()

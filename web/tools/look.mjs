// Pictures of the live stage: node tools/look.mjs OUTDIR WIDTHxHEIGHT "name|query|move:second|move:second" ...
import { mkdirSync } from 'node:fs'
process.env.PLAYWRIGHT_BROWSERS_PATH ??= new URL('../../.tools/browsers', import.meta.url).pathname.slice(1)
const { chromium } = await import('@playwright/test')
const [out, size, ...shots] = process.argv.slice(2)
const [width, height] = size.split('x').map(Number)
mkdirSync(out, { recursive: true })
const browser = await chromium.launch({ args: ['--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu'] })
const page = await browser.newPage({ viewport: { width, height } })
page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log(m.type(), m.text().slice(0, 900)) })
page.on('pageerror', (e) => console.log('error', e.message))
for (const s of shots) {
  const [name, query, ...at] = s.split('|')
  await page.goto(`http://127.0.0.1:4321/miso-01/lab/?${query}`)
  await page.waitForFunction(() => document.title === 'ready' || document.title === 'failed', null, { timeout: 60000 })
  if ((await page.title()) === 'failed') { console.log(name, 'failed'); continue }
  if (!at.length) { await page.waitForTimeout(600); await page.screenshot({ path: `${out}/${name}.png` }) }
  for (const [i, a] of at.entries()) {
    const [move, second] = a.split(':')
    // plays up to the moment, so that what flies is there too
    await page.evaluate(async ([m, t]) => {
      const { stage } = window
      if (stage.toy.player.now?.move.name !== m) { await stage.play(m, { who: 'page' }); while (stage.toy.player.now.move.name !== m) await new Promise((r) => setTimeout(r, 16)) }
      while (stage.toy.player.time < t - 0.012 && stage.toy.player.now.move.name === m) await new Promise((r) => requestAnimationFrame(r))
      stage.pause(true)
      await new Promise((r) => setTimeout(r, 120))
    }, [move, Number(second)])
    await page.screenshot({ path: `${out}/${name}${at.length > 1 ? '_' + i : ''}.png` })
    await page.evaluate(() => window.stage.pause(false))
  }
}
console.log(JSON.stringify(await page.evaluate(() => window.stage?.work)))
await browser.close()

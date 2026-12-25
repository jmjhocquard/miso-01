// How fast the pages are on this computer: node scripts/tests/measure.mjs [chromium|firefox|webkit] ...    SITE=https://... measures a published copy. The built site has to be served (npm run preview).
// First page: what is loaded at the start and after scrolling through, when text and the largest thing appear, how much jumps, the time between two pictures while it scrolls.
// Playground: what is loaded, when he is there, the time between two pictures while he moves, the work for one picture without waiting for the screen, and what is on the card.
import { existsSync } from 'node:fs'
import { writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '../..'), dir = ['web', 'web'].map((d) => path.join(root, d, 'package.json')), pw = createRequire(existsSync(dir[0]) ? dir[0] : dir[1])('@playwright/test')
const SITE = process.env.SITE ?? 'http://127.0.0.1:4173/miso-01/', out = {}
const mid = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)], high = (a, p) => [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(a.length * p))], r1 = (x) => Math.round(x * 10) / 10
const pace = (a) => ({ 'middle ms': r1(mid(a)), '95 % ms': r1(high(a, 0.95)), 'longest ms': r1(Math.max(...a)), pictures: a.length })

/** A fresh window that counts what arrives. */
async function open(browser, where) {
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage(), got = { bytes: 0, kinds: {} }
  page.on('response', async (r) => {
    const b = await r.body().catch(() => null); if (!b) return
    const n = Number(r.headers()['content-length'] ?? b.length), k = r.url().split('?')[0].split('.').pop().replace(/.*\/.*/, 'html').slice(0, 5)
    got.bytes += n; got.kinds[k] = (got.kinds[k] ?? 0) + Math.round(n / 1000)
  })
  await page.addInitScript(() => {
    window.seen = { lcp: 0, cls: 0 }
    for (const [type, f] of [['largest-contentful-paint', (e) => (window.seen.lcp = e.startTime)], ['layout-shift', (e) => { if (!e.hadRecentInput) window.seen.cls += e.value }]]) try { new PerformanceObserver((l) => l.getEntries().forEach(f)).observe({ type, buffered: true }) } catch { /* this browser does not say */ }
  })
  const t0 = Date.now(); await page.goto(SITE + where); return { page, got, t0 }
}
const kb = (g) => Math.round(g.bytes / 1000), text = (page) => page.evaluate(() => Math.round(performance.getEntriesByName('first-contentful-paint')[0]?.startTime ?? -1))
const scroll = (page) => page.evaluate(async () => {
  const a = [], end = document.documentElement.scrollHeight - innerHeight, long = Math.max(5000, (end / 1500) * 1000); let last = await new Promise(requestAnimationFrame); const from = last
  while (last - from < long) { const now = await new Promise(requestAnimationFrame); a.push(now - last); last = now; scrollTo({ top: (end * (now - from)) / long, behavior: 'instant' }) }
  return a.slice(5)
})

for (const name of process.argv.length > 2 ? process.argv.slice(2) : ['chromium']) {
  const browser = await pw[name].launch(name === 'chromium' ? { args: ['--ignore-gpu-blocklist', '--use-angle=d3d11'] } : {}), row = {}
  {
    const { page, got } = await open(browser, ''); await page.waitForLoadState('load'); await page.waitForTimeout(1500)
    row.first = { 'loaded KB': kb(got), kinds: { ...got.kinds }, 'first text ms': await text(page) }; Object.assign(row.first, await page.evaluate(() => ({ 'largest ms': Math.round(window.seen.lcp) })))
    row.first.scroll = pace(await scroll(page)); row.first['jumps (CLS)'] = await page.evaluate(() => +window.seen.cls.toFixed(4)); row.first['loaded KB, whole page'] = kb(got); await page.context().close()
  }
  {
    const { page, got, t0 } = await open(browser, 'playground/?debug'); await page.waitForSelector('main[data-ready=true]', { state: 'attached', timeout: 60000 }); const there = Date.now() - t0; await page.waitForTimeout(1500)
    const p = (row.playground = { 'loaded KB': kb(got), kinds: { ...got.kinds }, 'first text ms': await text(page), 'he is there ms': there })
    p.card = await page.evaluate(() => { const g = window.miso.stage.gl.getContext(), e = g.getExtension('WEBGL_debug_renderer_info'); return g.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : g.RENDERER) })
    for (const clip of ['hop', 'serve']) p[clip] = pace(await page.evaluate(async (clip) => {
      const a = []; window.miso.stage.play(clip); let last = await new Promise(requestAnimationFrame); const from = last
      while (last - from < 5000) { const now = await new Promise(requestAnimationFrame); a.push(now - last); last = now }
      return a.slice(5)
    }, clip))
    // no waiting for the screen: draw, then read one pixel, which only comes back when the card is done
    p.work = await page.evaluate(() => {
      const s = window.miso.stage, g = s.gl.getContext(), px = new Uint8Array(4), a = []; let cpu = 0; s.play('serve')
      for (let i = 0; i < 140; i++) { const t = performance.now(); s.advance(1 / 60); const c = performance.now() - t; g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); if (i >= 20) { a.push(performance.now() - t); cpu += c } }
      a.sort((x, y) => x - y); const n = s.gl.info
      return { 'picture ms, middle': +a[60].toFixed(2), '95 %': +a[114].toFixed(2), 'of it program': +(cpu / 120).toFixed(2), size: `${g.drawingBufferWidth}x${g.drawingBufferHeight}`, calls: n.render.calls, triangles: n.render.triangles, geometries: n.memory.geometries, textures: n.memory.textures }
    })
    p['memory MB'] = await page.evaluate(() => (performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1e6) : null))
  }
  out[name] = row; console.log('MEASURED', name, JSON.stringify(row)); await browser.close()
}
if (process.env.OUT) await writeFile(process.env.OUT, JSON.stringify(out, null, 1))

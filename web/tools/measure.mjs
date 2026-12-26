// How fast the pages are on this computer: node tools/measure.mjs [chromium|firefox|webkit] ...   The built site has to be served (npm run preview). SITE=https://... measures a published copy, OUT=file.json keeps the numbers.
// Landing: what is loaded before and after the figure, when words and the largest thing are there, when he is live, how much jumps, the time between two pictures while the page scrolls.
// Studio: the same for one lively move, and the work for one picture without waiting for the screen. SLOW=4 makes the processor so many times slower (Chromium only).
import { writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { existsSync } from 'node:fs'
const own = new URL('../../.tools/browsers', import.meta.url).pathname.replace(/^\/(\w:)/, '$1'); if (existsSync(own)) process.env.PLAYWRIGHT_BROWSERS_PATH ??= own
const pw = createRequire(import.meta.url)('@playwright/test'), SITE = process.env.SITE ?? 'http://127.0.0.1:4173/miso-01/', out = {}
const sorted = (a) => [...a].sort((x, y) => x - y), at = (a, p) => { const s = sorted(a); return s[Math.min(s.length - 1, Math.floor(s.length * p))] }, r1 = (x) => Math.round(x * 10) / 10
const pace = (a) => ({ 'middle ms': r1(at(a, 0.5)), '95 % ms': r1(at(a, 0.95)), 'longest ms': r1(Math.max(...a)), pictures: a.length })
async function open(browser, where, o) {
  const page = await (await browser.newContext(o)).newPage(), got = { bytes: 0, files: 0 }
  if (process.env.SLOW && browser.browserType().name() === 'chromium') await (await page.context().newCDPSession(page)).send('Emulation.setCPUThrottlingRate', { rate: +process.env.SLOW })
  page.on('response', async (r) => { const b = await r.body().catch(() => null); if (b) { got.bytes += Number(r.headers()['content-length'] ?? b.length); got.files++ } })
  await page.addInitScript(() => {
    window.seen = { lcp: 0, cls: 0 }
    for (const [type, f] of [['largest-contentful-paint', (e) => (window.seen.lcp = e.startTime)], ['layout-shift', (e) => { if (!e.hadRecentInput) window.seen.cls += e.value }]]) try { new PerformanceObserver((l) => l.getEntries().forEach(f)).observe({ type, buffered: true }) } catch { /* not in every browser */ }
    new MutationObserver((_, me) => { if (document.documentElement.classList.contains('live')) { window.seen.live = performance.now(); me.disconnect() } }).observe(document, { subtree: true, attributes: true, attributeFilter: ['class'] })
  })
  await page.goto(SITE + where); return { page, got }
}
const kb = (g) => ({ KB: Math.round(g.bytes / 1000), files: g.files })
const facts = (page) => page.evaluate(() => ({ 'first words ms': Math.round(performance.getEntriesByName('first-contentful-paint')[0]?.startTime ?? -1), 'largest ms': Math.round(window.seen.lcp), 'he is live ms': Math.round(window.seen.live ?? -1), 'jumps (CLS)': +window.seen.cls.toFixed(4) }))
const frames = (page, ms, scroll) => page.evaluate(async ([ms, scroll]) => {
  const a = [], end = document.documentElement.scrollHeight - innerHeight; let last = await new Promise(requestAnimationFrame); const from = last
  while (last - from < ms) { const now = await new Promise(requestAnimationFrame); a.push(now - last); last = now; if (scroll) scrollTo({ top: (end * (now - from)) / ms, behavior: 'instant' }) }
  return a.slice(5)
}, [ms, scroll])
for (const name of process.argv.length > 2 ? process.argv.slice(2) : ['chromium']) {
  const browser = await pw[name].launch(name === 'chromium' ? { args: ['--ignore-gpu-blocklist', '--use-angle=d3d11'] } : {}), row = {}
  for (const [size, o] of [['1440x900', { viewport: { width: 1440, height: 900 } }], ['390x844 at 3', { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3 }]]) {
    const { page, got } = await open(browser, '', o); await page.waitForFunction(() => document.documentElement.classList.contains('live'), null, { timeout: 90000 }); await page.waitForTimeout(1200)
    const r = (row[size] = { start: kb(got), ...(await facts(page)) }); r.standing = pace(await frames(page, 4000, false)); r.scrolling = pace(await frames(page, 14000, true)); r['whole page'] = kb(got); r['jumps (CLS)'] = (await facts(page))['jumps (CLS)']; await page.context().close()
  }
  const { page, got } = await open(browser, 'studio/#BigJump', { viewport: { width: 1440, height: 900 } }); await page.waitForFunction(() => document.documentElement.classList.contains('live'), null, { timeout: 90000 }); await page.waitForTimeout(1000)
  const s = (row.studio = { start: kb(got), ...(await facts(page)), 'a jump': pace(await frames(page, 4000, false)) })
  // no waiting for the screen: draw, then read one pixel, which only comes back when the card is done
  Object.assign(s, await page.evaluate(() => {
    const s = window.miso, g = s.gl.getContext(), px = new Uint8Array(4), a = []; let cpu = 0
    for (let i = 0; i < 140; i++) { const t = performance.now(); s.advance(1 / 60); s.draw(); const c = performance.now() - t; g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); if (i >= 20) { a.push(performance.now() - t); cpu += c } }
    a.sort((x, y) => x - y); const n = s.gl.info, e = g.getExtension('WEBGL_debug_renderer_info')
    return { 'one picture, middle ms': +a[60].toFixed(2), 'one picture, 95 % ms': +a[114].toFixed(2), 'of it program ms': +(cpu / 120).toFixed(2), drawn: `${g.drawingBufferWidth}x${g.drawingBufferHeight}`, calls: n.render.calls, triangles: n.render.triangles, textures: n.memory.textures, 'memory MB': performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1e6) : null, card: g.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : g.RENDERER) }
  }))
  out[name] = row; console.log('MEASURED', name, JSON.stringify(row, null, 1)); await browser.close()
}
if (process.env.OUT) await writeFile(process.env.OUT, JSON.stringify(out, null, 1))

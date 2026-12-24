// Measures the built site on this computer: bytes, time to the first drawing, frame rate, graphics memory of the scene.
// run: npm run preview, then node tools/measure.mjs [SITE]
import { chromium } from '@playwright/test'
const SITE = process.argv[2] ?? 'http://127.0.0.1:4173/miso-01/'
const b = await chromium.launch({ args: ['--ignore-gpu-blocklist', ...(process.platform === 'win32' ? ['--use-angle=d3d11'] : [])] })
const NETS = { unlimited: null, '10 Mbit/s, 100 ms': { offline: false, latency: 100, downloadThroughput: 1.25e6, uploadThroughput: 1.25e6 } }
const rows = {}
for (const [name, width, height, scale, cpu, q] of [['desktop', 1440, 900, 1, 1, 'desktop'], ['phone size, processor slowed 4x', 390, 844, 3, 4, 'mobile']]) for (const [net, limit] of Object.entries(NETS)) {
  const c = await b.newContext({ viewport: { width, height }, deviceScaleFactor: scale })
  const p = await c.newPage()
  const cdp = await c.newCDPSession(p)
  await cdp.send('Network.enable')
  if (limit) await cdp.send('Network.emulateNetworkConditions', limit)
  if (cpu > 1) await cdp.send('Emulation.setCPUThrottlingRate', { rate: cpu })
  let bytes = 0
  cdp.on('Network.loadingFinished', (e) => (bytes += e.encodedDataLength))
  const t = Date.now()
  await p.goto(`${SITE}?debug&still&quality=${q}`, { waitUntil: 'commit' })
  await p.waitForSelector('main[data-ready=true]', { timeout: 120000 })
  const ready = (Date.now() - t) / 1000
  const kb = Math.round(bytes / 1000)
  const paint = await p.evaluate(() => performance.getEntriesByName('first-contentful-paint')[0]?.startTime / 1000)
  await p.waitForTimeout(1500)
  await p.evaluate(() => document.querySelector('.moves li button').click())
  await p.waitForTimeout(500)
  const f = await p.evaluate(() => new Promise((done) => {
    const d = []; let last = performance.now()
    const go = (n) => { d.push(n - last); last = n; d.length < 300 ? requestAnimationFrame(go) : done(d.slice(5).sort((x, y) => x - y)) }
    requestAnimationFrame(go)
  }))
  const m = await p.evaluate(() => { const { gl, scene } = window.miso; let g = 0; const seen = new Set()
    scene.traverse((o) => { if (!o.geometry || seen.has(o.geometry)) return; seen.add(o.geometry); for (const a of [...Object.values(o.geometry.attributes), o.geometry.index]) if (a) g += (a.array ?? a.data?.array)?.byteLength ?? 0 })
    return { drawCalls: gl.info.render.calls, triangles: gl.info.render.triangles, geometryMB: +(g / 1e6).toFixed(1), textures: gl.info.memory.textures, programs: gl.info.programs.length, pixelRatio: gl.getPixelRatio() } })
  rows[`${name}; ${net}`] = { firstPaint: +paint.toFixed(2), toyReady: +ready.toFixed(2), KB: kb, medianFps: Math.round(1000 / f[Math.floor(f.length / 2)]), slowestOf100ms: +f[Math.floor(f.length * 0.99)].toFixed(1), ...m }
  await c.close()
}
console.log(JSON.stringify(rows, null, 1))
await b.close()

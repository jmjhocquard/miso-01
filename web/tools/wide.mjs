// What is wider than the window: node tools/wide.mjs WIDTH HEIGHT [path]
process.env.PLAYWRIGHT_BROWSERS_PATH ??= new URL('../../.tools/browsers', import.meta.url).pathname.slice(1)
const { chromium } = await import('@playwright/test')
const [w, h, path = ''] = process.argv.slice(2)
const b = await chromium.launch()
const p = await b.newPage({ viewport: { width: +w, height: +h } })
await p.goto((process.env.SITE ?? 'http://127.0.0.1:4321/miso-01/') + path)
await p.waitForTimeout(1200)
console.log(await p.evaluate(() => {
  const w = document.documentElement.clientWidth
  const held = (e) => { for (let x = e.parentElement; x && x !== document.body; x = x.parentElement) { const o = getComputedStyle(x); if (/auto|scroll|hidden|clip/.test(o.overflowX)) return true } return false }
  return [document.documentElement.scrollWidth, w, ...[...document.body.querySelectorAll('*')].filter((e) => { const r = e.getBoundingClientRect(); return r.width && (r.right > w + 1 || r.left < -1) && !held(e) }).sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right).slice(0, 9).map((e) => `${e.tagName}.${e.className.baseVal ?? e.className} ${Math.round(e.getBoundingClientRect().left)}..${Math.round(e.getBoundingClientRect().right)}`)].join('\n')
}))
await b.close()

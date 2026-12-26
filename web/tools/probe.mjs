// Runs a piece of code in the live stage and takes a picture: node tools/probe.mjs OUT.png WIDTHxHEIGHT QUERY "code"
import { readFileSync } from 'node:fs'
process.env.PLAYWRIGHT_BROWSERS_PATH ??= new URL('../../.tools/browsers', import.meta.url).pathname.slice(1)
const { chromium } = await import('@playwright/test')
const [out, size, query, code] = process.argv.slice(2)
const [width, height] = size.split('x').map(Number)
const browser = await chromium.launch({ args: ['--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu'] })
const page = await browser.newPage({ viewport: { width, height } })
page.on('console', (m) => console.log(m.text().slice(0, 900)))
page.on('pageerror', (e) => console.log('error', e.message))
await page.goto(`http://127.0.0.1:4321/miso-01/lab/?${query}`)
await page.waitForFunction(() => document.title === 'ready' || document.title === 'failed', null, { timeout: 60000 })
const text = code.startsWith('@') ? readFileSync(code.slice(1), 'utf8') : code
const r = await page.evaluate(`(async () => { ${text} })()`)
if (r !== undefined) console.log(typeof r === 'string' ? r : JSON.stringify(r))
await page.waitForTimeout(250)
if (out !== '-') await page.screenshot({ path: out })
await browser.close()

import { readFileSync } from 'node:fs'
import { expect, test, type Page } from '@playwright/test'
import { CLIPS } from '../src/data/clips'
import { at, open, pictures } from './helpers'

const EDITIONS = Object.entries(JSON.parse(readFileSync('src/data/editions.json', 'utf8')) as Record<string, { ground: string }>).map(([id, e]) => ({ id, ground: e.ground }))
const wide = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth - innerWidth)
/** Down the whole page in steps, so that everything that waits for its turn gets it. */
async function down(page: Page) {
  const high = await page.evaluate(() => document.documentElement.scrollHeight)
  for (let y = 0; y < high; y += 700) {
    await page.evaluate((to) => scrollTo({ top: to, behavior: 'instant' }), y)
    await page.waitForTimeout(60)
  }
}
const src = (page: Page, q: string) => page.locator(q).evaluate((i: HTMLImageElement) => i.currentSrc)

test('1. the first page arrives without a complaint and without the model', async ({ page }) => {
  const asked: string[] = []
  page.on('request', (r) => asked.push(r.url()))
  const problems = await open(page)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(/Please do\s*not stir/)
  await pictures(page, '#him img')
  await down(page)
  await pictures(page, 'main img')
  expect(await wide(page)).toBeLessThanOrEqual(0)
  expect(asked.filter((u) => /\.glb|strings\.json|three|playground\//.test(u))).toEqual([])
  expect(asked.filter((u) => new URL(u).origin !== new URL(page.url()).origin && !u.startsWith('blob:') && !u.startsWith('data:'))).toEqual([])
  expect(problems).toEqual([])
})
test('2. stirred, he jumps up and sinks back; ten times do not confuse him', async ({ page, browserName }) => {
  await open(page)
  await pictures(page, '#him img')
  const stir = page.locator('#stir')
  for (let i = 0; i < 10; i++) await stir.click({ delay: 5 })
  await expect(stir).toHaveText('He is counting')
  // the clip, or the picture of his fright where the browser has no AVIF
  await expect.poll(() => src(page, '#him img')).toMatch(browserName === 'webkit' ? /^blob:|still\/stirred/ : /^blob:/)
  await page.waitForTimeout(3600)
  await pictures(page, '#him img')
  await expect(page.locator('#him img')).toBeVisible()
  await expect.poll(() => src(page, '#him img')).not.toContain('stirred')
})
test('3. every verb shows its movement and its line', async ({ page, browserName }) => {
  await open(page)
  await at(page, '#acts')
  const verbs = page.locator('[data-act]')
  await expect(verbs).toHaveCount(CLIPS.length)
  for (const c of [CLIPS[1], CLIPS[13], CLIPS[17]]) {
    await page.locator(`[data-act=${c.id}]`).click()
    await expect(page.locator('#line')).toHaveText(c.line)
    await expect(page.locator(`[data-act=${c.id}]`)).toHaveAttribute('aria-current', 'true')
    await expect(page.locator('[data-act][aria-current]')).toHaveCount(1)
    // WebKit for Windows cannot open AVIF: there the still picture has to appear
    await expect.poll(() => src(page, '#actor img')).toMatch(browserName === 'webkit' ? /^blob:|act-/ : /^blob:/)
    await pictures(page, '#actor img')
  }
})
test('4. the baths change ground, figure and words together', async ({ page }) => {
  await open(page)
  await at(page, '#baths')
  for (const e of EDITIONS) {
    await page.locator(`input[name=bath][value=${e.id}]`).check({ force: true })
    await expect(page.locator(`[data-tub=${e.id}]`).first()).toHaveClass(/on/)
    expect((await page.locator('#baths').evaluate((x) => x.style.getPropertyValue('--bg'))).toLowerCase()).toBe(e.ground.toLowerCase())
  }
})
test('5. held still, nothing on the first page moves by itself', async ({ page }) => {
  await open(page)
  await at(page, '#acts')
  await page.locator('#still').evaluate((e) => (e as HTMLElement).click())
  await expect(page.locator('#still')).toHaveAttribute('aria-pressed', 'true')
  await page.locator('[data-act=hop]').click()
  await expect.poll(() => src(page, '#actor img')).toContain('act-hop')
  await page.waitForTimeout(1500)
  for (const [q, name] of [['#actor img', 'act-hop'], ['#him img', 'still/hero'], ['#walker img', 'still/walk']]) expect(await src(page, q), q).toContain(name)
  // stirred all the same, he is frightened as a picture and calms down again
  await page.locator('#stir').evaluate((e) => (e as HTMLElement).click())
  await expect.poll(() => src(page, '#him img')).toContain('still/stirred')
  await expect.poll(() => src(page, '#him img')).toContain('still/hero')
})
test('6. the making has twelve chapters, all pictures come, nothing sticks out', async ({ page }) => {
  const problems = await open(page, 'process/')
  await expect(page.locator('.chapter')).toHaveCount(12)
  for (const a of await page.locator('.index a').all()) expect(await page.locator((await a.getAttribute('href'))!).count()).toBe(1)
  await down(page)
  await pictures(page, 'main img')
  expect(await wide(page)).toBeLessThanOrEqual(0)
  // a picture opens when its upper edge is in the window, however tall it is
  for (const p of await page.locator('.plate:not(.bare)').all()) {
    await p.evaluate((e) => scrollBy({ top: e.getBoundingClientRect().top - innerHeight * 0.7, behavior: 'instant' }))
    await expect(p).toHaveClass(/open/)
  }
  expect(problems).toEqual([])
})
test('7. layers and comparisons follow the hand and the keyboard', async ({ page, isMobile }) => {
  await open(page, 'process/')
  for (const id of ['clay', 'cage', 'weights', 'bones', 'finished']) {
    await page.locator(`input[name=layer][value=${id}]`).check({ force: true })
    await expect(page.locator(`.layer[data-layer=${id}]`)).toHaveClass(/on/)
    await expect(page.locator('.layer.on')).toHaveCount(1)
  }
  const c = page.locator('.compare').first()
  await c.scrollIntoViewIfNeeded()
  const cut = () => c.evaluate((e) => parseFloat(e.style.getPropertyValue('--cut')))
  if (!isMobile) {
    await c.locator('input').focus()
    const a = await cut()
    for (let i = 0; i < 5; i++) await page.keyboard.press('ArrowRight')
    expect(await cut()).toBe(a + 5)
  }
  await c.locator('input').fill('80')
  expect(await cut()).toBe(80)
})
test('8. the credits name every tool with a link, and the licences are there', async ({ page, request }) => {
  const problems = await open(page, 'credits/')
  await expect(page.locator('.credits tbody tr')).toHaveCount(12)
  for (const a of await page.locator('.credits tbody a').all()) expect(await a.getAttribute('href')).toMatch(/^https:/)
  const text = await (await request.get(new URL('../licences.txt', page.url()).href)).text()
  for (const w of ['three 0.', 'Bagel Fat Project Authors', 'Bricolage Grotesque Project Authors', 'SIL OPEN FONT LICENSE', 'Arseny Kapoulkine']) expect(text.toLowerCase()).toContain(w.toLowerCase())
  expect(await wide(page)).toBeLessThanOrEqual(0)
  expect(problems).toEqual([])
})
test('9. from page to page and back', async ({ page, isMobile }) => {
  await open(page)
  const go = async (name: string) => {
    if (isMobile) {
      await page.locator('#menu-button').tap()
      await expect(page.locator('#menu-button')).toHaveAttribute('aria-expanded', 'true')
    }
    await page.locator('#menu').getByRole('link', { name }).click()
  }
  await go('Process')
  await expect(page).toHaveURL(/\/process\/$/)
  await expect(page.locator('#menu a[aria-current=page]')).toHaveText('Process')
  await go('Credits')
  await expect(page).toHaveURL(/\/credits\/$/)
  await page.goBack()
  await expect(page).toHaveURL(/\/process\/$/)
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
})
test('10. all links inside the site lead somewhere', async ({ page, request }) => {
  const seen = new Map<string, string>()
  for (const p of ['', 'playground/', 'process/', 'credits/']) {
    await open(page, p)
    for (const h of await page.locator('a[href]').evaluateAll((all) => (all as HTMLAnchorElement[]).map((a) => a.href))) if (new URL(h).origin === new URL(page.url()).origin) seen.set(h, p)
  }
  for (const [h, from] of seen) {
    const r = await request.get(h.split('#')[0])
    expect(r.status(), `${h} on ${from || 'the first page'}`).toBe(200)
    const id = new URL(h).hash.slice(1)
    if (id && !['pose', 'dress', 'inspect'].includes(id)) expect(await r.text(), `${h} on ${from || 'the first page'}`).toContain(`id="${id}"`)
  }
  expect(seen.size).toBeGreaterThan(20)
})

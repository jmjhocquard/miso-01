import { expect, test, type Page } from '@playwright/test'
import { colours, open, ready } from './helpers'

const SIZES = {
  'narrow phone': [360, 740], 'phone upright': [390, 844], 'tablet upright': [768, 1024], 'just below wide': [899, 900],
  'small phone sideways': [667, 375], 'phone sideways': [844, 390], 'large phone sideways': [932, 430], 'low window': [1100, 520], 'low desktop': [1280, 600], 'low laptop': [1100, 640], 'just above low': [1100, 660],
  'small tablet': [1024, 768], desktop: [1440, 900],
} as const

/** Controls that are cut off by the window or lie on top of one another. */
const faults = (page: Page) =>
  page.evaluate(() => {
    const seen = [...document.querySelectorAll('.stage button, .stage header a, .detail-text h3, .detail-text p, .box h2, .box p')].filter((e) => {
      const s = getComputedStyle(e)
      return e.getClientRects().length > 0 && s.visibility !== 'hidden' && !e.closest('.sr')
    })
    const box = seen.map((e) => ({ name: (e.getAttribute('aria-label') || e.textContent || '').trim().slice(0, 24), r: e.getBoundingClientRect() }))
    const out: string[] = []
    const [w, h] = [innerWidth, innerHeight]
    box.forEach((a, i) => {
      if (a.r.left < -1 || a.r.top < -1 || a.r.right > w + 1 || a.r.bottom > h + 1) out.push(`${a.name}: outside the window`)
      for (const b of box.slice(i + 1)) {
        const x = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left)
        const y = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top)
        if (x > 2 && y > 2) out.push(`${a.name} on ${b.name}`)
      }
    })
    return out
  })

for (const [name, [width, height]] of Object.entries(SIZES)) {
  test(`${name}: every control is on screen and none covers another`, async ({ page }) => {
    await page.setViewportSize({ width, height })
    await open(page, '&still')
    await ready(page)
    await page.waitForTimeout(700)
    const tabs = page.getByRole('group', { name: 'What to change' }).getByRole('button')
    expect(await faults(page), 'Play').toEqual([])
    for (const t of (await tabs.first().isVisible()) ? await tabs.all() : []) {
      await t.click()
      expect(await faults(page), (await t.textContent())!).toEqual([])
    }
    const view = page.getByRole('group', { name: 'View' })
    await view.getByRole('button', { name: 'Look closer' }).click()
    for (let i = 0; i < 7; i++) {
      expect(await faults(page), `Look closer, part ${i + 1}`).toEqual([])
      await page.getByRole('button', { name: 'Next' }).click()
    }
    await view.getByRole('button', { name: 'The box' }).click()
    expect(await faults(page), 'The box').toEqual([])
  })
}

test('while the toy loads, the wall shows below the eyelid and not an empty canvas', async ({ page }) => {
  let go = () => {}
  const held = new Promise<void>((r) => (go = r))
  await page.route('**/*.glb', async (r) => (await held, r.continue()))
  await page.goto('./?debug&still')
  const canvas = page.locator('.stage canvas')
  await canvas.waitFor({ state: 'attached' })
  await expect(canvas).toHaveCSS('visibility', 'hidden')
  go()
  await ready(page)
  await expect(canvas).toHaveCSS('visibility', 'visible')
})

test('before the script arrives the page is the colour of the eyelid', async ({ page }) => {
  let go = () => {}
  const held = new Promise<void>((r) => (go = r))
  await page.route('**/assets/index-*.js', async (r) => (await held, r.continue()))
  await page.goto('./?debug&still', { waitUntil: 'commit' })
  const root = page.locator('#root')
  await expect(root).toHaveCSS('background-color', 'rgb(226, 102, 31)')
  expect(await root.boundingBox()).toMatchObject({ x: 0, y: 0, ...page.viewportSize()! })
  go()
  await expect(page.locator('.lid')).toBeVisible()
})

for (const [width, height] of [[900, 700], [1024, 768], [1440, 900]]) {
  test(`the controls do not tint the toy at ${width} x ${height}`, async ({ page }) => {
    await page.setViewportSize({ width, height })
    await open(page, '&still')
    await ready(page)
    await page.waitForTimeout(1500)
    await page.getByRole('button', { name: 'Pause' }).click()
    const area = { x: width * 0.38, y: height * 0.2, width: width * 0.28, height: height * 0.62 }
    const shown = await colours(page, area)
    await page.addStyleTag({ content: '.play { visibility: hidden; } .play::before, .play *::before { display: none !important; }' })
    const alone = await colours(page, area)
    expect(alone.orange).toBeGreaterThan(0.05)
    for (const c of ['orange', 'green'] as const) expect(Math.abs(shown[c] - alone[c]) / alone[c], c).toBeLessThan(0.02)
  })
}

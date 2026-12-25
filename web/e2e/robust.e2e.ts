import { expect, test } from '@playwright/test'
import { him, open, ready, until } from './helpers'

test('18. without WebGL the pictures stay and the page says why', async ({ page }) => {
  await page.addInitScript(() => {
    const get = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, kind: string, ...rest: unknown[]) {
      return kind.startsWith('webgl') ? null : (get as any).call(this, kind, ...rest)
    } as any
  })
  await page.goto('./?debug')
  await expect(page.locator('main[data-ready=without]')).toBeAttached()
  await expect(page.locator('#news')).toContainText('The pictures stay')
  await expect(page.locator('#top img')).toBeVisible()
  await expect(page.locator('#colophon a').first()).toBeAttached()
  // each scene with him in it has a picture of its own
  const shown: string[] = []
  for (const s of await page.locator('[data-shot]').all()) {
    await s.scrollIntoViewIfNeeded()
    const i = s.locator('.still')
    await expect.poll(() => i.evaluate((e: HTMLImageElement) => e.complete && e.naturalWidth > 100), { message: (await s.getAttribute('data-scene'))! }).toBe(true)
    shown.push(await i.evaluate((e: HTMLImageElement) => e.currentSrc))
  }
  expect(new Set(shown).size).toBe(shown.length)
})
test('19. without scripts the story can be read to its end', async ({ browser, baseURL }) => {
  const c = await browser.newContext({ javaScriptEnabled: false, baseURL })
  const page = await c.newPage()
  await page.goto('./')
  await expect(page.locator('#top img')).toBeVisible()
  await expect(page.getByText('The studio needs JavaScript')).toBeAttached()
  await expect(page.locator('#plates img')).toHaveCount(9)
  await c.close()
})
test('20. a broken download leaves the page whole', async ({ page }) => {
  await page.route('**/miso/*.glb', (r) => r.abort())
  await page.goto('./?debug')
  await expect(page.locator('main[data-ready=without]')).toBeAttached()
  await expect(page.locator('#news')).toContainText('could not be brought')
  await expect(page.locator('#top img')).toBeVisible()
})
test('21. a slow connection shows the picture first', async ({ page }) => {
  await page.route('**/miso/*.glb', async (r) => {
    await new Promise((f) => setTimeout(f, 2500))
    await r.continue()
  })
  await page.goto('./?debug')
  await expect(page.locator('#top img')).toBeVisible()
  await expect(page.locator('main')).not.toHaveAttribute('data-ready', 'true')
  await ready(page)
})
test('22. nothing is drawn while he is out of sight', async ({ page }) => {
  await open(page)
  await ready(page)
  await page.locator('#plates').evaluate((e) => e.scrollIntoView({ behavior: 'instant', block: 'start' }))
  await page.waitForTimeout(1500)
  const a = (await him(page)).frame
  await page.waitForTimeout(1500)
  expect((await him(page)).frame - a).toBeLessThanOrEqual(1)
})
test('23. back from a hidden tab he goes on, and the soup does not jump', async ({ page }) => {
  // the clock of the pictures, with a gap of one minute whenever the test asks for it
  await page.addInitScript(() => {
    const real = requestAnimationFrame.bind(window)
    let skip = 0
    window.requestAnimationFrame = (f) => real((t) => f(t + skip))
    ;(window as any).sleepFor = (ms: number) => (skip += ms)
  })
  await open(page)
  await ready(page)
  await until(page, "h.playing === 'soak' && h.time > 0.5")
  const r = await page.evaluate(async () => {
    const s = (window as any).miso.stage
    const h = s.him
    const hide = (on: boolean) => {
      Object.defineProperty(document, 'hidden', { configurable: true, value: on })
      document.dispatchEvent(new Event('visibilitychange'))
    }
    const wave = () => Math.max(...Array.from(h.shared.uWave.value as Float32Array, Math.abs))
    const frames = () => s.gl.info.render.frame as number
    hide(true)
    const asleep = frames()
    const time = h.time as number
    await new Promise((f) => setTimeout(f, 700))
    const drawn = frames() - asleep
    ;(window as any).sleepFor(60_000)
    hide(false)
    let top = 0
    let step = 0
    let last = h.time as number
    const from = frames()
    while (frames() < from + 12) {
      await new Promise(requestAnimationFrame)
      top = Math.max(top, wave())
      step = Math.max(step, h.time - last)
      last = h.time
    }
    // and one long step in the middle of the picture: a computer that was busy
    ;(window as any).sleepFor(60_000)
    const to = frames()
    while (frames() < to + 12) {
      await new Promise(requestAnimationFrame)
      top = Math.max(top, wave())
      step = Math.max(step, h.time - last)
      last = h.time
    }
    return { drawn, top, step, on: last - time }
  })
  expect(r.drawn).toBe(0)
  expect(r.on).toBeGreaterThan(0.1)
  expect(r.step).toBeLessThanOrEqual(0.201) // at most .1 seconds for each picture, two of them between two looks
  expect(r.top).toBeLessThan(0.01)
})
test('24. opened at a place without him, nothing is drawn; scrolled up, he is there', async ({ page }) => {
  await open(page, '#plates')
  await ready(page)
  await page.waitForTimeout(1200)
  const a = (await him(page)).frame
  await page.waitForTimeout(1200)
  expect((await him(page)).frame - a).toBeLessThanOrEqual(1)
  await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }))
  await expect.poll(async () => (await him(page)).frame).toBeGreaterThan(a + 5)
})
test('25. when the live picture is lost, the page shows the still ones and leaves the studio', async ({ page }) => {
  await open(page, '#studio')
  await ready(page)
  await expect(page.locator('#studio-room')).toBeVisible()
  await page.evaluate(() => (window as any).miso.stage.gl.getContext().getExtension('WEBGL_lose_context').loseContext())
  await expect(page.locator('html')).toHaveClass(/no3d/)
  await expect(page.locator('#studio-room')).toBeHidden()
  await expect(page.locator('.still').first()).toHaveCSS('opacity', '1')
  // the pictures further down were not fetched while he was there; now they are
  const last = page.locator('.still').last()
  await last.scrollIntoViewIfNeeded()
  await expect.poll(() => last.evaluate((i: HTMLImageElement) => i.currentSrc.includes('/still/') && i.naturalWidth > 100)).toBe(true)
})

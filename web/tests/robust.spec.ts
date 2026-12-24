import { expect, test, type Locator } from '@playwright/test'
import { facts, open, ready } from './helpers'

test('without WebGL the page explains itself and keeps its pictures', async ({ page }) => {
  await open(page, '&nogl')
  await expect(page.getByRole('heading', { name: 'This browser cannot show the 3D toy' })).toBeVisible()
  await expect(page.locator('.fallback img')).toBeVisible()
  await expect(page.locator('.downloads li')).toHaveCount(5)
})

test('a broken download shows a message and a way to try again', async ({ page }) => {
  await page.route('**/models/*.glb', (r) => r.abort())
  await page.goto('./?debug')
  await expect(page.getByRole('heading', { name: 'The 3D toy did not load' })).toBeVisible()
  await page.unroute('**/models/*.glb')
  await page.getByRole('button', { name: 'Try again' }).click()
  await ready(page)
})

test('a slow connection shows progress on the eyelid', async ({ page }) => {
  await page.route('**/models/*.glb', async (r) => {
    await new Promise((f) => setTimeout(f, 2500))
    await r.continue()
  })
  await page.goto('./?debug')
  await expect(page.locator('.lid')).toBeVisible()
  await expect(page.getByRole('progressbar')).toBeAttached()
  await ready(page)
  await expect(page.locator('.lid')).toHaveAttribute('data-open', 'true')
})

test('stops drawing when nothing moves and when it is off screen', async ({ page }) => {
  await open(page, '&still')
  await ready(page)
  await page.getByRole('button', { name: 'Pause' }).click()
  await page.waitForTimeout(2500)
  const a = (await facts(page)).frame
  await page.waitForTimeout(1500)
  expect((await facts(page)).frame - a).toBeLessThanOrEqual(1)
  await page.getByRole('button', { name: 'Pause' }).click()
  await page.getByRole('button', { name: 'Nod off' }).click()
  await page.locator('#downloads').scrollIntoViewIfNeeded()
  await page.waitForTimeout(1200)
  const b = (await facts(page)).frame
  await page.waitForTimeout(1500)
  expect((await facts(page)).frame - b).toBeLessThanOrEqual(1)
})

test('memory stays level through heavy use and is given back at the end', async ({ page }) => {
  // This counts objects, not speed. Without a graphics card one picture can take seconds, and a real click waits for several of them.
  // There the buttons are pressed by script, one picture each, in a smaller window. The rounds and what may be counted stay the same.
  if (process.env.CI) {
    test.slow()
    await page.setViewportSize({ width: 920, height: 680 })
  }
  const press = (b: Locator) => (process.env.CI ? b.evaluate((e: HTMLElement) => new Promise<void>((r) => (e.click(), requestAnimationFrame(() => r())))) : b.click())
  await open(page, '&still')
  await ready(page)
  const round = async () => {
    for (const n of ['Look closer', 'The box', 'Play']) {
      await press(page.getByRole('group', { name: 'View' }).getByRole('button', { name: n }))
      await page.waitForTimeout(700)
    }
    for (const b of await page.locator('.colours li button, .light li button, .poses li button').all()) await press(b)
    await page.waitForTimeout(900)
  }
  const count = async () => (({ geometries, textures, programs }) => ({ geometries, textures, programs }))(await facts(page))
  // the first rounds load the carton and the other lights; a slow machine needs one more to draw them all.
  // Something that grows with every round never settles and fails here.
  await round()
  let a = await count()
  let settled = false
  for (let i = 0; i < 3 && !settled; i++) {
    await round()
    const next = await count()
    settled = JSON.stringify(next) === JSON.stringify(a)
    a = next
  }
  expect(settled, `still growing: ${JSON.stringify(a)}`).toBe(true)
  // from then on nothing may be added
  for (let i = 0; i < 5; i++) await round()
  const b = await facts(page)
  expect(b.geometries).toBe(a.geometries)
  expect(b.textures).toBe(a.textures)
  expect(b.programs).toBe(a.programs)
})

test('comes back after the graphics card drops the picture', async ({ page }) => {
  const problems = await open(page, '&still')
  await ready(page)
  await page.evaluate(() => {
    const w = window as any
    w.before = w.miso
    w.miso.gl.getContext().getExtension('WEBGL_lose_context').loseContext()
  })
  await expect.poll(() => page.evaluate(() => (window as any).miso !== (window as any).before), { timeout: 30_000 }).toBe(true)
  await ready(page)
  await page.waitForTimeout(800)
  expect((await facts(page)).calls).toBeGreaterThan(20)
  expect(await page.evaluate(() => (window as any).before.gl.info.memory.geometries)).toBeLessThanOrEqual(1)
  expect(problems.filter((p) => !/context lost/i.test(p))).toEqual([])
})

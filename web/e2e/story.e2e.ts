import { expect, test } from '@playwright/test'
import { CLIPS } from '../src/data/clips'
import { drawn, him, open, ready, until } from './helpers'

test('1. he arrives, without a word of complaint from the browser', async ({ page }) => {
  const problems = await open(page)
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  await ready(page)
  await page.waitForTimeout(800)
  expect(await drawn(page)).toBeGreaterThan(0.05)
  expect((await him(page)).clip).toBe('soak')
  expect(problems).toEqual([])
})
test('2. left alone he soaks, and after a while finds something to do by himself', async ({ page }) => {
  test.setTimeout(process.env.CI ? 480_000 : 150_000)
  // half a minute of his time is 300 pictures: a small window, where the processor has to draw them
  if (process.env.CI) await page.setViewportSize({ width: 560, height: 420 })
  await open(page)
  await ready(page)
  await until(page, "h.playing === 'rock' && h.time > 1", 60_000)
  expect((await him(page)).mode).toBe('rest')
  await until(page, "h.playing === 'soak'")
})
test('3. a wish during a fright is kept and done afterwards', async ({ page }) => {
  await open(page)
  await ready(page)
  await page.evaluate(() => { const s = (window as any).miso.stage; s.play('startle'); s.play('greet') })
  expect((await him(page)).clip).toBe('startle')
  expect((await him(page)).wish).toBe('greet')
  await until(page, "h.playing === 'greet'")
})
test('4. called back in the middle of a walk he hops home, he does not slide', async ({ page }) => {
  await open(page)
  await ready(page)
  await page.evaluate(() => (window as any).miso.stage.play('closer'))
  await until(page, "h.playing === 'closer' && h.time > 2.6")
  expect((await him(page)).away).toBeGreaterThan(0.05)
  await page.evaluate(() => (window as any).miso.stage.play('serve'))
  expect((await him(page)).mode).toBe('return')
  await until(page, 'h.group.position.y > 0.02')
  await until(page, "h.playing === 'serve'")
  await page.waitForTimeout(400)
  expect((await him(page)).away).toBeLessThan(0.02)
})
test('5. every movement runs from the bath and back to it', async ({ page }) => {
  test.setTimeout(240_000)
  await open(page)
  await ready(page)
  for (const c of CLIPS.filter((x) => x.id !== 'soak')) {
    await page.evaluate((id) => { const s = (window as any).miso.stage; s.play(id, true); s.him.speed = 4 }, c.id)
    await until(page, "h.playing === 'soak'", 15_000)
    expect((await him(page)).away, c.id).toBeLessThan(0.012)
  }
})
test('6. the same button ten times does not confuse him', async ({ page }) => {
  await open(page)
  await ready(page)
  const stir = page.getByRole('button', { name: 'Stir him anyway' })
  for (let i = 0; i < 10; i++) await stir.click({ delay: 10 })
  await until(page, "h.playing === 'startle'")
  await until(page, "h.playing === 'soak'", 25_000)
  expect((await him(page)).mode).toBe('rest')
})
test('7. the soup answers to a finger', async ({ page }) => {
  await open(page, '#studio')
  await ready(page)
  await page.evaluate(() => { const s = (window as any).miso.stage; s.orbit(0, 30) })
  await page.waitForTimeout(1500)
  const hit = await page.evaluate(() => {
    const s = (window as any).miso.stage, b = s.canvas.getBoundingClientRect()
    for (let y = b.top + 20; y < b.bottom; y += 12) for (let x = b.left + 20; x < b.right; x += 12) if (s.stir(x, y)) return [x, y]
    return null
  })
  expect(hit).not.toBeNull()
  // 0.3 seconds of his own time, however slowly this computer draws. The clip is a loop of 8 seconds
  const { time } = await him(page)
  await until(page, `(h.time - ${time} + 8) % 8 > 0.29`)
  expect((await him(page)).wave).toBeGreaterThan(1e-4)
})
test('8. scrolling through the whole story leaves nothing broken', async ({ page }) => {
  const problems = await open(page)
  await ready(page)
  for (const id of ['lines', 'room', 'matter', 'baths', 'acts', 'making', 'sit', 'plates', 'colophon']) {
    await page.locator(`#${id}`).evaluate((e) => e.scrollIntoView({ behavior: 'instant', block: 'start' }))
    await page.waitForTimeout(350)
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), id).toBeLessThanOrEqual(0)
  }
  expect(problems).toEqual([])
})
test('28. the steps of the making go on one by one, and from the last back to the first', async ({ page }) => {
  await open(page)
  const strip = page.locator('.strip')
  const left = () => strip.evaluate((e) => e.scrollLeft)
  const next = page.getByRole('button', { name: 'Next step' })
  await next.click()
  await expect.poll(left).toBeGreaterThan(100)
  let back = false
  for (let i = 0; i < 9 && !back; i++) {
    await page.waitForTimeout(900)
    await next.click()
    await page.waitForTimeout(900)
    back = (await left()) < 2
  }
  expect(back).toBe(true)
})
test('29. a picture opens when its upper edge is in the window, however tall it is', async ({ page }) => {
  await open(page)
  for (const plate of await page.locator('.matter .plate, .plates .plate').all()) {
    await plate.evaluate((e) => scrollBy({ top: e.getBoundingClientRect().top - innerHeight * 0.7, behavior: 'instant' }))
    await expect(plate.locator('.frame')).toHaveClass(/open/, { timeout: 2000 })
  }
})

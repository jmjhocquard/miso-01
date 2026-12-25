import { expect, test } from '@playwright/test'
import { drawn, him, open, ready, rested, turned, until } from './helpers'

test('9. the studio turns him: front, side, back, face, hand, bowl', async ({ page }) => {
  await open(page, '#studio')
  await ready(page)
  await expect(page.locator('#studio-room')).toBeVisible()
  const view = page.getByLabel('View')
  const seen = new Set<string>()
  for (const v of await view.locator('option').evaluateAll((o) => o.map((x) => (x as HTMLOptionElement).value))) {
    await view.selectOption(v)
    seen.add((await rested(page)).map((x) => x.toFixed(1)).join())
    expect(await drawn(page), v).toBeGreaterThan(0.03)
  }
  expect(seen.size).toBeGreaterThanOrEqual(5)
})
test('10. dragging turns him, a tap does not', async ({ page, isMobile }) => {
  test.skip(isMobile, 'touch is tested in 14')
  await open(page, '#studio')
  await ready(page)
  const a = await rested(page)
  await page.mouse.move(1000, 300)
  await page.mouse.down()
  await page.mouse.move(1250, 300, { steps: 8 })
  await page.mouse.up()
  await turned(page, a, 0.3)
  const b = await rested(page)
  await page.mouse.click(1000, 300)
  await page.waitForTimeout(600)
  const c = (await him(page)).eye
  expect(Math.hypot(c[0] - b[0], c[2] - b[2])).toBeLessThan(0.02)
})
test('11. hold, slider and slow motion', async ({ page }) => {
  await open(page, '#studio')
  await ready(page)
  await page.getByLabel('What he does').selectOption('hop')
  await page.getByRole('button', { name: 'Hold' }).click()
  await page.locator('#scrub').fill('1')
  expect((await him(page)).clip).toBe('hop')
  expect((await him(page)).time).toBeCloseTo(1, 1)
  const t = (await him(page)).time
  await page.waitForTimeout(1000)
  expect((await him(page)).time).toBe(t)
  await page.getByRole('button', { name: 'Go on' }).click()
  await expect.poll(async () => (await him(page)).time).not.toBe(t)
  // a fifth of his speed: his clock against the clock of the pictures
  const pace = () =>
    page.evaluate(async () => {
      const h = (window as any).miso.stage.him
      const from = h.time as number
      let sum = 0
      let last = await new Promise<number>(requestAnimationFrame)
      for (let i = 0; i < 12; i++) {
        const now = await new Promise<number>(requestAnimationFrame)
        sum += Math.min(0.1, (now - last) / 1000)
        last = now
      }
      return (h.time - from) / sum
    })
  await page.getByLabel('What he does').selectOption('rocks himself')
  await until(page, "h.playing === 'rock' && h.time > 0.5")
  expect(await pace()).toBeGreaterThan(0.7)
  await page.getByLabel('Speed').selectOption({ label: 'a fifth of his' })
  expect(await pace()).toBeLessThan(0.35)
})
test('12. the back button leaves the studio, the page is where it was', async ({ page }) => {
  await open(page)
  await ready(page)
  await page.locator('#sit').evaluate((e) => e.scrollIntoView({ behavior: 'instant' }))
  await page.waitForTimeout(500)
  const y = await page.evaluate(() => scrollY)
  await page.getByRole('link', { name: 'Open the studio' }).click()
  await expect(page.locator('#studio-room')).toBeVisible()
  await page.goBack()
  await expect(page.locator('#studio-room')).toBeHidden()
  expect(Math.abs((await page.evaluate(() => scrollY)) - y)).toBeLessThan(4)
})
test('13. memory stays level through heavy use', async ({ page }) => {
  await open(page, '#studio')
  await ready(page)
  const round = async () => {
    for (const [n, all] of [['bath', 5], ['light', 3], ['look', 3]] as const) {
      const s = page.locator(`#sentence select[name=${n}]`)
      const o = await s.locator('option').evaluateAll((x) => x.map((e) => (e as HTMLOptionElement).value))
      for (const v of o.slice(0, all)) {
        const before = (await him(page)).frame
        await s.selectOption(v)
        await page.waitForTimeout(120)
        // a slow computer may not have drawn the choice yet, and what was never drawn does not count
        await expect.poll(async () => (await him(page)).frame).toBeGreaterThan(before + 2)
      }
      await s.selectOption(o[0])
    }
    await page.waitForTimeout(600)
    const { geometries, textures, programs } = await him(page)
    return { geometries, textures, programs }
  }
  await round()
  const a = await round()
  for (let i = 0; i < 3; i++) await round()
  expect(await round()).toEqual(a)
})
test('26. held still in the middle of a walk he still gets home and hears the next wish', async ({ page }) => {
  await open(page, '#studio')
  await ready(page)
  await page.evaluate(() => { const s = (window as any).miso.stage; s.setStill(true); s.play('closer') })
  await until(page, "h.playing === 'closer' && h.time > 2.6")
  await page.evaluate(() => (window as any).miso.stage.play('greet'))
  await until(page, "h.playing === 'greet'")
  await until(page, "h.playing === 'soak' && h.mind.mode === 'rest'")
  expect((await him(page)).away).toBeLessThan(0.012)
  expect((await him(page)).high).toBeLessThan(0.02)
})
test('27. a clip that is asked for in the last moment of another one plays to its end', async ({ page }) => {
  await open(page, '#studio')
  await ready(page)
  await page.evaluate(() => (window as any).miso.stage.play('greet'))
  await until(page, "h.playing === 'greet' && h.time > 3.8")
  await page.evaluate(() => (window as any).miso.stage.play('dip'))
  await until(page, "h.playing === 'dip' && h.time > 2")
})

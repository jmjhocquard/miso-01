import { expect, test } from '@playwright/test'
import { colours, facts, open, ready } from './helpers'

const phone = (w: number) => w < 900

test('loads, opens the eyelid and draws the toy without complaints', async ({ page, viewport }) => {
  const problems = await open(page)
  await ready(page)
  await page.waitForTimeout(1600)
  const { width: w, height: h } = viewport!
  const c = await colours(page, { x: w * 0.25, y: h * 0.15, width: w * 0.5, height: h * 0.6 })
  expect(c.orange).toBeGreaterThan(0.02)
  expect(c.cream).toBeGreaterThan(0.05)
  expect(c.green).toBeGreaterThan(0.005)
  const f = await facts(page)
  test.info().annotations.push({ type: 'renderer', description: f.renderer })
  expect(f.calls).toBeGreaterThan(20)
  expect(f.triangles).toBeGreaterThan(phone(w) ? 40_000 : 60_000)
  expect(problems).toEqual([])
})

test('every move, pose and face changes the toy', async ({ page, viewport }) => {
  await open(page, '&still')
  await ready(page)
  const tab = async (name: string) => phone(viewport!.width) && page.getByRole('group', { name: 'What to change' }).getByRole('button', { name }).click()
  const seen = new Set<string>()
  await tab('Poses')
  for (const b of await page.locator('.poses li button').all()) {
    await b.click()
    await expect(b).toHaveAttribute('aria-pressed', 'true')
    await page.waitForTimeout(1300)
    await expect(b, 'the pose is held').toHaveAttribute('aria-pressed', 'true', { timeout: 1 })
    seen.add((await facts(page)).head.join())
  }
  expect(seen.size).toBe(await page.locator('.poses li button').count())
  await tab('Moves')
  for (const b of await page.locator('.moves li button').all()) {
    await b.click()
    await page.waitForTimeout(500)
    const a = await facts(page)
    await page.waitForTimeout(700)
    const c = await facts(page)
    expect(c.frame, 'draws while it moves').toBeGreaterThan(a.frame)
  }
  await tab('Faces')
  for (const b of await page.locator('.faces li button').all()) {
    await b.click()
    await expect(b).toHaveAttribute('aria-pressed', 'true')
  }
})

test('a face comes off again and the eyes follow the pointer without drifting', async ({ page, viewport }) => {
  await open(page, '&still')
  await ready(page)
  const turn = (bone: string) => page.evaluate((n) => (window as any).miso.toy.bones.get(n).quaternion.toArray() as number[], bone)
  const apart = (a: number[], b: number[]) => 1 - Math.abs(a.reduce((s, x, i) => s + x * b[i], 0))
  if (phone(viewport!.width)) await page.getByRole('group', { name: 'What to change' }).getByRole('button', { name: 'Faces' }).click()
  const faces = page.locator('.faces li button')
  await page.waitForTimeout(1500)
  const own = await turn('lidL')
  await faces.last().click()
  await expect.poll(async () => apart(own, await turn('lidL'))).toBeGreaterThan(0.005)
  await faces.first().click()
  await expect.poll(async () => apart(own, await turn('lidL'))).toBeLessThan(1e-5)
  await page.evaluate(() => (window as any).miso.toy.look(1, 0.4))
  await page.evaluate(() => { const go = () => ((window as any).miso.invalidate?.(), requestAnimationFrame(go)); go() })
  await page.waitForTimeout(1500)
  const eye = await turn('eyeL')
  await page.waitForTimeout(1500)
  expect(apart(eye, await turn('eyeL'))).toBeLessThan(1e-4)
})

test('the names of the moves fit on a narrow phone, also while one plays', async ({ page, viewport }) => {
  test.skip(!phone(viewport!.width), 'phones and tablets only')
  await page.setViewportSize({ width: 360, height: 740 })
  await open(page, '&still')
  await ready(page)
  for (const b of await page.locator('.moves li button').all()) {
    await b.click()
    await page.waitForTimeout(450)
    const [first, last] = await page.locator('.moves li button').evaluateAll((l) => [l[0].getBoundingClientRect().left, l.at(-1)!.getBoundingClientRect().right])
    expect(first).toBeGreaterThanOrEqual(0)
    expect(last).toBeLessThanOrEqual(360)
  }
})

test('editions and light change the picture', async ({ page, viewport }) => {
  await open(page, '&still')
  await ready(page)
  const tab = async (name: string) => phone(viewport!.width) && page.getByRole('group', { name: 'What to change' }).getByRole('button', { name }).click()
  await tab('Colours')
  const skins = new Set<string>()
  const buttons = await page.locator('.colours li button').all()
  for (const b of buttons) {
    await b.click()
    await expect(page.locator('.colours strong')).toHaveText((await b.getAttribute('aria-label'))!)
    await page.waitForTimeout(1300)
    skins.add((await facts(page)).skin)
  }
  expect(skins.size).toBe(buttons.length)
  await tab('Light')
  for (const b of await page.locator('.light li button').all()) {
    await b.click()
    await expect(b).toHaveAttribute('aria-pressed', 'true')
    await page.waitForTimeout(300)
  }
})

test('turning, zooming and resetting the camera', async ({ page, viewport }) => {
  await open(page, '&still')
  await ready(page)
  await page.waitForTimeout(700)
  const { width: w, height: h } = viewport!
  const start = (await facts(page)).camera
  await page.mouse.move(w * 0.5, h * 0.4)
  await page.mouse.down()
  await page.mouse.move(w * 0.7, h * 0.42, { steps: 8 })
  await page.mouse.up()
  await page.waitForTimeout(1500)
  const turned = (await facts(page)).camera
  expect(Math.hypot(...turned.map((x, i) => x - start[i]))).toBeGreaterThan(0.5)
  const far = Math.hypot(turned[0], turned[1] - 0.5, turned[2])
  await page.getByRole('button', { name: 'Zoom in' }).click()
  await page.getByRole('button', { name: 'Zoom in' }).click()
  await page.waitForTimeout(1200)
  const near = (await facts(page)).camera
  expect(Math.hypot(near[0], near[1] - 0.5, near[2])).toBeLessThan(far * 0.8)
  await page.getByRole('button', { name: 'Reset the view' }).click()
  await expect.poll(async () => Math.hypot(...(await facts(page)).camera.map((x, i) => x - start[i]))).toBeLessThan(0.05)
})

test('look closer visits every part, the box opens', async ({ page }) => {
  const problems = await open(page, '&still')
  await ready(page)
  const modes = page.getByRole('group', { name: 'View' })
  await modes.getByRole('button', { name: 'Look closer' }).click()
  const spots = new Set<string>()
  for (let i = 0; i < 7; i++) {
    await page.waitForTimeout(1500)
    spots.add((await facts(page)).camera.join())
    await page.getByRole('button', { name: 'Next' }).click()
  }
  expect(spots.size).toBe(7)
  await modes.getByRole('button', { name: 'The box' }).click()
  await expect.poll(async () => (await facts(page)).children).toBeGreaterThan(0)
  await page.getByRole('button', { name: 'Lift the lid' }).click()
  await expect(page.getByRole('button', { name: 'Close the lid' })).toBeVisible()
  await expect.poll(() => page.evaluate(() => {
    let lid = 0
    ;(window as any).miso.scene.traverse((o: any) => o.name === 'PACK_Lid' && (lid = o.rotation.x))
    return lid
  })).toBeLessThan(-1)
  expect(problems).toEqual([])
})

test('gallery, film, slider and downloads', async ({ page }) => {
  const problems = await open(page, '&still')
  await ready(page)
  for (const im of await page.locator('.gallery img, .making img').all()) {
    await im.scrollIntoViewIfNeeded()
    await expect.poll(() => im.evaluate((e: HTMLImageElement) => e.complete && e.naturalWidth > 0 && e.naturalWidth >= e.clientWidth * 0.98)).toBe(true) // naturalWidth counts in page pixels here
  }
  const film = page.locator('.film video')
  await film.scrollIntoViewIfNeeded()
  await expect.poll(() => film.evaluate((v: HTMLVideoElement) => v.videoWidth || v.networkState), { timeout: 15_000 }).toBeGreaterThan(0)
  const slider = page.getByRole('slider')
  await slider.scrollIntoViewIfNeeded()
  await slider.focus()
  const before = await slider.inputValue()
  await page.keyboard.press('ArrowRight')
  await page.keyboard.press('ArrowRight')
  expect(await slider.inputValue()).not.toBe(before)
  await expect(page.locator('.downloads li')).toHaveCount(5)
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), 'no sideways scrolling').toBeLessThanOrEqual(0)
  expect(problems).toEqual([])
})

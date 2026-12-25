import { expect, test, type Page } from '@playwright/test'
import { CLIPS } from '../src/data/clips'
import { LOOKS, POSES } from '../src/data/studio'
import { drawn, him, play, ready, rested, turned, until } from './helpers'

const stage = (page: Page, code: string) => page.evaluate((c) => new Function('s', c)((window as any).miso.stage), code)
/** The controls are behind a sheet on phones: pressed without looking for them. */
const press = (page: Page, q: string) => page.locator(q).evaluate((e) => (e as HTMLElement).click())

test('11. he arrives, tells how far he is, and nobody complains', async ({ page }) => {
  const problems = await play(page)
  await expect(page.locator('#stand-in')).toBeAttached()
  await ready(page)
  await expect(page.locator('#arrive')).toBeHidden()
  expect(Number(await page.locator('#arrive').getAttribute('aria-valuenow'))).toBeGreaterThan(95)
  await page.waitForTimeout(700)
  expect(await drawn(page)).toBeGreaterThan(0.05)
  expect((await him(page)).clip).toBe('soak')
  expect(problems).toEqual([])
})
test('12. every movement runs from the bath and back to it', async ({ page }) => {
  test.setTimeout(process.env.CI ? 900_000 : 300_000)
  if (process.env.CI) await page.setViewportSize({ width: 560, height: 420 })
  await play(page)
  await ready(page)
  for (const c of CLIPS.filter((x) => x.id !== 'soak')) {
    await press(page, `[data-act=${c.id}]`)
    await until(page, `h.playing === '${c.id}'`)
    await stage(page, 's.him.speed = 4')
    await until(page, "h.playing === 'soak' && h.mind.mode === 'rest'", 15_000)
    expect((await him(page)).away, c.id).toBeLessThan(0.012)
    // nothing is left over from the one before
    await until(page, 'h.mix.length === 1')
  }
})
test('13. hold, slider, loop, neutral and slow motion', async ({ page }) => {
  await play(page, '', '&act=hop')
  await ready(page)
  await until(page, "h.playing === 'hop'")
  await press(page, '#hold')
  await expect(page.locator('#hold')).toHaveText('Go on')
  await page.locator('#scrub').fill('24')
  expect((await him(page)).time).toBeCloseTo(1, 3)
  await expect(page.locator('#now')).toHaveText('1.0')
  await expect(page.locator('#long')).toHaveText('4.5')
  // the slider reaches both ends
  for (const end of ['108', '0', '24']) {
    await page.locator('#scrub').fill(end)
    await expect(page.locator('#scrub')).toHaveValue(end)
  }
  const t = (await him(page)).time
  await page.waitForTimeout(700)
  expect((await him(page)).time).toBe(t)
  await press(page, '#hold')
  await expect.poll(async () => (await him(page)).time).not.toBe(t)
  // looped, it starts again and does not go home
  await press(page, '#loop')
  await stage(page, 's.seek(4.3); s.pause(false)')
  await until(page, "h.playing === 'hop' && h.time < 1.5")
  await press(page, '#loop')
  await page.locator('input[name=speed][value="0.25"]').evaluate((e) => (e as HTMLInputElement).click())
  expect(await page.evaluate(() => (window as any).miso.stage.him.speed)).toBe(0.25)
  await press(page, '#neutral')
  const n = await him(page)
  expect([n.clip, n.time]).toEqual(['soak', 0])
})
test('14. a wish during a fright is kept, a walk ends at home', async ({ page }) => {
  await play(page)
  await ready(page)
  await stage(page, "s.play('startle'); s.play('greet')")
  expect((await him(page)).clip).toBe('startle')
  expect((await him(page)).wish).toBe('greet')
  await until(page, "h.playing === 'greet'")
  await stage(page, "s.play('closer')")
  await until(page, "h.playing === 'closer' && h.time > 2.6")
  expect((await him(page)).away).toBeGreaterThan(0.05)
  await stage(page, "s.play('serve')")
  expect((await him(page)).mode).toBe('return')
  await until(page, "h.playing === 'serve'")
  await page.waitForTimeout(400)
  expect((await him(page)).away).toBeLessThan(0.02)
})
test('15. every view shows him from another side, and reset leads back', async ({ page }) => {
  await play(page)
  await ready(page)
  const start = await rested(page)
  const seen = new Set<string>()
  const view = page.locator('#view')
  for (const v of await view.locator('option').evaluateAll((o) => o.map((x) => (x as HTMLOptionElement).value))) {
    await view.selectOption(v)
    seen.add((await rested(page)).map((x) => x.toFixed(1)).join())
    expect(await drawn(page), v).toBeGreaterThan(0.03)
  }
  expect(seen.size).toBeGreaterThanOrEqual(6)
  await press(page, '#reset')
  const end = await rested(page)
  expect(Math.hypot(...end.map((x, i) => x - start[i]))).toBeLessThan(0.01)
})
test('16. dragging turns, a tap on him gets an answer, the wheel comes closer', async ({ page, isMobile }) => {
  test.skip(isMobile, 'touch is tested in 27')
  await play(page)
  await ready(page)
  const a = await rested(page)
  await page.mouse.move(1000, 250)
  await page.mouse.down()
  await page.mouse.move(1250, 250, { steps: 8 })
  await page.mouse.up()
  await turned(page, a, 0.3)
  const b = await rested(page)
  await page.mouse.move(1000, 400)
  await page.mouse.wheel(0, -300)
  await expect.poll(async () => Math.hypot(...(await him(page)).eye)).not.toBeCloseTo(Math.hypot(...b), 2)
  const hit = await page.evaluate(() => {
    const s = (window as any).miso.stage, r = s.canvas.getBoundingClientRect()
    for (let y = r.top + 40; y < r.bottom; y += 14) for (let x = r.left + 480; x < r.right; x += 14) if (s.spot(x, y) === 'body') return [x, y]
    return null
  })
  expect(hit).not.toBeNull()
  await page.mouse.click(hit![0], hit![1])
  await until(page, "h.playing === 'startle'")
})
test('17. the soup answers to a finger', async ({ page }) => {
  await play(page)
  await ready(page)
  await page.locator('#view').selectOption('top')
  await rested(page)
  const hit = await page.evaluate(() => {
    const s = (window as any).miso.stage, b = s.canvas.getBoundingClientRect()
    for (let y = b.top + 20; y < b.bottom; y += 8) for (let x = b.left + 10; x < b.right; x += 8) if (s.stir(x, y)) return [x, y]
    return null
  })
  expect(hit).not.toBeNull()
  const { time } = await him(page)
  await until(page, `(h.time - ${time} + 8) % 8 > 0.29`)
  expect((await him(page)).wave).toBeGreaterThan(1e-4)
})
test('18. pose lab: every pose is taken and left again, strings have limits, poses can be kept', async ({ page }) => {
  await play(page, '#pose')
  await ready(page)
  await until(page, 'h.posing')
  const skin = () => page.evaluate(() => { const o: number[] = [], h = (window as any).miso.stage.him, his = new Set(h.puppet.sheet.bones); h.group.traverse((b: any) => his.has(b.name) && o.push(...b.position.toArray(), ...b.quaternion.toArray(), ...b.scale.toArray())); return o.map((x) => +x.toFixed(4)) })
  await page.waitForTimeout(500)
  const rest = await skin()
  const quiet = () => page.waitForFunction(() => { const p = (window as any).miso.stage.him.puppet; return Object.keys(p.goal).every((k) => p.goal[k] === p.now[k]) }, null, { timeout: process.env.CI ? 120_000 : 15_000 })
  for (const p of POSES.slice(1)) {
    await press(page, `[data-pose=${p.id}]`)
    await quiet()
    await expect(page.locator(`[data-pose=${p.id}]`)).toHaveAttribute('aria-current', 'true')
    expect(await skin(), p.id).not.toEqual(rest)
  }
  await press(page, '#loosen')
  await quiet()
  await page.waitForTimeout(300)
  expect(await skin()).toEqual(rest)
  // a slider goes to its end, not further, and back with its own button
  await page.locator('input[name=joint][value=stalk]').evaluate((e) => (e as HTMLInputElement).click())
  const s = page.locator('#string-sway')
  await s.evaluate((e: HTMLInputElement) => { e.value = '999'; e.dispatchEvent(new Event('input', { bubbles: true })) })
  await quiet()
  expect(await page.evaluate(() => (window as any).miso.stage.him.puppet.now.sway)).toBe(24)
  await press(page, '#keep')
  await expect(page.locator('#kept-list button').first()).toHaveText('Pose 1')
  await press(page, '#loosen')
  await quiet()
  await page.reload()
  await ready(page)
  await until(page, 'h.posing')
  await press(page, '#kept-list button:not(.drop)')
  await quiet()
  expect(await page.evaluate(() => (window as any).miso.stage.him.puppet.now.sway)).toBeCloseTo(24, 2)
  await press(page, '#kept-list .drop')
  await expect(page.locator('#kept')).toBeHidden()
  // back to the clips: nothing of the pose stays
  await press(page, '#tab-acts')
  await until(page, "!h.posing && h.playing === 'soak'")
})
test('19. a dot on him pulls his strings, with the hand and with the keyboard', async ({ page, isMobile }) => {
  test.skip(isMobile, 'the same code, with a finger, is tested in 27')
  await play(page, '#pose')
  await ready(page)
  await until(page, 'h.posing')
  const dot = page.locator('[data-handle=ladle]')
  const goal = () => page.evaluate(() => (window as any).miso.stage.him.puppet.goal.swing as number)
  await page.waitForTimeout(600)
  const b = (await dot.boundingBox())!
  await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2)
  await page.mouse.down()
  await page.mouse.move(b.x + b.width / 2 + 60, b.y + b.height / 2, { steps: 5 })
  await page.mouse.up()
  const v = await goal()
  expect(Math.abs(v)).toBeGreaterThan(2)
  await dot.focus()
  await page.keyboard.press('ArrowLeft')
  expect(await goal()).toBeLessThan(v)
})
test('20. every look, finish, lamp and bath can be left without a trace', async ({ page }) => {
  await play(page, '#inspect')
  await ready(page)
  await stage(page, 's.seek(0)')
  const now = () => page.evaluate(async () => {
    const im = await createImageBitmap(await (window as any).miso.stage.snap(240, '#808080'))
    const x = Object.assign(document.createElement('canvas'), { width: im.width, height: im.height }).getContext('2d')!
    x.drawImage(im, 0, 0)
    return [...x.getImageData(0, 0, im.width, im.height).data]
  })
  const far = (a: number[], b: number[]) => a.reduce((m, v, i) => m + Math.abs(v - b[i]), 0) / a.length
  await page.waitForTimeout(1200)
  const plain = await now()
  for (const l of LOOKS.slice(1)) {
    await press(page, `[data-look=${l.id}]`)
    await page.waitForTimeout(process.env.CI ? 2500 : 700)
    expect(far(plain, await now()), l.id).toBeGreaterThan(l.id === 'trails' ? 0.05 : 0.2)
  }
  await press(page, '[data-look=finished]')
  for (const g of ['finish', 'light', 'bath']) {
    const all = await page.locator(`[data-${g}]`).evaluateAll((x) => x.map((e) => (e as HTMLElement).dataset[Object.keys((e as HTMLElement).dataset)[0]]!))
    for (const id of all.slice(1)) {
      await press(page, `[data-${g}=${id}]`)
      await page.waitForTimeout(process.env.CI ? 2500 : 900)
      expect(far(plain, await now()), `${g} ${id}`).toBeGreaterThan(0.2)
    }
    await press(page, `[data-${g}=${all[0]}]`)
  }
  await page.waitForTimeout(process.env.CI ? 6000 : 2000)
  expect(far(plain, await now())).toBeLessThan(0.02)
  // last, because the clouds in the soup drift while he moves: the dots follow him while he moves, and turn with him
  await press(page, '[data-look=trails]')
  const dots = () => page.evaluate(() => (window as any).miso.stage.him.trails.lines.children.map((d: any) => [...d.geometry.attributes.position.array].map((x: number) => +x.toFixed(4))))
  await stage(page, "s.pause(false); s.play('greet')")
  await until(page, "h.playing === 'greet' && h.time > 1.2")
  const way = (await dots()) as number[][]
  const long = (p: number[]) => Math.hypot(...[0, 1, 2].map((k) => Math.max(...p.filter((_, i) => i % 3 === k)) - Math.min(...p.filter((_, i) => i % 3 === k))))
  expect(Math.max(...way.map(long))).toBeGreaterThan(0.1)
  expect(await page.evaluate(() => { const h = (window as any).miso.stage.him; return Math.abs(h.trails.lines.rotation.y - h.group.rotation.y) })).toBeLessThan(1e-6)
})
test('21. memory stays level through heavy use', async ({ page }) => {
  await play(page)
  await ready(page)
  const round = async () => {
    for (const q of ['look', 'finish', 'light', 'bath']) for (const id of await page.locator(`[data-${q}]`).evaluateAll((x, k) => x.map((e) => (e as HTMLElement).dataset[k]!), q)) {
      const before = (await him(page)).frame
      await press(page, `[data-${q}=${id}]`)
      await expect.poll(async () => (await him(page)).frame).toBeGreaterThan(before + 2)
    }
    for (const q of ['look', 'finish', 'light', 'bath']) await page.locator(`[data-${q}]`).first().evaluate((e) => (e as HTMLElement).click())
    for (const t of ['pose', 'acts']) await press(page, `#tab-${t}`)
    await page.waitForTimeout(600)
    const { geometries, textures, programs } = await him(page)
    return { geometries, textures, programs }
  }
  await round()
  const a = await round()
  await round()
  expect(await round()).toEqual(a)
})
test('22. a picture can be taken, on his ground and on none', async ({ page }) => {
  await play(page)
  await ready(page)
  for (const clear of [false, true]) {
    await page.locator('#clear').evaluate((e, on) => { (e as HTMLInputElement).checked = on }, clear)
    const [d] = await Promise.all([page.waitForEvent('download'), press(page, '#snap')])
    expect(d.suggestedFilename()).toBe(clear ? 'miso-01-red-miso-clear.png' : 'miso-01-red-miso.png')
    const parts: Buffer[] = []
    for await (const c of await d.createReadStream()) parts.push(c as Buffer)
    const png = Buffer.concat(parts)
    expect(png.subarray(1, 4).toString()).toBe('PNG')
    expect(Math.max(png.readUInt32BE(16), png.readUInt32BE(20))).toBeGreaterThan(process.env.CI ? 900 : 2000)
    const corner = await page.evaluate(async (b64) => { const im = await createImageBitmap(await (await fetch('data:image/png;base64,' + b64)).blob()); const x = Object.assign(document.createElement('canvas'), { width: 4, height: 4 }).getContext('2d')!; x.drawImage(im, 0, 0); return x.getImageData(1, 1, 1, 1).data[3] }, png.toString('base64'))
    expect(corner).toBe(clear ? 0 : 255)
  }
})

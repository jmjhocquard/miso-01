import { expect, test, type Page } from '@playwright/test'
import { him, live, open, rested, until } from './helpers'

const studio = async (page: Page, hash = '') => { const p = await open(page, `studio/${hash}`); await live(page); return p }
const tile = (page: Page, name: string) => page.locator(`#shelves [data-group]:not([data-group=kept]) [data-move=${name}]`)
/** All the small screens have the choices in a drawer. */
const drawer = async (page: Page, id: string) => { const t = page.locator(`[data-tab=${id}]`); if (await t.isVisible()) await t.click() }
/** The part of the picture that no panel covers. */
const free = (page: Page) => page.evaluate(() => {
  const box = (q: string) => document.querySelector(q)!.getBoundingClientRect()
  const small = matchMedia('(width < 64rem)').matches
  const bar = box('#bar')
  return { left: small ? 0 : box('#library').right, right: small ? bar.right : box('#side').left, top: 0, bottom: bar.top }
})
/** Which of his ends are outside of it at the moment. */
const outside = async (page: Page, slack = 0) => {
  const f = await free(page)
  return page.evaluate(([f, slack]) => {
    const s = (window as any).miso
    const p = { x: 0, y: 0 }
    return ['torso', 'stalk_4', 'stalk_5', 'stalk_6', 'stalk_7', 'ladle', 'hand_L', 'hand_R', 'foot_L', 'foot_R'].filter((b) => {
      s.place(b, p)
      return p.x < f.left - slack || p.x > f.right + slack || p.y < f.top - slack || p.y > f.bottom + slack
    })
  }, [f, slack] as const)
}
const TRIPS = ['Stroll', 'BigJump', 'Hop', 'HopOut', 'ChaseSpoon', 'Celebrate', 'Dance', 'Trip', 'Tiptoe', 'Row']

test('S1. Rest and Start over bring him home from the table, and it goes on', async ({ page }) => {
  const problems = await studio(page, '#Dance')
  for (const q of ['#rest', '#reset']) {
    if (q === '#reset') { await drawer(page, 'moves'); await tile(page, 'Dance').click() }
    await until(page, "p.now.move.name === 'Dance' && p.time > 0.5")
    expect((await him(page)).spot).toBe('table')
    if (q === '#reset') await drawer(page, 'room')
    await page.locator('#play').click() // from a pause, as the reviewer did
    await page.locator(q).click()
    await expect(page.locator('#name')).toHaveText('Soak')
    await expect(page.locator('#line')).toHaveText('Nothing to do, and he does it well.')
    await until(page, "p.now.move.name === 'Soak' && p.time > 0.5 && !p.paused")
    expect((await him(page)).spot).toBe('bath')
    expect(await page.evaluate(() => { const { x, y } = (window as any).miso.toy.where; return Math.hypot(x, y) })).toBeLessThan(0.1)
    await expect(page.locator('#play')).toHaveAttribute('aria-label', 'Pause')
    await expect(page.locator('#main')).toHaveAttribute('data-phase', 'on')
    await expect(page.locator('#clock')).toHaveText(/^[1-5]\.\d \/ 6\.0 s$/)
  }
  expect(problems).toEqual([])
})
test('S2. a pause on the way can be ended again', async ({ page }) => {
  await studio(page, '#Dance')
  await until(page, "p.now.move.name === 'HopOut' && p.time > 0.2")
  await page.locator('#play').click()
  await until(page, 'p.paused')
  await expect(page.locator('#play')).toHaveAttribute('aria-label', 'Play')
  await page.locator('#play').click()
  await until(page, "p.now.move.name === 'Dance' && !p.paused")
})
test('S3. asked for less movement, Rest puts him in his bath and he holds still', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await studio(page, '#Dance')
  await until(page, "p.now.move.name === 'Dance' && p.time > 0.3")
  await page.locator('#rest').click()
  await until(page, "p.now.move.name === 'Soak' && p.paused")
  const a = await him(page)
  expect([a.spot, a.time]).toEqual(['bath', 0])
  await page.waitForTimeout(500)
  expect((await him(page)).time).toBe(0)
  await expect(page.locator('#play')).toHaveAttribute('aria-label', 'Play')
})
for (const [width, height] of [[1440, 900], [1024, 768], [768, 1024], [390, 844], [844, 390]])
  test(`S4. on his trips he stays between the panels, ${width} x ${height}`, async ({ page, isMobile }) => {
    test.skip(isMobile, 'sets its own window')
    test.slow()
    await page.setViewportSize({ width, height })
    await studio(page)
    const bad: string[] = []
    for (const name of TRIPS) for (const part of [0.15, 0.35, 0.5, 0.7, 0.9]) {
      await page.evaluate(async ([n, u]) => {
        const s = (window as any).miso
        await s.hold(n, 0)
        await s.hold(n, u * s.toy.player.length)
        for (let i = 0; i < 90; i++) { s.advance(1 / 30); s.onFrame() }
      }, [name, part] as const)
      const out = await outside(page, -8) // joints: his hands reach a little farther
      if (out.length) bad.push(`${name} ${part * 100}%: ${out}`)
    }
    expect(bad).toEqual([])
  })
test('S5. while it plays he is never lost behind a panel', async ({ page, isMobile }) => {
  test.skip(isMobile, 'sets its own window')
  await page.setViewportSize({ width: 1024, height: 768 })
  await studio(page)
  await tile(page, 'Stroll').click()
  await until(page, "p.now.move.name === 'HopOut'")
  const f = await free(page)
  // the body all the time: the tip of the ladle may lead by a moment
  const lost = await page.evaluate((f) => new Promise<string[]>((done) => {
    const s = (window as any).miso
    const p = { x: 0, y: 0 }
    const bad: string[] = []
    const look = () => {
      const { now, time } = s.toy.player
      for (const b of ['torso', 'stalk_4']) { s.place(b, p); if (p.x < f.left || p.x > f.right || p.y < 0 || p.y > f.bottom) bad.push(`${now.move.name} ${time.toFixed(2)} ${b} ${Math.round(p.x)},${Math.round(p.y)}`) }
      if (now.move.name === 'Stroll' && time > 5) done(bad)
      else requestAnimationFrame(look)
    }
    look()
  }), f)
  expect(lost).toEqual([])
})
test('S6. the side panel begins under the pages, however far it is scrolled', async ({ page, isMobile }) => {
  test.skip(isMobile, 'a drawer there')
  await page.setViewportSize({ width: 1024, height: 768 })
  await studio(page)
  const pages = (await page.locator('#menu ul').boundingBox())!
  const side = (await page.locator('#side').boundingBox())!
  expect(side.y).toBeGreaterThanOrEqual(pages.y + pages.height)
  await expect(page.locator('.bowls legend')).toBeInViewport()
  await page.locator('#reset').scrollIntoViewIfNeeded()
  await expect(page.locator('#reset')).toBeInViewport({ ratio: 1 })
})
test('S7. closer: two steps from every view, then the button says so', async ({ page }) => {
  await studio(page)
  await drawer(page, 'room')
  const nearer = page.locator('#nearer')
  for (const v of ['front', 'face', 'spoon']) {
    await page.locator(`[data-view=${v}]`).click()
    await rested(page)
    const { size } = await him(page)
    await expect(nearer).toHaveAttribute('aria-disabled', 'false')
    await nearer.click()
    await expect(nearer).toHaveAttribute('aria-disabled', 'false')
    await nearer.click()
    await expect(nearer).toHaveAttribute('aria-disabled', 'true')
    for (let i = 0; i < 3; i++) await nearer.click({ force: true }) // Playwright waits for a button that says it is off
    await nearer.focus() // Safari gives a clicked button no focus, but the keyboard has to reach it also when it is off
    await expect(nearer).toBeFocused()
    await page.locator('#stage').focus()
    for (let i = 0; i < 3; i++) await page.keyboard.press('+')
    await rested(page)
    expect((await him(page)).size / size, v).toBeCloseTo(1.22 ** 2, 1)
  }
  await page.keyboard.press('-')
  await expect(nearer).toHaveAttribute('aria-disabled', 'false')
  await page.keyboard.press('0')
  await rested(page)
  const { size } = await him(page)
  await page.locator('#stage').evaluate((e) => { for (let i = 0; i < 20; i++) e.dispatchEvent(new WheelEvent('wheel', { deltaY: -120, bubbles: true, cancelable: true })) })
  await rested(page)
  expect((await him(page)).size / size, 'wheel').toBeCloseTo(1.22 ** 2, 1)
  expect(await outside(page), 'and he is still in one piece').toEqual([])
})
for (const [width, height] of [[390, 844], [768, 1024]])
  test(`S8. the taller drawer: he moves up into what is left, ${width} x ${height}`, async ({ page, isMobile }) => {
    test.skip(isMobile, 'sets its own window')
    await page.setViewportSize({ width, height })
    await studio(page)
    await page.locator('#grip').click()
    await expect(page.locator('#grip')).toHaveAttribute('aria-expanded', 'true')
    await expect.poll(() => outside(page)).toEqual([])
    await page.waitForTimeout(600)
    await rested(page)
    expect(await outside(page)).toEqual([])
    const tall = await page.evaluate(() => { const s = (window as any).miso; const [a, b] = [{ x: 0, y: 0 }, { x: 0, y: 0 }]; s.place('stalk_5', a); s.place('bowl', b); return b.y - a.y })
    expect(tall, 'and he can still be seen').toBeGreaterThan(80)
    await page.locator('#grip').click()
    await page.waitForTimeout(600)
    await rested(page)
    expect(await outside(page)).toEqual([])
  })
test('S9. what is written in the picture has the wall behind it, also over him', async ({ page }) => {
  await studio(page)
  await drawer(page, 'room')
  await page.locator('[data-view=spoon]').click()
  await rested(page)
  const seen = await page.evaluate(() => {
    const wall = getComputedStyle(document.querySelector('#bar')!, '::before')
    return { image: wall.backgroundImage, colour: wall.backgroundColor, ground: getComputedStyle(document.querySelector('#main')!).getPropertyValue('--ground-now').trim(), keep: getComputedStyle(document.querySelector('#keep')!).backgroundColor }
  })
  expect(seen.ground).toBe('#e9b044')
  expect(seen.colour).toBe('rgb(233, 176, 68)')
  expect(seen.keep).toBe('rgb(251, 245, 230)')
})
test('S10. the best name first', async ({ page }) => {
  await studio(page)
  await drawer(page, 'moves')
  const found = page.locator('#shelves [data-group]:not([data-group=kept]) li:not([hidden]) .name')
  const home = await page.locator('#shelves [data-group]:not([data-group=kept]) [data-move]').evaluateAll((l) => l.map((b) => (b as HTMLElement).dataset.move))
  await page.locator('#search').fill('hop')
  await expect(found.first()).toHaveText('Hop')
  await page.locator('#search').press('Enter')
  await expect(page.locator('#name')).toHaveText('Hop')
  await page.locator('#search').fill('jump')
  const names = (await found.allTextContents()).map((n) => n.toLowerCase())
  const rank = (n: string) => (n === 'jump' ? 0 : n.startsWith('jump') ? 1 : n.includes('jump') ? 2 : 3)
  expect(names.length).toBeGreaterThan(0)
  expect(names.map(rank)).toEqual(names.map(rank).sort())
  await page.locator('#search').press('Escape')
  expect(await page.locator('#shelves [data-group]:not([data-group=kept]) [data-move]').evaluateAll((l) => l.map((b) => (b as HTMLElement).dataset.move)), 'everything is back in its place').toEqual(home)
})
test('S11. the line lies under the shelf that was asked for', async ({ page }) => {
  await studio(page)
  await drawer(page, 'moves')
  for (const a of await page.locator('#cats a:not([data-cat=kept])').all()) {
    await a.click()
    await expect(a).toHaveClass(/on/)
    await page.waitForTimeout(500)
    await expect(page.locator('#cats a.on')).toHaveCount(1)
    await expect(a).toHaveAttribute('aria-current', 'true')
  }
  // by hand: the shelf that fills most of the window
  const s = page.locator('#shelves')
  await s.dispatchEvent('wheel')
  await s.evaluate((e: HTMLElement) => { const g = e.querySelector<HTMLElement>('[data-group=hands]')!; e.scrollTop = g.offsetTop - e.offsetTop - e.clientHeight * 0.2 })
  await expect(page.locator('#cats a.on')).toHaveAttribute('data-cat', 'hands')
})
test('S12. Keep comes where it is seen, and the views tell which one is on', async ({ page, isMobile }) => {
  await studio(page)
  expect(await page.evaluate(() => {
    const before = (a: string, b: string) => !!(document.querySelector(a)!.compareDocumentPosition(document.querySelector(b)!) & Node.DOCUMENT_POSITION_FOLLOWING)
    return [before('#stage', '#keep'), before('#keep', '#rest'), before('#keep', '#search')]
  })).toEqual([true, true, true])
  await drawer(page, 'room')
  await expect(page.locator('[data-view][aria-pressed=true]')).toHaveText(['Front'])
  await page.locator('[data-view=back]').click()
  await expect(page.locator('[data-view][aria-pressed=true]')).toHaveText(['Back'])
  if (isMobile) return
  await page.locator('#stage').focus()
  await page.keyboard.press('ArrowLeft')
  await expect(page.locator('[data-view][aria-pressed=true]')).toHaveCount(0)
})
test('S13. the bowl from his page comes along, and Start over goes back to the first one', async ({ page }) => {
  await open(page, 'credits/')
  await page.evaluate(() => sessionStorage.setItem('bowl', 'kabocha'))
  await studio(page)
  expect(await page.evaluate(() => { const { bowl, broth } = (window as any).miso.toy; return [bowl, broth] })).toEqual(['kabocha', 'aka'])
  await expect(page.locator('input[name=bowl]:checked')).toHaveValue('kabocha')
  await expect(page.locator('input[name=broth]:checked')).toHaveValue('aka')
  await expect(page.locator('#main')).toHaveCSS('--ground-now', '#c9dcc0')
  await drawer(page, 'room')
  await page.locator('#reset').click()
  await until(page, "s.toy.bowl === 'ripple' && s.toy.broth === 'shinshu'")
  await expect(page.locator('input[name=bowl]:checked')).toHaveValue('ripple')
  await page.evaluate(() => sessionStorage.setItem('bowl', 'teapot'))
  await page.reload()
  await live(page)
  expect(await page.evaluate(() => (window as any).miso.toy.bowl)).toBe('ripple')
})

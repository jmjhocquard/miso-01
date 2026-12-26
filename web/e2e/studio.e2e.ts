import { expect, test, type Page } from '@playwright/test'
import { fits, him, live, open, rested, until } from './helpers'

const studio = async (page: Page, hash = '') => { const p = await open(page, `studio/${hash}`); await live(page); return p }
/** On small screens the choices lie in a drawer. */
const drawer = async (page: Page, id: string) => { const t = page.locator(`[data-tab=${id}]`); if (await t.isVisible()) await t.click() }
const tile = (page: Page, name: string) => page.locator(`#shelves [data-group]:not([data-group=kept]) [data-move=${name}]`)
/** A hidden radio button is chosen by its label, like a visitor does it. */
const take = (page: Page, name: string, value: string) => page.locator(`label:has(input[name=${name}][value="${value}"])`).click()

test('16. a library to look at: 68 moves with pictures, found by shelf and by word', async ({ page }) => {
  const problems = await studio(page)
  await expect(page.locator('#shelves [data-group]:not([data-group=kept]) [data-move]')).toHaveCount(68)
  await drawer(page, 'moves')
  await page.locator('#search').fill('bean')
  const found = page.locator('#shelves [data-group]:not([data-group=kept]) li:not([hidden])')
  await expect.poll(() => found.count()).toBeGreaterThan(3)
  expect(await found.count()).toBeLessThan(20)
  await page.locator('#search').fill('submarine')
  await expect(page.locator('#none')).toBeVisible()
  await page.locator('#search').press('Escape')
  await expect(found).toHaveCount(68)
  await page.locator('#cats [data-cat]:not([data-cat=kept])').last().click()
  await expect(page.locator('#cats [data-cat].on')).toHaveAttribute('data-cat', (await page.locator('#cats [data-cat]').last().getAttribute('data-cat'))!)
  expect(problems).toEqual([])
})
test('17. a move: chosen, shown as chosen, in the address, and over to rest', async ({ page }) => {
  await studio(page)
  await drawer(page, 'moves')
  await tile(page, 'Sneeze').scrollIntoViewIfNeeded()
  await tile(page, 'Sneeze').click()
  await expect(tile(page, 'Sneeze')).toHaveAttribute('aria-pressed', 'true')
  await expect(page.locator('#name')).toHaveText('Sneeze')
  await expect(page).toHaveURL(/#Sneeze$/)
  await until(page, "p.now.move.name === 'Sneeze' && p.time > 0.5")
  await expect(page.locator('#main')).toHaveAttribute('data-phase', 'on')
  await until(page, "p.now.move.name === 'Soak'")
  await expect(page.locator('#main')).toHaveAttribute('data-phase', 'rest')
  await page.goto('./studio/#Dance')
  await page.reload()
  await live(page)
  await until(page, "p.now.move.name === 'Dance'")
  await expect(page.locator('#name')).toHaveText('Dance')
})
test('18. play, pause, again, round and round, slower, to a moment, to rest', async ({ page }) => {
  await studio(page, '#Laugh')
  await until(page, "p.now.move.name === 'Laugh' && p.time > 0.4")
  await page.locator('#play').click()
  await expect(page.locator('#play')).toHaveAttribute('aria-label', 'Play')
  const a = await him(page)
  await page.waitForTimeout(500)
  expect((await him(page)).time).toBe(a.time)
  await page.locator('#play').click()
  await until(page, `p.time > ${a.time} && !p.paused`)
  await page.locator('#again').click()
  await until(page, `p.now.move.name === 'Laugh' && p.time < ${Math.max(0.3, a.time)}`)
  await page.locator('#loop').click()
  await expect(page.locator('#loop')).toHaveAttribute('aria-pressed', 'true')
  expect((await him(page)).loop).toBe(true)
  await page.locator('#speed').click()
  expect((await him(page)).rate).toBe(0.5)
  const s = page.locator('#scrub')
  await s.focus()
  await s.fill('500')
  await until(page, 'p.paused')
  const m = await him(page)
  expect(m.time / m.length).toBeCloseTo(0.5, 2)
  await expect(page.locator('#clock')).toHaveText(`${m.time.toFixed(1)} / ${m.length.toFixed(1)} s`)
  await s.fill('100')
  await expect.poll(async () => { const h = await him(page); return Math.round((h.time / h.length) * 100) }).toBe(10)
  await page.locator('#rest').click()
  await until(page, "p.now.move.name === 'Soak' && !p.paused")
})
test('19. what is kept stays kept', async ({ page }) => {
  await studio(page, '#Bubbles')
  await page.locator('#keep').click()
  await expect(page.locator('#kept [data-move=Bubbles]')).toHaveCount(1)
  await page.reload()
  await live(page)
  await expect(page.locator('#kept [data-move=Bubbles]')).toHaveCount(1)
  await expect(page.locator('#keep')).toHaveAttribute('aria-pressed', 'true')
  await page.locator('#keep').click()
  await expect(page.locator('#g-kept')).toBeHidden()
})
test('20. bowl, broth, things in it, light and ground, each on its own, and back', async ({ page }) => {
  const problems = await studio(page)
  const said = () => page.evaluate(() => getComputedStyle(document.querySelector('#room')!).getPropertyValue('--room').trim())
  const home = await said()
  await drawer(page, 'table')
  await take(page, 'bowl', 'koji')
  await until(page, "s.toy.bowl === 'koji' && !s.toy.old") // the new glaze has run all the way down
  await expect.poll(said).not.toBe(home)
  const koji = await said()
  await expect(page.locator('input[name=broth]:checked')).toHaveValue('hatcho')
  await take(page, 'broth', 'shiro')
  await take(page, 'topping', 'plain')
  await drawer(page, 'room')
  await take(page, 'light', 'night')
  await take(page, 'floor', '#a9c5dc')
  await expect.poll(said).toBe('#a9c5dc')
  expect(koji).not.toBe('#a9c5dc')
  await expect(page.locator('input[name=bowl]:checked')).toHaveValue('koji')
  await page.locator('#reset').click()
  await expect.poll(said).toBe(home)
  for (const [n, v] of [['bowl', 'ripple'], ['broth', 'shinshu'], ['light', 'studio'], ['floor', 'auto'], ['topping', 'all']]) await expect(page.locator(`input[name=${n}]:checked`)).toHaveValue(v)
  expect(problems).toEqual([])
})
test('21. round him, nearer, farther, six views, and never lost', async ({ page }) => {
  await studio(page)
  await rested(page)
  const { x, y } = await page.evaluate(() => { const q = { x: 0, y: 0 }; (window as any).miso.place('chest', q); return q })
  const a = await him(page)
  await page.mouse.move(x, y)
  await page.mouse.down()
  await page.mouse.move(x + 160, y + 20, { steps: 6 })
  await page.mouse.up()
  await rested(page)
  expect(Math.abs((await him(page)).turn - a.turn)).toBeGreaterThan(20)
  await drawer(page, 'room')
  for (let i = 0; i < 14; i++) await page.locator('#nearer').click({ force: true }) // at the end the button says that it is off
  await rested(page)
  const near = (await him(page)).size
  for (let i = 0; i < 30; i++) await page.locator('#farther').click({ force: true })
  await rested(page)
  const far = (await him(page)).size
  // two steps closer than the view itself: near enough for his face, and he stays in one piece
  expect(near).toBeGreaterThan(a.size * 1.4)
  expect(near).toBeLessThan(a.size * 1.52)
  expect(far, 'he stays large enough to be seen').toBeGreaterThan(a.size * 0.65)
  for (let i = 0; i < 40; i++) { await page.locator('#stage').focus(); await page.keyboard.press('ArrowUp') }
  await rested(page)
  expect((await him(page)).lift).toBeLessThanOrEqual(80)
  for (const v of await page.locator('[data-view]').all()) if (await v.isVisible()) { await v.click(); await expect(v).toHaveClass(/on/) }
  await page.keyboard.press('0')
  await rested(page)
  expect((await him(page)).turn % 360).toBeCloseTo(a.turn % 360, 0)
})
test('22. in every move the whole of him stays in the picture', async ({ page }) => {
  test.slow()
  await studio(page)
  await rested(page)
  const out = await page.evaluate(async () => {
    const s = (window as any).miso
    const bar = document.querySelector('#bar')!.getBoundingClientRect()
    const names = [...new Set([...document.querySelectorAll<HTMLElement>('[data-move]')].map((e) => e.dataset.move!))]
    const bad: string[] = []
    const p = { x: 0, y: 0 }
    const canvas = document.querySelector('#stage')!.getBoundingClientRect()
    for (const n of names) {
      await s.hold(n, 0)
      const length = s.toy.player.length as number
      for (const part of [0.15, 0.3, 0.45, 0.6, 0.75, 0.9]) {
        await s.hold(n, part * length)
        for (let i = 0; i < 90; i++) s.advance(1 / 30)
        for (const b of ['stalk_4', 'stalk_5', 'stalk_6', 'stalk_7', 'ladle', 'hand_L', 'hand_R', 'foot_L', 'foot_R']) {
          s.place(b, p)
          if (p.x < canvas.left + 4 || p.x > canvas.right - 4 || p.y < canvas.top + 2 || p.y > bar.top + 40) bad.push(`${n} ${Math.round(part * 100)}% ${b} ${Math.round(p.x)},${Math.round(p.y)}`)
        }
      }
    }
    return bad
  })
  expect(out).toEqual([])
})
test('23. the keyboard', async ({ page, isMobile }) => {
  test.skip(isMobile, 'phones have no keyboard by default')
  await studio(page, '#Row')
  await until(page, "p.now.move.name === 'Row' && p.time > 0.2")
  await page.locator('body').press('Space')
  await until(page, 'p.paused')
  const a = await him(page)
  await page.keyboard.press('ArrowRight')
  await expect.poll(async () => (await him(page)).time - a.time).toBeCloseTo(1 / 24, 2)
  await page.keyboard.press('r')
  await until(page, '!p.paused && p.time < 0.6')
  await page.keyboard.press('s')
  expect((await him(page)).rate).toBe(0.5)
  await page.keyboard.press('/')
  await expect(page.locator('#search')).toBeFocused()
  await page.keyboard.type('sneeze')
  await page.keyboard.press('Enter')
  await expect(page.locator('#name')).toHaveText('Sneeze')
  await page.locator('#stage').focus()
  await page.keyboard.press('Home')
  await expect(page.locator('#name')).toHaveText(/Soak/)
})
test('24. a photograph to keep', async ({ page }) => {
  await studio(page, '#HeroPose')
  await until(page, "p.now.move.name === 'HeroPose' && p.time > 1")
  if (!(await page.locator('#photo').isVisible())) await drawer(page, 'room')
  const [d] = await Promise.all([page.waitForEvent('download'), page.locator('#photo').click()])
  expect(d.suggestedFilename()).toBe('miso-heropose-ripple.png')
})
test('25. twenty moves and eight bowls later the memory is what it was', async ({ page }) => {
  test.slow()
  await studio(page)
  const round = () => page.evaluate(async () => {
    const s = (window as any).miso
    for (const b of ['barrel', 'pod', 'koji', 'tofu', 'kabocha', 'dashi', 'mended', 'ripple']) { await s.bowl(b); for (let i = 0; i < 90; i++) s.advance(1 / 30); s.draw() }
    for (const m of ['Splash', 'Celebrate', 'Bubbles', 'Drizzle', 'BigJump', 'Sneeze', 'Row', 'Soak']) { await s.play(m); for (let i = 0; i < 150; i++) s.advance(1 / 30); s.draw() }
  })
  // twice: some drops are thrown by chance, and what they need is made when the first one flies
  await round()
  await round()
  const a = await him(page)
  await round()
  await round()
  const b = await him(page)
  expect([b.geometries, b.textures, b.programs]).toEqual([a.geometries, a.textures, a.programs])
})
test('26. on a small screen: tabs, a drawer that grows, nothing beside the edge', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 760 })
  await studio(page)
  for (const t of await page.locator('[data-tab]').all()) { await t.click(); await expect(t).toHaveAttribute('aria-pressed', 'true') }
  await page.locator('#grip').click()
  await expect(page.locator('#grip')).toHaveAttribute('aria-expanded', 'true')
  await fits(page, 'studio')
  await page.setViewportSize({ width: 760, height: 390 })
  await fits(page, 'studio, turned')
  await expect(page.locator('#play')).toBeInViewport()
})

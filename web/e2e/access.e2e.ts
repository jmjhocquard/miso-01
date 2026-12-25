import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'
import { asleep, him, open, pictures, play, ready, rested, turned, until } from './helpers'

const axe = async (page: Page, where: string) => {
  const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']).analyze()
  expect(r.violations.map((v) => `${where}: ${v.id} ${v.nodes.map((n) => n.target).join(' | ')}`)).toEqual([])
}
/** Opens everything that waits to be seen, so that nothing is judged while it is still hidden. */
const seen = (page: Page) => page.evaluate(() => document.querySelectorAll('.plate, .diagram, .curves').forEach((e) => e.classList.add('open', 'seen')))

test('23. axe finds nothing on four pages and four panels', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  for (const p of ['', 'process/', 'credits/']) {
    await open(page, p)
    await seen(page)
    await page.waitForTimeout(500)
    await axe(page, p || 'first page')
  }
  await play(page)
  await ready(page)
  for (const t of ['acts', 'pose', 'dress', 'inspect']) {
    await page.locator(`#tab-${t}`).click()
    await page.waitForTimeout(700)
    await axe(page, t)
  }
})
test('24. asked for less movement, he holds still until he is asked', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await play(page)
  await ready(page)
  await asleep(page)
  const a = await him(page)
  await page.waitForTimeout(1500)
  const b = await him(page)
  expect([b.time, b.frame]).toEqual([a.time, a.frame])
  await page.locator('[data-act=greet]').evaluate((e) => (e as HTMLElement).click())
  await until(page, "h.playing === 'greet' && h.time > 1")
  await until(page, "h.playing === 'soak'")
  await open(page)
  await page.waitForTimeout(1200)
  expect(await page.locator('#him img').evaluate((i: HTMLImageElement) => i.currentSrc)).toContain('still/hero')
  expect(await page.evaluate(() => document.getAnimations().filter((x) => x.playState === 'running' && !(x.timeline && 'axis' in x.timeline)).length)).toBe(0)
})
test('25. the keyboard alone is enough', async ({ page, isMobile, browserName }) => {
  test.skip(isMobile, 'phones have no keyboard by default')
  await play(page)
  await ready(page)
  const skip = page.locator('.skip')
  // WebKit leaves links out of the Tab order unless its user has switched them on
  if (browserName === 'webkit') await skip.focus()
  else await page.keyboard.press('Tab')
  await expect(skip).toBeFocused()
  await expect(skip).toBeInViewport()
  await page.locator('#table').focus()
  const a = await rested(page)
  for (let i = 0; i < 4; i++) await page.keyboard.press('ArrowRight')
  await turned(page, a, 0.3)
  await page.keyboard.press('Space')
  await expect(page.locator('#hold')).toHaveText('Go on')
  await page.keyboard.press('5')
  await expect(page.locator('#view')).toHaveValue('behind')
  await page.locator('#tab-acts').focus()
  await page.keyboard.press('ArrowRight')
  await expect(page.locator('#tab-pose')).toBeFocused()
  await expect(page.locator('#panel-pose')).toBeVisible()
  await page.keyboard.press('End')
  await expect(page.locator('#panel-inspect')).toBeVisible()
  await open(page)
  await page.locator('[data-act=nap]').focus()
  await page.keyboard.press('Space')
  await expect(page.locator('[data-act=nap]')).toHaveAttribute('aria-current', 'true')
})
test('26. every focus can be seen', async ({ page, isMobile, browserName }) => {
  test.skip(isMobile || browserName === 'webkit', 'Tab goes through links in Chromium and Firefox')
  for (const p of ['', 'process/', 'credits/', 'playground/?debug']) {
    await open(page, p)
    if (p.startsWith('play')) await ready(page)
    for (let i = 0; i < (p.startsWith('play') ? 34 : 14); i++) {
      await page.keyboard.press('Tab')
      const s = await page.evaluate(() => {
        const e = document.activeElement as HTMLElement
        const look = (x: Element | null) => { const c = x && getComputedStyle(x); return !!c && (c.outlineStyle !== 'none' && parseFloat(c.outlineWidth) >= 2 || c.boxShadow !== 'none') }
        return { who: e.outerHTML.slice(0, 80), ok: look(e) || look(e.closest('label')) || look(e.parentElement!.querySelector('.edge')) }
      })
      expect(s.ok, `${p} ${s.who}`).toBe(true)
    }
  }
})
test('27. on a phone everything fits and answers to a finger', async ({ page, isMobile }) => {
  test.skip(!isMobile, 'phones only')
  for (const p of ['', 'process/', 'credits/']) {
    await open(page, p)
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), p).toBeLessThanOrEqual(0)
  }
  await play(page)
  await ready(page)
  for (const t of ['acts', 'pose', 'dress', 'inspect']) {
    await page.locator(`#tab-${t}`).tap()
    await page.waitForTimeout(500)
    const small = await page.locator('main button:visible, main select:visible').evaluateAll((all) => all.map((e) => ({ n: (e.textContent || e.getAttribute('aria-label'))?.trim().slice(0, 20), h: e.getBoundingClientRect().height, r: e.getBoundingClientRect().right })).filter((x) => x.h < 43.5 || x.r > innerWidth + 1))
    expect(small, t).toEqual([])
  }
  const a = await rested(page)
  // a finger that goes sideways over the table
  await page.locator('#table').evaluate((e) => {
    const r = e.getBoundingClientRect()
    const go = (type: string, x: number) => e.dispatchEvent(new PointerEvent(type, { bubbles: true, pointerId: 1, pointerType: 'touch', isPrimary: true, button: 0, clientX: x, clientY: r.top + 90 }))
    e.setPointerCapture = () => {}
    go('pointerdown', r.left + 60)
    for (let i = 1; i <= 8; i++) go('pointermove', r.left + 60 + i * 25)
    go('pointerup', r.left + 260)
  })
  await turned(page, a, 0.3)
})
test('28. without WebGL the playground says why and shows the way', async ({ page }) => {
  await page.addInitScript(() => {
    const get = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, kind: string, ...rest: unknown[]) {
      return kind.startsWith('webgl') ? null : (get as any).call(this, kind, ...rest)
    } as any
  })
  await play(page)
  await expect(page.locator('main[data-ready=without]')).toBeAttached()
  await expect(page.locator('#why')).toContainText('three dimensions')
  await expect(page.locator('#stand-in')).toBeVisible()
  await pictures(page, '#stand-in')
  await expect(page.locator('#retry')).toBeHidden()
  await page.locator('#without').getByRole('link', { name: 'see how he was made' }).click()
  await expect(page).toHaveURL(/process/)
})
test('29. without scripts every page can be read to its end', async ({ browser, baseURL }) => {
  const c = await browser.newContext({ javaScriptEnabled: false, baseURL })
  const page = await c.newPage()
  await page.goto('./')
  await expect(page.locator('#him img')).toBeVisible()
  await expect(page.locator('.plates img')).toHaveCount(8)
  await expect(page.locator('[data-act]').first()).toHaveAttribute('href', /playground/)
  await page.goto('./process/')
  await expect(page.locator('.chapter')).toHaveCount(12)
  await expect(page.locator('.plate .frame').first()).toHaveCSS('clip-path', 'none')
  await page.goto('./playground/')
  // the text search of Playwright leaves <noscript> out
  await expect(page.locator('noscript .without')).toBeVisible()
  await expect(page.locator('#desk')).toBeHidden()
  await c.close()
})
test('30. a broken download can be tried again, a slow one shows the picture first', async ({ page }) => {
  let broken = true
  await page.route('**/miso/*.glb', async (r) => {
    if (broken) return r.abort()
    await new Promise((f) => setTimeout(f, 2500))
    await r.continue()
  })
  await play(page)
  await expect(page.locator('main[data-ready=without]')).toBeAttached()
  await expect(page.locator('#why')).toContainText('did not arrive')
  broken = false
  await page.locator('#retry').click()
  await expect(page.locator('#stand-in')).toBeVisible()
  await pictures(page, '#stand-in')
  await expect(page.locator('main')).not.toHaveAttribute('data-ready', 'true')
  await ready(page)
})
test('31. back from a hidden tab he goes on, and the soup does not jump', async ({ page }) => {
  // the clock of the pictures, with a gap of one minute whenever the test asks for it
  await page.addInitScript(() => {
    const real = requestAnimationFrame.bind(window)
    let skip = 0
    window.requestAnimationFrame = (f) => real((t) => f(t + skip))
    ;(window as any).sleepFor = (ms: number) => (skip += ms)
  })
  await play(page)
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
    let top = 0
    let step = 0
    const twelve = async () => {
      const from = frames()
      let last = h.time as number
      while (frames() < from + 12) {
        await new Promise(requestAnimationFrame)
        top = Math.max(top, wave())
        step = Math.max(step, h.time - last)
        last = h.time
      }
      return last
    }
    hide(true)
    const asleep = frames()
    const time = h.time as number
    await new Promise((f) => setTimeout(f, 700))
    const drawn = frames() - asleep
    ;(window as any).sleepFor(60_000)
    hide(false)
    await twelve()
    // and one long step in the middle of the picture: a computer that was busy
    ;(window as any).sleepFor(60_000)
    return { drawn, on: (await twelve()) - time, top, step }
  })
  expect(r.drawn).toBe(0)
  expect(r.on).toBeGreaterThan(0.1)
  expect(r.step).toBeLessThanOrEqual(0.201) // at most .1 seconds for each picture, two of them between two looks
  expect(r.top).toBeLessThan(0.01)
})
test('32. when the live picture is lost, the page says so and shows the still one', async ({ page }) => {
  await play(page)
  await ready(page)
  await page.evaluate(() => (window as any).miso.stage.gl.getContext().getExtension('WEBGL_lose_context').loseContext())
  await expect(page.locator('html')).toHaveClass(/no3d/)
  await expect(page.locator('#why')).toContainText('live picture stopped')
  await expect(page.locator('#stand-in')).toBeVisible()
  await expect(page.locator('#retry')).toBeVisible()
})
test('33. whichever way he leaves the pose lab, the strings let go of him', async ({ page }) => {
  await play(page, '#pose')
  await ready(page)
  await until(page, 'h.posing')
  for (const by of ['dress', 'inspect']) {
    await page.locator('#tab-pose').evaluate((e) => (e as HTMLElement).click())
    await until(page, 'h.posing')
    await page.locator('[data-pose=hands-up], [data-pose]').nth(1).evaluate((e) => (e as HTMLElement).click())
    // on the way he keeps the pose, so that he can be dressed in it
    await page.locator(`#tab-${by}`).evaluate((e) => (e as HTMLElement).click())
    await page.waitForTimeout(400)
    await until(page, 'h.posing')
    await expect(page.locator('#handles')).toBeHidden()
    await page.locator('#tab-acts').evaluate((e) => (e as HTMLElement).click())
    await until(page, "!h.posing && h.playing === 'soak'")
    const { time } = await him(page)
    await until(page, `h.time !== ${time}`)
    await expect(page.locator('#hold')).toHaveText('Hold')
  }
})
test('34. strings that do not arrive can be asked for again, and nothing pretends to work', async ({ page }) => {
  let broken = true
  await page.route('**/miso/strings.json', (r) => (broken ? r.abort() : r.continue()))
  await play(page, '#pose')
  await ready(page)
  await expect(page.locator('#late')).toBeVisible({ timeout: 30_000 })
  await expect(page.locator('#strung')).toHaveAttribute('inert', '')
  await expect(page.locator('#handles')).toBeHidden()
  expect(await page.evaluate(() => !!(window as any).miso.stage.him.posing)).toBe(false)
  broken = false
  await page.locator('#late button').click()
  await until(page, 'h.posing')
  await expect(page.locator('#late')).toBeHidden()
  await expect(page.locator('#strung')).not.toHaveAttribute('inert', '')
})
test('35. enlarged four times, the playground is one column with everything in it', async ({ page, isMobile }) => {
  test.skip(isMobile, 'a desktop window at 400 %')
  await page.setViewportSize({ width: 320, height: 256 })
  await play(page)
  await ready(page)
  for (const t of ['acts', 'pose', 'dress', 'inspect']) {
    await page.locator(`#tab-${t}`).evaluate((e) => (e as HTMLElement).click())
    await page.waitForTimeout(400)
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), t).toBeLessThanOrEqual(0)
    const cut = await page.locator('main button:visible, main select:visible, main input:visible').evaluateAll((all) => all.map((e) => ({ n: (e.id || e.textContent || '').trim().slice(0, 24), r: e.getBoundingClientRect() })).filter(({ r }) => r.right > innerWidth + 1 || r.left < -1).map((x) => x.n))
    expect(cut, t).toEqual([])
  }
  // the words are not behind the picture: the last control can be scrolled to and pressed
  await page.locator('#tab-acts').scrollIntoViewIfNeeded()
  await page.locator('#tab-acts').click()
  await page.locator('[data-act=sulk]').click()
  await until(page, "h.playing === 'sulk'")
})

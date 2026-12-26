import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'
import { him, live, open, until } from './helpers'

const axe = async (page: Page, where: string) => {
  const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']).analyze()
  expect(r.violations.map((v) => `${where}: ${v.id} ${v.nodes.map((n) => `${n.target} ${(n.any[0] ?? n.all[0] ?? n.none[0])?.message ?? ''}`).join(' | ')}`)).toEqual([])
}
test('27. axe finds nothing on four pages', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await open(page)
  await live(page)
  await page.waitForTimeout(700) // as below: the words fade to the colour that goes with the ground
  await axe(page, 'home')
  for (const q of ['#moods', '#story', '#soup', '#bowls', '#yours', '#end']) {
    await page.locator(q).evaluate((e) => e.scrollIntoView({ behavior: 'instant' }))
    await page.waitForTimeout(700)
    // the words have the new colour: a busy computer needs longer for the fade
    await page.waitForFunction(() => getComputedStyle(document.querySelector('.intro > .lead')!).color === getComputedStyle(document.documentElement).getPropertyValue('--now').trim())
    await axe(page, q)
  }
  await open(page, 'studio/')
  await live(page)
  await axe(page, 'studio')
  for (const t of await page.locator('[data-tab]').all()) if (await t.isVisible()) { await t.click(); await page.waitForTimeout(400); await axe(page, 'studio drawer') }
  await open(page, 'credits/')
  await axe(page, 'credits')
  await page.goto('./nothing/')
  await axe(page, 'lost')
})
test('28. asked for less movement, he holds still until he is asked', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await open(page)
  await live(page)
  await page.waitForTimeout(1500)
  const a = await him(page)
  await page.waitForTimeout(1500)
  expect((await him(page)).time).toBe(a.time)
  expect(await page.evaluate(() => document.getAnimations().filter((x) => x.playState === 'running' && !(x.timeline && 'axis' in x.timeline)).length)).toBe(0)
  await page.locator('#moods').evaluate((e) => e.scrollIntoView({ behavior: 'instant' }))
  await page.waitForTimeout(500)
  await page.locator('[data-mood]').nth(1).click()
  await until(page, "p.now.move.name === 'Shy' && p.time > 1 && !p.paused")
  await open(page, 'studio/')
  await live(page)
  await page.waitForTimeout(800)
  const b = await him(page)
  await page.waitForTimeout(800)
  expect((await him(page)).time).toBe(b.time)
})
test('29. every focus can be seen', async ({ page, isMobile, browserName }) => {
  test.skip(isMobile || browserName === 'webkit', 'Tab goes through links in Chromium and Firefox')
  for (const p of ['', 'studio/', 'credits/']) {
    await open(page, p)
    if (p !== 'credits/') await live(page)
    for (let i = 0; i < 26; i++) {
      await page.keyboard.press('Tab')
      await page.waitForTimeout(60)
      const f = await page.evaluate(() => {
        const e = document.activeElement as HTMLElement
        if (!e || e === document.body) return null
        const box = (x: Element) => { const s = getComputedStyle(x); return (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2) || s.boxShadow !== 'none' }
        const near = [e, e.nextElementSibling, e.closest('label')].filter(Boolean) as Element[]
        return { who: `${e.tagName} ${e.id} ${e.className} ${(e.textContent ?? '').trim().slice(0, 20)}`, seen: near.some(box) }
      })
      if (f) expect(f.seen, `${p}: ${f.who}`).toBe(true)
    }
  }
})
test('30. everything can be named by a screen reader', async ({ page }) => {
  await open(page, 'studio/')
  await live(page)
  const nameless = await page.locator('button, a, input, [role=radio]').evaluateAll((all) => all.filter((e) => {
    const h = e as HTMLInputElement
    const label = h.getAttribute('aria-label') || h.getAttribute('aria-labelledby') || (h.textContent ?? '').trim() || (h.labels?.[0]?.textContent ?? '').trim() || h.title
    return !label
  }).map((e) => e.outerHTML.slice(0, 120)))
  expect(nameless).toEqual([])
  await expect(page.locator('#tell')).toHaveRole('status') // read out politely when it changes
})

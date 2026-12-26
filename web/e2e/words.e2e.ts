import { expect, test } from '@playwright/test'
import { at, him, live, open, rested, until } from './helpers'

/** Writing that steps aside at this moment. */
const covered = () =>
  [...document.querySelectorAll<HTMLElement>('.veiled')].filter((e) => { const r = e.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight }).map((e) => `${e.tagName} ${e.textContent!.trim().slice(0, 30)} ${e.style.getPropertyValue('--veil')}`)
test('31. all seven found: he goes out, celebrates in the picture, and gets back into his bath', async ({ page }) => {
  test.slow() // drawn by the processor alone he moves in slow motion
  await open(page)
  await live(page)
  await at(page, '#soup')
  await until(page, "p.now.move.name === 'Soak'")
  for (const f of ['soup', 'belly', 'eye', 'hand', 'ladle', 'bean', 'bowl']) { await page.locator(`[data-find=${f}]`).click(); await page.waitForTimeout(150) }
  await until(page, "p.now.move.name === 'Celebrate' && p.time > 1.5", 30_000)
  const seen = await page.evaluate(() => {
    const s = (window as any).miso
    const r = document.querySelector('#touch')!.getBoundingClientRect()
    return ['face', 'foot_L', 'foot_R', 'stalk_5'].map((b) => { const q = { x: 0, y: 0 }; s.place(b, q); return q.x > Math.max(0, r.left) && q.x < Math.min(innerWidth, r.right) && q.y > r.top - 40 && q.y < r.bottom + 40 })
  })
  expect(seen).toEqual([true, true, true, true])
  await until(page, "p.now.move.name === 'Soak' && p.spot === 'bath' && !p.mixing", 40_000)
  // a tap brings an answer from the bath
  await page.locator('[data-find=belly]').click()
  await until(page, "p.now.who === 'visitor' && p.now.move.start === 'bath'")
})
test('32. at rest he covers no words, and under way they step aside', async ({ page }) => {
  await open(page)
  await live(page)
  for (const q of ['#who .front', '[data-act=shelf] .tell', '[data-act=barrel] .tell', '[data-act=bean] .tell', '#soup', '#yours']) {
    await at(page, q, q.startsWith('#') ? 'start' : 'center')
    await page.waitForTimeout(900)
    await rested(page) // on a slow computer the way takes longer than that
    await until(page, "!/^Hop(Out|In)$/.test(p.now.move.name) && !p.mixing", 15_000) // and so does the jump out of the bath, or into it
    // on his way he may jump in front of a headline: it comes back when he has landed
    await expect.poll(() => page.evaluate(covered), { message: q }).toEqual([])
    await page.waitForTimeout(700)
    expect(await page.evaluate(covered), q).toEqual([])
  }
  // between two parts he crosses the page: whatever lies under him has gone
  const deep = await page.evaluate(async () => {
    const s = (window as any).miso
    const out: string[] = []
    const a = document.querySelector('#top')!.getBoundingClientRect().top + scrollY
    const z = document.querySelector('#soup')!.getBoundingClientRect().top + scrollY
    for (let y = a; y < z; y += innerHeight * 0.31) {
      scrollTo({ top: y, behavior: 'instant' })
      await new Promise((r) => setTimeout(r, 420))
      for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame) // a slow computer has not drawn him there before
      const q = { x: 0, y: 0 }
      s.place('torso', q)
      for (const e of document.querySelectorAll<HTMLElement>('.tell h2, .tell p, .front h2, .parts li, .moods h2, .soup h2')) {
        const r = e.getBoundingClientRect()
        const veil = Number((e.closest('.veiled') as HTMLElement | null)?.style.getPropertyValue('--veil') ?? 1)
        const range = document.createRange()
        range.selectNodeContents(e)
        const on = [...range.getClientRects()].some((c) => c.width && q.x > c.left && q.x < c.right && q.y > c.top && q.y < c.bottom)
        if (r.top < innerHeight && on && veil > 0.2) out.push(`${Math.round(y)} ${e.textContent!.slice(0, 24)} ${veil}`)
      }
    }
    return out
  })
  expect(deep).toEqual([])
})
test('33. with the keyboard one gets to every tile, and the eight baths can all be seen', async ({ page, isMobile, browserName }) => {
  await open(page)
  await live(page)
  await at(page, '#pick', 'center')
  const w = await page.evaluate(() => innerWidth)
  for (const b of await page.locator('[data-bowl]').all()) { const r = (await b.boundingBox())!; expect(r.x).toBeGreaterThanOrEqual(0); expect(r.x + r.width).toBeLessThanOrEqual(w) }
  for (const id of ['kabocha', 'mended', 'ripple']) {
    await page.locator(`[data-bowl=${id}]`).click()
    await page.waitForTimeout(900)
    const n = await page.locator('#name > span').last().evaluate((e) => { const r = e.getBoundingClientRect(); return [r.left >= 0, r.right <= innerWidth + 1] })
    expect(n, id).toEqual([true, true])
  }
  if (isMobile || browserName === 'webkit') return // Tab goes through links in Chromium and Firefox only
  await at(page, '#table', 'center')
  await page.locator('#table').focus()
  for (let i = 0; i < 8; i++) {
    await page.keyboard.press('Tab')
    expect(await page.evaluate(() => document.activeElement!.classList.contains('tile')), `tile ${i + 1}`).toBe(true)
  }
  await expect(page.locator('.tile.all')).toBeFocused()
})
test('34. the bowl somebody has chosen stays with him', async ({ page }) => {
  await open(page)
  await live(page)
  await at(page, '#pick', 'center')
  await page.locator('[data-bowl=koji]').click()
  await until(page, "s.toy.bowl === 'koji' && !s.toy.old")
  await at(page, '#yours')
  await until(page, "p.now.move.name === 'ComeHere'")
  expect(await page.evaluate(() => (window as any).miso.toy.bowl)).toBe('koji')
  expect((await him(page)).spot).toBe('bath')
})

import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'
import { facts, open, ready } from './helpers'

test('axe finds nothing in any view', async ({ page }) => {
  await open(page, '&still')
  await ready(page)
  await page.waitForTimeout(1500)
  const check = async (where: string) => {
    const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']).analyze()
    expect(r.violations.map((v) => `${where}: ${v.id} ${v.nodes.map((n) => n.target).join(' | ')}`)).toEqual([])
  }
  await check('play')
  const modes = page.getByRole('group', { name: 'View' })
  await modes.getByRole('button', { name: 'Look closer' }).click()
  await page.waitForTimeout(1200)
  await check('look closer')
  await modes.getByRole('button', { name: 'The box' }).click()
  await page.waitForTimeout(1200)
  await check('box')
})

test('works from the keyboard alone', async ({ page, browserName, isMobile }) => {
  test.skip(isMobile, 'phones and tablets have no keyboard by default')
  await open(page, '&still')
  await ready(page)
  const skip = page.getByRole('link', { name: 'Skip the 3D viewer' })
  // WebKit leaves links out of the Tab order unless its user has switched them on; Playwright cannot switch them on
  if (browserName === 'webkit') await skip.focus()
  else await page.keyboard.press('Tab')
  await expect(skip).toBeFocused()
  await expect(skip).toBeInViewport()
  await page.keyboard.press('Tab')
  await expect(page.locator('.pad')).toBeFocused()
  const a = (await facts(page)).camera
  for (let i = 0; i < 4; i++) await page.keyboard.press('ArrowRight')
  await page.waitForTimeout(900)
  const b = (await facts(page)).camera
  expect(Math.hypot(...b.map((x, i) => x - a[i]))).toBeGreaterThan(0.3)
  await page.keyboard.press('+')
  await page.keyboard.press('+')
  await page.waitForTimeout(900)
  const c = (await facts(page)).camera
  expect(Math.hypot(c[0], c[2])).toBeLessThan(Math.hypot(b[0], b[2]) * 0.95)
  const yawn = page.locator('.moves').getByRole('button', { name: 'Yawn' })
  await yawn.focus()
  await page.keyboard.press('Enter')
  await expect(yawn).toHaveAttribute('aria-pressed', 'true')
})

test('asks for less motion: nothing starts by itself', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await open(page)
  await ready(page)
  await page.waitForTimeout(1200)
  const a = await facts(page)
  await page.waitForTimeout(1500)
  const b = await facts(page)
  expect(b.head).toEqual(a.head)
  expect(b.frame - a.frame, 'a still picture is not drawn again').toBeLessThanOrEqual(1)
})

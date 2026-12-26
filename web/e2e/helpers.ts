import { expect, type Page } from '@playwright/test'

const slow = !!process.env.CI || !!process.env.SOFT
/** Opens a page and collects everything the browser complains about. */
export async function open(page: Page, path = '') {
  const problems: string[] = []
  page.on('console', (m) => (m.type() === 'error' || /stays a picture/.test(m.text())) && problems.push(m.text()))
  page.on('pageerror', (e) => problems.push(e.message))
  page.on('response', (r) => r.status() >= 400 && problems.push(`${r.status()} ${r.url()}`))
  await page.goto('./' + path)
  return problems
}
/** He is there and moves. A build server draws without a graphics card and needs its time. */
export const live = (page: Page) => expect(page.locator('html.live')).toBeAttached({ timeout: slow ? 180_000 : 45_000 })
export const at = (page: Page, q: string, block: ScrollLogicalPosition = 'start') => page.locator(q).first().evaluate((e, b) => e.scrollIntoView({ behavior: 'instant', block: b }), block)
/** What he is doing, asked of himself. */
export const him = (page: Page) =>
  page.evaluate(() => {
    const s = (window as any).miso
    const p = s.toy.player
    const { info } = s.gl
    const c = s.camera.now
    return {
      move: p.now.move.name as string, who: p.now.who as string, loop: p.now.loop as boolean, time: p.time as number, length: p.length as number, paused: p.paused as boolean, rate: p.rate as number, spot: p.spot as string,
      stir: s.toy.pool.stir as number, turn: c.turn as number, lift: c.lift as number, size: c.size as number,
      frame: info.render.frame as number, geometries: info.memory.geometries as number, textures: info.memory.textures as number, programs: info.programs.length as number, calls: info.render.calls as number, triangles: info.render.triangles as number,
    }
  })
/** Waits until he answers with yes. Polls inside the page, so a short moment is not missed. p is the player, s the stage. */
export const until = (page: Page, what: string, timeout = 20_000) =>
  page.waitForFunction((w) => { const s = (window as any).miso; return !!s?.toy && new Function('s', 'p', `return ${w}`)(s, s.toy.player) }, what, { polling: 'raf', timeout: slow ? Math.max(150_000, timeout * 6) : timeout })
/** The page has been drawn anew so many times. Drawn by the processor alone, one picture can take longer than any fixed wait. */
export const drawn = (page: Page, n = 3) => page.evaluate((k) => new Promise<void>((done) => { const f = () => (k-- > 0 ? void requestAnimationFrame(f) : done()); f() }), n)
/** The camera has arrived. The size is compared as a share: in the close views on a phone it is a small number. */
export const rested = async (page: Page) => { await drawn(page); await until(page, "Object.keys(s.camera.goal).every((k) => Math.abs(s.camera.goal[k] - s.camera.now[k]) < (k === 'size' ? 0.002 * s.camera.goal.size : 0.01))") }
/** Nothing is wider than the window. */
export const fits = async (page: Page, where: string) => {
  const wide = await page.evaluate(() => {
    const w = document.documentElement.clientWidth
    scrollTo({ left: 400, top: scrollY, behavior: 'instant' })
    const x = scrollX
    scrollTo({ left: 0, top: scrollY, behavior: 'instant' })
    return { x, over: document.documentElement.scrollWidth - w }
  })
  expect(wide, where).toEqual({ x: 0, over: 0 })
}

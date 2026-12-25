import { expect, type Page } from '@playwright/test'

/** Opens a page and collects everything the browser complains about. */
export async function open(page: Page, path = '') {
  const problems: string[] = []
  page.on('console', (m) => m.type() === 'error' && problems.push(m.text()))
  page.on('pageerror', (e) => problems.push(e.message))
  page.on('response', (r) => r.status() >= 400 && problems.push(`${r.status()} ${r.url()}`))
  await page.goto('./' + path)
  return problems
}
/** The playground, with a door for questions. A build server draws the light version. */
export const play = (page: Page, hash = '', query = '') => open(page, `playground/?debug${query}${process.env.CI ? '&light' : ''}${hash}`)
/** Goes to a place in a page without the ride. */
export const at = (page: Page, q: string, block: ScrollLogicalPosition = 'start') => page.locator(q).first().evaluate((e, b) => e.scrollIntoView({ behavior: 'instant', block: b }), block)
/** Pictures that are in the window, or were, have arrived and can be shown. */
export const pictures = (page: Page, q: string) =>
  expect.poll(() => page.locator(q).evaluateAll((all) => (all as HTMLImageElement[]).filter((i) => !(i.complete && i.naturalWidth > 50)).map((i) => i.currentSrc || i.src))).toEqual([])
export const ready = (page: Page) => expect(page.locator('main[data-ready=true]')).toBeAttached({ timeout: process.env.CI ? 180_000 : 45_000 })

/** What he is doing, asked of himself. `window.miso` exists only with ?debug. */
export const him = (page: Page) =>
  page.evaluate(() => {
    const { stage } = (window as any).miso
    const h = stage.him
    const m = h.shared.uBowl.value.elements as number[]
    const g = stage.gl.info
    // he stands on a turntable and the camera stays: what counts is from where he is seen
    const [x, y, z] = stage.rig.camera.position.toArray() as number[]
    const t = h.group.rotation.y as number
    return {
      clip: h.playing as string, time: h.time as number, mode: h.mind.mode as string, wish: h.mind.wish as string | null,
      away: Math.hypot(m[12], m[14]), high: m[13] + h.group.position.y,
      wave: Math.max(...Array.from(h.shared.uWave.value as Float32Array, Math.abs)),
      eye: [x * Math.cos(t) - z * Math.sin(t), y, x * Math.sin(t) + z * Math.cos(t)].map((v) => +v.toFixed(3)),
      frame: g.render.frame as number, geometries: g.memory.geometries as number, textures: g.memory.textures as number, programs: g.programs.length as number, calls: g.render.calls as number, triangles: g.render.triangles as number,
    }
  })
/** Waits until he answers a question with yes. Polls inside the page, so a short moment is not missed.
 * His time goes on by a tenth of a second for each picture at most, so on a build server that draws two pictures a second he needs five times as long. */
export const until = (page: Page, what: string, timeout = 20_000) =>
  page.waitForFunction((w) => { const h = (window as any).miso.stage.him; return new Function('h', `return ${w}`)(h) }, what, { polling: 'raf', timeout: process.env.CI ? Math.max(120_000, timeout * 5) : timeout })

/** Waits until the drawing has stopped. A computer without a graphics card needs more than a second to notice that he is out of sight. */
export const asleep = (page: Page) =>
  page.waitForFunction(() => (window as any).miso.stage.raf === 0, null, { polling: 200, timeout: process.env.CI ? 120_000 : 15_000 })

/** Where the camera is once it has come to rest: exactly where it was sent, in two looks one after the other. How far it moved between two pictures says little, because a slow computer sometimes draws two of them in quick succession. */
export async function rested(page: Page) {
  let before = ''
  for (let i = 0; i < 240; i++) {
    const there = await page.evaluate(() => {
      const { now, goal } = (window as any).miso.stage.rig
      return Object.keys(goal).every((k) => now[k] === goal[k]) ? JSON.stringify(goal) : ''
    })
    if (there && there === before) return (await him(page)).eye
    before = there
    await page.waitForTimeout(250)
  }
  throw new Error('the camera never came to rest')
}
/** He is seen from another side, by at least this much. */
export const turned = (page: Page, from: number[], least: number) =>
  expect.poll(async () => { const { eye } = await him(page); return Math.hypot(eye[0] - from[0], eye[2] - from[2]) }, { timeout: 15_000 }).toBeGreaterThan(least)

/** Is there a picture? Share of the clip that differs from its own top left corner. */
export async function drawn(page: Page, clip?: { x: number; y: number; width: number; height: number }) {
  const png = await page.screenshot({ clip })
  return page.evaluate(async (b64) => {
    const im = await createImageBitmap(await (await fetch('data:image/png;base64,' + b64)).blob())
    const x = Object.assign(document.createElement('canvas'), { width: im.width, height: im.height }).getContext('2d')!
    x.drawImage(im, 0, 0)
    const p = x.getImageData(0, 0, im.width, im.height).data
    let n = 0
    for (let i = 0; i < p.length; i += 4) if (Math.abs(p[i] - p[0]) + Math.abs(p[i + 1] - p[1]) + Math.abs(p[i + 2] - p[2]) > 40) n++
    return n / (p.length / 4)
  }, png.toString('base64'))
}

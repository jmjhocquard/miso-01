import { expect, type Page } from '@playwright/test'

/** Opens the site, waits for the eyelid to open and collects everything the browser complains about. */
export async function open(page: Page, query = '') {
  const problems: string[] = []
  page.on('console', (m) => m.type() === 'error' && problems.push(m.text()))
  page.on('pageerror', (e) => problems.push(e.message))
  page.on('response', (r) => r.status() >= 400 && problems.push(`${r.status()} ${r.url()}`))
  await page.goto(`./?debug${query}${process.env.CI ? '&quality=mobile' : ''}`)
  return problems
}
export const ready = (page: Page) => expect(page.locator('main[data-ready=true]')).toBeVisible({ timeout: process.env.CI ? 180_000 : 60_000 })

/** What the renderer says about itself. `window.miso` exists only with ?debug. */
export const facts = (page: Page) =>
  page.evaluate(() => {
    const { gl, camera, toy, scene } = (window as any).miso
    const d = gl.info
    return {
      geometries: d.memory.geometries as number, textures: d.memory.textures as number, programs: d.programs.length as number,
      calls: d.render.calls as number, triangles: d.render.triangles as number, frame: d.render.frame as number,
      camera: camera.position.toArray().map((x: number) => +x.toFixed(3)) as number[],
      head: toy.bones.get('head').matrixWorld.elements.map((x: number) => +x.toFixed(4)) as number[],
      skin: toy.colours.skin.value.getHexString() as string,
      children: scene.children.length as number, renderer: (() => { const c = gl.getContext(); const e = c.getExtension('WEBGL_debug_renderer_info'); return e ? c.getParameter(e.UNMASKED_RENDERER_WEBGL) : c.getParameter(c.RENDERER) })() as string,
    }
  })

/** Share of the canvas that is neither blank nor one flat colour, measured on a screenshot. */
export async function colours(page: Page, clip: { x: number; y: number; width: number; height: number }) {
  const png = await page.screenshot({ clip })
  return page.evaluate(async (b64) => {
    const im = await createImageBitmap(await (await fetch('data:image/png;base64,' + b64)).blob())
    const c = Object.assign(document.createElement('canvas'), { width: im.width, height: im.height })
    const x = c.getContext('2d')!
    x.drawImage(im, 0, 0)
    const p = x.getImageData(0, 0, im.width, im.height).data
    let orange = 0, cream = 0, green = 0
    for (let i = 0; i < p.length; i += 4) {
      const [r, g, b] = [p[i], p[i + 1], p[i + 2]]
      if (r > 190 && g > 60 && g < 150 && b < 110) orange++
      else if (r > 215 && g > 190 && b > 130 && r - b > 22) cream++
      else if (g > r - 12 && g > b + 25 && g < 160) green++
    }
    const n = p.length / 4
    return { orange: orange / n, cream: cream / n, green: green / n }
  }, png.toString('base64'))
}

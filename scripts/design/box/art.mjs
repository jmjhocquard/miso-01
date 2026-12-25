// The printed artwork of his box, set in the typefaces of the site and photographed by a browser.   run: node scripts/design/box/art.mjs
// One toy height is 1000 points. Order of the wrap: his left side of the box (seen from the front: left), front, right, back. The sizes are those of scripts/build/box.py.
import { createRequire } from 'node:module'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.resolve(HERE, '../../..'), SITE = path.join(ROOT, 'web'), OUT = path.join(ROOT, 'scripts/textures/box')
const need = createRequire(path.join(SITE, 'package.json')), { chromium } = need('@playwright/test')
const font = async (f) => `data:font/woff2;base64,${(await readFile(path.join(SITE, 'node_modules', f))).toString('base64')}`
const W = 970, D = 830, H = 1020, LID = 220, LW = 999, LD = 859
const C = { olive: '#5A6321', shell: '#EFE6D2', lacquer: '#D8401A', bowl: '#7A1C0F', amber: '#DE8E18', ink: '#20140F', white: '#F7F2E6', pod: '#7FA23A' }
const clips = [...(await readFile(path.join(SITE, 'src/data/clips.ts'), 'utf8')).matchAll(/name: '([^']+)', line/g)].map((m) => m[1])
const css = `@font-face{font-family:B;src:url(${await font('@fontsource/bagel-fat-one/files/bagel-fat-one-latin-400-normal.woff2')})}@font-face{font-family:G;font-weight:200 800;src:url(${await font('@fontsource-variable/bricolage-grotesque/files/bricolage-grotesque-latin-wght-normal.woff2')})}
*{margin:0;box-sizing:border-box}body{background:${C.olive};color:${C.shell};font:500 27px/1.36 G}h1,h2,h3{font:400 1em/.9 B;letter-spacing:-.012em}.a{position:absolute}svg{position:absolute;overflow:visible}`
// the heavy eye under the glaze, folded round the edge between side and front
const eye = `<svg style="left:0;top:0" width="${2 * (W + D)}" height="${H}"><defs><clipPath id="ball"><ellipse cx="${D}" cy="560" rx="262" ry="300"/></clipPath></defs>
<g clip-path="url(#ball)"><rect x="0" y="0" width="1500" height="1020" fill="${C.white}"/><circle cx="${D + 26}" cy="600" r="178" fill="${C.amber}"/><circle cx="${D + 26}" cy="600" r="118" fill="${C.ink}"/><circle cx="${D + 74}" cy="604" r="27" fill="${C.white}"/>
<path d="M${D - 300} 200 H${D + 300} V520 L${D - 300} 590Z" fill="${C.lacquer}"/><path d="M${D - 300} 583 L${D + 300} 513 V541 L${D - 300} 611Z" fill="${C.ink}"/><path d="M${D - 300} 815 C${D - 120} 850 ${D + 120} 836 ${D + 300} 790 V900 H${D - 300}Z" fill="${C.lacquer}"/></g></svg>`
// himself from behind, flat: the stripe down his back and the bowl
const back = `<svg style="left:${2 * D + W + 352}px;top:262px" width="560" height="672" viewBox="0 -110 640 768">
<path d="M302 116 C302 206 160 214 124 304 C96 376 112 436 150 470 H486 C520 440 542 376 514 304 C474 210 346 206 346 116Z" fill="${C.shell}"/><path d="M192 96 C182 -78 324 -84 324 78 V150" fill="none" stroke="${C.lacquer}" stroke-width="46"/>
<path d="M301 130 C301 226 284 262 290 332 C296 402 320 430 352 432 C388 430 408 396 406 332 C404 250 347 222 347 130Z" fill="${C.lacquer}"/><path d="M92 92 H290 C290 142 250 172 191 172 C132 172 92 142 92 92Z" fill="${C.amber}"/>
<path d="M66 392 C38 402 36 430 62 440 L150 444 L146 402Z M572 392 C600 402 602 430 576 440 L488 444 L492 402Z" fill="${C.shell}"/><path d="M44 418 H596 C596 540 520 608 440 614 V640 H200 V614 C120 608 44 540 44 418Z" fill="${C.bowl}"/><path d="M44 418 H596 L592 448 H48Z" fill="#98331E"/><text x="320" y="560" text-anchor="middle" font-family="B" font-size="76" fill="${C.shell}">01</text></svg>`
const ladle = (x, y, s, c, bean) => `<svg style="left:${x}px;top:${y}px" width="${s}" height="${s}" viewBox="0 0 100 100"><path d="M10 26 C8 4 34 -2 40 16 C44 30 44 40 46 58" fill="none" stroke="${c}" stroke-width="9" stroke-linecap="round"/><path d="M34 58 H98 C98 82 84 94 66 94 C48 94 34 82 34 58Z" fill="${c}"/><path d="M54 53 C54 40 80 40 80 53Z" fill="${bean ?? c}"/></svg>`
const wrap = `<div class="a" style="width:${2 * (W + D)}px;height:${H}px;background:${C.olive}">${eye}
<div class="a" style="left:64px;top:846px;width:460px"><h3 style="font-size:46px;margin-bottom:12px">MISO / 01</h3></div><div class="a" style="left:64px;top:898px;width:420px;font-size:25px;line-height:1.3">A small household spirit,<br>in his own soup.</div>
<h1 class="a" style="left:${D + 356}px;top:648px;font-size:252px">MISO</h1><h2 class="a" style="left:${D + 366}px;top:884px;font-size:92px">01</h2><div class="a" style="left:${D + 520}px;top:892px;font-size:25px;line-height:1.3">Red miso.<br>The first of six baths.</div>
<div class="a" style="left:${D + W + 64}px;top:282px;width:${D - 110}px;font:400 69px/.985 B;letter-spacing:-.012em">${clips.map((c, i) => `<span style="color:${[2, 9, 14].includes(i) ? C.amber : C.shell}">${c}.</span>`).join(' ')}</div>
${back}<div class="a" style="left:${2 * D + W + 64}px;top:290px;width:420px;font:400 58px/.98 B">He is<br>facing<br>the other<br>way.</div></div>`
const small = `<div class="a" style="left:${2 * D + W + 64}px;bottom:62px;width:330px;font-size:25px;line-height:1.3">17 cm tall.<br>One bean inside.<br><br>A drawing of a box.<br>No object has been made.</div>`
const lid = `<div class="a" style="width:${2 * (LW + LD)}px;height:${LID}px;background:${C.shell};color:${C.olive}">${ladle(LD + LW - 200, 40, 140, C.olive)}<div class="a" style="left:64px;top:84px;font:400 46px/1 B">Please do not stir.</div>
<div class="a" style="left:${LD + LW + 64}px;top:84px;font:400 46px/1 B">He was here first.</div><div class="a" style="left:${2 * LD + LW + 64}px;top:84px;font:400 46px/1 B">Knock before opening.</div></div>`
const top = `<div class="a" style="width:${LW}px;height:${LD}px;background:${C.shell};color:${C.olive}"><h1 class="a" style="left:62px;top:66px;font-size:150px;line-height:.88">This way up.</h1><div class="a" style="left:70px;bottom:62px;font:400 60px/1 B;color:${C.lacquer}">There is soup in it.</div>${ladle(LW - 330, LD - 330, 262, C.olive, C.lacquer)}</div>`
await mkdir(OUT, { recursive: true }); const browser = await chromium.launch()
for (const [name, html, w, h, k] of [['wrap', wrap.replace(/<\/div>$/, small + '</div>'), 2 * (W + D), H, 2.2756], ['lid', lid, 2 * (LW + LD), LID, 2.2045], ['top', top, LW, LD, 2.05]]) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: k }); await page.setContent(`<style>${css}</style>${html}`); await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(200)
  await writeFile(path.join(OUT, `${name}.png`), await page.screenshot({ clip: { x: 0, y: 0, width: w, height: h } })); await page.close(); console.log('ART', name, w, h)
}
await browser.close()

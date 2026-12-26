// The character sheet: one page with his views, moods, colours, sizes and bowls.   node scripts/build/sheet.mjs   (after plates.py and `BIG=... node tools/film.mjs`)
import { readFile, mkdir } from 'node:fs/promises'
import { createRequire } from 'node:module'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
const V4 = path.dirname(path.dirname(fileURLToPath(import.meta.url))), WEB = path.join(path.dirname(V4), 'web'), need = createRequire(path.join(WEB, 'package.json')); process.env.PLAYWRIGHT_BROWSERS_PATH ??= path.join(path.dirname(V4), '.tools/browsers')
const { chromium } = need('@playwright/test'), sharp = need('sharp'), eds = JSON.parse(await readFile(path.join(V4, 'data/editions.json'), 'utf8')), W = 3600, H = 2700
const pic = async (f, w) => `data:image/webp;base64,${(await sharp(f).resize({ width: w }).webp({ quality: 95 }).toBuffer()).toString('base64')}`, font = async (f) => `data:font/woff2;base64,${(await readFile(path.join(WEB, 'node_modules', f))).toString('base64')}`, plate = (n, w) => pic(path.join(V4, 'plates', n + '.png'), w), mood = (n) => pic(path.join(V4, 'release/parts/moods', n + '.png'), 560)
const word = (await readFile(path.join(WEB, 'src/brand/wordmark.svg'), 'utf8')).replace(/^<svg[^>]*>|<\/svg>\s*$/g, '')
const views = await Promise.all([['front', 'Front'], ['three', 'Three quarters'], ['side', 'His left side'], ['back', 'Back']].map(async ([f, t]) => `<figure><img src="${await plate('sheet_' + f, 1000)}"><figcaption>${t}</figcaption></figure>`))
const moods = await Promise.all([['Happy', 'Happy', '#E9B044'], ['Shy', 'Shy', '#F2C4B3'], ['Grumpy', 'Grumpy', '#C4764A'], ['Worried', 'Worried', '#B9CFAF'], ['Laugh', 'Amused', '#EFC46A'], ['Sad', 'Sad', '#BFD3E6']].map(async ([f, t, c]) => `<figure><div style="background:${c}"><img src="${await mood(f)}"></div><figcaption>${t}</figcaption></figure>`))
const cups = await Promise.all(eds.map(async (e) => `<figure><img src="${await plate('cup_' + e.id, 640)}"><figcaption>${e.name}</figcaption></figure>`))
const colours = [['Garlic skin', '#F3E6CB'], ['Miso red', '#D93A1A'], ['Ladle', '#C98527'], ['Cheeks', '#F0977A'], ['Eyes', '#A9551A'], ['Bean', '#F2DDA8']]
const html = `<!doctype html><meta charset="utf-8"><style>
@font-face{font-family:B;src:url(${await font('@fontsource/basteleur/files/basteleur-latin-400-normal.woff2')})}@font-face{font-family:F;font-weight:300 900;src:url(${await font('@fontsource-variable/figtree/files/figtree-latin-wght-normal.woff2')})}
*{box-sizing:border-box;margin:0}body{width:${W}px;height:${H}px;padding:110px 120px;background:#FBF5E6;color:#2A1710;font:500 34px/1.4 F;display:grid;grid-template-rows:auto auto 1fr auto;gap:58px}
header{display:grid;grid-template-columns:640px 1fr auto;align-items:end;gap:110px}header svg{width:640px;display:block}header p{font:400 62px/1.12 B;max-width:1500px;text-wrap:balance}header small{font:600 34px/1.4 F;text-align:right}
figure{margin:0}img{display:block;width:100%}.views{display:grid;grid-template-columns:repeat(4,1fr);gap:26px}.views img{height:850px;object-fit:cover;object-position:50% 60%;border-radius:40px 40px 150px 150px}.views figcaption{text-align:center;font:400 44px/1 B;margin-top:22px}
.mid{display:grid;grid-template-columns:1fr 1010px;gap:90px;align-items:stretch}.moods{display:grid;grid-template-columns:repeat(6,1fr);gap:26px;align-content:center}.moods div{overflow:hidden;border-radius:26px 26px 90px 90px;height:520px;display:grid;place-items:center}.moods img{width:128%;margin:0 -14%}.moods figcaption{text-align:center;font:400 40px/1 B;margin-top:20px}
.col{display:grid;grid-template-columns:repeat(3,1fr);gap:34px 40px;align-content:center}.col i{display:block;height:180px;border-radius:22px 22px 70px 70px;margin-bottom:14px}.col b{display:block;font:400 38px/1.1 B}.col span{font-size:30px}
.cups{display:grid;grid-template-columns:repeat(8,1fr);gap:26px}.cups img{border-radius:26px 26px 90px 90px;aspect-ratio:1/.86;object-fit:cover}.cups figcaption{font:400 40px/1 B;margin-top:20px;text-align:center}
.rule{position:absolute;left:34px;top:62px;bottom:0;width:0}
</style><header><svg viewBox="8 0 618 318" fill="none">${word}</svg><p>A garlic that fell into the miso. His stalk hardened into a ladle, the bowl is his bath, and one bean is still whole.</p><small>MISO / 01, version 4.0.0<br>15.7 cm from his toes to the top of the stalk<br>bowl 13.7 cm across, 6.3 cm high</small></header>
<section class="views">${views.join('')}</section>
<section class="mid"><div class="moods">${moods.join('')}</div><div class="col">${colours.map(([n, c]) => `<div><i style="background:${c}"></i><b>${n}</b><span>${c}</span></div>`).join('')}</div></section>
<section class="cups">${cups.join('')}</section>`
const b = await chromium.launch(), p = await b.newPage({ viewport: { width: W, height: H } }); await p.setContent(html); await p.evaluate(() => document.fonts.ready); await mkdir(path.join(V4, 'release/out'), { recursive: true }); const o = await p.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.scrollHeight]); await sharp(await p.screenshot()).png({ compressionLevel: 9 }).toFile(path.join(V4, 'release/out/miso-01-sheet.png')); console.log('SHEET', W, H, 'needed', ...o); await b.close()

// Sheets for the page about his making: his faces, set with the strings of the pose lab, and one movement laid out in pictures. Same way to run as tools/stills.mjs.
import { mkdir, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from '@playwright/test'
import sharp from 'sharp'
const OUT = path.join(path.dirname(path.dirname(fileURLToPath(import.meta.url))), 'public/miso/sheet'), URL_ = process.env.SITE ?? 'http://127.0.0.1:4321/miso-01/'
const FACES = [{}, { lid_L: -0.45, lid_R: -0.35, under: -0.5, mouth: 0.55, look_x: 0.25 }, { smile: 0.95, lid_L: 0.45, lid_R: 0.55, under: 0.5 }, { smile: -0.9, lid_L: 0.35, lid_R: 0.4, look_y: -0.14 }, { lid_L: 0.42, lid_R: 0.5, under: 0.7, look_x: -0.42, smile: -0.35 }, { lid_L: 1, lid_R: 1, under: 0.4 }, { mouth: 1, lid_L: 1, lid_R: 1, under: 0.3 }, { lid_L: -0.2, lid_R: 0.75, smile: 0.5, look_x: 0.2 }]
const FILM = [0, 4, 7, 10, 13, 18, 26, 44]
const b = await chromium.launch({ args: ['--ignore-gpu-blocklist', ...(process.platform === 'win32' ? ['--use-angle=d3d11'] : [])] }), p = await b.newPage({ viewport: { width: 900, height: 900 } }); await mkdir(OUT, { recursive: true })
await p.emulateMedia({ reducedMotion: 'reduce' }); await p.goto(`${URL_}playground/?debug`); await p.waitForSelector('main[data-ready=true]', { state: 'attached', timeout: 60000 })
await p.evaluate(async () => { const { stage } = window.miso; await stage.strings(); cancelAnimationFrame(stage.raf); stage.tick = () => {}; stage.touch = () => {}; stage.keep({ left: 0, right: 0, top: 0, bottom: 0 }, true) })
const shot = async (js, arg, w, h, frame) => Buffer.from((await p.evaluate(`(${js})(${JSON.stringify(arg)}, ${w}, ${h}, ${JSON.stringify(frame)})`)).split(',')[1], 'base64')
const draw = `stage.gl.setPixelRatio(1); stage.gl.setSize(w, h, false); stage.rig.resize(w, h); stage.rig.to(frame, true); stage.him.group.rotation.y = (stage.rig.turn * Math.PI) / 180; stage.gl.render(stage.scene, stage.rig.camera); return stage.canvas.toDataURL('image/png')`
const sheet = async (name, pics, w, h, cols) => {
  const s = sharp({ create: { width: w * cols, height: h * Math.ceil(pics.length / cols), channels: 4, background: { r: 0, g: 0, b: 0, alpha: 0 } } }).composite(pics.map((input, i) => ({ input, left: (i % cols) * w, top: Math.floor(i / cols) * h })))
  const png = await s.png().toBuffer(); await writeFile(path.join(OUT, `${name}.webp`), await sharp(png).webp({ quality: 84, alphaQuality: 90 }).toBuffer()); await writeFile(path.join(OUT, `${name}.avif`), await sharp(png).avif({ quality: 60 }).toBuffer()); console.log('SHEET', name)
}
const faces = []; for (const f of FACES) faces.push(await shot(`(v, w, h, frame) => { const { stage } = window.miso; stage.frame('face', true); stage.hold && 0; return stage.strings().then((s) => { stage.him.hold(s, v); stage.him.puppet.strike(v, true); for (let i = 0; i < 30; i++) stage.him.pose(1 / 24); ${draw} }) }`, f, 440, 360, { size: 2.3, x: 0, y: 0 }))
await sheet('faces', faces, 440, 360, 4)
const film = []; for (const f of FILM) film.push(await shot(`(f, w, h, frame) => { const { stage } = window.miso; stage.frame('acts', true); stage.play('soak', true); stage.play('startle', true); for (let i = 0; i < f; i++) stage.him.update(1 / 24); stage.him.update(0); ${draw} }`, f, 400, 500, { size: 0.72, x: 0, y: -0.03 }))
await sheet('startle', film, 400, 500, 8)
await b.close()

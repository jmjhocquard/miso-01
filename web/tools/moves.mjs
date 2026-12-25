// Films him on the canvas of the site itself, frame by frame, with a clear ground: the moving pictures of the pages that do without 3D.
// First: npm run dev (or preview on 4173 with SITE=...)     then: node tools/moves.mjs [clip ...]     Uses the graphics card. A clip that is there already is not filmed again, FRESH=1 does.
// Out: public/miso/act/<clip>.avif, animated, with alpha. Needs ffmpeg with libaom.
import { execFileSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdir, readFile, rm, stat, writeFile } from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from '@playwright/test'
import sharp from 'sharp'
const HERE = path.dirname(path.dirname(fileURLToPath(import.meta.url))), OUT = path.join(HERE, 'public/miso/act'), URL_ = process.env.SITE ?? 'http://127.0.0.1:4321/miso-01/'
const FPS = 24, PX = 1100, SMALL = 720, CRF = process.env.CRF ?? '32'
const clips = [...(await readFile(new URL('../src/data/clips.ts', import.meta.url), 'utf8')).matchAll(/id: '([\w-]+)', clip: '\w+'.*?frames: (\d+)/g)].map((m) => [m[1], +m[2]])
const BIG = { hero: 'soak', stir: 'startle' } // as large as he sits at the top of the first page
const AS = { ...BIG, walk: 'make-room' }, GROUND = { hero: '#0E2A28', stir: '#0E2A28', walk: '#EFE6D2' } // what he stands on tints his shadow; the acts are seen on olive
clips.push(['hero', 192], ['stir', 72], ['walk', 168])
const side = (x, y) => ({ blend: 'dest-in', input: Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${PX}" height="${PX}"><linearGradient id="g" x1="0" y1="0" x2="${x}" y2="${y}"><stop offset="0" stop-opacity="0"/><stop offset=".15"/><stop offset=".85"/><stop offset="1" stop-opacity="0"/></linearGradient><rect width="100%" height="100%" fill="url(#g)"/></svg>`) })
const pick = process.argv.slice(2), work = path.join(os.tmpdir(), 'miso-moves'); await mkdir(OUT, { recursive: true })
const b = await chromium.launch({ args: ['--ignore-gpu-blocklist', ...(process.platform === 'win32' ? ['--use-angle=d3d11'] : [])] }), p = await b.newPage({ viewport: { width: 900, height: 900 } })
await p.goto(`${URL_}playground/?debug`); await p.waitForSelector('main[data-ready=true]', { state: 'attached', timeout: 60000 })
await p.evaluate(() => { const { stage } = window.miso; stage.him.whims = false; stage.him.look(0, 0); cancelAnimationFrame(stage.raf); stage.tick = () => {}; stage.touch = () => {} })
for (const [id, frames] of clips) {
  if (pick.length ? !pick.includes(id) : existsSync(path.join(OUT, `${id}.avif`)) && !process.env.FRESH) continue
  await rm(work, { recursive: true, force: true }); await mkdir(work, { recursive: true })
  await p.evaluate(([id, px, big, ground]) => {
    const { stage } = window.miso
    stage.floor(ground); for (let i = 0; i < 90; i++) stage.room.update(1 / 24)
    stage.keep({ left: 0, right: 0, top: 0, bottom: 0 }, true); stage.frame(big ? 'hero' : 'acts', true)
    stage.play('soak', true); stage.him.update(0)
    if (id !== 'soak') stage.play(id, true)
    stage.gl.setPixelRatio(1); stage.gl.setSize(px, px, false); stage.rig.resize(px, px); stage.rig.to(big ? { size: 0.6, x: 0, y: 0 } : { size: 0.56, x: 0, y: -0.03 }, true)
    stage.him.group.rotation.y = (stage.rig.turn * Math.PI) / 180
  }, [AS[id] ?? id, PX, id in BIG, GROUND[id] ?? '#5A6321'])
  for (let f = 0; f < frames; f++) {
    const url = await p.evaluate(([f, px]) => {
      const { stage } = window.miso
      if (stage.canvas.width !== px) { stage.gl.setSize(px, px, false); stage.rig.resize(px, px) }
      stage.him.update(f ? 1 / 24 : 0); stage.gl.render(stage.scene, stage.rig.camera)
      return stage.canvas.toDataURL('image/png')
    }, [f, PX])
    await writeFile(path.join(work, `${String(f).padStart(4, '0')}.png`), Buffer.from(url.split(',')[1], 'base64'))
  }
  // the shadow on the table runs out before the picture ends, on all sides and as in the standing pictures
  const fade = await sharp({ create: { width: PX, height: PX, channels: 4, background: '#000' } }).composite([side(1, 0), side(0, 1)]).png().toBuffer(); await writeFile(path.join(work, 'fade.png'), fade)
  const size = id in BIG ? PX : SMALL, out = path.join(OUT, `${id}.avif`)
  execFileSync('ffmpeg', ['-y', '-v', 'error', '-framerate', String(FPS), '-i', path.join(work, '%04d.png'), '-loop', '1', '-framerate', String(FPS), '-i', path.join(work, 'fade.png'),
    '-filter_complex', `[1:v]alphaextract[k];[0:v]split[c0][a0];[a0]alphaextract[a1];[a1][k]blend=all_mode=multiply:shortest=1,scale=${size}:${size}:flags=lanczos,format=gray,setparams=range=pc:colorspace=bt709:color_primaries=bt709:color_trc=iec61966-2-1[a];[c0]scale=${size}:${size}:flags=lanczos:out_color_matrix=bt709:out_range=pc,format=yuv420p,setparams=range=pc:colorspace=bt709:color_primaries=bt709:color_trc=iec61966-2-1[c]`,
    '-map', '[c]', '-map', '[a]', '-frames:v', String(frames), '-c:v', 'libaom-av1', '-cpu-used', '5', '-row-mt', '1', '-crf', CRF, '-b:v', '0', '-crf:v:1', '38', '-g', String(frames), '-loop', ['hero', 'soak'].includes(id) ? '0' : '1', out], { stdio: ['ignore', 'inherit', 'inherit'] })
  console.log('MOVE', id, frames, `${Math.round((await stat(out)).size / 1024)} KB`)
}
await b.close()

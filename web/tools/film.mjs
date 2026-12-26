// A still and a short strip of every move, taken from the live stage in fixed steps: node tools/film.mjs [Move ...]   (development server on 4321)
// BIG=folder keeps the stills in full size instead, for the character sheet
import { mkdirSync, readFileSync } from 'node:fs'
import sharp from 'sharp'
process.env.PLAYWRIGHT_BROWSERS_PATH ??= new URL('../../.tools/browsers', import.meta.url).pathname.slice(1)
const { chromium } = await import('@playwright/test')
const out = new URL('../public/moves/', import.meta.url).pathname.slice(1)
mkdirSync(out, { recursive: true })
const { clips } = JSON.parse(readFileSync(new URL('../src/data/moves.json', import.meta.url), 'utf8'))
// the frame that says what the move is
const KEY = { Soak: 0, LookAround: 56, Poke: 60, Itch: 46, Relax: 56, SettleIn: 28, Stand: 20, Drowsy: 92, Yawn: 44, FallAsleep: 110, Sleep: 60, SleepTalk: 80, WakeUp: 31, MorningStretch: 50, Happy: 74, Excited: 63, Surprised: 24, Shy: 40, Sad: 46, Confused: 89, Worried: 45, Relieved: 32, Satisfied: 55, Laugh: 30, Grumpy: 50, JumpOut: 62, DiveIn: 76, Stroll: 112, Hop: 51, BigJump: 36, ChaseSpoon: 70, BathSpin: 64, PeekIn: 90, RockBowl: 60, Row: 60, OneLeg: 46, Tiptoe: 50, Trip: 62, TipOver: 60, FallBack: 62, Greet: 44, Point: 26, ComeHere: 50, Applause: 56, Peekaboo: 50, Count: 60, ThumbUp: 46, Whisper: 47, Stir: 80, Serve: 110, Smell: 50, Taste: 84, Season: 38, PickBean: 119, CatchBean: 43, DropBean: 30, TossBean: 69, Nibble: 66, Dance: 30, Celebrate: 40, Sneeze: 51, Splash: 30, Bubbles: 74, Drizzle: 112, HeroPose: 62, Turntable: 24, Bow: 50, Goodbye: 60 }
const FAR = new Set(['JumpOut', 'DiveIn', 'PeekIn', 'Row', 'Stroll', 'Celebrate', 'TipOver', 'BigJump', 'Surprised'])
const only = process.argv.slice(2)
const b = await chromium.launch({ args: ['--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu'] })
const p = await b.newPage({ viewport: { width: 512, height: 512 } })
p.on('pageerror', (e) => console.log('error', e.message))
await p.goto('http://127.0.0.1:4321/miso-01/lab/?size=0.8')
await p.waitForFunction(() => document.title === 'ready', null, { timeout: 60000 })
let bytes = [0, 0]
for (const c of clips) {
  if (c.cat === 'link' || (only.length && !only.includes(c.name))) continue
  const frames = Array.from({ length: 8 }, (_, i) => Math.round(((i + 0.35) / 8) * c.n))
  const far = FAR.has(c.name)
  const table = c.start === 'table' || c.end === 'table'
  // moves of the face and the hands are seen from nearer: the foot of the bowl may go out of the picture
  const near = !far && !table && ['everyday', 'sleep', 'feelings'].includes(c.cat)
  const shot = { turn: 14, lift: 10, at: [far && table ? 0.0 : 0.035, 0, far && c.name === 'BigJump' ? 0.62 : near ? 0.54 : 0.475], follow: table ? (far ? 0.62 : 1) : 0, wide: { size: far ? 0.62 : near ? 1.17 : 0.86, x: 0, y: 0 } }
  if (process.env.BIG) Object.assign(shot, { at: [0.03, 0, 0.5], wide: { size: 0.84, x: 0, y: 0 } }) // the whole bowl, all alike
  shot.tall = shot.wide
  const shots = await p.evaluate(async ([c, frames, key, shot]) => {
    const { stage } = window
    stage.show(false)
    await stage.play(c.name, { who: 'page' })
    const { player, fx, pool } = stage.toy
    while (player.now.move.name !== c.name) stage.advance(1 / 24)
    player.time = 0; player.mix.t = player.mix.d; fx.clear(); pool.still()
    stage.frame(shot, true)
    const take = async (size) => { const b = await stage.snap(size, size, null, shot); return new Promise((r) => { const f = new FileReader(); f.onload = () => r(f.result); f.readAsDataURL(b) }) }
    const want = [...new Set([...frames, key])].sort((a, b) => a - b), got = {}
    let i = 0
    for (let f = 0; f <= c.n && i < want.length; ) {
      if (Math.round(player.time * 24 * 2) / 2 >= want[i]) { stage.camera.to({}, true); stage.advance(0); got[want[i++]] = await take(want[i - 1] === key ? 640 : 320); continue }
      stage.advance(1 / 48); f += 0.5
    }
    return { still: got[key], strip: frames.map((f) => got[f]) }
  }, [c, frames, KEY[c.name], shot])
  const raw = (d) => Buffer.from(d.split(',')[1], 'base64')
  if (process.env.BIG) { mkdirSync(process.env.BIG, { recursive: true }); await sharp(raw(shots.still)).png().toFile(`${process.env.BIG}/${c.name}.png`); continue }
  const still = await sharp(raw(shots.still)).resize(320, 320).webp({ quality: 80, alphaQuality: 92, effort: 6 }).toFile(`${out}${c.name}.webp`)
  const tiles = await Promise.all(shots.strip.map((d) => sharp(raw(d)).resize(192, 192).toBuffer()))
  const strip = await sharp({ create: { width: 192 * 8, height: 192, channels: 4, background: { r: 0, g: 0, b: 0, alpha: 0 } } }).composite(tiles.map((input, i) => ({ input, left: i * 192, top: 0 }))).webp({ quality: 62, alphaQuality: 92, effort: 6 }).toFile(`${out}${c.name}_s.webp`)
  bytes[0] += still.size; bytes[1] += strip.size
}
console.log('stills', Math.round(bytes[0] / 1000), 'KB, strips', Math.round(bytes[1] / 1000), 'KB')
await b.close()

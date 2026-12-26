import { beforeEach, expect, test } from 'vitest'
import { BONES, FPS, moveOf, MOVES, type Happening } from '../src/toy/moves'
import { Player } from '../src/toy/player'
import { get, places } from './disk'

let p: Player
let log: Happening[]
const DT = 1 / 60
const go = async (seconds: number, dt = DT) => { for (let t = 0; t < seconds - 1e-9; t += dt) { p.step(dt, (e) => log.push(e)); await Promise.resolve() } ; await new Promise((r) => setTimeout(r, 0)) }
beforeEach(async () => { p = new Player(get); log = []; await p.rest() })

test('he rests until he is asked, and rests again afterwards', async () => {
  expect(p.now!.move.name).toBe('Soak')
  await p.play('Sneeze')
  expect(p.now!.move.name).toBe('Sneeze')
  await go(p.length + 0.1)
  expect(p.now!.move.name).toBe('Soak')
  expect(p.now!.who).toBe('page')
})
test('one move at a time: of two wishes the later one counts', async () => {
  const a = p.play('Dance')
  const b = p.play('Sneeze')
  expect(await a).toBe(false)
  expect(await b).toBe(true)
  await go(0.3)
  expect(p.now!.move.name).toBe('Sneeze')
})
test('he climbs out before he does something on the table, and back in', async () => {
  const seen: string[] = []
  p.onChange = (t) => seen.push(t.move.name)
  await p.play('Dance')
  await go(moveOf('HopOut').n / FPS + 0.2)
  expect(seen).toEqual(['HopOut', 'Dance'])
  await go(1)
  await p.play('Bubbles')
  await go(moveOf('HopIn').n / FPS + 0.2)
  expect(seen).toEqual(['HopOut', 'Dance', 'HopIn', 'Bubbles'])
})
test('held still, nothing moves and nothing happens', async () => {
  await p.play('Splash')
  await go(0.6)
  p.paused = true
  const pose = p.pose.slice()
  log = []
  await go(3)
  expect(p.pose).toEqual(pose)
  expect(log).toEqual([])
  p.paused = false
  await go(0.2)
  expect(p.pose).not.toEqual(pose)
})
test('every splash comes once, at its frame', async () => {
  for (const m of MOVES.filter((x) => x.events.length && !x.loop && x.start === 'bath').slice(0, 20)) {
    p = new Player(get)
    await p.rest()
    await p.play(m.name)
    const at: number[] = []
    log = []
    while (p.now!.move.name === m.name && p.time < p.length) { p.step(DT, (e) => { log.push(e); at.push(p.time * FPS) }); await Promise.resolve() }
    expect(log, m.name).toEqual(m.events)
    m.events.forEach((e, i) => expect(at[i] - e.f, m.name).toBeLessThan(DT * FPS + 1e-3))
  }
})
test('a move that was left behind does nothing any more', async () => {
  await p.play('Splash')
  await go(0.3)
  await p.play('Happy')
  log = []
  await go(moveOf('Splash').n / FPS)
  const own = [...moveOf('Happy').events, ...moveOf('Soak').events]
  for (const e of log) expect(own).toContainEqual(e)
})
test('the time line: any moment, forward and backward, and on from there', async () => {
  await p.play('Dance')
  await p.hold('Sneeze', 1.2)
  expect(p.now!.move.name).toBe('Sneeze')
  expect(p.time).toBeCloseTo(1.2, 6)
  expect(p.paused).toBe(true)
  p.seek(0.4)
  expect(p.time).toBeCloseTo(0.4, 6)
  p.seek(99)
  expect(p.time).toBe(p.length)
  p.seek(-4)
  expect(p.time).toBe(0)
  p.paused = false
  await go(0.5)
  expect(p.time).toBeCloseTo(0.5, 1)
})
test('half and double speed', async () => {
  for (const rate of [0.25, 0.5, 2]) {
    await p.play('Bubbles')
    p.rate = rate
    await go(0.5)
    expect(p.time).toBeCloseTo(0.5 * rate, 1)
  }
})
test('a loop goes round, one that is let go ends', async () => {
  await p.play('Sneeze', { loop: true })
  await go(p.length * 2.5)
  expect(p.now!.move.name).toBe('Sneeze')
  p.now!.loop = false
  await go(p.length)
  expect(p.now!.move.name).toBe('Soak')
})
test('from any moment of any move into any other he never jumps', async () => {
  const watch = ['hand_L', 'hand_R', 'foot_L', 'foot_R', 'miso', 'ladle'].map((b) => BONES.indexOf(b))
  let seed = 7
  const chance = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  const names = MOVES.filter((m) => m.cat !== 'link').map((m) => m.name)
  let most = 0
  let where = ''
  for (let i = 0; i < 60; i++) {
    const name = names[Math.floor(chance() * names.length)]
    const from = `${p.now!.move.name} ${Math.round(p.time * FPS)}`
    let before = places(p.pose)
    await p.play(name)
    for (let k = 0; k < 60 * (0.4 + chance() * 2.5); k++) {
      p.step(DT, () => {})
      const now = places(p.pose)
      for (const w of watch) { const d = now[w].distanceTo(before[w]); if (d > most) { most = d; where = `${from} -> ${name}, ${BONES[w]}, step ${k}` } }
      before = now
    }
    await new Promise((r) => setTimeout(r, 0))
  }
  expect(most, where).toBeLessThan(0.12) // 2 centimetres in a sixtieth of a second
}, 60_000)

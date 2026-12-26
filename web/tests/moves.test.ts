import { assert, describe, expect, test } from 'vitest'
import { Vector3 } from 'three'
import golden from './poses.golden.json'
import { BONES, MOVES, WIDTH } from '../src/toy/moves'
import { REST } from '../src/toy/player'
import { get, places } from './disk'

const row = BONES.length * WIDTH
/** One millimetre: 1 is 18.1 centimetres. */
const MM = 1 / 181
/** He is 15.75 centimetres high. */
const FALL = (Math.sqrt(2 * 9.81 * 0.1575) / 24) * (1000 * MM)
describe.each(MOVES.map((m) => [m.name, m] as const))('%s', (name, m) => {
  test('is on the page what it is in Blender', async () => {
    const f = await get(name)
    assert.strictEqual(f.count, m.n + 1)
    let far = 0
    for (const [k, want] of Object.entries((golden.moves as Record<string, Record<string, number[][]>>)[name])) {
      const p = places(f.data, Number(k) * row)
      golden.joints.forEach((j, i) => { far = Math.max(far, p[BONES.indexOf(j)].distanceTo(new Vector3(...want[i]))) })
    }
    expect(far).toBeLessThan(0.0005)
  })
  test(m.loop ? 'ends where it began' : 'begins and ends in one of his three places of rest', async () => {
    const f = await get(name)
    for (const [k, spot] of [[0, m.start], [m.n, m.end]] as const) {
      const r = m.loop ? f : await get(REST[spot])
      const a = places(f.data, k * row)
      const b = places(r.data)
      const far = Math.max(...['hand_L', 'hand_R', 'foot_L', 'foot_R', 'ladle', 'bean', 'miso', 'bowl'].map((j) => a[BONES.indexOf(j)].distanceTo(b[BONES.indexOf(j)])))
      expect(far, `frame ${k}, ${spot}`).toBeLessThan(MM)
    }
  })
  test('nothing about him is faster than a fall from his own height', async () => {
    const f = await get(name)
    let most = 0
    let before = places(f.data)
    for (let k = 1; k < f.count; k++) {
      const now = places(f.data, k * row)
      for (const j of ['hand_L', 'hand_R', 'eye_L', 'eye_R']) most = Math.max(most, now[BONES.indexOf(j)].distanceTo(before[BONES.indexOf(j)]))
      before = now
    }
    expect(most).toBeLessThan(FALL)
  })
})

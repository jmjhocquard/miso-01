import { assert, test } from 'vitest'
import golden from './slosh.golden.json'
import { Broth, GRAVITY as G, STEP, STILL, FORM } from '../src/stage/slosh'

test('the broth of the site moves like the broth of the master', () => {
  const b = new Broth(golden.floats)
  let k = 0
  for (let i = 0; i < 480; i++) {
    const t = i * STEP
    b.step({ ax: 5 * Math.sin(4 * t), ay: 3 * Math.cos(3 * t), az: G + 8 * Math.sin(6 * t), x: 0.006 * Math.sin(3 * t), y: 0.004 * Math.cos(2 * t), turn: 0.3 * Math.sin(t), travel: 0.02 * Math.sin(2 * t), wide: 1 + 0.1 * Math.sin(1.5 * t) })
    if (i === 100) b.push(0.6, 0.006)
    if (i % 60 !== 59) continue
    const want = golden.states[k++]
    want.a.forEach((v, j) => assert.ok(Math.abs(v - b.a[j]) < 1e-7, `wave ${j} at step ${i}: ${b.a[j]} for ${v}`))
    assert.ok(Math.abs(want.level - b.level) < 1e-7)
    want.floats.forEach((w, j) => [b.floats[j].x, b.floats[j].y, b.floats[j].z, b.floats[j].tx, b.floats[j].ty].forEach((v, n) => assert.ok(Math.abs(v - w[n]) < 1e-7, `piece ${j}, value ${n}`)))
  }
  assert.strictEqual(k, golden.states.length)
})
test('both use one set of constants', () => assert.deepStrictEqual(golden.constants, FORM))
test('a blow dies away', () => {
  const b = new Broth()
  b.push(0.4, 0.008)
  for (let i = 0; i < 720; i++) b.step(STILL)
  assert.ok(Math.max(...b.a.map(Math.abs)) < 1e-4)
})

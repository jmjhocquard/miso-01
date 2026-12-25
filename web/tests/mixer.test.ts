import { expect, test } from 'vitest'
import { Weights } from '../src/stage/mixer'

test('the weights always add up to one, however often he is interrupted', () => {
  const w = new Weights<string>('soak')
  const names = ['hop', 'serve', 'greet', 'soak', 'hop']
  for (const [i, n] of names.entries()) {
    w.want(n, 0.28)
    for (let k = 0; k < 3 + i; k++) {
      const before = w.of(n)
      w.step(1 / 60)
      expect(w.sum).toBeCloseTo(1, 9)
      expect(w.of(n)).toBeGreaterThan(before - 1e-12)
    }
  }
  for (let k = 0; k < 40; k++) w.step(1 / 60)
  expect(w.of('hop')).toBe(1)
  expect(w.active).toEqual(['hop'])
})
test('an interrupted fade goes on from where it was', () => {
  const w = new Weights<string>('soak')
  w.want('hop', 0.28)
  for (let k = 0; k < 8; k++) w.step(1 / 60)
  const half = w.of('hop')
  w.want('soak', 0.28)
  w.step(1 / 60)
  expect(Math.abs(w.of('hop') - half)).toBeLessThan(0.1)
})
test('without a fade the change is complete after one step', () => {
  const w = new Weights<string>('soak')
  w.want('hop', 0)
  w.step(1 / 60)
  expect(w.of('hop')).toBe(1)
  expect(w.of('soak')).toBe(0)
})

import { expect, test } from 'vitest'
import { EDGE, Pool } from '../src/toy/pool'

const inside = (p: Pool) => {
  const h: number[] = []
  for (let x = -0.32; x <= 0.32; x += 0.02) for (let y = -0.32; y <= 0.32; y += 0.02) if (Math.hypot(x, y) < EDGE - 0.03) h.push(p.at(x, y).h)
  return h
}
const most = (h: number[]) => Math.max(...h.map(Math.abs))
test('a splash spreads, never leaves the bowl and dies away', () => {
  const p = new Pool(false)
  p.drop(0.1, -0.05, 1)
  let far = 0
  for (let i = 0; i < 60; i++) { p.step(1 / 60); far = Math.max(far, Math.abs(p.at(-0.2, 0.1).h)); expect(most(inside(p))).toBeLessThanOrEqual(0.0601) }
  expect(far).toBeGreaterThan(1e-4)
  for (let i = 0; i < 600; i++) p.step(1 / 60)
  expect(p.stir).toBe(0)
  expect(most(inside(p))).toBe(0)
})
test('no broth is made and none is lost', () => {
  const p = new Pool(false)
  p.stand(0, 0, 0.2, 0)
  p.drop(0.25, 0, 1.4)
  for (let i = 0; i < 30; i++) p.step(1 / 60)
  const h = (p as unknown as { h: Float32Array }).h
  expect(Math.abs(h.reduce((a, b) => a + b, 0)) / h.length).toBeLessThan(1e-6)
})
test('at rest it costs nothing: the picture on the card is not sent again', () => {
  const p = new Pool(false)
  const v = p.map.version
  for (let i = 0; i < 100; i++) p.step(1 / 60)
  expect(p.map.version).toBe(v)
})
test('his belly pushes the broth, a leap does not', () => {
  const p = new Pool(false)
  p.stand(0, 0, 0.2, 1 / 60)
  p.still()
  p.stand(0.01, 0, 0.2, 1 / 60)
  p.step(1 / 30)
  expect(p.at(0.25, 0).h).toBeGreaterThan(p.at(-0.25, 0).h)
  p.still()
  p.stand(0.3, 0, 0.2, 1 / 60)
  expect(most(inside(p))).toBe(0)
})
test('a pause of a minute does not make it explode', () => {
  const p = new Pool(false)
  p.drop(0, 0, 1.5)
  p.tilt(1, 0.5)
  p.step(60)
  for (let i = 0; i < 100; i++) p.step(1 / 20)
  expect(most(inside(p))).toBeLessThan(0.0601)
})

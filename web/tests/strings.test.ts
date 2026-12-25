import { readFileSync } from 'node:fs'
import { Bone, Quaternion, Vector3 } from 'three'
import { describe, expect, test } from 'vitest'
import { POSES } from '../src/data/studio'
import { Puppet, ROOM, type Sheet, type Values } from '../src/stage/strings'

const sheet: Sheet = JSON.parse(readFileSync('public/miso/strings.json', 'utf8'))
const golden: { values: Values; bones: Record<string, number[]> }[] = JSON.parse(readFileSync('tests/strings.golden.json', 'utf8'))
const puppet = () => {
  const bones = new Map(sheet.bones.map((n) => [n, new Bone()]))
  return { bones, p: new Puppet(bones, sheet) }
}
const room = (p: Puppet) => sheet.strings.filter((q) => q.joint === 'body').reduce((a, q) => a + Math.abs(p.goal[q.id] / (p.goal[q.id] > 0 ? q.hi : q.lo)), 0)

describe('the strings of the pose lab', () => {
  test('they pose him exactly as the reference does that was tested against the bowl', () => {
    const { bones, p } = puppet()
    for (const g of golden) {
      Object.assign(p.now, p.home(), g.values)
      p.write()
      for (const [n, r] of Object.entries(g.bones)) {
        const b = bones.get(n)!
        expect(b.position.distanceTo(new Vector3(r[0], r[1], r[2])), n).toBeLessThan(5e-5)
        expect(b.quaternion.angleTo(new Quaternion(r[3], r[4], r[5], r[6]).normalize()), n).toBeLessThan(2e-3)
        expect(b.scale.distanceTo(new Vector3(r[7], r[8], r[9])), n).toBeLessThan(5e-5)
      }
    }
  })
  test('nothing goes beyond its limits', () => {
    const { p } = puppet()
    for (const q of sheet.strings) {
      p.pull(q.id, 1e6)
      expect(p.goal[q.id]).toBe(q.hi)
      p.pull(q.id, -1e6)
      expect(p.goal[q.id]).toBe(q.lo)
      expect(room(p)).toBeLessThanOrEqual(ROOM + 1e-9)
    }
  })
  test('whoever takes room from the others takes it from the others, not from himself', () => {
    const { p } = puppet()
    const [a, b] = sheet.strings.filter((q) => q.joint === 'body')
    p.pull(a.id, a.hi)
    p.pull(b.id, b.hi)
    expect(p.goal[b.id]).toBe(b.hi)
    expect(p.goal[a.id]).toBeLessThan(a.hi)
    expect(room(p)).toBeCloseTo(ROOM, 6)
  })
  test('every pose of the page uses strings that exist, within their limits, and fits into the bowl as it is written', () => {
    for (const q of POSES) {
      const { p } = puppet()
      for (const [k, v] of Object.entries(q.values)) {
        const s = p.by.get(k)
        expect(s, `${q.id} ${k}`).toBeDefined()
        expect(v, `${q.id} ${k}`).toBeGreaterThanOrEqual(s!.lo)
        expect(v, `${q.id} ${k}`).toBeLessThanOrEqual(s!.hi)
      }
      p.strike(q.values)
      expect(room(p), q.id).toBeLessThanOrEqual(ROOM + 1e-9)
      for (const [k, v] of Object.entries(q.values)) expect(p.goal[k], `${q.id} ${k}`).toBeCloseTo(v, 6)
    }
  })
  test('let go, he is back exactly where he was', () => {
    const { bones, p } = puppet()
    p.write()
    const at = [...bones.values()].map((b) => [b.position.toArray(), b.quaternion.toArray(), b.scale.toArray()])
    p.strike(POSES.find((x) => x.id === 'hello')!.values, true)
    p.write()
    p.strike({})
    for (let i = 0; i < 400 && p.step(1 / 60); i++);
    p.write()
    expect([...bones.values()].map((b) => [b.position.toArray(), b.quaternion.toArray(), b.scale.toArray()])).toEqual(at)
  })
})

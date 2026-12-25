import { Bone, Group, Matrix4, Vector3 } from 'three'
import { describe, expect, test } from 'vitest'
import { FORM } from '../src/stage/slosh'
import { Soup } from '../src/stage/soup'
import type { Shared } from '../src/stage/coat'

/** The few bones the soup needs, without a model. */
function bath() {
  const root = new Group()
  const bones = new Map<string, Bone>()
  const add = (n: string, parent: Group | Bone, x = 0, y = 0, z = 0) => {
    const b = new Bone()
    b.position.set(x, y, z)
    parent.add(b)
    bones.set(n, b)
    return b
  }
  const bowl = add('DEF_bowl', root)
  add('DEF_broth', bowl, 0, FORM.BROTH, 0)
  add('DEF_shore', bowl, 0, FORM.BROTH, 0)
  FORM.FLOATS.forEach(([deg, r], i) => add(`DEF_float_${i}`, bowl, r * Math.sin((deg * Math.PI) / 180), FORM.BROTH, r * Math.cos((deg * Math.PI) / 180)))
  const shared = {
    uBowl: { value: new Matrix4() }, uBody: { value: new Vector3(0, 0, 1) }, uWave: { value: new Float32Array(12) },
    uDrop: { value: [0, 1, 2, 3].map(() => ({ x: 0, y: 0, z: 0, w: 0, set(x: number, y: number, z: number, w: number) { Object.assign(this, { x, y, z, w }) } })) },
  } as unknown as Shared
  root.updateMatrixWorld(true)
  return { root, bowl, bones, shared, soup: new Soup(bones, root, shared) }
}
/** Pushes the bowl to the side and back within a second, then lets it rest. */
function shove(b: ReturnType<typeof bath>, fps: number, seconds: number) {
  let high = 0
  for (let i = 0; i <= seconds * fps; i++) {
    const t = i / fps
    b.bowl.position.x = t < 1 ? 0.05 * Math.sin(Math.PI * t) ** 2 : 0
    b.root.updateMatrixWorld(true)
    b.soup.update(i ? 1 / fps : 0)
    high = Math.max(high, ...b.shared.uWave.value.map(Math.abs))
  }
  return high
}

describe('the broth in the page', () => {
  test('stays flat in a bowl at rest', () => {
    const b = bath()
    for (let i = 0; i < 240; i++) b.soup.update(1 / 60)
    expect(Math.max(...b.shared.uWave.value.map(Math.abs))).toBeLessThan(1e-6)
  })
  test('answers to a shove, and calms down', () => {
    const b = bath()
    expect(shove(b, 60, 1)).toBeGreaterThan(0.001)
    shove(b, 60, 12)
    expect(Math.max(...b.shared.uWave.value.map(Math.abs))).toBeLessThan(0.0005)
  })
  test('is the same soup at 30, 60 and 144 pictures per second', () => {
    const [a, b, c] = [30, 60, 144].map((f) => shove(bath(), f, 1.5))
    expect(Math.abs(a - b) / b).toBeLessThan(0.05)
    expect(Math.abs(c - b) / b).toBeLessThan(0.05)
  })
  test('does not take a jump of the whole figure for a blow', () => {
    const b = bath()
    b.soup.update(0)
    b.bowl.position.x = 0.4
    b.root.updateMatrixWorld(true)
    b.soup.cut()
    for (let i = 0; i < 60; i++) b.soup.update(1 / 60)
    expect(Math.max(...b.shared.uWave.value.map(Math.abs))).toBeLessThan(1e-6)
  })
  test('is not felt when the page turns or moves the figure', () => {
    const b = bath()
    for (let i = 0; i < 120; i++) {
      b.root.rotation.y = i * 0.1
      b.root.position.x = i * 0.01
      b.root.updateMatrixWorld(true)
      b.soup.update(1 / 60)
    }
    expect(Math.max(...b.shared.uWave.value.map(Math.abs))).toBeLessThan(1e-6)
  })
  test('what floats stays between body and wall after a hard shove', () => {
    const b = bath()
    const p = new Vector3()
    for (let i = 0; i < 600; i++) {
      const t = i / 60
      b.bowl.position.x = t < 2 ? 0.12 * Math.sin(9 * t) : 0
      b.root.updateMatrixWorld(true)
      b.soup.update(1 / 60)
      b.root.updateMatrixWorld(true)
      FORM.FLOATS.forEach((_, k) => {
        b.bowl.worldToLocal(b.bones.get(`DEF_float_${k}`)!.getWorldPosition(p))
        const r = Math.hypot(p.x, p.z)
        expect(Number.isFinite(r)).toBe(true)
        expect(r).toBeLessThan(FORM.R)
        expect(Math.hypot(p.x / FORM.BODY[0], p.z / FORM.BODY[1])).toBeGreaterThan(1)
      })
    }
  })
  test('a finger makes a ring and a wave', () => {
    const b = bath()
    b.soup.update(0)
    b.soup.touch(0.5, -0.0065, 0.3)
    b.soup.update(1 / 60)
    expect(b.shared.uDrop.value[0].w).toBeGreaterThan(0.9)
    expect(Math.max(...b.shared.uWave.value.map(Math.abs))).toBeGreaterThan(1e-4)
  })
})

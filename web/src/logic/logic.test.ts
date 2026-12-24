import { describe, expect, it } from 'vitest'
import { AnimationClip, NumberKeyframeTrack, Quaternion, QuaternionKeyframeTrack, Vector3 } from 'three'
import { cutClip } from './clip'
import { CARRIER, FACE, carrierOrder, mix, shortName, wearFace, type Pose } from './skeleton'
import { Orbit, fitDistance, type View } from './orbit'

const pose = (turn: number): Pose => {
  // an arm of length 1 hanging from a shoulder at (1, 1, 0), hand at its end, turned about z
  const q = new Quaternion().setFromAxisAngle(new Vector3(0, 0, 1), turn)
  const one = () => new Vector3(1, 1, 1)
  const p: Pose = new Map()
  const add = (name: string, position: Vector3, quaternion = new Quaternion()) => p.set(name, { name, position, quaternion, scale: one() })
  for (const n of ['root', 'body', 'chest', 'head']) add(n, new Vector3(0, n === 'head' ? 2 : 1, 0))
  for (const n of FACE) add(n, new Vector3(0, 2.5, 0.5))
  add('armL', new Vector3(1, 1, 0), q.clone())
  add('foreL', new Vector3(1, 1, 0).add(new Vector3(1, 0, 0).applyQuaternion(q)), q.clone())
  add('mittL', p.get('foreL')!.position.clone(), q.clone())
  return p
}

describe('pose transitions', () => {
  it('keep the hand on the end of the arm at every step', () => {
    const a = pose(-1.2)
    const b = pose(1.3)
    const out = pose(0)
    const order = carrierOrder(a.keys())
    for (let t = 0; t <= 1; t += 0.05) {
      mix(a, b, t, order, out)
      expect(out.get('mittL')!.position.distanceTo(out.get('armL')!.position)).toBeCloseTo(1, 6)
    }
  })
  it('start and end exactly on the two poses', () => {
    const a = pose(-1.2)
    const b = pose(1.3)
    const out = pose(0)
    const order = carrierOrder(a.keys())
    for (const [t, want] of [[0, a], [1, b]] as const) {
      mix(a, b, t, order, out)
      for (const [n, j] of want) expect(out.get(n)!.position.distanceTo(j.position)).toBeLessThan(1e-9)
    }
  })
  it('know a carrier for every bone, without cycles', () => {
    const order = carrierOrder(Object.keys(CARRIER))
    expect(order).toHaveLength(33)
    for (const n of order) if (CARRIER[n]) expect(order.indexOf(CARRIER[n]!)).toBeLessThan(order.indexOf(n))
  })
  it('carry an expression along with a turned head', () => {
    const body = pose(0)
    const q = new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), Math.PI / 2)
    body.get('head')!.quaternion.copy(q)
    wearFace(body, pose(0))
    expect(body.get('mouth')!.position.distanceTo(new Vector3(0.5, 2.5, 0))).toBeLessThan(1e-9)
  })
  it('read bone names from Blender and from three.js alike', () => {
    expect(shortName('DEF_arm.L')).toBe('armL')
    expect(shortName('DEF_armL')).toBe('armL')
  })
})

describe('camera', () => {
  const home: View = { azimuth: 0, polar: 0.1, distance: 1, x: 0, y: 0, z: 0 }
  const make = () => new Orbit(home, { polar: [-0.2, 1.4], distance: [0.2, 2] })
  it('comes to rest on the goal without overshooting the zoom limits', () => {
    const o = make()
    o.zoom(100)
    let n = 0
    while (o.step(1 / 60) && n++ < 2000) expect(o.now.distance).toBeLessThanOrEqual(2 + 1e-9)
    expect(o.now.distance).toBe(2)
    expect(n).toBeLessThan(400)
  })
  it('flies the short way round', () => {
    const o = make()
    o.drag(Math.PI * 1.9, 0)
    while (o.step(1 / 60));
    o.fly(home)
    expect(Math.abs(o.goal.azimuth - o.now.azimuth)).toBeLessThan(0.4)
  })
  it('jumps at once when motion is reduced', () => {
    const o = make()
    o.fly({ ...home, azimuth: 2 }, true)
    expect(o.now.azimuth).toBe(2)
    expect(o.step(1 / 60)).toBe(false)
  })
  it('cannot go below the floor limit', () => {
    const o = make()
    o.drag(0, -9)
    expect(o.goal.polar).toBe(-0.2)
  })
  it('is stable with very long frames', () => {
    const o = make()
    o.fly({ ...home, azimuth: 3 })
    for (let i = 0; i < 50; i++) o.step(1.5)
    expect(o.now.azimuth).toBeCloseTo(3, 6)
  })
  it('steps back on narrow screens', () => {
    expect(fitDistance(1, 0.5)).toBeGreaterThan(1.5)
    expect(fitDistance(1, 1.8)).toBe(1)
  })
})

describe('camera that follows the toy up', () => {
  it('keeps the turn and the distance the visitor chose', () => {
    const home: View = { azimuth: 0, polar: 0, distance: 4, x: 0, y: 0.5, z: 0 }
    const o = new Orbit(home, { polar: [-0.1, 1.3], distance: [1, 7] })
    o.drag(0.8, 0.2)
    o.zoom(0.5)
    o.rise(0.7)
    while (o.step(1 / 60));
    expect(o.now).toMatchObject({ azimuth: 0.8, polar: 0.2, distance: 2, y: 0.7 })
  })
})

describe('cutting a move out of the loop', () => {
  const half = new Quaternion().setFromAxisAngle(new Vector3(0, 0, 1), 1)
  const loop = new AnimationClip('loop', 2, [
    new NumberKeyframeTrack('a.rest', [0, 2], [5, 5]),
    new NumberKeyframeTrack('a.ramp', [0, 2], [0, 48]),
    new QuaternionKeyframeTrack('a.quaternion', [0, 2], [0, 0, 0, 1, ...half.toArray()]),
  ])
  const cut = cutClip(loop, 'cut', 12, 36, 24)
  it('keeps the track of a part that rests during the cut', () => {
    expect(cut.tracks.map((t) => t.name)).toEqual(loop.tracks.map((t) => t.name))
    expect([...new Set(cut.tracks[0].values)]).toEqual([5])
  })
  it('starts and ends on the asked frames', () => {
    expect(cut.duration).toBeCloseTo(1, 6)
    expect(cut.tracks[1].values[0]).toBeCloseTo(12, 4)
    expect(cut.tracks[1].values.at(-1)).toBeCloseTo(36, 4)
    expect(2 * Math.acos(cut.tracks[2].values.at(-1)!)).toBeCloseTo(0.75, 3)
  })
})

/** Camera on a sphere round a target. User input and guided moves both change `goal`; `now` follows on a critically damped spring. */
export interface View {
  azimuth: number // radians, 0 = in front, positive = towards the ladle side
  polar: number // radians above the horizon
  distance: number
  x: number
  y: number
  z: number
}
const KEYS = ['azimuth', 'polar', 'distance', 'x', 'y', 'z'] as const

export interface Limits {
  polar: [number, number]
  distance: [number, number]
}

const clamp = (v: number, [lo, hi]: [number, number]) => Math.min(hi, Math.max(lo, v))
const TAU = Math.PI * 2

export class Orbit {
  now: View
  goal: View
  private speed: View = { azimuth: 0, polar: 0, distance: 0, x: 0, y: 0, z: 0 }
  /** Time constant in seconds: short under the finger, longer for guided moves. */
  private ease = 0.09

  constructor(home: View, public limits: Limits) {
    this.now = { ...home }
    this.goal = { ...home }
  }

  drag(dAzimuth: number, dPolar: number) {
    this.ease = 0.09
    this.goal.azimuth += dAzimuth
    this.goal.polar = clamp(this.goal.polar + dPolar, this.limits.polar)
  }

  /** factor > 1 moves away, < 1 moves closer. */
  zoom(factor: number) {
    this.ease = 0.12
    this.goal.distance = clamp(this.goal.distance * factor, this.limits.distance)
  }

  /** Flies to a view on the shortest way round. `instant` skips the flight (reduced motion). */
  fly(view: View, instant = false) {
    const turns = Math.round((this.now.azimuth - view.azimuth) / TAU)
    this.goal = { ...view, azimuth: view.azimuth + turns * TAU, polar: clamp(view.polar, this.limits.polar), distance: clamp(view.distance, this.limits.distance) }
    this.ease = 0.3
    if (instant) {
      this.now = { ...this.goal }
      for (const k of KEYS) this.speed[k] = 0
    }
  }

  /** Follows the subject up or down and leaves the visitor's own turning and zooming alone. */
  rise(y: number, instant = false) {
    if (this.goal.y === y) return
    this.goal.y = y
    this.ease = 0.3
    if (instant) {
      this.now.y = y
      this.speed.y = 0
    }
  }

  /** Advances by dt seconds. Returns false once everything has come to rest. */
  step(dt: number): boolean {
    let moving = false
    const w = 1 / this.ease
    const e = Math.exp(-w * dt)
    for (const k of KEYS) {
      const d = this.now[k] - this.goal[k]
      const c = this.speed[k] + w * d
      this.now[k] = this.goal[k] + (d + c * dt) * e
      this.speed[k] = (this.speed[k] - w * c * dt) * e
      if (Math.abs(this.now[k] - this.goal[k]) > 1e-5 || Math.abs(this.speed[k]) > 1e-4) moving = true
      else {
        this.now[k] = this.goal[k]
        this.speed[k] = 0
      }
    }
    return moving
  }

  position(out: { set(x: number, y: number, z: number): unknown }) {
    const { azimuth, polar, distance, x, y, z } = this.now
    const r = Math.cos(polar) * distance
    out.set(x + Math.sin(azimuth) * r, y + Math.sin(polar) * distance, z + Math.cos(azimuth) * r)
  }
}

/** A tall window needs more distance than a wide one to show the same subject. */
export function fitDistance(distance: number, aspect: number, reference = 1.0) {
  return aspect >= reference ? distance : distance * (reference / aspect) ** 0.9
}

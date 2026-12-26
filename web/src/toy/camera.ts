import { PerspectiveCamera, Vector3 } from 'three'

/** size: how much of the height of the picture one unit fills. x, y: where the point he is looked at sits, from the middle, in parts of the picture. */
export interface Place { size: number; x: number; y: number }
/** at: the point looked at, in Blender axes. follow: how far the camera goes along when he leaves the bath, 0 to 1. */
export interface Shot { turn: number; lift: number; at: [number, number, number]; follow?: number; wide: Place; tall: Place }
export interface Frame { turn: number; lift: number; ax: number; ay: number; az: number; size: number; x: number; y: number }
/** The part of the canvas that is covered by something else, in points from each side. */
export interface Inset { left: number; top: number; right: number; bottom: number }
export const NO_INSET: Inset = { left: 0, top: 0, right: 0, bottom: 0 }
/** Direction the lamps are set up for. The camera stays there and the table turns. */
export const HOME = 25
const FOV = 16
const RAD = Math.PI / 180
const KEYS = ['turn', 'lift', 'ax', 'ay', 'az', 'size', 'x', 'y'] as const
const mix = (a: number, b: number, t: number) => a + (b - a) * t

/** A framing for a picture of this shape. Between portrait and landscape the two are blended. */
export function frameOf(s: Shot, width: number, height: number, inset: Inset = NO_INSET): Frame {
  const w = Math.max(1, width - inset.left - inset.right)
  const h = Math.max(1, height - inset.top - inset.bottom)
  const t = Math.min(1, Math.max(0, (w / h - 0.6) / (1.35 - 0.6)))
  const size = mix(s.tall.size, s.wide.size, t)
  return {
    turn: s.turn, lift: s.lift, ax: s.at[0], ay: s.at[1], az: s.at[2], size: (size * h) / height,
    x: (mix(s.tall.x, s.wide.x, t) * w + (inset.left - inset.right) / 2) / width,
    y: (mix(s.tall.y, s.wide.y, t) * h + (inset.bottom - inset.top) / 2) / height,
  }
}
/** Between two framings. The table turns the short way. */
export function between(a: Frame, b: Frame, t: number): Frame {
  const out = { ...a }
  for (const k of KEYS) out[k] = k === 'size' ? Math.exp(mix(Math.log(a.size), Math.log(b.size), t)) : mix(a[k], b[k], t)
  return out
}
/** Critically damped: starts and stops softly, and a new goal on the way never makes a jump. */
export function spring(x: number, v: number, to: number, pace: number, dt: number): [number, number] {
  const e = Math.exp(-pace * dt)
  const d = x - to
  const c = v + pace * d
  return [to + (d + c * dt) * e, (v - pace * c * dt) * e]
}

export class Camera {
  readonly eye = new PerspectiveCamera(FOV, 1, 0.1, 60)
  readonly now: Frame = { turn: 0, lift: 8, ax: 0, ay: 0, az: 0.4, size: 0.8, x: 0, y: 0 }
  readonly goal: Frame = { ...this.now }
  /** Added to what is looked at while he is out of his bath: place and how much wider the picture is. */
  readonly lead = { x: 0, y: 0, z: 0, wide: 0 }
  private away = { x: 0, y: 0, z: 0, wide: 0 }
  private awaySpeed = { x: 0, y: 0, z: 0, wide: 0 }
  private speed: Frame = { turn: 0, lift: 0, ax: 0, ay: 0, az: 0, size: 0, x: 0, y: 0 }
  /** 1/s. Slow for the story, quick under a finger. */
  pace = 3.6
  private width = 1
  private height = 1
  private at = new Vector3()

  resize(width: number, height: number) {
    this.width = width
    this.height = height
    this.eye.aspect = width / height
    this.place()
  }
  to(f: Partial<Frame>, cut = false) {
    Object.assign(this.goal, f)
    if (!cut) return
    Object.assign(this.now, this.goal)
    for (const k of KEYS) this.speed[k] = 0
    Object.assign(this.away, this.lead)
    Object.assign(this.awaySpeed, { x: 0, y: 0, z: 0, wide: 0 })
    this.place()
  }
  /** Radians the table has to be turned by so that the camera sees him from `turn` degrees to his left, as in Blender. */
  get table() {
    return -(this.now.turn + HOME) * RAD
  }
  get focus() {
    return this.at
  }
  /** Returns true while it moves. */
  update(dt: number): boolean {
    let moving = false
    for (const k of KEYS) {
      const small = k === 'turn' || k === 'lift' ? 0.01 : 0.0001
      if (Math.abs(this.now[k] - this.goal[k]) < small && Math.abs(this.speed[k]) < small) {
        this.now[k] = this.goal[k]
        this.speed[k] = 0
        continue
      }
      moving = true
      ;[this.now[k], this.speed[k]] = spring(this.now[k], this.speed[k], this.goal[k], this.pace, dt)
    }
    for (const k of ['x', 'y', 'z', 'wide'] as const) {
      if (Math.abs(this.away[k] - this.lead[k]) < 1e-4 && Math.abs(this.awaySpeed[k]) < 1e-4) continue
      moving = true
      ;[this.away[k], this.awaySpeed[k]] = spring(this.away[k], this.awaySpeed[k], this.lead[k], k === 'z' ? 16 : 4.2, dt)
    }
    this.place()
    return moving
  }
  private place() {
    const n = this.now
    const d = (1 + this.away.wide) / (n.size * 2 * Math.tan((FOV * RAD) / 2))
    const t = this.table
    const x = n.ax + this.away.x
    const z = -(n.ay + this.away.y)
    this.at.set(x * Math.cos(t) + z * Math.sin(t), n.az + this.away.z, -x * Math.sin(t) + z * Math.cos(t))
    const a = -HOME * RAD
    const l = n.lift * RAD
    const c = this.eye
    c.position.set(this.at.x + d * Math.sin(a) * Math.cos(l), this.at.y + d * Math.sin(l), this.at.z + d * Math.cos(a) * Math.cos(l))
    c.lookAt(this.at)
    // shifting the lens keeps the verticals, turning the camera would not
    c.setViewOffset(this.width, this.height, -n.x * this.width, n.y * this.height, this.width, this.height)
    c.updateMatrixWorld()
  }
}

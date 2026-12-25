import { PerspectiveCamera, Vector3 } from 'three'
import table from '../data/shots.json'

interface Place { size: number; x: number; y: number }
interface Shot { turn: number; lift: number; at: number[]; wide: Place; tall: Place }
export type ShotId = Exclude<keyof typeof table, 'about'>
export const SHOTS = table as unknown as Record<ShotId, Shot>
/** Direction from which the lamps are set up. The camera stays there and he turns, as on a turntable. */
export const HOME_TURN = 25
const FOV = 16
const rad = Math.PI / 180

/** The part of the picture that is free for him, in pixels from each side. */
export interface Inset { left: number; top: number; right: number; bottom: number }
export const NO_INSET: Inset = { left: 0, top: 0, right: 0, bottom: 0 }

export interface Frame { turn: number; lift: number; ax: number; ay: number; az: number; size: number; x: number; y: number }
const KEYS = ['turn', 'lift', 'ax', 'ay', 'az', 'size', 'x', 'y'] as const

const mix = (a: number, b: number, t: number) => a + (b - a) * t
/** A framing for a picture of this shape. Between portrait and landscape the two tables are blended. */
export function frameOf(id: ShotId, width: number, height: number, inset: Inset = NO_INSET): Frame {
  const s = SHOTS[id]
  const w = Math.max(1, width - inset.left - inset.right)
  const h = Math.max(1, height - inset.top - inset.bottom)
  const t = Math.min(1, Math.max(0, (w / h - 0.62) / (1.35 - 0.62)))
  // a view of the whole figure is never wider than the room it has
  const size = Math.min(mix(s.tall.size, s.wide.size, t), 'whole' in s ? w / h / 1.04 : Infinity)
  const x = mix(s.tall.x, s.wide.x, t)
  const y = mix(s.tall.y, s.wide.y, t)
  return {
    turn: s.turn, lift: s.lift, ax: s.at[0], ay: s.at[1], az: s.at[2], size: (size * h) / height,
    x: (x * w + (inset.left - inset.right) / 2) / width, y: (y * h + (inset.bottom - inset.top) / 2) / height,
  }
}

/** Critically damped: starts and stops softly, and a new goal on the way never makes a jump. */
export function spring(x: number, v: number, to: number, pace: number, dt: number): [number, number] {
  const e = Math.exp(-pace * dt)
  const d = x - to
  const c = v + pace * d
  return [to + (d + c * dt) * e, (v - pace * c * dt) * e]
}

export class Rig {
  readonly camera = new PerspectiveCamera(FOV, 1, 0.1, 60)
  readonly now: Frame
  readonly goal: Frame
  private speed: Frame = { turn: 0, lift: 0, ax: 0, ay: 0, az: 0, size: 0, x: 0, y: 0 }
  /** 1/s. Slow for the story, quick under a finger. */
  pace = 3.4
  private width = 1
  private height = 1
  private at = new Vector3()

  constructor(first: ShotId) {
    this.now = frameOf(first, 1, 1)
    this.goal = { ...this.now }
  }
  resize(width: number, height: number) {
    this.width = width
    this.height = height
    this.camera.aspect = width / height
    this.place()
  }
  to(f: Partial<Frame>, cut = false) {
    Object.assign(this.goal, f)
    // the short way round
    if (f.turn !== undefined) this.now.turn = this.goal.turn + ((((this.now.turn - this.goal.turn) % 360) + 540) % 360) - 180
    if (!cut) return
    Object.assign(this.now, this.goal)
    for (const k of KEYS) this.speed[k] = 0
    this.place()
  }
  /** Degrees he has to be turned by so that the camera sees him from `turn`. */
  get turn() {
    return this.now.turn - HOME_TURN
  }
  /** Returns true while it moves. */
  update(dt: number): boolean {
    let moving = false
    for (const k of KEYS) {
      const d = Math.abs(this.now[k] - this.goal[k])
      const small = k === 'turn' || k === 'lift' ? 0.01 : 0.0001
      if (d < small && Math.abs(this.speed[k]) < small) {
        this.now[k] = this.goal[k]
        this.speed[k] = 0
        continue
      }
      moving = true
      ;[this.now[k], this.speed[k]] = spring(this.now[k], this.speed[k], this.goal[k], this.pace, dt)
    }
    this.place()
    return moving
  }
  private place() {
    const n = this.now
    const d = 1 / (n.size * 2 * Math.tan((FOV * rad) / 2))
    const t = (n.turn - HOME_TURN) * rad
    this.at.set(n.ax * Math.cos(t) + n.az * Math.sin(t), n.ay, -n.ax * Math.sin(t) + n.az * Math.cos(t))
    const az = -HOME_TURN * rad
    const l = n.lift * rad
    const c = this.camera
    c.position.set(this.at.x + d * Math.sin(az) * Math.cos(l), this.at.y + d * Math.sin(l), this.at.z + d * Math.cos(az) * Math.cos(l))
    c.lookAt(this.at)
    // shifting the lens keeps the verticals, turning the camera would not
    c.setViewOffset(this.width, this.height, -n.x * this.width, n.y * this.height, this.width, this.height)
    c.updateMatrixWorld()
  }
}

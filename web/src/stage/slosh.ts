import form from '../data/broth.json'

/**
 * The broth: six damped standing waves in the ring between body and bowl, a level that keeps the volume, and the things that float on it.
 * The same solver, step by step, as scripts/build/slosh.py, which moves the broth in the Blender master. tests/slosh.test.ts holds the two together.
 * Azimuth q: 0 is the front, +90 degrees his left. Heights in toy heights (1 = 18.1 cm). Axes of the bowl: x to his left, y to the back, z up.
 */
const G = 54.2
const HZ = [2.3, 3.26, 3.98, 4.6, 5.2, 5.8]
const ZETA = [0.06, 0.08, 0.1, 0.12, 0.14, 0.16]
const PUSH = 0.85
const LIMIT = 0.036
/** Height left under the rim at rest, edge of the broth included. */
const ROOM = 0.036
const E2 = 0.0098
/** Radians a second at most, for a piece that is caught. */
const SLIDE = 1.6
/** It starts to slide when so little room is left. */
const NEAR = 0.002
/** Leaning, he hangs over the water: so much of the way he leans is added at the top of a piece. */
const LEAN = 0.2
export const STEP = 1 / 120
export const FORM = form
const { R, WALL, LEVEL_Z, LEVEL_H, BODY, CURVE, BULGE, BELLY } = form

export function levelAt(travel: number) {
  if (travel <= LEVEL_Z[0]) return LEVEL_H[0]
  for (let i = 1; i < LEVEL_Z.length; i++)
    if (travel <= LEVEL_Z[i]) return LEVEL_H[i - 1] + ((LEVEL_H[i] - LEVEL_H[i - 1]) * (travel - LEVEL_Z[i - 1])) / (LEVEL_Z[i] - LEVEL_Z[i - 1])
  return LEVEL_H[LEVEL_H.length - 1]
}
/** Inner radius of the bowl, z above the surface at rest. */
export const wallAt = (z: number) => R + (WALL + (CURVE[0] + CURVE[1] * z) * z) * z
/** From the middle of the bowl to his skin at the surface, in the direction u. His outline is an ellipse around (x, y). */
export function skinAt(ux: number, uy: number, x: number, y: number, turn: number, wide: number) {
  const c = Math.cos(turn)
  const s = Math.sin(turn)
  const a = BODY[0] * wide
  const b = BODY[1] * wide
  const p = (ux * c + uy * s) / a
  const q = (uy * c - ux * s) / b
  const m = (x * c + y * s) / a
  const n = (y * c - x * s) / b
  const k = p * p + q * q
  const h = p * m + q * n
  return (h + Math.sqrt(Math.max(0, h * h - k * (m * m + n * n - 1)))) / k
}
export interface Float { q: number; r: number; /** Room it needs on both sides. */ size: number; /** How deep it hangs in the broth. */ low: number; x: number; y: number; vx: number; vy: number; z: number; vz: number; tx: number; ty: number }
/** What moves the broth: acceleration of the bowl minus gravity, middle of the body at the surface, his turn, how far he is lifted. */
export interface Drive { ax: number; ay: number; az: number; x: number; y: number; turn: number; travel: number; /** Known already from the clip. */ level?: number; /** His outline at the surface against the resting one. */ wide?: number }
export const STILL: Drive = { ax: 0, ay: 0, az: G, x: 0, y: 0, turn: 0, travel: 0 }
export const GRAVITY = G

export class Broth {
  /** Even places: cosine part of a wave, odd places: sine part. */
  readonly a = new Float64Array(12)
  private v = new Float64Array(12)
  level = 0
  floats: Float[]
  private seen: [number, number, number, number] | null = null

  constructor(floats: number[][] = []) {
    this.floats = floats.map(([deg, r, size, low]) => ({ q: (deg * Math.PI) / 180, r, size, low, x: 0, y: 0, vx: 0, vy: 0, z: 0, vz: 0, tx: 0, ty: 0 }))
  }
  /** Something raises (h > 0) or draws down the surface at an azimuth: a finger, a drop. */
  push(q: number, h: number, spread = 0.35) {
    for (let m = 1; m < 7; m++) {
      const k = ((h * 2 * spread) / Math.sqrt(Math.PI)) * Math.exp(-((m * spread) ** 2) / 4) * 0.5
      this.a[2 * m - 2] += k * Math.cos(m * q)
      this.a[2 * m - 1] += k * Math.sin(m * q)
    }
  }
  /** Forgets where the body was, so that a jump in time is not felt as a blow. */
  forget() {
    this.seen = null
  }
  still() {
    this.a.fill(0)
    this.v.fill(0)
    this.seen = null
    for (const f of this.floats) f.x = f.y = f.vx = f.vy = f.vz = f.tx = f.ty = f.z = 0
  }
  step(d: Drive, dt = STEP) {
    const { a, v } = this
    const now: [number, number, number, number] = [d.x, d.y, -E2 * Math.cos(2 * d.turn), -E2 * Math.sin(2 * d.turn)]
    this.level = d.level ?? levelAt(d.travel)
    if (this.seen) {
      a[0] -= PUSH * (now[1] - this.seen[1])
      a[1] += PUSH * (now[0] - this.seen[0])
      a[2] += PUSH * (now[2] - this.seen[2])
      a[3] += PUSH * (now[3] - this.seen[3])
    }
    this.seen = now
    const n = Math.max(0.3 * G, Math.min(2 * G, d.az))
    const goal = [(R * d.ay) / n, (-R * d.ax) / n]
    for (let i = 0; i < 12; i++) {
      const m = i >> 1
      const w = 2 * Math.PI * HZ[m]
      v[i] += -w * w * (n / G) * (a[i] - (m === 0 ? goal[i] : 0)) * dt
      v[i] *= Math.exp(-2 * ZETA[m] * w * dt)
      a[i] += v[i] * dt
    }
    let size = 0
    for (let m = 0; m < 6; m++) size += Math.hypot(a[2 * m], a[2 * m + 1])
    const most = Math.max(0.002, Math.min(LIMIT, ROOM - this.level))
    if (size > most)
      for (let i = 0; i < 12; i++) {
        a[i] *= most / size
        v[i] *= most / size
      }
    for (const f of this.floats) this.drift(f, d, n, dt)
  }
  private drift(f: Float, d: Drive, n: number, dt: number) {
    const hx = f.r * Math.sin(f.q)
    const hy = -f.r * Math.cos(f.q)
    const s = this.at(hx + f.x, hy + f.y)
    let w = 2 * Math.PI * 0.45
    const k = Math.exp(-2.4 * dt)
    f.vx = (f.vx + (-0.3 * G * (s.sx + d.ax / n) - w * w * f.x) * dt) * k
    f.vy = (f.vy + (-0.3 * G * (s.sy + d.ay / n) - w * w * f.y) * dt) * k
    f.x += f.vx * dt
    f.y += f.vy * dt
    let x = hx + f.x
    let y = hy + f.y
    const r = Math.hypot(x, y)
    const lo = skinAt(x / r, y / r, d.x, d.y, d.turn, d.wide ?? 1) + (LEAN * Math.max(0, x * d.x + y * d.y)) / r + f.size + BULGE + BELLY * (f.z - this.level)
    const hi = wallAt(f.z - f.low) - f.size - 0.001
    const r2 = lo < hi ? Math.max(lo, Math.min(hi, r)) : hi + (lo - hi) / 4
    if (r2 !== r) {
      x *= r2 / r
      y *= r2 / r
      f.x = x - hx
      f.y = y - hy
      const u = (f.vx * x + f.vy * y) / (r2 * r2)
      f.vx -= u * x
      f.vy -= u * y
    }
    // caught between him and the bowl: it slides to the side where there is more room, and is pushed under
    if (lo + NEAR > hi) {
      x = hx + f.x
      y = hy + f.y
      const l = Math.hypot(x, y)
      const ux = x / l
      const uy = y / l
      const c = Math.cos(0.15)
      const t = Math.sin(0.15)
      const g = (skinAt(ux * c - uy * t, ux * t + uy * c, d.x, d.y, d.turn, d.wide ?? 1) - skinAt(ux * c + uy * t, uy * c - ux * t, d.x, d.y, d.turn, d.wide ?? 1)) / 0.3
      const q = -Math.max(-SLIDE, Math.min(SLIDE, 60 * g)) * Math.min(1, (lo + NEAR - hi) / 0.002) * dt
      f.x -= y * q
      f.y += x * q
    }
    w = 2 * Math.PI * 2.6
    f.vz = (f.vz + w * w * (s.h + this.level - 2 * Math.max(0, lo - hi) - f.z) * dt) * Math.exp(-2 * 0.45 * w * dt)
    f.z += f.vz * dt
    const lag = 1 - Math.exp(-dt / 0.09)
    f.tx += (s.sx - f.tx) * lag
    f.ty += (s.sy - f.ty) * lag
  }
  /** Height of the waves and their slope at a place of the bowl. */
  at(x: number, y: number) {
    const { a } = this
    const r = Math.max(Math.hypot(x, y), 1e-6)
    const q = Math.atan2(x, -y)
    let h = (a[0] * -y) / R + (a[1] * x) / R
    let dq = 0
    for (let m = 2; m < 7; m++) {
      const c = Math.cos(m * q)
      const n = Math.sin(m * q)
      h += a[2 * m - 2] * c + a[2 * m - 1] * n
      dq += m * (a[2 * m - 1] * c - a[2 * m - 2] * n)
    }
    return { h, sx: a[1] / R + (dq * -y) / (r * r), sy: -a[0] / R + (dq * x) / (r * r) }
  }
}

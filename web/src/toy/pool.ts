import { DataTexture, FloatType, HalfFloatType, DataUtils, LinearFilter, RGBAFormat } from 'three'

/**
 * The broth: a height for every place of a square net over the bowl, moved by the wave equation. The wall and his body throw the waves back.
 * Bowl space as in Blender: x to his left, y away from the viewer, z up. 1 is 18.1 cm.
 */
export const LEVEL = 0.28
export const EDGE = 0.354
const N = 56
const SIDE = 0.76
const CELL = SIDE / N
const SPEED = 0.82
const STEP = 1 / 120

export class Pool {
  readonly size = N
  readonly side = SIDE
  readonly map: DataTexture
  private h = new Float32Array(N * N)
  private v = new Float32Array(N * N)
  private solid = new Uint8Array(N * N)
  private out: Uint16Array
  private left = 0
  private body = { x: 0, y: 0, r: 0, in: false }
  /** How much it still moves. Below a thousandth it is at rest and costs nothing. */
  stir = 0

  constructor(half = true) {
    this.out = new Uint16Array(N * N * 4)
    this.map = new DataTexture(half ? this.out : new Float32Array(N * N * 4), N, N, RGBAFormat, half ? HalfFloatType : FloatType)
    this.map.magFilter = this.map.minFilter = LinearFilter
    this.mask()
    this.write()
  }
  private mask() {
    const { x, y, r } = this.body
    for (let j = 0; j < N; j++)
      for (let i = 0; i < N; i++) {
        const px = (i + 0.5) * CELL - SIDE / 2
        const py = (j + 0.5) * CELL - SIDE / 2
        this.solid[j * N + i] = Math.hypot(px, py) > EDGE || (r > 0 && Math.hypot(px - x, py - y) < r) ? 1 : 0
      }
  }
  /** He stands here now. What he pushes aside becomes a wave in front of him. */
  stand(x: number, y: number, r: number, dt: number) {
    const b = this.body
    const dx = x - b.x
    const dy = y - b.y
    const dr = r - b.r
    if (Math.abs(dx) + Math.abs(dy) + Math.abs(dr) < 4e-5) return
    const jump = Math.hypot(dx, dy) > 0.1 || Math.abs(dr) > 0.12 || dt <= 0
    if (!jump)
      for (let j = 0; j < N; j++)
        for (let i = 0; i < N; i++) {
          const px = (i + 0.5) * CELL - SIDE / 2 - x
          const py = (j + 0.5) * CELL - SIDE / 2 - y
          const d = Math.hypot(px, py)
          if (d < r || d > r + 0.05 || Math.hypot(px + x, py + y) > EDGE) continue
          this.h[j * N + i] += (1 - (d - r) / 0.05) * ((px * dx + py * dy) / Math.max(d, 1e-4) + dr) * 0.55
        }
    this.body = { x, y, r, in: r > 0 }
    this.mask()
    this.stir = Math.max(this.stir, 0.01)
  }
  /** Something falls in: a hollow with a rim round it, so that no broth is made or lost. */
  drop(x: number, y: number, power: number, wide = 0.045) {
    for (let j = 0; j < N; j++)
      for (let i = 0; i < N; i++) {
        if (this.solid[j * N + i]) continue
        const px = (i + 0.5) * CELL - SIDE / 2 - x
        const py = (j + 0.5) * CELL - SIDE / 2 - y
        const q = (px * px + py * py) / (wide * wide)
        if (q < 9) this.h[j * N + i] -= power * 0.03 * (1 - q) * Math.exp(-q)
      }
    this.stir = Math.max(this.stir, 0.02 * power)
  }
  /** The bowl was knocked: everything runs to one side. */
  tilt(x: number, y: number) {
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) if (!this.solid[j * N + i]) this.v[j * N + i] += (((i + 0.5) / N - 0.5) * x + ((j + 0.5) / N - 0.5) * y) * 2
    this.stir = Math.max(this.stir, 0.02)
  }
  still() {
    this.h.fill(0)
    this.v.fill(0)
    this.stir = 0
    this.write()
  }
  step(dt: number) {
    if (this.stir < 2e-4) return
    this.left = Math.min(this.left + dt, 0.1)
    let moved = false
    const { h, v, solid } = this
    const k = ((SPEED * SPEED) / (CELL * CELL)) * STEP
    const calm = Math.exp(-1.9 * STEP)
    while (this.left >= STEP) {
      this.left -= STEP
      moved = true
      for (let j = 1; j < N - 1; j++)
        for (let i = 1; i < N - 1; i++) {
          const c = j * N + i
          if (solid[c]) continue
          const m = h[c]
          const l = (solid[c - 1] ? 0 : h[c - 1] - m) + (solid[c + 1] ? 0 : h[c + 1] - m) + (solid[c - N] ? 0 : h[c - N] - m) + (solid[c + N] ? 0 : h[c + N] - m)
          v[c] = (v[c] + l * k - m * 9 * STEP) * calm
        }
      let sum = 0
      let n = 0
      for (let c = 0; c < h.length; c++)
        if (!solid[c]) {
          h[c] = Math.max(-0.03, Math.min(0.03, h[c] + v[c] * STEP))
          sum += h[c]
          n++
        }
      const mean = sum / n
      for (let c = 0; c < h.length; c++) h[c] = solid[c] ? 0 : h[c] - mean
    }
    if (moved) {
      let most = 0
      for (let c = 0; c < h.length; c++) most = Math.max(most, Math.abs(h[c]), Math.abs(v[c]) * 0.05)
      this.stir = most
      if (most < 2e-4) this.still()
      else this.write()
    }
  }
  /** Height and slope of the broth at a place. */
  at(x: number, y: number) {
    const i = Math.min(N - 2, Math.max(1, Math.round((x + SIDE / 2) / CELL - 0.5)))
    const j = Math.min(N - 2, Math.max(1, Math.round((y + SIDE / 2) / CELL - 0.5)))
    const c = j * N + i
    return { h: this.h[c], sx: (this.h[c + 1] - this.h[c - 1]) / (2 * CELL), sy: (this.h[c + N] - this.h[c - N]) / (2 * CELL) }
  }
  private write() {
    const { h, solid, out } = this
    const near = (c: number, d: number) => (c + d < 0 || c + d >= h.length || solid[c + d] ? h[c] : h[c + d])
    const plain = this.map.image.data as unknown as Float32Array | Uint16Array
    const half = plain === out
    const put = (i: number, x: number) => { plain[i] = half ? DataUtils.toHalfFloat(x) : x }
    for (let j = 0; j < N; j++)
      for (let i = 0; i < N; i++) {
        const c = j * N + i
        // behind his skin and in the clay the net carries on what is beside it, so nothing shows at the edge
        const v = solid[c] ? (h[Math.max(0, c - 1)] + h[Math.min(h.length - 1, c + 1)] + h[Math.max(0, c - N)] + h[Math.min(h.length - 1, c + N)]) / 2 : h[c]
        put(c * 4, v)
        put(c * 4 + 1, (near(c, 1) - near(c, -1)) / (2 * CELL))
        put(c * 4 + 2, (near(c, N) - near(c, -N)) / (2 * CELL))
        put(c * 4 + 3, 1)
      }
    this.map.needsUpdate = true
  }
}

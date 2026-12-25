/**
 * Weights of the clips. Exactly one clip is wanted at any time; the others give way, and the sum is always 1, so an interrupted
 * movement goes over into the next one without a jump and without the rest pose shining through.
 */
export class Weights<K extends string> {
  private w = new Map<K, number>()
  private wanted: K
  private rate = 0
  constructor(first: K) {
    this.wanted = first
    this.w.set(first, 1)
  }
  want(k: K, seconds: number) {
    this.wanted = k
    if (!this.w.has(k)) this.w.set(k, 0)
    this.rate = seconds > 0 ? 1 / seconds : Infinity
  }
  /** Returns true while more than one clip counts. */
  step(dt: number): boolean {
    const now = this.w.get(this.wanted)!
    if (now === 1) return false
    const next = Math.min(1, this.rate === Infinity ? 1 : now + dt * this.rate)
    const rest = 1 - now
    for (const [k, v] of this.w) if (k !== this.wanted) this.w.set(k, rest > 0 ? (v / rest) * (1 - next) : 0)
    this.w.set(this.wanted, next)
    if (next === 1) for (const k of [...this.w.keys()]) if (k !== this.wanted) this.w.delete(k)
    return next < 1
  }
  of(k: K) {
    return this.w.get(k) ?? 0
  }
  get sum() {
    return [...this.w.values()].reduce((a, b) => a + b, 0)
  }
  get active() {
    return [...this.w.keys()]
  }
}
/** Transition weight with soft ends. The two curves of a crossfade still add up to 1. */
export const soft = (x: number) => x * x * (3 - 2 * x)

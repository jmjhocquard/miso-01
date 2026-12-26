import index from '../data/moves.json'
import { read } from './load'

/** Something that happens at a frame of a move: a splash, a puff of steam, a drop. */
export interface Happening { f: number; kind: string; power?: number; at?: number[]; src?: string; high?: number; side?: string }
/** Where he is when a move begins or ends: in his bath, beside it, or asleep on its rim. */
export type Spot = 'bath' | 'table' | 'bed'
export interface Move { name: string; n: number; cat: string; line: string; start: Spot; end: Spot; loop: boolean; events: Happening[] }

export const FPS = 24
export const BONES = index.bones
export const MOVES = index.clips as Move[]
const byName = new Map(MOVES.map((m) => [m.name, m]))
export const moveOf = (name: string): Move => {
  const m = byName.get(name)
  if (!m) throw new Error(`No move ${name}`)
  return m
}
/** Numbers of one joint in one frame: place, turn, size. */
export const WIDTH = 10
const AT = [0, 3, 7]
const LONG = [3, 4, 3]
const STEP = [2e-5, 1 / 16384, 1 / 8192]

interface Head { n: number; still: number[][]; move: number[][] }
/** Every frame of a move, joint after joint. */
export class Frames {
  constructor(readonly count: number, readonly data: Float32Array) {}
  /** The pose at a moment, between two frames if need be. */
  pose(seconds: number, out: Float32Array) {
    const t = Math.min(this.count - 1, Math.max(0, seconds * FPS))
    const i = Math.min(this.count - 2, Math.floor(t))
    blend(this.data, i * out.length, this.data, (i + 1) * out.length, t - i, out)
  }
}
/** Mixes two poses. Turns take the short way. */
export function blend(a: Float32Array, i: number, b: Float32Array, j: number, w: number, out: Float32Array) {
  const u = 1 - w
  for (let k = 0; k < out.length; k += WIDTH) {
    const p = i + k
    const q = j + k
    for (const c of [0, 1, 2, 7, 8, 9]) out[k + c] = a[p + c] * u + b[q + c] * w
    const s = a[p + 3] * b[q + 3] + a[p + 4] * b[q + 4] + a[p + 5] * b[q + 5] + a[p + 6] * b[q + 6] < 0 ? -w : w
    const x = a[p + 3] * u + b[q + 3] * s
    const y = a[p + 4] * u + b[q + 4] * s
    const z = a[p + 5] * u + b[q + 5] * s
    const r = a[p + 6] * u + b[q + 6] * s
    const l = 1 / Math.sqrt(x * x + y * y + z * z + r * r)
    out[k + 3] = x * l
    out[k + 4] = y * l
    out[k + 5] = z * l
    out[k + 6] = r * l
  }
}
/** The reverse of squeeze() in scripts/build/pack.mjs. */
export async function unpack(file: ArrayBuffer): Promise<Frames> {
  const flat = new Blob([file]).stream().pipeThrough(new DecompressionStream('deflate-raw'))
  const all = new Uint8Array(await new Response(flat).arrayBuffer())
  const size = new DataView(all.buffer).getUint32(0, true)
  const head = JSON.parse(new TextDecoder().decode(all.subarray(4, 4 + size))) as Head
  const body = all.subarray(4 + size)
  const half = body.length / 2
  const count = head.n + 1
  const row = BONES.length * WIDTH
  const data = new Float32Array(count * row)
  for (const [b, k, ...v] of head.still) for (let f = 0; f < count; f++) data.set(v, f * row + b * WIDTH + AT[k])
  let at = 0
  for (const [b, k, ...first] of head.move)
    for (let i = 0; i < LONG[k]; i++) {
      let v = first[i]
      for (let f = 0; f < count; f++, at++) {
        v += ((body[at] | (body[half + at] << 8)) << 16) >> 16
        data[f * row + b * WIDTH + AT[k] + i] = v * STEP[k]
      }
    }
  return new Frames(count, data)
}
/** Fetches moves when they are asked for and forgets the ones not used for longest. */
export class Shelf {
  private kept = new Map<string, Promise<Frames>>()
  constructor(private base: string, private signal?: AbortSignal, private room = 24) {}
  get(name: string): Promise<Frames> {
    moveOf(name)
    let p = this.kept.get(name)
    if (p) this.kept.delete(name)
    else {
      p = read(`${this.base}moves/${name}.bin`, this.signal).then((b) => unpack(b.buffer))
      p.catch(() => this.kept.delete(name))
    }
    this.kept.set(name, p)
    if (this.kept.size > this.room) this.kept.delete(this.kept.keys().next().value!)
    return p
  }
}

import { readFileSync } from 'node:fs'
import { Matrix4, Quaternion, Vector3 } from 'three'
import golden from './poses.golden.json'
import { BONES, unpack, WIDTH, type Frames } from '../src/toy/moves'

export const file = (path: string) => readFileSync(new URL(`../${path}`, import.meta.url))
const kept = new Map<string, Promise<Frames>>()
/** The files that the page fetches, from the disk. */
export const get = (name: string): Promise<Frames> => {
  let p = kept.get(name)
  if (!p) {
    const b = file(`public/toy/moves/${name}.bin`)
    p = unpack(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer)
    kept.set(name, p)
  }
  return p
}
const parents = golden.parents
/** Where every joint is, from the numbers of one frame. */
export function places(data: Float32Array, row = 0): Vector3[] {
  const M: Matrix4[] = []
  for (let j = 0; j < BONES.length; j++) {
    const o = row + j * WIDTH
    const m = new Matrix4().compose(new Vector3(data[o], data[o + 1], data[o + 2]), new Quaternion(data[o + 3], data[o + 4], data[o + 5], data[o + 6]), new Vector3(data[o + 7], data[o + 8], data[o + 9]))
    M.push(parents[j] < 0 ? m : m.premultiply(M[parents[j]]))
  }
  return M.map((m) => new Vector3().setFromMatrixPosition(m))
}

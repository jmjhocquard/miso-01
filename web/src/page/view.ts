import type { Frame, Shot } from '../toy/camera'
import { BONES, FPS, WIDTH, type Frames } from '../toy/moves'
/** Where he can be looked at from in the Studio. follow 1: a close look, the camera goes where he goes. Otherwise fit() finds the place. */
export interface View { id: string; name: string; shot: Shot }
const shot = (turn: number, lift: number, at: [number, number, number], wide: number, tall = wide * 0.82, follow = 0): Shot => ({ turn, lift, at, follow, wide: { size: wide, x: 0, y: 0 }, tall: { size: tall, x: 0, y: 0 } })
export const VIEWS: View[] = [
  { id: 'front', name: 'Front', shot: shot(14, 9, [0.02, 0, 0.42], 0.77, 0.7) },
  { id: 'side', name: 'Side', shot: shot(82, 8, [0.02, 0, 0.42], 0.77, 0.7) },
  { id: 'back', name: 'Back', shot: shot(196, 11, [0.02, 0, 0.42], 0.77, 0.7) },
  { id: 'above', name: 'Above', shot: shot(8, 56, [0.02, -0.02, 0.34], 0.95, 0.8) },
  { id: 'face', name: 'Face', shot: shot(6, 5, [0.02, -0.1, 0.47], 1.42, 1.15, 1) },
  { id: 'spoon', name: 'Ladle', shot: shot(28, 22, [0.2, -0.04, 0.66], 1.7, 1.35, 1) },
]
/** Room that he and his bowl take, as discs: how high over the joint, how wide. Holds for every move. */
const HIM = [[0, 0.2], [0.4, 0.5], [0.94, 0.12]]
const BOWL = [[0, 0.22], [0.32, 0.37]]
/** So much farther away at most, to have the bowl in the picture too. */
const MOST = 1.8
const ROW = BONES.length * WIDTH
const RAD = Math.PI / 180
interface Box { l: number; r: number; b: number; t: number }
/** Moves c as little as possible so that a to b lies within half on both sides of it. What is too long gets its middle there. */
const hold = (c: number, a: number, b: number, half: number) => (b - a > 2 * half ? (a + b) / 2 : Math.min(a + half, Math.max(b - half, c)))
/**
 * Where to look and from how far, so that he stays whole in the free part of the picture while he moves about, and his bowl with him as far as possible.
 * f: the framing for him in his bath. wide, high: size of the free part at that framing. near: how much closer somebody wants to be.
 */
export function fit(f: Frame, wide: number, high: number, near: number, run: Frames, seconds: number): Pick<Frame, 'ax' | 'ay' | 'az' | 'size'> {
  const [ct, st, cl, sl] = [Math.cos(f.turn * RAD), Math.sin(f.turn * RAD), Math.cos(f.lift * RAD), Math.sin(f.lift * RAD)]
  const across = (x: number, y: number) => x * ct + y * st
  const up = (x: number, y: number, z: number) => z * cl + (y * ct - x * st) * sl
  const room = (bone: string, discs: number[][], from: number, to: number, o: Box = { l: Infinity, r: -Infinity, b: Infinity, t: -Infinity }) => {
    for (let k = Math.max(0, from) * ROW + BONES.indexOf(bone) * WIDTH, i = Math.max(0, from); i <= Math.min(run.count - 1, to); i++, k += ROW) {
      const u = across(run.data[k], run.data[k + 1])
      const v = up(run.data[k], run.data[k + 1], run.data[k + 2])
      for (const [z, r] of discs) {
        o.l = Math.min(o.l, u - r)
        o.r = Math.max(o.r, u + r)
        o.b = Math.min(o.b, v + z * cl - r * sl)
        o.t = Math.max(o.t, v + z * cl + r * sl)
      }
    }
    return o
  }
  const i = Math.floor(seconds * FPS)
  const all = room('bowl', BOWL, 0, run.count, room('miso', HIM, 0, run.count))
  const back = Math.min(MOST, Math.max(1, (all.r - all.l) / wide, (all.t - all.b) / high))
  const [w, h] = [(wide * back) / near / 2, (high * back) / near / 2]
  const u = across(f.ax, f.ay)
  const v = up(f.ax, f.ay, f.az)
  // both in the middle as soon as he goes farther than the usual picture reaches
  const over = Math.min(1, Math.max(0, u - wide / 2 - all.l, all.r - u - wide / 2) * 4)
  let x = u + ((all.l + all.r) / 2 - u) * over
  let y = hold(v, all.b, all.t, h)
  // the whole way may be too long for the picture: then what comes next counts, and most of all where he is
  for (const b of [room('miso', HIM, i, i + FPS), room('miso', HIM, i, i + 1)]) [x, y] = [hold(x, b.l, b.r, w), hold(y, b.b, b.t, h)]
  return { ax: f.ax + (x - u) * ct + (y - v) * st * -sl, ay: f.ay + (x - u) * st + (y - v) * ct * sl, az: f.az + (y - v) * cl, size: (f.size / back) * near }
}
export const FLOORS = [
  { id: 'honey', name: 'Honey', hex: '#e9b044' }, { id: 'paper', name: 'Paper', hex: '#f3e6cc' }, { id: 'celadon', name: 'Celadon', hex: '#b9cfaf' }, { id: 'sky', name: 'Sky', hex: '#a9c5dc' },
  { id: 'indigo', name: 'Indigo', hex: '#1d3767' }, { id: 'pine', name: 'Pine', hex: '#2f5a3e' }, { id: 'lacquer', name: 'Lacquer', hex: '#c93d25' }, { id: 'soot', name: 'Soot', hex: '#2a1710' },
]
export const LIGHTS = [
  { id: 'studio', name: 'Studio', art: '<circle cx="24" cy="24" r="8"/><path d="M24 6v5M24 37v5M6 24h5M37 24h5M11.300 11.300l3.500 3.500M33.200 33.200l3.500 3.500M11.300 36.700l3.500-3.500M33.200 14.800l3.500-3.500"/>' },
  { id: 'morning', name: 'Morning', art: '<rect x="9" y="8" width="30" height="32" rx="2"/><path d="M24 8v32M9 24h30"/>' },
  { id: 'night', name: 'Night', art: '<path d="M38 28A15 15 0 1 1 20 10a12 12 0 0 0 18 18Z"/>' },
  { id: 'paper', name: 'Paper lamp', art: '<path d="M24 5v5"/><ellipse cx="24" cy="25" rx="15" ry="14"/><path d="M10 20h28M9 26h30M11.500 32h25M20 42h8"/>' },
] as const
/** What floats in his broth. */
export const TOPPINGS = [
  { id: 'all', name: 'All', shows: ['tofu', 'leek', 'wakame'] }, { id: 'tofu', name: 'Tofu', shows: ['tofu'] }, { id: 'leek', name: 'Leek', shows: ['leek'] }, { id: 'wakame', name: 'Wakame', shows: ['wakame'] }, { id: 'plain', name: 'Plain', shows: [] as string[] },
]

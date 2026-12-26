import type { Shot } from '../toy/camera'
import type { LightId } from '../toy/room'

/** A live part of the page: how he is seen there, in what light, and what he does. `size` is how much of the height of the free place in the layout one unit (18 cm) fills. */
export interface Act {
  view: { turn: number; lift: number; at: [number, number, number]; size: number; follow?: number; /** In a narrow place, where the whole of him would not fit otherwise. */ tall?: { at: [number, number, number]; size: number }; /** Narrower still: a phone held upright. */ slim?: { at: [number, number, number]; size: number } }
  ground: string
  ink: string
  light: LightId
  bowl?: string
  broth?: string
  /** What he does when the reader arrives, and now and then while the reader stays. */
  enter?: string
  /** What he goes on with after that, if not with resting. */
  then?: string
  whims?: string[]
  spot: 'bath' | 'table' | 'bed'
  /** Pose of the still picture that is shown when nothing can move. */
  still: [string, number]
}
export const ACTS = {
  top: { view: { turn: 13, lift: 9, at: [0.03, 0, 0.375], size: 1.06 }, ground: '#e9b044', ink: '#2a1710', light: 'studio', bowl: 'ripple', broth: 'shinshu', enter: 'Greet', whims: ['LookAround', 'Poke', 'Happy', 'Itch', 'SettleIn'], spot: 'bath', still: ['Soak', 0] },
  who: { view: { turn: 16, lift: 7, at: [0, 0, 0.42], size: 1.02, slim: { at: [0.36, 0, 0.42], size: 0.82 } }, ground: '#f3e6cc', ink: '#2a1710', light: 'studio', bowl: 'ripple', broth: 'shinshu', whims: ['OneLeg', 'Hop'], spot: 'table', still: ['Stand', 0] },
  moods: { view: { turn: 10, lift: 9, at: [0.02, 0, 0.42], size: 0.92 }, ground: '#b9cfaf', ink: '#1d2f20', light: 'paper', bowl: 'ripple', broth: 'shinshu', enter: 'Happy', spot: 'bath', still: ['Happy', 74] },
  shelf: { view: { turn: 34, lift: 6, at: [0.05, 0, 0.5], size: 0.78 }, ground: '#1d2b4f', ink: '#fbf5e6', light: 'night', bowl: 'barrel', broth: 'aka', enter: 'FallAsleep', then: 'Sleep', spot: 'bed', still: ['Sleep', 60] },
  barrel: { view: { turn: -24, lift: 30, at: [0, 0, 0.36], size: 1.0 }, ground: '#14203d', ink: '#fbf5e6', light: 'night', bowl: 'barrel', broth: 'aka', enter: 'SleepTalk', then: 'Sleep', spot: 'bed', still: ['Sleep', 20] },
  bean: { view: { turn: 20, lift: 12, at: [0.2, -0.06, 0.6], size: 1.5, tall: { at: [0.06, 0, 0.5], size: 1.1 } }, ground: '#0f1a33', ink: '#fbf5e6', light: 'night', bowl: 'barrel', broth: 'aka', enter: 'PickBean', spot: 'bath', still: ['PickBean', 75] },
  soup: { view: { turn: 6, lift: 40, at: [0.02, -0.02, 0.36], size: 0.98 }, ground: '#e9b044', ink: '#2a1710', light: 'studio', bowl: 'ripple', broth: 'shinshu', spot: 'bath', still: ['Splash', 30] },
  bowls: { view: { turn: 14, lift: 8, at: [0.02, 0, 0.45], size: 0.87, slim: { at: [0.02, 0, 0.47], size: 0.84 } }, ground: '#e9b044', ink: '#2a1710', light: 'studio', bowl: 'ripple', broth: 'shinshu', whims: ['LookAround', 'SettleIn'], spot: 'bath', still: ['Soak', 0] },
  yours: { view: { turn: 12, lift: 8, at: [0.02, 0, 0.5], size: 0.88 }, ground: '#2f5a3e', ink: '#fbf5e6', light: 'studio', bowl: 'ripple', broth: 'shinshu', enter: 'ComeHere', whims: ['Point', 'ThumbUp'], spot: 'bath', still: ['ComeHere', 50] },
  end: { view: { turn: 12, lift: 6, at: [0.03, 0, 0.42], size: 1.06 }, ground: '#1d3767', ink: '#fbf5e6', light: 'studio', bowl: 'kabocha', broth: 'aka', enter: 'Goodbye', whims: ['Drowsy', 'Relax'], spot: 'bath', still: ['Goodbye', 60] },
} satisfies Record<string, Act>
export type ActId = keyof typeof ACTS
export const actOf = (id: string): Act => ACTS[id as ActId]
/** Size of a unit in the still pictures, in parts of their height. */
export const STILL = 0.66
export const shotOf = (a: Act, size = a.view.size): Shot => ({ turn: a.view.turn, lift: a.view.lift, at: a.view.at, follow: a.view.follow, wide: { size, x: 0, y: 0 }, tall: { size, x: 0, y: 0 } })

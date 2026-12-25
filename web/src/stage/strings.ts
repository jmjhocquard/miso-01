import { Quaternion, Vector3, type Bone } from 'three'

/**
 * The strings of the pose lab. Each one is a control of the Blender rig, moved through a few values there; what the skeleton did was written
 * down by scripts/build/strings.py. Played back here, one after the other, as rigid motions in the space of the parent bone. The same mixing is
 * tested against the bowl and the body in scripts/tests/strings_check.py.
 */
export interface StringData {
  id: string
  joint: JointId
  name: string
  unit: 'deg' | 'cm' | '%'
  lo: number
  hi: number
  home: number
  at: number[]
  bones: string[]
  /** For each value and bone: shift, turn and, where he is squashed, scale. */
  way: number[][][]
}
export interface Sheet { bones: string[]; rest: Record<string, number[]>; strings: StringData[] }
export type JointId = 'bowl' | 'body' | 'stalk' | 'ladle' | 'hand_L' | 'hand_R' | 'eyes' | 'mouth'
export type Values = Record<string, number>

/** A hand in the air goes with him, a hand on the rim stays there. */
const LOOSE = 0.7
/** Between him and the rim there is room for so much, all movements of the body taken together. */
export const ROOM = 1.1
const ARM = /^DEF_(clav|delt|upper|elbow|fore|hand|twist|wrist|f\d[ab])_[LR]$/
const NONE = [0, 0, 0, 0, 0, 0, 1]
const ease = (x: number) => { const u = Math.min(1, Math.max(0, x)); return u * u * (3 - 2 * u) }

/** The movements of the body share the room: whoever goes further takes it from the others. Returns what has to change. */
export function share(sheet: StringData[], now: Values, moved: string, value: number): Values {
  const all = sheet.filter((q) => q.joint === 'body')
  if (!all.some((q) => q.id === moved)) return { [moved]: value }
  const part = (q: StringData, v: number) => Math.abs(v / (v > 0 ? q.hi : q.lo))
  const own = part(all.find((q) => q.id === moved)!, value)
  const rest = all.filter((q) => q.id !== moved)
  const far = rest.reduce((a, q) => a + part(q, now[q.id]), 0)
  const k = far > 0 ? Math.min(1, Math.max(0, ROOM - own) / far) : 1
  return { [moved]: value, ...(k < 1 ? Object.fromEntries(rest.map((q) => [q.id, now[q.id] * k])) : {}) }
}

export class Puppet {
  readonly by: Map<string, StringData>
  readonly goal: Values
  readonly now: Values
  private rest: { bone: Bone; name: string; at: Vector3; turn: Quaternion; scale: Vector3 }[]
  private order: StringData[]
  private place: Map<string, number>

  constructor(bones: Map<string, Bone>, readonly sheet: Sheet) {
    this.by = new Map(sheet.strings.map((q) => [q.id, q]))
    this.goal = this.home()
    this.now = this.home()
    // later strings of the sheet sit further out on him: they are carried out first
    this.order = [...sheet.strings].reverse()
    this.rest = sheet.bones.map((name) => {
      const bone = bones.get(name)
      if (!bone) throw new Error(`Missing bone ${name}`)
      const r = sheet.rest[name]
      return { bone, name, at: new Vector3(r[0], r[1], r[2]), turn: new Quaternion(r[3], r[4], r[5], r[6]).normalize(), scale: new Vector3(r[7], r[8], r[9]) }
    })
    this.place = new Map(this.rest.map((r, i) => [r.name, i]))
  }
  home(): Values {
    return Object.fromEntries(this.sheet.strings.map((q) => [q.id, q.home]))
  }
  /** Pulls a string. Returns every string that had to move with it. */
  pull(id: string, value: number): Values {
    const q = this.by.get(id)!
    const out = share(this.sheet.strings, this.goal, id, Math.min(q.hi, Math.max(q.lo, value)))
    return Object.assign(this.goal, out) && out
  }
  /** All strings at once, for a preset. What is not named goes home. */
  strike(v: Values, cut = false) {
    Object.assign(this.goal, this.home())
    for (const [k, x] of Object.entries(v)) if (this.by.has(k)) this.pull(k, x)
    if (cut) Object.assign(this.now, this.goal)
  }
  /** Lets every string run to its place. Returns true while one moves. */
  step(dt: number): boolean {
    const k = 1 - Math.exp(-dt * 11)
    let busy = false
    for (const q of this.order) {
      const d = this.goal[q.id] - this.now[q.id]
      if (Math.abs(d) < (q.hi - q.lo) * 4e-4) this.now[q.id] = this.goal[q.id]
      else {
        this.now[q.id] += d * k
        busy = true
      }
    }
    return busy
  }
  /** Writes the pose into the skeleton. */
  write() {
    for (const r of this.rest) {
      r.bone.position.copy(r.at)
      r.bone.quaternion.copy(r.turn)
      r.bone.scale.copy(r.scale)
    }
    const free = { L: ease((this.now.lift_L ?? 0) / LOOSE), R: ease((this.now.lift_R ?? 0) / LOOSE) }
    const shut = { L: Math.max(0, this.now.lid_L ?? 0), R: Math.max(0, this.now.lid_R ?? 0) }
    for (const q of this.order) {
      let v = this.now[q.id]
      // he waves only with a hand that is up
      if (q.id.startsWith('wave')) v *= ease((this.now[`lift_${q.id.slice(-1)}`] - 0.45) / 0.55)
      if (Math.abs(v - q.home) < 1e-6) continue
      let i = q.at.findIndex((a) => a >= v)
      if (i < 0) i = q.at.length - 1
      // his resting place lies between two measured values, or before the first
      let [a, wa, b, wb] = [q.home, null as number[][] | null, q.at[i], q.way[i] as number[][] | null]
      if (v > q.home) {
        if (i > 0 && q.at[i - 1] > q.home) [a, wa] = [q.at[i - 1], q.way[i - 1]]
      } else {
        [a, wa] = i > 0 ? [q.at[i - 1], q.way[i - 1]] : [q.at[0], q.way[0]]
        if (q.at[i] > q.home) [b, wb] = [q.home, null]
      }
      const u = b === a ? 0 : Math.min(1, Math.max(0, (v - a) / (b - a)))
      q.bones.forEach((name, n) => {
        const side = name.slice(-1) as 'L' | 'R'
        let k = 1
        if ((q.joint === 'body' || q.joint === 'bowl') && ARM.test(name)) k = 1 - free[side]
        if (q.id === 'look_y' && name.startsWith('DEF_lid')) k = 1 - shut[side]
        if (k <= 0) return
        const x = wa ? wa[n] : NONE
        const y = wb ? wb[n] : NONE
        const g = (j: number, plain: number) => plain + ((x[j] ?? plain) * (1 - u) + (y[j] ?? plain) * u - plain) * k
        turn.set(g(3, 0), g(4, 0), g(5, 0), g(6, 1)).normalize()
        const { bone } = this.rest[this.place.get(name)!]
        bone.position.applyQuaternion(turn).add(shift.set(g(0, 0), g(1, 0), g(2, 0)))
        bone.quaternion.premultiply(turn)
        bone.scale.multiply(shift.set(g(7, 1), g(8, 1), g(9, 1)))
      })
    }
  }
}
const turn = new Quaternion()
const shift = new Vector3()

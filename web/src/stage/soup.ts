import { Euler, Matrix4, Quaternion, Vector3, type Bone, type Object3D } from 'three'
import table from '../data/soup.json'
import { Broth, FORM, GRAVITY, STEP, type Drive } from './slosh'
import type { Shared } from './coat'

/** What touches the broth in a clip: frame, azimuth in degrees, height, spread. */
type Hit = [number, number, number, number]
export const HITS = Object.fromEntries(Object.entries(table).map(([k, v]) => [k, v.soup as Hit[]]))

interface Place { at: Vector3; turn: Quaternion; x: number; y: number; body: number; level: number; wide: number }
const place = (): Place => ({ at: new Vector3(), turn: new Quaternion(), x: 0, y: 0, body: 0, level: 0, wide: 1 })

/**
 * The broth in the page. The clip says where bowl and body are, the solver answers with waves and with the way of what floats. Because it is
 * solved here and not played back, it also answers to an interrupted clip and to a finger.
 */
export class Soup {
  readonly broth = new Broth(FORM.FLOATS)
  private was = place()
  private now = place()
  private mid = place()
  /** A mass on a soft spring follows the bowl: its acceleration is what the broth feels. Smooth at any number of pictures per second. */
  private lag = new Vector3()
  private speed = new Vector3()
  private rest = 0
  private known = false
  private drive: Drive = { ax: 0, ay: 0, az: GRAVITY, x: 0, y: 0, turn: 0, travel: 0, level: 0 }
  private back: Record<'bowl' | 'broth' | 'shore', Matrix4>
  private bowlIn: Matrix4
  private floats: { bone: Bone; rest: Matrix4; home: Vector3 }[]
  private next = 0

  constructor(private bones: Map<string, Bone>, private root: Object3D, private shared: Shared) {
    root.updateWorldMatrix(true, true)
    const home = new Matrix4().copy(root.matrixWorld).invert()
    const at = (n: string) => new Matrix4().multiplyMatrices(home, this.bone(n).matrixWorld)
    this.back = { bowl: at('DEF_bowl').invert(), broth: at('DEF_broth').invert(), shore: at('DEF_shore').invert() }
    this.bowlIn = this.back.bowl
    this.floats = FORM.FLOATS.map(([deg, r], i) => {
      const q = (deg * Math.PI) / 180
      return { bone: this.bone(`DEF_float_${i}`), rest: at(`DEF_float_${i}`), home: new Vector3(r * Math.sin(q), FORM.BROTH, r * Math.cos(q)) }
    })
  }
  private bone(n: string) {
    const b = this.bones.get(n)
    if (!b) throw new Error(`Missing bone ${n}`)
    return b
  }
  /** How a bone has moved since the rest pose, in the space of the figure, whatever way the figure is turned. */
  private moved(n: 'bowl' | 'broth' | 'shore', out: Matrix4) {
    return out.multiplyMatrices(m0, this.bone(`DEF_${n}`).matrixWorld).multiply(this.back[n])
  }
  private read(p: Place) {
    m0.copy(this.root.matrixWorld).invert()
    const bowl = this.moved('bowl', m1)
    p.at.set(0, FORM.BROTH, 0).applyMatrix4(bowl)
    p.turn.setFromRotationMatrix(bowl)
    m2.copy(bowl).invert()
    const shore = this.moved('shore', m3).premultiply(m2)
    v0.set(0, FORM.BROTH, 0).applyMatrix4(shore)
    p.x = v0.x
    p.y = -v0.z
    p.body = Math.atan2(-shore.elements[2], shore.elements[0])
    p.level = v0.y - FORM.BROTH
    p.wide = Math.hypot(shore.elements[0], shore.elements[2])
    this.shared.uBowl.value.copy(bowl)
    this.shared.uBody.value.set(p.x, p.y, p.wide)
  }
  /** He was put somewhere else, not moved: the broth must not feel it as a blow. */
  cut() {
    this.known = false
    this.rest = 0
    this.broth.still()
    this.shared.uDrop.value.forEach((d) => d.set(0, 0, 0, 0))
  }
  /** A finger, a bean, a drop. Azimuth in radians, 0 in front, a quarter turn to his left. */
  touch(q: number, h: number, spread: number) {
    this.broth.push(q, h, spread)
    const r = (FORM.R + FORM.BODY[0]) / 2
    this.shared.uDrop.value[this.next].set(r * Math.sin(q), -r * Math.cos(q), 0.0001, Math.min(1, Math.abs(h) / 0.006))
    this.next = (this.next + 1) % this.shared.uDrop.value.length
  }
  /** After the clip has moved the bones. */
  update(dt: number) {
    const { was, now, mid, drive: d } = this
    this.read(now)
    if (!this.known) {
      this.known = true
      this.lag.copy(now.at)
      this.speed.set(0, 0, 0)
      this.broth.forget()
      this.copy(now, was)
      this.settleLevel(now.level)
    }
    const from = this.rest
    this.rest += dt
    const steps = Math.floor(this.rest / STEP)
    for (let i = 1; i <= steps; i++) {
      const u = dt > 0 ? Math.min(1, Math.max(0, (i * STEP - from) / dt)) : 1
      mid.at.lerpVectors(was.at, now.at, u)
      mid.turn.slerpQuaternions(was.turn, now.turn, u)
      a0.copy(mid.at).sub(this.lag).multiplyScalar(W * W).addScaledVector(this.speed, -2 * W)
      this.speed.addScaledVector(a0, STEP)
      this.lag.addScaledVector(this.speed, STEP)
      a0.y += GRAVITY
      a0.applyQuaternion(q0.copy(mid.turn).invert())
      d.ax = a0.x
      d.ay = -a0.z
      d.az = a0.y
      d.x = was.x + (now.x - was.x) * u
      d.y = was.y + (now.y - was.y) * u
      d.turn = was.body + (now.body - was.body) * u
      d.level = was.level + (now.level - was.level) * u
      d.wide = was.wide + (now.wide - was.wide) * u
      this.broth.step(d)
    }
    this.rest -= steps * STEP
    this.copy(now, was)
    for (const r of this.shared.uDrop.value) if (r.w > 0) (r.z += dt) > 2.2 && r.set(0, 0, 0, 0)
    this.write()
  }
  private settleLevel(level: number) {
    for (const f of this.broth.floats) f.z = level
  }
  private copy(a: Place, b: Place) {
    b.at.copy(a.at)
    b.turn.copy(a.turn)
    b.x = a.x
    b.y = a.y
    b.body = a.body
    b.level = a.level
    b.wide = a.wide
  }
  private write() {
    this.shared.uWave.value.set(this.broth.a)
    this.floats.forEach((f, i) => {
      const s = this.broth.floats[i]
      q0.setFromEuler(e0.set(0, 0, Math.atan(s.tx))).multiply(q1.setFromEuler(e0.set(Math.atan(s.ty), 0, 0)))
      m1.makeTranslation(f.home.x + s.x, f.home.y + s.z, f.home.z - s.y).multiply(m2.makeRotationFromQuaternion(q0)).multiply(m3.makeTranslation(-f.home.x, -f.home.y, -f.home.z))
      // the bone hangs from the bowl
      m1.premultiply(this.bowlIn).multiply(f.rest).decompose(f.bone.position, f.bone.quaternion, f.bone.scale)
    })
  }
}
const W = 40
const m0 = new Matrix4()
const m1 = new Matrix4()
const m2 = new Matrix4()
const m3 = new Matrix4()
const v0 = new Vector3()
const a0 = new Vector3()
const q0 = new Quaternion()
const q1 = new Quaternion()
const e0 = new Euler()

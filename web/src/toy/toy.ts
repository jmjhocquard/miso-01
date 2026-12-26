import { Bone, CircleGeometry, Color, Group, Matrix4, Mesh, Quaternion, RingGeometry, SkinnedMesh, Vector3, type Material, type Object3D, type WebGLRenderer } from 'three'
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js'
import { bowlOf, brothOf } from '../data/editions'
import { glaze, glint, makeLids, makeShared, plain, skin, soup } from './coat'
import { Effects } from './fx'
import { bowl as loadBowl, coat as loadCoat, model, type Coat, type Ware } from './load'
import { BONES, Shelf, WIDTH, type Frames } from './moves'
import { Player } from './player'
import { EDGE, LEVEL, Pool } from './pool'

const v = new Vector3()
const w = new Vector3()
const inv = new Matrix4()
const turn = new Quaternion()
const X = new Vector3(1, 0, 0)
const Z = new Vector3(0, 0, 1)
const LEAN = Math.PI / 180

/** What floats in the broth, in the order of the joints float_0 to float_7. */
const FLOATS = ['tofu', 'leek', 'tofu', 'leek', 'wakame', 'leek', 'tofu', 'leek']

interface Served { ware: Ware; mesh: Mesh; side: { value: number } }

/** MISO, his bowl, his soup and everything that flies. */
export class Toy {
  readonly group = new Group()
  readonly shared = makeShared()
  readonly pool = new Pool()
  readonly player: Player
  readonly fx: Effects
  readonly bones: Bone[]
  private at: Record<string, number> = {}
  private skins: Coat
  private served: Served
  private old: Served | null = null
  private pour = 0
  private wares = new Map<string, Promise<Ware>>()
  private deepTo = new Color()
  private cloudTo = new Color()
  private girth: number[]
  private gaze = { x: 0, y: 0, toX: 0, toY: 0, w: 0 }
  /** From how high he is looked at, in degrees over his own eyes. He looks up to whoever stands over him. */
  above = 0
  bowl: string
  broth: string
  toppings = ['tofu', 'leek', 'wakame']
  /** Pieces that a move needs, whatever was chosen. */
  private needs = new WeakMap<Frames, boolean[]>()
  private peaks = new WeakMap<Frames, number>()
  /** Seconds since he came, for the slow things that never stop. */
  private clock = 0
  private want = ''

  static async load(o: { base: string; gl: WebGLRenderer; small: boolean; bowl: string; broth: string; signal?: AbortSignal; more?: (n: number) => void }) {
    const shelf = new Shelf(`${o.base}toy/`, o.signal)
    const first = shelf.get('Soak')
    const [gltf, coat, ware] = await Promise.all([
      model(`${o.base}toy/miso.glb`, o.signal, o.more), loadCoat(`${o.base}toy/skin`, o.small, o.gl, o.signal, o.more), loadBowl(`${o.base}toy/`, o.bowl, o.small, o.gl, o.signal, o.more), first,
    ])
    return new Toy(gltf, coat, ware, shelf, o)
  }
  private constructor(gltf: GLTF, coat: Coat, ware: Ware, readonly shelf: Shelf, private o: { base: string; gl: WebGLRenderer; small: boolean; bowl: string; broth: string; signal?: AbortSignal }) {
    const found = new Map<string, Object3D>()
    gltf.scene.traverse((x) => found.set(x.name, x))
    this.bones = BONES.map((n) => {
      const b = found.get(n)
      if (!b) throw new Error(`No joint ${n}`)
      return b as Bone
    })
    BONES.forEach((n, i) => (this.at[n] = i))
    this.skins = coat
    const s = this.shared
    const lids = makeLids()
    const mats: Record<string, Material> = {
      skin: skin(coat, s), eyes: plain(s, { rough: 0.14, coat: 0.9, coatRough: 0.02 }), glint: glint(), face: plain(s, { rough: 0.56, thin: 'vec3( 0.42, 0.20, 0.11 )', lids }),
      ladle: plain(s, { rough: 0.3, coat: 0.55, coatRough: 0.12 }), bean: plain(s, { rough: 0.38, coat: 0.2, coatRough: 0.25, thin: 'vec3( 0.34, 0.22, 0.10 )' }),
      food: plain(s, { rough: 0.42, coat: 0.35, thin: 'vec3( 0.34, 0.26, 0.14 )' }), sip: soup(s, true),
    }
    gltf.scene.traverse((x) => {
      const m = x as SkinnedMesh
      if (!m.isMesh) return
      const name = (m.material as Material).name
      m.material = mats[name] ?? mats.food
      m.name = name
      m.frustumCulled = false
      m.castShadow = name !== 'glint' && name !== 'sip'
      m.receiveShadow = name !== 'glint' && name !== 'eyes'
      if (name === 'face') {
        const joint = (n: string) => m.skeleton.bones.findIndex((b) => b.name === n)
        lids.uLid.value.set(joint('lid_up_L'), joint('lid_lo_L'), joint('lid_up_R'), joint('lid_lo_R'))
        lids.uFace.value = joint('face')
        // 0.21 behind the eye, along the direction his skin has there
        lids.uHeart.value.setFromMatrixPosition(m.skeleton.boneInverses[joint('eye_L')].clone().invert()).addScaledVector(new Vector3(0.32, 0.33, 0.89).normalize(), -0.21)
      }
    })
    this.group.add(gltf.scene)
    this.group.updateMatrixWorld(true)
    this.girth = this.measure(found)
    this.bowl = o.bowl
    this.broth = o.broth
    this.wares.set(o.bowl, Promise.resolve(ware))
    this.served = this.serve(ware, o.bowl, 0)
    const liquid = new Mesh(this.sheet(), soup(s))
    liquid.receiveShadow = true
    this.bone('broth').add(liquid)
    s.uPool.value = this.pool.map
    this.fx = new Effects(this.pool, { ladle: this.bone('sip'), mouth: this.bone('mouth'), hand_R: this.bone('hand_R'), eye_L: this.bone('eye_L'), eye_R: this.bone('eye_R'), miso: this.bone('miso'), bowl: this.bone('bowl'), bean: this.bone('bean') })
    this.group.add(this.fx.group)
    this.pourBroth(o.broth, true)
    this.player = new Player((n) => this.shelf.get(n))
  }
  bone(name: string): Bone {
    return this.bones[this.at[name]]
  }
  /** The disc of the surface: finer towards the rim, where he and the wall touch it. */
  private sheet() {
    const g = new CircleGeometry(EDGE + 0.005, 96)
    const rings = new RingGeometry(0.0001, EDGE + 0.005, 96, 44)
    g.dispose()
    return rings
  }
  /** How wide his body is at each height above the pivot of the chest, taken from the mesh at rest. */
  private measure(found: Map<string, Object3D>) {
    const out = new Array<number>(48).fill(0)
    let mesh: SkinnedMesh | undefined
    found.forEach((x) => { if ((x as SkinnedMesh).isSkinnedMesh && x.name === 'skin') mesh = x as SkinnedMesh })
    if (!mesh) return out
    const joints = mesh.geometry.attributes.skinIndex
    const names = mesh.skeleton.bones.map((b) => b.name)
    const weights = mesh.geometry.attributes.skinWeight
    mesh.skeleton.update()
    inv.copy(this.bone('torso').matrixWorld).invert()
    for (let i = 0; i < joints.count; i += 3) {
      const n = names[joints.getX(i)]
      if ((n !== 'torso' && n !== 'belly') || weights.getX(i) < 0.6) continue
      mesh.getVertexPosition(i, v).applyMatrix4(mesh.matrixWorld).applyMatrix4(inv)
      const k = Math.floor((v.z + 0.24) / 0.01)
      if (k >= 0 && k < out.length) out[k] = Math.max(out[k], Math.hypot(v.x, v.y))
    }
    return out
  }
  private serve(ware: Ware, id: string, side: number): Served {
    const edge = { value: side }
    const mesh = new Mesh(ware.mesh.geometry, glaze(ware.coat, bowlOf(id).coat, this.shared, edge))
    mesh.castShadow = mesh.receiveShadow = true
    // the file holds the bowl where it stands at rest: hang it on the joint there
    mesh.matrixAutoUpdate = false
    const rest = new Matrix4().makeRotationX(-Math.PI / 2).invert()
    mesh.matrix.multiplyMatrices(rest, ware.mesh.matrixWorld)
    this.bone('bowl').add(mesh)
    return { ware, mesh, side: edge }
  }
  /** Fetches a bowl before it is asked for. */
  fetchBowl(id: string): Promise<Ware> {
    let p = this.wares.get(id)
    if (!p) {
      p = loadBowl(`${this.o.base}toy/`, id, this.o.small, this.o.gl, this.o.signal)
      p.catch(() => this.wares.delete(id))
      this.wares.set(id, p)
      if (this.wares.size > 5) {
        const spare = [...this.wares.keys()].find((k) => k !== id && k !== this.bowl)!
        const gone = this.wares.get(spare)!
        this.wares.delete(spare)
        void gone.then((g) => { if (g !== this.old?.ware) this.toss(g) }).catch(() => {})
      }
    }
    return p
  }
  private toss(g: Ware) {
    g.mesh.geometry.dispose()
    Object.values(g.coat).forEach((t) => t.dispose())
  }
  /** Another bowl. Its glaze runs down over the old one. Resolves true if it was not overtaken by another wish. */
  async setBowl(id: string, cut = false): Promise<boolean> {
    this.want = id
    if (id === this.bowl && !this.old) return true
    const ware = await this.fetchBowl(id)
    if (this.want !== id) return false
    this.finishPour()
    if (id === this.bowl) return true
    this.old = this.served
    this.bowl = id
    this.served = this.serve(ware, id, 1)
    this.old.side.value = -1
    this.pour = 0
    this.shared.uPour.value = 0.46
    if (cut) this.finishPour()
    return true
  }
  private finishPour() {
    if (!this.old) return
    this.old.mesh.removeFromParent()
    ;(this.old.mesh.material as Material).dispose()
    this.old = null
    this.served.side.value = 0
  }
  /** Another broth. Nothing else changes its colour. */
  pourBroth(id: string, cut = false) {
    this.broth = id
    const b = brothOf(id)
    this.deepTo.set(b.deep)
    this.cloudTo.set(b.cloud)
    if (cut) {
      this.shared.uDeep.value.copy(this.deepTo)
      this.shared.uCloud.value.copy(this.cloudTo)
      this.dye()
    } else this.pool.drop(0.2, -0.2, 0.9, 0.06)
  }
  private dye() {
    this.shared.uBroth.value.copy(this.shared.uDeep.value).lerp(this.shared.uCloud.value, 0.45)
    this.fx.colour(this.shared.uBroth.value)
  }
  /** Where he looks when he has nothing else to look at: degrees to his left and up. */
  look(x: number, y: number) {
    this.gaze.toX = Math.max(-1, Math.min(1, x)) * 11
    this.gaze.toY = Math.max(-1, Math.min(1, y)) * 8
  }
  /** Where he stands, in Blender axes. */
  get where() {
    const p = this.bone('miso').position
    return { x: p.x, y: p.y, z: p.z }
  }
  /** How high he goes in this move, over the place where he sits. */
  get peak() {
    const frames = this.player.now?.frames
    if (!frames) return 0
    let high = this.peaks.get(frames)
    if (high === undefined) {
      high = 0
      for (let k = this.at.miso * WIDTH + 2; k < frames.data.length; k += BONES.length * WIDTH) high = Math.max(high, frames.data[k])
      this.peaks.set(frames, high)
    }
    return high
  }
  /** Everything as it is at one held moment: nothing flies, the broth is flat. */
  calm() {
    this.fx.clear()
    this.pool.still()
    this.settle(0)
  }
  /** Goes on for dt seconds. Returns false when nothing moves. */
  step(dt: number, moving: boolean): boolean {
    let busy = false
    const p = this.player
    if (moving) {
      busy = p.step(dt, (e) => this.fx.happen(e)) || busy
      this.clock += dt * (p.paused ? 0 : 1)
    }
    const g = this.gaze
    const to = p.resting && moving ? 1 : 0
    g.w += (to - g.w) * (1 - Math.exp(-dt * 5))
    g.x += (g.toX - g.x) * (1 - Math.exp(-dt * 9))
    g.y += (g.toY - g.y) * (1 - Math.exp(-dt * 9))
    const run = moving && !p.paused
    this.settle(run ? dt : 0)
    if (run) {
      this.pool.step(dt)
      this.fx.step(dt, this.clock, true)
      busy = true
    }
    if (this.old) {
      busy = true
      this.pour += dt / 1.15
      const u = Math.min(1, this.pour)
      this.shared.uPour.value = 0.46 - 0.54 * u * u * (3 - 2 * u)
      if (u >= 1) this.finishPour()
    }
    const s = this.shared
    const far = Math.abs(s.uDeep.value.r - this.deepTo.r) + Math.abs(s.uDeep.value.g - this.deepTo.g) + Math.abs(s.uCloud.value.b - this.cloudTo.b)
    if (far > 1e-3) {
      const k = 1 - Math.exp(-dt * 4)
      s.uDeep.value.lerp(this.deepTo, k)
      s.uCloud.value.lerp(this.cloudTo, k)
      this.dye()
      busy = true
    }
    s.uTime.value = this.clock
    this.fx.swirl *= Math.exp(-dt * 0.25)
    s.uSwirl.value += this.fx.swirl * dt * 1.4
    return busy
  }
  private needed(i: number) {
    const { frames } = this.player.now!
    let list = this.needs.get(frames)
    if (!list) {
      const wide = BONES.length * WIDTH
      list = FLOATS.map((_, j) => {
        const k = this.at[`float_${j}`] * WIDTH
        for (let f = wide; f < frames.data.length; f += wide) if (Math.hypot(frames.data[f + k] - frames.data[k], frames.data[f + k + 1] - frames.data[k + 1], frames.data[f + k + 2] - frames.data[k + 2]) > 0.06) return true
        return false
      })
      this.needs.set(frames, list)
    }
    return list[i]
  }
  /** Joints from the pose, then what the broth does to him and he to the broth. */
  private settle(dt: number) {
    const { pose } = this.player
    if (!this.player.now) return
    this.bones.forEach((b, i) => {
      if (i === this.at.ground) return // it only turns Blender's axes into those of the page
      const k = i * WIDTH
      b.position.set(pose[k], pose[k + 1], pose[k + 2])
      b.quaternion.set(pose[k + 3], pose[k + 4], pose[k + 5], pose[k + 6])
      b.scale.set(pose[k + 7], pose[k + 8], pose[k + 9])
    })
    const g = this.gaze
    if (g.w > 0.01)
      for (const side of ['L', 'R']) {
        const up = g.y + Math.min(20, this.above * 0.6)
        this.bone(`eye_${side}`).quaternion.premultiply(turn.setFromAxisAngle(X, -up * g.w * LEAN)).premultiply(turn.setFromAxisAngle(Z, g.x * g.w * LEAN))
        // the lid goes along, or it would lie over half of the eye. A blink still closes it
        const lid = this.bone(`lid_up_${side}`).quaternion
        const open = Math.min(1, Math.max(0, (Math.asin(-lid.x) * 2) / LEAN / 40 + 0.2))
        lid.multiply(turn.setFromAxisAngle(X, -(g.y * 0.4 + Math.min(24, this.above * 0.75)) * open * g.w * LEAN))
      }
    FLOATS.forEach((kind, i) => {
      const b = this.bone(`float_${i}`)
      if (!this.toppings.includes(kind) && !this.needed(i)) b.scale.setScalar(0.0001)
      if (Math.abs(b.position.z - LEVEL) > 0.02) return
      const a = this.pool.at(b.position.x, b.position.y)
      b.position.z += a.h
      b.quaternion.premultiply(turn.setFromAxisAngle(X, Math.atan(a.sy) * 0.7)).premultiply(turn.setFromAxisAngle(v.set(0, 1, 0), -Math.atan(a.sx) * 0.7))
    })
    this.group.updateMatrixWorld(true)
    const bowl = this.bone('bowl')
    inv.copy(bowl.matrixWorld).invert()
    this.shared.uBowl.value.copy(inv)
    // the ring in which the surface cuts his body
    const t = this.bone('torso').matrixWorld
    v.setFromMatrixPosition(t).applyMatrix4(inv)
    w.set(0, 0, 1).applyMatrix4(t).applyMatrix4(inv).sub(v)
    const h = (LEVEL - v.z) / w.z
    const x = v.x + w.x * h
    const y = v.y + w.y * h
    const k = (h + 0.24) / 0.01 - 0.5
    const i = Math.floor(k)
    const wide = i < 0 || i >= this.girth.length - 1 ? 0 : (this.girth[i] + (this.girth[i + 1] - this.girth[i]) * (k - i)) * this.bone('torso').scale.x
    const inside = Math.hypot(x, y) < EDGE ? wide : 0
    this.shared.uBody.value.set(x, y, Math.max(inside, 0.001), inside > 0.03 ? 1 : 0)
    this.pool.stand(x, y, inside, dt)
  }
  dispose() {
    this.fx.clear()
    this.group.traverse((x) => {
      const m = x as Mesh
      if (!m.isMesh) return
      m.geometry.dispose()
      ;(m.material as Material).dispose()
    })
    Object.values(this.skins).forEach((t) => t.dispose())
    this.wares.forEach((p) => void p.then((g) => this.toss(g)).catch(() => {}))
    this.pool.map.dispose()
  }
}

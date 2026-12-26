import { NeutralToneMapping, PCFShadowMap, Scene, SRGBColorSpace, Vector2, Vector3, WebGLRenderer } from 'three'
import { bowlOf } from '../data/editions'
import { Camera, frameOf, NO_INSET, type Frame, type Inset, type Shot } from './camera'
import type { Asked } from './player'
import { EDGE, LEVEL } from './pool'
import { Room, type LightId } from './room'
import { Toy } from './toy'

export interface StageOptions {
  canvas: HTMLCanvasElement
  base: string
  bowl: string
  broth: string
  light?: LightId
  shot: Shot
  /** No movement of its own: he holds still until somebody presses play. */
  still: boolean
  /** Fewer pixels and smaller pictures, for phones. */
  small?: boolean
  /** Told while his files arrive, in bytes. */
  onLoad?: (bytes: number) => void
}
/** What a finger can find. */
export type Part = 'body' | 'eye' | 'hand' | 'ladle' | 'bean' | 'bowl' | 'broth'
const BALLS: { part: Part; bone: string; at: [number, number, number]; r: number }[] = [
  { part: 'body', bone: 'torso', at: [0, 0, -0.02], r: 0.235 }, { part: 'body', bone: 'torso', at: [0, 0, 0.17], r: 0.15 },
  { part: 'eye', bone: 'eye_L', at: [0, 0, 0], r: 0.062 }, { part: 'eye', bone: 'eye_R', at: [0, 0, 0], r: 0.062 },
  { part: 'hand', bone: 'hand_L', at: [0, 0, 0], r: 0.065 }, { part: 'hand', bone: 'hand_R', at: [0, 0, 0], r: 0.065 },
  { part: 'bean', bone: 'bean', at: [0, 0, 0], r: 0.045 }, { part: 'ladle', bone: 'sip', at: [0, 0, -0.01], r: 0.095 },
  { part: 'ladle', bone: 'stalk_4', at: [0, 0, 0], r: 0.07 }, { part: 'ladle', bone: 'stalk_6', at: [0, 0, 0], r: 0.07 },
  { part: 'bowl', bone: 'bowl', at: [0, 0, 0.2], r: 0.34 },
]
const p3 = new Vector3()

/** The live picture: one canvas, clear where he is not. Draws only while it is on screen and something moves. */
export class Stage {
  readonly gl: WebGLRenderer
  readonly scene = new Scene()
  readonly camera = new Camera()
  readonly room: Room
  toy: Toy | null = null
  /** Called after every drawn picture. */
  onFrame: (() => void) | null = null
  onLost: (() => void) | null = null
  /** Called when the canvas has another size, before it is drawn again. */
  onSize: (() => void) | null = null
  private canvas: HTMLCanvasElement
  private shot: Shot
  private inset: Inset = NO_INSET
  private free = false
  private push = { x: 0, y: 0 }
  private seen = true
  private raf = 0
  private last = 0
  private stale = true
  private still: boolean
  private asked = false
  /** Most pixels for one point of the page. Falls when the computer cannot keep up. */
  private cap: number
  private dense = 0
  private slow = 0
  private gaps = 0
  private pace = 1 / 60
  private tries = 0
  private gone = false
  private stop = new AbortController()
  private watch: ResizeObserver
  private box = new Vector2(1, 1)

  constructor(private o: StageOptions) {
    this.canvas = o.canvas
    this.still = o.still
    this.shot = o.shot
    this.gl = new WebGLRenderer({ canvas: o.canvas, alpha: true, antialias: true, powerPreference: 'high-performance' })
    this.gl.setClearColor(0x000000, 0)
    this.gl.outputColorSpace = SRGBColorSpace
    this.gl.toneMapping = NeutralToneMapping
    this.gl.shadowMap.enabled = true
    this.gl.shadowMap.type = PCFShadowMap
    this.cap = o.small ? 1.75 : 2
    this.room = new Room(this.gl, this.scene, o.small ? 1024 : 2048)
    if (o.light) this.room.light(o.light, true)
    this.watch = new ResizeObserver(() => this.measure())
    this.watch.observe(o.canvas)
    this.measure()
    this.aim(true)
    o.canvas.addEventListener('webglcontextlost', this.lost)
    document.addEventListener('visibilitychange', this.wake)
  }
  private lost = (e: Event) => {
    e.preventDefault()
    this.gone = true
    this.sleep()
    this.onLost?.()
  }
  /** Fetches him and draws the first picture. */
  async open() {
    const { base, bowl, broth, small, onLoad } = this.o
    const toy = await Toy.load({ base, bowl, broth, small: !!small, gl: this.gl, signal: this.stop.signal, more: onLoad })
    if (this.stop.signal.aborted) return
    await toy.player.play('Soak', { who: 'page', loop: true })
    this.scene.add(toy.group)
    if (this.still) toy.player.seek(0)
    toy.calm()
    this.toy = toy
    this.advance(0)
    await this.gl.compileAsync(this.scene, this.camera.eye)
    if (this.stop.signal.aborted) return
    this.draw()
    this.wake()
  }

  private measure() {
    const w = Math.max(1, this.canvas.clientWidth)
    const h = Math.max(1, this.canvas.clientHeight)
    this.box.set(w, h)
    this.pixels()
    this.camera.resize(w, h)
    if (!this.free) this.aim(true)
    this.onSize?.()
    this.touch()
    if (this.toy && !this.stop.signal.aborted) this.draw()
  }
  get size() {
    return this.box
  }
  /** Degrees he is looked at from above, at this moment. */
  get lift() {
    return this.camera.now.lift
  }
  private pixels() {
    const { x: w, y: h } = this.box
    this.dense = devicePixelRatio
    // a plain screen gets a finer picture that the browser makes smaller: his mouth is thinner than one point
    const fine = Math.max(devicePixelRatio, this.o.small ? 1 : Math.min(1.6, Math.sqrt(3.2e6 / (w * h))))
    this.gl.setPixelRatio(Math.min(this.cap, fine, Math.sqrt(5e6 / (w * h))))
    this.gl.setSize(w, h, false)
  }
  private aim(cut = false) {
    this.camera.to(frameOf(this.shot, this.box.x, this.box.y, this.inset), cut || this.still)
    this.touch()
  }
  /** Moves the camera to a framing. */
  frame(shot: Shot, cut = false, pace = 3.6) {
    this.shot = shot
    this.free = false
    this.push = { x: 0, y: 0 }
    this.camera.pace = pace
    this.aim(cut)
  }
  /** Moves the camera to a place between framings, for a page that scrolls. */
  at(f: Frame, cut = false, pace = 9) {
    this.free = true
    this.camera.pace = pace
    this.camera.to(f, cut)
    this.touch()
  }
  /** How far the camera goes along when he leaves his bath, 0 to 1. */
  follow(part: number) {
    this.shot = { ...this.shot, follow: part }
    this.touch()
  }
  /** Keeps a part of the canvas free, for example under a panel. */
  keep(inset: Inset, cut = false) {
    this.inset = inset
    if (!this.free) return this.aim(cut)
    const f = frameOf(this.shot, this.box.x, this.box.y, inset)
    this.camera.to({ x: f.x + this.push.x, y: f.y + this.push.y }, cut || this.still)
    this.touch()
  }
  /** Turns the table and lifts the camera by hand. */
  orbit(turn: number, lift: number) {
    this.free = true
    this.camera.pace = 14
    const g = this.camera.goal
    this.camera.to({ turn: g.turn + turn, lift: Math.min(72, Math.max(-1, g.lift + lift)) })
    this.touch()
  }
  zoom(by: number) {
    this.free = true
    this.camera.pace = 14
    const home = frameOf(this.shot, this.box.x, this.box.y, this.inset).size
    this.camera.to({ size: Math.min(3.4, Math.max(Math.min(home, 0.55) * 0.75, this.camera.goal.size * by)) })
    this.touch()
  }
  /** Shifts the picture under a finger, in points of the window. He cannot be pushed out of it. */
  pan(dx: number, dy: number) {
    this.free = true
    this.camera.pace = 14
    const hold = (v: number) => Math.min(0.36, Math.max(-0.36, v))
    const { x, y } = this.push
    this.push = { x: hold(x + dx / this.box.x), y: hold(y - dy / this.box.y) }
    const g = this.camera.goal
    this.camera.to({ x: g.x + this.push.x - x, y: g.y + this.push.y - y })
    this.touch()
  }

  async play(name: string, asked: Asked = {}): Promise<boolean> {
    if (!this.toy) return false
    const { player } = this.toy
    const held = player.paused
    const on = await player.play(name, asked)
    if (on && held) this.toy.fx.clear()
    if (on && asked.who !== 'page') this.asked = true
    this.touch()
    return on
  }
  pause(on: boolean) {
    if (!this.toy) return
    this.toy.player.paused = on
    if (!on) this.asked = true
    this.touch()
  }
  /** Holds one moment of the move. What was flying is gone. */
  seek(seconds: number) {
    this.toy?.player.seek(seconds)
    this.toy?.calm()
    this.touch()
  }
  async hold(name: string, seconds: number, loop = false) {
    if (!this.toy || !(await this.toy.player.hold(name, seconds, loop))) return false
    this.toy.calm()
    this.touch()
    return true
  }
  topping(kinds: string[]) {
    if (this.toy) this.toy.toppings = kinds
    this.touch()
  }
  async bowl(id: string, cut = false) {
    this.room.ground(bowlOf(id).ground, cut || this.still)
    this.touch()
    const on = await this.toy?.setBowl(id, cut || this.still)
    this.touch()
    return on
  }
  broth(id: string, cut = false) {
    this.toy?.pourBroth(id, cut || this.still)
    this.touch()
  }
  /** The colour of the page under him. */
  floor(hex: string, cut = false) {
    this.room.ground(hex, cut || this.still)
    this.touch()
  }
  light(id: LightId, cut = false) {
    this.room.light(id, cut || this.still)
    this.touch()
  }
  setStill(on: boolean) {
    this.still = on
    this.touch()
  }
  show(on: boolean) {
    this.seen = on
    if (on) this.wake()
    else this.sleep()
  }

  private ray(clientX: number, clientY: number): Vector3 | null {
    const b = this.canvas.getBoundingClientRect()
    const x = ((clientX - b.left) / b.width) * 2 - 1
    const y = 1 - ((clientY - b.top) / b.height) * 2
    if (Math.abs(x) > 1 || Math.abs(y) > 1) return null
    return new Vector3(x, y, 0.5).unproject(this.camera.eye).sub(this.camera.eye.position).normalize()
  }
  /** What is under this point of the window, the nearest part. For broth also the place on it. */
  find(clientX: number, clientY: number): { part: Part; x: number; y: number } | null {
    const d = this.ray(clientX, clientY)
    if (!d || !this.toy) return null
    const o = this.camera.eye.position
    let best: { part: Part; x: number; y: number } | null = null
    let near = Infinity
    for (const b of BALLS) {
      const c = this.toy.bone(b.bone).localToWorld(p3.set(...b.at)).sub(o)
      const along = c.dot(d)
      const off = b.r * b.r - (c.lengthSq() - along * along)
      if (along <= 0 || off <= 0) continue
      const far = along - Math.sqrt(off)
      if (far < near) [near, best] = [far, { part: b.part, x: 0, y: 0 }]
    }
    const bowl = this.toy.bone('bowl')
    const a = bowl.worldToLocal(o.clone())
    const e = bowl.worldToLocal(o.clone().add(d)).sub(a)
    const t = (LEVEL - a.z) / e.z
    const lip = (0.37 - a.z) / e.z
    if (t > 0 && Math.hypot(a.x + e.x * lip, a.y + e.y * lip) < 0.36 && (t < near || best?.part === 'bowl')) {
      const x = a.x + e.x * t
      const y = a.y + e.y * t
      if (Math.hypot(x, y) < EDGE) return { part: 'broth', x, y }
    }
    return best
  }
  /** A finger in the broth. */
  stir(x: number, y: number, power = 0.5) {
    this.toy?.pool.drop(x, y, power, 0.035)
    this.touch()
  }
  /** He looks at this point of the window. */
  look(clientX: number, clientY: number) {
    const at = { x: 0, y: 0 }
    if (!this.toy || !this.place('face', at)) return
    const b = this.canvas.getBoundingClientRect()
    // seen from the front his left is on the right of the picture; from behind it is not
    const front = Math.cos((this.camera.now.turn * Math.PI) / 180)
    this.toy.look(((clientX - b.left - at.x) / (this.box.y * 0.45)) * front, (at.y - clientY + b.top) / (this.box.y * 0.45))
    this.wake()
  }
  /** Where a joint is in the canvas, in points. */
  place(bone: string, out: { x: number; y: number }, beside: [number, number, number] = [0, 0, 0]) {
    if (!this.toy) return false
    this.toy.bone(bone).localToWorld(p3.set(...beside)).project(this.camera.eye)
    out.x = ((p3.x + 1) / 2) * this.box.x
    out.y = ((1 - p3.y) / 2) * this.box.y
    return true
  }
  /** A picture of him as he stands now. ground: a colour, or null for a clear one. */
  async snap(width: number, height: number, ground: string | null, shot?: Shot): Promise<Blob> {
    const { x: w, y: h } = this.box
    const keep = { ...this.camera.now }
    this.gl.setPixelRatio(1)
    this.gl.setSize(width, height, false)
    const f = shot ? frameOf(shot, width, height) : frameOf({ ...this.shot }, width, height)
    Object.assign(this.camera.now, shot ? f : { ...keep, x: this.push.x, y: f.y + this.push.y, size: (keep.size * Math.min(width / w, height / h) * h) / height })
    this.camera.resize(width, height)
    this.turnTable()
    this.gl.render(this.scene, this.camera.eye)
    const out = document.createElement('canvas')
    out.width = width
    out.height = height
    const c = out.getContext('2d')!
    if (ground) {
      c.fillStyle = ground
      c.fillRect(0, 0, width, height)
      if (this.room.level < 1) {
        c.fillStyle = `rgb(12 9 14 / ${1 - this.room.level})`
        c.fillRect(0, 0, width, height)
      }
    }
    c.drawImage(this.canvas, 0, 0)
    Object.assign(this.camera.now, keep)
    this.camera.resize(w, h)
    this.pixels()
    this.turnTable()
    this.draw()
    return new Promise((done, fail) => out.toBlob((b) => (b ? done(b) : fail(new Error('No picture'))), 'image/png'))
  }
  /** What the graphics card was asked to do for the last picture. */
  get work() {
    const { render, memory } = this.gl.info
    return { calls: render.calls, triangles: render.triangles, textures: memory.textures, geometries: memory.geometries, pace: this.pace, cap: this.cap, asleep: !this.raf }
  }

  touch() {
    this.stale = true
    this.wake()
  }
  private wake = () => {
    if (document.hidden) return this.sleep()
    if (!this.raf && this.seen && this.toy && !this.gone && !this.stop.signal.aborted) {
      this.last = 0
      this.raf = requestAnimationFrame(this.tick)
    }
  }
  private sleep() {
    cancelAnimationFrame(this.raf)
    this.raf = 0
  }
  private tick = (now: number) => {
    this.raf = requestAnimationFrame(this.tick)
    const gap = this.last ? (now - this.last) / 1000 : 1 / 60
    this.last = now
    if (devicePixelRatio !== this.dense) this.pixels()
    this.adapt(gap)
    if (this.advance(Math.min(0.1, gap))) this.draw()
    else this.sleep()
  }
  /** Fewer pixels when pictures come too slowly, up to three times. */
  private adapt(gap: number) {
    // one long gap is a tab that was away; several in a row are a computer that draws very slowly
    this.gaps = gap > 0.5 ? this.gaps + 1 : 0
    if (this.gaps && this.gaps < 4) return
    this.pace += (gap - this.pace) * 0.04
    this.slow = this.pace > 1 / 34 ? this.slow + gap : 0
    if (this.slow > 1.6 && this.tries < 3) {
      this.tries++
      this.slow = 0
      this.cap = Math.max(0.75, this.gl.getPixelRatio() * 0.78)
      this.pixels()
    }
  }
  private turnTable() {
    const toy = this.toy!
    toy.group.rotation.y = this.camera.table
    toy.group.updateMatrixWorld(true)
    this.room.follow(this.camera.focus.x, this.camera.focus.z)
    const { heaps } = this.room
    const put = (i: number, bone: string, z: number, r: number) => {
      toy.bone(bone).localToWorld(p3.set(0, 0, z))
      heaps[i].set(p3.x, p3.y, p3.z, r)
    }
    put(0, 'bowl', 0.21, 0.2)
    const out = Math.hypot(toy.where.x - toy.bone('bowl').position.x, toy.where.y - toy.bone('bowl').position.y) > 0.36
    if (out) {
      put(1, 'torso', -0.05, 0.22)
      put(2, 'foot_L', 0, 0.052)
      put(3, 'foot_R', 0, 0.052)
    } else for (const i of [1, 2, 3]) heaps[i].set(0, -9, 0, 0.01)
  }
  /** One step. Returns false when nothing will change any more until somebody asks for something. */
  advance(dt: number): boolean {
    const toy = this.toy!
    let busy = this.stale
    this.stale = false
    // asked to hold still, he does what somebody wants to see and then stops again
    if (this.still && this.asked && toy.player.now?.who === 'page' && toy.player.resting && !toy.player.mixing) this.asked = false
    const live = !this.still || this.asked
    toy.above = Math.max(0, this.camera.now.lift - 10) * Math.max(0, Math.cos((this.camera.now.turn * Math.PI) / 180))
    busy = toy.step(dt, live) || busy
    const { x, y } = toy.where
    const follow = this.shot.follow ?? 0
    const far = Math.hypot(x, y)
    // a jump goes up out of the picture: the camera steps back before it and goes along for a part of the way
    const up = Math.max(0, toy.where.z - 0.15)
    const high = Math.max(0, toy.peak - 0.15)
    Object.assign(this.camera.lead, { x: x * follow, y: y * follow, z: up * 0.62 * follow, wide: follow ? (Math.min(0.5, far * 0.42) + high * 0.6) * follow : 0 })
    busy = this.camera.update(dt) || busy
    this.turnTable()
    busy = this.room.update(dt) || busy
    return busy
  }
  draw() {
    this.gl.render(this.scene, this.camera.eye)
    this.onFrame?.()
  }
  dispose() {
    this.stop.abort()
    this.sleep()
    this.watch.disconnect()
    this.canvas.removeEventListener('webglcontextlost', this.lost)
    document.removeEventListener('visibilitychange', this.wake)
    this.toy?.dispose()
    this.room.dispose()
    this.gl.dispose()
  }
}

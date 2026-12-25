import { NeutralToneMapping, PCFShadowMap, Scene, SRGBColorSpace, Vector2, Vector3, WebGLRenderer } from 'three'
import type { ClipId } from '../data/clips'
import type { Who } from './states'
import { editionOf, type Edition } from '../data/editions'
import { frameOf, NO_INSET, Rig, type Inset, type ShotId } from './camera'
import { Character, type Look } from './character'
import { makeShared } from './coat'
import { load } from './load'
import { Room, type LightId } from './room'
import { FORM } from './slosh'

export interface StageOptions {
  canvas: HTMLCanvasElement
  base: string
  edition: string
  shot: ShotId
  /** No movement of its own: he holds still, cuts replace camera moves. */
  still: boolean
  /** Fewer pixels and smaller maps, for phones and for computers without a graphics card. */
  light?: boolean
}

/** The live picture: one canvas, clear where he is not. Draws only while it is on screen and something moves. */
export class Stage {
  readonly gl: WebGLRenderer
  readonly scene = new Scene()
  readonly rig: Rig
  readonly shared = makeShared()
  readonly room: Room
  him: Character | null = null
  /** Called after every drawn picture. */
  onFrame: (() => void) | null = null
  onLost: (() => void) | null = null
  private canvas: HTMLCanvasElement
  private inset: Inset = NO_INSET
  private shot: ShotId
  private free = false
  private seen = true
  private raf = 0
  private last = 0
  private stale = true
  private paused = false
  private still: boolean
  private flatTo = 0
  /** Most pixels for one point of the page. Falls when the computer cannot keep up. */
  private cap: number
  private dense = 0
  private slow = 0
  private pace = 1 / 60
  private tries: { pace: number; cap: number; count: number } | null = null
  private giveUp = false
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
    this.cap = o.light ? 1.5 : 2
    this.rig = new Rig(o.shot)
    this.room = new Room(this.gl, this.scene, this.shared, o.light ? 1024 : 2048)
    this.room.ground(editionOf(o.edition).ground, true)
    this.watch = new ResizeObserver(() => this.measure())
    this.watch.observe(o.canvas)
    this.measure()
    this.aim(true)
    o.canvas.addEventListener('webglcontextlost', this.lost)
    document.addEventListener('visibilitychange', this.wake)
  }
  private lost = (e: Event) => {
    e.preventDefault()
    this.sleep()
    this.onLost?.()
  }

  async open() {
    const { gltf, maps } = await load(this.o.base, this.gl, !!this.o.light, this.stop.signal)
    if (this.stop.signal.aborted) return
    this.him = new Character(gltf, maps, editionOf(this.o.edition), this.shared)
    this.scene.add(this.him.group)
    this.him.group.rotation.y = (this.rig.turn * Math.PI) / 180
    this.him.whims = !this.still
    if (this.still) this.him.seek(0)
    for (const t of Object.values(maps)) this.gl.initTexture(t)
    await this.gl.compileAsync(this.scene, this.rig.camera)
    if (this.stop.signal.aborted) return
    this.draw()
    this.wake()
  }

  private measure() {
    const w = Math.max(1, this.canvas.clientWidth)
    const h = Math.max(1, this.canvas.clientHeight)
    this.box.set(w, h)
    this.pixels()
    this.rig.resize(w, h)
    if (!this.free) this.aim(true)
    this.touch()
    if (this.him && !this.stop.signal.aborted) this.draw()
  }
  /** Pixels for each point of the page. His mouth is thinner than one point, so a plain screen gets a finer picture that the browser makes smaller, up to 3.5 million pixels. */
  private sharp() {
    const { x: w, y: h } = this.box
    return Math.max(devicePixelRatio, this.o.light ? 1 : Math.min(2, Math.sqrt(3.5e6 / (w * h))))
  }
  private pixels() {
    const { x: w, y: h } = this.box
    this.dense = devicePixelRatio
    // no more than about 5 million pixels, whatever the screen
    this.gl.setPixelRatio(Math.min(this.cap, this.sharp(), Math.sqrt(5e6 / (w * h))))
    this.gl.setSize(w, h, false)
  }
  private aim(cut = false) {
    this.rig.to(frameOf(this.shot, this.box.x, this.box.y, this.inset), cut || this.still)
    this.touch()
  }

  /** Moves the camera to one of the framings in shots.json. */
  frame(shot: ShotId, cut = false) {
    this.shot = shot
    this.free = false
    this.rig.pace = 3.4
    this.aim(cut)
  }
  /** Keeps a part of the canvas free, for example under a panel. */
  keep(inset: Inset, cut = false) {
    this.inset = inset
    if (!this.free) this.aim(cut)
  }
  /** Turns and tilts him by hand. */
  orbit(turn: number, lift: number) {
    this.free = true
    this.rig.pace = 14
    const g = this.rig.goal
    this.rig.to({ turn: g.turn + turn, lift: Math.min(72, Math.max(-2, g.lift + lift)) }, this.still)
    this.touch()
  }
  zoom(by: number) {
    this.free = true
    this.rig.pace = 14
    const home = frameOf(this.shot, this.box.x, this.box.y, this.inset).size
    const least = Math.min(home, 0.3)
    this.rig.to({ size: Math.min(3.2, Math.max(least, this.rig.goal.size * by)) }, this.still)
    this.touch()
  }

  play(id: ClipId, cut = false, who: Who = 'visitor') {
    if (!this.him) return
    this.paused = false
    this.him.play(id, cut, who)
    this.touch()
  }
  pause(on: boolean) {
    this.paused = on
    this.touch()
  }
  get isPaused() {
    return this.paused
  }
  seek(seconds: number) {
    this.paused = true
    this.him?.seek(seconds)
    this.touch()
  }
  edition(e: Edition, cut = false) {
    this.him?.paint(e, cut || this.still)
    this.room.ground(e.ground, cut || this.still)
    this.touch()
  }
  light(id: LightId) {
    this.room.light(id, this.still)
    this.touch()
  }
  wear(look: Look) {
    this.him?.wear(look)
    this.touch()
  }
  /** Flat black, for the silhouette. */
  flat(on: boolean, cut = false) {
    this.flatTo = on ? 1 : 0
    if (cut || this.still) this.shared.uFlat.value = this.flatTo
    this.touch()
  }
  setStill(on: boolean) {
    this.still = on
    if (this.him) this.him.whims = !on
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
    return new Vector3(x, y, 0.5).unproject(this.rig.camera).sub(this.rig.camera.position).normalize()
  }
  /** Is he under this point of the window? Tested against the balls that stand in for his parts. */
  hits(clientX: number, clientY: number): boolean {
    const d = this.ray(clientX, clientY)
    return !!d && this.shared.uBall.value.some((s) => this.passes(d, s))
  }
  private passes(d: Vector3, s: { x: number; y: number; z: number; w: number }) {
    const c = new Vector3(s.x, s.y, s.z).sub(this.rig.camera.position)
    const along = c.dot(d)
    return along > 0 && c.lengthSq() - along * along < s.w * s.w * 1.1
  }
  /** A finger in the broth. Returns false if the point of the window does not show broth: wall and body are in front of most of it. */
  stir(clientX: number, clientY: number): boolean {
    const d = this.ray(clientX, clientY)
    if (!d || !this.him) return false
    const o = this.rig.camera.position
    const bowl = new Vector3().setFromMatrixPosition(this.shared.uBowl.value).applyMatrix4(this.him.group.matrixWorld)
    const t = (bowl.y + FORM.BROTH - o.y) / d.y
    if (!(t > 0)) return false
    const p = new Vector3().copy(o).addScaledVector(d, t)
    // the near wall hides what lies below the line from the eye over the lip
    const near = new Vector3().copy(o).addScaledVector(d, (bowl.y + 0.3 - o.y) / d.y)
    if (Math.hypot(near.x - bowl.x, near.z - bowl.z) > 0.3 || this.shared.uBall.value.slice(0, 3).some((s) => this.passes(d, s))) return false
    if (!this.him.poke(p)) return false
    this.touch()
    return true
  }

  private touch() {
    this.stale = true
    this.wake()
  }
  private wake = () => {
    if (document.hidden) return this.sleep()
    if (!this.raf && this.seen && this.him && !this.stop.signal.aborted) {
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
    if (devicePixelRatio !== this.dense) this.pixels() // moved to another screen, or zoomed
    this.adapt(gap) // before the drawing: a new size empties the canvas
    const busy = this.advance(Math.min(0.1, gap))
    if (!busy) this.sleep()
  }
  /** One step. Returns false when nothing will change any more until somebody asks for something. */
  private advance(dt: number): boolean {
    const him = this.him!
    let busy = this.stale
    this.stale = false
    busy = this.rig.update(dt) || busy
    him.group.rotation.y = (this.rig.turn * Math.PI) / 180
    const f = this.shared.uFlat
    if (f.value !== this.flatTo) {
      f.value = Math.abs(f.value - this.flatTo) < 0.004 ? this.flatTo : f.value + (this.flatTo - f.value) * (1 - Math.exp(-dt * 6))
      busy = true
    }
    busy = this.room.update(dt) || busy
    const holds = this.paused || (this.still && him.resting)
    him.update(holds ? 0 : dt)
    if (holds) busy = him.settling(dt) || busy
    this.draw()
    return busy || !holds
  }
  private draw() {
    this.gl.render(this.scene, this.rig.camera)
    this.onFrame?.()
  }
  /** Gives up pixels when the computer cannot keep up, never movement. */
  private adapt(gap: number) {
    if (gap > 0.25 || this.giveUp) return
    this.pace = this.pace * 0.95 + gap * 0.05
    this.slow = this.slow * 0.95 + (gap > 0.026 ? 0.05 : 0)
    if (this.slow < 0.6 || this.cap <= 0.75) return
    this.slow = 0
    if (this.tries && this.pace < this.tries.pace * 0.92) this.tries = null
    this.tries ??= { pace: this.pace, cap: this.cap, count: 0 }
    if (++this.tries.count > 2) {
      // fewer pixels did not help: a screen that shows 30 pictures a second, or a slow processor. He gets them back
      this.cap = this.tries.cap
      this.giveUp = true
    } else this.cap = Math.max(0.75, Math.min(this.cap, this.sharp()) * 0.8)
    this.pixels()
  }
  get level() {
    return this.room.level
  }

  dispose() {
    this.stop.abort()
    this.sleep()
    this.watch.disconnect()
    document.removeEventListener('visibilitychange', this.wake)
    this.canvas.removeEventListener('webglcontextlost', this.lost)
    this.him?.dispose()
    this.room.dispose()
    this.gl.dispose()
  }
}

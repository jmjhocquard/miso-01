import {
  AnimationMixer, Bone, Color, Group, LoopOnce, LoopRepeat, Matrix4, MeshBasicMaterial, Quaternion, SkinnedMesh, SRGBColorSpace, Vector3,
  type AnimationAction, type Material, type Object3D,
} from 'three'
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js'
import { CLIPS, clipOf, FPS, type ClipId } from '../data/clips'
import { TONES, type Edition, type Tone } from '../data/editions'
import { Bones } from './bones'
import { BALLS, COATS, FINISHES, makeCoat, type Colours, type FinishId, type Maps, type Shared } from './coat'
import { Weights } from './mixer'
import { FORM } from './slosh'
import { HITS, Soup } from './soup'
import { Behaviour, type Who } from './states'
import { Puppet, type Sheet, type Values } from './strings'
import { Trails } from './trails'

export type Look = 'finished' | 'clay' | 'mesh' | 'normals' | 'bones' | 'part' | 'layout' | 'shares' | 'edge' | 'trails'
/** What each look shows instead of the lit surface, see uView in coat.ts. */
const VIEW: Partial<Record<Look, number>> = { normals: 1, layout: 2, shares: 3, edge: 4 }
const colour = (hex: string) => new Color().setStyle(hex, SRGBColorSpace)

export class Character {
  /** Turns him, as on a turntable. */
  readonly group = new Group()
  readonly bones = new Map<string, Bone>()
  readonly colours: Colours
  readonly parts: SkinnedMesh[] = []
  /** Called when a clip has played through and he is back in his bath. */
  onEnd: ((id: ClipId) => void) | null = null
  /** How far the left lid is closed, 0..1, for the eye in the wordmark. */
  lid = 0
  speed = 1
  /** Plays the running clip again and again instead of going back to the bath. */
  loop = false
  /** The strings of the pose lab. While they are held, no clip touches him. */
  puppet: Puppet | null = null
  posing = false
  private mixer: AnimationMixer
  private actions = new Map<ClipId, AnimationAction>()
  private weights = new Weights<ClipId>('soak')
  private current: ClipId = 'soak'
  private goal: Record<Tone, Color>
  private painting = 0
  private gaze = { x: 0, y: 0, toX: 0, toY: 0 }
  private eyes: { bone: Bone; raw: Quaternion }[]
  private rest = new Map<string, Matrix4>()
  private soup: Soup
  readonly mind = new Behaviour()
  /** 0..1 while he hops back to his place after an interrupted walk. */
  private trip = 0
  private tripTime = 0
  private tripHigh = 0
  /** False for those who asked for stillness: no whims of his own. */
  whims = true
  private bored = 0
  private whim = 0
  private lidRest: Quaternion
  private skeleton: Bones | null = null
  private wires: Material | null = null
  private trails: Trails | null = null
  private coats = new Map<string, Material>()
  private glints: SkinnedMesh[] = []
  private studying = 0

  constructor(gltf: GLTF, maps: Maps, edition: Edition, private shared: Shared) {
    this.colours = Object.fromEntries(TONES.map((t) => [t, { value: colour(edition[t]) }])) as Colours
    this.goal = Object.fromEntries(TONES.map((t) => [t, colour(edition[t])])) as Record<Tone, Color>
    const made = new Map<string, Material>()
    const glint = new MeshBasicMaterial({ color: '#fffaf0', toneMapped: false })
    glint.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, { uFlat: shared.uFlat, uFlatColour: shared.uFlatColour })
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uFlat; uniform vec3 uFlatColour;')
        .replace('#include <colorspace_fragment>', '#include <colorspace_fragment>\ngl_FragColor.rgb = mix( gl_FragColor.rgb, uFlatColour, uFlat );')
    }
    const coat = (m: Material) => {
      const name = m.name.replace('MISO ', '')
      if (name === 'glint') return glint
      if (!COATS[name]) throw new Error(`No coat for ${m.name}`)
      if (!made.has(name)) made.set(name, makeCoat(name, maps, this.colours, shared))
      return made.get(name)!
    }
    this.coats = made
    const model = gltf.scene
    model.traverse((o: Object3D) => {
      if (o instanceof Bone) this.bones.set(o.name, o)
      if (!(o instanceof SkinnedMesh)) return
      const old = o.material as Material
      o.material = coat(old)
      old.dispose()
      o.frustumCulled = false
      o.castShadow = o.material !== glint
      o.receiveShadow = o.castShadow
      if (o.material === glint) this.glints.push(o)
      this.parts.push(o)
    })
    this.group.add(model)
    model.updateMatrixWorld(true)
    for (const b of BALLS) {
      const bone = this.bones.get(b.bone)
      if (!bone) throw new Error(`Missing bone ${b.bone}`)
      this.rest.set(b.bone, bone.matrixWorld.clone().invert())
    }
    this.eyes = ['DEF_eye_L', 'DEF_eye_R'].map((n) => ({ bone: this.bones.get(n)!, raw: new Quaternion() }))
    this.lidRest = this.bones.get('DEF_lid_up_L')!.quaternion.clone()
    this.soup = new Soup(this.bones, model, shared)

    this.mixer = new AnimationMixer(model)
    for (const c of CLIPS) {
      const clip = gltf.animations.find((a) => a.name === c.clip)
      if (!clip) throw new Error(`Missing clip ${c.clip}`)
      const a = this.mixer.clipAction(clip)
      a.setLoop(c.id === 'soak' ? LoopRepeat : LoopOnce, Infinity)
      a.clampWhenFinished = true
      this.actions.set(c.id, a)
    }
    this.mixer.addEventListener('finished', (e) => {
      // a clip that is being faded out can still reach its end: that is nobody's business any more
      if (this.current === 'soak' || e.action !== this.actions.get(this.current)) return
      const done = this.current
      if (this.loop && !this.mind.wish) {
        this.mind.put(done)
        this.enter(done, 0)
        return this.onEnd?.(done)
      }
      // every clip ends on the first frame of the bath, so the next one can take over without a fade
      const next = this.mind.free()
      this.enter(next.do === 'play' ? next.clip : 'soak', 0)
      this.onEnd?.(done)
    })
    this.actions.get('soak')!.play()
    this.mixer.update(0)
    this.keepEyes()
    this.mind.ready()
    this.after(0)
  }
  private enter(id: ClipId, seconds: number) {
    const a = this.actions.get(id)!
    a.reset().play()
    this.current = id
    this.weights.want(id, seconds)
    this.weigh()
  }
  private weigh() {
    for (const [k, a] of this.actions) {
      const w = this.weights.of(k)
      if (w === 0 && k !== this.current) a.stop()
      else a.setEffectiveWeight(w)
    }
  }
  /** Weights of the clips that count at this moment. Their sum is always 1. */
  get mix(): [ClipId, number][] {
    return this.weights.active.map((k) => [k, this.weights.of(k)])
  }
  get playing(): ClipId {
    return this.current
  }
  /** He sits in his place and nothing is under way, so he can be held without being caught in the middle of something. */
  get resting() {
    return this.current === 'soak' && this.mind.mode === 'rest' && !this.trip && this.weights.of('soak') === 1
  }
  /** Seconds since the start of the running clip. */
  get time() {
    return this.actions.get(this.current)!.time
  }
  /** Asks him for something. What he makes of it is decided in states.ts. cut puts him there at once, for stills. */
  play(id: ClipId, cut = false, who: Who = 'visitor') {
    this.bored = 0
    if (this.posing) this.release()
    if (cut) {
      this.mind.put(id)
      this.trip = 0
      this.group.position.y = 0
      this.giveBack()
      this.enter(id, 0)
      this.soup.cut()
      return this.settle()
    }
    const away = this.away()
    const answer = this.mind.ask(id, who, this.time, away > 0.012)
    if (answer.do === 'nothing' || answer.do === 'wait') return
    this.giveBack()
    if (answer.do === 'play') return this.enter(answer.clip, 0.28)
    // home: one hop, longer and higher the farther he has walked
    this.tripTime = 0.36 + 1.1 * Math.min(0.25, away)
    this.tripHigh = 0.035 + 0.22 * Math.min(0.25, away)
    this.trip = 1e-6
    this.enter('soak', this.tripTime)
  }
  /** How far bowl and rest pose are apart, turns counted as way on the edge of the foot. */
  private away() {
    const m = this.shared.uBowl.value.elements
    return Math.hypot(m[12], m[14]) + 0.11 * Math.abs(Math.atan2(-m[2], m[0]))
  }
  /** Puts the running clip at a time, for still pictures and tests. The broth is run up to it, so it stands as it would in the film. */
  seek(seconds: number) {
    this.giveBack()
    const a = this.actions.get(this.current)!
    this.soup.cut()
    this.weights.step(Infinity)
    this.weigh()
    const from = Math.max(0, seconds - 1.5)
    for (let t = from; t < seconds - 1e-6; t += 1 / FPS) {
      a.time = t
      this.mixer.update(0)
      this.group.updateMatrixWorld(true)
      this.hits(t - 1 / FPS, t)
      this.soup.update(t === from ? 0 : 1 / FPS)
    }
    a.time = seconds
    this.settle()
  }
  /** What touches the broth in the running clip between two moments. */
  private hits(a: number, b: number) {
    for (const [f, q, h, w] of HITS[clipOf(this.current).clip]) if (f / FPS > a && f / FPS <= b) this.soup.touch((q * Math.PI) / 180, h, w)
  }
  /** A finger in the soup, given as a point of the page's space. Returns false where there is no soup. */
  poke(p: Vector3): boolean {
    this.group.worldToLocal(v1.copy(p)).applyMatrix4(m1.copy(this.shared.uBowl.value).invert())
    const r = Math.hypot(v1.x, v1.z)
    if (r > FORM.R || r < FORM.BODY[1]) return false
    this.soup.touch(Math.atan2(v1.x, v1.z), -0.0065, 0.3)
    return true
  }
  private settle() {
    this.weights.step(Infinity)
    this.weigh()
    this.mixer.update(0)
    this.keepEyes()
    this.after(0)
  }

  /** Hands him over to the strings. The clips are stopped, all of them, so nothing pulls from two sides. */
  hold(sheet: Sheet, values?: Values) {
    this.puppet ??= new Puppet(this.bones, sheet)
    if (!this.posing) {
      this.play('soak', true)
      this.mixer.stopAllAction()
      this.posing = true
      this.puppet.strike({}, true)
    }
    if (values) this.puppet.strike(values)
    this.pose(0)
  }
  /** Back to the clips, from his resting pose. */
  private release() {
    this.posing = false
    this.puppet!.strike({}, true)
    this.weights = new Weights<ClipId>('soak')
    this.current = 'soak'
    this.mind.put('soak')
    this.actions.get('soak')!.reset().setEffectiveWeight(1).play()
    this.mixer.update(0)
    this.keepEyes()
    this.soup.cut()
    this.after(0)
  }
  /** One step of the strings. Returns true while one of them moves or the soup does. */
  pose(dt: number): boolean {
    const p = this.puppet!
    const busy = p.step(dt)
    p.write()
    if (busy) this.calm = 2.5
    this.calm = Math.max(0, this.calm - dt)
    this.after(dt)
    return busy || this.calm > 0
  }
  private calm = 0

  /** Another material on everything that is solid. */
  finish(id: FinishId, cut = false) {
    const f = FINISHES.find((x) => x.id === id)!
    if (f.study) {
      this.shared.uFinish.value.set(f.rough, f.gloss, f.metal, f.thin)
      this.shared.uStudy.value.y = f.grain
    }
    this.studying = f.study
    if (cut) this.shared.uStudy.value.x = f.study
  }
  /** Lets a new finish spread. Returns true while it does. */
  spreading(dt: number) {
    const v = this.shared.uStudy.value
    if (v.x === this.studying) return false
    v.x = Math.abs(v.x - this.studying) < 0.004 ? this.studying : v.x + (this.studying - v.x) * (1 - Math.exp(-dt * 7))
    return true
  }
  /** Shows one material as it is and everything else as clay. Null brings all of them back. */
  only(name: string | null) {
    for (const [k, m] of this.coats) m.userData.bare.value = name && k !== name ? 1 : 0
  }
  get materials() {
    return [...this.coats.keys()]
  }

  paint(e: Edition, cut = false) {
    for (const t of TONES) this.goal[t].copy(colour(e[t]))
    if (cut) for (const t of TONES) this.colours[t].value.copy(this.goal[t])
    this.painting = cut ? 0 : 1
  }
  /** Where the eyes would like to look, -1..1. Used only while he soaks. */
  look(x: number, y: number) {
    this.gaze.toX = x
    this.gaze.toY = y
  }

  wear(look: Look) {
    const plain = look === 'finished' || look === 'part' || look === 'trails'
    this.shared.uClay.value = plain ? 0 : 1
    this.shared.uView.value = VIEW[look] ?? 0
    for (const g of this.glints) g.visible = look === 'finished' || look === 'trails'
    if (look !== 'part') this.only(null)
    if (look === 'mesh') this.wires ??= new MeshBasicMaterial({ wireframe: true, color: '#1d1512', transparent: true, opacity: 0.32, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1 })
    for (const p of this.parts) {
      const ghost = p.userData.wire as SkinnedMesh | undefined
      if (look === 'mesh' && !ghost) {
        const g = new SkinnedMesh(p.geometry, this.wires!)
        g.bind(p.skeleton, p.bindMatrix)
        g.frustumCulled = false
        g.renderOrder = 3
        p.parent!.add(g)
        p.userData.wire = g
      } else if (ghost) ghost.visible = look === 'mesh'
    }
    if (look === 'bones' && !this.skeleton) {
      this.skeleton = new Bones(this.bones)
      this.group.parent?.add(this.skeleton.links, this.skeleton.beads)
    }
    if (this.skeleton) {
      this.skeleton.visible = look === 'bones'
      this.skeleton.update()
    }
    if (look === 'trails' && !this.trails) {
      this.trails = new Trails(this.bones, this.group)
      this.group.parent?.add(this.trails.lines)
    }
    if (this.trails) {
      this.trails.lines.visible = look === 'trails'
      this.trails.clear()
    }
  }

  private keepEyes() {
    for (const e of this.eyes) e.raw.copy(e.bone.quaternion)
  }
  /** The mixer writes a bone only when its own value changes, so it has to find the eyes as it left them. */
  private giveBack() {
    for (const e of this.eyes) e.bone.quaternion.copy(e.raw)
  }

  /** Advances by dt seconds. */
  update(dt: number) {
    this.giveBack()
    this.weights.step(dt)
    this.weigh()
    const was = this.time
    const id = this.current
    const step = dt * this.speed
    this.mixer.update(step)
    if (id === this.current && this.time >= was) this.hits(was, this.time)
    this.keepEyes()
    if (this.trip) {
      this.trip = Math.min(1, this.trip + dt / this.tripTime)
      if (this.trip === 1) {
        this.trip = 0
        this.soup.touch(0, 0.007, 0.6)
        const next = this.mind.free()
        if (next.do === 'play' && next.clip !== 'soak') this.enter(next.clip, 0.28)
      }
      this.group.position.y = 4 * this.tripHigh * this.trip * (1 - this.trip)
    }
    if (dt > 0) this.dry(dt)
    this.after(step)
    // left alone for a while he finds something to do, and then nothing again for a longer while
    if (this.whims && this.current === 'soak') this.bored += dt
    if (this.bored > WHIMS[this.whim][0]) {
      this.play(WHIMS[this.whim][1], false, 'whim')
      this.whim = (this.whim + 1) % WHIMS.length
    }
  }

  /** Lets a change of colour finish while he is held. Returns true while it runs. */
  settling(dt: number) {
    const on = this.painting > 0
    this.dry(dt)
    return on
  }
  private dry(dt: number) {
    if (this.painting <= 0) return
    const k = 1 - Math.exp(-dt * 9)
    this.painting = Math.max(0, this.painting - dt * 0.7)
    for (const t of TONES) {
      if (this.painting) this.colours[t].value.lerp(this.goal[t], k)
      else this.colours[t].value.copy(this.goal[t])
    }
  }

  private after(dt: number) {
    const g = this.gaze
    const still = this.current === 'soak' && !this.posing
    const k = 1 - Math.exp(-dt * 7)
    g.x += ((still ? g.toX : 0) - g.x) * k
    g.y += ((still ? g.toY : 0) - g.y) * k
    if (!this.posing && Math.abs(g.x) + Math.abs(g.y) > 1e-4) {
      for (const { bone } of this.eyes) {
        bone.parent!.getWorldQuaternion(q1)
        q2.setFromAxisAngle(UP, g.x * 0.17)
        q3.setFromAxisAngle(ACROSS, g.y * -0.1)
        q2.multiply(q3)
        bone.quaternion.premultiply(q3.copy(q1).invert().multiply(q2).multiply(q1))
      }
    }
    if (dt > 0) this.shared.uTime.value += dt
    this.lid = Math.min(1, Math.max(0, this.bones.get('DEF_lid_up_L')!.quaternion.angleTo(this.lidRest) / 0.95))
    this.group.updateMatrixWorld(true)
    this.soup.update(dt)
    this.skeleton?.update()
    this.trails?.update(dt)
    BALLS.forEach((b, i) => {
      v1.set(b.at[0], b.at[2], -b.at[1]).applyMatrix4(m1.multiplyMatrices(this.bones.get(b.bone)!.matrixWorld, this.rest.get(b.bone)!))
      this.shared.uBall.value[i].set(v1.x, v1.y, v1.z, b.r)
    })
  }

  dispose() {
    this.mixer.stopAllAction()
    this.skeleton?.dispose()
    this.trails?.dispose()
    for (const p of this.parts) {
      p.geometry.dispose()
      p.skeleton.dispose()
      for (const m of [p.material].flat()) m.dispose()
    }
    this.wires?.dispose()
  }
}
/** Seconds of quiet, and what comes then. */
const WHIMS: [number, ClipId][] = [[26, 'rock'], [40, 'wonder'], [48, 'dip'], [55, 'nap'], [9, 'stretch'], [60, 'lost-bean'], [50, 'groove']]
const UP = new Vector3(0, 1, 0)
const ACROSS = new Vector3(1, 0, 0)
const q1 = new Quaternion()
const q2 = new Quaternion()
const q3 = new Quaternion()
const v1 = new Vector3()
const m1 = new Matrix4()

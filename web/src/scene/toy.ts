import {
  AnimationClip, AnimationMixer, Bone, Color, DoubleSide, Group, LoopOnce, LoopRepeat, Matrix4, MeshPhysicalMaterial, Quaternion, ShaderChunk, SkinnedMesh, Vector3,
  type AnimationAction, type Material, type Object3D, type Texture,
} from 'three'
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js'
import { cutClip } from '../logic/clip'
import { FACES, MOTION, POSES, type Act, type Edition } from '../content'
import { apply, capture, carrierOrder, mix, shortName, wearFace, type Pose } from '../logic/skeleton'
import { OCCLUDERS, paletteOf, TONES, vinyl, type Coat, type Palette, type Shared, type Tone } from './vinyl'

export type Prints = Record<'head' | 'body' | 'heel' | 'eye' | 'lash' | 'bean' | 'pod', Texture>
export const HEIGHT = 0.18 // metres; the toy is one scene unit tall

// Bone, centre and radius of the balls that shade their neighbours. Blender axes, in toy heights.
const BALLS: [string, number, number, number, number][] = [
  ['head', 0, 0.02, 0.61, 0.27], ['head', 0.15, 0, 0.56, 0.2], ['head', -0.15, 0, 0.56, 0.2],
  ['body', 0, 0, 0.2, 0.23], ['chest', 0, 0, 0.32, 0.17],
  ['footL', 0.17, -0.12, 0.055, 0.085], ['footL', 0.135, 0.04, 0.05, 0.075], ['footR', -0.17, -0.12, 0.055, 0.085], ['footR', -0.135, 0.04, 0.05, 0.075],
  ['mittL', 0.37, -0.05, 0.19, 0.06], ['mittR', -0.37, -0.05, 0.19, 0.06], ['bowl', 0.334, -0.14, 0.8, 0.09], ['pod_2L', 0.4, 0, 0.55, 0.05], ['pod_2R', -0.4, 0, 0.55, 0.05],
]
const mask = (...n: number[]) => n.reduce((a, i) => a | (1 << i), 0)
const HEAD = mask(0, 1, 2)
const BODY = mask(3, 4)

function coats(p: Prints): Record<string, Coat> {
  const lash = (base: Tone, rough: number): Coat => ({ base, rough, map: p.lash, layers: [{ channel: 0, tone: 'line', rough: 0.34 }], self: HEAD, specular: 0.7 })
  return {
    Head: {
      base: 'skin', rough: 0.38, map: p.head, self: HEAD,
      layers: [{ channel: 2, tone: 'paint', rough: 0.42, mist: 0.3 }, { channel: 0, tone: 'paint', rough: 0.4 }, { channel: 1, tone: 'leaf', rough: 0.42 }],
    },
    Body: { base: 'skin', rough: 0.38, map: p.body, layers: [{ channel: 0, tone: 'leaf', rough: 0.42 }], self: BODY },
    'Arm.L': { base: 'skin', rough: 0.38, self: mask(9) },
    'Arm.R': { base: 'skin', rough: 0.38, self: mask(10) },
    'Foot.L': { base: 'paint', rough: 0.4, self: mask(5, 6), specular: 0.55 },
    'Foot.R': { base: 'paint', rough: 0.4, map: p.heel, layers: [{ channel: 0, tone: 'skin', rough: 0.44 }], self: mask(7, 8), specular: 0.55 },
    'Sole.L': { base: 'skin', rough: 0.4, self: mask(5, 6) },
    'Sole.R': { base: 'skin', rough: 0.4, self: mask(7, 8) },
    'Eyelid.L': lash('skin', 0.4),
    'Eyelid.R': lash('paint', 0.4),
    'Eyelid_Lower.L': { base: 'skin', rough: 0.4, self: HEAD },
    'Eyelid_Lower.R': { base: 'paint', rough: 0.4, self: HEAD, specular: 0.55 },
    Eye: {
      base: 'white', rough: 0.24, map: p.eye, gloss: 0.6, self: HEAD, soft: 0.3,
      layers: [{ channel: 0, tone: 'iris', rough: 0.2 }, { channel: 1, tone: 'ink', rough: 0.2 }, { channel: 2, tone: 'white', rough: 0.2 }],
    },
    Mouth: { base: 'line', rough: 0.62, self: HEAD, specular: 0.25, soft: 0 },
    Barrel_Hoop: { base: 'leaf', rough: 0.48, self: BODY, soft: 0.7, specular: 1 },
    Pod: { base: 'leaf', rough: 0.5, map: p.pod, layers: [{ channel: 2, tone: 'leafTip', rough: 0.5, mist: 0.75 }], self: mask(12, 13), soft: 0.7, specular: 1 },
    Pod_Calyx: { base: 'leafDark', rough: 0.5, self: HEAD | mask(12, 13), soft: 0.6, specular: 0.8 },
    Ladle_Calyx: { base: 'leafDark', rough: 0.5, self: mask(11), soft: 0.6, specular: 0.8 },
    Soybean: { base: 'bean', rough: 0.36, map: p.bean, layers: [{ channel: 0, tone: 'ink', rough: 0.45 }], self: mask(11) },
  }
}

const FPS = 24
const partName = (n: string) => n.replace(/^MISO_/, '')
const smooth = (t: number) => t * t * t * (t * (6 * t - 15) + 10)

export class Toy {
  readonly group = new Group()
  readonly bones = new Map<string, Bone>()
  readonly colours: Record<Tone, { value: Color }>
  /** Called when a beat has played through. */
  onEnd: (() => void) | null = null
  private mixer: AnimationMixer
  private actions = new Map<string, AnimationAction>()
  private current: AnimationAction | null = null
  private order: string[]
  /** The bones and the mouth as the mixer last left them, before faces, glances and transitions were laid over them. */
  private raw: { pose: Pose; morphs: number[] }
  private from: Pose
  private to: Pose
  private out: Pose
  private faces = new Map<string, { pose: Pose; morphs: number[] }>()
  private face: { pose: Pose; morphs: number[] } | null = null
  private mouth: SkinnedMesh
  private fromMorphs: number[] = [0, 0]
  private blend = 1
  private blendTime = 0.45
  private goal: Palette
  private painting = false
  private gaze = { x: 0, y: 0, goalX: 0, goalY: 0 }
  private bind = new Map<string, Matrix4>()
  private playing = false
  private resin: MeshPhysicalMaterial

  constructor(gltf: GLTF, prints: Prints, edition: Edition, private shared: Shared) {
    const start = paletteOf(edition)
    this.goal = start
    this.colours = Object.fromEntries(TONES.map((t) => [t, { value: start[t].clone() }])) as Record<Tone, { value: Color }>
    const table = coats(prints)
    const made = new Map<string, Material>()
    this.resin = makeResin(this.colours.resin.value)
    let mouth: SkinnedMesh | null = null
    const model = gltf.scene
    model.traverse((o: Object3D) => {
      if (o instanceof Bone) this.bones.set(shortName(o.name), o)
      if (!(o instanceof SkinnedMesh)) return
      // three.js drops the dots of Blender names: MISO_Arm.L arrives as MISO_ArmL
      const n = partName(o.name)
      const key = Object.keys(table).find((k) => k.replace('.', '') === n) ?? Object.keys(table).find((k) => n.replace(/[LR]$/, '') === k)
      o.frustumCulled = false
      if (n === 'Ladle_Bowl') {
        o.material = this.resin
        o.castShadow = false
        o.renderOrder = 2
        return
      }
      if (!key) throw new Error('No coat for ' + o.name)
      if (!made.has(key)) made.set(key, vinyl(table[key], this.colours, shared))
      o.material = made.get(key)!
      o.castShadow = o.receiveShadow = true
      if (n === 'Mouth') mouth = o
    })
    if (!mouth) throw new Error('The model has no mouth')
    this.mouth = mouth
    this.bones.delete('root')
    // Rest matrices come from the skeleton itself: quantisation folds each mesh's own scale into the bind matrices of its skin.
    model.updateMatrixWorld(true)
    for (const [n, b] of this.bones) this.bind.set(n, b.matrixWorld.clone().invert())
    model.scale.setScalar(1 / HEIGHT)
    this.group.add(model)

    this.mixer = new AnimationMixer(model)
    this.mixer.addEventListener('finished', () => {
      if (!this.playing) return // a pose is one frame long and is over at once; only a move has an end worth telling
      this.playing = false
      this.onEnd?.()
    })
    const clip = (name: string) => {
      const c = AnimationClip.findByName(gltf.animations, name)
      if (!c) throw new Error('Missing clip ' + name)
      return c
    }
    const loop = clip('MISO_Loop_NodsOff')
    for (const act of [...MOTION, ...POSES]) {
      const c = act.kind === 'loop' ? loop : act.kind === 'beat' ? cutClip(loop, act.id, act.frames[0], act.frames[1], FPS) : clip(act.clip)
      const a = this.mixer.clipAction(c)
      a.setLoop(act.kind === 'loop' ? LoopRepeat : LoopOnce, Infinity)
      a.clampWhenFinished = true
      this.actions.set(act.id, a)
    }
    this.order = carrierOrder(this.bones.keys())
    // read every face once, so an expression can be worn in any pose
    for (const f of FACES) {
      if (!f.clip) continue
      const a = this.mixer.clipAction(clip(f.clip))
      a.play()
      this.mixer.update(0)
      this.faces.set(f.id, { pose: capture(this.bones), morphs: [...this.mouth.morphTargetInfluences!] })
      a.stop()
    }
    this.raw = { pose: capture(this.bones), morphs: [...this.mouth.morphTargetInfluences!] }
    this.from = capture(this.bones)
    this.to = capture(this.bones)
    this.out = capture(this.bones)
  }

  /** Starts an act. `cut` skips the transition. */
  play(act: Act, cut = false) {
    const next = this.actions.get(act.id)!
    this.hold(cut)
    this.giveBack()
    this.current?.stop()
    next.reset().play()
    this.current = next
    this.playing = act.kind !== 'pose'
    this.blendTime = act.kind === 'pose' ? 0.6 : 0.35
    this.mixer.update(0)
    this.keep()
  }

  /** The mixer writes a bone only when its own value changes, so before each of its steps the bones have to be as it left them. */
  private giveBack() {
    apply(this.raw.pose, this.bones)
    this.raw.morphs.forEach((m, i) => (this.mouth.morphTargetInfluences![i] = m))
  }

  private keep() {
    capture(this.bones, this.raw.pose)
    this.raw.morphs = [...this.mouth.morphTargetInfluences!]
  }

  wear(faceId: string, cut = false) {
    this.hold(cut)
    this.blendTime = 0.3
    this.face = this.faces.get(faceId) ?? null
  }

  pause(on: boolean) {
    if (this.current) this.current.paused = on
  }

  paint(e: Edition, cut = false) {
    this.goal = paletteOf(e)
    if (cut) for (const t of TONES) this.colours[t].value.copy(this.goal[t])
    this.painting = !cut
    tint(this.resin, this.colours.resin.value)
  }

  /** Where the eyes would like to look, -1..1 on both axes. Only used while MISO holds a pose. */
  look(x: number, y: number) {
    this.gaze.goalX = x
    this.gaze.goalY = y
  }

  private hold(cut: boolean) {
    capture(this.bones, this.from)
    this.fromMorphs = [...this.mouth.morphTargetInfluences!]
    this.blend = cut ? 1 : 0
  }

  /** Advances by dt seconds. Returns true while anything is still moving. */
  update(dt: number): boolean {
    const step = Math.min(dt, 0.1)
    this.giveBack()
    this.mixer.update(step)
    this.keep()
    capture(this.bones, this.to)
    const morphs = this.face ? this.face.morphs : this.raw.morphs
    if (this.face) wearFace(this.to, this.face.pose)
    const g = this.gaze
    const k = 1 - Math.exp(-step * 9)
    const still = !this.playing
    g.x += ((still ? g.goalX : 0) - g.x) * k
    g.y += ((still ? g.goalY : 0) - g.y) * k
    this.turnEyes(this.to)
    let moving = this.playing || Math.abs(g.goalX * +still - g.x) + Math.abs(g.goalY * +still - g.y) > 0.002
    if (this.blend < 1) {
      this.blend = Math.min(1, this.blend + step / this.blendTime)
      const t = smooth(this.blend)
      mix(this.from, this.to, t, this.order, this.out)
      apply(this.out, this.bones)
      morphs.forEach((m, i) => (this.mouth.morphTargetInfluences![i] = this.fromMorphs[i] + (m - this.fromMorphs[i]) * t))
      moving = true
    } else {
      apply(this.to, this.bones)
      morphs.forEach((m, i) => (this.mouth.morphTargetInfluences![i] = m))
    }
    if (this.painting) {
      let far = 0
      for (const t of TONES) {
        const c = this.colours[t].value
        c.lerp(this.goal[t], 1 - Math.exp(-step * 7))
        far = Math.max(far, Math.abs(c.r - this.goal[t].r) + Math.abs(c.g - this.goal[t].g) + Math.abs(c.b - this.goal[t].b))
      }
      if (far < 0.002) {
        for (const t of TONES) this.colours[t].value.copy(this.goal[t])
        this.painting = false
      }
      tint(this.resin, this.colours.resin.value)
      moving = true
    }
    this.group.updateMatrixWorld(true)
    this.shade()
    return moving
  }

  private turnEyes(p: Pose) {
    const { x, y } = this.gaze
    if (Math.abs(x) + Math.abs(y) < 1e-4) return
    const h = p.get('head')!
    // head axes in armature space (Blender: x to the ladle side, z up)
    const rest = this.restQuaternion('head')
    for (const n of ['eyeL', 'eyeR']) {
      const j = p.get(n)!
      turn.copy(h.quaternion).multiply(rest)
      yaw.setFromAxisAngle(axis.set(0, 0, 1), x * 0.3)
      pitch.setFromAxisAngle(axis.set(1, 0, 0), y * -0.2)
      spin.copy(turn).multiply(yaw).multiply(pitch).multiply(turn.invert())
      j.quaternion.premultiply(spin)
    }
  }

  private restInverse = new Map<string, Quaternion>()
  private restQuaternion(name: string) {
    let q = this.restInverse.get(name)
    if (!q) {
      // boneInverse = (rootRest * boneRest)^-1, so this is boneRest^-1 in armature axes
      q = new Quaternion()
      this.bind.get(name)!.decompose(tmp, q, axis)
      q.multiply(ROOT)
      this.restInverse.set(name, q.normalize())
    }
    return q
  }

  /** World position of a point given in toy heights and Blender axes, carried by a bone. */
  pointOn(bone: string, x: number, y: number, z: number, out: Vector3) {
    out.set(x, z, -y).multiplyScalar(HEIGHT)
    const b = this.bones.get(bone)
    if (!b) return out.multiplyScalar(1 / HEIGHT)
    return out.applyMatrix4(m.multiplyMatrices(b.matrixWorld, this.bind.get(bone)!))
  }

  /** Shift of a part from its resting place, for cameras that follow it. */
  shift(bone: string, x: number, y: number, z: number, out: Vector3) {
    if (!this.bones.has(bone)) return out.set(0, 0, 0)
    // x, y, z are scene axes here
    this.pointOn(bone, x, -z, y, out)
    return out.sub(tmp.set(x, y, z))
  }

  private shade() {
    for (let i = 0; i < OCCLUDERS; i++) {
      const [bone, x, y, z, r] = BALLS[i]
      this.pointOn(bone, x, y, z, tmp)
      this.shared.uOcc.value[i].set(tmp.x, tmp.y, tmp.z, r)
    }
  }
}

const ROOT = new Quaternion(-Math.SQRT1_2, 0, 0, Math.SQRT1_2)
const m = new Matrix4()
const tmp = new Vector3()
const axis = new Vector3()
const turn = new Quaternion()
const yaw = new Quaternion()
const pitch = new Quaternion()
const spin = new Quaternion()

/**
 * Honey-coloured resin. The bowl is a thin shell: it bends the view only a little and lets the bean and its own far wall show through.
 * Some light scatters inside, which turns the grey wall behind it to gold, and a flat view through the rim crosses more resin.
 */
function makeResin(colour: Color) {
  const m = new MeshPhysicalMaterial({ side: DoubleSide, roughness: 0.07, transmission: 0.82, ior: 1.46, thickness: 0.003, attenuationDistance: 0.055, specularIntensity: 1, envMapIntensity: 1.35 })
  tint(m, colour)
  m.onBeforeCompile = (s) => {
    s.fragmentShader = s.fragmentShader.replace(
      '#include <transmission_fragment>',
      ShaderChunk.transmission_fragment.replace('material.attenuationDistance );', 'material.attenuationDistance * clamp( abs( dot( n, v ) ) * 1.35, 0.4, 1.0 ) );'),
    )
  }
  return m
}
function tint(m: MeshPhysicalMaterial, c: Color) {
  m.attenuationColor.copy(c)
  m.color.setRGB(1.05 * c.r ** 0.35, 1.05 * c.g ** 0.3, 1.05 * c.b ** 0.35)
}

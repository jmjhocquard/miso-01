import { BoxGeometry, Group, Mesh, SphereGeometry, TorusGeometry, Vector4, type Color, type Material, type Object3D, type Texture } from 'three'
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js'
import { HEIGHT } from './toy'
import { vinyl, type Shared, type Tone } from './vinyl'

const SPOT = { x: -1.02, z: -0.46, turn: 0.42 }
const SIZE = { w: 0.99, d: 0.66, h: 1.05 }

/** The carton next to the toy. It slides in when the box is on show; its lid lifts off. */
export class Carton {
  readonly group = new Group()
  private lid: Object3D
  private rest = { y: 0, z: 0 }
  private shown = 0
  private lifted = 0
  goalShown = 0
  goalLifted = 0

  constructor(files: { gltf: GLTF; a: Texture; b: Texture; lid: Texture }, colours: Record<Tone, { value: Color }>, shared: Shared, private box: { value: Vector4[] }) {
    const core = vinyl({ base: 'bean', rough: 0.9, soft: 0, specular: 0.15 }, colours, shared)
    const coat: Record<string, Material> = {
      carton_core: core,
      carton_base: vinyl(
        {
          base: 'leafDark', rough: 0.6, soft: 0, specular: 0.35, map: files.a, second: files.b,
          layers: [
            { channel: 0, tone: 'white', rough: 0.44 }, { channel: 1, tone: 'iris', rough: 0.44 }, { channel: 2, tone: 'ink', rough: 0.38 },
            { channel: 0, second: true, tone: 'skin', rough: 0.48 }, { channel: 1, second: true, tone: 'paint', rough: 0.48 }, { channel: 2, second: true, tone: 'ink', rough: 0.38 },
          ],
        },
        colours, shared,
      ),
      carton_lid: vinyl({ base: 'skin', rough: 0.62, soft: 0, specular: 0.35, map: files.lid, layers: [{ channel: 0, tone: 'leafDark', rough: 0.52 }] }, colours, shared),
    }
    const model = files.gltf.scene
    model.traverse((o) => {
      if (!(o instanceof Mesh)) return
      o.material = coat[(o.material as Material).name]
      o.castShadow = o.receiveShadow = true
    })
    this.lid = model.getObjectByName('PACK_Lid')!
    this.rest = { y: this.lid.position.y, z: this.lid.position.z } // quantised files keep an offset here
    model.scale.setScalar(1 / HEIGHT)
    // the toy is out, so what is left on the insert is the spare bean in its rolled nest
    const TOP = 0.86
    const insert = new Mesh(new BoxGeometry(0.965, 0.012, 0.635), vinyl({ base: 'paint', rough: 0.62, soft: 0, specular: 0.35 }, colours, shared))
    insert.position.set(0, TOP, 0)
    const nest = new Mesh(new TorusGeometry(0.105, 0.026, 20, 64), vinyl({ base: 'skin', rough: 0.4 }, colours, shared))
    nest.rotation.x = Math.PI / 2
    nest.position.set(0, TOP + 0.02, 0.06)
    const bean = new Mesh(new SphereGeometry(0.075, 48, 32), vinyl({ base: 'bean', rough: 0.36 }, colours, shared))
    bean.scale.set(1.2, 0.88, 0.94)
    bean.position.set(0, TOP + 0.066, 0.06)
    bean.rotation.y = 0.6
    for (const m of [insert, nest, bean]) m.castShadow = m.receiveShadow = true
    this.group.add(model, insert, nest, bean)
    this.group.position.set(SPOT.x, 0, SPOT.z)
    this.group.rotation.y = SPOT.turn
    this.group.visible = false
    box.value[0].set(SPOT.x, SPOT.z, SIZE.w / 2, SIZE.d / 2)
  }

  update(dt: number, cut: boolean): boolean {
    const step = (now: number, goal: number, speed: number) => (cut ? goal : goal > now ? Math.min(goal, now + dt * speed) : Math.max(goal, now - dt * speed))
    const a = this.shown
    const b = this.lifted
    this.shown = step(a, this.goalShown, 1.7)
    this.lifted = step(b, this.goalShown ? this.goalLifted : 0, 1.25)
    const s = ease(this.shown)
    const l = ease(this.lifted)
    this.group.visible = this.shown > 0
    this.group.position.set(SPOT.x - (1 - s) * 2.6, 0, SPOT.z - (1 - s) * 0.4)
    this.box.value[0].x = this.group.position.x
    this.box.value[0].y = this.group.position.z
    this.box.value[1].set(Math.cos(SPOT.turn), Math.sin(SPOT.turn), SIZE.h, s)
    this.lid.position.y = this.rest.y + l * 0.1 * HEIGHT
    this.lid.position.z = this.rest.z - l * 0.88 * HEIGHT
    this.lid.rotation.x = -l * 1.15
    return a !== this.shown || b !== this.lifted
  }
}
const ease = (t: number) => t * t * (3 - 2 * t)

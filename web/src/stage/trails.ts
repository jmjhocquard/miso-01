import { BufferAttribute, BufferGeometry, CanvasTexture, Group, Points, PointsMaterial, Vector3, type Bone } from 'three'

const LONG = 60
const FRAME = 1 / 24
/** What leaves a trail, and in which colour. */
const TRAILS = [{ bone: 'DEF_ladle', colour: '#ffb02e' }, { bone: 'DEF_hand_L', colour: '#fff8e8' }, { bone: 'DEF_stalk_1', colour: '#ff7a4d' }]

/** The way of three joints, one dot for each frame of the animation, as animators draw it to judge arcs and spacing. */
export class Trails {
  readonly lines = new Group()
  private tails: { bone: Bone; dots: Points<BufferGeometry, PointsMaterial>; at: Float32Array; fresh: boolean }[]
  private over = 0
  private round: CanvasTexture
  /** him: the turntable he stands on. The dots turn with it, so an orbit does not leave them behind. */
  constructor(bones: Map<string, Bone>, private him: Group) {
    const c = document.createElement('canvas')
    c.width = c.height = 32
    const p = c.getContext('2d')!
    p.fillStyle = '#fff'
    p.arc(16, 16, 15, 0, 7)
    p.fill()
    this.round = new CanvasTexture(c)
    const shade = new Float32Array(LONG * 4)
    for (let i = 0; i < LONG; i++) shade.set([1, 1, 1, ((i + 1) / LONG) ** 0.8], i * 4)
    this.tails = TRAILS.map((t) => {
      const at = new Float32Array(LONG * 3)
      const g = new BufferGeometry()
      g.setAttribute('position', new BufferAttribute(at, 3))
      g.setAttribute('color', new BufferAttribute(shade, 4))
      const dots = new Points(g, new PointsMaterial({ color: t.colour, map: this.round, size: 6, sizeAttenuation: false, vertexColors: true, transparent: true, depthTest: false, toneMapped: false }))
      dots.frustumCulled = false
      dots.renderOrder = 5
      this.lines.add(dots)
      return { bone: bones.get(t.bone)!, dots, at, fresh: true }
    })
  }
  clear() {
    this.over = 0
    for (const t of this.tails) t.fresh = true
  }
  update(dt: number) {
    if (!this.lines.visible) return
    this.lines.rotation.y = this.him.rotation.y
    this.over += dt
    const due = this.over >= FRAME
    if (due) this.over %= FRAME
    for (const t of this.tails) {
      if (!due && !t.fresh) continue
      v.setFromMatrixPosition(t.bone.matrixWorld).applyAxisAngle(UP, -this.him.rotation.y)
      if (t.fresh) for (let i = 0; i < LONG; i++) v.toArray(t.at, i * 3)
      t.fresh = false
      t.at.copyWithin(0, 3)
      v.toArray(t.at, (LONG - 1) * 3)
      t.dots.geometry.getAttribute('position').needsUpdate = true
    }
  }
  dispose() {
    this.lines.removeFromParent()
    this.round.dispose()
    for (const t of this.tails) {
      t.dots.geometry.dispose()
      t.dots.material.dispose()
    }
  }
}
const v = new Vector3()
const UP = new Vector3(0, 1, 0)

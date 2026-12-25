import { Bone, IcosahedronGeometry, InstancedMesh, Matrix4, MeshBasicMaterial, OctahedronGeometry, Quaternion, Vector3 } from 'three'

/** Bones that only carry others: a line from them to every child would draw a fan, not a skeleton. */
const HUBS = new Set(['DEF_ground', 'DEF_bowl', 'DEF_body'])
const UP = new Vector3(0, 1, 0)
const a = new Vector3()
const b = new Vector3()
const d = new Vector3()
const s = new Vector3()
const q = new Quaternion()
const m = new Matrix4()

/** The skeleton as an animator sees it: a slim spindle from joint to joint, a bead on every joint. */
export class Bones {
  readonly beads: InstancedMesh
  readonly links: InstancedMesh
  private joints: Bone[]
  private pairs: [Bone, Bone][]
  private paint = new MeshBasicMaterial({ color: '#d8401a', depthTest: false, transparent: true, opacity: 0.92, toneMapped: false })

  constructor(bones: Map<string, Bone>) {
    this.joints = [...bones.values()].filter((x) => x.name !== 'DEF_ground')
    this.pairs = this.joints.flatMap((x) => (x.parent instanceof Bone && !HUBS.has(x.parent.name) ? [[x.parent, x] as [Bone, Bone]] : []))
    this.beads = new InstancedMesh(new IcosahedronGeometry(1, 1), this.paint, this.joints.length)
    this.links = new InstancedMesh(new OctahedronGeometry(1, 0), this.paint, this.pairs.length)
    for (const x of [this.beads, this.links]) {
      x.frustumCulled = false
      x.renderOrder = 4
    }
  }
  set visible(on: boolean) {
    this.beads.visible = this.links.visible = on
  }
  get visible() {
    return this.beads.visible
  }
  update() {
    if (!this.visible) return
    this.joints.forEach((x, i) => {
      a.setFromMatrixPosition(x.matrixWorld)
      this.beads.setMatrixAt(i, m.makeTranslation(a.x, a.y, a.z).scale(s.setScalar(0.0052)))
    })
    this.pairs.forEach(([from, to], i) => {
      a.setFromMatrixPosition(from.matrixWorld)
      b.setFromMatrixPosition(to.matrixWorld)
      const l = d.subVectors(b, a).length()
      q.setFromUnitVectors(UP, l > 1e-5 ? d.divideScalar(l) : UP)
      const w = Math.min(0.0062, l * 0.16)
      this.links.setMatrixAt(i, m.compose(a.add(b).multiplyScalar(0.5), q, s.set(w, l / 2, w)))
    })
    this.beads.instanceMatrix.needsUpdate = this.links.instanceMatrix.needsUpdate = true
  }
  dispose() {
    for (const x of [this.beads, this.links]) {
      x.removeFromParent()
      x.geometry.dispose()
      x.dispose()
    }
    this.paint.dispose()
  }
}

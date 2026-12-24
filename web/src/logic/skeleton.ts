import { Matrix4, Quaternion, Vector3, type Bone } from 'three'

/**
 * The delivered skeleton is flat: every bone hangs directly under the root, which keeps the motion exact.
 * Mixing two flat poses bone by bone would pull a hand off its arm halfway through, so transitions are mixed
 * along the hierarchy below: each bone moves relative to the one that carries it.
 */
export const CARRIER: Record<string, string | null> = {
  root: null,
  body: 'root',
  chest: 'body',
  head: 'chest',
  mouth: 'head',
  crest_1: 'head',
  crest_2: 'crest_1',
  crest_3: 'crest_2',
  crest_4: 'crest_3',
  bowl: 'crest_4',
  bean: 'bowl',
}
for (const s of ['L', 'R']) {
  Object.assign(CARRIER, {
    [`foot${s}`]: 'root',
    [`cup${s}`]: 'chest',
    [`arm${s}`]: 'chest',
    [`fore${s}`]: `arm${s}`,
    [`mitt${s}`]: `fore${s}`,
    [`pod_1${s}`]: 'head',
    [`pod_2${s}`]: `pod_1${s}`,
    [`pod_3${s}`]: `pod_2${s}`,
    [`eye${s}`]: 'head',
    [`lid${s}`]: 'head',
    [`lowlid${s}`]: 'head',
  })
}

/** Bones that make up a facial expression. */
export const FACE = ['eyeL', 'eyeR', 'lidL', 'lidR', 'lowlidL', 'lowlidR', 'mouth']

export interface Joint {
  name: string
  position: Vector3
  quaternion: Quaternion
  scale: Vector3
}
export type Pose = Map<string, Joint>

/** Carriers always come before the bones they carry. */
export function carrierOrder(names: Iterable<string>): string[] {
  const left = new Set(names)
  const out: string[] = []
  const visit = (n: string) => {
    if (!left.has(n)) return
    left.delete(n)
    const up = CARRIER[n]
    if (up) visit(up)
    out.push(n)
  }
  for (const n of [...left]) visit(n)
  return out
}

/** `DEF_arm.L` in Blender, `DEF_armL` once three.js has cleaned the name, `armL` here. */
export const shortName = (bone: string) => bone.replace(/^DEF_/, '').replace(/[.]/g, '')

export function capture(bones: Map<string, Bone>, into: Pose = new Map()): Pose {
  for (const [name, b] of bones) {
    const j = into.get(name)
    if (j) {
      j.position.copy(b.position)
      j.quaternion.copy(b.quaternion)
      j.scale.copy(b.scale)
    } else into.set(name, { name, position: b.position.clone(), quaternion: b.quaternion.clone(), scale: b.scale.clone() })
  }
  return into
}

const inv = new Quaternion()
const qa = new Quaternion()
const qb = new Quaternion()
const va = new Vector3()
const vb = new Vector3()

/** Mixes pose `a` into `b` by `t` (0 = a, 1 = b), each bone relative to its carrier. Writes to `out`. */
export function mix(a: Pose, b: Pose, t: number, order: string[], out: Pose) {
  for (const name of order) {
    const ja = a.get(name)!
    const jb = b.get(name)!
    const jo = out.get(name)!
    const up = CARRIER[name]
    const pa = up ? a.get(up) : undefined
    const pb = up ? b.get(up) : undefined
    const po = up ? out.get(up) : undefined
    if (pa && pb && po) {
      inv.copy(pa.quaternion).invert()
      va.copy(ja.position).sub(pa.position).applyQuaternion(inv)
      qa.copy(inv).multiply(ja.quaternion)
      inv.copy(pb.quaternion).invert()
      vb.copy(jb.position).sub(pb.position).applyQuaternion(inv)
      qb.copy(inv).multiply(jb.quaternion)
      jo.position.copy(va.lerp(vb, t)).applyQuaternion(po.quaternion).add(po.position)
      jo.quaternion.copy(po.quaternion).multiply(qa.slerp(qb, t))
    } else {
      jo.position.lerpVectors(ja.position, jb.position, t)
      jo.quaternion.slerpQuaternions(ja.quaternion, jb.quaternion, t)
    }
    jo.scale.lerpVectors(ja.scale, jb.scale, t)
  }
}

/** Puts the expression of `face` on the head of `body`. */
export function wearFace(body: Pose, face: Pose) {
  const h = body.get('head')!
  const f = face.get('head')!
  inv.copy(f.quaternion).invert()
  for (const n of FACE) {
    const from = face.get(n)
    const to = body.get(n)
    if (!from || !to) continue
    to.position.copy(from.position).sub(f.position).applyQuaternion(inv).applyQuaternion(h.quaternion).add(h.position)
    to.quaternion.copy(h.quaternion).multiply(qa.copy(inv).multiply(from.quaternion))
    to.scale.copy(from.scale)
  }
}

export function apply(pose: Pose, bones: Map<string, Bone>) {
  for (const [name, b] of bones) {
    const j = pose.get(name)!
    b.position.copy(j.position)
    b.quaternion.copy(j.quaternion)
    b.scale.copy(j.scale)
  }
}

const m = new Matrix4()
/** Where a rest-pose point ends up in a pose, given the bone's rest matrix. */
export function carried(pose: Pose, bone: string, restInverse: Matrix4, point: Vector3, target = new Vector3()) {
  const j = pose.get(bone)!
  return target.copy(point).applyMatrix4(restInverse).applyMatrix4(m.compose(j.position, j.quaternion, j.scale))
}

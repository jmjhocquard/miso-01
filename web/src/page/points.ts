import { MathUtils, Vector3 } from 'three'
import { Rig, type ShotId } from '../stage/camera'

/** Where a point of him lies in a picture that tools/stills.mjs took with this camera, in shares of the picture. For lines that have to end on him; worked out while the page is built. */
export function pointIn(shot: ShotId, at: [number, number, number], size = 0.6): { x: number; y: number } {
  const rig = new Rig(shot)
  rig.resize(1000, 1000)
  rig.to({ size, x: 0, y: 0 }, true)
  rig.camera.updateMatrixWorld()
  const p = new Vector3(...at).applyAxisAngle(new Vector3(0, 1, 0), MathUtils.degToRad(rig.turn)).project(rig.camera)
  return { x: (p.x + 1) / 2, y: (1 - p.y) / 2 }
}

import type { ShotId } from '../stage/camera'
import type { Look } from '../stage/character'
import { LIGHTS as LAMPS } from '../stage/room'

export const LIGHTS = LAMPS.map((l) => ({ id: l.id, name: l.name.toLowerCase() }))
export const SPEEDS = [{ id: '1', name: 'full', x: 1 }, { id: '0.5', name: 'half', x: 0.5 }, { id: '0.2', name: 'a fifth of his', x: 0.2 }]
export const LOOKS: { id: Look; name: string; remark: string }[] = [
  { id: 'finished', name: 'finished', remark: '' },
  { id: 'clay', name: 'in clay', remark: 'No paint, no gloss. What is left is the sculpture.' },
  { id: 'mesh', name: 'as a mesh', remark: 'The mesh of this page. The Blender scene holds the clean quads it was made from.' },
  { id: 'bones', name: 'with his bones', remark: '75 bones. Eight for the stalk, six for what floats in the soup, two for the pod.' },
]
export const VIEWS: { id: ShotId; name: string; remark: string }[] = [
  { id: 'studio', name: 'his good side', remark: '' },
  { id: 'face', name: 'up close', remark: 'Two real lids to each eye. The one under the glaze hangs lower, always.' },
  { id: 'ladle', name: 'the ladle', remark: 'One soybean, loose. It rolls to the low side and leaves when he jumps.' },
  { id: 'floor', name: 'the floor', remark: 'No feet. One ring of bare clay, a little round at the edge: that is what he walks on.' },
  { id: 'side', name: 'the side', remark: 'Mostly bath.' },
  { id: 'back', name: 'behind', remark: 'The glaze runs down his back in one stripe. The bowl is signed.' },
]

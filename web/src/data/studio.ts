import type { ShotId } from '../stage/camera'
import type { Look } from '../stage/character'
import type { JointId, Values } from '../stage/strings'
import type { ClipId } from './clips'

export const SPEEDS = [{ id: '0.25', name: 'Quarter' }, { id: '0.5', name: 'Half' }, { id: '1', name: 'Full' }, { id: '1.5', name: 'Hasty' }]
export const VIEWS: { id: ShotId; name: string; key: string }[] = [
  { id: 'studio', name: 'As he sits', key: '1' },
  { id: 'front', name: 'Front', key: '2' },
  { id: 'left', name: 'His left', key: '3' },
  { id: 'right', name: 'His right', key: '4' },
  { id: 'behind', name: 'Behind', key: '5' },
  { id: 'top', name: 'Above', key: '6' },
  { id: 'face', name: 'His face', key: '7' },
  { id: 'ladle', name: 'The ladle', key: '8' },
  { id: 'floor', name: 'The foot', key: '9' },
]
export const LOOKS: { id: Look; name: string; remark: string }[] = [
  { id: 'finished', name: 'Finished', remark: 'As he would like to be seen.' },
  { id: 'clay', name: 'Clay', remark: 'No paint, no gloss. What is left is the sculpture.' },
  { id: 'mesh', name: 'Wire', remark: 'The triangles of this very model. The Blender scene holds the clean quads they were cut from.' },
  { id: 'normals', name: 'Normals', remark: 'Which way every point faces, as colour. Seams and dents would show here first.' },
  { id: 'bones', name: 'Bones', remark: 'The skeleton that arrived with the file, moved by the clip that is playing now.' },
  { id: 'part', name: 'Materials', remark: 'One material as it is, the rest in clay. Choose which.' },
  { id: 'layout', name: 'Layout', remark: 'How his skin was cut open and laid flat. Even squares mean nothing is stretched.' },
  { id: 'shares', name: 'Shares', remark: 'His maps hold no colours. They hold how much of his second and third colour belongs where, and where it is shady. So six baths cost one download.' },
  { id: 'edge', name: 'Glaze edge', remark: 'Grey is the distance to the edge of the red. It stays sharp however close you come.' },
  { id: 'trails', name: 'Trails', remark: 'The way of ladle, left hand and crown, one dot for each frame. Close dots are slow, wide ones fast.' },
]
/** Joints in the pose lab, and what a finger that drags them pulls: sideways, up. */
export const JOINTS: { id: JointId; name: string; across?: [string, number]; up?: [string, number]; note: string }[] = [
  { id: 'body', name: 'Body', across: ['lean', 1], up: ['rise', 1], note: 'All of him turns in the bowl. These five share the room between him and the rim: more of one leaves less for the others.' },
  { id: 'stalk', name: 'Stalk', across: ['sway', 1], up: ['dip', -1], note: 'Eight joints that bend as one.' },
  { id: 'ladle', name: 'Ladle', across: ['swing', 1], up: ['spill', -1], note: 'Hangs from the stalk. The bean stays in it.' },
  { id: 'hand_L', name: 'Left hand', across: ['wave_L', 1], up: ['lift_L', 1], note: 'Goes from the rim into the air on one way, the one that was tested against the bowl.' },
  { id: 'hand_R', name: 'Right hand', across: ['wave_R', -1], up: ['lift_R', 1], note: 'It does not like to let go of the rim. Here it has to.' },
  { id: 'eyes', name: 'Eyes', across: ['look_x', 1], up: ['look_y', 1], note: 'Two eyeballs behind real lids. The lids follow the eyes a little.' },
  { id: 'mouth', name: 'Mouth', across: ['smile', 1], up: ['mouth', -1], note: 'Four bones in the lips. There are no morph targets in him.' },
  { id: 'bowl', name: 'Bowl', across: ['turn', 1], up: ['nod', -1], note: 'Rocks on the edge of its foot. The soup answers by itself.' },
]
export const POSES: { id: string; name: string; values: Values }[] = [
  { id: 'ease', name: 'At ease', values: {} },
  { id: 'hello', name: 'Hello', values: { lift_L: 1, wave_L: 14, twist: -10, lid_L: -0.15, lid_R: 0, look_x: -0.3, look_y: 0.1, smile: 0.7, open_L: 0.3 } },
  { id: 'under', name: 'Under', values: { rise: -0.034, lid_L: 0.35, lid_R: 0.55, under: 0.4, sway: 6, look_y: 0.08 } },
  { id: 'what', name: 'What was that', values: { rise: 0.036, lid_L: -0.45, lid_R: -0.3, under: -0.5, look_x: 0.36, look_y: 0.16, mouth: 0.55, sway: -14, open_R: 0.6 } },
  { id: 'proud', name: 'Rather proud', values: { puff: 0.035, bow: -1.6, lid_L: 0.6, lid_R: 0.7, smile: 0.8, sway: -16, look_y: -0.08 } },
  { id: 'sorry', name: 'Sorry', values: { bow: 5, smile: -0.8, look_y: -0.14, lid_L: 0.35, lid_R: 0.4, sway: 20, dip: 10, swing: -6 } },
  { id: 'suspicious', name: 'Suspicious', values: { twist: -9, lean: 1.6, look_x: -0.42, lid_L: 0.42, lid_R: 0.5, under: 0.7, smile: -0.35, curl: 14 } },
  { id: 'asleep', name: 'Asleep', values: { rise: -0.02, lean: -2, lid_L: 1, lid_R: 1, under: 0.5, sway: 22, swing: -10, mouth: 0.12 } },
  { id: 'hands-up', name: 'Hands up', values: { lift_L: 1, lift_R: 1, lid_L: -0.35, lid_R: -0.25, mouth: 0.4, look_y: 0.12, open_L: 0.6, open_R: 0.6, rise: 0.02 } },
]
export const GROUNDS: { id: string; name: string; colour: string }[] = [
  { id: 'own', name: 'His own', colour: '' },
  { id: 'shell', name: 'Shell', colour: '#EFE6D2' },
  { id: 'amber', name: 'Amber', colour: '#DDA53C' },
  { id: 'lacquer', name: 'Lacquer', colour: '#A92F14' },
  { id: 'olive', name: 'Olive', colour: '#5A6321' },
  { id: 'stone', name: 'Stone', colour: '#8C8A83' },
  { id: 'night', name: 'Night', colour: '#0B1413' },
]
/** What a finger on a part of him sets off. */
export const TOUCH: Record<string, ClipId> = { body: 'startle', ladle: 'lost-bean', hand_L: 'greet', hand_R: 'cheer', bowl: 'groove' }
/** What the materials are called outside of the file. */
export const PARTS: Record<string, string> = {
  skin: 'Skin and dip', bowl: 'Bowl', broth: 'Broth', drops: 'Drops', garnish: 'What floats', ladle: 'Ladle', stub: 'Handle', lash: 'Cord', bean: 'Bean', pod: 'Pod', eye_white: 'Eye', iris: 'Iris', pupil: 'Pupil',
}
/** Ink or shell, whichever can be read on this colour. */
export function typeOn(hex: string): string {
  const light = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)).reduce((a, c, i) => a + c * [0.2126, 0.7152, 0.0722][i], 0)
  return (0.8 + 0.05) / (light + 0.05) > (light + 0.05) / (0.008 + 0.05) ? '#EFE6D2' : '#20140F'
}

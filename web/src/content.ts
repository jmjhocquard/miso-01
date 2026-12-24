import type { View } from './logic/orbit'

/** Vinyl, paint and wall colours of one edition. Names follow the parts of the toy. */
export interface Edition {
  id: string
  name: string
  note: string
  skin: string
  paint: string
  leaf: string
  leafDark: string
  leafTip: string
  iris: string
  ink: string
  /** Mouth and lash lines, where the ink would vanish on dark vinyl. */
  line?: string
  white: string
  bean: string
  resin: string
  wall: string
  floor: string
}

export const EDITIONS: Edition[] = [
  {
    id: 'white-miso', name: 'White miso', note: 'The original colours.',
    skin: '#F1E3C6', paint: '#E2661F', leaf: '#6B7038', leafDark: '#4C5128', leafTip: '#A9A344', iris: '#D98A1E', ink: '#2E1F16', white: '#FFF6E4', bean: '#E9C98A',
    resin: '#F2A32B', wall: '#C3CFD6', floor: '#B4C1C9',
  },
  {
    id: 'red-miso', name: 'Red miso', note: 'Aged for three summers.',
    skin: '#A93B24', paint: '#F3D9B0', leaf: '#3E4A2C', leafDark: '#2A331F', leafTip: '#7C8240', iris: '#E9A23B', ink: '#24110D', white: '#FFF3DF', bean: '#EBCF9A',
    resin: '#F0B24A', wall: '#E9BFA6', floor: '#DDAE94',
  },
  {
    id: 'edamame', name: 'Edamame', note: 'Picked early, still green.',
    skin: '#C5D48C', paint: '#2F6B4A', leaf: '#F08A8A', leafDark: '#C75F66', leafTip: '#F8C1AE', iris: '#E7A22F', ink: '#17302A', white: '#FBFCEB', bean: '#9CBF5A',
    resin: '#8CC7A1', wall: '#F2D9CF', floor: '#E6C8BC',
  },
  {
    id: 'black-garlic', name: 'Black garlic', note: 'Forty days in the warm.',
    skin: '#2E2833', paint: '#8E6BB8', leaf: '#C9A24B', leafDark: '#8F6E2B', leafTip: '#EBD28A', iris: '#E7B23F', ink: '#120E15', line: '#8468A8', white: '#F4EDE4', bean: '#D9C6A2',
    resin: '#B79AE0', wall: '#A9A0B8', floor: '#978DA8',
  },
  {
    id: 'umeboshi', name: 'Umeboshi', note: 'The sour one.',
    skin: '#F4C9C6', paint: '#C2264B', leaf: '#4B7F86', leafDark: '#2F5A62', leafTip: '#8FC0BE', iris: '#5FA38C', ink: '#2B1420', white: '#FFF7F2', bean: '#F0D8B0',
    resin: '#F07E7B', wall: '#BFD6D3', floor: '#AFC8C5',
  },
]

/** What MISO can do. `frames` cuts a beat out of the six-second loop (24 frames a second). */
export type Act =
  | { id: string; name: string; hint: string; kind: 'loop'; lid: number }
  | { id: string; name: string; hint: string; kind: 'beat'; frames: [number, number]; lid: number }
  | { id: string; name: string; hint: string; kind: 'pose'; clip: string; lid: number }

export const MOTION: Act[] = [
  { id: 'nod', name: 'Nod off', hint: 'The whole six-second loop', kind: 'loop', lid: 0.78 },
  { id: 'bonk', name: 'Bonk', hint: 'The ladle swings down on its own head', kind: 'beat', frames: [24, 57], lid: 1 },
  { id: 'jump', name: 'Jump', hint: 'The bean leaves the bowl', kind: 'beat', frames: [57, 90], lid: 0 },
  { id: 'yawn', name: 'Yawn', hint: 'A long one', kind: 'beat', frames: [106, 132], lid: 0.9 },
]

export const POSES: Act[] = [
  { id: 'hero', name: 'Hand on belly', hint: 'How it stands next to its box', kind: 'pose', clip: 'POSE_Hero', lid: 0.45 },
  { id: 'neutral', name: 'Stand still', hint: 'As it comes out of the mould', kind: 'pose', clip: 'POSE_Neutral', lid: 0.45 },
  { id: 'lean', name: 'Lean', hint: 'Weight on one foot', kind: 'pose', clip: 'POSE_Test_WeightShift', lid: 0.2 },
  { id: 'crouch', name: 'Crouch', hint: 'Squashed, volume kept', kind: 'pose', clip: 'POSE_Test_Crouch', lid: 0.7 },
  { id: 'air', name: 'Mid-air', hint: 'Stretched, soles showing', kind: 'pose', clip: 'POSE_Test_Airborne', lid: 0 },
  { id: 'arms', name: 'Arms up', hint: 'Everything raised, eyes shut', kind: 'pose', clip: 'POSE_Test_ArmsUp_Blink', lid: 1 },
]

export interface Face {
  id: string
  name: string
  clip: string | null
  lid: number
}
export const FACES: Face[] = [
  { id: 'own', name: 'As posed', clip: null, lid: 0.45 },
  { id: 'sleepy', name: 'Sleepy', clip: 'FACE_Sleepy', lid: 0.55 },
  { id: 'side', name: 'Side-eye', clip: 'FACE_SideEye', lid: 0.48 },
  { id: 'awake', name: 'Awake', clip: 'FACE_Awake', lid: 0.12 },
  { id: 'startled', name: 'Startled', clip: 'FACE_Startled', lid: 0 },
  { id: 'yawning', name: 'Yawning', clip: 'FACE_Yawn', lid: 0.9 },
  { id: 'asleep', name: 'Asleep', clip: 'FACE_Asleep', lid: 1 },
]

export interface Light {
  id: string
  name: string
}
export const LIGHTS: Light[] = [
  { id: 'studio', name: 'Studio' },
  { id: 'window', name: 'Window' },
  { id: 'night', name: 'Night' },
]

const deg = Math.PI / 180
// Scene units: the toy is one unit tall and stands on y = 0, facing +z. The ladle hangs on +x.
export const HOME: View = { azimuth: 6 * deg, polar: 3 * deg, distance: 4.3, x: 0.04, y: 0.5, z: 0 }

/** Parts worth a closer look: what you see and why it is made like that. */
export interface Part {
  id: string
  name: string
  text: string
  view: View
  /** Bone that the camera target follows, so close-ups stay on the part in every pose. */
  bone: string
  pose: string
}
export const PARTS: Part[] = [
  {
    id: 'ladle', name: 'Ladle and bean', bone: 'bowl', pose: 'hero',
    text: 'The stalk of the garlic bulb grows into a ladle of honey-coloured resin. It holds one soybean, which is loose: when MISO jumps, the bean does too.',
    view: { azimuth: 24 * deg, polar: 24 * deg, distance: 1.35, x: 0.33, y: 0.85, z: 0.14 },
  },
  {
    id: 'lids', name: 'Eyelids', bone: 'head', pose: 'hero',
    text: 'Each eye has two real lids, orange on the painted side and cream on the other. The upper lid shuts against the lower one along a printed lash line, so a closed eye is a single calm arc.',
    view: { azimuth: -8 * deg, polar: 2 * deg, distance: 1.55, x: -0.02, y: 0.6, z: 0.2 },
  },
  {
    id: 'hands', name: 'Hands', bone: 'mittL', pose: 'neutral',
    text: 'Three cloves and a thumb. The hands are bulbs of garlic with the skin still tight between the fingers, closed at the wrist by a rolled cuff.',
    view: { azimuth: 16 * deg, polar: 6 * deg, distance: 1.05, x: 0.37, y: 0.2, z: 0.05 },
  },
  {
    id: 'hoop', name: 'Barrel hoop', bone: 'body', pose: 'neutral',
    text: 'Miso ages in cedar barrels held together by braided bamboo. MISO wears the hoop as a belt, a little crooked, and the belly settles over it.',
    view: { azimuth: -14 * deg, polar: 8 * deg, distance: 1.4, x: 0, y: 0.24, z: 0.12 },
  },
  {
    id: 'clogs', name: 'Clogs', bone: 'root', pose: 'neutral',
    text: 'Bulb-toed clogs with two pinches each and a separate cream sole. The left heel stays blank, the right one carries the number of the series.',
    view: { azimuth: 208 * deg, polar: 5 * deg, distance: 1.35, x: -0.05, y: 0.09, z: 0 },
  },
  {
    id: 'soles', name: 'Under the soles', bone: 'root', pose: 'air',
    text: 'Turn a good toy over and there is something to find. Each sole has an arch, a heel pad and a small ladle pressed into the vinyl.',
    view: { azimuth: 12 * deg, polar: -50 * deg, distance: 1.42, x: -0.05, y: 0.34, z: -0.04 },
  },
  {
    id: 'mark', name: "Maker's mark", bone: 'body', pose: 'neutral',
    text: 'The back carries the mark: a ladle in profile with one bean looking over the rim. The dip of orange paint has run down the back of the head and been left there.',
    view: { azimuth: 183 * deg, polar: 6 * deg, distance: 2.35, x: 0, y: 0.52, z: 0 },
  },
]

export const BOX_VIEW: View = { azimuth: 2 * deg, polar: 7 * deg, distance: 5.6, x: -0.42, y: 0.52, z: -0.2 }
export const BOX_OPEN_VIEW: View = { azimuth: 10 * deg, polar: 48 * deg, distance: 5.4, x: -0.5, y: 0.52, z: -0.3 }

/** Pictures of the finished toy. `w` and `h` are the pixels of the full-size file in the release. */
export interface Shot {
  file: string
  w: number
  h: number
  alt: string
  caption: string
}
export const GALLERY: Record<string, Shot> = {
  hero: { file: 'hero', w: 2560, h: 3200, alt: 'MISO from the front left, one hand on its belly, looking sideways with half-shut eyes', caption: 'Hand on belly, not impressed.' },
  packshot: { file: 'packshot', w: 3072, h: 1920, alt: 'MISO glancing sideways at its olive carton, which shows one large half-shut eye wrapped round the corner', caption: 'Eyeing its own carton. Both are drawn, modelled and lettered from scratch.' },
  ladle: { file: 'detail_ladle', w: 1920, h: 1920, alt: 'Close-up of the honey-coloured resin ladle with one soybean inside', caption: 'The ladle is honey-coloured resin. The bean is loose.' },
  face: { file: 'detail_face', w: 1920, h: 1920, alt: 'Close-up of the face: orange paint over one eye, printed lash lines, three green freckles', caption: 'Paint over one eye, three spring onion freckles under the other.' },
  handL: { file: 'detail_hand_open', w: 1920, h: 1920, alt: 'Close-up of the open hand with three rounded fingers, a thumb and a rolled cuff', caption: 'Three cloves and a thumb.' },
  handR: { file: 'detail_hand_belly', w: 1920, h: 1920, alt: 'Close-up of the other hand resting on the belly above the braided hoop', caption: 'The other hand rests on the belly.' },
  feet: { file: 'detail_feet', w: 2400, h: 1500, alt: 'Close-up of the two orange clogs with pinched toes and cream soles', caption: 'Bulb-toed clogs, two pinches each.' },
  soles: { file: 'detail_soles', w: 2400, h: 1500, alt: 'The soles from below: an arch, a heel pad and a small ladle pressed into each', caption: 'The soles, for people who turn toys over.' },
  back: { file: 'detail_back', w: 1920, h: 1920, alt: 'The back: a drip of orange paint and a printed ladle mark above the hoop', caption: 'The paint ran down the back and was left there.' },
}
export const TURN: Shot[] = ['front', 'three_quarter', 'side', 'back'].map((v) => ({
  file: `turn_${v}`, w: 1280, h: 1600, alt: `MISO standing still, ${v.replace('_', ' ')} view`, caption: v === 'three_quarter' ? 'Three-quarter' : v[0].toUpperCase() + v.slice(1),
}))

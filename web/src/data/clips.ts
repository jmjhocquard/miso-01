/** `still`: the moment that tells the clip, for the pictures without 3D and for those who asked for less movement. */
/** What he does. The clips live in the model; names, lines and what can be learnt from a clip live here. */
export interface Clip { id: ClipId; clip: string; name: string; line: string; frames: number; still?: { frame: number; alt: string } }
export type ClipId = 'soak' | 'rock' | 'sink' | 'startle' | 'greet' | 'closer' | 'make-room' | 'turn-away' | 'hop' | 'serve' | 'dip' | 'lost-bean'
export const FPS = 24
export const CLIPS: Clip[] = [
  { id: 'soak', clip: 'Soak', name: 'Soaks', line: 'Breathes. Notices you. Has nothing to add.', frames: 192 },
  { id: 'sink', clip: 'Sink', name: 'Sinks', line: 'Down to the lids, then one eye, to see if you are still there.', frames: 96, still: { frame: 70, alt: 'MISO, sunk to his lids. One eye is open.' } },
  { id: 'startle', clip: 'Startle', name: 'Startles', line: 'All of him leaves the soup. Dignity comes back last.', frames: 72, still: { frame: 12, alt: 'MISO has shot up out of the soup, eyes wide. His bean is in the air above the ladle.' } },
  { id: 'make-room', clip: 'MakeRoom', name: 'Makes room', line: 'No feet. He walks the bowl from edge to edge, as you would a heavy jar. Then thinks about it.', frames: 168 },
  { id: 'closer', clip: 'Closer', name: 'Comes closer', line: 'Remembers halfway that he is carrying soup.', frames: 156 },
  { id: 'hop', clip: 'Hop', name: 'Hops', line: 'Nobody asked for it.', frames: 108, still: { frame: 26, alt: 'MISO and his bowl, a little above the table.' } },
  { id: 'greet', clip: 'Greet', name: 'Greets', line: 'One hand. The other has the rim.', frames: 96, still: { frame: 36, alt: 'MISO has one hand up. The other holds the rim.' } },
  { id: 'dip', clip: 'Dip', name: 'Tests the water', line: 'One finger first. Then he shakes it dry. It is right.', frames: 132, still: { frame: 50, alt: 'MISO dips a finger into the soup and looks at it.' } },
  { id: 'rock', clip: 'Rock', name: 'Rocks himself', line: 'Very nearly nods off.', frames: 156 },
  { id: 'turn-away', clip: 'TurnAway', name: 'Turns away', line: 'Nothing personal.', frames: 144 },
  { id: 'serve', clip: 'Serve', name: 'Serves', line: 'One bean. He means it.', frames: 120 },
  { id: 'lost-bean', clip: 'LostBean', name: 'Loses the bean', line: 'And tosses it back without a word.', frames: 120, still: { frame: 70, alt: 'MISO watches his bean fly back towards the ladle.' } },
]
/** Told in the page, one after the other. The others have their own scene, or wait in the studio. */
export const TOLD: Clip[] = CLIPS.filter((c) => !['make-room', 'serve', 'closer', 'rock', 'turn-away'].includes(c.id))
export const clipOf = (id: string) => CLIPS.find((c) => c.id === id) ?? CLIPS[0]

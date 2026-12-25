/** `still`: the moment that tells the clip, for the pictures without 3D and for those who asked for less movement. */
/** What he does. The clips live in the model; names, lines and what can be learnt from a clip live here. */
export interface Clip { id: ClipId; clip: string; name: string; line: string; frames: number; still?: { frame: number; alt: string } }
export type ClipId = 'soak' | 'rock' | 'sink' | 'startle' | 'greet' | 'closer' | 'make-room' | 'turn-away' | 'hop' | 'serve' | 'dip' | 'lost-bean'
  | 'wonder' | 'nap' | 'stretch' | 'groove' | 'cheer' | 'sulk'
export const FPS = 24
export const CLIPS: Clip[] = [
  { id: 'soak', clip: 'Soak', name: 'Soaks', line: 'Breathes. Notices you. Has nothing to add.', frames: 192 },
  { id: 'sink', clip: 'Sink', name: 'Sinks', line: 'Down to the lip, then one eye, to see if you are still there.', frames: 96, still: { frame: 70, alt: 'MISO, sunk to his lower lip. One eye is open.' } },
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
  { id: 'wonder', clip: 'Wonder', name: 'Wonders', line: 'Something moved in the soup. It was him.', frames: 132, still: { frame: 50, alt: 'MISO looks into his soup with his head to one side.' } },
  { id: 'nap', clip: 'Nap', name: 'Nods off', line: 'Only resting his eyes. Both of them.', frames: 192, still: { frame: 100, alt: 'MISO asleep in his soup, ladle hanging.' } },
  { id: 'stretch', clip: 'Stretch', name: 'Stretches', line: 'A long one, with a yawn at the end. The bowl is not consulted.', frames: 120, still: { frame: 46, alt: 'MISO yawns, one arm stretched up.' } },
  { id: 'groove', clip: 'Groove', name: 'Grooves', line: 'Nobody hears the music but him.', frames: 120, still: { frame: 40, alt: 'MISO rocks his bowl on its edge, eyes shut, the ladle swinging.' } },
  { id: 'cheer', clip: 'Cheer', name: 'Cheers', line: 'It went well. Then he notices that you are looking.', frames: 96, still: { frame: 35, alt: 'MISO throws one hand and his ladle up.' } },
  { id: 'sulk', clip: 'Sulk', name: 'Sulks', line: 'You know what you did.', frames: 168, still: { frame: 112, alt: 'MISO has turned his back on you, ladle hanging, and looks over his shoulder.' } },
]
export const clipOf = (id: string) => CLIPS.find((c) => c.id === id) ?? CLIPS[0]

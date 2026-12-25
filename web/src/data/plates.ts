export interface PlateData { file: string; alt: string; title?: string; text: string; ratio?: number; sizes?: string }

/** Four surfaces, path-traced. */
export const MATTER: PlateData[] = [
  { file: 'matter-dip.jpg', title: 'The dip.', text: 'The red is glaze, not paint. Where it runs thin it turns orange, and it stops where he pulled his face away.', alt: 'Close view of the edge between red glaze and pale skin, running down through one half-closed eye.', sizes: '100vw' },
  { file: 'matter-rim.jpg', title: 'The rim.', text: 'Stoneware under a red glaze. It runs thin on the lip and shows the brown clay, right where his hand rests.', alt: 'His hand on the rim of the red glazed bowl, where the glaze thins to brown.' },
  { file: 'matter-broth.jpg', title: 'The broth.', text: 'Miso never quite settles: a slow cloud, tofu, leek, a little seaweed. It comes up when he goes down.', alt: 'Close view from his side: light on cloudy amber broth, with a cube of tofu and two leek rings, his hand on the rim.' },
  { file: 'matter-cord.jpg', title: 'The cord.', text: 'A few turns of plain cord hold the ladle. Nobody has asked what happens without it.', alt: 'Pale cord wound around the red stalk above an amber ladle with a soybean.' },
]
export const MAKING: PlateData[] = [
  { file: 'making-silhouettes.png', ratio: 2.6, title: 'Six candidates.', text: 'Judged as flat black shapes, at the size of a stamp. All of them still had legs.', alt: 'Six black silhouettes of early figures in a row, each with a curved stalk, a ladle, two arms and two legs.' },
  { file: 'making-cage.jpg', ratio: 1, title: 'One skin.', text: 'Bulb, stalk, arms and hands are a single closed surface. 15,954 quads with the bowl and everything in it, and not one triangle.', alt: 'The figure as a clay model with its polygon lines drawn over it.' },
  { file: 'making-bones.jpg', ratio: 1, title: 'Seventy-five bones.', text: 'And ninety-seven more that only help. The ladle hangs from eight of them like a rod with a fish on it.', alt: 'The skeleton of the figure inside a pale transparent body.' },
  { file: 'making-poses.jpg', ratio: 1.9, title: 'Bad weather.', text: 'Arms up, wrung, startled, bent double. If the skin holds here, it holds.', alt: 'Six hard test poses of the clay model.' },
  { file: 'making-final.jpg', ratio: 0.8, title: 'And in.', text: 'Twelve clips, 1,560 frames, each one checked for fingers in stoneware.', alt: 'The finished figure in colour.' },
]
export const GALLERY: PlateData[] = [
  { file: 'plate-visitor.jpg', text: 'Visitor, ten past nine', alt: 'MISO turns his head and looks straight at you, eyelids low.', sizes: '(max-width: 760px) 92vw, 66vw' },
  { file: 'plate-sunk.jpg', text: 'The water is right', alt: 'Sunk to the eyelids in his broth, one eye a little open.' },
  { file: 'plate-back.jpg', text: 'He signs his bowls', alt: 'From behind: the red stripe down his back and the mark 01 on the bowl.' },
  { file: 'plate-garlic.jpg', text: 'Black garlic', alt: 'The black garlic edition in front of mustard yellow: dark skin, ivory half face.', sizes: '(max-width: 760px) 92vw, 60vw' },
  { file: 'plate-offer.jpg', text: 'One bean', alt: 'He leans out of the bowl and holds the ladle with the bean towards you.' },
  { file: 'plate-white.jpg', text: 'White miso', alt: 'The white miso edition in front of terracotta: cream skin, indigo half face.' },
  { file: 'plate-startled.jpg', text: 'Something moved', alt: 'He has shot up out of the soup, the bean hangs in the air over the ladle.' },
  { file: 'plate-bisque.jpg', text: 'Bisque, unglazed', alt: 'The bisque edition: the whole figure in tones of raw clay.', sizes: '(max-width: 760px) 92vw, 60vw' },
  { file: 'plate-edamame.jpg', text: 'Edamame, testing the water', alt: 'The edamame edition in front of pink: green skin, dark green half face, indigo bowl, one finger in the broth.' },
]

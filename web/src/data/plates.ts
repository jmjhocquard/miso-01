export interface PlateData { file: string; alt: string; title?: string; text: string; ratio?: number; sizes?: string }

/** Four surfaces, path-traced. */
export const MATTER: PlateData[] = [
  { file: 'matter-dip.jpg', title: 'The dip.', text: 'The red is glaze, not paint. Where it runs thin it turns orange, and it stops where he pulled his face away.', alt: 'Close view of the edge between red glaze and pale skin, running down through one half-closed eye.', sizes: '100vw' },
  { file: 'matter-rim.jpg', title: 'The rim.', text: 'Stoneware under a red glaze. It runs thin on the lip and shows the brown clay, right where his hand rests.', alt: 'His hand on the rim of the red glazed bowl, where the glaze thins to brown.' },
  { file: 'matter-broth.jpg', title: 'The broth.', text: 'Miso never quite settles: a slow cloud, tofu, leek, a little seaweed. It comes up when he goes down.', alt: 'Close view from his side: light on cloudy amber broth, with a cube of tofu and two leek rings, his hand on the rim.' },
  { file: 'matter-cord.jpg', title: 'The cord.', text: 'A few turns of plain cord hold the ladle. Nobody has asked what happens without it.', alt: 'Pale cord wound around the red stalk above an amber ladle with a soybean.' },
]
/** The box, and him beside it. */
export const BOX: PlateData[] = [
  { file: 'box-both.jpg', text: 'One eye, folded round the corner, so he can keep watch on two shelves.', alt: 'An olive green box with a cream lid. A huge half-closed eye is folded round its front corner, beside the word MISO 01. MISO sits next to it in his bowl and looks at it.', sizes: '100vw' },
  { file: 'box-back.jpg', text: 'The back. He is facing the other way.', alt: 'The back of the box: MISO drawn from behind, next to the words: He is facing the other way. The side lists everything he does.' },
  { file: 'box-open.jpg', text: 'Knock before opening.', alt: 'The box stands open, its lid leans against it. MISO sits beside it with one hand up.' },
]
/** The eight that hang on the first page. The other four are in the download. */
export const GALLERY: PlateData[] = [
  { file: 'plate-visitor.jpg', text: 'Visitor, ten past nine', alt: 'MISO turns his head and looks straight at you, eyelids low.', sizes: '(max-width: 760px) 92vw, 66vw' },
  { file: 'plate-sunk.jpg', text: 'The water is right', alt: 'Sunk to his lower lip in his broth, one eye a little open.' },
  { file: 'plate-back.jpg', text: 'He signs his bowls', alt: 'From behind: the red stripe down his back and the mark 01 on the bowl.' },
  { file: 'plate-garlic.jpg', text: 'Black garlic', alt: 'The black garlic edition in front of mustard yellow: dark skin, ivory half face.', sizes: '(max-width: 760px) 92vw, 60vw' },
  { file: 'plate-offer.jpg', text: 'One bean', alt: 'He leans out of the bowl and holds the ladle with the bean towards you.' },
  { file: 'plate-startled.jpg', text: 'Something moved', alt: 'He has shot up out of the soup, the bean hangs in the air over the ladle.' },
  { file: 'plate-kabocha.jpg', text: 'Kabocha, pleased with something', alt: 'The kabocha edition in front of dark blue: orange skin, green half face, cream bowl. One fist is up.', sizes: '(max-width: 760px) 92vw, 60vw' },
  { file: 'plate-sulk.jpg', text: 'You know what you did', alt: 'He has turned his bowl away, lets his ladle hang and looks over his shoulder.' },
]

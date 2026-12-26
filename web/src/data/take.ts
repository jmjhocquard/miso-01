import facts from './take.json'
/** What can be taken away. Sizes and checksums come from the files themselves (scripts/build/zips.py). */
export interface Item { id: string; name: string; what: string; inside: string[]; opens: string; format: string; href: string; first?: boolean; size: string; sha256: string }
const RELEASE = 'https://github.com/jmjhocquard/miso-01/releases/download/v4.0.0/'
const sizes = facts as Record<string, { bytes: number; sha256: string }>
const say = (b: number) => (b >= 1e6 ? `${(b / 1e6).toFixed(b >= 1e7 ? 0 : 1)} MB` : `${Math.round(b / 1000)} KB`)
const list: Omit<Item, 'href' | 'size' | 'sha256'>[] = [
  { id: 'miso-01.glb', name: 'MISO, ready to move', what: 'Him, his blue bowl and all his moves in one file.', inside: ['85,220 triangles for him, 16,576 for the bowl', '96 joints, 70 animations: his 68 moves, a hop out and a hop in', 'Colour, relief and gloss pictures, real size in metres'], opens: 'in any programme that reads glTF 2.0', format: 'GLB', first: true },
  { id: 'miso-01-blender.zip', name: 'The Blender scene', what: 'The same MISO, with handles to pose him yourself.', inside: ['Every move as an action, with marks where a splash happens', 'Handles for hands, elbows, feet, look, lids and stalk', 'Two starting poses, all pictures packed'], opens: 'in Blender 5.3 or newer', format: 'ZIP, BLEND', first: true },
  { id: 'miso-01-bowls.zip', name: 'Eight bowls', what: 'Every bowl as its own model.', inside: ['Eight GLB files with their pictures', '13.7 centimetres across, 6.3 high'], opens: 'in any programme that reads glTF 2.0', format: 'ZIP, GLB' },
  { id: 'miso-01-textures.zip', name: 'Painted surfaces', what: 'The pictures that lie on him and on the bowls.', inside: ['Colour, relief and gloss, 27 pictures', 'A note on what each colour channel means'], opens: 'in any picture or 3D programme', format: 'ZIP, PNG' },
  { id: 'miso-01-wallpapers.zip', name: 'Wallpapers', what: 'Hello by day, soup by night, and the whole shelf.', inside: ['3840 by 2160 for a screen', '1440 by 3120 for a phone', '3200 by 1200 for a very wide one'], opens: 'anywhere', format: 'ZIP, PNG', first: true },
  { id: 'miso-01-pictures.zip', name: 'Pictures', what: 'Details, all eight bowls, and him from four sides.', inside: ['Nineteen pictures made in Blender', 'Up to 2200 pixels wide'], opens: 'anywhere', format: 'ZIP, PNG' },
  { id: 'miso-01-sheet.png', name: 'Character sheet', what: 'Four sides, six moods, his colours, his sizes, his bowls.', inside: ['One page, 3600 by 2700'], opens: 'anywhere', format: 'PNG', first: true },
]
export const TAKE: Item[] = list.map((t) => ({ ...t, href: RELEASE + t.id, size: sizes[t.id] ? say(sizes[t.id].bytes) : '?', sha256: sizes[t.id]?.sha256 ?? '' }))

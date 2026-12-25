/** What he consists of: the point on him where the line ends (three.js space), and where the words stand beside the picture. */
export const PARTS: { name: string; text: string; at: [number, number, number]; side: 'left' | 'right'; row: number }[] = [
  { name: 'A ladle', text: 'It grew there. One bean on board.', at: [0.37, 0.7, 0], side: 'right', row: 1 },
  { name: 'A bulb', text: 'Roughly garlic. It leans, so he leans.', at: [-0.17, 0.52, 0.14], side: 'left', row: 1 },
  { name: 'Two hands', text: 'One keeps the rim. One keeps its distance.', at: [0.265, 0.3, 0.15], side: 'right', row: 2 },
  { name: 'A bowl', text: 'One size too small. He has noticed.', at: [-0.2, 0.14, 0.2], side: 'left', row: 2 },
]

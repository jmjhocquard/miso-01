import list from './editions.json'

export const TONES = ['body', 'warm', 'mark', 'mark_thin', 'lacquer', 'inside', 'clay', 'amber', 'broth', 'cloud', 'cord', 'pod', 'pod_warm', 'soy', 'hilum', 'iris', 'iris_light', 'ink', 'white', 'mouth', 'tofu', 'leek', 'leek_in', 'wakame'] as const
export type Tone = (typeof TONES)[number]
export type Edition = Record<Tone, string> & { id: EditionId; name: string; note: string; ground: string; type: string }
export type EditionId = keyof typeof list
export const EDITIONS = Object.entries(list).map(([id, e]) => ({ id, ...e }) as Edition)
export const editionOf = (id: string) => EDITIONS.find((e) => e.id === id) ?? EDITIONS[0]

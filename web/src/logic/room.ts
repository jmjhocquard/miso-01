/** Colour of the wall under each light, as factors on linear red, green and blue. Kept free of the 3D engine: the page needs it first. */
export const ROOM: Record<string, [number, number, number]> = { studio: [1, 1, 1], window: [1.0, 0.94, 0.85], night: [0.115, 0.135, 0.225] }

const toLinear = (c: number) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)
const toScreen = (c: number) => (c <= 0.0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - 0.055)

/** The wall as the page sees it, and whether text on it has to be light. */
export function roomTone(edition: { wall: string }, light: string): { wall: string; dark: boolean } {
  const rgb = [1, 3, 5].map((i, k) => toLinear(parseInt(edition.wall.slice(i, i + 2), 16) / 255) * ROOM[light][k])
  const hex = rgb.map((c) => Math.round(Math.min(1, toScreen(c)) * 255).toString(16).padStart(2, '0'))
  return { wall: `#${hex.join('')}`, dark: 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2] < 0.18 }
}

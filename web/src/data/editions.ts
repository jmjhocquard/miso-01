import bowls from '../../../scripts/data/editions.json'
import broths from '../../../scripts/data/broths.json'

export interface Bowl { id: string; name: string; line: string; make: string; ground: string; pool: string; ink: string; second: string; inside: string; lip: string; clay: string; coat: number }
export interface Broth { id: string; name: string; line: string; deep: string; cloud: string }
export const BOWLS = bowls as Bowl[]
export const BROTHS = broths as Broth[]
export const bowlOf = (id: string): Bowl => BOWLS.find((b) => b.id === id) ?? BOWLS[0]
export const brothOf = (id: string): Broth => BROTHS.find((b) => b.id === id) ?? BROTHS[1]
/** The colour of the page behind each bowl, and of the writing on it: chosen so that the bowl stands out. */
export const ROOM: Record<string, { ground: string; ink: string }> = {
  ripple: { ground: '#e9b044', ink: '#2a1710' }, barrel: { ground: '#f0dcae', ink: '#4a1f10' }, pod: { ground: '#2f5a3e', ink: '#f3f6e4' }, koji: { ground: '#d8442a', ink: '#fbf5e6' },
  tofu: { ground: '#7fa3c4', ink: '#12233f' }, kabocha: { ground: '#c9dcc0', ink: '#23402c' }, dashi: { ground: '#2f4f74', ink: '#fbf5e6' }, mended: { ground: '#7a3a15', ink: '#fbf0d8' },
}
/** The broth each bowl is served with until somebody chooses another. */
export const SERVED: Record<string, string> = { ripple: 'shinshu', barrel: 'aka', pod: 'shiro', koji: 'hatcho', tofu: 'shiro', kabocha: 'aka', dashi: 'shinshu', mended: 'hatcho' }

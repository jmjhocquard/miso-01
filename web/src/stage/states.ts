import type { ClipId } from '../data/clips'

/** What he is busy with. Described in docs/STATES.md, checked in tests/states.test.ts. */
export type Mode = 'loading' | 'rest' | 'attention' | 'interaction' | 'displacement' | 'presentation' | 'reaction' | 'return'
/** Who asks. A visitor is always heard, the page only when nobody is in the middle of a fright, his own whims only at rest. */
export type Who = 'visitor' | 'story' | 'whim'

export const MODE_OF: Record<ClipId, Mode> = {
  soak: 'rest', rock: 'rest', greet: 'attention', sink: 'interaction', 'lost-bean': 'interaction', dip: 'interaction',
  'make-room': 'displacement', closer: 'displacement', 'turn-away': 'displacement', hop: 'displacement', serve: 'presentation', startle: 'reaction',
  wonder: 'interaction', nap: 'rest', stretch: 'interaction', groove: 'displacement', cheer: 'presentation', sulk: 'interaction',
}
export const RANK: Record<Mode, number> = { loading: 9, return: 8, reaction: 5, displacement: 3, presentation: 3, interaction: 3, attention: 2, rest: 0 }
/** Seconds in which a fright cannot be interrupted. */
export const FRIGHT = 0.6
const WHO: Record<Who, number> = { visitor: 6, story: 4, whim: 0 }

export type Answer =
  /** Starts at once, with a crossfade. */
  | { do: 'play'; clip: ClipId }
  /** The bowl is somewhere else: first home with a hop, the wish is kept. */
  | { do: 'home' }
  /** Kept until he is free. Only the last wish counts. */
  | { do: 'wait' }
  | { do: 'nothing' }

export class Behaviour {
  mode: Mode = 'loading'
  clip: ClipId = 'soak'
  wish: ClipId | null = null

  ready() {
    this.mode = 'rest'
  }
  /** away: the bowl does not stand in its place. since: seconds since the clip began. */
  ask(clip: ClipId, who: Who, since: number, away: boolean): Answer {
    if (this.mode === 'loading') return { do: 'nothing' }
    if (who === 'whim' && (this.clip !== 'soak' || this.mode !== 'rest')) return { do: 'nothing' }
    if (this.mode === 'return') return this.keep(clip)
    // never on top of itself: a visitor who asks again gets it once more when it is over
    if (clip === this.clip && this.mode !== 'reaction') return clip === 'soak' || who !== 'visitor' ? { do: 'nothing' } : this.keep(clip)
    if (this.mode === 'reaction' && clip === 'startle') return since < FRIGHT || who !== 'visitor' ? { do: 'nothing' } : this.keep(clip)
    if (this.mode === 'reaction' && since < FRIGHT) return this.keep(clip)
    if (WHO[who] < RANK[this.mode]) return this.keep(clip)
    if (away) {
      this.wish = clip === 'soak' ? null : clip
      this.mode = 'return'
      this.clip = 'soak'
      return { do: 'home' }
    }
    return this.start(clip)
  }
  private keep(clip: ClipId): Answer {
    this.wish = clip
    return { do: 'wait' }
  }
  private start(clip: ClipId): Answer {
    this.wish = null
    this.clip = clip
    this.mode = MODE_OF[clip]
    return { do: 'play', clip }
  }
  /** A clip has played through, or he is home again. Says what comes next. */
  free(): Answer {
    const next = this.wish ?? 'soak'
    return this.start(next)
  }
  /** Stills, tests and a hand on the slider put him anywhere, without a transition. */
  put(clip: ClipId) {
    this.wish = null
    this.clip = clip
    this.mode = MODE_OF[clip]
  }
}

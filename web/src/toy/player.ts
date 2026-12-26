import { blend, BONES, FPS, moveOf, WIDTH, type Frames, type Happening, type Move, type Spot } from './moves'

export type Who = 'visitor' | 'whim' | 'page'
const MISO = BONES.indexOf('miso') * WIDTH
/** What he does when nobody asks for anything. */
export const REST: Record<Spot, string> = { bath: 'Soak', table: 'Stand', bed: 'Sleep' }
const dry = (s: Spot) => s === 'table'

interface Turn { move: Move; frames: Frames; loop: boolean; who: Who }
/** then: what he goes on with instead of resting. */
export interface Asked { who?: Who; loop?: boolean; then?: string }

/**
 * Decides which one move is on and how the next one begins. One move at a time: a new one takes over from the pose he is in.
 * Every move begins and ends at rest in his bath or on the table, so moves join without a jump.
 */
export class Player {
  readonly pose = new Float32Array(BONES.length * WIDTH)
  now: Turn | null = null
  time = 0
  rate = 1
  paused = false
  onChange: ((t: Turn) => void) | null = null
  private line: Turn[] = []
  private from = new Float32Array(BONES.length * WIDTH)
  private mix = { t: 1, d: 0, arc: 0 }
  private ask = 0

  constructor(private get: (name: string) => Promise<Frames>) {}

  get length() {
    return this.now ? this.now.move.n / FPS : 0
  }
  get resting() {
    return !!this.now && this.now.move.name === REST[this.now.move.start]
  }
  get mixing() {
    return this.mix.t < this.mix.d
  }
  /** Where he is, or where he is about to be if more than half of a way is done. */
  get spot(): Spot {
    const m = this.now?.move
    return !m ? 'bath' : this.time < this.length / 2 ? m.start : m.end
  }
  /** Moves that have to come first. */
  way(to: Spot): string[] {
    return !this.now || dry(this.spot) === dry(to) ? [] : [dry(to) ? 'HopOut' : 'HopIn']
  }
  /** Resolves when the move has begun, or false if something else was asked for meanwhile. */
  async play(name: string, { who = 'visitor', loop, then }: Asked = {}): Promise<boolean> {
    const mine = ++this.ask
    const goal = moveOf(name)
    const names = [...this.way(goal.start), name]
    const main = names.length - 1
    if (then) names.push(then)
    const all = await Promise.all(names.map(this.get))
    if (mine !== this.ask) return false
    // he may have climbed out while the files came
    const first = this.way(goal.start).length === main ? 0 : main
    const turns = names.map((n, i): Turn => ({ move: moveOf(n), frames: all[i], loop: i === main ? (then ? false : (loop ?? goal.loop)) : i > main && moveOf(n).loop, who })).slice(first)
    this.line = turns.slice(1)
    this.paused = false
    this.begin(turns[0])
    return true
  }
  /** Back to what he does when nobody asks. */
  rest(who: Who = 'page') {
    return this.play(REST[this.spot === 'bed' ? 'bath' : this.spot], { who, loop: true })
  }
  private begin(turn: Turn, late = 0) {
    const had = !!this.now
    const settled = had && !this.mixing && this.time >= this.length && this.now!.move.end === turn.move.start
    if (had) this.from.set(this.pose)
    this.now = turn
    this.time = late
    if (had) {
      const to = turn.frames.data
      const far = Math.hypot(this.from[MISO] - to[MISO], this.from[MISO + 1] - to[MISO + 1], this.from[MISO + 2] - to[MISO + 2])
      // a long way is taken as a hop, so that he does not slide or pass through the wall of the bowl
      this.mix = { t: 0, d: settled ? 0.12 : Math.min(0.72, 0.3 + far * 0.5), arc: far > 0.05 ? Math.min(0.42, 0.06 + far * 0.55) : 0 }
    }
    this.write()
    this.onChange?.(turn)
  }
  /** Holds one moment. */
  seek(seconds: number) {
    if (!this.now) return
    this.paused = true
    this.line = []
    this.mix.t = this.mix.d
    this.time = Math.min(this.length, Math.max(0, seconds))
    this.write()
  }
  /** Shows one moment of a move without the way there. */
  async hold(name: string, seconds: number, loop = false): Promise<boolean> {
    const mine = ++this.ask
    const frames = await this.get(name)
    if (mine !== this.ask) return false
    if (this.now?.move.name !== name || this.now.who !== 'visitor') {
      this.now = { move: moveOf(name), frames, loop, who: 'visitor' }
      this.onChange?.(this.now)
    }
    this.seek(seconds)
    return true
  }
  /** Goes on for dt seconds and hands out what happened on the way. */
  step(dt: number, happen: (e: Happening) => void): boolean {
    const now = this.now
    if (!now || this.paused) return false
    const before = this.time
    this.time += dt * this.rate
    this.mix.t += dt
    const end = this.length
    const pass = (a: number, b: number) => { for (const e of now.move.events) if (e.f / FPS > a && e.f / FPS <= b) happen(e) }
    pass(before, Math.min(this.time, end))
    if (this.time >= end) {
      const late = this.time - end
      if (now.loop && now.move.start === now.move.end) {
        this.time = end ? late % end : 0
        pass(-1, this.time)
      } else {
        this.time = end
        this.write()
        const next = this.line.shift()
        if (next) this.begin(next, 0)
        else if (now.loop) void this.play(now.move.name, { who: now.who, loop: true })
        else void this.rest()
      }
    }
    this.write()
    return true
  }
  private write() {
    this.now!.frames.pose(this.time, this.pose)
    if (!this.mixing) return
    const u = this.mix.t / this.mix.d
    const w = u * u * (3 - 2 * u)
    blend(this.from, 0, this.pose, 0, w, this.pose)
    this.pose[MISO + 2] += this.mix.arc * 4 * u * (1 - u)
  }
}

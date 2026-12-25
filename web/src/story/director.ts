import { clipOf, FPS, type ClipId } from '../data/clips'
import { editionOf, type EditionId } from '../data/editions'
import { frameOf, type ShotId } from '../stage/camera'
import type { Stage } from '../stage/stage'
import type { Who } from '../stage/states'
import type { Ground } from './ground'

interface Scene { el: HTMLElement; ground: string; shot: ShotId | null; flat: boolean; act: ClipId | null; rest: ClipId | null }
const FIXED: Record<string, [string, string]> = { shell: ['#efe6d2', '#20140f'], night: ['#0b1413', '#efe6d2'], bark: ['#1c1210', '#efe6d2'] }

/** Second of the sinking clip in which he is lowest. */
const UNDER = 1.9

/** Which scene is on, what he does in it, and which colour is behind him. The only place where scroll, camera, clips and page meet. */
export class Director {
  edition: EditionId = 'red-miso'
  /** False while the studio is open. */
  telling = true
  stage: Stage | null = null
  private scenes: Scene[]
  private tables: HTMLElement[]
  private now: Scene | null = null
  private table: HTMLElement | null = null
  private wait = 0
  /** Tables that are in view. */
  private sight = new Set<HTMLElement>()
  /** A new bath waits until he is under, a nap until he has sunk. Both go by his own time, not by a clock. */
  private repaint = 0
  private nap = false
  /** Held in the moment that tells a scene, because no movement is wanted. */
  private posed = false
  private done = new WeakSet<HTMLElement>()

  constructor(private ground: Ground, private canvas: HTMLCanvasElement, public still: boolean, private onEdition: (id: EditionId) => void) {
    this.scenes = [...document.querySelectorAll<HTMLElement>('[data-scene]')].map((el) => ({
      el, ground: el.dataset.ground ?? 'own', shot: (el.dataset.shot as ShotId) ?? null, flat: 'flat' in el.dataset, act: (el.dataset.act as ClipId) ?? null, rest: (el.dataset.rest as ClipId) ?? null,
    }))
    this.tables = [...document.querySelectorAll<HTMLElement>('[data-table]')]
    // a scene is on when it covers a line a little below the middle of the window
    const eye = new IntersectionObserver((list) => {
      for (const e of list) if (e.isIntersecting) this.enter(this.scenes.find((s) => s.el === e.target)!)
    }, { rootMargin: '-58% 0px -41% 0px' })
    this.scenes.forEach((s) => eye.observe(s.el))
    const seat = new IntersectionObserver((list) => {
      for (const e of list) {
        const t = e.target as HTMLElement
        if (!e.isIntersecting) this.sight.delete(t)
        else {
          this.sight.add(t)
          this.sit(t)
        }
      }
      this.look()
    }, { rootMargin: '-1px 0px 4% 0px' })
    this.tables.forEach((t) => seat.observe(t))
    this.places()
    addEventListener('resize', () => this.places())
  }

  /** The canvas moves to the table that is in view. It is the same picture all the way down the page. */
  private sit(t: HTMLElement) {
    if (this.table !== t) {
      this.table = t
      if (this.telling) t.querySelector('.seat')!.append(this.canvas)
      const s = this.scenes.find((x) => t.contains(x.el))
      if (s && this.telling && !(this.now && t.contains(this.now.el))) this.compose(s, true)
    }
  }
  /** Out of sight nothing is drawn. */
  private look() {
    this.stage?.show(!this.telling || this.sight.size > 0)
  }
  private compose(s: Scene, cut: boolean) {
    if (!this.stage || !s.shot) return
    this.stage.frame(s.shot, cut)
    this.stage.flat(s.flat, cut)
  }
  private colours(s: Scene): [string, string] {
    const e = editionOf(this.edition)
    return FIXED[s.ground] ?? [e.ground, e.type]
  }

  private enter(s: Scene) {
    if (s === this.now) return
    const first = !this.now
    const from = this.now
    this.now = s
    if (!this.telling) return
    this.ground.to(...this.colours(s), first || this.still)
    document.documentElement.dataset.now = s.el.dataset.scene
    const at = this.scenes.indexOf(s)
    this.scenes.forEach((x, i) => {
      x.el.classList.toggle('now', i === at)
      x.el.classList.toggle('gone', i < at)
    })
    clearTimeout(this.wait)
    if (!this.stage || !s.shot) return
    const same = !!from?.shot && this.table?.contains(from.el) && this.table.contains(s.el)
    this.compose(s, !same)
    this.nap = false
    if (from?.rest && this.stage.isPaused && !this.still) this.stage.pause(false)
    this.perform(s)
  }
  private perform(s: Scene) {
    if (this.still) {
      const at = s.rest ? UNDER : s.act && clipOf(s.act).still ? clipOf(s.act).still!.frame / FPS : null
      if (!this.stage?.him) return
      if (at !== null) {
        this.stage.play((s.rest ?? s.act)!, true)
        this.stage.seek(at)
      } else if (this.posed || this.stage.isPaused) this.stage.play('soak', true)
      this.posed = at !== null
      return
    }
    if (s.act) {
      // only for somebody who stays, and never twice for the same way down
      if (this.done.has(s.el)) return
      this.wait = window.setTimeout(() => this.act(s.act!, s.el, 'story'), 420)
    } else if (s.rest) this.wait = window.setTimeout(() => this.sleepIn(s.rest!), 600)
  }
  /** Movement wanted or not. Let go in the middle of a clip, he goes on from there. */
  hold(on: boolean) {
    this.still = on
    if (on || !this.posed) return
    this.posed = false
    if (this.now?.act) this.stage?.pause(false)
  }
  act(id: ClipId, by?: HTMLElement, who: Who = 'visitor') {
    if (!this.stage?.him) return
    if (by) this.done.add(by)
    this.stage.play(id, false, who)
  }
  /** The last scene: he goes under and stays there. */
  private sleepIn(id: ClipId) {
    this.stage?.play(id)
    this.nap = true
  }
  /** After every drawn picture. */
  frame() {
    const him = this.stage?.him
    if (!him) return
    const sunk = him.playing === 'sink' && him.time < 2.3
    // eight seconds: something else came first, and the colour should not wait for ever
    if (this.repaint && ((sunk && him.time >= 1.25) || performance.now() - this.repaint > 8000)) {
      this.repaint = 0
      this.stage!.edition(editionOf(this.edition))
    }
    if (this.nap && sunk && him.time >= UNDER) {
      this.nap = false
      this.stage!.pause(true)
    }
  }

  /** He goes under in one colour and comes up in another. */
  bath(id: EditionId) {
    if (id === this.edition) return
    const e = editionOf(id)
    this.edition = id
    this.onEdition(id)
    if (this.now || !this.telling) {
      const own = !this.telling || (this.now && !FIXED[this.now.ground])
      if (own) this.ground.to(e.ground, e.type, this.still)
    }
    const him = this.stage?.him
    if (!this.stage || !him) return
    this.repaint = 0
    if (this.still || this.stage.isPaused) return this.stage.edition(e, true)
    this.repaint = performance.now()
    if (!(him.playing === 'sink' && him.time < 2.2)) this.stage.play('sink')
  }

  /** Puts everything where the scene in view wants it, for example after the studio. */
  resume() {
    this.telling = true
    this.table?.querySelector('.seat')?.append(this.canvas)
    const s = this.now
    this.now = null
    if (s) {
      this.compose(s, true)
      this.now = s
      this.ground.to(...this.colours(s), this.still)
    }
    this.look()
  }
  begin(stage: Stage) {
    this.stage = stage
    if (this.now?.shot) this.compose(this.now, true)
    this.look()
  }
  /** He has come: now he can do what the scene in view asks of him. */
  arrive() {
    if (this.telling && this.now?.shot) this.perform(this.now)
  }

  /** The still pictures stand exactly where the live figure would. */
  places() {
    for (const s of this.scenes) {
      const p = s.el.querySelector<HTMLElement>('.still')
      if (!p || !s.shot) continue
      const h = this.canvas.clientHeight || innerHeight
      const f = frameOf(s.shot, document.documentElement.clientWidth, h)
      p.style.setProperty('--size', f.size.toFixed(4))
      p.style.setProperty('--x', f.x.toFixed(4))
      p.style.setProperty('--y', f.y.toFixed(4))
    }
  }
}

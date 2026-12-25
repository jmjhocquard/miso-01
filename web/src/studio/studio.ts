import { clipOf, FPS, type ClipId } from '../data/clips'
import { editionOf, type EditionId } from '../data/editions'
import { LOOKS, SPEEDS, VIEWS } from '../data/studio'
import type { ShotId } from '../stage/camera'
import type { Look } from '../stage/character'
import type { LightId } from '../stage/room'
import type { Stage } from '../stage/stage'
import type { Director } from '../story/director'
import type { Ground } from '../story/ground'

const $ = <T extends Element>(q: string) => document.querySelector<T>(q)!

/** The same table without the story: turn him, slow him down, change his bath. */
export class Studio {
  isOpen = false
  private room = $<HTMLElement>('#studio-room')
  private seat = $<HTMLElement>('#studio-seat')
  private desk = $<HTMLElement>('#desk')
  private form = $<HTMLFormElement>('#sentence')
  private hold = $<HTMLButtonElement>('#hold')
  private scrub = $<HTMLInputElement>('#scrub')
  private remark = $<HTMLElement>('#remark')
  private fingers = new Map<number, { x: number; y: number }>()
  /** Where a finger came down, while it may still be a tap. */
  private tap: { x: number; y: number } | null = null
  private back: HTMLElement | null = null
  private scroll = 0
  private look: Look = 'finished'
  private ruler = document.createElement('span')

  constructor(private stage: Stage, private canvas: HTMLCanvasElement, private director: Director, private ground: Ground) {
    this.ruler.style.cssText = 'position:absolute;visibility:hidden;white-space:pre;pointer-events:none'
    this.form.append(this.ruler)
    this.form.addEventListener('change', (e) => this.change(e.target as HTMLSelectElement))
    this.form.addEventListener('submit', (e) => e.preventDefault())
    this.hold.addEventListener('click', () => (this.stage.isPaused ? this.go() : this.wait()))
    $('#again').addEventListener('click', () => this.act(this.value('act') as ClipId))
    this.scrub.addEventListener('input', () => {
      this.keepClip()
      this.stage.seek(+this.scrub.value)
      this.label()
    })
    document.querySelectorAll<HTMLElement>('[data-turn]').forEach((b) => b.addEventListener('click', () => this.stage.orbit(+b.dataset.turn!, 0)))
    document.querySelectorAll<HTMLElement>('[data-zoom]').forEach((b) => b.addEventListener('click', () => this.stage.zoom(+b.dataset.zoom!)))
    this.pointers()
    this.seat.addEventListener('keydown', (e) => this.key(e))
    new ResizeObserver(() => this.isOpen && this.lay()).observe(this.desk)
  }
  private value(name: string) {
    return (this.form.elements.namedItem(name) as HTMLSelectElement).value
  }
  private set(name: string, value: string) {
    const s = this.form.elements.namedItem(name) as HTMLSelectElement
    s.value = value
    this.fit(s)
  }
  /** A select is as wide as its longest option. Here it has to read as a word in a sentence. */
  private fit(s: HTMLSelectElement) {
    this.ruler.textContent = s.selectedOptions[0]?.textContent ?? ''
    s.style.width = `calc(${this.ruler.getBoundingClientRect().width.toFixed(1)}px + 0.18em)`
  }

  open(from?: HTMLElement | null) {
    if (this.isOpen) return
    this.isOpen = true
    this.back = from ?? null
    this.scroll = scrollY
    this.director.telling = false
    document.documentElement.classList.add('in-studio')
    this.room.hidden = false
    $('#main').setAttribute('inert', '')
    this.seat.append(this.canvas)
    this.stage.show(true)
    this.stage.flat(false)
    if (this.stage.isPaused) this.stage.play('soak')
    const e = editionOf(this.director.edition)
    this.ground.to(e.ground, e.type, this.director.still)
    this.set('bath', e.id)
    this.set('act', this.stage.him?.playing ?? 'soak')
    for (const n of ['speed', 'light', 'look', 'view']) this.set(n, this.value(n))
    this.lay()
    this.stage.frame(this.value('view') as ShotId)
    this.label()
    $<HTMLElement>('#studio-title').focus({ preventScroll: true })
  }
  close() {
    if (!this.isOpen) return
    this.isOpen = false
    this.room.hidden = true
    $('#main').removeAttribute('inert')
    document.documentElement.classList.remove('in-studio')
    this.stage.keep({ left: 0, top: 0, right: 0, bottom: 0 }, true)
    this.stage.wear('finished')
    this.stage.light('studio')
    this.speed(1)
    for (const [n, v] of [['speed', '1'], ['light', 'studio'], ['look', 'finished'], ['view', 'studio']]) this.set(n, v)
    this.stage.play('soak')
    scrollTo({ top: this.scroll, behavior: 'instant' })
    this.director.resume()
    this.back?.focus({ preventScroll: true })
  }
  /** He gets the part of the window that the words leave free. */
  private lay() {
    const d = this.desk.getBoundingClientRect()
    const w = innerWidth
    const h = innerHeight
    const upright = w <= h
    this.stage.keep(upright ? { left: 0, right: 0, top: 56, bottom: h - d.top } : { left: d.right * 0.86, right: 0, top: 24, bottom: 0 })
  }

  private change(s: HTMLSelectElement) {
    this.fit(s)
    if (s.name === 'act') this.act(s.value as ClipId)
    else if (s.name === 'speed') this.speed(SPEEDS.find((x) => x.id === s.value)!.x)
    else if (s.name === 'bath') this.director.bath(s.value as EditionId)
    else if (s.name === 'light') this.stage.light(s.value as LightId)
    else if (s.name === 'look') this.stage.wear((this.look = s.value as Look))
    else if (s.name === 'view') this.stage.frame(s.value as ShotId)
    this.say(s.name)
  }
  private act(id: ClipId) {
    this.stage.play(id)
    this.scrub.max = String((clipOf(id).frames / FPS).toFixed(3))
    this.say('act')
    this.label()
  }
  private speed(x: number) {
    if (this.stage.him) this.stage.him.speed = x
  }
  private say(about: string) {
    const v = VIEWS.find((x) => x.id === this.value('view'))!.remark
    const l = LOOKS.find((x) => x.id === this.look)!.remark
    const a = clipOf(this.value('act')).line
    const b = editionOf(this.value('bath')).note
    this.remark.textContent = (about === 'view' ? v : about === 'look' ? l : about === 'bath' ? b : about === 'act' ? a : '') || a
  }
  private wait() {
    this.stage.pause(true)
    this.label()
  }
  private go() {
    this.stage.pause(false)
    this.label()
  }
  /** Moving the slider brings back the chosen movement, even if he has already gone back to his bath. */
  private keepClip() {
    const id = this.value('act') as ClipId
    if (this.stage.him && this.stage.him.playing !== id) this.stage.play(id, true)
  }
  private label() {
    this.hold.textContent = this.stage.isPaused ? 'Go on' : 'Hold'
  }
  /** After every picture. */
  frame() {
    const him = this.stage.him
    if (!this.isOpen || !him || this.stage.isPaused) return
    const id = this.value('act')
    this.scrub.max = String((clipOf(id).frames / FPS).toFixed(3))
    this.scrub.value = him.playing === id ? String(him.time) : this.scrub.max
    this.scrub.setAttribute('aria-valuetext', `${him.time.toFixed(1)} seconds`)
  }

  private pointers() {
    const s = this.seat
    s.addEventListener('pointerdown', (e) => {
      s.setPointerCapture(e.pointerId)
      this.fingers.set(e.pointerId, { x: e.clientX, y: e.clientY })
      this.tap = this.fingers.size === 1 ? { x: e.clientX, y: e.clientY } : null
    })
    s.addEventListener('pointermove', (e) => {
      const p = this.fingers.get(e.pointerId)
      if (!p) return
      if (this.tap && Math.hypot(e.clientX - this.tap.x, e.clientY - this.tap.y) > 6) this.tap = null
      const other = [...this.fingers].find(([id]) => id !== e.pointerId)?.[1]
      if (other) {
        const was = Math.hypot(p.x - other.x, p.y - other.y)
        const is = Math.hypot(e.clientX - other.x, e.clientY - other.y)
        if (was > 0) this.stage.zoom(is / was)
      } else this.stage.orbit((p.x - e.clientX) * 0.34, (e.clientY - p.y) * 0.2)
      p.x = e.clientX
      p.y = e.clientY
    })
    const up = (e: PointerEvent) => this.fingers.delete(e.pointerId)
    s.addEventListener('pointerup', (e) => {
      up(e)
      if (this.tap) this.poke(e.clientX, e.clientY)
      this.tap = null
    })
    s.addEventListener('pointercancel', up)
    s.addEventListener('wheel', (e) => {
      e.preventDefault()
      this.stage.zoom(Math.exp(-Math.max(-120, Math.min(120, e.deltaY)) * 0.0016))
    }, { passive: false })
  }
  /** A tap on the soup stirs it, a tap on him startles him. */
  private poke(x: number, y: number) {
    if (this.stage.isPaused || this.stage.stir(x, y) || !this.stage.hits(x, y)) return
    this.set('act', 'startle')
    this.act('startle')
  }
  private key(e: KeyboardEvent) {
    const k = e.key
    if (k === 'ArrowLeft') this.stage.orbit(-12, 0)
    else if (k === 'ArrowRight') this.stage.orbit(12, 0)
    else if (k === 'ArrowUp') this.stage.orbit(0, 6)
    else if (k === 'ArrowDown') this.stage.orbit(0, -6)
    else if (k === '+' || k === '=') this.stage.zoom(1.15)
    else if (k === '-') this.stage.zoom(1 / 1.15)
    else if (k === '0') {
      this.set('view', 'studio')
      this.stage.frame('studio')
    } else if (k === ' ') this.stage.isPaused ? this.go() : this.wait()
    else return
    e.preventDefault()
  }
}
